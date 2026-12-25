#!/usr/bin/env python3
"""Edit a brand pack safely: every command writes valid DTCG tokens or manifest fields, then re-validates.

Usage: brand_edit.py <command> <pack> ...   (the command comes first, then the pack folder)

Commands:
  color   <pack> <name> <#hex> [--desc TEXT]          add/replace a brand colour (color.brand.<name>)
  derive  <pack> [--primary NAME] [--accent NAME] [--dark] [--force]
                                                      neutral ramp + colour roles (+ dark theme) from brand colours
  font    <pack> <role> <family> [--kind sans|serif|mono|display] [--fallback "A, B, generic"]
                 [--source google-fonts|system|self-hosted|commercial|adobe-fonts] [--license TEXT] [--url URL]
  scale   <pack> [--base 16] [--ratio 1.25]           type scale: display, h1, h2, h3, body, caption
  spacing <pack> [--base 4|8]                         spacing scale (base, xs … 2xl)
  radius  <pack> <sm> <md> [<lg>]                     corner radius tokens in px
  logo    <pack> <file> --layout horizontal|vertical|symbol|wordmark --colour full|mono|negative
                 [--background light|dark|any] [--primary] [--id ID] [--min-size PX]
  set     <pack> <dotted.path> <json-or-text>         set a manifest field, e.g. logo.clearSpace "Height of the x"
  add     <pack> <dotted.path> <json-or-text>         append to a manifest list, e.g. voice.traits "warm"
  log     <pack> <text> [--bump patch|minor|major]    add a history entry and bump the version
  confirm <pack> [--logo ID ...] [--backgrounds] [--all]
                                                      the owner said yes to generated logo variants / backgrounds:
                                                      they stop being shown as proposals (provenance kept in `note`)

Examples:
  python brand_edit.py color my-brand primary "#0B6E4F"
  python brand_edit.py derive my-brand --dark
  python brand_edit.py font my-brand heading "Fraunces" --kind serif --source google-fonts --license OFL-1.1
"""
import argparse
import colorsys
import datetime as dt
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import contrast, read_json, write_json  # noqa: E402
from validate_brand import validate  # noqa: E402

FALLBACKS = {
    "sans": ["system-ui", "-apple-system", "Segoe UI", "Roboto", "Arial", "sans-serif"],
    "serif": ["Georgia", "Times New Roman", "serif"],
    "mono": ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
    "display": ["Georgia", "serif"],
}
ROLE_DESC = {
    "background": "Page / slide / document background",
    "surface": "Cards, panels, table headers",
    "text": "Body text",
    "text-muted": "Secondary text, captions",
    "primary": "Main brand action / highlight colour",
    "on-primary": "Text and icons placed on primary",
    "accent": "Secondary highlight, used sparingly",
    "border": "Dividers and outlines",
}


# ------------------------------------------------------------------ helpers

def load(pack):
    m = read_json(os.path.join(pack, "brand.json"))
    tpath = os.path.join(pack, m["tokens"]["base"])
    t = read_json(tpath) if os.path.exists(tpath) else {}
    return m, t, tpath


def save(pack, m, t, tpath, dark=None):
    m.setdefault("brand", {})["updated"] = dt.date.today().isoformat()
    write_json(os.path.join(pack, "brand.json"), m)
    write_json(tpath, t)
    if dark is not None:
        write_json(os.path.join(pack, "tokens.dark.json"), dark)
    errors, warnings = validate(pack)
    for e in errors:
        print("ERROR", e)
    if errors:
        sys.exit(1)
    print("ok")


def norm_hex(h):
    h = h.strip().lstrip("#").upper()
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6 or any(c not in "0123456789ABCDEF" for c in h):
        sys.exit(f"not a hex colour: {h}")
    return "#" + h


def color_token(h, desc=None):
    h = norm_hex(h)
    comps = [round(int(h[i:i + 2], 16) / 255, 4) for i in (1, 3, 5)]
    tok = {"$type": "color", "$value": {"colorSpace": "srgb", "components": comps, "hex": h}}
    if desc:
        tok["$description"] = desc
    return tok


def alias(path, typ="color", desc=None):
    tok = {"$type": typ, "$value": "{" + path + "}"}
    if desc:
        tok["$description"] = desc
    return tok


