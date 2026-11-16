import numpy as np, cv2, sys, glob, json
from PIL import Image
sys.path.insert(0,'.')
from seg2 import segment, score, horizon, W, H
yy,xx=np.mgrid[0:H,0:W]; below=yy>horizon[None,:]
FW,FH=2160,1400
OW,OH=1440,1080

def gum_floor(sm, m):
    lab=cv2.cvtColor(sm,cv2.COLOR_RGB2LAB).astype(int)
    gum=((lab[...,2]>145)&(lab[...,1]>133)&(lab[...,0]<185)&below).astype(np.uint8)
    gum=cv2.morphologyEx(gum,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    near=cv2.dilate(m,np.ones((25,25),np.uint8))>0
    gum[~near]=0
    n,l,st,_=cv2.connectedComponentsWithStats(gum)
    keep=np.zeros_like(gum)
    for k in range(1,n):
        if st[k,4]>150: keep[l==k]=1
    return keep
def clean_mask(sm, m):
    m=m.copy()
    gum=gum_floor(sm,m)
    cols=np.where(gum.any(0))[0]
    if len(cols)>10:
        yb=np.array([np.where(gum[:,x])[0].max() for x in cols]).astype(float)
        lo,hi=cols.min(),cols.max()
        floor=np.interp(np.arange(W),cols,yb)
        # extend beyond the visible gum along the sole's slope (robust line fit near each end)
        n=max(8,len(cols)//4)
        for side in ('l','r'):
            cs=cols[:n] if side=='l' else cols[-n:]; ys=yb[:n] if side=='l' else yb[-n:]
            k,c=np.polyfit(cs,ys,1)
            k=float(np.clip(k,-0.6,0.6))
            xs=np.arange(0,lo) if side=='l' else np.arange(hi+1,W)
            ref_x=cs[0] if side=='l' else cs[-1]; ref_y=np.median(ys[:3]) if side=='l' else np.median(ys[-3:])
            floor[xs]=ref_y+k*(xs-ref_x)
        for x in range(W):
            m[max(0,int(floor[x])+3):,x]=0
    # every column of a shoe silhouette is one solid run: fill notches between top and bottom
    for x in np.where(m.any(0))[0]:
        ys=np.where(m[:,x])[0]; m[ys.min():ys.max()+1,x]=255
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n>1:
        k=1+np.argmax(st[1:,4]); m=np.where(l==k,255,0).astype(np.uint8)
    ff=m.copy(); hm=np.zeros((H+2,W+2),np.uint8); cv2.floodFill(ff,hm,(0,0),255)
    m=m|cv2.bitwise_not(ff)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    m=(cv2.GaussianBlur(m.astype(np.float32),(0,0),2.5)>127).astype(np.uint8)*255
    return m

def grade(rgb):
    x=rgb.astype(np.float32)/255
    # levels: lift whites (leather ~0.80 -> ~0.95), keep blacks
    x=np.clip((x-0.03)/(0.86-0.03),0,1)
    x=x**0.92
    # mild s-curve
    x=x+0.08*np.sin(np.pi*x)*(x-0.5)*-1*0  # placeholder no-op
    # saturation boost
    lum=(0.2126*x[...,0]+0.7152*x[...,1]+0.0722*x[...,2])[...,None]
    x=lum+(x-lum)*1.35
    # neutralize warm cast slightly
    x[...,2]*=1.03; x[...,0]*=0.985
    return np.clip(x*255,0,255).astype(np.uint8)

def alpha_full(full, m_half):
    m=cv2.resize(m_half,(FW,FH),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
    guide=cv2.cvtColor(full,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    a=cv2.ximgproc.guidedFilter(guide,m,6,1e-4)
    a=np.clip((a-0.5)*2.2+0.5,0,1)
    # pull the edge in ~1.5px so no background rim survives, then a soft 1px anti-aliased edge
    a=cv2.erode(a,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(4,4)))
    a=cv2.GaussianBlur(a,(0,0),0.9)
    return a

def decontaminate(rgb, a):
    # edge pixels carry wall/table color; replace them with the nearest solid shoe color
    inner=(a>0.97).astype(np.float32)
    x=rgb.astype(np.float32)
    num=cv2.GaussianBlur(x*inner[...,None],(0,0),4); den=cv2.GaussianBlur(inner,(0,0),4)[...,None]
    est=np.where(den>1e-3, num/np.maximum(den,1e-3), x)
    edge=((a>0.0)&(a<0.97))[...,None]
    return np.where(edge, est, x).astype(np.uint8)

def process(i):
    full=np.asarray(Image.open(f'r1/f{i:03d}.png').convert('RGB'))
    sm=cv2.resize(full,(W,H),interpolation=cv2.INTER_AREA)
    m=clean_mask(sm, segment(sm))
    a=alpha_full(full,m)
    ys,xs=np.where(a>0.5)
    box=(int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))
    rgba=np.dstack([decontaminate(grade(full),a),(a*255).astype(np.uint8)])
    x0,y0,x1,y1=box
    pad=20
    crop=rgba[max(0,y0-pad):y1+pad, max(0,x0-pad):x1+pad]
    Image.fromarray(crop).save(f'out/cut{i:03d}.png')
    return dict(i=i,box=box,off=(max(0,x0-pad),max(0,y0-pad)))

if __name__=='__main__':
    idx=[int(v) for v in sys.argv[1:]] or list(range(1,len(glob.glob('r1/f*.png'))+1))
    meta=[process(i) for i in idx]
    old={}
    try: old={d['i']:d for d in json.load(open('out/meta.json'))}
    except Exception: pass
    for d in meta: old[d['i']]=d
    json.dump(sorted(old.values(),key=lambda d:d['i']),open('out/meta.json','w'))
