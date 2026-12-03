#!/usr/bin/env python3
"""Render corral's README pictures from a real herdr, in a throwaway session.

    python3 -m venv /tmp/shots && /tmp/shots/bin/pip install pyte pillow
    /tmp/shots/bin/python docs/shots/make.py [scene ...]

Each scene starts its own `herdr --session corral-shots` in a pseudo-terminal, using this repo's
config/config.toml and the space-groups plugin code, fakes agents with `pane report-agent`, captures
the screen with pyte and draws it with Pillow. Nothing touches your running herdr session.
Scenes: groups spinners states ask caps workers keepspace cloud (default: all).
Fonts: JetBrains Mono (any build) for text, Zapf Dingbats for the agent marks (macOS); the cloud scene
needs the cloud glyph in the text font (patches/cloud-glyph.py).
"""
import fcntl, json, os, pty, select, signal, struct, subprocess, sys, tempfile, termios, time

import pyte
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "docs")
sys.path.insert(0, os.path.join(REPO, "plugins", "space-groups"))
import groups  # noqa: E402

SESSION = "corral-shots"
BG = (25, 23, 36)          # Rosé Pine base
CAPTION = "#908caa"
FONT_PATHS = [os.path.expanduser("~/Library/Fonts/JetBrainsMonoHerdr-Regular.ttf"),
              os.path.expanduser("~/Library/Fonts/JetBrainsMono-Regular.ttf"),
              "/System/Library/Fonts/SFNSMono.ttf", "/System/Library/Fonts/Menlo.ttc"]
FONT = ImageFont.truetype(next(p for p in FONT_PATHS if os.path.exists(p)), 26)
BOLD = FONT
SYM = ImageFont.truetype("/System/Library/Fonts/ZapfDingbats.ttf", 24)
SYM_CHARS = "❋❀✢✳✶✻✽✦"
BRAILLE = ImageFont.truetype("/System/Library/Fonts/Apple Braille.ttf", 30)
SMALL = ImageFont.truetype(FONT.path, 21)
CW, CH, PAD = int(FONT.getlength("M")), 38, 20


class Screen(pyte.Screen):
    def report_device_status(self, *a, **k): pass
    def set_mode(self, *a, **k): super().set_mode(*a)
    def reset_mode(self, *a, **k): super().reset_mode(*a)


