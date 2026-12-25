#!/usr/bin/env python3
"""Make logo variations from the files a brand already has. Everything this writes is a PROPOSAL: show it to the
user and keep it only after a yes (each new variant is tagged `generated` in brand.json until then).

  recolor <pack> --colour mono|negative [--from ID] [--ink #HEX]
      Single-colour or negative version of a FLAT logo (solid fills, no gradients or embedded images).
      Dark shapes become the ink colour; light shapes (cut-outs such as a highlight line) become the colour of
      the background the version is made for, so cut-outs stay visible.
  lockup <pack> --symbol ID --wordmark ID --layout horizontal|vertical [--gap 0.25] [--symbol-scale 1.0]
      Assemble a horizontal or vertical lockup from separate symbol and wordmark files. Never redraws either part.
  favicon <pack> [--from ID] [--no-plate] [--allow-full-logo]
      Source, in order: a symbol variant, then a small logo (a variant named mini/icon/mark/glyph/... or roughly
      square), else it stops and asks for one. It never shrinks the full logo unless --allow-full-logo is given.
      favicon.svg plus 16/32/48 ICO and 180/192/512 PNG (PNG/ICO need cairosvg or rsvg-convert, and Pillow).
      By default the symbol sits on a rounded plate in the brand background colour, so it shows on light and dark tabs.

Usage examples:
  python logo_tools.py recolor my-brand --colour negative
  python logo_tools.py lockup my-brand --symbol symbol-full --wordmark wordmark-full --layout vertical
  python logo_tools.py favicon my-brand
"""
import argparse
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import (BrandError, contrast, find_variant, load_pack, luminance, primary_logo,  # noqa: E402
                      read_json, render_svg, write_json)
from validate_brand import validate  # noqa: E402

COLOUR_RE = re.compile(r"((?:fill|stroke|stop-color)\s*[:=]\s*[\"']?\s*)(#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b)")


def full_hex(h):
    h = h.upper()
    return "#" + "".join(c * 2 for c in h[1:]) if len(h) == 4 else h


def variant_by_id(pack, vid):
    for v in (pack.m("logo") or {}).get("variants", []):
        if v["id"] == vid:
            return v
    sys.exit(f"no logo variant with id '{vid}'")


def read_svg(pack, v):
    if not v["file"].lower().endswith(".svg"):
        sys.exit(f"'{v['id']}' is not an SVG; recolouring and lockups need vector files. Ask for an SVG export.")
    with open(pack.path(v["file"]), encoding="utf-8") as fh:
        return fh.read()


def role(pack, name, theme, fallback):
    try:
        return pack.color(f"color.role.{name}", theme)
    except (BrandError, KeyError):
        return fallback


def add_variant(pack, entry, svg_text):
    os.makedirs(pack.path("assets/logo"), exist_ok=True)
    with open(pack.path(entry["file"]), "w", encoding="utf-8") as fh:
        fh.write(svg_text)
    m = read_json(pack.path("brand.json"))
    logo = m.setdefault("logo", {})
    logo["variants"] = [v for v in logo.get("variants", []) if v["id"] != entry["id"]] + [entry]
    write_json(pack.path("brand.json"), m)
    errs, _ = validate(pack.root)
    for e in errs:
        print("ERROR", e)
    print(f"wrote {entry['file']} (variant '{entry['id']}', proposal: show it to the user)")


def svg_inner(svg):
    """Children and viewBox of the outermost <svg>."""
    open_tag = re.search(r"<svg\b[^>]*>", svg, re.S)
    vb = re.search(r'viewBox="([^"]+)"', open_tag.group(0))
    if not vb:
        w = re.search(r'\bwidth="([\d.]+)', open_tag.group(0))
        h = re.search(r'\bheight="([\d.]+)', open_tag.group(0))
        if not (w and h):
            sys.exit("SVG has no viewBox or width/height")
        box = [0, 0, float(w.group(1)), float(h.group(1))]
    else:
        box = [float(x) for x in re.split(r"[\s,]+", vb.group(1).strip())]
    inner = svg[open_tag.end():svg.rfind("</svg>")]
    inner = re.sub(r"<title>.*?</title>", "", inner, flags=re.S)
    return inner, box


# ------------------------------------------------------------------ recolor

