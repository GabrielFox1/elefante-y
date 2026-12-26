"""Pesquisa na internet para a aba Perguntar. Usa a peca ddgs que veio com o Open WebUI (D:/OpenWebUI); nao instala nada.
So roda quando a pessoa liga o botao. O que sai do PC: a pergunta digitada, para os buscadores. Os textos do banco nunca saem."""
import importlib.util, json, subprocess, sys
from pathlib import Path
PY = Path(sys.executable.replace('pythonw', 'python')) if importlib.util.find_spec('ddgs') else Path('D:/OpenWebUI/venv/Scripts/python.exe')  # na versao instalada a peca vem junto
COD = "import sys,json;from ddgs import DDGS;q=json.loads(sys.stdin.buffer.read());sys.stdout.buffer.write(json.dumps(list(DDGS(timeout=8).text(q,region='br-pt',max_results=5,backend='auto'))).encode())"
def tem(): return PY.exists()
def pesquisa(q):
    r = subprocess.run([str(PY), '-I', '-c', COD], input=json.dumps(q[:300]).encode(), capture_output=True, timeout=30, creationflags=0x08000000)
    if r.returncode: raise OSError(r.stderr.decode('utf-8', 'replace')[-300:])
    return [dict(titulo=str(x.get('title', ''))[:120], url=x['href'], texto=str(x.get('body', ''))[:700]) for x in json.loads(r.stdout) if str(x.get('href', '')).startswith(('https://', 'http://'))]
LER = "import sys,json;from ddgs import DDGS;u=json.loads(sys.stdin.buffer.read());sys.stdout.buffer.write(json.dumps(str(DDGS(timeout=8).extract(u,fmt='text_plain').get('content',''))[:200000]).encode())"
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
            if not publico(u): return ''
            r = subprocess.run([str(PY), '-I', '-c', LER], input=json.dumps(u).encode(), capture_output=True, timeout=14, creationflags=0x08000000)
            L = [re.sub(r'\s+', ' ', l).strip() for l in json.loads(r.stdout).split('\n')] if not r.returncode else []
        except (OSError, ValueError, subprocess.TimeoutExpired): return ''
        L = [l for l in L if len(l) > 60]; nota = sorted(range(len(L)), key=lambda i: (-len(W & set(re.findall(r'\w{4,}', L[i].lower()))), i)); o = []; n = 0
        for i in nota:
            if n+len(L[i]) > 1500: continue
            o.append(i); n += len(L[i])
        return '\n'.join(L[i] for i in sorted(o))
    with ThreadPoolExecutor(3) as x: return list(x.map(le, us))
