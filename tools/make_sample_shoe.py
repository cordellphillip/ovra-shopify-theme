#!/usr/bin/env python3
"""
Generate an original, stylised 3D sneaker for testing the OVRA turntable.

Outputs
  docs/sample-media/ovra-court-1.glb        -> upload as product media to test 3D mode
  docs/sample-media/spin/frame-00..35.png   -> upload with "#spin" alt text to test 360° photo mode

The shoe is built from 2D side profiles (the same shapes as the SVG
illustration), extruded with a width that tapers toward the heel, toe and
collar. Pure numpy + Pillow: no 3D package needed.

Usage: python3 tools/make_sample_shoe.py [--colorway varsity|shadow|volt] [--frames 36]
"""
import argparse, json, math, os, re, struct
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- colorways
COLORWAYS = {
    "varsity": dict(upper="#f4f2ee", overlay="#d8402b", accent="#14170f", midsole="#fbfaf7", outsole="#d8402b"),
    "shadow":  dict(upper="#c9ccc4", overlay="#14170f", accent="#5b6152", midsole="#fbfaf7", outsole="#14170f"),
    "volt":    dict(upper="#ffffff", overlay="#b9e32f", accent="#14170f", midsole="#ffffff", outsole="#1c2406"),
}

# ---------------------------------------------------------------- profiles (SVG coords, y down)
PARTS = [
    # name, path, colour key, width scale, depth bias for the 2D frame renderer
    ("outsole", "M44 206 L383 206 Q386 224 360 227 L66 227 Q41 225 44 206 Z", "outsole", 1.10, 0.0),
    ("midsole", "M44 190 L382 190 Q390 199 383 208 L46 208 Q38 199 44 190 Z", "midsole", 1.12, -0.004),
    ("upper",   "M50 192 L47 72 Q47 44 76 41 L124 36 Q140 35 144 52 L156 98 Q214 112 262 128 Q330 146 362 160 Q388 172 380 192 Z", "upper", 1.0, 0.0),
    ("toe",     "M296 142 Q338 150 362 160 Q388 172 380 192 L298 192 Q288 168 296 142 Z", "overlay", 1.02, -0.012),
    ("heel",    "M50 192 L48 110 Q90 102 118 120 Q140 150 132 192 Z", "overlay", 1.02, -0.012),
    ("collar",  "M47 72 Q47 44 76 41 L124 36 Q140 35 144 52 L150 76 Q100 68 48 98 Z", "accent", 1.025, -0.014),
    ("eyestay", "M144 52 L156 98 Q214 112 262 128 L270 118 Q214 96 168 82 L156 44 Z", "overlay", 1.03, -0.016),
]

def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

def path_points(d, seg=10):
    """Parse an SVG path made of M/L/Q/Z into a polyline."""
    toks = re.findall(r"[MLQZ]|-?\d+\.?\d*", d)
    pts, i, cur = [], 0, None
    while i < len(toks):
        c = toks[i]; i += 1
        if c in ("M", "L"):
            cur = (float(toks[i]), float(toks[i + 1])); i += 2
            pts.append(cur)
        elif c == "Q":
            cx, cy, x, y = map(float, toks[i:i + 4]); i += 4
            for s in range(1, seg + 1):
                t = s / seg
                px = (1 - t) ** 2 * cur[0] + 2 * (1 - t) * t * cx + t * t * x
                py = (1 - t) ** 2 * cur[1] + 2 * (1 - t) * t * cy + t * t * y
                pts.append((px, py))
            cur = (x, y)
    # drop duplicate closing point
    if len(pts) > 2 and np.allclose(pts[0], pts[-1]):
        pts.pop()
    return pts

def area(poly):
    return 0.5 * sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]))

