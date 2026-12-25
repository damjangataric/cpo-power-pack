#!/usr/bin/env python3
"""Generate subtle brand backgrounds for slides, documents, web and social posts, in every theme.

Each background is a scalable SVG master plus PNG renders at the requested sizes. The pattern is drawn in a brand
colour at low opacity over the theme's background colour, and the script refuses settings that would push body
text below 4.5:1 anywhere on the background (check me re-verifies this from the recorded colours).

Usage:
  python backgrounds.py <pack> --style solid|gradient|dots|grid|lines|symbol|waves [--themes light,dark]
                         [--sizes 1920x1080,1240x1754,1080x1080,1200x630] [--opacity 0.07] [--ink primary|accent|text]

Sizes: 1920x1080 slides and web (16:9) · 1240x1754 A4 portrait at 150 dpi · 1080x1080 square social · 1200x630 link previews.
PNG renders need cairosvg or rsvg-convert; without one, only the SVG masters are written.
"""
import argparse
import base64
import datetime as dt
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import (BrandError, blend, contrast, find_variant, load_pack, read_json, render_svg,  # noqa: E402
                      write_json)
from validate_brand import validate  # noqa: E402

DEFAULT_SIZES = "1920x1080,1240x1754,1080x1080,1200x630"
USE = {"1920x1080": "slides and web (16:9)", "1240x1754": "document covers (A4)", "1080x1080": "square social posts",
       "1200x630": "link previews and banners"}


def pattern(style, w, h, ink, opacity, symbol_uri=None):
    """SVG elements for the pattern layer. Unit = 1/60 of the short side, so density looks the same at every size."""
    u = min(w, h) / 60
    if style == "dots":
        step = u * 3.2
        return (f'<defs><pattern id="p" width="{step:.2f}" height="{step:.2f}" patternUnits="userSpaceOnUse">'
                f'<circle cx="{step / 2:.2f}" cy="{step / 2:.2f}" r="{u * 0.32:.2f}" fill="{ink}"/></pattern></defs>'
                f'<rect width="{w}" height="{h}" fill="url(#p)" opacity="{opacity}"/>')
    if style == "grid":
        step = u * 4
        return (f'<defs><pattern id="p" width="{step:.2f}" height="{step:.2f}" patternUnits="userSpaceOnUse">'
                f'<path d="M {step:.2f} 0 L 0 0 0 {step:.2f}" fill="none" stroke="{ink}" stroke-width="{max(1, u * 0.08):.2f}"/></pattern></defs>'
                f'<rect width="{w}" height="{h}" fill="url(#p)" opacity="{opacity}"/>')
    if style == "lines":
        step = u * 2.4
        return (f'<defs><pattern id="p" width="{step:.2f}" height="{step:.2f}" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">'
                f'<line x1="0" y1="0" x2="0" y2="{step:.2f}" stroke="{ink}" stroke-width="{max(1, u * 0.1):.2f}"/></pattern></defs>'
                f'<rect width="{w}" height="{h}" fill="url(#p)" opacity="{opacity}"/>')
    if style == "waves":
        paths = []
        gap = u * 3
        for i in range(int(h / gap) + 2):
            y0 = i * gap
            pts = " ".join(f"L {x:.1f} {y0 + math.sin(x / (u * 9) + i * 0.6) * u * 0.9:.1f}" for x in range(0, int(w) + 40, 40))
            paths.append(f'<path d="M 0 {y0:.1f} {pts}" fill="none" stroke="{ink}" stroke-width="{max(1, u * 0.08):.2f}"/>')
        return f'<g opacity="{opacity}">{"".join(paths)}</g>'
    if style == "solid":
        return ""
    if style == "gradient":
        return (f'<defs><radialGradient id="g" cx="0.85" cy="0.1" r="0.9"><stop offset="0" stop-color="{ink}" stop-opacity="{opacity}"/>'
                f'<stop offset="1" stop-color="{ink}" stop-opacity="0"/></radialGradient></defs>'
                f'<rect width="{w}" height="{h}" fill="url(#g)"/>')
    if style == "symbol":
        if not symbol_uri:
            raise SystemExit("style 'symbol' needs a symbol logo variant (layout symbol)")
        step = u * 9
        size = u * 3.2
        # One symbol in the centre of the tile, plus one centred on each corner: the four corner pieces join into
        # whole symbols across neighbouring tiles, so the pattern is seamless (no cut-off fragments).
        imgs = [((step - size) / 2, (step - size) / 2)] + [(cx - size / 2, cy - size / 2) for cx in (0, step) for cy in (0, step)]
        tiles = "".join(f'<image href="{symbol_uri}" x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}"/>' for x, y in imgs)
        return (f'<defs><pattern id="p" width="{step:.2f}" height="{step:.2f}" patternUnits="userSpaceOnUse" patternTransform="rotate(-12)">'
                f'{tiles}</pattern></defs>'
                f'<rect width="{w}" height="{h}" fill="url(#p)" opacity="{opacity}"/>')
    raise SystemExit(f"unknown style {style}")


