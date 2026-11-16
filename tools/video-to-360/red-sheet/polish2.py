import numpy as np, cv2
from PIL import Image
E=lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))
tot=0
for n in range(120):
    im=np.asarray(Image.open(f'final_pre/spin-{n:03d}.webp').convert('RGBA')).copy()
    a=im[...,3].astype(np.float32)/255; M=(a>0.5).astype(np.uint8); ys,xs=np.where(M)
    lab=cv2.cvtColor(np.ascontiguousarray(im[...,:3]),cv2.COLOR_RGB2LAB).astype(np.float32)
    L=cv2.GaussianBlur(lab[...,0],(0,0),1.2)
    low=np.arange(1080)[:,None]>ys.max()-0.14*(ys.max()-ys.min())
    dark=(M>0)&low&(L<58)
    if dark.sum():
        M2=M.copy(); M2[dark]=0
        M2=cv2.morphologyEx(M2,cv2.MORPH_OPEN,E(5))
        nl,l,st,_=cv2.connectedComponentsWithStats(M2)
        if nl>1: M2=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
        rem=(M>0)&(M2==0); tot+=int(rem.sum())
        soft=cv2.GaussianBlur(M2.astype(np.float32),(0,0),1.0)
        near=cv2.dilate(rem.astype(np.uint8),E(7))>0
        a=np.where(near,np.minimum(a,soft),a)
    # round off the ragged bottom edge: blur-threshold the outline in the lowest band
    M=(a>0.5).astype(np.uint8); ys,xs=np.where(M)
    low=np.arange(1080)[:,None]>ys.max()-0.16*(ys.max()-ys.min())
    sm=cv2.GaussianBlur(M.astype(np.float32),(0,0),5)>0.5
    M3=np.where(low,sm,M>0).astype(np.uint8)
    nl,l,st,_=cv2.connectedComponentsWithStats(M3)
    if nl>1: M3=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    add=(M3>0)&(M==0)
    if add.sum():
        rgb=np.ascontiguousarray(im[...,:3]); rgb=cv2.inpaint(rgb,cv2.dilate(add.astype(np.uint8),E(3)),5,cv2.INPAINT_TELEA); im[...,:3]=rgb
    chg=cv2.dilate((M3!=M).astype(np.uint8),E(5))>0
    soft=cv2.GaussianBlur(M3.astype(np.float32),(0,0),1.0)
    a=np.where(chg,soft,np.where(M3>0,a,0))
    im[...,3]=(np.clip(a,0,1)*255).astype(np.uint8)
    Image.fromarray(im).save(f'final/spin-{n:03d}.webp',quality=88,method=4)
print('removed px',tot)
