"""Export the 2.5D shoe as a vertex-coloured .glb (two heightfield shells sharing an outline)."""
import sys, json, struct, numpy as np, cv2
from PIL import Image

def build_mesh(path, step=4):
    im = np.array(Image.open(path).convert('RGBA')); a = im[...,3]
    solid = (a>100).astype(np.uint8); H, W = solid.shape
    ys, xs = np.where(solid>0); x0, x1 = xs.min(), xs.max(); L = x1-x0; yb = ys.max()
    dist = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
    # colour field: inpaint beyond the outline so seam vertices get sensible colour
    grown = cv2.dilate(solid, np.ones((2*step+3, 2*step+3), np.uint8))
    rgb = cv2.inpaint(np.ascontiguousarray(im[...,:3]), ((grown>0)&(solid==0)).astype(np.uint8)*255, 5, cv2.INPAINT_TELEA)
    soft = cv2.GaussianBlur(rgb.astype(np.float32), (0,0), 5)
    gy_, gx_ = np.mgrid[0:H:step, 0:W:step]
    inside = grown[gy_, gx_]>0
    u = (gx_ - x0)/L
    base = 0.2*L*(0.84 + 0.16*np.sin(np.pi*np.clip(u/0.78,0,1)))
    toe = np.where(u>0.72, np.sqrt(np.clip(1-((u-0.72)/0.3)**2, 0.02, 1)), 1)
    heel = np.where(u<0.06, np.sqrt(np.clip(1-((0.06-u)/0.08)**2, 0.15, 1)), 1)
    lift = np.clip((yb - gy_)/(0.62*H), 0, 1)
    w = base*toe*heel*(1 - 0.38*lift**1.5)
    D = np.maximum(w*0.55, 6)
    r = np.clip(1 - dist[gy_, gx_]/D, 0, 1)
    z = np.where(solid[gy_, gx_]>0, w*np.sqrt(1-r**2), 0)
    col = rgb[gy_, gx_].astype(np.float32)
    e = np.clip((r-0.7)/0.3, 0, 1)[...,None]
    col = col*(1-e) + soft[gy_, gx_]*e
    gh, gw = gy_.shape
    idx = -np.ones((gh, gw), int); idx[inside] = np.arange(inside.sum())
    cx, cy = x0 + L/2, yb - 0.42*H
    V1 = np.stack([gx_[inside]-cx, cy-gy_[inside], z[inside]], 1)/L
    C1 = col[inside]/255
    nv = len(V1)
    tris = []
    for j in range(gh-1):
        for i in range(gw-1):
            q = idx[j,i], idx[j,i+1], idx[j+1,i], idx[j+1,i+1]
            if min(q) < 0: continue
            tris += [(q[0], q[2], q[1]), (q[1], q[2], q[3])]
    T1 = np.array(tris)
    V = np.concatenate([V1, V1*np.array([1,1,-1])])
    C = np.concatenate([C1, C1])
    T = np.concatenate([T1, T1[:, [0,2,1]] + nv])
    # vertex normals
    fn = np.cross(V[T[:,1]]-V[T[:,0]], V[T[:,2]]-V[T[:,0]])
    N = np.zeros_like(V); 
    for k in range(3): np.add.at(N, T[:,k], fn)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    return V.astype(np.float32), N.astype(np.float32), C.astype(np.float32), T.astype(np.uint32)

def write_glb(V, N, C, T, path, name):
    srgb_to_lin = lambda c: np.where(c <= 0.04045, c/12.92, ((c+0.055)/1.055)**2.4)
    Cl = srgb_to_lin(C).astype(np.float32)
    chunks, views, off = [], [], 0
    def add(b, target):
        nonlocal off
        pad = (-len(b)) % 4; chunks.append(b + b'\0'*pad)
        views.append({"buffer":0,"byteOffset":off,"byteLength":len(b),"target":target}); off += len(b)+pad
        return len(views)-1
    acc = [
        {"bufferView": add(V.tobytes(),34962), "componentType":5126, "count":len(V), "type":"VEC3", "min":V.min(0).tolist(), "max":V.max(0).tolist()},
        {"bufferView": add(N.tobytes(),34962), "componentType":5126, "count":len(N), "type":"VEC3"},
        {"bufferView": add(Cl.tobytes(),34962), "componentType":5126, "count":len(Cl), "type":"VEC3"},
        {"bufferView": add(T.ravel().tobytes(),34963), "componentType":5125, "count":T.size, "type":"SCALAR"},
    ]
    blob = b''.join(chunks)
    g = {"asset":{"version":"2.0","generator":"ovra mesh25d.py"},"scene":0,"scenes":[{"nodes":[0]}],
         "nodes":[{"mesh":0,"name":name,"scale":[0.35,0.35,0.35]}],
         "meshes":[{"primitives":[{"attributes":{"POSITION":0,"NORMAL":1,"COLOR_0":2},"indices":3,"material":0}]}],
         "materials":[{"name":"leather","pbrMetallicRoughness":{"baseColorFactor":[1,1,1,1],"metallicFactor":0,"roughnessFactor":0.78},"doubleSided":True}],
         "accessors":acc,"bufferViews":views,"buffers":[{"byteLength":len(blob)}]}
    js = json.dumps(g, separators=(',',':')).encode(); js += b' '*((-len(js))%4)
    with open(path,'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12+8+len(js)+8+len(blob)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(blob), 0x004E4942)); f.write(blob)

if __name__ == '__main__':
    V,N,C,T = build_mesh(sys.argv[1])
    write_glb(V,N,C,T, sys.argv[2], sys.argv[3] if len(sys.argv)>3 else 'shoe')
    print(sys.argv[2], len(V), 'verts', len(T), 'tris')
