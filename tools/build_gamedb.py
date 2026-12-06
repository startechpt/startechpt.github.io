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

# ---------- Nintendo Switch: tamanhos da eShop (titledb) + DLC ----------
# Uso opcional: definir TITLEDB=<pasta do titledb> no ambiente antes de correr.
TDB = os.environ.get('TITLEDB')
if TDB and os.path.isdir(TDB):
    clean = lambda s: re.sub(r'[™®©]', '', s or '').strip()
    T = {}
    for f in ('US.en.json', 'GB.en.json'):
        fn = os.path.join(TDB, f)
        if not os.path.exists(fn): continue
        for x in json.load(open(fn, encoding='utf-8')).values():
            i = (x.get('id') or '').upper()
            if len(i) == 16 and x.get('size'): T.setdefault(i, x)
    dlc = {}
    for i, x in T.items():
        if not i.endswith('000') and not i.endswith('800'):
            base = format((int(i, 16) & ~0xFFF) - 0x1000, '016X')
            s, n = dlc.get(base, (0, 0)); dlc[base] = (s + x['size'], n + 1)
    # tamanho da última atualização = soma das partes (NCA) da versão mais recente do título ...800
    upd = {}
    try:
        cn = json.load(open(os.path.join(TDB, 'cnmts.json'), encoding='utf-8'))
        nc = json.load(open(os.path.join(TDB, 'ncas.json'), encoding='utf-8'))
        for tid, vers in cn.items():
            if not tid.lower().endswith('800') or not vers: continue
            last = vers[max(vers, key=lambda v: int(v))]
            s = sum((nc.get(e.get('ncaId')) or {}).get('size') or 0 for e in last.get('contentEntries', []))
            if s: upd[tid.upper()[:-3] + '000'] = s
        del cn, nc
    except FileNotFoundError:
        pass
    sw = {}
    for i, x in T.items():
        if not i.endswith('000'): continue
        name = clean(x.get('name'))
        k = nk(name)
        if not k: continue
        d = x.get('releaseDate'); y = int(str(d)[:4]) if d else None
        ds, dn = dlc.get(i, (0, 0))
        if k not in sw or x['size'] > sw[k][1]: sw[k] = [name, x['size'], y, ds, dn, upd.get(i, 0)]
    DB['Nintendo Switch'] = sw
    print('Nintendo Switch', len(sw), 'com DLC:', sum(1 for v in sw.values() if v[4]), 'com atualização:', sum(1 for v in sw.values() if v[5]))
    json.dump(DB, open(f'{SITE}/data/g/tamanhos.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('total', sum(len(v) for v in DB.values()), os.path.getsize(f'{SITE}/data/g/tamanhos.json') // 1024, 'KB')

# ---------- PS Vita: VitaDB (jogo + última atualização + DLC) ----------
# Uso opcional: VITADB=<ficheiro v.db criado a partir de VitaDB.sql>
VDB = os.environ.get('VITADB')
if VDB and os.path.exists(VDB):
    import sqlite3
    con = sqlite3.connect(VDB)
    REG = {'PCSB': 0, 'PCSF': 0, 'PCSE': 1, 'PCSA': 1, 'PCSD': 3, 'PCSG': 3, 'PCSC': 3, 'PCSH': 4}
    games = con.execute("select a.TITLE_ID,a.NAME,a.CONTENT_ID,p.SIZE,p.C_DATE from Apps a join Pkgs p on p.ID=a.PKG_ID where a.CATEGORY in (1,4) and p.SIZE>0 and a.TITLE_ID like 'PCS%'").fetchall()
    dlc = {}
    for tid, s in con.execute("select a.TITLE_ID,p.SIZE from Apps a join Pkgs p on p.ID=a.PKG_ID where a.CATEGORY=101 and p.SIZE>0"):
        a, n = dlc.get(tid, (0, 0)); dlc[tid] = (a + s, n + 1)
    upd = {}
    for cid, v, s in con.execute("select u.CONTENT_ID,u.VERSION,p.SIZE from Updates u join Pkgs p on p.ID=u.PKG_ID where p.SIZE>0"):
        if cid not in upd or v > upd[cid][0]: upd[cid] = (v, s)
    vita = {}
    for tid, name, cid, size, cd in games:
        name = re.sub(r'[™®©]', '', name or '').strip(); k = nk(name)
        if not k: continue
        r = REG.get(tid[:4], 2)
        y = int(str(cd)[:4]) if cd and str(cd)[:4].isdigit() and 2010 < int(str(cd)[:4]) < 2030 else None
        ds, dn = dlc.get(tid, (0, 0)); us = upd.get(cid, (0, 0))[1]
        if k not in vita or r < vita[k][0]:
            vita[k] = (r, [name, size, y, ds, dn, us])
    DB['PS Vita'] = {k: v[1] for k, v in vita.items()}
    print('PS Vita', len(DB['PS Vita']), 'com DLC:', sum(1 for v in DB['PS Vita'].values() if v[4]), 'com atualização:', sum(1 for v in DB['PS Vita'].values() if v[5]))
    json.dump(DB, open(f'{SITE}/data/g/tamanhos.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('total', sum(len(v) for v in DB.values()), os.path.getsize(f'{SITE}/data/g/tamanhos.json') // 1024, 'KB')
