#!/usr/bin/env python3
"""Imagens da tabela de preços e do catálogo para a app (Mais > Tabela e Catálogo).

Lê partilha/urls.json (links de exportação do Canva, um por página), descarrega as
páginas para partilha/tabela-NN.jpg e partilha/catalogo-NN.jpg, cria miniaturas em
partilha/mini/ e escreve partilha/manifest.json. Apaga as páginas a mais de uma
exportação anterior e, no fim, o próprio urls.json (os links expiram).

Também aceita uma pasta local com tabela-NN.jpg e catalogo-NN.jpg já descarregados:
  python3 tools/partilha.py <repo> --pasta <pasta> [--mes "Janeiro 2027"]

Formato do urls.json:
  {"tabela": ["https://...0001.jpg", ...], "catalogo": [...], "mes": "Janeiro 2027"}
"""
import hashlib, io, json, os, sys, time, urllib.request
from datetime import datetime, timezone
from PIL import Image

import glob
args = sys.argv[1:]
ROOT = args[0] if args and not args[0].startswith('--') else '.'
opt = {args[i][2:]: args[i + 1] for i in range(len(args) - 1) if args[i].startswith('--')}
DIR = os.path.join(ROOT, 'partilha')
MINI = os.path.join(DIR, 'mini')
os.makedirs(MINI, exist_ok=True)

if 'pasta' in opt:
    src = {k: sorted(glob.glob(os.path.join(opt['pasta'], f'{k}-*.jpg'))) for k in ('tabela', 'catalogo')}
    src['mes'] = opt.get('mes', '')
else:
    src = json.load(open(os.path.join(DIR, 'urls.json'), encoding='utf-8'))
old = {}
try:
    old = json.load(open(os.path.join(DIR, 'manifest.json'), encoding='utf-8'))
except Exception:
    pass

def get(url):
    if not url.startswith('http'):
        return open(url, 'rb').read()
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as e:
            if i == 3:
                raise
            time.sleep(3 * (i + 1))

NOMES = {'tabela': 'Tabela de preços', 'catalogo': 'Catálogo'}
man = {'atualizado': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
       'mes': src.get('mes') or old.get('mes') or '', 'grupos': []}
for key in ('tabela', 'catalogo'):
    urls = src.get(key)
    if not urls:  # grupo não exportado desta vez: mantém o anterior
        g = next((g for g in old.get('grupos', []) if g['id'] == key), None)
        if g:
            man['grupos'].append(g)
        continue
    pags = []
    for n, u in enumerate(urls, 1):
        data = get(u)
        im = Image.open(io.BytesIO(data)).convert('RGB')
        nome = f'{key}-{n:02d}.jpg'
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=86, optimize=True, progressive=True)
        open(os.path.join(DIR, nome), 'wb').write(buf.getvalue())
        th = im.copy()
        th.thumbnail((360, 640))
        th.save(os.path.join(MINI, nome), 'JPEG', quality=72, optimize=True)
        v = hashlib.sha1(buf.getvalue()).hexdigest()[:8]
        pags.append({'f': nome, 'v': v, 'w': im.width, 'h': im.height})
        print(key, n, im.size, len(buf.getvalue()) // 1024, 'KB')
    # apaga páginas a mais de uma exportação anterior
    n = len(urls) + 1
    while os.path.exists(os.path.join(DIR, f'{key}-{n:02d}.jpg')):
        for d in (DIR, MINI):
            p = os.path.join(d, f'{key}-{n:02d}.jpg')
            if os.path.exists(p):
                os.remove(p)
        n += 1
    man['grupos'].append({'id': key, 'nome': NOMES[key], 'paginas': pags})

json.dump(man, open(os.path.join(DIR, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if os.path.exists(os.path.join(DIR, 'urls.json')):
    os.remove(os.path.join(DIR, 'urls.json'))
print('manifest OK:', [(g['id'], len(g['paginas'])) for g in man['grupos']])
