"""Banco compacto: guarda textos em pouco espaco, devolve identico e acha o trecho certo.

  py -3.14 -X utf8 banco.py BANCO guardar  ARQUIVO_OU_PASTA...
  py -3.14 -X utf8 banco.py BANCO buscar   palavras  comeco*  [--frase | --todas | --qualquer] [--inteiro]
       Melhor jeito, medido: 8 a 14 palavras soltas, com sinonimos e termos provaveis (em ingles tambem, se o texto puder ser).
       --frase: exatamente assim. --todas: so com todas. --qualquer: ordena por palavras raras e etiquetas. --inteiro: trechos longos
  py -3.14 -X utf8 banco.py BANCO abrir    D3            (inteiro)  | D3:40-80 (linhas) | D3 --para copia.txt
  py -3.14 -X utf8 banco.py BANCO mapa     [D3 | N2 | palavras] [--desenho]
  py -3.14 -X utf8 banco.py BANCO resumir  --titulo T --resumo R --aponta D3:1-40 [--liga N1 --como "leva a"]
  py -3.14 -X utf8 banco.py BANCO ligar    N1 N2 --como "leva a"
  py -3.14 -X utf8 banco.py BANCO encurtar D3 --de curta.txt [--lingua en]   (guarda a versao curta ao lado do original)
  py -3.14 -X utf8 banco.py BANCO curta    D3   |  curta            (sem nada: mostra as regras da notacao)
  py -3.14 -X utf8 banco.py BANCO codigo   criar 1 "Jose Cardoso" | trocar 1 "Joao" | remover 1 | listar
  py -3.14 -X utf8 banco.py BANCO traduzir ida|volta ARQUIVO        (ou - para ler do teclado)
  py -3.14 -X utf8 banco.py BANCO painel                            (abre a tela dos codigos no navegador)
  py -3.14 -X utf8 banco.py BANCO etiquetas faltam | proxima | pular | refazer | regra   [D3] [--galho X]
  py -3.14 -X utf8 banco.py BANCO galhos  |  galho mover D3 "Historia do Brasil"  |  galho renomear "A" "B"
  py -3.14 -X utf8 banco.py BANCO apagar D3  (sai da busca) | recuperar D3 | limpar  (tira de vez do disco) | apagar N2 | desligar N1 N2
  py -3.14 -X utf8 banco.py BANCO substituir D3 D9                  (D3 passa a aparecer como antigo)
  py -3.14 -X utf8 banco.py BANCO listar | conferir
  py -3.14 -X utf8 banco.py BANCO compactar                       (refaz tudo, com os parecidos juntos)
  py -3.14 -X utf8 banco.py BANCO temperatura | arrumar [--dias 30] | esfriar [--galho X] [--apertado] | esquentar [--galho X]
       Frio ocupa menos e abre mais devagar. arrumar: esfria o que ficou 30 dias parado e esquenta o que foi lido em 3 dias diferentes.

Galho = assunto. --galho X em guardar, buscar, listar e etiquetas. Sem ele: guarda no "geral" e busca em todos.
Com --com-codigos: guardar entende os codigos do arquivo; abrir e buscar respondem com codigos e legenda.
D = documento original. N = no do mapa (resumo curto que aponta para o original).
Formato explicado em memoria/compactacao/entregas/2026-12-25_formato-v1.md
"""
import argparse, bisect, bz2, hashlib, lzma, math, os, re, sqlite3, sys, time, unicodedata, zlib
from collections import Counter, OrderedDict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache
from compression import zstd
from codigos import Codigos, valida

# QUENTE: bloco de 256 KB, abre em milesimos de segundo. FRIO: ate 8 MB de blocos apertados juntos (um "lote"); para ler um
# bloco abre-se o lote. A numeracao, a busca e o mapa nao mudam: so muda onde o texto do bloco esta guardado.
BLOCO = 256 << 10
LOTES = {'forte': 8 << 20, 'apertado': 512 << 10}      # apertado = compactador proprio, dezenas de segundos para abrir
XZ = [{'id': lzma.FILTER_LZMA2, 'preset': 9 | lzma.PRESET_EXTREME, 'dict_size': 1 << 24, 'lc': 4, 'lp': 0, 'pb': 0, 'nice_len': 273, 'mf': lzma.MF_BT4, 'depth': 1000}]
# programa e som apertam mais com um filtro antes; o lote guarda qual foi usado
FILTROS = {3: XZ, 6: [{'id': lzma.FILTER_X86}] + XZ, 7: [{'id': lzma.FILTER_DELTA, 'dist': 4}] + XZ}
def aperta_lote(x, tx):
    """Texto: o menor entre xz e bz2 (livro costuma preferir bz2). O resto: xz com cada filtro."""
    op = [(f, lzma.compress(x, lzma.FORMAT_RAW, filters=FILTROS[f])) for f in ((3,) if tx else FILTROS)] + [(8, bz2.compress(x, 9))]
    return min(op, key=lambda y: len(y[1]))
