#!/usr/bin/env python3
"""Render the coverage dashboard for a brand pack as one self-contained HTML file.

The dashboard starts in a neutral default theme and switches to the brand piece by piece:
colours once colour is Defined, fonts once typography is Defined, the logo once a logo exists.

Usage:  python render_dashboard.py <pack_dir> [-o dashboard.html]
"""
import argparse
import base64
import colorsys
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import (SKILL_DIR, BrandError, contrast, find_variant, font_stack, load_default,  # noqa: E402
                      load_pack, logo_roles, logo_variants, primary_logo, resolve, to_hex)
from score_coverage import score  # noqa: E402

TEMPLATE = os.path.join(SKILL_DIR, "assets", "dashboard.html")
ROLES = {"--bg": "background", "--surface": "surface", "--text": "text", "--muted": "text-muted",
         "--primary": "primary", "--on-primary": "on-primary", "--accent": "accent", "--border": "border"}
FONTSOURCE = "https://cdn.jsdelivr.net/npm/@fontsource/{slug}@5/{w}.css"


def role_vars(pack, theme):
    return {var: pack.color(f"color.role.{role}", theme) for var, role in ROLES.items()}


def best_on(bg):
    return "#FFFFFF" if contrast("#FFFFFF", bg) >= contrast("#111111", bg) else "#111111"


def mix(a, b, share):
    """`share` of colour a, the rest colour b."""
    pa, pb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(x * share + y * (1 - share)):02X}" for x, y in zip(pa, pb))


def same_family(a, b):
    """True when two colours are shades of one hue, such as navy and pale blue."""
    (ha, _, sa), (hb, _, sb) = (colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))) for c in (a, b))
    return min(sa, sb) > .15 and min(abs(ha - hb), 1 - abs(ha - hb)) < 30 / 360


def colourful(h):
    return colorsys.rgb_to_hsv(*(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))[1] > .3


def supporting_vars(v, brand, accents, branded):
    """The colours that give a theme its 60-30-10 balance: background, then shades of the primary, then the accent.

    Brand colours in the primary's hue are used for the shades where the brand has them, else they are mixed.
    A shade of the accent is never one of them: with a brown primary and an orange accent the two would look alike.
    A colour is only used where the text on it stays readable; otherwise the theme's own surface or primary is kept.
    """
    primary, surface = v["--primary"], v["--surface"]
    family = [h for h in brand if h != primary and same_family(h, primary) and not same_family(h, v["--accent"])]
    dark = contrast("#FFFFFF", v["--bg"]) > contrast("#000000", v["--bg"])

    def readable(bg):
        return contrast(v["--bg"], bg) >= 1.15 and contrast(v["--text"], bg) >= 7 and contrast(v["--muted"], bg) >= 4.5

    tints = family + [mix(primary, surface, share) for share in (.12, .08)]
    v["--tint"] = next((h for h in tints if readable(h)), surface) if branded and not dark else surface
    # Quiet text and lines that sit on the tint: 7:1 for the text, and lines you can see
    v["--muted-on-tint"] = next((c for c in (mix(v["--text"], v["--muted"], s) for s in (0, .25, .5, .75)) if contrast(c, v["--tint"]) >= 7), v["--text"])
    v["--line-on-tint"] = next((c for c in (mix(ink, v["--tint"], s) for ink in (primary, v["--text"]) for s in (.25, .35, .45)) if contrast(c, v["--tint"]) >= 1.6), v["--muted"])
    mid = next((h for h in family if 3 <= contrast(h, surface) < contrast(primary, surface)), mix(primary, surface, .68))
    v["--shade-1"], v["--shade-2"], v["--shade-3"] = mix(mid, surface, .6), mid, primary
    # The coverage number sits in a box like the call on a decision page: the accent on the primary colour, or light or
    # dark text where the accent is hard to read there. In a dark theme the primary is light, so the page colour is used.
    badge = v["--bg"] if dark else primary
    v["--badge"] = badge
    v["--on-badge"] = max((v["--on-primary"], v["--text"], "#FFFFFF", "#111111"), key=lambda c: contrast(c, badge))
    v["--badge-ink"] = next((h for h in accents if contrast(h, badge) >= 4.5), v["--on-badge"])
    # Progress bars: the filled part has to stand out from the panel and from the unfilled part
    v["--bar"] = primary if contrast(primary, v["--line-on-tint"]) >= 3 else v["--text"]
    # A tick is a small sign: in the accent where that is clear enough on its background, else in the text colour
    for name, bg in (("--tick", v["--bg"]), ("--tick-on-tint", v["--tint"])):
        v[name] = next((h for h in accents if contrast(h, bg) >= 3), v["--text"]) if branded else v["--text"]
    # The one thing to do next, as an accent fill
    fills = [(h, max((v["--text"], v["--bg"]), key=lambda c: contrast(c, h))) for h in accents] if branded else []
    v["--action"], v["--on-action"] = next(((h, t) for h, t in fills if contrast(h, primary) >= 1.5 and contrast(t, h) >= 4.5),
                                           (primary, v["--on-primary"]))


