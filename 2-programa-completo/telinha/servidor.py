"""Telinha do Elefante Y v0: pesquisa, mapa, traduzir e guardar texto. http://127.0.0.1:8767  So aceita este computador."""
import bz2, http.server, json, math, re, subprocess, sys, threading, time, unicodedata, urllib.parse
from collections import Counter
from pathlib import Path
A = Path(__file__).parent; R = A.parents[1]; P = R/'ferramentas/elefante-y-1.1/banco.py'; B = R/'bancos/demonstracao.banco'; NORMAL = None
sys.path.insert(0, str(P.parent)); import banco as Y
sys.path.insert(0, str(A)); import ligacoes as LG, perguntar as PG, conversa as CV, fundo as FD, sites as ST, fontes as FT
NOTAS = R/'bancos/notas'; TRAVA = threading.Lock(); MAPA = {}
PARADAS = set('que para com uma por mais como mas dos das foi ele ella elle ela seu sua seus suas nao sem era aos nas nos pelo pela lhe quando muito ainda sobre entre depois ate isto isso este esta esse essa aquelle aquella aquele aquela tambem assim onde havia tinha ser ter fosse porque nem ou se me eu os as um de da do em no na ao tudo todo toda todos todas outro outra outros outras mesmo mesma alli ali aqui logo agora tao cada sem senao pois nada foram eram estava elles ellas eles elas minha meu dia dias disse casa'.split())
def limpa(w): return ''.join(c for c in unicodedata.normalize('NFD', w.lower()) if not unicodedata.combining(c))
def documentos():
    b = Y.Banco(str(B))
    try: return [(i, n.replace('\\', '/').split('/')[-1].removesuffix('.txt').removesuffix('.pdf'), g, b.original(i)) for i, n, g in b.c.execute("select d.id,d.nome,coalesce(g.nome,'') from doc d left join galho g on g.id=d.galho where d.apagado is null and d.por is null order by d.id").fetchall()]
    finally: b.fecha()
def mapa():
    """Cada livro vira partes; o nome da parte sao as palavras que mais so aparecem nela; liga as partes que falam da mesma coisa."""
    k = (B.stat().st_mtime_ns, LG.ARQ.stat().st_mtime_ns if LG.ARQ.exists() else 0)
    with TRAVA:
        if k in MAPA: return MAPA[k]
        nos, voc = [], []; vistos = {}
        for d, nome, g, t in documentos():
            g = g if g and g != 'tronco' else 'Meus textos'
            if g not in vistos: vistos[g] = f'g{len(vistos)}'; nos.append(dict(id=vistos[g], tipo='galho', nome=g)); voc.append(None)
            L = t.decode('utf-8', 'replace').split('\n'); longo = len(t) > 150_000; n = 10 if longo else 1
            if longo: nos.append(dict(id=f'D{d}', tipo='texto', nome=nome, pai=vistos[g], doc=f'D{d}', a=1, b=len(L))); voc.append(None)
            for x in range(n):
                a, z = len(L)*x//n, len(L)*(x+1)//n; c = Counter(); forma = {}
                for w in re.findall(r'[^\W\d_]{4,}', '\n'.join(L[a:z])):
                    q = limpa(w)
                    if q not in PARADAS: c[q] += 1; forma.setdefault(q, Counter())[w] += 1
                nos.append(dict(id=f'D{d}.{x}' if longo else f'D{d}', tipo='parte' if longo else 'texto', nome='' if longo else nome, pai=f'D{d}' if longo else vistos[g], doc=f'D{d}', a=a+1, b=z, livro=nome if longo else '', _f=forma)); voc.append(c)
        P_ = [i for i, v in enumerate(voc) if v]; df = Counter(w for i in P_ for w in voc[i]); V = {}
        for i in P_:
            v = {w: (1+math.log(n))*math.log(len(P_)/df[w]) for w, n in voc[i].items() if n > 1 and df[w] < len(P_)}; m = math.sqrt(sum(x*x for x in v.values())) or 1; V[i] = {w: x/m for w, x in v.items()}
            top = sorted(v, key=v.get, reverse=True)[:6]; f = nos[i].pop('_f'); nos[i]['nome'] = nos[i]['nome'] or ', '.join(f[w].most_common(1)[0][0] for w in top[:2]) or f"linhas {nos[i]['a']}"; nos[i]['palavras'] = [f[w].most_common(1)[0][0] for w in top]
        lig = [dict(de=n['pai'], para=n['id'], tipo='pai') for n in nos if n.get('pai')]; vis = set()
        for i in P_:
            r = sorted(((sum(x*V[j].get(w, 0) for w, x in V[i].items()), j) for j in P_ if j != i), reverse=True)[:2]
            for s_, j in r:
                if s_ > .05 and (min(i, j), max(i, j)) not in vis:
                    vis.add((min(i, j), max(i, j))); ju = sorted((w for w in V[i] if w in V[j]), key=lambda w: -V[i][w]*V[j][w])[:4]; lig.append(dict(de=nos[i]['id'], para=nos[j]['id'], tipo='assunto', por=ju))
        por = {n['nome']: n['id'] for n in nos if n['tipo'] == 'texto'}
        for x in LG.le()['itens']:
            if x['a'] in por and x['b'] in por: lig.append(dict(de=por[x['a']], para=por[x['b']], tipo=x['quem'], id=x['id'], como=x['como'], prova1=x['prova1'], prova2=x['prova2'], de_nome=x['a']))
        MAPA.clear(); MAPA[k] = dict(nos=nos, lig=lig); return MAPA[k]
