"""Pesquisa na internet para a aba Perguntar. Usa a peca ddgs que veio com o Open WebUI (D:/OpenWebUI); nao instala nada.
So roda quando a pessoa liga o botao. O que sai do PC: a pergunta digitada, para os buscadores. Os textos do banco nunca saem."""
import importlib.util, json, subprocess, sys, time
from pathlib import Path
import sites as ST
PY = Path(sys.executable.replace('pythonw', 'python')) if importlib.util.find_spec('ddgs') else Path('D:/OpenWebUI/venv/Scripts/python.exe')  # na versao instalada a peca vem junto
COD = "import sys,json;from ddgs import DDGS;q=json.loads(sys.stdin.buffer.read());sys.stdout.buffer.write(json.dumps(list(DDGS(timeout=8).text(q,region='br-pt',max_results=5,backend='auto'))).encode())"
def tem(): return PY.exists()
CACHE = {}
def uma(q):
    """Guarda a resposta por 1 hora: pesquisa repetida nao gasta os buscadores, que recusam quem pede demais."""
    t = time.time()
    if q in CACHE and t-CACHE[q][0] < 3600: return [dict(x) for x in CACHE[q][1]]
    r = uma_(q)
    if r:
        if len(CACHE) > 300: CACHE.clear()
        CACHE[q] = (t, [dict(x) for x in r])
    return r
def uma_(q):
    r = subprocess.run([str(PY), '-I', '-c', COD], input=json.dumps(q[:300]).encode(), capture_output=True, timeout=30, creationflags=0x08000000)
    if r.returncode:
        if b'No results' in r.stderr: return []
        raise OSError(r.stderr.decode('utf-8', 'replace')[-300:])
    return [dict(titulo=str(x.get('title', ''))[:120], url=x['href'], texto=str(x.get('body', ''))[:700]) for x in json.loads(r.stdout) if x.get('href')]
def pesquisa(q):
    """So devolve site permitido. Com a lista de confianca ligada, procura dentro dos sites dela (ate 18, de 3 em 3) e nunca fora."""
    from concurrent.futures import ThreadPoolExecutor
    d = ST.le()
    if not d['so_pode']: return [x for x in uma(q) if ST.permitido(x['url'], d)]
    G = [d['pode'][i:i+3] for i in range(0, min(18, len(d['pode'])), 3)] if len(d['pode']) > 3 else [[s] for s in d['pode']]
    def um(g):
        try: return uma(q+' ('+' OR '.join('site:'+s for s in g)+')' if len(g) > 1 else f'{q} site:{g[0]}')
        except (OSError, ValueError, subprocess.TimeoutExpired): return None
    with ThreadPoolExecutor(3) as e: R = list(e.map(um, G))
    if all(r is None for r in R): raise OSError('sem resposta')
    o = []; v = set()
    for k in range(5):
        for r in R:
            if r and k < len(r) and r[k]['url'] not in v and ST.permitido(r[k]['url'], d): v.add(r[k]['url']); o.append(r[k])
    return o[:6]
# segue os redirecionamentos um por um e confere cada endereco antes de abrir
LER = """
import sys, json, socket, ipaddress; from urllib.parse import urlsplit, urljoin
import httpx; from ddgs import DDGS
e = json.loads(sys.stdin.buffer.read()); u = e['u']; den = lambda h, L: any(h == x or h.endswith('.'+x) for x in L)
def ok(u):
    p = urlsplit(u); h = (p.hostname or '').lower().rstrip('.')
    if p.scheme not in ('http', 'https') or not h or den(h, e['nao']) or (e['so_pode'] and not den(h, e['pode'])): return False
    return all(ipaddress.ip_address(x[4][0]).is_global for x in socket.getaddrinfo(h, None))
with httpx.Client(timeout=6, follow_redirects=False, headers={'User-Agent': 'Mozilla/5.0'}) as c:
    for _ in range(6):
        if not ok(u): sys.exit(3)
        with c.stream('GET', u) as r: l = r.headers.get('location') if r.is_redirect else None
        if not l: break
        u = urljoin(u, l)
    else: sys.exit(3)
sys.stdout.buffer.write(json.dumps(str(DDGS(timeout=8).extract(u, fmt='text_plain').get('content', ''))[:200000]).encode())
"""
def publico(u):
    """So le endereco da internet de verdade, nunca da rede de casa."""
    import ipaddress, socket, urllib.parse
    h = urllib.parse.urlparse(u).hostname or ''
    try: return all(ipaddress.ip_address(x[4][0]).is_global for x in socket.getaddrinfo(h, None))
    except (OSError, ValueError): return False
def paginas(us, q):
    """Le as paginas ao mesmo tempo e devolve, de cada uma, os paragrafos que mais falam da pergunta (ate 1.500 letras)."""
    import re
    from concurrent.futures import ThreadPoolExecutor
    W = {w for w in re.findall(r'\w{4,}', q.lower())}
    def le(u):
        try:
            if not ST.permitido(u) or not publico(u): return ''
            r = subprocess.run([str(PY), '-I', '-c', LER], input=json.dumps(dict(ST.le(), u=u)).encode(), capture_output=True, timeout=14, creationflags=0x08000000)
            L = [re.sub(r'\s+', ' ', l).strip() for l in json.loads(r.stdout).split('\n')] if not r.returncode else []
        except (OSError, ValueError, subprocess.TimeoutExpired): return ''
        L = [l for l in L if len(l) > 60]; nota = sorted(range(len(L)), key=lambda i: (-len(W & set(re.findall(r'\w{4,}', L[i].lower()))), i)); o = []; n = 0
        for i in nota:
            if n+len(L[i]) > 1500: continue
            o.append(i); n += len(L[i])
        return '\n'.join(L[i] for i in sorted(o))
    with ThreadPoolExecutor(3) as x: return list(x.map(le, us))
