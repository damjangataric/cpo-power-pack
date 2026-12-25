#!/usr/bin/env python3
"""Load and check a decision.json file. Standard library only.

The JSON file is the saved state of a build-or-not run: Claude writes it, render.py turns it into the page.
check() returns a list of problems; an empty list means the file is fine to render.

Usage:
  python decision.py path/to/decision.json      print problems, exit 1 if any
"""
import json
import sys

LEVELS = ("feature", "epic", "product")
CALLS = ("build", "build-smaller", "not-yet", "dont-build")
CONFIDENCE = ("low", "medium", "high")
RISKS = ("value", "usability", "feasibility", "viability")
RATINGS = ("low", "medium", "high")
STATUSES = ("draft", "final")
OPEN_ANSWERS = ("later", "no", "done")   # what the user said to "Go through what's still open?"
STRENGTHS = {
    0: "Assumption",
    1: "Opinion",
    2: "Anecdote",
    3: "Data",
    4: "Tested",
}
# Evidence a level needs before a "build" call is well supported (PLAN section 5).
KEY_RISKS = {"feature": ("value",), "epic": ("value",), "product": ("value", "viability")}
BUILD_BAR = {"feature": 2, "epic": 3, "product": 3}
# Revisits: what an earlier decision said would change the call, and where each item stands now.
CHECK_KINDS = ("flip-fact", "kill-criterion", "metric")
CHECK_STATES = ("open", "holds", "triggered")
CHECK_WORDS = {
    "flip-fact": {"open": "Not known yet", "holds": "Checked: the call holds", "triggered": "Came true"},
    "kill-criterion": {"open": "Not checked yet", "holds": "Not hit", "triggered": "Hit"},
    "metric": {"open": "No result yet", "holds": "On track", "triggered": "Missed"},
}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _need(d, key, where, problems, kind=str):
    v = d.get(key)
    if v is None or (kind is str and not str(v).strip()):
        problems.append(f"{where}.{key} is missing")
        return None
    if not isinstance(v, kind):
        problems.append(f"{where}.{key} should be {kind.__name__}")
        return None
    return v


def _enum(value, allowed, where, problems):
    if value is not None and value not in allowed:
        problems.append(f"{where} is {value!r}; use one of {', '.join(allowed)}")


def evidence_index(d):
    return {e.get("id"): e for e in d.get("evidence", []) if isinstance(e, dict)}


def strongest(d, ids):
    """The strongest evidence level among the cited ids, or 0 (assumption) when nothing is cited."""
    idx = evidence_index(d)
    levels = [idx[i].get("strength", 0) for i in ids or [] if i in idx]
    return max(levels) if levels else 0


