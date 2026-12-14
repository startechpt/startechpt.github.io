"""Imagem de partilha do site (og.jpg): 7 consolas de formatos e preços diferentes.
Os ecrãs com personagens ou logótipos de jogos conhecidos são tapados com um ecrã neutro da Star Tech."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = '/home/claude/startechpt.github.io/'
H = R + 'img/hero/'
F = '/home/claude/og/node_modules/@fontsource/'
GOLD = (230, 197, 122)


def screen_art(w=640, h=400, bottom=False, pal=0):
    """Ecrã neutro: gradiente escuro, grelha de 'pixels' e o logótipo da Star Tech."""
    a = np.linspace(0, 1, w)[None, :, None]; b = np.linspace(0, 1, h)[:, None, None]
    P = [([24, 18, 52], [92, 52, 140], [196, 150, 70]), ([8, 30, 44], [20, 120, 140], [120, 220, 200]),
         ([40, 14, 20], [170, 60, 50], [240, 170, 80]), ([10, 20, 56], [40, 90, 200], [150, 120, 230])]
    c1, c2, c3 = (np.array(x) for x in P[pal % len(P)])
    img = c1 * (1 - a) * (1 - b) + c2 * a * (1 - b * .6) + c3 * (b * .55) * a
    im = Image.fromarray(np.clip(img, 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    s = 26 if not bottom else 34
    for x in range(0, w, s): d.line([(x, 0), (x, h)], fill=(255, 255, 255, 18), width=1)
    for y in range(0, h, s): d.line([(0, y), (w, y)], fill=(255, 255, 255, 18), width=1)
    im = Image.blend(im, Image.new('RGB', im.size, (20, 16, 40)), .25)
    if bottom:  # ecrã de baixo: "menu" de mosaicos
        ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        tw, th = w // 4, h // 3
        for i in range(3):
            for j in range(2):
                x0, y0 = 40 + i * (tw + 45), 55 + j * (th + 45)
                d.rounded_rectangle([x0, y0, x0 + tw, y0 + th], 18, fill=(255, 255, 255, 38), outline=GOLD + (200,), width=4)
        im = im.convert('RGBA'); im.alpha_composite(ov); return im.convert('RGB')
    lg = Image.open(R + 'logo.png').convert('RGBA'); L = int(h * .52); lg = lg.resize((L, L), Image.LANCZOS)
    im.paste(lg, ((w - L) // 2, int(h * .12)), lg)
    f = ImageFont.truetype(F + 'chakra-petch/files/chakra-petch-latin-700-normal.woff', int(h * .1))
    d = ImageDraw.Draw(im); t = 'STAR TECH'; tw = d.textlength(t, font=f)
    d.text(((w - tw) / 2, int(h * .7)), t, font=f, fill=(255, 255, 255))
    return im


def coeffs(dst, src):
    """Coeficientes de PERSPECTIVE do PIL: para cada ponto de saída (dst) dá o ponto de entrada (src)."""
    A = []; B = []
    for (x, y), (u, v) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; B += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def patch(im, quad, bottom=False, pal=0):
    """Põe o ecrã neutro no quadrilátero (TL, TR, BR, BL) da foto."""
    art = screen_art(640, 400 if not bottom else 420, bottom, pal)
    w, h = art.size
    warped = art.transform(im.size, Image.PERSPECTIVE, coeffs(quad, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).polygon(quad, fill=255)
    out = im.copy(); out.paste(warped, (0, 0), m); return out


def sc(pts, r): return [(x / r, y / r) for x, y in pts]


def load(f, quads=(), pal=0):
    im = Image.open(H + f).convert('RGBA')
    for q, bottom in quads: im = patch(im, q, bottom, pal)
    return im.crop(im.getbbox())


# ecrãs medidos nas fotos (coordenadas na versão a 900 px de largura)
thor = load('thor-preto.webp', [(sc([(268, 40), (828, 150), (772, 468), (168, 350)], 900 / 412), False),
                                (sc([(292, 455), (650, 522), (588, 758), (172, 690)], 900 / 412), True)], pal=0)
duo = load('rp-duo-azul-gelo.webp', [(sc([(60, 256), (514, 40), (594, 300), (148, 550)], 900 / 402), False),
                                     (sc([(270, 600), (600, 432), (808, 600), (470, 795)], 900 / 402), True)], pal=1)
r40h = load('rg40xx-h-azul.webp', [(sc([(205, 38), (695, 38), (695, 400), (205, 400)], 1.5), False)], pal=2)
r40v = load('rg40xx-v-branco.webp', [(sc([(30, 25), (865, 25), (865, 655), (30, 655)], 900 / 264), False)], pal=3)
rp6 = load('rp6-roxo.webp'); portal = load('odin3-portal-branco.webp'); r36 = load('r36s-amarelo.webp')
for n, im in [('thor', thor), ('duo', duo), ('r40h', r40h), ('r40v', r40v)]:
    im.save(f'/home/claude/og/p-{n}.png')

W, Hh = 1200, 630
bg = Image.new('RGB', (W, Hh), (11, 10, 12))
glow = Image.new('L', (W, Hh), 0); ImageDraw.Draw(glow).ellipse((560, 40, 1280, 660), fill=150)
glow = glow.filter(ImageFilter.GaussianBlur(120)); bg.paste(Image.new('RGB', (W, Hh), (122, 92, 38)), (0, 0), glow)


def fit(im, h): r = h / im.height; return im.resize((int(im.width * r), h), Image.LANCZOS)


def put(im, h, x, y):
    im = fit(im, h); a = im.split()[3].point(lambda v: v * .75)
    s = Image.new('RGBA', (im.width + 80, im.height + 80), (0, 0, 0, 0)); s.paste((0, 0, 0, 255), (40, 58), a)
    s = s.filter(ImageFilter.GaussianBlur(16)); bg.paste(s, (x - 40, y - 40), s); bg.paste(im, (x, y), im)


# de trás para a frente
put(portal, 92, 640, 54)     # Odin 3 Portal (horizontal grande)
put(rp6, 104, 930, 46)       # Retroid Pocket 6
put(r40h, 104, 600, 196)     # RG40XX H
put(r40v, 196, 1046, 186)    # RG40XX V
put(thor, 230, 790, 168)     # AYN Thor (dois ecrãs)
put(duo, 196, 600, 336)      # Retroid Pocket Duo
put(r36, 196, 1000, 404)     # R36S (budget)

d = ImageDraw.Draw(bg)
logo = Image.open(R + 'logo.png').convert('RGBA').resize((92, 92), Image.LANCZOS); bg.paste(logo, (64, 56), logo)
fb = ImageFont.truetype(F + 'chakra-petch/files/chakra-petch-latin-700-normal.woff', 34); d.text((172, 80), 'STAR TECH', font=fb, fill=(255, 255, 255))
fe = ImageFont.truetype(F + 'inter/files/inter-latin-600-normal.woff', 22); d.text((174, 120), 'FARO · PORTUGAL', font=fe, fill=GOLD)
fh = ImageFont.truetype(F + 'chakra-petch/files/chakra-petch-latin-700-normal.woff', 64)
d.text((64, 214), 'Consolas retro', font=fh, fill=(255, 255, 255)); d.text((64, 286), 'prontas a jogar.', font=fh, fill=GOLD)
fs = ImageFont.truetype(F + 'inter/files/inter-latin-500-normal.woff', 24)
for i, t in enumerate(['Sistema, emuladores e jogos instalados', 'MicroSD Kioxia · Samsung Evo Plus', 'Vê a lista de jogos antes de comprar']):
    y = 400 + i * 40 + 6; d.line([(68, y + 9), (75, y + 16), (88, y + 1)], fill=GOLD, width=4, joint='curve')
    d.text((96, 400 + i * 40), t, font=fs, fill=(214, 208, 200))
d.text((66, 548), 'startechpt.github.io', font=fe, fill=(150, 144, 136))
bg.save(R + 'og.jpg', quality=86)
print('ok')
