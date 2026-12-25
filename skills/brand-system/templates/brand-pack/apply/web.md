# Web pages, dashboards and HTML artifacts

1. Paste `css/brand.css` into the page's `<style>` (or link it). It defines `--color-*`, `--font-*`, `--spacing-*` and `--radius-*` for the default theme, and the dark theme under `[data-theme="dark"]` when the brand has one.
2. Style with the variables, never raw hex: `background: var(--color-background); color: var(--color-text);` Buttons and key highlights use `--color-primary` with `--color-on-primary` text.
3. Fonts: use `var(--font-heading)` and `var(--font-body)`. For Google fonts, load them from `https://cdn.jsdelivr.net/npm/@fontsource/<family-slug>@5/<weight>.css` (e.g. `@fontsource/inter@5/400.css`), a host most artifact previews allow. The fallback stack covers the rest.
4. Spacing and corners come from `--spacing-*` and `--radius-*` only. Mixing in other values is what makes a page look assembled.
5. Logo: inline the SVG from `assets/` or reference it as `<img>`. Use the inverse version on dark sections. Respect minimum size and clear space.
6. Charts inside dashboards: follow `apply/charts.md`.
7. Balance the colours about 60-30-10: 60% the light background, 30% the primary and its lighter shades (one strong panel, tinted side panels, chart fills), 10% the accent. A page that is nearly all white or grey uses the brand too little. Accent is for highlights. Never use it for body text unless the summary says it passes contrast.
8. **Dark mode:** the dark theme lives under `[data-theme="dark"]` in `css/brand.css`. Use it when the page is dark or follows the visitor's setting (`prefers-color-scheme`), and swap to the negative logo in dark.
9. **Favicon** (if `assets/favicon/` exists): copy the files next to the page and add
   `<link rel="icon" href="favicon.svg" type="image/svg+xml"><link rel="icon" href="favicon.ico" sizes="any"><link rel="apple-touch-icon" href="apple-touch-icon.png">`
10. **Background** (if defined): add the class `brand-background` to a hero or full-page section; it uses the theme's background file. Keep it behind short text blocks, not behind long articles.
