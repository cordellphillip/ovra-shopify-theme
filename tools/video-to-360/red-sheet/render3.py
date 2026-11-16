import numpy as np, cv2, sys, json
from PIL import Image
from seg3 import segment
FW,FH=2160,1728; W,H=1080,864
def grade(rgb):
    x=rgb.astype(np.float32)/255
    x=np.clip((x-0.02)/(0.85-0.02),0,1)**0.95
    lum=(0.2126*x[...,0]+0.7152*x[...,1]+0.0722*x[...,2])[...,None]
    x=lum+(x-lum)*1.12
    return np.clip(x*255,0,255).astype(np.uint8)
def alpha_full(full,m):
    mm=cv2.resize(m,(FW,FH),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
    guide=cv2.cvtColor(full,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    a=cv2.ximgproc.guidedFilter(guide,mm,6,1e-4)
    a=np.clip((a-0.5)*2.2+0.5,0,1)
    a=cv2.erode(a,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
    return cv2.GaussianBlur(a,(0,0),0.8)
def decontaminate(rgb,a):
    inner=(a>0.97).astype(np.float32); x=rgb.astype(np.float32)
    num=cv2.GaussianBlur(x*inner[...,None],(0,0),4); den=cv2.GaussianBlur(inner,(0,0),4)[...,None]
    est=np.where(den>1e-3,num/np.maximum(den,1e-3),x)
    edge=((a>0)&(a<0.97))[...,None]
    x=np.where(edge,est,x)
    # red spill from the sheet on the lower edge of the sole
    lab=cv2.cvtColor(np.clip(x,0,255).astype(np.uint8),cv2.COLOR_RGB2LAB).astype(np.float32)
    near=cv2.dilate((a<0.5).astype(np.uint8),np.ones((15,15),np.uint8))>0
    spill=near&(lab[...,1]>134)
    lab[...,1]=np.where(spill,134+(lab[...,1]-134)*0.25,lab[...,1])
    # pink bounce light from the red sheet on the whites: pull light tones back to neutral
    L=lab[...,0]; w=np.clip((L-60)/50,0,1)*(lab[...,1]>128)*(lab[...,2]<lab[...,1]+6)
    lab[...,1]=lab[...,1]-(lab[...,1]-128)*0.7*w
    return cv2.cvtColor(np.clip(lab,0,255).astype(np.uint8),cv2.COLOR_LAB2RGB)
def despeck(rgb,a):
    # retouch small dark dirt specks on the white sole (lower part of the shoe only)
    ys,xs=np.where(a>0.5)
    if not len(ys): return rgb
    L=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB)[...,0].astype(np.float32)
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17))
    th=cv2.morphologyEx(L,cv2.MORPH_BLACKHAT,k)
    bright=cv2.morphologyEx(L,cv2.MORPH_CLOSE,k)
    band=np.zeros_like(L,bool); band[int(ys.min()+0.5*(ys.max()-ys.min())):]=True
    inner=cv2.erode((a>0.9).astype(np.uint8),np.ones((9,9),np.uint8))>0
    cand=((th>9)&(bright>200)&band&inner).astype(np.uint8)
    n,l,st,_=cv2.connectedComponentsWithStats(cand)
    spots=np.zeros_like(cand)
    for c in range(1,n):
        x,y,w,h,ar=st[c]
        if 3<=ar<=350 and max(w,h)<=28: spots[l==c]=1
    if spots.sum()==0: return rgb
    spots=cv2.dilate(spots,np.ones((3,3),np.uint8))
    return cv2.inpaint(rgb,spots,5,cv2.INPAINT_TELEA)

def process(i):
    full=np.asarray(Image.open(f'r1/f{i:03d}.png').convert('RGB'))
    sm=cv2.resize(full,(W,H),interpolation=cv2.INTER_AREA)
    m=segment(sm); a=alpha_full(full,m)
    ys,xs=np.where(a>0.5); x0,y0,x1,y1=int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())
    rgb=despeck(decontaminate(grade(full),a),a)
    rgba=np.dstack([rgb,(a*255).astype(np.uint8)])
    pad=20; ox,oy=max(0,x0-pad),max(0,y0-pad)
    Image.fromarray(rgba[oy:y1+pad,ox:x1+pad]).save(f'out/cut{i:03d}.png')
    return dict(i=i,box=(x0,y0,x1,y1),off=(ox,oy))
if __name__=='__main__':
    a,b=int(sys.argv[1]),int(sys.argv[2])
    for i in range(a,b+1): json.dump(process(i),open(f'out/m{i:03d}.json','w'))
