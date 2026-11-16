import numpy as np, cv2, sys
from PIL import Image
E=lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))
def keep_largest(m):
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n>1: m=np.where(l==1+np.argmax(st[1:,4]),255,0).astype(np.uint8)
    H,W=m.shape; ff=m.copy(); hm=np.zeros((H+2,W+2),np.uint8); cv2.floodFill(ff,hm,(0,0),255)
    return m|cv2.bitwise_not(ff)
def wall_model(lab, wallmask):
    H,W=wallmask.shape; ys,xs=np.where(wallmask)
    sel=np.random.RandomState(0).choice(len(ys),min(20000,len(ys)),replace=False); ys,xs=ys[sel],xs[sel]
    def basis(y,x):
        y=y/H; x=x/W; return np.stack([np.ones_like(y),x,y,x*x,x*y,y*y,x**3,y**3],-1)
    B=basis(ys.astype(float),xs.astype(float)); out=[]
    keep=np.ones(len(ys),bool)
    for it in range(3):
        C=[np.linalg.lstsq(B[keep],lab[ys,xs,c][keep],rcond=None)[0] for c in range(3)]
        pred=np.stack([B@c for c in C],-1); r=np.sqrt(((lab[ys,xs]-pred)**2*np.array([0.3,1,1])).sum(-1))
        keep=r<max(2.5,np.percentile(r,70))
    yy,xx=np.mgrid[0:H,0:W]; BB=basis(yy.ravel().astype(float),xx.ravel().astype(float))
    return np.stack([(BB@c).reshape(H,W) for c in C],-1)
