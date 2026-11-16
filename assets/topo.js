/**
 * Generative topographic background.
 *
 * The XD concept had a static contour-line texture behind the card. Here the
 * contours are generated: seeded fractal noise sampled on a grid, then traced
 * with marching squares at evenly spaced heights. Same seed, same map, so the
 * output is deterministic and testable. No image file is shipped.
 */

/** Small, fast seeded PRNG (mulberry32). */
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function rand() {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const smooth = (t) => t * t * (3 - 2 * t);
const lerp = (a, b, t) => a + (b - a) * t;

/** 2D value noise on a lattice of random values, smoothly interpolated. */
export function valueNoise(seed, size = 64) {
  const rand = mulberry32(seed);
  const lattice = Float32Array.from({ length: size * size }, rand);
  const at = (x, y) => lattice[((y % size + size) % size) * size + ((x % size + size) % size)];
  return (x, y) => {
    const xi = Math.floor(x), yi = Math.floor(y);
    const tx = smooth(x - xi), ty = smooth(y - yi);
    return lerp(lerp(at(xi, yi), at(xi + 1, yi), tx), lerp(at(xi, yi + 1), at(xi + 1, yi + 1), tx), ty);
  };
}

/** Fractal (fBm) noise in [0, 1]. */
export function fbm(noise, x, y, octaves = 4) {
  let sum = 0, amp = 0.5, freq = 1, norm = 0;
  for (let i = 0; i < octaves; i++) {
    sum += amp * noise(x * freq, y * freq);
    norm += amp;
    amp *= 0.5;
    freq *= 2;
  }
  return sum / norm;
}

/**
 * Marching squares for one threshold over a sampled height field.
 * Returns an SVG path "d" string of line segments.
 * @param {Float32Array} field  (cols+1) * (rows+1) samples, row-major
 */
export function contour(field, cols, rows, cell, level) {
  const v = (x, y) => field[y * (cols + 1) + x];
  const t = (a, b) => (level - a) / (b - a || 1e-9);
  let d = '';
  const seg = (x1, y1, x2, y2) => {
    d += `M${x1.toFixed(1)} ${y1.toFixed(1)}L${x2.toFixed(1)} ${y2.toFixed(1)}`;
  };

  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      const a = v(x, y), b = v(x + 1, y), c = v(x + 1, y + 1), e = v(x, y + 1);
      const idx = (a > level ? 8 : 0) | (b > level ? 4 : 0) | (c > level ? 2 : 0) | (e > level ? 1 : 0);
      if (idx === 0 || idx === 15) continue;

      const px = x * cell, py = y * cell;
      const top = [px + cell * t(a, b), py];
      const right = [px + cell, py + cell * t(b, c)];
      const bottom = [px + cell * t(e, c), py + cell];
      const left = [px, py + cell * t(a, e)];

      switch (idx) {
        case 1: case 14: seg(...left, ...bottom); break;
        case 2: case 13: seg(...bottom, ...right); break;
        case 3: case 12: seg(...left, ...right); break;
        case 4: case 11: seg(...top, ...right); break;
        case 6: case 9: seg(...top, ...bottom); break;
        case 7: case 8: seg(...left, ...top); break;
        case 5: seg(...left, ...top); seg(...bottom, ...right); break;
        case 10: seg(...left, ...bottom); seg(...top, ...right); break;
      }
    }
  }
  return d;
}

/**
 * Build the full topographic SVG markup.
 * @param {{ width?:number, height?:number, cell?:number, levels?:number, seed?:number, scale?:number }} [opts]
 */
export function topoSvg({ width = 1440, height = 900, cell = 14, levels = 14, seed = 7, scale = 0.0035 } = {}) {
  const cols = Math.ceil(width / cell), rows = Math.ceil(height / cell);
  const noise = valueNoise(seed);
  const field = new Float32Array((cols + 1) * (rows + 1));
  for (let y = 0; y <= rows; y++) {
    for (let x = 0; x <= cols; x++) {
      field[y * (cols + 1) + x] = fbm(noise, x * cell * scale, y * cell * scale);
    }
  }

  let paths = '';
  for (let i = 1; i <= levels; i++) {
    const level = 0.2 + (0.6 * i) / (levels + 1);
    const d = contour(field, cols, rows, cell, level);
    if (d) paths += `<path d="${d}"/>`;
  }

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false"><g fill="none" stroke="currentColor" stroke-width="1.1" stroke-linecap="round">${paths}</g></svg>`;
}
