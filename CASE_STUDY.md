# Case study: OVRA Shopify theme

**Role:** designer and Shopify theme developer (solo) · **Type:** personal project, built to sell · **Year:** 2026

The full illustrated case study is at [`docs/case-study.html`](docs/case-study.html) and is published with the [live preview](https://cordellphillip.github.io/ovra-shopify-theme/case-study.html).

## Summary

A couple of years ago I designed a sneaker product screen in Adobe XD as a fan concept. In 2026 I turned it into **OVRA**, a minimal Online Store 2.0 theme for sneaker and apparel brands, with a homepage hero that spins the product 360° on its own.

## Key decisions

1. **Rebrand before building.** The concept used a real brand's logo and shoe. A sellable theme and a public repo need original branding, so I created the fictional brand OVRA and made the giant wordmark a merchant setting.
2. **A turntable that works with any media.** 3D model → 360° photo set (`#spin` alt text) → single-photo sway. The hero never breaks, and it gets better as the merchant's media gets better.
3. **Motion people can stop.** Pause control on every turntable, `prefers-reduced-motion`, a store-wide motion setting, off-screen pausing and keyboard scrubbing.
4. **Editor-first.** One `product-showcase` snippet drives both the hero and the product page, and every visual element is a setting.

## Challenges and fixes

| Challenge | Fix |
| --- | --- |
| Most merchants can't produce a 360° spin | Three-tier media fallback |
| Auto-rotation and accessibility (WCAG 2.2.2) | Pause button, reduced motion, off-screen pause |
| Liquid `and`/`or` evaluates right to left | Named booleans in a `{% liquid %}` block |
| Streaks in rendered test frames | Delaunay-meshed surfaces + per-panel depth bias |
| No Shopify CLI in the build sandbox | Custom Node linter; CI also runs `shopify theme check` |
| Theme Store exclusivity vs. a public repo | All-rights-reserved license instead of open source |

## Results

18 sections · 1 preset · ~60 KB zip · 10/10 unit tests · 0 JS errors in the scripted interaction run. Lighthouse audits are next, once the theme is on a development store with real products.
