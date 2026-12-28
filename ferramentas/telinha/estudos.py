"""Busca em acervos de artigos e livros, todos de graca e sem conta: OpenAlex, Semantic Scholar, DOAJ, CORE, arXiv, Crossref, Open Library, Internet Archive e Wikipedia.
Sai do PC so o que foi pesquisado. Acervo que falha ou recusa por excesso e pulado. Respeita as listas de sites."""

import json
import re
import subprocess

import internet as NET
import sites as ST

COD = r'''
import sys, json, re, html, httpx, xml.etree.ElementTree as X
from concurrent.futures import ThreadPoolExecutor
e = json.loads(sys.stdin.buffer.read()); pt, en = e['pt'], e['en'] or e['pt']
c = httpx.Client(timeout=9, follow_redirects=True, headers={'User-Agent': 'programa-de-estudo/1.0'})
L = lambda s: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', str(s or ''))))).strip()
def g(u, **p): r = c.get(u, params=p); r.raise_for_status(); return r
def it(de, titulo, url, texto='', ano='', autores=(), pdf='', nota='', tipo='artigo'): return dict(de=de, titulo=L(titulo)[:200], url=str(url or ''), texto=L(texto)[:1800], ano=str(ano or '')[:4], autores=[L(a) for a in list(autores)[:3] if a], pdf=str(pdf or ''), nota=nota, tipo=tipo)
def openalex():
    o = []
    for q in dict.fromkeys((pt, en)):
        for w in g('https://api.openalex.org/works', search=q, per_page=5, filter='has_abstract:true').json()['results']:
            i = w.get('abstract_inverted_index') or {}; P = sorted((p, k) for k, v in i.items() for p in v); a = w.get('best_oa_location') or {}
            o.append(it('OpenAlex', w.get('title'), a.get('landing_page_url') or w.get('doi') or w['id'], ' '.join(k for _, k in P), w.get('publication_year'), [x['author']['display_name'] for x in w.get('authorships', [])], a.get('pdf_url'), 'cancelado pela revista' if w.get('is_retracted') else ''))
    return o
def semantic(): return [it('Semantic Scholar', w['title'], w['url'], w.get('abstract'), w.get('year'), [a['name'] for a in w.get('authors') or []], (w.get('openAccessPdf') or {}).get('url')) for w in g('https://api.semanticscholar.org/graph/v1/paper/search', query=en, limit=5, fields='title,year,abstract,url,openAccessPdf,authors').json().get('data') or []]
def doaj():
    from urllib.parse import quote
    o = []
    for w in g('https://doaj.org/api/search/articles/'+quote(pt, safe=''), pageSize=5).json()['results']:
        b = w['bibjson']; l = next((x['url'] for x in b.get('link', []) if x.get('url')), '') or 'https://doaj.org/article/'+w['id']; o.append(it('DOAJ', b.get('title'), l, b.get('abstract'), b.get('year'), [a.get('name') for a in b.get('author', [])], nota='revista aberta'))
    return o
def core(): return [it('CORE', w.get('title'), next((l['url'] for l in w.get('links') or [] if l.get('type') == 'display'), '') or w.get('downloadUrl'), w.get('abstract'), w.get('yearPublished'), [a['name'] for a in w.get('authors') or []], w.get('downloadUrl')) for w in g('https://api.core.ac.uk/v3/search/works', q=pt, limit=5).json()['results']]
def arxiv():
    N = {'a': 'http://www.w3.org/2005/Atom'}; w = [x for x in re.findall(r'\w{3,}', en)][:5]; o = []
    for x in X.fromstring(g('https://export.arxiv.org/api/query', search_query=' AND '.join('all:'+k for k in w), max_results=4, sortBy='relevance').content).findall('a:entry', N):
        u = x.findtext('a:id', '', N).replace('http://', 'https://'); o.append(it('arXiv', x.findtext('a:title', '', N), u, x.findtext('a:summary', '', N), x.findtext('a:published', '', N), [a.findtext('a:name', '', N) for a in x.findall('a:author', N)], u.replace('/abs/', '/pdf/'), 'sem revisão de outros cientistas'))
    return o
def crossref(): return [it('Crossref', (w.get('title') or [''])[0], w['URL'], w.get('abstract'), ((w.get('issued') or {}).get('date-parts') or [['']])[0][0], [(a.get('given', '')+' '+a.get('family', '')).strip() for a in w.get('author', [])]) for w in g('https://api.crossref.org/works', query=pt, rows=5, filter='has-abstract:true').json()['message']['items']]
def openlibrary(): return [it('Open Library', w['title'], 'https://openlibrary.org'+w['key'], 'Livro. '+(' '.join((w.get('subject') or [])[:8])), w.get('first_publish_year'), w.get('author_name') or [], tipo='livro', nota='ficha do livro, sem o texto') for w in g('https://openlibrary.org/search.json', q=pt, limit=3, fields='key,title,author_name,first_publish_year,subject').json()['docs']]
def archive():
    w = ' AND '.join(re.findall(r'\w{4,}', pt)[:3]); J = g('https://archive.org/advancedsearch.php', q=f'({w}) AND mediatype:texts AND licenseurl:*', rows=3, output='json', **{'fl[]': ['identifier', 'title', 'year', 'creator', 'description', 'licenseurl']}).json()['response']['docs'] if w else []
    s = lambda v: ' '.join(v) if isinstance(v, list) else v
    return [it('Internet Archive', s(x.get('title')), 'https://archive.org/details/'+x['identifier'], s(x.get('description')), x.get('year'), [s(x.get('creator'))], tipo='livro', nota='licença declarada por quem enviou') for x in J]
def wikipedia(): return [it('Wikipédia', x['title'], x.get('fullurl'), x.get('extract'), tipo='enciclopédia') for x in sorted((g('https://pt.wikipedia.org/w/api.php', action='query', generator='search', gsrsearch=pt, gsrlimit=3, prop='extracts|info', exintro=1, explaintext=1, exlimit=3, inprop='url', format='json').json().get('query') or {}).get('pages', {}).values(), key=lambda x: x['index'])]
T = [openalex, doaj, core, semantic, arxiv, crossref, wikipedia, openlibrary, archive]
def um(f):
    try: return f.__name__, f(), ''
    except Exception as x: return f.__name__, [], type(x).__name__+' '+str(getattr(getattr(x, 'response', None), 'status_code', ''))
with ThreadPoolExecutor(5) as x: R = list(x.map(um, T))
sys.stdout.buffer.write(json.dumps(R).encode())
'''


