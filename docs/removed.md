# Removed

## 2026-12-03 — cloud-marker variants A–F, G, D-vs-G2 compare, glyph switcher
- What: the losing sidebar designs for cloud workers in `docs/prototypes/cloud-marker-prototype.html` (A cloud mark, B lavender agent, C trailing cloud, D cloud shelf, E cloud space, F header count, G small tinted cloud), the D vs G2 compare, the ☁/◌/◎ glyph switcher and the "what a cloud entry is" cards.
- Why: G2 (tinted cloud, full-size glyph) picked and built (`plugins/space-groups`, `patches/cloud-glyph.py`).
- Last at: a09093e
- Restore: `git show a09093e:docs/prototypes/cloud-marker-prototype.html > docs/prototypes/cloud-marker-prototype.html`

## 2026-12-03 — ask-colour candidates Violet, Lilac, Azure, Mint + deuteranopia views
- What: four of the seven `?` colour candidates in `docs/prototypes/ask-colour-prototype.html`, the deuteranopia sidebar per candidate, its distance line and the lavender note.
- Why: Jordan shortlisted Orange (today), Orchid, Fuchsia, Indigo, side by side; doesn't need the colour-blind view.
- Last at: 712ce8a
- Restore: `git show 712ce8a:docs/prototypes/ask-colour-prototype.html > docs/prototypes/ask-colour-prototype.html`

## 2026-12-03 — ask-colour shortlist losers: Orange, Orchid, Fuchsia
- What: the three non-picked sidebars on `docs/prototypes/ask-colour-prototype.html` (Orange was the live colour).
- Why: Jordan locked Indigo `#7f7cff`; now live in `config/config.toml` `$t_ask`.
- Last at: 654eaa6
- Restore: `git show 654eaa6:docs/prototypes/ask-colour-prototype.html > docs/prototypes/ask-colour-prototype.html`
