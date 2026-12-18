# ALL CAPS sidebar headers

herdr's sidebar words (spaces, agents, + new, menu, grouped, «) are hardcoded, so the caps look needs a patched build.
`header-caps.patch` changes 4 client files (`src/client/shell*`) and adds `header_style.rs`, made on herdr commit
`ee5bfb5` (0.9.5). Variant 1 (ALL CAPS) is the default; `HERDR_HEADER_VARIANT=0..5` picks others
(0 stock, 2 tracked caps, 3 ◆ Title, 4 small caps, 5 inverted).

```bash
ZIG=/path/to/zig-0.16.0/zig ./build.sh
```

- Zig must be 0.16.0 exactly (Homebrew ships newer, which fails).
- The sidebar is client-rendered: after swapping the binary, detach (`prefix+ctrl+q`) and run `herdr` again on every
  device. Client and server speak the same protocol, so the server keeps running and no tab dies.
- `herdr update` undoes it: re-run `build.sh` (set `REF=` to the new version's tag and fix any conflict).

# Link double-open fix

macOS Terminal.app reports one Ctrl+click as two identical presses and one release, so herdr opened every Ctrl+clicked
link twice. `link-double-press.patch` drops a second press on the same cell before its release (with a test,
`duplicate_ctrl_press_from_terminal_app_activates_link_once`). `build.sh` applies it after `header-caps.patch`.

# Right-edge strip fix

When a Terminal.app window narrows, Terminal keeps each row's characters past the new right edge and paints them into
the strip narrower than one cell at the window edge (Rectangle widths rarely divide evenly into cells), so old text
showed beside herdr's border. `narrow-strip.patch` makes the client scroll every row off on a narrowing resize; the
forced repaint then redraws the frame on fresh rows at the new width. `build.sh` applies it after the link fix.

# Cloud glyph

`cloud-glyph.py` adds Nimbus, a 1.4-cell-wide cloud centred on its cell, at U+E1D1 (alias U+E1D0, the first glyph) to a TrueType font,
for the cloud-worker mark: at 12 pt any one-cell cloud, the fallback ☁ included, blurs into a pill. Made for JetBrains Mono Herdr; any monospace TTF works.

```bash
python3 -m venv /tmp/ft && /tmp/ft/bin/pip install fonttools
/tmp/ft/bin/python cloud-glyph.py ~/Library/Fonts/YourFont.ttf     # keeps YourFont.ttf.bak beside it: move it out of Fonts
python3 ../plugins/space-groups/groups.py --cloud font
```

A running Terminal.app keeps the font it loaded (re-registering it isn't enough, and a fallback font isn't consulted):
quit and reopen it, then `herdr` to reattach. The herdr server and every tab keep running. Redo it whenever the font is
replaced.