def node(tree, dotted):
    for part in dotted.split("."):
        tree = tree.setdefault(part, {})
    return tree


def hex_of(t, path):
    n = t
    for part in path.split("."):
        n = n[part]
    v = n["$value"]
    return v["hex"] if isinstance(v, dict) else None


def hls_hex(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s)))
    return "#{:02X}{:02X}{:02X}".format(round(r * 255), round(g * 255), round(b * 255))


def hex_hls(hx):
    r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hls(r, g, b)


def parse_value(raw):
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def set_path(obj, dotted, value):
    parts = dotted.split(".")
    for p in parts[:-1]:
        obj = obj.setdefault(p, {})
    obj[parts[-1]] = value


def get_path(obj, dotted):
    for p in dotted.split("."):
        if not isinstance(obj, dict) or p not in obj:
            return None
        obj = obj[p]
    return obj


# ------------------------------------------------------------------ commands

def cmd_color(a):
    m, t, tp = load(a.pack)
    node(t, "color.brand")[a.name] = color_token(a.hex, a.desc)
    save(a.pack, m, t, tp)


def cmd_derive(a):
    m, t, tp = load(a.pack)
    brand = t.get("color", {}).get("brand", {})
    if not brand:
        sys.exit("add at least one brand colour first (color command)")
    names = list(brand)
    for given in (a.primary, a.accent):
        if given and given not in brand:
            sys.exit(f"'{given}' is not a brand colour name. Use one of: {', '.join(names)} (names, not hex values)")
    primary = a.primary or names[0]
    accent = a.accent or (names[1] if len(names) > 1 else primary)
    p_hex = hex_of(t, f"color.brand.{primary}")
    h, _, s = hex_hls(p_hex)

    # Neutral ramp: greys tinted slightly toward the primary hue, so neutrals feel related to the brand.
    tint = min(s * 0.15, 0.10)
    steps = {"50": .975, "100": .945, "200": .895, "300": .82, "400": .68, "500": .54,
             "600": .42, "700": .32, "800": .22, "900": .13}
    if "neutral" in t.get("color", {}) and not a.force:
        print("neutral ramp exists; keeping it (use --force to replace)")
    else:
        node(t, "color")["neutral"] = {k: color_token(hls_hex(h, l, tint)) for k, l in steps.items()}
    nhex = {k: t["color"]["neutral"][k]["$value"]["hex"] for k in t["color"]["neutral"]}

    def pick(bg, prefer, need=4.5):
        """First ramp step from `prefer` (in order) that reaches `need` contrast on bg."""
        for k in prefer:
            if k in nhex and contrast(nhex[k], bg) >= need:
                return k
        return prefer[-1]

    a_hex = hex_of(t, f"color.brand.{accent}")
    on_primary = "color.neutral.50" if contrast(nhex["50"], p_hex) >= contrast(nhex["900"], p_hex) else "color.neutral.900"
    light = {
        "background": "color.neutral.50", "surface": "color.neutral.100",
        "text": "color.neutral.900", "text-muted": "color.neutral." + pick(nhex["50"], ["600", "700", "800"]),
        "primary": f"color.brand.{primary}", "on-primary": on_primary,
        "accent": f"color.brand.{accent}" if contrast(a_hex, nhex["50"]) >= 3 else f"color.brand.{primary}",
        "border": "color.neutral.200",
    }
    notes = []
    if light["accent"] != f"color.brand.{accent}":
        notes.append(f"{accent} is too light for accents on a light background (under 3:1); light theme uses {primary} as accent. "
                     f"Keep {accent} for fills behind dark text, or pick a darker accent.")
    if "role" in t.get("color", {}) and not a.force:
        print("colour roles exist; keeping them (use --force to replace)")
    else:
        t["color"]["role"] = {k: alias(v, desc=ROLE_DESC[k]) for k, v in light.items()}

    dark_tree = None
    if a.dark:
        bg = nhex["900"]
        # On dark backgrounds a dark brand colour disappears: derive a lighter partner of the same hue if needed.
        p_dark = f"color.brand.{primary}"
        if contrast(p_hex, bg) < 3:
            ph, pl, ps = hex_hls(p_hex)
            l = pl
            while l < .95 and contrast(hls_hex(ph, l, ps), bg) < 4.5:
                l += .02
            node(t, "color.brand")[f"{primary}-light"] = color_token(
                hls_hex(ph, l, ps), f"Derived: {primary} lightened for dark backgrounds")
            p_dark = f"color.brand.{primary}-light"
        pd_hex = hex_of(t, p_dark)
        dark_roles = {
            "background": "color.neutral.900", "surface": "color.neutral.800",
            "text": "color.neutral.50", "text-muted": "color.neutral." + pick(bg, ["300", "200", "100"]),
            "primary": p_dark,
            "on-primary": "color.neutral.900" if contrast(nhex["900"], pd_hex) >= contrast(nhex["50"], pd_hex) else "color.neutral.50",
            "accent": f"color.brand.{accent}" if contrast(a_hex, bg) >= 3 else p_dark,
            "border": "color.neutral.700",
        }
        dark_tree = {"color": {"role": {k: alias(v, desc=ROLE_DESC[k]) for k, v in dark_roles.items()}}}
        m["tokens"].setdefault("themes", {}).setdefault("light", [])
        m["tokens"]["themes"]["dark"] = ["tokens.dark.json"]
    save(a.pack, m, t, tp, dark_tree)
    for n in notes:
        print("NOTE", n)
    print("derived: neutral ramp, roles" + (", dark theme" if a.dark else "") + ". Show these to the user to confirm.")