def overlay_colours(svg):
    """Colours whose shapes sit on top of another coloured shape of the logo. None if no renderer is available."""
    import tempfile
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return None
    colours = sorted({full_hex(h) for _, h in COLOUR_RE.findall(svg)})
    if len(colours) < 2:
        return set()
    tmp = tempfile.mkdtemp()
    full_png = os.path.join(tmp, "full.png")
    if not render_svg(svg, full_png, 240):
        return None
    full = Image.open(full_png).convert("RGBA")
    result = set()
    for c in colours:
        without = COLOUR_RE.sub(lambda mt: mt.group(1) + ("none" if full_hex(mt.group(2)) == c else mt.group(2)), svg)
        wp = os.path.join(tmp, "without.png")
        render_svg(without, wp, 240)
        w = Image.open(wp).convert("RGBA").resize(full.size)
        diff = ImageChops.difference(full, w).convert("L").point(lambda v: 255 if v > 40 else 0)
        # Where this colour is visible, is something else of the logo underneath?
        px = diff.get_flattened_data() if hasattr(diff, "get_flattened_data") else diff.getdata()
        mask_px = [i for i, v in enumerate(px) if v]
        if not mask_px:
            continue
        a_ch = w.getchannel("A")
        alpha = list(a_ch.get_flattened_data() if hasattr(a_ch, "get_flattened_data") else a_ch.getdata())
        under = sum(1 for i in mask_px if alpha[i] > 200)
        if under / len(mask_px) > 0.6:
            result.add(c)
    return result


def cmd_recolor(a):
    pack = load_pack(a.pack)
    src = variant_by_id(pack, a.source) if a.source else primary_logo(pack)
    if not src:
        sys.exit("no logo yet: add the primary logo first")
    svg = read_svg(pack, src)
    if re.search(r"<(linearGradient|radialGradient|image|pattern|filter)\b", svg):
        sys.exit(f"'{src['id']}' uses gradients, images or effects, so a mechanical recolour would distort it. "
                 "Ask the brand owner (or their designer) for single-colour and negative exports.")
    themes = list(pack.themes)
    light_bg = role(pack, "background", themes[0], "#FFFFFF")
    dark_bg = role(pack, "background", "dark", "#111111") if "dark" in themes else "#111111"
    if a.colour == "mono":
        ink = a.ink or role(pack, "primary", themes[0], "#111111")
        if contrast(ink, light_bg) < 3:
            ink = role(pack, "text", themes[0], "#111111")
        cut = light_bg
        background = "light"
    else:
        # Prefer a colour from the brand palette (the dark theme's text colour); pure white only if nothing passes 4.5:1.
        candidates = [role(pack, "text", "dark", None), role(pack, "on-primary", themes[0], None)]
        ink = a.ink or next((c for c in candidates if c and contrast(c, dark_bg) >= 4.5), "#FFFFFF")
        cut = dark_bg
        background = "dark"
    # Colours drawn ON TOP of another part of the logo (a highlight line, a wave across a circle) become cut-outs;
    # everything else becomes ink. Found by rendering; without a renderer, light colours are treated as cut-outs.
    overlays = overlay_colours(svg)
    mapping = {}
    for _, h in COLOUR_RE.findall(svg):
        h = full_hex(h)
        if overlays is None:
            mapping[h] = cut if luminance(h) > 0.6 else ink
        else:
            mapping[h] = cut if h in overlays else ink
    if overlays is None:
        print("NOTE: no SVG renderer, so cut-outs were guessed from lightness. Check the result carefully.")
    out = COLOUR_RE.sub(lambda mt: mt.group(1) + mapping[full_hex(mt.group(2))], svg)
    if re.search(r"<(path|rect|circle|ellipse|polygon|text)\b(?![^>]*\bfill=)(?![^>]*style=\"[^\"]*fill)", out):
        # Shapes with no fill default to black: give the root a default fill so nothing stays black.
        out = re.sub(r"<svg\b", f'<svg fill="{ink}"', out, count=1)
    vid = f"{src['layout']}-{a.colour}"
    add_variant(pack, {"id": vid, "file": f"assets/logo/{vid}.svg", "layout": src["layout"], "colour": a.colour,
                       "background": background, "generated": f"recoloured from '{src['id']}' on {dt.date.today().isoformat()}"}, out)
    print(f"ink {ink}, cut-outs {cut}. Cut-outs are filled with the {background} background colour; "
          "on other backgrounds the logo needs a true cut-out file from a designer.")