def theme_vars(pack, default, state):
    depth = {c["id"]: c["depth"] for c in state["categories"]}
    base = role_vars(default, None)
    brand = [to_hex(resolve(pack.base, p)) for p in pack.base if p.startswith("color.brand.")]
    themes = {}
    if depth["colour"] >= 2:
        for t in pack.themes:
            try:
                themes[t] = role_vars(pack, t)
            except BrandError:
                themes[t] = dict(base)
    elif depth["colour"] == 1:
        v = dict(base)
        v["--primary"] = brand[0]
        v["--on-primary"] = best_on(brand[0])
        usable = [h for h in brand[1:] if contrast(h, v["--bg"]) >= 3]
        accent = next((h for h in usable if not same_family(h, brand[0])), (usable or brand)[0])
        v["--accent"] = accent
        themes["light"] = v
    else:
        themes["light"] = base

    # A brand often has a bright accent for dark areas and a deeper one for light pages: the bright one goes on fills.
    accents = [themes[t]["--accent"] for t in ("dark", "light") if t in themes]
    if depth["colour"] == 1:
        accents = [h for h in brand[1:] if not same_family(h, brand[0]) and colourful(h)] + accents
    for v in themes.values():
        supporting_vars(v, brand, accents, depth["colour"] >= 1)
        if depth["colour"] == 1:  # no neutrals of its own yet: tie cards and lines to the brand instead of plain grey
            v["--surface"], v["--border"] = mix(v["--tint"], "#FFFFFF", .25), mix(v["--primary"], v["--tint"], .06)

    # fonts
    fam = {p.split(".")[-1]: resolve(pack.base, p) for p in pack.base if p.startswith("font.family.")}
    dfam = {p.split(".")[-1]: resolve(default.base, p) for p in default.base if p.startswith("font.family.")}
    if depth["typography"] >= 1 and fam:
        first = next(iter(fam.values()))
        heading, body = fam.get("heading", fam.get("body", first)), fam.get("body", fam.get("heading", first))
    else:
        heading, body = dfam["heading"], dfam["body"]

    radius = "8px"
    for key in ("radius.md", "radius.sm"):
        if key in pack.base:
            r = resolve(pack.base, key)
            radius = f"{r['value']}{r['unit']}"
            break
    for v in themes.values():
        v["--font-heading"] = font_stack(heading)
        v["--font-body"] = font_stack(body)
        v["--radius"] = radius
    return themes, heading, body


def font_links(pack, heading, body):
    wanted = {(heading if isinstance(heading, list) else [heading])[0], (body if isinstance(body, list) else [body])[0]}
    links = []
    for f in pack.m("typography.fonts", []) or []:
        if f["family"] in wanted and f.get("source") == "google-fonts":
            slug = f["family"].lower().replace(" ", "-")
            links += [f'<link rel="stylesheet" href="{FONTSOURCE.format(slug=slug, w=w)}">' for w in (400, 600, 700)]
    return "\n".join(links)


def data_uri(path):
    ext = os.path.splitext(path)[1].lower()
    mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(ext)
    if not mime or not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def thumb_uri(path, width=480):
    """Small PNG data URI for a large background image (keeps the dashboard light). Falls back to the file itself."""
    if path.lower().endswith(".png"):
        try:
            import io
            from PIL import Image
            im = Image.open(path)
            im.thumbnail((width, width))
            buf = io.BytesIO()
            im.save(buf, "PNG")
            return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        except ImportError:
            pass
    return data_uri(path)