def traduz(d, a, z):
    b = Y.Banco(str(B))
    try:
        L = b.original(d).split(b'\n')[a-1:z]; t = b'\n'.join(L); i = b.c.execute('select max(id) from dic').fetchone()[0]; dic = b.dic(i) if i else None; o = []; p = 0; cod = t
        if dic:
            cod = dic.codifica(t); num = {k: n for n, k in enumerate(k for k in dic.inv if len(k) == 2)}
            for m in Y.RE_COD.finditer(t):
                k = dic.cod.get(m[0])
                if k and len(k) > 1:
                    if m.start() > p: o.append([t[p:m.start()].decode('utf-8', 'replace'), 0])
                    o.append([m[0].decode('utf-8', 'replace'), num.get(k[-2:], 0)+1]); p = m.end()
            assert dic.decodifica(cod) == t
        o.append([t[p:].decode('utf-8', 'replace'), 0]); h = bz2.compress(cod, 9)
        return dict(partes=o, normal=len(t), codigos=len(cod), hd=len(h), bruto=''.join(c if c.isprintable() else '·' for c in h.decode('cp1252', 'replace').replace('\ufffd', '·')))
    finally: b.fecha()
def guarda(titulo, texto, galho='Meus textos'):
    n = re.sub(r'[^\w \-]', '', titulo).strip()[:60] or 'Sem nome'; NOTAS.mkdir(exist_ok=True); f = NOTAS/(n+'.txt'); k = 2
    while f.exists(): f = NOTAS/f'{n} {k}.txt'; k += 1
    f.write_text(texto, 'utf-8', newline='\n'); s = roda('guardar', str(f), '--galho', galho); return dict(ok='novos' in s and not s.startswith('0 novos'), nome=f.stem, aviso=s.strip().splitlines()[-1] if s.strip() else 'O programa nao respondeu.')
ESCOLHE = "[Console]::OutputEncoding=[Text.Encoding]::UTF8;Add-Type -AssemblyName System.Windows.Forms;$j=New-Object Windows.Forms.Form;$j.TopMost=$true;$j.ShowInTaskbar=$false;$j.Opacity=0;$j.Show();$d=New-Object Windows.Forms.OpenFileDialog;$d.Filter='PDF|*.pdf';$d.Title='Escolher PDF para o Elefante Y';$d.Multiselect=$true;if($d.ShowDialog($j) -eq 'OK'){$d.FileNames};$j.Close()"
def escolhe_pdf():
    """Janela do Windows para escolher. O PDF nao e copiado nem mudado: so o texto entra no banco."""
    r = subprocess.run(['powershell', '-NoProfile', '-STA', '-Command', ESCOLHE], capture_output=True, timeout=600, creationflags=0x08000000)
    L = [Path(x) for x in r.stdout.decode('utf-8', 'replace').splitlines() if x.lower().endswith('.pdf')][:20]
    return guarda_pdf(L) if L else dict(ok=False, aviso='Nenhum PDF escolhido.')
def guarda_pdf(L):
    o = []; ok = 0
    for f in L:
        if not f.is_file(): o.append(f'{f.name}: não achei o arquivo.'); continue
        try: s = roda('guardar', str(f), '--galho', 'Meus textos', tempo=600)
        except subprocess.TimeoutExpired: o.append(f'{f.name}: demorou demais e não entrou.'); continue
        if re.search(r'\b[1-9]\d* novos', s) or re.search(r'[1-9]\d* versoes novas', s): ok += 1; m = re.search(r'(\d+) figuras ou formulas', s); o.append(f'{f.name}: guardado.'+(f' {m[1]} figuras ou fórmulas ainda sem descrição (total no banco).' if m else ''))
        elif re.search(r'[1-9]\d* ja estavam', s): o.append(f'{f.name}: já estava guardado.'); ok += 1
        else: o.append(f"{f.name}: não entrou. {' '.join(x for x in s.splitlines() if 'NAO GUARDADO' in x or 'motivo' in x.lower())[:200] or s.strip()[-200:]}")
    return dict(ok=ok > 0, aviso=' '.join(o))
