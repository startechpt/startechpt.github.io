"""Base de dados de jogos da Star Tech: tamanho real de cada jogo por plataforma.

Fontes (libretro-database): No-Intro (cartuchos), Redump (discos), FinalBurn Neo e MAME 2003-Plus (arcadas).
O tamanho é o do ficheiro original (ROM/ISO). Discos com várias partes somam todos os discos.
Escolhe a versão Europa > EUA > Mundo > Japão > outras, evitando betas, demos e protótipos.

Uso: python3 build_gamedb.py <libretro-database> <pasta do site>
Saída: <site>/data/g/tamanhos.json  {plataforma: {chave: [nome, bytes, ano]}}
"""
import json, os, re, sys
import xml.etree.ElementTree as ET

LR, SITE = sys.argv[1], sys.argv[2]
NI, RD = f'{LR}/metadat/no-intro', f'{LR}/metadat/redump'
SRC = {
    'Atari 2600': [f'{NI}/Atari - 2600.dat'], 'Atari 7800': [f'{NI}/Atari - 7800.dat'], 'Atari Lynx': [f'{NI}/Atari - Lynx.dat'],
    'Game Boy': [f'{NI}/Nintendo - Game Boy.dat'], 'Game Boy Color': [f'{NI}/Nintendo - Game Boy Color.dat'],
    'Game Boy Advance': [f'{NI}/Nintendo - Game Boy Advance.dat'], 'NES': [f'{NI}/Nintendo - Nintendo Entertainment System.dat'],
    'Super Nintendo': [f'{NI}/Nintendo - Super Nintendo Entertainment System.dat'], 'Nintendo 64': [f'{NI}/Nintendo - Nintendo 64.dat'],
    'Nintendo DS': [f'{NI}/Nintendo - Nintendo DS.dat'], 'Nintendo 3DS': [f'{NI}/Nintendo - Nintendo 3DS.dat', f'{NI}/Nintendo - New Nintendo 3DS.dat'],
    'Virtual Boy': [f'{NI}/Nintendo - Virtual Boy.dat'], 'Pokémon Mini': [f'{NI}/Nintendo - Pokemon Mini.dat'],
    'GameCube': [f'{RD}/Nintendo - GameCube.dat'], 'Wii': [f'{RD}/Nintendo - Wii.dat'], 'Wii U': [f'{NI}/Nintendo - Wii U (Digital).dat'],
    'PC Engine': [f'{NI}/NEC - PC Engine - TurboGrafx 16.dat'], 'PC Engine CD': [f'{RD}/NEC - PC Engine CD - TurboGrafx-CD.dat'],
    'Neo Geo Pocket': [f'{NI}/SNK - Neo Geo Pocket.dat'], 'Neo Geo Pocket Color': [f'{NI}/SNK - Neo Geo Pocket Color.dat'],
    'WonderSwan': [f'{NI}/Bandai - WonderSwan.dat'], 'WonderSwan Color': [f'{NI}/Bandai - WonderSwan Color.dat'],
    'MSX': [f'{NI}/Microsoft - MSX.dat', f'{NI}/Microsoft - MSX2.dat'], 'Xbox': [f'{RD}/Microsoft - Xbox.dat'],
    'Xbox 360': [f'{RD}/Microsoft - Xbox 360.dat'], 'Master System': [f'{NI}/Sega - Master System - Mark III.dat'],
    'Mega Drive': [f'{NI}/Sega - Mega Drive - Genesis.dat'], 'Game Gear': [f'{NI}/Sega - Game Gear.dat'], 'Sega 32X': [f'{NI}/Sega - 32X.dat'],
    'Sega CD': [f'{RD}/Sega - Mega-CD - Sega CD.dat'], 'Sega Saturn': [f'{RD}/Sega - Saturn.dat'], 'Dreamcast': [f'{RD}/Sega - Dreamcast.dat'],
    'Sega Naomi': [f'{RD}/Sega - Naomi.dat'], 'PlayStation': [f'{RD}/Sony - PlayStation.dat'], 'PlayStation 2': [f'{RD}/Sony - PlayStation 2.dat'],
    'PlayStation 3': [f'{RD}/Sony - PlayStation 3.dat'], 'PlayStation Portable': [f'{RD}/Sony - PlayStation Portable.dat'],
    'PICO-8': [f'{LR}/dat/PICO-8.dat'],
}
ARC_FBN = f'{LR}/metadat/fbneo-split/FinalBurn Neo (ClrMame Pro XML, Arcade only).dat'
ARC_MAME = f'{LR}/metadat/mame/MAME 2003-Plus XML.xml'
ARC = ['Arcade (FinalBurn Neo)', 'Capcom CPS-1', 'Capcom CPS-2', 'Capcom CPS-3', 'Neo Geo', 'Atomiswave']

