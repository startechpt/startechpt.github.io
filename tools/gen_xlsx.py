"""Gera os ficheiros Excel de jogos à escolha (opções C–H) da Star Tech.

O cliente escreve parte do nome (qualquer palavra, ex.: mario), carrega Enter e abre a seta ▼:
aparecem todos os jogos com uma palavra começada por esse texto ("Super Mario World · Super Nintendo",
"Mario Kart 64 · Nintendo 64"…). Ao escolher, a plataforma, o tamanho e o ano preenchem-se sozinhos.

Tamanhos reais: primeiro o tamanho do ficheiro nos cartões da Star Tech (data/l), depois o tamanho do
ficheiro original na base de dados data/g/tamanhos.json (No-Intro, Redump, FinalBurn Neo, MAME).
Sem tamanho conhecido aparece «—» (não há estimativas).

Uso: python3 gen_xlsx.py <pasta do site>
"""
import json, sys, os, re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

site = sys.argv[1]
C = json.load(open(f'{site}/data/catalogo.json', encoding='utf-8'))
idx = json.load(open(f'{site}/data/n/index.json', encoding='utf-8'))
NAMES = {}
for g in sorted(set(idx.values())):
    NAMES.update(json.load(open(f'{site}/data/n/{g}.json', encoding='utf-8')))
GDB = json.load(open(f'{site}/data/g/tamanhos.json', encoding='utf-8'))
PLATS = [p for p in C['android_plats'] if not p.startswith('Outra')]
nk = lambda s: re.sub(r'[^a-z0-9]+', ' ', re.sub(r'\([^)]*\)|\[[^\]]*\]', ' ', s.lower()).replace('&', ' and ')).strip()

CARD = {}  # tamanho real nos cartões (bytes) e ano
for lid, meta in C['lists'].items():
    fn = f'{site}/data/l/{lid}.json'
    if not os.path.exists(fn): continue
    L = json.load(open(fn, encoding='utf-8'))
    for p, gs in zip(meta['plats'], L['games']):
        for g in gs:
            CARD.setdefault((p['name'], g[0]), (g[1] or None, g[2] or None))

def info(p, n):
    """(MB do jogo, ano, MB dos DLC, nº de DLC)"""
    b, y = CARD.get((p, n), (None, None))
    d = GDB.get(p, {}).get(nk(re.sub(r'[™®©]', '', n)))
    if not b and d: b = d[1]
    if not y and d: y = d[2]
    dl, dn = (d[3], d[4]) if d and len(d) > 4 else (0, 0)
    up = d[5] if d and len(d) > 5 else 0
    mb = lambda x: round(x / 1048576, 2) if x else None
    return mb(b), (int(str(y)[:4]) if y and str(y)[:4].isdigit() else None), mb(dl), dn, mb(up)

def f1(mb):
    return (f'{mb/1024:.1f} GB' if mb >= 1024 else f'{max(mb, 1):.0f} MB' if mb >= 1 else f'{mb*1024:.0f} KB').replace('.', ',')

def fmt(mb, dl=None, dn=0, up=None):
    if not mb: return '—'
    return f1(mb) + (f' + atualização {f1(up)}' if up else '') + (f' + DLC {f1(dl)} ({dn})' if dl and dn else '')

ENTRIES = []
for p in PLATS:
    names = set(NAMES.get(p, [])) | {n for (pp, n) in CARD if pp == p}
    for n in names:
        mb, y, dl, dn, up = info(p, n)
        ENTRIES.append((f'{n} · {p}', p, n, mb, y, dl, dn, up))
ENTRIES.sort(key=lambda e: e[0].casefold())
NE = len(ENTRIES); LAST = NE + 1  # folha «Todos os jogos» tem cabeçalho na linha 1

STOP = {'the', 'of', 'a', 'an', 'and', 'de', 'la', 'le', 'les', 'el', 'no', 'to', 'in', 'on', 'for', 'vs', 'vs.'}
KEYS = []
for d, p, n, mb, y, dl, dn, up in ENTRIES:
    w = n.split()
    for i, word in enumerate(w):
        lw = word.lower().strip('-:&!.,\'"()[]')
        if i and (not lw or lw in STOP or not re.match(r'[a-z0-9]', lw)): continue
        KEYS.append((' '.join(w[i:]).casefold() + ' · ' + p.casefold(), d))
