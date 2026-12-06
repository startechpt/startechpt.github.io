"""Gera os ficheiros Excel de jogos à escolha (opções C–H) da Star Tech.
Uso: python3 gen_xlsx.py <pasta do site>"""
import json, sys, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.utils import get_column_letter

site = sys.argv[1]
C = json.load(open(f'{site}/data/catalogo.json', encoding='utf-8'))
idx = json.load(open(f'{site}/data/n/index.json', encoding='utf-8'))
NAMES = {}
for g in sorted(set(idx.values())):
    NAMES.update(json.load(open(f'{site}/data/n/{g}.json', encoding='utf-8')))
# tamanhos conhecidos (MB) a partir de todas as listas do site
SIZE = {}
for lid, meta in C['lists'].items():
    fn = f'{site}/data/l/{lid}.json'
    if not os.path.exists(fn): continue
    L = json.load(open(fn, encoding='utf-8'))
    for p, gs in zip(meta['plats'], L['games']):
        for g in gs:
            if g[1]: SIZE.setdefault((p['name'], g[0]), round(g[1] / 1048576, 1))
PLATS = [p for p in C['android_plats'] if not p.startswith('Outra')]
GOLD = 'D6AD55'; INK = '1B1408'
thin = Side(style='thin', color='CCCCCC')

