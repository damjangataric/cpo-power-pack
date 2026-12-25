# Capturing a brand from uploaded material

Most people already have *something*: a PDF brand book, a logo file, a PowerPoint template, a website. Start there, because it's faster for them than answering questions, and their material is the source of truth.

## 1. Extract
```bash
python scripts/ingest.py brand-guidelines.pdf logo.svg template.potx screenshot.png -o candidates.json --images extracted/
```
Supported:

| File | What it gives |
|---|---|
| PDF brand guidelines | HEX / RGB / CMYK values with nearby labels ("Deep Sea #0A3D62"), Pantone mentions, fonts named in text and fonts embedded in the PDF, lines about tone of voice, embedded images (with `--images`) |
| SVG logo | Fill and stroke colours, fonts used, whether text is live (not outlined) |
| PNG / JPG | Dominant colours by share. Approximate: compression and anti-aliasing shift colours |
| .pptx / .potx / .docx / .dotx / .xlsx | The Office theme: the official colour scheme (dk1, lt1, accent1–6) and heading/body fonts. Usually the most reliable source after a brand book |
| .md / .txt / .html / .css | Colours and font names in text |

For a website, fetch the page and read its CSS for `--color-*` variables, `font-family` and logo files. Then treat what you find like any other candidate.

**Also look with your own eyes.** Scripts miss things: colour tables drawn as images, a "don't" page full of logo misuse examples, voice guidance phrased loosely. If the PDF skill or page rendering is available, view the key pages (colour, typography, logo, voice) and read them.

## 2. Confirm in one compact summary
Show candidates grouped by category, with the source next to each, and ask for one confirmation round. For example:

> **Found in your brand book and template**
> Colours: Deep Sea `#0A3D62` (brand book + logo), Coral `#FF6F59` (brand book), Sand `≈#F4E1C3` (converted from CMYK, approximate)
> Fonts: Montserrat (headings), Source Serif (body)
> Logo: logo.svg (vector, good)
> Voice: "We sound like a calm captain: clear, steady and kind"
> Pantone 2955 C is mentioned but has no exact screen value. Do you have the hex?
>
> Shall I use these? Tell me anything to change.

Rules that keep the system trustworthy:
- **Never apply a candidate without a yes.** Extraction is lossy, and a wrong value saved into a design system gets copied into everything.
- Mark approximate values (CMYK, raster) as approximate. Ask for official values; don't invent Pantone conversions.
- Drop obvious noise: default Office theme colours (ingest skips the stock "Office" scheme), black and white unless the brand calls them out, image colours under a few percent.
- If two sources disagree (the brand book says `#0A3D62`, the logo file has `#0B3E63`), show both and ask. Brand books are usually right; files drift.

## 3. Save and record the source
Apply confirmed values with `brand_edit.py`, then record where they came from:
```bash
python scripts/brand_edit.py add <pack> sources '{"type": "brand-guidelines", "file": "brand-guidelines.pdf", "date": "2026-12-12"}'
python scripts/brand_edit.py log <pack> "Captured colours, fonts and logo from brand guidelines" --bump minor
```
Copy each logo file into the pack with `brand_edit.py logo <pack> <file> --layout … --colour …` (see `categories/logo.md` for the variation matrix). **Small logos count as `symbol`:** a file named mini, icon, mark, glyph, monogram, avatar or favicon, or a roughly square mark without the name, is the brand's small logo. Register it with `--layout symbol` (ask if unsure). It is what favicons, app icons and small spaces need, and missing it was a real failure in testing. Don't copy the whole brand book in: it may be confidential, and the pack only needs the decisions.
