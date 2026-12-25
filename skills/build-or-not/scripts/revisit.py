#!/usr/bin/env python3
"""Start a revisit of an earlier decision. Standard library only.

Copies the earlier decision.json into a new file, records what the earlier call was, and turns its flip facts,
kill criteria and success metrics into checks to go through with the user. The earlier file is not changed.

Usage:
  python revisit.py decision.json -o decision-revisit.json
  python revisit.py decision.json -o decision-revisit.json --date 2027-02-01

Then update the new file (each check's status, new evidence, changed ratings, the call) and render it as usual.
"""
import argparse
import copy
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decision as D  # noqa: E402


def start(old, old_name, today):
    d = copy.deepcopy(old)
    prev_rv = old.get("revisit") if isinstance(old.get("revisit"), dict) else {}
    history = list(prev_rv.get("history") or [])
    if isinstance(prev_rv.get("previous"), dict):
        p = prev_rv["previous"]
        history.append({k: p[k] for k in ("date", "call", "confidence") if p.get(k)})
    v = old.get("verdict") or {}
    previous = {
        "date": old.get("date"),
        "call": v.get("call"),
        "confidence": v.get("confidence"),
        "summary": v.get("summary"),
        "risks": {r.get("risk"): r.get("rating") for r in old.get("risks", []) if r.get("risk")},
        "file": old_name,
    }
    checks = []
    for f in old.get("flip_facts") or []:
        c = {"kind": "flip-fact", "item": f.get("fact"), "status": "open"}
        if f.get("would_change_to"):
            c["would_change_to"] = f["would_change_to"]
        checks.append(c)
    nx = old.get("next") or {}
    for k in nx.get("kill_criteria") or []:
        checks.append({"kind": "kill-criterion", "item": k, "status": "open"})
    for m in nx.get("metrics") or []:
        item = f"{m.get('metric')}: {m.get('target')}" + (f" by {m['by']}" if m.get("by") else "")
        checks.append({"kind": "metric", "item": item, "status": "open"})
    d["revisit"] = {"previous": previous, "checks": checks, "changes": []}
    if history:
        d["revisit"]["history"] = history
    d["date"] = today
    d["status"] = "draft"
    d.pop("decide_by", None)
    d.pop("open_questions", None)   # new results, new questions: offer to go through them again
    return d


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("decision", help="the earlier decision.json")
    ap.add_argument("-o", "--out", required=True, help="the new file (never the earlier one)")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="date of the revisit (default: today)")
    a = ap.parse_args(argv)
    if os.path.abspath(a.out) == os.path.abspath(a.decision):
        print("Write the revisit to a new file, so the earlier decision stays as it was.", file=sys.stderr)
        return 2
    old = D.load(a.decision)
    problems = D.check(old)
    if problems:
        print("The earlier decision.json has problems; fix them first:", file=sys.stderr)
        for p in problems:
            print("-", p, file=sys.stderr)
        return 1
    d = start(old, os.path.basename(a.decision), a.date)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    prev = d["revisit"]["previous"]
    print(f"Wrote {a.out}: revisit of the {prev['date']} decision ({prev['call']}, {prev.get('confidence')} confidence).")
    checks = d["revisit"]["checks"]
    if checks:
        print("Go through each with the user (status: open, holds or triggered, with what was found):")
        for c in checks:
            print(f"  - {c['kind']}: {c['item']}")
    else:
        print("The earlier decision listed no flip facts, kill criteria or metrics: ask what has changed since.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