def check(d):
    p = []
    if not isinstance(d, dict):
        return ["the file should hold one JSON object"]
    for key in ("title", "question", "date"):
        _need(d, key, "decision", p)
    _enum(d.get("level"), LEVELS, "decision.level", p)
    if d.get("level") is None:
        p.append("decision.level is missing")
    _enum(d.get("status", "draft"), STATUSES, "decision.status", p)
    _enum(d.get("open_questions"), OPEN_ANSWERS, "decision.open_questions", p)

    v = _need(d, "verdict", "decision", p, dict) or {}
    _enum(v.get("call"), CALLS, "verdict.call", p)
    _enum(v.get("confidence"), CONFIDENCE, "verdict.confidence", p)
    for key in ("call", "confidence", "summary"):
        if not v.get(key):
            p.append(f"verdict.{key} is missing")

    reasons = d.get("reasons") or []
    if not 1 <= len(reasons) <= 5:
        p.append("reasons: give 1 to 5 key reasons")

    ids = set()
    for i, e in enumerate(d.get("evidence", [])):
        where = f"evidence[{i}]"
        eid = _need(e, "id", where, p)
        if eid in ids:
            p.append(f"{where}.id {eid!r} is used twice")
        ids.add(eid)
        _need(e, "claim", where, p)
        _need(e, "source", where, p)
        s = e.get("strength")
        if s not in STRENGTHS:
            p.append(f"{where}.strength should be 0-4 (0 assumption, 1 opinion, 2 anecdote, 3 data, 4 tested)")

    def cited(obj, where):
        for ref in obj.get("evidence", []) or []:
            if ref not in ids:
                p.append(f"{where} cites {ref!r}, which is not in the evidence list")

    seen = set()
    for i, r in enumerate(d.get("risks", [])):
        where = f"risks[{i}]"
        _enum(r.get("risk"), RISKS, f"{where}.risk", p)
        _enum(r.get("rating"), RATINGS, f"{where}.rating", p)
        _need(r, "summary", where, p)
        seen.add(r.get("risk"))
        cited(r, where)
        for j, a in enumerate(r.get("by_audience") or []):
            w = f"{where}.by_audience[{j}]"
            _need(a, "audience", w, p)
            _enum(a.get("rating"), RATINGS, f"{w}.rating", p)
            _need(a, "summary", w, p)
            cited(a, w)
    missing = [r for r in RISKS if r not in seen]
    if missing:
        p.append(f"risks: rate all four risks; missing {', '.join(missing)}")

    for key in ("problem", "fit", "cost"):
        if isinstance(d.get(key), dict):
            cited(d[key], key)
    for i, r in enumerate(d.get("reasons", [])):
        if isinstance(r, dict):
            cited(r, f"reasons[{i}]")

    for i, ev in enumerate(d.get("evidence", [])):
        claim = str(ev.get("claim", "")).strip().lower()
        if claim.startswith(("no ", "none ", "there is no", "we have no", "nobody ")):
            p.append(f"evidence[{i}] describes something missing ({ev.get('claim')!r}); put it in gaps, not evidence")
    if d.get("gaps") is not None and not isinstance(d.get("gaps"), list):
        p.append("gaps should be a list of strings")

    _enum(d.get("audience", "external"), ("internal", "external", "both"), "decision.audience", p)
    dif = d.get("differentiator")
    if dif is not None:
        if not isinstance(dif, dict) or not dif.get("text"):
            p.append("differentiator needs a text")
        elif dif.get("risk") is not None:
            _enum(dif.get("risk"), RISKS, "differentiator.risk", p)
    for key in d.get("skipped") or []:
        if d.get(key) not in (None, "", []):
            p.append(f"{key} was skipped by the user but has a value ({d.get(key)!r}); leave it out instead of guessing")

    _check_revisit(d, ids, p)
    _check_ai_bar(d, ids, p)
    _check_score(d, ids, p)

    call = v.get("call")
    if call == "not-yet" and not d.get("flip_facts"):
        p.append("a 'not-yet' verdict must list the flip_facts that would decide it")
    if call in ("build", "build-smaller") and not (d.get("next") or {}).get("metrics"):
        p.append("next.metrics: a build call needs at least one success metric")
    if call in ("build", "build-smaller") and not (d.get("next") or {}).get("kill_criteria"):
        p.append("next.kill_criteria: a build call needs at least one kill criterion")
    return p


def _check_revisit(d, ids, p):
    rv = d.get("revisit")
    if rv is None:
        return
    if not isinstance(rv, dict):
        p.append("revisit should be an object (start it with scripts/revisit.py)")
        return
    prev = rv.get("previous")
    if not isinstance(prev, dict):
        p.append("revisit.previous is missing (start the revisit with scripts/revisit.py old.json)")
    else:
        for key in ("date", "call"):
            if not prev.get(key):
                p.append(f"revisit.previous.{key} is missing")
        _enum(prev.get("call"), CALLS, "revisit.previous.call", p)
        _enum(prev.get("confidence"), CONFIDENCE, "revisit.previous.confidence", p)
        if prev.get("date") and d.get("date") and str(prev["date"]) > str(d["date"]):
            p.append("revisit.previous.date is later than this decision's date")
    for i, c in enumerate(rv.get("checks") or []):
        where = f"revisit.checks[{i}]"
        _need(c, "item", where, p)
        _enum(c.get("kind"), CHECK_KINDS, f"{where}.kind", p)
        _enum(c.get("status", "open"), CHECK_STATES, f"{where}.status", p)
        for ref in c.get("evidence") or []:
            if ref not in ids:
                p.append(f"{where} cites {ref!r}, which is not in the evidence list")
        if c.get("status", "open") != "open" and not c.get("evidence") and not c.get("result"):
            p.append(f"{where} is {c.get('status')!r} but says neither what was found (result) nor where (evidence)")
    for i, c in enumerate(rv.get("changes") or []):
        where = f"revisit.changes[{i}]"
        if not isinstance(c, dict) or not c.get("text"):
            p.append(f"{where} needs a text")
            continue
        for ref in c.get("evidence") or []:
            if ref not in ids:
                p.append(f"{where} cites {ref!r}, which is not in the evidence list")


