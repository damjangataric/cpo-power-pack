# Logo

The logo is the most recognisable part of the brand and the easiest to misuse: wrong background, stretched, too small, or rebuilt from a screenshot. A logo *system* is a small set of files, each made for a situation.

## The four versions every brand needs
Use these names with the user. They are what designers call them, and the dashboard and the brand pack use the same ones.

| Version | What it is | Where it goes | In the pack |
|---|---|---|---|
| **Primary logo** | The full logo, the one to use when there is room | Website header, title slides, letterheads | the variant marked `primary` |
| **Secondary logo** | The same parts in the other arrangement: stacked if the primary is side by side, side by side if it is stacked | Where the primary doesn't fit: covers, posters, stories (or headers, the other way round) | `vertical` or `horizontal` |
| **Brandmark** | The symbol on its own | Profile pictures, app icons, watermarks | `symbol` |
| **Favicon** | The simplest version, still clear at 16px | Browser tabs and bookmarks only | `logo.favicon` |

Get these four first. The single-colour and negative versions come on top of them, for one-colour print and dark backgrounds. A brand whose logo is only its name may have no secondary logo or brandmark: say so, and don't invent one.

## The variation matrix
Every file is one entry in `logo.variants`, described by:

| Field | Values | Meaning |
|---|---|---|
| `layout` | `horizontal`, `vertical`, `symbol`, `wordmark` | Symbol (mark) beside the name, stacked above it, the symbol alone, the name alone |
| `colour` | `full`, `mono`, `negative` | Brand colours · one colour (stamps, embossing, single-colour print) · reversed for dark backgrounds |
| `background` | `light`, `dark`, `any` | The background it's made for. Check me verifies at least 3:1 against it |
| `minSize` | `{value, unit}` | Optional, per variant (the symbol's is usually much smaller) |

Plus `logo.favicon`, `logo.minSize` (for the primary), `logo.clearSpace` and `logo.misuse`.

## Depths
| Depth | Needs |
|---|---|
| 1 Defined | A primary logo |
| 2 Systematic | Negative version, single-colour version, symbol for small sizes, minimum size, clear space |
| 3 Enforced | Horizontal **and** vertical versions, favicon, 3+ misuse rules, every file passes check |

## Ask
- "Can you share every logo file you have? SVGs are best; brand books often come with a logo folder." Most brands already have the variations. Ask for them before generating anything.
- For each file, work out layout, colour and background yourself (look at it), and confirm in one table: "horizontal · full colour · for light backgrounds", and so on.
- "Smallest size it should appear at?" If unknown, propose 96px wide for a horizontal logo and 16px for a symbol.
- "How much empty space around it?" If unknown, propose "the height of the symbol on all sides".
- For depth 3: "What should people never do with it?" Offer common ones: stretch or squash, recolour outside the palette, add effects, place on busy photos without a backing, rotate, rebuild the wordmark in another font.

## Add files
```bash
python scripts/brand_edit.py logo <pack> logo.svg --layout horizontal --colour full --primary --min-size 96
python scripts/brand_edit.py logo <pack> logo-white.svg --layout horizontal --colour negative
python scripts/brand_edit.py logo <pack> mark.svg --layout symbol --colour full --min-size 16
python scripts/brand_edit.py set <pack> logo.clearSpace "Height of the symbol on all sides"
python scripts/brand_edit.py add <pack> logo.misuse "Don't stretch or squash"
```

## Generate what's missing (as proposals)
`scripts/logo_tools.py` makes variations from what exists. Every result is tagged `generated` and shown as a proposal on the dashboard and in the brand pack until the owner says yes (`brand_edit.py confirm` or accepting a draft).

| Missing | Command | Limits |
|---|---|---|
| Single colour | `logo_tools.py recolor <pack> --colour mono` | Flat SVGs only (no gradients, images, effects). Light shapes inside the logo (highlights, cut-outs) become the background colour |
| Negative | `logo_tools.py recolor <pack> --colour negative [--from symbol-full]` | Same. Run it for the symbol too, for small use on dark |
| Vertical / horizontal | `logo_tools.py lockup <pack> --symbol ID --wordmark ID --layout vertical` | **Only from separate symbol and wordmark files.** Proportions are a starting point; compare with the brand book |
| Favicon | `logo_tools.py favicon <pack>` | Uses the symbol on a small plate in the background colour, so it shows on light and dark tabs. With no symbol it uses a small logo (a file named mini, icon, mark…, or roughly square); with neither it stops and you ask for one. Writes SVG, ICO and 16–512px PNGs (PNGs need cairosvg or rsvg-convert) |

Show every generated file to the user. Render the dashboard: Logo variations shows the four versions with where each one goes (the favicon at 48, 32 and 16px), marks proposals, and offers a prompt for each missing one. The versions for dark and one-colour use are in the card below it.

## Never
- **Redraw or re-typeset** a logo or wordmark. If the brand has no vertical version and no separate symbol and wordmark files, say a designer should make one. Don't improvise a layout.
- Recolour a logo with gradients, photos or effects (the script refuses; don't work around it).
- Make a favicon from a full horizontal logo when the brand has a small version. Look for one first; if there is none, ask before using `--allow-full-logo`, and say it will be unreadable at 16px.

## Watch for
- **Live text in SVG** (`<text>`): the logo renders in whatever font the viewer has, and small text may be unreadable at the minimum size. Check me warns about both. Ask for outlined exports.
- Logos extracted from a PDF brand book are often low-resolution previews. Say so and ask for the source files.