def ear_clip(poly):
    """Triangulate a simple polygon (list of 2D points). Returns index triples."""
    idx = list(range(len(poly)))
    if area(poly) < 0:
        idx.reverse()
    tris, guard = [], 0
    def inside(p, a, b, c):
        def s(p1, p2, p3): return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
        d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))
    while len(idx) > 3 and guard < 10000:
        guard += 1
        n = len(idx)
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            a, b, c = poly[i0], poly[i1], poly[i2]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 1e-9:
                continue
            if any(inside(poly[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            break
        else:
            break  # degenerate; give up on the remainder
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris

def half_width(x, y):
    """Plan-view half width in SVG units: rounded toe, narrower heel, tapered collar."""
    W = 46.0
    heel, toe_start, tip = 44.0, 300.0, 390.0
    w = W * (0.82 + 0.18 * math.sin(math.pi * min(max((x - heel) / (toe_start - heel), 0), 1)))
    if x > toe_start:
        t = min((x - toe_start) / (tip - toe_start), 1.0)
        w *= math.sqrt(max(1 - t * t, 0.04))
    if x < heel + 18:
        t = (heel + 18 - x) / 18
        w *= math.sqrt(max(1 - t * t * 0.7, 0.1))
    # taper toward the top of the shoe (y small = high)
    lift = min(max((200 - y) / 165, 0), 1)
    w *= 1 - 0.42 * lift ** 1.6
    return w

def resample(poly, step=4.0):
    """Evenly re-space a closed polyline so cap triangles stay small."""
    out = []
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        L = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(L / step))
        out += [(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n) for k in range(n)]
    return out

def build_part(name, d, scale, grid=5.0):
    """
    Extrude a side profile into a puffy solid. Each cap is a fine triangle mesh
    (boundary + interior grid, Delaunay, clipped to the outline) whose depth
    follows half_width(), so overlay panels hug the upper exactly.
    Returns (vertices, faces, smooth_groups) in model space.
    """
    from scipy.spatial import Delaunay
    from matplotlib.path import Path

    boundary = resample(path_points(d))
    outline = Path(boundary)
    xs = np.arange(min(p[0] for p in boundary), max(p[0] for p in boundary), grid)
    ys = np.arange(min(p[1] for p in boundary), max(p[1] for p in boundary), grid)
    gx, gy = np.meshgrid(xs, ys)
    cand = np.c_[gx.ravel(), gy.ravel()]
    inner = cand[outline.contains_points(cand, radius=-grid * 0.6)] if len(cand) else np.empty((0, 2))
    pts2 = np.vstack([np.array(boundary), inner]) if len(inner) else np.array(boundary)
    tri = Delaunay(pts2).simplices
    cent = pts2[tri].mean(axis=1)
    tri = tri[outline.contains_points(cent)]

    n = len(pts2)
    nb = len(boundary)
    verts = []
    for side in (1, -1):
        for (x, y) in pts2:
            verts.append((x, y, side * half_width(x, y) * scale))
    faces = [tuple(t) for t in tri] + [(n + t[0], n + t[2], n + t[1]) for t in tri]
    # side walls get their own vertices so they shade flat against the caps
    base = len(verts)
    for i in range(nb):
        x, y = boundary[i]
        w = half_width(x, y) * scale
        verts += [(x, y, w), (x, y, -w)]
    for i in range(nb):
        j = (i + 1) % nb
        a, b, c, e = base + 2 * i, base + 2 * i + 1, base + 2 * j, base + 2 * j + 1
        faces += [(a, b, c), (c, b, e)]

    V = np.array(verts, dtype=np.float64)
    V[:, 0] = (V[:, 0] - 215) / 1000
    V[:, 1] = (227 - V[:, 1]) / 1000
    V[:, 2] = V[:, 2] / 1000
    return V, np.array(faces, dtype=np.int64)

def fix_winding(V, F):
    """Make every face point outward: caps by the sign of z, walls away from the outline centre."""
    out = []
    c = V.mean(axis=0)
    for f in F:
        a, b, cc = V[f[0]], V[f[1]], V[f[2]]
        nrm = np.cross(b - a, cc - a)
        mid = (a + b + cc) / 3
        if abs(nrm[2]) > 0.5 * np.linalg.norm(nrm):      # cap
            ok = np.sign(nrm[2]) == np.sign(mid[2]) or abs(mid[2]) < 1e-9
        else:                                              # wall
            ok = np.dot(nrm[:2], (mid - c)[:2]) >= 0
        out.append(tuple(f) if ok else (f[0], f[2], f[1]))
    return np.array(out)

def build_shoe(colorway):
    parts = []
    for name, d, ckey, scale, bias in PARTS:
        V, F = build_part(name, d, scale)
        F = fix_winding(V, F)
        parts.append((name, V, F, hex_rgb(colorway[ckey]), bias))
    return parts

# ---------------------------------------------------------------- GLB writer
def write_glb(parts, path):
    bin_chunks, buffer_views, accessors, meshes_prims, materials = [], [], [], [], []
    offset = 0
    def add_view(data, target):
        nonlocal offset
        pad = (-len(data)) % 4
        bin_chunks.append(data + b"\x00" * pad)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), "target": target})
        offset += len(data) + pad
        return len(buffer_views) - 1

    for mi, (name, V, F, rgb, _) in enumerate(parts):
        # flat shading: unshare vertices
        P = V[F].reshape(-1, 3).astype(np.float32)
        tri = V[F]
        N = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        N = np.repeat(N, 3, axis=0).astype(np.float32)
        I = np.arange(len(P), dtype=np.uint32)
        pv = add_view(P.tobytes(), 34962)
        nv = add_view(N.tobytes(), 34962)
        iv = add_view(I.tobytes(), 34963)
        accessors += [
            {"bufferView": pv, "componentType": 5126, "count": len(P), "type": "VEC3", "min": P.min(0).tolist(), "max": P.max(0).tolist()},
            {"bufferView": nv, "componentType": 5126, "count": len(N), "type": "VEC3"},
            {"bufferView": iv, "componentType": 5125, "count": len(I), "type": "SCALAR"},
        ]
        a = len(accessors) - 3
        meshes_prims.append({"attributes": {"POSITION": a, "NORMAL": a + 1}, "indices": a + 2, "material": mi})
        materials.append({"name": name, "pbrMetallicRoughness": {"baseColorFactor": [*[c ** 2.2 for c in rgb], 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.75}, "doubleSided": True})

    blob = b"".join(bin_chunks)
    gltf = {
        "asset": {"version": "2.0", "generator": "ovra make_sample_shoe.py"},
        "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "OVRA Court 1 (sample)", "scale": [3, 3, 3]}],
        "meshes": [{"primitives": meshes_prims}],
        "materials": materials, "accessors": accessors, "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(blob)}],
    }
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack("<II", len(blob), 0x004E4942)); f.write(blob)

