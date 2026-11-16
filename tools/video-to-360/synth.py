import numpy as np, cv2
from PIL import Image
P=np.asarray(Image.open('plate.png')).astype(np.float32)
H,W=P.shape[:2]
L=cv2.cvtColor(P.astype(np.uint8),cv2.COLOR_RGB2GRAY).astype(np.float32)
L=cv2.GaussianBlur(L,(9,9),0)
# horizon: for side columns find max positive vertical gradient (wall darker -> table brighter) in y 250..520
gy=np.diff(L,axis=0)
cols=list(range(5,190,5))+list(range(895,1075,5))
hy=[250+np.argmax(gy[250:520,x]) for x in cols]
c=np.polyfit(cols,hy,2); horizon=np.polyval(c,np.arange(W))
print('horizon at x=0,540,1079:',horizon[[0,540,1079]].round())
yy,xx=np.mgrid[0:H,0:W]
wall=yy<horizon[None,:]-6; table=yy>horizon[None,:]+6
center=(xx>190)&(xx<890)&(yy>150)&(yy<600)
def fit(mask,deg=3):
    ys,xs=np.where(mask)
    sel=np.random.default_rng(0).choice(len(ys),min(40000,len(ys)),replace=False)
    ys,xs=ys[sel],xs[sel]
    X=np.stack([(xs/W)**i*(ys/H)**j for i in range(deg+1) for j in range(deg+1-i)],1)
    out=np.zeros((H,W,3),np.float32)
    Xa=np.stack([(xx/W)**i*(yy/H)**j for i in range(deg+1) for j in range(deg+1-i)],-1)
    for ch in range(3):
        coef,*_=np.linalg.lstsq(X,P[ys,xs,ch],rcond=None)
        out[...,ch]=Xa@coef
    return out
Wm=fit(wall&~center); Tm=fit(table&~center)
S=np.where((yy<horizon[None,:])[...,None],Wm,Tm)
# soften horizon edge (2px blend)
Image.fromarray(np.clip(S,0,255).astype(np.uint8)).save('synth.png')
np.save('synth.npy',S); np.save('horizon.npy',horizon)
