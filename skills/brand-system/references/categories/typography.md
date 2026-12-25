# Typography

Every output contains text, so typography is part of Basic: without a defined font, Claude picks one and the output is off-brand from the first word.

## Depths
| Depth | Needs | Where |
|---|---|---|
| 1 Defined | A brand font with fallbacks | `font.family.*` (array: brand font first, generic family last) |
| 2 Systematic | Separate heading and body fonts, a type scale (5+ styles), font sources declared | `font.family.heading/body`, `typography.*`, `typography.fonts[]` in brand.json |
| 3 Enforced | Office substitutes for slides and documents; fonts pass check | `typography.substitutions.slides/documents` |

One font for everything is fine: set the same family for both `heading` and `body`.

## Ask
- "What font(s) does the brand use?" If they don't know, look at their website CSS, a PDF brand book (ingest reports embedded fonts) or an Office template (its theme names heading and body fonts).
- "Where does it come from: Google Fonts, Adobe Fonts, a bought licence, or a system font?" This decides whether outputs can load it. Fill `source` and `license`.
- For commercial or Adobe fonts: "Which widely installed font should stand in when it's not available, for example in a PowerPoint opened on another computer?" That is `typography.substitutions`.

## Commands
```bash
python scripts/brand_edit.py font <pack> heading "Fraunces" --kind serif --source google-fonts --license OFL-1.1
python scripts/brand_edit.py font <pack> body "Inter" --kind sans --source google-fonts --license OFL-1.1
python scripts/brand_edit.py scale <pack> --base 16 --ratio 1.25
python scripts/brand_edit.py set <pack> typography.substitutions.slides '{"Brand Sans": "Arial"}'
python scripts/brand_edit.py set <pack> typography.substitutions.documents '{"Brand Sans": "Arial"}'
```
`--kind` picks a sensible fallback stack. Pass `--fallback "A, B, sans-serif"` to choose your own.

## Choosing a substitute
Match the shape, not the name: similar width and x-height. Common pairs: geometric sans → Arial or Century Gothic; humanist sans → Calibri or Segoe UI; grotesk → Arial; transitional serif → Georgia; old-style serif → Garamond or Book Antiqua. Say it's an approximation.

## Watch for
- **Never bundle commercial font files** in a brand pack meant to be shared. Licences rarely allow it.
- Fonts from a PDF can be subset names (`ABCDEF+Brand-Bold`). Ingest strips that; confirm the family name with the user.
- Web artifacts can load Google fonts from `cdn.jsdelivr.net/npm/@fontsource/<family-slug>`. Other hosts may be blocked, so the fallback stack matters.
