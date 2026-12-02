# corral

My full [herdr](https://github.com/herdrdev/herdr) setup for running many Claude Code and Codex agents at once:
agents grouped by space, animated marks while they work, a colour and a sign for each state, ALL CAPS sidebar headers,
keys that never close a space by accident, and a CLI that lets any tab (including an agent) start more agent tabs.

<img src="docs/sidebar.png" width="230" alt="Agents sidebar: tabs grouped under Quart, AI and Shikigami; ✓ done in teal, ? waiting on an answer in orange, working in gold">

## What you get

| Piece | What it does | Where |
|---|---|---|
| **Space groups** | Agents sidebar grouped by space: a header per space, a blank row between groups | `plugins/space-groups` |
| **Agent marks + spinners** | Each agent gets its own mark and colour (Claude ❋ coral, Codex ❀ white, Gemini ✦ blue). While working it animates: Claude cycles Claude Code's own ✢✳✶✻✽ shapes, Codex the same with its ❀, others a braille spinner | same plugin |
| **State colours** | `‼` red = blocked (permission prompt) · `?` orange = waiting for your answer · gold = working · `✓` teal = done | plugin + `config/config.toml` |
| **Ask state** | A finished agent whose last reply asks you something (ends with a question, or `STATUS: needs-you: …`) turns orange `?`, and clears once you answer. Claude is read from its transcript, others from the screen | plugin |
| **ALL CAPS headers** | SPACES / AGENTS / GROUPED / + NEW / MENU | `patches/` (patched build) |
| **Workers** | `herdr-worker spawn` starts Claude/Codex in its own tab with a brief, plus `list`, `read`, `tell`, `stop`. Agents can call it, so workers start workers | `bin/herdr-worker`, `skills/herdr-worker` |
| **Keep spaces** | herdr deletes a space when its last tab closes; these close keys (and `exit`) leave a fresh `·` tab instead | `bin/herdr-keep-space`, `shell/zshrc.snippet` |
| **Spaces list** | `prefix+shift+s` recreates any missing space from `~/.config/herdr/spaces.txt` | `bin/herdr-spaces` |
| **Quiet hours** | Sounds off 22:00–08:00 | `bin/herdr-quiet-hours`, `launchd/` |
| **Community plugins** | easyjump, notes, dashboard, agent-nav, session-parker, smart-rename | `plugins/community.txt` |

## Install

```bash
git clone https://github.com/jordadew/corral && cd corral
./install.sh                 # scripts, plugins, config (only if you have none)
./install.sh --config        # replace your config.toml (backed up)
./install.sh --quiet-hours   # optional: mute sounds at night (macOS)
./install.sh --skill         # optional: teach Claude Code the herdr-worker CLI
```

Needs herdr ≥ 0.9, `jq`, `python3`. Scripts go to `~/.local/bin` as symlinks to this repo, so `git pull` updates them.
The config starts every tab in `~/AI`: change `new_cwd` and set `CORRAL_CWD` to your own folder.
Caps headers: `patches/README.md`. Theme: Rosé Pine. Sidebar width 32.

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
```

How it works: herdr colours whole sidebar cells by token. The plugin polls `agent.list` and writes per-pane tokens
(`$group`, `$gap`, `$mark`, `$t_<state>`); `config.toml` gives each token its row and colour. Agent colour rides on
an invisible run of zero-width spaces whose length the `$mark` rules map to a colour.

## Licence

MIT for this repo. herdr is Apache-2.0; the patch is a change to it. Sounds aren't included (`sounds/README.md`).