def build(o):
    wb = Workbook(); ws = wb.active; ws.title = 'Jogos'
    base = C['lists'].get(o['lista']) if o.get('lista') else None
    nb = base['n'] if base else 0
    ws.column_dimensions['A'].width = 5; ws.column_dimensions['B'].width = 26
    ws.column_dimensions['C'].width = 52; ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 20; ws.column_dimensions['F'].width = 34
    ws['B1'] = f"STAR TECH · Jogos à escolha — Opção {o['id']} ({o['nome']})"; ws['B1'].font = Font(bold=True, size=14)
    ws['B2'] = (f"Máximo: {o['escolha']} jogos · até {o['maxgb']} GB no total"
                + (f" · + {nb} jogos base já incluídos (folha «Jogos incluídos»)" if nb else " · não inclui jogos base"))
    ws['B3'] = "1) Escolhe a plataforma. 2) Na coluna «Nome do jogo» começa a escrever e escolhe na lista (no Excel 365 a lista filtra enquanto escreves). Também podes escrever qualquer nome."
    ws['D6'] = '? = tamanho desconhecido'; ws['D6'].font = Font(italic=True, color='888888', size=9)
    ws['B4'] = "O tamanho aparece quando conhecemos o jogo" + (" e a coluna «Já incluído?» avisa se ele já vem nos jogos base." if nb else ".") + " Depois importa este ficheiro no site ou envia-o com o pedido."
    ws['B5'] = "Se a lista ultrapassar o espaço máximo, entramos em contacto para ajustar."
    for r in range(2, 6): ws[f'B{r}'].alignment = Alignment(wrap_text=False)
    H = 7
    heads = ['Nº', 'Plataforma', 'Nome do jogo', 'Tamanho', 'Já incluído?' if nb else '', 'Observações (versão, região, idioma…)']
    for i, h in enumerate(heads, 1):
        c = ws.cell(H, i, h); c.font = Font(bold=True, color=INK); c.fill = PatternFill('solid', fgColor=GOLD)
    first, last = H + 1, H + o['escolha']
    for i in range(o['escolha']):
        r = first + i
        ws.cell(r, 1, i + 1)
        ws.cell(r, 4, f'=IF(G{r}>0,IF(G{r}>=1024,FIXED(G{r}/1024,1)&" GB",FIXED(MAX(G{r},1),0)&" MB"),IF(C{r}="","","?"))').alignment = Alignment(horizontal='right')
        if nb: ws.cell(r, 5, f'=IF(C{r}="","",IF(COUNTIFS(\'Jogos incluídos\'!$A:$A,B{r},\'Jogos incluídos\'!$B:$B,C{r})>0,"✓ já vem incluído",""))')
        ws.cell(r, 7, f'=IF(C{r}="",0,IFERROR(VLOOKUP(B{r}&"|"&C{r},Tamanhos!$A:$B,2,FALSE),0))')
        for col in range(1, 7): ws.cell(r, col).border = Border(bottom=thin)
    ws.column_dimensions['G'].hidden = True
    t = last + 2
    ws.cell(t, 2, 'Total (jogos com tamanho conhecido)').font = Font(bold=True)
    ws.cell(t, 4, f'=FIXED(SUM(G{first}:G{last})/1024,1)&" GB"'); ws.cell(t, 4).font = Font(bold=True); ws.cell(t, 4).alignment = Alignment(horizontal='right')
    ws.cell(t, 5, f'="de "&{o["maxgb"]}&" GB"')
    ws.cell(t + 1, 2, 'Jogos na lista'); ws.cell(t + 1, 4, f'=COUNTA(C{first}:C{last})'); ws.cell(t + 1, 5, f'="de "&{o["escolha"]}')
    ws.freeze_panes = f'A{first}'
    # folhas auxiliares
    wp = wb.create_sheet('Plataformas'); wn = wb.create_sheet('Nomes'); wt = wb.create_sheet('Tamanhos')
    col = 0
    for i, p in enumerate(PLATS, 1):
        names = sorted(set(NAMES.get(p, [])), key=str.casefold)
        rng = f'N_{i}'
        wp.cell(i, 1, p); wp.cell(i, 2, rng)
        if names:
            col += 1; L = get_column_letter(col)
            wn.cell(1, col, p)
            for j, n in enumerate(names, 2): wn.cell(j, col, n)
            wb.defined_names[rng] = DefinedName(rng, attr_text=f"Nomes!${L}$2:${L}${len(names)+1}")
        else:
            wb.defined_names[rng] = DefinedName(rng, attr_text="Nomes!$ZZ$1")
    keys = sorted(SIZE.items())
    for j, ((p, n), mb) in enumerate(keys, 1):
        wt.cell(j, 1, f'{p}|{n}'); wt.cell(j, 2, mb)
    for w in (wp, wn, wt): w.sheet_state = 'hidden'
    dv = DataValidation(type='list', formula1=f'=Plataformas!$A$1:$A${len(PLATS)}', allow_blank=True,
                        showErrorMessage=True, errorTitle='Plataforma', error='Escolhe uma plataforma da lista.')
    dv.add(f'B{first}:B{last}'); ws.add_data_validation(dv)
    dv2 = DataValidation(type='list', formula1=f'INDIRECT(VLOOKUP($B{first},Plataformas!$A:$B,2,FALSE))', allow_blank=True,
                         showErrorMessage=True, errorStyle='information', errorTitle='Nome do jogo',
                         error='Este nome não está na nossa lista desta plataforma. Se tens a certeza do nome, carrega em OK.')
    dv2.add(f'C{first}:C{last}'); ws.add_data_validation(dv2)
    if nb:
        wi = wb.create_sheet('Jogos incluídos', 1)
        meta = base; L = json.load(open(f"{site}/data/l/{o['lista']}.json", encoding='utf-8'))
        for i, h in enumerate(['Plataforma', 'Jogo', 'Tamanho'], 1):
            c = wi.cell(1, i, h); c.font = Font(bold=True, color=INK); c.fill = PatternFill('solid', fgColor=GOLD)
        r = 2
        for p, gs in sorted(zip(meta['plats'], L['games']), key=lambda x: x[0]['name'].casefold()):
            for g in sorted(gs, key=lambda g: g[0].casefold()):
                wi.cell(r, 1, p['name']); wi.cell(r, 2, g[0])
                mb = g[1] / 1048576 if g[1] else 0
                wi.cell(r, 3, (f'{mb/1024:.1f} GB' if mb >= 1024 else f'{max(mb,1):.0f} MB').replace('.', ',') if mb else '')
                r += 1
        wi.column_dimensions['A'].width = 26; wi.column_dimensions['B'].width = 60; wi.column_dimensions['C'].width = 12
        wi.freeze_panes = 'A2'; wi.auto_filter.ref = f'A1:C{r-1}'
    return wb

os.makedirs(f'{site}/xlsx', exist_ok=True)
for o in C['opcoes']:
    if not o.get('escolha'): continue
    wb = build(o); fn = f"{site}/xlsx/StarTech-jogos-opcao-{o['id']}.xlsx"; wb.save(fn)
    print(o['id'], os.path.getsize(fn) // 1024, 'KB')
