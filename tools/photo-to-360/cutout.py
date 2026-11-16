#!/usr/bin/env python3
"""
Cut a shoe out of a product photo and make colorway variants.

  python3 tools/photo-to-360/cutout.py photo.jpg out/ --rect 455 715 1450 1340 --recolor Red=176

--rect   x0 y0 x1 y1 box around the shoe (GrabCut seed)
--recolor NAME=HUE  OpenCV hue (0-179) for each variant; only the shoe's
                    green parts are recoloured, everything else stays as shot.
Writes out/<stem>-original.png plus one transparent PNG per variant.
"""
import argparse, os, cv2, numpy as np
from scipy.ndimage import median_filter

ap = argparse.ArgumentParser()
ap.add_argument('photo'); ap.add_argument('out')
ap.add_argument('--rect', nargs=4, type=int, required=True)
ap.add_argument('--recolor', nargs='*', default=[])
ap.add_argument('--source-hue', type=float, default=47, help='hue of the panels to recolor (green ~ 47)')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
stem = os.path.splitext(os.path.basename(a.photo))[0]
img = cv2.imread(a.photo); H, W = img.shape[:2]
x0, y0, x1, y1 = a.rect

# 1. GrabCut, keep the biggest blob
mask = np.zeros((H, W), np.uint8); bg = np.zeros((1, 65)); fg = np.zeros((1, 65))
cv2.grabCut(img, mask, (x0, y0, x1 - x0, y1 - y0), bg, fg, 8, cv2.GC_INIT_WITH_RECT)
m = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
m = np.where(lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]), 255, 0).astype(np.uint8)
m0 = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

# 2. GrabCut drops a dark outsole sitting on a busy surface: add it back column by column
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(int)
rubber = (hsv[..., 2] < 120) & (hsv[..., 1] > 50)
xs = np.where(m0.max(0) > 0)[0]
depth, bottom = [], []
for x in xs:
    yb = np.where(m0[:, x] > 0)[0].max(); d = 0
    while d < 40 and yb + 1 + d < H and (rubber[yb + 1 + d, x] or d < 3): d += 1
    depth.append(d); bottom.append(yb)
dep = cv2.GaussianBlur(np.clip(median_filter(np.array(depth, float), 61, mode='nearest'), 10, 22).reshape(1, -1), (0, 0), 8).ravel()
m1 = m0.copy()
for x, yb, d in zip(xs, bottom, dep): m1[yb:yb + int(round(d)) + 1, x] = 255
band = (m1 > 0) & (m0 == 0)
stray = band & ((hsv[..., 2] > 95) | (hsv[..., 0] < 30))
img = cv2.inpaint(img, cv2.dilate(stray.astype(np.uint8) * 255, np.ones((3, 3), np.uint8)), 4, cv2.INPAINT_TELEA)

# 3. Solid, feathered alpha
ff = m1.copy(); fm = np.zeros((H + 2, W + 2), np.uint8); cv2.floodFill(ff, fm, (0, 0), 255)
m1 = cv2.erode(cv2.morphologyEx(m1 | cv2.bitwise_not(ff), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), np.ones((3, 3), np.uint8))
alpha = cv2.GaussianBlur(m1, (0, 0), 1.1)
ys, xs = np.where(alpha > 8); p = 14
sl = (slice(max(0, ys.min() - p), ys.max() + p), slice(max(0, xs.min() - p), xs.max() + p))
crop, alpha = img[sl], alpha[sl]

def save(bgr, name):
    out = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA); out[..., 3] = alpha
    cv2.imwrite(os.path.join(a.out, name), out); print('wrote', name)

save(crop, f'{stem}-original.png')
h, s, v = [c.astype(np.float32) for c in cv2.split(cv2.cvtColor(crop, cv2.COLOR_BGR2HSV))]
w = np.clip((s - 50) / 35, 0, 1) * np.clip(1 - np.abs(h - a.source_hue) / 28, 0, 1)
w = cv2.GaussianBlur(w, (0, 0), 0.8); t = np.clip((w - 0.06) / 0.34, 0, 1); w = t * t * (3 - 2 * t)
for spec in a.recolor:
    name, hue = spec.split('='); hue = float(hue)
    full = cv2.cvtColor(cv2.merge([np.full_like(h, hue), np.clip(s * 1.05 + 45, 0, 255), np.clip(v * 1.12 + 8, 0, 255)]).astype(np.uint8), cv2.COLOR_HSV2BGR)
    save((crop.astype(np.float32) * (1 - w[..., None]) + full.astype(np.float32) * w[..., None]).astype(np.uint8), f'{stem}-{name.lower()}.png')
