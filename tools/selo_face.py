# Uso: python3 tools/selo_face.py entrada saida cx cy r_antigo r_novo angulo_aresta sx y_topo y_base inclinacao
# r_antigo=0: não apaga nada, só cola por cima (selo novo maior que o antigo)
# Ex. (Flip 3, img/c): 223.5 385.5 31 23.5 12.2 0.88 356 413 0.222
# Apaga o selo antigo (preenche a face da base com um gradiente plano) e cola um selo alinhado com a face.
# args: src dst cx cy r_old r_new ang sx  topy boty slope  (linhas da face: y = topy + slope*(x-cx), idem boty)
import sys, numpy as np, cv2
from PIL import Image, ImageDraw
src,dst=sys.argv[1:3]; cx,cy,ro,rn,ang,sx,ty,by,sl=map(float,sys.argv[3:12])
im=np.array(Image.open(src).convert('RGBA')).astype(float); h,w=im.shape[:2]
Y,X=np.mgrid[:h,:w]; top=ty+sl*(X-cx); bot=by+sl*(X-cx)
band=(Y>top+2.5)&(Y<bot+0.5)&(im[...,3]>200)
d=np.hypot(X-cx,Y-cy)
hole=band&(d<=ro)
ring=band&(d>ro+2)&(d<ro*2.2)
A=np.column_stack([X[ring],Y[ring],np.ones(ring.sum())])
rgb=im[...,:3].copy()
for ch in (range(3) if ro>0 else []):
    coef,*_=np.linalg.lstsq(A,im[...,ch][ring],rcond=None)
    rgb[...,ch][hole]=np.column_stack([X[hole],Y[hole],np.ones(hole.sum())])@coef
# leve grão para não ficar liso demais
if ro>0: rgb[hole]+=np.random.normal(0,1.2,(hole.sum(),3))
fe=np.clip((ro-d)/3,0,1)[...,None]*band[...,None]
rgb=im[...,:3]*(1-fe)+rgb*fe
L=Image.open(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','logo.png')).convert('RGBA'); S=360
B=Image.new('RGBA',(S,S),(0,0,0,0)); ImageDraw.Draw(B).ellipse((20,20,340,340),fill=(8,8,10,255)); B.alpha_composite(L); B=np.array(B)
k=rn/164.5; t=np.deg2rad(ang)
M=np.array([[sx*k*np.cos(t),0,0],[sx*k*np.sin(t),k,0]],float); M[:,2]=[cx,cy]-M[:,:2]@[180,180]
SS=4; big=cv2.warpAffine(B,M*SS,(w*SS,h*SS),flags=cv2.INTER_LINEAR,borderValue=(0,0,0,0))
bw=cv2.resize(big,(w,h),interpolation=cv2.INTER_AREA).astype(float); al=bw[...,3:]/255
out=rgb*(1-al)+bw[...,:3]*al
Image.fromarray(np.dstack([out,np.maximum(im[...,3],al[...,0]*255)]).clip(0,255).astype(np.uint8)).save(dst)
