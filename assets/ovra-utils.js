/**
 * Pure helpers shared by theme.js and turntable.js.
 * No DOM access here, so everything is unit-tested in Node (see /tests).
 */

/** Wrap any integer into [0, length). Handles negatives. */
export function wrap(n, length) {
  if (!length) return 0;
  return ((n % length) + length) % length;
}

/**
 * Which photo to show for a given rotation angle in a 360° image sequence.
 * Frame 0 is 0°, frames are evenly spaced around the circle.
 */
export function frameAt(angleDeg, frames) {
  if (frames <= 0) return 0;
  const step = 360 / frames;
  return wrap(Math.round(angleDeg / step), frames);
}

/** Degrees to rotate for a horizontal drag of `dx` pixels across a stage `width` wide. One full stage width is one full turn. */
/**
 * Two neighbouring frames and how far to blend between them, for a smooth
 * crossfade at any angle. Returns { a, b, t } with t in [0, 1).
 */
export function blendAt(angleDeg, frames) {
  if (!frames) return { a: 0, b: 0, t: 0 };
  const pos = (wrap(angleDeg, 360) / 360) * frames;
  const a = Math.floor(pos) % frames;
  return { a, b: (a + 1) % frames, t: pos - Math.floor(pos) };
}

export function dragToDegrees(dx, width) {
  if (!width) return 0;
  return (dx / width) * 360;
}

/**
 * Find the variant that matches the selected option values.
 * @param {Array<{options:string[]}>} variants
 * @param {string[]} selected  values in option order (option1, option2, ...)
 */
export function findVariant(variants, selected) {
  return variants.find((v) => v.options.every((value, i) => selected[i] === undefined || value === selected[i])) ?? null;
}

/**
 * Format cents with the shop's money format, e.g. "${{amount}}".
 * Supports the common Shopify placeholders.
 */
export function formatMoney(cents, format = '${{amount}}') {
  const value = Number(cents) / 100;
  const fixed = (decimals, thousands, decimal) => {
    const [int, frac] = value.toFixed(decimals).split('.');
    const grouped = int.replace(/\B(?=(\d{3})+(?!\d))/g, thousands);
    return frac ? `${grouped}${decimal}${frac}` : grouped;
  };
  return format.replace(/\{\{\s*(\w+)\s*\}\}/, (_, key) => {
    switch (key) {
      case 'amount_no_decimals': return fixed(0, ',', '.');
      case 'amount_with_comma_separator': return fixed(2, '.', ',');
      case 'amount_no_decimals_with_comma_separator': return fixed(0, '.', ',');
      case 'amount_with_apostrophe_separator': return fixed(2, "'", '.');
      default: return fixed(2, ',', '.');
    }
  });
}

/** Add a width parameter to a Shopify CDN image URL. */
export function sizedImageUrl(src, width) {
  if (!src) return src;
  const url = new URL(src, 'https://cdn.shopify.com');
  url.searchParams.set('width', String(width));
  return src.startsWith('//') ? url.href.replace(/^https:/, '') : url.href;
}