def cmd_font(a):
    m, t, tp = load(a.pack)
    fallback = [f.strip() for f in a.fallback.split(",")] if a.fallback else FALLBACKS[a.kind]
    stack = [a.family] + [f for f in fallback if f != a.family]
    node(t, "font.family")[a.role] = {"$type": "fontFamily", "$value": stack}
    fonts = m.setdefault("typography", {}).setdefault("fonts", [])
    entry = next((f for f in fonts if f["family"] == a.family), None)
    if entry is None:
        entry = {"family": a.family}
        fonts.append(entry)
    entry["role"] = a.role if a.role in ("heading", "body", "mono", "display") else "other"
    entry["source"] = a.source
    if a.license:
        entry["license"] = a.license
    if a.url:
        entry["url"] = a.url
    save(a.pack, m, t, tp)


def cmd_scale(a):
    m, t, tp = load(a.pack)
    fam = t.get("font", {}).get("family", {})
    if not fam:
        sys.exit("set a font first (font command)")
    head = "heading" if "heading" in fam else next(iter(fam))
    body = "body" if "body" in fam else head
    r, b = a.ratio, a.base
    spec = {"display": (head, b * r ** 5, 700, 1.1, -0.5), "h1": (head, b * r ** 4, 700, 1.15, -0.25),
            "h2": (head, b * r ** 3, 600, 1.2, 0), "h3": (head, b * r ** 2, 600, 1.3, 0),
            "body": (body, b, 400, 1.5, 0), "caption": (body, b / r, 400, 1.4, 0.1)}
    t["typography"] = {k: {"$type": "typography", "$value": {
        "fontFamily": "{font.family." + f + "}", "fontSize": {"value": round(size), "unit": "px"},
        "fontWeight": w, "lineHeight": lh, "letterSpacing": {"value": ls, "unit": "px"}}}
        for k, (f, size, w, lh, ls) in spec.items()}
    save(a.pack, m, t, tp)


def cmd_spacing(a):
    m, t, tp = load(a.pack)
    b = a.base
    mult = {"xs": .5 if b >= 8 else 1, "sm": 1 if b >= 8 else 2, "md": 2 if b >= 8 else 4,
            "lg": 3 if b >= 8 else 6, "xl": 4 if b >= 8 else 10, "2xl": 6 if b >= 8 else 16}
    t["spacing"] = {"base": {"$type": "dimension", "$value": {"value": b, "unit": "px"}}}
    t["spacing"].update({k: {"$type": "dimension", "$value": {"value": b * v, "unit": "px"}} for k, v in mult.items()})
    save(a.pack, m, t, tp)