def pesquisa(pt, en='', limite=6):
    """Devolve (itens, falhas). Alterna os acervos, tira repetidos e poe na frente quem tem resumo e fala do assunto."""
    import perguntar as PG

    r = subprocess.run(
        [str(NET.PY), '-I', '-c', COD],
        input=json.dumps(dict(pt=pt[:200], en=en[:200])).encode(),
        capture_output=True,
        timeout=45,
        creationflags=0x08000000,
    )
    if r.returncode:
        raise OSError(r.stderr.decode('utf-8', 'replace')[-300:])
    R = json.loads(r.stdout)
    d = ST.le()
    W = {w[:6] for w in re.findall(r'\w{4,}', PG.sem_acento(pt + ' ' + en))}
    o = []
    v = set()
    for k in range(10):
        for _, L, _ in R:
            if k < len(L):
                x = L[k]
                t = re.sub(r'\W+', '', x['titulo'].lower())[:70]
                if not t or t in v or not ST.permitido(x['url'], d):
                    continue
                v.add(t)
                b = PG.sem_acento(x['titulo'] + ' ' + x['texto'])
                tem = {w for w in W if w in b}
                if len(tem) < min(2, len(W)) or (
                    x['tipo'] == 'livro' and not any(w in PG.sem_acento(x['titulo']) for w in W)
                ):
                    continue
                x['nota_'] = (
                    len(tem) / max(1, len(W)) + 0.6 * (len(x['texto']) > 200) - 0.4 * k / 10
                )
                o.append(x)
    o.sort(key=lambda x: -x['nota_'])
    return o[:limite], [n for n, L, f in R if f]


def como_web(L):
    """No formato da busca comum, com ano, autores e acervo no texto, para a IA poder citar."""
    return [
        dict(
            titulo=f"{x['titulo'][:110]} ({x['de']}{', ' + x['ano'] if x['ano'] else ''})",
            url=x['url'],
            texto=f"{x['tipo'].capitalize()} de {x['ano'] or 'data não informada'}. Autores: {', '.join(x['autores']) or 'não informados'}. {('Atenção: ' + x['nota'] + '. ') if x['nota'] else ''}Resumo: {x['texto'] or 'sem resumo'}",
            estudo=True,
        )
        for x in L
        if x['nota'] != 'cancelado pela revista'
    ]
