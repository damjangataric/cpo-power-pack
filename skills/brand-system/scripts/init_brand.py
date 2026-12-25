#!/usr/bin/env python3
"""Start a new, empty brand pack.

Usage:  python init_brand.py <pack_dir> --name "Vertigoat" [--goal basic|advanced|professional]
Creates brand.json, an empty tokens.json and an assets/ folder. Refuses to overwrite an existing brand.json.
"""
import argparse
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import write_json  # noqa: E402


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "brand"


def main():
    ap = argparse.ArgumentParser(description="Start a new brand pack")
    ap.add_argument("pack")
    ap.add_argument("--name", required=True)
    ap.add_argument("--goal", default="basic", choices=["basic", "advanced", "professional"])
    a = ap.parse_args()
    root = os.path.abspath(a.pack)
    if os.path.exists(os.path.join(root, "brand.json")):
        sys.exit(f"brand.json already exists in {root}; not overwriting")
    os.makedirs(os.path.join(root, "assets"), exist_ok=True)
    today = dt.date.today().isoformat()
    write_json(os.path.join(root, "brand.json"), {
        "schemaVersion": "0.2",
        "brand": {"name": a.name, "slug": slugify(a.name), "version": "0.1.0", "updated": today, "goalTier": a.goal},
        "tokens": {"base": "tokens.json", "themes": {"light": []}, "defaultTheme": "light"},
        "logo": {}, "typography": {"fonts": []}, "iconography": {}, "voice": {}, "layout": {}, "imagery": {}, "backgrounds": {},
        "sources": [],
        "history": [{"date": today, "text": "Brand pack started"}],
    })
    write_json(os.path.join(root, "tokens.json"), {})
    print(f"Created {root} (slug: {slugify(a.name)}, goal: {a.goal})")


if __name__ == "__main__":
    main()