def cmd_radius(a):
    m, t, tp = load(a.pack)
    t["radius"] = {k: {"$type": "dimension", "$value": {"value": v, "unit": "px"}}
                   for k, v in zip(("sm", "md", "lg"), a.values)}
    save(a.pack, m, t, tp)


def cmd_logo(a):
    m, t, tp = load(a.pack)
    if not os.path.exists(a.file):
        sys.exit(f"file not found: {a.file}")
    vid = a.id or f"{a.layout}-{a.colour}"
    ext = os.path.splitext(a.file)[1].lower()
    dest_rel = f"assets/logo/{vid}{ext}"
    dest = os.path.join(a.pack, dest_rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.abspath(a.file) != os.path.abspath(dest):
        shutil.copyfile(a.file, dest)
    logo = m.setdefault("logo", {})
    variants = [v for v in logo.get("variants", []) if v["id"] != vid]
    entry = {"id": vid, "file": dest_rel, "layout": a.layout, "colour": a.colour,
             "background": a.background or ("dark" if a.colour == "negative" else "light")}
    if a.primary or not variants:
        for v in variants:
            v.pop("primary", None)
        entry["primary"] = True
    if a.min_size:
        entry["minSize"] = {"value": a.min_size, "unit": "px"}
    if a.generated:
        entry["generated"] = a.generated
    variants.append(entry)
    logo["variants"] = variants
    save(a.pack, m, t, tp)


def cmd_set(a):
    m, t, tp = load(a.pack)
    set_path(m, a.path, parse_value(a.value))
    save(a.pack, m, t, tp)


def cmd_add(a):
    m, t, tp = load(a.pack)
    cur = get_path(m, a.path)
    if cur is None:
        cur = []
        set_path(m, a.path, cur)
    if not isinstance(cur, list):
        sys.exit(f"{a.path} is not a list")
    val = parse_value(a.value)
    if val not in cur:
        cur.append(val)
    save(a.pack, m, t, tp)


def cmd_log(a):
    m, t, tp = load(a.pack)
    m.setdefault("history", []).append({"date": dt.date.today().isoformat(), "text": a.text})
    if a.bump:
        v = [int(x) for x in m["brand"].get("version", "0.1.0").split(".")]
        i = {"major": 0, "minor": 1, "patch": 2}[a.bump]
        v[i] += 1
        v[i + 1:] = [0] * (2 - i)
        m["brand"]["version"] = ".".join(map(str, v))
    save(a.pack, m, t, tp)


def confirm_generated(m, logo_ids=None, backgrounds=False, everything=False):
    """Turn generated proposals into confirmed entries. Returns the ids confirmed."""
    done = []
    for v in (m.get("logo") or {}).get("variants", []):
        if v.get("generated") and (everything or (logo_ids and v["id"] in logo_ids)):
            v["note"] = (v.get("note", "") + " " if v.get("note") else "") + v.pop("generated") + "; confirmed by owner"
            done.append(v["id"])
    for b in (m.get("backgrounds") or {}).get("items", []):
        if b.get("generated") and (everything or backgrounds):
            b.pop("generated")
            done.append(b["id"])
    return done


def cmd_confirm(a):
    m, t, tp = load(a.pack)
    done = confirm_generated(m, a.logo, a.backgrounds, a.all)
    if not done:
        sys.exit("nothing to confirm (no matching generated items)")
    m.setdefault("history", []).append({"date": dt.date.today().isoformat(), "text": "Confirmed: " + ", ".join(done)})
    save(a.pack, m, t, tp)
    print("confirmed: " + ", ".join(done))


def cmd_accept(a):
    """Record the owner's decision to keep a warning, so check me stops raising it (the brand book wins)."""
    from brandlib import load_pack
    from check_system import run_checks
    issues = {i["id"]: i for v in run_checks(load_pack(a.pack)).values() for i in v}
    i = issues.get(a.id)
    if not i:
        sys.exit(f"no current check-me finding has id {a.id} (run check_system.py to see the ids)")
    if i["severity"] == "error":
        sys.exit("errors can't be accepted: they break something for the people using the brand. Fix it, or change the rule that causes it.")
    if not a.reason.strip():
        sys.exit("give the owner's reason with --reason, in their words")
    m, t, tp = load(a.pack)
    acc = m.setdefault("decisions", {}).setdefault("acceptedWarnings", [])
    acc[:] = [d for d in acc if d.get("id") != a.id]
    acc.append({"id": a.id, "text": i["text"], "reason": a.reason.strip(), "date": dt.date.today().isoformat()})
    m.setdefault("history", []).append({"date": dt.date.today().isoformat(), "text": f"Kept on purpose: {i['text']} ({a.reason.strip()})"})
    save(a.pack, m, t, tp)


def cmd_unaccept(a):
    m, t, tp = load(a.pack)
    acc = (m.get("decisions") or {}).get("acceptedWarnings", [])
    keep = [d for d in acc if d.get("id") != a.id]
    if len(keep) == len(acc):
        sys.exit(f"no accepted warning has id {a.id}")
    m["decisions"]["acceptedWarnings"] = keep
    save(a.pack, m, t, tp)


def main():
    ap = argparse.ArgumentParser(description="Edit a brand pack", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)

    p = sp.add_parser("color"); p.add_argument("pack"); p.add_argument("name"); p.add_argument("hex"); p.add_argument("--desc"); p.set_defaults(fn=cmd_color)
    p = sp.add_parser("derive"); p.add_argument("pack"); p.add_argument("--primary"); p.add_argument("--accent"); p.add_argument("--dark", action="store_true"); p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_derive)
    p = sp.add_parser("font"); p.add_argument("pack"); p.add_argument("role"); p.add_argument("family")
    p.add_argument("--kind", default="sans", choices=list(FALLBACKS)); p.add_argument("--fallback")
    p.add_argument("--source", default="google-fonts", choices=["google-fonts", "system", "self-hosted", "commercial", "adobe-fonts"])
    p.add_argument("--license"); p.add_argument("--url"); p.set_defaults(fn=cmd_font)
    p = sp.add_parser("scale"); p.add_argument("pack"); p.add_argument("--base", type=float, default=16); p.add_argument("--ratio", type=float, default=1.25); p.set_defaults(fn=cmd_scale)
    p = sp.add_parser("spacing"); p.add_argument("pack"); p.add_argument("--base", type=int, default=8, choices=[4, 8]); p.set_defaults(fn=cmd_spacing)
    p = sp.add_parser("radius"); p.add_argument("pack"); p.add_argument("values", type=float, nargs="+"); p.set_defaults(fn=cmd_radius)
    p = sp.add_parser("logo"); p.add_argument("pack"); p.add_argument("file")
    p.add_argument("--layout", required=True, choices=["horizontal", "vertical", "symbol", "wordmark"])
    p.add_argument("--colour", required=True, choices=["full", "mono", "negative"])
    p.add_argument("--background", choices=["light", "dark", "any"]); p.add_argument("--primary", action="store_true")
    p.add_argument("--id"); p.add_argument("--min-size", type=float); p.add_argument("--generated", help=argparse.SUPPRESS)
    p.set_defaults(fn=cmd_logo)
    p = sp.add_parser("set"); p.add_argument("pack"); p.add_argument("path"); p.add_argument("value"); p.set_defaults(fn=cmd_set)
    p = sp.add_parser("add"); p.add_argument("pack"); p.add_argument("path"); p.add_argument("value"); p.set_defaults(fn=cmd_add)
    p = sp.add_parser("log"); p.add_argument("pack"); p.add_argument("text"); p.add_argument("--bump", choices=["patch", "minor", "major"]); p.set_defaults(fn=cmd_log)

    p = sp.add_parser("confirm"); p.add_argument("pack"); p.add_argument("--logo", nargs="*"); p.add_argument("--backgrounds", action="store_true")
    p.add_argument("--all", action="store_true"); p.set_defaults(fn=cmd_confirm)
    p = sp.add_parser("accept", help="keep a check-me warning on purpose, with the owner's reason")
    p.add_argument("pack"); p.add_argument("id"); p.add_argument("--reason", required=True); p.set_defaults(fn=cmd_accept)
    p = sp.add_parser("unaccept", help="raise an accepted warning again"); p.add_argument("pack"); p.add_argument("id"); p.set_defaults(fn=cmd_unaccept)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
