#!/usr/bin/env python3
"""Verifica se uma foto recortada (img/c/*.webp) está direita antes de publicar.

Mede, a partir da máscara alfa:
  - inclinação da aresta de baixo (base/expositor): deve ser ~0°
  - simetria esquerda/direita (IoU da máscara com o seu espelho)
    para fotos de frente deve ser alta; para 3/4 serve só de aviso.
  - rotação dominante das linhas retas do objeto (Hough), deve ser ~0°.

Uso: python3 tools/check_straight.py img/c/rg-ds-plus-preto.webp [...] [--frente]
Sai com código 1 se alguma imagem falhar.
"""
import sys, numpy as np, cv2

def check(path, frente):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    a = im[:, :, 3] > 40
    ys, xs = np.nonzero(a)
    x0, x1 = xs.min(), xs.max()
    w = x1 - x0
    # aresta de baixo no miolo (20%..80% da largura)
    cols = range(x0 + int(w * .2), x0 + int(w * .8))
    bx, by = [], []
    for x in cols:
        c = np.nonzero(a[:, x])[0]
        if len(c): bx.append(x); by.append(c.max())
    k = np.polyfit(bx, by, 1)[0]
    tilt = np.degrees(np.arctan(k))
    # simetria
    crop = a[:, x0:x1 + 1]
    sym = (crop & crop[:, ::-1]).sum() / max(1, (crop | crop[:, ::-1]).sum())
    # linhas quase horizontais dentro do objeto
    g = cv2.cvtColor(im[:, :, :3], cv2.COLOR_BGR2GRAY)
    e = cv2.Canny(g, 60, 160) & (a.astype(np.uint8) * 255)
    L = cv2.HoughLinesP(e, 1, np.pi / 720, 60, minLineLength=w // 5, maxLineGap=6)
    angs = []
    if L is not None:
        for x_1, y_1, x_2, y_2 in L.reshape(-1, 4):
            ang = np.degrees(np.arctan2(y_2 - y_1, x_2 - x_1))
            if abs(ang) < 15: angs.append(ang)
    rot = float(np.median(angs)) if angs else 0.0
    ok = abs(tilt) <= 1.5 and abs(rot) <= 1.5 and (not frente or sym >= .90)
    print(f"{'OK ' if ok else 'FALHA'} {path}: base {tilt:+.1f}°, linhas {rot:+.1f}° ({len(angs)}), simetria {sym:.2f}")
    return ok

if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    frente = '--frente' in sys.argv
    res = [check(p, frente) for p in args]
    sys.exit(0 if all(res) else 1)