def render(pack_dir, out=None, changed=None):
    pack = load_pack(pack_dir)
    default = load_default()
    state = score(pack)
    state["changed"] = changed
    state["share"] = pack.m("sharing")
    themes, heading, body = theme_vars(pack, default, state)

    # Header logo: symbol if there is one (the name sits next to it), else the primary; negative versions in dark.
    # A logo that already spells the name stands alone, so the name isn't there twice.
    logos = {}
    if logo_variants(pack):
        light = find_variant(pack, layout="symbol", colour="full") or primary_logo(pack)
        dark = find_variant(pack, layout="symbol", colour="negative") or find_variant(pack, colour="negative") \
            or find_variant(pack, background="dark")
        logos["light"] = data_uri(pack.path(light["file"]))
        state["logoHasName"] = {"light": light.get("layout") != "symbol", "dark": (dark or light).get("layout") != "symbol"}
        if dark:
            logos["dark"] = data_uri(pack.path(dark["file"]))
    logos = {k: v for k, v in logos.items() if v}

    # Variation slots, shown on the background each is made for
    first = next(iter(themes.values()))
    dark_vars = themes.get("dark") or {}
    tile = {"light": first["--bg"], "dark": dark_vars.get("--bg", "#1E1E1E"), "any": first["--surface"]}
    def slot(label, v):
        if not v:
            return {"label": label}
        return {"label": label, "src": data_uri(pack.path(v["file"])), "bg": tile.get(v.get("background", "light"), tile["light"]),
                "proposed": bool(v.get("generated"))}
    # The four versions every brand needs (primary, secondary, brandmark, favicon), then the versions for other backgrounds
    roles = []
    for r in logo_roles(pack):
        v = r["variant"]
        if r["role"] == "favicon":
            item = {"label": r["label"], "src": data_uri(pack.path(v["svg"])), "bg": tile["light"], "ink": first["--muted"]} if v else {"label": r["label"]}
        else:
            item = slot(r["label"], v)
            size = v and (v.get("minSize") or (pack.m("logo.minSize") if r["role"] == "primary" else None))
            if size:
                item["min"] = f"{size['value']:g}{size['unit']}"
        roles.append({**item, "role": r["role"], "use": r["use"]})
    negative = find_variant(pack, colour="negative") or find_variant(pack, background="dark")
    small = find_variant(pack, layout="symbol", colour="negative")
    slots = [slot("On dark", negative), slot("Small, on dark", small if small is not negative else None),
             slot("Single colour", find_variant(pack, colour="mono"))]

    bgs = []
    for theme in ("light", "dark"):
        b = next((x for x in pack.m("backgrounds.items", []) or [] if x.get("theme") == theme and x.get("size") == "1920x1080"), None) \
            or next((x for x in pack.m("backgrounds.items", []) or [] if x.get("theme") == theme), None)
        if b:
            bgs.append({"theme": theme, "style": b.get("style", ""), "src": thumb_uri(pack.path(b["file"]))})

    state["swatches"] = [to_hex(resolve(pack.base, p)) for p in pack.base if p.startswith("color.brand.")]
    if state["theme"]["typography"] == "brand":
        h0 = (heading if isinstance(heading, list) else [heading])[0]
        b0 = (body if isinstance(body, list) else [body])[0]
        state["fontsLabel"] = f"{h0} for headings · {b0} for body" if h0 != b0 else f"{h0} for everything"

    first = next(iter(themes.values()))
    css = "\n".join(f"  {k}: {v};" for k, v in first.items())
    safe = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    html = (html.replace("__TITLE__", f"{pack.name} · design system")
                .replace("<!--__FONTS__-->", font_links(pack, heading, body))
                .replace("/*__CSS_VARS__*/", css)
                .replace("/*__STATE__*/null", safe(state))
                .replace("/*__THEMES__*/{}", safe(themes))
                .replace("/*__LOGOS__*/{}", safe(logos))
                .replace("/*__ROLES__*/[]", safe(roles))
                .replace("/*__SLOTS__*/[]", safe(slots))
                .replace("/*__BGS__*/[]", safe(bgs)))
    out = out or os.path.join(pack.root, "dashboard.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out, state


def main():
    ap = argparse.ArgumentParser(description="Render the brand dashboard")
    ap.add_argument("pack")
    ap.add_argument("-o", "--out")
    ap.add_argument("--changed", help="one line on what changed since the last refresh (refresh.py passes it)")
    a = ap.parse_args()
    out, state = render(a.pack, a.out, a.changed)
    tier = state["tier"]["label"] if state["tier"] else "no tier yet"
    print(f"{out}  ({tier}, {state['progress']['percent']}% covered)")


if __name__ == "__main__":
    main()
