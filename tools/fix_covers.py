#!/usr/bin/env python3
"""Preenche as capas que faltam nas listas do site (data/l/*.json) e tira as BIOS das listas.

Uso: python3 tools/fix_covers.py [<raiz do repositório>] [--lt <pasta das listas libretro>] [--dry]

- Procura cada jogo sem capa nas capas do libretro-thumbnails (Named_Boxarts), primeiro pelo
  nome normalizado e depois por semelhança (rapidfuzz, mínimo 90).
- Junta as capas novas em folhas cv/cvx-<n>.webp (10 × 16 capas de 144 × 180, igual às outras)
  e grava em cada jogo a referência "cvx-<n>:<posição>". O estado (próxima posição) fica em
  data/cvx.json, por isso pode correr todos os dias depois do build_lists.py: só trata os jogos novos.
- Remove das listas as entradas que são BIOS ("(BIOS)", "System BIOS", nomes de BIOS de arcada).
- As listas dos repositórios libretro (só nomes de ficheiros) ficam em --lt (por omissão
  /home/claude/lt/<repo>.list); se faltarem, são obtidas com git (clone sem ficheiros).
"""
import io, json, os, re, subprocess, sys, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from rapidfuzz import process, fuzz

args = [a for a in sys.argv[1:]]
DRY = '--dry' in args
LT = '/home/claude/lt'
if '--lt' in args: LT = args[args.index('--lt') + 1]
pos = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] != '--lt')]
R = (pos[0] if pos else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).rstrip('/') + '/'

ARC = ['FBNeo_-_Arcade_Games', 'MAME', 'SNK_-_Neo_Geo']
REPOS = {
    'arcade': ARC, 'fbneo': ARC, 'mame': ARC, 'cps1': ARC, 'cps2': ARC, 'cps3': ARC, 'neogeo': ['SNK_-_Neo_Geo'] + ARC,
    'atomiswave': ['Sega_-_Naomi'] + ARC, 'naomi': ['Sega_-_Naomi'] + ARC,
    'gba': ['Nintendo_-_Game_Boy_Advance'], 'gb': ['Nintendo_-_Game_Boy'], 'gbc': ['Nintendo_-_Game_Boy_Color', 'Nintendo_-_Game_Boy'],
    'nes': ['Nintendo_-_Nintendo_Entertainment_System'], 'fds': ['Nintendo_-_Family_Computer_Disk_System'],
    'snes': ['Nintendo_-_Super_Nintendo_Entertainment_System'], 'n64': ['Nintendo_-_Nintendo_64'], 'nds': ['Nintendo_-_Nintendo_DS'],
    'megadrive': ['Sega_-_Mega_Drive_-_Genesis'], 'mastersystem': ['Sega_-_Master_System_-_Mark_III'], 'gamegear': ['Sega_-_Game_Gear'],
    'sega32x': ['Sega_-_32X'], 'dreamcast': ['Sega_-_Dreamcast'], 'psx': ['Sony_-_PlayStation'], 'psp': ['Sony_-_PlayStation_Portable'],
    'atari2600': ['Atari_-_2600'], 'atari7800': ['Atari_-_7800'], 'lynx': ['Atari_-_Lynx'], 'amiga': ['Commodore_-_Amiga'],
    'ngp': ['SNK_-_Neo_Geo_Pocket', 'SNK_-_Neo_Geo_Pocket_Color'], 'ngpc': ['SNK_-_Neo_Geo_Pocket_Color', 'SNK_-_Neo_Geo_Pocket'],
    'msx': ['Microsoft_-_MSX', 'Microsoft_-_MSX2'], 'pcengine': ['NEC_-_PC_Engine_-_TurboGrafx_16'],
    'wswan': ['Bandai_-_WonderSwan'], 'wswanc': ['Bandai_-_WonderSwan_Color', 'Bandai_-_WonderSwan'],
    'gameandwatch': ['Handheld_Electronic_Game'],
}
BIOS = re.compile(r'\(BIOS\)|\bsystem bios\b|^(neogeo|pgm|skns|isgsm|qsound|decocass|cchip|nmk004|ym2608|midssio|namcoc\d+|konamigx|atarisy1|stvbios|naomi|awbios|hng64|cpzn[12]|taitofx1|coh\d+)$', re.I)
ROMAN = {' ii': ' 2', ' iii': ' 3', ' iv': ' 4', ' vi': ' 6', ' vii': ' 7', ' viii': ' 8', ' ix': ' 9'}


