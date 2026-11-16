# Shipping OVRA: two copies

`npm run package` builds everything:

| File | What it is | Who gets it |
| --- | --- | --- |
| `dist/ovra-theme-1.0.0.zip` | The **sellable theme**: code only, no photos | Buyers (via the Theme Store) and your demo store |
| `dist/ovra-theme-store-1.0.0.zip` | Same theme plus `listings/` presets | The Theme Store submission |
| `dist/ovra-demo-content-1.0.0.zip` | The **demo kit**: your licensed photos, spins, polaroids, and `DEMO-SETUP.md` | **Only you.** Never upload it to the Theme Store or send it to buyers. |

## Why the sellable theme is safe

- It contains no image, video or 3D files. Every product image, hero, polaroid and spin is a merchant setting that starts empty.
- Empty settings show Shopify's built-in placeholder drawings, so a fresh install looks finished, not broken.
- `npm run check` fails if any image, video or 3D file, or a link to demo media, gets into the theme folders. The package script runs the same check before zipping, so a bad zip can't be built.

## Checklist before every release

1. `npm run check`, then confirm 65/65 checks pass.
2. `npm run package`, then confirm the three zips above.
3. Install `ovra-theme-1.0.0.zip` on a **fresh** dev store and check that every page shows placeholders, with no broken images.
4. Update the demo store with the same zip and set it up from `DEMO-SETUP.md`.
5. Keep the CC BY hoodie credit on the demo store.
6. Submit `ovra-theme-store-1.0.0.zip` with the demo store URL.

## Never

- Commit licensed photos into `assets/`, `sections/`, `templates/`, `config/` or `listings/`.
- Send `ovra-demo-content-*.zip` to buyers, or link to it from documentation.
- Use the client's Shopify account for the demo store.
