#!/usr/bin/env python3
"""Score a brand pack against the coverage grid and write state.json, the data the dashboard reads.

Each category gets a depth (0 Missing, 1 Defined, 2 Systematic, 3 Enforced). Depth is cumulative:
a category reaches depth N only when every criterion at depths 1..N is met. Tier badges
(Basic / Advanced / Professional) are earned from minimum depths. "Verified" means check me found no errors.

Usage:  python score_coverage.py <pack_dir> [-o state.json] [--print]
"""
import argparse
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import SKILL_DIR, count_tokens, load_pack, logo_variants, read_json, write_json  # noqa: E402
from check_system import counts, run_checks  # noqa: E402

RULES = read_json(os.path.join(SKILL_DIR, "rules", "coverage.json"))
STEPS = read_json(os.path.join(SKILL_DIR, "rules", "next-steps.json"))["steps"]


def hub_info(n, brand, errors):
    """Add what the dashboard hub shows for a next step: why, minutes, what to prepare, and a ready prompt."""
    if n["category"] == "check":
        n.update(kind="decision", minutes=max(2, 2 * errors), why="Errors break something for the people using the brand, like unreadable text.",
                 prepare="Nothing. Each error comes with a proposed fix.",
                 prompt=f"Check me for {brand}: walk me through the errors one at a time, with a fix for each.")
    elif n["category"] == "draft":
        n.update(kind="decision", minutes=5, why="Proposals only count once you say yes; until then they stay in the draft.",
                 prepare="Nothing. I'll show them one category at a time.",
                 prompt=f"Show me the proposals waiting in the {brand} draft, one category at a time.")
    else:
        n.update(STEPS.get(n["criterion"], {}))
        n["prompt"] = f"Next step for {brand}: {n['label'][0].lower() + n['label'][1:]}."
    return n


def _present(v):
    return v not in (None, "", [], {})


def evaluate(test, pack, checks):
    if "anyOf" in test:
        return any(evaluate(t, pack, checks) for t in test["anyOf"])
    if "allOf" in test:
        return all(evaluate(t, pack, checks) for t in test["allOf"])
    if "manifest" in test:
        v = pack.m(test["manifest"])
        if "minItems" in test:
            return isinstance(v, list) and len(v) >= test["minItems"]
        return _present(v)
    if "tokens" in test:
        return count_tokens(pack.base, test["tokens"]) >= test.get("minTokens", 1)
    if "tokensAll" in test:
        return all(p in pack.base for p in test["tokensAll"])
    if "minThemes" in test:
        return len(pack.themes) >= test["minThemes"]
    if "logoVariant" in test:
        # Any variant whose attributes match every key given (an empty filter = any logo at all).
        want = test["logoVariant"]
        return any(all(v.get(k) == val for k, val in want.items()) for v in logo_variants(pack))
    if "background" in test:
        return any(b.get("theme") == test["background"]["theme"] for b in pack.m("backgrounds.items", []) or [])
    if "backgroundSizes" in test:
        return len({b.get("size") for b in pack.m("backgrounds.items", []) or [] if b.get("size")}) >= test["backgroundSizes"]
    if "check" in test:
        return not any(i["severity"] == "error" for i in checks.get(test["check"], []))
    raise ValueError(f"unknown test: {test}")


