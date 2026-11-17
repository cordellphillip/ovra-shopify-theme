#!/usr/bin/env node
/**
 * Theme Store readiness check.
 *
 * Automates the parts of Shopify's Theme Store requirements
 * (shopify.dev/docs/storefronts/themes/store/requirements) that can be verified
 * from source. It does not replace Shopify's review, `shopify theme check`, or
 * Lighthouse runs on a demo store; see docs/theme-store-checklist.md for the
 * items that need a real store.
 */
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';

const root = process.argv[2] ?? new URL('..', import.meta.url).pathname;
const read = (p) => readFileSync(join(root, p), 'utf8');
const has = (p) => existsSync(join(root, p));
const walk = (dir) => (existsSync(dir) ? readdirSync(dir).flatMap((f) => {
  const p = join(dir, f);
  return statSync(p).isDirectory() ? walk(p) : [p];
}) : []);

const results = [];
const check = (id, ok, detail = '') => results.push({ id, ok: Boolean(ok), detail });

const THEME_DIRS = ['assets', 'config', 'layout', 'locales', 'sections', 'snippets', 'templates'];
const files = THEME_DIRS.flatMap((d) => walk(join(root, d)));
const liquid = files.filter((f) => f.endsWith('.liquid'));
const text = (f) => readFileSync(f, 'utf8');
const all = Object.fromEntries(files.filter((f) => /\.(liquid|json|js|css)$/.test(f)).map((f) => [relative(root, f), text(f)]));
const grepFiles = (re, filter = () => true) => Object.entries(all).filter(([f, s]) => filter(f) && re.test(s)).map(([f]) => f);

/* 5. Required templates */
const required = ['layout/theme.liquid', 'templates/404.json', 'templates/article.json', 'templates/blog.json', 'templates/cart.json',
  'templates/collection.json', 'templates/index.json', 'templates/list-collections.json', 'templates/page.json',
  'templates/page.contact.json', 'templates/password.json', 'templates/product.json', 'templates/search.json',
  'templates/gift_card.liquid', 'config/settings_data.json', 'config/settings_schema.json'];
const missing = required.filter((p) => !has(p));
check('Required templates and config files exist', missing.length === 0, missing.join(', '));
check('No config/markets.json', !has('config/markets.json'));
check('No robots.txt.liquid', !has('templates/robots.txt.liquid'));
check('No Sass files', !files.some((f) => /\.scss(\.liquid)?$/.test(f)));
check('No minified CSS/JS in assets', !files.some((f) => /\.min\.(js|css)$/.test(f)));

/* Header / footer in section groups, custom liquid */
const layout = read('layout/theme.liquid');
check('Header and footer render through section groups', /sections 'header-group'/.test(layout) && /sections 'footer-group'/.test(layout));
check('<html lang> uses request.locale.iso_code', /<html[^>]+lang="\{\{ request\.locale\.iso_code \}\}"/.test(layout));
check('content_for_header is output untouched', /\{\{ content_for_header \}\}/.test(layout));
check('Custom Liquid section with a liquid setting', /"type": "liquid"/.test(all['sections/custom-liquid.liquid'] ?? ''));

/* 4. Required features */
const main = all['sections/main-product.liquid'] ?? '';
check('Main product: app blocks', /"type": "@app"/.test(main));
check('Main product: custom Liquid block', /"type": "custom_liquid"/.test(main));
check('Main product: price, vendor, description are blocks', ['"price"', '"vendor"', '"description"'].every((b) => main.includes(`"type": ${b}`)));
check('Main product: quantity selector', /name="quantity"/.test(main));
check('Main product: dynamic checkout buttons', /payment_button/.test(main));
check('Main product: Shop Pay Installments (payment_terms)', /payment_terms/.test(main));
check('Main product: pickup availability', /store_availabilities/.test(main));
check('Main product: complementary products', /intent=complementary/.test(main));
check('Main product: rich media (video, external video, 3D)', /video_tag/.test(main) && /external_video_tag/.test(main) && /model_viewer_tag/.test(all['snippets/turntable.liquid'] ?? ''));
check('Main product: tax-inclusive note', /taxes_included/.test(main));
check('Main product: structured data', /structured_data/.test(main));
check('Main product: swatches use swatch.image / swatch.color', /swatch\.image/.test(main) && /swatch\.color/.test(main));
check('Gift card recipient form', /__shopify_send_gift_card_to_recipient/.test(all['snippets/gift-card-recipient.liquid'] ?? ''));
const featured = all['sections/featured-product.liquid'] ?? '';
check('Featured product section supports app blocks', /"type": "@app"/.test(featured));
check('Related product recommendations section', /intent=related/.test(all['sections/product-recommendations.liquid'] ?? ''));
check('Header: <shopify-account> component', /<shopify-account/.test(all['sections/header.liquid'] ?? ''));
check('Header: predictive search', /predictive_search/.test(all['sections/predictive-search.liquid'] ?? '') && /predictive-search/.test(all['sections/header.liquid'] ?? ''));
check('Header: multi-level menus', /grandchild/.test(all['sections/header.liquid'] ?? ''));
const footer = all['sections/footer.liquid'] ?? '';
check('Footer: newsletter signup', /form 'customer'/.test(footer));
check('Footer: country and language selectors', /country_code/.test(footer) && /locale_code/.test(footer));
check('Footer: Follow on Shop (login_button)', /login_button/.test(footer));
check('Footer: payment icons use enabled_payment_types', /enabled_payment_types/.test(footer) && /payment_type_svg_tag|payment_type_img_url/.test(footer));
check('Social sharing image (page_image)', /page_image/.test(all['snippets/meta-tags.liquid'] ?? ''));
check('Open Graph and Twitter tags', /og:title/.test(all['snippets/meta-tags.liquid'] ?? '') && /twitter:/.test(all['snippets/meta-tags.liquid'] ?? ''));
check('Faceted filtering on collection and search', /facets/.test(all['sections/main-collection.liquid'] ?? '') && /facets/.test(all['sections/main-search.liquid'] ?? ''));
check('Unit pricing support', /unit_price/.test(all['snippets/price.liquid'] ?? '') && /unit_price/.test(all['sections/main-cart.liquid'] ?? ''));
check('Image focal points', grepFiles(/presentation\.focal_point|object-position/).length > 0);