# ------------------------------------------------------------------ lockup

def cmd_lockup(a):
    pack = load_pack(a.pack)
    sym, word = variant_by_id(pack, a.symbol), variant_by_id(pack, a.wordmark)
    if sym["layout"] != "symbol" or word["layout"] != "wordmark":
        sys.exit("--symbol must be a symbol variant and --wordmark a wordmark variant")
    s_in, s_box = svg_inner(read_svg(pack, sym))
    w_in, w_box = svg_inner(read_svg(pack, word))
    sw, sh, ww, wh = s_box[2], s_box[3], w_box[2], w_box[3]
    if a.layout == "horizontal":
        h = wh * a.symbol_scale                       # symbol as tall as the wordmark (× scale)
        s_w = sw * h / sh
        gap = h * a.gap
        W, H = s_w + gap + ww, max(h, wh)
        parts = [(s_in, s_box, 0, (H - h) / 2, s_w, h), (w_in, w_box, s_w + gap, (H - wh) / 2, ww, wh)]
    else:
        s_w = ww * 0.45 * a.symbol_scale              # symbol about half the wordmark width (× scale)
        h = sh * s_w / sw
        gap = h * a.gap
        W, H = max(s_w, ww), h + gap + wh
        parts = [(s_in, s_box, (W - s_w) / 2, 0, s_w, h), (w_in, w_box, (W - ww) / 2, h + gap, ww, wh)]
    body = "".join(f'<svg x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{hh:.2f}" viewBox="{" ".join(f"{v:g}" for v in box)}">{inner}</svg>'
                   for inner, box, x, y, w, hh in parts)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.2f} {H:.2f}" role="img" aria-label="{pack.name}">'
           f'<title>{pack.name} ({a.layout} lockup)</title>{body}</svg>\n')
    colour = word["colour"]
    vid = f"{a.layout}-{colour}"
    add_variant(pack, {"id": vid, "file": f"assets/logo/{vid}.svg", "layout": a.layout, "colour": colour,
                       "background": word.get("background", "light"),
                       "generated": f"assembled from '{sym['id']}' + '{word['id']}' on {dt.date.today().isoformat()}"}, svg)
    print("Proportions and spacing are a starting point. Ask the user to compare with any lockup in their brand book.")


# ------------------------------------------------------------------ favicon

SMALL_LOGO_NAME = re.compile(r"(mini|icon|mark|symbol|favicon|avatar|small|glyph|monogram|emblem|badge)", re.I)


def small_logo_candidate(pack):
    """A non-symbol variant that looks like a small logo: named like one, or roughly square."""
    best = None
    for v in (pack.m("logo") or {}).get("variants", []):
        if v.get("layout") == "symbol" or not v["file"].lower().endswith(".svg"):
            continue
        named = bool(SMALL_LOGO_NAME.search(v["id"] + " " + os.path.basename(v["file"])))
        try:
            _, box = svg_inner(read_svg(pack, v))
            square = 0.8 <= box[2] / box[3] <= 1.25
        except (SystemExit, ZeroDivisionError, OSError):
            square = False
        if named or square:
            score = (named, square, v.get("colour") == "full")
            if best is None or score > best[0]:
                best = (score, v)
    return best[1] if best else None


