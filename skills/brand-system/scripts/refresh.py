#!/usr/bin/env python3
"""Refresh everything the user sees after a change: validate, check, score and render the dashboard.

Run it after every notable change (something confirmed or accepted, a file added, a draft started,
accepted or discarded, a check run, a package built), once at the end of the turn:

  python scripts/refresh.py <pack>

Prints one line on what changed since the last refresh, then the dashboard path.
Then show the dashboard again: update the same artifact, don't make a new one.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(script, *args):
    r = subprocess.run([sys.executable, os.path.join(HERE, script), *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def summary(st):
    if not st:
        return None
    return {"tier": (st.get("tier") or {}).get("label"), "percent": st["progress"]["percent"],
            "errors": st["checks"]["errors"], "warnings": st["checks"]["warnings"],
            "draft": bool(st.get("draft"))}


def describe(before, after):
    if before is None:
        return "first dashboard"
    parts = []
    if before["tier"] != after["tier"]:
        parts.append(f"tier {before['tier'] or 'none'} → {after['tier'] or 'none'}")
    if before["percent"] != after["percent"]:
        parts.append(f"{before['percent']}% → {after['percent']}%")
    for k in ("errors", "warnings"):
        if before[k] != after[k]:
            parts.append(f"{k} {before[k]} → {after[k]}")
    if before["draft"] != after["draft"]:
        parts.append("draft opened" if after["draft"] else "draft closed")
    return ", ".join(parts) or "no change in tier, coverage or checks"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pack")
    a = ap.parse_args()
    state_path = os.path.join(a.pack, "state.json")
    before = None
    if os.path.exists(state_path):
        try:
            with open(state_path, encoding="utf-8") as fh:
                before = summary(json.load(fh))
        except (ValueError, KeyError):
            before = None

    code, out = run("validate_brand.py", a.pack)
    if code:
        print("Not refreshed: the pack doesn't validate. Fix this first:\n" + out)
        sys.exit(1)
    code, out = run("score_coverage.py", a.pack, "-o", state_path)   # runs every check too
    if code:
        print("Scoring failed:\n" + out)
        sys.exit(1)
    with open(state_path, encoding="utf-8") as fh:
        st = json.load(fh)
    after = summary(st)
    changed = describe(before, after)
    st["changed"] = changed
    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(st, fh, indent=2, ensure_ascii=False)
    dash = os.path.join(a.pack, "dashboard.html")
    code, out = run("render_dashboard.py", a.pack, "-o", dash, "--changed", changed)
    if code:
        print("Rendering failed:\n" + out)
        sys.exit(1)

    tier = after["tier"] or "no tier yet"
    print(f"{tier} · {after['percent']}% · {after['errors']} errors · {after['warnings']} warnings"
          f"{' · draft waiting' if after['draft'] else ''} | changed: {changed}")
    print(f"dashboard: {dash}")


if __name__ == "__main__":
    main()
