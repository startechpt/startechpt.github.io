#!/usr/bin/env python3
"""Gera as listas de jogos do site (data/l/*.json) e os totais em data/catalogo.json
a partir dos Excel "Gamelist - <cartão> - <data>.xlsx" que o PC do Dário cria todos
os dias no Google Drive (O meu disco/StarTech/Listas/<cartão>/).

Uso: python3 tools/build_lists.py <pasta Listas> [<raiz do repositório>]

- Usa sempre o Excel mais recente de cada pasta.
- Mantém as capas, notas e descrições que o site já tinha (procura cada jogo pelo
  nome em todas as listas do site); os jogos novos ficam sem capa.
- Atualiza em catalogo.json: lists[*] (n, jogos, plats, livre) e o campo "jogos"
  de cada consola Linux (arredondado às centenas, é o número que aparece no Canva).
- Imprime um resumo das diferenças (para a tarefa diária e para o Canva).
"""
import glob, json, os, re, sys, unicodedata
import openpyxl

LISTAS = sys.argv[1]
R = (sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'

# lista do site -> pasta do cartão no Drive
CARDS = {
    # 07/12/2026: pastas renomeadas no PC ("Consola - Sistema - Capacidade"); uma só Knulli Library para Anbernic XX, TrimUI Brick e Smart Pro
    'r36s-64': 'R36S-R36H - ArkOS - 64GB', 'r36s-128': 'R36S-R36H - ArkOS - 128GB',
    'anb-stock-64': 'Anbernic XX - Stock - 64GB', 'anb-stock-128': 'Anbernic XX - Stock - 128GB',
    'anb-knulli-64': 'Knulli Library - 64GB', 'anb-knulli-128': 'Knulli Library - 128GB',
    'rgds-64': 'Anbernic RG DS Plus - 64GB', 'rgds-128': 'Anbernic RG DS Plus - 128GB',
    'miyoo-64': 'Miyoo Mini Plus - Onion - 64GB', 'miyoo-128': 'Miyoo Mini Plus - Onion - 128GB',
    'flip-64': 'Miyoo Flip - SpruceOS - 64GB', 'flip-128': 'Miyoo Flip - SpruceOS - 128GB',
    'smartpro-64': 'Smart Pro - CrossMix - 64GB', 'smartpro-128': 'Smart Pro - CrossMix - 128GB',
    'android-128': 'Android - ES-DE - 128GB', 'android-256': 'Android - ES-DE - 256GB',
    'mangmi-128': 'Android - Mangmi Air X - 128GB', 'mangmi-256': 'Android - Mangmi Air X - 256GB',
}
# folha do Excel -> (id, logótipo em pl/, nome no site, grupo)
PM = {
 'Arcade': ('arcade', 'arcade', 'Arcade', 'Arcade'), 'FinalBurn Neo': ('fbneo', 'fbneo', 'Arcade (FinalBurn Neo)', 'Arcade'),
 'MAME': ('mame', 'mame', 'Arcade (MAME)', 'Arcade'), 'Atomiswave': ('atomiswave', 'atomiswave', 'Atomiswave', 'Arcade'),
 'Capcom Play System 1': ('cps1', 'cps1', 'Capcom CPS-1', 'Arcade'), 'Capcom Play System 2': ('cps2', 'cps2', 'Capcom CPS-2', 'Arcade'),
 'Capcom Play System 3': ('cps3', 'cps3', 'Capcom CPS-3', 'Arcade'), 'Neo Geo': ('neogeo', 'neogeo', 'Neo Geo', 'Arcade'),
 'Sega Naomi': ('naomi', 'naomi', 'Sega Naomi', 'Arcade'),
 'Atari 2600': ('atari2600', 'atari2600', 'Atari 2600', 'Outras'), 'Atari 7800': ('atari7800', 'atari7800', 'Atari 7800', 'Outras'),
 'Atari Lynx': ('lynx', 'atarilynx', 'Atari Lynx', 'Outras'), 'Amiga': ('amiga', 'amiga', 'Amiga', 'Outras'),
 'MSX': ('msx', 'msx', 'MSX', 'Outras'), 'Neo Geo Pocket': ('ngp', 'ngp', 'Neo Geo Pocket', 'Outras'),
 'Neo Geo Pocket Color': ('ngpc', 'ngpc', 'Neo Geo Pocket Color', 'Outras'), 'PC Engine': ('pcengine', 'pcengine', 'PC Engine', 'Outras'),
 'PC Engine CD': ('pcenginecd', 'pcenginecd', 'PC Engine CD', 'Outras'), 'PICO-8': ('pico8', 'pico8', 'PICO-8', 'Outras'),
 'PICO': ('pico8', 'pico8', 'PICO-8', 'Outras'), 'OpenBOR': ('openbor', 'openbor', 'OpenBOR', 'Outras'),
 'Ports': ('ports', 'ports', 'Ports (PC)', 'Outras'), 'WonderSwan': ('wswan', 'wonderswan', 'WonderSwan', 'Outras'),
 'WonderSwan Color': ('wswanc', 'wonderswancolor', 'WonderSwan Color', 'Outras'),
 'Famicom Disk System': ('fds', 'nes', 'Famicom Disk System', 'Nintendo'), 'Game & Watch': ('gameandwatch', 'gameandwatch', 'Game & Watch', 'Nintendo'),
 'Game Boy': ('gb', 'gb', 'Game Boy', 'Nintendo'), 'Game Boy Advance': ('gba', 'gba', 'Game Boy Advance', 'Nintendo'),
 'Game Boy Color': ('gbc', 'gbc', 'Game Boy Color', 'Nintendo'), 'Nintendo Entertainment System': ('nes', 'nes', 'NES', 'Nintendo'),
 'Super Nintendo': ('snes', 'snes', 'Super Nintendo', 'Nintendo'), 'Nintendo 64': ('n64', 'n64', 'Nintendo 64', 'Nintendo'),
 'Nintendo DS': ('nds', 'nds', 'Nintendo DS', 'Nintendo'), 'Nintendo 3DS': ('n3ds', '3ds', 'Nintendo 3DS', 'Nintendo'),
 'Nintendo GameCube': ('gc', 'gc', 'GameCube', 'Nintendo'), 'Nintendo Wii': ('wii', 'wii', 'Wii', 'Nintendo'),
 'Nintendo Wii U': ('wiiu', 'wiiu', 'Wii U', 'Nintendo'), 'Nintendo Switch': ('switch', 'switch', 'Nintendo Switch', 'Nintendo'),
 'Pokémon Mini': ('pokemini', 'pokemini', 'Pokémon Mini', 'Nintendo'), 'Virtual Boy': ('virtualboy', 'virtualboy', 'Virtual Boy', 'Nintendo'),
 'Master System': ('mastersystem', 'mastersystem', 'Master System', 'Sega'), 'Mega Drive': ('megadrive', 'megadrive', 'Mega Drive', 'Sega'),
 'Game Gear': ('gamegear', 'gamegear', 'Game Gear', 'Sega'), 'Sega 32X': ('sega32x', 'sega32x', 'Sega 32X', 'Sega'),
 'Sega CD': ('segacd', 'segacd', 'Sega CD', 'Sega'), 'Sega Saturn': ('saturn', 'saturn', 'Sega Saturn', 'Sega'),
 'Dreamcast': ('dreamcast', 'dreamcast', 'Dreamcast', 'Sega'),
 'PlayStation': ('psx', 'psx', 'PlayStation', 'Sony'), 'PlayStation 2': ('ps2', 'ps2', 'PlayStation 2', 'Sony'),
 'PlayStation 3': ('ps3', 'ps3', 'PlayStation 3', 'Sony'), 'PlayStation Portable': ('psp', 'psp', 'PlayStation Portable', 'Sony'),
 'PlayStation Vita': ('psvita', 'psvita', 'PS Vita', 'Sony'),
 'Xbox': ('xbox', 'xbox', 'Xbox', 'Outras'), 'Xbox 360': ('xbox360', 'xbox360', 'Xbox 360', 'Outras'),
}
# colunas: número da linha de "Idiomas" usada no cabeçalho
COL = {'nome': 3, 'nota': 9, 'ano': 10, 'gen': 11, 'jog': 12, 'fab': 13, 'rom': 15, 'mb': 7}


def nk(s):
    s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[\(\[][^\)\]]*[\)\]]', ' ', s).replace('&', ' and ')
    s = re.sub(r'\s*,\s*the\b', ' ', s); s = re.sub(r'^the\s+', '', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


BIOS = re.compile(r'\(BIOS\)|\bsystem bios\b|^(neogeo|pgm|skns|isgsm|qsound|decocass|cchip|nmk004|ym2608|midssio|namcoc\d+|konamigx|atarisy1|stvbios|naomi|awbios|hng64|cpzn[12]|taitofx1|coh\d+)$', re.I)


def clean(v):
    return '' if v in (None, '—', '-') else v


cat = json.load(open(R + 'data/catalogo.json', encoding='utf-8'))
pl_ok = {os.path.basename(f)[:-5] for f in glob.glob(R + 'pl/*.webp')}

# índice de jogos já conhecidos (capa, nota, descrição) por logótipo + nome
IDX = {}
for f in glob.glob(R + 'data/l/*.json'):
    lid = os.path.basename(f)[:-5]; meta = cat['lists'].get(lid)
    if not meta: continue
    L = json.load(open(f, encoding='utf-8'))
    for p, G in zip(meta['plats'], L['games']):
        for g in G:
            k = (p['logo'], nk(g[0])); e = IDX.get(k)
            if e is None or (not e[7] and g[7]): IDX[k] = g


def newest(folder):
    fs = sorted(glob.glob(os.path.join(LISTAS, folder, 'Gamelist - *.xlsx')), key=os.path.getmtime)
    fs = [f for f in fs if not os.path.basename(f).startswith('~$')]
    return fs[-1] if fs else None


def build(xlsx):
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    plats, games, faltam = [], [], []
    for sh in wb.sheetnames[6:]:
        if sh not in PM: faltam.append(sh); continue
        pid, logo, pname, grp = PM[sh]
        rows = wb[sh].iter_rows(min_row=8, values_only=True)
        hdr = next(rows); col = {}
        for i, h in enumerate(hdr):
            m = re.search(r'Idiomas!\$B\$(\d+)', str(h or ''))
            if m: col[int(m.group(1))] = i
        c = {k: col.get(v) for k, v in COL.items()}
        G = []
        for r in rows:
            nm = r[c['nome']] if c['nome'] is not None else None
            if not nm: continue
            nm = str(nm).strip()
            if BIOS.search(nm): continue  # 13/12/2026: as BIOS não são jogos, ficam fora das listas do site
            g = lambda k: clean(r[c[k]]) if c[k] is not None else ''
            mb = g('mb'); mb = mb if isinstance(mb, (int, float)) else 0
            nota = g('nota'); nota = float(nota) if isinstance(nota, (int, float)) else 0
            m = IDX.get((logo, nk(nm))) or IDX.get((logo, nk(g('rom'))))
            b = int(round(mb * 1048576))
            if m:
                G.append([nm, b or m[1], str(g('ano') or m[2] or ''), g('gen') or m[3], str(g('jog') or m[4] or ''), g('fab') or m[5], nota or m[6], m[7], m[8]])
            else:
                G.append([nm, b, str(g('ano') or ''), g('gen'), str(g('jog')), g('fab'), nota, '', ''])
        if not G: continue
        G.sort(key=lambda x: x[0].lower())
        old = [p for p in plats if p['id'] == pid]
        if old:  # duas folhas para a mesma plataforma do site (ex.: PICO e PICO-8)
            i = plats.index(old[0]); games[i] += G; old[0]['n'] += len(G); old[0]['b'] += sum(x[1] for x in G); continue
        plats.append({'id': pid, 'key': pid, 'logo': logo if logo in pl_ok else '', 'name': pname, 'group': grp,
                      'b': sum(x[1] for x in G), 'n': len(G)})
        games.append(G)
    order = sorted(range(len(plats)), key=lambda i: plats[i]['name'].lower())
    return [plats[i] for i in order], [games[i] for i in order], faltam


diff = []
OLD_N = {k: v['n'] for k, v in cat['lists'].items()}
for lid, folder in CARDS.items():
    x = newest(folder)
    if not x: diff.append(f'{lid}: sem Excel em {folder}'); continue
    plats, games, faltam = build(x)
    n = sum(p['n'] for p in plats); jb = round(sum(p['b'] for p in plats) / 2 ** 30, 2)
    m = cat['lists'].get(lid)
    if m is None:  # lista nova: copia sistema/extras da lista "irmã"
        base = cat['lists'][lid.rsplit('-', 1)[0] + '-64']
        cap = int(lid.rsplit('-', 1)[1])
        m = cat['lists'][lid] = {'id': lid, 'os': base['os'], 'cap': cap, 'n': 0, 'jogos': 0, 'extras': base['extras'],
                                 'sistema': base['sistema'], 'capreal': {64: 57.6, 128: 115.2}.get(cap, base['capreal']), 'plats': [], 'livre': 0}
    if m['n'] != n: diff.append(f'{lid}: {m["n"]} -> {n} jogos')
    if faltam: diff.append(f'{lid}: folhas sem correspondência no site: {", ".join(faltam)}')
    m.update(n=n, jogos=jb, plats=plats)
    if m.get('capreal'): m['livre'] = round(m['capreal'] - m['sistema'] - m['extras'] - jb, 2)
    json.dump({'id': lid, 'plats': [p['id'] for p in plats], 'games': games},
              open(R + f'data/l/{lid}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

# RG DS Plus 128GB passa a ter lista própria
for c in cat['linux']:
    if c['id'] == 'rg-ds-plus' and 'rgds-128' in cat['lists']:
        for o in c['lists']: c['lists'][o]['128'] = 'rgds-128'
# "jogos" de cada consola Linux = maior lista do cartão, arredondada às centenas (número usado no Canva)
for c in cat['linux']:
    if c.get('brevemente'): continue
    new = [max(cat['lists'][c['lists'][o][k]]['n'] for o in c['os']) // 100 * 100 for k in ('64', '128')]
    if c.get('jogos') != new:
        diff.append(f'CANVA {c["name"]}: {c.get("jogos")} -> {new}'); c['jogos'] = new

# opções Android (Canva: "3800 jogos retro" / "6700 jogos retro"; Mangmi Air X tem a sua própria página)
for nome, ids in (('Android (todas as páginas Android menos Mangmi)', ('android-128', 'android-256')), ('Mangmi Air X', ('mangmi-128', 'mangmi-256'))):
    old = [OLD_N.get(i, 0) // 100 * 100 for i in ids]; new = [cat['lists'][i]['n'] // 100 * 100 for i in ids]
    if old != new: diff.append(f'CANVA {nome}: {old} -> {new}')

json.dump(cat, open(R + 'data/catalogo.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('\n'.join(diff) if diff else 'Listas sem alterações')