def segment(sm):
    H,W=sm.shape[:2]
    lab=cv2.cvtColor(sm,cv2.COLOR_RGB2LAB).astype(np.float32)
    red=(((lab[...,1]>146))&(lab[...,0]<200))|((lab[...,0]<32)&(lab[...,1]>132))|((lab[...,0]<75)&(lab[...,1]>140)&((lab[...,1]-128)>2*(lab[...,2]-128)))
    red=cv2.morphologyEx(red.astype(np.uint8),cv2.MORPH_OPEN,E(3))>0
    # horizon: top of the red sheet per column
    rc=red.copy(); top=np.full(W,H)
    for x in range(W):
        ys=np.where(rc[:,x])[0]
        if len(ys): top[x]=ys.min()
    top=cv2.medianBlur(top.astype(np.float32).reshape(1,-1),5).ravel() if False else top
    above=np.arange(H)[:,None]<top[None,:]
    wm=wall_model(lab, above&~red)
    d=lab-wm
    sc=np.sqrt((0.5*d[...,0])**2+(1.6*d[...,1])**2+(1.6*d[...,2])**2)
    # per-row wall colour from the wall on either side of the shoe (catches the bright strip at the sheet edge)
    rough=cv2.dilate(((~red)&(sc>10)&above).astype(np.uint8),E(61))>0
    okw=above&~red&~rough
    rowmed=np.full((H,3),np.nan,np.float32)
    for y in range(H):
        v=lab[y][okw[y]]
        if len(v)>40: rowmed[y]=np.median(v,0)
    good=~np.isnan(rowmed[:,0])
    if good.sum()>20:
        for c in range(3): rowmed[:,c]=np.interp(np.arange(H),np.where(good)[0],rowmed[good,c])
        d2=lab-rowmed[:,None,:]
        sc2=np.sqrt((0.5*d2[...,0])**2+(1.6*d2[...,1])**2+(1.6*d2[...,2])**2)
        sc=np.where(above,np.minimum(sc,sc2),sc)
    g=lab[...,0]; mu=cv2.blur(g,(7,7)); sd=np.sqrt(np.maximum(cv2.blur(g*g,(7,7))-mu*mu,0))
    sc=cv2.GaussianBlur(sc+1.5*sd,(5,5),0)
    m=np.full((H,W),cv2.GC_PR_BGD,np.uint8)
    cand=(~red)&(sc>7)
    m[cand]=cv2.GC_PR_FGD
    strong=cv2.morphologyEx(((~red)&(sc>16)).astype(np.uint8),cv2.MORPH_OPEN,E(5))
    n,l,st,_=cv2.connectedComponentsWithStats(strong)
    big=np.zeros_like(strong)
    for k in range(1,n):
        if st[k,4]>3000: big[l==k]=1
    m[cv2.erode(big,E(9))>0]=cv2.GC_FGD
    m[cv2.erode(red.astype(np.uint8),E(5))>0]=cv2.GC_BGD
    near=cv2.dilate(big,E(81))
    m[near==0]=cv2.GC_BGD
    bgd=np.zeros((1,65)); fgd=np.zeros((1,65)); cv2.setRNGSeed(3)
    cv2.grabCut(sm,m,None,bgd,fgd,5,cv2.GC_INIT_WITH_MASK)
    out=np.where((m==1)|(m==3),255,0).astype(np.uint8)
    out[red]=0
    out=cv2.morphologyEx(out,cv2.MORPH_OPEN,E(7))
    out=keep_largest(out)
    out=cv2.morphologyEx(out,cv2.MORPH_CLOSE,E(7))
    # the rubber outsole: grey/tan, often in shade, never red. GrabCut tends to drop it, so grow it back
    ys,xs=np.where(out>0)
    if len(ys):
        bandb=np.arange(H)[:,None]>ys.min()+0.55*(ys.max()-ys.min())
        sole=(lab[...,1]<147)&(lab[...,0]>34)&(lab[...,0]<215)&~red
        for it in range(3):
            near=cv2.dilate(out,E(15))>0
            out=np.maximum(out,((sole&near&bandb)*255).astype(np.uint8))
        out=cv2.morphologyEx(out,cv2.MORPH_OPEN,E(5)); out=keep_largest(out)
        # peel contact shadow off the very bottom: only near-black pixels (shaded rubber stays)
        ys,xs=np.where(out>0)
        low=np.arange(H)[:,None]>ys.max()-0.2*(ys.max()-ys.min())
        Ls=cv2.GaussianBlur(lab[...,0],(0,0),1.5)
        out[(out>0)&low&(Ls<46)]=0
        out=keep_largest(cv2.morphologyEx(out,cv2.MORPH_OPEN,E(5)))
        out=cv2.morphologyEx(out,cv2.MORPH_CLOSE,E(7))
    # thin wall strips stuck to the shoe right above the sheet's far edge
    hz=np.median(top[top<H]) if (top<H).any() else H
    thick=cv2.dilate(cv2.morphologyEx(out,cv2.MORPH_OPEN,E(31)),E(5))
    zone=np.zeros_like(out); zone[int(max(0,hz-60)):int(min(H,hz+20))]=255
    out[(zone>0)&(thick==0)]=0
    out=keep_largest(out)
    # short sideways bumps in the outline (wall patches stuck to the heel/toe) are not shoe
    from scipy.ndimage import grey_closing, grey_opening
    rows=np.where(out.any(1))[0]
    if len(rows)>80:
        xl=np.array([np.where(out[y])[0].min() for y in rows]); xr=np.array([np.where(out[y])[0].max() for y in rows])
        xl2=grey_closing(xl,size=71,mode='nearest'); xr2=grey_opening(xr,size=71,mode='nearest')
        cut_to=int(rows[0]+0.75*(rows[-1]-rows[0]))
        for k,y in enumerate(rows):
            if y>cut_to: break
            out[y,:xl2[k]]=0; out[y,xr2[k]+1:]=0
        out=keep_largest(out)
    # nothing sticks out sideways past the sole (wall strip between sheet and wall)
    ys,xs=np.where(out>0)
    if len(ys):
        low=out[int(ys.min()+0.6*(ys.max()-ys.min())):]
        cols=np.where(low.any(0))[0]
        out[:,:max(0,cols.min()-4)]=0; out[:,cols.max()+5:]=0
        out=keep_largest(out)
    # fill bites along the bottom (sole in shade) with the hull, never with sheet or deep shadow
    ys,xs=np.where(out>0)
    if len(ys):
        hull=np.zeros_like(out); cs,_=cv2.findContours(out,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        cv2.fillConvexPoly(hull,cv2.convexHull(np.vstack(cs)),255)
        band=np.arange(H)[:,None]>ys.min()+0.6*(ys.max()-ys.min())
        add=(hull>0)&band&(lab[...,1]<147)&(cv2.GaussianBlur(lab[...,0],(0,0),1.5)>46)
        add=cv2.morphologyEx(add.astype(np.uint8),cv2.MORPH_OPEN,E(5))
        out=keep_largest(np.maximum(out,add*255))
    # smooth the bottom edge of the sole: close small dents along it (never into red or black shadow)
    ys,xs=np.where(out>0)
    if len(ys):
        low=np.arange(H)[:,None]>ys.max()-0.18*(ys.max()-ys.min())
        cl=cv2.morphologyEx(out,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,13)))
        ok=(~red)&(cv2.GaussianBlur(lab[...,0],(0,0),1.5)>46)
        out=np.maximum(out,((cl>0)&low&ok).astype(np.uint8)*255)
    out=(cv2.GaussianBlur(out.astype(np.float32),(0,0),2.0)>127).astype(np.uint8)*255
    return out
if __name__=='__main__':
    tiles=[]
    for i in [int(v) for v in sys.argv[2:]]:
        full=np.asarray(Image.open(f'r1/f{i:03d}.png').convert('RGB'))
        sm=cv2.resize(full,(1080,864),interpolation=cv2.INTER_AREA)
        m=segment(sm); vis=sm.copy()
        cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(vis,cs,-1,(0,255,0),2)
        ys,xs=np.where(m>0); t=Image.fromarray(vis[max(0,ys.min()-20):ys.max()+20,max(0,xs.min()-20):xs.max()+20]); t.thumbnail((640,420)); tiles.append(t)
    g=Image.new('RGB',(1280,420*((len(tiles)+1)//2)),(80,80,80))
    for k,t in enumerate(tiles): g.paste(t,((k%2)*640,(k//2)*420))
    g.save(sys.argv[1])
