# Slides and presentations

Applies to .pptx files, Slides artifacts and HTML decks.

1. **Set colours in the theme or master, not on each shape.** In python-pptx, set the theme colour scheme (dk1 = text, lt1 = background, dk2 = primary, lt2 = surface, accent1 = primary, accent2 = accent, accent3+ = chart series) and fonts (major = heading, minor = body). Per-shape colours drift and can't be re-themed.
2. Fonts: the brand font first. If it isn't a font the viewer's computer will have (Google, Adobe or commercial fonts in a .pptx), use the substitute from `typography.substitutions.slides` in the summary, or the first widely installed font in the fallback stack. Say so when handing over.
3. Layout: title top-left on the grid margin; one idea per slide; generous space (`spacing.xl` and up between blocks).
4. Logo: one placement, consistently (usually a corner of the title and closing slides, small on content slides). Inverse logo on dark slides. Never stretch.
5. Backgrounds: mostly `background`; use `primary` for section dividers with `on-primary` text.
6. Charts: `apply/charts.md`. Tables: header row in `surface` with `text`, borders in `border`.
7. HTML or Slides-artifact decks: also follow `apply/web.md` for CSS variables.
8. **Light and dark slides:** pick one per deck, or use dark only for section dividers. Dark slides use the dark-theme roles and the **negative** logo.
9. **Backgrounds:** use the 1920x1080 brand background on title and section slides (matching the slide's theme). With an image background, keep all text in its clear area (see the Backgrounds table). Content slides stay plain or solid.
10. Small logo on content slides: use the **symbol** if the full logo would fall below its minimum size.
