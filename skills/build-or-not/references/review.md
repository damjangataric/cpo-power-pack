# Review loop

## Flip facts
A **flip fact** is a fact we don't have that would change the call if we learned it. Find them by asking, for each key rating: "What would we need to see to rate this one level differently?" Keep only those that would change the *call*, not just a rating.

Write each in `flip_facts[]`:
- `fact`: stated as an observable result ("Fewer than 30% of trial accounts import without help")
- `would_change_to`: the call it would lead to
- `how_to_find`: the cheapest way to learn it (a query, an interview round, a prototype test, a spike)

1-3 flip facts. More than that means the decision isn't ready: the call is `not-yet`.

## Loop rules
1. After each draft, show the call, confidence, top reasons and flip facts in 3-5 chat lines, with the page attached.
2. Ask one question, as clickable options when the app allows (`asking.md`). If the page has open questions and the user hasn't been asked yet, that is the offer to go through them: **Yes**, **Ask me later** or **No** ("Going through the open questions" in `asking.md`). Otherwise: **Accept**, **Challenge a rating** or **Add context**.
3. **New context:** add evidence items, update only the ratings it touches, then say what changed ("Value risk: medium → low, because E9").
4. **The user disputes a rating without new evidence:** you may change it, but record the user's view as an opinion-level (1) evidence item. Say plainly if the call now rests on opinion.
5. **Can a flip fact be checked now** (it's in a connected tool or a document they can share)? Offer to look. If it needs work outside the conversation, it becomes a next step.
6. Re-render after every change. Never show a stale page.
7. Stop when the user accepts, or nothing left can be learned in this conversation.
