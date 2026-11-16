import numpy as np, cv2, sys
from PIL import Image
from scipy.ndimage import median_filter
E=lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))
def polish(n):
    im=np.asarray(Image.open(f'final_v4/spin-{n:03d}.webp').convert('RGBA')).copy()
    a=im[...,3].astype(np.float32)/255; M=(a>0.5).astype(np.uint8)
    ys,xs=np.where(M); top,bot=ys.min(),ys.max()
    yy=np.arange(M.shape[0])[:,None]
    band=yy>top+0.5*(bot-top)
    rgb=np.ascontiguousarray(im[...,:3])
    # 1) fill bites in the side of the sole (paint them with the surrounding sole colour)
    closed=cv2.morphologyEx(M,cv2.MORPH_CLOSE,E(41))
    holes=((closed>0)&(M==0)&band).astype(np.uint8)
    holes=cv2.morphologyEx(holes,cv2.MORPH_OPEN,E(5))
    if holes.sum():
        rgb=cv2.inpaint(rgb,cv2.dilate(holes,E(5)),9,cv2.INPAINT_TELEA)
        M=np.maximum(M,holes)
    # 2) nothing of the shoe is below its rubber outsole: cut table showing under the heel/toe
    lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(int)
    gum=((lab[...,1]>134)&(lab[...,2]>148)&(lab[...,0]<215)&(lab[...,0]>60)&(M>0)&band).astype(np.uint8)
    gum=cv2.morphologyEx(gum,cv2.MORPH_OPEN,E(5))
    nl,l,st,_=cv2.connectedComponentsWithStats(gum)
    g2=np.zeros_like(gum)
    for k in range(1,nl):
        if st[k,4]>400: g2[l==k]=1
    cols=np.where(g2.any(0))[0]
    if len(cols):
        gb=np.full(M.shape[1],-1)
        for x in cols: gb[x]=np.where(g2[:,x])[0].max()
        v=gb[cols].astype(float); v=median_filter(v,9,mode='nearest')
        for x,b in zip(cols,v): M[int(b)+3:,x]=0
    M=cv2.morphologyEx(M,cv2.MORPH_OPEN,E(5))
    nl,l,st,_=cv2.connectedComponentsWithStats(M)
    if nl>1: M=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    # keep the original soft edge where the outline is unchanged, soften new edges
    soft=cv2.GaussianBlur(M.astype(np.float32),(0,0),1.0)
    changed=cv2.dilate((M!=(a>0.5)).astype(np.uint8),E(7))>0
    na=np.where(changed,soft,np.where(M>0,a,0))
    out=np.dstack([rgb,(np.clip(na,0,1)*255).astype(np.uint8)])
    Image.fromarray(out).save(f'final/spin-{n:03d}.webp',quality=88,method=4)
    return int(holes.sum()), int(((a>0.5)&(M==0)).sum())
if __name__=='__main__':
    ids=[int(v) for v in sys.argv[1:]] or range(120)
    for n in ids: print(n,*polish(n),flush=True)
