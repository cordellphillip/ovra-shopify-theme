import numpy as np, cv2, json, sys
from PIL import Image, ImageFilter
OW,OH=1440,1080
BASE=800          # ground line (sole bottom)
TARGET_H=510      # normalized shoe height in px
MAXW=1360
meta=json.load(open('out/meta.json'))
ids=[d['i'] for d in meta]
h=np.array([d['box'][3]-d['box'][1] for d in meta],float)
# smooth height around the loop (perspective size change is slow)
if len(h)>=72:
    k=7; hp=np.concatenate([h[-k:],h,h[:k]]); hs=np.convolve(hp,np.ones(2*k+1)/(2*k+1),'same')[k:-k]
else: hs=h
def shadow_layer(alpha):
    # alpha: (h,w) float of placed shoe on canvas
    ys,xs=np.where(alpha>0.5)
    x0,x1,yb=xs.min(),xs.max(),ys.max()
    sh=np.zeros((OH,OW),np.float32)
    # broad soft ellipse
    cv2.ellipse(sh,((x0+x1)//2,yb+8),(int((x1-x0)*0.44),max(12,(x1-x0)//22)),0,0,360,0.18,-1)
    sh=cv2.GaussianBlur(sh,(0,0),18)
    # tight contact shadow: the shoe's own bottom silhouette squashed onto the floor
    cont=np.zeros_like(sh)
    band=alpha[max(0,yb-40):yb+1]
    flat=cv2.resize(band,(band.shape[1],10))
    cont[yb-4:yb+6]=np.clip(flat,0,1)*0.45
    cont=cv2.GaussianBlur(cont,(0,0),5)
    return np.clip(sh+cont,0,0.6)
def place(i, hsm):
    im=np.asarray(Image.open(f'out/cut{i:03d}.png')).astype(np.float32)
    a=im[...,3]/255
    ys,xs=np.where(a>0.5)
    hh=ys.max()-ys.min(); ww=xs.max()-xs.min()
    s=TARGET_H/hsm
    s=min(s, MAXW/ww)
    im2=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
    a2=im2[...,3]/255
    ys,xs=np.where(a2>0.5)
    cx=(xs.min()+xs.max())/2; by=ys.max()
    dx=int(round(OW/2-cx)); dy=int(round(BASE-by))
    canvas=np.zeros((OH,OW,4),np.float32)
    h2,w2=im2.shape[:2]
    X0,Y0=max(0,dx),max(0,dy); X1,Y1=min(OW,dx+w2),min(OH,dy+h2)
    canvas[Y0:Y1,X0:X1]=im2[Y0-dy:Y1-dy,X0-dx:X1-dx]
    ca=canvas[...,3]/255
    sh=np.zeros_like(ca)  # the theme draws its own floor shadow
    # composite shoe over shadow (shadow is black with alpha sh)
    out_a=ca+sh*(1-ca)
    rgb=(canvas[...,:3]*ca[...,None])/np.maximum(out_a[...,None],1e-6)
    out=np.dstack([rgb,out_a*255])
    return np.clip(out,0,255).astype(np.uint8)
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'review'
    frames=[place(d['i'],hs[n]) for n,d in enumerate(meta)]
    if mode=='review':
        tiles=[]
        for f in frames:
            bg=Image.new('RGBA',(OW,OH),(255,255,255,255))
            # theme disc look
            disc=Image.new('RGBA',(OW,OH),(0,0,0,0))
            from PIL import ImageDraw
            ImageDraw.Draw(disc).ellipse((OW/2-430,OH/2-430,OW/2+430,OH/2+430),fill=(216,64,43,255))
            bg.alpha_composite(disc); bg.alpha_composite(Image.fromarray(f))
            tiles.append(bg.convert('RGB').resize((320,240)))
        cols=9; rows=(len(tiles)+cols-1)//cols
        g=Image.new('RGB',(320*cols,240*rows),'white')
        for n,t in enumerate(tiles): g.paste(t,((n%cols)*320,(n//cols)*240))
        g.save('review.jpg')
    else:
        import os; os.makedirs('final',exist_ok=True)
        for n,f in enumerate(frames):
            Image.fromarray(f).save(f'final/spin-{n:02d}.webp',quality=86,method=6)
