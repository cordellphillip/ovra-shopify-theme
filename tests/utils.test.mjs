import { test } from 'node:test';
import assert from 'node:assert/strict';
import { wrap, frameAt, blendAt, dragToDegrees, findVariant, formatMoney, sizedImageUrl } from '../assets/ovra-utils.js';

test('wrap handles negatives and overflow', () => {
  assert.equal(wrap(-1, 3), 2);
  assert.equal(wrap(3, 3), 0);
  assert.equal(wrap(7, 3), 1);
  assert.equal(wrap(5, 0), 0);
});

test('frameAt maps angles onto evenly spaced frames', () => {
  assert.equal(frameAt(0, 36), 0);
  assert.equal(frameAt(10, 36), 1);
  assert.equal(frameAt(14, 36), 1);
  assert.equal(frameAt(359, 36), 0, 'wraps back to the first frame');
  assert.equal(frameAt(-10, 36), 35, 'negative angles spin the other way');
  assert.equal(frameAt(720 + 90, 36), 9);
  assert.equal(frameAt(45, 0), 0);
});

test('dragToDegrees: one stage width is one full turn', () => {
  assert.equal(dragToDegrees(500, 500), 360);
  assert.equal(dragToDegrees(-250, 500), -180);
  assert.equal(dragToDegrees(10, 0), 0);
});

test('findVariant matches by option values', () => {
  const variants = [
    { id: 1, options: ['Red', '9'] },
    { id: 2, options: ['Red', '10'] },
    { id: 3, options: ['Lime', '9'] },
  ];
  assert.equal(findVariant(variants, ['Red', '10']).id, 2);
  assert.equal(findVariant(variants, ['Lime', '9']).id, 3);
  assert.equal(findVariant(variants, ['Lime', '10']), null);
  assert.equal(findVariant(variants, ['Lime']).id, 3, 'unselected options match anything');
});

test('formatMoney supports common Shopify money formats', () => {
  assert.equal(formatMoney(19000), '$190.00');
  assert.equal(formatMoney(123456789, '${{amount}}'), '$1,234,567.89');
  assert.equal(formatMoney(19000, '{{amount_no_decimals}} kr'), '190 kr');
  assert.equal(formatMoney(1234550, '€{{amount_with_comma_separator}}'), '€12.345,50');
  assert.equal(formatMoney(1234550, "{{amount_with_apostrophe_separator}} CHF"), "12'345.50 CHF");
});

test('sizedImageUrl adds a width and keeps protocol-relative URLs', () => {
  assert.equal(sizedImageUrl('//cdn.shopify.com/s/files/shoe.png?v=1', 600), '//cdn.shopify.com/s/files/shoe.png?v=1&width=600');
  assert.equal(sizedImageUrl('https://cdn.shopify.com/a.png', 300), 'https://cdn.shopify.com/a.png?width=300');
  assert.equal(sizedImageUrl('', 300), '');
});

test('blendAt returns neighbouring frames and the blend amount', () => {
  assert.deepEqual(blendAt(0, 72), { a: 0, b: 1, t: 0 });
  const mid = blendAt(7.5, 72);
  assert.equal(mid.a, 1); assert.equal(mid.b, 2); assert.ok(Math.abs(mid.t - 0.5) < 1e-9);
  assert.equal(blendAt(359, 72).b, 0, 'last frame blends back into the first');
  assert.equal(blendAt(-2.5, 72).a, 71, 'negative angles wrap');
  assert.deepEqual(blendAt(10, 0), { a: 0, b: 0, t: 0 });
});
