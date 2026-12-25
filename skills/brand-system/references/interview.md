# Interview mode

The skill guides the owner like a good designer would: short questions, a recommended answer for each, and a clear next step. Use it from the first message to the last. The owner should never have to work out what to do next on their own.

## The opening interview

For a new brand, start with these five, in this order, over two or three turns. Skip any the owner already answered.

1. **Brand name** (info): "What's the brand called, as it should appear in documents?"
2. **Who will use it** (decision): "Just you, or a team? **A team (recommended if colleagues make decks or documents too)** · Just me". Remember the answer: it decides how you package at the end (`--audience team`, and ask who owns the brand).
3. **Goal** (decision): "**Basic: logo, colours, fonts. About 15 minutes (recommended to start)** · Advanced: plus a full colour and type system and spacing · Professional: everything, including voice, icons, imagery and backgrounds". They can upgrade any time.
4. **Light, dark or both** (decision): "Will your slides and pages be light, dark or both? **Both (recommended if any of your material is dark)** · Light · Dark".
5. **Upload what you have now** (upload): "Upload anything that shows the brand: logo files (SVG best), a brand book PDF, a PowerPoint or Word template, a cover or banner, or a website address. Nothing yet? We'll build it together."

Run `init_brand.py` after questions 1 and 3. If material arrives, go to the review below. If not, work through Next, one category at a time.

## Three kinds of question

Each next step in `state.json` has a `kind` (from `rules/next-steps.json`). Ask it in that form:

| Kind | Ask like this | Example |
|---|---|---|
| **upload** | Name the file that works best, and what to do if they don't have it | "Do you have your logo as an SVG? A large PNG with a transparent background works too. No file? I can wait, or we skip it for now." |
| **decision** | Two to four options, your recommendation first and marked | "Corner style: **Soft, 8px (recommended, matches your logo's curves)** · Sharp, 0px · Round, 16px" |
| **info** | One short question with an example answer | "Describe your brand's voice in three words. For example: warm, direct, expert." |

Every question gets:
- **One line on why it matters**, in the owner's terms. The step's `why` is a good start.
- **A way out:** "Not sure, skip for now." A skipped step stays in Next on the dashboard, so it's never a dead end. Don't ask it again in the same session unless the owner brings it up.

## Pace

- **At most three questions per turn.** One is often better.
- **Uploads before typed answers.** A logo, brand book, template or website answers many questions at once and is more accurate than memory. Ask for material first.
- **Use the environment's choice tool when there is one** (choice cards, a question tool or buttons). Otherwise write numbered options in plain text, so the owner can answer "2".
- **Propose, don't quiz.** Where a value can be derived (greys, roles, dark theme, type scale, spacing), show the proposal and ask "OK?". Put larger sets of proposals in a draft (see SKILL.md).

## The fast lane

Experienced owners shouldn't sit through questions. When the owner uploads material, or says "just do it" or "use defaults", skip the interview: extract and propose everything you can, then go straight to the review below.

## After uploads: the review

When material arrives (`references/ingest.md` extracts it), don't just save what you found. Work through what needs the owner, in this order, with a proposed fix for each:

1. **Contradictions between sources.** "The brand book says #E4572E, the website uses #E5582F. Use the brand book's value?"
2. **Errors** from check me. These break something for the people using the brand, like text that can't be read.
3. **Decisions still needed for the goal tier.** The dashboard's Next list, in order.
4. **Warnings** from check me. For each one, offer to fix it or keep it. If the owner keeps it, record why, in their words:
   ```bash
   python scripts/brand_edit.py accept <pack> <id> --reason "Brand book requires the light orange for headlines"
   ```
   The warning then shows as "kept on purpose" and stops coming back. The brand book wins. Errors can't be kept, only fixed.
5. **Optional extras** beyond the goal: mention them once, in one line.

Go through the list in batches of up to three, and refresh the dashboard after each batch that changed the pack.

## End of every step: offer what's next

Finish each step by offering the next two or three steps as choices, plus "stop here". Take them from `next` in `state.json`, with their rough time:

> Colours are done, and the dashboard now shows them. What next?
> 1. **Brand font** (about 2 min, needed for Basic)
> 2. **Logo for dark backgrounds** (about 3 min)
> 3. Stop here for today

The owner can also click **Start** on the dashboard. It copies a ready prompt that they paste in the chat. Treat a pasted Start prompt like any request: begin that step with its question.

## When the session ends

If the owner stops, say in one line where they are and what's next, mention a waiting draft if there is one, and deliver the source pack (see "Keeping the pack" in SKILL.md).