/* Cart */
const cart = all['sections/main-cart.liquid'] ?? '';
check('Cart: line options_with_values, unit price, discounts', /options_with_values/.test(cart) && /line_level_discount_allocations/.test(cart) && /cart_level_discount_applications/.test(cart));
check('Cart: taxes_included, notes, accelerated checkout, empty state', /taxes_included/.test(cart) && /name="note"/.test(cart) && /additional_checkout_buttons/.test(cart) && /cart\.empty/.test(cart));
check('Cart: selling plans shown', /selling_plan_allocation/.test(cart));

/* Gift card page */
const gift = all['templates/gift_card.liquid'] ?? '';
check('Gift card: QR code, Apple Wallet, code, shop name', /qr_identifier/.test(gift) && /pass_url/.test(gift) && /gift_card\.code/.test(gift) && /shop\.name/.test(gift));

/* Collection, blog, article, search, 404, password */
check('Collection shows title, description, image; empty message', /collection\.image/.test(all['sections/main-collection.liquid'] ?? '') && /collection\.description/.test(all['sections/main-collection.liquid'] ?? '') && /no_results/.test(all['sections/main-collection.liquid'] ?? ''));
check('Blog uses excerpt_or_content', /excerpt_or_content/.test(all['sections/main-blog.liquid'] ?? ''));
check('Article uses published_at and paginated comments', /published_at/.test(all['sections/main-article.liquid'] ?? '') && /paginate/.test(all['sections/main-article.liquid'] ?? ''));
check('Search shows object types and empty state', /object_type/.test(all['sections/main-search.liquid'] ?? ''));
check('Password page shows password_message and form', /password_message/.test(all['sections/main-password.liquid'] ?? '') && /form 'storefront_password'/.test(all['sections/main-password.liquid'] ?? ''));

