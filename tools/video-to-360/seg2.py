import numpy as np, cv2
from PIL import Image
S=np.load('synth.npy'); horizon=np.load('horizon.npy')
H,W=700,1080
yy,xx=np.mgrid[0:H,0:W]
below=yy>horizon[None,:]
Slab=cv2.cvtColor(np.clip(S,0,255).astype(np.uint8),cv2.COLOR_RGB2LAB).astype(np.float32)
def score(sm):
    lab=cv2.cvtColor(sm,cv2.COLOR_RGB2LAB).astype(np.float32)
    d=lab-Slab
    col=np.sqrt((0.6*d[...,0])**2+(2.0*d[...,1])**2+(2.0*d[...,2])**2)
    # shadows: darker, neutral chroma, on the table -> not shoe
    shadowish=below&(d[...,0]<-6)&(np.abs(d[...,1])<4)&(np.abs(d[...,2])<5)
    col[shadowish]*=0.25
    g=lab[...,0]
    mu=cv2.blur(g,(7,7)); sd=np.sqrt(np.maximum(cv2.blur(g*g,(7,7))-mu*mu,0))
    return col+2.5*sd, sd
def segment(sm):
    sc,sd=score(sm)
    sc=cv2.GaussianBlur(sc,(5,5),0)
    m=np.full((H,W),cv2.GC_PR_BGD,np.uint8)
    m[sc>11]=cv2.GC_PR_FGD
    strong=(sc>22).astype(np.uint8)
    strong=cv2.morphologyEx(strong,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    # keep big components only as definite fg
    n,l,st,_=cv2.connectedComponentsWithStats(strong)
    big=np.zeros_like(strong)
    for k in range(1,n):
        if st[k,4]>1500: big[l==k]=1
    m[cv2.erode(big,np.ones((7,7),np.uint8))>0]=cv2.GC_FGD
    near=cv2.dilate((sc>11).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(121,121)))
    m[(near==0)]=cv2.GC_BGD
    m[:110]=cv2.GC_BGD
    bgd=np.zeros((1,65)); fgd=np.zeros((1,65))
    cv2.grabCut(sm,m,None,bgd,fgd,5,cv2.GC_INIT_WITH_MASK)
    out=np.where((m==1)|(m==3),255,0).astype(np.uint8)
    n,l,st,_=cv2.connectedComponentsWithStats(out)
    if n>1:
        k=1+np.argmax(st[1:,4]); out=np.where(l==k,255,0).astype(np.uint8)
    ff=out.copy(); hm=np.zeros((H+2,W+2),np.uint8); cv2.floodFill(ff,hm,(0,0),255)
    out=out|cv2.bitwise_not(ff)
    return out
if __name__=='__main__':
    outs=[]
    for i in [1,10,19,28,37,46,55,64]:
        im=np.asarray(Image.open(f'r1/f{i:03d}.png').convert('RGB'))
        sm=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA)
        m=segment(sm)
        vis=sm.copy(); vis[m==0]=(vis[m==0]*0.3+np.array([255,0,255])*0.7).astype(np.uint8)
        outs.append(cv2.resize(vis,(540,350)))
    grid=np.concatenate([np.concatenate(outs[:4],1),np.concatenate(outs[4:],1)],0)
    Image.fromarray(grid).save('seg_test2.jpg')
