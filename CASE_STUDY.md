# Case study: OVRA Shopify theme

**Role:** designer and Shopify theme developer (solo) · **Type:** personal project, built to sell · **Year:** 2026

See it running on the [demo store](https://ovra-demo-stwhu0vu.myshopify.com) or in the [video tour](https://www.youtube.com/watch?v=UGiXnv5FWM0). The first prototype's case study is in [`docs/archive`](docs/archive).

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
| Theme Store exclusivity | Private repo and an all-rights-reserved license |

## Results

33 sections · 1 preset · ~135 KB zip · 11/11 unit tests · 65/65 automated Theme Store checks · a full demo store with 50+ products, a clothing rail, a lookbook and two home pages.
