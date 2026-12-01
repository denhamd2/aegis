"""Compare the head-and-hair outline of a reference photo and a render.

Both images are levelled on the eye line and scaled by the iris-centre
distance (IPD) from MediaPipe Face Mesh, then the outline against the
backdrop is read row by row: the hair's top above the eyes and its left,
right and total width every quarter IPD. Run in the MediaPipe environment
(see face_metrics.py):

    python hair_size.py <portrait.jpg> <render at its pose.png> [ref_mask.png ours_mask.png]

The backdrop colours are the 1 Dec portrait's grey and review_kenny.py's
world; rows below the jaw (> +1.0 IPD) include the jacket and shoulders.
"""
import sys,numpy as np
from PIL import Image
sys.path.insert(0,'tools/unreal/characters/kenny')
from face_metrics import landmarks
def profile(path,bg,tol,out=None):
    p,img=landmarks(path);e1,e2=p[468],p[473];ipd=np.linalg.norm(e2-e1);mid=(e1+e2)/2
    ang=np.degrees(np.arctan2(e2[1]-e1[1],e2[0]-e1[0]))
    im=Image.fromarray(img).rotate(ang,center=tuple(mid),resample=Image.BICUBIC,fillcolor=tuple(int(v) for v in bg))
    a=np.asarray(im).astype(float);fg=np.linalg.norm(a-np.array(bg),axis=2)>tol
    if out: Image.fromarray((fg*255).astype(np.uint8)).save(out)
    rows={}
    top=np.argmax(fg.any(axis=1))
    for dy in np.arange(-2.0,2.01,0.25):  # rows relative to eye line in IPD (negative = above)
        r=int(mid[1]+dy*ipd)
        if r<0 or r>=a.shape[0]: continue
        cols=np.flatnonzero(fg[r]);rows[dy]=None if len(cols)==0 else ((cols[0]-mid[0])/ipd,(cols[-1]-mid[0])/ipd)
    return (top-mid[1])/ipd,rows
ref_top,ref=profile(sys.argv[1],(106,98,97),26,sys.argv[3] if len(sys.argv)>3 else None)
our_top,our=profile(sys.argv[2],(9,9,11),18,sys.argv[4] if len(sys.argv)>4 else None)
print(f'hair top above eye line (IPD): ref {-ref_top:.2f}  ours {-our_top:.2f}')
print('row(IPD)  ref left/right/width      ours left/right/width')
for dy in ref:
    r=ref[dy];o=our.get(dy)
    f=lambda v:'   --' if v is None else f'{v[0]:+.2f} {v[1]:+.2f} {v[1]-v[0]:.2f}'
    print(f'{dy:+.2f}   {f(r):22s}   {f(o)}')
