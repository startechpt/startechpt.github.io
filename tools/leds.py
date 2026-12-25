"""Gera máscaras dos anéis LED (img/led/c|hero/<nome>.webp) para a animação de cor ao passar o rato.
Uso: python3 tools/leds.py <nome-ficheiro-sem-ext> ... (ex.: odin3-preto)"""
import sys,os,numpy as np,cv2
from PIL import Image
from scipy import ndimage
# consolas com anéis LED: zona do ecrã a excluir (fração da largura) e fração de altura a partir da qual procurar
CFG={'odin2-portal':((0.21,0.79),0,0),'odin3':((0.20,0.78),0,0.48),'odin3-portal':((0.14,0.82),0,0.45,0.9,(80,160)),'rp6':((0.24,0.78),0,0.36),'thor':((0.33,0.71),0.40,0.555,0.68,(85,165)),'rp-flip2':((0.38,0.62),0.45,0,0.82,(80,175)),'rp-nova':((0.28,0.73),0.40,0,0.80,(85,130)),'trimui-smart-pro':((0.24,0.76),0.30,0,0.80,(80,130))}
def mask(a,xf,ymin,abxy=0,bot=0.9,hues=None):
    rgb=a[...,:3];A=a[...,3];hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV).astype(int);s,v=hsv[...,1],hsv[...,2]
    ys,xs=np.where(A>200);x0,x1=xs.min(),xs.max();y0,y1=ys.min(),ys.max();W=x1-x0;H=y1-y0
    m=(s>60)&(v>110)&(A>220)
    if hues: m&=(hsv[...,0]>=hues[0])&(hsv[...,0]<=hues[1])
    # carcaça colorida/translúcida: o LED tem de ser bem mais brilhante do que a cor dominante da consola
    body=(A>220);hb=np.median(v[body&(s>60)]) if (body&(s>60)).sum()>0.15*body.sum() else None
    if hb is not None: m&=v>max(hb+45,185)
    m[:,int(x0+W*xf[0]):int(x0+W*xf[1])]=False;m[:int(y0+H*ymin)]=False
    # botões ABXY (em cima à direita) e base/pedestal (em baixo) ficam de fora
    if abxy: m[:int(y0+H*abxy),int(x0+W*xf[1]):]=False
    if ymin: m[int(y0+H*bot):]=False
    lab,n=ndimage.label(ndimage.binary_dilation(m,iterations=2));keep=np.zeros_like(m)
    for i,sl in enumerate(ndimage.find_objects(lab)):
        c=(lab[sl]==i+1)&m[sl];px=c.sum();h,w=c.shape
        if px<10 or h<5 or w<4: continue
        if px/(h*w)<0.5 and h<0.35*H and w<0.3*W: keep[sl]|=c
    return ndimage.binary_dilation(keep,iterations=2)&(A>200)
def ring_fill(a,m):
    """Completa cada anel: ajusta uma elipse ao arco detetado e preenche a coroa inteira."""
    A=a[...,3];lab,n=ndimage.label(ndimage.binary_dilation(m,iterations=4));out=np.zeros_like(m);H,W=m.shape
    for i in range(1,n+1):
        ys,xs=np.where((lab==i)&m)
        if len(xs)<20: continue
        (cx,cy),(w,h),ang=cv2.fitEllipse(np.c_[xs,ys].astype(np.float32))
        r=max(w,h)/2
        if r>0.12*W: (cx,cy),r=cv2.minEnclosingCircle(np.c_[xs,ys].astype(np.float32))
        yy,xx=np.ogrid[:H,:W];d=np.sqrt((xx-cx)**2+(yy-cy)**2)
        out|=(d>r*0.70)&(d<r*1.06)&(A>200)
    return out
RING={'odin3-portal'}
def run(name):
    cid=next((k for k in sorted(CFG,key=len,reverse=True) if name.startswith(k+'-')),None)
    if not cid: return None
    xf,ymin,abxy,*rest=CFG[cid];bot=rest[0] if rest else 0.9;hues=rest[1] if len(rest)>1 else None;out=[]
    for d in('c','hero'):
        p=f'img/{d}/{name}.webp'
        if not os.path.exists(p): continue
        a=np.array(Image.open(p).convert('RGBA'));m=mask(a,xf,ymin,abxy,bot,hues)
        if cid in RING: m=ring_fill(a,m)
        al=cv2.GaussianBlur((m*255).astype(np.uint8),(3,3),0);ov=a.copy();ov[...,3]=np.minimum(al,a[...,3])
        os.makedirs(f'img/led/{d}',exist_ok=True);Image.fromarray(ov).save(f'img/led/{d}/{name}.webp',quality=90,method=6);out.append(int(m.sum()))
    return out
if __name__=='__main__':
    for n in sys.argv[1:]:
        r=run(n)
        if r is not None: print(n,r)
