# Assessment criteria

Rate in this order. Write each summary as one or two plain sentences that a busy exec understands without the conversation.

## 0. Who it is for (`audience`)
Ask early: does the thing have **internal users** (our own teams), an **external market** (customers who buy or choose it), or **both**? Set `audience` to `internal`, `external` or `both`.
- A dual-purpose product (for example an internal academy that is also sold) has two cases. The internal case can stand on its own even when the market case is unproven, so don't rate value or viability on the external side only.
- For `both`, give the value and viability risks a `by_audience` list with one rating and summary per audience, and set the overall rating to the one that matters most for the call. Say which in the summary.

## 1. Problem worth solving (`problem`)
- `statement`: the problem in the customer's terms, not the solution. "Trials take 6.5 days to send a first invoice", not "We need a wizard".
- `who`, `size` (how many, how often, how much it costs them or us), `today` (what they do now: the workaround is the real competitor).
- If the user only has a solution, ask: "What problem does this solve, and for whom? How do we know?"

## 2. The four risks (`risks`, all four required), after Marty Cagan
| Risk | Question | Low risk looks like | High risk looks like |
|---|---|---|---|
| value | Will customers buy it or choose to use it? | Tested demand, people already pay for workarounds | Only internal belief, no customer evidence |
| usability | Can users work out how to use it? | Familiar pattern, prototype tested | New interaction, complex setup, untested |
| feasibility | Can we build it with our time, skills and tech? | Known tech, solid estimate, team has done similar | New tech, vague estimate, key dependency outside the team |
| viability | Does it work for the business: sales, finance, legal, support, brand? | Fits pricing and strategy, stakeholders consulted | Margin unknown, legal or compliance questions open, sales can't sell it |

At **product** level, the viability summary must cover the business model (pricing, unit economics) **and** go-to-market (channel, who sells it, sales motion). Ask about both if they're missing.

Viability is judged against **the return the user expects**, which isn't always revenue: savings, client references, hiring, learning or a showcase can be the point. Ask before pricing (see levels/product.md item 4). Revenue math that doesn't drive the call belongs in viability or cost, not in the reasons.

**The user's differentiator.** Ask once: "What makes this different from what's already out there?" Record it in `differentiator` (`text`, the `risk` it belongs to, usually value or usability, and `by`). The page shows it in that risk's row as the user's view. Rate the risk on evidence, not on the claim.

A risk rating says **how likely this risk is to sink the bet**, not how good the idea is. Name the evidence it rests on.

**Competitor comparison.** When you find a competitor, don't stop at "they exist" or their feature list. Compare on the dimensions that decide how a product wins, and note each one as evidence with a source:
- **Medium and channel:** where the product lives (mobile app, web, desktop, inside Slack or Teams, email, an LMS or other host platform) and whether that is where its users already spend their time. Example: a learning product built on a mobile app competes for short daily moments; a web platform competes for desk time.
- **Who buys and who uses:** the buyer (HR, IT, a team lead) and the user, and the sales motion (self-serve, sales-led, partner).
- **Pricing model:** per seat, per company, freemium, one-off.
- **Core mechanic:** what users actually do in it (for example gamified streaks, cohorts, practice on real tasks).
- **Content or data source:** whose content or data it runs on, and who keeps it current.
Then ask the user one question per dimension where their idea differs or hasn't been decided: "Competitor X is mobile-first. Where would yours live, and why?" A dimension nobody has decided goes in `gaps`; a deliberate difference goes in the positioning and is tested in the pre-mortem. The medium also changes usability (short sessions on a phone, longer ones at a desk), feasibility (native apps cost more) and go-to-market (app stores, IT approval, single sign-on).

## 3. Strategic fit (`fit`)
Link to a stated strategy, goal or OKR, and cite it. If no strategy document exists, say so: fit is then opinion-level at best.

## 4. Cost and opportunity cost (`cost`)
- `estimate` (one-off), `ongoing` (run, support, maintenance), `opportunity_cost` (what doesn't get done).
- For an epic, ask about cost of delay: what do we lose per month by waiting?

## 5. Alternatives (`alternatives`)
Always consider: a smaller slice or test, buy or integrate, partner, a process or people fix, and **do nothing**. Mark the recommended option `"chosen": true`. If the recommended option isn't the original idea, the call is usually `build-smaller` or `dont-build`.

**One-way-door check for smaller slices.** For every smaller slice, ask: "Would this slice need a rebuild to grow into the full scope?" Look for decisions that are expensive to undo later: tenancy (single- vs multi-tenant), the data model, identity and permissions, platform (web vs native), and integrations other systems depend on. If the slice would close a one-way door, prefer a slice that is **architecture-ready but feature-light**: build the foundation the full scope needs and hold back features, billing or self-serve. Say this in the option's `why`. Ask the user too: they often know from past projects which shortcuts forced a rebuild.

## 6. Pre-mortem (`premortem`)
Three likely reasons this fails a year from now. Each one should point at a risk above or show a risk you missed. Go back and fix that risk if needed.
If the user named a differentiator, at least one line tests it: "Even with the board-game progress view, it failed because…". A pre-mortem that ignores the main bet behind the idea misses the most useful failure.

## Drafting the call
1. Is the problem real and big enough? If not, the call is `dont-build`, or `not-yet` if it's unknown.
2. Any risk rated **high** with evidence of 2 or less? Then `build-smaller` (test that risk first) or `not-yet`.
3. Key risks (see the level file) meet the level's evidence bar? Then `build` is possible.
4. Is a cheaper alternative nearly as good? Then `build-smaller` or the alternative.
5. Set confidence from the evidence, not from how much the call is liked. Mostly 3-4: high. Mixed: medium. Mostly 0-2: low.
Don't add up scores into one number. The page shows ratings with their evidence, which is more honest.