def _check_ai_bar(d, ids, p):
    bar = d.get("ai_bar")
    if bar is None:
        return
    if not isinstance(bar, dict):
        p.append("ai_bar should be an object")
        return
    if not bar.get("proposed_by"):
        p.append("ai_bar.proposed_by is missing: say whose draft the bar is (the user, a named role, or \"Claude, not agreed\")")
    fms = bar.get("failure_modes") or []
    if not 1 <= len(fms) <= 10:
        p.append("ai_bar.failure_modes: give 1 to 10 ways the feature can fail")
    for i, fm in enumerate(fms):
        where = f"ai_bar.failure_modes[{i}]"
        _need(fm, "name", where, p)
        _need(fm, "definition", where, p)
        t = fm.get("target")
        if not isinstance(t, (int, float)) or isinstance(t, bool) or not 0 <= t <= 100:
            p.append(f"{where}.target should be the pass rate needed before launch, 0-100")
        for ref in fm.get("evidence") or []:
            if ref not in ids:
                p.append(f"{where} cites {ref!r}, which is not in the evidence list")


# Optional score (ICE or RICE): a familiar summary of the assessment, never a replacement for it.
# Confidence is not typed in: it comes from the strength of the evidence behind impact (Gilad's confidence meter),
# so a score can't look surer than its evidence.
SCORE_METHODS = ("ice", "rice")
ICE_CONFIDENCE = {0: 1, 1: 2, 2: 4, 3: 7, 4: 9}          # out of 10
RICE_CONFIDENCE = {0: 20, 1: 30, 2: 50, 3: 80, 4: 100}    # percent
RICE_IMPACT = (0.25, 0.5, 1, 2, 3)                        # minimal, low, medium, high, massive


def score_confidence_strength(d):
    """Strength of the evidence behind the score's impact: its own citations, else the value risk's."""
    sc = d.get("score") or {}
    ids = (sc.get("impact") or {}).get("evidence") if isinstance(sc.get("impact"), dict) else None
    if not ids:
        ids = next((r.get("evidence") for r in d.get("risks", []) if r.get("risk") == "value"), None)
    return strongest(d, ids)


def score_value(d):
    """(method, total, parts) or None. parts: list of (name, shown value) in formula order.
    Totals are only comparable between decisions that use the same method (for a later side-by-side compare)."""
    sc = d.get("score")
    if not isinstance(sc, dict) or sc.get("method") not in SCORE_METHODS:
        return None
    num = lambda k: (sc.get(k) or {}).get("value") if isinstance(sc.get(k), dict) else None
    strength = score_confidence_strength(d)
    try:
        if sc["method"] == "ice":
            i, e = float(num("impact")), float(num("ease"))
            c = ICE_CONFIDENCE[strength]
            return "ice", round(i * c * e, 1), [("Impact", f"{i:g}"), ("Confidence", f"{c}"), ("Ease", f"{e:g}")]
        r, i, eff = float(num("reach")), float(num("impact")), float(num("effort"))
        c = RICE_CONFIDENCE[strength]
        return "rice", round(r * i * c / 100 / eff, 1), [("Reach", f"{r:g}"), ("Impact", f"{i:g}"), ("Confidence", f"{c}%"), ("Effort", f"{eff:g}")]
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _check_score(d, ids, p):
    sc = d.get("score")
    if sc is None:
        return
    if not isinstance(sc, dict):
        p.append("score should be an object")
        return
    m = sc.get("method")
    _enum(m, SCORE_METHODS, "score.method", p)
    if m not in SCORE_METHODS:
        return
    if "confidence" in sc:
        p.append("score.confidence is worked out from the evidence strength behind impact; leave it out")
    need = {"ice": ("impact", "ease"), "rice": ("reach", "impact", "effort")}[m]
    for k in need:
        part = sc.get(k)
        where = f"score.{k}"
        if not isinstance(part, dict) or not isinstance(part.get("value"), (int, float)) or isinstance(part.get("value"), bool):
            p.append(f"{where}.value is missing: give a number (and its unit or basis in 'basis')")
            continue
        v = part["value"]
        if m == "ice" and not 1 <= v <= 10:
            p.append(f"{where}.value should be 1-10")
        if m == "rice" and k == "impact" and v not in RICE_IMPACT:
            p.append(f"{where}.value should be one of 0.25, 0.5, 1, 2, 3 (minimal to massive)")
        if m == "rice" and k in ("reach", "effort") and v <= 0:
            p.append(f"{where}.value should be more than 0")
        if not part.get("evidence") and not part.get("by"):
            p.append(f"{where} needs evidence or 'by' (whose estimate it is): no unsourced numbers")
        for ref in part.get("evidence") or []:
            if ref not in ids:
                p.append(f"{where} cites {ref!r}, which is not in the evidence list")
    if m == "rice":
        for k in ("reach", "effort"):
            if isinstance(sc.get(k), dict) and not sc[k].get("basis"):
                p.append(f"score.{k}.basis is missing: say the unit (for example 'accounts per quarter', 'person-months')")


