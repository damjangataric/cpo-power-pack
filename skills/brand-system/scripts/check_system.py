#!/usr/bin/env python3
""""Check me": audit a brand pack's design system for gaps and conflicts.

It checks the system itself, not finished artifacts: contrast of colour roles in every theme,
font fallbacks and licences, logo files, icon rules, voice word lists and the spacing scale.

Usage:  python check_system.py <pack_dir> [--json]
Exit code 0 = no errors (warnings allowed), 1 = errors.
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import (GENERIC_FAMILIES, BrandError, blend, contrast, load_pack, logo_variants,  # noqa: E402
                      primary_logo, resolve)

# (foreground role, background role, minimum ratio, why)
CONTRAST_PAIRS = [
    ("text", "background", 4.5, "body text"),
    ("text", "surface", 4.5, "body text on cards"),
    ("text-muted", "background", 4.5, "secondary text"),
    ("on-primary", "primary", 4.5, "text on primary buttons and bands"),
    ("primary", "background", 3.0, "primary as a UI colour"),
    ("accent", "background", 3.0, "accent as a UI colour"),
    ("accent", "surface", 3.0, "accent on cards and panels"),
]


def issue_id(category, check, text):
    """Stable short id, so an owner's decision about a warning survives re-runs."""
    return hashlib.sha1(f"{category}|{check}|{text}".encode("utf-8")).hexdigest()[:8]


def issue(sev, category, check, text, fix=None):
    d = {"id": issue_id(category, check, text), "severity": sev, "category": category, "check": check, "text": text}
    if fix:
        d["fix"] = fix
    return d


def check_contrast(p):
    out = []
    for tname, flat in p.themes.items():
        if not any(k.startswith("color.role.") for k in flat):
            continue
        for fg, bg, need, why in CONTRAST_PAIRS:
            try:
                a, b = p.color(f"color.role.{fg}", tname), p.color(f"color.role.{bg}", tname)
            except BrandError:
                continue  # missing roles are a coverage gap, not a contrast failure
            r = contrast(a, b)
            if r < need:
                out.append(issue("error", "colour", "contrast",
                                 f"{tname}: {fg} on {bg} is {r:.2f}:1, needs {need}:1 for {why}",
                                 f"Darken/lighten {fg} or {bg} in the {tname} theme"))
            elif fg == "accent" and r < 4.5:
                out.append(issue("warning", "colour", "contrast",
                                 f"{tname}: accent on background is {r:.2f}:1. Fine for icons, borders and large text; not for body text",
                                 "Add an apply note: never set body text in accent"))
        # Faint dividers: fine when decorative, a problem when a border is the only thing marking a control.
        try:
            r = contrast(p.color("color.role.border", tname), p.color("color.role.background", tname))
            if r < 1.3:
                out.append(issue("warning", "colour", "contrast",
                                 f"{tname}: border on background is {r:.2f}:1, so dividers will barely show. Fine for decoration; inputs and buttons need 3:1 outlines",
                                 "Use a darker neutral step for borders that mark controls"))
        except BrandError:
            pass
        # Brand colours people will be tempted to use as text
        try:
            bg = p.color("color.role.background", tname)
        except BrandError:
            continue
        try:
            reported = {p.color("color.role.accent", tname)}
        except BrandError:
            reported = set()
        for path in [k for k in flat if k.startswith("color.brand.")]:
            try:
                h = p.color(path, tname)
            except BrandError:
                continue
            if h in reported:
                continue
            reported.add(h)
            r = contrast(h, bg)
            if 3.0 <= r < 4.5:
                out.append(issue("warning", "colour", "contrast",
                                 f"{tname}: {path.split('.')[-1]} on background is {r:.2f}:1. Use it for large text, icons and fills, not body text"))
    return out


def check_font_fallbacks(p):
    out = []
    fams = {k: v for k, v in p.base.items() if k.startswith("font.family.")}
    for path, tok in fams.items():
        val = tok["$value"]
        stack = val if isinstance(val, list) else [val]
        if len(stack) < 2:
            out.append(issue("error", "typography", "font_fallbacks", f"{path} has no fallback font",
                             "Add at least one widely installed font and a generic family"))
        elif stack[-1] not in GENERIC_FAMILIES:
            out.append(issue("warning", "typography", "font_fallbacks",
                             f"{path} does not end with a generic family (e.g. sans-serif)"))
    return out


