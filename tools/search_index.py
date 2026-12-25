"""Índice de pesquisa de jogos (data/s.json) a partir de data/l/*.json.
Cada entrada: [nome, plataforma, máscara de listas]. Correr sempre que as listas mudam."""
import json,glob,re,os
ids=sorted(os.path.basename(f)[:-5] for f in glob.glob('data/l/*.json'))
C=json.load(open('data/catalogo.json'));PN={}
for lid,m in C['lists'].items():
    for p in m['plats']: PN[p['id']]=p['name']
G={}
def norm(n): return re.sub(r'\s+',' ',re.sub(r'\s*[\(\[].*?[\)\]]','',n)).strip()
for bi,i in enumerate(ids):
    d=json.load(open(f'data/l/{i}.json'))
    for p,games in zip(d['plats'],d['games']):
        pn=PN.get(p if isinstance(p,str) else p['id'],str(p))
        for g in games:
            n=norm(g[0])
            if len(n)<2: continue
            k=(n.lower(),pn)
            if k not in G: G[k]=[n,pn,0]
            G[k][2]|=1<<bi
out={'lists':ids,'g':sorted(G.values(),key=lambda x:x[0].lower())}
json.dump(out,open('data/s.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(ids),'listas',len(out['g']),'entradas',os.path.getsize('data/s.json')//1024,'KB')