class Herdr:
    """A throwaway herdr server + client in a pty."""

    def __init__(self, cols=100, rows=26, binary="herdr"):
        self.cols, self.rows, self.binary = cols, rows, binary
        self.tmp = tempfile.mkdtemp(prefix="corral-shots-")
        cfg = open(os.path.join(REPO, "config", "config.toml")).read().replace("__HOME__", os.path.expanduser("~"))
        cfg = cfg.replace('new_cwd = "~/AI"', 'new_cwd = "~"')
        open(os.path.join(self.tmp, "config.toml"), "w").write(cfg)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("HERDR_")}
        shell = os.path.join(self.tmp, "shell")  # plain "$ " prompt: no user or host name in the shots
        open(shell, "w").write("#!/bin/sh\nexport PS1='$ ' BASH_SILENCE_DEPRECATION_WARNING=1\n"
                               "exec /bin/bash --noprofile --norc -i\n")
        os.chmod(shell, 0o755)
        self.env.update(HERDR_CONFIG_PATH=os.path.join(self.tmp, "config.toml"), TERM="xterm-256color", SHELL=shell)
        self.screen = Screen(cols, rows)
        self.stream = pyte.ByteStream(self.screen)
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.execvpe(binary, [binary, "--session", SESSION], self.env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        self.sock = None
        for _ in range(30):  # a cold server can take a while
            self.pump(1)
            sessions = json.loads(self.cli("session", "list", "--json", env=self.env))["sessions"]
            hit = [s for s in sessions if s["name"] == SESSION and s.get("running")]
            if hit and os.path.exists(hit[0]["socket_path"]):
                self.sock = hit[0]["socket_path"]
                break
        if not self.sock:
            self.close()
            raise RuntimeError("herdr session did not start")
        self.pump(1)
        groups.SOCK = self.sock
        self.cenv = dict(self.env, HERDR_SOCKET_PATH=self.sock)
        self.frame = 0
        self.ask = set()
        self.cloud_glyph = "font"

    def cli(self, *args, env=None):
        return subprocess.run(["herdr", *args], capture_output=True, text=True, env=env or self.cenv).stdout

    def j(self, *args):
        return json.loads(self.cli(*args))["result"]

    def pump(self, sec):
        end = time.time() + sec
        while time.time() < end:
            r, _, _ = select.select([self.fd], [], [], 0.05)
            if r:
                try:
                    self.stream.feed(os.read(self.fd, 65536))
                except OSError:
                    return

    def close(self):
        subprocess.run(["herdr", "session", "stop", SESSION], env=self.env, capture_output=True)
        try:
            os.kill(self.pid, signal.SIGKILL)
        except OSError:
            pass
        subprocess.run(["herdr", "session", "delete", SESSION], env=self.env, capture_output=True)

    # --- building a scene ---
    def first_space(self, label):
        ws = groups.call("workspace.list", {})["workspaces"][0]["workspace_id"]
        self.cli("workspace", "rename", ws, label)
        return ws

    def space(self, label):
        return self.j("workspace", "create", "--cwd", os.path.expanduser("~"), "--label", label,
                      "--no-focus")["workspace"]["workspace_id"]

    def tab(self, ws, label, reuse_first=False):
        if reuse_first:
            tab = self.j("tab", "list", "--workspace", ws)["tabs"][0]["tab_id"]
        else:
            tab = self.j("tab", "create", "--workspace", ws, "--cwd", os.path.expanduser("~"), "--no-focus")["tab"]["tab_id"]
        self.cli("tab", "rename", tab, label)
        return next(p["pane_id"] for p in groups.call("pane.list", {})["panes"] if p["tab_id"] == tab)

    def state(self, pane, state, kind="claude"):
        """Fake an agent state. done/ask = a finished turn (working -> idle)."""
        self.ask.discard(pane)
        if state in ("done", "ask"):
            self.cli("pane", "report-agent", "--source", "shots", "--agent", kind, "--state", "working", pane)
            time.sleep(0.25)
            self.cli("pane", "report-agent", "--source", "shots", "--agent", kind, "--state", "idle", pane)
            if state == "ask":
                self.ask.add(pane)
        else:
            self.cli("pane", "report-agent", "--source", "shots", "--agent", kind, "--state", state, pane)

    def cloud(self, pane):
        """Mark a pane as a cloud worker's mirror, as Hoist's mirror tab does."""
        self.cli("pane", "report-metadata", "--source", "shots", "--token", "cloud=1", pane)

    def paint(self, settle=0.6):
        """Write space-groups tokens for the current frame (what the plugin daemon does), then redraw."""
        self.pump(0.2)
        agents = groups.call("agent.list", {})["agents"]
        tabs = {t["tab_id"]: t.get("label") or "" for t in groups.call("tab.list", {})["tabs"]}
        want = groups.desired(agents, groups.workspace_labels(), tabs, "split", "text", self.frame, "on", self.ask,
                              self.cloud_glyph)
        for pane, tokens in want.items():
            groups.call("pane.report_metadata", {"pane_id": pane, "source": groups.SOURCE, "tokens": tokens})
        ws = groups.call("workspace.list", {})["workspaces"][0]["workspace_id"]
        groups.call("workspace.report_metadata", {"workspace_id": ws, "source": groups.SOURCE,
                                                  "tokens": {"sgrev": str(time.time_ns())}})
        self.pump(settle)

    def find_row(self, text):
        for y in range(self.rows):
            if text in "".join(self.screen.buffer[y][x].data for x in range(self.cols)):
                return y
        raise ValueError(text)

    def image(self, x0=0, y0=0, x1=None, y1=None, caption=None):
        x1, y1 = x1 or self.cols, y1 or self.rows
        w, h = (x1 - x0) * CW + 2 * PAD, (y1 - y0) * CH + 2 * PAD + (CH if caption else 0)
        img = Image.new("RGB", (w, h), BG)
        d = ImageDraw.Draw(img)
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = self.screen.buffer[y][x]
                px, py = PAD + (x - x0) * CW, PAD + (y - y0) * CH
                if len(c.bg) == 6:
                    d.rectangle([px, py, px + CW, py + CH], fill="#" + c.bg)
                data = c.data.replace("​", "")
                if data.strip():
                    fg = "#" + c.fg if len(c.fg) == 6 else "#e0def4"
                    if c.reverse:
                        d.rectangle([px, py, px + CW, py + CH], fill=fg)
                        fg = "#191724"
                    f = SYM if data in SYM_CHARS else BRAILLE if "\u2800" <= data <= "\u28ff" else FONT
                    d.text((px, py + 4), data, font=f, fill=fg)
        if caption:
            d.text((PAD, h - PAD - CH + 10), caption, font=SMALL, fill=CAPTION)
        return img


def sidebar(h, top_text="AGENTS", bottom=None, caption=None, width=31):
    y0 = h.find_row(top_text)
    if bottom is None:  # last non-blank row below the header, plus one row of air
        rows = [y for y in range(y0, h.rows - 1)
                if "".join(h.screen.buffer[y][x].data for x in range(width)).replace("\u200b", "").strip()
                and "«" not in "".join(h.screen.buffer[y][x].data for x in range(width))]
        bottom = rows[-1] + 2
    y1 = bottom
    return h.image(0, y0, width, y1, caption)


def trim_rows(img):
    """Crop trailing empty rows (keeps one blank row of padding)."""
    px = img.load()
    last = 0
    for y in range(img.height):
        if any(px[x, y] != BG for x in range(0, img.width, 3)):
            last = y
    return img.crop((0, 0, img.width, min(img.height, last + PAD + 4)))


def save_gif(frames, name, ms):
    """frames: list of (image, duration_ms or None)."""
    w = max(f.width for f, _ in frames)
    h = max(f.height for f, _ in frames)
    pal = []
    for f, _ in frames:
        canvas = Image.new("RGB", (w, h), BG)
        canvas.paste(f, (0, 0))
        pal.append(canvas.convert("P", palette=Image.ADAPTIVE, colors=64))
    pal[0].save(os.path.join(OUT, name), save_all=True, append_images=pal[1:], loop=0,
                duration=[d or ms for _, d in frames], disposal=2, optimize=False)


# ---------------- scenes ----------------

def scene_groups():
    h = Herdr(rows=40)
    try:
        web = h.first_space("Website")
        api = h.space("API")
        docs = h.space("Docs")
        h.state(h.tab(web, "hero-redesign", True), "working")
        h.state(h.tab(web, "fix-nav-bug"), "done")
        h.state(h.tab(web, "seo-audit"), "idle")
        h.state(h.tab(api, "rate-limits", True), "working", "codex")
        h.state(h.tab(api, "write-tests"), "done")
        h.state(h.tab(docs, "changelog", True), "idle")
        h.state(h.tab(docs, "quick-start"), "done", "codex")
        h.paint()
        trim_rows(sidebar(h)).save(os.path.join(OUT, "space-groups.png"))
    finally:
        h.close()


def scene_spinners():
    h = Herdr(rows=34)
    try:
        ws = h.first_space("Agents")
        for i, (name, kind) in enumerate([("claude", "claude"), ("codex", "codex"),
                                          ("gemini", "gemini"), ("opencode", "opencode")]):
            h.state(h.tab(ws, name, i == 0), "working", kind)
        frames = []
        for f in range(40):
            h.frame = f
            h.paint(settle=0.35)
            frames.append((trim_rows(sidebar(h)), None))
        save_gif(frames, "spinners.gif", int(groups.FRAME_SEC * 1000))
    finally:
        h.close()


def scene_states():
    h = Herdr(rows=34)
    try:
        ws = h.first_space("States")
        rows = [("blocked", "needs-permission"), ("ask", "asks-you-something"), ("working", "working-on-it"),
                ("done", "finished"), ("idle", "idle")]
        for i, (st, name) in enumerate(rows):
            h.state(h.tab(ws, name, i == 0), st)
        h.frame = 2
        h.paint()
        trim_rows(sidebar(h)).save(os.path.join(OUT, "states.png"))
    finally:
        h.close()


def scene_ask():
    h = Herdr(rows=30)
    try:
        ws = h.first_space("Website")
        other = h.tab(ws, "fix-nav-bug", True)
        h.state(other, "done")
        pane = h.tab(ws, "hero-redesign")
        frames = []

        def shot(caption, n=1, hold=None):
            for _ in range(n):
                h.frame += 1
                h.paint(settle=0.3)
                frames.append((trim_rows(sidebar(h, caption=caption)), hold))

        h.state(pane, "working")
        shot("agent working", 12)
        h.state(pane, "ask")
        shot('it asks: "Blue or green?"', 1, 2600)
        h.state(pane, "working")
        shot("you answer, it works again", 12)
        h.state(pane, "done")
        shot("done", 1, 2200)
        save_gif(frames, "ask.gif", int(groups.FRAME_SEC * 1000))
    finally:
        h.close()


def caps_shot(binary, caption):
    h = Herdr(rows=20, binary=binary)
    try:
        ws = h.first_space("Website")
        h.space("API")
        h.state(h.tab(ws, "hero-redesign", True), "done")
        h.paint()
        return trim_rows(h.image(0, 0, 31, h.rows, caption))
    finally:
        h.close()


def scene_caps():
    stock = os.environ.get("HERDR_STOCK_BIN") or os.path.expanduser("~/.local/bin/herdr.orig-0.9.5")
    if not os.path.exists(stock):
        print("caps: set HERDR_STOCK_BIN to an unpatched herdr; skipped")
        return
    a = caps_shot(stock, "stock herdr")
    b = caps_shot("herdr", "corral (patched)")
    gap = 40
    img = Image.new("RGB", (a.width + b.width + gap, max(a.height, b.height)), BG)
    img.paste(a, (0, 0))
    img.paste(b, (a.width + gap, 0))
    ImageDraw.Draw(img).line([(a.width + gap // 2, PAD), (a.width + gap // 2, img.height - PAD)], fill="#26233a", width=2)
    img.save(os.path.join(OUT, "caps.png"))


def scene_workers():
    h = Herdr(rows=34)
    try:
        ws = h.first_space("Website")
        lead = h.tab(ws, "lead", True)
        h.state(lead, "working")
        frames = []

        def shot(caption, n=1, hold=None):
            for _ in range(n):
                h.frame += 1
                h.paint(settle=0.3)
                frames.append((trim_rows(sidebar(h, caption=caption)), hold))

        shot("lead agent plans the work", 8)
        for name in ("hero-copy", "fix-nav-bug", "seo-audit"):
            p = h.tab(ws, name)
            h.state(p, "working")
            shot(f"lead spawns {name}", 6)
        shot("workers run in parallel", 10)
        save_gif(frames, "workers.gif", int(groups.FRAME_SEC * 1000))
    finally:
        h.close()


def scene_keepspace():
    h = Herdr(cols=80, rows=30)
    try:
        h.first_space("Website")
        docs = h.space("Docs")
        tab = h.j("tab", "list", "--workspace", docs)["tabs"][0]["tab_id"]
        h.cli("tab", "rename", tab, "changelog")
        h.cli("workspace", "focus", docs)
        h.paint(1)
        if os.environ.get("SHOTS_DEBUG"):
            print("\n".join(h.screen.display[:8]))
        before = trim_rows(h.image(0, 0, 52, 5, "prefix+shift+q on Docs' last tab..."))
        env = dict(h.cenv, HERDR_WORKSPACE_ID=docs, HERDR_TAB_ID=tab)
        subprocess.run([os.path.join(REPO, "bin", "herdr-keep-space"), "tab"], env=env, capture_output=True)
        h.paint(1)
        after = trim_rows(h.image(0, 0, 52, 5, "...a fresh · tab takes its place, so Docs stays"))
        save_gif([(before, 2000), (after, 2600)], "keep-space.gif", 2000)
    finally:
        h.close()


def scene_cloud():
    h = Herdr(rows=34)
    try:
        web = h.first_space("Website")
        api = h.space("API")
        rows = [(web, "hero-redesign", "working", "claude", False), (web, "seo-audit", "working", "codex", True),
                (web, "fix-nav-bug", "done", "claude", True), (api, "rate-limits", "ask", "claude", False),
                (api, "write-tests", "ask", "codex", True), (api, "load-test", "working", "claude", True)]
        first = set()
        for ws, name, st, kind, cloud in rows:
            p = h.tab(ws, name, ws not in first)
            first.add(ws)
            h.state(p, st, kind)
            if cloud:
                h.cloud(p)
        frames = []
        for f in range(24):
            h.frame = f
            h.paint(settle=0.35)
            frames.append((trim_rows(sidebar(h)), None))
        frames[0][0].save(os.path.join(OUT, "cloud.png"))
        save_gif(frames, "cloud.gif", int(groups.FRAME_SEC * 1000))
    finally:
        h.close()


BANNER_WORD = [
    " ██████╗ ██████╗ ██████╗ ██████╗  █████╗ ██╗     ",
    "██╔════╝██╔═══██╗██╔══██╗██╔══██╗██╔══██╗██║     ",
    "██║     ██║   ██║██████╔╝██████╔╝███████║██║     ",
    "██║     ██║   ██║██╔══██╗██╔══██╗██╔══██║██║     ",
    "╚██████╗╚██████╔╝██║  ██║██║  ██║██║  ██║███████╗",
    " ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝"]
BANNER_SUB = "a stronger herd: more agents in parallel, each one in view"


def banner_grid():
    """The banner as a character grid: the word penned in a fence with a gate in the bottom rail,
    agent marks scattered evenly around it. Returns (rows of (char, colour)), plain-text lines."""
    pw, m, y0, iw, ih = 59, 9, 2, 57, 8
    w, h = pw + 2 * m, 16
    g = [[(" ", None) for _ in range(w)] for _ in range(h)]

    def put(t, x, y, c):
        for i, ch in enumerate(t):
            if 0 <= y < h and 0 <= x + i < w:
                g[y][x + i] = (ch, c)
    rail, fill, shade, sub = "#524f67", "#e0def4", "#524f67", "#908caa"
    top = "╓" + "".join("╥" if i % 3 == 0 else "─" for i in range(1, iw + 1)) + "╖"
    bot = "╙" + "".join("╨" if i % 3 == 0 else "─" for i in range(1, iw + 1)) + "╜"
    put(top, m, y0, rail)
    put(bot, m, y0 + ih + 1, rail)
    for y in range(1, ih + 1):
        put("║", m, y0 + y, rail)
        put("║", m + iw + 1, y0 + y, rail)
    put(" " * 6, m + 27, y0 + ih + 1, None)  # the gate
    for i, line in enumerate(BANNER_WORD):
        for j, ch in enumerate(line):
            put(ch, m + 5 + j, y0 + 2 + i, fill if ch == "█" else shade)
    marks = {"c": ("❋", "#d97757"), "x": ("❀", "#e0def4"), "b": ("✦", "#4285f4"), "s": ("✻", "#d97757"),
             "w": ("✶", "#e0def4"), "t": ("✳", "#d97757")}
    r = lambda x: w - 1 - x  # mirror to the right side
    for k, x, y in [("c", 2, 1), ("x", 22, 0), ("b", r(22), 1), ("s", r(2), 0), ("x", 3, 6), ("c", 5, 9),
                    ("b", r(4), 5), ("c", r(3), 9), ("w", r(9), 12), ("t", 9, 12),
                    ("c", m + 29, y0 + 10), ("x", m + 31, y0 + 11)]:
        put(marks[k][0], x, y, marks[k][1])
    put(BANNER_SUB, (w - len(BANNER_SUB)) // 2, 15, sub)
    return g, ["".join(ch for ch, _ in row).rstrip() for row in g]


def scene_banner():
    g, text = banner_grid()
    asc, desc = FONT.getmetrics()
    ch = asc + desc  # natural line height, so box-drawing strokes join up
    w, h = len(g[0]) * CW + 2 * PAD, len(g) * ch + 2 * PAD
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    for y, row in enumerate(g):
        for x, (c, col) in enumerate(row):
            px, py = PAD + x * CW, PAD + y * ch
            if c == "█":
                d.rectangle([px, py, px + CW, py + ch], fill=col)
            elif c.strip():
                d.text((px, py), c, font=SYM if c in SYM_CHARS else FONT, fill=col)
    img.save(os.path.join(OUT, "banner.png"))
    open(os.path.join(OUT, "banner.txt"), "w").write("\n".join(text) + "\n")


SCENES = {"banner": scene_banner, "groups": scene_groups, "spinners": scene_spinners, "states": scene_states,
          "ask": scene_ask, "caps": scene_caps, "workers": scene_workers, "keepspace": scene_keepspace,
          "cloud": scene_cloud}

if __name__ == "__main__":
    for name in sys.argv[1:] or SCENES:
        SCENES[name]()
        print("made", name)
