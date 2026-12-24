"""Recorta o fundo branco de fotos de produto (ex.: Nano Banana) e grava img/c (640x440) e img/hero (600 largura).
Uso: python3 tools/cutout.py <consola-id> <cor-ficheiro>=<imagem.png> [...]"""
import sys,numpy as np,cv2
from scipy import ndimage
from PIL import Image
def cut(path):
    a=np.array(Image.open(path).convert('RGB')).astype(int)
    mx=a.max(-1);mn=a.min(-1);g=cv2.cvtColor(a.astype(np.uint8),cv2.COLOR_RGB2GRAY)
    e=cv2.dilate(cv2.Canny(cv2.GaussianBlur(g,(3,3),0),18,45),np.ones((3,3),np.uint8))
    bg=(mn>165)&(mx-mn<16)&(e==0)
    lab,n=ndimage.label(bg);edge=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
    m=ndimage.binary_fill_holes(~np.isin(lab,list(edge)));m=ndimage.binary_opening(m,iterations=2)
    lab2,n2=ndimage.label(m);sz=ndimage.sum(m,lab2,range(1,n2+1));m=ndimage.binary_erosion(lab2==(np.argmax(sz)+1),iterations=1)
    al=cv2.GaussianBlur((m*255).astype(np.uint8),(3,3),0)
    rgba=np.dstack([a.astype(np.uint8),al]);ys,xs=np.where(al>20)
    return Image.fromarray(rgba[ys.min():ys.max()+1,xs.min():xs.max()+1],'RGBA')
if __name__=='__main__':
    cid=sys.argv[1]
    for arg in sys.argv[2:]:
        cor,p=arg.split('=',1);im=cut(p)
        t=im.copy();t.thumbnail((620,420),Image.LANCZOS);cv=Image.new('RGBA',(640,440),(0,0,0,0));cv.paste(t,((640-t.width)//2,(440-t.height)//2),t);cv.save(f'img/c/{cid}-{cor}.webp',quality=90)
        t=im.copy();t.thumbnail((600,400),Image.LANCZOS);t.save(f'img/hero/{cid}-{cor}.webp',quality=90);print('ok',cid,cor)
