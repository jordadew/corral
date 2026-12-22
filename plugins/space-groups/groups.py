#!/usr/bin/env python3
"""Space headers for herdr's Agents sidebar.

agent.list order is the sidebar order (newro.agent-nav relies on the same), so
the first agent of each workspace gets $group = "<Space>", the last gets
$gap = zero-width space (a blank-looking row between groups). Polls once a
second and writes only what changed.

  groups.py --restore   start the daemon unless one is running
  groups.py --daemon    run in the foreground
  groups.py --clear     remove every token this plugin wrote
  groups.py --spin on|off        animate working agents' marks
  groups.py --glyphs font|text   real logos (needs the icon font) or plain Unicode
  groups.py --layout split|compact|none   agent mark as its own cell, in the title, or off
  groups.py --cloud font|text    cloud mark: full-cell glyph (patches/cloud-glyph.py) or plain ☁

Cloud workers (03-12): a pane whose metadata carries a `cloud` token (any source, e.g.
`herdr pane report-metadata <pane> --source hoist --token cloud=1`) is an agent running
in the cloud, shown by a local mirror tab. Its mark becomes a ☁ in the agent's own colour
(coral Claude, white Codex) that pulses bright/dim while working; state signs as usual.
"""
import fcntl, glob, json, os, re, shutil, signal, socket, subprocess, sys, time

SOURCE = "space-groups"
SOCK = os.environ.get("HERDR_SOCKET_PATH") or os.path.expanduser("~/.config/herdr/herdr.sock")
STATE = os.environ.get("HERDR_PLUGIN_STATE_DIR") or os.path.expanduser(
    "~/.local/state/herdr/plugins/jordadew.space-groups")
POLL = 1.0
GAP = "​"   # non-empty so the row draws, zero-width so it reads blank
INDENT = "\u200b  "  # members match the head row, which herdr indents by 2


def call(method, params):
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(5)
    try:
        s.connect(SOCK)
        f = s.makefile("rwb")
        f.write((json.dumps({"id": SOURCE, "method": method, "params": params}) + "\n").encode())
        f.flush()
        line = f.readline()
    finally:
        s.close()
    msg = json.loads(line or b"{}")
    if msg.get("error"):
        raise RuntimeError(msg["error"])
    return msg.get("result", {})


def workspace_labels():
    out = {}
    for w in call("workspace.list", {}).get("workspaces", []):
        wid = w.get("workspace_id") or w.get("id")
        out[wid] = w.get("label") or w.get("custom_name") or w.get("name") or wid
    return out


# Title prefix per state; the title's colour carries the state too (config).
# "ask" (02-12) is ours, not herdr's: a done/idle agent whose last reply asks Jordan
# something (a question, or a Shikigami worker's `STATUS: needs-you`). Indigo "?" (03-12; was orange),
# beside herdr's red "‼" blocked (permission prompt). Clears when the agent works again.
STATES = {"blocked": "‼ ", "ask": "? ", "working": "", "done": "✓ ", "idle": "", "unknown": ""}
# One mark per agent kind, coloured per kind by value rules in config.toml.
# Plain Unicode (from herdr-radar's text variant) so any terminal font draws it.
MARKS = {"claude": "❋", "codex": "❀", "gemini": "✦", "opencode": "◇", "cursor": "◆",
         "copilot": "⊙", "amp": "Ʌ", "pi": "π", "grok": "✖", "qwen": "Ϙ", "kimi": "✨"}
OTHER_MARK = "•"
# Working agents spin. Claude cycles Claude Code's own shapes (ping-pong);
# Codex reuses Claude's shapes plus ❀; every other kind gets a braille spinner.
SPIN = {"claude": ["✢", "✳", "✶", "✻", "✽", "✻", "✶", "✳"],
        # Codex (14-11): Claude's shapes with its own ❀ as the turn point, so it fits its static mark
        "codex": ["❀", "✢", "✳", "✶", "✻", "✽", "✻", "✶", "✳", "✢"]}