def roda(*a, tempo=40):
    r = subprocess.run([sys.executable, '-X', 'utf8', str(P), str(B), *a], capture_output=True, timeout=tempo, creationflags=0x08000000); return r.stdout.decode('utf-8', 'replace')
def buscar(q):
    pal = re.findall(r'[\w@.+-]+', q)[:12]
    if not pal: return dict(itens=[], seg=0)
    t = time.time(); s = roda('buscar', '--', *pal) if pal[0].startswith('-') else roda('buscar', *pal); seg = round(time.time()-t, 2); nome = {}; o = []; aviso = ''
    for l in s.splitlines():
        if m := re.match(r'(D\d+) = (.+)', l): nome[m[1]] = re.sub(r'\.(txt|pdf)$', '', m[2].strip())
        elif m := re.match(r'(D\d+):(\d+)-(\d+)\S* (.*)', l): 
            t = m[4]; on = re.match(r'\(((?:[^()]|\([^()]*\))*)\) ', t); t = t[on.end():] if on else t; fa = re.search(r'\s*\[aqui nao aparece: ([^\]]*)\]\s*$', t)
            o.append(dict(doc=m[1], a=int(m[2]), b=int(m[3]), livro=nome.get(m[1], m[1]), texto=t[:fa.start()] if fa else t, onde=on[1] if on else '', falta=fa[1] if fa else ''))
        elif re.match(r'\[(FORMULA|FIGURA) F\d+', l): pass  # descricao feita por IA: ainda nao aparece na lista
        elif l.strip() and not l.startswith('('): aviso = aviso or l.strip()
    return dict(itens=o, seg=seg, aviso=aviso)
def linhas(d, a, z):
    b = Y.Banco(str(B))
    try:
        t = b.original(d)
        try: t = Y.com_formulas(b, d, t)
        except (ValueError, KeyError, TypeError): pass
        return (t.decode('utf-8', 'replace') if isinstance(t, bytes) else t).split('\n')[a-1:z]
    finally: b.fecha()
