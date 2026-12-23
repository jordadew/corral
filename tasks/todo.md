# corral — todo

## Current state
- Branch main · last session 2026-12-23 (every herdr build signed with one identity; screen recording re-granted and verified)

## Blocked
- None

## Next up
- [x] Link opens once after herdr restart (verified by Jordan 2026-12-05)
- [ ] Jordan quits + reopens Terminal so it loads the resized Nimbus (then `herdr` to reattach); check a live cloud row
- [ ] Once Nimbus is confirmed live: delete ~/AI/_review/font-backups/JetBrainsMonoHerdr-Regular.before-nimbus.ttf
- [ ] Jordan applies shikigami-core docs/patches/2026-12-09-orphan-watch-keep-space-groups.diff (orphan-watch keeps the daemon; b4f256c)
- [ ] After the next real worker spawn: daemon.log shows no deaths, new tab renders in its space at once
- [ ] Unsigned-herdr warning (groups.py `watch_signature`) starts when the space-groups daemon next restarts


## Backlog

## Completed
- [x] ? (ask) colour: Indigo #7f7cff locked, live config reloaded, README pictures redone
- [x] Cloud-marker variants A–F (d784e9d), G + G2 tinted cloud (6c5cfa0)
- [x] G2 locked: space-groups cloud mark (cloud token, tinted ☁, pulse), patches/cloud-glyph.py, config rules, README + docs/cloud.gif, losers in docs/removed.md
- [x] Glyph fix: Nimbus (Font Awesome cloud, 1.7 cells) at U+E1D1, alias U+E1D0; picked from real-Terminal screenshots (artifact "Cloud Glyph Pick"); live font patched; README pictures regenerated (200bb31)
- [x] Link double-open: patches/link-double-press.patch + test, build.sh applies it and swaps the binary safely; installed (188e575)
- [x] Nimbus resized: 1.4 cells, centred on the cell, on the baseline; same centre + ink weight as ❋ in real Terminal (31d3019)
- [x] Sidebar bare yellow dots: daemon logs failures + death, no self-exit while server lives, revives on pane.agent_detected (767b285)
- [x] Right-edge strip text: patches/narrow-strip.patch, installed 18-12, verified by Jordan (3af5cc9)
- [x] herdr re-asking for screen recording: bin/herdr-sign + build.sh, `herdr update` off (8326bd1); grant matches the certificate, verified 2026-12-23

## Session log
### Session — 2026-12-03
- G2 picked by Jordan; built in plugin + font; rendered from a real herdr (docs/shots/make.py cloud)
- Hoist side: mirror tab applied (shikigami-core 5f12f8d); real hoisted worker went pulsing → ✓ done in the live sidebar
- Live Terminal still draws the old font (missing-glyph box) until relaunched

### Session — 2026-12-03 (glyph)
- Jordan: live ☁ "looks more like a pill". Screenshotted 10 glyphs × 4 fonts in real Terminal.app → options artifact https://claude.ai/artifact/S6jwpksPTDAPdLojL8iPpb; Jordan picked Nimbus, kept his font
- Applied: cloud-glyph.py draws Nimbus at U+E1D1 (+E1D0 alias), groups.py uses E1D1, live font patched; verified in a fresh Terminal process
- Next: Jordan restarts Terminal

### Session — 2026-12-03 (glyph-align)
- Jordan: Nimbus "too large" and off the mark column. Measured real Terminal: 13 px wide, 3 px right of ❋. Five sizes rendered in real Terminal; 1.4× centred matched ❋ (centre, bottom row, ink). Live font patched, verified in a fresh Terminal process.
- Next: Jordan restarts Terminal.

### Session — 2026-12-03 (ask colour)
- Built docs/prototypes/ask-colour-prototype.html: today + 7 candidates, each a live-looking sidebar, normal + deuteranopia, OKLab distances to neighbours (712ce8a)
- Found: live cloud mark is agent-coloured, not lavender, so purple doesn't clash; pale lilac clashes with done/idle
- Next: Jordan picks; live plugin untouched
- Jordan locked Indigo #7f7cff: repo + live config ($t_ask), herdr reloaded, README text + states/ask/cloud pictures regenerated, sidebar.png recoloured

### Session — 2026-12-05 (link double-open)
- Cause: Terminal.app sends Ctrl+click as press, press, release; herdr opened the link per press (both `open` calls traced to the herdr client)
- Fix: herdr drops a second press on the same cell before release; test added; installed via build.sh; build.sh now swaps the binary (in-place cp got it killed, exit 137)
- Jordan verified live; README + install.sh now list the link fix

### Session — 2026-12-09 (sidebar dots)
- Symptom: new worker tabs as nameless yellow dots between space groups. Cause: space-groups daemon dead (no tokens on new panes); orphan-watch kills it every 20 min since 03-12 (ppid 1, Python, path under ~/AI/), and only a space switch revived it
- Fix: groups.py logs to daemon.log, catches SIGTERM to log it, exits only if the socket is gone; manifest revives on pane.agent_detected (767b285). orphan-watch KEEP patch in shikigami-core (b4f256c, not applied)
- Next: Jordan applies the patch

### Session — 2026-12-18 (right-edge strip)
- Symptom: old text in a thin strip right of herdr's border. Cause: Terminal.app keeps characters past the edge when the window narrows (rows read back up to 583 chars on 100 cols) and paints them into the leftover sub-cell strip
- Ruled out: scroll bars, window-grid geometry, ESC[2J/[3J. Scrolling every row off cleared it → client patch on narrowing resize; installed, widen+shrink check = rows exactly window width; Jordan confirmed
- Next: nothing open from this session

### Session — 2026-12-23 (signed builds)
- Cause: macOS grant pinned to an old ad-hoc build; every rebuild looked like a new app. Now signed by bin/herdr-sign; two builds in a row share one requirement
- Jordan re-granted; a real screen capture from a tab raised no prompt; calendar and microphone also allowed
- Next: nothing open beyond the daemon restart above