def check_fonts(p):
    out = []
    declared = {f["family"]: f for f in p.m("typography.fonts", [])}
    subs = p.m("typography.substitutions", {}) or {}
    for path, tok in p.base.items():
        if not path.startswith("font.family."):
            continue
        val = tok["$value"]
        first = (val if isinstance(val, list) else [val])[0]
        if first in GENERIC_FAMILIES or first.startswith("-") or first == "system-ui":
            continue
        f = declared.get(first)
        if not f:
            out.append(issue("warning", "typography", "fonts", f"'{first}' is used in {path} but not declared in typography.fonts",
                             "Declare where the font comes from and its licence"))
            continue
        if not f.get("license"):
            out.append(issue("warning", "typography", "fonts", f"'{first}' has no licence noted"))
        if f.get("source") in ("commercial", "adobe-fonts"):
            for fmt in ("slides", "documents"):
                if first not in (subs.get(fmt) or {}):
                    out.append(issue("error", "typography", "fonts",
                                     f"'{first}' is {f['source']} and has no substitute for {fmt}",
                                     f"Add typography.substitutions.{fmt}.{first}"))
    return out


def _svg_colours(svg):
    found = re.findall(r"(?:fill|stroke|stop-color)\s*[:=]\s*[\"']?\s*(#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3})\b", svg)
    out = []
    for h in found:
        h = h.upper()
        if len(h) == 4:
            h = "#" + "".join(c * 2 for c in h[1:])
        out.append(h)
    return out


def _theme_bg(p, which):
    """Background colour a logo variant is meant for: the light or dark theme's background role."""
    names = list(p.themes)
    theme = "dark" if which == "dark" and "dark" in names else (names[0] if which != "dark" else None)
    try:
        if theme:
            return p.color("color.role.background", theme)
    except BrandError:
        pass
    return "#111111" if which == "dark" else "#FFFFFF"


