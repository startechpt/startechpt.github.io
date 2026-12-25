"""Substitui o selo redondo gerado pelo Nano Banana pelo logótipo real da Star Tech (texto sempre certo).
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
def paste(inp,out,logo='/home/claude/nb/logo-ref.png',pos=None):
    """pos=(x,y,r) força a posição do selo (usar a das outras cores da mesma consola)."""
    im=Image.open(inp).convert('RGB');a=np.array(im);b=(1,)+tuple(pos) if pos else find_badge(a)
    if not b or b[0]<0.04: print('selo não encontrado',b);return False
    _,x,y,r=b;L=Image.open(logo).convert('RGB');la=np.array(L)
    # recortar o disco do logótipo (círculo dourado)
    lx,ly,lr=208,218,178  # disco do logo-ref.png (aro dourado exterior)
    s=r/lr;L2=L.resize((int(L.width*s),int(L.height*s)),Image.LANCZOS)
    ox,oy=int(x-lx*s),int(y-ly*s);R=int(r*1.04)
    mask=Image.new('L',im.size,0);ImageDraw.Draw(mask).ellipse((x-R,y-R,x+R,y+R),255);mask=mask.filter(ImageFilter.GaussianBlur(1.2))
    layer=im.copy();layer.paste(L2,(ox,oy));im=Image.composite(layer,im,mask);im.save(out);print('selo',int(x),int(y),int(r),'score',round(b[0],2));return True
if __name__=='__main__':
    A=sys.argv[1:]
    if len(A)>=5: paste(A[0],A[1],pos=tuple(float(v) for v in A[2:5]))
    else: paste(*A)