def abre_lote(m, z): return bz2.decompress(z) if m == 8 else lzma.decompress(z, lzma.FORMAT_RAW, filters=FILTROS[m]) if m in FILTROS else desaperta(z)
XZI = [{'id': lzma.FILTER_LZMA2, 'preset': 9 | lzma.PRESET_EXTREME, 'dict_size': 1 << 17, 'lc': 3, 'lp': 0, 'pb': 0}]
DIAS_FRIO = 30             # sem uso por tantos dias: pode esfriar
DIAS_QUENTE = 3            # lido em tantos dias diferentes dentro desse prazo: vale esquentar
LOTE_MINIMO = 1 << 20      # nao vale fazer lote com menos texto que isso
ARRUMA_POR_VEZ = 64 << 20  # quanto a arrumacao automatica mexe de cada vez
def hoje(): return int(time.time() // 86400)
TREINA_A_PARTIR = 512 << 10  # abaixo disso a lista de palavras ocupa mais do que economiza
SEM_LISTA_ATE = 1536 << 10  # banco com menos texto que isso nao guarda a lista da busca: abre tudo e procura, que da na mesma
MAX_PALAVRA = 40           # o indice guarda so o comeco de "palavras" gigantes
MAX_BLOCOS_BUSCA = 150     # teto de blocos abertos por busca (avisa quando corta)
BLOCOS_PROCURA = 30        # quantos blocos a busca --qualquer abre, comecando pelos mais promissores
JANELA = 1500              # tamanho do trecho que recebe nota
MIOLO = 260                # letras de cada resultado na resposta curta
PONTOS_ETIQUETA = .3       # quanto vale a etiqueta que aponta para o trecho (medido na prova de busca)
BLOCOS_BASTAM = 12         # depois disso, para se ja achou o dobro do pedido com todas as palavras juntas
PASSO = 1 << 20            # as pecas do bloco 7 sao numeradas a partir de 7 * PASSO: cada galho cresce sem mexer nos outros
GALHO_PROPRIO = 1 << 20    # galho menor que isso nem tenta ter dicionario proprio
APP_ID = 0x42414E43        # "BANC"

class Erro(Exception): pass

ESQUEMA = """
create table meta(chave text primary key, valor) without rowid;
create table dic(id integer primary key, palavras blob);
create table galho(id integer primary key, nome text unique, dic int);
create table bloco(id integer primary key, galho int, primeira int, n int, metodo int, dic int, pecas blob, z blob, lote int, parte int, texto int, dia int);
create table lote(id integer primary key, metodo int, dic int, partes blob, z blob, quebras blob);
create table uso(bloco integer primary key, dia int, vezes int);
create table raiz(id integer primary key, caminho text unique);
create table doc(id integer primary key, raiz int, nome text, sha blob, tam int, texto int, data int, mapa blob, versao int, entrada blob, galho int, apagado int, por int);
create table ind(seg int, termo text, z blob, primary key(seg,termo)) without rowid;
create table no(id integer primary key, titulo text, resumo text, doc int, l1 int, l2 int);
create table curta(doc int, lingua text, metodo int, dic int, z blob, primary key(doc,lingua)) without rowid;
create table codigo(codigo text, texto text, desde int, ate int);
create table liga(de int, para int, como text, primary key(de,para)) without rowid;
"""

# ---------- numeros curtos ----------
def varint(ns):
    o = bytearray()
    for n in ns:
        while n > 127: o.append(n & 127 | 128); n >>= 7
        o.append(n)
    return bytes(o)

def le_varint(b, i=0, quantos=None):
    r = []; n = s = 0
    while i < len(b) and (quantos is None or len(r) < quantos):
        c = b[i]; i += 1; n |= (c & 127) << s; s += 7
        if c < 128: r.append(n); n = s = 0
    return r, i

# ---------- palavra -> codigo (a ideia do "elefante vira Y") ----------
# O proprio programa acha as ate 9.984 palavras que mais compensam. Cada uma vira 2 bytes; o primeiro e um byte que
# texto comum nao usa. Se ele aparecer no original, leva 0xC0 na frente. 0xC1 = trocar maiuscula/minuscula da 1a letra
# (assim "Casa" e "casa" gastam um codigo so).
PAL = rb'(?:[A-Za-z]|[\xc3-\xc5][\x80-\xbf]){3,}'
PRIMEIROS = bytes([*range(0xf5, 0x100), *(b for b in range(1, 32) if b not in (9, 10, 13))])
_CL = b''.join(b'\\x%02x' % b for b in PRIMEIROS)
RE_COD = re.compile(PAL + rb'|[\xc0\xc1' + _CL + rb']')
RE_DEC = re.compile(rb'(?s)(\xc0.|\xc1?[' + _CL + rb'].)')
def outra_caixa(w): return bytes((w[0] ^ 32,)) + w[1:] if w[0] < 128 else None

class Dic:
    def __init__(self, palavras):
        self.cod = c = {}; self.inv = {b'\xc0' + bytes((i,)): bytes((i,)) for i in range(256)}
        ps = palavras.split(b'\n') if palavras else []; cs = [bytes((PRIMEIROS[i // 256], i % 256)) for i in range(len(ps))]
        for w, k in zip(ps, cs): c[w] = k; self.inv[k] = w
        for w, k in zip(ps, cs):
            o = outra_caixa(w)
            if o: self.inv[b'\xc1' + k] = o; c.setdefault(o, b'\xc1' + k)
    def codifica(self, t):
        g = self.cod.get
        return RE_COD.sub(lambda m: g(m[0]) or (b'\xc0' + m[0] if len(m[0]) == 1 else m[0]), t)
    def decodifica(self, t):
        s = RE_DEC.split(t); s[1::2] = map(self.inv.__getitem__, s[1::2]); return b''.join(s)

def treina(amostras):
    """Acha as palavras que mais compensam. -> lista (uma por linha) ou None"""
    c = Counter(w for t in amostras for w in re.findall(PAL, t)); junta = {}
    for w, n in c.items():
        o = outra_caixa(w); m = c.get(o, 0) if o else 0
        if n > m or n == m and (not o or w > o): junta[w] = n + m
    top = [w for w, n in sorted(junta.items(), key=lambda x: (-x[1] * (len(x[0]) - 2), x[0])) if n > 3][:len(PRIMEIROS) * 256]
    top.sort(key=lambda w: (-junta[w], w)); return b'\n'.join(top) or None

# ---------- palavras sem acento e sem maiuscula ----------
@lru_cache(None)
def letra(c):
    if ord(c) >= 0x2500: return c.lower()
    return ''.join(x for x in unicodedata.normalize('NFD', c.lower()) if not unicodedata.combining(x))
def norma(s): return ''.join(map(letra, s))
@lru_cache(1)
def variantes():
    v = {}
    for i in range(0x30, 0x2500):
        c = chr(i)
        if c.isalnum(): v.setdefault(letra(c), []).append(c)
    return v
RE_PAL = re.compile(r'[\w\u0300-\u036f]+')
@lru_cache(200_000)
def partes_da_palavra(w): return tuple(p for x in w.split('_') if (p := norma(x)[:MAX_PALAVRA]))
def palavras(t): return {p for w in set(RE_PAL.findall(t)) for p in partes_da_palavra(w)}
def re_palavra(w):
    return ''.join('[' + re.escape(''.join(variantes().get(c, [c, c.upper()] if len(c.upper()) == 1 else [c]))) + '][\u0300-\u036f]*' for c in w)

# ---------- cortar em pecas: o corte depende do conteudo, entao mudar uma linha nao muda o resto ----------
def corta(t):
    r = []; ini = p = 0; n = len(t)
    while p < n:
        f = t.find(b'\n', p) + 1 or n; tam = f - ini
        if tam > 16384:
            if p > ini: r.append(t[ini:p]); ini = p; continue
            k = max(t.rfind(b' ', ini, ini + 16384) + 1, ini)
            if k < ini + 8192:
                k = ini + 16384
                while k > ini + 16380 and t[k] & 0xC0 == 0x80: k -= 1
            r.append(t[ini:k]); ini = p = k; continue
        if tam >= 1500 and zlib.crc32(t[p:f]) % 2500 < f - p: r.append(t[ini:f]); ini = f
        p = f
    if ini < n: r.append(t[ini:])
    return r

# Texto tirado de PDF tem uma quebra de linha no fim de cada linha impressa ("palavra \n"). No frio, a quebra sai e fica so a
# conta de quantas palavras havia em cada linha; na volta ela e posta de novo no mesmo lugar.
RE_QUEBRA = re.compile(rb'(?<=[^\s])(?:( )| \n)(?=[^\s])'); RE_ESPACO = re.compile(rb'(?<=[^\s]) (?=[^\s])')
def cheio_de_quebras(t): return len(re.findall(rb'[^\s] \n[^\s]', t)) * 200 > len(t)     # pelo menos uma a cada 200 letras
def tira_quebras(t):
    o = []; ns = []; n = i = 0
    for m in RE_QUEBRA.finditer(t):
        if m[1]: n += 1
        else: ns.append(n); n = 0; o.append(t[i:m.start()]); i = m.end()
    o.append(t[i:]); return b' '.join(o), varint(ns)
def poe_quebras(t, f):
    ns = iter(le_varint(f)[0]); q = next(ns, None); o = []; n = i = 0
    if q is None: return t
    for m in RE_ESPACO.finditer(t):
        if n < q: n += 1; continue
        o += [t[i:m.start()], b' \n']; i = m.end(); n = 0; q = next(ns, None)
        if q is None: break
    return b''.join(o) + t[i:]
def empacota(x): return min((b'z' + zstd.compress(x, 19), b'x' + lzma.compress(x, lzma.FORMAT_RAW, filters=XZI)), key=len)
def desempacota(x): return zstd.decompress(x[1:]) if x[:1] == b'z' else lzma.decompress(x[1:], lzma.FORMAT_RAW, filters=XZI)
def eh_texto(t): return b'\0' not in t

def aperta(x):
    import apertado
    z = apertado.compacta(x)
    if apertado.abre(z, len(x)) != x: raise Erro('Falha interna: o modo apertado nao voltou identico. Nada foi gravado.')
    return varint([len(x)]) + z
def desaperta(z):
    import apertado
    try: (n,), i = le_varint(z, 0, 1); return apertado.abre(z[i:], n)
    except Exception: return None
def processos(n): return ProcessPoolExecutor(min(12, max(1, (os.cpu_count() or 4) - 2), max(1, n)))

class Banco:
    def __init__(self, caminho, criar=False):
        novo = not os.path.exists(caminho) or os.path.getsize(caminho) == 0
        if novo and not criar: raise Erro(f'Nao achei o banco: {caminho}')
        self.caminho = caminho; self.c = c = sqlite3.connect(caminho, timeout=30, isolation_level=None)
        try:
            c.execute('pragma synchronous=full')
            if novo:
                c.execute('pragma page_size=512'); c.execute('begin immediate')
                if not c.execute('select count(*) from sqlite_master').fetchone()[0]:
                    for s in ESQUEMA.split(';'): c.execute(s)
                    c.execute(f'pragma application_id={APP_ID}'); c.execute('pragma user_version=8')
                c.execute('commit')
            if c.execute('pragma application_id').fetchone()[0] != APP_ID: raise Erro('Esse arquivo nao e um banco desta ferramenta.')
            if c.execute('pragma user_version').fetchone()[0] != 8: raise Erro('Banco de outra versao do formato.')
        except sqlite3.DatabaseError as e: c.close(); raise Erro(f'Arquivo ilegivel como banco: {e}')
        except Erro: c.close(); raise
        self.cache = OrderedDict(); self.dics = {}; self._ini = None
        self.lotes = OrderedDict(); self._pal = None
    def fecha(self): self.c.close()

    # ----- blocos -----
    def dic(self, i):
        if i not in self.dics:
            x = self.c.execute('select palavras from dic where id=?', (i,)).fetchone()
            if not x: raise Erro(f'Falta o dicionário {i}, a chave destes textos. Sem ele eles não abrem. Use uma cópia do banco.')
            self.dics[i] = Dic(desempacota(x[0]))
        return self.dics[i]
    # metodo = jeito * 2 + (1 se tem palavra-codigo). Jeitos: 0 zstd, 1 bz2, 5 sem compactar
    def descompacta(self, metodo, dic, z):
        j = metodo >> 1
        if j == 0: t = zstd.decompress(z)
        elif j == 1: t = bz2.decompress(z)
        elif j == 5: t = z
        else: raise Erro(f'Metodo {metodo} desconhecido.')
        return self.dic(dic).decodifica(t) if metodo & 1 else t
    def compacta(self, t, dic):
        """Escolhe o menor jeito e confere na hora que volta identico."""
        d = self.dics[dic] if dic else None; fs = [(0, t)] + ([(1, d.codifica(t))] if d else []); op = []
        for k, x in fs:
            if d and not k and eh_texto(t): continue            # em texto, com palavra-codigo sempre fica menor
            op += [(k, zstd.compress(x, 19)), (2 + k, bz2.compress(x, 9))]
        m, z = min(op, key=lambda x: len(x[1]))
        if len(z) > .98 * len(t): m, z = 10, t                  # foto, video, zip: ja vem apertado; compactar so gastaria tempo
        if self.descompacta(m, dic, z) != t: raise Erro('Falha interna: o bloco nao voltou identico. Nada foi gravado.')
        return m, z
    def compacta_varios(self, textos, dic):
        with ThreadPoolExecutor(min(12, os.cpu_count() or 4)) as ex: return list(ex.map(lambda t: self.compacta(t, dic), textos))
    def bloco(self, i):
        """-> (bytes, primeira peca, onde comeca cada peca)"""
        if i in self.cache: self.cache.move_to_end(i); return self.cache[i]
        r = self.c.execute('select primeira,n,metodo,dic,pecas,z,lote,parte from bloco where id=?', (i,)).fetchone()
        if not r: raise Erro(f'Bloco {i} sumiu: banco danificado.')
        tam, _ = le_varint(r[4], 0, r[1]); pos = [0]
        for x in tam: pos.append(pos[-1] + x)
        v = self.cache[i] = (self.descompacta(r[2], r[3], r[5]) if r[5] is not None else self.do_lote(r[6], r[7]), r[0], pos)
        if len(self.cache) > 64: self.cache.popitem(False)
        return v

    # ----- quente e frio -----
    def do_lote(self, l, parte):
        if l not in self.lotes:
            r = self.c.execute('select metodo,dic,partes,z,quebras from lote where id=?', (l,)).fetchone()
            if not r: raise Erro(f'Lote {l} sumiu: banco danificado.')
            x = abre_lote(r[0], r[3])
            if x is None: raise Erro(f'Lote {l} nao abre: banco danificado.')
            self.poe_lote(l, r, x)
        self.lotes.move_to_end(l); x, pos, com, dic, qs = self.lotes[l]; t = x[pos[parte]:pos[parte + 1]]; t = self.dic(dic).decodifica(t) if com[parte] else t
        return poe_quebras(t, qs[parte]) if qs else t
    def poe_lote(self, l, r, x):
        p, _ = le_varint(r[2]); pos = [0]
        for q in p: pos.append(pos[-1] + (q >> 1))
        if pos[-1] != len(x): raise Erro(f'Lote {l} com tamanho errado: banco danificado.')
        qs = None
        if r[4]:
            f = desempacota(r[4]); qs = []; i = 0
            while i < len(f): (n,), i = le_varint(f, i, 1); qs.append(f[i:i + n]); i += n
        self.lotes[l] = x, pos, [q & 1 for q in p], r[1], qs
        while sum(len(y[0]) for y in self.lotes.values()) > 64 << 20 and len(self.lotes) > 1: self.lotes.popitem(False)
    def adianta(self):
        """Lote apertado abre muito devagar: quando vai precisar de todos, abre varios ao mesmo tempo."""
        ls = [r for r in self.c.execute('select id,metodo,dic,partes,z,quebras from lote where metodo=4').fetchall() if r[0] not in self.lotes][:120]
        if len(ls) > 1:
            with processos(len(ls)) as ex:
                for r, x in zip(ls, ex.map(desaperta, [r[4] for r in ls])):
                    if x is not None: self.poe_lote(r[0], r[1:], x)
    def sem_lentos(self, ordem):
        """Na busca, deixa passar so um lote apertado: cada um leva segundos para abrir."""
        a = {b: l for b, l in self.c.execute('select b.id,lote from bloco b join lote l on l.id=lote where b.z is null and l.metodo=4')}; um = None; r = []
        for i in ordem:
            if i in a and a[i] not in self.lotes:
                if um is None: um = a[i]
                if a[i] != um: continue
            r.append(i)
        return r
    def esfriar(self, blocos=None, jeito='forte', sobra=.1):
        """Em dois passos: 1) grava o lote ao lado do que ja existe; 2) rele do disco, compara, e so entao solta o texto quente.
        Se cair no meio, o texto quente continua la. -> quantos blocos esfriaram"""
        c = self.c; quer = None if blocos is None else set(blocos); por = {}; volta = []
        c.execute('begin immediate')
        try:
            c.execute('delete from lote where id not in(select lote from bloco where lote is not null)')
            if jeito == 'apertado': self.faz_lista()             # lote apertado demora demais para procurar abrindo tudo
            for i, g, m, l, tx in c.execute('select id,galho,metodo,lote,texto from bloco where z is not null order by id').fetchall():
                if quer is not None and i not in quer or m == 10: continue          # 10 = ja nao compacta, nada a ganhar
                if l: volta.append(i)                            # esfriou antes e o lote ainda vale: basta conferir e soltar
                else: por.setdefault((g, tx), []).append(i)
            grupos = []
            for (g, tx), ids in por.items():
                dic = self.dic_do_galho(g) if tx else None; lote = []; n = 0
                for i in ids:
                    t = len(self.bloco(i)[0])
                    if lote and n + t > LOTES[jeito]: grupos.append((dic, lote, tx)); lote = []; n = 0
                    lote.append(i); n += t
                if lote: grupos.append((dic, lote, tx))
            def monta(g, quebras=False):
                dic, ids, tx = g; xs = []; ps = []; qs = []
                for i in ids:
                    t = self.bloco(i)[0]; o = t
                    if quebras:
                        t, f = tira_quebras(t) if cheio_de_quebras(t) else (t, b''); qs.append(varint([len(f)]) + f)
                        if poe_quebras(t, f) != o: return None
                    x = self.dic(dic).codifica(t) if dic and eh_texto(t) else t; xs.append(x); ps.append(len(x) << 1 | (x is not t))
                return dic, ids, varint(ps), b''.join(xs), tx, empacota(b''.join(qs)) if qs else None
            def de_pdf(g): return g[2] and any(cheio_de_quebras(self.bloco(i)[0]) for i in g[1])
            def lotes():
                if jeito == 'apertado':
                    M = [monta(g) for g in grupos]
                    if M:
                        with processos(len(M)) as ex: yield from ((m, 4, z) for m, z in zip(M, ex.map(aperta, [m[3] for m in M])))
                else:
                    for k in range(0, len(grupos), 4):
                        G = grupos[k:k + 4]; M = [monta(g) for g in G]; pdf = [g for g in G if de_pdf(g)]
                        with ThreadPoolExecutor(4) as ex: R = [(m, *y) for m, y in zip(M, ex.map(lambda m: aperta_lote(m[3], m[4]), M))]
                        for n, g in enumerate(G):
                            q = monta(g, True) if g in pdf else None
                            if q and (y := aperta_lote(q[3], True)) and len(y[1]) + len(q[5]) < len(R[n][2]): R[n] = (q, *y)
                        yield from R
            for (dic, ids, ps, _, _, qb), f, z in lotes():
                if len(z) + len(qb or b'') >= c.execute(f"select sum(length(z)) from bloco where id in({','.join(map(str, ids))})").fetchone()[0]: continue   # nao ficou menor
                l = c.execute('insert into lote(metodo,dic,partes,z,quebras) values(?,?,?,?,?)', (f, dic, ps, z, qb)).lastrowid
                c.executemany('update bloco set lote=?,parte=? where id=?', [(l, k, i) for k, i in enumerate(ids)]); volta += ids
            c.execute('commit')
        except BaseException:
            if c.in_transaction: c.execute('rollback')
            raise
        self.cache.clear(); self.lotes.clear(); self.adianta(); c.execute('begin immediate')     # segundo passo
        try:
            for i in sorted(volta):
                r = c.execute('select metodo,dic,z,lote,parte from bloco where id=?', (i,)).fetchone()
                if r and r[2] is not None and r[3]:
                    if self.do_lote(r[3], r[4]) != self.descompacta(*r[:3]): raise Erro(f'O bloco {i} nao voltou identico do lote frio. O texto quente foi mantido.')
                    c.execute('update bloco set z=null where id=?', (i,))
            c.execute('commit')
        except BaseException:
            if c.in_transaction: c.execute('rollback')
            raise
        self.cache.clear(); self.dics.clear(); self.encolhe(sobra); return len(volta)
    def esquentar(self, blocos=None):
        """Grava de novo o texto quente. O lote frio fica: se esfriar outra vez sem mudar, nao precisa apertar de novo."""
        c = self.c; quer = None if blocos is None else set(blocos); self.adianta(); c.execute('begin immediate')
        try:
            ids = [(i, g) for i, g in c.execute('select id,galho from bloco where z is null order by lote,parte').fetchall() if quer is None or i in quer]
            for k in range(0, len(ids), 48):
                for g in {g for _, g in ids[k:k + 48]}:
                    dic = self.dic_do_galho(g); js = [i for i, h in ids[k:k + 48] if h == g]
                    if dic: self.dic(dic)
                    for i, (m, z) in zip(js, self.compacta_varios([self.bloco(i)[0] for i in js], dic)): c.execute('update bloco set z=?,metodo=?,dic=? where id=?', (z, m, dic if m & 1 else None, i))
            c.execute('commit')
        except BaseException:
            if c.in_transaction: c.execute('rollback')
            raise
        if quer is None: c.execute('update bloco set lote=null,parte=null'); c.execute('delete from lote'); self.encolhe()   # tudo quente: a copia fria so ocuparia lugar
        return len(ids)
    def marca_uso(self, blocos):
        """No maximo uma gravacao pequena por bloco por dia. Se o banco estiver ocupado, deixa para la."""
        c = self.c; h = hoje(); novos = [i for i in set(blocos) if not c.execute('select 1 from uso where bloco=? and dia=?', (i, h)).fetchone()]
        if not novos: return
        try: c.execute('begin immediate')
        except sqlite3.OperationalError: return
        c.executemany('insert into uso values(?,?,1) on conflict(bloco) do update set vezes=case when dia<? then 1 else vezes+1 end,dia=excluded.dia', [(i, h, h - DIAS_FRIO) for i in novos]); c.execute('commit')
    def arrumar(self, dias=DIAS_FRIO, limite=None):
        """Esquenta o que foi lido em varios dias e esfria o que ficou parado. -> (esquentou, esfriou)"""
        c = self.c; h = hoje()
        q = [i for i, in c.execute('select b.id from bloco b join uso u on u.bloco=b.id where z is null and u.dia>=? and vezes>=?', (h - dias, DIAS_QUENTE))]
        f = {}; n = 0
        for i, g, l in c.execute('select b.id,galho,lote from bloco b left join uso u on u.bloco=b.id where z is not null and metodo<>10 and max(coalesce(b.dia,0),coalesce(u.dia,0))<? order by b.id', (h - dias,)).fetchall():
            if limite and n >= limite: break
            f.setdefault((g, bool(l)), []).append(i); n += BLOCO
        fr = [i for (g, l), ids in f.items() if l or len(ids) * BLOCO >= LOTE_MINIMO for i in ids]
        a = self.esquentar(q) if q else 0; b = self.esfriar(fr, sobra=.25) if fr else 0; c.execute("insert or replace into meta values('arrumado',?)", (h,)); return a, b
    def encolhe(self, sobra=.1):
        """Devolve ao disco o espaco vazio. Regrava o arquivo todo, entao so quando a sobra vale a pena."""
        livre, pg = (self.c.execute(f'pragma {x}').fetchone()[0] for x in ('freelist_count', 'page_count'))
        if livre > 16 and livre > pg * sobra: self.c.execute('vacuum')
    def blocos_das_linhas(self, d, l1, l2):
        r = set(); n = 1
        for a, q in self.corridas(self.c.execute('select mapa from doc where id=?', (d,)).fetchone()[0]):
            k = self.pecas(a, q).count(b'\n')
            if n <= l2 and n + k >= l1: r.add(a // PASSO)
            n += k
        return r
    def blocos_do_doc(self, d):
        r = self.c.execute('select mapa from doc where id=?', (d,)).fetchone(); return {a // PASSO for a, _ in self.corridas(r[0])} if r else set()
    def inicios(self):
        if self._ini is None:
            x = self.c.execute('select primeira,id from bloco order by id').fetchall(); self._ini = [a for a, _ in x], [b for _, b in x]
        return self._ini
    def pecas(self, a, n):
        """bytes das pecas a .. a+n-1"""
        ini, ids = self.inicios(); r = []
        while n:
            k = bisect.bisect_right(ini, a) - 1
            if k < 0: raise Erro('Peca sem bloco: banco danificado.')
            t, p, pos = self.bloco(ids[k]); j = min(n, len(pos) - 1 - (a - p))
            if j <= 0: raise Erro('Peca sem bloco: banco danificado.')
            r.append(t[pos[a - p]:pos[a - p + j]]); a += j; n -= j
        return b''.join(r)
    def corridas(self, mapa): v, _ = le_varint(mapa); return list(zip(v[::2], v[1::2]))
    def original(self, doc):
        r = self.c.execute('select mapa from doc where id=?', (doc,)).fetchone()
        if not r: raise Erro(f'Nao existe D{doc}.')
        return b''.join(self.pecas(a, n) for a, n in self.corridas(r[0]))

    # ----- tronco e galhos -----
    def meta(self, k):
        x = self.c.execute('select valor from meta where chave=?', (k,)).fetchone(); return x[0] if x else None
    def novo_dic(self, d): return self.c.execute('insert into dic(palavras) values(?)', (empacota(d),)).lastrowid
    def dic_do_galho(self, g):
        x = self.c.execute('select dic from galho where id=?', (g,)).fetchone(); return x[0] if x and x[0] else self.meta('tronco')
    def galho(self, nome, criar=False):
        """Acha o galho sem ligar para maiuscula e acento."""
        nome = ' '.join(nome.split())
        for i, n in self.c.execute('select id,nome from galho'):
            if norma(n) == norma(nome): return i
        if not criar: raise Erro(f'Nao existe o galho "{nome}". Veja: galhos.')
        if not nome or len(nome) > 80: raise Erro('Nome de galho vazio ou longo demais.')
        return self.c.execute('insert into galho(nome) values(?)', (nome,)).lastrowid

    # ----- guardar -----
    def guardar(self, itens, amostra=None, total=0, ids=None, traduz=None, galho=None):
        """itens: gera (raiz, nome, funcao que le os bytes). Tudo entra junto ou nada entra."""
        c = self.c; c.execute('begin immediate')
        try: r = self._guardar(itens, amostra, total, ids or {}, traduz, galho); c.execute('commit')
        except BaseException:
            if c.in_transaction: c.execute('rollback')
            self.cache.clear(); self._ini = None; self.dics.clear(); raise
        self.encolhe(); return r
    def _guardar(self, itens, amostra, total, ids, traduz, galho):
        c = self.c; self.cache.clear(); self._ini = None; self.dics.clear()
        self.lotes.clear(); did = self.meta('tronco')
        ja = c.execute('select coalesce(sum(tam),0) from doc').fetchone()[0]
        if not did and amostra and ja + total >= TREINA_A_PARTIR:
            d = treina(amostra())
            if d: did = self.novo_dic(d); c.execute("insert or replace into meta values('tronco',?)", (did,))
        gid = self.galho(galho or 'geral', True); did = self.dic_do_galho(gid)
        if did: self.dic(did)
        vistos = {}; ult = {}; maior = 0                       # impressao digital curta -> numero da peca
        for i, g, p, n, b, tx in c.execute('select id,galho,primeira,n,pecas,texto from bloco order by id'):
            _, k = le_varint(b, 0, n); maior = i
            if g == gid: ult[bool(tx)] = i
            for j in range(n): vistos.setdefault(b[k + 6 * j:k + 6 * j + 6], p + j)
        docs = {}; shas = {}
        for i, rz, nm, s, m, tx, gd in c.execute('select d.id,r.caminho,nome,sha,mapa,texto,galho from doc d join raiz r on r.id=raiz order by d.id'):
            docs[os.path.normcase(os.path.join(rz, nm))] = i, s, gd; shas[s] = m, tx
        entradas = {}
        if traduz:
            for rz, nm, e in c.execute('select r.caminho,nome,entrada from doc d join raiz r on r.id=raiz where entrada is not null and d.id in(select max(id) from doc group by raiz,nome)'): entradas.setdefault(os.path.normcase(os.path.join(rz, nm)), set()).add(e)
        # dois blocos abertos: um para texto, outro para o que nao e texto (foto no meio atrapalharia o texto)
        mem = {}; fila = []; post = {}; aberto = {}
        def abre_bloco(tx):
            nonlocal maior
            maior += 1; aberto[tx] = dict(id=maior, prox=maior * PASSO, pecas=[], velhas=0, tam=0)
        for tx, i in ult.items():                                # o ultimo bloco deste galho ainda tem espaco: reabre e completa
            t, p, pos = self.bloco(i)
            if len(t) < BLOCO * 3 // 4:
                k = len(pos) - 1; ps = [(p + j, t[pos[j]:pos[j + 1]], False) for j in range(k)]; mem.update((n, b) for n, b, _ in ps); aberto[tx] = dict(id=i, prox=p + k, pecas=ps, velhas=k, tam=len(t))
        def solta():
            for (i, ps, v, etx), (m, z) in zip(fila, self.compacta_varios([b''.join(b for _, b, _ in f[1]) for f in fila], did) if fila else ()):
                c.execute('insert or replace into bloco values(?,?,?,?,?,?,?,?,null,null,?,?)', (i, gid, ps[0][0], len(ps), m, did if m & 1 else None,
                    varint(len(b) for _, b, _ in ps) + b''.join(hashlib.sha256(b).digest()[:6] for _, b, _ in ps), z, etx, hoje()))
                self.cache.pop(i, None)
                for w in palavras('\n'.join(b.decode('utf-8', 'replace') for _, b, tx in ps[v:] if tx)): post.setdefault(w, []).append(i)
                for n, _, _ in ps: mem.pop(n, None)
            fila.clear(); self._ini = None
        def fecha_bloco(tx):
            a = aberto.pop(tx, None)
            if a and len(a['pecas']) > a['velhas']: fila.append((a['id'], a['pecas'], a['velhas'], tx))
            if len(fila) * BLOCO >= 6 << 20: solta()
        rel = dict(novos=0, iguais=0, versoes=0, bytes=0, sem_busca=[], falhas=[], mudaram=0); trocas = []; raizes = {}; extra = {}
        for rz, nome, le in itens:
            try: t = le()
            except OSError as e: rel['falhas'].append(f'{nome}: {e.strerror}'); continue
            vs = en = None
            if traduz and eh_texto(t):
                try: vs, en, t = traduz(t)
                except UnicodeDecodeError: pass
                if en in entradas.get(os.path.normcase(os.path.join(rz, nome)), ()): rel['iguais'] += 1; continue
            sha = hashlib.sha256(t).digest(); ch = os.path.normcase(os.path.join(rz, nome)); velho = docs.get(ch)
            if velho and velho[1] == sha and not ids and c.execute('update doc set apagado=null where id=? and apagado is not null', (velho[0],)).rowcount: rel['novos'] += 1; continue   # estava marcado para apagar e voltou
            if velho and velho[1] == sha and not ids:
                if galho and velho[2] != gid: c.execute('update doc set galho=? where raiz=(select raiz from doc where id=?) and nome=(select nome from doc where id=?)', (gid, velho[0], velho[0])); rel['mudaram'] += 1
                else: rel['iguais'] += 1
                continue
            tx = eh_texto(t)
            if sha in shas: mapa = shas[sha][0]
            else:
                cor = []
                for p in corta(t):
                    h = hashlib.sha256(p).digest()[:6]; n = vistos.get(h)
                    if n is not None and (mem[n] if n in mem else self.pecas(n, 1)) != p: n = None   # digital igual, texto diferente
                    if n is None:
                        a = aberto.get(tx)
                        if a and a['tam'] and (a['tam'] + len(p) > BLOCO or len(a['pecas']) >= PASSO - 1): fecha_bloco(tx); a = None
                        if not a: abre_bloco(tx); a = aberto[tx]
                        n = a['prox']; a['prox'] += 1; vistos.setdefault(h, n); mem[n] = p; a['pecas'].append((n, p, tx)); a['tam'] += len(p)
                    elif tx: extra[n] = p                          # peca repetida: pode ter entrado antes por arquivo sem busca
                    if cor and cor[-1][0] + cor[-1][1] == n: cor[-1][1] += 1
                    else: cor.append([n, 1])
                mapa = varint(x for q in cor for x in q); shas[sha] = mapa, tx
            if rz not in raizes:
                c.execute('insert or ignore into raiz(caminho) values(?)', (rz,)); raizes[rz] = c.execute('select id from raiz where caminho=?', (rz,)).fetchone()[0]
            i, dt, vs, en, ap, por = ids.get((rz, nome, sha)) if ids else (None, int(time.time()), vs, en, None, None)
            i = c.execute('insert into doc values(?,?,?,?,?,?,?,?,?,?,?,?,?)', (i, raizes[rz], nome, sha, len(t), tx, dt, mapa, vs, en, gd := gid if galho or not velho else velho[2], ap, por)).lastrowid
            if velho and not ids: trocas.append((velho[0], i))
            docs[ch] = i, sha, gd; rel['versoes' if velho else 'novos'] += 1; rel['bytes'] += len(t)
            if not tx: rel['sem_busca'].append(nome)
        fecha_bloco(True); fecha_bloco(False); solta()
        if extra:
            ini, idb = self.inicios(); porb = {}
            for n, p in extra.items(): porb.setdefault(idb[bisect.bisect_right(ini, n) - 1], []).append(p)
            for b, ps in porb.items():
                for w in palavras('\n'.join(p.decode('utf-8', 'replace') for p in ps)): post.setdefault(w, []).append(b)
        if self.meta('lista'):
            if post: self.grava_indice(post)
        elif c.execute('select coalesce(sum(tam),0) from doc where texto=1').fetchone()[0] > SEM_LISTA_ATE: self.faz_lista()
        rel['etiquetas'] = [self.leva_etiquetas(a, b) for a, b in trocas]
        return rel
    def leva_etiquetas(self, velho, novo):
        """Texto mudou: a etiqueta cujo trecho continua igual passa a apontar para a versao nova. -> quantas precisam ser refeitas"""
        nos = self.c.execute('select id,l1,l2 from no where doc=? and l1 is not null', (velho,)).fetchall()
        if not nos: return 0
        a = self.original(velho).split(b'\n'); t = b'\n' + self.original(novo) + b'\n'; ruins = 0
        for n, l1, l2 in nos:
            x = b'\n' + b'\n'.join(a[l1 - 1:l2]) + b'\n'; k = t.find(x)
            if k < 0 or t.find(x, k + 1) >= 0: ruins += 1; continue
            l = t.count(b'\n', 0, k) + 1; self.c.execute('update no set doc=?,l1=?,l2=? where id=?', (novo, l, l + l2 - l1, n))
        return ruins

    # ----- indice: palavra -> blocos onde ela aparece -----
    def grava_indice(self, post):
        c = self.c; post = {w: sorted(set(l)) for w, l in post.items()}
        peso = sum(map(len, post.values()))
        while True:                                              # junta com listas anteriores de tamanho parecido
            s = c.execute('select max(seg) from ind').fetchone()[0]
            if s is None: break
            velho = {}
            if c.execute('select sum(length(z)) from ind where seg=?', (s,)).fetchone()[0] > peso * 4 + 4096: break
            for z, in c.execute('select z from ind where seg=? order by termo', (s,)): velho.update(self.balde(z))
            for w, l in velho.items(): post[w] = sorted({*l, *post[w]}) if w in post else l
            c.execute('delete from ind where seg=?', (s,)); peso = sum(map(len, post.values()))
        seg = (s or 0) + 1; ws = []; n = 0
        for w in sorted(post) + [None]:
            if ws and (w is None or n > 24000): c.execute('insert into ind values(?,?,?)', (seg, ws[0], self.faz_balde(ws, post))); ws = []; n = 0
            if w: ws.append(w); n += len(w) // 2 + len(post[w]) + 2
    # Um balde tem 5 fitas separadas (cada uma se repete do seu jeito, e assim ocupa menos): letras iguais a palavra anterior,
    # resto da palavra, em quantos blocos (1 ou mais), o bloco de quem aparece em um so, e as listas dos outros.
    # Palavra que esta em quase todo bloco guarda so os blocos onde ela NAO esta.
    @staticmethod
    def faz_balde(ws, post):
        a = []; s = []; q = []; u = []; l = []; ant = ''; fim = max(post[w][-1] for w in ws)
        for w in ws:
            k = 0; m = min(len(ant), len(w))
            while k < m and ant[k] == w[k]: k += 1
            a.append(k); s.append(w[k:]); ant = w; L = post[w]; q.append(len(L) > 1)
            if len(L) == 1: u.append(L[0])
            else:
                tudo = 2 * len(L) > fim; L = sorted(set(range(1, fim + 1)) - set(L)) if tudo else L
                l.append(len(L) * 2 + tudo); l += [y - x for x, y in zip([0] + L, L)]
        o = [varint([fim, len(ws)])]
        for f in (varint(a), '\n'.join(s).encode(), bytes(q), varint(u), varint(l)):
            z = min((zstd.compress(f, 19), lzma.compress(f, lzma.FORMAT_RAW, filters=XZI)), key=len); o += [varint([len(z)]), z]
        return b''.join(o)
    @staticmethod
    def balde(z):
        (fim, _), i = le_varint(z, 0, 2); F = []
        while i < len(z): (n,), i = le_varint(z, i, 1); f = z[i:i + n]; i += n; F.append(zstd.decompress(f) if f[:4] == b'\x28\xb5\x2f\xfd' else lzma.decompress(f, lzma.FORMAT_RAW, filters=XZI))
        a, _ = le_varint(F[0]); s = F[1].decode().split('\n'); u = iter(le_varint(F[3])[0]); l, _ = le_varint(F[4]); r = {}; w = ''; k = 0
        for p, e, varios in zip(a, s, F[2]):
            w = w[:p] + e
            if not varios: r[w] = [next(u)]; continue
            n = l[k] >> 1; L = []; x = 0
            for d in l[k + 1:k + 1 + n]: x += d; L.append(x)
            r[w] = sorted(set(range(1, fim + 1)) - set(L)) if l[k] & 1 else L; k += 1 + n
        return r
    def pesquisaveis(self): return {q for m, in self.c.execute('select mapa from doc where texto=1') for a, n in self.corridas(m) for q in range(a, a + n)}
    def palavras_dos_blocos(self):
        """Le tudo e separa as palavras de cada bloco. So das pecas que pertencem a algum texto."""
        ps = self.pesquisaveis()
        for i in sorted({p // PASSO for p in ps}): t, p, pos = self.bloco(i); yield i, palavras('\n'.join(t[pos[j]:pos[j + 1]].decode('utf-8', 'replace') for j in range(len(pos) - 1) if p + j in ps))
    def faz_lista(self):
        if self.meta('lista'): return
        post = {}; self.adianta()
        for i, ws in self.palavras_dos_blocos():
            for w in ws: post.setdefault(w, []).append(i)
        self.c.execute("insert or replace into meta values('lista',1)")
        if post: self.grava_indice(post)
    def onde(self, w, comeco=False):
        r = set(); c = self.c
        if not self.meta('lista'):                               # banco pequeno: as palavras saem do proprio texto, uma vez por comando
            v = c.execute('pragma data_version').fetchone()[0], c.total_changes
            if self._pal is None or self._pal[0] != v: self._pal = v, dict(self.palavras_dos_blocos())
            return {i for i, ws in self._pal[1].items() if (any(x.startswith(w) for x in ws) if comeco else w in ws)}
        for s, in c.execute('select distinct seg from ind').fetchall():
            q = c.execute('select max(termo) from ind where seg=? and termo<=?', (s, w)).fetchone()[0] or ''
            for t, z in c.execute('select termo,z from ind where seg=? and termo>=? order by termo', (s, q)):
                if t > w and not (comeco and t.startswith(w)): break
                b = self.balde(z)
                if not comeco: r.update(b.get(w, ())); break
                for k, l in b.items():
                    if k.startswith(w): r.update(l)
        return r

    # ----- buscar -----
    def buscar(self, consulta, quantos=5, tudo=True, galho=None):
        """-> (resultados, blocos abertos, blocos possiveis). Resultado: (nota, doc, linha, trecho, versao antiga?, 1, primeira e ultima linha do trecho)"""
        alvos = []
        for frase, solta in re.findall(r'"([^"]+)"|(\S+)', consulta):
            ps = [norma(x) for w in RE_PAL.findall(frase or solta) for x in w.split('_')]; ps = [p for p in ps if p]
            if not ps: continue
            com = not frase and solta.endswith('*'); bl = None
            for j, p in enumerate(ps):
                o = self.onde(p[:MAX_PALAVRA], com and j == len(ps) - 1); bl = o if bl is None else bl & o
            corpo = r'[\W_]+'.join(re_palavra(p) for p in ps); fim = '' if com else r'(?![^\W_])'
            alvos.append((re.compile((r'(?<![^\W_])' if len(ps) > 1 else '') + corpo + fim), bl))
        if not alvos: raise Erro('Escreva pelo menos uma palavra para buscar.')
        nb = max(1, self.c.execute('select count(*) from bloco').fetchone()[0])
        peso = [math.log(1 + nb / (1 + len(b))) + .1 for _, b in alvos]; nota = Counter()
        for (_, b), p in zip(alvos, peso):
            for i in b: nota[i] += p
        cand = set.intersection(*(b for _, b in alvos)) if tudo else set(nota)
        docs = self.donos(galho); meus = None; so_vivos = galho or self.c.execute('select 1 from doc where apagado is not null').fetchone()
        if so_vivos:
            meus = sorted({q for l in docs for _, cs in l for q in cs}); ini, idb = self.inicios(); fica = {idb[bisect.bisect_right(ini, a) - 1] for a, _ in meus}; cand = {i for i in cand if i in fica}
        def meu(p): k = bisect.bisect_right(meus, (p, 1 << 60)) - 1; return any(a <= p < a + n for a, n in meus[max(0, k - 8):k + 1])
        ordem = sorted(cand, key=lambda i: (-nota[i], i * 2654435761 % (1 << 32))); achados = []; J = 600; abertos = 0
        emenda = {a for l in docs for _, cs in l for a, _ in cs}   # pecas onde comeca outro assunto: nao juntar palavras por cima
        for i in self.sem_lentos(ordem[:MAX_BLOCOS_BUSCA]):
            # ja ha resultados de sobra com todas as palavras juntas: abrir o resto so gastaria tempo
            if abertos >= BLOCOS_BASTAM and sum(x[0] >= sum(peso) for x in achados) >= 2 * quantos: break
            if not tudo and len(achados) >= quantos and nota[i] < sorted(achados, reverse=True)[quantos - 1][0] / 1.3: break
            abertos += 1; t, ini, prim = self.texto(i); oc = []; muda = [x for j, x in enumerate(ini[:-1]) if prim + j in emenda]
            for k, (r, _) in enumerate(alvos): oc += [(m.start(), m.end(), k) for m in r.finditer(t) if not (m.start() and t[m.start() - 1].isalnum())]
            oc = [x for x in oc if bisect.bisect_right(muda, x[0]) == bisect.bisect_right(muda, x[1] - 1)]
            if meus is not None: oc = [x for x in oc if meu(prim + bisect.bisect_right(ini, x[0]) - 1)]
            if tudo:                                              # todas as palavras no mesmo documento, nao so no mesmo bloco
                tem = {}
                for x in oc: tem.setdefault(bisect.bisect_right(muda, x[0]), set()).add(x[2])
                oc = [x for x in oc if len(tem[bisect.bisect_right(muda, x[0])]) == len(alvos)]
            oc.sort(); melhor = []; a = 0; ct = Counter()
            for f, (s, e, k) in enumerate(oc):                   # janela de 600 letras com mais palavras da busca
                ct[k] += 1
                while s - oc[a][0] > J or bisect.bisect_right(muda, s) != bisect.bisect_right(muda, oc[a][0]):
                    ct[oc[a][2]] -= 1; a += 1
                n = sum(peso[x] * (1 + .1 * min(ct[x] - 1, 2)) for x in range(len(alvos)) if ct[x] > 0); melhor.append((n, oc[a][0], e))
            usados = []
            for n, s, e in sorted(melhor, key=lambda x: (-x[0], x[1], x[2] - x[1])):
                q = bisect.bisect_right(muda, s)
                if all(q != o or e + 300 < x or s > y + 300 for o, x, y in usados):
                    usados.append((q, s, e)); achados.append((n, i, s, e))
                    if len(usados) == max(3, quantos): break
        achados.sort(key=lambda x: (-x[0], x[1], x[2])); res = []
        for n, i, s, e in achados:
            if len(res) >= quantos * 3: break
            t, ini, prim = self.texto(i); j = bisect.bisect_right(ini, s) - 1; dono = self.dono(docs, prim + j)
            if not dono: continue
            d, antigo, antes = dono; linha = 1 + sum(self.pecas(x, y).count(b'\n') for x, y in antes) + t.count('\n', ini[j], s)
            pa = ini[j]; pz = ini[j + 1] - 1
            x = max(pa, s - 120); y = min(max(pz, e), max(e + 120, x + 400))
            while pa < x < s and not t[x - 1].isspace(): x += 1
            while e < y < pz and not t[y].isspace(): y -= 1
            l1 = linha - t.count('\n', x, s); res.append((n * (.5 if antigo else 1), d, linha, re.sub(r'\s+', ' ', t[x:y]).strip(), antigo, 1, l1, l1 + t.count('\n', x, y)))
        res.sort(key=lambda x: -x[0])                            # versao antiga ou substituida vai para baixo
        return res[:quantos], abertos, len(cand)
    def procurar(self, consulta, quantos=5, galho=None, etiqueta=None):
        """Busca --qualquer: aceita qualquer palavra e poe na frente o trecho com mais palavras raras da pergunta (conta BM25).
        Vale a palavra exata e tambem o comeco dela ("vendemos" ajuda a achar "vender"). -> (resultados, blocos abertos, possiveis)
        Resultado: (nota, doc, linha, trecho, versao antiga?, parte da pergunta que o trecho cobre de 0 a 1, primeira e ultima linha da janela, texto dela)"""
        ws = list(dict.fromkeys(p[:MAX_PALAVRA] for w in RE_PAL.findall(consulta) for x in w.split('_') if (p := norma(x))))[:40]
        if not ws: raise Erro('Escreva pelo menos uma palavra para buscar.')
        nb = self.c.execute('select count(*) from bloco').fetchone()[0]; onde = {w: self.onde(w) for w in ws}
        fortes = [w for w in ws if len(w) > 3 or len(onde[w]) < .9 * nb]   # "que", "de", "um" estao em todo lugar: so gastam tempo
        ws = fortes or ws; com = {w: w[:5] for w in ws if len(w) > 3}; onde = {w: onde[w] for w in ws} | {'~' + p: self.onde(p, True) for p in set(com.values())}
        raro = lambda n, t: math.log(1 + (t - n + .5) / (n + .5)); nota = Counter()
        for t, bs in onde.items():
            for i in bs: nota[i] += raro(len(bs), nb)
        docs = self.donos(galho); emenda = {a for l in docs for _, cs in l for a, _ in cs}; meus = None; so_vivos = galho or self.c.execute('select 1 from doc where apagado is not null').fetchone()
        if so_vivos:
            meus = sorted({q for l in docs for _, cs in l for q in cs}); ini, idb = self.inicios(); fica = {idb[bisect.bisect_right(ini, a) - 1] for a, _ in meus}; nota = Counter({i: v for i, v in nota.items() if i in fica})
        def meu(p): k = bisect.bisect_right(meus, (p, 1 << 60)) - 1; return any(a <= p < a + n for a, n in meus[max(0, k - 8):k + 1])
        ordem = sorted(nota, key=lambda i: (-nota[i], i))[:BLOCOS_PROCURA]; ordem = self.sem_lentos(ordem)
        ini1 = {}                                                # comeco -> palavras da pergunta que comecam assim
        for w in ws: ini1.setdefault(com.get(w, w), []).append(w)
        ls = sorted(ini1, key=lambda l: (-len(l), l)); pri = [c for l in ls for c in variantes().get(l[0], [l[0], l[0].upper()])]
        reg = re.compile('[' + re.escape(''.join(sorted(set(pri)))) + r'](?<![^\W_].)(?:' + '|'.join('((?<=[' + re.escape(''.join(variantes().get(l[0], [l[0], l[0].upper()]))) + '])[\u0300-\u036f]*' + re_palavra(l[1:]) + ')' for l in ls) + r')((?:[^\W_]|[\u0300-\u036f])*)', re.S)
        jan = []; tem = Counter(); abertos = Counter()
        for i in ordem:
            t, ini, prim = self.texto(i); np = len(ini) - 1; ct = {}; achou = {}
            seg = [j for j in range(np) if j == 0 or prim + j in emenda] + [np]; base = [(ini[a], ini[b] - 1, a) for a, b in zip(seg, seg[1:]) if meus is None or meu(prim + a)]; com0 = [x[0] for x in base]
            for m in reg.finditer(t):
                k = bisect.bisect_right(com0, m.start()) - 1
                if k < 0 or m.start() >= base[k][1]: continue
                l = ls[next(q for q in range(len(ls)) if m[q + 1] is not None)]; w = norma(m[0])[:MAX_PALAVRA]; ts = (['~' + l] if len(l) == 5 or l in com.values() else []) + ([w] if w in ini1[l] else [])
                if not ts: continue
                p = (m.start() - base[k][0]) // (JANELA // 2)
                for q in (p - 1, p):
                    if q < 0 and p: continue
                    if q >= 0: ct.setdefault((k, q), Counter()).update(ts); achou.setdefault((k, q), []).append((m.start(), m.end(), l))
            for (k, q), c in ct.items():
                a = base[k][0] + q * (JANELA // 2); z = min(base[k][1], a + JANELA)
                if q and z - a <= JANELA // 2 and (k, q - 1) in ct and all(ct[k, q - 1][x] >= c[x] for x in c): continue
                jan.append((i, a, z, c, achou[k, q])); tem.update(c.keys())
            for x in onde: abertos[x] += i in onde[x]
        pe = PONTOS_ETIQUETA if etiqueta is None else etiqueta; nos = self.c.execute('select n.id,doc,l1,l2,titulo,resumo from no n join doc d on d.id=doc where l1 is not null and apagado is null and (? is null or galho=?)', (galho, galho)).fetchall() if pe else []
        if not jan and not nos: return [], len(ordem), len(nota)
        N = max(len(jan), self.c.execute('select coalesce(sum(tam),0) from doc').fetchone()[0] * 2 // JANELA)
        idf = {x: raro(tem[x] * len(onde[x]) / max(1, abertos[x]), N) for x in onde}; tudo = sum(max(idf[w], idf.get('~' + com[w], 0) if w in com else 0) for w in ws)
        def bm(c, tam): d = 1.2 * (.5 + .5 * tam / JANELA); return sum(idf[x] * n * 2.2 / (n + d) for x, n in c.items())
        jan = sorted(((bm(c, z - a), i, a, z, c, o) for i, a, z, c, o in jan), key=lambda x: (-x[0], x[1], x[2]))[:max(60, quantos * 6)]; res = []; et = {}
        for q, d, l1, l2, tt, rs in nos:
            c = Counter(x for w in (norma(p)[:MAX_PALAVRA] for v in RE_PAL.findall(tt + ' ' + tt + ' ' + rs) for p in v.split('_')) for x in (w, '~' + w[:5]) if x in idf)
            if c: et.setdefault(d, []).append([bm(c, len(tt) + len(rs)), l1, l2, False])
        for d in et: et[d] = sorted(et[d], key=lambda x: -x[0])
        for n, i, a, z, c, o in jan:
            t, ini, prim = self.texto(i); melhor = max(((sum(max(idf.get('~' + l, 0), *(idf[w] for w in ini1[l])) for l in {x[2] for x in o if s <= x[0] < s + 500}), -s) for s, _, _ in o)); s = -melhor[1]
            j = bisect.bisect_right(ini, s) - 1; dono = self.dono(docs, prim + j)
            if not dono: continue
            d, antigo, antes = dono; linha = 1 + sum(self.pecas(x, y).count(b'\n') for x, y in antes) + t.count('\n', ini[j], s); f = linha + t.count('\n', s, max(s, min(z, ini[-1]) - 1)); l1 = linha - t.count('\n', max(a, ini[j]), s)
            x = max(ini[j], s - 120); y = min(max(ini[j + 1] - 1, s + 1), s + 500)
            while ini[j] < x < s and not t[x - 1].isspace(): x += 1
            while s + 1 < y < ini[j + 1] - 1 and not t[y].isspace(): y -= 1
            cobre = sum(max(idf[w] if w in c else 0, idf['~' + com[w]] if w in com and '~' + com[w] in c else 0) for w in ws) / (tudo or 1)
            for q in et.get(d, ()):                              # a etiqueta que aponta para estas linhas soma pontos
                if q[1] <= f and q[2] >= l1: n += pe * q[0]; q[3] = True
            res.append((n * (.5 if antigo else 1), d, linha, re.sub(r'\s+', ' ', t[x:y]).strip(), antigo, cobre, i, a, z, l1, f))
        velhos = {i for i, _ in docs[1]}
        for v, d, l1, l2 in sorted(((q[0], d, q[1], q[2]) for d, l in et.items() for q in l if not q[3]), reverse=True)[:quantos]:   # so a etiqueta tem as palavras
            t = b'\n'.join(self.original(d).split(b'\n')[l1 - 1:l2]).decode('utf-8', 'surrogateescape'); res.append((pe * v * (.5 if d in velhos else 1), d, l1, re.sub(r'\s+', ' ', t[:500]).strip(), d in velhos, 0, -d, l1, l2 + 1, l1, l2))
        res.sort(key=lambda x: (-x[0], x[1], x[2])); bons = []
        for x in res:
            if len(bons) >= quantos: break
            if not any(x[6] == y[6] and x[7] < y[8] and x[8] > y[7] and x[1] == y[1] for y in bons): bons.append(x)
        return [x[:6] + (x[9], x[10], self.texto(x[6])[0][x[7]:x[8]] if x[6] > 0 else b'\n'.join(self.original(x[1]).split(b'\n')[x[9] - 1:x[10]]).decode('utf-8', 'surrogateescape')) for x in bons], len(ordem), len(nota)
    def cabecalhos(self, d):
        """-> (linha onde comeca, [nome do arquivo, titulo, subtitulo...])"""
        nome = self.c.execute('select nome from doc where id=?', (d,)).fetchone()[0]; pilha = {}; ls = [0]; ts = [[nome]]; cerca = False
        for i, l in enumerate(self.original(d).decode('utf-8', 'replace').split('\n'), 1):
            if l.lstrip().startswith(('```', '~~~')): cerca = not cerca
            m = None if cerca or not l.startswith('#') else re.match(r'(#{1,6})\s+(\S.*)', l)
            if m: k = len(m[1]); pilha = {q: v for q, v in pilha.items() if q < k} | {k: m[2]}; ls.append(i); ts.append([nome, *pilha.values()])
        return ls, ts
    def texto(self, i):
        """-> (texto do bloco com uma quebra entre as pecas, onde comeca cada peca, numero da primeira)"""
        b, p, pos = self.bloco(i); ps = [b[x:y].decode('utf-8', 'surrogateescape') for x, y in zip(pos, pos[1:])]; ini = [0]
        for x in ps: ini.append(ini[-1] + len(x) + 1)
        return '\n'.join(ps), ini, p
    def donos(self, galho=None):
        r = self.c.execute('select id,raiz,nome,mapa,por from doc where apagado is null and (? is null or galho=?) order by id desc', (galho, galho)).fetchall(); vis = set(); at = []; an = []
        for i, rz, nm, m, por in r:
            k = rz, os.path.normcase(nm); (an if k in vis or por else at).append((i, self.corridas(m))); vis.add(k)
        return at, an
    @staticmethod
    def dono(docs, peca):
        for antigo, l in enumerate(docs):
            for i, cs in l:
                for q, (a, n) in enumerate(cs):
                    if a <= peca < a + n: return i, bool(antigo), cs[:q] + ([(a, peca - a)] if peca > a else [])

    # ----- conferir -----
    def conferir(self):
        """Abre tudo, compara com a impressao digital de cada original e confere o indice. -> lista de problemas"""
        c = self.c; pr = []; self.cache.clear(); self.lotes.clear(); self._ini = None
        try:
            x = c.execute('pragma integrity_check').fetchall()
            if x != [('ok',)]: pr.append(f'arquivo do banco: {x[0][0]}')
            ind = {}; self.adianta()
            for i, p, n in c.execute('select id,primeira,n from bloco order by id').fetchall():
                if p != i * PASSO or n >= PASSO: pr.append(f'bloco {i}: numeracao fora de ordem')
                try:
                    if self.bloco(i)[2][-1] != len(self.bloco(i)[0]): pr.append(f'bloco {i}: tamanho nao bate')
                except Exception as e: pr.append(f'bloco {i}: nao abre ({type(e).__name__})')
            for i, m, d, z, l, p in c.execute('select id,metodo,dic,z,lote,parte from bloco where z is not null and lote is not null').fetchall():
                try:
                    if self.do_lote(l, p) != self.descompacta(m, d, z): pr.append(f'bloco {i}: a copia fria e diferente da quente')
                except Exception as e: pr.append(f'bloco {i}: a copia fria nao abre ({type(e).__name__})')
            for z, in c.execute('select z from ind'):
                for w, l in self.balde(z).items():
                    for b in l: ind.setdefault(b, set()).add(w)
            pesq = set()
            for d, sha, tam, tx, m in c.execute('select id,sha,tam,texto,mapa from doc').fetchall():
                try: t = self.original(d)
                except Exception as e: pr.append(f'D{d}: nao abre ({type(e).__name__}: {e})'); continue
                if len(t) != tam or hashlib.sha256(t).digest() != sha: pr.append(f'D{d}: DIFERENTE do original')
                if tx: pesq.update(q for a, n in self.corridas(m) for q in range(a, a + n))
            if self.meta('lista'):
                for i, in c.execute('select id from bloco').fetchall():
                    try: t, p, pos = self.bloco(i)
                    except Exception: continue
                    w = palavras('\n'.join(t[pos[j]:pos[j + 1]].decode('utf-8', 'replace') for j in range(len(pos) - 1) if p + j in pesq))
                    if w != ind.pop(i, set()): pr.append(f'bloco {i}: a busca nao bate com o texto')
            if c.execute('select 1 from doc where galho not in(select id from galho)').fetchone() or c.execute('select 1 from bloco where galho not in(select id from galho)').fetchone(): pr.append('ha documento ou bloco sem galho')
            if c.execute('select 1 from bloco where dic is not null and dic not in(select id from dic) union select 1 from lote where dic is not null and dic not in(select id from dic)').fetchone(): pr.append('falta um dicionario: alguns blocos nao abrem')
            if ind: pr.append('a busca aponta para blocos que nao existem')
            for n, d, a, b in c.execute('select id,doc,l1,l2 from no').fetchall():
                if not c.execute('select 1 from doc where id=?', (d,)).fetchone(): pr.append(f'N{n}: aponta para D{d}, que nao existe')
                elif b and b > linhas(self.original(d)): pr.append(f'N{n}: aponta para linha que nao existe')
            for d, li, m, di, z in c.execute('select doc,lingua,metodo,dic,z from curta').fetchall():
                try: pr += [f'curta de D{d} ({li}): {x}' for x in ponteiros_ruins(self.descompacta(m, di, z).decode(), linhas(self.original(d)))]
                except Exception as e: pr.append(f'curta de D{d} ({li}): nao abre ({type(e).__name__})')
            if c.execute('select 1 from doc where versao>(select coalesce(max(desde),0) from codigo)').fetchone(): pr.append('documento usa versao de codigos que nao existe')
            if c.execute('select 1 from liga where de not in(select id from no) or para not in(select id from no)').fetchone(): pr.append('ligacao do mapa sem no')
        except (sqlite3.DatabaseError, zstd.ZstdError, lzma.LZMAError, Erro, UnicodeDecodeError, IndexError) as e: pr.append(f'banco danificado: {e}')
        return pr

    # ----- compactar: refaz tudo num arquivo novo, confere e so entao troca -----
    def compactar(self, limpar=False):
        """limpar=True: os documentos marcados para apagar nao vao para o arquivo novo."""
        antes = os.path.getsize(self.caminho); tmp = self.caminho + '.novo'; c = self.c
        if os.path.exists(tmp): raise Erro(f'Ja existe {tmp} (sobra de uma queda?). Confira e apague antes.')
        c.execute('begin immediate'); n = None
        try:
            self.adianta()
            docs = c.execute('select d.id,r.caminho,nome,sha,tam,data,versao,entrada,galho,apagado,por from doc d join raiz r on r.id=raiz order by d.id').fetchall()
            if limpar: docs = [d for d in docs if d[9] is None]
            fica = {d[0] for d in docs}; docs = [(*d[:10], d[10] if d[10] in fica else None) for d in docs]
            n = Banco(tmp, True); tot = sum(d[4] for d in docs); quente = {i for i, in c.execute('select id from bloco where z is not null and metodo<>10')}; bl = {d[0]: self.blocos_do_doc(d[0]) for d in docs}; uso = dict((i, (d, v)) for i, d, v in c.execute('select * from uso')); frio = {d for d, b in bl.items() if b and not b & quente and c.execute(f"select 1 from bloco where z is null and id in({','.join(map(str, b))})").fetchone()}; jeito = 'apertado' if c.execute('select 1 from lote where metodo=4').fetchone() else 'forte'
            def amostra(): return pega_amostra([(d[4], lambda i=d[0]: self.original(i)) for d in docs])
            gs = c.execute('select id,nome from galho order by id').fetchall(); por = {g: parecidos([d for d in docs if d[8] == g], self.original) for g, _ in gs}
            por = {g: [d for d in do if d[0] in frio] + [d for d in do if d[0] not in frio] for g, do in por.items()}     # frio com frio, quente com quente
            n.c.executemany('insert into galho(id,nome) values(?,?)', gs)
            if gs:
                n.guardar([], amostra, tot, galho=gs[0][1])       # aprende o dicionario do tronco com tudo
                for g, do in por.items():
                    if len(gs) > 1 and sum(d[4] for d in do) >= GALHO_PROPRIO: n.tenta_dic_proprio(g, do, self.original)
                sem = [d for g, do in por.items() if not n.c.execute('select dic from galho where id=?', (g,)).fetchone()[0] for d in do]; tr = n.meta('tronco')
                if tr and len(sem) < len(docs) and sum(d[4] for d in sem) >= TREINA_A_PARTIR:   # quem tem dicionario proprio nao precisa ocupar o do tronco
                    x = treina(pega_amostra([(d[4], lambda i=d[0]: self.original(i)) for d in sem]))
                    if x: n.c.execute('update dic set palavras=? where id=?', (empacota(x), tr)); n.dics.clear()
                for g, nome in gs: n.guardar_refeito(por[g], self, None, 0, nome)
            n.c.execute('begin'); nb = {}
            for d in docs:
                for i in n.blocos_do_doc(d[0]): nb.setdefault(i, []).append(d)
            for i, ds in nb.items():
                u = [uso[x] for d in ds for x in bl[d[0]] if x in uso]; n.c.execute('update bloco set dia=? where id=?', (max(d[5] for d in ds) // 86400, i))
                if u: n.c.execute('insert into uso values(?,?,?)', (i, *max(u)))
            for d, li, m, di, z in c.execute('select doc,lingua,metodo,dic,z from curta').fetchall():
                if d in fica: n.grava_curta(d, li, self.descompacta(m, di, z))
            n.c.executemany('insert into meta values(?,?)', [x for x in c.execute("select * from meta where chave like 'pular %'").fetchall() if int(x[0].split()[1].split(':')[0]) in fica])
            n.c.executemany('insert into codigo values(?,?,?,?)', c.execute('select * from codigo').fetchall())
            nos = [x for x in c.execute('select * from no').fetchall() if x[3] in fica]; vivos = {x[0] for x in nos}; n.c.executemany('insert into no values(?,?,?,?,?,?)', nos)
            n.c.executemany('insert into liga values(?,?,?)', [x for x in c.execute('select * from liga').fetchall() if x[0] in vivos and x[1] in vivos]); n.c.execute('commit')
            if frio: n.esfriar([i for i, ds in nb.items() if all(d[0] in frio for d in ds)], jeito)
            n.c.execute('vacuum'); pr = n.conferir()
            col = 'select id,sha,tam,data,nome,versao,entrada,galho,apagado,por from doc order by id'
            antigos = [x[:9] + (x[9] if x[9] in fica else None,) for x in c.execute(col).fetchall() if x[0] in fica]
            if pr or antigos != n.c.execute(col).fetchall(): raise Erro(f'O banco refeito nao passou na conferencia; o antigo continua valendo. {pr[:3]}')
            n.fecha(); depois = os.path.getsize(tmp); c.execute('rollback')
            if depois >= antes and not limpar: os.remove(tmp); return antes, antes
            c.close(); os.replace(tmp, self.caminho)
        except BaseException:
            if n: n.fecha()
            if os.path.exists(tmp): os.remove(tmp)
            try:
                if c.in_transaction: c.execute('rollback')
            except sqlite3.ProgrammingError: pass
            raise
        self.__init__(self.caminho); return antes, depois
    def tenta_dic_proprio(self, g, docs, le):
        """Mede numa amostra do galho: dicionario do tronco x dicionario proprio. O proprio so fica se pagar o tamanho dele."""
        d = treina(pega_amostra([(d[4], lambda i=d[0]: le(i)) for d in docs])); t = self.meta('tronco')
        if not d: return
        B = []; b = []; n = 0
        for x in docs:
            y = le(x[0])
            if not eh_texto(y): continue
            for p in corta(y):
                if n and n + len(p) > BLOCO: B.append(b''.join(b)); b = []; n = 0
                b.append(p); n += len(p)
        if b: B.append(b''.join(b))
        A = B[::max(1, len(B) // 16)]; k = sum(map(len, B)) / max(1, sum(map(len, A))); self.c.execute('begin'); p = self.novo_dic(d); self.dic(p)
        if t: self.dic(t)
        with ThreadPoolExecutor(min(12, os.cpu_count() or 4)) as ex: a, z = (sum(len(x) for _, x in ex.map(lambda b, q=q: self.compacta(b, q), A)) * k for q in (t, p))
        if z + len(empacota(d)) < a * .998: self.c.execute('update galho set dic=? where id=?', (p, g)); self.c.execute('commit')
        else: self.c.execute('rollback'); self.dics.pop(p, None)
    def guardar_refeito(self, docs, velho, amostra, tot, galho):
        ids = {}   # numero e data antigos; a mesma versao pode repetir (texto que voltou atras), por isso e uma fila
        for i, rz, nm, sha, _, dt, vs, en, _, ap, por in docs: ids.setdefault((rz, nm, sha), []).append((i, dt, vs, en, ap, por))
        class Fila(dict):
            def get(s, k, p=None): return ids[k].pop(0)
        self.guardar(((d[1], d[2], lambda i=d[0]: velho.original(i)) for d in docs), amostra, tot, Fila(x=1), galho=galho)

    # ----- camada curta -----
    def grava_curta(self, doc, lingua, t):
        did = self.dic_do_galho((self.c.execute('select galho from doc where id=?', (doc,)).fetchone() or [None])[0])
        if did: self.dic(did)
        m, z = self.compacta(t, did); self.c.execute('insert or replace into curta values(?,?,?,?,?)', (doc, lingua, m, did if m & 1 else None, z))
    def curta(self, doc, lingua=None):
        r = self.c.execute('select lingua,metodo,dic,z from curta where doc=? order by lingua=? desc, lingua', (doc, lingua or 'pt')).fetchall()
        return (r[0][0], self.descompacta(*r[0][1:]).decode()) if r and (not lingua or r[0][0] == lingua) else None

    # ----- codigos pessoais: cada mudanca cria uma versao; as antigas ficam -----
    def versao(self): return self.c.execute('select max(coalesce(max(desde),0),coalesce(max(ate),0)) from codigo').fetchone()[0]
    def codigos(self, v=None):
        v = self.versao() if v is None else v
        return Codigos(self.c.execute('select codigo,texto from codigo where desde<=? and (ate is null or ate>?) order by rowid', (v, v)).fetchall())
    def muda_codigo(self, acao, cod, texto=None):
        c = self.c; c.execute('begin immediate')
        try:
            if not isinstance(cod, str) or not isinstance(texto or '', str): raise Erro('Código e significado precisam ser texto.')
            v = self.versao() + 1; at = self.codigos().mapa
            if acao != 'criar':
                if cod not in at: raise Erro(f'O código {cod} não existe.')
                c.execute('update codigo set ate=? where codigo=? and ate is null', (v, cod)); del at[cod]
            if acao != 'remover':
                e = valida(cod, texto or '', at)
                if e: raise Erro(e)
                c.execute('insert into codigo values(?,?,?,null)', (cod, texto, v))
            c.execute('commit'); return v
        except BaseException:
            if c.in_transaction: c.execute('rollback')
            raise

LEGENDA = {'pt': """CURTA v2. Verbo no infinitivo = ação a fazer. Sem infinitivo = estado ou fato, nunca ordem.
; separa fatos   x = proibido   "se C: ..." = só vale quando C, até o fim da linha   @a-b = linhas do original
pq = porque   -> = resulta em   a=>b = usar b no lugar de a   ~ = cerca de   <= até, no máximo   >= no mínimo   a..b = entre a e b
c/ = com   s/ = sem   p/ = para   temp = temperatura   csopa, ccha = colher de sopa, de chá   xic = xícara
s min h dia mes ano = tempo   mm cm metro = tamanho   g kg ml L = quantidade   C = graus Celsius   3vezes = repetir 3 vezes   3partes = dividir em 3 partes
Nenhuma outra abreviação existe.""", 'en': """SHORT v2. Verb in imperative = action to do. No imperative = state or fact, never an order.
; separates facts   x = forbidden   "if C: ..." = holds only when C, until end of line   @a-b = lines of the original
bc = because   -> = results in   a=>b = use b instead of a   ~ = about   <= up to, at most   >= at least   a..b = between a and b
w/ = with   w/o = without   temp = temperature   tbsp, tsp = tablespoon, teaspoon
s min h day month year = time   mm cm metre = size   g kg ml L = amount   C = degrees Celsius   3times = repeat 3 times   3parts = divide in 3 parts
No other abbreviation exists.

Extra rules (the original is Portuguese and the reader will go back to Portuguese):
1. Never drop degree or stage words: "starts to", "begins", "almost", "still", "slightly", "about", "at least", "at most", "usually", "may", "only once".
2. Heat words are fixed: hot=quente, lukewarm=morno, cool=fresco, cold=frio. Never use "warm".
3. When the English word has more than one Portuguese meaning, or is a technical, food or product name, add the original once in braces: baking powder {fermento químico}.
4. Keep opinion, suspicion and measured fact apart: say who thinks it and that it is not proven.
5. Before finishing, reread the original sentence by sentence against your text. Fix every number, condition, exception, stage and negation that is missing or stronger/weaker than the original.
6. "never" stays "never", "whenever" stays "whenever"; do not weaken them to "x" or "if".
7. Kitchen and scale words: cup=xícara, glass=copo, damp=úmido, wet=molhado, soaked=encharcado.
8. Use braces only where a wrong translation would change the instruction. Plain words (piece, batch, mold) get none. Names of places are never translated."""}
REGRAS = """Como escrever a versao curta de um documento:
1. Comece cada parte com "@a-b titulo", com as linhas do original de onde ela saiu.
2. Junte fatos do mesmo assunto com ";" e diga o assunto uma vez so. Tire artigo e enfeite.
3. Nao pode sumir: numero e o que ele mede, excecao, motivo, condicao, certeza, quem faz, ordem e momento.
4. Acao sempre com verbo. Estado fica junto da acao: "jogar cobertura ainda morna", nunca "cobertura morna".
5. Nao invente abreviacao: so vale o que esta na legenda. O original continua guardado; na duvida, abra ele.
6. Em ingles, outra IA compara com o original frase por frase e conserta so a frase errada antes de guardar (no teste, os erros cairam de 10 para 3).
"""
def ponteiros_ruins(t, n):
    p = re.findall(r'^@(\d+)-(\d+)', t, re.M); r = [f'@{a}-{b} nao existe no original' for a, b in p if not 1 <= int(a) <= int(b) <= n]
    return r if p else ['nao aponta para nenhuma linha do original (use @a-b)']
def numeros(t):
    r = set()
    for x in re.findall(r'\d+(?:[.,]\d+)*', t):
        if re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+', x): x = re.sub(r'[.,]', '', x)
        x = x.replace(',', '.'); r.add(x.rstrip('0').rstrip('.') if x.count('.') == 1 else x)
    return r
def confere_numeros(orig, curta):
    """Alarme barato: numeros que sumiram ou apareceram. Nao pega mudanca de sentido."""
    a = numeros(orig); b = numeros(re.sub(r'^@\d+-\d+', '', curta, flags=re.M)); f = lambda s: ', '.join(sorted(s, key=lambda x: (len(x), x))[:20]); r = []
    if a - b: r.append('numeros do original que nao aparecem na curta: ' + f(a - b))
    if b - a: r.append('numeros da curta que nao aparecem no original: ' + f(b - a))
    return r

def parecidos(docs, le):
    """Poe cada texto depois do mais parecido com ele: vizinhos parecidos no mesmo bloco ocupam menos."""
    n = len(docs)
    if not 2 < n <= 3000: return docs
    S = []
    for d in docs: t = le(d[0]); S.append(Counter(re.findall(PAL, t[:400_000])) if eh_texto(t) else Counter())
    df = Counter(w for s in S for w in s); V = []; inv = {}
    for i, s in enumerate(S):
        v = {w: math.log(1 + k) * math.log(n / df[w]) for w, k in s.items() if 1 < df[w] <= min(n // 3, 200)}; m = math.sqrt(sum(x * x for x in v.values())) or 1; V.append({w: x / m for w, x in v.items()})
        for w, x in V[-1].items(): inv.setdefault(w, []).append((i, x))
    falta = dict.fromkeys(range(n)); i = 0; r = []
    while True:
        r.append(docs[i]); del falta[i]
        if not falta: return r
        sc = {}
        for w, x in V[i].items():
            for j, y in inv[w]:
                if j in falta: sc[j] = sc.get(j, 0) + x * y
        i = min(sc, key=lambda j: (-sc[j], j)) if sc else next(iter(falta))

def linhas(t): return t.count(b'\n') + (not t.endswith(b'\n') and bool(t))

def pega_amostra(fontes, alvo=12 << 20):
    """~12 MB espalhados por todos os textos, em pedacos de ~2 KB, para aprender o vocabulario."""
    tot = sum(t for t, _ in fontes) or 1; passo = max(1, tot // alvo); r = []; k = 0
    for _, le in fontes:
        try: t = le()
        except OSError: continue
        if not eh_texto(t): continue
        for i in range(0, len(t), 2000):
            if k % passo == 0: r.append(t[i:i + 2000])
            k += 1
    return r

def arquivos(caminhos, banco):
    fora = {os.path.normcase(os.path.abspath(banco + s)) for s in ('', '-journal', '.novo', '.novo-journal')}
    for p in caminhos:
        p = os.path.abspath(p)
        if os.path.isfile(p): l = [p]; rz = os.path.dirname(p)
        elif os.path.isdir(p): rz = p; l = [os.path.join(d, f) for d, ds, fs in os.walk(p) if not ds.sort() for f in sorted(fs)]
        else: raise Erro(f'Nao achei: {p}')
        for f in l:
            if os.path.normcase(f) not in fora: yield rz, os.path.relpath(f, rz), f

def le_arquivo(f):
    with open(f, 'rb') as a: return a.read()

def guarda_caminhos(b, caminhos, com_codigos=False, galho=None):
    l = list(arquivos(caminhos, b.caminho)); tam = {}
    for _, _, f in l:
        try: tam[f] = os.path.getsize(f)
        except OSError: tam[f] = 0
    itens = ((r, n, lambda f=f: le_arquivo(f)) for r, n, f in l); traduz = None
    if com_codigos:
        v = b.versao(); k = b.codigos(v)
        def traduz(t): x = t.decode('utf-8'); return v, hashlib.sha256(t).digest(), k.expande(x).encode()
        def todos():
            for r, n, f in l:
                yield r, n, lambda f=f: le_arquivo(f)
                try: t = le_arquivo(f); x = t.decode('utf-8')
                except (OSError, UnicodeDecodeError): continue
                if k.encurta(k.expande(x)) != x: digitados.append((r, n + ' (como foi digitado)', lambda t=t: t))
        digitados = []; itens = todos()
    r = b.guardar(itens, lambda: pega_amostra([(tam[f], lambda f=f: le_arquivo(f)) for _, _, f in l]), sum(tam.values()), traduz=traduz, galho=galho)
    if com_codigos and digitados: b.guardar(digitados, galho=galho); r['digitados'] = len(digitados)
    return r

# ---------- mapa ----------
def titulos(t):
    """Indice do documento feito na hora a partir dos titulos do proprio original (nao ocupa disco)."""
    L = t.decode('utf-8', 'replace').split('\n'); r = []; cerca = False
    for i, l in enumerate(L):
        if l.lstrip().startswith(('```', '~~~')): cerca = not cerca
        m = None if cerca else re.match(r'(#{1,6})\s+(\S.*)', l)
        if m: r.append((i + 1, len(m[1]), m[2].strip()))
    if not r:
        passo = max(40, len(L) // 25)
        for i in range(0, len(L), passo):
            x = next((l.strip() for l in L[i:i + passo] if len(l.strip()) > 15), '') or next((l.strip() for l in L[i:i + passo] if l.strip()), '')
            if x: r.append((i + 1, 1, x[:90]))
    f = [a[0] - 1 for a in r[1:]] + [linhas(t)]
    return [(a, z, n, x) for (a, n, x), z in zip(r, f)]

REGRA_ETIQUETA = """REGRA DAS ETIQUETAS (v1). Etiqueta = resumo curto que ajuda a achar. O original fica completo do lado.
1. Uma etiqueta responde a uma pergunta que alguem faria. Ate 500 letras. De 1 a 3 por parte, cada uma apontando so para as suas linhas.
2. Titulo com as palavras que a pessoa usaria para procurar.
3. Fatos com numero, nome e data. Nao escrever "varios" se o texto diz 12.
4. Nunca apagar palavra de certeza ou de limite: pode, costuma, normalmente, busca, diretamente, em certos casos, no momento da compra. "Pode aumentar" nao e "aumenta".
5. Quem faz o que fica claro. Nao encurtar a ponto de trocar o sujeito.
6. Instrucao tem verbo: "jogue a cobertura ainda morna", nunca so "cobertura morna". Aviso vem com o motivo: "nao abra o forno antes de 30 min, senao murcha".
7. Abreviacao so a que o proprio texto explica (escreva por extenso na primeira vez) ou a da legenda (comando: curta).
8. Assunto que ja tem etiqueta: nao repita. Escreva so o que e novo e ligue as duas. Nenhum trecho com assunto novo fica sem etiqueta. Titulo, figura e fonte nao viram etiqueta.
9. Ligar: --liga N1 --como "detalha" quer dizer que a etiqueta nova detalha a N1. Use: vem depois de, detalha, completa, da exemplo de, causa, contrasta com, faz parte de. Pode repetir --liga. Nenhuma etiqueta fica solta.
10. Nao inventa. Se o texto nao diz, a etiqueta nao diz.
ANTES DE GRAVAR, compare cada frase com as linhas apontadas."""
def partes(t):
    """Separa o documento em partes do tamanho de uma etiqueta: junta titulo sem texto com o que vem depois e divide parte gigante."""
    L = t.decode('utf-8', 'replace').split('\n'); T = [(a, z, x) for a, z, _, x in titulos(t)]; r = []; ini = None; nomes = []
    if T and T[0][0] > 1 and any(l.strip() for l in L[:T[0][0] - 1]): T.insert(0, (1, T[0][0] - 1, 'comeco'))
    for q, (a, z, x) in enumerate(T):
        ini = ini or a; nomes.append(x)
        if sum(len(l.strip()) for l in L[ini - 1:z] if not l.startswith('#')) < 200 and q < len(T) - 1: continue
        nome = ' / '.join(nomes[-3:]); n = 0; p = ini; cs = []
        for i in range(ini, z + 1):
            n += len(L[i - 1])
            if n > 3500 and i < z - 3 and (not L[i - 1].strip() or n > 6000): cs.append((p, i)); p = i + 1; n = 0
        cs.append((p, z)); r += [(i, j, nome + (f' (pedaco {k} de {len(cs)})' if len(cs) > 1 else '')) for k, (i, j) in enumerate(cs, 1)]; ini = None; nomes = []
    return r
def sem_etiqueta(b, doc=None, galho=None):
    for d, in b.c.execute('select max(id) from doc where texto=1 and apagado is null and (? is null or id=?) and (? is null or galho=?) group by raiz,nome order by 1', (doc, doc, galho, galho)).fetchall():
        nos = b.c.execute('select l1,l2 from no where doc=?', (d,)).fetchall(); t = b.original(d)
        L = t.decode('utf-8', 'replace').split('\n')
        for a, z, x in partes(t) if t.strip() else ():
            livre = [i for i in range(a, z + 1) if not any(p is None or p <= i <= q for p, q in nos)]
            if len(livre) == z - a + 1: grupos = [(a, z)]
            else:                                                # parte com etiqueta: mostra so o pedaco que ficou de fora, se for grande
                grupos = []
                for i in livre:
                    if grupos and grupos[-1][1] == i - 1: grupos[-1] = (grupos[-1][0], i)
                    else: grupos.append((i, i))
                grupos = [(p, q) for p, q in grupos if sum(len(l.strip()) for l in L[p - 1:q] if not l.startswith('#')) >= 300]
            for p, q in grupos:
                if not b.meta(f'pular {d}:{p}-{q}'): yield d, p, q, x + (' (o que faltou)' if (p, q) != (a, z) else '')
def mostra_etiquetas(b, a):
    if a.acao == 'regra': print(REGRA_ETIQUETA); return 0
    if a.acao == 'pular':
        x = [f'pular {d}:{p}-{q}' for d, p, q, _ in sem_etiqueta(b, endereco(a.doc or '')[0]) if (d, p, q) == endereco(a.doc)]
        if not x: raise Erro('Use o endereco exato de uma parte que aparece em "etiquetas faltam".')
        b.c.execute('insert or replace into meta values(?,1)', (x[0],)); print('Parte marcada como sem assunto para etiqueta. O original continua guardado e pesquisavel.'); return 0
    d = endereco(a.doc)[0] if a.doc else None; g = b.galho(a.galho) if a.galho else None
    if d: nome_doc(b, d)
    if a.acao == 'refazer':
        r = b.c.execute("""select n.id,titulo,doc,l1,l2,(select max(id) from doc y where y.raiz=x.raiz and y.nome=x.nome) from no n join doc x on x.id=doc where doc<(select max(id) from doc y where y.raiz=x.raiz and y.nome=x.nome) and (? is null or galho=?)""", (g, g)).fetchall()
        for n, t, o, p, q, novo in r: print(f'N{n} {t}: o trecho D{o}:{p}-{q} mudou. Leia D{novo} e use resumir --troca N{n}')
        print(f'{len(r)} etiquetas para refazer.'); return 0
    r = list(sem_etiqueta(b, d, g))
    if a.acao == 'faltam': [print(f'D{x}:{p}-{q} {n}') for x, p, q, n in r]; print(f'{len(r)} partes sem etiqueta.'); return 0
    if not r: print('Nao falta nenhuma etiqueta.'); return 0
    x, p, q, n = r[0]; nos = b.c.execute('select id,titulo from no where doc=? order by id desc limit 40', (x,)).fetchall()
    print(f'{REGRA_ETIQUETA}\n\nPARTE: D{x}:{p}-{q} {n}\nDOCUMENTO: {nome_doc(b, x)}\nETIQUETAS JA FEITAS NESTE DOCUMENTO: {"; ".join(f"N{i} {t}" for i, t in reversed(nos)) or "nenhuma"}\nSEM ASSUNTO (indice, referencias)? etiquetas pular D{x}:{p}-{q}\nPARA GRAVAR: resumir --titulo "..." --resumo "..." --aponta D{x}:{p}-{q} [--liga N1 --como "detalha"]\nFaltam {len(r)} partes. TEXTO, com o numero de cada linha:\n')
    for i, l in enumerate(b.original(x).split(b'\n')[p - 1:q], p): print(f'{i}| {l.decode("utf-8", "replace").rstrip()}')
    return 0

def endereco(s):
    m = re.fullmatch(r'[dD](\d+)(?::(\d+)(?:-(\d+))?)?', s)
    if not m: raise Erro(f'Endereco invalido: {s}. Use D3 ou D3:40-80.')
    a = int(m[2]) if m[2] else None; z = int(m[3]) if m[3] else a
    if a is not None and (a < 1 or z < a): raise Erro(f'Linhas invalidas em {s}.')
    return int(m[1]), a, z
def numero_no(b, s):
    m = re.fullmatch(r'[nN](\d+)', s)
    if not m or not b.c.execute('select 1 from no where id=?', (int(m[1]),)).fetchone(): raise Erro(f'Nao existe o no {s}.')
    return int(m[1])

def nome_doc(b, d):
    r = b.c.execute('select r.caminho,nome,raiz,d.id,apagado,por from doc d join raiz r on r.id=raiz where d.id=?', (d,)).fetchone()
    if not r: raise Erro(f'Nao existe D{d}.')
    novo = b.c.execute('select max(id) from doc where raiz=? and nome=?', (r[2], r[1])).fetchone()[0]
    g = b.c.execute('select nome from galho g where id=(select galho from doc where id=?)', (d,)).fetchone(); g = f'[{g[0]}] ' if g and g[0] != 'geral' else ''
    return g + os.path.join(os.path.basename(r[0]), r[1]) + (f' [versao antiga; a nova e D{novo}]' if novo != d else '') + (f' [substituido por D{r[5]}]' if r[5] else '') + (' [marcado para apagar]' if r[4] else '')

def mostra_mapa(b, alvo, desenho):
    c = b.c
    if alvo and re.fullmatch(r'[dD]\d+', alvo):
        d = int(alvo[1:]); print(f'D{d} {nome_doc(b, d)}')
        for n, t, a, z in c.execute('select id,titulo,l1,l2 from no where doc=?', (d,)): print(f'  N{n} {t}' + (f' -> D{d}:{a}-{z}' if a else ''))
        for a, z, n, x in titulos(b.original(d)): print('  ' * n + f'{x}  -> D{d}:{a}-{z}')
        return
    nos = {r[0]: r for r in c.execute('select * from no where doc in(select id from doc where apagado is null)')}; lig = c.execute('select * from liga').fetchall()
    if not nos: print('O mapa ainda esta vazio. Use "mapa D1" para ver os titulos de um documento, ou "resumir" para criar um no.'); return
    if alvo:
        if re.fullmatch(r'[nN]\d+', alvo): bons = {numero_no(b, alvo)}
        else:
            ps = palavras(alvo); bons = {i for i, r in nos.items() if ps and all(any(w.startswith(p) for w in palavras(r[1] + ' ' + r[2])) for p in ps)}
        if not bons: print('Nenhum no do mapa com isso. Tente "buscar".'); return
        mostra = bons | {y for a, z, _ in lig for x, y in ((a, z), (z, a)) if x in bons}
    else: mostra = set(nos)
    if desenho:
        print('flowchart TD'); lim = lambda s: re.sub(r'["\[\]<>|\n]', ' ', s)
        for i in sorted(mostra): print(f'  N{i}["{lim(nos[i][1])}"]')
        for a, z, k in lig:
            if a in mostra and z in mostra: print(f'  N{a} -->' + (f'|"{lim(k)}"|' if k else '') + f' N{z}')
        return
    for i in sorted(mostra):
        _, t, r, d, a, z = nos[i]; print(f'N{i} {t}: {r}\n   original: D{d}' + (f':{a}-{z}' if a else '') + f' ({nome_doc(b, d)})')
        for x, y, k in lig:
            if x == i and y in nos: print(f'   -> N{y} {nos[y][1]}' + (f' ({k})' if k else ''))

def escreve(t, para):
    if para:
        with open(para, 'xb') as f: f.write(t)
        print(f'{len(t)} bytes em {para}')
    else: sys.stdout.flush(); sys.stdout.buffer.write(t); sys.stdout.buffer.flush()

def miolo(t, q, letras=MIOLO):
    """Corta o trecho em volta do ponto com mais palavras diferentes da busca."""
    if len(t) <= letras * 1.2: return t
    ps = {norma(x)[:5] for w in RE_PAL.findall(q) for x in w.split('_') if x}; oc = [(m.start(), n) for m in RE_PAL.finditer(t) if (n := norma(m[0])[:5]) in ps]
    if not oc: return t[:letras] + '...'
    _, a, z = max((len({n for i, n in oc if s <= i < s + letras * .8}), -s, max(i for i, n in oc if s <= i < s + letras * .8)) for s, _ in oc); a = max(0, -a - max(20, (letras - (z + a)) // 2)); z = min(len(t), a + letras)
    while 0 < a and not t[a - 1].isspace(): a += 1
    while z < len(t) and not t[z].isspace(): z -= 1
    return ('...' if a else '') + t[a:z].strip() + ('...' if z < len(t) else '')

def tam(n): return f'{n / 1024:.0f} KB' if n < 10 << 20 else f'{n / (1 << 20):.1f} MB'

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('banco'); s = p.add_subparsers(dest='cmd', required=True)
    x = s.add_parser('guardar'); x.add_argument('caminhos', nargs='+'); x.add_argument('--com-codigos', action='store_true'); x.add_argument('--galho')
    x = s.add_parser('buscar'); x.add_argument('consulta', nargs='+'); x.add_argument('-n', type=int, default=5); x.add_argument('--inteiro', action='store_true'); x.add_argument('--todas', action='store_true'); x.add_argument('--frase', action='store_true'); x.add_argument('--qualquer', action='store_true'); x.add_argument('--com-codigos', action='store_true'); x.add_argument('--galho')
    x = s.add_parser('abrir'); x.add_argument('endereco'); x.add_argument('--para'); x.add_argument('--com-codigos', action='store_true'); x.add_argument('--como-entrou', action='store_true')
    x = s.add_parser('mapa'); x.add_argument('alvo', nargs='*'); x.add_argument('--desenho', action='store_true')
    x = s.add_parser('resumir'); [x.add_argument('--' + k, required=True) for k in ('titulo', 'resumo', 'aponta')]; x.add_argument('--liga', action='append', default=[]); x.add_argument('--como', action='append', default=[]); x.add_argument('--troca')
    x = s.add_parser('ligar'); x.add_argument('de'); x.add_argument('para'); x.add_argument('--como', default='')
    x = s.add_parser('encurtar'); x.add_argument('doc'); x.add_argument('--de', required=True); x.add_argument('--lingua', choices=['pt', 'en'], default='pt')
    x = s.add_parser('curta'); x.add_argument('doc', nargs='?'); x.add_argument('--lingua', choices=['pt', 'en']); x.add_argument('--sem-legenda', action='store_true')
    x = s.add_parser('codigo'); x.add_argument('acao', choices=['criar', 'trocar', 'remover', 'listar']); x.add_argument('codigo', nargs='?'); x.add_argument('significado', nargs='?'); x.add_argument('--versao', type=int)
    x = s.add_parser('traduzir'); x.add_argument('sentido', choices=['ida', 'volta']); x.add_argument('arquivo'); x.add_argument('--versao', type=int); x.add_argument('--para')
    x = s.add_parser('painel'); x.add_argument('--porta', type=int, default=0); x.add_argument('--sem-abrir', action='store_true')
    s.add_parser('compactar')
    x = s.add_parser('esfriar'); x.add_argument('--galho'); x.add_argument('--apertado', action='store_true')
    x = s.add_parser('esquentar'); x.add_argument('--galho')
    x = s.add_parser('arrumar'); x.add_argument('--dias', type=int, default=DIAS_FRIO)
    s.add_parser('temperatura')
    x = s.add_parser('galho'); x.add_argument('acao', choices=['mover', 'renomear']); x.add_argument('de'); x.add_argument('para')
    x = s.add_parser('etiquetas'); x.add_argument('acao', choices=['faltam', 'proxima', 'pular', 'refazer', 'regra']); x.add_argument('doc', nargs='?'); x.add_argument('--galho')
    x = s.add_parser('listar'); x.add_argument('--galho'); x.add_argument('--apagados', action='store_true')
    x = s.add_parser('apagar'); x.add_argument('alvo')
    x = s.add_parser('recuperar'); x.add_argument('alvo')
    x = s.add_parser('substituir'); x.add_argument('velho'); x.add_argument('novo')
    x = s.add_parser('desligar'); x.add_argument('de'); x.add_argument('para')
    s.add_parser('limpar')
    for k in ('galhos', 'conferir'): s.add_parser(k)
    a = p.parse_args(argv); b = None
    try:
        b = Banco(a.banco, a.cmd in ('guardar', 'painel') or a.cmd == 'codigo' and a.acao == 'criar'); c = b.c
        if a.cmd == 'guardar':
            r = guarda_caminhos(b, a.caminhos, a.com_codigos, a.galho)
            if (b.meta('arrumado') or 0) < hoje() - 7: b.arrumar(limite=ARRUMA_POR_VEZ)
            tot = c.execute('select coalesce(sum(tam),0) from doc').fetchone()[0]; disco = os.path.getsize(a.banco)
            print(f"{r['novos']} novos, {r['versoes']} versoes novas, {r['iguais']} ja estavam iguais. Banco: {tam(tot)} de original em {tam(disco)}" + (f' ({tot / disco:.2f}x menor)' if tot > disco else ''))
            if r['mudaram']: print(f"{r['mudaram']} documentos passaram para o galho {a.galho}.")
            if sum(r['etiquetas']): print(f"{sum(r['etiquetas'])} etiquetas precisam ser refeitas, porque o trecho mudou. Veja: etiquetas refazer")
            if r['sem_busca']: print(f"Guardados, mas sem busca por dentro (nao sao texto UTF-8 comum): {len(r['sem_busca'])}, ex.: {r['sem_busca'][0]}")
            if r.get('digitados'): print(f"{r['digitados']} arquivo(s) misturavam codigo e palavra inteira: guardei tambem a copia exata do que foi digitado.")
            for f in r['falhas']: print('NAO GUARDADO:', f)
            return 1 if r['falhas'] else 0
        if a.cmd == 'buscar':
            q = ' '.join(a.consulta)
            if a.frase: q = '"' + q.replace('"', ' ') + '"'          # o PowerShell come as aspas de dentro; por isso existe --frase
            k = b.codigos(); g = b.galho(a.galho) if a.galho else None
            if a.com_codigos: q = ' '.join(f'"{k.mapa[x]}"' if x in k.mapa else x for x in q.split())
            if a.qualquer: r, ab, ca = b.procurar(q, a.n, g)
            else:
                r, ab, ca = b.buscar(q, a.n, galho=g)
                if not r and not a.todas:                         # nada com tudo junto: aceita parte das palavras e o comeco delas
                    q2 = ' '.join(x if x.endswith('*') or len(x) < 5 else x[:max(4, len(x) - 2)] + '*' for x in q.replace('"', ' ').split()); r, ab, ca = b.buscar(q2, a.n, False, g)
                    if r: print('Nada com tudo isso junto. Parecidos:')
            pq = palavras(q); et = [x for x in c.execute('select n.id,titulo,resumo,doc,l1,l2 from no n join doc d on d.id=doc where apagado is null and (? is null or galho=?)', (g, g)) if pq and pq <= palavras(x[1] + ' ' + x[2])] if not a.qualquer else []
            if et and not a.com_codigos: print('ETIQUETAS:'); [print(f'N{n} {t}: {rs} -> D{d}' + (f':{x}-{y}' if x else '')) for n, t, rs, d, x, y in et[:3]]; print('TRECHOS:')
            if not r: print('Nenhum trecho encontrado.')
            ss = [x[3].encode('utf-8', 'replace').decode() for x in r]
            if a.com_codigos: ss = [k.seguro(t)[0] for t in ss]; print('CODIGOS:', k.legenda('\n'.join(ss)) or 'nenhum apareceu')
            nomes = {}
            for x, t in zip(r, ss):
                d = x[1]; faixa = f'{x[6]}-{x[7]}'
                if a.inteiro: print(f'D{d}:{faixa} {nome_doc(b, d)}\n   {t}'); continue
                e = c.execute('select id,titulo,resumo from no where doc=? and l1<=? and l2>=? order by l2-l1 limit 1', (d, x[2], x[2])).fetchone()
                if d not in nomes: nomes[d] = re.sub(r'^(\[.*?\] )?.*[\\/]', lambda m: m[1] or '', nome_doc(b, d)); print(f'D{d} = {nomes[d]}')     # o nome aparece uma vez so
                print(f'D{d}:{faixa} ' + (f'[N{e[0]} {e[1]}] ' if e else '') + miolo(t, q))
            if r and r[0][5] < .25: print(f'(ATENCAO: o melhor trecho cobre so {r[0][5]:.0%} da pergunta; a resposta pode nao estar no banco)')
            if r and not a.inteiro: print('(para ler mais: abrir D..:linhas)')
            dica = [x for x in q.split() if x in k.mapa] if not a.com_codigos else []
            if dica: print(f'(busquei "{dica[0]}" ao pe da letra; para buscar {k.mapa[dica[0]]}, use --com-codigos)')
            if ca > ab and not a.qualquer: print(f'(ha mais: olhei {ab} de {ca} blocos com essas palavras; acrescente uma palavra ou use -n maior)')
            return 0 if r or et else 1
        if a.cmd == 'abrir':
            d, l1, l2 = endereco(a.endereco); t = b.original(d)
            if l1:
                L = t.split(b'\n'); L = [q + b'\n' for q in L[:-1]] + ([L[-1]] if L[-1] else [])
                if l1 > len(L): raise Erro(f'D{d} so tem {len(L)} linhas.')
                t = b''.join(L[l1 - 1:l2])
            if a.como_entrou:
                v, e = c.execute('select versao,entrada from doc where id=?', (d,)).fetchone()
                if v is None or l1: raise Erro('Este documento nao entrou com codigos.' if v is None else '--como-entrou vale para o documento inteiro.')
                t = b.codigos(v).encurta(t.decode()).encode()
                if hashlib.sha256(t).digest() != e: raise Erro('Este arquivo misturava codigo e palavra. A copia exata esta em outro documento, "(como foi digitado)". Veja listar.')
            elif a.com_codigos:
                try: x = t.decode()
                except UnicodeDecodeError: raise Erro('So da para usar codigos em texto UTF-8.')
                k = b.codigos(); x, _ = k.seguro(x); t = f'CODIGOS (versao {b.versao()}): {k.legenda(x) or "nenhum apareceu"}\n{x}'.encode()
            escreve(t, a.para); b.marca_uso(b.blocos_do_doc(d) if not l1 else b.blocos_das_linhas(d, l1, l2))
        if a.cmd == 'mapa': mostra_mapa(b, ' '.join(a.alvo), a.desenho)
        if a.cmd in ('resumir', 'ligar'):
            c.execute('begin immediate')
            if a.cmd == 'resumir':
                if len(a.resumo) > 500: raise Erro('Resumo longo demais (maximo 500 letras). O detalhe fica no original.')
                d, l1, l2 = endereco(a.aponta); o = b.original(d); n = linhas(o)
                if not l1: raise Erro(f'A etiqueta precisa apontar para as linhas do original, por exemplo D{d}:1-20.')
                if l2 and l2 > n: raise Erro(f'D{d} so tem {n} linhas.')
                v = (a.titulo, a.resumo, d, l1, l2)
                if a.troca: i = numero_no(b, a.troca); c.execute('update no set titulo=?,resumo=?,doc=?,l1=?,l2=? where id=?', (*v, i))
                else: i = c.execute('insert into no(titulo,resumo,doc,l1,l2) values(?,?,?,?,?)', v).lastrowid
                if len(a.como) not in (0, 1, len(a.liga)): raise Erro('Use um --como para cada --liga.')
                for q, li in enumerate(a.liga): c.execute('insert or replace into liga values(?,?,?)', (numero_no(b, li), i, a.como[q] if len(a.como) == len(a.liga) else (a.como or [''])[0]))
                x = numeros(a.titulo + ' ' + a.resumo) - numeros(b'\n'.join(o.split(b'\n')[l1 - 1:l2]).decode('utf-8', 'replace'))
                if x: print('ATENCAO: numeros da etiqueta que nao estao no trecho apontado: ' + ', '.join(sorted(x)))
                print(f'N{i} criado' if not a.troca else f'N{i} trocado')
            else: c.execute('insert or replace into liga values(?,?,?)', (numero_no(b, a.de), numero_no(b, a.para), a.como)); print('ligado')
            c.execute('commit')
        if a.cmd == 'curta':
            if not a.doc: print(REGRAS + '\n' + LEGENDA['pt'] + '\n\n' + LEGENDA['en']); return 0
            d, l1, _ = endereco(a.doc); nome = nome_doc(b, d); r = b.curta(d, a.lingua)
            if not r: raise Erro(f'D{d} ainda nao tem versao curta' + (f' em {a.lingua}.' if a.lingua else '.'))
            print(f'{"" if a.sem_legenda else LEGENDA[r[0]] + chr(10)}ORIGINAL: D{d} {nome}. Para conferir a parte @a-b: abrir D{d}:a-b'); [print('ATENCAO:', x) for x in confere_numeros(b.original(d).decode('utf-8', 'replace'), r[1])]; print('\n' + r[1])
        if a.cmd == 'encurtar':
            d, l1, _ = endereco(a.doc); o = b.original(d); t = le_arquivo(a.de).decode('utf-8').replace('\r\n', '\n'); e = ponteiros_ruins(t, linhas(o))
            if e: raise Erro('; '.join(e))
            c.execute('begin immediate'); b.grava_curta(d, a.lingua, t.encode()); c.execute('commit')
            print(f'Versao curta de D{d} guardada ({a.lingua}): {len(o)} -> {len(t.encode())} bytes. O original continua la.'); [print('ATENCAO:', x) for x in confere_numeros(o.decode('utf-8', 'replace'), t)]
        if a.cmd == 'codigo':
            if a.acao == 'listar':
                v = b.versao() if a.versao is None else a.versao; k = b.codigos(v).mapa; print(f'Versao {v}: {len(k)} codigos'); [print(f'{x} = {y}') for x, y in k.items()]
            else:
                if not a.codigo or a.acao != 'remover' and not a.significado: raise Erro('Faltou o codigo ou o significado.')
                v = b.muda_codigo(a.acao, a.codigo, a.significado); print(f'Pronto. Dicionario na versao {v}. Os textos guardados nao mudaram.')
        if a.cmd == 'traduzir':
            t = sys.stdin.buffer.read() if a.arquivo == '-' else le_arquivo(a.arquivo); k = b.codigos(a.versao)
            try: x = t.decode()
            except UnicodeDecodeError: raise Erro('So da para traduzir texto UTF-8.')
            escreve((k.seguro(x)[0] if a.sentido == 'ida' else k.expande(x)).encode(), a.para)
        if a.cmd == 'painel':
            b.fecha(); b = None; import painel
            painel.abre(os.path.abspath(a.banco), a.porta, not a.sem_abrir)
        if a.cmd == 'listar':
            g = b.galho(a.galho) if a.galho else None
            for d, n in c.execute('select id,tam from doc where (apagado is not null)=? and (? is null or galho=?) order by id', (a.apagados, g, g)).fetchall(): print(f'D{d} {nome_doc(b, d)} ({tam(n)})')
        if a.cmd in ('apagar', 'recuperar', 'substituir', 'desligar'):
            c.execute('begin immediate')
            if a.cmd == 'desligar':
                if not c.execute('delete from liga where de=? and para=?', (numero_no(b, a.de), numero_no(b, a.para))).rowcount: raise Erro('Essas etiquetas nao estao ligadas nesse sentido.')
                msg = 'Ligacao desfeita.'
            elif a.cmd == 'apagar' and a.alvo[:1] in 'nN':
                i = numero_no(b, a.alvo); c.execute('delete from no where id=?', (i,)); c.execute('delete from liga where de=? or para=?', (i, i)); msg = f'Etiqueta N{i} apagada. O original continua la.'
            elif a.cmd == 'substituir':
                v, n = endereco(a.velho)[0], endereco(a.novo)[0]; nome_doc(b, v); nome_doc(b, n); k = n
                while k and k != v: k = c.execute('select por from doc where id=?', (k,)).fetchone()[0]
                if k: raise Erro('Isso faria um documento substituir a si mesmo.')
                c.execute('update doc set por=? where id=?', (n, v)); msg = f'D{v} agora aparece como substituido por D{n}, e depois dele na busca.'
            else:
                d = endereco(a.alvo)[0]; nome = nome_doc(b, d); q = c.execute('update doc set apagado=? where raiz=(select raiz from doc where id=?) and nome=(select nome from doc where id=?)', (int(time.time()) if a.cmd == 'apagar' else None, d, d)).rowcount
                msg = f'{nome}: ' + (f'saiu da busca ({q} versao(oes)), mas ainda esta no disco. Para voltar: recuperar D{d}. Para tirar de vez: limpar' if a.cmd == 'apagar' else 'voltou.')
            c.execute('commit'); print(msg)
        if a.cmd == 'limpar':
            q = c.execute('select count(*) from doc where apagado is not null').fetchone()[0]
            if not q: print('Nada marcado para apagar.'); return 0
            x, y = b.compactar(True); print(f'{q} documento(s) tirados de vez deste arquivo; o resto foi conferido e volta identico. {tam(x)} -> {tam(y)}. Copias antigas do banco ainda tem esses textos.')
        if a.cmd == 'galhos':
            for i, n, d in c.execute('select id,nome,dic from galho order by id').fetchall():
                q, t = c.execute('select count(*),coalesce(sum(tam),0) from doc where galho=? and apagado is null', (i,)).fetchone(); z = c.execute('select coalesce(sum(length(z)),0) from bloco where galho=?', (i,)).fetchone()[0]
                print(f'{n}: {q} documentos, {tam(t)} de original em {tam(z)} (sem contar busca e dicionario), dicionario {"proprio" if d else "do tronco"}')
        if a.cmd == 'galho':
            c.execute('begin immediate')
            if a.acao == 'renomear':
                g = b.galho(a.de); nome = ' '.join(a.para.split())
                if not nome or any(norma(n) == norma(nome) and i != g for i, n in c.execute('select id,nome from galho')): raise Erro('Nome vazio ou ja usado por outro galho.')
                c.execute('update galho set nome=? where id=?', (nome, g))
            else:
                d, _, _ = endereco(a.de); nome_doc(b, d); g = b.galho(a.para, True); c.execute('update doc set galho=? where raiz=(select raiz from doc where id=?) and nome=(select nome from doc where id=?)', (g, d, d))
            c.execute('commit'); print('Pronto.')
        if a.cmd == 'etiquetas': return mostra_etiquetas(b, a)
        if a.cmd == 'conferir':
            r = b.conferir(); print('\n'.join('PROBLEMA ' + q for q in r) or f"Tudo certo: {c.execute('select count(*) from doc').fetchone()[0]} documentos voltam identicos e a busca bate."); return 1 if r else 0
        if a.cmd == 'compactar': x, y = b.compactar(); print(f'{tam(x)} -> {tam(y)}')
        if a.cmd in ('esfriar', 'esquentar', 'arrumar'):
            x = os.path.getsize(a.banco); ids = [i for i, in c.execute('select id from bloco where galho=?', (b.galho(a.galho),))] if a.cmd != 'arrumar' and a.galho else None
            m = f'{b.esfriar(ids, "apertado" if a.apertado else "forte")} blocos esfriaram' if a.cmd == 'esfriar' else f'{b.esquentar(ids)} blocos esquentaram' if a.cmd == 'esquentar' else '{} blocos esquentaram e {} esfriaram'.format(*b.arrumar(a.dias))
            print(f'{m}. {tam(x)} -> {tam(os.path.getsize(a.banco))}. A busca e o mapa continuam rapidos de achar.')
        if a.cmd == 'temperatura':
            for g, nome in c.execute('select id,nome from galho order by id').fetchall():
                q, f, p = c.execute('select coalesce(sum(z is not null and metodo<>10),0),coalesce(sum(z is null),0),coalesce(sum(metodo=10 and z is not null),0) from bloco where galho=?', (g,)).fetchone(); print(f'{nome}: {q} blocos quentes, {f} frios' + (f', {p} que ja vem apertados (foto, video, zip)' if p else ''))
        return 0
    except (Erro, OSError, UnicodeDecodeError, sqlite3.DatabaseError) as e: print(f'ERRO: {e}', file=sys.stderr); return 2
    finally:
        if b: b.fecha()

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8'); sys.exit(main())
