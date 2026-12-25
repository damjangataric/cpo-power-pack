---
name: brand-system
description: Build, upgrade and check a brand's design system (logo and its variations, favicon, colours in light and dark mode, typography, iconography, tone of voice, layout, imagery, brand backgrounds) so everything made with Claude comes out on-brand. Shows a coverage dashboard with what is defined, what is next and the tier reached (Basic, Advanced or Professional), and packages the result as a shareable brand skill for individuals or whole teams. Use this whenever someone wants to set up or improve brand guidelines, a design system, brand kit, style guide, visual identity or brand tokens for AI work, uploads brand guidelines, logos, templates or examples to capture their brand, asks how complete their brand is, or wants to check their design system, even if they never say design system.
license: MIT
metadata:
  author: Damjan Gataric
  version: "0.3.6"
  repository: https://github.com/damjangataric/brand-system
---

# Brand System

Helps a brand owner capture their visual and verbal identity once, in phases, so that every output made with Claude (docs, decks, pages, charts, images, video) uses the right logo, colours, fonts and voice.

**What it does:** builds and maintains the design system, shows progress on a dashboard, checks the system for gaps, and packages it as a `<brand>-brand` skill.
**What it doesn't do:** make the brand's artifacts. Once the brand skill is installed, Claude makes those as usual, and the brand skill tells it how to apply the system.

## How the pieces fit

```
source pack (working folder)          brand-system scripts              shareable output
  brand.json   manifest: logo,  ──►  validate · score · check   ──►  <slug>-brand/      (skill folder)
  tokens.json  colours, fonts,       render_dashboard                 <slug>-brand-v<version>.skill (zip to install)
  tokens.dark.json  …                package_brand
  assets/      logos, images
```

- **brand.json**: everything that isn't a design token (logo files and rules, font sources, icons, voice, imagery, layout grids, history).
- **tokens.json**: design tokens in the W3C DTCG 2025.10 format (colours, fonts, type scale, spacing, radius); dark-theme overrides go in **tokens.dark.json**. DTCG files open in Figma Tokens Studio, Style Dictionary and other tools.
- Edit with `scripts/brand_edit.py` rather than by hand. It writes valid tokens and re-validates after every change.

All scripts are in `scripts/` and need Python 3.8+. `jsonschema` is optional (schema checks), `Pillow` and `pypdf` are only needed for ingesting images and PDFs.

## The coverage model

Eight categories (logo, colour, typography, iconography, tone of voice, layout, imagery, backgrounds), each filled to a depth: **0 Missing · 1 Defined · 2 Systematic · 3 Enforced** (imagery stops at 2). Depth is cumulative. The criteria live in `rules/coverage.json`.

| Tier | Requires |
|---|---|
| Basic | Logo, Colour and Typography Defined |
| Advanced | Basic + Colour and Typography Systematic + Layout Defined |
| Professional | Advanced + Logo and Layout Systematic + Iconography, Tone of voice, Imagery and Backgrounds Defined |

"Checked" (✓) means check me found no errors. The coverage % is the share of the whole grid that's filled (23 cells), not progress toward the goal tier. Say "55% of the full system", never "55% of the way to Professional". Typography is in Basic on purpose: every output contains text, so a brand without a font is off-brand from the first word.

## Modes

Work out the mode from the request and from whether a source pack already exists (a folder with `brand.json`; also look for one the user uploads as a zip).

| Mode | When | Do |
|---|---|---|
| **Set up** | No pack yet | Steps 1–5 below |
| **Upgrade** | A pack exists; user wants more coverage | `refresh.py`, show the dashboard, work through `next` |
| **Status** | "How complete is my brand?" | `refresh.py`, show the dashboard, summarise in one or two lines |
| **Check me** | "Check my design system" | `check_system.py`, then `refresh.py` (the dashboard lists every finding with its fix); explain each issue in plain words |
| **Package** | Goal reached, or user asks to share or install | Ask "just you, or a team?", then `package_brand.py --audience …`, then `references/sharing.md` |
| **Finish a draft** | A pack has `pendingDraft` (dashboard banner), or the user answers your proposals | `draft.py status`, walk through the waiting categories, then `draft.py accept` / `discard` |

## Guide the owner: interview mode

