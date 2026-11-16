import numpy as np, cv2, json, sys, os
from PIL import Image
OW,OH=1440,1080
BASE=800; TARGET_H=510; MAXW=1360
meta=json.load(open('out/meta.json')); meta.sort(key=lambda d:d['i'])
N=len(meta)
box=np.array([d['box'] for d in meta],float)
cx=(box[:,0]+box[:,2])/2; bot=box[:,3]; h=box[:,3]-box[:,1]; w=box[:,2]-box[:,0]
th=2*np.pi*np.arange(N)/N
def fourier(y,K=3):
    X=np.column_stack([np.ones(N)]+[f(k*th) for k in range(1,K+1) for f in (np.cos,np.sin)])
    # robust: two passes, drop outliers
    c,*_=np.linalg.lstsq(X,y,rcond=None); r=y-X@c; keep=np.abs(r)<2.5*np.std(r)+1e-6
    c,*_=np.linalg.lstsq(X[keep],y[keep],rcond=None); return X@c
from scipy.ndimage import gaussian_filter1d
sm=lambda v,s: gaussian_filter1d(v,s,mode='nearest')
cx_f=sm(cx,2.0); bot_f=sm(bot,2.0); h_f=sm(h,4.0)
s=TARGET_H/h_f
cap=(MAXW/(w*s)).min()
if cap<1: s*=cap
print('scale range',s.min().round(3),s.max().round(3),'cx jitter removed (px):',np.abs(cx-cx_f).max().round(1))
def place(n):
    d=meta[n]
    im=np.asarray(Image.open(f'out/cut{d["i"]:03d}.png')).astype(np.float32)
    ox,oy=d['off']
    sc=s[n]
    im2=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_CUBIC)
    # premultiplied resize avoids dark fringes
    dx=OW/2-(cx_f[n]-ox)*sc; dy=BASE-(bot_f[n]-oy)*sc
    M=np.float32([[1,0,dx],[0,1,dy]])
    a=im2[...,3:]/255; pre=np.dstack([im2[...,:3]*a,a*255])
    out=cv2.warpAffine(pre,M,(OW,OH),flags=cv2.INTER_LINEAR,borderValue=(0,0,0,0))
    al=np.clip(out[...,3]/255,0,1)
    rgb=out[...,:3]/np.maximum(al[...,None],1e-6)
    return np.dstack([np.clip(rgb,0,255),al*255]).astype(np.uint8)
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'final'
    os.makedirs('final',exist_ok=True)
    if mode=='final':
        for f in os.listdir('final'): os.remove(os.path.join('final',f))
        for n in range(N):
            Image.fromarray(place(n)).save(f'final/spin-{n:03d}.webp',quality=88,method=6)
    else:
        tiles=[]
        for n in range(N):
            bg=Image.new('RGBA',(OW,OH),(216,64,43,255)); bg.alpha_composite(Image.fromarray(place(n)))
            tiles.append(bg.convert('RGB').resize((240,180)))
        cols=12; g=Image.new("RGB",(240*cols,180*((N+cols-1)//cols)),"white")
        for k,t in enumerate(tiles): g.paste(t,((k%cols)*240,(k//cols)*180))
        g.save('review2.jpg')