SPIN_DEFAULT = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
# Colour tag: herdr colours a whole cell by value rules, so each agent kind's
# mark (logo or spinner frame) carries an invisible run of zero-width spaces and
# config.toml's $mark rules map run length -> colour (longest rule first).
# One rule per kind, whatever glyph is showing. Kinds without a tag: grey.
TAGS = {"claude": "\u200b" * 2, "codex": "\u200b" * 3, "gemini": "\u200b" * 4}
# Cloud mark (variant G2, 03-12): ☁ in the agent's colour; working pulses to a dim tag, 3 frames each.
CLOUD_MARKS = {"font": "\ue1d1", "text": "\u2601"}  # U+E1D1 = Nimbus, patches/cloud-glyph.py (03-12)
TAGS_DIM = {"claude": "\u200b" * 5, "codex": "\u200b" * 6}
PULSE = [False] * 3 + [True] * 3  # dim on True
FRAME_SEC = 0.16  # herdr repaints ~6/s at best, so faster gains nothing
# Real logos (14-11): Private Use Area glyphs from herdr-radar's HerdrAgentIconsMax
# font, installed in ~/Library/Fonts. Shows only if the terminal falls back to it.
FONT_MARKS = {"claude": "\ue1a0", "codex": "\ue1a1", "opencode": "\ue1a2",
              "cursor": "\ue1ab", "copilot": "\ue1ac", "gemini": "\ue1ae"}


STATUS_RE = re.compile(r"^[\s>*_`]*STATUS[*_`]*\s*:[\s*_`]*(done|working|needs[- ]you)\b", re.I)
TAIL = 512 * 1024  # bytes of a transcript read from its end to find the last reply


def asks(text):
    """Does a final reply wait on Jordan? A STATUS line decides (needs-you = yes); otherwise
    yes when one of its last 3 non-empty lines ends with a question mark."""
    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    for l in reversed(lines[-8:]):
        m = STATUS_RE.match(l)
        if m:
            return m.group(1).lower().startswith("needs")
    return any(l.rstrip("*_`)\"' ").endswith("?") for l in lines[-3:])


