# Charts and data visualisation

1. **Series colours in this order:** the "Chart series" list in the summary. One series = `primary`. Don't let a library's default palette in.
2. Text, axes and gridlines: labels in `text-muted`, gridlines in `border`, titles in the heading font. Background matches the output (`background` or `surface`).
3. Highlight one thing: show the rest in a neutral step and the point of interest in `primary` or `accent`.
4. Small brand palettes (2–3 colours) run out fast. For more than the listed series, use neutral steps or split the chart. Never invent new hues.
5. Matplotlib: set `rcParams["axes.prop_cycle"]`, `font.family`, `text.color` and `axes.edgecolor` from the tokens before plotting. Plotly or Vega: set the same values in a template or theme.
