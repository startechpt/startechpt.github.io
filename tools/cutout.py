"""Recorta o fundo branco de fotos de produto (ex.: Nano Banana) e grava img/c (640x440) e img/hero (600 largura).
Uso: python3 tools/cutout.py <consola-id> <cor-ficheiro>=<imagem.png> [...]"""
import sys,numpy as np,cv2
from scipy import ndimage
from PIL import Image
def cut_key(a):
    """Fundo liso (ex.: cinzento #808080 pedido ao Gemini): recorte pela distância à cor do fundo."""
    b=np.concatenate([a[:8].reshape(-1,3),a[-8:].reshape(-1,3),a[:,:8].reshape(-1,3),a[:,-8:].reshape(-1,3)])
    bg=np.median(b,0);d=np.sqrt(((a-bg)**2).sum(-1))
    m=d>22;m=ndimage.binary_fill_holes(m);m=ndimage.binary_opening(m,iterations=2)
    lab,n=ndimage.label(m);sz=ndimage.sum(m,lab,range(1,n+1));m=lab==(np.argmax(sz)+1)
    soft=np.clip((d-14)/16,0,1);al=(np.where(ndimage.binary_erosion(m,iterations=2),1,soft*m)*255).astype(np.uint8)
    al=cv2.GaussianBlur(al,(3,3),0);ys,xs=np.where(al>20)
    rgba=np.dstack([a.astype(np.uint8),al]);return Image.fromarray(rgba[ys.min():ys.max()+1,xs.min():xs.max()+1],'RGBA')
def cut(path):
    a=np.array(Image.open(path).convert('RGB')).astype(int)
    edge=np.concatenate([a[:8].reshape(-1,3),a[:,:8].reshape(-1,3),a[:,-8:].reshape(-1,3)])
    if np.median(edge.min(-1))<170: return cut_key(a)
    mx=a.max(-1);mn=a.min(-1);g=cv2.cvtColor(a.astype(np.uint8),cv2.COLOR_RGB2GRAY)
    e=cv2.dilate(cv2.Canny(cv2.GaussianBlur(g,(3,3),0),18,45),np.ones((3,3),np.uint8))
    bg=(mn>165)&(mx-mn<16)&(e==0)
    lab,n=ndimage.label(bg);edge=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
    m=ndimage.binary_fill_holes(~np.isin(lab,list(edge)));m=ndimage.binary_opening(m,iterations=2)
    lab2,n2=ndimage.label(m);sz=ndimage.sum(m,lab2,range(1,n2+1));m=ndimage.binary_erosion(lab2==(np.argmax(sz)+1),iterations=1)
    al=cv2.GaussianBlur((m*255).astype(np.uint8),(3,3),0)
    rgba=np.dstack([a.astype(np.uint8),al]);ys,xs=np.where(al>20)
    return Image.fromarray(rgba[ys.min():ys.max()+1,xs.min():xs.max()+1],'RGBA')
def cut_ai(path):
    """Recorte com IA (rembg isnet-general-use): o melhor para fundos brancos e sombras."""
    from rembg import remove,new_session
    global _S
    try: _S
    except NameError: _S=new_session('isnet-general-use')
    o=remove(Image.open(path).convert('RGB'),session=_S);a=np.array(o)
    a[...,3]=np.where(a[...,3]<40,0,a[...,3])  # o rembg deixa um véu quase invisível na imagem toda: sem isto o recorte fica pequeno
    # buracos fechados dentro do objeto que NÃO são da cor do fundo (ex.: céu claro num ecrã) voltam a ficar opacos
    src=np.array(Image.open(path).convert('RGB')).astype(int)
    brd=np.concatenate([src[:6].reshape(-1,3),src[-6:].reshape(-1,3),src[:,:6].reshape(-1,3),src[:,-6:].reshape(-1,3)]);bg=np.median(brd,0)
    solid=a[...,3]>0;holes=ndimage.binary_fill_holes(solid)&~solid
    lab,n=ndimage.label(holes)
    for i in range(1,n+1):
        r=lab==i
        if r.sum()<30: a[...,3][r]=255;a[...,:3][r]=src[r];continue
        d=np.sqrt(((src[r]-bg)**2).sum(-1))
        if np.median(d)>30: a[...,3][r]=255;a[...,:3][r]=src[r];print('  buraco preenchido:',int(r.sum()),'px')
    # zonas meio transparentes no interior (botões brancos, plástico transparente) que não são da cor do fundo ficam opacas
    inner=ndimage.binary_erosion(ndimage.binary_fill_holes(a[...,3]>40),iterations=3)
    dd=np.sqrt(((src-bg)**2).sum(-1))
    fix=inner&(a[...,3]<250)&(dd>30)
    if fix.sum(): a[...,3][fix]=255;a[...,:3][fix]=src[fix];print('  interior opaco:',int(fix.sum()),'px')
    # o rembg às vezes clareia zonas do interior (manchas claras na base branca da RG557): nas zonas opacas usar sempre a cor original
    op=a[...,3]>=200;a[...,:3][op]=src[op]
    ys,xs=np.where(a[...,3]>0);return Image.fromarray(a).crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
if __name__=='__main__':
    cid=sys.argv[1]
    for arg in sys.argv[2:]:
        cor,p=arg.split('=',1);im=cut_ai(p)
        t=im.copy();t.thumbnail((630,430),Image.LANCZOS);cv=Image.new('RGBA',(640,440),(0,0,0,0));cv.paste(t,((640-t.width)//2,(440-t.height)//2),t);cv.save(f'img/c/{cid}-{cor}.webp',quality=90);cv.save(f'img/c/{cid}-{cor}.avif','AVIF',quality=60,speed=6)
        t=im.copy();t.thumbnail((600,420),Image.LANCZOS);t.save(f'img/hero/{cid}-{cor}.webp',quality=90);t.save(f'img/hero/{cid}-{cor}.avif','AVIF',quality=60,speed=6);print('ok',cid,cor)
