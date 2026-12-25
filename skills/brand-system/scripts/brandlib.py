"""Shared helpers for brand-system scripts: load a brand pack, flatten and resolve DTCG tokens, colour maths.

A brand pack is a folder holding brand.json (the manifest), the DTCG token files it names, and assets/.
Only the Python standard library is used here, so every script runs wherever Python 3.8+ runs.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
DEFAULT_PACK = os.path.join(SKILL_DIR, "assets", "default-theme")  # neutral look used before a brand is defined; never scored
ALIAS_RE = re.compile(r"^\{([A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*)\}$")
GENERIC_FAMILIES = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui",
                    "ui-serif", "ui-sans-serif", "ui-monospace", "ui-rounded", "math", "emoji"}


class BrandError(Exception):
    pass


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


# ---------------------------------------------------------------- tokens

def flatten(tree, prefix="", inherited_type=None, out=None):
    """DTCG group tree -> {"color.brand.primary": {"$type":..., "$value":...}}. Group $type is inherited."""
    out = {} if out is None else out
    group_type = tree.get("$type", inherited_type)
    for key, node in tree.items():
        if key.startswith("$") or not isinstance(node, dict):
            continue
        path = f"{prefix}.{key}" if prefix else key
        if "$value" in node:
            tok = dict(node)
            tok.setdefault("$type", group_type)
            out[path] = tok
        else:
            flatten(node, path, group_type, out)
    return out


def is_alias(value):
    return isinstance(value, str) and ALIAS_RE.match(value) is not None


def alias_target(value):
    return ALIAS_RE.match(value).group(1)


def resolve(flat, path, _seen=None):
    """Follow {alias} references to a final $value. Raises BrandError on a missing target or a cycle."""
    _seen = _seen or []
    if path in _seen:
        raise BrandError("alias cycle: " + " -> ".join(_seen + [path]))
    if path not in flat:
        raise BrandError(f"missing token: {path}")
    value = flat[path]["$value"]
    if is_alias(value):
        return resolve(flat, alias_target(value), _seen + [path])
    if isinstance(value, dict):  # composite values (typography) may hold aliases inside
        return {k: (resolve(flat, alias_target(v), _seen + [path]) if is_alias(v) else v) for k, v in value.items()}
    return value


def count_tokens(flat, group):
    pre = group + "."
    return sum(1 for p in flat if p.startswith(pre) or p == group)


# ---------------------------------------------------------------- colour

def to_hex(value):
    """DTCG colour value -> '#RRGGBB'. Uses `hex` when present, else converts sRGB components."""
    if isinstance(value, str) and value.startswith("#"):
        return value.upper()
    if not isinstance(value, dict):
        raise BrandError(f"not a colour value: {value!r}")
    if value.get("hex"):
        return value["hex"].upper()
    if value.get("colorSpace") == "srgb":
        r, g, b = (max(0, min(1, c if isinstance(c, (int, float)) else 0)) for c in value["components"])
        return "#{:02X}{:02X}{:02X}".format(round(r * 255), round(g * 255), round(b * 255))
    raise BrandError(f"colour space {value.get('colorSpace')} needs a hex fallback")


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(h):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---------------------------------------------------------------- pack

@dataclass
class Pack:
    root: str
    manifest: dict
    base: dict                      # flat base tokens
    themes: dict = field(default_factory=dict)   # theme name -> flat merged tokens

    @property
    def name(self):
        return self.manifest.get("brand", {}).get("name", "Unnamed brand")

    @property
    def slug(self):
        return self.manifest.get("brand", {}).get("slug", "brand")

    def theme(self, name=None):
        name = name or self.manifest.get("tokens", {}).get("defaultTheme") or next(iter(self.themes))
        return self.themes[name]

    def m(self, dotted, default=None):
        """Read a dotted path from the manifest."""
        node = self.manifest
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def path(self, rel):
        return os.path.join(self.root, rel)

    def color(self, token_path, theme=None):
        return to_hex(resolve(self.theme(theme), token_path))


def load_pack(root) -> Pack:
    root = os.path.abspath(root)
    mpath = os.path.join(root, "brand.json")
    if not os.path.exists(mpath):
        raise BrandError(f"no brand.json in {root}")
    manifest = read_json(mpath)
    tok = manifest.get("tokens", {})
    base_file = os.path.join(root, tok.get("base", "tokens.json"))
    base = flatten(read_json(base_file)) if os.path.exists(base_file) else {}
    themes = {}
    for tname, layers in (tok.get("themes") or {"light": []}).items():
        merged = dict(base)
        for layer in layers:
            lp = os.path.join(root, layer)
            if not os.path.exists(lp):
                raise BrandError(f"theme '{tname}' layer not found: {layer}")
            merged.update(flatten(read_json(lp)))
        themes[tname] = merged
    if not themes:
        themes["light"] = dict(base)
    return Pack(root, manifest, base, themes)


def load_default() -> Pack:
    return load_pack(DEFAULT_PACK)


def font_stack(value):
    """fontFamily $value -> CSS font-family string."""
    fams = value if isinstance(value, list) else [value]
    return ", ".join(f if f in GENERIC_FAMILIES or f.startswith("-") else f'"{f}"' for f in fams)


# ---------------------------------------------------------------- logo variants

def logo_variants(pack):
    return list((pack.m("logo") or {}).get("variants") or [])


def primary_logo(pack):
    vs = logo_variants(pack)
    return next((v for v in vs if v.get("primary")), vs[0] if vs else None)


def find_variant(pack, layout=None, colour=None, background=None):
    """First variant matching every given attribute (None = any)."""
    for v in logo_variants(pack):
        if layout and v.get("layout") != layout:
            continue
        if colour and v.get("colour") != colour:
            continue
        if background and v.get("background", "any") not in (background, "any"):
            continue
        return v
    return None


# The four versions every brand needs, and where each one goes. Primary and secondary depend on the layout.
LOGO_USES = {"horizontal": "Wide spaces: website header, title slides, letterheads",
             "vertical": "Narrow or tall spaces: covers, posters, stories",
             "wordmark": "Wide, low spaces: website header, letterheads",
             "symbol": "Small or square spaces: profile pictures, app icons, watermarks"}


def logo_roles(pack):
    """The brand's logos as primary, secondary (the other arrangement), brandmark (the symbol alone) and favicon.

    Returns [{role, label, use, variant | None}] in that order. For the favicon, `variant` is the logo.favicon entry.
    """
    def pick(*layouts):
        return next((v for colour in ("full", None) for lay in layouts for v in [find_variant(pack, layout=lay, colour=colour)] if v), None)

    primary = primary_logo(pack)
    layout = primary["layout"] if primary else "horizontal"
    others = {"horizontal": ("vertical",), "vertical": ("horizontal",)}.get(layout, ("horizontal", "vertical"))
    secondary = pick(*others)
    fav = pack.m("logo.favicon") or {}
    return [{"role": "primary", "label": "Primary logo", "variant": primary, "use": LOGO_USES[layout]},
            {"role": "secondary", "label": "Secondary logo", "variant": secondary,
             "use": LOGO_USES[secondary["layout"] if secondary else others[0]]},
            {"role": "brandmark", "label": "Brandmark", "variant": pick("symbol"), "use": LOGO_USES["symbol"]},
            {"role": "favicon", "label": "Favicon", "variant": fav if fav.get("svg") else None,
             "use": "Browser tabs and bookmarks only"}]


# ---------------------------------------------------------------- rendering

def render_svg(svg_text, out_png, width, height=None):
    """Render SVG text to PNG. Tries cairosvg, then rsvg-convert. Returns the renderer name, or None if neither exists."""
    try:
        import cairosvg
        cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), write_to=out_png,
                         output_width=width, output_height=height)
        return "cairosvg"
    except ImportError:
        pass
    import shutil
    import subprocess
    import tempfile
    exe = shutil.which("rsvg-convert")
    if exe:
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as fh:
            fh.write(svg_text)
            tmp = fh.name
        args = [exe, "-w", str(width)] + (["-h", str(height)] if height else []) + ["-o", out_png, tmp]
        ok = subprocess.run(args, capture_output=True).returncode == 0
        os.unlink(tmp)
        return "rsvg-convert" if ok else None
    return None


def blend(base, ink, opacity):
    """Colour of `ink` laid over `base` at `opacity` (0–1)."""
    b, i = hex_to_rgb(base), hex_to_rgb(ink)
    return "#{:02X}{:02X}{:02X}".format(*(round(bc + (ic - bc) * opacity) for bc, ic in zip(b, i)))


# ---------------------------------------------------------------- categories → where they live (drafts use this)

CATEGORY_PARTS = {
    "logo":        {"manifest": ["logo"], "tokens": [], "assets": ["assets/logo", "assets/favicon"]},
    "colour":      {"manifest": [], "tokens": ["color"], "assets": []},
    "typography":  {"manifest": ["typography"], "tokens": ["font", "typography"], "assets": ["assets/fonts"]},
    "iconography": {"manifest": ["iconography"], "tokens": [], "assets": ["assets/icons"]},
    "voice":       {"manifest": ["voice"], "tokens": [], "assets": []},
    "layout":      {"manifest": ["layout"], "tokens": ["spacing", "radius"], "assets": []},
    "imagery":     {"manifest": ["imagery"], "tokens": [], "assets": ["assets/imagery"]},
    "backgrounds": {"manifest": ["backgrounds"], "tokens": [], "assets": ["assets/backgrounds"]},
}
