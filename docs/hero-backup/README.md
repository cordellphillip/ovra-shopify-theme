# Backup hero: photo instead of the 3D spin (Option B)

Saved 2026-11-11 when the 3D Flame Hoodie spin was chosen for the homepage hero.

- **Live backup page:** `docs/preview/hero-photo.html` (built by `tools/build_preview.py`, `home_main(photo=PHOTO)`).
- **Look:** the olive Down Jacket rooftop photo fills the hero card with rounded corners, a soft shadow and a slow 18s zoom (off for reduced motion). The red OVRA ring orbits the jacket hem; the OVRA / SHOP type and the spec list stay as they are.
- **Styles:** `photo-hero.css` (preview-only CSS; scoped to `.editorial--photo`).
- **Screenshot:** `photo-hero.png`.

## To switch the homepage back to the photo hero

In `tools/build_preview.py`, change the default in `home_main()` from `HOODIE` to `PHOTO`
(`p = photo or p or HOODIE` → call `home_main(photo=PHOTO)` for `index.html`) and move the CSS
from `photo-hero.css` into `assets/base.css`. For the live theme this would become a
"Hero media: product spin / image" setting on the Editorial hero section.