def cmd_favicon(a):
    pack = load_pack(a.pack)
    if a.source:
        src = variant_by_id(pack, a.source)
    else:
        src = find_variant(pack, layout="symbol", colour="full") or find_variant(pack, layout="symbol")
        if not src:
            src = small_logo_candidate(pack)
            if src:
                print(f"Using '{src['id']}' as the small logo. If that's right, register it as layout 'symbol' "
                      f"(brand_edit.py logo ... --layout symbol) so other tools find it too.")
        if not src and a.allow_full_logo:
            src = primary_logo(pack)
        if not src:
            sys.exit("No symbol or small logo found, so no favicon was made. A full logo is unreadable at 16px.\n"
                     "Ask the user for their small logo (icon, mark, mini version) and add it with "
                     "brand_edit.py logo <pack> <file> --layout symbol --colour full. "
                     "Only if they have none and still want one: --allow-full-logo.")
    if src["layout"] != "symbol" and src is primary_logo(pack):
        print("WARNING: the favicon uses the full logo (--allow-full-logo). It will be hard to read at 16px.")
    inner, box = svg_inner(read_svg(pack, src))
    themes = list(pack.themes)
    plate = role(pack, "background", themes[0], "#FFFFFF")
    size = 64
    pad = 0 if a.no_plate else size * 0.12
    w, h = box[2], box[3]
    scale = (size - 2 * pad) / max(w, h)
    x, y = (size - w * scale) / 2, (size - h * scale) / 2
    plate_el = "" if a.no_plate else f'<rect width="{size}" height="{size}" rx="{size * 0.22:.1f}" fill="{plate}"/>'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}">{plate_el}'
           f'<svg x="{x:.2f}" y="{y:.2f}" width="{w * scale:.2f}" height="{h * scale:.2f}" viewBox="{" ".join(f"{v:g}" for v in box)}">{inner}</svg></svg>\n')
    d = pack.path("assets/favicon")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "favicon.svg"), "w", encoding="utf-8") as fh:
        fh.write(svg)
    fav = {"svg": "assets/favicon/favicon.svg", "source": src["id"]}
    full_bleed = svg.replace(f'rx="{size * 0.22:.1f}"', 'rx="0"') if not a.no_plate else \
        svg.replace(f'viewBox="0 0 {size} {size}">', f'viewBox="0 0 {size} {size}"><rect width="{size}" height="{size}" fill="{plate}"/>', 1)
    pngs, renderer = {}, None
    for px, name in [(16, "favicon-16.png"), (32, "favicon-32.png"), (48, "favicon-48.png"),
                     (180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png")]:
        # iOS fills transparent pixels with black and applies its own rounding: the touch icon must be square and opaque.
        renderer = render_svg(full_bleed if name == "apple-touch-icon.png" else svg, os.path.join(d, name), px, px)
        if not renderer:
            break
        pngs[str(px)] = f"assets/favicon/{name}"
    if pngs:
        fav["png"] = pngs
        try:
            from PIL import Image
            img = Image.open(os.path.join(d, "icon-512.png"))
            img.save(os.path.join(d, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
            fav["ico"] = "assets/favicon/favicon.ico"
        except ImportError:
            print("Pillow not installed: no favicon.ico (the SVG and PNGs cover modern browsers)")
    else:
        print("No SVG renderer (pip install cairosvg, or rsvg-convert): wrote favicon.svg only")
    m = read_json(pack.path("brand.json"))
    m.setdefault("logo", {})["favicon"] = fav
    write_json(pack.path("brand.json"), m)
    errs, _ = validate(pack.root)
    for e in errs:
        print("ERROR", e)
    print(f"favicon from '{src['id']}': svg" + (f", {len(pngs)} png" if pngs else "") + (", ico" if fav.get("ico") else "")
          + (f" (rendered with {renderer})" if pngs else ""))
    print('HTML: <link rel="icon" href="favicon.svg" type="image/svg+xml"><link rel="icon" href="favicon.ico" sizes="any">'
          '<link rel="apple-touch-icon" href="apple-touch-icon.png">')


def main():
    ap = argparse.ArgumentParser(description="Logo variations and favicon", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("recolor"); p.add_argument("pack"); p.add_argument("--colour", required=True, choices=["mono", "negative"])
    p.add_argument("--from", dest="source"); p.add_argument("--ink"); p.set_defaults(fn=cmd_recolor)
    p = sp.add_parser("lockup"); p.add_argument("pack"); p.add_argument("--symbol", required=True); p.add_argument("--wordmark", required=True)
    p.add_argument("--layout", required=True, choices=["horizontal", "vertical"]); p.add_argument("--gap", type=float, default=0.25)
    p.add_argument("--symbol-scale", type=float, default=1.0); p.set_defaults(fn=cmd_lockup)
    p = sp.add_parser("favicon"); p.add_argument("pack"); p.add_argument("--from", dest="source"); p.add_argument("--no-plate", action="store_true")
    p.add_argument("--allow-full-logo", action="store_true")
    p.set_defaults(fn=cmd_favicon)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
