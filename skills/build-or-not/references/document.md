# Writing the decision page

The reader is a busy leader who wasn't in the conversation. They should get the call in 30 seconds and trust it in 5 minutes.

## Fields and how to write them
- `title`: short name of the thing ("Self-serve onboarding for mid-market"). `question`: the decision as a yes/no question, 15 words or fewer. Detail (tenancy, pricing model, audiences) goes in the problem and options, not the question.
- `verdict.summary`: one or two sentences: the call, the main reason, and what happens next. No hedging words like "potentially" or "might consider".
- `reasons`: 3-5, most important first. Each one is a complete sentence with a number or fact, citing evidence ids. The strongest case **against** the call must show somewhere on the page: readers trust a page that shows the other side. Ask the user where they want it: in the reasons, or only in the risks, options and pre-mortem. If it leaves the reasons, check that it's still on the page (a risk summary, an option's `why` or a pre-mortem line), and don't drop it. Reasons that only restate numbers that don't drive the call (such as revenue math when revenue isn't the return) belong in viability or cost.
- `flip_facts` (or `next.kill_criteria` for build calls): see review.md.
- `problem`, `risks`, `fit`, `cost`, `alternatives`, `premortem`: see criteria.md.
- `alternatives`: the page letters them A, B, C… in the order given. List the recommended one first and mark it `chosen`. To point at an option anywhere in the text, write "option B" (or "Option B"): the page turns it into a link. Don't renumber options in the text by hand.
- `next.metrics`: metric, target with today's value, and date. Measurable, and owned by the team.
- `next.first_step`: one concrete action for next week, not "align with stakeholders".
- `next.instead` (for dont-build and not-yet): what the team does with the time.
- `assumptions`: everything unsourced, each with `by` (the user, a named role, or "Claude, not checked").
- `decider`, `prepared_by`: roles are fine; use names only if the user gives them. If the user skipped who decides, leave `decider` and `decide_by` out and list them in `skipped`.
- `audience`: `internal`, `external` or `both`. For `both`, rate value and viability per audience with `by_audience` (criteria.md section 0).
- `differentiator`: the user's view of what sets this apart, with the risk row it belongs to.
- `revisit` (set by `scripts/revisit.py`): each check's `result` is one line with the number or fact found ("58% imported without help"), not "done" or "looks good". `changes` are new facts, each with evidence.
- `score` (optional): `method` ice or rice, then `impact`, `ease` (ICE) or `reach`, `impact`, `effort` (RICE), each with `value`, `basis` (unit or how it was worked out) and `evidence` or `by`. No `confidence` field: the page works it out from the evidence behind impact (or the value risk).
- `ai_bar` (AI features only): failure mode names are short nouns ("Wrong policy"); the definition says what a reviewer would mark as a failure, in the customer's terms; `target` is the pass rate needed before launch. Say whose draft it is in `proposed_by`.

## How the page reads
- Under the verdict, a summary strip shows the four risk ratings with the strength of the evidence behind each, the evidence count and open questions, and for a revisit, how many checks hold or came true. Each links to its detail.
- The four risks are one row each, closed at the start: a faint number (1 to 4, always in this order), the risk, its rating, the one-line `summary` and the evidence meter. The row opens a panel with the risk's question, `by_audience` side by side, the differentiator and the sources. Write `summary` as the takeaway a reader needs if they open nothing. In print and the PDF every row is open.
- The evidence table sits in a folded appendix, set apart at the end under its own heading (open in print and in the PDF); "What we don't know yet" stays visible. Chips anywhere on the page open the appendix at that item.
- On a phone, tables become labelled cards.

## Style
- Plain words, active voice, the actor and the verb early. Numbers as digits, with units, dates and a source.
- Use the customer's and the company's own terms, not framework jargon. "Will customers use it?" beats "value risk is elevated".
- Same language as the user. Set `lang` if it isn't English.

## Writing that doesn't read as generated
Leaders skim decision pages. Text that sounds machine-written costs the page its credibility. Check every text field before the final render:
- **Checkable instead of vague.** "61% of lost trials never import" beats "onboarding is a major pain point". If the fact is missing, put it in `gaps`. Never round it into a vague claim.
- **No metaphor as the verdict.** Avoid "this is a bet", "the backbone of", "pays off", "unlock", "game-changer", "move the needle". Name what changes, for whom and by how much.
- **No "not X, but Y" constructions**, no decorative groups of three adjectives, no "it's worth noting", "crucial", "robust", "seamless", "leverage".
- **One hedge per claim at most.** Confidence lives in `verdict.confidence`, not in "could potentially".
- **Each sentence adds a fact.** Don't restate the summary in the reasons, or a reason in a risk. Don't close with a moral.
- **No em dashes** in page text. Use a full stop, a colon or "and".
- **Ratios must add up.** If you write "a quarter of the cost", check the numbers (4 of 12 weeks is a third).
- **First, the user's own writing skill, if there is one.** Look through the skills available in this session for one that edits finished text so it doesn't read as machine-written. People have different ones, under different names.
  - **Go by the description, not the name.** Two skills can share a name: one called unslop edits prose, another one restyles screens. Leave out skills that change a design or a page's code, write new content, translate or optimise for search.
  - Use **one**. If the user named one, or their instructions do, take that. Otherwise take the closest fit, without asking.
  - Give it only the text fields of `decision.json`, to edit and not to rewrite from scratch. Never give it the finished page. Leave out quotes, names, sources and anything locked or agreed.
  - Compare before and after: every number, name, source and quote is the same, and so is the strength of each claim. Undo what isn't.
  - Say in one line which skill you used. None there: go on without a word about it, and don't suggest installing one.
- **Then run the check, always:** `python scripts/wording.py decision.json`, before the final render and after the writing skill. It lists stock phrases, em dashes, leftovers of the chat and unfilled placeholders, with the field and what to do instead. It changes nothing and doesn't judge the rest of the writing.
  - Rewrite each place yourself, then run it again. Keep every number, name, source and quote, and the strength of the claim: "could" stays "could".
  - The user's own words or the right term for the subject ("robust" in statistics): leave it. Don't twist a good sentence to silence the check.
  - The phrase lists are English. In another language, follow the rules above by hand.
