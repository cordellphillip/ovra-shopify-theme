# OVRA theme guide

Everything in OVRA is set up from the **theme editor**: in your Shopify admin go to **Online Store > Themes > Customize**. You never need to edit code. This guide walks through each part of the theme in the order most stores set it up.

- [Before you start](#before-you-start)
- [Theme settings](#theme-settings)
- [Header and menus](#header-and-menus)
- [The 360° turntable](#the-360-turntable)
- [Home page sections](#home-page-sections)
- [Product pages](#product-pages)
- [Collections, search and filters](#collections-search-and-filters)
- [Cart and checkout](#cart-and-checkout)
- [Footer](#footer)
- [Presets](#presets)
- [FAQ](#faq)
- [Support policy](#support-policy)

## Before you start

1. **Duplicate your theme** before big changes: **Online Store > Themes > ⋯ > Duplicate**. Your copy is a free undo button.
2. Add a few products with photos, and create your main menu in **Content > Menus**.
3. Open the theme editor. The left sidebar lists the sections on the page you're viewing; the gear icon opens **Theme settings**.

## Theme settings

Open the gear icon in the theme editor sidebar.

| Group | What it controls |
| --- | --- |
| Theme guide | Links to this guide and to support. |
| Colors | Page background and text, button colors, highlight colors and the canvas behind the framed layout. Every background has a matching text color so text stays readable. |
| Typography | Heading, body and display fonts from Shopify's font library. The display font is used for the oversized hero words; bold, rounded or retro fonts suit it best. Use **Display size** if a font looks too big or small. |
| Layout | Page width, corner roundness, the framed layout (your store sits in a rounded card on a colored canvas) and the topographic canvas pattern. |
| Product cards | Second image on hover, vendor name and color swatches on product cards. |
| Motion | Turns animations on or off. Visitors who ask their device for reduced motion never see auto-rotation, whatever this setting says. |
| Cart | Add to cart without leaving the page, and the order note. |
| Social media | Paste the full link to each profile. An icon appears in the footer for each link. |
| Favicon | The small icon in browser tabs. Upload a square image, 32 x 32px or larger. |

## Header and menus

Select **Header** in the sidebar.

- **Logo image**: upload a logo and set its width. Landscape and portrait logos both work. Without a logo, your store name shows.
- **Main menu**: dropdowns are built from your menu's nesting in **Content > Menus**:
  - Top level: the tabs in the header, for example *Shoes*.
  - Second level: dropdown columns, for example *Running*.
  - Third level: links under each column, for example *Trail*.
- **Highlighted dropdown link**: type the exact name of one dropdown link, such as a new launch, to show it in your button color.
- **Search suggestions**: as customers type, products, collections and pages appear instantly. Turn it off to send customers straight to the search page instead.
- **Customer account menu**: the links shown when customers open their account from the header. Shopify's default *Customer account main menu* includes Orders and Profile.

Add an **Announcement bar** above the header with **Add section** in the header area. It holds up to 3 short messages with optional links.

## The 360° turntable

The turntable is what makes OVRA different: your product slowly rotates on the home page and product page, and customers can drag to spin it. It picks the best media each product has, automatically.

| What you add to the product | What customers see |
| --- | --- |
| A 3D model (.glb) | A real 3D spin. Customers drag to turn it any direction. |
| 6 or more photos with `#spin` in their alt text | A 360° photo spin. Customers drag to scrub through it. |
| One photo | A gentle 3D sway. |

### Option A: 360° photo spin (recommended)

1. Photograph the product on a plain, light background, turning it the same amount between each shot. 24 to 36 photos make a smooth spin. A phone on a stack of books and a lazy Susan is enough. For a full walkthrough, see [Shooting a 360° spin with your phone](shooting-360-spin.md).
2. Upload the photos to the product **in order**.
3. Set each photo's alt text to `#spin` (click a photo in the product's media, then **Add alt text**).
4. **Multiple colors**: end the alt text with the color's exact option name, for example `#spin:Red` and `#spin:Green`. When a customer picks a color swatch, the spin swaps to that color's photos.

### Option B: 3D model

1. Create a .glb file, for example by scanning the product with a free phone app such as KIRI Engine or RealityScan.
2. Upload it to the product's media like a photo. Shopify supports .glb and .usdz.

### Turntable settings

In the **Editorial hero**, **Featured product** and **Product information** sections you can change the rotation speed and show or hide the orbit ring, background circle and wordmark.

## Home page sections

Use **Add section** to build your home page. All sections can be reordered by dragging and hidden with the eye icon.

| Section | Use it for |
| --- | --- |
| Editorial hero | One product spinning in a circle, framed by two oversized words. Leave **Top word** blank to use your store name. Keep both words short. |
| Image hero | A full-screen photo with the same side text, specs, intro and a see-through button. Can show the header on top of the photo. Set a focal point so the subject stays in frame. |
| Turntable hero | A slideshow of up to 5 products, each with its own turntable. |
| Featured product | One product with its turntable and buy button, anywhere on a page. |
| Featured collection | A grid of products from one collection. |
| Rich text | A subheading, heading, text and buttons. Italic words in the heading get a highlight. |
| Collapsible content | Questions and answers, care instructions or sizing notes. |
| Custom Liquid | App snippets or code from an app developer. |

### No 360° photos? Use the Image hero

Your home page ships with two heroes: **Editorial hero** (the 360° spin, shown) and **Image hero** (a full-screen photo, hidden). To switch:

1. Go to **Online Store > Themes > Customize**. The home page opens.
2. In the sidebar, click the eye icon next to **Image hero** to show it, then pick your photo and product.
3. Click the eye icon next to **Editorial hero** to hide it. Save.

Switch back any time the same way. For a photo-led landing page elsewhere, create a page with the **page.home-image** template.

## Product pages

Select a product in the theme editor's top page picker, then **Product information**. Each part of the product details is a block you can drag, hide or remove:

Title, Vendor, Price, Product specs, Variant picker, Buy buttons, Pickup availability, Description, Collapsible tab, Text, Complementary products, Custom Liquid, plus app blocks.

- **Product specs** shows the SKU as the style number, the selected color and the release date. Add a release date with the `custom.release_date` product metafield and a subtitle with `custom.subtitle`.
- **Variant picker**: colors show as swatches. Set swatch colors or images in **Settings > Custom data > Metaobjects**, or choose **Dropdown**.
- **Complementary products**: choose them per product in the free **Search and Discovery** app.
- **Gift cards** show a recipient form so customers can send the card to someone on a chosen date.
- **Media gallery** below the turntable shows the product's other photos, videos and 3D models. When a customer picks a variant, its photo moves to the front.

## Collections, search and filters

- **Filters** (availability, price, product type, vendor, color, size) come from the **Search and Discovery** app. Turn on the filters you want there; they appear automatically.
- **Collection grid** settings: products per page, columns, collection image and description.
- **Search** shows products, pages and articles, with the same filters.

## Cart and checkout

The cart page shows each item's options, discounts and unit prices, an order note (turn it off in Theme settings > Cart) and accelerated checkout buttons such as Shop Pay. Discounts, taxes and shipping are finalized at checkout, which Shopify hosts.

## Footer

Select **Footer** to edit the newsletter signup, up to 3 menus, payment icons, Follow on Shop, and the country and language selectors. Country and language selectors appear only when you sell in more than one country or language (**Settings > Markets** and **Settings > Languages**).

## Presets

OVRA ships with one preset, **OVRA**: a white page on a red topographic canvas with lime highlights. For a black-and-white look, turn off the framed layout in **Theme settings > Layout** and set the highlight colors to black in **Theme settings > Colors**.

## FAQ

**My product doesn't spin.**
Check that the product has a 3D model, or at least 6 photos with `#spin` in their alt text. Spins also pause for visitors who've asked their device for reduced motion, and when **Theme settings > Motion** is off.

**The spin jumps or wobbles.**
The photos aren't evenly spaced or the camera moved between shots. Reshoot with the camera fixed in place, turning the product the same amount each time.

**The color swatch doesn't change the spin.**
The alt text must end with the exact option value, including capital letters: `#spin:Red`, not `#spin:red` if the option is "Red".

**My menu has no dropdowns.**
Dropdowns come from nested links. In **Content > Menus**, drag links under another link to nest them.

**The hero words are cut off.**
That's the design: the oversized words bleed off the edges. Shorter words, 4 to 6 letters, look best. Lower **Theme settings > Typography > Display size** to shrink them.

**Where do filters come from?**
The free Search and Discovery app. Install it, then choose filters under **Filters**.

**How do I add a size chart?**
Add a **Collapsible tab** block to the product information section and pick a page that holds your size chart.

**Can I use my own font?**
Fonts come from Shopify's font library, which keeps your store fast and fully licensed. Pick any font in **Theme settings > Typography**.

**Will I lose my changes when I update the theme?**
Updates are installed as a new copy of the theme. Your settings carry over; custom code edits don't, so keep a list of any code changes.

## Support policy

- **What's included**: help with theme settings, setup questions and bugs in the theme's own code, for as long as you use OVRA.
- **Response time**: within 2 business days, Monday to Friday.
- **How to contact us**: email [ovra.support@gmail.com](mailto:ovra.support@gmail.com). Include your store URL, what you expected, what happened and a screenshot.
- **Not included**: custom code changes, third-party app issues and design work beyond the theme's settings. For custom work, we recommend hiring a [Shopify Partner](https://www.shopify.com/partners/directory). Always duplicate your theme before editing code; code changes are not supported.
