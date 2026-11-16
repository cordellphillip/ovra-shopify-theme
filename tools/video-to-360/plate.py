import numpy as np, cv2
from PIL import Image
V=np.memmap('h12.rgb',np.uint8,'r').reshape(-1,700,1080,3)
N=len(V)
G=np.array([cv2.GaussianBlur(cv2.cvtColor(np.ascontiguousarray(f),cv2.COLOR_RGB2GRAY),(5,5),0) for f in V]).astype(np.int16)
masks=np.zeros((N,700,1080),bool)
for i in range(N):
    a=G[max(0,i-3)]; b=G[min(N-1,i+3)]
    d=(np.abs(G[i]-a)>6)|(np.abs(G[i]-b)>6)
    d=d.astype(np.uint8)*255
    d=cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    d=cv2.dilate(d,np.ones((61,61),np.uint8))
    masks[i]=d>0
np.save('motion_masks.npy',np.packbits(masks,axis=-1))
cnt=(~masks).sum(0)
print('min uncovered frames per pixel',cnt.min(),'pct pixels with <5:',(cnt<5).mean())
# plate: median over uncovered frames per pixel (chunked)
plate=np.zeros((700,1080,3),np.uint8)
for y0 in range(0,700,50):
    sl=V[:,y0:y0+50].astype(np.float32)
    m=masks[:,y0:y0+50]
    sl[m]=np.nan
    plate[y0:y0+50]=np.nan_to_num(np.nanmedian(sl,axis=0),nan=0).astype(np.uint8)
Image.fromarray(plate).save('plate.png')
Image.fromarray(((cnt<5)*255).astype(np.uint8)).save('plate_holes.png')
