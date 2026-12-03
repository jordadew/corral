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

# Cloud glyph

`cloud-glyph.py` adds a full-cell cloud at U+E1D0 to a TrueType font, for the cloud-worker mark (the fallback ☁ is
a small low hump). Made for JetBrains Mono Herdr; any monospace TTF works.

```bash
python3 -m venv /tmp/ft && /tmp/ft/bin/pip install fonttools
/tmp/ft/bin/python cloud-glyph.py ~/Library/Fonts/YourFont.ttf     # keeps YourFont.ttf.bak beside it: move it out of Fonts
python3 ../plugins/space-groups/groups.py --cloud font
```

macOS may not pick up the changed file until it's re-registered (CoreText `CTFontManagerRegisterFontsForURL`) or
the terminal restarts. Redo it whenever the font is replaced.
