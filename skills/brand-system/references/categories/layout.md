# Layout & spacing

Spacing is what makes outputs feel designed rather than assembled: consistent gaps, aligned edges, the same corner radius everywhere.

## Depths
| Depth | Needs | Where |
|---|---|---|
| 1 Defined | A base spacing unit | `spacing.base` |
| 2 Systematic | Spacing scale (5+ steps), corner radius (2+) | `spacing.*`, `radius.*` |
| 3 Enforced | Grids for web, slides and documents; spacing on the grid | `layout.grids.web/slides/documents` |

## Ask
- "Does the brand feel airy or dense?" Airy → base 8; compact → base 4.
- "Sharp corners or rounded?" Sharp: radius 0 / 2 / 4. Soft: 4 / 8 / 16. Pill-shaped buttons: add a large radius like 999.
- For grids: propose web 12 columns, 24px gutter; slides 12 columns, 64px margins on 1920×1080; documents one column, 25mm margins. Confirm or adjust.

## Commands
```bash
python scripts/brand_edit.py spacing <pack> --base 8
python scripts/brand_edit.py radius <pack> 4 8 16
python scripts/brand_edit.py set <pack> layout.grids.web '{"columns": 12, "gutter": "24px", "margin": "auto, max 1200px"}'
python scripts/brand_edit.py set <pack> layout.grids.slides '{"columns": 12, "margin": "64px", "notes": "1920x1080"}'
python scripts/brand_edit.py set <pack> layout.grids.documents '{"columns": 1, "margin": "25mm"}'
```

If the brand has no opinion, these defaults are a fine proposal. Say they're defaults.