def main():
    ap = argparse.ArgumentParser(description="Generate subtle brand backgrounds", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("pack")
    ap.add_argument("--style", required=True, choices=["solid", "gradient", "dots", "grid", "lines", "symbol", "waves"])
    ap.add_argument("--themes", help="comma list; default: every theme the brand has")
    ap.add_argument("--sizes", default=DEFAULT_SIZES)
    ap.add_argument("--opacity", type=float, default=0.07)
    ap.add_argument("--ink", default="primary", choices=["primary", "accent", "text"], help="colour role the pattern is drawn in")
    a = ap.parse_args()

    pack = load_pack(a.pack)
    themes = a.themes.split(",") if a.themes else list(pack.themes)
    sizes = [s.strip() for s in a.sizes.split(",") if s.strip()]
    def symbol_for(theme):
        """The symbol made for this theme's background (negative on dark), as a data URI plus its colours."""
        want_dark = theme == "dark"
        sym = (find_variant(pack, layout="symbol", colour="negative") if want_dark else None) \
            or find_variant(pack, layout="symbol", colour="full") or find_variant(pack, layout="symbol")
        if not sym:
            return None, []
        with open(pack.path(sym["file"]), "rb") as fh:
            raw = fh.read()
        cols = ["#" + c.upper() for c in re.findall(r"(?:fill|stroke)\s*[:=]\s*[\"']?\s*#([0-9A-Fa-f]{6})", raw.decode("utf-8", "ignore"))]
        return "data:image/svg+xml;base64," + base64.b64encode(raw).decode(), cols

    items, made, renderer = [], 0, None
    os.makedirs(pack.path("assets/backgrounds"), exist_ok=True)
    for theme in themes:
        try:
            base = pack.color("color.role.background", theme)
            ink = pack.color(f"color.role.{a.ink}", theme)
            text = pack.color("color.role.text", theme)
            muted = pack.color("color.role.text-muted", theme)
        except (BrandError, KeyError):
            raise SystemExit(f"theme '{theme}' needs colour roles first (brand_edit.py derive)")
        symbol_uri, sym_cols = symbol_for(theme) if a.style == "symbol" else (None, [])
        if a.style == "symbol" and sym_cols:
            # The pattern is drawn in the symbol's own colours: the worst one for text decides.
            ink = min(sym_cols, key=lambda c: min(contrast(text, blend(base, c, a.opacity)), contrast(muted, blend(base, c, a.opacity))))
        # Guarantee readability: lower the opacity until text and muted text keep 4.5:1 at the pattern's strongest point.
        op = a.opacity
        while op > 0.01 and min(contrast(text, blend(base, ink, op)), contrast(muted, blend(base, ink, op))) < 4.5:
            op = round(op - 0.01, 3)
        if op < a.opacity:
            print(f"{theme}: opacity lowered from {a.opacity} to {op} to keep text at 4.5:1")
        for size in sizes:
            w, h = (int(x) for x in size.split("x"))
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
                   f'<rect width="{w}" height="{h}" fill="{base}"/>{pattern(a.style, w, h, ink, op, symbol_uri)}</svg>\n')
            bid = f"{a.style}-{theme}-{size}"
            svg_rel = f"assets/backgrounds/{bid}.svg"
            with open(pack.path(svg_rel), "w", encoding="utf-8") as fh:
                fh.write(svg)
            png_rel = f"assets/backgrounds/{bid}.png"
            renderer = render_svg(svg, pack.path(png_rel), w, h)
            items.append({"id": bid, "file": png_rel if renderer else svg_rel, "svg": svg_rel, "theme": theme, "style": a.style,
                          "size": size, "use": USE.get(size, "general"), "colors": {"base": base, "ink": ink, "opacity": op},
                          "generated": f"backgrounds.py --style {a.style} on {dt.date.today().isoformat()}"})
            made += 1

    m = read_json(pack.path("brand.json"))
    bg = m.setdefault("backgrounds", {})
    keep = [b for b in bg.get("items", []) if not any(b["id"] == i["id"] for i in items)]
    bg["items"] = keep + items
    write_json(pack.path("brand.json"), m)
    errs, _ = validate(pack.root)
    for e in errs:
        print("ERROR", e)
    print(f"{made} background(s) in {', '.join(themes)}" + (f", PNGs rendered with {renderer}" if renderer else ", SVG only (no renderer)")
          + ". Proposals: show them to the user before keeping them.")


if __name__ == "__main__":
    main()
