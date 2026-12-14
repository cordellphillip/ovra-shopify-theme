# Ovra Studio — Shopify theme

A streetwear theme for clothing and sneaker brands, built on Shopify Online Store 2.0. The home page **spins the product 360° on its own**, clothing hangs on a rail customers browse like a real store, and product pages are built for drops.

![OVRA home page: a black hoodie spinning between the words OVRA and SHOP](docs/screenshots/home-desktop.jpg)

**[Demo store](https://ovra-demo-stwhu0vu.myshopify.com)** · **[Video tour](https://www.youtube.com/watch?v=UGiXnv5FWM0)** · **[Theme guide](https://docs.google.com/document/d/1YMesT5TczbDc8ZB-E1cm3wOqjtTL6SGQ8F5Dfxc0New/edit?usp=sharing)** · **[Release notes](https://docs.google.com/document/d/1pM6feXueZg-ojLvwJxyWXzVgTPSnR5wwH8HnsrOcJFQ/edit?usp=sharing)** · Designed and built by Cordell Phillip

> The demo store is password-protected while the theme is in review. Email [ovra.support@gmail.com](mailto:ovra.support@gmail.com) for the password, or watch the video tour.
>
> **Lighthouse (demo store home page):** 94 performance · 94 accessibility · 96 best practices · 92 SEO

| Clothing rail | Photo home page | Catalogue | Phone |
| --- | --- | --- | --- |
| ![Clothing page with hoodies hanging on a rail](docs/screenshots/clothing-rail.jpg) | ![Home page with a full-screen photo of the Flame Hoodie](docs/screenshots/home-image-hero.jpg) | ![Catalogue page with a product browser and the clothing rail](docs/screenshots/catalogue.jpg) | ![OVRA home page on a phone](docs/screenshots/home-mobile.jpg) |

---

## Highlights

- **360° product turntable.** The stage uses the best media a product has: a 3D model spins in real 3D, 6 or more photos tagged `#spin` play as a draggable 360° spin (with a set per color), and a single photo gets a gentle sway or float. It never looks broken.
- **Two home pages.** An editorial hero with oversized words around the spinning product, or a full-screen photo hero with the same product details. On phones the editorial hero becomes a product line and a see-through Shop now button.
- **Clothing rail.** Customers run along a rack of hangers, pick a piece, and it flips to show the back. Each product can be sized to hang level with the rest.
- **Drop-ready product pages.** Details, the turntable and a vertical photo rail side by side, with style number, release date, a compact size picker, Shop more and Complete the look.
- **Lookbook and photo tiles.** A scrolling row of on-model photos, and photo tiles inside the product grid that show only on the collections you choose.
- **Motion you can stop.** A pause button on every turntable, `prefers-reduced-motion` support and a store-wide motion setting.
- **Editor-first.** Every word, color, font, block and photo is a theme setting, with plain help text. No code needed.
- **No framework.** Vanilla web components and CSS custom properties. The theme zip is about 135 KB.

## What's included

| Area | Details |
| --- | --- |
| Home | Editorial hero, image hero, turntable hero, collection browser with a 01/12 counter, rich text with linkable polaroids, model cards, image cards, featured product and collection, drop list pop-up |
| Collections | Clothing rail, category chips from the menu, slide-out filters, product count, banners with overlay text, photo tiles, shoe turntable hero |
| Product | 12 reorderable blocks, photo rail, specs from metafields, compact variant picker, AJAX add to cart, accelerated checkout, Shop Pay Installments, selling plans, gift card recipient form, pickup availability, complementary products, structured data |
| Pages | Catalogue, About, Contact, a second home page, search with predictive results, cart, blog, accounts, gift card, 404, password |
| Quality | Translatable strings, focal-point-aware images, skip link, visible focus, 44px touch targets, keyboard-friendly menus |

## Templates

| Template | Use it for |
| --- | --- |
| `collection.clothing` | Clothing sub-collections: the rail, then the grid |
| `collection.clothing-main` | The main clothing collection: rail, lookbook, grid |
| `collection.shoes` | Shoe collections: a turntable hero, then the grid |
| `page.catalogue` | Clothing and shoes on one page |
| `page.home-image` | The photo version of the home page |
| `page.about`, `page.contact` | About and contact pages |

## Making a product spin

| You have | Do this |
| --- | --- |
| A 3D model | Add the `.glb` to the product's media. |
| A 360° photo set | Upload the frames in order (24–36 works well) and put `#spin` in each image's alt text. |
| A 360° set per color | End each frame's alt text with `#spin:<color>`, for example `#spin:Red`. Picking that swatch swaps the set. |
| An on-model photo | Put `#photo` in its alt text. Picked in the photo rail, it fills the stage. |
| One photo | Nothing to do. |

Optional product metafields: `custom.subtitle` (single-line text), `custom.release_date` (date) and `custom.rail_fit` (a CSS transform that sizes the piece on the clothing rail).

## Install on a store

```sh
npm run package      # writes dist/ovra-theme-<version>.zip
```

In Shopify admin: **Online Store → Themes → Add theme → Upload zip file**. Or with Shopify CLI:

```sh
shopify theme dev --store your-store.myshopify.com
shopify theme push --unpublished
```

`.shopifyignore` keeps `docs/`, `tools/` and `tests/` out of the store.

## Development

```sh
npm run check      # theme linter, Liquid check, unit tests and 65 Theme Store checks
```

| Path | Purpose |
| --- | --- |
| `assets/turntable.js` | `<ovra-turntable>` (3D, frames, sway) and `<ovra-hero>` (slides, rail, swipe) |
| `assets/theme.js` | Variant logic, cart, header drawer, filters, photo rails, card scrollers |
| `assets/clothing-rail.js` | The clothing rail: hover, pick and flip |
| `assets/ovra-utils.js` | Pure helpers (frame maths, variant matching, money), unit-tested |
| `assets/topo.js` | Seeded noise and marching squares for the topographic background |
| `snippets/turntable.liquid` | Media detection and stage markup |
| `tools/theme-store-check.mjs` | Automated Theme Store readiness checks |
| `tools/lint-theme.mjs` | Structural linter: tags, schemas, template references, translations |
| `tools/photo-to-360/`, `tools/video-to-360/`, `tools/model-to-360/` | Turn a photo, a video or a 3D model into spin frames |

CI (`.github/workflows/ci.yml`) runs the linter, unit tests and Theme Store checks on every push. Early prototype material is in [`docs/archive`](docs/archive).

## Docs

- [Theme guide](https://docs.google.com/document/d/1YMesT5TczbDc8ZB-E1cm3wOqjtTL6SGQ8F5Dfxc0New/edit?usp=sharing) (also in [`docs/merchant-guide.md`](docs/merchant-guide.md))
- [Release notes](docs/release-notes.md)
- [Shooting a 360° spin with a phone](docs/shooting-360-spin.md)
- [Theme Store checklist](docs/theme-store-checklist.md)
- Support: ovra.support@gmail.com

## License

© 2026 Cordell Phillip. All rights reserved. Using, copying or redistributing this code needs written permission. See [LICENSE](LICENSE).
