"""Só usar quando o texto do selo gerado vier ERRADO (confirmar primeiro com zoom). Substitui o selo redondo gerado pelo Nano Banana pelo logótipo real da Star Tech (texto sempre certo).
Uso: python3 tools/badge.py <entrada.png> <saida.png> [x y r]   (x y r = posição do selo, se a deteção falhar)"""
import sys,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFilter
def find_badge(a):
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY);H,W=g.shape
    hsv=cv2.cvtColor(a,cv2.COLOR_RGB2HSV)
    gold=((hsv[...,0]>10)&(hsv[...,0]<32)&(hsv[...,1]>70)&(hsv[...,2]>110)).astype(np.uint8)
    best=None
    for c in cv2.HoughCircles(cv2.medianBlur(g,5),cv2.HOUGH_GRADIENT,1.2,30,param1=90,param2=28,minRadius=int(H*.03),maxRadius=int(H*.06))[0] if True else []:
        x,y,r=c;m=np.zeros_like(g);cv2.circle(m,(int(x),int(y)),int(r),1,max(2,int(r*.12)))
        ring=gold[m>0].mean();inner=np.zeros_like(g);cv2.circle(inner,(int(x),int(y)),int(r*.7),1,-1);dark=(g[inner>0]<60).mean()
        sc=ring*dark
        if best is None or sc>best[0]: best=(sc,x,y,r)
    return best
def fit_ellipse(a,x,y,r):
    """Ajusta uma elipse ao aro dourado do selo (perspetiva da face)."""
    H,W=a.shape[:2];R=int(r*1.6);x0,y0=max(0,int(x-R)),max(0,int(y-R));x1,y1=min(W,int(x+R)),min(H,int(y+R))
    hsv=cv2.cvtColor(a[y0:y1,x0:x1],cv2.COLOR_RGB2HSV)
    gold=((hsv[...,0]>8)&(hsv[...,0]<35)&(hsv[...,1]>50)&(hsv[...,2]>90)).astype(np.uint8)
    gold=cv2.morphologyEx(gold,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    cs,_=cv2.findContours(gold,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    cs=[c for c in cs if len(c)>=20]
    if not cs: return None
    pts=np.vstack(cs);hull=cv2.convexHull(pts)
    if len(hull)<5: return None
    (cx,cy),(w,h),ang=cv2.fitEllipse(hull)
    if w<h: w,h,ang=h,w,ang+90
    while ang>90: ang-=180
    while ang<-90: ang+=180
    if max(w,h)>2.6*r or min(w,h)<0.8*r: return None
    if abs(ang)>15:  # selo quase redondo: o ângulo não é fiável; usar a caixa (sem rodar o texto)
        bx,by,bw,bh=cv2.boundingRect(hull);return bx+bw/2+x0,by+bh/2+y0,bw/2,bh/2,0.0
    return cx+x0,cy+y0,w/2,h/2,ang
def paste(inp,out,logo='/home/claude/nb/logo-ref.png',pos=None):
    """pos=(x,y,r) força a posição do selo (usar a das outras cores da mesma consola)."""
    im=Image.open(inp).convert('RGB');a=np.array(im);b=(1,)+tuple(pos) if pos else find_badge(a)
    if not b or b[0]<0.04: print('selo não encontrado',b);return False
    _,x,y,r=b;L=np.array(Image.open(logo).convert('RGB'));lx,ly,lr=208,218,178
    e=fit_ellipse(a,x,y,r)
    if e is None: e=(x,y,r,r,0.0)
    cx,cy,sa,sb,ang=e;t=np.deg2rad(ang)
    Rm=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]);Sm=np.diag([sa/lr,sb/lr]);A=Rm@Sm
    M=np.hstack([A,(np.array([cx,cy])-A@np.array([lx,ly]))[:,None]])
    H,W=a.shape[:2];warp=cv2.warpAffine(L,M,(W,H),flags=cv2.INTER_LANCZOS4)
    mask=np.zeros((H,W),np.uint8);cv2.ellipse(mask,(int(round(cx)),int(round(cy))),(int(sa*1.03),int(sb*1.03)),ang,0,360,255,-1)
    mask=cv2.GaussianBlur(mask,(3,3),0).astype(float)/255
    o=(a*(1-mask[...,None])+warp*mask[...,None]).astype(np.uint8);Image.fromarray(o).save(out)
    print('selo',int(cx),int(cy),'eixos',int(sa),int(sb),'ângulo',round(ang,1));return True
if __name__=='__main__':
    A=sys.argv[1:]
    if len(A)>=5: paste(A[0],A[1],pos=tuple(float(v) for v in A[2:5]))
    else: paste(*A)