def titulos(): return [(f'D{d}', n, len(t) > 150_000) for d, n, g, t in documentos()]
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        if s.headers.get('Host', '').split(':')[0] not in ('127.0.0.1', 'localhost'): return s.send_error(403)
        u = urllib.parse.urlparse(s.path); q = urllib.parse.parse_qs(u.query); t = 'application/json'
        if u.path == '/': b, t = (A/'tela.html').read_bytes(), 'text/html'
        elif u.path == '/info': b = json.dumps(dict(normal=sum(len(x[3]) for x in documentos()), livros=len(documentos()), banco=B.stat().st_size)).encode()
        elif u.path == '/buscar': b = json.dumps(buscar(q.get('q', [''])[0][:200]), ensure_ascii=False).encode()
        elif u.path == '/abrir' and re.fullmatch(r'D\d{1,6}', q.get('d', [''])[0]) and q.get('a', ['x'])[0].isdigit():
            a = int(q['a'][0]); b = json.dumps(dict(texto=roda('abrir', f"{q['d'][0]}:{max(1, a-12)}-{a+30}")), ensure_ascii=False).encode()
        elif u.path == '/sites': b = json.dumps(ST.le(), ensure_ascii=False).encode()
        elif u.path == '/fontes': b = json.dumps(FT.prontas(), ensure_ascii=False).encode()
        elif u.path == '/ias': b = json.dumps(dict(CV.ias(), net=PG.NET.tem())).encode()
        elif u.path == '/mapa': b = json.dumps(mapa(), ensure_ascii=False).encode()
        elif u.path == '/traduz':
            try: d, a, z = (int(q[k][0]) for k in 'daz'); b = json.dumps(traduz(d, max(1, a), min(z, a+60)), ensure_ascii=False).encode()
            except (KeyError, ValueError, TypeError): return s.send_error(400)
        else: return s.send_error(404)
        s.send_response(200); s.send_header('Content-Type', t+'; charset=utf-8'); s.send_header('Cache-Control', 'no-store'); s.end_headers(); s.wfile.write(b)
    def do_POST(s):
        if s.headers.get('Origin') not in ('http://127.0.0.1:8767', 'http://localhost:8767') or 'application/json' not in s.headers.get('Content-Type', ''): return s.send_error(403)
        n = int(s.headers.get('Content-Length') or 0)
        if s.path not in ('/guardar', '/ligar', '/desligar', '/apagar', '/recuperar', '/conversar', '/anotar', '/sites', '/fontes', '/pdf') or not 0 < n < 9_000_000: return s.send_error(400)
        d = json.loads(s.rfile.read(n)); v = lambda k: str(d.get(k, ''))
        if s.path == '/conversar':
            p = v('pergunta').strip()[:4000]; ia = v('ia'); foto = lambda L: [x for x in (L if isinstance(L, list) else [])[:3] if isinstance(x, str) and re.fullmatch(r'[A-Za-z0-9+/]+=*', x)]
            C = CV.ias(); ve = ia in C['ve']; im = foto(d.get('imgs')) if ve else []; hist = [dict(q=str(h.get('q', '')), r=str(h.get('r', '')), imgs=foto(h.get('imgs')) if ve else []) for h in (d.get('hist') if isinstance(d.get('hist'), list) else [])[-4:] if isinstance(h, dict)]
            if not (p or im) or ia not in C['ias']: return s.send_error(400)
            s.send_response(200); s.send_header('Content-Type', 'application/x-ndjson; charset=utf-8'); s.end_headers()
            def solta(e): s.wfile.write(json.dumps(e, ensure_ascii=False).encode()+b'\n'); s.wfile.flush()
            try:
                for e in CV.conversa(p, ia, buscar, linhas, titulos(), d.get('textos') is not False, d.get('net') is True and PG.NET.tem(), hist, im, d.get('revisar') is True, d.get('afundo') is True, v('ia2') if v('ia2') in C['ias'] else '', d['agentes'] if isinstance(d.get('agentes'), int) else 3): solta(e)
            except (BrokenPipeError, ConnectionError): pass
            except (OSError, ValueError, subprocess.TimeoutExpired): solta(dict(erro='A IA parou no meio. Veja se o Ollama está aberto e tente de novo.'))
            return
        try:
            if s.path == '/guardar': r = guarda(v('titulo'), v('texto')) if v('texto').strip() else dict(ok=False, aviso='Escreva alguma coisa primeiro.')
            elif s.path == '/sites':
                if 'confiaveis' in d:  # um botao so: liga ou desliga o filtro. Lista vazia comeca com as 15 prontas; lista ja mexida por ele fica como esta
                    a = ST.le(); d = dict(a, so_pode=d['confiaveis'] is True, pode=a['pode'] or ([x['site'] for x in FT.prontas() if not ST.dentro(x['site'], a['nao'])] if d['confiaveis'] is True else []))
                r = dict(ok=True, **ST.grava(d))
            elif s.path == '/fontes':
                if not v('tema').strip() or v('ia') not in CV.ias()['ias']: raise ValueError('Escreva o tema e escolha uma IA.')
                r = dict(ok=True, fontes=FT.procura(v('tema'), lambda ms, n, esq: json.load(CV.chama(v('ia'), ms, n, False, esq))['message']['content']))
            elif s.path == '/anotar':
                F = [f for f in d.get('F', []) if isinstance(f, dict) and isinstance(f.get('n'), int)]; T = [x for x in d.get('fatos', []) if isinstance(x, dict) and isinstance(x.get('fonte'), int)]
                r = guarda(v('q')[:60], FD.em_texto(v('q')[:400], v('r'), [dict(f, livro=str(f.get('livro', ''))) for f in F], [dict(x, fato=str(x.get('fato', '')), prova=str(x.get('prova', ''))) for x in T], v('ia')), 'Pesquisas da IA') if v('r').strip() else dict(ok=False, aviso='Não há resposta para guardar.')
            elif s.path == '/pdf': r = escolhe_pdf()
            elif s.path == '/ligar': LG.cria(v('a'), v('b'), v('como'), 'pessoa'); r = dict(ok=True)
            elif s.path == '/desligar': LG.apaga(v('id')); r = dict(ok=True)
            elif re.fullmatch(r'D\d{1,6}', v('d')): o = roda(s.path[1:], v('d')); r = dict(ok=bool(o.strip()), aviso=o.strip()[:200])
            else: r = dict(ok=False, aviso='Texto desconhecido.')
        except ValueError as e: r = dict(ok=False, aviso=str(e))
        b = json.dumps(r, ensure_ascii=False).encode(); s.send_response(200); s.send_header('Content-Type', 'application/json; charset=utf-8'); s.end_headers(); s.wfile.write(b)
if __name__ == '__main__': http.server.ThreadingHTTPServer(('127.0.0.1', 8767), H).serve_forever()
