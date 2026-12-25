# Imagery

How photos and illustrations should look. Claude doesn't generate photographs, but it chooses, describes, crops and frames images, and makes illustrations in SVG or code, so it needs to know the style.

## Depths
| Depth | Needs | Manifest fields |
|---|---|---|
| 1 Defined | A short style description | `imagery.style` |
| 2 Systematic | 3+ example images, 2+ things to avoid | `imagery.examples[]` (files in `assets/imagery/`), `imagery.avoid[]` |

## Ask
- "Photography, illustration or both? What do they look like?" Prompt with axes: warm / cool light, people / product / place, candid / staged, colour / black and white, flat / detailed illustration.
- "Can you share 3 images that feel right?" Copy them into `assets/imagery/`.
- "What should images never look like?" Common answers: generic stock handshakes, heavy filters, clip art, AI-looking faces.

## Commands
```bash
python scripts/brand_edit.py set <pack> imagery.style "Natural light, close-up hands and products, warm tones, no posed smiles"
mkdir -p <pack>/assets/imagery && cp photo1.jpg <pack>/assets/imagery/
python scripts/brand_edit.py add <pack> imagery.examples "assets/imagery/photo1.jpg"
python scripts/brand_edit.py add <pack> imagery.avoid "Generic office stock photos"
```

Only add images the user owns or is licensed to use. A brand pack gets shared.
