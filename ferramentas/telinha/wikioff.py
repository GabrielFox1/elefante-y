"""Wikipédia em português sem internet: um arquivo .zim (do site oficial do Kiwix) lido com a libzim.
busca(pergunta, maximo) -> [{'titulo', 'texto', 'url'}]. A libzim (GPL) roda num processo separado. Texto: CC BY-SA 4.0."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

PECAS = Path(os.environ.get('EY_PECAS') or Path(__file__).parents[2] / 'pecas')
MOTOR = r'''
import sys, json, re, unicodedata
from html.parser import HTMLParser
from urllib.parse import quote
def sai(**d): sys.stdout.buffer.write(json.dumps(d).encode()); sys.exit()
try:
    from libzim.reader import Archive
    from libzim.search import Query, Searcher
    from libzim.suggestion import SuggestionSearcher
except Exception: sai(erro='Falta a peça da Wikipédia. Baixe em Adicionar ferramentas.')
arq, pergunta, maximo, letras = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
VAZIAS = set('a o as os um uma de do da dos das no na nos nas em por para com sem e ou que quem qual quais quando onde como porque foi era ser é são sao está esta me sobre diga explique fale quero saber isso esse essa seu sua ao aos à às pelo pela se mais muito funciona funcionam significa aconteceu'.split())
limpa = lambda t: ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if not unicodedata.combining(c))
class Texto(HTMLParser):
    """Só parágrafos, listas e subtítulos; pula tabela, nota e menu."""
    FORA = {'script', 'style', 'table', 'sup', 'figure', 'nav', 'footer'}
    def __init__(s): super().__init__(); s.o, s.fora, s.dentro = [], 0, 0
    def handle_starttag(s, t, a):
        if t in s.FORA: s.fora += 1
        elif t in ('p', 'li', 'h2', 'h3'): s.dentro += 1
    def handle_endtag(s, t):
        if t in s.FORA: s.fora = max(0, s.fora-1)
        elif t in ('p', 'li', 'h2', 'h3'): s.dentro = max(0, s.dentro-1); s.o.append('\n')
    def handle_data(s, d):
        if s.dentro and not s.fora: s.o.append(d)
try:
    a = Archive(arq)
    P = [w for w in re.findall(r'\w+', pergunta) if limpa(w) not in {limpa(v) for v in VAZIAS}] or re.findall(r'\w+', pergunta)
    if not P: sai(itens=[])
    nota = {}
    def soma(caminho, v): nota[caminho] = nota.get(caminho, 0) + v
    # 1) título: a pergunta inteira e pedaços de 3, 2 e 1 palavra
    s = SuggestionSearcher(a)
    for n in (len(P), 3, 2, 1):
        for i in range(0, max(0, len(P)-n+1)):
            alvo = limpa(' '.join(P[i:i+n]))
            for c in s.suggest(' '.join(P[i:i+n])).get_results(0, 8):
                t = limpa(a.get_entry_by_path(c).title)
                if t == alvo: soma(c, 40 + 10*n if n > 1 or len(P) == 1 else 15)  # título de uma palavra só vale menos numa pergunta longa
    # 2) busca no texto inteiro (quando o arquivo tem índice)
    if a.has_fulltext_index:
        S = Searcher(a)
        def procura(consulta, peso):
            for k, c in enumerate(S.search(Query().set_query(consulta)).get_results(0, 20)): soma(getattr(c, 'path', c), peso/(1+k*.25))
        procura(' '.join(P), 30)
        if len(nota) < maximo:  # nada com todas as palavras: tenta uma por uma
            for w in [w for w in P if len(w) > 3][:5]: procura(w, 8)
    achados = {limpa(w) for w in P}; soltas = {limpa(v) for v in VAZIAS}
    for c in nota:  # título que casa inteiro com a pergunta sobe
        t = set(re.findall(r'\w+', limpa(a.get_entry_by_path(c).title))) - soltas; k = len(achados & t)
        if t: nota[c] += 20*k*k/len(t)
    o, vistos = [], set()
    for c in sorted(nota, key=nota.get, reverse=True):
        e = a.get_entry_by_path(c)
        for _ in range(4):
            if e.is_redirect: e = e.get_redirect_entry()
        if e.path in vistos: continue
        vistos.add(e.path); it = e.get_item()
        if 'html' not in it.mimetype or it.size > 5_000_000: continue
        h = Texto(); h.feed(bytes(it.content).decode('utf-8', 'replace')); t = re.sub(r'[ \t\xa0]+', ' ', ''.join(h.o)); t = re.sub(r'\n\s*\n+', '\n', t).strip()
        if not t: continue
        if len(t) > letras: t = t[:letras].rsplit(' ', 1)[0] + '…'
        o.append(dict(titulo=e.title, texto=t, url='https://pt.wikipedia.org/wiki/' + quote(e.title.replace(' ', '_'))))
        if len(o) >= maximo: break
    sai(itens=o)
except SystemExit: raise
except Exception: sai(erro='Não consegui abrir a Wikipédia guardada: o arquivo está quebrado ou incompleto. Baixe de novo.')
'''


def arquivo():
    """O .zim a usar: o de EY_ZIM ou o maior baixado por aqui."""
    if os.environ.get('EY_ZIM'):
        return Path(os.environ['EY_ZIM'])
    L = [
        z
        for z in PECAS.glob('wikioff*/zim/wikipedia_pt_*.zim')
        if (z.parents[1] / 'pronto.txt').exists()
    ]
    return max(L, key=lambda z: z.stat().st_size) if L else None


def _peca():
    return next(
        (
            p
            for p in PECAS.glob('wikioff*')
            if (p / 'pronto.txt').exists() and (p / 'libzim').is_dir()
        ),
        None,
    )


def pronto():
    """(dá para usar?, explicação)."""
    if not _peca() and not importlib.util.find_spec('libzim'):
        return False, 'Falta a peça da Wikipédia.'
    z = arquivo()
    return (True, '') if z and z.is_file() else (False, 'Falta o arquivo da Wikipédia.')


def busca(pergunta, maximo=3, letras=2000):
    if not isinstance(pergunta, str) or not pergunta.strip():
        return []
    ok, por = pronto()
    if not ok:
        raise ValueError(por + ' Baixe em Adicionar ferramentas.')
    amb = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    if _peca():
        amb['PYTHONPATH'] = str(_peca())
    try:
        r = subprocess.run(
            [
                sys.executable.replace('pythonw', 'python'),
                '-X',
                'utf8',
                '-c',
                MOTOR,
                str(arquivo()),
                pergunta[:300].replace('\0', ' '),
                str(max(1, min(int(maximo), 10))),
                str(letras),
            ],
            capture_output=True,
            timeout=180,  # a primeira busca num HD externo passa de 1 minuto
            creationflags=0x08000000,
            env=amb,
            cwd=Path(__file__).parent,
        )
    except subprocess.TimeoutExpired:
        raise ValueError('A busca demorou demais.') from None
    try:
        d = json.loads(r.stdout)
    except ValueError:
        raise ValueError(
            'Não consegui abrir a Wikipédia guardada: o arquivo pode estar quebrado.'
        ) from None
    if 'erro' in d:
        raise ValueError(d['erro'])
    return d['itens']


if __name__ == '__main__':
    import time

    sys.stdout.reconfigure(encoding='utf-8')
    a = time.time()
    try:
        for x in busca(' '.join(sys.argv[1:])):
            print(f"== {x['titulo']} | {x['url']}\n{x['texto'][:300]}\n")
        print(f'({time.time() - a:.1f} s)')
    except ValueError as e:
        print(e)
