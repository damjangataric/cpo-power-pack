"""Versioned names for everything the user downloads, so files don't overwrite or shadow each other.

- Brand packs carry the brand's version: vertigoat-brand-v1.0.1.skill. If the brand changed since the last package but its
  version didn't, the patch number goes up first, so one version number never stands for two different brands.
- Working copies (source pack, dashboard) also carry the date and time: vertigoat-source-v1.0.1-2026-12-22-1744.zip.
"""
import datetime as dt
import hashlib
import json
import os

from brandlib import read_json, write_json

# Bookkeeping in brand.json that doesn't change the brand itself.
IGNORED = {"history", "sharing", "pendingDraft", "draft", "$schema", "schemaVersion"}


def fingerprint(root):
    """Short hash of what the brand is: manifest, tokens and assets, without version, dates and history."""
    m = read_json(os.path.join(root, "brand.json"))
    tokens = m.get("tokens") or {}
    files = {tokens.get("base")} | {f for layers in (tokens.get("themes") or {}).values() for f in layers}
    m = {k: v for k, v in m.items() if k not in IGNORED}
    m["brand"] = {k: v for k, v in m.get("brand", {}).items() if k not in ("version", "updated")}
    h = hashlib.sha256(json.dumps(m, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    for rel in sorted(f for f in files if f):
        path = os.path.join(root, rel)
        if os.path.exists(path):
            h.update(rel.encode("utf-8") + json.dumps(read_json(path), sort_keys=True, ensure_ascii=False).encode("utf-8"))
    paths = [os.path.join(r, f) for r, _, fs in os.walk(os.path.join(root, "assets")) for f in fs if f != ".DS_Store"]
    for path in sorted(paths):
        h.update(os.path.relpath(path, root).replace(os.sep, "/").encode("utf-8"))
        with open(path, "rb") as fh:
            h.update(hashlib.sha256(fh.read()).digest())
    return h.hexdigest()[:16]


def bump_if_changed(root):
    """Raise the patch number if the brand changed since it was last packaged under the same version.
    Returns (old, new) when it did, otherwise None."""
    path = os.path.join(root, "brand.json")
    m = read_json(path)
    last, brand = m.get("sharing") or {}, m["brand"]
    version = brand.get("version") or "1.0.0"
    if last.get("version") != version:
        return None
    if last.get("fingerprint"):
        changed = last["fingerprint"] != fingerprint(root)
    else:   # packaged before fingerprints existed: all we have is the dates
        changed = (brand.get("updated") or "") > (last.get("packaged") or "")
    if not changed:
        return None
    major, minor, patch = (int(x) for x in version.split("."))
    new = f"{major}.{minor}.{patch + 1}"
    today = dt.date.today().isoformat()
    brand["version"], brand["updated"] = new, today
    m.setdefault("history", []).append({"date": today, "text": f"Version {new}: changes since v{version} was packaged"})
    write_json(path, m)
    return version, new


def stamp(now=None):
    """Date and time for working copies. Sorts by name in the order they were made."""
    return (now or dt.datetime.now()).strftime("%Y-%m-%d-%H%M%S")
