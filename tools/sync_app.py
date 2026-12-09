"""Sincroniza preços e pesos de data/catalogo.json com a app (Supabase, rpc sync_catalog).

Corre no GitHub Actions (.github/workflows/sync-app.yml). O token vem do segredo
SYNC_TOKEN do repositório; nunca é impresso. Nunca mexe em stock (só na app).
Uso: SYNC_TOKEN=... python3 tools/sync_app.py [data/catalogo.json]
"""
import json, os, sys, urllib.request

URL = 'https://fpbenmfxpttkjckrmenr.supabase.co/rest/v1/rpc/sync_catalog'
K = 'sb_publishable_JcIq3iBCWdl7wsIJAWmwFw_O9ZSK76Q'


def body(C):
    """Mesmo pedido que o atualizar_precos.py (sync_app) monta a partir do catálogo."""
    acc = []
    for c in C['linux'] + C['android']:
        for a in c.get('acessorios', []):
            acc.append({'key': f"{c['id']}|{a['id']}", 'price': a.get('p'), 'g': a.get('g')})
        if c['tipo'] == 'linux' and c.get('peso', {}).get('bolsa'):
            acc.append({'key': f"{c['id']}|bolsa-incluida", 'price': None, 'g': c['peso']['bolsa']})
    for a in C.get('avulsos', []):
        acc.append({'key': f"avulso|{a['id']}", 'price': a.get('p'), 'g': a.get('g')})
    android = []
    for c in C['android']:
        if not c.get('variantes'):
            continue
        d = {'id': c['id'], 'variantes': [v['p'] for v in c['variantes']]}
        b = [a['p'] for a in c.get('acessorios', []) if a['id'] == 'bolsa']
        if b:
            d['bolsa'] = b[0]
        android.append(d)
    return {'linux': [{'id': c['id'], 'precos': c['precos']} for c in C['linux'] if c.get('precos')],
            'android': android, 'acc': acc,
            'opcoes': [{'id': o['id'], 'p': o['p']} for o in C.get('opcoes', []) if o.get('id') and o.get('p') is not None]}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'data/catalogo.json'
    token = os.environ.get('SYNC_TOKEN', '').strip()
    if not token:
        sys.exit('App: falta o segredo SYNC_TOKEN no repositório.')
    C = json.load(open(path, encoding='utf-8'))
    req = urllib.request.Request(URL, method='POST',
                                 data=json.dumps({'p_token': token, 'p': body(C)}).encode(),
                                 headers={'apikey': K, 'Authorization': 'Bearer ' + K, 'Content-Type': 'application/json'})
    r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    if isinstance(r, dict) and r.get('ok') is False:
        sys.exit(f'App: a sincronização foi recusada: {r}')
    print('App sincronizada:', ', '.join(f'{k} {v}' for k, v in r.items() if k != 'ok') if isinstance(r, dict) else r)


if __name__ == '__main__':
    main()
