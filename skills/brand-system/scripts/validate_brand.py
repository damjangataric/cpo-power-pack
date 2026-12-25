#!/usr/bin/env python3
"""Validate a brand pack: manifest and token files against the schemas, file references, and token aliases.

Usage:  python validate_brand.py <pack_dir> [--json]
Exit code 0 = valid, 1 = errors found. Needs `jsonschema` (pip install jsonschema) for schema checks;
without it, schema checks are skipped with a warning and the rest still runs.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import (SKILL_DIR, BrandError, alias_target, flatten, is_alias,  # noqa: E402
                      read_json, resolve)

SCHEMAS = os.path.join(SKILL_DIR, "schemas")


def schema_errors(instance, schema_file, label):
    try:
        import jsonschema
    except ImportError:
        return [], [f"jsonschema not installed: skipped schema check for {label}"]
    schema = read_json(os.path.join(SCHEMAS, schema_file))
    v = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    errs = []
    for e in sorted(v.iter_errors(instance), key=lambda e: list(e.path)):
        where = "/".join(str(p) for p in e.path) or "(root)"
        errs.append(f"{label}: {where}: {e.message}")
    return errs, []


def validate(root):
    errors, warnings = [], []
    root = os.path.abspath(root)
    mpath = os.path.join(root, "brand.json")
    if not os.path.exists(mpath):
        return [f"no brand.json in {root}"], []
    try:
        manifest = read_json(mpath)
    except json.JSONDecodeError as e:
        return [f"brand.json is not valid JSON: {e}"], []

    e, w = schema_errors(manifest, "brand.schema.json", "brand.json")
    errors += e
    warnings += w

    # token files
    tok = manifest.get("tokens", {})
    files = [tok.get("base", "tokens.json")] + [f for layers in (tok.get("themes") or {}).values() for f in layers]
    trees = {}
    for f in dict.fromkeys(files):
        p = os.path.join(root, f)
        if not os.path.exists(p):
            errors.append(f"token file not found: {f}")
            continue
        try:
            trees[f] = read_json(p)
        except json.JSONDecodeError as ex:
            errors.append(f"{f} is not valid JSON: {ex}")
            continue
        e, w = schema_errors(trees[f], "tokens.schema.json", f)
        errors += e
        warnings += [x for x in w if x not in warnings]

    default_theme = tok.get("defaultTheme")
    if default_theme and default_theme not in (tok.get("themes") or {}):
        errors.append(f"defaultTheme '{default_theme}' is not one of the themes")

    # aliases: every theme must resolve every token
    base = flatten(trees.get(tok.get("base", "tokens.json"), {}))
    for tname, layers in (tok.get("themes") or {}).items():
        merged = dict(base)
        for layer in layers:
            merged.update(flatten(trees.get(layer, {})))
        for path, t in merged.items():
            vals = [t["$value"]] + (list(t["$value"].values()) if isinstance(t["$value"], dict) else [])
            for v in vals:
                if is_alias(v):
                    try:
                        resolve(merged, alias_target(v))
                    except BrandError as ex:
                        errors.append(f"theme '{tname}': {path} -> {v}: {ex}")
                    else:
                        want = t.get("$type")
                        got = merged[alias_target(v)].get("$type")
                        if v is t["$value"] and want and got and want != got:
                            errors.append(f"theme '{tname}': {path} is {want} but points to a {got} token")
            if t.get("$type") is None:
                warnings.append(f"{path} has no $type (set it on the token or its group)")

    # files referenced by the manifest
    refs = []
    logo = manifest.get("logo") or {}
    if manifest.get("schemaVersion") == "0.1" or any(k in logo for k in ("primary", "mono", "inverse", "mark")):
        errors.append("logo uses the 0.1 layout (primary/mono/inverse/mark). Since 0.2 every file is an entry in logo.variants "
                      "with layout and colour; re-add them with brand_edit.py logo")
    ids = [v.get("id") for v in logo.get("variants", [])]
    if len(ids) != len(set(ids)):
        errors.append("logo.variants has duplicate ids")
    if logo.get("variants") and sum(1 for v in logo["variants"] if v.get("primary")) != 1:
        warnings.append("exactly one logo variant should be marked primary")
    for v in logo.get("variants", []):
        refs.append((f"logo '{v.get('id')}'", v.get("file")))
    fav = logo.get("favicon") or {}
    for k in ("svg", "ico"):
        if fav.get(k):
            refs.append((f"favicon {k}", fav[k]))
    for size, f in (fav.get("png") or {}).items():
        refs.append((f"favicon {size}px", f))
    for b in (manifest.get("backgrounds") or {}).get("items", []):
        for k in ("file", "svg"):
            if b.get(k):
                refs.append((f"background '{b.get('id')}'", b[k]))
    for f in (manifest.get("imagery") or {}).get("examples", []):
        refs.append(("imagery.examples", f))
    for font in (manifest.get("typography") or {}).get("fonts", []):
        for f in font.get("files", []):
            refs.append((f"font {font['family']}", f))
    icon_path = ((manifest.get("iconography") or {}).get("source") or {}).get("path")
    if icon_path:
        refs.append(("iconography.source.path", icon_path))
    for label, f in refs:
        if f and not os.path.exists(os.path.join(root, f)):
            errors.append(f"{label}: file not found: {f}")

    return errors, sorted(set(warnings), key=warnings.index)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pack")
    ap.add_argument("--json", action="store_true", help="print a JSON result")
    a = ap.parse_args()
    errors, warnings = validate(a.pack)
    if a.json:
        print(json.dumps({"valid": not errors, "errors": errors, "warnings": warnings}, indent=2))
    else:
        for w in warnings:
            print("WARN ", w)
        for e in errors:
            print("ERROR", e)
        print("valid" if not errors else f"{len(errors)} error(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
