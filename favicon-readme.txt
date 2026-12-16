Single M favicon — replaces MPG pack.

Copy favicon.svg and favicon.ico to the site root. Replace old favicon declarations with these on all pages or in the shared head:
<link rel="icon" href="/favicon.ico?v=2" sizes="any">
<link rel="icon" href="/favicon.svg?v=2" type="image/svg+xml" sizes="any">

The primary SVG is a single M in Inter Display ExtraBold (approximation of the site's header type), converted to a vector path. The transparent SVG adapts to prefers-color-scheme. The ICO and PNGs have a white outline directly around the black M for contrast on dark and light tabs. favicon-fallback.svg is the static vector equivalent. favicon-cream.svg is an optional alternative, not intended for simultaneous installation.

The version query helps invalidate cached favicons. Browser theme and system color scheme may differ. No external font or JavaScript is required.
