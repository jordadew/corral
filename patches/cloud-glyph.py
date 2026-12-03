#!/usr/bin/env python3
"""Add a full-cell cloud (U+E1D0) to a monospace font, for space-groups' cloud-worker mark.

    python3 -m venv /tmp/ft && /tmp/ft/bin/pip install fonttools
    /tmp/ft/bin/python patches/cloud-glyph.py IN.ttf [OUT.ttf]    # OUT defaults to IN (backup IN.bak)

The fallback ☁ (U+2601) a terminal borrows from another font draws as a small low hump; this one fills
the cell like the ❋ ❀ marks beside it. Made for JetBrains Mono Herdr (herdr-radar's patched JetBrains Mono),
works on any TrueType monospace font. Then: `groups.py --cloud font` and re-register the font (see README).
"""
import math, os, shutil, sys

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

CODEPOINT = 0xE1D0
NAME = "corral.cloud"
# Circles (cx, cy, r) plus a base slab, in units of a 1000-unit em and a 600-wide cell; scaled to the font.
CIRCLES = [(112, 252, 112), (488, 252, 112), (190, 372, 128), (340, 410, 190)]
SLAB = (112, 140, 488, 364)  # x0, y0, x1, y1
# Grown about the cell centre so it stands as tall as ❋ ❀ (which overhang their cell too).
GROW, CX, CY = 1.22, 300, 370


def circle(pen, cx, cy, r, n=8):
    """Clockwise (TrueType outer contour) circle from n quadratic segments."""
    step = 2 * math.pi / n
    k = r / math.cos(step / 2)
    pts = []
    for i in range(n):
        a = math.pi / 2 - i * step
        pts.append(("on", cx + r * math.cos(a), cy + r * math.sin(a)))
        b = a - step / 2
        pts.append(("off", cx + k * math.cos(b), cy + k * math.sin(b)))
    pen.moveTo((round(pts[0][1]), round(pts[0][2])))
    for i in range(0, len(pts), 2):
        off, on = pts[i + 1], pts[(i + 2) % len(pts)]
        pen.qCurveTo((round(off[1]), round(off[2])), (round(on[1]), round(on[2])))
    pen.closePath()


def rect(pen, x0, y0, x1, y1):
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()


def main(src, dst):
    font = TTFont(src)
    adv = font["hmtx"]["M"][0] if "M" in font.getGlyphOrder() else font["hhea"].advanceWidthMax
    s = font["head"].unitsPerEm / 1000 * adv / 600
    gx = lambda x: (CX + (x - CX) * GROW) * s
    gy = lambda y: (CY + (y - CY) * GROW) * s
    pen = TTGlyphPen(None)
    for cx, cy, r in CIRCLES:
        circle(pen, gx(cx), gy(cy), r * GROW * s)
    x0, y0, x1, y1 = SLAB
    rect(pen, round(gx(x0)), round(gy(y0)), round(gx(x1)), round(gy(y1)))
    glyph = pen.glyph()
    glyph.flags[0] |= 0x40  # OVERLAP_SIMPLE: contours overlap by design
    if NAME not in font.getGlyphOrder():
        font.setGlyphOrder(font.getGlyphOrder() + [NAME])
    font["glyf"][NAME] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][NAME] = (adv, glyph.xMin)
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap[CODEPOINT] = NAME
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    if dst == src:
        shutil.copy2(src, src + ".bak")
    font.save(dst)
    print(f"added U+{CODEPOINT:04X} {NAME} to {dst}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1])
