# Theme Store submission checklist

Source: [Shopify Theme Store requirements](https://shopify.dev/docs/storefronts/themes/store/requirements), checked November 2026. Shopify updates these often, so re-read them right before you submit.

## Automated (runs on every build)

`node tools/theme-store-check.mjs` verifies 63 source-level requirements and fails the build if one breaks. It runs in CI and in `tools/package.sh`. Covered:

- Required templates, section groups, Custom Liquid section and blocks, no `markets.json` or `robots.txt.liquid`, no Sass or minified files
- Product page: blocks for title/vendor/price/description, app blocks, quantity, dynamic checkout, Shop Pay Installments, pickup, complementary and related products, video/external video/3D media, swatches, tax-inclusive note, gift card recipient form, structured data
- Header `<shopify-account>`, predictive search, multi-level menus; footer newsletter, country and language selectors, Follow on Shop, payment icons
- Cart options, unit prices, line and order discounts, taxes, notes, selling plans, accelerated checkout, empty state
- Gift card QR code, Apple Wallet, code and shop name
- No third-party scripts or stylesheets, no custom fonts (font_picker only), no hard-coded `http://`
- `theme_info`, favicon, at least 4 colors with every background paired to a text color, empty social placeholders, every setting labeled, no ampersands, menu defaults `main-menu` / `footer`
- Preset named after the theme, 1–2 word names, `listings/<preset>/templates` folders, no designer credits or affiliate links

## Changed in this pass

| Requirement | Change |
| --- | --- |
| Custom fonts aren't accepted; host scripts on Shopify | Removed Shrikhand (Google Fonts) and the custom font URL. The display font is now a `font_picker` setting. Removed the third-party model-viewer fallback; 3D uses Shopify's hosted loader only. |
| `<shopify-account>` in the header on desktop and mobile | Added, with a **Customer account menu** setting. Account and search icons now show on mobile too. |
| Predictive search | New search modal with instant product, collection, page and query suggestions (`sections/predictive-search.liquid`). |
| Product section broken into blocks | Product information is now 12 reorderable blocks plus app blocks. Added quantity selector, tax note, collapsible tabs, complementary products and a full media gallery (photos, video, YouTube/Vimeo, 3D). |
| Featured product section with app blocks | New **Featured product** section. |
| Cart requirements | Options with values, unit prices, line-level discounts with original prices, tax-inclusive message, labeled order note. |
| Gift card page | QR code, Apple Wallet badge, expiry date, print button. |
| Collection image | Shown above the collection title (toggle in section settings). |
| Color pairs | Added button text, highlight text and canvas text colors. |
| Social media | 8 networks, empty placeholders. |
| RTE styles | h1–h6, lists, blockquotes and tables styled consistently. |
| Defaults with store content | Replaced demo copy (e.g. "free returns for 30 days") with instructive defaults; hero words fall back to the store name. |
| Presets | One preset, `Ovra Studio` (the theme name; `OVRA` was already taken on the Theme Store). `listings/ovra-studio` matches it. |

## Still to do before submitting (needs a real store or account)

1. **Run `shopify theme check`** with Shopify CLI (`npm i -g @shopify/cli`, then `shopify theme check` in the repo). CI already runs it; fix anything it reports.
2. **Lighthouse**: average ≥ 60 performance and ≥ 90 accessibility on desktop and mobile across home, product and collection pages, using real images. Run in Chrome DevTools > Lighthouse on the demo store.
3. **Browser testing**: latest Safari (Mac, iOS), Chrome, Firefox, Edge, Samsung Internet, and the Instagram, Facebook and Pinterest in-app browsers.
4. **Uniqueness and names**: done. OVRA checked by hand. Mono and Volt were taken; their replacements, Graphite and Acid, are held back for a later update.
5. **Display font default**: done. Defaults are Caprasimo (display, close to the old Shrikhand look), Bricolage Grotesque (headings) and DM Sans (body), all from Shopify's font library.
6. **Demo stores**: one per preset, created as client transfer stores in the Dev Dashboard, with Bogus Gateway or Shopify Payments test mode only, real product photos you have rights to, no Lorem Ipsum, a sale item, a sold-out variant, a multi-variant product and a gift card. Credit photo sources in product descriptions.
7. **Install-state parity**: after installing each preset on a fresh store, it should look like its demo store.
8. **Documentation and support**: publish `docs/merchant-guide.md` as a public page and set up a public support form (name, email, store URL, problem description, file upload, auto-responder). Then update `theme_documentation_url` and `theme_support_url` in `config/settings_schema.json` and the links in `locales/en.default.schema.json`.
9. **Exclusivity**: once listed, sell OVRA only through the Theme Store. Keep the GitHub repository private, and keep the portfolio preview as screenshots and video rather than the full theme code.
10. **Release notes and version**: see `docs/release-notes.md`; bump `theme_version` for each submission.
11. **Screenshots**: desktop 1000 x 1248px or 2000 x 2496px and mobile 750 x 1334px per preset.
