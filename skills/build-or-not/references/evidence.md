# Evidence strength

Every fact goes in `evidence[]` with `id` (E1, E2…), `claim`, `source`, optional `url`, and `strength` 0-4.
Simplified from Itamar Gilad's confidence meter. Rate what the evidence *is*, not how much you like it.

| Strength | Name | Typical examples | Not this |
|---|---|---|---|
| 0 | Assumption | Your guess; a number nobody sourced; "should be easy" | — |
| 1 | Opinion | Stakeholder or exec belief, "customers want it", gut feel, a competitor has it, one loud customer | A senior title does not raise the level |
| 2 | Anecdote | A handful of interviews, sales call notes, a few support tickets, a team estimate, expert review | 30 tickets that all came from one account |
| 3 | Data | Product analytics, funnel metrics, survey at scale, market sizing from a credible source, many tickets across accounts, a detailed estimate with a spike | A dashboard nobody checked the definition of |
| 4 | Tested | Prototype or usability test with target users, fake door, concierge, beta, A/B test, paid pilot, a technical proof of concept | A test with your own colleagues as users |

Rules
- **Missing information is not evidence.** "No estimate exists" or "no customer research yet" goes in `gaps` (shown as "What we don't know yet"), never in `evidence`. The checker rejects evidence claims that start with "No …".
- **Votes, tickets or requests from many different customers are data (3)**, not anecdote. A handful is anecdote (2).
- **One fact, one item.** Split "analytics and interviews show…" into two items.
- **Source must be findable.** "Product analytics, trial funnel Q4" beats "data". Add a `url` when you read it from a connector.
- **The user's estimate is level 2** if it comes from the people who would do the work, otherwise level 1. Say "estimate" in the claim.
- **Conflicting evidence:** keep both items, and say which one you weighted and why in the rating summary.
- **Old evidence:** if older than about 12 months for a fast market, say so in the claim and consider rating one level lower.
- A rating's evidence level is the **strongest** item it cites (render.py shows this). So don't cite weak items just to pad. Cite what the rating actually rests on.