def score(pack, with_draft=True):
    checks = run_checks(pack)
    cats = []
    for c in RULES["categories"]:
        crit = [dict(id=k["id"], label=k["label"], action=k.get("action", k["label"]), depth=k["depth"],
                     met=evaluate(k["test"], pack, checks), isCheck="check" in k["test"]) for k in c["criteria"]]
        # A passing check means nothing if there is nothing to check yet.
        for k in crit:
            if k["isCheck"]:
                k["met"] = k["met"] and all(x["met"] for x in crit if not x["isCheck"] and x["depth"] <= k["depth"])
        depth = 0
        for d in range(1, c["maxDepth"] + 1):
            if all(k["met"] for k in crit if k["depth"] == d):
                depth = d
            else:
                break
        cats.append(dict(id=c["id"], label=c["label"], depth=depth, maxDepth=c["maxDepth"],
                         depthLabel=RULES["depthLabels"][depth], criteria=crit))
    by_id = {c["id"]: c for c in cats}

    tiers = RULES["tiers"]
    earned = None
    for t in tiers:
        if all(by_id[k]["depth"] >= v for k, v in t["requires"].items()):
            earned = t
    goal_id = pack.m("brand.goalTier") or "basic"
    goal = next(t for t in tiers if t["id"] == goal_id)
    earned_idx = tiers.index(earned) if earned else -1
    goal_reached = earned_idx >= tiers.index(goal)
    target = goal if not goal_reached else (tiers[earned_idx + 1] if earned_idx + 1 < len(tiers) else None)

    issues = [i for v in checks.values() for i in v]
    errors = [i for i in issues if i["severity"] == "error"]

    # Next steps: check-me errors first, then unmet criteria toward the target tier,
    # then (once every tier is earned) whatever deepens categories toward their max.
    nxt = []
    if errors:
        nxt.append(dict(category="check", label=f"Fix {len(errors)} error(s) from check me", criterion=None))
    wants = target["requires"] if target else {}
    seen = set()
    for pass_wants in (wants, {c["id"]: c["maxDepth"] for c in cats}):
        for c in cats:
            need = pass_wants.get(c["id"], 0)
            for k in c["criteria"]:
                if not k["met"] and not k["isCheck"] and c["depth"] < k["depth"] <= need and k["id"] not in seen:
                    seen.add(k["id"])
                    nxt.append(dict(category=c["id"], categoryLabel=c["label"], label=k["action"], criterion=k["id"],
                                    forTier=pass_wants is wants and target is not None))

    # Spread the first items across categories (one per category per round) so Next isn't three colour tasks.
    head = [n for n in nxt if n["category"] == "check"]
    rest = [n for n in nxt if n["category"] != "check"]
    rounds = {}
    for n in rest:
        rounds.setdefault(n["category"], []).append(n)
    interleaved = []
    while any(rounds.values()):
        for cat in list(rounds):
            if rounds[cat]:
                interleaved.append(rounds[cat].pop(0))
    # keep tier-required items ahead of "nice to have" items
    nxt = head + [n for n in interleaved if n.get("forTier")] + [n for n in interleaved if not n.get("forTier")]

    # An open draft comes first: proposals only help once the owner says yes.
    draft = None
    if with_draft and pack.m("pendingDraft"):
        try:
            from draft import status as draft_status
            draft = draft_status(pack.root)
        except Exception as e:  # a broken draft must not break scoring
            draft = {"error": str(e)}
        if draft and draft.get("categories"):
            gain = draft["ifAccepted"]
            n = len(draft["categories"])
            label = (f"Review the {n} proposal{'s' if n != 1 else ''} waiting in your draft ({', '.join(draft['categories'])})"
                     + (f": accepting {'them' if n != 1 else 'it'} gets you to {gain['tier']}" if gain.get("tier") and gain["tier"] != draft["current"]["tier"] else ""))
            waiting = set(draft["categories"])
            nxt = [n for n in nxt if n["category"] not in waiting]
            nxt.insert(0, dict(category="draft", categoryLabel="Draft", label=label, criterion=None, forTier=True))

    for n in nxt:
        hub_info(n, pack.name, len(errors))

    total = sum(c["maxDepth"] for c in cats)
    met = sum(c["depth"] for c in cats)
    history = list(reversed(pack.m("history", []) or []))

    return {
        "schemaVersion": "0.1",
        "generated": dt.datetime.now().isoformat(timespec="minutes"),
        "brand": {k: pack.m(f"brand.{k}") for k in ("name", "slug", "version", "fictional")},
        "goal": {"id": goal["id"], "label": goal["label"], "reached": goal_reached},
        "tier": {"id": earned["id"], "label": earned["label"]} if earned else None,
        "nextTier": {"id": target["id"], "label": target["label"], "requires": target["requires"]} if target else None,
        "verified": not errors and earned is not None,
        "progress": {"filled": met, "cells": total, "percent": round(100 * met / total)},
        "categories": cats,
        "next": nxt[:3],
        "nextAll": nxt,
        "done": history[:5],
        "draft": draft,
        "checks": dict(zip(("errors", "warnings", "accepted"), counts(issues)), issues=issues,
                       areas=len(checks), areasClean=sum(1 for v in checks.values() if not any(not i.get("accepted") for i in v))),
        "theme": {
            "colour": "brand" if by_id["colour"]["depth"] >= 1 else "default",
            "typography": "brand" if by_id["typography"]["depth"] >= 1 else "default",
            "logo": "brand" if by_id["logo"]["depth"] >= 1 else "none",
        },
    }


def main():
    ap = argparse.ArgumentParser(description="Score a brand pack's coverage")
    ap.add_argument("pack")
    ap.add_argument("-o", "--out", help="write state.json here (default: <pack>/state.json)")
    ap.add_argument("--print", action="store_true", help="print a text summary")
    a = ap.parse_args()
    pack = load_pack(a.pack)
    state = score(pack)
    out = a.out or os.path.join(pack.root, "state.json")
    write_json(out, state)
    if True:
        t = state["tier"]["label"] if state["tier"] else "No tier yet"
        print(f"{state['brand']['name']}: {t}  (goal {state['goal']['label']}, {state['progress']['percent']}% covered)"
              + ("  ✓ verified" if state["verified"] else (f"  {state['checks']['errors']} check error(s)" if state["checks"]["errors"] else "")))
        for c in state["categories"]:
            bar = "■" * c["depth"] + "□" * (c["maxDepth"] - c["depth"])
            print(f"  {c['label']:18s} {bar:4s} {c['depthLabel']}")
        if state["next"]:
            print("  Next:")
            for n in state["next"]:
                tag = ("waiting for your yes" if n["category"] == "draft" else "fix first" if n["category"] == "check"
                       else f"needed for {state['nextTier']['label']}" if n.get("forTier") and state["nextTier"]
                       else "beyond the next tier" if state["nextTier"] else "deepens the system")
                print(f"    - {n['label']}  ({tag})")
        print("  (Coverage % = share of the whole grid that is filled, not progress toward the goal tier.)")
        print(f"  wrote {out}")


if __name__ == "__main__":
    main()