nk = lambda s: re.sub(r'[^a-z0-9]+', ' ', re.sub(r'\([^)]*\)|\[[^\]]*\]', ' ', s.lower()).replace('&', ' and ')).strip()
BAD = re.compile(r'\((?:[^)]*\b(?:beta|proto|prototype|demo|sample|kiosk|debug|pirate|unl|hack|aftermarket|program)\b[^)]*)\)', re.I)
def rank(n):
    r = 0 if re.search(r'\((?:[^)]*\b)?europe\b', n, re.I) else 1 if re.search(r'\((?:[^)]*\b)?usa\b', n, re.I) else 2 if re.search(r'\bworld\b', n, re.I) else 3 if re.search(r'japan', n, re.I) else 4
    return (1 if BAD.search(n) else 0, r, n.count('('), 1 if re.search(r'\(rev|\(v\d', n, re.I) else 0, len(n))

GAME = re.compile(r'^game \($(.*?)^\)', re.M | re.S)
def parse_dat(fn):
    """Devolve {nome do jogo sem 'Disc N': (bytes, ano, nome completo)} somando os discos."""
    out = {}
    txt = open(fn, encoding='utf-8', errors='replace').read()
    for b in GAME.findall(txt):
        m = re.search(r'^\s*name "(.*)"', b, re.M)
        if not m: continue
        name = m.group(1)
        sizes = [int(x) for x in re.findall(r'\bsize (\d+)', b)]
        if not sizes: continue
        y = re.search(r'releaseyear "?(\d{4})', b)
        base = re.sub(r'\s*\((?:Disc|Disk) \d+[^)]*\)', '', name)
        parts, yr = out.get(base, ({}, None))
        parts[name] = sum(sizes)  # o mesmo nome repetido (outro número de série) não soma duas vezes
        out[base] = (parts, yr or (int(y.group(1)) if y else None))
    return {k: (sum(p.values()), y, k) for k, (p, y) in out.items()}

def best(entries):
    """{chave: (nome, bytes, ano)} escolhendo a melhor versão para cada nome limpo."""
    res = {}
    for full, (b, y, _) in entries.items():
        k = nk(full)
        if not k: continue
        if k not in res or rank(full) < rank(res[k][3]): res[k] = (full, b, y, full)
    return {k: [re.sub(r'\s*\([^)]*\)', '', v[0]).strip(), v[1], v[2]] for k, v in res.items()}

DB = {}
for plat, fns in SRC.items():
    allg = {}
    for fn in fns:
        if os.path.exists(fn): allg.update(parse_dat(fn))
        else: print('falta', fn)
    DB[plat] = best(allg); print(f'{plat:26s} {len(DB[plat]):6d}')

def parse_arcade_xml(fn):
    """Arcadas: escolhe o jogo original (não clone, não hack/bootleg) para cada nome."""
    cand = {}
    for ev, el in ET.iterparse(fn):
        if el.tag in ('game', 'machine'):
            d = el.findtext('description') or el.get('name')
            y = el.findtext('year') or ''
            b = sum(int(r.get('size') or 0) for r in el.findall('rom') if r.get('status') != 'nodump')
            if b:
                pen = (1 if re.search(r'hack|bootleg|prototype|\bdemo\b', d, re.I) else 0, 1 if el.get('cloneof') else 0, d.count('('), len(d))
                k = nk(d)
                if k and (k not in cand or pen < cand[k][0]):
                    cand[k] = (pen, [re.sub(r'\s*\([^)]*\)', '', d).strip(), b, int(y[:4]) if y[:4].isdigit() else None])
            el.clear()
    return {k: v[1] for k, v in cand.items()}
fbn = parse_arcade_xml(ARC_FBN); mame = parse_arcade_xml(ARC_MAME)
for p in ARC: DB[p] = fbn
DB['Arcade (MAME)'] = mame
print('FBNeo', len(fbn), 'MAME', len(mame))
os.makedirs(f'{SITE}/data/g', exist_ok=True)
json.dump(DB, open(f'{SITE}/data/g/tamanhos.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('total', sum(len(v) for v in DB.values()), os.path.getsize(f'{SITE}/data/g/tamanhos.json') // 1024, 'KB')