def check_logo(p):
    out = []
    variants = logo_variants(p)
    default_ms = p.m("logo.minSize")
    for v in variants:
        vid, f = v["id"], v["file"]
        path = p.path(f)
        if not os.path.exists(path):
            out.append(issue("error", "logo", "logo", f"logo '{vid}': file is missing ({f})"))
            continue
        if not f.lower().endswith(".svg"):
            out.append(issue("warning", "logo", "logo", f"logo '{vid}' is not SVG ({os.path.basename(f)}); it will blur when scaled",
                             "Provide an SVG export"))
            continue
        with open(path, encoding="utf-8", errors="ignore") as fh:
            svg = fh.read()
        if re.search(r"<text[\s>]", svg):
            out.append(issue("warning", "logo", "logo", f"logo '{vid}' contains live text; it renders in whatever font the viewer has",
                             "Convert text to outlines in the source file"))
        if re.search(r"<image[\s>]", svg):
            out.append(issue("warning", "logo", "logo", f"logo '{vid}' embeds a raster image inside the SVG"))
        # Smallest text at the minimum size
        ms = v.get("minSize") or (default_ms if (default_ms or {}).get("appliesTo", primary_id(p)) == vid else None)
        texts = re.findall(r"<text[^>]*font-size=\"([\d.]+)\"", svg)
        vb = re.search(r"viewBox=\"[\d.\s-]+?\s([\d.]+)\s[\d.]+\"", svg)
        if texts and vb and ms and ms.get("unit") == "px":
            smallest = min(float(t) for t in texts) * ms["value"] / float(vb.group(1))
            if smallest < 6:
                out.append(issue("warning", "logo", "logo",
                                 f"logo '{vid}': at the {ms['value']}px minimum size its smallest text renders at about {smallest:.1f}px, too small to read",
                                 "Raise the minimum size or use a version without the small text"))
        # Colours outside the brand palette (pure white/black are tolerated in negative/mono files)
        cols = _svg_colours(svg)
        palette = {p.color(k, t) for t in p.themes for k in p.themes[t] if p.themes[t][k].get("$type") == "color"} if p.themes else set()
        stray = sorted({c for c in cols if c not in palette and not (c in ("#FFFFFF", "#000000") and v.get("colour") in ("negative", "mono"))})
        if palette and stray:
            out.append(issue("warning", "logo", "logo", f"logo '{vid}' uses colours outside the palette: {', '.join(stray)}",
                             "Use brand colours, or add them to the palette if they are official"))
        # Visible on the background it's made for?
        if cols:
            bg = _theme_bg(p, v.get("background", "light"))
            best = max(contrast(c, bg) for c in cols)
            if best < 3:
                out.append(issue("error", "logo", "logo",
                                 f"logo '{vid}' is meant for {v.get('background', 'light')} backgrounds but its colours reach only {best:.2f}:1 on {bg}",
                                 "Use the negative or single-colour version there, or fix the variant's background"))
    if variants and not any(v.get("colour") == "negative" or v.get("background") == "dark" for v in variants):
        out.append(issue("warning", "logo", "logo", "No version of the logo for dark backgrounds",
                         "Add a negative version (brand_edit.py / logo_tools.py recolor)"))
    fav = p.m("logo.favicon") or {}
    if fav.get("svg"):
        for key, rel in [("svg", fav["svg"]), ("ico", fav.get("ico"))] + [(f"png {k}", v) for k, v in (fav.get("png") or {}).items()]:
            if rel and not os.path.exists(p.path(rel)):
                out.append(issue("error", "logo", "logo", f"favicon {key} file is missing ({rel})"))
        touch = (fav.get("png") or {}).get("180")
        if touch and os.path.exists(p.path(touch)):
            try:
                from PIL import Image
                im = Image.open(p.path(touch)).convert("RGBA")
                if im.getextrema()[3][0] < 255:
                    out.append(issue("warning", "logo", "logo", "apple-touch-icon.png has transparent pixels; iOS fills them with black",
                                     "Re-run logo_tools.py favicon (it now renders the touch icon full-bleed)"))
            except ImportError:
                pass
        src = next((v for v in variants if v["id"] == fav.get("source")), None)
        if src and src.get("layout") != "symbol":
            from logo_tools import small_logo_candidate  # local import: logo_tools is a CLI module
            small = small_logo_candidate(p)
            if small and small["id"] == src["id"]:
                out.append(issue("warning", "logo", "logo",
                                 f"favicon is made from '{src['id']}', which looks like your small logo but isn't marked as one",
                                 f"Register '{src['id']}' as layout 'symbol' so every tool uses it as the small logo"))
            elif small:
                out.append(issue("warning", "logo", "logo",
                                 f"favicon is made from the full logo '{src['id']}', but '{small['id']}' looks like a small logo; a full logo is unreadable at 16px",
                                 f"Re-run logo_tools.py favicon --from {small['id']}"))
            else:
                out.append(issue("warning", "logo", "logo",
                                 f"favicon is made from '{src['id']}', not a symbol; a full logo is unreadable at 16px",
                                 "Ask for the brand's small logo (icon, mark, mini version) and rebuild the favicon from it"))
    return out


def primary_id(p):
    pv = primary_logo(p)
    return pv["id"] if pv else None


def check_backgrounds(p):
    out = []
    for b in p.m("backgrounds.items", []) or []:
        for key in ("file", "svg"):
            if b.get(key) and not os.path.exists(p.path(b[key])):
                out.append(issue("error", "backgrounds", "backgrounds", f"background '{b['id']}': {key} is missing ({b[key]})"))
        theme = b.get("theme")
        if theme not in p.themes:
            out.append(issue("error", "backgrounds", "backgrounds", f"background '{b['id']}' is for theme '{theme}', which the brand doesn't have"))
            continue
        c = b["colors"]
        darkest_or_lightest = blend(c["base"], c["ink"], c["opacity"])
        for role in ("text", "text-muted"):
            try:
                fg = p.color(f"color.role.{role}", theme)
            except BrandError:
                continue
            worst = min(contrast(fg, c["base"]), contrast(fg, darkest_or_lightest))
            if worst < 4.5:
                out.append(issue("error", "backgrounds", "backgrounds",
                                 f"background '{b['id']}': {role} drops to {worst:.2f}:1 where the pattern is strongest",
                                 "Lower the pattern opacity or use it only behind large text"))
    return out