KEYS.sort(key=lambda k: k[0])
NK = len(KEYS)

GOLD = 'D6AD55'; INK = '1B1408'
thin = Side(style='thin', color='CCCCCC')
HINT = 'Escreve parte do nome (ex.: mario), carrega Enter e abre a seta ▼'
NONE = 'Nenhum jogo começa por esse texto — tenta outra palavra'


def build(o):
    wb = Workbook(); ws = wb.active; ws.title = 'Jogos'
    base = C['lists'].get(o['lista']) if o.get('lista') else None
    nb = base['n'] if base else 0
    for col, w in zip('ABCDEFG', (5, 60, 24, 40, 8, 20, 30)): ws.column_dimensions[col].width = w
    ws['B1'] = f"STAR TECH · Jogos à escolha — Opção {o['id']} ({o['nome']})"; ws['B1'].font = Font(bold=True, size=14)
    ws['B2'] = (f"Máximo: {o['escolha']} jogos · até {o['maxgb']} GB no total"
                + (f" · + {nb} jogos base já incluídos (aba «Jogos incluídos»)" if nb else " · não inclui jogos base"))
    ws['B3'] = "Como preencher: na coluna «Nome do jogo» escreve parte do nome (ex.: mario ou zelda) e carrega Enter. Depois abre a seta ▼ da célula e escolhe o jogo."
    ws['B4'] = "A plataforma, o tamanho e o ano aparecem sozinhos" + (", e «Já incluído?» avisa se o jogo já vem nos jogos base." if nb else ".") + " A aba «Todos os jogos» tem a lista completa, com filtros."
    ws['B5'] = "Tamanho = ficheiro real (ROM/ISO); no cartão pode ocupar menos se estiver comprimido. Switch e PS Vita: jogo + última atualização (só Vita) + todos os DLC; o total soma tudo. «—» = desconhecido. No fim, importa o ficheiro no site ou envia-o com o pedido."
    H = 7
    heads = ['Nº', 'Nome do jogo', 'Plataforma', 'Tamanho', 'Ano', 'Já incluído?' if nb else '', 'Observações (versão, região, idioma…)']
    for i, h in enumerate(heads, 1):
        c = ws.cell(H, i, h); c.font = Font(bold=True, color=INK); c.fill = PatternFill('solid', fgColor=GOLD)
    T = f"'Todos os jogos'!$A$2:$F${LAST}"
    first, last = H + 1, H + o['escolha']
    for i in range(o['escolha']):
        r = first + i
        ws.cell(r, 1, i + 1)
        ws.cell(r, 3, f'=IF(B{r}="","",IFERROR(VLOOKUP(B{r},{T},2,FALSE),"?"))')
        ws.cell(r, 4, f'=IF(B{r}="","",IFERROR(VLOOKUP(B{r},{T},4,FALSE),"—"))').alignment = Alignment(horizontal='right')
        ws.cell(r, 5, f'=IF(B{r}="","",IFERROR(VLOOKUP(B{r},{T},5,FALSE)&"",""))')
        if nb:
            ws.cell(r, 6, f'=IF(B{r}="","",IF(COUNTIFS(\'Jogos incluídos\'!$A:$A,C{r},\'Jogos incluídos\'!$B:$B,IFERROR(VLOOKUP(B{r},{T},3,FALSE),""))>0,"✓ já vem incluído",""))')
        ws.cell(r, 9, f'=IF(B{r}="",0,IFERROR(VLOOKUP(B{r},{T},6,FALSE)+0,0))')
        for col in range(1, 8): ws.cell(r, col).border = Border(bottom=thin)
    ws.column_dimensions['I'].hidden = True
    t = last + 2
    ws.cell(t, 2, 'Total dos tamanhos conhecidos').font = Font(bold=True)
    ws.cell(t, 4, f'=FIXED(SUM(I{first}:I{last})/1024,1)&" GB"'); ws.cell(t, 4).font = Font(bold=True); ws.cell(t, 4).alignment = Alignment(horizontal='right')
    ws.cell(t, 5, f'="de "&{o["maxgb"]}&" GB"')
    ws.cell(t + 1, 2, 'Jogos na lista'); ws.cell(t + 1, 4, f'=COUNTA(B{first}:B{last})'); ws.cell(t + 1, 5, f'="de "&{o["escolha"]}')
    ws.cell(t + 2, 2, 'Jogos sem tamanho conhecido'); ws.cell(t + 2, 4, f'=COUNTIF(D{first}:D{last},"—")')
    ws.freeze_panes = f'A{first}'
    # aba visível com todos os jogos
    wa = wb.create_sheet('Todos os jogos')
    for i, h in enumerate(['Jogo · Plataforma', 'Plataforma', 'Jogo', 'Tamanho', 'Ano', 'MB'], 1):
        c = wa.cell(1, i, h); c.font = Font(bold=True, color=INK); c.fill = PatternFill('solid', fgColor=GOLD)
    for j, (d, p, n, mb, y, dl, dn, up) in enumerate(ENTRIES, 2):
        wa.cell(j, 1, d); wa.cell(j, 2, p); wa.cell(j, 3, n); wa.cell(j, 4, fmt(mb, dl, dn, up))
        if y: wa.cell(j, 5, y)
        if mb: wa.cell(j, 6, round(mb + (dl or 0) + (up or 0), 2))
    for col, w in zip('ABCDEF', (70, 24, 50, 40, 7, 8)): wa.column_dimensions[col].width = w
    wa.column_dimensions['A'].hidden = True; wa.column_dimensions['F'].hidden = True
    wa.freeze_panes = 'A2'; wa.auto_filter.ref = f'A1:F{LAST}'
    # índice de pesquisa por palavra (oculto)
    wp = wb.create_sheet('Pesquisa')
    for j, (k, d) in enumerate(KEYS, 1):
        wp.cell(j, 1, k); wp.cell(j, 2, d)
    wp.cell(1, 26, HINT); wp.cell(2, 26, NONE)
    wp.sheet_state = 'hidden'
    K = f'Pesquisa!$A$1:$A${NK}'
    f = (f'IF(LEN(B{first})<2,Pesquisa!$Z$1,IF(COUNTIF({K},B{first}&"*")=0,Pesquisa!$Z$2,'
         f'OFFSET(Pesquisa!$B$1,MATCH(B{first}&"*",{K},0)-1,0,MIN(COUNTIF({K},B{first}&"*"),3000),1)))')
    dv = DataValidation(type='list', formula1=f, allow_blank=True, showErrorMessage=False,
                        showInputMessage=True, promptTitle='Nome do jogo', prompt=HINT)
    dv.add(f'B{first}:B{last}'); ws.add_data_validation(dv)
    if nb:
        wi = wb.create_sheet('Jogos incluídos', 1)
        L = json.load(open(f"{site}/data/l/{o['lista']}.json", encoding='utf-8'))
        for i, h in enumerate(['Plataforma', 'Jogo', 'Tamanho', 'Ano'], 1):
            c = wi.cell(1, i, h); c.font = Font(bold=True, color=INK); c.fill = PatternFill('solid', fgColor=GOLD)
        r = 2
        for p, gs in sorted(zip(base['plats'], L['games']), key=lambda x: x[0]['name'].casefold()):
            for g in sorted(gs, key=lambda g: g[0].casefold()):
                mb, y, dl, dn, up = info(p['name'], g[0])
                wi.cell(r, 1, p['name']); wi.cell(r, 2, g[0]); wi.cell(r, 3, fmt(mb))
                if y: wi.cell(r, 4, y)
                r += 1
        for col, w in zip('ABCD', (26, 60, 11, 7)): wi.column_dimensions[col].width = w
        wi.freeze_panes = 'A2'; wi.auto_filter.ref = f'A1:D{r-1}'
    return wb


os.makedirs(f'{site}/xlsx', exist_ok=True)
known = sum(1 for e in ENTRIES if e[3])
print(f'jogos: {NE} · com tamanho real: {known} · entradas de pesquisa: {NK}')
for o in C['opcoes']:
    if not o.get('escolha'): continue
    wb = build(o); fn = f"{site}/xlsx/StarTech-jogos-opcao-{o['id']}.xlsx"; wb.save(fn)
    print(o['id'], os.path.getsize(fn) // 1024, 'KB')
