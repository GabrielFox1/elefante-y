"""Sites em que a pessoa confia e sites proibidos. Vale para toda pesquisa na internet. Fica em bancos/sites.json:
{"pode": ["scielo.br"], "nao": ["exemplo.com"], "so_pode": false}
"nao" vale sempre. "pode" so limita quando so_pode esta ligado. Compara pelo fim do dominio: scielo.br vale para www.scielo.br, nao para scielo.br.outro.com."""
import json, os, re, threading, urllib.parse
from pathlib import Path
ARQ = Path(__file__).parents[2]/'bancos/sites.json'; TR = threading.Lock()
def dominio(s):
    """'https://www.SciELO.br/artigo' -> 'scielo.br'. Vazio se nao for endereco."""
    s = str(s).strip().lower(); h = urllib.parse.urlsplit(s if '://' in s else 'http://'+s).hostname or ''
    try: h = h.rstrip('.').encode('idna').decode()
    except UnicodeError: return ''
    h = h.removeprefix('www.'); return h if re.fullmatch(r'([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z0-9-]{2,}', h) else ''
def le():
    try: d = json.loads(ARQ.read_text('utf-8'))
    except FileNotFoundError: d = {}
    return dict(pode=[x for x in d.get('pode', []) if dominio(x) == x], nao=[x for x in d.get('nao', []) if dominio(x) == x], so_pode=d.get('so_pode') is True)
def grava(d):
    ruins = [str(x)[:80] for k in ('pode', 'nao') for x in (d.get(k) or [])[:200] if str(x).strip() and not dominio(x)]
    if ruins: raise ValueError('Não entendi este endereço: '+', '.join(ruins[:3])+'. Escreva assim: scielo.br')
    n = {k: list(dict.fromkeys(dominio(x) for x in (d.get(k) or [])[:200] if str(x).strip())) for k in ('pode', 'nao')}; n['so_pode'] = d.get('so_pode') is True
    if n['so_pode'] and not n['pode']: raise ValueError('Coloque pelo menos um site de confiança antes de ligar.')
    with TR: t = ARQ.with_suffix('.novo'); t.write_text(json.dumps(n, ensure_ascii=False, indent=1), 'utf-8'); os.replace(t, ARQ)
    return n
def dentro(h, L): return any(h == x or h.endswith('.'+x) for x in L)
def permitido(url, d=None):
    d = d or le(); h = (urllib.parse.urlsplit(url).hostname or '').lower().rstrip('.')
    return bool(h) and url.lower().startswith(('http://', 'https://')) and not dentro(h, d['nao']) and (not d['so_pode'] or dentro(h, d['pode']))