def revisit_summary(d):
    """(previous call, current call, counts by status) for a revisit, or None."""
    rv = d.get("revisit")
    if not isinstance(rv, dict) or not isinstance(rv.get("previous"), dict):
        return None
    counts = {s: 0 for s in CHECK_STATES}
    for c in rv.get("checks") or []:
        counts[c.get("status", "open")] = counts.get(c.get("status", "open"), 0) + 1
    return rv["previous"].get("call"), (d.get("verdict") or {}).get("call"), counts


def auto_warnings(d):
    """Warnings the page always shows, whatever Claude wrote (D11: product build with an untested key risk)."""
    out = []
    level, call = d.get("level"), (d.get("verdict") or {}).get("call")
    rs = revisit_summary(d)
    if rs and rs[0] == call:
        for c in d["revisit"].get("checks") or []:
            if c.get("status") == "triggered" and c.get("kind") == "kill-criterion" and call in ("build", "build-smaller"):
                out.append(f"Kill criterion hit, but the call is still {call.replace('-', ' ')}: \"{c.get('item')}\". "
                           f"Say why the work continues, or change the call.")
            elif c.get("status") == "triggered" and c.get("kind") == "flip-fact" and c.get("would_change_to") not in (None, call):
                out.append(f"A flip fact came true (\"{c.get('item')}\"), but the call has not changed. "
                           f"Say why it still holds, or change the call.")
    if call not in ("build", "build-smaller"):
        return out
    by_risk = {r.get("risk"): r for r in d.get("risks", [])}
    for risk in KEY_RISKS.get(level, ()):
        s = strongest(d, (by_risk.get(risk) or {}).get("evidence"))
        if level == "product" and call == "build" and s < 4:
            out.append(f"The {risk} risk has not been tested yet (strongest evidence: {STRENGTHS[s].lower()}). "
                       f"Test it with a pilot or experiment before committing the full product budget.")
        elif s < BUILD_BAR.get(level, 2):
            out.append(f"The {risk} rating is based on {STRENGTHS[s].lower()}-level evidence only. "
                       f"A {level} decision usually needs {STRENGTHS[BUILD_BAR[level]].lower()} or better here.")
    return out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    problems = check(load(argv[1]))
    for prob in problems:
        print("-", prob)
    if not problems:
        print("OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))


SENSITIVE = [
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "an email address"),
    (r"\+?\d[\d ()-]{8,}\d", "a phone number"),
    (r"\b(between us|off the record|in confidence|confidential|don'?t tell|not for sharing|rumou?r)\b", "something said in confidence"),
    (r"\b(salary|salaries|performance review|sick leave|fired|firing|lay ?offs?|redundanc\w*)\b", "people data"),
]


def sharing_flags(d):
    """Text on the page that may not be meant for its readers. A prompt for the sharing check, not a verdict."""
    import re as _re
    out = []

    def scan(value, where):
        if isinstance(value, str):
            for pat, kind in SENSITIVE:
                m = _re.search(pat, value, _re.I)
                if m:
                    out.append(f"{where} has {kind} ({m.group(0)!r}): ask before sharing")
        elif isinstance(value, dict):
            for k, v in value.items():
                if k not in ("skipped", "date", "decide_by", "level", "status", "lang", "schema_version", "file_version"):
                    scan(v, f"{where}.{k}" if where else k)
        elif isinstance(value, list):
            for i, v in enumerate(value):
                scan(v, f"{where}[{i}]")
    scan(d, "")
    return out
