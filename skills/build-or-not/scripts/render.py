#!/usr/bin/env python3
"""Render decision.json as one self-contained HTML page that reads well on screen and prints cleanly to PDF.
Standard library only.

Usage:
  python render.py decision.json                  saves <title>-<kind>-v1.html, .pdf and .json next to it; the number
                                                  goes up when something changed since the last render
  python render.py decision.json -o out/          the same, in another folder
  python render.py decision.json -o page.html     exactly this file, with no version number
  python render.py decision.json --brand path/to/vertigoat-brand      use a brand-system pack
  python render.py decision.json --style style.json              use a style given on the spot
  python render.py decision.json --look alpine                  the look of the demo pages, with the company's initials
  python render.py decision.json --no-pdf                        leave out the PDF (it needs Chrome, Chromium or Edge)
  python render.py decision.json -o page.html --pdf              also a PDF next to an exact file name
  python render.py decision.json --check                                          only check the file

The page refuses to render while decision.json has problems (see decision.py), so a broken
decision never looks finished. Theme notes (colours swapped for readability) are printed.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decision as D  # noqa: E402
import theme as T  # noqa: E402
import versioning as V  # noqa: E402
import wording as W  # noqa: E402

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

VERDICTS = {
    "build": ("Build", "Go ahead"),
    "build-smaller": ("Build smaller", "Test first"),
    "not-yet": ("Not yet", "Evidence missing"),
    "dont-build": ("Don't build", "Stop here"),
}
RISK_Q = {
    "value": ("Value", "Will customers buy it or choose to use it?"),
    "usability": ("Usability", "Can users work out how to use it?"),
    "feasibility": ("Feasibility", "Can we build it with the time, skills and technology we have?"),
    "viability": ("Viability", "Does it work for the business: sales, finance, legal, support?"),
}
LEVEL_NAME = {"feature": "Feature", "epic": "Epic", "product": "Product"}
KIND_NAME = {"flip-fact": "Flip fact", "kill-criterion": "Kill criterion", "metric": "Success metric"}


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def fmt_date(s):
    try:
        d = dt.date.fromisoformat(str(s))
        return f"{d.day} {d.strftime('%b %Y')}"
    except ValueError:
        return str(s)


def chips(ids, idx):
    out = []
    for i in ids or []:
        ev = idx.get(i)
        if not ev:
            continue
        out.append(f'<a class="chip s{ev.get("strength", 0)}" href="#ev-{e(i)}" title="{e(D.STRENGTHS[ev.get("strength", 0)])}: {e(ev.get("claim"))}">{e(i)}</a>')
    return f'<span class="chips">{"".join(out)}</span>' if out else '<span class="chips"><span class="chip s0 none">no source</span></span>'


def meter(level):
    bars = "".join(f'<i class="{"on" if n <= level else ""}"></i>' for n in range(1, 5))
    return f'<span class="meter s{level}" role="img" aria-label="Evidence: {e(D.STRENGTHS[level])}">{bars}<b>{e(D.STRENGTHS[level])}</b></span>'


def confidence(level):
    n = {"low": 1, "medium": 2, "high": 3}[level]
    bars = "".join(f'<i class="{"on" if k <= n else ""}"></i>' for k in range(1, 4))
    return f'<span class="conf" role="img" aria-label="Confidence: {e(level)}">{bars}<b>{e(level.capitalize())} confidence</b></span>'


OPT_REF = re.compile(r"\b([Oo]ption) ([A-Z])\b")


def opt_key(i):
    """A, B, ... Z, then AA, AB, ...: options are lettered so the text can refer to them ("option B")."""
    key = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        key = chr(65 + r) + key
    return key


def link_opts(escaped, keys):
    """Turn "option B" in already escaped text into a link to that option, when option B exists."""
    if not keys:
        return escaped
    return OPT_REF.sub(lambda m: f'<a class="optref" href="#opt-{m.group(2).lower()}">{m.group(1)} {m.group(2)}</a>'
                       if m.group(2) in keys else m.group(0), escaped)


def text_or_item(x):
    if isinstance(x, dict):
        return x.get("text", ""), x.get("evidence", [])
    return x, []


def section(title, body, sid=None, kicker=None):
    k = f'<p class="kicker">{e(kicker)}</p>' if kicker else ""
    return f'<section{f" id={chr(34)}{sid}{chr(34)}" if sid else ""}><h2>{e(title)}</h2>{k}{body}</section>'


def strip(d):
    """The summary strip under the verdict: the four risks at a glance, then evidence (and a revisit's checks)."""
    order = {k: i for i, k in enumerate(D.RISKS)}
    tiles = []
    for r in sorted(d.get("risks", []), key=lambda x: order.get(x.get("risk"), 9)):
        name = RISK_Q[r["risk"]][0]
        s = D.strongest(d, r.get("evidence"))
        tiles.append(f'<a class="sc" href="#risk-{e(r["risk"])}"><span class="sc-name">{e(name)}</span>'
                     f'<span class="pill r-{e(r["rating"])}">{e(r["rating"].capitalize())} risk</span>'
                     f'<span class="sc-ev">{e(D.STRENGTHS[s])}</span></a>')
    rows = []
    rs = D.revisit_summary(d)
    if rs:
        prev = d["revisit"]["previous"]
        c = rs[2]
        bits = [f'<span class="pill k-{k}">{c[k]} {w}</span>' for k, w in (("triggered", "came true or hit"), ("holds", "hold"), ("open", "open")) if c.get(k)]
        rows.append(f'<a class="sc-row" href="#since"><span class="sc-tq">Since {e(fmt_date(prev.get("date")))}</span>'
                    f'{"".join(bits) or "<span>No checks listed</span>"}<span class="sc-go">See what changed</span></a>')
    n_ev, gaps = len(d.get("evidence") or []), len(d.get("gaps") or [])
    by = {}
    for ev in d.get("evidence") or []:
        by[ev.get("strength", 0)] = by.get(ev.get("strength", 0), 0) + 1
    mix = ", ".join(f"{by[k]} {D.STRENGTHS[k].lower()}" for k in sorted(by, reverse=True))
    rows.append(f'<a class="sc-row" href="#evidence"><span class="sc-tq">Evidence</span>'
                f'<span>{n_ev} item{"s" if n_ev != 1 else ""}{": " + e(mix) if mix else ""}</span>'
                + (f'<span class="sc-gaps">{gaps} open question{"s" if gaps != 1 else ""}</span>' if gaps else "")
                + '<span class="sc-go">See sources</span></a>')
    return f'<nav class="scorecard" aria-label="Summary">{"".join(tiles)}{"".join(rows)}</nav>'


def since(d, t, idx):
    """What changed since the earlier decision: the call then and now, each check, other news."""
    rv = d.get("revisit")
    if not isinstance(rv, dict) or not isinstance(rv.get("previous"), dict):
        return ""
    prev = rv["previous"]
    now = d["verdict"]["call"]
    then = prev.get("call")
    then_l = VERDICTS.get(then, (then,))[0]
    now_l = VERDICTS[now][0]
    conf = lambda c: f" ({e(c)} confidence)" if c else ""
    if then == now:
        head = f'<p class="lead"><b>The call holds:</b> {e(now_l)}{conf(d["verdict"]["confidence"])}, as on {e(fmt_date(prev.get("date")))}{conf(prev.get("confidence")) if prev.get("confidence") != d["verdict"]["confidence"] else ""}.</p>'
    else:
        head = f'<p class="lead"><b>The call changed:</b> {e(then_l)}{conf(prev.get("confidence"))} on {e(fmt_date(prev.get("date")))}, {e(now_l)}{conf(d["verdict"]["confidence"])} now.</p>'
    rows = []
    for c in rv.get("checks") or []:
        st = c.get("status", "open")
        kind = c.get("kind", "flip-fact")
        word = D.CHECK_WORDS.get(kind, D.CHECK_WORDS["flip-fact"])[st]
        found = t(c.get("result")) if c.get("result") else ""
        rows.append(f'<tr class="ck-{e(st)}"><th scope="row"><span class="ck-kind">{e(KIND_NAME.get(kind, kind))}</span>{t(c.get("item"))}</th>'
                    f'<td data-label="Now"><span class="pill k-{e(st)}">{e(word)}</span></td>'
                    f'<td data-label="What we found">{found}{chips(c.get("evidence"), idx) if c.get("evidence") else ""}</td></tr>')
    body = head
    if rows:
        body += ('<div class="tablewrap"><table class="checks"><thead><tr><th scope="col">What we said would matter</th>'
                 f'<th scope="col">Now</th><th scope="col">What we found</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
    ch = rv.get("changes") or []
    if ch:
        body += "<h3>Other changes</h3><ul class='plain'>" + "".join(
            f"<li>{t(c.get('text'))}{chips(c.get('evidence'), idx) if c.get('evidence') else ''}</li>" for c in ch) + "</ul>"
    hist = rv.get("history") or []
    if hist:
        trail = " · ".join(f"{e(fmt_date(h.get('date')))}: {e(VERDICTS.get(h.get('call'), (h.get('call'),))[0])}" for h in hist)
        body += f'<p class="cite">Earlier calls: {trail}</p>'
    kicker = f"Revisit of the decision from {fmt_date(prev.get('date'))}" + (f" ({prev['file']})" if prev.get("file") else "") + "."
    return section(f"Since {fmt_date(prev.get('date'))}", body, "since", kicker)


def score_section(d, idx):
    sv = D.score_value(d)
    if not sv:
        return ""
    method, total, parts = sv
    sc = d["score"]
    strength = D.score_confidence_strength(d)
    cells = []
    ops = ["×"] * (len(parts) - 1) if method == "ice" else ["×", "×", "÷"]
    for n, (name, shown) in enumerate(parts):
        key = name.lower()
        if key == "confidence":
            note = f"from the evidence: {e(D.STRENGTHS[strength].lower())}"
            ch = ""
        else:
            part = sc.get(key) or {}
            bits = [e(part["basis"])] if part.get("basis") else []
            if part.get("by"):
                bits.append(f"estimate by {e(part['by'])}")
            note = ", ".join(bits)
            ch = chips(part.get("evidence"), idx) if part.get("evidence") else ""
        cells.append(f'<div class="sp"><span class="sp-name">{e(name)}</span><b>{e(shown)}</b><span class="sp-note">{note}</span>{ch}</div>')
        if n < len(ops):
            cells.append(f'<span class="sp-op" aria-hidden="true">{ops[n]}</span>')
    cells.append(f'<span class="sp-op" aria-hidden="true">=</span><div class="sp sp-total"><span class="sp-name">{method.upper()} score</span><b>{total:g}</b></div>')
    scale = ("Impact and ease 1-10; confidence from the strength of the evidence behind impact, from 1 (assumption) to 9 (tested). Highest possible: 900."
             if method == "ice" else
             "Reach and effort in the units shown, impact 0.25 (minimal) to 3 (massive), confidence from the strength of the evidence behind impact, from 20% (assumption) to 100% (tested).")
    body = f'<div class="scoreline">{"".join(cells)}</div><p class="cite">{e(scale)} Compare it only with other {method.upper()} scores made the same way.</p>'
    return section(f"Score ({method.upper()})", body, "score",
                   "A familiar summary of the assessment above, for ranking against other ideas. The call rests on the four risks and the evidence, not on this number.")


def ai_bar_section(d, idx):
    bar = d.get("ai_bar")
    if not isinstance(bar, dict) or not bar.get("failure_modes"):
        return ""
    rows = []
    for fm in bar["failure_modes"]:
        tgt = fm.get("target")
        tgt_s = f"{tgt:g}%" if isinstance(tgt, (int, float)) else e(tgt)
        rows.append(f'<tr><th scope="row"><span class="rname">{e(fm.get("name"))}</span></th>'
                    f'<td data-label="Counts as a failure">{e(fm.get("definition"))}{chips(fm.get("evidence"), idx) if fm.get("evidence") else ""}</td>'
                    f'<td class="num" data-label="Pass rate needed">{tgt_s}{"<span class=tag>Must pass</span>" if fm.get("must_pass") else ""}</td></tr>')
    who = f" Proposed by {e(bar['proposed_by'])}." if bar.get("proposed_by") else ""
    body = (f'<div class="tablewrap"><table class="aibar"><thead><tr><th scope="col">Way it can fail</th><th scope="col">Counts as a failure</th>'
            f'<th scope="col">Pass rate needed</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
            '<p class="handoff">When there is a working version, check it against this bar with <b>ship-ai-or-not</b>: '
            'it reviews the eval results and makes the ship call.</p>')
    return section("Quality bar for the AI", body, "ai-bar",
                   f"A first draft, to agree before the build starts.{who} The team adjusts it after looking at real outputs.")


PART_OF = {"evidence": "appendix"}
PART_LABEL = {"appendix": "Appendix"}


def group_parts(parts):
    """Wrap sections into named parts. Today only the evidence appendix is a part: set apart below the decision,
    under its own heading and band. The nav line appears once a page has more than one part."""
    out, cur, buf, seen = [], None, [], []

    def flush():
        if cur and buf:
            out.append(f'<div class="part part-{cur}" id="part-{cur}"><p class="part-h">{e(PART_LABEL[cur])}</p>{"".join(buf)}</div>')
            seen.append(cur)
        elif buf:
            out.append("".join(buf))

    for chunk in parts:
        if not chunk:
            continue
        m = re.match(r'\s*<section id="([\w-]+)"', chunk)
        part = PART_OF.get(m.group(1)) if m else None
        if part != cur:
            flush()
            cur, buf = part, []
        buf.append(chunk)
    flush()
    if len(seen) > 1:
        links = " ".join(f'<a href="#part-{k}">{e(PART_LABEL[k])}</a>' for k in seen)
        nav = f'<nav class="partnav" aria-label="On this page"><span>On this page</span>{links}</nav>'
        first = next(i for i, o in enumerate(out) if o.startswith('<div class="part '))
        out.insert(first, nav)
    return "".join(out)


def short(key):
    """In the document line these never take a second line; a long decision title can."""
    return "" if key == "Decision" else ' class="short"'


def two_rows(note):
    """The footer note as HTML, split near the middle to balance the two-row credit: at a sentence end, else at a comma."""
    ends = [m.start() for m in re.finditer(r"(?<=[.!?])\s+", note)]
    if not ends and len(note) > 60:
        ends = [m.start() for m in re.finditer(r"(?<=,)\s+", note)]
    if not ends:
        return e(note)
    i = min(ends, key=lambda x: abs(x - len(note) / 2))
    return f"{e(note[:i])} <br>{e(note[i:].strip())}"


def grid_class(*cards):
    """Side by side in the PDF, unless a card is so long that it would not fit on one page."""
    longest = max((len(re.sub(r"<[^>]+>", "", c)) for c in cards), default=0)
    return "grid2 stack" if longest > 1500 else "grid2"


def render(d, theme, verdict_colours=None, for_print=False, version=None):
    """verdict_colours: "semantic" (green, blue, amber, red by call) or "brand" (accent on primary,
    with risk, evidence and check labels in shades of the primary and the accent).
    Default: brand under a brand theme, semantic otherwise. for_print: evidence appendix opened, for --pdf."""
    idx = D.evidence_index(d)
    v = d["verdict"]
    call = v["call"]
    label, sub = VERDICTS[call]
    level = d["level"]
    warnings = list(d.get("warnings", [])) + D.auto_warnings(d)

    # ----- header and verdict -----
    logo = T.brand_mark(theme)
    in_brand = " in-brand" if (verdict_colours or ("brand" if theme.get("brand") else "semantic")) == "brand" else ""
    docline = "".join(f"<div{short(k)}><dt>{k}</dt><dd>{val}</dd></div>" for k, val in (
        ("Decision", e(d["title"])),
        ("Level", LEVEL_NAME[level]),
        ("Status", e(d.get("status", "draft").capitalize())),
        ("Date", e(fmt_date(d["date"]))),
    ) + ((("Version", str(version)),) if version else ())
      + ((("Revisit of", f'<a href="#since">{e(fmt_date(d["revisit"]["previous"].get("date")))}</a>'),) if D.revisit_summary(d) else ()))
    alts = d.get("alternatives") or []
    keys = {opt_key(i) for i in range(len(alts))}

    def t(x):
        return link_opts(e(x), keys)

    people = []
    chosen = [i for i, a in enumerate(alts) if a.get("chosen")]
    if chosen:
        k = opt_key(chosen[0])
        people.append(f'<div><dt>Recommended</dt><dd><a class="optref" href="#opt-{k.lower()}">Option {k}</a></dd></div>')
    if d.get("decider"):
        people.append(f'<div><dt>Decider</dt><dd>{e(d["decider"])}</dd></div>')
    if d.get("prepared_by"):
        people.append(f'<div><dt>Prepared by</dt><dd>{e(d["prepared_by"])}</dd></div>')
    if d.get("decide_by"):
        people.append(f'<div><dt>Decide by</dt><dd>{e(fmt_date(d["decide_by"]))}</dd></div>')

    reasons = []
    for r in d.get("reasons", []):
        txt, ev = text_or_item(r)
        reasons.append(f"<li><span>{t(txt)}</span>{chips(ev, idx) if ev else ''}</li>")

    flips = []
    for f in d.get("flip_facts", []):
        flips.append(
            f'<li><strong>{t(f.get("fact"))}</strong>'
            + (f'<span class="flip-to">Would change the call to: {e(VERDICTS.get(f.get("would_change_to"), (f.get("would_change_to"),))[0])}</span>' if f.get("would_change_to") else "")
            + (f'<span class="how">How to find out: {e(f.get("how_to_find"))}</span>' if f.get("how_to_find") else "")
            + "</li>")
    if not flips:
        flips = [f"<li>{e(k)}</li>" for k in (d.get("next") or {}).get("kill_criteria", [])]
    flip_title = "What would change our mind" if d.get("flip_facts") else "Kill criteria"

    rs = D.revisit_summary(d)
    was_html = (f'<span class="v-was">Was {e(VERDICTS.get(rs[0], (rs[0],))[0])}</span>' if rs and rs[0] != call else "")
    warn_html = "".join(f'<div class="warn" role="note"><b>Warning</b><p>{e(w)}</p></div>' for w in warnings)

    top = f"""
<header class="top">
  <div class="brandline">{logo}{'<p class="madeup">Example page: all numbers are made up</p>' if d.get("made_up") else ""}<button type="button" class="pdf-btn" onclick="window.print()" title="Opens the print dialog: choose Save as PDF">Save as PDF</button></div>
  <dl class="docline">{docline}</dl>
  <h1>{e(d["question"])}</h1>
</header>
<div class="verdict v-{call}{in_brand}">
  <div class="v-badge"><span class="v-label">{e(label)}</span><span class="v-sub">{e(sub)}</span>{was_html}</div>
  <div class="v-body">
    <p class="v-summary">{t(v["summary"])}</p>
    <div class="v-foot">{confidence(v["confidence"])}<dl class="people">{''.join(people)}</dl></div>
  </div>
</div>
{strip(d)}
{warn_html}
<div class="{grid_class("".join(reasons), "".join(flips))}">
  <div class="card"><h2 class="label">Why</h2><ol class="reasons">{''.join(reasons)}</ol></div>
  <div class="card flip"><h2 class="label">{flip_title}</h2><ul>{''.join(flips) or '<li>Nothing listed yet.</li>'}</ul></div>
</div>"""

    parts = [top]
    parts.append(since(d, t, idx))

    # ----- problem -----
    pb = d.get("problem") or {}
    if pb:
        rows = []
        for key, name in (("who", "Who has it"), ("size", "How big"), ("today", "What they do today")):
            if pb.get(key):
                rows.append(f"<div><dt>{name}</dt><dd>{e(pb[key])}</dd></div>")
        body = f'<p class="lead">{e(pb.get("statement"))}</p><dl class="facts">{"".join(rows)}</dl>'
        body += f'<p class="cite">Evidence {chips(pb.get("evidence"), idx)}</p>'
        parts.append(section("The problem", body, "problem"))

    # ----- four risks: the answer first (rating and evidence strength in the block head), then the takeaway,
    # audiences side by side, the proposer's view set apart, and every source shown once at the foot. -----
    blocks_r = []
    order = {k: i for i, k in enumerate(D.RISKS)}
    prev_risks = ((d.get("revisit") or {}).get("previous") or {}).get("risks", {})
    dif = d.get("differentiator") or {}
    for r in sorted(d.get("risks", []), key=lambda x: order.get(x.get("risk"), 9)):
        name, q = RISK_Q[r["risk"]]
        aud = r.get("by_audience") or []
        cited = []
        for ref in list(r.get("evidence") or []) + [x for a in aud for x in (a.get("evidence") or [])]:
            if ref not in cited:
                cited.append(ref)
        s_ = D.strongest(d, cited)
        was = prev_risks.get(r["risk"])
        was_s = f'<span class="was">was {e(was)}</span>' if was and was != r["rating"] else ""
        detail = f'<p class="rk-q">{e(q)}</p>'
        if aud:
            detail += '<div class="rk-auds">' + "".join(
                f'<div class="rk-aud"><div class="rk-aud-h"><span class="aud-name">{e(a.get("audience"))}</span>'
                f'<span class="pill r-{e(a.get("rating"))}">{e(str(a.get("rating", "")).capitalize())}</span></div>'
                f'<p>{t(a.get("summary"))}</p></div>' for a in aud) + '</div>'
        if dif.get("text") and dif.get("risk", "value") == r["risk"]:
            who = e(dif["by"]) if dif.get("by") else "the proposer"
            detail += f'<div class="rk-edge"><span class="rk-edge-h">Our edge, as {who} sees it</span><p>{t(dif["text"])}</p></div>'
        detail += f'<div class="rk-foot"><span class="rk-src">Sources</span>{chips(cited, idx)}</div>'
        blocks_r.append(f"""<details class="rk" id="risk-{e(r['risk'])}"{" open" if for_print else ""}>
  <summary class="rk-row"><span class="rk-name"><span class="rk-num" aria-hidden="true">{order.get(r["risk"], 0) + 1}</span><span class="rk-name-t">{e(name)}</span></span>
  <span class="rk-rating"><span class="pill r-{e(r['rating'])}">{e(r['rating'].capitalize())}</span>{was_s}</span>
  <span class="rk-take">{t(r["summary"])}</span>
  <span class="rk-ev">{meter(s_)}</span><span class="rk-chev" aria-hidden="true"></span></summary>
  <div class="rk-panel">{detail}</div>
</details>""")
    parts.append(section("The four risks", "".join(blocks_r), "risks",
                         "Marty Cagan's four product risks. Each shows the rating, the strength of the best evidence behind it, and the reason."))

    # ----- fit, cost, alternatives -----
    blocks = []
    for key, name in (("fit", "Strategic fit"), ("cost", "Cost")):
        b = d.get(key)
        if b:
            extra = ""
            if key == "cost":
                bits = [f"<div><dt>{lab}</dt><dd>{e(b[k])}</dd></div>" for k, lab in (("estimate", "Estimate"), ("ongoing", "Ongoing"), ("opportunity_cost", "What we give up")) if b.get(k)]
                extra = f'<dl class="facts">{"".join(bits)}</dl>' if bits else ""
            blocks.append(f'<div class="card"><h3>{name}</h3><p>{e(b.get("text"))}</p>{extra}<p class="cite">Evidence {chips(b.get("evidence"), idx)}</p></div>')
    if blocks:
        parts.append(section("Fit and cost", f'<div class="grid2">{"".join(blocks)}</div>', "fit"))
    parts.append(score_section(d, idx))

    if alts:
        items = []
        for i, a in enumerate(alts):
            k = opt_key(i)
            is_chosen = a.get("chosen")
            items.append(
                f'<li id="opt-{k.lower()}" class="{"chosen" if is_chosen else ""}">'
                f'<span class="opt-key" aria-label="Option {k}">{k}</span>'
                f'<div class="opt-body"><div class="alt-h"><strong>{e(a.get("option"))}</strong>{"<span class=tag>Recommended</span>" if is_chosen else ""}</div>'
                f'<p>{t(a.get("why"))}</p></div></li>')
        parts.append(section("Options considered", f'<ol class="alts">{"".join(items)}</ol>', "options"))

    pm = d.get("premortem") or []
    if pm:
        parts.append(section("Pre-mortem", "<ul class='plain'>" + "".join(f"<li>{t(x)}</li>" for x in pm) + "</ul>", "premortem",
                             "Most likely reasons this fails within the next year:"))

    # ----- next -----
    nx = d.get("next") or {}
    nb = []
    if nx.get("metrics"):
        mrows = "".join(f"<tr><td class='mname'>{e(m.get('metric'))}</td><td class='num' data-label='Target'>{e(m.get('target'))}</td><td data-label='By'>{e(m.get('by'))}</td></tr>" for m in nx["metrics"])
        nb.append(f'<div class="tablewrap"><table class="metrics"><thead><tr><th scope="col">Success metric</th><th scope="col">Target</th><th scope="col">By</th></tr></thead><tbody>{mrows}</tbody></table></div>')
    side = []
    if nx.get("kill_criteria"):
        side.append('<div class="card"><h3>Kill criteria</h3><ul class="plain">' + "".join(f"<li>{e(k)}</li>" for k in nx["kill_criteria"]) + "</ul></div>")
    if nx.get("first_step"):
        side.append(f'<div class="card"><h3>First step</h3><p>{t(nx["first_step"])}</p></div>')
    if nx.get("instead"):
        side.append(f'<div class="card"><h3>What we do instead</h3><p>{t(nx["instead"])}</p></div>')
    if side:
        nb.append(f'<div class="grid2">{"".join(side)}</div>')
    if nb:
        parts.append(section("Plan if we build" if call in ("build", "build-smaller") else "Next steps", "".join(nb), "next"))
    if call != "dont-build":
        parts.append(ai_bar_section(d, idx))

    # ----- evidence -----
    erows = []
    for ev in d.get("evidence", []):
        src = e(ev.get("source"))
        if ev.get("url"):
            src = f'<a href="{e(ev["url"])}">{src}</a>'
        erows.append(f'<tr id="ev-{e(ev["id"])}"><td class="eid">{e(ev["id"])}</td><td>{e(ev.get("claim"))}</td><td class="src">{src}</td><td class="str">{meter(ev.get("strength", 0))}</td></tr>')
    ebody = ""
    if erows:
        ebody += f'<div class="tablewrap"><table class="evidence"><thead><tr><th scope="col">#</th><th scope="col">What we know</th><th scope="col">Source</th><th scope="col">Strength</th></tr></thead><tbody>{"".join(erows)}</tbody></table></div>'
    gaps = d.get("gaps") or []
    if gaps:
        parts.append(section("What we don't know yet", "<ul class='plain'>" + "".join(f"<li>{e(g)}</li>" for g in gaps) + "</ul>", "gaps"))
    asm = d.get("assumptions") or []
    if asm:
        ebody += "<h3>Assumptions</h3><ul class='plain'>" + "".join(
            f"<li>{e(text_or_item(a)[0])}{' <span class=who>(' + e(a.get('by')) + ')</span>' if isinstance(a, dict) and a.get('by') else ''}</li>" for a in asm) + "</ul>"
    if ebody:
        n_ev = len(erows)
        what = f"{n_ev} evidence item{'s' if n_ev != 1 else ''}" + (f" and {len(asm)} assumption{'s' if len(asm) != 1 else ''}" if asm else "")
        kicker = '<p class="kicker">Strength: assumption (no source), opinion, anecdote (a few cases), data (measured at scale), tested (prototype, beta or experiment).</p>'
        parts.append(f'<section id="evidence" class="appendix"><details{" open" if for_print else ""}><summary><h2>Appendix: evidence</h2>'
                     f'<span class="sum-note">{e(what)}. <span class="open-word"></span></span></summary>{kicker}{ebody}</details></section>')

    if d.get("method"):
        method = two_rows(d["method"])
    else:
        method = two_rows("Four product risks (Cagan), opportunity before solution (Torres), "
                          "evidence strength (Gilad's confidence meter), pre-mortem (Klein).")
    footer = f'<footer><p>{method}</p><p class="made">Made with build-or-not<br>by Damjan Gataric</p></footer>'

    with open(os.path.join(ASSETS, "page.css"), encoding="utf-8") as fh:
        css = fh.read()
    vars_css = ":root{" + "".join(f"--{k}:{val};" for k, val in theme["vars"].items()) + "}"
    faces = T.font_faces(theme)
    body_class = f' class="brand{" own-marks" if in_brand else ""}"' if theme.get("brand") else ""
    links = theme.get("font_links") or []
    font_links = ""
    if links:
        font_links = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
                      '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                      + "".join(f'<link rel="stylesheet" href="{e(u)}">\n' for u in links))
    return f"""<!DOCTYPE html>
<html lang="{e(d.get('lang', 'en'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="build-or-not">
<meta name="description" content="{e(label)}: {e(v['summary'])}">
<title>{e(label)}: {e(d['title'])}</title>
{font_links}
<style>{faces}
{vars_css}
{css}</style>
<script>if (window.self !== window.top) document.documentElement.classList.add("framed"); // a preview inside an app: printing is blocked there</script>
</head>
<body{body_class}>
<main class="page">
{group_parts(parts)}
{footer}
</main>
<script>
// Links to an evidence item open the folded appendix first.
document.addEventListener("click", function (ev) {{
  var a = ev.target.closest && ev.target.closest('a[href^="#ev-"], a[href="#evidence"]');
  if (!a) return;
  var det = document.querySelector("#evidence details");
  if (det && !det.open) det.open = true;
}});
window.addEventListener("beforeprint", function () {{
  var det = document.querySelector("#evidence details");
  if (det) det.open = true;
}});
</script>
</body>
</html>
"""


CHROME_CANDIDATES = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/opt/pw-browsers/chromium",
]


def find_browser():
    import glob
    import shutil
    for c in CHROME_CANDIDATES:
        path = shutil.which(c) or (c if os.path.isfile(c) else None)
        if path:
            return path
    for pattern in ("/opt/pw-browsers/chromium-*/chrome-linux*/chrome", os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome")):
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[-1]
    return None


def save_pdf(html_path, pdf_path):
    """Print the page to an A4 PDF with a headless Chrome, Chromium or Edge, if one is installed. Returns an error or None."""
    import subprocess
    browser = find_browser()
    if not browser:
        return "no Chrome, Chromium or Edge found: download the page, open it in a browser and use its Save as PDF button"
    url = "file://" + os.path.abspath(html_path).replace(os.sep, "/")
    cmd = [browser, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
           "--virtual-time-budget=4000", f"--print-to-pdf={os.path.abspath(pdf_path)}", url]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=90)
    except (OSError, subprocess.SubprocessError) as err:
        return f"the browser could not print the page ({err}); download the page, open it in a browser and use its Save as PDF button"
    return None if os.path.isfile(pdf_path) else "the browser did not write a PDF; download the page, open it in a browser and use its Save as PDF button"


def file_stem(d):
    """The start of the downloaded files' names, before the version."""
    return f"{V.slug(d['title'])}-decision"


def open_note(d):
    """What to offer about the open questions in the message that shows the page, or None when there is nothing to offer."""
    answer = d.get("open_questions")
    if d.get("status") == "final" or answer in ("no", "done"):
        return None
    gaps, facts = [str(g) for g in d.get("gaps") or []], [f["fact"] for f in d.get("flip_facts") or [] if f.get("fact")]
    if not gaps and not facts:
        return None
    listed = "Could change the call: " + ("; ".join(facts) or "none listed") + ". Open questions on the page: " + ("; ".join(gaps) or "none")
    if len(gaps) + len(facts) == 1:
        return f"one thing is still open. Ask it straight away, unless only a test can answer it. {listed}"
    counts = [f"{len(gaps)} open question{'s' if len(gaps) != 1 else ''}"] if gaps else []
    if facts:
        counts.append(f"{len(facts)} fact{'s' if len(facts) != 1 else ''} that could change the call")
    when = ("the user said \"Ask me later\". Offer once more before the page is final, or now if they just came back to it"
            if answer == "later" else "offer this in the message that shows the page")
    return (f"{when}, as a clickable choice: \"Go through what's still open? {', and '.join(counts)}.\" "
            f"Yes, one at a time / Ask me later / No (references/asking.md). {listed}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("decision")
    ap.add_argument("-o", "--out", help="a folder for the versioned files, or an exact file name (then without a version)")
    ap.add_argument("--brand", help="a brand-system pack: its folder (brand.json with css/brand.css or tokens.json) or a .zip of it")
    ap.add_argument("--style", help="JSON file with a style given on the spot")
    ap.add_argument("--look", choices=["alpine"], help="alpine: the look of the demo pages, with the company's initials in place of a logo. "
                                                       "The name comes from `company` in the JSON file")
    ap.add_argument("--initials", metavar="XY", help="with --look alpine: other letters than the ones the script picks (up to 3; \"\" for none)")
    ap.add_argument("--verdict-colours", choices=["brand", "semantic"],
                    help="verdict box in the brand colours, or in the call colours (green, blue, amber, red). "
                         "Default: brand with a brand pack or style, semantic otherwise")
    ap.add_argument("--pdf", nargs="?", const="", metavar="FILE",
                    help="save an A4 PDF, using a headless Chrome, Chromium or Edge. Versioned files get one next to the "
                         "page without asking; use this for another file name, or together with -o page.html")
    ap.add_argument("--no-pdf", action="store_true", help="don't save a PDF")
    ap.add_argument("--check", action="store_true", help="only check decision.json")
    a = ap.parse_args(argv)
    if sum(map(bool, (a.brand, a.style, a.look))) > 1:
        ap.error("choose one look: --brand, --style or --look")

    d = D.load(a.decision)
    problems = D.check(d)
    if problems:
        print("decision.json has problems; fix them before rendering:", file=sys.stderr)
        for p in problems:
            print("-", p, file=sys.stderr)
        return 1
    if a.check:
        print("OK")
        return 0
    style = None
    if a.style:
        with open(a.style, encoding="utf-8") as fh:
            style = json.load(fh)
    th = T.resolve(brand=a.brand, style=style, base_dir=os.path.dirname(os.path.abspath(a.style)) if a.style else ".",
                   look=a.look, company=d.get("company"), letters=a.initials)
    version = None
    if a.out and a.out.endswith(("/", os.sep)):
        os.makedirs(a.out, exist_ok=True)
    if a.out and not os.path.isdir(a.out):
        out = a.out
    else:
        folder = a.out or os.path.dirname(os.path.abspath(a.decision))
        stem = file_stem(d)
        before = V.number(d)
        d[V.KEY] = V.next_version(d, render(d, th, a.verdict_colours), folder, stem)
        version = V.number(d)
        out = os.path.join(folder, f"{stem}-v{version}.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(render(d, th, a.verdict_colours, version=version))
    print(f"Wrote {out} (theme: {th['name']})")
    if version:
        saved = os.path.splitext(out)[0] + ".json"
        V.write_json(saved, d)
        print(f"Wrote {saved} (the saved state behind this page)")
        if version == before:
            print(f"  version note: nothing changed since v{version}, so the number stays")
        if not V.is_versioned(a.decision):
            V.write_json(a.decision, d)   # the working file remembers the number
        elif os.path.abspath(saved) != os.path.abspath(a.decision):
            print(f"  version note: {os.path.basename(a.decision)} is left as it was; continue in {os.path.basename(saved)}")
    for n in th["notes"]:
        print("  theme note:", n)
    if a.look and not d.get("company"):
        print("  theme note: no company name, so the page has no initials. Ask for the name and save it as `company`")
    for n in D.sharing_flags(d):
        print("  sharing note:", n)
    for n in W.report(d):
        print("  writing note:", n)
    if open_note(d):
        print("  open questions note:", open_note(d))
    if version and a.pdf is None:
        a.pdf = ""   # apps that preview the page block printing, so the PDF comes as a file with every version
    if a.pdf is not None and not a.no_pdf:
        pdf = a.pdf or os.path.splitext(out)[0] + ".pdf"
        tmp = os.path.splitext(out)[0] + ".print.html"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(render(d, th, a.verdict_colours, for_print=True, version=version))
        try:
            err = save_pdf(tmp, pdf)
        finally:
            os.remove(tmp)
        print(f"Wrote {pdf}" if not err else f"  pdf note: {err}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