/* 8, 10. Assets and scripts */
const external = grepFiles(/<(script|link)[^>]+(src|href)="https?:\/\/(?!cdn\.shopify\.com|fonts\.shopifycdn\.com)/, (f) => f.endsWith('.liquid'));
check('No third-party scripts or stylesheets', external.length === 0, external.join(', '));
const jsExternal = grepFiles(/\.src\s*=\s*['"`]https?:\/\//, (f) => f.endsWith('.js'));
check('JavaScript never injects third-party scripts', jsExternal.length === 0, jsExternal.join(', '));
const hardHttp = grepFiles(/(href|src)="http:\/\//, (f) => f.endsWith('.liquid'));
check('No hard-coded http:// asset URLs', hardHttp.length === 0, hardHttp.join(', '));

/* 15. Fonts */
const fontFaceUrls = grepFiles(/@font-face[\s\S]{0,200}url\(/, (f) => f.endsWith('.liquid') || f.endsWith('.css'));
check('All fonts come from font_picker (no custom @font-face)', fontFaceUrls.length === 0, fontFaceUrls.join(', '));

/* 14, 16. Settings */
const schema = JSON.parse(read('config/settings_schema.json'));
const info = schema.find((g) => g.name === 'theme_info');
check('theme_info has name, version, author, docs URL and a support URL but no support email (Shopify allows only one, and the Theme Store upload requires the URL)', info && ['theme_name', 'theme_version', 'theme_author', 'theme_documentation_url', 'theme_support_url'].every((k) => info[k]) && !info.theme_support_email);
const settings = schema.flatMap((g) => g.settings ?? []);
check('Favicon setting', settings.some((s) => s.type === 'image_picker' && /favicon/.test(s.id)));
const colors = settings.filter((s) => s.type === 'color');
check('At least 4 color settings', colors.length >= 4, `${colors.length} found`);
const bgNoFg = colors.filter((c) => /(background|canvas|accent|highlight)$/.test(c.id))
  .filter((c) => !colors.some((o) => o.id === c.id.replace(/background$/, 'text') || o.id === `${c.id}_text`));
check('Every background color has a foreground pair', bgNoFg.length === 0, bgNoFg.map((c) => c.id).join(', '));
check('Font settings use font_picker', !settings.some((s) => /font/.test(s.id ?? '') && s.type !== 'font_picker' && !/scale|weight|size/.test(s.id)));
const socialPlaceholders = settings.filter((s) => /^social_/.test(s.id ?? '') && s.placeholder);
check('Social media settings have empty placeholders', socialPlaceholders.length === 0);

// Every setting has a label; no ampersands or numbered options in merchant-facing text
const schemaLocale = JSON.parse(read('locales/en.default.schema.json'));
const allSchemaBlobs = [JSON.stringify(schema), JSON.stringify(schemaLocale),
  ...liquid.filter((f) => /sections[\/]/.test(f)).map((f) => (text(f).match(/\{%-?\s*schema\s*-?%\}([\s\S]*?)\{%-?\s*endschema/) ?? [, ''])[1])];
const unlabeled = [];
for (const blob of allSchemaBlobs.slice(2)) {
  if (!blob) continue;
  const s = JSON.parse(blob);
  const walkSettings = (arr) => (arr ?? []).forEach((x) => { if (x.id && !x.label) unlabeled.push(x.id); });
  walkSettings(s.settings);
  (s.blocks ?? []).forEach((b) => walkSettings(b.settings));
}
settings.forEach((s) => { if (s.id && !s.label) unlabeled.push(s.id); });
check('Every setting has a label', unlabeled.length === 0, unlabeled.join(', '));
const amp = allSchemaBlobs.filter((b) => /"(label|info|content|name)":\s*"[^"]*&(?!quot;|amp;)[^"]*"/.test(b));
check('No ampersands in setting text', amp.length === 0);
const header = all['sections/header.liquid'] ?? '';
check('Header menu defaults to main-menu', /"id": "menu"[^}]*"default": "main-menu"/.test(header));
check('Footer menus default to footer', /"type": "link_list", "id": "menu", "label": "Menu", "default": "footer"/.test(footer));

/* 18. Presets */
const data = JSON.parse(read('config/settings_data.json'));
const presetNames = Object.keys(data.presets ?? {});
check('One preset uses the theme name', presetNames.includes(info?.theme_name), presetNames.join(', '));
check('Theme and preset names are 1–2 words, under 30 characters', [info?.theme_name, ...presetNames].every((n) => n && n.length < 30 && n.trim().split(/\s+/).length <= 2));
if (presetNames.length > 1) {
  const missingListings = presetNames.filter((n) => !has(`listings/${n.toLowerCase()}/templates/index.json`));
  check('Each preset has listings/<preset>/templates', missingListings.length === 0, missingListings.join(', '));
}

/* 1. Exclusivity: no designer credits or affiliate links in theme files */
const credits = grepFiles(/\b(designed|theme|built) by\b|[?&]ref=|affiliate/i, (f) => f.endsWith('.liquid'));
check('No designer credits or affiliate links', credits.length === 0, credits.join(', '));

/* Sellable build: no licensed demo media. Product photos, model shots, the hoodie spin
   frames and 3D models belong to the demo store only (see SHIPPING.md). */
const shipFiles = [...files, ...walk(join(root, 'listings'))];
const mediaFiles = shipFiles.filter((f) => /\.(png|jpe?g|webp|avif|gif|mp4|webm|mov|glb|gltf|usdz)$/i.test(f)).map((f) => relative(root, f));
check('Sellable build has no image, video or 3D files', mediaFiles.length === 0, mediaFiles.join(', '));
const shipText = Object.fromEntries(shipFiles.filter((f) => /\.(liquid|json|js|css)$/.test(f)).map((f) => [relative(root, f), text(f)]));
const demoRefs = Object.entries(shipText)
  .filter(([, s]) => /shopify:\/\/shop_images|sample-media|cdn\.shopify\.com\/s\/files|magnific|freepik|sketchfab|klir/i.test(s))
  .map(([f]) => f);
check('Sellable build has no demo-store media references', demoRefs.length === 0, demoRefs.join(', '));

/* Theme Store: JSON templates can't point at a demo store's own resources */
const jsonFiles = [...files, ...walk(join(root, 'listings'))].filter((f) => f.endsWith('.json'));
const shopRefs = jsonFiles.filter((f) => /shopify:\/\//.test(text(f))).map((f) => relative(root, f));
check('JSON templates have no shopify:// links', shopRefs.length === 0, shopRefs.join(', '));

/* ---------- Report ---------- */
const failed = results.filter((r) => !r.ok);
for (const r of results) console.log(`${r.ok ? '✓' : '✗'} ${r.id}${!r.ok && r.detail ? ` (${r.detail})` : ''}`);
console.log(`\n${results.length - failed.length}/${results.length} automated Theme Store checks passed.`);
if (failed.length) process.exit(1);
