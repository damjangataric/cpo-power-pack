# Colour

Colour is where off-brand output shows first. A system needs more than brand hex codes: it needs *roles* (what is background, what is text) so any output type can use the palette without guessing.

## Depths
| Depth | Needs | Tokens |
|---|---|---|
| 1 Defined | 1+ brand colour | `color.brand.*` |
| 2 Systematic | Neutral ramp (5+ steps), all 8 roles, a dark theme | `color.neutral.*`, `color.role.*`, `tokens.dark.json` |
| 3 Enforced | Contrast passes WCAG AA in every theme | (check me) |

The 8 roles: `background`, `surface`, `text`, `text-muted`, `primary`, `on-primary`, `accent`, `border`. Roles are aliases to brand or neutral colours, so changing a brand colour updates every role that uses it.

## Ask
- "What are your brand colours? Hex codes are best; RGB, CMYK or Pantone work too." Convert RGB exactly. CMYK and Pantone have no exact screen equivalent: convert CMYK as an estimate, mark it approximate, and ask whether they have the official hex. Never invent a Pantone conversion.
- "Which one is the main colour, and which is the accent?" Name tokens after the brand's own names when it has them (`night`, `signal`), otherwise `primary`, `secondary`, `accent`.
- "Is there anything the colours must never be used for?" Put the answer in the token `$description`.

## Derive, then confirm
From brand colours alone, `derive` builds the rest:
```bash
python scripts/brand_edit.py color <pack> primary "#1D3D8F" --desc "Main brand colour"
python scripts/brand_edit.py color <pack> accent "#F2A541" --desc "Highlights, max 10% of a layout"
python scripts/brand_edit.py derive <pack> --dark
```
It makes a neutral ramp tinted slightly toward the primary hue, picks roles that pass contrast, and, if the primary is too dark for dark backgrounds, adds a lighter partner (`<name>-light`). If an accent is too light for a light background, the light theme uses the primary instead, and the script says so.

Everything derived is a proposal. Show the swatches (render the dashboard) and say plainly what was derived, for example: "I made a 10-step warm grey ramp from your navy. Light theme: navy on off-white."

## Hand edits
Edit `tokens.json` directly only for things the commands don't cover, then run `validate_brand.py`. A colour token:
```json
"night": { "$type": "color", "$value": { "colorSpace": "srgb", "components": [0.0784, 0.1294, 0.2392], "hex": "#14213D" }, "$description": "Primary" }
```
A role is an alias: `"text": { "$type": "color", "$value": "{color.neutral.900}" }`. Dark-theme files contain only the roles that change.

## Watch for
- **Accent as body text.** A bright accent usually fails 4.5:1. Check me warns; the brand pack's apply notes then say "accent for highlights, never body text".
- **Too many brand colours.** More than 5–6 usually means a palette plus a data-viz palette mixed together. Ask which are core.