# ---------------------------------------------------------------- frame renderer
def render_frame(parts, angle_deg, size=(960, 720), ss=2):
    W, H = size[0] * ss, size[1] * ss
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    a = math.radians(angle_deg)
    tilt = math.radians(-16)  # look slightly down on the shoe
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]])
    R = Rx @ Ry
    light = np.array([-0.4, 0.8, 0.6]); light /= np.linalg.norm(light)
    cam = 1.2
    f = W * 2.45

    # floor shadow
    # (the theme draws its own floor shadow, so frames stay transparent)
    draw = ImageDraw.Draw(img)

    polys = []
    for name, V, F, rgb, bias in parts:
        Vr = (V - np.array([0, 0.095, 0])) @ R.T
        Vr[:, 2] += cam
        tri = Vr[F]
        N = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        centers = tri.mean(axis=1)
        for k in range(len(F)):
            nk = -N[k] if np.dot(N[k], centers[k]) > 0 else N[k]  # face the camera
            shade = 0.72 + 0.34 * max(np.dot(nk, light), 0)
            col = tuple(int(255 * min(c * shade, 1)) for c in rgb)
            pts2 = [(W / 2 + f * p[0] / p[2], H * 0.5 - f * p[1] / p[2]) for p in tri[k]]
            polys.append((centers[k][2] + bias, pts2, col))
    polys.sort(key=lambda p: -p[0])  # far to near
    for _, pts2, col in polys:
        draw.polygon(pts2, fill=col + (255,), outline=col + (255,))
    return img.resize(size, Image.LANCZOS)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--colorway", default="varsity", choices=COLORWAYS)
    ap.add_argument("--frames", type=int, default=36)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "docs", "sample-media"))
    args = ap.parse_args()

    parts = build_shoe(COLORWAYS[args.colorway])
    os.makedirs(os.path.join(args.out, "spin"), exist_ok=True)
    glb = os.path.join(args.out, f"ovra-court-1-{args.colorway}.glb")
    write_glb(parts, glb)
    print("wrote", glb, os.path.getsize(glb), "bytes")
    for i in range(args.frames):
        frame = render_frame(parts, i * 360 / args.frames)
        p = os.path.join(args.out, "spin", f"{args.colorway}-{i:02d}.png")
        frame.save(p, optimize=True)
    print("wrote", args.frames, "frames to", os.path.join(args.out, "spin"))

if __name__ == "__main__":
    main()
