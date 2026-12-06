"""Gera os ficheiros Excel de jogos à escolha (opções C–H) da Star Tech.

O cliente escreve o início do nome do jogo, carrega Enter e abre a seta da célula:
aparecem só os jogos começados por esse texto, no formato "Nome · Plataforma".
Ao escolher, a plataforma e o tamanho preenchem-se sozinhos.

Uso: python3 gen_xlsx.py <pasta do site>
"""
import json, sys, os, statistics
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

site = sys.argv[1]
C = json.load(open(f'{site}/data/catalogo.json', encoding='utf-8'))
idx = json.load(open(f'{site}/data/n/index.json', encoding='utf-8'))
NAMES = {}
for g in sorted(set(idx.values())):
    NAMES.update(json.load(open(f'{site}/data/n/{g}.json', encoding='utf-8')))
PLATS = [p for p in C['android_plats'] if not p.startswith('Outra')]

# tamanhos conhecidos (MB) a partir das listas do site + mediana por plataforma para estimar os restantes
SIZE, BYP = {}, {}
for lid, meta in C['lists'].items():
    fn = f'{site}/data/l/{lid}.json'
    if not os.path.exists(fn): continue
    L = json.load(open(fn, encoding='utf-8'))
    for p, gs in zip(meta['plats'], L['games']):
        for g in gs:
            if g[1]:
                mb = g[1] / 1048576
                SIZE.setdefault((p['name'], g[0]), mb); BYP.setdefault(p['name'], []).append(mb)
MED = {p: statistics.median(v) for p, v in BYP.items() if len(v) >= 3}

# lista única "Nome · Plataforma", ordenada sem distinguir maiúsculas (os jogos com o mesmo início ficam juntos)
ENTRIES = []
for p in PLATS:
    names = set(NAMES.get(p, []))
    names |= {n for (pp, n) in SIZE if pp == p}
    for n in names:
        mb = SIZE.get((p, n)); est = 0
        if mb is None and p in MED: mb, est = MED[p], 1
        ENTRIES.append((f'{n} · {p}', p, n, round(mb, 1) if mb else None, est))
ENTRIES.sort(key=lambda e: e[0].casefold())
NE = len(ENTRIES)
GOLD = 'D6AD55'; INK = '1B1408'
thin = Side(style='thin', color='CCCCCC')
HINT = 'Escreve o início do nome, carrega Enter e abre a seta ▼'