Lead the owner through the work; never leave them guessing what to do next. Follow `references/interview.md`:
- Ask in three forms: **upload** (say which file works best), **decision** (options with your recommendation first), **info** (one short question with an example). One line on why each matters, and always a "skip for now".
- **At most three questions per turn,** uploads before typed answers, with the environment's choice tool when there is one.
- **After material arrives, review it with the owner:** contradictions, then errors, then decisions for the goal, then warnings (fix, or keep with the owner's reason via `brand_edit.py accept`), then optional extras.
- **End every step by offering the next two or three** as choices, plus "stop here".
- **Fast lane:** if the owner uploads material or says "use defaults", skip the questions and go straight to the review.

## Set up, step by step

**1. Start the pack.** Ask the brand name and which tier they're aiming for. Describe the tiers in one line each; default to Basic, since they can upgrade any time. Then:
```bash
python scripts/init_brand.py <pack> --name "Vertigoat" --goal basic
```
Put the pack where it will survive: the user's project folder if you have one, otherwise the working directory, and deliver it as a zip at the end of the session (see "Keeping the pack").

**2. Ask for material before asking questions.** "Do you have brand guidelines, a logo file, a PowerPoint or Word template, or a website I can look at?" Existing material is faster for them and more accurate than memory. If they share any, follow `references/ingest.md`: extract, confirm in one summary, save.

**3. Fill the gaps, one category at a time,** in the order the dashboard's Next list gives (it follows the target tier). For each category, read its reference file and follow it:
`references/categories/` → `logo.md` (variations, favicon), `colour.md` (light and dark themes), `typography.md`, `iconography.md`, `voice.md`, `layout.md`, `imagery.md`, `backgrounds.md`

Keep each turn light: up to three questions in the forms from `references/interview.md`, each with a proposal they can accept ("I'd suggest 8px spacing and 8px corners. OK?"). Derive what can be derived (neutral ramp, roles, dark theme, type scale) and show it for confirmation. End the step by offering the next ones.

**4. Refresh the dashboard after every notable change.** Notable means: something confirmed or accepted, a logo or other file added, a draft started, accepted or discarded, a check run, a package built. Several small edits in one turn get one refresh, at the end of the turn. Never end a turn that changed the pack with a stale dashboard.
```bash
python scripts/brand_edit.py log <pack> "Colour roles and dark theme added" --bump minor
python scripts/refresh.py <pack>    # validate, check, score and render in one call; says what changed
```
Show the dashboard the way this environment shows HTML: publish or update it as an artifact if you can, otherwise present the file (or open it in a browser in Claude Code). Reuse the same artifact on later updates instead of making new ones. The dashboard starts in a neutral theme and switches to the brand as each part gets defined (colours, then fonts, then logo). That switch is the user's visible reward, so keep chat text short and let the dashboard carry the status.

The dashboard is also the owner's hub. Each next step shows why it matters, about how long it takes and what to have ready, and a **Start** button that copies a ready prompt for the chat (a dashboard can't post into the chat itself). Each category row has a "review or change" prompt, and the Share card shows whether the team's pack is up to date. When the owner pastes one of these prompts, begin that step.

**5. Finish.** When the goal tier is reached: run check me, fix or explain the issues, ask "just you, or a team?", package (`references/sharing.md`), deliver the `.skill` file and a copy of the source pack (`save_copy.py`), run `refresh.py` so the dashboard shows the packaged version, and say in one line what the next tier would add. For a team, the pack includes `TEAM.md`, a one-page guide for colleagues; give the owner only the sharing steps that fit their plan. Always say that the pack is added once, not to each chat, and how to keep several brands and set a default ("Set it up once" in `references/sharing.md`).

## Drafts: proposals wait for a yes, and the user gets reminded

Whenever you propose more than a value or two that the user hasn't confirmed yet (a derived palette, a font pairing, generated logo variations, backgrounds, defaults for a whole category), put them in a **draft**, not the real pack:
```bash
python scripts/draft.py start <pack>        # creates <pack>-draft/; make all proposals there
python scripts/draft.py status <pack>       # what's waiting, since when, and the tier it unlocks
python scripts/draft.py accept <pack> [--only colour,typography]
python scripts/draft.py discard <pack> [--only logo]
```
Then the real pack only ever holds what the owner said yes to, and the open draft drives the reminders:
- **The dashboard** shows a banner ("3 proposals waiting for your yes · started 2 days ago · accepting gets you to Advanced"), and Next lists the draft first.
- **At the start of every session** with an existing pack, run `draft.py status`. If something is waiting, open with one line: what's waiting, how long, and what accepting unlocks. Then offer to review it now, one category at a time. Say it once per session, not in every reply.
- **At the end of a session** with a draft still open, list what's waiting in one line, so the user knows where to pick up.
- Accepting confirms generated files automatically. Outside a draft, `brand_edit.py confirm` does the same.

Keep the nudge useful, not nagging: lead with what accepting unlocks, offer the smallest next step ("just the colours?"), and if the user declines, don't raise it again that session.

## Principles

