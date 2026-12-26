#!/usr/bin/env python3
"""Gera a versão .avif (metade do peso) de cada .webp em img/c e img/hero.
Uso: python3 tools/avif.py            (só os que faltam ou estão desatualizados)
     python3 tools/avif.py ficheiro.webp …"""
import sys, os, glob
from PIL import Image
def conv(w):
    a = w[:-5] + '.avif'
    if os.path.exists(a) and os.path.getmtime(a) >= os.path.getmtime(w) and len(sys.argv) == 1: return 0
    Image.open(w).save(a, 'AVIF', quality=60, speed=6)
    return 1
fs = sys.argv[1:] or glob.glob('img/c/*.webp') + glob.glob('img/hero/*.webp')
print(sum(conv(f) for f in fs), 'avif gerados')
