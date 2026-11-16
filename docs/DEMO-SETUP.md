# OVRA demo store setup (private, not for sale)

This kit is for **your own demo store only**. It is never sold or bundled with the theme.

- The product photos, model shots and polaroids come from your Magnific premium licence. You can use them in your own store. They must not go into the theme zip that buyers download.
- The hoodie spin frames are rendered from "Classic Black Flame Hoodie" by klir (Sketchfab), CC BY 4.0. Keep this credit visible on the demo store, for example in a footer text block: *"Classic Black Flame Hoodie" by klir (Sketchfab), CC BY 4.0, rendered and modified for OVRA.*
- The Court 1 Low and Court 1 High spin frames are original OVRA renders.

## 1. Install the theme

1. In your **personal** Shopify account (not the client account), create a development store for the demo.
2. **Online Store > Themes > Add theme > Upload zip file**, then choose `ovra-theme-1.0.0.zip`.
3. Publish it, or preview it while you set up.

## 2. Upload the media

**Content > Files > Upload files**: upload everything in `sample-media/` (you can drag whole folders).

| Folder | What it is | Where it goes |
| --- | --- | --- |
| `apparel/*-front.webp`, `*-back.webp` | Clothing on transparent backgrounds | Product media. The front image goes first, then the back image. |
| `apparel/rail/` | Top-aligned rail images | Not needed in Shopify. The rail uses each product's first image. These are for the static preview only. |
| `apparel/puffer-olive-model.webp` | Model shot | Second image on **Down Jacket - Olive** (the card shows it on hover) |
| `apparel/polaroid-new-drop.webp`, `polaroid-restock.webp` | Polaroids | Home page > **Made to be worn** (Rich text) > the two Polaroid blocks |
| `hoodie/spin/black-01…120.webp` | 120-frame hoodie spin | Product media on **Heavyweight Hoodie - Black**, every frame with the alt text `#spin` |
| `hoodie/full/` | Large stills | Optional extra hoodie photos |
| `court-1-low/spin`, `court-1-high/spin` | Sneaker spins | Product media with the alt text `#spin` (`#spin:Sage` etc. per colour) |
| `shoes/*-side/pair/top.webp` | Lifestyle and Running shoes | Products in Street, Casual, Comfort, Professional, Trail, Road and Racing |

## 3. Products and collections

Create these collections and add the products to them. Use the copy in `docs/preview/*.html` as product descriptions.

- **Clothing**: New Drops, Tops (Hoodies, T-Shirts, Shirts, Knitwear, Sports Bras), Bottoms, Outerwear, Accessories (Bags, Hats)
- **Shoes > Lifestyle**: Street (olive suede), Casual (black platform, brown leather), Comfort (navy leather), Professional (dark olive monk strap)
- **Shoes > Running**: Trail (Summit Trail Low, black), Road (sand runner), Racing (orange racer)
- **Shoes > Training**: Gym (Volt Trainer, neon lime), Court (Baseline Low, white)

Assign the clothing collections the **collection.clothing** template, so they open as the clothing-rail page.

## 4. Home page

In **Customize**, pick:

- Hero: **Editorial hero** (spinning Flame Hoodie), "SHOP" links to the Catalogue page and **Explore** to the Clothing collection
- **The Collection**: the collection with the Ribbed Beanie, Down Jacket - Olive, Heavyweight Hoodie - Charcoal, Cargo Pant - Olive, and Court 1 Low - Sage last
- **Made to be worn**: the two polaroid images
- Footer: add the CC BY credit for the hoodie spin
- **Drop list pop-up**: already on the home page; leave it on (it only shows to logged-out visitors, once)

## 4b. Pages, menus and accounts

- Create a page **About** with the template **page.about** and paste the story text into it. In the **Editorial split** section, set the large image to `about/model-hound-washed.webp` and the small image to the Hound Hoodie – Washed product photo. Add an Image banner above it with `about/model-flame-hoodie-2400.webp` if you want the wide model shot too.
- Main menu: Catalogue, Clothing, Shoes, Sale, **About** (in that order).
- Settings → Customer accounts: turn accounts on (the new customer accounts are Shopify's default). The header account icon then opens Shopify's own sign-in and sign-up.
- Settings → Policies: Shipping and Refund policies; create a **Size guide** page. Point the footer Help menu at them.
- Search, cart and checkout need no setup: the search icon opens predictive search, the cart icon opens the cart page and **Check out** goes to Shopify's checkout.

## 5. Clothing, shoes and photo cards

- Give the **Clothing** collection itself the template **collection.clothing-main** (its own copy of the clothing page with the **Model cards** lookbook between the rail and the grid). Every clothing sub-collection keeps **collection.clothing**, so the lookbook only shows on the main page.
- Lookbook cards, in order: Jackets (`model-work-jacket`), Hoodies (`model-flame-hoodie-2400`), Coats (`puffer-olive-model`), Shirts, Pants, New Drops (`model-hound-washed`), Shoes (`terrace-model`). Each links to its collection.
- Photo tiles in the clothing grid: "Flames, front and back" (Flame Hoodie) only on Tops and Hoodies at position 6; "Built for cold nights" (Down Jacket) only on Outerwear, Coats and Jackets at position 5. Use **Only on these collections** on each tile.
- Shoes collection: set its image to `terrace-model-wide`, then in **Collection grid** add the image heading, text and "Shop Lifestyle" button, image position 85% and **Wider than the page** on.
- Catalogue page: **Image cards** between the rail and the shoes intro, with the Work Jacket and Zip Hoodie model shots. Product browser badge: **Show badge on** = all products.

## 6. Showing both homepage options

The home page uses the **Editorial hero** (360° spin). The page **Home – Image hero** (template **page.home-image**) has the same sections with the **Image hero** on top (`model-flame-hoodie-2400`, product Flame Hoodie, button "Shop now", position 71%).

- Create a menu **Home styles** with "360° hero" (home page) and "Image hero" (the page), and add it as a third **Menu** block in the footer.
- In the Theme Store listing, add one screenshot of each home page.
- Home page polaroids: link "New Drop" to the Down Jacket and "Restock" to the Hound Hoodie.

## 7. Help pages

- **Shipping** and **Returns** link to the **Contact** page (template **page.contact**) rather than an email address, so no address needs to be published on the demo.
- Footer Help menu: Shipping, Returns, Size guide.

## 8. Before you link the demo in your Theme Store listing

- [ ] Every image in the demo is from your Magnific licence, an original OVRA render, or credited CC BY.
- [ ] No image shows a real brand's logo or a silhouette you're unsure about.
- [ ] Payments: **Settings > Payments** in test mode (Bogus Gateway or Shopify Payments test mode), then place one test order end to end.
- [ ] Store password removed, or reviewer access shared in the listing form.
- [ ] One preset, **OVRA**, for the first submission. Graphite (black and white) and Acid (lime) are saved for a later update; each will need its own demo store, screenshots and listing.

## 9. Fonts

The theme's defaults already match the demo: **Theme settings > Typography** should show Caprasimo (display words "OVRA" and "SHOP"), Bricolage Grotesque (headings) and DM Sans (body), all from Shopify's font library. Leave display letter spacing at 0%.