def nk(s):
    s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\.png$', '', s)
    s = re.sub(r'[\(\[][^\)\]]*[\)\]]', ' ', s).replace('&', ' and ')
    s = re.sub(r'\s*,\s*the\b', ' ', s); s = re.sub(r'^the\s+', '', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s).strip()
    s = ' ' + s + ' '
    for a, b in ROMAN.items(): s = s.replace(a + ' ', b + ' ')
    return re.sub(r'\s+', ' ', s).strip()


def region_rank(f):
    for i, r in enumerate(['(USA)', '(USA, Europe)', '(World)', '(Europe)', '(USA, Europe, Brazil)', '(Japan, USA)', '(Europe, Brazil)']):
        if r in f: return i
    if '(Japan)' in f: return 20
    return 10 + (5 if 'Beta' in f or 'Proto' in f or 'Demo' in f else 0)


def repo_list(repo):
    p = f'{LT}/{repo}.list'
    if not os.path.exists(p):
        d = f'{LT}/{repo}'
        os.makedirs(LT, exist_ok=True)
        if not os.path.isdir(d):
            subprocess.run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', '--depth', '1',
                            f'https://github.com/libretro-thumbnails/{repo}', d], check=False)
        out = subprocess.run(['git', '-C', d, 'ls-tree', '-r', '--name-only', 'HEAD', '--', 'Named_Boxarts'],
                             capture_output=True, text=True).stdout
        open(p, 'w').write('\n'.join(x[len('Named_Boxarts/'):] for x in out.splitlines()))
    return [x for x in open(p).read().splitlines() if x.endswith('.png')]


IDXC = {}
def repo_index(repo):
    if repo not in IDXC:
        m = {}
        for f in repo_list(repo):
            m.setdefault(nk(f), []).append(f)
        for k in m: m[k].sort(key=region_rank)
        IDXC[repo] = (m, list(m.keys()))
    return IDXC[repo]


def find(pid, name):
    for repo in REPOS.get(pid, []):
        m, keys = repo_index(repo)
        k = nk(name)
        if not k: continue
        if k in m: return repo, m[k][0]
        # "Titulo - Subtitulo" -> só o título, e o inverso
        k2 = nk(re.split(r' - | / |: ', name)[0])
        if REPOS.get(pid) and REPOS[pid][-1] in ARC and len(k2) > 5 and k2 in m: return repo, m[k2][0]  # só arcada
    for repo in REPOS.get(pid, []):
        m, keys = repo_index(repo)
        k = nk(name)
        r = process.extractOne(k, keys, scorer=fuzz.token_sort_ratio, score_cutoff=90)
        if r: return repo, m[r[0]][0]
    return None


def fetch(repo, f):
    url = f'https://raw.githubusercontent.com/libretro-thumbnails/{repo}/master/Named_Boxarts/' + urllib.parse.quote(f)
    try:
        with urllib.request.urlopen(url, timeout=30) as r: data = r.read()
        if data[:4] != b'\x89PNG':  # ligação simbólica do git: o conteúdo é o nome do ficheiro real
            tgt = data.decode('utf-8', 'ignore').strip()
            if tgt and len(tgt) < 300:
                url2 = f'https://raw.githubusercontent.com/libretro-thumbnails/{repo}/master/Named_Boxarts/' + urllib.parse.quote(os.path.basename(tgt))
                with urllib.request.urlopen(url2, timeout=30) as r2: data = r2.read()
        im = Image.open(io.BytesIO(data)).convert('RGB')
        return im
    except Exception:
        return None


