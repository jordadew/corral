<p align="center"><img src="docs/banner.png" width="720" alt="corral: the word CORRAL penned inside a fence, agent marks scattered around it. A stronger herd: more agents in parallel, each one in view."></p>

My full [herdr](https://github.com/herdrdev/herdr) setup for running many Claude Code and Codex agents at once:
agents grouped by space, animated marks while they work, a colour and a sign for each state, ALL CAPS sidebar headers,
keys that never close a space by accident, and a CLI that lets any tab (including an agent) start more agent tabs.

<img src="docs/sidebar.png" width="320" alt="Agents sidebar: tabs grouped under Website and API; ‼ blocked in red, ? waiting on an answer in indigo, working in gold with a spinning mark, ✓ done in teal">

## What you get

| Piece | What it does | Where |
|---|---|---|
| **Space groups** | Agents sidebar grouped by space: a header per space, a blank row between groups | `plugins/space-groups` |
| **Agent marks + spinners** | Each agent gets its own mark and colour (Claude ❋ coral, Codex ❀ white, Gemini ✦ blue). While working it animates: Claude cycles Claude Code's own ✢✳✶✻✽ shapes, Codex the same with its ❀, others a braille spinner | same plugin |
| **State colours** | `‼` red = blocked (permission prompt) · `?` indigo = waiting for your answer · gold = working · `✓` teal = done | plugin + `config/config.toml` |
| **Focused row** | The tab you are in gets a brighter, iris-tinted background (`#463f66`) instead of Rosé Pine's barely-there `#26233a` | `config/config.toml` (`[theme.custom] active_row_bg`) |
| **Ask state** | A finished agent whose last reply asks you something (ends with a question, or `STATUS: needs-you: …`) turns indigo `?`, and clears once you answer. Claude is read from its transcript, others from the screen | plugin |
| **Cloud workers** | A pane tagged `cloud` (a local mirror tab for an agent running in the cloud) shows a ☁ in its agent's colour instead of the mark, pulsing while it works; state signs as usual | plugin + `patches/cloud-glyph.py` |
| **ALL CAPS headers** | SPACES / AGENTS / GROUPED / + NEW / MENU | `patches/` (patched build) |
| **No text at the right edge** | Narrowing the window no longer leaves old text in the thin strip at Terminal.app's right edge | `patches/` (patched build) |
| **Links open once** | Ctrl+click opens a link once in macOS Terminal.app (stock herdr opens it twice: Terminal reports one click as two presses) | `patches/` (patched build) |
| **Workers** | `herdr-worker spawn` starts Claude/Codex in its own tab with a brief (Claude asks for permissions as usual; set `CORRAL_CLAUDE_ARGS="--permission-mode auto"` for unattended workers), plus `list`, `read`, `tell`, `stop`. Agents can call it, so workers start workers. `CORRAL_SPAWN_VIA` hands spawns to another launcher (e.g. one that runs workers in the cloud); `spawn --local` keeps a tab | `bin/herdr-worker`, `skills/herdr-worker` |
| **Keep spaces** | herdr deletes a space when its last tab closes; these close keys (and `exit`) leave a fresh `·` tab instead | `bin/herdr-keep-space`, `shell/zshrc.snippet` |
| **Spaces list** | `prefix+shift+s` recreates any missing space from `~/.config/herdr/spaces.txt` | `bin/herdr-spaces` |
| **Quiet hours** | Sounds off 22:00–08:00 | `bin/herdr-quiet-hours`, `launchd/` |
| **Community plugins** | easyjump, notes, dashboard, agent-nav, session-parker (pinned); smart-rename opt-in | `plugins/community.txt` |

## See it

All pictures are rendered from a real herdr with this repo's config and plugin code (`docs/shots/make.py`).

**Space groups.** One header per space, its agents under it, a blank row between spaces.

<img src="docs/space-groups.png" width="320" alt="Agents sidebar grouped under Website, API and Docs">

**Agent spinners.** A working agent's mark animates: Claude cycles Claude Code's own shapes, Codex starts and ends on its ❀, Gemini and the rest get a braille spinner, each in its own colour.

<img src="docs/spinners.gif" width="320" alt="Animated marks for working Claude, Codex, Gemini and OpenCode agents">

**States.** A sign and a colour for each, so the tab that needs you stands out.

<img src="docs/states.png" width="320" alt="‼ needs-permission in red, ? asks-you-something in indigo, working in gold, ✓ finished in teal, idle in white">

**Ask state.** When an agent ends its turn with a question for you, its tab turns indigo `?`. Answer it and the `?` goes away.

<img src="docs/ask.gif" width="320" alt="A tab goes from working to indigo ? when the agent asks a question, back to working when answered, then ✓ done">

**Cloud workers.** An agent running in the cloud (Claude Code on the web, Codex cloud) has no local process, so give it a small mirror tab that reports its state and tags the pane:

```bash
herdr pane report-metadata <pane> --source cloud --token cloud=1
herdr pane report-agent <pane> --source cloud --agent claude --state working   # idle when it finishes
```

Its row stays in its space; the mark becomes a ☁ in the agent's colour (coral Claude, white Codex) that pulses while working. The plain ☁ comes from a fallback font and draws as a small hump; `patches/cloud-glyph.py` adds Nimbus to your terminal font (U+E1D1): Font Awesome's cloud, 1.4 cells wide and centred on the mark's cell, so it lines up with the ❋ marks at the same weight and its bumps survive at 12 pt. Then `groups.py --cloud font` and restart the terminal (Terminal.app caches a font it is using).

<img src="docs/cloud.gif" width="320" alt="Website and API spaces: local Claude rows with their mark, cloud rows with a coral or white cloud that pulses while working, done and ? states as usual">

**Workers.** An agent runs `herdr-worker spawn` and each worker gets its own tab in the same space.

<img src="docs/workers.gif" width="320" alt="A lead agent's space fills with three worker tabs, all working">

**Keep spaces.** Closing a space's last tab leaves a fresh `·` tab, so the space stays.

<img src="docs/keep-space.gif" width="520" alt="Closing the changelog tab in Docs leaves a · tab and the Docs space">

**ALL CAPS headers.** Stock herdr on the left, the patched build on the right.

<img src="docs/caps.png" width="560" alt="Stock herdr sidebar with lowercase headers next to the patched one with SPACES, + NEW, MENU, AGENTS, GROUPED">

## Install

```bash
git clone https://github.com/jordadew/corral && cd corral
./install.sh                 # scripts, plugins, config (only if you have none)
./install.sh --config        # replace your config.toml (backed up)
./install.sh --quiet-hours   # optional: mute sounds at night (macOS)
./install.sh --skill         # optional: teach Claude Code the herdr-worker CLI
./install.sh --smart-rename  # optional: AI-named tabs (sends pane text to an AI provider)
```

Just the sidebar plugin, from herdr's plugin marketplace:

```bash
herdr plugin install jordadew/corral/plugins/space-groups
```

It writes the tokens; the rows that draw them live in `config/config.toml` (`[ui.sidebar.agents]`, `agent_panel_sort = "spaces"`), so copy those too.

Needs herdr ≥ 0.9, `jq`, `python3`. Scripts go to `~/.local/bin` as symlinks to this repo, so `git pull` updates them.
The config starts every tab in `~/AI`: change `new_cwd` and set `CORRAL_CWD` to your own folder.
Caps headers, the link fix and the right-edge fix (one patched build, signed so macOS keeps its permissions): `patches/README.md`. Theme: Rosé Pine, with a brighter focused row. Sidebar width 32.

## Keys (prefix = `ctrl+z`, `ctrl+b` also works)

| Key | Action |
|---|---|
| `prefix c` / `ctrl+alt+c` | new Claude tab in this space (no popup) |
| `prefix shift+c` | new Codex tab |
| `prefix alt+c` | herdr's own new-tab dialog |
| `prefix q` / `prefix shift+q` | close pane / tab, keeping the space |
| `prefix ctrl+q` | detach |
| `prefix h j k l` / `ctrl+alt+h j k l` | move between panes |
| `prefix p` / `prefix n` | previous / next tab |
| `prefix v` / `prefix -` | split vertical / horizontal |
| `prefix z` | zoom |
| `prefix ,` / `prefix .` / `prefix u` | previous / next / last agent |
| `prefix f` (`shift+f`, `alt+f`) | jump by hint (back, list) |
| `prefix m` | notes |
| `prefix d` | dashboard |
| `prefix a` / `prefix t` / `prefix y` | park pane / park tab / resume |
| `prefix shift+s` | recreate missing spaces |
| `ctrl+shift+s` | send ctrl+c to the focused pane |

Close keys sit on `q`, away from `c`, so a slip never kills an agent.

## Space-groups switches

```bash
cd ~/.config/herdr/plugins/local/space-groups
python3 groups.py --layout split|compact|none   # mark as its own cell, inside the title, or off
python3 groups.py --spin on|off                 # working animation
python3 groups.py --glyphs text|font            # font = real logos; needs herdr-radar's patched font in your terminal
python3 groups.py --cloud text|font             # cloud mark: plain ☁, or Nimbus from patches/cloud-glyph.py
```

How it works: herdr colours whole sidebar cells by token. The plugin polls `agent.list` and writes per-pane tokens
(`$group`, `$gap`, `$mark`, `$t_<state>`); `config.toml` gives each token its row and colour. Agent colour rides on
an invisible run of zero-width spaces whose length the `$mark` rules map to a colour.

## Licence

MIT for this repo, except `patches/header-caps.patch`, which modifies herdr and is Apache-2.0 like herdr. Sounds aren't included (`sounds/README.md`).
