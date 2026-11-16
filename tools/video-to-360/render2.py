import numpy as np, cv2, sys, glob, json
from PIL import Image
from scipy.ndimage import maximum_filter1d, median_filter
from scipy.signal import savgol_filter
import render as R
from seg2 import Slab as R_Slab, below as R_below
from render import gum_floor, grade, alpha_full, decontaminate, W, H

def keep_largest(m):
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n>1:
        k=1+np.argmax(st[1:,4]); m=np.where(l==k,255,0).astype(np.uint8)
    ff=m.copy(); hm=np.zeros((H+2,W+2),np.uint8); cv2.floodFill(ff,hm,(0,0),255)
    return m|cv2.bitwise_not(ff)

def clean_mask(sm, m):
    m=m.copy(); _FLOOR[0]=None; _SPAN[0]=None
    gum=gum_floor(sm,m)
    cols=np.where(gum.any(0))[0]
    if len(cols)>10:
        lo,hi=cols.min(),cols.max()
        yb=np.full(W,np.nan)
        for x in cols: yb[x]=np.where(gum[:,x])[0].max()
        seg=np.arange(lo,hi+1)
        yy=np.interp(seg,cols,yb[cols])
        # smooth floor: rolling max (never cut into the rubber) then a wide smooth
        yy=maximum_filter1d(median_filter(yy,15,mode='nearest'),9,mode='nearest')
        win=min(len(yy)//2*2-1,61)
        if win>=7: yy=savgol_filter(yy,win,2,mode='interp')
        floor=np.full(W,np.nan); floor[seg]=yy
        n=max(8,len(seg)//6)
        for side in ('l','r'):
            cs=seg[:n] if side=='l' else seg[-n:]; ys=yy[:n] if side=='l' else yy[-n:]
            k,c=np.polyfit(cs,ys,1); k=float(np.clip(k,-0.15,0.15))
            xs=np.arange(0,lo) if side=='l' else np.arange(hi+1,W)
            ref_x=cs[0] if side=='l' else cs[-1]; ref_y=ys[0] if side=='l' else ys[-1]
            d=np.abs(xs-ref_x).astype(float)
            floor[xs]=ref_y+k*(xs-ref_x)-0.0*d
        _FLOOR[0]=floor; _SPAN[0]=(lo,hi)
        for x in range(W):
            m[max(0,int(round(floor[x]))+2):,x]=0
        # lateral limit: the sole can't stick out past the shoe's own convex outline (low band only)
        ys,xs=np.where(m>0)
        if len(ys):
            top,bot=ys.min(),ys.max()
            core=cv2.erode(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))
            core[int(top+0.55*(bot-top)):]=0
            pts=np.vstack([np.column_stack(np.where(core>0)[::-1]),np.column_stack(np.where(gum>0)[::-1])]).astype(np.int32)
            if len(pts)>10:
                hull=np.zeros_like(m); cv2.fillConvexPoly(hull,cv2.convexHull(pts),255)
                hull=cv2.dilate(hull,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
                band=int(0.14*(bot-top))
                low=(np.arange(H)[:,None] > (floor[None,:]-band))
                pass  # hull cut replaced by chroma GrabCut refine
    for x in np.where(m.any(0))[0]:
        ys=np.where(m[:,x])[0]; m[ys.min():ys.max()+1,x]=255
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    m=keep_largest(m)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    m=(cv2.GaussianBlur(m.astype(np.float32),(0,0),2.5)>127).astype(np.uint8)*255
    return m

def boosted(sm):
    lab=cv2.cvtColor(sm,cv2.COLOR_RGB2LAB).astype(np.float32)
    L=lab[...,0]; a=(lab[...,1]-128)*4+128; b=(lab[...,2]-128)*4+128
    return np.clip(np.dstack([L,a,b]),0,255).astype(np.uint8)

def refine(sm, raw, cl, floor):
    # second GrabCut on a chroma-boosted image: the cream sole separates from the neutral white table
    union=cv2.bitwise_or(raw,cl)
    m=np.full((H,W),cv2.GC_PR_BGD,np.uint8)
    m[cl>0]=cv2.GC_PR_FGD
    m[cv2.erode(cv2.bitwise_and(cl,raw),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))>0]=cv2.GC_FGD
    m[cv2.dilate(union,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31)))==0]=cv2.GC_BGD
    if floor is not None:
        below=np.arange(H)[:,None] > (floor[None,:]+3)
        m[below]=cv2.GC_BGD
    # shadows on the table: darker than the table and not cream-coloured -> background
    lab=cv2.cvtColor(sm,cv2.COLOR_RGB2LAB).astype(np.float32)
    d=lab-R_Slab
    db=cv2.GaussianBlur(d[...,2],(0,0),1.5)
    shadow=(d[...,0]<-5)&(db<1.0)&(np.abs(d[...,1])<5)&R_below
    core=cv2.erode(cl,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(21,21)))>0
    m[shadow & ~core]=cv2.GC_BGD
    table=(np.abs(d[...,0])<7)&(db<0.8)&(np.abs(d[...,1])<3)&R_below
    table=cv2.morphologyEx(table.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))>0
    m[table & ~core]=cv2.GC_BGD
    wall=(np.abs(d[...,0])<8)&(np.abs(d[...,1])<3)&(np.abs(d[...,2])<3)&~R_below
    wall=cv2.morphologyEx(wall.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))>0
    deep=cv2.erode(cl,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41)))>0
    m[wall & ~deep]=cv2.GC_BGD
    cv2.setRNGSeed(7)
    bgd=np.zeros((1,65)); fgd=np.zeros((1,65))
    cv2.grabCut(boosted(sm),m,None,bgd,fgd,4,cv2.GC_INIT_WITH_MASK)
    out=np.where((m==1)|(m==3),255,0).astype(np.uint8)
    # the refine may only give back sole pixels near the cleaned outline, never wall/table far away
    add=(out>0)&(cl==0)
    ys,xs=np.where(cl>0)
    lowok=np.ones((H,W),bool)
    if floor is not None and len(ys):
        lowok=np.arange(H)[:,None] > (floor[None,:]-0.42*(ys.max()-ys.min()))
    near=cv2.dilate(cl,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))>0
    out[add & ~(lowok & near)]=0
    # past the ends of the rubber outsole, the shoe stops where the cream sole stops
    if _SPAN[0] is not None:
        lo,hi=_SPAN[0]
        cream=(cv2.GaussianBlur(d[...,2],(0,0),2)>3)|(cv2.GaussianBlur(d[...,1],(0,0),2)>3)
        for xr in (np.arange(0,lo), np.arange(hi+1,W)):
            xs_=[]; ybs=[]
            for x in xr:
                col=np.where(out[:,x]>0)[0]
                if not len(col): continue
                c=np.where(cream[col,x])[0]
                xs_.append(x); ybs.append(col[c].max()+2 if len(c) else col.min()+(col.max()-col.min())//3)
            if len(ybs)>=3:
                ybs=np.array(ybs,float)
                ybs=maximum_filter1d(median_filter(ybs,9,mode='nearest'),5,mode='nearest')
                for x,yb in zip(xs_,ybs): out[int(yb)+1:,x]=0
    out=cv2.morphologyEx(out,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))
    out=keep_largest(out)
    # drop thin strands reaching away from the body (wall/table edge lines)
    thick=cv2.morphologyEx(out,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(21,21)))
    out=cv2.bitwise_and(out,cv2.dilate(thick,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(23,23))))
    out=keep_largest(out)
    # nothing of the shoe sticks out sideways past its sole (wall streaks beside the heel)
    ys,xs=np.where(out>0)
    if len(ys):
        lowrows=out[int(ys.min()+0.6*(ys.max()-ys.min())):]
        cols=np.where(lowrows.any(0))[0]
        if len(cols):
            out[:, :max(0,cols.min()-3)]=0; out[:, cols.max()+4:]=0
            out=keep_largest(out)
    # even out a wavy sole edge: fill small dents along the bottom only (never below the floor)
    ys,xs=np.where(out>0)
    if len(ys):
        closed=np.zeros_like(out)
        cs,_=cv2.findContours(out,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        cv2.fillConvexPoly(closed,cv2.convexHull(np.vstack(cs)),255)
        band=np.zeros_like(out); band[int(ys.min()+0.6*(ys.max()-ys.min())):]=255
        if floor is not None:
            band[np.arange(H)[:,None] > (floor[None,:]+3)]=0
        fill=cv2.bitwise_and(closed,band); fill[table]=0
        out=cv2.bitwise_or(out,fill)
        out=(cv2.GaussianBlur(out.astype(np.float32),(0,0),2.0)>127).astype(np.uint8)*255
    out=cv2.morphologyEx(out,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    out=(cv2.GaussianBlur(out.astype(np.float32),(0,0),2.5)>127).astype(np.uint8)*255
    return out

_FLOOR=[None]; _SPAN=[None]
def clean_and_refine(sm, raw):
    cl=clean_mask(sm, raw)
    return refine(sm, raw, cl, _FLOOR[0])

R.clean_mask=clean_and_refine
if __name__=='__main__':
    idx=[int(v) for v in sys.argv[1:]] or list(range(1,121))
    meta=[R.process(i) for i in idx]
    old={}
    try: old={d['i']:d for d in json.load(open('out/meta.json'))}
    except Exception: pass
    for d in meta: old[d['i']]=d
    json.dump(sorted(old.values(),key=lambda d:d['i']),open('out/meta.json','w'))
