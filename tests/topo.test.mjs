import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mulberry32, valueNoise, fbm, contour, topoSvg } from '../assets/topo.js';

test('mulberry32 is deterministic and in [0, 1)', () => {
  const a = mulberry32(42), b = mulberry32(42);
  for (let i = 0; i < 1000; i++) {
    const x = a();
    assert.equal(x, b());
    assert.ok(x >= 0 && x < 1);
  }
});

test('fbm noise stays in [0, 1]', () => {
  const n = valueNoise(7);
  for (let i = 0; i < 500; i++) {
    const v = fbm(n, i * 0.37, i * 0.11);
    assert.ok(v >= 0 && v <= 1, `out of range: ${v}`);
  }
});

test('contour traces a line through a simple ramp', () => {
  // 2x1 cells; values rise left to right, so level 0.5 crosses the middle column
  const field = Float32Array.from([0, 0.5, 1, 0, 0.5, 1].map((v, i) => (i % 3 === 1 ? 0.4 : v)));
  const d = contour(field, 2, 1, 10, 0.5);
  assert.match(d, /^M[\d.]+ [\d.]+L[\d.]+ [\d.]+$/);
});

test('topoSvg output is stable for a seed', () => {
  const a = topoSvg({ width: 200, height: 120, seed: 3 });
  assert.equal(a, topoSvg({ width: 200, height: 120, seed: 3 }));
  assert.notEqual(a, topoSvg({ width: 200, height: 120, seed: 4 }));
  assert.ok(a.startsWith('<svg') && a.includes('<path d="M'));
});