def check_iconography(p):
    out = []
    style = p.m("iconography.style")
    if style == "line" and not p.m("iconography.strokeWidth"):
        out.append(issue("error", "iconography", "iconography", "Line icons need a stroke width"))
    if p.m("iconography.source.type") == "folder":
        path = p.m("iconography.source.path")
        if not path or not os.path.isdir(p.path(path)):
            out.append(issue("error", "iconography", "iconography", "Icon folder is declared but not found"))
    return out


def check_voice(p):
    out = []
    use = {w.lower() for w in p.m("voice.wordList.use", []) or []}
    avoid = {w.lower() for w in p.m("voice.wordList.avoid", []) or []}
    both = sorted(use & avoid)
    if both:
        out.append(issue("error", "voice", "voice", f"Words in both 'use' and 'avoid': {', '.join(both)}"))
    examples = p.m("voice.examples", []) or []
    covered = {e.get("audience") for e in examples}
    for a in p.m("voice.audiences", []) or []:
        if a["name"] not in covered:
            out.append(issue("warning", "voice", "voice", f"No example line for audience '{a['name']}'"))
    return out


def check_spacing(p):
    out = []
    try:
        base = resolve(p.base, "spacing.base")["value"]
    except (BrandError, KeyError, TypeError):
        return out
    step = base / 2
    for path, tok in p.base.items():
        if path.startswith("spacing.") and path != "spacing.base":
            try:
                v = resolve(p.base, path)["value"]
            except (BrandError, KeyError, TypeError):
                continue
            if step and (v / step) != int(v / step):
                out.append(issue("warning", "layout", "spacing", f"{path} = {v} is off the {base}px grid"))
    return out


CHECKS = {
    "contrast": check_contrast,
    "font_fallbacks": check_font_fallbacks,
    "fonts": check_fonts,
    "logo": check_logo,
    "iconography": check_iconography,
    "voice": check_voice,
    "spacing": check_spacing,
    "backgrounds": check_backgrounds,
}


def accepted_warnings(pack):
    """Warnings the owner decided to keep, by id: {id: {"reason": ..., "date": ...}}."""
    return {d["id"]: d for d in (pack.m("decisions.acceptedWarnings", []) or []) if d.get("id")}


def run_checks(pack):
    """Every check's issues. Warnings the owner accepted get accepted=True and their reason;
    they stay in the results (so nothing is hidden) but no longer count as warnings."""
    results = {}
    for name, fn in CHECKS.items():
        try:
            results[name] = fn(pack)
        except BrandError as e:
            results[name] = [issue("error", "system", name, str(e))]
    ok = accepted_warnings(pack)
    for v in results.values():
        for i in v:
            if i["severity"] == "warning" and i["id"] in ok:
                i["accepted"] = True
                i["reason"] = ok[i["id"]].get("reason", "")
    return results


def counts(issues):
    """(errors, open warnings, accepted warnings)."""
    e = sum(1 for i in issues if i["severity"] == "error")
    acc = sum(1 for i in issues if i.get("accepted"))
    return e, len(issues) - e - acc, acc


def main():
    ap = argparse.ArgumentParser(description="Check a brand pack's design system")
    ap.add_argument("pack")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    pack = load_pack(a.pack)
    results = run_checks(pack)
    issues = [i for v in results.values() for i in v]
    n_err, n_warn, n_acc = counts(issues)
    if a.json:
        print(json.dumps({"brand": pack.name, "errors": n_err, "warnings": n_warn, "accepted": n_acc, "issues": issues}, indent=2))
    else:
        print(f"Check me: {pack.name}")
        if not issues:
            print("  No issues.")
        for i in issues:
            if i.get("accepted"):
                continue
            print(f"  {i['severity'].upper():7s} {i['id']} [{i['category']}] {i['text']}" + (f"\n          fix: {i['fix']}" if i.get("fix") else ""))
        for i in issues:
            if i.get("accepted"):
                print(f"  ACCEPTED {i['id']} [{i['category']}] {i['text']}\n          reason: {i.get('reason') or '(none given)'}")
        print(f"{n_err} error(s), {n_warn} warning(s)" + (f", {n_acc} accepted by the owner" if n_acc else ""))
    sys.exit(1 if n_err else 0)


if __name__ == "__main__":
    main()
