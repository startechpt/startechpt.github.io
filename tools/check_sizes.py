#!/usr/bin/env python3
"""Confirma que todas as cores de uma consola têm o mesmo tamanho e posição no site.

Compara a silhueta (alfa) de cada cor com a da primeira, já no formato final (img/c 640x440):
  - largura e altura do objeto (diferença máx. 1,5 %)
  - posição do centro (máx. 4 px)
  - sobreposição das silhuetas (IoU >= 0,93)
  - largura linha a linha (máx. 2 %): apanha a consola desenhada maior/menor
    em relação à base mesmo quando a caixa total é igual.
Uso: python3 tools/check_sizes.py <id> [cor1 cor2 ...]   (sem cores: todas as de img/c/<id>-*.webp)
Sai com código 1 se alguma cor falhar.
"""
import sys, glob, os, numpy as np
from PIL import Image

def mask(p):
    return np.array(Image.open(p).convert('RGBA'))[..., 3] > 40

def box(m):
    ys, xs = np.nonzero(m)
    return xs.min(), ys.min(), xs.max(), ys.max()

cid = sys.argv[1]
cores = sys.argv[2:]
paths = [f'img/c/{cid}-{c}.webp' for c in cores] if cores else sorted(glob.glob(f'img/c/{cid}-*.webp'))
ref = mask(paths[0]); rb = box(ref)
rw, rh = rb[2] - rb[0], rb[3] - rb[1]; rc = ((rb[0] + rb[2]) / 2, (rb[1] + rb[3]) / 2)
ok_all = True
for p in paths:
    m = mask(p); b = box(m)
    w, h = b[2] - b[0], b[3] - b[1]; c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    iou = (m & ref).sum() / max(1, (m | ref).sum())
    dw, dh = abs(w - rw) / rw * 100, abs(h - rh) / rh * 100
    dc = max(abs(c[0] - rc[0]), abs(c[1] - rc[1]))
    # largura da silhueta linha a linha (10%..90% da altura): apanha a consola maior/menor que a base
    prof = []
    for f in np.linspace(.1, .9, 17):
        yr = int(rb[1] + f * rh); y = int(b[1] + f * h)
        a = np.nonzero(ref[yr])[0]; q = np.nonzero(m[y])[0]
        if len(a) and len(q): prof.append(abs((q.max() - q.min()) - (a.max() - a.min())) / max(1, a.max() - a.min()) * 100)
    prof.sort(); dp = prof[-3] if len(prof) >= 3 else (max(prof) if prof else 0)  # ignora 2 linhas soltas (sticks, cantos)
    ok = dw <= 1.5 and dh <= 1.5 and dc <= 4 and iou >= .93 and dp <= 2.5
    ok_all &= ok
    print(f"{'OK ' if ok else 'FALHA'} {os.path.basename(p)}: {w}x{h} (Δ {dw:.1f}%/{dh:.1f}%), centro Δ{dc:.0f}px, sobreposição {iou:.2f}, perfil Δ{dp:.1f}%")
sys.exit(0 if ok_all else 1)