- **The user decides; you propose.** A design system becomes the source of truth for everything made with it, so a guess saved as "the brand" spreads into every output. Present derived or extracted values as proposals and save them only after a yes. Don't invent brand facts (a Pantone conversion, a "brand font" nobody named, voice traits from thin air).
- **Defaults are fine when labelled.** If the brand has no opinion on spacing or grids, sensible defaults are a kindness. Say they're defaults.
- **Never alter the logo** beyond what the user approves. Recoloured single-colour and negative versions, lockups assembled from separate symbol and wordmark files, and favicons are fine **as proposals**. Don't redraw or retype wordmarks.
- **Look at everything you generate before you show it.** Render logos, favicons and backgrounds to PNG and view them (and open the dashboard). Scripts can fail quietly: a detail lost in a recolour, a pattern clipped at the tile edge, a transparent corner. If something looks wrong, say so and fix or drop it; don't pass it on as a proposal.
- **Light and dark are both first-class.** When the brand has a dark theme, check every proposal in both (the dashboard shows them side by side), and pair dark backgrounds with the negative logo.
- **Licences matter.** Commercial and Adobe fonts are never bundled. Copy in only images the user owns or may use. Don't copy a confidential brand book into the pack; the pack needs the decisions, not the document.
- **Keep history.** Log each meaningful change with `brand_edit.py log`. It feeds the dashboard's Done list and the version number.
- **Stay in scope.** If the user asks for a deck or a page during setup, finish or pause the current step, then make it using the system so far. The brand pack's apply notes (`templates/brand-pack/apply/`) say how.

## Check me

```bash
python scripts/check_system.py <pack>
```
It checks the system, not finished artifacts: contrast of every colour role in every theme (WCAG AA), fallbacks and licences for fonts, logo files (missing, raster, live text), icon rules, voice word lists, and the spacing grid. Errors block the Enforced depth. Warnings are advice; contrast warnings are carried into the brand pack as usage limits. Each finding has an id. When the owner keeps a warning on purpose (often because the brand book says so), record it with `brand_edit.py accept <pack> <id> --reason "…"`; it then shows as kept, with the reason, instead of coming back. Errors can only be fixed. **The script is a floor, not a ceiling.** After running it, look at the pack yourself for what scripts can't judge: whether the logo still reads at its minimum size, which brand colours people will be tempted to use as text, gaps a user of this brand would hit first, and rules that contradict each other. Add what you find to the reply. Explain issues in plain words, for example "Your accent orange is too light to use for text on the dark background. It's fine for icons and buttons with large text."

## Keeping the pack

In environments without a persistent project folder, the pack only exists for this session. At the end of each working session, run `save_copy.py <pack> -o dist/` and deliver the zip alongside any `.skill` file, and tell the user to bring it back to continue. When they do, unzip it and resume in Upgrade mode. If they bring several, use the one with the latest date and time in its name.

**Every file the user downloads has a version in its name.** Deliver files under the names the scripts give them; don't rename them or hand over a bare `dashboard.html` or `<slug>.zip`:
- **Brand pack:** `<slug>-brand-v0.6.1.skill`. The brand's version. If the brand changed since the last package and nobody raised the version, `package_brand.py` raises the patch number and says so; pass that on in one line. For a bigger change, use `brand_edit.py log --bump minor` first.
- **Source pack:** `<slug>-source-v0.6.1-2026-12-22-174405.zip`, from `save_copy.py`. The date and time tell working copies of one version apart.
- **Dashboard as a file:** `<slug>-dashboard-v0.6.1-2026-12-22-174405.html`, from `save_copy.py --dashboard`. When you show it as an artifact, keep updating the same one.

The skill's name and folder stay `<slug>-brand` with no version. With a version in the name, each update would be a separate skill, and the old one would stay on next to it.

## Scripts

| Script | Use |
|---|---|
| `init_brand.py <pack> --name … --goal …` | Start an empty pack |
| `brand_edit.py <command> <pack> …` | All edits: `color`, `derive`, `font`, `scale`, `spacing`, `radius`, `logo`, `set`, `add`, `log`, `confirm`, `accept` / `unaccept` (keep a warning on purpose) (run with `-h` for details) |
| `ingest.py <files…> -o candidates.json` | Extract candidate colours, fonts, logos and voice lines from uploads |
| `validate_brand.py <pack>` | Schema, file and alias validation |
| `check_system.py <pack>` | Check me |
| `score_coverage.py <pack>` | Coverage grid, tier and next steps (writes state.json) |
| `render_dashboard.py <pack>` | Self-contained dashboard HTML |
| `refresh.py <pack>` | Validate, check, score and render in one call, with a one-line summary of what changed. Use it after every notable change |
| `logo_tools.py recolor / lockup / favicon <pack> …` | Single-colour and negative versions, vertical/horizontal lockups from symbol + wordmark, favicon set |
| `backgrounds.py <pack> --style …` | Solid, gradient or quiet pattern backgrounds in every theme and standard sizes, kept readable |
| `adapt_background.py <pack> <image> --uses …` | Adapt the brand's own cover or key visual to each use: image on one side, text on a solid area |
| `draft.py start / status / accept / discard <pack>` | Keep proposals separate until the owner says yes |
| `package_brand.py <pack> -o dist/ [--audience solo\|team] [--owner "Name"]` | Build the `<slug>-brand` skill folder and `<slug>-brand-v<version>.skill`; for a team, with `TEAM.md`. Raises the patch number if the brand changed since the last package |
| `save_copy.py <pack> -o dist/ [--dashboard]` | Dated, versioned copy of the source pack (or the dashboard) for the user to download |

`examples/vertigoat/` in the repository is a complete fictional pack at the Professional tier, to look at or test with.
