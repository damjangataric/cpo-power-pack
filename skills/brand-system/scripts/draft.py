#!/usr/bin/env python3
"""Keep proposals in a separate draft until the brand owner says yes, and help them finish it.

  start   <pack>                    copy the pack to <pack>-draft/; make proposals there (brand_edit.py, logo_tools.py, backgrounds.py)
  status  <pack> [--json]           what's waiting: changed categories, how long, and the tier the brand reaches if accepted
  accept  <pack> [--only a,b]       move confirmed categories into the real pack (all by default)
  discard <pack> [--only a,b]       drop proposals (reset those categories in the draft to the real pack)

The real pack records the open draft in brand.json → pendingDraft, so the dashboard, score_coverage.py and the
next session can remind the owner. Categories: logo, colour, typography, iconography, voice, layout, imagery, backgrounds.
"""
import argparse
import datetime as dt
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import CATEGORY_PARTS, read_json, write_json  # noqa: E402
from validate_brand import validate  # noqa: E402


def draft_dir(root):
    m = read_json(os.path.join(root, "brand.json"))
    pd = m.get("pendingDraft")
    return (os.path.normpath(os.path.join(root, pd["path"])) if pd else None), m


def token_groups(root, m):
    """{theme file: tree} for the base file and all theme layers."""
    files = [m["tokens"]["base"]] + [f for layers in (m["tokens"].get("themes") or {}).values() for f in layers]
    return {f: (read_json(os.path.join(root, f)) if os.path.exists(os.path.join(root, f)) else {}) for f in dict.fromkeys(files)}


def asset_digest(root, rel):
    out = {}
    base = os.path.join(root, rel)
    if os.path.isdir(base):
        for r, _, fs in os.walk(base):
            for f in fs:
                p = os.path.join(r, f)
                out[os.path.relpath(p, root)] = os.path.getsize(p)
    return out


def changed_categories(real, draft):
    rm, dm = read_json(os.path.join(real, "brand.json")), read_json(os.path.join(draft, "brand.json"))
    rt, dt_ = token_groups(real, rm), token_groups(draft, dm)
    changed = []
    for cat, parts in CATEGORY_PARTS.items():
        diff = any(rm.get(k) != dm.get(k) for k in parts["manifest"])
        for f in set(rt) | set(dt_):
            if any((rt.get(f) or {}).get(g) != (dt_.get(f) or {}).get(g) for g in parts["tokens"]):
                diff = True
        if cat == "colour" and (rm["tokens"].get("themes") != dm["tokens"].get("themes")):
            diff = True
        if any(asset_digest(real, a) != asset_digest(draft, a) for a in parts["assets"]):
            diff = True
        if diff:
            changed.append(cat)
    return changed


def copy_categories(src, dst, cats):
    sm, dm = read_json(os.path.join(src, "brand.json")), read_json(os.path.join(dst, "brand.json"))
    st, dtk = token_groups(src, sm), token_groups(dst, dm)
    for cat in cats:
        parts = CATEGORY_PARTS[cat]
        for k in parts["manifest"]:
            if k in sm:
                dm[k] = sm[k]
            else:
                dm.pop(k, None)
        for f, tree in st.items():
            target = dtk.setdefault(f, {})
            for g in parts["tokens"]:
                if g in tree:
                    target[g] = tree[g]
                else:
                    target.pop(g, None)
        if cat == "colour":
            dm["tokens"]["themes"] = sm["tokens"].get("themes", dm["tokens"].get("themes"))
            for f in dtk:
                if f not in st and f != dm["tokens"]["base"]:
                    pass
        for a in parts["assets"]:
            s_a, d_a = os.path.join(src, a), os.path.join(dst, a)
            if os.path.isdir(s_a):
                os.makedirs(d_a, exist_ok=True)
                for r, _, fs in os.walk(s_a):
                    for f in fs:
                        sp = os.path.join(r, f)
                        dp = os.path.join(d_a, os.path.relpath(sp, s_a))
                        os.makedirs(os.path.dirname(dp), exist_ok=True)
                        shutil.copyfile(sp, dp)
    write_json(os.path.join(dst, "brand.json"), dm)
    for f, tree in dtk.items():
        if f in st or tree:
            write_json(os.path.join(dst, f), tree)


