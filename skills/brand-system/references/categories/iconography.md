# Iconography

Icons go off-brand quietly: a filled icon next to line icons, three stroke widths on one slide, emoji standing in for icons.

## Depths
| Depth | Needs | Manifest fields |
|---|---|---|
| 1 Defined | Icon style | `iconography.style` (line, fill, duotone, mixed); `strokeWidth` if line |
| 2 Systematic | An icon set and standard sizes | `iconography.source` (library or folder), `iconography.sizes[]` |
| 3 Enforced | 3+ usage rules; rules pass check | `iconography.rules[]` |

## Ask
- "Do your icons look outlined (line) or solid (filled)?" If they have examples, look at them.
- "Do you use an icon library?" Good open defaults by style: Lucide or Tabler (line), Phosphor (line, fill, duotone), Material Symbols (line or fill). If they have their own, store the folder path in the pack's `assets/icons/` and set `source.type` to `folder`.
- "What sizes do icons appear at?" Propose 16, 20, 24 for UI and 32, 48 for slides.

## Commands
```bash
python scripts/brand_edit.py set <pack> iconography.style line
python scripts/brand_edit.py set <pack> iconography.strokeWidth '{"value": 1.5, "unit": "px"}'
python scripts/brand_edit.py set <pack> iconography.source '{"type": "library", "name": "Lucide", "url": "https://lucide.dev"}'
python scripts/brand_edit.py set <pack> iconography.sizes '[16, 20, 24, 32]'
python scripts/brand_edit.py add <pack> iconography.rules "Icons take text or primary colour, never accent"
```

## Rule ideas to offer
- One style per output; never mix line and filled.
- Icons use `text` or `primary`; `accent` only for status.
- Icons sit with a label; no icon-only meaning except universal ones (close, search, menu).
- No emoji as icons in formal outputs.
