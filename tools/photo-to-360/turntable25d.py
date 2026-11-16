"""
2.5D turntable from a single side-view cutout.
The silhouette is inflated into a rounded solid (distance-transform 'pillow'),
the photo is projected onto both sides (the far side mirrors the near side,
like a real pair's medial/lateral), then point-splatted with a z-buffer.
"""
import sys, math, numpy as np, cv2
from PIL import Image

def build(path, step=1):
    im = np.array(Image.open(path).convert('RGBA'))
    a = im[...,3]
    solid = (a>100).astype(np.uint8)
    # sample colour from slightly inside the outline so the seam where the halves meet stays clean
    core = cv2.erode(solid, np.ones((5,5),np.uint8))
    im = im.copy(); edge = ((solid>0)&(core==0)).astype(np.uint8)*255
    im[...,:3] = cv2.inpaint(np.ascontiguousarray(im[...,:3]), edge, 3, cv2.INPAINT_TELEA)
    H, W = solid.shape
    ys, xs = np.where(solid>0)
    x0, x1 = xs.min(), xs.max(); L = x1-x0
    yb = ys.max()
    dist = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
    # plan-view half width (fraction of length), tapered at heel, toe and collar
    u = (xs - x0)/L
    base = 0.2*L*(0.84 + 0.16*np.sin(np.pi*np.clip(u/0.78,0,1)))
    toe = np.where(u>0.72, np.sqrt(np.clip(1-((u-0.72)/0.3)**2, 0.02, 1)), 1)
    heel = np.where(u<0.06, np.sqrt(np.clip(1-((0.06-u)/0.08)**2, 0.15, 1)), 1)
    lift = np.clip((yb - ys)/(0.62*H), 0, 1)          # 0 at sole, 1 near collar top
    collar = 1 - 0.38*lift**1.5
    w = base*toe*heel*collar
    D = np.maximum(w*0.55, 6)                          # rounding radius at the outline
    d = dist[ys, xs]
    r = np.clip(1 - d/D, 0, 1)
    zf = w*np.sqrt(1 - r**2)
    col = im[ys, xs, :3].astype(np.float32)/255
    # surface normal from the heightfield for gentle relighting
    Z = np.zeros((H,W), np.float32); Z[ys,xs] = zf
    gx = cv2.Sobel(Z, cv2.CV_32F, 1, 0, ksize=5)/32; gy = cv2.Sobel(Z, cv2.CV_32F, 0, 1, ksize=5)/32
    n = np.stack([-gx[ys,xs], gy[ys,xs], np.ones_like(zf)], 1); n /= np.linalg.norm(n,axis=1,keepdims=True)
    cx, cy = x0 + L/2, yb - 0.42*H
    # surface points right at the outline carry stitching/edge pixels: soften them too
    soft0 = cv2.GaussianBlur(im[...,:3].astype(np.float32)/255, (0,0), 6)
    hsv0 = cv2.cvtColor(im[...,:3], cv2.COLOR_RGB2HSV)
    lsel = (solid>0)&(hsv0[...,1]<70)&(hsv0[...,2]>170)
    leather0 = np.median(im[...,:3][lsel].reshape(-1,3), 0)/255
    e = np.clip((r-0.7)/0.3, 0, 1)[:,None]
    col = col*(1-e) + (soft0[ys,xs]*0.5 + leather0*0.5)*e
    # solid rim: where the surface curves steeply toward the seam, add points
    # down to the mid-plane so the two halves close up with no gaps
    rim = r > 0.15
    ks = np.linspace(0, 1, 9)[:-1]
    rx = np.repeat(xs[rim], len(ks)); ry = np.repeat(ys[rim], len(ks))
    rz = np.repeat(zf[rim], len(ks)) * np.tile(ks, rim.sum())
    xs = np.concatenate([xs, rx]); ys = np.concatenate([ys, ry]); zf = np.concatenate([zf, rz])
    # rim faces (toe, heel, top) use a softened colour that fades to plain leather
    soft = cv2.GaussianBlur(im[...,:3].astype(np.float32)/255, (0,0), 6)
    hsvp = cv2.cvtColor(im[...,:3], cv2.COLOR_RGB2HSV)
    leather_sel = (solid>0)&(hsvp[...,1]<70)&(hsvp[...,2]>170)
    leather = np.median(im[...,:3][leather_sel].reshape(-1,3), 0)/255
    rcol = np.repeat(soft[ys[:len(rim)][rim], xs[:len(rim)][rim]], len(ks), 0)
    fade = (1 - np.tile(ks, rim.sum()))[:,None]          # 0 at the surface, 1 at the mid-plane
    keep = np.repeat(1 - r[rim], len(ks))[:,None]          # keep more texture where the surface is flatter
    mixw = np.clip(fade*0.9 + 0.25 - keep*0.4, 0, 0.9)
    rcol = rcol*(1-mixw) + leather*mixw
    col = np.concatenate([col, rcol])
    n = np.concatenate([n, np.repeat(n[rim], len(ks), 0)])
    P1 = np.stack([xs-cx, cy-ys, zf], 1)               # near (lateral) side, y up
    P2 = P1*np.array([1,1,-1])                          # far side, mirrored texture
    N1 = n; N2 = n*np.array([1,1,-1])
    P = np.concatenate([P1,P2]); N = np.concatenate([N1,N2]); C = np.concatenate([col,col])
    return P/L, N, C                                    # normalise size to unit length