def status(root):
    d, m = draft_dir(root)
    if not d or not os.path.isdir(d):
        return None
    from brandlib import load_pack
    from score_coverage import score
    cats = changed_categories(root, d)
    started = m["pendingDraft"]["started"]
    age = (dt.date.today() - dt.date.fromisoformat(started)).days
    now, then = score(load_pack(root), with_draft=False), score(load_pack(d), with_draft=False)
    return {"path": os.path.relpath(d, root), "started": started, "ageDays": age, "categories": cats,
            "current": {"tier": now["tier"]["label"] if now["tier"] else None, "percent": now["progress"]["percent"]},
            "ifAccepted": {"tier": then["tier"]["label"] if then["tier"] else None, "percent": then["progress"]["percent"],
                           "checkErrors": then["checks"]["errors"]}}


def cmd_start(a):
    root = os.path.abspath(a.pack)
    d, m = draft_dir(root)
    if d and os.path.isdir(d):
        sys.exit(f"a draft is already open: {d}")
    d = root.rstrip("/") + "-draft"
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(root, d, ignore=shutil.ignore_patterns("state.json", "dashboard.html"))
    today = dt.date.today().isoformat()
    dm = read_json(os.path.join(d, "brand.json"))
    dm.pop("pendingDraft", None)
    dm["draft"] = {"of": os.path.relpath(root, d), "started": today}
    write_json(os.path.join(d, "brand.json"), dm)
    m["pendingDraft"] = {"path": os.path.relpath(d, root), "started": today}
    write_json(os.path.join(root, "brand.json"), m)
    print(f"draft started: {d}\nMake every proposal in the draft, then show the user `draft.py status` and ask for a yes.")


def cmd_status(a):
    st = status(os.path.abspath(a.pack))
    if a.json:
        print(json.dumps(st, indent=2))
        return
    if not st:
        print("no open draft")
        return
    age = "today" if st["ageDays"] == 0 else f"{st['ageDays']} day{'s' if st['ageDays'] != 1 else ''} ago"
    print(f"Draft started {age}, waiting for a yes on: {', '.join(st['categories']) or 'nothing (no differences)'}")
    cur, nxt = st["current"], st["ifAccepted"]
    print(f"Now: {cur['tier'] or 'no tier'} ({cur['percent']}%). If accepted: {nxt['tier'] or 'no tier'} ({nxt['percent']}%)"
          + (f", with {nxt['checkErrors']} check error(s) to fix" if nxt["checkErrors"] else ""))


def finish(root, m, cats_left):
    if not cats_left:
        m.pop("pendingDraft", None)
        write_json(os.path.join(root, "brand.json"), m)
        print("draft closed (nothing left waiting). The draft folder can be deleted.")


def cmd_accept(a):
    root = os.path.abspath(a.pack)
    d, m = draft_dir(root)
    if not d:
        sys.exit("no open draft")
    cats = changed_categories(root, d)
    pick = [c for c in (a.only.split(",") if a.only else cats) if c in cats]
    if not pick:
        sys.exit("nothing to accept")
    copy_categories(d, root, pick)
    m = read_json(os.path.join(root, "brand.json"))
    from brand_edit import confirm_generated
    confirm_generated(m, logo_ids=[v["id"] for v in (m.get("logo") or {}).get("variants", [])] if "logo" in pick else None,
                      backgrounds="backgrounds" in pick)
    m.setdefault("history", []).append({"date": dt.date.today().isoformat(), "text": "Accepted proposals: " + ", ".join(pick)})
    v = [int(x) for x in m["brand"].get("version", "0.1.0").split(".")]
    m["brand"]["version"] = f"{v[0]}.{v[1] + 1}.0"
    write_json(os.path.join(root, "brand.json"), m)
    errs, _ = validate(root)
    for e in errs:
        print("ERROR", e)
    print("accepted: " + ", ".join(pick))
    finish(root, read_json(os.path.join(root, "brand.json")), changed_categories(root, d))


def cmd_discard(a):
    root = os.path.abspath(a.pack)
    d, m = draft_dir(root)
    if not d:
        sys.exit("no open draft")
    cats = changed_categories(root, d)
    pick = [c for c in (a.only.split(",") if a.only else cats) if c in cats]
    copy_categories(root, d, pick)
    print("discarded: " + (", ".join(pick) or "nothing"))
    finish(root, m, changed_categories(root, d))


def main():
    ap = argparse.ArgumentParser(description="Draft proposals", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("start"); p.add_argument("pack"); p.set_defaults(fn=cmd_start)
    p = sp.add_parser("status"); p.add_argument("pack"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_status)
    p = sp.add_parser("accept"); p.add_argument("pack"); p.add_argument("--only"); p.set_defaults(fn=cmd_accept)
    p = sp.add_parser("discard"); p.add_argument("pack"); p.add_argument("--only"); p.set_defaults(fn=cmd_discard)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
