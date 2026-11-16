import numpy as np, cv2, glob
from PIL import Image
fs=sorted(glob.glob('final/spin-*.webp')); N=len(fs)
F=[np.asarray(Image.open(f).convert('RGBA')).copy() for f in fs]
A=[(f[...,3]>128).astype(np.uint8) for f in F]
K=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19))
D=[cv2.dilate(a,K) for a in A]
removed=[]
for t in range(N):
    votes=sum(D[(t+o)%N] for o in (-2,-1,1,2))
    keep=(votes>=2).astype(np.uint8)
    # never cut into the solid body: protect the eroded core of this frame
    core=cv2.erode(A[t],cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))
    keep=np.maximum(keep,core)
    soft=cv2.GaussianBlur(keep.astype(np.float32),(0,0),1.2)
    a=F[t][...,3].astype(np.float32)/255
    na=np.minimum(a,np.clip(soft*1.5,0,1))
    removed.append(int(((a>0.5)&(na<0.5)).sum()))
    F[t][...,3]=(na*255).astype(np.uint8)
for f,img in zip(fs,F): Image.fromarray(img).save(f,quality=88,method=6)
print('pixels trimmed per frame: max',max(removed),'median',int(np.median(removed)),'frames touched',sum(r>50 for r in removed))