def build(o):
    wb = Workbook(); ws = wb.active; ws.title = 'Jogos'
    base = C['lists'].get(o['lista']) if o.get('lista') else None
    nb = base['n'] if base else 0
    for col, w in zip('ABCDEF', (5, 58, 24, 13, 20, 32)): ws.column_dimensions[col].width = w
    ws['B1'] = f"STAR TECH · Jogos à escolha — Opção {o['id']} ({o['nome']})"; ws['B1'].font = Font(bold=True, size=14)
    ws['B2'] = (f"Máximo: {o['escolha']} jogos · até {o['maxgb']} GB no total"
                + (f" · + {nb} jogos base já incluídos (folha «Jogos incluídos»)" if nb else " · não inclui jogos base"))
    ws['B3'] = "Como preencher: na coluna «Nome do jogo» escreve o início do nome (ex.: super mario) e carrega Enter. Depois abre a seta ▼ da célula e escolhe o jogo certo."
    ws['B4'] = "A plataforma e o tamanho aparecem sozinhos" + (" e a coluna «Já incluído?» avisa se o jogo já vem nos jogos base." if nb else ".") + " Se o jogo não estiver na lista, escreve o nome e a plataforma nas Observações."
    ws['B5'] = "No fim, importa este ficheiro no site (botão «Importar ficheiro») ou envia-o com o pedido. Tamanhos com ≈ são estimativas."
    H = 7
    heads = ['Nº', 'Nome do jogo', 'Plataforma', 'Tamanho', 'Já incluído?' if nb else '', 'Observações (versão, região, idioma…)']
    for i, h in enumerate(heads, 1):
        c = ws.cell(H, i, h); c.font = Font(bold=True, color=INK); c.fill = PatternFill('solid', fgColor=GOLD)
    first, last = H + 1, H + o['escolha']
    for i in range(o['escolha']):
        r = first + i
        ws.cell(r, 1, i + 1)
        ws.cell(r, 3, f'=IF(B{r}="","",IFERROR(VLOOKUP(B{r},Lista!$A$1:$B${NE},2,FALSE),"?"))')
        ws.cell(r, 7, f'=IF(B{r}="",0,IFERROR(VLOOKUP(B{r},Lista!$A$1:$D${NE},4,FALSE),0))')
        ws.cell(r, 8, f'=IF(B{r}="",0,IFERROR(VLOOKUP(B{r},Lista!$A$1:$E${NE},5,FALSE),0))')
        ws.cell(r, 4, f'=IF(G{r}>0,IF(H{r}=1,"≈ ","")&IF(G{r}>=1024,FIXED(G{r}/1024,1)&" GB",FIXED(MAX(G{r},1),0)&" MB"),IF(B{r}="","","?"))').alignment = Alignment(horizontal='right')
        if nb:
            ws.cell(r, 5, f'=IF(B{r}="","",IF(COUNTIFS(\'Jogos incluídos\'!$A:$A,C{r},\'Jogos incluídos\'!$B:$B,IFERROR(VLOOKUP(B{r},Lista!$A$1:$C${NE},3,FALSE),""))>0,"✓ já vem incluído",""))')
        for col in range(1, 7): ws.cell(r, col).border = Border(bottom=thin)
    ws.column_dimensions['G'].hidden = True; ws.column_dimensions['H'].hidden = True
    t = last + 2
    ws.cell(t, 2, 'Total estimado').font = Font(bold=True)
    ws.cell(t, 4, f'=FIXED(SUM(G{first}:G{last})/1024,1)&" GB"'); ws.cell(t, 4).font = Font(bold=True); ws.cell(t, 4).alignment = Alignment(horizontal='right')
    ws.cell(t, 5, f'="de "&{o["maxgb"]}&" GB"')
    ws.cell(t + 1, 2, 'Jogos na lista'); ws.cell(t + 1, 4, f'=COUNTA(B{first}:B{last})'); ws.cell(t + 1, 5, f'="de "&{o["escolha"]}')
    ws.freeze_panes = f'A{first}'
    # lista de todos os jogos (oculta)
    wl = wb.create_sheet('Lista')
    for j, (d, p, n, mb, est) in enumerate(ENTRIES, 1):
        wl.cell(j, 1, d); wl.cell(j, 2, p); wl.cell(j, 3, n)
        if mb: wl.cell(j, 4, mb)
        if est: wl.cell(j, 5, 1)
    wl.cell(1, 26, HINT)
    wl.sheet_state = 'hidden'
    # lista da célula: vazia → só a dica; com texto → os jogos começados por esse texto
    rng = f'Lista!$A$1:$A${NE}'
    f = (f'IF(B{first}="",Lista!$Z$1,IF(COUNTIF({rng},B{first}&"*")=0,Lista!$Z$1,'
         f'OFFSET(Lista!$A$1,MATCH(B{first}&"*",{rng},0)-1,0,MIN(COUNTIF({rng},B{first}&"*"),5000),1)))')
    dv = DataValidation(type='list', formula1=f, allow_blank=True, showErrorMessage=False,
                        showInputMessage=True, promptTitle='Nome do jogo', prompt=HINT)
    dv.add(f'B{first}:B{last}'); ws.add_data_validation(dv)
    if nb:
        wi = wb.create_sheet('Jogos incluídos', 1)
        L = json.load(open(f"{site}/data/l/{o['lista']}.json", encoding='utf-8'))
        for i, h in enumerate(['Plataforma', 'Jogo', 'Tamanho'], 1):
            c = wi.cell(1, i, h); c.font = Font(bold=True, color=INK); c.fill = PatternFill('solid', fgColor=GOLD)
        r = 2
        for p, gs in sorted(zip(base['plats'], L['games']), key=lambda x: x[0]['name'].casefold()):
            for g in sorted(gs, key=lambda g: g[0].casefold()):
                wi.cell(r, 1, p['name']); wi.cell(r, 2, g[0])
                mb = g[1] / 1048576 if g[1] else 0
                wi.cell(r, 3, (f'{mb/1024:.1f} GB' if mb >= 1024 else f'{max(mb,1):.0f} MB').replace('.', ',') if mb else '')
                r += 1
        for col, w in zip('ABC', (26, 60, 12)): wi.column_dimensions[col].width = w
        wi.freeze_panes = 'A2'; wi.auto_filter.ref = f'A1:C{r-1}'
    return wb


os.makedirs(f'{site}/xlsx', exist_ok=True)
print('jogos na lista:', NE)
for o in C['opcoes']:
    if not o.get('escolha'): continue
    wb = build(o); fn = f"{site}/xlsx/StarTech-jogos-opcao-{o['id']}.xlsx"; wb.save(fn)
    print(o['id'], os.path.getsize(fn) // 1024, 'KB')
