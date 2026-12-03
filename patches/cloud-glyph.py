#!/usr/bin/env python3
"""Add a full-size cloud (U+E1D1, alias U+E1D0) to a monospace font, for space-groups' cloud-worker mark.

    python3 -m venv /tmp/ft && /tmp/ft/bin/pip install fonttools
    /tmp/ft/bin/python patches/cloud-glyph.py IN.ttf [OUT.ttf]    # OUT defaults to IN (backup IN.bak)

The mark is "Nimbus" (picked 03-12 from real Terminal screenshots, docs/prototypes/cloud-marker-prototype.html):
Font Awesome's cloud drawn 1.4 cells wide, centred on its cell and standing on the baseline, so it sits on
the same column as the ❋ / ✦ agent marks with the same ink weight (measured in real Terminal.app, 12 pt, 1x:
❋ is 7 px, Nimbus 11 px wide, both centred on px 24 of the row and ending on the same pixel row). At ~8 px
every one-cell cloud (the fallback ☁, Nerd Font clouds, the first corral glyph) blurs into a pill, so it
overhangs ~0.2 cell each side, as the ❋ marks do. The first Nimbus (1.7 cells, left-aligned) was too large
and sat 3 px right of the column (03-12).
Made for JetBrains Mono Herdr (herdr-radar's patched JetBrains Mono); works on any TrueType monospace font.
Then: `groups.py --cloud font` and re-register the font (see README).

Outline: Font Awesome 4.7 "cloud" (Dave Gandy, SIL OFL 1.1), as shipped in Nerd Fonts (nf-fa-cloud).
"""
import os, shutil, sys

from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont

# U+E1D1 = Nimbus. U+E1D0 held the first glyph (03-12, a pill at 8 px) and now aliases Nimbus; a running
# Terminal.app keeps its cached drawing of a codepoint it has drawn, so a new codepoint shows without a restart.
CODEPOINTS = (0xE1D1, 0xE1D0)
NAME = "corral.cloud"
# fa-cloud in a 1000-unit em, 600-wide cell (y up), spanning x 0..600, y 150..570.
CLOUD = ("M0 285Q0 329 26 363Q50 398 90 412V420Q90 482 134 526Q178 570 240 570Q282 570 316 550Q352 529 370 495"
         "Q394 510 420 510Q458 510 484 484Q510 458 510 420Q510 405 504 388Q546 380 572 346Q600 313 600 270"
         "Q600 221 564 185Q530 150 480 150H136Q80 150 40 190Q0 229 0 285Z")
# Scale K about the outline's centre (300, 360), then move that centre to (300, CY): centred on the cell,
# bottom on the baseline (y -4..584), like the marks beside it.
K, CY = 1.4, 290


def main(src, dst):
    font = TTFont(src)
    adv = font["hmtx"]["M"][0] if "M" in font.getGlyphOrder() else font["hhea"].advanceWidthMax
    sx, sy = adv / 600, font["head"].unitsPerEm / 1000
    pen = TTGlyphPen(None)
    parse_path(CLOUD, TransformPen(pen, (K * sx, 0, 0, K * sy, (300 - 300 * K) * sx, (CY - 360 * K) * sy)))
    glyph = pen.glyph()
    if NAME not in font.getGlyphOrder():
        font.setGlyphOrder(font.getGlyphOrder() + [NAME])
    font["glyf"][NAME] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][NAME] = (adv, glyph.xMin)
    for table in font["cmap"].tables:
        if table.isUnicode():
            for cp in CODEPOINTS:
                table.cmap[cp] = NAME
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    if dst == src:
        shutil.copy2(src, src + ".bak")
    font.save(dst)
    print(f"added {NAME} at " + ", ".join(f"U+{cp:04X}" for cp in CODEPOINTS) + f" to {dst}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1])
