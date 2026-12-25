# Asking the user: clickable choices first

Choosing is faster than typing. Whenever the skill offers a choice, show it as **clickable options** if this session has a tool for that, and fall back to typed options only when it doesn't.

## Which tool
Check the tools available in this session. Don't name the tool to the user; just ask.
- **Claude apps (web, desktop, mobile):** the interactive-options tool (often named `ask_user_input`). It shows single-choice, multi-choice or ranking questions as tappable options at the bottom of the chat, and the user can still type instead.
- **Claude Code and the Agent SDK:** `AskUserQuestion`. 1-4 questions per call, 2-4 options each, a header of up to 12 characters, `multiSelect` for several picks. An "Other" choice for free text is added automatically.
- **Neither available:** write the options in the message as a short lettered list (A, B, C) with the recommended one first, and say the user can reply with a letter.

## How to ask
- **Keep the step label.** Put the progress in the question or header ("Start 2/5", "Review"), so the numbered steps still read in order.
- **2-4 options.** Put the recommended option first and mark it "(recommended)", with a few words on why. Each option gets a one-line description of what happens if chosen.
- **Best guess as an option.** When you can guess the answer (the decider, the level, the audience), offer the guess as the first option and "Someone else" or "Skip" as others.
- **Leave room to type.** Every card lets the user answer in their own words; never force a choice that doesn't fit.
- **Batch small questions.** Up to three related questions on one card (quick start, sharing check), not one card per turn.
- **Open questions stay open.** "What is the decision?", "What did the beta show?" and other facts are asked as plain questions, not squeezed into options.
- **Never make the choice for the user** by preselecting it in text after the card. Wait for the answer.

## Where the skill offers choices
| Step | Question | Options |
|---|---|---|
| Start | Level | Feature · Epic · Product (your proposal first, with the reason) |
| Start | Who decides and by when | Your guess · Someone else (type) · Skip |
| Start | How to work | Step by step (recommended) · Paste everything · Best guess |
| Context | Where to look for an item | The connectors available now · Upload or paste · Skip this item |
| Context | Audience (product) | Internal · External · Both |
| Review | With the first page: go through what's still open? | Yes, one at a time (recommended) · Ask me later · No (see below) |
| Review | Each open question | Your best guess · Another likely answer · Don't know yet · Stop here |
| Review | After each draft, once the open questions are settled | Accept · Challenge a rating · Add context |
| Review | A disputed rating | Keep · Change to … (the level you'd change it to) |
| Outcome | Status | Keep as draft · Mark final |
| Outcome | Sharing check, per item | Keep · Use the rewrite · Remove (several items on one card) |
| Outcome | Style, one brand pack installed | Use the <Brand> style · The Alpine look, with your initials · Another pack or colours · Default |
| Outcome | Style, several installed | One option per brand, the user's default first · Another style (`brands.md`) |
| Outcome | Style, none installed | Upload a brand pack · The Alpine look, with your initials · Give colours now · Default |
| Outcome | Verdict colours (with a brand) | Brand colours · Call colours |
| Outcome | Score | No score (recommended unless ranking) · ICE · RICE |
| Outcome | Next step | The fitting next step · Something else · Done |
| Revisit | Each check | Holds · Came true / hit / missed · No result yet (then ask what was found) |
| AI feature | Must-pass failure modes | Multi-choice over the drafted failure modes |

## Going through the open questions
A page often comes with things nobody knows yet: the open questions (`gaps`) and the facts that would change the call (`flip_facts`). Don't leave the user to find them. **Offer to go through them, in the message that shows the page:**

> **Go through what's still open?** 3 open questions, and 2 facts that could change the call.
> - **Yes, one at a time** (recommended): I ask, you tap or type, and then I update the page
> - **Ask me later**: I'll offer again before we finish, or when you come back to this page
> - **No**: they stay on the page as open, and I won't offer again

`render.py` prints an `open questions note` with the numbers and the list when the offer is due. Use the page's own count, so the chat and the page agree. Save the answer in `decision.json` as `open_questions`, so it lasts:

| Answer | `open_questions` | What happens |
|---|---|---|
| Yes | `done`, once you have gone through them | Ask as below. Afterwards ask only about questions that are new |
| Ask me later | `later` | Don't bring it up in the next replies. Offer once more before the page is final, and when the user comes back with the saved file |
| No | `no` | Don't offer again for this decision. If the user asks for the questions themselves, go through them |

No answer, or an answer about something else, counts as "Ask me later". Ask the usual review question (accept, challenge a rating, add context) after this one is settled, not on the same card.

**After Yes:**
1. **One question per turn**, with progress ("Open question 2 of 5"). Start with the ones that could change the call, then the rest. Ask something that stands in both lists once.
2. Say in half a sentence what the answer would change.
3. Make it clickable where the likely answers are clear: your best guess first, another likely answer, **Don't know yet**, **Stop here**. A fact or a number is a plain question. Never offer a made-up figure as an option.
4. Skip what can only be learned by a test, interviews or somebody else, and say so at the end: those are next steps. If that is all of them, don't offer. Offer to look first when a connected tool may hold the answer.
5. An answer is evidence like any other: save it with the user as its source and rate it honestly. "Don't know yet" stays open on the page.
6. After the last one, or at "Stop here", update everything the answers touch, take the answered ones off the open list and render **once**. Say in 2-4 lines what changed, whether the call moved, and what is still open. After "Stop here" with questions left, save `later`.
7. Then ask the review question.

**Only one thing open?** Ask it straight away, without the offer.
