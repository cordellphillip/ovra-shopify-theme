# OVRA — Shopify theme

A minimal Online Store 2.0 theme for sneaker and apparel brands. The homepage hero **spins the product 360° on its own**, using whatever media the merchant has.

![OVRA homepage hero](docs/screenshots/01-hero-desktop.png)

**[Live preview](https://cordellphillip.github.io/ovra-shopify-theme/)** · **[Case study](https://cordellphillip.github.io/ovra-shopify-theme/case-study.html)** · Designed and built by Cordell Phillip

> The preview is a static build that runs the theme's real CSS and JavaScript with sample data. Cart and checkout are simulated.

---

## Highlights

- **Editorial homepage hero.** Oversized words ("OVRA" top left, "SHOP" bottom right) bleed off the page around a center card with the auto-rotating product. Small type around it pulls the product's name, style, colors, price and release date. Every word and link can be changed in the theme editor.
- **Turntable product layout.** Each slide is a product picked in the theme editor. The stage uses the best media the product has:
  1. **3D model** (.glb) through Shopify's `model-viewer`: auto-rotate, drag to spin.
  2. **360° photo set**: 6+ images with `#spin` in their alt text play as frames. Drag or use the arrow keys to scrub.
  3. **Single photo**: a slow 3D sway, so the hero never looks broken.
- **Motion you can stop.** A pause button on every turntable (WCAG 2.2.2), `prefers-reduced-motion` support, a store-wide motion setting, and no rendering off-screen.
- **Minimal by default.** White page on a framed, generative topographic canvas, which can be turned off. One preset, **OVRA**, at launch; every color is a theme setting, so stores can restyle it in minutes.
- **Dropdown menus.** Each header tab opens a multi-column menu: bold section headings over a list of links, with an optional accent-colored launch link you pick by name. It opens on hover and on click, works with the keyboard (arrows and Escape), and turns into accordions on phones.
- **The theme editor is the dashboard.** Every word, color, font, block and spin setting is changed in Shopify's theme editor, with plain-language help text and links to the [theme guide](docs/merchant-guide.md). Nothing extra loads on the storefront.
- **No framework.** Vanilla web components (`<ovra-turntable>`, `<ovra-hero>`) and CSS custom properties. The theme zip is about 60 KB.

## What's included

| Area | Details |
| --- | --- |
| Sections | Announcement bar, editorial hero, turntable hero, featured product, featured collection, rich text, collapsible content, Custom Liquid, header, footer, product information (12 blocks), recommendations, collection grid, search, predictive search, cart, page, contact, blog, article, collections list, 404, password |
| Product | Reorderable blocks, quantity selector, media gallery (photos, video, YouTube/Vimeo, 3D), complementary products, collapsible tabs, variant picker with swatches (Shopify swatch data), AJAX add to cart, accelerated checkout, Shop Pay Installments, unit pricing, selling plans, gift card recipient form, pickup availability, app blocks, structured data |
| Discovery | Storefront filtering (list, swatch, price range), sorting, pagination, product recommendations |
| Store | `<shopify-account>` sign-in in the header, search suggestions, accounts (login, register, orders, addresses), gift card page with QR code, gift card page, newsletter, Follow on Shop, country/currency/language selectors, social links, payment icons |
| Quality | Translatable strings (`locales/`), focal-point-aware images, skip link, visible focus, 44px touch targets |

## Install on your store

**Upload the zip** (no tools needed)

```sh
npm run package            # writes dist/ovra-theme-<version>.zip
```

In Shopify admin, go to **Online Store → Themes → Add theme → Upload zip file**.

**Or use Shopify CLI**

```sh
npm install -g @shopify/cli
shopify theme dev --store your-store.myshopify.com     # live-reload dev theme
shopify theme push --unpublished                        # upload as a new theme
```

`.shopifyignore` keeps `docs/`, `tools/` and `tests/` out of the store.

## Making a product spin

| You have | Do this |
| --- | --- |
| A 3D model | Add the `.glb` to the product's media. |
| A 360° photo set | Upload the frames in rotation order (12–36 works well) and put `#spin` in each image's alt text. |
| A 360° set per colorway | End each frame's alt text with `#spin:<color>`, e.g. `#spin:Red`. Picking that swatch swaps the whole set and keeps the viewing angle. |
| One photo | Nothing to do. The hero sways it. |

Sample media for the **Court 1 High** demo product is in [`docs/sample-media/court-1-high`](docs/sample-media/court-1-high): transparent cutouts in Green and Red, a 36-frame spin set per color and a `.glb` per color. All of it was made from one side-view photo with [`tools/photo-to-360`](tools/photo-to-360), which cuts out the shoe, recolors only the green panels and builds a 2.5D turntable. Side and three-quarter views are faithful; straight-on toe and heel views are approximations.

### Setting up the dropdown menus

In **Online Store → Navigation → Main menu**, nest the links three levels deep. The demo uses a lean setup: two dropdowns and about 8 collections.

```
Catalogue                   ← dropdown → /collections/all
├─ New Drops  → Court 1 High — Forest · Featured · New Arrivals · Best Sellers
├─ Shoes      → Lifestyle · Running · Training
├─ Clothing   → Tops · Bottoms · Outerwear
└─ Sale       → Flash Sale · Discounted
Shoes                       ← header tab (dropdown)
├─ New Drops                ← column heading → collection
│  ├─ Court 1 High — Forest   (highlighted: Header › Highlighted dropdown link)
│  ├─ Featured
│  ├─ New Arrivals
│  └─ Best Sellers
├─ Lifestyle  → Street · Casual · Comfort · Professional
├─ Running    → Trail · Road · Racing
└─ Training   → Gym · Court
Clothing
├─ New Drops  → Featured · New Arrivals · Best Sellers
├─ Tops       → T-Shirts · Hoodies · Sweaters · Graphic Tees
├─ Bottoms    → Pants · Shorts · Underwear
└─ Outerwear  → Coats · Jackets · Vests
Sale                        ← no nested links, so a plain link
```

Sub-links can point to a filtered view of their column's collection (e.g. `/collections/lifestyle?filter.p.tag=street`), so they don't need collections of their own. Men, Women and Kids work best as a filter inside each collection rather than as separate tabs.

A tab with no nested links stays a plain link. Menus with fewer than four columns keep the same column widths, so every dropdown lines up.

### Display font for the hero words

**Theme settings → Typography → Display font** sets the font for the big hero words. It's a standard font picker over Shopify's font library (the Theme Store doesn't accept bundled or third-party fonts), with **Display weight** and **Display size** to tune it. Bold, rounded or retro fonts suit the editorial hero best.

Optional product metafields: `custom.subtitle` (single-line text) and `custom.release_date` (date).

## Development

```sh
npm run check      # theme linter + unit tests + Theme Store readiness check
npm run preview    # build docs/preview and serve it on :8080
```

| Path | Purpose |
| --- | --- |
| `assets/turntable.js` | `<ovra-turntable>` (3D, frames and sway modes) and `<ovra-hero>` (slides, rail, swipe, auto-advance) |
| `assets/theme.js` | Variant logic, AJAX cart, header drawer, filters, recommendations, topo canvas |
| `assets/ovra-utils.js` | Pure helpers (frame maths, variant matching, money formatting), unit-tested |
| `assets/topo.js` | Seeded noise + marching squares → topographic SVG background |
| `snippets/product-showcase.liquid` | The XD layout as one reusable unit (hero + product page) |
| `snippets/turntable.liquid` | Media detection and stage markup |
| `tools/lint-theme.mjs` | Structural linter: tag balance, schemas, template references, translations, assets |
| `tools/build_preview.py` | Static preview built from the real assets |
| `tools/photo-to-360/` | One photo → cutout, colorways, 36-frame spin and `.glb` (OpenCV, numpy) |
| `tools/make_sample_shoe.py` | Fully procedural placeholder sneaker (`.glb` + frames) for empty demo stores |

CI (`.github/workflows/ci.yml`) runs the linter, the unit tests and Shopify's `theme check`, then attaches the theme zip as a build artifact. `pages.yml` deploys the preview to GitHub Pages.

## Theme Store readiness

`npm run store-check` runs 63 automated checks against Shopify's Theme Store requirements on every build and in CI. What still needs a real store (Lighthouse, browser testing, demo stores, docs and support form) is listed in [docs/theme-store-checklist.md](docs/theme-store-checklist.md).

Merchant documentation, with FAQ and support policy: [docs/merchant-guide.md](docs/merchant-guide.md). Release notes: [docs/release-notes.md](docs/release-notes.md).

## License

© 2026 Cordell Phillip. All rights reserved. The source is shown for portfolio review. Using, copying or redistributing it needs written permission. See [LICENSE](LICENSE).