def cell(im):
    c = Image.new('RGB', (144, 180), (20, 18, 20))
    im.thumbnail((144, 180), Image.LANCZOS)
    c.paste(im, ((144 - im.width) // 2, (180 - im.height) // 2))
    return c


def main():
    cat = json.load(open(R + 'data/catalogo.json', encoding='utf-8'))
    files = sorted(f for f in os.listdir(R + 'data/l') if f.endswith('.json'))
    L = {f: json.load(open(R + 'data/l/' + f, encoding='utf-8')) for f in files}
    st_p = R + 'data/cvx.json'
    st = json.load(open(st_p)) if os.path.exists(st_p) else {'next': 0}
    # 1) BIOS fora + jogos sem capa
    want, removed = {}, 0
    for f, d in L.items():
        lid = f[:-5]; meta = cat['lists'].get(lid)
        for i, (p, G) in enumerate(zip(d['plats'], d['games'])):
            pid = p['id'] if isinstance(p, dict) else p
            keep = [g for g in G if not BIOS.search(g[0].strip())]
            if len(keep) != len(G):
                removed += len(G) - len(keep)
                if meta:
                    mp = meta['plats'][i]
                    gone = [g for g in G if BIOS.search(g[0].strip())]
                    mp['n'] -= len(gone); mp['b'] -= sum(g[1] for g in gone)
                    meta['n'] -= len(gone)
                if isinstance(p, dict) and 'n' in p:
                    p['n'] -= len(G) - len(keep)
                d['games'][i] = keep
            for g in keep:
                if not g[7]: want.setdefault((pid, g[0]), None)
    print(f'BIOS removidas: {removed}; jogos sem capa: {len(want)}')
    # 2) procurar no libretro
    found = {}
    for (pid, name) in want:
        r = find(pid, name)
        if r: found[(pid, name)] = r
    print(f'encontradas no libretro: {len(found)}')
    if DRY:
        for k, v in list(found.items())[:40]: print('  ', k, '->', v[1])
        nf = [k for k in want if k not in found]
        print('sem correspondência (amostra):', nf[:40]); return
    # 3) descarregar
    uniq = sorted(set(found.values()))
    with ThreadPoolExecutor(8) as ex: imgs = dict(zip(uniq, ex.map(lambda x: fetch(*x), uniq)))
    ok = {k: v for k, v in found.items() if imgs.get(v) is not None}
    print(f'descarregadas: {sum(1 for v in imgs.values() if v is not None)}/{len(uniq)}')
    # 4) folhas cvx-<n>.webp (160 capas por folha), continuando a partir de st['next']
    ref = {}; slot_of = {}
    n = st['next']
    sheets = {}
    for key, src in sorted(ok.items()):
        if src not in slot_of:
            slot_of[src] = n; n += 1
        s = slot_of[src]; ref[key] = f'cvx-{s // 160}:{s % 160}'
    for src, s in slot_of.items():
        sh, k = divmod(s, 160)
        if sh not in sheets:
            p = R + f'cv/cvx-{sh}.webp'
            sheets[sh] = Image.open(p).convert('RGB') if os.path.exists(p) else Image.new('RGB', (1440, 2880), (20, 18, 20))
        sheets[sh].paste(cell(imgs[src].copy()), ((k % 10) * 144, (k // 10) * 180))
    for sh, im in sheets.items(): im.save(R + f'cv/cvx-{sh}.webp', quality=80, method=6)
    st['next'] = n
    # 5) gravar referências
    done = 0
    for f, d in L.items():
        for p, G in zip(d['plats'], d['games']):
            pid = p['id'] if isinstance(p, dict) else p
            for g in G:
                if not g[7] and (pid, g[0]) in ref: g[7] = ref[(pid, g[0])]; done += 1
        json.dump(d, open(R + 'data/l/' + f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(cat, open(R + 'data/catalogo.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(st, open(st_p, 'w'), separators=(',', ':'))
    print(f'capas novas: {len(slot_of)} imagens, {done} entradas nas listas; folhas: {sorted(sheets)}')


main()