def render(P, N, C, ang, size=(960,720), tilt=-12, fov=2.6):
    a, t = math.radians(ang), math.radians(tilt)
    Ry = np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])
    Rx = np.array([[1,0,0],[0,math.cos(t),-math.sin(t)],[0,math.sin(t),math.cos(t)]])
    R = Rx@Ry
    Q = P@R.T; Nr = N@R.T
    cam = 2.4
    z = Q[:,2] + cam
    f = size[0]*fov*0.62
    sx = size[0]/2 + f*Q[:,0]/z
    sy = size[1]*0.5 - f*Q[:,1]/z
    vis = Nr[:,2] < 0.6                                # drop points facing away (the far side is the other half)
    light = np.array([-0.35, 0.6, -0.72]); light/=np.linalg.norm(light)
    shade = 0.9 + 0.16*np.clip(-(Nr@light), 0, 1)
    rgb = np.clip(C*shade[:,None], 0, 1)
    sx, sy, z, rgb = sx[vis], sy[vis], z[vis], rgb[vis]
    W, H = size
    img = np.zeros((H, W, 3), np.float32); zb = np.full((H, W), np.inf, np.float32)
    order = np.argsort(-z)                              # far to near: near overwrites
    sx, sy, rgb, z = sx[order], sy[order], rgb[order], z[order]
    for dx in (0, 1):
        for dy in (0, 1):                               # 2x2 splat closes small gaps
            ix = np.clip((sx+dx-0.5).astype(int), 0, W-1); iy = np.clip((sy+dy-0.5).astype(int), 0, H-1)
            img[iy, ix] = rgb; zb[iy, ix] = np.minimum(zb[iy, ix], z)
    alpha = np.isfinite(zb).astype(np.uint8)*255
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, np.ones((3,3),np.uint8))
    holes = ((alpha>0) & ~np.isfinite(zb)).astype(np.uint8)*255
    out = (img*255).astype(np.uint8)
    if holes.any(): out = cv2.inpaint(out, holes, 2, cv2.INPAINT_TELEA)
    alpha = cv2.GaussianBlur(alpha, (0,0), 0.7)
    return np.dstack([out, alpha])

if __name__ == '__main__':
    src, prefix, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    P, N, C = build(src)
    for i in range(n):
        Image.fromarray(render(P, N, C, i*360/n), 'RGBA').save(f'{prefix}-{i:02d}.png', optimize=True)