def claude_reply(path):
    """Last main-thread assistant text in a Claude transcript, read from the end."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            raw = f.read().decode("utf-8", "ignore")
    except OSError:
        return ""
    for line in reversed(raw.splitlines()):
        if '"assistant"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant" and not e.get("isSidechain"):
            parts = [b.get("text", "") for b in (e.get("message") or {}).get("content") or []
                     if isinstance(b, dict) and b.get("type") == "text"]
            text = "\n".join(parts).strip()
            if text:
                return text
    return ""


def screen_reply(pane):
    """Codex and others: the rows between the last two prompts on screen (as Shikigami's watch)."""
    try:
        text = subprocess.run(["herdr", "pane", "read", pane, "--source", "recent-unwrapped", "--lines", "80"],
                              capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""
    rows = [r.rstrip() for r in text.splitlines() if r.strip() and not set(r.strip()) <= set("─━═")
            and not any(s in r for s in ("Worked for", "Working (", "esc to interrupt"))]
    prompts = [i for i, r in enumerate(rows) if r.lstrip().startswith(("› ", "❯ "))]
    if len(prompts) >= 2:
        rows = rows[prompts[-2] + 1:prompts[-1]]
    elif prompts:
        rows = rows[:prompts[-1]]
    return "\n".join(rows[-15:])


def asking(agents, cache):
    """Panes whose done/idle agent ended its turn asking Jordan something. A reply is re-read only
    when its completion (or transcript) changes; a working or blocked agent drops out."""
    out = set()
    for a in agents:
        pane = a.get("pane_id")
        if a.get("agent_status") not in ("done", "idle"):
            cache.pop(pane, None)
            continue
        sess = (a.get("agent_session") or {}).get("value")
        hit = cache.get(pane)
        path = None
        if a.get("agent") == "claude" and sess:
            path = hit[2] if hit and hit[2] and sess in hit[2] else next(
                iter(glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sess}.jsonl"))), None)
        try:
            mtime = os.path.getmtime(path) if path else None
        except OSError:
            mtime = None
        key = (a.get("completion_seq"), mtime)
        if not hit or hit[0] != key:
            text = claude_reply(path) if path else screen_reply(pane)
            hit = (key, asks(text), path)
            cache[pane] = hit
        if hit[1]:
            out.add(pane)
    return out


def setting(name, default):
    try:
        return open(os.path.join(STATE, name)).read().strip()
    except OSError:
        return default


def desired(agents, labels, tabs, layout="split", glyphs="text", frame=0, spin="on", ask=(), cloud="text"):
    """Per pane: $group on a space's first agent, $gap on its last, $mark (agent
    kind) and $t_<state> (title). The member indent rides inside $mark because
    herdr joins separate cells with " · " and already indents the head's row
    (a continuation row under the header)."""
    want, first, last = {}, {}, {}
    for a in agents:
        ws, pane = a.get("workspace_id"), a.get("pane_id")
        if not ws or not pane:
            continue
        first.setdefault(ws, pane)
        last[ws] = pane
        want[pane] = {"group": None, "gap": None, "_a": a}
    for ws, pane in first.items():
        want[pane]["group"] = labels.get(ws, ws)
    for ws, pane in last.items():
        want[pane]["gap"] = GAP
    for pane, t in want.items():
        a = t.pop("_a")
        status = a.get("agent_status") if a.get("agent_status") in STATES else "unknown"
        if pane in ask:
            status = "ask"
        title = tabs.get(a.get("tab_id")) or a.get("name") or ""
        lead = "" if t["group"] else INDENT
        kind = a.get("agent") or ""
        mark = (FONT_MARKS.get(kind) if glyphs == "font" else None) or MARKS.get(kind, OTHER_MARK)
        if (a.get("tokens") or {}).get("cloud"):
            dim = status == "working" and spin == "on" and PULSE[frame % len(PULSE)]
            mark = (TAGS_DIM if dim else TAGS).get(kind, "") + CLOUD_MARKS.get(cloud, CLOUD_MARKS["text"])
        else:
            if status == "working" and spin == "on":
                frames = SPIN.get(kind, SPIN_DEFAULT)
                mark = frames[frame % len(frames)]
            mark = TAGS.get(kind, "") + mark
        if layout == "none":  # no agent mark at all
            t["mark"] = None
            line = f"{lead}{STATES[status]}{title}"
        elif layout == "compact":  # mark joins the title cell: no " · ", but takes the state colour
            t["mark"] = None
            line = f"{lead}{mark} {STATES[status]}{title}"
        else:
            t["mark"] = lead + mark
            line = STATES[status] + title
        for st in STATES:
            t["t_" + st] = line if st == status else None
            t["st_" + st] = None  # retired 14-11 (dot + title in one cell)
    return want


def layout():
    """'split' (mark · title, mark in its agent colour), 'compact' (one cell)
    or 'none' (no agent mark). Set with: groups.py --layout split|compact|none"""
    try:
        return open(os.path.join(STATE, "layout")).read().strip()
    except OSError:
        return "split"


def tick(cache, slow, frame):
    """One frame. `slow` holds labels/tabs/layout, refreshed about once a second;
    agent.list is read every frame so state changes land fast. Returns whether
    anything is spinning (the caller then runs at frame speed)."""
    agents = call("agent.list", {}).get("agents", [])
    if time.time() - slow.get("at", 0) > POLL:
        slow["tabs"] = {t["tab_id"]: t.get("label") or "" for t in call("tab.list", {}).get("tabs", [])}
        slow["labels"] = workspace_labels()
        slow["layout"], slow["glyphs"] = layout(), setting("glyphs", "text")
        slow["spin"] = setting("spin", "on")
        slow["cloud"] = setting("cloud", "text")
        slow["at"] = time.time()
    want = desired(agents, slow["labels"], slow["tabs"], slow["layout"], slow["glyphs"], frame,
                   slow["spin"], asking(agents, slow.setdefault("ask", {})), slow["cloud"])
    changed = False
    for pane, tokens in want.items():
        if cache.get(pane) != tokens:
            call("pane.report_metadata", {"pane_id": pane, "source": SOURCE, "tokens": tokens})
            cache[pane] = tokens
            changed = True
    for gone in set(cache) - set(want):
        cache.pop(gone)
    if changed:  # pane metadata alone doesn't repaint the sidebar; a workspace update does
        for ws in {a["workspace_id"] for a in agents if a.get("workspace_id")}:
            call("workspace.report_metadata", {"workspace_id": ws, "source": SOURCE,
                                               "tokens": {"sgrev": str(time.time_ns())}})
            break
    return slow["spin"] == "on" and any(a.get("agent_status") == "working" for a in agents)


def watch_signature(slow):
    """macOS ties herdr's permissions to its signature (bin/herdr-sign). An update or install from elsewhere swaps in
    an unsigned binary, and the permission prompts come back with nothing to say why: check each new binary once and say so."""
    if time.time() - slow.get("at", 0) < 10:
        return
    slow["at"] = time.time()
    signer, herdr = shutil.which("herdr-sign") or os.path.expanduser("~/.local/bin/herdr-sign"), shutil.which("herdr") or os.path.expanduser("~/.local/bin/herdr")
    if sys.platform != "darwin" or not os.path.exists(signer):
        return
    st = os.stat(herdr)
    if slow.get("binary") == (st.st_ino, st.st_mtime):
        return
    slow["binary"] = (st.st_ino, st.st_mtime)
    r = subprocess.run([signer, "--check", herdr], capture_output=True, text=True, timeout=30)
    if r.returncode:
        log(r.stderr.strip())
        subprocess.run([herdr, "notification", "show", "herdr was replaced by an unsigned build", "--body",
                        "macOS will ask for its permissions again. Run corral's patches/build.sh"], capture_output=True, timeout=30)


def log(msg):
    """Daemon log (STATE/daemon.log), capped at ~256 KB, so a death is never silent again."""
    path = os.path.join(STATE, "daemon.log")
    try:
        if os.path.getsize(path) > 256 * 1024:
            os.replace(path, path + ".1")
    except OSError:
        pass
    try:
        with open(path, "a") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {os.getpid()} {msg}\n")
    except OSError:
        pass


def daemon():
    os.makedirs(STATE, exist_ok=True)
    lock = open(os.path.join(STATE, "daemon.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return  # already running
    signal.signal(signal.SIGHUP, signal.SIG_IGN)  # a detached daemon outlives its starter's terminal
    signal.signal(signal.SIGTERM, lambda n, _: sys.exit(f"signal {n}"))  # logged below, then exits
    log("daemon started")
    try:
        loop()
    except BaseException as e:  # SystemExit, KeyboardInterrupt, signals turned into exceptions
        log(f"daemon died: {type(e).__name__}: {e}")
        raise


def loop():
    # 09-12: it used to exit after 60 failed ticks of any kind, and only a space switch revived it, so a
    # dead daemon left new worker tabs as bare dots outside their space. Now it exits only when the server
    # socket is gone, logs every failure, and agent events revive it too (herdr-plugin.toml).
    cache, slow, signed, fails, frame = {}, {}, {}, 0, 0
    while True:
        spinning = False
        try:
            watch_signature(signed)
        except Exception as e:  # never the sidebar's problem
            log(f"signature check failed: {type(e).__name__}: {e}")
        try:
            spinning = tick(cache, slow, frame)
            fails = 0
        except Exception as e:
            fails += 1
            cache.clear()
            slow.clear()
            log(f"tick failed ({fails}): {type(e).__name__}: {e}")
            if fails > 60 and not os.path.exists(SOCK):  # server gone: exit; startup hook revives us
                log("server socket gone; exiting")
                return
        frame += 1
        time.sleep(FRAME_SEC if spinning else POLL * max(1, min(fails, 5)))  # back off to 5 s while failing


def clear():
    for a in call("agent.list", {}).get("agents", []):
        call("pane.report_metadata", {"pane_id": a["pane_id"], "source": SOURCE,
                                      "tokens": {"group": None, "gap": None,
                                                 "mark": None,
                                                 **{"st_" + st: None for st in STATES},
                                                 **{"t_" + st: None for st in STATES}}})


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "--restore"
    if arg == "--daemon":
        daemon()
    elif arg == "--layout":
        os.makedirs(STATE, exist_ok=True)
        open(os.path.join(STATE, "layout"), "w").write(sys.argv[2])
    elif arg == "--spin":  # on | off
        os.makedirs(STATE, exist_ok=True)
        open(os.path.join(STATE, "spin"), "w").write(sys.argv[2])
    elif arg == "--cloud":  # font | text
        os.makedirs(STATE, exist_ok=True)
        open(os.path.join(STATE, "cloud"), "w").write(sys.argv[2])
    elif arg == "--glyphs":  # font | text
        os.makedirs(STATE, exist_ok=True)
        open(os.path.join(STATE, "glyphs"), "w").write(sys.argv[2])
    elif arg == "--clear":
        clear()
    else:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "--daemon"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
