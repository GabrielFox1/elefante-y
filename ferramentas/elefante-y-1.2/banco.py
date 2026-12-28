"""Elefante Y, o banco compacto: guarda textos em pouco espaco, devolve identico e acha o trecho certo.

  py -3.14 -X utf8 banco.py BANCO guardar  ARQUIVO_OU_PASTA...
  (PDF: entra so o texto, com as paginas. O PDF do disco nunca e mexido. --com-original guarda o PDF junto)
  py -3.14 -X utf8 banco.py BANCO figuras  [D3] [--faltando] [--salvar pasta] [--pagina 5]   (figuras dos PDFs, para uma IA olhar)
  py -3.14 -X utf8 banco.py BANCO figura   F1 --descrever "..." | F1 --enfeite | D3 --pagina 5 --descrever "..."
  py -3.14 -X utf8 banco.py BANCO buscar   palavras  comeco*  [--frase | --todas | --qualquer] [--inteiro] [--doc D3] [--pergunta "a pergunta inteira"]
  py -3.14 -X utf8 banco.py BANCO buscar   -   (varias de uma vez: escreva uma por linha, palavras | pergunta)
       Melhor jeito, medido: 8 a 14 palavras soltas, com sinonimos e termos provaveis (em ingles tambem, se o texto puder ser).
       --frase: exatamente assim. --todas: so com todas. --qualquer: sempre pela conta das palavras raras. Acha tambem grafia antiga (pharmacia). --inteiro: trechos longos
  py -3.14 -X utf8 banco.py BANCO abrir    D3            (inteiro)  | D3:40-80 (linhas) | D3:1@4800 (letra 4800 de uma linha gigante) | D3 --para copia.txt
  py -3.14 -X utf8 banco.py BANCO abrir    D3:40-60 D9:5-20 --numerar     (varios pedacos de uma vez, com o numero de cada linha)
  py -3.14 -X utf8 banco.py BANCO sumario  D3            (uma linha por parte: titulo e palavras que so aparecem ali)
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
  py -3.14 -X utf8 banco.py BANCO atualizar                       (banco feito por programa mais velho; o arquivo antigo fica ao lado)
  py -3.14 -X utf8 banco.py BANCO temperatura | arrumar [--dias 30] | esfriar [--galho X] [--apertado] | esquentar [--galho X]
       Frio ocupa menos e abre mais devagar. arrumar: esfria o que ficou 30 dias parado e esquenta o que foi lido em 3 dias diferentes.

Galho = assunto. --galho X em guardar, buscar, listar e etiquetas. Sem ele: guarda no "geral" e busca em todos.
Com --com-codigos: guardar entende os codigos do arquivo; abrir e buscar respondem com codigos e legenda.
Volta identico: o arquivo de texto, byte por byte. De PDF, o texto tirado dele (figuras e aparencia ficam no PDF).
D = documento original. N = no do mapa (resumo curto que aponta para o original).
Formato explicado em memoria/compactacao/entregas/2026-12-25_formato-v1.md
"""

import argparse
import bisect
import bz2
import hashlib
import importlib
import itertools
import json
import lzma
import math
import os
import re
import sqlite3
import sys
import tempfile
import time
import unicodedata
import zlib
from collections import Counter, OrderedDict, namedtuple
from compression import zstd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache

import pdfs
from codigos import Codigos, valida

# QUENTE: bloco de 256 KB, abre em milesimos de segundo. FRIO: ate 8 MB de blocos apertados juntos (um "lote"); para ler um
# bloco abre-se o lote. A numeracao, a busca e o mapa nao mudam: so muda onde o texto do bloco esta guardado.
BLOCO = 256 << 10
LOTES = {
    'forte': 8 << 20,
    'apertado': 512 << 10,
}  # apertado = compactador proprio, dezenas de segundos para abrir
XZ = [
    {
        'id': lzma.FILTER_LZMA2,
        'preset': 9 | lzma.PRESET_EXTREME,
        'dict_size': 1 << 24,
        'lc': 4,
        'lp': 0,
        'pb': 0,
        'nice_len': 273,
        'mf': lzma.MF_BT4,
        'depth': 1000,
    }
]
# programa e som apertam mais com um filtro antes; o lote guarda qual foi usado
FILTROS = {3: XZ, 6: [{'id': lzma.FILTER_X86}] + XZ, 7: [{'id': lzma.FILTER_DELTA, 'dist': 4}] + XZ}


def aperta_lote(x, tx):
    """Texto: o menor entre xz e bz2 (livro costuma preferir bz2). O resto: xz com cada filtro."""
    op = [
        (f, lzma.compress(x, lzma.FORMAT_RAW, filters=FILTROS[f]))
        for f in ((3,) if tx else FILTROS)
    ] + [(8, bz2.compress(x, 9))]
    return min(op, key=lambda y: len(y[1]))


def abre_lote(m, z):
    return (
        bz2.decompress(z)
        if m == 8
        else lzma.decompress(z, lzma.FORMAT_RAW, filters=FILTROS[m])
        if m in FILTROS
        else desaperta(z)
    )


XZI = [
    {
        'id': lzma.FILTER_LZMA2,
        'preset': 9 | lzma.PRESET_EXTREME,
        'dict_size': 1 << 17,
        'lc': 3,
        'lp': 0,
        'pb': 0,
    }
]
DIAS_FRIO = 30  # sem uso por tantos dias: pode esfriar
DIAS_QUENTE = 3  # lido em tantos dias diferentes dentro desse prazo: vale esquentar
LOTE_MINIMO = 1 << 20  # nao vale fazer lote com menos texto que isso
ARRUMA_POR_VEZ = 64 << 20  # quanto a arrumacao automatica mexe de cada vez


def hoje():
    return int(time.time() // 86400)


TREINA_A_PARTIR = 512 << 10  # abaixo disso a lista de palavras ocupa mais do que economiza
SEM_LISTA_ATE = (
    1536 << 10
)  # banco com menos texto que isso nao guarda a lista da busca: abre tudo e procura, que da na mesma
MAX_PALAVRA = 40  # o indice guarda so o comeco de "palavras" gigantes
MAX_BLOCOS_BUSCA = 150  # teto de blocos abertos por busca (avisa quando corta)
BLOCOS_PROCURA = 30  # quantos blocos a busca --qualquer abre, comecando pelos mais promissores
JANELA = 1500  # tamanho do trecho que recebe nota
MIOLO = 260  # letras de cada resultado na resposta curta
PONTOS_ETIQUETA = 0.3  # quanto vale a etiqueta que aponta para o trecho (medido na prova de busca)
LINHA_GIGANTE = 3000  # linha maior que isso ganha endereco com a letra: D3:1@48210
BLOCOS_BASTAM = 12  # depois disso, para se ja achou o dobro do pedido com todas as palavras juntas
ERRO_MINIMO = 5  # palavra mais curta que isso nao e corrigida: teria parecidas demais
PASSO = (
    1 << 20
)  # as pecas do bloco 7 sao numeradas a partir de 7 * PASSO: cada galho cresce sem mexer nos outros
GALHO_PROPRIO = 1 << 20  # galho menor que isso nem tenta ter dicionario proprio
APP_ID = 0x42414E43  # "BANC"
FORMATO = 11  # mudou o formato? copie antes o programa para antigos/v11 e some 1 aqui (o comando atualizar usa a copia)


class Erro(Exception):
    pass


OCUPADO = 'O banco esta em uso por outro programa. Espere um pouco e tente de novo.'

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
create table pdf(doc integer primary key, sha blob, tam int, data int, paginas int, inicios blob, impressas blob, aviso text);
create table figura(id integer primary key, doc int, sha text, paginas blob, larg int, alt int, parte real, tipo text, descricao text, dia int, numero int, bruto text, area text);
create table codigo(codigo text, texto text, desde int, ate int);
create table liga(de int, para int, como text, primary key(de,para)) without rowid;
"""


# ---------- numeros curtos ----------
def varint(ns):
    o = bytearray()
    for n in ns:
        while n > 127:
            o.append(n & 127 | 128)
            n >>= 7
        o.append(n)
    return bytes(o)


def le_varint(b, i=0, quantos=None):
    r = []
    n = s = 0
    while i < len(b) and (quantos is None or len(r) < quantos):
        c = b[i]
        i += 1
        n |= (c & 127) << s
        s += 7
        if c < 128:
            r.append(n)
            n = s = 0
    return r, i


# ---------- palavra -> codigo (a ideia do "elefante vira Y") ----------
# O proprio programa acha as ate 9.984 palavras que mais compensam. Cada uma vira 2 bytes; o primeiro e um byte que
# texto comum nao usa. Se ele aparecer no original, leva 0xC0 na frente. 0xC1 = trocar maiuscula/minuscula da 1a letra
# (assim "Casa" e "casa" gastam um codigo so).
PAL = rb'(?:[A-Za-z]|[\xc3-\xc5][\x80-\xbf]){3,}'
PRIMEIROS = bytes([*range(0xF5, 0x100), *(b for b in range(1, 32) if b not in (9, 10, 13))])
_CL = b''.join(b'\\x%02x' % b for b in PRIMEIROS)
RE_COD = re.compile(PAL + rb'|[\xc0\xc1' + _CL + rb']')
RE_DEC = re.compile(rb'(?s)(\xc0.|\xc1?[' + _CL + rb'].)')


def outra_caixa(w):
    return bytes((w[0] ^ 32,)) + w[1:] if w[0] < 128 else None


class Dic:
    def __init__(self, palavras):
        self.cod = c = {}
        self.inv = {b'\xc0' + bytes((i,)): bytes((i,)) for i in range(256)}
        ps = palavras.split(b'\n') if palavras else []
        cs = [bytes((PRIMEIROS[i // 256], i % 256)) for i in range(len(ps))]
        for w, k in zip(ps, cs):
            c[w] = k
            self.inv[k] = w
        for w, k in zip(ps, cs):
            o = outra_caixa(w)
            if o:
                self.inv[b'\xc1' + k] = o
                c.setdefault(o, b'\xc1' + k)

    def codifica(self, t):
        g = self.cod.get
        return RE_COD.sub(lambda m: g(m[0]) or (b'\xc0' + m[0] if len(m[0]) == 1 else m[0]), t)

    def decodifica(self, t):
        s = RE_DEC.split(t)
        s[1::2] = map(self.inv.__getitem__, s[1::2])
        return b''.join(s)


def treina(amostras):
    """Acha as palavras que mais compensam. -> lista (uma por linha) ou None"""
    c = Counter(w for t in amostras for w in re.findall(PAL, t))
    junta = {}
    for w, n in c.items():
        o = outra_caixa(w)
        m = c.get(o, 0) if o else 0
        if n > m or n == m and (not o or w > o):
            junta[w] = n + m
    top = [
        w for w, n in sorted(junta.items(), key=lambda x: (-x[1] * (len(x[0]) - 2), x[0])) if n > 3
    ][: len(PRIMEIROS) * 256]
    top.sort(key=lambda w: (-junta[w], w))
    return b'\n'.join(top) or None


# ---------- palavras sem acento e sem maiuscula ----------
@lru_cache(None)
def letra(c):
    if ord(c) >= 0x2500:
        return c.lower()
    return ''.join(
        x for x in unicodedata.normalize('NFD', c.lower()) if not unicodedata.combining(x)
    )


def norma(s):
    return ''.join(map(letra, s))


@lru_cache(1)
def variantes():
    v = {}
    for i in range(0x30, 0x2500):
        c = chr(i)
        if c.isalnum():
            v.setdefault(letra(c), []).append(c)
    return v


JUNTA = r'[\W_]+(?:(?<=\n)\d{1,4}[ \t]*\r?\n[\W_]*)?'  # entre duas palavras de uma frase pode haver um numero de pagina sozinho na linha
RE_PAL = re.compile(r'[\w\u0300-\u036f]+')


@lru_cache(200_000)
def partes_da_palavra(w):
    return tuple(p for x in w.split('_') if (p := norma(x)[:MAX_PALAVRA]))


# Palavra partida no fim da linha ("pre-" / "paro"): alem dos pedacos, a busca conhece a palavra emendada.
RE_HIFEN = re.compile(r'-[ \t]*\r?\n[ \t]*(?=\w)')
RE_FIM = re.compile(r'[\w\u0300-\u036f]+\Z')


def partidas(t):
    """-> (onde comeca, onde comeca a segunda parte, onde termina, palavra emendada)"""
    for m in RE_HIFEN.finditer(t):
        a = RE_FIM.search(t[max(0, m.start() - 160) : m.start()])
        b = RE_PAL.match(t, m.end())
        if a and b:
            yield m.start() - len(a[0]), m.end(), b.end(), a[0] + b[0]


def palavras(t):
    return {
        p for w in {*RE_PAL.findall(t), *(x[3] for x in partidas(t))} for p in partes_da_palavra(w)
    }


def termina_partida(a):
    return a[-16:].rstrip(b' \t\r\n\0').endswith(b'-')


def na_emenda(a, b, k):
    """Palavra partida bem entre uma peca e a seguinte do mesmo documento."""
    if not termina_partida(a):
        return set()
    x = le_texto(a[-320:], k)
    t = x + le_texto(b[:320], k)
    return {p for _, m, _, w in partidas(t) if m >= len(x) for p in partes_da_palavra(w)}


# Grafia antiga: "pharmacia" e "farmacia", "elle" e "ele" viram a mesma chave. A chave so serve para comparar; nunca aparece.
GRAFIA = [
    (re.compile(a), b)
    for a, b in (
        (r'ph', 'f'),
        (r'th', 't'),
        (r'rh', 'r'),
        (r'ch(?=[^aeiou]|$)', 'c'),
        (r'(?<=[aeiou])h(?=[aeiou])', ''),
        (r'y', 'i'),
        (r'mn', 'n'),
        (r'mpt', 'nt'),
        (r'pt', 't'),
        (r'ct', 't'),
        (r'gn(?=a)', 'n'),
        (r'^sc(?=[ei])', 'c'),
        (r'ou', 'oi'),
        (r'([^aeiou\dr])\1|(?<![aeiou])(r)r', r'\1\2'),
        (r'z$', 's'),
        (r'aes$', 'ais'),
        (r'^quasi$', 'quase'),
    )
]


@lru_cache(200_000)
def grafia(w):
    for g, b in GRAFIA:
        w = g.sub(b, w)
    return w


# ---------- a busca que perdoa: so entra quando a palavra nao existe onde se procura ----------
def perto(a, c):
    """a e c diferem por uma letra so: trocada, faltando, sobrando, ou duas vizinhas invertidas"""
    la, lc = len(a), len(c)
    i = 0
    if abs(la - lc) > 1 or a == c:
        return False
    while i < la and i < lc and a[i] == c[i]:
        i += 1
    if la == lc:
        return (
            a[i + 1 :] == c[i + 1 :]
            or a[i + 2 :] == c[i + 2 :]
            and a[i : i + 2] == c[i : i + 2][::-1]
        )
    return a[i + 1 :] == c[i:] if la > lc else a[i:] == c[i + 1 :]


TECLAS = (
    {
        (a, b)
        for l, m, d in (('qwertyuiop', 'asdfghjkl', 0), ('asdfghjkl', 'zxcvbnm', 0))
        for i, a in enumerate(l)
        for b in (l[i + 1 : i + 2], m[i : i + 1], m[max(0, i - 1) : i])
        if b
    }
    | {('z', 'x'), ('x', 'c'), ('c', 'v'), ('v', 'b'), ('b', 'n'), ('n', 'm')}
    | {
        (g[i], g[j])
        for g in ['sczx', 'gj', 'ie', 'ou', 'mn', 'bv', 'td', 'pb', 'qkc', 'iy', 'fv', 'hx']
        for i in range(len(g))
        for j in range(i)
    }
)


def engano_comum(a, c):
    """Letra trocada em palavra curta so vale se for vizinha no teclado ou de som parecido: "cenoura" nao e "censura". Palavra comprida quase nunca coincide por acaso."""
    if len(a) != len(c) or len(a) >= 8:
        return True
    d = [(x, y) for x, y in zip(a, c) if x != y]
    return len(d) == 2 or d[0] in TECLAS or d[0][::-1] in TECLAS


PLURAL = [
    (a, b)
    for a, bs in (
        ('ao', 'oes aes aos'),
        ('al', 'ais'),
        ('el', 'eis'),
        ('ol', 'ois'),
        ('ul', 'uis'),
        ('il', 'is eis'),
        ('m', 'ns'),
        ('n', 'ns nes'),
        ('r', 'res'),
        ('z', 'zes'),
        ('s', 'ses'),
    )
    for b in bs.split()
]


def outras_formas(w):
    """Plural e singular possiveis de uma palavra ja sem acento. So vale a que existir no banco."""
    r = [w[: -len(a)] + b for a, b in PLURAL if w.endswith(a)] + [
        w[: -len(b)] + a for a, b in PLURAL if w.endswith(b)
    ]
    r.append(w[:-1] if w[-1] == 's' else w + 's')  # aula/aulas, app/apps
    return [x for x in dict.fromkeys(r) if len(x) > 2 and x != w]


POT = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ', '0123456789-+n')
RE_POT = re.compile('([^\\W\\d_⁰¹²³⁴-⁹ⁿ]+)([⁰¹²³⁴-⁹⁻⁺ⁿ]+)')
RE_CIRC = re.compile(r'([^\W\d_]+)\^\{?(-?\d+)\}?')


def potencias(w):
    """mv² -> frases que acham mv^2, m v^2 e mv^{2}; mv^2 -> mv²"""
    junta = lambda f: [
        re.sub(r'[\W_]+', ' ', x).strip()
        for x in (
            f(lambda m: m[1] + ' ' + m[2].translate(POT) + ' '),
            f(
                lambda m: (
                    (' '.join(m[1]) if len(m[1]) < 4 else m[1]) + ' ' + m[2].translate(POT) + ' '
                )
            ),
        )
    ]
    if RE_POT.search(w):
        return ['"%s"' % x for x in dict.fromkeys(junta(lambda g: RE_POT.sub(g, w)))]
    if RE_CIRC.search(w):
        return [
            '"%s"'
            % re.sub(
                r'[^\w]+',
                ' ',
                RE_CIRC.sub(
                    lambda m: (
                        m[1]
                        + m[2].translate({ord(a): b for a, b in zip('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')})
                    ),
                    w,
                ),
            ).strip()
        ]
    return []


# palavras de pergunta, que nao ajudam a saber se o trecho e o certo
COMUNS = set(
    '''
        qual quais quando onde quem quantos quantas quanto quanta como porque para pela pelo
        pelas pelos entre sobre depois antes ainda tinha havia estava estavam eram foram fosse
        sido seria esse essa esses essas este esta estes estas aquele aquela aqueles aquelas
        isso isto aquilo dele dela deles delas numa num mais menos muito muita muitos muitas
        tudo toda todo todas todos cada outro outra outros outras mesmo mesma alguma algum nome
        coisa vezes fazer fazia fizeram disse dizer logo assim tambem apenas durante segundo
        conta parte lugar
'''.split()
)


def re_palavra(w, junta=''):
    return junta.join(
        '['
        + re.escape(''.join(variantes().get(c, [c, c.upper()] if len(c.upper()) == 1 else [c])))
        + '][\u0300-\u036f]*'
        for c in w
    )


# ---------- cortar em pecas: o corte depende do conteudo, entao mudar uma linha nao muda o resto ----------
# Tipos: 0 nao e texto; 1 UTF-8; 2 ANSI, o antigo do Windows (cp1252); 3 e 4 UTF-16. Os bytes guardados sao sempre os originais:
# o tipo so diz como ler na hora de procurar e mostrar.
COMO_LER = {
    0: ('latin-1', 'strict'),
    1: ('utf-8', 'surrogateescape'),
    2: ('cp1252', 'replace'),
    3: ('utf-16-le', 'replace'),
    4: ('utf-16-be', 'replace'),
}


def le_texto(t, k):
    return t.decode(*COMO_LER[k])


def tipo_de(t):
    def abre(c):
        try:
            t.decode(c)
            return True
        except UnicodeDecodeError:
            return False

    if len(t) % 2 == 0:
        if t[:2] == b'\xff\xfe' and abre('utf-16-le'):
            return 3
        if t[:2] == b'\xfe\xff' and abre('utf-16-be'):
            return 4
    if b'\0' in t:
        a = t[:8192]
        q = len(a) // 2
        par, impar = a[::2].count(0), a[1::2].count(0)
        if len(t) % 2 == 0 and q >= 4:
            if impar > q * 0.4 and par < q * 0.02 and abre('utf-16-le'):
                return 3
            if par > q * 0.4 and impar < q * 0.02 and abre('utf-16-be'):
                return 4
        return 0
    if abre('utf-8'):
        return 1
    altos = sum(t.count(bytes((b,))) for b in range(128, 256))
    bons = sum(
        map(
            len,
            re.findall(
                rb'[\xc2-\xdf][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2}|[\xf0-\xf4][\x80-\xbf]{3}', t
            ),
        )
    )
    estranhos = sum(t.count(bytes((b,))) for b in range(1, 32) if b not in (9, 10, 12, 13, 27))
    return 1 if bons * 2 > altos or estranhos * 50 > len(t) else 2


def corta(t, k=1):
    r = []
    ini = p = f = 0
    n = len(t)
    w = 2 if k > 2 else 1
    nl = b'\n' if w == 1 else b'\n\0' if k == 3 else b'\0\n'

    def linha(p):
        q = t.find(nl, p)
        while w == 2 and q >= 0 and q & 1:
            q = t.find(nl, q + 1)
        return q + w if q >= 0 else n

    while p < n:
        if f <= p:
            f = linha(p)
        if f - ini > 16384:
            if p > ini:
                r.append(t[ini:p])
                ini = p
                continue
            q = corta_linha(t, ini, k)
            r.append(t[ini:q])
            ini = p = q
            continue
        if f - ini >= 1500 and zlib.crc32(t[p:f]) % 2500 < f - p:
            r.append(t[ini:f])
            ini = f
        p = f
    if ini < n:
        r.append(t[ini:])
    return r


RE_FORA = re.compile(rb'[^A-Za-z0-9_\x80-\xff]')


def corta_linha(t, ini, k):
    """Linha gigante: corta entre palavras. So corta no meio de uma se ela tiver mais de 8 mil letras."""
    fim = ini + 16384
    meio = ini + 8192
    if k > 2:
        o = 'little' if k == 3 else 'big'
        for i in range(fim - 2, meio, -2):
            u = int.from_bytes(t[i : i + 2], o)
            if (
                not 0xD800 <= u < 0xE000
                and u != 95
                and not (chr(u).isalnum() or 0x300 <= u < 0x370)
            ):
                return i + 2
        return fim - 2 if 0xDC00 <= int.from_bytes(t[fim : fim + 2], o) < 0xE000 else fim
    q = t.rfind(b' ', meio, fim)
    if q < 0:
        q = max((m.start() for m in RE_FORA.finditer(t, meio, fim)), default=-1)
    if q >= 0:
        return q + 1
    while fim > ini + 16380 and t[fim] & 0xC0 == 0x80:
        fim -= 1
    return fim


# Texto tirado de PDF tem uma quebra de linha no fim de cada linha impressa ("palavra \n"). No frio, a quebra sai e fica so a
# conta de quantas palavras havia em cada linha; na volta ela e posta de novo no mesmo lugar.
RE_QUEBRA = re.compile(rb'(?<=[^\s])(?:( )| \n)(?=[^\s])')
RE_ESPACO = re.compile(rb'(?<=[^\s]) (?=[^\s])')


def cheio_de_quebras(t):
    return len(re.findall(rb'[^\s] \n[^\s]', t)) * 200 > len(t)  # pelo menos uma a cada 200 letras


def tira_quebras(t):
    o = []
    ns = []
    n = i = 0
    for m in RE_QUEBRA.finditer(t):
        if m[1]:
            n += 1
        else:
            ns.append(n)
            n = 0
            o.append(t[i : m.start()])
            i = m.end()
    o.append(t[i:])
    return b' '.join(o), varint(ns)


def poe_quebras(t, f):
    ns = iter(le_varint(f)[0])
    q = next(ns, None)
    o = []
    n = i = 0
    if q is None:
        return t
    for m in RE_ESPACO.finditer(t):
        if n < q:
            n += 1
            continue
        o += [t[i : m.start()], b' \n']
        i = m.end()
        n = 0
        q = next(ns, None)
        if q is None:
            break
    return b''.join(o) + t[i:]


def empacota(x):
    return min(
        (b'z' + zstd.compress(x, 19), b'x' + lzma.compress(x, lzma.FORMAT_RAW, filters=XZI)),
        key=len,
    )


def desempacota(x):
    return (
        zstd.decompress(x[1:])
        if x[:1] == b'z'
        else lzma.decompress(x[1:], lzma.FORMAT_RAW, filters=XZI)
    )


def eh_texto(t):
    return b'\0' not in t


def aperta(x):
    import apertado

    z = apertado.compacta(x)
    if apertado.abre(z, len(x)) != x:
        raise Erro('Falha interna: o modo apertado nao voltou identico. Nada foi gravado.')
    return varint([len(x)]) + z


def desaperta(z):
    import apertado

    try:
        (n,), i = le_varint(z, 0, 1)
        return apertado.abre(z[i:], n)
    except Exception:
        return None


def processos(n):
    return ProcessPoolExecutor(min(12, max(1, (os.cpu_count() or 4) - 2), max(1, n)))


Ficha = namedtuple('Ficha', 'chave galho apagado por texto nome')


def chave(raiz, nome):
    return os.path.normcase(os.path.join(raiz, nome))


# trecho achado. linha: onde esta; l1-l2: faixa para abrir; coluna: letra dentro da linha, quando ela e gigante; tambem: copias iguais
Alvo = namedtuple(
    'Alvo', 'normal partida ps com cada raro junto'
)  # raro: blocos da palavra mais rara; junto: blocos com todas
Achado = namedtuple(
    'Achado',
    'nota doc linha trecho antigo cobre l1 l2 janela tambem coluna',
    defaults=(None, (), None),
)


def mistura(filas, perto=12, k=60):
    """Junta filas de Achados: cada trecho ganha pontos pela posicao em cada fila (1/(k+posicao)). Trechos do mesmo lugar contam como um so."""
    v = []
    for f in filas:
        for i, x in enumerate(f, 1):
            y = next(
                (y for y in v if y[1].doc == x.doc and abs(y[1].linha - x.linha) <= perto), None
            )
            if y:
                y[0] += 1 / (k + i)
            else:
                v.append([1 / (k + i), x])
    return [x for _, x in sorted(v, key=lambda y: -y[0])]


class Doc:
    def __init__(self, i, corridas, k, antigo):
        self.i = i
        self.corridas = corridas
        self.k = k
        self.antigo = antigo
        self.blocos = frozenset(a // PASSO for a, _ in corridas)
        self._p = None

    @property
    def pecas(self):
        if self._p is None:
            self._p = [q for a, n in self.corridas for q in range(a, a + n)]
        return self._p

    def tem(self, peca):
        return any(a <= peca < a + n for a, n in self.corridas)


Trecho = namedtuple('Trecho', 'doc j ps t ini')


class Banco:
    sentido = None  # lugar da busca por sentido: funcao (consulta, quantos, galho, doc) -> [Achado]. Vazio ate haver um modelo aprovado

    def __init__(self, caminho, criar=False):
        novo = not os.path.exists(caminho) or os.path.getsize(caminho) == 0
        if novo and not criar:
            raise Erro(f'Nao achei o banco: {caminho}')
        self.caminho = caminho
        self.c = c = sqlite3.connect(caminho, timeout=30, isolation_level=None)
        try:
            c.execute('pragma synchronous=full')
            if novo:
                c.execute('pragma page_size=512')
                c.execute('begin immediate')
                if not c.execute('select count(*) from sqlite_master').fetchone()[0]:
                    for s in ESQUEMA.split(';'):
                        c.execute(s)
                    c.execute(f'pragma application_id={APP_ID}')
                    c.execute(f'pragma user_version={FORMATO}')
                c.execute('commit')
            if c.execute('pragma application_id').fetchone()[0] != APP_ID:
                raise Erro('Esse arquivo nao e um banco desta ferramenta.')
            v = c.execute('pragma user_version').fetchone()[0]
            if v < FORMATO:
                raise Erro(
                    f'Este banco e do formato {v} e o programa ja usa o {FORMATO}. Nada se perdeu. Rode uma vez: banco.py "{caminho}" atualizar   (o arquivo antigo fica guardado ao lado)'
                )
            if v > FORMATO:
                raise Erro(
                    f'Este banco e do formato {v}, mais novo que este programa ({FORMATO}). Use o programa mais novo.'
                )
        except sqlite3.DatabaseError as e:
            c.close()
            raise Erro(OCUPADO if 'locked' in str(e) else f'Arquivo ilegivel como banco: {e}')
        except Erro:
            c.close()
            raise
        self.cache = OrderedDict()
        self.dics = {}
        self._ini = None
        self.lotes = OrderedDict()
        self._pal = self._fic = None
        self._vig = {}
        self._ori = {}
        self.avisos = []
        self.pulados = 0
        self.espalhado = False
        self.trocas = []
        self.sugere = []
        self._voc = None

    def fecha(self):
        self.c.close()

    # ----- blocos -----
    def dic(self, i):
        if i not in self.dics:
            x = self.c.execute('select palavras from dic where id=?', (i,)).fetchone()
            if not x:
                raise Erro(
                    f'Falta o dicionário {i}, a chave destes textos. Sem ele eles não abrem. Use uma cópia do banco.'
                )
            self.dics[i] = Dic(desempacota(x[0]))
        return self.dics[i]

    # metodo = jeito * 2 + (1 se tem palavra-codigo). Jeitos: 0 zstd, 1 bz2, 5 sem compactar
    def descompacta(self, metodo, dic, z):
        j = metodo >> 1
        if j == 0:
            t = zstd.decompress(z)
        elif j == 1:
            t = bz2.decompress(z)
        elif j == 5:
            t = z
        else:
            raise Erro(f'Metodo {metodo} desconhecido.')
        return self.dic(dic).decodifica(t) if metodo & 1 else t

    def compacta(self, t, dic):
        """Escolhe o menor jeito e confere na hora que volta identico."""
        d = self.dics[dic] if dic else None
        fs = [(0, t)] + ([(1, d.codifica(t))] if d else [])
        op = []
        for k, x in fs:
            if d and not k and eh_texto(t):
                continue  # em texto, com palavra-codigo sempre fica menor
            op += [(k, zstd.compress(x, 19)), (2 + k, bz2.compress(x, 9))]
        m, z = min(op, key=lambda x: len(x[1]))
        if len(z) > 0.98 * len(t):
            m, z = 10, t  # foto, video, zip: ja vem apertado; compactar so gastaria tempo
        if self.descompacta(m, dic, z) != t:
            raise Erro('Falha interna: o bloco nao voltou identico. Nada foi gravado.')
        return m, z

    def compacta_varios(self, textos, dic):
        with ThreadPoolExecutor(min(12, os.cpu_count() or 4)) as ex:
            return list(ex.map(lambda t: self.compacta(t, dic), textos))

    def bloco(self, i):
        """-> (bytes, primeira peca, onde comeca cada peca)"""
        if i in self.cache:
            self.cache.move_to_end(i)
            return self.cache[i]
        r = self.c.execute(
            'select primeira,n,metodo,dic,pecas,z,lote,parte from bloco where id=?', (i,)
        ).fetchone()
        if not r:
            raise Erro(f'Bloco {i} sumiu: banco danificado.')
        tam, _ = le_varint(r[4], 0, r[1])
        pos = [0]
        for x in tam:
            pos.append(pos[-1] + x)
        v = self.cache[i] = (
            self.descompacta(r[2], r[3], r[5]) if r[5] is not None else self.do_lote(r[6], r[7]),
            r[0],
            pos,
        )
        if len(self.cache) > 64:
            self.cache.popitem(False)
        return v

    # ----- quente e frio -----
    def do_lote(self, l, parte):
        if l not in self.lotes:
            r = self.c.execute(
                'select metodo,dic,partes,z,quebras from lote where id=?', (l,)
            ).fetchone()
            if not r:
                raise Erro(f'Lote {l} sumiu: banco danificado.')
            x = abre_lote(r[0], r[3])
            if x is None:
                raise Erro(f'Lote {l} nao abre: banco danificado.')
            self.poe_lote(l, r, x)
        self.lotes.move_to_end(l)
        x, pos, com, dic, qs = self.lotes[l]
        t = x[pos[parte] : pos[parte + 1]]
        t = self.dic(dic).decodifica(t) if com[parte] else t
        return poe_quebras(t, qs[parte]) if qs else t

    def poe_lote(self, l, r, x):
        p, _ = le_varint(r[2])
        pos = [0]
        for q in p:
            pos.append(pos[-1] + (q >> 1))
        if pos[-1] != len(x):
            raise Erro(f'Lote {l} com tamanho errado: banco danificado.')
        qs = None
        if r[4]:
            f = desempacota(r[4])
            qs = []
            i = 0
            while i < len(f):
                (n,), i = le_varint(f, i, 1)
                qs.append(f[i : i + n])
                i += n
        self.lotes[l] = x, pos, [q & 1 for q in p], r[1], qs
        while sum(len(y[0]) for y in self.lotes.values()) > 64 << 20 and len(self.lotes) > 1:
            self.lotes.popitem(False)

    def adianta(self):
        """Lote apertado abre muito devagar: quando vai precisar de todos, abre varios ao mesmo tempo."""
        ls = [
            r
            for r in self.c.execute(
                'select id,metodo,dic,partes,z,quebras from lote where metodo=4'
            ).fetchall()
            if r[0] not in self.lotes
        ][:120]
        if len(ls) > 1:
            with processos(len(ls)) as ex:
                for r, x in zip(ls, ex.map(desaperta, [r[4] for r in ls])):
                    if x is not None:
                        self.poe_lote(r[0], r[1:], x)

    def lentos(self):
        """Blocos em lote apertado que ainda nao foi aberto -> lote. Cada um leva segundos para abrir."""
        return {
            b: l
            for b, l in self.c.execute(
                'select b.id,lote from bloco b join lote l on l.id=lote where b.z is null and l.metodo=4'
            )
            if l not in self.lotes
        }

    def esfriar(self, blocos=None, jeito='forte', sobra=0.1):
        """Em dois passos: 1) grava o lote ao lado do que ja existe; 2) rele do disco, compara, e so entao solta o texto quente.
        Se cair no meio, o texto quente continua la. -> quantos blocos esfriaram"""
        c = self.c
        quer = None if blocos is None else set(blocos)
        por = {}
        volta = []
        c.execute('begin immediate')
        try:
            c.execute(
                'delete from lote where id not in(select lote from bloco where lote is not null)'
            )
            if jeito == 'apertado':
                self.faz_lista()  # lote apertado demora demais para procurar abrindo tudo
            for i, g, m, l, tx in c.execute(
                'select id,galho,metodo,lote,texto from bloco where z is not null order by id'
            ).fetchall():
                if quer is not None and i not in quer or m == 10:
                    continue  # 10 = ja nao compacta, nada a ganhar
                if l:
                    volta.append(i)  # esfriou antes e o lote ainda vale: basta conferir e soltar
                else:
                    por.setdefault((g, tx), []).append(i)
            grupos = []
            for (g, tx), ids in por.items():
                dic = self.dic_do_galho(g) if tx else None
                lote = []
                n = 0
                for i in ids:
                    t = len(self.bloco(i)[0])
                    if lote and n + t > LOTES[jeito]:
                        grupos.append((dic, lote, tx))
                        lote = []
                        n = 0
                    lote.append(i)
                    n += t
                if lote:
                    grupos.append((dic, lote, tx))

            def monta(g, quebras=False):
                dic, ids, tx = g
                xs = []
                ps = []
                qs = []
                for i in ids:
                    t = self.bloco(i)[0]
                    o = t
                    if quebras:
                        t, f = tira_quebras(t) if cheio_de_quebras(t) else (t, b'')
                        qs.append(varint([len(f)]) + f)
                        if poe_quebras(t, f) != o:
                            return None
                    x = self.dic(dic).codifica(t) if dic and eh_texto(t) else t
                    xs.append(x)
                    ps.append(len(x) << 1 | (x is not t))
                return (
                    dic,
                    ids,
                    varint(ps),
                    b''.join(xs),
                    tx,
                    empacota(b''.join(qs)) if qs else None,
                )

            def de_pdf(g):
                return g[2] and any(cheio_de_quebras(self.bloco(i)[0]) for i in g[1])

            def lotes():
                if jeito == 'apertado':
                    M = [monta(g) for g in grupos]
                    if M:
                        with processos(len(M)) as ex:
                            yield from (
                                (m, 4, z) for m, z in zip(M, ex.map(aperta, [m[3] for m in M]))
                            )
                else:
                    for k in range(0, len(grupos), 4):
                        G = grupos[k : k + 4]
                        M = [monta(g) for g in G]
                        pdf = [g for g in G if de_pdf(g)]
                        with ThreadPoolExecutor(4) as ex:
                            R = [
                                (m, *y)
                                for m, y in zip(M, ex.map(lambda m: aperta_lote(m[3], m[4]), M))
                            ]
                        for n, g in enumerate(G):
                            q = monta(g, True) if g in pdf else None
                            if (
                                q
                                and (y := aperta_lote(q[3], True))
                                and len(y[1]) + len(q[5]) < len(R[n][2])
                            ):
                                R[n] = (q, *y)
                        yield from R

            for (dic, ids, ps, _, _, qb), f, z in lotes():
                if (
                    len(z) + len(qb or b'')
                    >= c.execute(
                        f"select sum(length(z)) from bloco where id in({','.join(map(str, ids))})"
                    ).fetchone()[0]
                ):
                    continue  # nao ficou menor
                l = c.execute(
                    'insert into lote(metodo,dic,partes,z,quebras) values(?,?,?,?,?)',
                    (f, dic, ps, z, qb),
                ).lastrowid
                c.executemany(
                    'update bloco set lote=?,parte=? where id=?',
                    [(l, k, i) for k, i in enumerate(ids)],
                )
                volta += ids
            c.execute('commit')
        except BaseException:
            if c.in_transaction:
                c.execute('rollback')
            raise
        self.cache.clear()
        self.lotes.clear()
        self.adianta()
        c.execute('begin immediate')  # segundo passo
        try:
            for i in sorted(volta):
                r = c.execute(
                    'select metodo,dic,z,lote,parte from bloco where id=?', (i,)
                ).fetchone()
                if r and r[2] is not None and r[3]:
                    if self.do_lote(r[3], r[4]) != self.descompacta(*r[:3]):
                        raise Erro(
                            f'O bloco {i} nao voltou identico do lote frio. O texto quente foi mantido.'
                        )
                    c.execute('update bloco set z=null where id=?', (i,))
            c.execute('commit')
        except BaseException:
            if c.in_transaction:
                c.execute('rollback')
            raise
        self.cache.clear()
        self.dics.clear()
        self.encolhe(sobra)
        return len(volta)

    def esquentar(self, blocos=None):
        """Grava de novo o texto quente. O lote frio fica: se esfriar outra vez sem mudar, nao precisa apertar de novo."""
        c = self.c
        quer = None if blocos is None else set(blocos)
        self.adianta()
        c.execute('begin immediate')
        try:
            ids = [
                (i, g)
                for i, g in c.execute(
                    'select id,galho from bloco where z is null order by lote,parte'
                ).fetchall()
                if quer is None or i in quer
            ]
            for k in range(0, len(ids), 48):
                for g in {g for _, g in ids[k : k + 48]}:
                    dic = self.dic_do_galho(g)
                    js = [i for i, h in ids[k : k + 48] if h == g]
                    if dic:
                        self.dic(dic)
                    for i, (m, z) in zip(
                        js, self.compacta_varios([self.bloco(i)[0] for i in js], dic)
                    ):
                        c.execute(
                            'update bloco set z=?,metodo=?,dic=? where id=?',
                            (z, m, dic if m & 1 else None, i),
                        )
            c.execute('commit')
        except BaseException:
            if c.in_transaction:
                c.execute('rollback')
            raise
        if quer is None:
            c.execute('update bloco set lote=null,parte=null')
            c.execute('delete from lote')
            self.encolhe()  # tudo quente: a copia fria so ocuparia lugar
        return len(ids)

    def marca_uso(self, blocos):
        """No maximo uma gravacao pequena por bloco por dia. Se o banco estiver ocupado, deixa para la."""
        c = self.c
        h = hoje()
        novos = [
            i
            for i in set(blocos)
            if not c.execute('select 1 from uso where bloco=? and dia=?', (i, h)).fetchone()
        ]
        if not novos:
            return
        c.execute('pragma busy_timeout=50')  # anotar o uso nao vale fazer ninguem esperar
        try:
            c.execute('begin immediate')
        except sqlite3.OperationalError:
            return
        finally:
            c.execute('pragma busy_timeout=30000')
        c.executemany(
            'insert into uso values(?,?,1) on conflict(bloco) do update set vezes=case when dia<? then 1 else vezes+1 end,dia=excluded.dia',
            [(i, h, h - DIAS_FRIO) for i in novos],
        )
        c.execute('commit')

    def arrumar(self, dias=DIAS_FRIO, limite=None):
        """Esquenta o que foi lido em varios dias e esfria o que ficou parado. -> (esquentou, esfriou)"""
        c = self.c
        h = hoje()
        q = [
            i
            for (i,) in c.execute(
                'select b.id from bloco b join uso u on u.bloco=b.id where z is null and u.dia>=? and vezes>=?',
                (h - dias, DIAS_QUENTE),
            )
        ]
        f = {}
        n = 0
        for i, g, l in c.execute(
            'select b.id,galho,lote from bloco b left join uso u on u.bloco=b.id where z is not null and metodo<>10 and max(coalesce(b.dia,0),coalesce(u.dia,0))<? order by b.id',
            (h - dias,),
        ).fetchall():
            if limite and n >= limite:
                break
            f.setdefault((g, bool(l)), []).append(i)
            n += BLOCO
        fr = [i for (g, l), ids in f.items() if l or len(ids) * BLOCO >= LOTE_MINIMO for i in ids]
        a = self.esquentar(q) if q else 0
        b = self.esfriar(fr, sobra=0.25) if fr else 0
        c.execute("insert or replace into meta values('arrumado',?)", (h,))
        return a, b

    def encolhe(self, sobra=0.1):
        """Devolve ao disco o espaco vazio. Regrava o arquivo todo, entao so quando a sobra vale a pena."""
        livre, pg = (
            self.c.execute(f'pragma {x}').fetchone()[0] for x in ('freelist_count', 'page_count')
        )
        if livre > 16 and livre > pg * sobra:
            try:
                self.c.execute('vacuum')
            except sqlite3.OperationalError as e:
                self.avisos.append(
                    f'Tudo foi gravado, mas nao consegui devolver o espaco vazio ao disco ({e}).'
                )

    def blocos_das_linhas(self, d, l1, l2):
        r = set()
        n = 1
        m, tx = self.c.execute('select mapa,texto from doc where id=?', (d,)).fetchone()
        for a, q in self.corridas(m):
            k = self.quebras(a, q, tx)
            if n <= l2 and n + k >= l1:
                r.add(a // PASSO)
            n += k
        return r

    def blocos_do_doc(self, d):
        r = self.c.execute('select mapa from doc where id=?', (d,)).fetchone()
        return {a // PASSO for a, _ in self.corridas(r[0])} if r else set()

    def inicios(self):
        if self._ini is None:
            x = self.c.execute('select primeira,id from bloco order by id').fetchall()
            self._ini = [a for a, _ in x], [b for _, b in x]
        return self._ini

    def pecas(self, a, n):
        """bytes das pecas a .. a+n-1"""
        ini, ids = self.inicios()
        r = []
        while n:
            k = bisect.bisect_right(ini, a) - 1
            if k < 0:
                raise Erro('Peca sem bloco: banco danificado.')
            t, p, pos = self.bloco(ids[k])
            j = min(n, len(pos) - 1 - (a - p))
            if j <= 0:
                raise Erro('Peca sem bloco: banco danificado.')
            r.append(t[pos[a - p] : pos[a - p + j]])
            a += j
            n -= j
        return b''.join(r)

    def corridas(self, mapa):
        v, _ = le_varint(mapa)
        return list(zip(v[::2], v[1::2]))

    def original(self, doc):
        r = self.c.execute('select mapa from doc where id=?', (doc,)).fetchone()
        if not r:
            raise Erro(f'Nao existe D{doc}.')
        return b''.join(self.pecas(a, n) for a, n in self.corridas(r[0]))

    # ----- qual documento e o atual? A mesma regra para todo o programa: mesmo caminho completo = mesmo documento -----
    def agora(self):
        return self.c.execute('pragma data_version').fetchone()[0], self.c.total_changes

    def fichas(self):
        """-> (ficha de cada documento, numero do atual de cada caminho)"""
        v = self.agora()
        if self._fic is None or self._fic[0] != v:
            F = {}
            U = {}
            for i, rz, nm, g, ap, por, tx in self.c.execute(
                'select d.id,r.caminho,nome,galho,apagado,por,texto from doc d join raiz r on r.id=raiz order by d.id'
            ):
                k = chave(rz, nm)
                F[i] = Ficha(k, g, ap, por, tx, nm)
                if k not in U or ap is None or F[U[k]].apagado is not None:
                    U[k] = i
            self._fic = v, F, U
        return self._fic[1:]

    def irmaos(self, d):
        """Todas as versoes do mesmo arquivo."""
        F, _ = self.fichas()
        if d not in F:
            raise Erro(f'Nao existe D{d}.')
        return [i for i, f in F.items() if f.chave == F[d].chave]

    def antigo(self, d):
        """Ja existe versao mais nova, ou alguem disse que outro documento o substitui (e esse outro nao foi apagado)."""
        F, U = self.fichas()
        f = F[d]
        return U[f.chave] != d or bool(f.por in F and F[f.por].apagado is None)

    def vigentes(self, galho=None, doc=None):
        """Documentos onde a busca procura -> (atuais, antigos), do mais novo para o mais velho"""
        v = self.agora()
        g = galho, doc
        if g not in self._vig or self._vig[g][0] != v:
            at = []
            an = []
            fi = {
                i
                for (i,) in self.c.execute(
                    "select d.id from doc d join raiz r on r.id=d.raiz where r.caminho='fichas da ia'"
                )
            }
            for i, m, k in self.c.execute(
                'select id,mapa,texto from doc where apagado is null and texto>0 and (? is null or galho=?) and (? is null or id=?) order by id desc',
                (galho, galho, doc, doc),
            ).fetchall():
                a = self.antigo(i)
                if a and i in fi and doc is None:
                    continue  # versao antiga de ficha da IA: so aparece se pedida (--doc)
                (an if a else at).append(Doc(i, self.corridas(m), k, a))
            self._vig = {g: (v, at, an)}
        return self._vig[g][1:]

    def quebras(self, a, n, k):
        t = self.pecas(a, n)
        return le_texto(t, k).count('\n') if k > 2 else t.count(b'\n')

    def linhas_ate(self, d, j):
        """Quantas quebras de linha ha antes da peca numero j do documento."""
        q = 0
        for a, n in d.corridas:
            if j <= 0:
                break
            q += self.quebras(a, min(n, j), d.k)
            j -= n
        return q

    def trecho(self, d, j, z):
        """Texto de verdade das pecas j..z-1 do documento, em ordem."""
        ps = d.pecas[j:z]
        ts = [le_texto(self.pecas(p, 1), d.k) for p in ps]
        ini = [0]
        for t in ts:
            ini.append(ini[-1] + len(t))
        return Trecho(d, j, ps, ''.join(ts), ini)

    def coluna(self, x, s):
        """Letra dentro da linha, so quando a linha e gigante (a faixa de linhas nao ajudaria a achar o lugar)."""
        n = x.t.rfind('\n', 0, s)
        c = s - n
        j = x.j
        while n < 0 and j:
            j -= 1
            t = le_texto(self.pecas(x.doc.pecas[j], 1), x.doc.k)
            n = t.rfind('\n')
            c += len(t) - n - 1
        f = x.t.find('\n', s)
        z = (f if f >= 0 else len(x.t)) - s
        j = x.j + len(x.ps)
        while f < 0 and j < len(x.doc.pecas) and c + z <= LINHA_GIGANTE:
            t = le_texto(self.pecas(x.doc.pecas[j], 1), x.doc.k)
            f = t.find('\n')
            z += f if f >= 0 else len(t)
            j += 1
        return c if c + z > LINHA_GIGANTE else None

    def legivel(self, d):
        """O documento em UTF-8, para mostrar e contar linhas. O original em bytes continua sendo original(d)."""
        k = self.c.execute('select texto from doc where id=?', (d,)).fetchone()
        t = self.original(d)
        return (
            le_texto(t, k[0]).removeprefix('\ufeff').encode('utf-8', 'surrogateescape')
            if k and k[0] > 1
            else t.removeprefix(b'\xef\xbb\xbf')
            if k and k[0]
            else t
        )

    # ----- tronco e galhos -----
    def meta(self, k):
        x = self.c.execute('select valor from meta where chave=?', (k,)).fetchone()
        return x[0] if x else None

    def novo_dic(self, d):
        return self.c.execute('insert into dic(palavras) values(?)', (empacota(d),)).lastrowid

    def dic_do_galho(self, g):
        x = self.c.execute('select dic from galho where id=?', (g,)).fetchone()
        return x[0] if x and x[0] else self.meta('tronco')

    def galho(self, nome, criar=False):
        """Acha o galho sem ligar para maiuscula e acento."""
        nome = ' '.join(nome.split())
        for i, n in self.c.execute('select id,nome from galho'):
            if norma(n) == norma(nome):
                return i
        if not criar:
            raise Erro(f'Nao existe o galho "{nome}". Veja: galhos.')
        if not nome or len(nome) > 80:
            raise Erro('Nome de galho vazio ou longo demais.')
        return self.c.execute('insert into galho(nome) values(?)', (nome,)).lastrowid

    # ----- guardar -----
    def guardar(self, itens, amostra=None, total=0, ids=None, traduz=None, galho=None):
        """itens: gera (raiz, nome, funcao que le os bytes). Tudo entra junto ou nada entra."""
        c = self.c
        c.execute('begin immediate')
        try:
            r = self._guardar(itens, amostra, total, ids or {}, traduz, galho)
            c.execute('commit')
        except BaseException:
            if c.in_transaction:
                c.execute('rollback')
            self.cache.clear()
            self._ini = None
            self.dics.clear()
            raise
        try:
            self.encolhe()
        except sqlite3.OperationalError as e:
            self.avisos.append(f'Tudo foi gravado, mas a faxina do arquivo falhou ({e}).')
        return r

    def _guardar(self, itens, amostra, total, ids, traduz, galho):
        c = self.c
        self.cache.clear()
        self._ini = None
        self.dics.clear()
        self.lotes.clear()
        did = self.meta('tronco')
        ja = c.execute('select coalesce(sum(tam),0) from doc').fetchone()[0]
        if not did and amostra and ja + total >= TREINA_A_PARTIR:
            d = treina(amostra())
            if d:
                did = self.novo_dic(d)
                c.execute("insert or replace into meta values('tronco',?)", (did,))
        gid = self.galho(galho or 'geral', True)
        did = self.dic_do_galho(gid)
        if did:
            self.dic(did)
        vistos = {}
        ult = {}
        maior = 0  # impressao digital curta -> numero da peca
        for i, g, p, n, b, tx in c.execute(
            'select id,galho,primeira,n,pecas,texto from bloco order by id'
        ):
            _, k = le_varint(b, 0, n)
            maior = i
            if g == gid:
                ult[tx] = i
            for j in range(n):
                vistos.setdefault(b[k + 6 * j : k + 6 * j + 6], p + j)
        docs = {}
        shas = {}
        todas = {}
        mortos = {}
        for i, rz, nm, s, m, tx, gd in c.execute(
            'select d.id,r.caminho,nome,sha,mapa,texto,galho from doc d join raiz r on r.id=raiz order by d.id'
        ):
            docs[k := chave(rz, nm)] = i, s, gd
            shas[s] = m, tx
            todas.setdefault(k, []).append(i)
        for i, rz, nm in c.execute(
            'select d.id,r.caminho,nome from doc d join raiz r on r.id=raiz where apagado is not null'
        ):
            mortos.setdefault(chave(rz, nm), []).append(i)
        entradas = {}
        if traduz:
            for rz, nm, e in c.execute(
                'select r.caminho,nome,entrada from doc d join raiz r on r.id=raiz order by d.id'
            ):
                entradas[chave(rz, nm)] = e
        novo_id = max(
            self.meta('maior_doc') or 0,
            c.execute('select coalesce(max(id),0) from doc').fetchone()[0],
        )

        def repetido(ch):
            """O arquivo e igual ao que ja esta aqui. Se estava marcado para apagar, voltam todas as versoes; se foi pedido outro galho, muda."""
            m = mortos.pop(ch, ())
            c.executemany('update doc set apagado=null where id=?', [(i,) for i in m])
            g = galho and docs[ch][2] != gid
            if g:
                c.executemany('update doc set galho=? where id=?', [(gid, i) for i in todas[ch]])
                docs[ch] = *docs[ch][:2], gid
                rel['mudaram'] += 1
            if m:
                rel['novos'] += 1
            elif not g:
                rel['iguais'] += 1

        # um bloco aberto para cada tipo (foto no meio atrapalharia o texto)
        mem = {}
        fila = []
        post = {}
        aberto = {}

        def abre_bloco(tx):
            nonlocal maior
            maior += 1
            aberto[tx] = dict(id=maior, prox=maior * PASSO, pecas=[], velhas=0, tam=0)

        for tx, i in ult.items():  # o ultimo bloco deste galho ainda tem espaco: reabre e completa
            t, p, pos = self.bloco(i)
            if len(t) < BLOCO * 3 // 4:
                k = len(pos) - 1
                ps = [(p + j, t[pos[j] : pos[j + 1]], False) for j in range(k)]
                mem.update((n, b) for n, b, _ in ps)
                aberto[tx] = dict(id=i, prox=p + k, pecas=ps, velhas=k, tam=len(t))

        def solta():
            for (i, ps, v, etx), (m, z) in zip(
                fila,
                self.compacta_varios([b''.join(b for _, b, _ in f[1]) for f in fila], did)
                if fila
                else (),
            ):
                c.execute(
                    'insert or replace into bloco values(?,?,?,?,?,?,?,?,null,null,?,?)',
                    (
                        i,
                        gid,
                        ps[0][0],
                        len(ps),
                        m,
                        did if m & 1 else None,
                        varint(len(b) for _, b, _ in ps)
                        + b''.join(hashlib.sha256(b).digest()[:6] for _, b, _ in ps),
                        z,
                        etx,
                        hoje(),
                    ),
                )
                self.cache.pop(i, None)
                for w in {w for _, b, tx in ps[v:] if tx for w in palavras(le_texto(b, tx))}:
                    post.setdefault(w, []).append(i)
                for n, _, _ in ps:
                    mem.pop(n, None)
            fila.clear()
            self._ini = None

        def fecha_bloco(tx):
            a = aberto.pop(tx, None)
            if a and len(a['pecas']) > a['velhas']:
                fila.append((a['id'], a['pecas'], a['velhas'], tx))
            if len(fila) * BLOCO >= 6 << 20:
                solta()

        rel = dict(novos=0, iguais=0, versoes=0, bytes=0, sem_busca=[], falhas=[], mudaram=0)
        trocas = []
        raizes = {}
        extra = {}
        rel['digitados'] = 0
        for rz, nome, le in itens:
            try:
                t = le()
            except OSError as e:
                rel['falhas'].append(f'{nome}: {e.strerror}')
                continue
            try:
                (rz + nome).encode('utf-8')
            except UnicodeEncodeError:
                rel['falhas'].append(
                    f'{nome}: o nome do arquivo tem um caractere quebrado. Renomeie e guarde de novo'
                )
                continue
            cru = getattr(le, 'cru', False)
            rel['digitados'] += cru
            vs = en = None
            info = getattr(le, 'pdf', None)
            if traduz and not cru and not info and eh_texto(t):
                try:
                    vs, en, t = traduz(t)
                except UnicodeDecodeError:
                    pass
                if en and entradas.get(chave(rz, nome)) == en:
                    repetido(chave(rz, nome))
                    continue
            sha = hashlib.sha256(t).digest()
            ch = chave(rz, nome)
            velho = docs.get(ch)
            if velho and velho[1] == sha and not ids:
                repetido(ch)
                if info and not info.get('ja'):
                    self.grava_pdf(velho[0], info)
                continue
            tx = tipo_de(t)
            if sha in shas:
                mapa = shas[sha][0]
            else:
                cor = []
                ant = None
                for p in corta(t, tx):
                    h = hashlib.sha256(p).digest()[:6]
                    n = vistos.get(h)
                    if n is not None and (mem[n] if n in mem else self.pecas(n, 1)) != p:
                        n = None  # digital igual, texto diferente
                    if n is None:
                        a = aberto.get(tx)
                        if (
                            a
                            and a['tam']
                            and (a['tam'] + len(p) > BLOCO or len(a['pecas']) >= PASSO - 1)
                        ):
                            fecha_bloco(tx)
                            a = None
                        if not a:
                            abre_bloco(tx)
                            a = aberto[tx]
                        n = a['prox']
                        a['prox'] += 1
                        vistos.setdefault(h, n)
                        mem[n] = p
                        a['pecas'].append((n, p, tx))
                        a['tam'] += len(p)
                    elif tx:
                        extra[n, tx] = (
                            p  # peca repetida: pode ter entrado antes por arquivo de outro tipo
                        )
                    if tx and ant:
                        for w in na_emenda(ant[1], p, tx):
                            post.setdefault(w, []).append(ant[0] // PASSO)
                    ant = n, p
                    if cor and cor[-1][0] + cor[-1][1] == n:
                        cor[-1][1] += 1
                    else:
                        cor.append([n, 1])
                mapa = varint(x for q in cor for x in q)
                shas[sha] = mapa, tx
            if rz not in raizes:
                c.execute('insert or ignore into raiz(caminho) values(?)', (rz,))
                raizes[rz] = c.execute('select id from raiz where caminho=?', (rz,)).fetchone()[0]
            i, dt, vs, en, ap, por = (
                ids.get((rz, nome, sha)) if ids else (None, int(time.time()), vs, en, None, None)
            )
            if i is None:
                novo_id += 1
                i = novo_id
            i = c.execute(
                'insert into doc values(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (
                    i,
                    raizes[rz],
                    nome,
                    sha,
                    len(t),
                    tx,
                    dt,
                    mapa,
                    vs,
                    en,
                    gd := gid if galho or not velho else velho[2],
                    ap,
                    por,
                ),
            ).lastrowid
            if velho and not ids:
                trocas.append((velho[0], i))
            if info:
                self.grava_pdf(i, info)
            docs[ch] = i, sha, gd
            todas.setdefault(ch, []).append(i)
            rel['versoes' if velho else 'novos'] += 1
            rel['bytes'] += len(t)
            if not tx:
                rel['sem_busca'].append(nome)
        for tx in list(aberto):
            fecha_bloco(tx)
        solta()
        c.execute(
            "insert or replace into meta values('maior_doc',?)",
            (max(novo_id, c.execute('select coalesce(max(id),0) from doc').fetchone()[0]),),
        )
        for (n, tx), p in extra.items():
            for w in palavras(le_texto(p, tx)):
                post.setdefault(w, []).append(n // PASSO)
        if self.meta('lista'):
            if post:
                self.grava_indice(post)
        elif (
            c.execute('select coalesce(sum(tam),0) from doc where texto>0').fetchone()[0]
            > SEM_LISTA_ATE
        ):
            self.faz_lista()
        rel['etiquetas'] = [self.leva_etiquetas(a, b) for a, b in trocas]
        return rel

    def leva_etiquetas(self, velho, novo):
        """Texto mudou: a etiqueta cujo trecho continua igual passa a apontar para a versao nova. -> quantas precisam ser refeitas"""
        nos = self.c.execute(
            'select id,l1,l2 from no where doc=? and l1 is not null', (velho,)
        ).fetchall()
        if not nos:
            return 0
        a = self.legivel(velho).split(b'\n')
        t = b'\n' + self.legivel(novo) + b'\n'
        ruins = 0
        for n, l1, l2 in nos:
            x = b'\n' + b'\n'.join(a[l1 - 1 : l2]) + b'\n'
            k = t.find(x)
            if k < 0 or t.find(x, k + 1) >= 0:
                ruins += 1
                continue
            l = t.count(b'\n', 0, k) + 1
            self.c.execute('update no set doc=?,l1=?,l2=? where id=?', (novo, l, l + l2 - l1, n))
        return ruins

    # ----- indice: palavra -> blocos onde ela aparece -----
    def grava_indice(self, post):
        c = self.c
        post = {w: sorted(set(l)) for w, l in post.items()}
        peso = sum(map(len, post.values()))
        while True:  # junta com listas anteriores de tamanho parecido
            s = c.execute('select max(seg) from ind').fetchone()[0]
            if s is None:
                break
            velho = {}
            if (
                c.execute('select sum(length(z)) from ind where seg=?', (s,)).fetchone()[0]
                > peso * 4 + 4096
            ):
                break
            for (z,) in c.execute('select z from ind where seg=? order by termo', (s,)):
                velho.update(self.balde(z))
            for w, l in velho.items():
                post[w] = sorted({*l, *post[w]}) if w in post else l
            c.execute('delete from ind where seg=?', (s,))
            peso = sum(map(len, post.values()))
        seg = (s or 0) + 1
        ws = []
        n = 0
        for w in sorted(post) + [None]:
            if ws and (w is None or n > 24000):
                c.execute('insert into ind values(?,?,?)', (seg, ws[0], self.faz_balde(ws, post)))
                ws = []
                n = 0
            if w:
                ws.append(w)
                n += len(w) // 2 + len(post[w]) + 2

    # Um balde tem 5 fitas separadas (cada uma se repete do seu jeito, e assim ocupa menos): letras iguais a palavra anterior,
    # resto da palavra, em quantos blocos (1 ou mais), o bloco de quem aparece em um so, e as listas dos outros.
    # Palavra que esta em quase todo bloco guarda so os blocos onde ela NAO esta.
    @staticmethod
    def faz_balde(ws, post):
        a = []
        s = []
        q = []
        u = []
        l = []
        ant = ''
        fim = max(post[w][-1] for w in ws)
        for w in ws:
            k = 0
            m = min(len(ant), len(w))
            while k < m and ant[k] == w[k]:
                k += 1
            a.append(k)
            s.append(w[k:])
            ant = w
            L = post[w]
            q.append(len(L) > 1)
            if len(L) == 1:
                u.append(L[0])
            else:
                tudo = 2 * len(L) > fim
                L = sorted(set(range(1, fim + 1)) - set(L)) if tudo else L
                l.append(len(L) * 2 + tudo)
                l += [y - x for x, y in zip([0] + L, L)]
        o = [varint([fim, len(ws)])]
        for f in (varint(a), '\n'.join(s).encode(), bytes(q), varint(u), varint(l)):
            z = min((zstd.compress(f, 19), lzma.compress(f, lzma.FORMAT_RAW, filters=XZI)), key=len)
            o += [varint([len(z)]), z]
        return b''.join(o)

    @staticmethod
    def balde(z):
        (fim, _), i = le_varint(z, 0, 2)
        F = []
        while i < len(z):
            (n,), i = le_varint(z, i, 1)
            f = z[i : i + n]
            i += n
            F.append(
                zstd.decompress(f)
                if f[:4] == b'\x28\xb5\x2f\xfd'
                else lzma.decompress(f, lzma.FORMAT_RAW, filters=XZI)
            )
        a, _ = le_varint(F[0])
        s = F[1].decode().split('\n')
        u = iter(le_varint(F[3])[0])
        l, _ = le_varint(F[4])
        r = {}
        w = ''
        k = 0
        for p, e, varios in zip(a, s, F[2]):
            w = w[:p] + e
            if not varios:
                r[w] = [next(u)]
                continue
            n = l[k] >> 1
            L = []
            x = 0
            for d in l[k + 1 : k + 1 + n]:
                x += d
                L.append(x)
            r[w] = sorted(set(range(1, fim + 1)) - set(L)) if l[k] & 1 else L
            k += 1 + n
        return r

    def palavras_dos_blocos(self):
        """Le tudo e separa as palavras de cada bloco, do jeito de ler de cada documento. -> (bloco, palavras)"""
        ps = {}
        em = {}
        for m, k in self.c.execute('select distinct mapa,texto from doc where texto>0').fetchall():
            ant = None
            for a, n in self.corridas(m):
                for q in range(a, a + n):
                    ps.setdefault(q // PASSO, set()).add((q, k))
                    if ant is not None:
                        em.setdefault(ant // PASSO, set()).add((ant, q, k))
                    ant = q
        for i in sorted(ps):
            t, p, pos = self.bloco(i)
            r = set()
            for q, k in ps[i]:
                r |= palavras(le_texto(t[pos[q - p] : pos[q - p + 1]], k))
            for a, q, k in em.get(i, ()):
                x = t[pos[a - p] : pos[a - p + 1]]
                if termina_partida(x):
                    r |= na_emenda(x, self.pecas(q, 1), k)
            yield i, r

    def faz_lista(self):
        if self.meta('lista'):
            return
        post = {}
        self.adianta()
        for i, ws in self.palavras_dos_blocos():
            for w in ws:
                post.setdefault(w, []).append(i)
        self.c.execute("insert or replace into meta values('lista',1)")
        if post:
            self.grava_indice(post)

    def onde(self, w, comeco=False):
        r = set()
        c = self.c
        if not self.meta(
            'lista'
        ):  # banco pequeno: as palavras saem do proprio texto, uma vez por comando
            v = self.agora()
            if self._pal is None or self._pal[0] != v:
                self._pal = v, dict(self.palavras_dos_blocos())
            return {
                i
                for i, ws in self._pal[1].items()
                if (any(x.startswith(w) for x in ws) if comeco else w in ws)
            }
        for (s,) in c.execute('select distinct seg from ind').fetchall():
            q = (
                c.execute('select max(termo) from ind where seg=? and termo<=?', (s, w)).fetchone()[
                    0
                ]
                or ''
            )
            for t, z in c.execute(
                'select termo,z from ind where seg=? and termo>=? order by termo', (s, q)
            ):
                if t > w and not (comeco and t.startswith(w)):
                    break
                b = self.balde(z)
                if not comeco:
                    r.update(b.get(w, ()))
                    break
                for k, l in b.items():
                    if k.startswith(w):
                        r.update(l)
        return r

    def grafias(self, ws):
        """A mesma palavra escrita de outro jeito no banco -> {palavra: [outras]}. Ex.: farmacia -> pharmacia"""
        r = {w: [] for w in ws}
        ini = {}
        for w in ws:  # so abre a parte da lista com as mesmas primeiras letras
            if len(w) < 3 or not w.isalpha():
                continue
            g = grafia(w)
            for x in {w[0], g[0], *{'f': 'p', 'i': 'y', 'c': 's'}.get(g[0], '')}:
                ini.setdefault(x, []).append((w, g))
        if self.meta('lista'):
            voc = {k for x in ini for (z,) in self.balde_de(x) for k in self.balde(z) if k[0] == x}
        else:
            self.onde('a')
            voc = {k for ks in self._pal[1].values() for k in ks if k[0] in ini}
        for k in voc:
            if len(k) > 2 and k.isalpha():
                for w, g in ini[k[0]]:
                    if k != w and abs(len(k) - len(w)) < 5 and grafia(k) == g:
                        r[w].append(k)
        return r

    def balde_de(self, x):
        """Partes da lista que podem ter palavras que comecam com x"""
        for (s,) in self.c.execute('select distinct seg from ind').fetchall():
            q = (
                self.c.execute(
                    'select max(termo) from ind where seg=? and termo<=?', (s, x)
                ).fetchone()[0]
                or ''
            )
            yield from self.c.execute(
                'select z from ind where seg=? and termo>=? and termo<?', (s, q, x + '\U0010ffff')
            ).fetchall()

    # ----- buscar -----
    def alvos(self, consulta):
        """Cada palavra (ou frase entre aspas) da busca -> Alvo"""
        r = []
        pares = re.findall(r'"([^"]+)"|(\S+)', consulta)
        for frase, solta in pares:
            ps = [norma(x) for w in RE_PAL.findall(frase or solta) for x in w.split('_')]
            ps = [p for p in ps if p]
            if not ps:
                continue
            com = not frase and solta.endswith('*')
            cada = [self.onde(p[:MAX_PALAVRA], com and j == len(ps) - 1) for j, p in enumerate(ps)]

            def monta(junta):
                return re.compile(
                    (r'(?<![^\W_])' if len(ps) > 1 else '')
                    + JUNTA.join(re_palavra(p, junta) for p in ps)
                    + ('' if com else r'(?![^\W_])')
                )

            r.append(
                Alvo(
                    monta(''),
                    monta(r'(?:-[ \t]*\r?\n[ \t]*)?'),
                    ps,
                    com,
                    cada,
                    min(cada, key=len),
                    set.intersection(*cada),
                )
            )
        if r or not pares:
            return r
        tudo = {
            i for (i,) in self.c.execute('select id from bloco where texto>0')
        }  # so simbolo ou emoji: nao ha lista deles, le o texto
        for frase, solta in pares:
            x = re.sub(r'\s+', ' ', (frase or solta).replace('\ufe0f', '')).strip()
            if x:
                g = re.compile(re.escape(x).replace(r'\ ', r'\s+'))
                r.append(Alvo(g, g, [], False, [tudo], tudo, tudo))
        return r

    def buscar(self, consulta, quantos=5, tudo=True, galho=None, doc=None):
        """Procura documento por documento: as palavras podem estar em qualquer parte dele. Primeiro os atuais; os antigos so completam.
        -> (lista de Achado, blocos abertos, blocos possiveis)"""
        alvos = self.alvos(consulta)
        if not alvos:
            raise Erro('Escreva pelo menos uma palavra para buscar.')
        nb = max(1, self.c.execute('select count(*) from bloco').fetchone()[0])
        peso = [math.log(1 + nb / (1 + len(a.junto))) + 0.1 for a in alvos]
        nota = Counter()
        for a, p in zip(alvos, peso):
            for i in a.raro:
                nota[i] += p
        cheio = sum(peso) - 1e-9
        frase = max((len(' '.join(a.ps)) for a in alvos if len(a.ps) > 1), default=0)
        lentos = self.lentos()
        um = None
        abertos = set()
        possiveis = set()
        achados = []
        atuais, antigos = self.vigentes(galho, doc)

        def pode(i):
            """Teto de blocos por busca, e um lote apertado so: cada um leva segundos para abrir."""
            nonlocal um
            if i in abertos:
                return True
            if len(abertos) >= MAX_BLOCOS_BUSCA:
                return False
            if i in lentos:
                if um is None:
                    um = lentos[i]
                if lentos[i] != um:
                    return False
            abertos.add(i)
            return True

        def le(d, bs):
            """-> (ocorrencias (trecho, comeco, fim, alvo), trechos)"""
            ps = d.pecas
            js = {j for j, p in enumerate(ps) if p // PASSO in bs}
            mais = set()
            for j in js:  # frase ou palavra partida pode continuar na peca vizinha, em outro bloco
                for passo in (-1, 1):
                    q = j + passo
                    n = 0
                    if (
                        q in js
                        or not 0 <= q < len(ps)
                        or not frase
                        and (passo < 0 or not termina_partida(self.pecas(ps[j], 1)))
                    ):
                        continue
                    while (
                        0 <= q < len(ps)
                        and q not in js
                        and n < 400 + 8 * frase
                        and pode(ps[q] // PASSO)
                    ):
                        mais.add(q)
                        n += len(self.pecas(ps[q], 1))
                        q += passo
            js = sorted(js | mais)
            oc = []
            ts = []
            for _, g in itertools.groupby(enumerate(js), lambda x: x[1] - x[0]):
                g = [j for _, j in g]
                x = self.trecho(d, g[0], g[-1] + 1)
                ts.append(x)
                pt = {p for *_, w in partidas(x.t) for p in partes_da_palavra(w)}
                for k, a in enumerate(alvos):
                    f = (
                        a.partida
                        if pt
                        and any(
                            p[:MAX_PALAVRA] in pt
                            or a.com
                            and any(y.startswith(p[:MAX_PALAVRA]) for y in pt)
                            for p in a.ps
                        )
                        else a.normal
                    )
                    oc += [
                        (len(ts) - 1, m.start(), m.end(), k)
                        for m in f.finditer(x.t)
                        if not a.ps or not (m.start() and x.t[m.start() - 1].isalnum())
                    ]
            return oc, ts

        def olha(d):
            quer = sorted((i for i in d.blocos if i in nota), key=lambda i: (-nota[i], i))
            possiveis.update(quer)
            n = max(BLOCOS_BASTAM, quantos)
            prim = quer[:n]
            for a in alvos:
                prim += (
                    [i for i in quer[n:] if i in a.raro and i not in prim][:2]
                    if not any(i in a.raro for i in prim)
                    else []
                )
            prim = {i for i in prim if pode(i)}
            if not prim:
                return
            oc, ts = le(d, prim)
            if tudo and len({x[3] for x in oc}) < len(
                alvos
            ):  # falta palavra: olha tambem o resto do documento
                resto = {i for i in quer if i not in prim and pode(i)}
                if not resto:
                    return
                oc, ts = le(d, prim | resto)
                if len({x[3] for x in oc}) < len(alvos):
                    return
            oc.sort()
            melhor = []
            a = 0
            ct = Counter()
            for q, s, e, k in oc:  # janela de 600 letras com mais palavras da busca
                ct[k] += 1
                while oc[a][0] != q or s - oc[a][1] > 600:
                    ct[oc[a][3]] -= 1
                    a += 1
                melhor.append(
                    (
                        sum(
                            peso[x] * (1 + 0.1 * min(ct[x] - 1, 2))
                            for x in range(len(alvos))
                            if ct[x] > 0
                        ),
                        q,
                        oc[a][1],
                        e,
                    )
                )
            usados = []
            for n, q, s, e in sorted(melhor, key=lambda x: (-x[0], x[1], x[2], x[3])):
                if any(q == o and e + 300 >= x and s <= y + 300 for o, x, y in usados):
                    continue
                usados.append((q, s, e))
                x = ts[q]
                j = bisect.bisect_right(x.ini, s) - 1
                p = x.ps[min(j, len(x.ps) - 1)]
                o = s - x.ini[j]
                if not any(p == y[5] and abs(o - y[6]) <= 300 for y in achados if y[1] is not x):
                    achados.append((n * (0.5 if d.antigo else 1), x, s, e, len(achados), p, o))
                if len(usados) == max(3, quantos):
                    break

        for docs in (atuais, antigos):
            if docs is antigos and len(achados) >= quantos:
                break
            serve = [
                (max((nota[i] for i in d.blocos if i in nota), default=0), d)
                for d in docs
                if not tudo or all(not c.isdisjoint(d.blocos) for a in alvos for c in a.cada)
            ]
            serve = sorted((x for x in serve if x[0]), key=lambda x: (-x[0], -x[1].i))
            for k, (n, d) in enumerate(serve):
                # ja ha resultados de sobra com todas as palavras juntas: abrir o resto so gastaria tempo
                if (
                    len(abertos) >= BLOCOS_BASTAM
                    and sum(x[0] >= cheio for x in achados) >= 2 * quantos
                    or not tudo
                    and len(achados) >= quantos
                    and n < sorted((x[0] for x in achados), reverse=True)[quantos - 1] / 1.3
                    or len(abertos) >= MAX_BLOCOS_BUSCA
                ):
                    possiveis.update(i for _, y in serve[k:] for i in y.blocos if i in nota)
                    break
                olha(d)
        res = []
        antes = {}
        for n, x, s, e, *_ in sorted(achados, key=lambda x: (-x[0], x[4]))[:quantos]:
            t = x.t
            k = x.doc.i, x.j
            j = bisect.bisect_right(x.ini, s) - 1
            if k not in antes:
                antes[k] = self.linhas_ate(x.doc, x.j)
            pa = x.ini[j]
            pz = max(x.ini[bisect.bisect_left(x.ini, e, j + 1, len(x.ini) - 1)], e)
            a = max(pa, s - 120)
            y = min(pz, max(e + 120, a + 400))
            while pa < a < s and not t[a - 1].isspace():
                a += 1
            while e < y < pz and not t[y].isspace():
                y -= 1
            while y > e and t[y - 1].isspace():
                y -= 1
            l1 = antes[k] + 1 + t.count('\n', 0, a)
            res.append(
                Achado(
                    n,
                    x.doc.i,
                    antes[k] + 1 + t.count('\n', 0, s),
                    re.sub(r'\s+', ' ', t[a:y]).strip(),
                    x.doc.antigo,
                    1,
                    l1,
                    l1 + t.count('\n', a, y),
                    None,
                    self.copias(x, s, e, atuais),
                    self.coluna(x, s),
                )
            )
        self.espalhado = (
            bool(res)
            and tudo
            and all(x[0] < (cheio * (0.5 if x[1].doc.antigo else 1)) for x in achados)
        )  # nenhum trecho tem tudo perto
        abertos &= possiveis
        return res, len(abertos), len(possiveis)

    def copias(self, x, s, e, atuais):
        """Outros documentos atuais que tem este mesmo pedaco."""
        ps = set(x.ps[max(0, bisect.bisect_right(x.ini, s) - 1) : bisect.bisect_left(x.ini, e)])
        return (
            tuple(
                sorted(
                    d.i
                    for d in atuais
                    if d is not x.doc
                    and all(p // PASSO in d.blocos for p in ps)
                    and all(map(d.tem, ps))
                )
            )
            if ps
            else ()
        )

    def procurar(self, consulta, quantos=5, galho=None, etiqueta=None, doc=None):
        """Busca --qualquer: aceita qualquer palavra e poe na frente o trecho com mais palavras raras da pergunta (conta BM25).
        Vale a palavra exata e tambem o comeco dela ("vendemos" ajuda a achar "vender"). -> (lista de Achado, blocos abertos, possiveis)
        No Achado, cobre = parte da pergunta que o trecho cobre, de 0 a 1; janela = o texto que recebeu a nota."""
        ws = list(
            dict.fromkeys(
                p[:MAX_PALAVRA]
                for w in RE_PAL.findall(consulta)
                for x in w.split('_')
                if (p := norma(x))
            )
        )[:40]
        if not ws:
            return self.buscar(consulta, quantos, False, galho, doc)
        nb = self.c.execute('select count(*) from bloco').fetchone()[0]
        onde = {w: self.onde(w) for w in ws}
        fortes = [
            w for w in ws if len(w) > 3 or len(onde[w]) < 0.9 * nb
        ]  # "que", "de", "um" estao em todo lugar: so gastam tempo
        ws = fortes or ws
        com = {w: w[:5] for w in ws if len(w) > 3}
        onde = {w: onde[w] for w in ws} | {'~' + p: self.onde(p, True) for p in set(com.values())}
        outra = {}  # palavra do banco -> palavras da busca de que ela e outra grafia
        for w, xs in self.grafias(ws).items():
            for x in xs:
                outra.setdefault(x, []).append(w)
                o = self.onde(x)
                onde[w] = onde[w] | o
                if w in com:
                    onde['~' + com[w]] = onde['~' + com[w]] | o
        raro = lambda n, t: math.log(1 + (t - n + 0.5) / (n + 0.5))
        nota = Counter()
        atuais, antigos = self.vigentes(galho, doc)
        vivos = frozenset().union(*(d.blocos for d in atuais + antigos))
        for t, bs in onde.items():
            for i in bs & vivos:
                nota[i] += raro(len(bs), nb)
        ordem = sorted(nota, key=lambda i: (-nota[i], i))[:BLOCOS_PROCURA]
        lentos = self.lentos()
        um = next((lentos[i] for i in ordem if i in lentos), None)
        n = len(ordem)
        ordem = [i for i in ordem if lentos.get(i, um) == um]
        self.pulados = n - len(ordem)
        ini1 = {}  # comeco -> palavras da pergunta que comecam assim
        for w in ws:
            ini1.setdefault(com.get(w, w), []).append(w)
        prontos = set(ini1)
        for x in outra:
            x[:5] in ini1 or ini1.setdefault(x, [])
        ls = sorted(ini1, key=lambda l: (-len(l), l))
        pri = [c for l in ls for c in variantes().get(l[0], [l[0], l[0].upper()])]
        reg = re.compile(
            '['
            + re.escape(''.join(sorted(set(pri))))
            + r'](?<![^\W_].)(?:'
            + '|'.join(
                '((?<=['
                + re.escape(''.join(variantes().get(l[0], [l[0], l[0].upper()])))
                + '])[\u0300-\u036f]*'
                + re_palavra(l[1:])
                + ')'
                for l in ls
            )
            + r')((?:[^\W_]|[\u0300-\u036f])*)',
            re.S,
        )
        jan = []
        tem = Counter()
        abertos = Counter(i for x in onde for i in [x] * sum(b in onde[x] for b in ordem))
        B = set(ordem)
        visto = set()
        ts = []
        for d in atuais + antigos:  # cada peca conta uma vez, no documento mais novo que a tem
            if B.isdisjoint(d.blocos):
                continue
            js = [j for j, p in enumerate(d.pecas) if p // PASSO in B and p not in visto]
            visto.update(d.pecas[j] for j in js)
            for _, g in itertools.groupby(enumerate(js), lambda x: x[1] - x[0]):
                g = [j for _, j in g]
                ts.append(self.trecho(d, g[0], g[-1] + 1))
        for i, x in enumerate(ts):
            t = x.t
            ct = {}
            achou = {}
            oc = [
                (
                    m.start(),
                    m.end(),
                    ls[next(q for q in range(len(ls)) if m[q + 1] is not None)],
                    norma(m[0])[:MAX_PALAVRA],
                )
                for m in reg.finditer(t)
            ]
            for s, _, e, w in partidas(t):
                for p in partes_da_palavra(w):
                    oc += [
                        (s, e, l, p)
                        for l in ls
                        if (p.startswith(l) if len(l) == 5 or l in com.values() else p == l)
                    ][:1]
            for s, e, l, w in oc:
                k = {*(['~' + l] if l in com.values() else []), *([w] if w in ini1[l] else [])}
                for x in outra.get(w, ()):
                    k |= {x, '~' + com[x]} if x in com else {x}
                if not k:
                    continue
                p = s // (JANELA // 2)
                for q in (p - 1, p):
                    if q >= 0:
                        ct.setdefault(q, Counter()).update(k)
                        achou.setdefault(q, []).append(
                            (
                                s,
                                e,
                                next((com.get(x, x) for x in outra.get(w, ())), l)
                                if l not in prontos
                                else l,
                            )
                        )
            for q, c in ct.items():
                a = q * (JANELA // 2)
                z = min(len(t), a + JANELA)
                if (
                    q
                    and z - a <= JANELA // 2
                    and q - 1 in ct
                    and all(ct[q - 1][y] >= c[y] for y in c)
                ):
                    continue
                jan.append((i, a, z, c, achou[q]))
                tem.update(c.keys())
        pe = PONTOS_ETIQUETA if etiqueta is None else etiqueta
        nos = (
            self.c.execute(
                'select n.id,doc,l1,l2,titulo,resumo from no n join doc d on d.id=doc where l1 is not null and apagado is null and (? is null or galho=?) and (? is null or doc=?)',
                (galho, galho, doc, doc),
            ).fetchall()
            if pe
            else []
        )
        if not jan and not nos:
            return [], len(ordem), len(nota)
        N = max(
            len(jan),
            self.c.execute('select coalesce(sum(tam),0) from doc').fetchone()[0] * 2 // JANELA,
        )
        idf = {x: raro(tem[x] * len(onde[x]) / max(1, abertos[x]), N) for x in onde}
        tudo = sum(max(idf[w], idf.get('~' + com[w], 0) if w in com else 0) for w in ws)

        def bm(c, tam):
            d = 1.2 * (0.5 + 0.5 * tam / JANELA)
            return sum(idf[x] * n * 2.2 / (n + d) for x, n in c.items())

        jan = sorted(
            ((bm(c, z - a), i, a, z, c, o) for i, a, z, c, o in jan),
            key=lambda x: (-x[0], x[1], x[2]),
        )[: max(60, quantos * 6)]
        res = []
        et = {}
        antes = {}
        for q, d, l1, l2, tt, rs in nos:
            c = Counter(
                x
                for w in (
                    norma(p)[:MAX_PALAVRA]
                    for v in RE_PAL.findall(tt + ' ' + tt + ' ' + rs)
                    for p in v.split('_')
                )
                for x in (w, '~' + w[:5])
                if x in idf
            )
            if c:
                et.setdefault(d, []).append([bm(c, len(tt) + len(rs)), l1, l2, False])
        for d in et:
            et[d] = sorted(et[d], key=lambda x: -x[0])
        for n, i, a, z, c, o in jan:
            x = ts[i]
            t = x.t
            d = x.doc.i
            melhor = max(
                (
                    (
                        sum(
                            max(idf.get('~' + l, 0), *(idf[w] for w in ini1[l])) if ini1[l] else 0
                            for l in {y[2] for y in o if s <= y[0] < s + 500}
                        ),
                        -s,
                    )
                    for s, _, _ in o
                )
            )
            s = -melhor[1]
            if i not in antes:
                antes[i] = self.linhas_ate(x.doc, x.j)
            while a < s and t[a].isspace():
                a += 1
            while z > s + 1 and t[z - 1].isspace():
                z -= 1
            linha = antes[i] + 1 + t.count('\n', 0, s)
            l1 = antes[i] + 1 + t.count('\n', 0, a)
            f = l1 + t.count('\n', a, z)
            j = bisect.bisect_right(x.ini, s) - 1
            pa = x.ini[j]
            pz = x.ini[min(j + 1, len(x.ini) - 1)]
            v = max(pa, s - 120)
            y = min(max(pz, s + 1), s + 500)
            while pa < v < s and not t[v - 1].isspace():
                v += 1
            while s + 1 < y < pz and not t[y].isspace():
                y -= 1
            cobre = sum(
                max(
                    idf[w] if w in c else 0,
                    idf['~' + com[w]] if w in com and '~' + com[w] in c else 0,
                )
                for w in ws
            ) / (tudo or 1)
            for q in et.get(d, ()):  # a etiqueta que aponta para estas linhas soma pontos
                if q[1] <= f and q[2] >= l1:
                    n += pe * q[0]
                    q[3] = True
            res.append(
                (
                    n * (0.5 if x.doc.antigo else 1),
                    i,
                    a,
                    z,
                    s,
                    Achado(
                        n * (0.5 if x.doc.antigo else 1),
                        d,
                        linha,
                        re.sub(r'\s+', ' ', t[v:y]).strip(),
                        x.doc.antigo,
                        cobre,
                        l1,
                        f,
                        t[a:z],
                    ),
                )
            )
        for v, d, l1, l2 in sorted(
            ((q[0], d, q[1], q[2]) for d, l in et.items() for q in l if not q[3]), reverse=True
        )[:quantos]:  # so a etiqueta tem as palavras
            t = b'\n'.join(self.legivel(d).split(b'\n')[l1 - 1 : l2]).decode(
                'utf-8', 'surrogateescape'
            )
            a = self.antigo(d)
            v *= pe * (0.5 if a else 1)
            res.append(
                (
                    v,
                    -d,
                    l1,
                    l2 + 1,
                    None,
                    Achado(v, d, l1, re.sub(r'\s+', ' ', t[:500]).strip(), a, 0, l1, l2, t),
                )
            )
        res.sort(key=lambda x: (-x[0], x[5].doc, x[5].linha))
        bons = []
        for x in res:
            if len(bons) >= quantos:
                break
            if not any(x[1] == y[1] and x[2] < y[3] and x[3] > y[2] for y in bons):
                bons.append(x)
        return (
            [
                x[5]._replace(
                    tambem=self.copias(ts[x[1]], x[4], x[4] + 1, atuais),
                    coluna=self.coluna(ts[x[1]], x[4]),
                )
                if x[4] is not None
                else x[5]
                for x in bons
            ],
            len(ordem),
            len(nota),
        )

    def origem(self, d, linha):
        """De onde veio: "A LUTA > Capitulo II > Uaua, pag. 190". So diz o que o texto traz."""
        if d not in self._ori:
            q = self.do_pdf(d)
            self._ori[d] = (
                self.cabecalhos(d),
                paginas(self.legivel(d).decode('utf-8', 'replace').split('\n'))
                if not q
                else [(a - 1, k) for a, k in q[1]] or [(a - 1, k) for k, a in enumerate(q[0], 1)],
                [a - 1 for a in q[0]] if q and q[1] else [],
            )
        (ls, ts), pg, fo = self._ori[d]
        x = ts[bisect.bisect_right(ls, linha) - 1][1:]
        k = bisect.bisect_right(pg, (linha - 1, 1 << 40)) - 1
        return visivel(
            ' > '.join(y if len(y) < 61 else y[:60] + '...' for y in x[-3:])
            + (', ' if x and k >= 0 else '')
            + (
                f'pag. {pg[k][1]}'
                + (
                    f' (folha {z} do PDF)'
                    if fo and (z := bisect.bisect_right(fo, linha - 1)) != pg[k][1]
                    else ''
                )
                if k >= 0
                else ''
            )
        )

    def achar(self, consulta, quantos=5, galho=None, doc=None):
        """O jeito padrao. Ha trecho com tudo junto? Mostra esses. Nao ha? Poe na frente os que tem mais palavras raras da busca. -> (Achados, abertos, possiveis, tudo junto?)"""
        r, ab, ca = self.buscar(consulta, quantos, galho=galho, doc=doc)
        junto = bool(r) and not self.espalhado
        self.trocas = []
        self.sugere = []
        if junto and not self.sentido:
            return r, ab, ca, True
        if not junto and not self.sentido and (p := self.perdoa(consulta, quantos, galho, doc)):
            return p
        m = 1 if not self.sentido else 4
        if not junto:
            r, ab, ca = self.procurar(
                consulta.replace('"', ' ').replace('*', ' '), quantos * m, galho, doc=doc
            )
        return (
            (
                mistura([r, self.sentido(consulta, quantos * m, galho, doc)])[:quantos]
                if self.sentido
                else r
            ),
            ab,
            ca,
            junto,
        )

    def vocabulario(self):
        """Toda palavra do banco -> em quantos blocos esta. Leva uns decimos de segundo; so e lido quando uma palavra nao foi achada."""
        v = self.agora()
        if self._voc is None or self._voc[0] != v:
            n = Counter()
            if self.meta('lista'):
                for (z,) in self.c.execute('select z from ind'):
                    for w, l in self.balde(z).items():
                        n[w] += len(l)
            else:
                self.onde('a')
                for ws in self._pal[1].values():
                    n.update(ws)
            tam = {}
            for w in n:
                tam.setdefault(len(w), []).append(w)
            self._voc = v, n, tam
        return self._voc[1:]

    def existe(self, w, galho=None, doc=None):
        """A palavra aparece onde se procura? Um bloco pode ter textos de varios documentos, por isso o texto do documento e conferido."""
        bs = self.onde(w[:MAX_PALAVRA])
        if not bs or galho is None and doc is None:
            return bool(bs)
        return any(
            w[:MAX_PALAVRA] in palavras(le_texto(self.pecas(p, 1), d.k))
            for ds in self.vigentes(galho, doc)
            for d in ds
            if not bs.isdisjoint(d.blocos)
            for p in d.pecas
            if p // PASSO in bs
        )

    def parecidas(self, w, galho=None, doc=None):
        """Palavras do banco a uma letra de distancia, da mais usada para a menos usada"""
        n, tam = self.vocabulario()
        r = [
            x
            for k in (len(w) - 1, len(w), len(w) + 1)
            for x in tam.get(k, ())
            if len(x) > 2 and perto(w, x) and x.isalpha()
        ]
        r.sort(key=lambda x: (-n[x], x[0] != w[0], x))
        return [x for x in r[:12] if galho is None and doc is None or self.existe(x, galho, doc)][
            :4
        ]

    def perdoa(self, consulta, quantos, galho, doc):
        """Palavra que nao existe onde se procura: tenta plural/singular, potencia (mv² e mv^2) e, se ela nao existe no banco inteiro, uma letra errada.
        Nome proprio, sigla, numero, codigo e frase entre aspas nunca sao trocados; no maximo viram sugestao. -> resposta de achar(), ou None"""
        falta = []
        meus = self.codigos().mapa if self.versao() else {}
        for t in re.finditer(r'"[^"]*"|\S+', consulta):
            solta = t[0]
            if solta[0] == '"' or solta in meus:
                continue
            if fs := potencias(solta):
                if (
                    not all(
                        self.existe(p, galho, doc)
                        for w in RE_PAL.findall(solta)
                        for p in partes_da_palavra(w)
                    )
                    or not self.buscar(solta, 1, galho=galho, doc=doc)[0]
                ):
                    falta.append((t.start(), t.end(), solta, fs, []))
                continue
            if solta.endswith('*') or re.search(r'[\d_@/\\#$%&=+<>|{}~^]|\w[.:]\w', solta):
                continue
            for m in RE_PAL.finditer(solta):
                w = norma(m[0])
                if (
                    len(w) < 3
                    or len(w) > MAX_PALAVRA
                    or not w.isalpha()
                    or w in COMUNS
                    or self.existe(w, galho, doc)
                    or any(self.existe(x, galho, doc) for x in self.grafias([w])[w])
                ):
                    continue
                c = [x for x in outras_formas(w) if self.existe(x, galho, doc)]
                n = self.vocabulario()[0] if len(c) > 1 else {}
                c.sort(key=lambda x: -n.get(x, 0))
                so = []  # parecidas demais para esconder, de menos para trocar
                if not c and len(w) >= ERRO_MINIMO - 1 and not self.onde(w):
                    v = self.parecidas(w, galho, doc)
                    c = [x for x in v if len(w) >= ERRO_MINIMO and engano_comum(w, x)]
                    so = [x for x in v if x not in c]
                if c and m[0] == m[0].lower():
                    falta.append((t.start() + m.start(), t.start() + m.end(), m[0], c, so))
                elif c or so:
                    self.sugere.append(
                        (m[0], c + so)
                    )  # maiuscula pode ser nome de gente, lugar ou sigla
        if not falta:
            return None

        def com(cs):
            q = consulta
            for (i, z, *_), c in reversed(list(zip(falta, cs))):
                q = q[:i] + c + q[z:]
            return q

        combos = sorted(
            itertools.product(*(range(len(f[3])) for f in falta[:4])), key=lambda x: (sum(x), x)
        )[:6]
        achou = []
        ab = ca = 0
        for co in combos:
            cs = [f[3][k] for f, k in zip(falta, co)] + [f[3][0] for f in falta[4:]]
            r, x, y = self.buscar(com(cs), quantos, galho=galho, doc=doc)
            ab = max(ab, x)
            ca = max(ca, y)
            if r and not self.espalhado:
                achou.append((cs, r))
        junto = bool(achou)
        if not junto:
            cs = [f[3][0] for f in falta]
            r, ab, ca = self.procurar(com(cs).replace('"', ' '), quantos, galho, doc=doc)
            achou = [(cs, r)] if r else []
        if not achou:
            return None
        res = list(
            achou[0][1][: max(1, quantos - len(achou) + 1)]
        )  # a mais usada fica com quase todos os lugares; cada outra candidata mostra um trecho
        for _, r in achou[1:]:
            res += [x for x in r if not any(x.doc == y.doc and x.linha == y.linha for y in res)][:1]
        for x in achou[0][1]:
            if len(res) < quantos and x not in res:
                res.append(x)

        def nome(o, c):
            return (
                c
                if c[0] != '"'
                else RE_POT.sub(lambda m: m[1] + '^' + m[2].translate(POT), o)
                if RE_POT.search(o)
                else c.strip('"')
            )

        self.trocas = [
            (f[2], nome(f[2], c), [x for x in f[3] + f[4] if x[0] != '"' and x != c])
            for f, c in zip(falta, achou[0][0])
        ]
        self.espalhado = not junto
        return res[:quantos], ab, ca, junto

    def falta(self, x, pergunta):
        """Palavras da pergunta que nao aparecem no trecho achado (nem no comeco, nem em outra grafia), das mais raras para as mais comuns"""
        t = x.janela
        if t is None:
            t = b'\n'.join(self.legivel(x.doc).split(b'\n')[max(0, x.l1 - 3) : x.l2 + 2]).decode(
                'utf-8', 'replace'
            )
        tem = {grafia(p)[:5] for p in palavras(t)}
        r = []
        t2 = re.sub(r'[\W_]+', ' ', norma(t)) if self.trocas else ''
        for w in RE_PAL.findall(pergunta):
            for p in partes_da_palavra(w):
                if any(
                    norma(o) == p
                    and any(
                        q in t2
                        for q in (re.sub(r'[\W_]+', ' ', norma(x)).strip() for x in (c, *os_))
                    )
                    for o, c, os_ in self.trocas
                ):
                    continue  # foi trocada, e a troca esta aqui
                if (
                    len(p) > 3
                    and p not in COMUNS
                    and grafia(p)[:5] not in tem
                    and all(p != y[1] for y in r)
                ):
                    r.append((len(self.onde(p)), p, w))
        return [w for _, _, w in sorted(r)]

    # ----- PDF: o banco guarda o texto; aqui ficam os dados do original e onde comeca cada pagina -----
    def do_pdf(self, d):
        """-> ([linha onde comeca cada folha], [(linha, numero impresso)]) ou None"""
        x = self.c.execute('select inicios,impressas from pdf where doc=?', (d,)).fetchone()
        if not x:
            return None
        a = list(itertools.accumulate(le_varint(x[0])[0]))
        v = le_varint(x[1])[0]
        return a, list(zip(itertools.accumulate(v[::2]), v[1::2]))

    def grava_pdf(self, d, q):
        c = self.c
        dif = lambda l: [y - x for x, y in zip([0] + l, l)]
        n = q['paginas']
        c.execute(
            'insert or replace into pdf values(?,?,?,?,?,?,?,?)',
            (
                d,
                q['sha'],
                q['tam'],
                q['data'],
                n,
                varint(dif(q['inicios'])),
                varint(
                    x
                    for a, (_, k) in zip(dif([a for a, _ in q['impressas']]), q['impressas'])
                    for x in (a, k)
                ),
                json.dumps(
                    {k: q[k] for k in ('tirados', 'vazias', 'ruins', 'desenhos') if q[k]},
                    ensure_ascii=False,
                ),
            ),
        )
        for f in q['figuras']:
            if c.execute('select 1 from figura where doc=? and sha=?', (d, f['sha'])).fetchone():
                continue
            w, h = f['larg'], f['alt']
            pq = (
                min(w, h) < 40
                or w * h < 6400
                or max(w, h) > 15 * min(w, h)
                or 0 < f['parte'] < 0.004
            )
            fo = 'bruto' in f
            pq = pq and not fo
            v = c.execute(
                "select tipo,descricao,dia from figura where sha=? and tipo in('descrita','enfeite') order by id desc limit 1",
                (f['sha'],),
            ).fetchone() or (
                'minuscula'
                if pq
                else 'repetida'
                if len(f['pags']) >= max(3, n * 0.3) and not fo
                else 'falta',
                None,
                None,
            )
            c.execute(
                'insert into figura(doc,sha,paginas,larg,alt,parte,tipo,descricao,dia,numero,bruto,area) values(?,?,?,?,?,?,?,?,?,?,?,?)',
                (
                    d,
                    f['sha'],
                    varint(f['pags']),
                    w,
                    h,
                    round(f['parte'], 4),
                    *v,
                    f.get('numero'),
                    f.get('bruto'),
                    json.dumps(f['area']) if fo else None,
                ),
            )

    def assunto_da_folha(self, d, p, letras=160):
        """Comeco do texto da folha: sem isso, quem olha so a figura nao sabe se ela ensina ou enfeita."""
        a = self.do_pdf(d)[0]
        L = self.legivel(d).decode('utf-8', 'replace').split('\n')
        t = ' '.join(
            l.strip()
            for l in L[a[p - 1] - 1 : a[p] - 1 if p < len(a) else len(L)]
            if len(l.split()) > 2
        )
        return visivel(re.sub(r'\s+', ' ', t)[:letras]) or 'quase sem texto'

    def pdf_original(self, d):
        """Bytes do PDF: do disco, se ainda for o mesmo; senao, da copia guardada com --com-original. O arquivo do disco so e lido."""
        x = self.c.execute(
            'select r.caminho,nome,p.sha from pdf p join doc d on d.id=p.doc join raiz r on r.id=raiz where p.doc=?',
            (d,),
        ).fetchone()
        if not x:
            raise Erro(f'D{d} nao veio de um PDF.')
        try:
            t = le_arquivo(os.path.join(x[0], x[1]))
        except OSError:
            t = b''
        if hashlib.sha256(t).digest() == x[2]:
            return t
        y = self.c.execute('select id from doc where sha=?', (x[2],)).fetchone()
        if y:
            return self.original(y[0])
        raise Erro(
            f'O PDF original de D{d} mudou ou saiu do lugar ({os.path.join(x[0], x[1])}). O texto continua aqui.'
        )

    def cabecalhos(self, d):
        """-> (linha onde comeca, [nome do arquivo, titulo, subtitulo...])"""
        nome = self.c.execute('select nome from doc where id=?', (d,)).fetchone()[0]
        pilha = {}
        ls = [0]
        ts = [[nome]]
        for i, k, x in tem_titulo(self.legivel(d).decode('utf-8', 'replace').split('\n')):
            pilha = {q: v for q, v in pilha.items() if q < k} | {k: x}
            ls.append(i + 1)
            ts.append([nome, *pilha.values()])
        return ls, ts

    # ----- conferir -----
    def conferir(self):
        """Abre tudo, compara com a impressao digital de cada original e confere o indice. -> lista de problemas"""
        c = self.c
        pr = []
        self.cache.clear()
        self.lotes.clear()
        self._ini = None
        try:
            x = c.execute('pragma integrity_check').fetchall()
            if x != [('ok',)]:
                pr.append(f'arquivo do banco: {x[0][0]}')
            ind = {}
            self.adianta()
            for i, p, n in c.execute('select id,primeira,n from bloco order by id').fetchall():
                if p != i * PASSO or n >= PASSO:
                    pr.append(f'bloco {i}: numeracao fora de ordem')
                try:
                    if self.bloco(i)[2][-1] != len(self.bloco(i)[0]):
                        pr.append(f'bloco {i}: tamanho nao bate')
                except Exception as e:
                    pr.append(f'bloco {i}: nao abre ({type(e).__name__})')
            for i, m, d, z, l, p in c.execute(
                'select id,metodo,dic,z,lote,parte from bloco where z is not null and lote is not null'
            ).fetchall():
                try:
                    if self.do_lote(l, p) != self.descompacta(m, d, z):
                        pr.append(f'bloco {i}: a copia fria e diferente da quente')
                except Exception as e:
                    pr.append(f'bloco {i}: a copia fria nao abre ({type(e).__name__})')
            for (z,) in c.execute('select z from ind'):
                for w, l in self.balde(z).items():
                    for b in l:
                        ind.setdefault(b, set()).add(w)
            for d, sha, tam in c.execute('select id,sha,tam from doc').fetchall():
                try:
                    t = self.original(d)
                except Exception as e:
                    pr.append(f'D{d}: nao abre ({type(e).__name__}: {e})')
                    continue
                if len(t) != tam or hashlib.sha256(t).digest() != sha:
                    pr.append(f'D{d}: DIFERENTE do original')
            if self.meta('lista') and not pr:
                certo = dict(self.palavras_dos_blocos())
                for (i,) in c.execute('select id from bloco').fetchall():
                    if certo.get(i, set()) != ind.pop(i, set()):
                        pr.append(f'bloco {i}: a busca nao bate com o texto')
            if (
                c.execute('select 1 from doc where galho not in(select id from galho)').fetchone()
                or c.execute(
                    'select 1 from bloco where galho not in(select id from galho)'
                ).fetchone()
            ):
                pr.append('ha documento ou bloco sem galho')
            if c.execute(
                'select 1 from bloco where dic is not null and dic not in(select id from dic) union select 1 from lote where dic is not null and dic not in(select id from dic)'
            ).fetchone():
                pr.append('falta um dicionario: alguns blocos nao abrem')
            if ind and not pr:
                pr.append('a busca aponta para blocos que nao existem')
            for d, n in c.execute('select doc,paginas from pdf').fetchall():
                if not c.execute('select 1 from doc where id=?', (d,)).fetchone():
                    pr.append(f'dados de PDF de D{d}, que nao existe')
                    continue
                a, b = self.do_pdf(d)
                t = linhas(self.legivel(d)) + 1
                if len(a) != n or any(x > t for x in a) or any(x > t for x, _ in b):
                    pr.append(f'D{d}: as paginas do PDF nao batem com o texto')
            if c.execute('select 1 from figura where doc not in(select id from doc)').fetchone():
                pr.append('ha figura de documento que nao existe')
            for n, d, a, b in c.execute('select id,doc,l1,l2 from no').fetchall():
                if not c.execute('select 1 from doc where id=?', (d,)).fetchone():
                    pr.append(f'N{n}: aponta para D{d}, que nao existe')
                elif b and b > linhas(self.legivel(d)):
                    pr.append(f'N{n}: aponta para linha que nao existe')
            for d, li, m, di, z in c.execute(
                'select doc,lingua,metodo,dic,z from curta'
            ).fetchall():
                try:
                    pr += [
                        f'curta de D{d} ({li}): {x}'
                        for x in ponteiros_ruins(
                            self.descompacta(m, di, z).decode(), linhas(self.legivel(d))
                        )
                    ]
                except Exception as e:
                    pr.append(f'curta de D{d} ({li}): nao abre ({type(e).__name__})')
            if c.execute('select 1 from doc where versao>?', (self.versao(),)).fetchone():
                pr.append('documento usa versao de codigos que nao existe')
            if c.execute(
                'select 1 from liga where de not in(select id from no) or para not in(select id from no)'
            ).fetchone():
                pr.append('ligacao do mapa sem no')
        except (
            sqlite3.DatabaseError,
            zstd.ZstdError,
            lzma.LZMAError,
            Erro,
            UnicodeDecodeError,
            IndexError,
        ) as e:
            pr.append(f'banco danificado: {e}')
        return pr

    # ----- compactar: refaz tudo num arquivo novo, confere e so entao troca -----
    def compactar(self, limpar=False):
        """limpar=True: os documentos marcados para apagar nao vao para o arquivo novo."""
        antes = os.path.getsize(self.caminho)
        tmp = self.caminho + '.novo'
        c = self.c
        if os.path.exists(tmp):
            raise Erro(f'Ja existe {tmp} (sobra de uma queda?). Confira e apague antes.')
        c.execute('begin immediate')
        try:
            refaz(self, tmp, limpar)
            k = contador(self.caminho)
            c.execute('rollback')
            depois = os.path.getsize(tmp)
            if depois >= antes and not limpar:
                os.remove(tmp)
                return antes, antes
            c.close()
            troca_arquivo(tmp, self.caminho, k)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            try:
                if c.in_transaction:
                    c.execute('rollback')
            except sqlite3.ProgrammingError:
                self.__init__(self.caminho)
            raise
        self.__init__(self.caminho)
        return antes, depois

    def tenta_dic_proprio(self, g, docs, le):
        """Mede numa amostra do galho: dicionario do tronco x dicionario proprio. O proprio so fica se pagar o tamanho dele."""
        d = treina(pega_amostra([(d[4], lambda i=d[0]: le(i)) for d in docs]))
        t = self.meta('tronco')
        if not d:
            return
        B = []
        b = []
        n = 0
        for x in docs:
            y = le(x[0])
            if not eh_texto(y):
                continue
            for p in corta(y, tipo_de(y)):
                if n and n + len(p) > BLOCO:
                    B.append(b''.join(b))
                    b = []
                    n = 0
                b.append(p)
                n += len(p)
        if b:
            B.append(b''.join(b))
        A = B[:: max(1, len(B) // 16)]
        k = sum(map(len, B)) / max(1, sum(map(len, A)))
        self.c.execute('begin')
        p = self.novo_dic(d)
        self.dic(p)
        if t:
            self.dic(t)
        with ThreadPoolExecutor(min(12, os.cpu_count() or 4)) as ex:
            a, z = (
                sum(len(x) for _, x in ex.map(lambda b, q=q: self.compacta(b, q), A)) * k
                for q in (t, p)
            )
        if z + len(empacota(d)) < a * 0.998:
            self.c.execute('update galho set dic=? where id=?', (p, g))
            self.c.execute('commit')
        else:
            self.c.execute('rollback')
            self.dics.pop(p, None)

    def guardar_refeito(self, docs, velho, amostra, tot, galho):
        ids = {}  # numero e data antigos; a mesma versao pode repetir (texto que voltou atras), por isso e uma fila
        for i, rz, nm, sha, _, dt, vs, en, _, ap, por in docs:
            ids.setdefault((rz, nm, sha), []).append((i, dt, vs, en, ap, por))

        class Fila(dict):
            def get(s, k, p=None):
                if not ids.get(k):
                    raise Erro(f'{k[1]}: o texto guardado nao confere com o original que entrou.')
                return ids[k].pop(0)

        self.guardar(
            ((d[1], d[2], lambda i=d[0]: velho.original(i)) for d in docs),
            amostra,
            tot,
            Fila(x=1),
            galho=galho,
        )

    # ----- camada curta -----
    def grava_curta(self, doc, lingua, t):
        did = self.dic_do_galho(
            (self.c.execute('select galho from doc where id=?', (doc,)).fetchone() or [None])[0]
        )
        if did:
            self.dic(did)
        m, z = self.compacta(t, did)
        self.c.execute(
            'insert or replace into curta values(?,?,?,?,?)',
            (doc, lingua, m, did if m & 1 else None, z),
        )

    def curta(self, doc, lingua=None):
        r = self.c.execute(
            'select lingua,metodo,dic,z from curta where doc=? order by lingua=? desc, lingua',
            (doc, lingua or 'pt'),
        ).fetchall()
        return (
            (r[0][0], self.descompacta(*r[0][1:]).decode())
            if r and (not lingua or r[0][0] == lingua)
            else None
        )

    # ----- codigos pessoais: cada mudanca cria uma versao; as antigas ficam -----
    def versao(self):
        return self.c.execute(
            'select max(coalesce(max(desde),0),coalesce(max(ate),0)) from codigo'
        ).fetchone()[0]

    def codigos(self, v=None):
        v = self.versao() if v is None else v
        return Codigos(
            self.c.execute(
                'select codigo,texto from codigo where desde<=? and (ate is null or ate>?) order by rowid',
                (v, v),
            ).fetchall()
        )

    def muda_codigo(self, acao, cod, texto=None):
        c = self.c
        c.execute('begin immediate')
        try:
            if not isinstance(cod, str) or not isinstance(texto or '', str):
                raise Erro('Código e significado precisam ser texto.')
            v = self.versao() + 1
            at = self.codigos().mapa
            if acao != 'criar':
                if cod not in at:
                    raise Erro(f'O código {cod} não existe.')
                c.execute('update codigo set ate=? where codigo=? and ate is null', (v, cod))
                del at[cod]
            if acao != 'remover':
                e = valida(cod, texto or '', at)
                if e:
                    raise Erro(e)
                c.execute('insert into codigo values(?,?,?,null)', (cod, texto, v))
            c.execute('commit')
            return v
        except BaseException:
            if c.in_transaction:
                c.execute('rollback')
            raise


def contador(p):
    """O SQLite soma 1 neste numero a cada gravacao: serve para saber se alguem mexeu no arquivo."""
    with open(p, 'rb') as f:
        f.seek(24)
        return f.read(4)


def troca_arquivo(novo, velho, k):
    if contador(velho) != k or os.path.exists(velho + '-journal'):
        raise Erro('Outro programa gravou no banco neste instante. Nada foi trocado; rode de novo.')
    try:
        os.replace(novo, velho)
    except PermissionError:
        raise Erro(
            'O banco esta aberto em outro programa. Nada foi trocado; feche o outro e rode de novo.'
        )


def refaz(v, tmp, limpar=False):
    """Le tudo do banco v (deste formato ou de um antigo), monta um banco novo em tmp e confere. O v nao muda."""
    c = v.c
    n = None
    try:
        v.adianta()
        docs = c.execute(
            'select d.id,r.caminho,nome,sha,tam,data,versao,entrada,galho,apagado,por from doc d join raiz r on r.id=raiz order by d.id'
        ).fetchall()
        maior = max(
            [d[0] for d in docs]
            + [x[0] for x in c.execute("select valor from meta where chave='maior_doc'")],
            default=0,
        )
        if limpar:
            docs = [d for d in docs if d[9] is None]
        fica = {d[0] for d in docs}
        docs = [(*d[:10], d[10] if d[10] in fica else None) for d in docs]
        n = Banco(tmp, True)
        tot = sum(d[4] for d in docs)
        quente = {
            i for (i,) in c.execute('select id from bloco where z is not null and metodo<>10')
        }
        bl = {d[0]: v.blocos_do_doc(d[0]) for d in docs}
        uso = dict((i, (d, q)) for i, d, q in c.execute('select * from uso'))
        frio = {
            d
            for d, b in bl.items()
            if b
            and not b & quente
            and c.execute(
                f"select 1 from bloco where z is null and id in({','.join(map(str, b))})"
            ).fetchone()
        }
        jeito = 'apertado' if c.execute('select 1 from lote where metodo=4').fetchone() else 'forte'

        def amostra():
            return pega_amostra([(d[4], lambda i=d[0]: v.original(i)) for d in docs])

        gs = c.execute('select id,nome from galho order by id').fetchall()
        por = {g: parecidos([d for d in docs if d[8] == g], v.original) for g, _ in gs}
        por = {
            g: [d for d in do if d[0] in frio] + [d for d in do if d[0] not in frio]
            for g, do in por.items()
        }  # frio com frio, quente com quente
        n.c.executemany('insert into galho(id,nome) values(?,?)', gs)
        if gs:
            n.guardar([], amostra, tot, galho=gs[0][1])  # aprende o dicionario do tronco com tudo
            for g, do in por.items():
                if len(gs) > 1 and sum(d[4] for d in do) >= GALHO_PROPRIO:
                    n.tenta_dic_proprio(g, do, v.original)
            sem = [
                d
                for g, do in por.items()
                if not n.c.execute('select dic from galho where id=?', (g,)).fetchone()[0]
                for d in do
            ]
            tr = n.meta('tronco')
            if (
                tr and len(sem) < len(docs) and sum(d[4] for d in sem) >= TREINA_A_PARTIR
            ):  # quem tem dicionario proprio nao precisa ocupar o do tronco
                x = treina(pega_amostra([(d[4], lambda i=d[0]: v.original(i)) for d in sem]))
                if x:
                    n.c.execute('update dic set palavras=? where id=?', (empacota(x), tr))
                    n.dics.clear()
            for g, nome in gs:
                n.guardar_refeito(por[g], v, None, 0, nome)
        n.c.execute('begin')
        nb = {}
        n.c.execute("insert or replace into meta values('maior_doc',?)", (maior,))
        for d in docs:
            for i in n.blocos_do_doc(d[0]):
                nb.setdefault(i, []).append(d)
        for i, ds in nb.items():
            u = [uso[x] for d in ds for x in bl[d[0]] if x in uso]
            n.c.execute('update bloco set dia=? where id=?', (max(d[5] for d in ds) // 86400, i))
            if u:
                n.c.execute('insert into uso values(?,?,?)', (i, *max(u)))
        curtas = [
            (d, li, v.descompacta(m, di, z))
            for d, li, m, di, z in c.execute('select doc,lingua,metodo,dic,z from curta').fetchall()
            if d in fica
        ]
        for x in curtas:
            n.grava_curta(*x)
        n.c.executemany(
            'insert into meta values(?,?)',
            [
                x
                for x in c.execute("select * from meta where chave like 'pular %'").fetchall()
                if int(x[0].split()[1].split(':')[0]) in fica
            ],
        )
        n.c.executemany(
            'insert into codigo values(?,?,?,?)',
            c.execute('select codigo,texto,desde,ate from codigo').fetchall(),
        )
        tem = {x for (x,) in c.execute("select name from sqlite_master where type='table'")}
        extras = [
            (
                t,
                k,
                ','.join(y[1] for y in c.execute(f'pragma table_info({t})')),
                [x for x in c.execute(f'select * from {t}').fetchall() if x[k] in fica],
            )
            for t, k in (('pdf', 0), ('figura', 1))
            if t in tem
        ]
        for t, k, cs, xs in extras:
            if xs:
                n.c.executemany(f"insert into {t}({cs}) values({','.join('?' * len(xs[0]))})", xs)
        nos = [
            x
            for x in c.execute('select id,titulo,resumo,doc,l1,l2 from no').fetchall()
            if x[3] in fica
        ]
        vivos = {x[0] for x in nos}
        n.c.executemany('insert into no values(?,?,?,?,?,?)', nos)
        n.c.executemany(
            'insert into liga values(?,?,?)',
            [
                x
                for x in c.execute('select de,para,como from liga').fetchall()
                if x[0] in vivos and x[1] in vivos
            ],
        )
        n.c.execute('commit')
        if frio:
            n.esfriar([i for i, ds in nb.items() if all(d[0] in frio for d in ds)], jeito)
        n.c.execute('vacuum')
        pr = n.conferir()
        col = 'select d.id,sha,tam,data,r.caminho,nome,versao,entrada,galho,apagado,por from doc d join raiz r on r.id=raiz order by d.id'
        if [
            x[:10] + (x[10] if x[10] in fica else None,)
            for x in c.execute(col).fetchall()
            if x[0] in fica
        ] != n.c.execute(col).fetchall():
            pr.append('a lista de documentos nao bate')
        if [n.curta(d, li) for d, li, _ in curtas] != [
            (li, t.decode()) for _, li, t in curtas
        ] or sorted(nos) != sorted(n.c.execute('select * from no').fetchall()):
            pr.append('versao curta ou etiqueta nao bate')
        if any(
            sorted(xs, key=str) != sorted(n.c.execute(f'select {cs} from {t}').fetchall(), key=str)
            for t, _, cs, xs in extras
        ):
            pr.append('dados de PDF ou figura nao batem')
        if pr:
            raise Erro(
                f'O banco refeito nao passou na conferencia; o antigo continua valendo. {pr[:3]}'
            )
    finally:
        if n:
            n.fecha()


# ----- banco de formato antigo -----
# Regra da casa: antes de mudar o formato, o programa atual e copiado para antigos/vN. Ele fica la so para LER banco antigo.
def formato(caminho):
    if not os.path.isfile(caminho):
        raise Erro(f'Nao achei o banco: {caminho}')
    c = sqlite3.connect(caminho, timeout=30)
    try:
        if c.execute('pragma application_id').fetchone()[0] != APP_ID:
            raise Erro('Esse arquivo nao e um banco desta ferramenta.')
        return c.execute('pragma user_version').fetchone()[0]
    except sqlite3.DatabaseError as e:
        raise Erro(OCUPADO if 'locked' in str(e) else f'Arquivo ilegivel como banco: {e}')
    finally:
        c.close()


def atualizar(caminho):
    """Banco antigo -> formato atual. So troca depois de reler tudo e comparar; o arquivo antigo fica ao lado. -> nome da copia, ou None"""
    n = formato(caminho)
    aqui = os.path.dirname(os.path.abspath(__file__))
    if n == FORMATO:
        return None
    if n > FORMATO:
        raise Erro(
            f'Este banco e do formato {n}, mais novo que este programa ({FORMATO}). Use o programa mais novo.'
        )
    if not os.path.isfile(os.path.join(aqui, 'antigos', f'v{n}', 'banco.py')):
        raise Erro(f'Nao tenho o leitor do formato {n}. O banco nao foi tocado.')
    if aqui not in sys.path:
        sys.path.insert(0, aqui)
    M = importlib.import_module(f'antigos.v{n}.banco')
    tmp = caminho + '.novo'
    copia = caminho + f'.v{n}-antes'
    q = 1
    while os.path.exists(copia):
        q += 1
        copia = caminho + f'.v{n}-antes-{q}'
    try:
        v = M.Banco(caminho)
    except M.Erro as e:
        raise Erro(str(e))
    try:
        v.c.execute('begin immediate')
        if os.path.exists(tmp):
            os.remove(tmp)  # sobra de uma tentativa que caiu: o banco antigo continua inteiro
        try:
            refaz(v, tmp)
        except M.Erro as e:
            raise Erro(f'O banco antigo tem um problema e nao foi tocado: {e}')
        k = contador(caminho)
        v.c.execute('rollback')
        v.fecha()
        h = [hashlib.sha256(), hashlib.sha256()]
        with open(caminho, 'rb') as a, open(copia + '.parte', 'wb') as z:
            while x := a.read(1 << 20):
                h[0].update(x)
                z.write(x)
            z.flush()
            os.fsync(z.fileno())
        with open(copia + '.parte', 'rb') as z:
            while x := z.read(1 << 20):
                h[1].update(x)
        if h[0].digest() != h[1].digest():
            raise Erro('A copia do banco antigo saiu diferente. Nada foi trocado.')
        os.replace(copia + '.parte', copia)
        troca_arquivo(tmp, caminho, k)
    finally:
        v.fecha()
        for x in (tmp, copia + '.parte'):
            if os.path.exists(x):
                os.remove(x)
    return copia


LEGENDA = {
    'pt': """CURTA v2. Verbo no infinitivo = ação a fazer. Sem infinitivo = estado ou fato, nunca ordem.
; separa fatos   x = proibido   "se C: ..." = só vale quando C, até o fim da linha   @a-b = linhas do original
pq = porque   -> = resulta em   a=>b = usar b no lugar de a   ~ = cerca de   <= até, no máximo   >= no mínimo   a..b = entre a e b
c/ = com   s/ = sem   p/ = para   temp = temperatura   csopa, ccha = colher de sopa, de chá   xic = xícara
s min h dia mes ano = tempo   mm cm metro = tamanho   g kg ml L = quantidade   C = graus Celsius   3vezes = repetir 3 vezes   3partes = dividir em 3 partes
Nenhuma outra abreviação existe.""",
    'en': """SHORT v2. Verb in imperative = action to do. No imperative = state or fact, never an order.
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
8. Use braces only where a wrong translation would change the instruction. Plain words (piece, batch, mold) get none. Names of places are never translated.""",
}
REGRAS = """Como escrever a versao curta de um documento:
1. Comece cada parte com "@a-b titulo", com as linhas do original de onde ela saiu.
2. Junte fatos do mesmo assunto com ";" e diga o assunto uma vez so. Tire artigo e enfeite.
3. Nao pode sumir: numero e o que ele mede, excecao, motivo, condicao, certeza, quem faz, ordem e momento.
4. Acao sempre com verbo. Estado fica junto da acao: "jogar cobertura ainda morna", nunca "cobertura morna".
5. Nao invente abreviacao: so vale o que esta na legenda. O original continua guardado; na duvida, abra ele.
6. Em ingles, outra IA compara com o original frase por frase e conserta so a frase errada antes de guardar (no teste, os erros cairam de 10 para 3).
"""


def ponteiros_ruins(t, n):
    p = re.findall(r'^@(\d+)-(\d+)', t, re.M)
    r = [f'@{a}-{b} nao existe no original' for a, b in p if not 1 <= int(a) <= int(b) <= n]
    return r if p else ['nao aponta para nenhuma linha do original (use @a-b)']


def numeros(t):
    r = set()
    for x in re.findall(r'\d+(?:[.,]\d+)*', t):
        if re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+', x):
            x = re.sub(r'[.,]', '', x)
        x = x.replace(',', '.')
        r.add(x.rstrip('0').rstrip('.') if x.count('.') == 1 else x)
    return r


def confere_numeros(orig, curta):
    """Alarme barato: numeros que sumiram ou apareceram. Nao pega mudanca de sentido."""
    a = numeros(orig)
    b = numeros(re.sub(r'^@\d+-\d+', '', curta, flags=re.M))
    f = lambda s: ', '.join(sorted(s, key=lambda x: (len(x), x))[:20])
    r = []
    if a - b:
        r.append('numeros do original que nao aparecem na curta: ' + f(a - b))
    if b - a:
        r.append('numeros da curta que nao aparecem no original: ' + f(b - a))
    return r


def parecidos(docs, le):
    """Poe cada texto depois do mais parecido com ele: vizinhos parecidos no mesmo bloco ocupam menos."""
    n = len(docs)
    if not 2 < n <= 3000:
        return docs
    S = []
    for d in docs:
        t = le(d[0])
        S.append(Counter(re.findall(PAL, t[:400_000])) if eh_texto(t) else Counter())
    df = Counter(w for s in S for w in s)
    V = []
    inv = {}
    for i, s in enumerate(S):
        v = {
            w: math.log(1 + k) * math.log(n / df[w])
            for w, k in s.items()
            if 1 < df[w] <= min(n // 3, 200)
        }
        m = math.sqrt(sum(x * x for x in v.values())) or 1
        V.append({w: x / m for w, x in v.items()})
        for w, x in V[-1].items():
            inv.setdefault(w, []).append((i, x))
    falta = dict.fromkeys(range(n))
    i = 0
    r = []
    while True:
        r.append(docs[i])
        del falta[i]
        if not falta:
            return r
        sc = {}
        for w, x in V[i].items():
            for j, y in inv[w]:
                if j in falta:
                    sc[j] = sc.get(j, 0) + x * y
        i = min(sc, key=lambda j: (-sc[j], j)) if sc else next(iter(falta))


def linhas(t):
    return t.count(b'\n') + (not t.endswith(b'\n') and bool(t))


def pega_amostra(fontes, alvo=12 << 20):
    """~12 MB espalhados por todos os textos, em pedacos de ~2 KB, para aprender o vocabulario."""
    tot = sum(t for t, _ in fontes) or 1
    passo = max(1, tot // alvo)
    r = []
    k = 0
    for _, le in fontes:
        try:
            t = le()
        except OSError:
            continue
        if not eh_texto(t):
            continue
        for i in range(0, len(t), 2000):
            if k % passo == 0:
                r.append(t[i : i + 2000])
            k += 1
    return r


def arquivos(caminhos, banco, falhas):
    fora = {
        os.path.normcase(os.path.abspath(banco + s))
        for s in ('', '-journal', '.novo', '.novo-journal')
    }

    def ruim(e):
        falhas.append(f'pasta {e.filename}: {e.strerror}. Nada de dentro dela foi guardado')

    for p in caminhos:
        p = os.path.abspath(p)
        if os.path.isfile(p):
            l = [p]
            rz = os.path.dirname(p)
        elif os.path.isdir(p):
            rz = p
            l = [
                os.path.join(d, f)
                for d, ds, fs in os.walk(p, onerror=ruim)
                if not ds.sort()
                for f in sorted(fs)
            ]
        else:
            raise Erro(f'Nao achei: {p}')
        for f in l:
            if os.path.normcase(f) not in fora:
                yield rz, os.path.relpath(f, rz), f


def le_arquivo(f):
    with open(f, 'rb') as a:
        return a.read()


def le_pdfs(b, l, falhas, fotos):
    """Tira o texto dos PDFs antes de abrir a gravacao, tres por vez. -> {arquivo: (texto, dados)}. O PDF do disco so e lido."""
    ja = {
        chave(rz, nm): (sha, d)
        for d, rz, nm, sha in b.c.execute(
            'select d.id,r.caminho,nome,p.sha from doc d join raiz r on r.id=raiz left join pdf p on p.doc=d.id order by d.id'
        )
    }

    def um(x):
        rz, n, f = x
        try:
            with open(f, 'rb') as a:
                if not pdfs.eh_pdf(a.read(1024)):
                    return f, None, None
            d = le_arquivo(f)
            sha = hashlib.sha256(d).digest()
            v = ja.get(chave(rz, n))
            if v and v[0] == sha:
                return f, v[1], None  # o mesmo PDF de antes: nem precisa ler de novo
            q = pdfs.extrai(d)
            q.update(sha=sha, tam=len(d), data=int(os.path.getmtime(f)))
            return f, q, None
        except OSError:
            return f, None, None  # o guardar tenta de novo e avisa
        except pdfs.Ruim as e:
            return f, None, f'{n}: {e}'

    r = {}
    pdf = [x for x in l if x[2].lower().endswith('.pdf')]
    with ThreadPoolExecutor(3) as ex:
        for (_, n, _), (f, q, e) in zip(pdf, ex.map(um, pdf)):
            if e:
                falhas.append(e)
                r[f] = None
            elif isinstance(q, int):
                r[f] = q
            elif q:
                t = q.pop('texto')
                if len(q['vazias']) >= q['paginas'] * 0.8:
                    fotos.append(f'{n} ({q["paginas"]} paginas)')
                    r[f] = None
                else:
                    r[f] = t.encode('utf-8'), q
    return r


def guarda_caminhos(b, caminhos, com_codigos=False, galho=None, com_original=False):
    falhas = []
    fotos = []
    l = list(arquivos(caminhos, b.caminho, falhas))
    tam = {}
    P = le_pdfs(b, l, falhas, fotos)
    for _, _, f in l:
        try:
            tam[f] = os.path.getsize(f)
        except OSError:
            tam[f] = 0
    for f, q in P.items():
        tam[f] = len(q[0]) if isinstance(q, tuple) else 0

    def do_pdf(q):
        if isinstance(q, int):

            def le():
                return b.original(q)

            le.pdf = {'ja': True}
        else:

            def le():
                return q[0]

            le.pdf = q[1]
        return le

    def itens():
        for r, n, f in l:
            if f not in P:
                yield r, n, lambda f=f: le_arquivo(f)
                continue
            if P[f] is not None:
                yield r, n, do_pdf(P[f])
            if com_original:
                yield r, n + ' (PDF original)', lambda f=f: le_arquivo(f)

    traduz = None
    todos = itens()
    if com_codigos:
        v = b.versao()
        k = b.codigos(v)

        def traduz(t):
            x = t.decode('utf-8')
            return v, hashlib.sha256(t).digest(), k.expande(x).encode()

        def com():
            for r, n, le1 in itens():
                if getattr(le1, 'pdf', None):
                    yield r, n, le1
                    continue
                lido = []  # le uma vez so: o arquivo pode mudar entre duas leituras

                def le(le1=le1, lido=lido):
                    lido.append(le1())
                    return lido[0]

                yield r, n, le
                try:
                    x = lido[0].decode('utf-8')
                except IndexError, UnicodeDecodeError:
                    continue
                if k.encurta(k.expande(x)) != x:
                    copia = lambda t=lido[0]: t
                    copia.cru = True
                    yield r, n + ' (como foi digitado)', copia

        todos = com()
    r = b.guardar(
        todos,
        lambda: pega_amostra(
            [
                (tam[f], lambda f=f: P[f][0] if f in P else le_arquivo(f))
                for _, _, f in l
                if f not in P or isinstance(P[f], tuple)
            ]
        ),
        sum(tam.values()),
        traduz=traduz,
        galho=galho,
    )
    r['falhas'] = falhas + r['falhas']
    r['fotos'] = fotos
    r['pdfs'] = {n: P[f][1] for _, n, f in l if isinstance(P.get(f), tuple)}
    return r


# ---------- mapa ----------
ROMANO = r'(?=[IVXLC])(?:XC|XL|L?X{0,3}|C{1,3}(?:XC|XL|L?X{0,3}))(?:IX|IV|V?I{0,3})'
RE_CAP = re.compile(
    rf'(?:(?:cap[ií]tulo|parte|livro|canto|ato|cena|se[cç][aã]o|chapter|part|book)\s+(?:\d+|{ROMANO}|primeir[oa]|segund[oa]|terceir[oa]|quart[oa]|quint[oa]|[uú]ltim[oa])\b.{{0,60}}|{ROMANO}\s*\.?)',
    re.I,
)
RE_ROMANO = re.compile(ROMANO + r'\s*\.?')


def romano(x):
    m = re.match(rf'(?:[A-Za-zçãíéÇÃÍÉ]+\s+)?(\d+|{ROMANO})\b', x)
    if not m:
        return 0
    if m[1].isdigit():
        return int(m[1])
    v = [dict(I=1, V=5, X=10, L=50, C=100)[c] for c in m[1]]
    return sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))


def tem_titulo(L):
    """Titulos do documento -> [(linha a partir de 0, nivel, texto)]. Com "#", vale o "#". Sem ele (livro, PDF), reconhece:
    1 linha toda em maiusculas; 2 "Capitulo III" ou so "III"; 3 linha curta e solta, sem ponto no fim, seguida de texto corrido."""
    r = []
    cerca = False
    for i, l in enumerate(L):
        if l.lstrip().startswith(('```', '~~~')):
            cerca = not cerca
        m = None if cerca or not l.startswith('#') else re.match(r'(#{1,6})\s+(\S.*)', l)
        if m:
            r.append((i, len(m[1]), m[2].strip()))
    if r or len(L) < 60:
        return r
    T = [l.strip() for l in L]
    soltos = []
    n = len(T)
    usado = -1
    for i, l in enumerate(T):
        if not l or len(l) > 70 or i <= usado:
            continue
        ant = next(
            (T[k] for k in range(i - 1, max(-1, i - 5), -1) if T[k] and not T[k].isdigit()), ''
        )
        q = next((k for k in range(i + 1, min(n, i + 5)) if T[k] and not T[k].isdigit()), n)
        dep = T[q] if q < n else ''
        vazio = not i or not T[i - 1] or T[i - 1].isdigit()
        if (
            RE_CAP.fullmatch(l) and (l[0].isupper()) and (len(l) > 5 or RE_ROMANO.fullmatch(l))
        ) and vazio | bool(re.search(r'[.!?…»"”)]$', ant)):
            junta = dep and len(dep) <= 60 and dep[0].isupper() and not RE_CAP.fullmatch(dep)
            r.append((i, 2, l.rstrip('. ') + (' - ' + dep.rstrip('. ') if junta else '')))
            usado = q if junta else i
        elif (
            sum(c.isalpha() for c in l) >= 4
            and l == l.upper()
            and l != l.lower()
            and not re.search(r'[,;:=|{}<>/]|\.{4}|\d{3}', l)
            and vazio
        ):
            r.append((i, 1, l))
        elif (
            len(l) <= 60
            and l[0].isupper()
            and re.search(r'[^\W\d_]$|[?!”"»]$', l)
            and re.search(r'[.!?…»”"]$', ant)
            and len(dep) >= 50
            and (dep[0].isupper() or dep[0] in '—“"«')
            and re.search(r'[^\W\d_]{3}', l)
            and not re.search(
                r'\b(?:[a-zà-ú]|d[aeo]s?|[ao]s|ao|à|que|em|n[ao]s?|com|por|para|um|uma|se)$', l
            )
        ):
            soltos.append((i, 3, l))
    if len(soltos) * 25 < n:
        r += soltos  # demais: nao sao titulos, e o jeito do texto
    r.sort()
    cap = [(i, romano(x)) for i, k, x in r if k == 2]

    def dentro(
        i,
    ):  # maiusculas no meio do capitulo IV, e depois vem o V: e uma placa ou inscricao, nao uma parte do livro
        k = bisect.bisect_left(cap, (i,))
        return (
            0 < k < len(cap)
            and cap[k][1]
            and cap[k][1] == cap[k - 1][1] + 1
            and sum(bool(x) for x in T[i + 1 : cap[k][0]]) > 3
        )

    r = [x for x in r if x[1] != 1 or not dentro(x[0])]
    g = []
    for x in r:  # varias linhas de maiusculas coladas: folha de rosto, nao capitulos
        if g and x[1] == 1 == g[-1][-1][1] and x[0] - g[-1][-1][0] <= 10:
            g[-1].append(x)
        else:
            g.append([x])
    r = [x for y in g if len(y) < 4 for x in y]
    return r if len(r) >= 3 and len(r) * 12 < n else []


def paginas(L):
    """Pagina impressa de cada linha, so quando o texto traz a marca (PDF) -> [(linha a partir de 0, pagina)]. Nunca inventa."""
    q = [i for i, l in enumerate(L) if '\f' in l]
    if len(q) > 2:
        return [(0, 1)] + [(i, k) for k, i in enumerate(q, 2)]
    v = [
        (i, int(l))
        for i, l in enumerate(L)
        if len(l) < 9 and l.strip().isdecimal() and len(l.strip()) < 5
    ]
    bons = []
    for i, p in v:  # sequencia 1, 2, 3...
        if not bons or p == bons[-1][1] + 1:
            bons.append((i, p))
        elif len(bons) < 3:
            bons = [(i, p)]
    if len(bons) < 5 or len(bons) * 2 < len(v) or not pdfs.regular([i for i, _ in bons]):
        return []
    fim = (
        sum(1 for l in L[bons[-1][0] + 1 :] if l.strip()) < 5
    )  # numero no pe da pagina: vale para as linhas de cima
    return (
        [(bons[0][0] - 60 if bons[0][0] > 60 else 0, bons[0][1])]
        + [(i + 1, p + 1) for i, p in bons[:-1]]
        if fim
        else bons
    )


def titulos(t):
    """Indice do documento feito na hora a partir dos titulos do proprio original (nao ocupa disco)."""
    L = t.decode('utf-8', 'replace').split('\n')
    r = [(i + 1, n, x) for i, n, x in tem_titulo(L)]
    if not r:
        passo = max(40, len(L) // 25)
        for i in range(0, len(L), passo):
            x = next((l.strip() for l in L[i : i + passo] if len(l.strip()) > 15), '') or next(
                (l.strip() for l in L[i : i + passo] if l.strip()), ''
            )
            if x:
                r.append((i + 1, 1, x[:90]))
    f = [a[0] - 1 for a in r[1:]] + [linhas(t)]
    return [(a, z, n, x) for (a, n, x), z in zip(r, f)]


def sumario(b, d, maximo=120, quantas=5):
    """Uma linha curta por parte: linhas, titulo e as palavras que so (ou quase so) aparecem ali. Feito na hora, sem gastar disco nem IA."""
    t = b.legivel(d)
    L = t.decode('utf-8', 'replace').split('\n')
    T = titulos(t)
    menor = max(8, len(L) // maximo)
    ps = []
    for a, z, n, x in T:
        if ps and n >= ps[-1][2] and ps[-1][1] - ps[-1][0] < menor:
            ps[-1][1] = z
            ps[-1][3].append(x)
        else:
            ps.append([a, z, n, [x]])
    if not ps:
        return []
    W = [
        Counter(
            p
            for w in RE_PAL.findall('\n'.join(L[a - 1 : z]))
            for p in partes_da_palavra(w)
            if len(p) > 4 and p.isalpha()
        )
        for a, z, _, _ in ps
    ]
    df = Counter(w for c in W for w in c)
    r = []
    com = tem_titulo(L)
    for (a, z, n, xs), c in zip(ps, W):
        ja = palavras(' '.join(xs))
        ws = sorted(
            (w for w in c if w not in ja and df[w] <= max(2, len(ps) // 12)),
            key=lambda w: (-c[w] * math.log(1 + len(ps) / df[w]), w),
        )
        u = []
        for w in ws:
            if len(u) >= quantas:
                break
            if not any(w[:5] == y[:5] for y in u):
                u.append(w)
        r.append((a, z, n, ' / '.join(x[:60] for x in xs) if com else '', u))
    return r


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
    L = t.decode('utf-8', 'replace').split('\n')
    T = [(a, z, x) for a, z, _, x in titulos(t)]
    r = []
    ini = None
    nomes = []
    if T and T[0][0] > 1 and any(l.strip() for l in L[: T[0][0] - 1]):
        T.insert(0, (1, T[0][0] - 1, 'comeco'))
    for q, (a, z, x) in enumerate(T):
        ini = ini or a
        nomes.append(x)
        if (
            sum(len(l.strip()) for l in L[ini - 1 : z] if not l.startswith('#')) < 200
            and q < len(T) - 1
        ):
            continue
        nome = ' / '.join(nomes[-3:])
        n = 0
        p = ini
        cs = []
        for i in range(ini, z + 1):
            n += len(L[i - 1])
            if n > 3500 and i < z - 3 and (not L[i - 1].strip() or n > 6000):
                cs.append((p, i))
                p = i + 1
                n = 0
        cs.append((p, z))
        r += [
            (i, j, nome + (f' (pedaco {k} de {len(cs)})' if len(cs) > 1 else ''))
            for k, (i, j) in enumerate(cs, 1)
        ]
        ini = None
        nomes = []
    return r


def sem_etiqueta(b, doc=None, galho=None):
    F, _ = b.fichas()
    for d in [
        i
        for i, f in F.items()
        if f.texto
        and f.apagado is None
        and (doc is None or i == doc)
        and (galho is None or f.galho == galho)
        and b.fichas()[1][f.chave] == i
    ]:
        nos = b.c.execute('select l1,l2 from no where doc=?', (d,)).fetchall()
        t = b.legivel(d)
        L = t.decode('utf-8', 'replace').split('\n')
        for a, z, x in partes(t) if t.strip() else ():
            livre = [
                i for i in range(a, z + 1) if not any(p is None or p <= i <= q for p, q in nos)
            ]
            if len(livre) == z - a + 1:
                grupos = [(a, z)]
            else:  # parte com etiqueta: mostra so o pedaco que ficou de fora, se for grande
                grupos = []
                for i in livre:
                    if grupos and grupos[-1][1] == i - 1:
                        grupos[-1] = (grupos[-1][0], i)
                    else:
                        grupos.append((i, i))
                grupos = [
                    (p, q)
                    for p, q in grupos
                    if sum(len(l.strip()) for l in L[p - 1 : q] if not l.startswith('#')) >= 300
                ]
            for p, q in grupos:
                if not b.meta(f'pular {d}:{p}-{q}'):
                    yield d, p, q, x + (' (o que faltou)' if (p, q) != (a, z) else '')


def mostra_etiquetas(b, a):
    if a.acao == 'regra':
        print(REGRA_ETIQUETA)
        return 0
    if a.acao == 'pular':
        x = [
            f'pular {d}:{p}-{q}'
            for d, p, q, _ in sem_etiqueta(b, endereco(a.doc or '')[0])
            if (d, p, q) == endereco(a.doc)
        ]
        if not x:
            raise Erro('Use o endereco exato de uma parte que aparece em "etiquetas faltam".')
        b.c.execute('insert or replace into meta values(?,1)', (x[0],))
        print(
            'Parte marcada como sem assunto para etiqueta. O original continua guardado e pesquisavel.'
        )
        return 0
    d = endereco(a.doc)[0] if a.doc else None
    g = b.galho(a.galho) if a.galho else None
    if d:
        nome_doc(b, d)
    if a.acao == 'refazer':
        F, U = b.fichas()
        r = [
            (*x, U[F[x[2]].chave])
            for x in b.c.execute(
                'select n.id,titulo,doc,l1,l2 from no n join doc x on x.id=doc where (? is null or galho=?)',
                (g, g),
            ).fetchall()
            if U[F[x[2]].chave] != x[2]
        ]
        for n, t, o, p, q, novo in r:
            print(f'N{n} {t}: o trecho D{o}:{p}-{q} mudou. Leia D{novo} e use resumir --troca N{n}')
        print(f'{len(r)} etiquetas para refazer.')
        return 0
    r = list(sem_etiqueta(b, d, g))
    if a.acao == 'faltam':
        [print(f'D{x}:{p}-{q} {n}') for x, p, q, n in r]
        print(f'{len(r)} partes sem etiqueta.')
        return 0
    if not r:
        print('Nao falta nenhuma etiqueta.')
        return 0
    x, p, q, n = r[0]
    nos = b.c.execute(
        'select id,titulo from no where doc=? order by id desc limit 40', (x,)
    ).fetchall()
    print(
        f'{REGRA_ETIQUETA}\n\nPARTE: D{x}:{p}-{q} {n}\nDOCUMENTO: {nome_doc(b, x)}\nETIQUETAS JA FEITAS NESTE DOCUMENTO: {"; ".join(f"N{i} {t}" for i, t in reversed(nos)) or "nenhuma"}\nSEM ASSUNTO (indice, referencias)? etiquetas pular D{x}:{p}-{q}\nPARA GRAVAR: resumir --titulo "..." --resumo "..." --aponta D{x}:{p}-{q} [--liga N1 --como "detalha"]\nFaltam {len(r)} partes. TEXTO, com o numero de cada linha:\n'
    )
    for i, l in enumerate(b.legivel(x).split(b'\n')[p - 1 : q], p):
        print(f'{i}| {visivel(l.decode("utf-8", "replace").rstrip())}')
    return 0


def endereco(s):
    m = re.fullmatch(r'[dD](\d{1,15})(?::(\d{1,15})(?:-(\d{1,15}))?)?', s)
    if not m:
        raise Erro(f'Endereco invalido: {s}. Use D3 ou D3:40-80.')
    a = int(m[2]) if m[2] else None
    z = int(m[3]) if m[3] else a
    if a is not None and (a < 1 or z < a):
        raise Erro(f'Linhas invalidas em {s}.')
    return int(m[1]), a, z


def numero_no(b, s):
    m = re.fullmatch(r'[nN](\d{1,15})', s)
    if not m or not b.c.execute('select 1 from no where id=?', (int(m[1]),)).fetchone():
        raise Erro(f'Nao existe o no {s}.')
    return int(m[1])


def nome_doc(b, d):
    r = b.c.execute(
        'select r.caminho,nome,raiz,d.id,apagado,por from doc d join raiz r on r.id=raiz where d.id=?',
        (d,),
    ).fetchone()
    if not r:
        raise Erro(f'Nao existe D{d}.')
    F, U = b.fichas()
    novo = U[F[d].chave]
    por = r[5] if r[5] in F and F[r[5]].apagado is None else None
    g = b.c.execute(
        'select nome from galho g where id=(select galho from doc where id=?)', (d,)
    ).fetchone()
    g = f'[{g[0]}] ' if g and g[0] != 'geral' else ''
    return (
        g
        + os.path.join(os.path.basename(r[0]), r[1])
        + (f' [versao antiga; a nova e D{novo}]' if novo != d else '')
        + (f' [substituido por D{por}]' if por else '')
        + (' [marcado para apagar]' if r[4] else '')
    )


def mostra_mapa(b, alvo, desenho):
    c = b.c
    if alvo and re.fullmatch(r'[dD]\d{1,15}', alvo):
        d = int(alvo[1:])
        print(f'D{d} {nome_doc(b, d)}')
        for n, t, a, z in c.execute('select id,titulo,l1,l2 from no where doc=?', (d,)):
            print(f'  N{n} {t}' + (f' -> D{d}:{a}-{z}' if a else ''))
        for a, z, n, x in titulos(b.legivel(d)):
            print('  ' * n + f'{visivel(x)}  -> D{d}:{a}-{z}')
        return
    nos = {
        r[0]: r
        for r in c.execute(
            'select * from no where doc in(select id from doc where apagado is null)'
        )
    }
    lig = c.execute('select * from liga').fetchall()
    if not nos:
        print(
            'O mapa ainda esta vazio. Use "mapa D1" para ver os titulos de um documento, ou "resumir" para criar um no.'
        )
        return
    if alvo:
        if re.fullmatch(r'[nN]\d+', alvo):
            bons = {numero_no(b, alvo)}
        else:
            ps = palavras(alvo)
            bons = {
                i
                for i, r in nos.items()
                if ps and all(any(w.startswith(p) for w in palavras(r[1] + ' ' + r[2])) for p in ps)
            }
        if not bons:
            print('Nenhum no do mapa com isso. Tente "buscar".')
            return
        mostra = bons | {y for a, z, _ in lig for x, y in ((a, z), (z, a)) if x in bons}
    else:
        mostra = set(nos)
    mostra &= set(nos)  # etiqueta de documento apagado nao aparece
    if desenho:
        print('flowchart TD')
        lim = lambda s: re.sub(r'["\[\]<>|\n]', ' ', s)
        for i in sorted(mostra):
            print(f'  N{i}["{lim(nos[i][1])}"]')
        for a, z, k in lig:
            if a in mostra and z in mostra:
                print(f'  N{a} -->' + (f'|"{lim(k)}"|' if k else '') + f' N{z}')
        return
    for i in sorted(mostra):
        _, t, r, d, a, z = nos[i]
        print(
            f'N{i} {t}: {r}\n   original: D{d}'
            + (f':{a}-{z}' if a else '')
            + f' ({nome_doc(b, d)})'
        )
        for x, y, k in lig:
            if x == i and y in nos:
                print(f'   -> N{y} {nos[y][1]}' + (f' ({k})' if k else ''))


def escreve(t, para):
    if para:
        with open(para, 'xb') as f:
            f.write(t)
        print(f'{len(t)} bytes em {para}')
    else:
        sys.stdout.flush()
        sys.stdout.buffer.write(t)
        sys.stdout.buffer.flush()


def linhas_do_miolo(b, x, m):
    """Em que linhas do original esta o pedaco mostrado: assim da para citar sem abrir."""
    L = b.legivel(x.doc).decode('utf-8', 'replace').split('\n')
    a = max(1, x.l1 - 2)
    ps = [(w, i) for i, l in enumerate(L[a - 1 : x.l2 + 3], a) for w in visivel(l).split()]
    ws = m.strip().removeprefix('...').removesuffix('...').split()
    for k in range(len(ps) - len(ws) + 1):
        if ws and ps[k][0] == ws[0] and [w for w, _ in ps[k : k + len(ws)]] == ws:
            return ps[k][1], ps[k + len(ws) - 1][1]
    return x.l1, x.l2


def enderecos_figura(b, s):
    m = re.fullmatch(r'[fF](\d{1,15})', s)
    x = (
        m
        and b.c.execute(
            'select id,doc,sha,paginas,larg,alt,parte,tipo,descricao from figura where id=?',
            (int(m[1]),),
        ).fetchone()
    )
    if not x:
        raise Erro(f'Nao existe a figura {s}. Veja: figuras.')
    return x


RE_FORMULA = re.compile(r'\[formula (\d+), pag\. (\d+) do PDF, conferir: ([^\n]*?)\](?!\])')


def com_formulas(b, d, t):
    """So na tela: troca a marca da formula estragada pelo LaTeX que a IA escreveu. O texto guardado nao muda."""
    if '[formula ' not in t:
        return t
    f = dict(
        b.c.execute(
            "select numero,descricao from figura where doc=? and numero is not null and tipo='descrita'",
            (d,),
        ).fetchall()
    )
    return RE_FORMULA.sub(
        lambda m: (
            f'[formula {m[1]}, LaTeX feito por IA: {f[int(m[1])]}]' if int(m[1]) in f else m[0]
        ),
        t,
    )


REGRA_FIGURA = """FORMULA: copie da imagem em LaTeX, entre cifroes: $\\frac{a}{b}$. So o que ve; o que nao der para ler, escreva "ilegivel".
COMO DESCREVER. Enfeite = o que nao tem a ver com o que a folha fala (planta numa folha de matematica, logotipo, fita, fundo): figura F1 --enfeite. Grafico: titulo, eixos, unidades, cada valor legivel e a conclusao.
Tabela: inteira, em linhas e colunas. Esquema: cada caixa e cada seta ("A leva a B"). Formula: copiar. Foto que ensina: o que aparece, onde, e o que mostra.
Numero que nao da para ler: "ilegivel", nunca chutar. Separe o que se ve do que se conclui. Nao diga quem e a pessoa, a nao ser que a legenda diga."""


def mostra_figuras(b, a):
    """Lista as figuras dos PDFs; com --salvar, grava para a IA olhar."""
    d = endereco(a.doc)[0] if a.doc else None
    if d:
        nome_doc(b, d)
    if a.pagina:
        if not d:
            raise Erro('Diga de qual documento: figuras D3 --pagina 5 --salvar pasta')
        n = b.c.execute('select paginas from pdf where doc=?', (d,)).fetchone()
        if not n:
            raise Erro(f'D{d} nao veio de um PDF.')
        if not 1 <= a.pagina <= n[0]:
            raise Erro(f'O PDF tem {n[0]} paginas.')
        pasta = os.path.abspath(a.salvar or '.')
        os.makedirs(pasta, exist_ok=True)
        alvo = os.path.join(pasta, f'D{d}-pagina{a.pagina}.png')
        t = b.pdf_original(d)
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'x.pdf')
            open(p, 'wb').write(t)
            try:
                pdfs.foto_da_pagina(p, a.pagina, alvo)
            except pdfs.Ruim as e:
                raise Erro(str(e))
        print(
            f'Pagina {a.pagina} inteira em {alvo}\nPara guardar o que ela mostra: figura D{d} --pagina {a.pagina} --descrever "..."'
        )
        return 0
    fs = [
        x
        for x in b.c.execute(
            'select f.id,f.doc,f.sha,f.paginas,larg,alt,parte,tipo,descricao,numero,bruto,area from figura f join doc d on d.id=f.doc where apagado is null and (? is null or f.doc=?) order by f.doc,f.id',
            (d, d),
        ).fetchall()
        if not b.antigo(x[1])
    ]
    conta = Counter(x[7] for x in fs)
    if a.salvar:
        pasta = os.path.abspath(a.salvar)
        os.makedirs(pasta, exist_ok=True)
        for doc in sorted({x[1] for x in fs if x[7] == 'falta'}):
            fo = [x for x in fs if x[1] == doc and x[7] == 'falta' and x[9]]
            if fo:
                with tempfile.TemporaryDirectory() as tmp:
                    p = os.path.join(tmp, 'x.pdf')
                    open(p, 'wb').write(b.pdf_original(doc))
                    l = [
                        (
                            le_varint(x[3])[0][0],
                            json.loads(x[11]),
                            os.path.join(pasta, f'F{x[0]}.png'),
                        )
                        for x in fo
                    ]
                    try:
                        pdfs.fotos(p, l)
                    except pdfs.Ruim as e:
                        raise Erro(f'D{doc}: {e}')
                for x, (pg, _, z) in zip(fo, l):
                    print(f'F{x[0]} em {z} | formula {x[9]} da folha {pg}; no texto saiu: {x[10]}')
            q = {x[2]: x[0] for x in fs if x[1] == doc and x[7] == 'falta' and not x[9]}
            if not q:
                continue
            with tempfile.TemporaryDirectory() as tmp:
                try:
                    feitas = pdfs.figuras(b.pdf_original(doc), tmp, list(q))
                except pdfs.Ruim as e:
                    raise Erro(f'D{doc}: {e}')
                for g, i in q.items():
                    if not feitas.get(g):
                        print(
                            f'F{i}: nao consegui separar esta imagem. Use a pagina inteira: figuras D{doc} --pagina {le_varint(b.c.execute("select paginas from figura where id=?", (i,)).fetchone()[0])[0][0]} --salvar pasta'
                        )
                        continue
                    t = os.path.join(pasta, f'F{i}' + os.path.splitext(feitas[g])[1])
                    os.replace(feitas[g], t) if os.path.splitdrive(tmp)[0] == os.path.splitdrive(
                        pasta
                    )[0] else __import__('shutil').move(feitas[g], t)
                    pg = le_varint(
                        b.c.execute('select paginas from figura where id=?', (i,)).fetchone()[0]
                    )[0][0]
                    print(f'F{i} em {t} | a folha {pg} fala de: {b.assunto_da_folha(doc, pg)}')
        print(
            REGRA_FIGURA
            + '\nVarias de uma vez: figura -   e uma por linha: F1: descricao   ou   F1: enfeite'
        )
        return 0
    nomes = set()
    for i, doc, _, pg, w, h, pt, tp, ds, nu, br, _ in fs:
        if tp in ('minuscula', 'repetida', 'enfeite') or a.faltando and tp != 'falta':
            continue
        if doc not in nomes:
            nomes.add(doc)
            print(f'D{doc} = {nome_doc(b, doc)}')
        print(
            f'F{i} pag. {", ".join(map(str, le_varint(pg)[0][:6]))} '
            + (f'(formula {nu}: {br})' if nu else f'({w}x{h}, {pt:.0%} da pagina)')
            + (f' [descrita por IA] {visivel(ds)}' if ds else ' falta descrever')
        )
    print(
        f'{conta["falta"]} faltam, {conta["descrita"]} descritas, {conta["enfeite"]} enfeites. Deixei de fora {conta["minuscula"]} minusculas e {conta["repetida"]} que se repetem em muitas paginas (logotipo, fundo).'
    )
    for doc, av in b.c.execute(
        'select doc,aviso from pdf where ? is null or doc=?', (d, d)
    ).fetchall():
        x = json.loads(av).get('desenhos')
        if x and not b.antigo(doc):
            print(
                f'D{doc}: ha desenho ou tabela que nao sai como imagem nas folhas {", ".join(map(str, x[:15]))}{"..." if len(x) > 15 else ""}. Para ver a folha inteira: figuras D{doc} --pagina {x[0]} --salvar pasta'
            )
    if conta['falta']:
        print(
            'Para olhar: figuras'
            + (f' D{d}' if d else '')
            + ' --salvar pasta. Para guardar: figura F1 --descrever "..."  ou  figura F1 --enfeite'
        )
    return 0


def muda_figura(b, a):
    c = b.c
    dia = hoje()
    if a.alvo == '-':  # varias de uma vez, uma por linha
        ls = [
            l
            for l in sys.stdin.buffer.read()
            .decode('utf-8', 'replace')
            .replace('\ufeff', '')
            .splitlines()
            if l.strip()
        ]
        xs = [re.fullmatch(r'\s*([fF]\d{1,15})\s*:\s*(.+?)\s*', l) for l in ls]
        if not ls or not all(xs):
            raise Erro('Uma por linha, assim: F1: descricao   ou   F1: enfeite')
        c.execute('begin immediate')
        for m in xs:
            f = enderecos_figura(b, m[1])
            e = norma(m[2]) == 'enfeite'
            if not 1 <= len(m[2]) <= 4000:
                raise Erro(f'{m[1]}: descricao longa demais.')
            c.execute(
                'update figura set tipo=?,descricao=?,dia=? where sha=?',
                ('enfeite' if e else 'descrita', None if e else m[2], dia, f[2]),
            )
        c.execute('commit')
        print(f'{len(xs)} guardadas, marcadas como feitas por IA.')
        return 0
    if a.descrever is not None and not 3 <= len(a.descrever.strip()) <= 4000:
        raise Erro('A descricao precisa ter de 3 a 4000 letras.')
    c.execute('begin immediate')
    if re.fullmatch(r'[dD]\d{1,15}', a.alvo):
        d = endereco(a.alvo)[0]
        n = c.execute('select paginas from pdf where doc=?', (d,)).fetchone()
        if not n or not a.pagina or not 1 <= a.pagina <= n[0] or a.descrever is None:
            raise Erro('Use: figura D3 --pagina 5 --descrever "..."')
        g = f'folha{a.pagina}'
        c.execute('delete from figura where doc=? and sha=?', (d, g))
        i = c.execute(
            "insert into figura(doc,sha,paginas,larg,alt,parte,tipo,descricao,dia) values(?,?,?,0,0,1,'descrita',?,?)",
            (d, g, varint([a.pagina]), a.descrever.strip(), dia),
        ).lastrowid
    else:
        x = enderecos_figura(b, a.alvo)
        i = x[0]
        if a.descrever is None and not a.enfeite:
            c.execute('rollback')
            print(
                f'F{i} de D{x[1]}, pag. {", ".join(map(str, le_varint(x[3])[0]))}: {x[7]}. {visivel(x[8] or "")}'
            )
            return 0
        c.execute(
            'update figura set tipo=?,descricao=?,dia=? where sha=?',
            (
                'enfeite' if a.enfeite else 'descrita',
                None if a.enfeite else a.descrever.strip(),
                dia,
                x[2],
            ),
        )
    c.execute('commit')
    print(
        f'F{i}: '
        + (
            'marcada como enfeite.'
            if a.enfeite
            else 'descricao guardada, marcada como feita por IA.'
        )
    )
    return 0


def acha_figuras(b, q, g, d1):
    """Figuras cuja descricao tem as palavras da busca: todas, ou pelo menos metade e duas."""
    ps = {
        grafia(p)[:5]
        for w in RE_PAL.findall(q)
        for p in partes_da_palavra(w)
        if len(p) > 2 and p not in COMUNS
    }
    r = []
    for i, d, pg, t, fo in b.c.execute(
        "select f.id,f.doc,f.paginas,descricao,numero from figura f join doc d on d.id=f.doc where tipo='descrita' and apagado is null and (? is null or galho=?) and (? is null or f.doc=?)",
        (g, g, d1, d1),
    ).fetchall():
        n = len(ps & {grafia(p)[:5] for p in palavras(t)})
        if n and (n == len(ps) or n >= 2 and n * 2 >= len(ps)) and not b.antigo(d):
            r.append((-n, i, d, le_varint(pg)[0], t, bool(fo)))
    return sorted(r)[:2]


def visivel(s):
    """Caractere de controle dentro de um texto guardado poderia mudar a cor ou limpar a tela: mostra um sinal no lugar."""
    return re.sub(r'[\x00-\x08\x0b-\x1f\x7f-\x9f]', '\ufffd', s.replace('\ufeff', ''))


def miolo(t, q, letras=MIOLO):
    """Corta o trecho em volta do ponto com mais palavras diferentes da busca."""
    if len(t) <= letras * 1.2:
        return t
    ps = {norma(x)[:5] for w in RE_PAL.findall(q) for x in w.split('_') if x}
    oc = [(m.start(), n) for m in RE_PAL.finditer(t) if (n := norma(m[0])[:5]) in ps]
    if not oc:
        return t[:letras] + '...'
    _, a, z = max(
        (
            len({n for i, n in oc if s <= i < s + letras * 0.8}),
            -s,
            max(i for i, n in oc if s <= i < s + letras * 0.8),
        )
        for s, _ in oc
    )
    a = max(0, -a - max(20, (letras - (z + a)) // 2))
    z = min(len(t), a + letras)
    while a > 0 and not t[a - 1].isspace():
        a += 1
    while z < len(t) and not t[z].isspace():
        z -= 1
    return ('...' if a else '') + t[a:z].strip() + ('...' if z < len(t) else '')


def tam(n):
    return f'{n / 1024:.0f} KB' if n < 10 << 20 else f'{n / (1 << 20):.1f} MB'


def mostra_busca(b, a, q, pergunta, vis):
    """Uma busca na tela. vis: o que ja apareceu neste comando (nome de documento e trecho nao se repetem)."""
    c = b.c
    k = b.codigos()
    g = b.galho(a.galho) if a.galho else None
    d1 = endereco(a.doc)[0] if a.doc else None
    b.pulados = 0
    if d1:
        nome_doc(b, d1)
    if a.frase:
        q = (
            '"' + q.replace('"', ' ') + '"'
        )  # o PowerShell come as aspas de dentro; por isso existe --frase
    if a.com_codigos:
        q = ' '.join(f'"{k.mapa[x]}"' if x in k.mapa else x for x in q.split())
    if a.qualquer:
        r, ab, ca = b.procurar(q, a.n, g, doc=d1)
        junto = True
    elif a.todas:
        r, ab, ca = b.buscar(q, a.n, galho=g, doc=d1)
        junto = True
    else:
        r, ab, ca, junto = b.achar(q, a.n, g, d1)
    if not a.qualquer and not a.todas:
        for o, usei, os_ in b.trocas:
            print(
                f'Nao ha "{visivel(o)}" aqui. Procurei por {visivel(usei)}.'
                + (f' Parecidas: {", ".join(os_)}.' if os_ else '')
            )
        for o, os_ in b.sugere:
            print(
                f'Nao ha "{visivel(o)}" aqui. Parecidas: {", ".join(os_)}. Nao troquei: pode ser um nome ou outra palavra. Se for uma delas, busque por ela.'
            )
    if r and not junto:
        print('Nada com tudo isso junto. Parecidos, os de palavras mais raras primeiro:')
    pq = palavras(q)
    et = (
        [
            x
            for x in c.execute(
                'select n.id,titulo,resumo,doc,l1,l2 from no n join doc d on d.id=doc where apagado is null and (? is null or galho=?) and (? is null or doc=?)',
                (g, g, d1, d1),
            )
            if pq and pq <= palavras(x[1] + ' ' + x[2])
        ]
        if not a.qualquer
        else []
    )
    et.sort(key=lambda x: b.antigo(x[3]))
    if et and not a.com_codigos:
        print('ETIQUETAS:')
        [
            print(
                ('(ANTIGA, o texto ja mudou) ' if b.antigo(d) else '')
                + f'N{n} {t}: {rs} -> D{d}'
                + (f':{x}-{y}' if x else '')
            )
            for n, t, rs, d, x, y in et[:3]
        ]
        print('TRECHOS:')
    fg = acha_figuras(b, q, g, d1) if not a.com_codigos else []
    for _, i, d, pg, t, fo in fg:
        print(
            f'[{"FORMULA" if fo else "FIGURA"} F{i}, D{d} pag. {pg[0]}, {"LaTeX feito" if fo else "descrita"} por IA] {visivel(miolo(t, q, 500))}'
        )
    if not r:
        print('Nenhum trecho encontrado.')
    ss = [visivel(x[3].encode('utf-8', 'replace').decode()) for x in r]
    if a.com_codigos:
        ss = [k.seguro(t)[0] for t in ss]
        print('CODIGOS:', k.legenda('\n'.join(ss)) or 'nenhum apareceu')
    for x, t in zip(r, ss):
        d = x[1]
        faixa = f'{x.linha}@{x.coluna}' if x.coluna else f'{x.l1}-{x.l2}'
        t2 = (
            f' (tambem em {", ".join(f"D{i}" for i in x.tambem[:5])}{" e outros" if len(x.tambem) > 5 else ""})'
            if x.tambem
            else ''
        )
        o = b.origem(d, x.linha)
        o = f'({o}) ' if o else ''
        f = b.falta(x, pergunta or q)[:3]
        f = f' [aqui nao aparece: {", ".join(f)}]' if f else ''
        if a.inteiro:
            print(f'D{d}:{faixa} {nome_doc(b, d)} {o}{t2}{f}\n   {t}')
            continue
        if d not in vis['nomes']:
            vis['nomes'][d] = re.sub(r'^(\[.*?\] )?.*[\\/]', lambda m: m[1] or '', nome_doc(b, d))
            print(f'D{d} = {vis["nomes"][d]}')  # o nome aparece uma vez so
        if any(d == y and abs(x.linha - z) < 6 for y, z in vis['ja']):
            print(f'D{d}:{faixa} (ja mostrado acima){f}')
            continue
        vis['ja'].append((d, x.linha))
        e = c.execute(
            'select id,titulo,resumo from no where doc=? and l1<=? and l2>=? order by l2-l1 limit 1',
            (d, x[2], x[2]),
        ).fetchone()
        m = miolo(t, q)
        fim = m.rfind('[formula ')
        if fim >= 0 and ']' not in m[fim:]:
            m = m[:fim].rstrip() + '...'  # nunca mostra meia marca de formula
        if not x.coluna:
            faixa = '{}-{}'.format(*linhas_do_miolo(b, x, m))
        print(
            f'D{d}:{faixa} {o}'
            + (f'[N{e[0]} {e[1]}] ' if e else '')
            + visivel(com_formulas(b, d, m))
            + t2
            + f
        )
    if r and r[0][5] < 0.25:
        print(
            f'(ATENCAO: o melhor trecho cobre so {r[0][5]:.0%} da busca; a resposta pode nao estar no banco)'
        )
    if r and not a.inteiro and not vis.get('dica'):
        vis['dica'] = 1
        print(
            '(as linhas sao as do pedaco mostrado: pode citar. Para ler em volta: abrir D..:40-80 D..:95-120 --numerar. Confira se o trecho fala da mesma pessoa e do mesmo assunto da pergunta)'
        )
    dica = [x for x in q.split() if x in k.mapa] if not a.com_codigos else []
    if dica:
        print(
            f'(busquei "{dica[0]}" ao pe da letra; para buscar {k.mapa[dica[0]]}, use --com-codigos)'
        )
    if b.pulados:
        print(
            f'(ATENCAO: nao olhei {b.pulados} blocos do arquivo apertado, porque demoram para abrir. Use --todas com menos palavras, ou esquentar)'
        )
    if ca > ab and junto and not a.qualquer:
        print(
            f'(ha mais: olhei {ab} de {ca} blocos com essas palavras; acrescente uma palavra ou use -n maior)'
        )
    return bool(r or et or fg)


def main(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument('banco')
    s = p.add_subparsers(dest='cmd', required=True)
    x = s.add_parser('guardar')
    x.add_argument('caminhos', nargs='+')
    x.add_argument('--com-codigos', action='store_true')
    x.add_argument('--com-original', action='store_true')
    x.add_argument('--galho')
    x = s.add_parser('figuras')
    x.add_argument('doc', nargs='?')
    x.add_argument('--faltando', action='store_true')
    x.add_argument('--salvar')
    x.add_argument('--pagina', type=int)
    x = s.add_parser('figura')
    x.add_argument('alvo')
    x.add_argument('--descrever')
    x.add_argument('--enfeite', action='store_true')
    x.add_argument('--pagina', type=int)
    x = s.add_parser('buscar')
    x.add_argument('consulta', nargs='+')
    x.add_argument('-n', type=int, default=5)
    x.add_argument('--inteiro', action='store_true')
    x.add_argument('--todas', action='store_true')
    x.add_argument('--frase', action='store_true')
    x.add_argument('--qualquer', action='store_true')
    x.add_argument('--pergunta')
    x.add_argument('--doc')
    x.add_argument('--lista', action='store_true', help=argparse.SUPPRESS)
    x.add_argument('--com-codigos', action='store_true')
    x.add_argument('--galho')
    x = s.add_parser('abrir')
    x.add_argument('enderecos', nargs='+')
    x.add_argument('--numerar', action='store_true')
    x.add_argument('--para')
    x.add_argument('--com-codigos', action='store_true')
    x.add_argument('--como-entrou', action='store_true')
    x = s.add_parser('mapa')
    x.add_argument('alvo', nargs='*')
    x.add_argument('--desenho', action='store_true')
    x = s.add_parser('resumir')
    [x.add_argument('--' + k, required=True) for k in ('titulo', 'resumo', 'aponta')]
    x.add_argument('--liga', action='append', default=[])
    x.add_argument('--como', action='append', default=[])
    x.add_argument('--troca')
    x = s.add_parser('ligar')
    x.add_argument('de')
    x.add_argument('para')
    x.add_argument('--como', default='')
    x = s.add_parser('encurtar')
    x.add_argument('doc')
    x.add_argument('--de', required=True)
    x.add_argument('--lingua', choices=['pt', 'en'], default='pt')
    x = s.add_parser('curta')
    x.add_argument('doc', nargs='?')
    x.add_argument('--lingua', choices=['pt', 'en'])
    x.add_argument('--sem-legenda', action='store_true')
    x = s.add_parser('codigo')
    x.add_argument('acao', choices=['criar', 'trocar', 'remover', 'listar'])
    x.add_argument('codigo', nargs='?')
    x.add_argument('significado', nargs='?')
    x.add_argument('--versao', type=int)
    x = s.add_parser('traduzir')
    x.add_argument('sentido', choices=['ida', 'volta'])
    x.add_argument('arquivo')
    x.add_argument('--versao', type=int)
    x.add_argument('--para')
    x = s.add_parser('painel')
    x.add_argument('--porta', type=int, default=0)
    x.add_argument('--sem-abrir', action='store_true')
    s.add_parser('compactar')
    s.add_parser('atualizar')
    x = s.add_parser('sumario')
    x.add_argument('doc')
    x = s.add_parser('esfriar')
    x.add_argument('--galho')
    x.add_argument('--apertado', action='store_true')
    x = s.add_parser('esquentar')
    x.add_argument('--galho')
    x = s.add_parser('arrumar')
    x.add_argument('--dias', type=int, default=DIAS_FRIO)
    s.add_parser('temperatura')
    x = s.add_parser('galho')
    x.add_argument('acao', choices=['mover', 'renomear'])
    x.add_argument('de')
    x.add_argument('para')
    x = s.add_parser('etiquetas')
    x.add_argument('acao', choices=['faltam', 'proxima', 'pular', 'refazer', 'regra'])
    x.add_argument('doc', nargs='?')
    x.add_argument('--galho')
    x = s.add_parser('listar')
    x.add_argument('--galho')
    x.add_argument('--apagados', action='store_true')
    x = s.add_parser('apagar')
    x.add_argument('alvo')
    x = s.add_parser('recuperar')
    x.add_argument('alvo')
    x = s.add_parser('substituir')
    x.add_argument('velho')
    x.add_argument('novo')
    x = s.add_parser('desligar')
    x.add_argument('de')
    x.add_argument('para')
    s.add_parser('limpar')
    for k in ('galhos', 'conferir'):
        s.add_parser(k)
    a = p.parse_args(argv)
    b = None
    try:
        if a.cmd == 'atualizar':
            x = os.path.getsize(a.banco) if os.path.exists(a.banco) else 0
            k = atualizar(a.banco)
            print(
                f'Pronto: tudo foi relido e voltou identico. {tam(x)} -> {tam(os.path.getsize(a.banco))}. O arquivo antigo ficou em {k}'
                if k
                else 'Este banco ja esta no formato atual.'
            )
            return 0
        b = Banco(
            a.banco, a.cmd in ('guardar', 'painel') or a.cmd == 'codigo' and a.acao == 'criar'
        )
        c = b.c
        if a.cmd == 'guardar':
            r = guarda_caminhos(b, a.caminhos, a.com_codigos, a.galho, a.com_original)
            if (b.meta('arrumado') or 0) < hoje() - 7:
                b.arrumar(limite=ARRUMA_POR_VEZ)
            tot = c.execute('select coalesce(sum(tam),0) from doc').fetchone()[0]
            disco = os.path.getsize(a.banco)
            print(
                f"{r['novos']} novos, {r['versoes']} versoes novas, {r['iguais']} ja estavam iguais. Banco: {tam(tot)} de original em {tam(disco)}"
                + (f' ({tot / disco:.2f}x menor)' if tot > disco else '')
            )
            if r['mudaram']:
                print(f"{r['mudaram']} documentos passaram para o galho {a.galho}.")
            if sum(r['etiquetas']):
                print(
                    f"{sum(r['etiquetas'])} etiquetas precisam ser refeitas, porque o trecho mudou. Veja: etiquetas refazer"
                )
            if r['sem_busca']:
                print(
                    f"Guardados, mas sem busca por dentro (nao sao texto): {len(r['sem_busca'])}, ex.: {r['sem_busca'][0]}"
                    + (
                        '. Texto dentro de imagem ainda nao e lido'
                        if any(
                            x.lower().endswith(
                                ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff', '.gif')
                            )
                            for x in r['sem_busca']
                        )
                        else ''
                    )
                )
            if r.get('digitados'):
                print(
                    f"{r['digitados']} arquivo(s) misturavam codigo e palavra inteira: guardei tambem a copia exata do que foi digitado."
                )
            if r['pdfs']:
                print(
                    f"{len(r['pdfs'])} PDF: guardei so o texto; figuras e aparencia ficam no PDF original, que nao foi tocado."
                    + (' O PDF identico tambem foi guardado.' if a.com_original else '')
                )
            for n, q in r['pdfs'].items():
                lista = lambda v: ', '.join(map(str, v[:12])) + ('...' if len(v) > 12 else '')
                if q['ruins']:
                    print(f"AVISO: {n}: nao consegui ler as folhas {lista(q['ruins'])}")
                v = [x for x in q['vazias'] if x not in q['ruins']]
                if v:
                    print(
                        f"AVISO: {n}: {len(v)} de {q['paginas']} folhas quase sem texto (podem ser foto ou capa): {lista(v)}"
                    )
                k = [x for x in q['figuras'] if 'bruto' in x]
                if k:
                    print(
                        f"FORMULAS: {n}: {len(k)} se estragam ao virar texto. Estao marcadas como \"conferir\" e esperam uma IA escrever em LaTeX: figuras --faltando"
                    )
                if q['tirados']:
                    print(
                        f"AVISO: {n}: este cabecalho se repetia em muitas folhas e ficou so uma vez: {visivel(q['tirados'][0])}"
                    )
                if q['estranhos'] > 0.01:
                    print(
                        f"AVISO: {n}: o texto saiu com muitos sinais trocados. Confira antes de confiar"
                    )
            if r['pdfs'] and (
                k := c.execute(
                    "select count(*) from figura f join doc d on d.id=f.doc where tipo='falta' and apagado is null"
                ).fetchone()[0]
            ):
                print(f'{k} figuras ou formulas de PDF sem descricao. Veja: figuras --faltando')
            for f in r['fotos']:
                print(
                    'NAO GUARDADO:',
                    f'{f}: e foto de pagina, quase nao saiu texto. Ainda nao sei ler texto de foto.',
                )
            for f in b.avisos:
                print('AVISO:', f)
            for f in r['falhas']:
                print('NAO GUARDADO:', f.encode('utf-8', 'replace').decode())
            return 1 if r['falhas'] or r['fotos'] else 0
        if a.cmd == 'buscar':
            q = ' '.join(a.consulta)
            ps = [(q, a.pergunta or '')]
            if q == '-':  # varias perguntas de uma vez: uma por linha, "palavras | pergunta"
                ps = [
                    tuple(y.strip() for y in (l + '|').split('|')[:2])
                    for l in sys.stdin.buffer.read()
                    .decode('utf-8', 'replace')
                    .replace('\ufeff', '')
                    .splitlines()
                    if l.strip()
                ]
                if not ps:
                    raise Erro('Escreva uma busca por linha: palavras | pergunta')
            vis = {'nomes': {}, 'ja': []}
            ok = 0
            for k, (q, per) in enumerate(ps, 1):
                if len(ps) > 1:
                    print(f'== {k}. {per or q}')
                ok |= mostra_busca(b, a, q, per, vis)
            return 0 if ok else 1
        if a.cmd == 'abrir' and (
            len(a.enderecos) > 1 or a.numerar
        ):  # varios pedacos de uma vez, com o numero de cada linha
            if a.para or a.com_codigos or a.como_entrou:
                raise Erro('Com varios enderecos ou --numerar, use so as linhas.')
            for e in a.enderecos:
                d, l1, l2 = endereco(e)
                L = b.legivel(d).split(b'\n')
                L = L[:-1] if not L[-1] else L
                l1 = l1 or 1
                if l1 > len(L):
                    raise Erro(f'D{d} so tem {len(L)} linhas.')
                if len(a.enderecos) > 1:
                    print(f'== {e} {b.origem(d, l1)}'.rstrip())
                for i, l in enumerate(L[l1 - 1 : l2 or len(L)], l1):
                    print(
                        f'{i}| {visivel(com_formulas(b, d, l.decode("utf-8", "replace").rstrip()))}'
                    )
                b.marca_uso(b.blocos_das_linhas(d, l1, l2 or len(L)))
            return 0
        if a.cmd == 'abrir':
            a.endereco = a.enderecos[0]
            col = re.fullmatch(r'([dD]\d+:\d+)@(\d{1,15})', a.endereco)
            d, l1, l2 = endereco(col[1] if col else a.endereco)
            t = b.legivel(d) if l1 else b.original(d)
            if l1:
                L = t.split(b'\n')
                L = [q + b'\n' for q in L[:-1]] + ([L[-1]] if L[-1] else [])
                if l1 > len(L):
                    raise Erro(f'D{d} so tem {len(L)} linhas.')
                t = b''.join(L[l1 - 1 : l2])
                if col:  # linha gigante: so o pedaco em volta da letra pedida
                    t = t.decode('utf-8', 'surrogateescape')
                    k = int(col[2]) - 1
                    if k >= len(t):
                        raise Erro(f'A linha {l1} so tem {len(t)} letras.')
                    t = (t[max(0, k - 500) : k + 1000].rstrip('\r\n') + '\n').encode(
                        'utf-8', 'surrogateescape'
                    )
            if a.como_entrou:
                v, e = c.execute('select versao,entrada from doc where id=?', (d,)).fetchone()
                if v is None or l1:
                    raise Erro(
                        'Este documento nao entrou com codigos.'
                        if v is None
                        else '--como-entrou vale para o documento inteiro.'
                    )
                t = b.codigos(v).encurta(t.decode()).encode()
                if hashlib.sha256(t).digest() != e:
                    raise Erro(
                        'Este arquivo misturava codigo e palavra. A copia exata esta em outro documento, "(como foi digitado)". Veja listar.'
                    )
            elif a.com_codigos:
                try:
                    x = b.legivel(d).decode() if not l1 else t.decode()
                except UnicodeDecodeError:
                    raise Erro('So da para usar codigos em texto.')
                k = b.codigos()
                x, _ = k.seguro(x)
                t = f'CODIGOS (versao {b.versao()}): {k.legenda(x) or "nenhum apareceu"}\n{x}'.encode()
            escreve(t, a.para)
            b.marca_uso(b.blocos_do_doc(d) if not l1 else b.blocos_das_linhas(d, l1, l2))
        if a.cmd == 'figuras':
            return mostra_figuras(b, a)
        if a.cmd == 'figura':
            return muda_figura(b, a)
        if a.cmd == 'sumario':
            d = endereco(a.doc)[0]
            print(f'D{d} {nome_doc(b, d)}. Para abrir: abrir D{d}:linhas')
            u = b.curta(d, 'sumario')
            if u:
                print(visivel(u[1]))
            else:
                [
                    print(f'{x}-{z} ' + visivel(t + (': ' if t and w else '') + ', '.join(w)))
                    for x, z, _, t, w in sumario(b, d)
                ]
        if a.cmd == 'mapa':
            mostra_mapa(b, ' '.join(a.alvo), a.desenho)
        if a.cmd in ('resumir', 'ligar'):
            c.execute('begin immediate')
            if a.cmd == 'resumir':
                if len(a.resumo) > 500:
                    raise Erro(
                        'Resumo longo demais (maximo 500 letras). O detalhe fica no original.'
                    )
                d, l1, l2 = endereco(a.aponta)
                o = b.legivel(d)
                n = linhas(o)
                if not l1:
                    raise Erro(
                        f'A etiqueta precisa apontar para as linhas do original, por exemplo D{d}:1-20.'
                    )
                if l2 and l2 > n:
                    raise Erro(f'D{d} so tem {n} linhas.')
                v = (a.titulo, a.resumo, d, l1, l2)
                if a.troca:
                    i = numero_no(b, a.troca)
                    c.execute('update no set titulo=?,resumo=?,doc=?,l1=?,l2=? where id=?', (*v, i))
                else:
                    i = c.execute(
                        'insert into no(titulo,resumo,doc,l1,l2) values(?,?,?,?,?)', v
                    ).lastrowid
                if len(a.como) not in (0, 1, len(a.liga)):
                    raise Erro('Use um --como para cada --liga.')
                for q, li in enumerate(a.liga):
                    c.execute(
                        'insert or replace into liga values(?,?,?)',
                        (
                            numero_no(b, li),
                            i,
                            a.como[q] if len(a.como) == len(a.liga) else (a.como or [''])[0],
                        ),
                    )
                x = numeros(a.titulo + ' ' + a.resumo) - numeros(
                    b'\n'.join(o.split(b'\n')[l1 - 1 : l2]).decode('utf-8', 'replace')
                )
                if x:
                    print(
                        'ATENCAO: numeros da etiqueta que nao estao no trecho apontado: '
                        + ', '.join(sorted(x))
                    )
                print(f'N{i} criado' if not a.troca else f'N{i} trocado')
            else:
                c.execute(
                    'insert or replace into liga values(?,?,?)',
                    (numero_no(b, a.de), numero_no(b, a.para), a.como),
                )
                print('ligado')
            c.execute('commit')
        if a.cmd == 'curta':
            if not a.doc:
                print(REGRAS + '\n' + LEGENDA['pt'] + '\n\n' + LEGENDA['en'])
                return 0
            d, l1, _ = endereco(a.doc)
            nome = nome_doc(b, d)
            r = b.curta(d, a.lingua)
            if not r:
                raise Erro(
                    f'D{d} ainda nao tem versao curta' + (f' em {a.lingua}.' if a.lingua else '.')
                )
            print(
                f'{"" if a.sem_legenda else LEGENDA[r[0]] + chr(10)}ORIGINAL: D{d} {nome}. Para conferir a parte @a-b: abrir D{d}:a-b'
            )
            [
                print('ATENCAO:', x)
                for x in confere_numeros(b.legivel(d).decode('utf-8', 'replace'), r[1])
            ]
            print('\n' + r[1])
        if a.cmd == 'encurtar':
            d, l1, _ = endereco(a.doc)
            o = b.legivel(d)
            t = le_arquivo(a.de).decode('utf-8').replace('\r\n', '\n')
            e = ponteiros_ruins(t, linhas(o))
            if e:
                raise Erro('; '.join(e))
            c.execute('begin immediate')
            b.grava_curta(d, a.lingua, t.encode())
            c.execute('commit')
            print(
                f'Versao curta de D{d} guardada ({a.lingua}): {len(o)} -> {len(t.encode())} bytes. O original continua la.'
            )
            [print('ATENCAO:', x) for x in confere_numeros(o.decode('utf-8', 'replace'), t)]
        if a.cmd == 'codigo':
            if a.acao == 'listar':
                v = b.versao() if a.versao is None else a.versao
                k = b.codigos(v).mapa
                print(f'Versao {v}: {len(k)} codigos')
                [print(f'{x} = {y}') for x, y in k.items()]
            else:
                if not a.codigo or a.acao != 'remover' and not a.significado:
                    raise Erro('Faltou o codigo ou o significado.')
                v = b.muda_codigo(a.acao, a.codigo, a.significado)
                print(f'Pronto. Dicionario na versao {v}. Os textos guardados nao mudaram.')
        if a.cmd == 'traduzir':
            t = sys.stdin.buffer.read() if a.arquivo == '-' else le_arquivo(a.arquivo)
            k = b.codigos(a.versao)
            try:
                x = t.decode()
            except UnicodeDecodeError:
                raise Erro('So da para traduzir texto UTF-8.')
            escreve((k.seguro(x)[0] if a.sentido == 'ida' else k.expande(x)).encode(), a.para)
        if a.cmd == 'painel':
            b.fecha()
            b = None
            import painel

            painel.abre(os.path.abspath(a.banco), a.porta, not a.sem_abrir)
        if a.cmd == 'listar':
            g = b.galho(a.galho) if a.galho else None
            for d, n in c.execute(
                'select id,tam from doc where (apagado is not null)=? and (? is null or galho=?) order by id',
                (a.apagados, g, g),
            ).fetchall():
                p = c.execute('select paginas from pdf where doc=?', (d,)).fetchone()
                print(
                    f'D{d} {nome_doc(b, d)} ({tam(n)}'
                    + (f', texto de um PDF de {p[0]} folhas' if p else '')
                    + ')'
                )
        if a.cmd in ('apagar', 'recuperar', 'substituir', 'desligar'):
            c.execute('begin immediate')
            if a.cmd == 'desligar':
                if not c.execute(
                    'delete from liga where de=? and para=?',
                    (numero_no(b, a.de), numero_no(b, a.para)),
                ).rowcount:
                    raise Erro('Essas etiquetas nao estao ligadas nesse sentido.')
                msg = 'Ligacao desfeita.'
            elif a.cmd == 'apagar' and a.alvo[:1] in 'nN':
                i = numero_no(b, a.alvo)
                c.execute('delete from no where id=?', (i,))
                c.execute('delete from liga where de=? or para=?', (i, i))
                msg = f'Etiqueta N{i} apagada. O original continua la.'
            elif a.cmd == 'substituir':
                v, n = endereco(a.velho)[0], endereco(a.novo)[0]
                nome_doc(b, v)
                nome_doc(b, n)
                k = n
                while k and k != v:
                    k = c.execute('select por from doc where id=?', (k,)).fetchone()[0]
                if k:
                    raise Erro('Isso faria um documento substituir a si mesmo.')
                c.execute('update doc set por=? where id=?', (n, v))
                msg = f'D{v} agora aparece como substituido por D{n}, e depois dele na busca.'
            else:
                d = endereco(a.alvo)[0]
                nome = nome_doc(b, d)
                q = b.irmaos(d)
                c.executemany(
                    'update doc set apagado=? where id=?',
                    [(int(time.time()) if a.cmd == 'apagar' else None, i) for i in q],
                )
                q = len(q)
                msg = f'{nome}: ' + (
                    f'saiu da busca ({q} versao(oes)), mas ainda esta no disco. Para voltar: recuperar D{d}. Para tirar de vez: limpar'
                    if a.cmd == 'apagar'
                    else 'voltou.'
                )
            c.execute('commit')
            print(msg)
        if a.cmd == 'limpar':
            q = c.execute('select count(*) from doc where apagado is not null').fetchone()[0]
            if not q:
                print('Nada marcado para apagar.')
                return 0
            x, y = b.compactar(True)
            print(
                f'{q} documento(s) tirados de vez deste arquivo; o resto foi conferido e volta identico. {tam(x)} -> {tam(y)}. Copias antigas do banco ainda tem esses textos.'
            )
        if a.cmd == 'galhos':
            for i, n, d in c.execute('select id,nome,dic from galho order by id').fetchall():
                q, t = c.execute(
                    'select count(*),coalesce(sum(tam),0) from doc where galho=? and apagado is null',
                    (i,),
                ).fetchone()
                z = c.execute(
                    'select coalesce(sum(length(z)),0) from bloco where galho=?', (i,)
                ).fetchone()[0]
                print(
                    f'{n}: {q} documentos, {tam(t)} de original em {tam(z)} (sem contar busca e dicionario), dicionario {"proprio" if d else "do tronco"}'
                )
        if a.cmd == 'galho':
            c.execute('begin immediate')
            if a.acao == 'renomear':
                g = b.galho(a.de)
                nome = ' '.join(a.para.split())
                if not nome or any(
                    norma(n) == norma(nome) and i != g
                    for i, n in c.execute('select id,nome from galho')
                ):
                    raise Erro('Nome vazio ou ja usado por outro galho.')
                c.execute('update galho set nome=? where id=?', (nome, g))
            else:
                d, _, _ = endereco(a.de)
                nome_doc(b, d)
                g = b.galho(a.para, True)
                c.executemany('update doc set galho=? where id=?', [(g, i) for i in b.irmaos(d)])
            c.execute('commit')
            print('Pronto.')
        if a.cmd == 'etiquetas':
            return mostra_etiquetas(b, a)
        if a.cmd == 'conferir':
            r = b.conferir()
            print(
                '\n'.join('PROBLEMA ' + q for q in r)
                or f"Tudo certo: {c.execute('select count(*) from doc').fetchone()[0]} documentos voltam identicos e a busca bate."
                + (
                    ' Nos PDFs, o que volta identico e o texto tirado deles, nao a aparencia.'
                    if c.execute('select 1 from pdf').fetchone()
                    else ''
                )
            )
            return 1 if r else 0
        if a.cmd == 'compactar':
            x, y = b.compactar()
            print(f'{tam(x)} -> {tam(y)}')
        if a.cmd in ('esfriar', 'esquentar', 'arrumar'):
            x = os.path.getsize(a.banco)
            ids = (
                [i for (i,) in c.execute('select id from bloco where galho=?', (b.galho(a.galho),))]
                if a.cmd != 'arrumar' and a.galho
                else None
            )
            m = (
                f'{b.esfriar(ids, "apertado" if a.apertado else "forte")} blocos esfriaram'
                if a.cmd == 'esfriar'
                else f'{b.esquentar(ids)} blocos esquentaram'
                if a.cmd == 'esquentar'
                else '{} blocos esquentaram e {} esfriaram'.format(*b.arrumar(a.dias))
            )
            print(
                f'{m}. {tam(x)} -> {tam(os.path.getsize(a.banco))}. A busca e o mapa continuam rapidos de achar.'
            )
        if a.cmd == 'temperatura':
            for g, nome in c.execute('select id,nome from galho order by id').fetchall():
                q, f, p = c.execute(
                    'select coalesce(sum(z is not null and metodo<>10),0),coalesce(sum(z is null),0),coalesce(sum(metodo=10 and z is not null),0) from bloco where galho=?',
                    (g,),
                ).fetchone()
                print(
                    f'{nome}: {q} blocos quentes, {f} frios'
                    + (f', {p} que ja vem apertados (foto, video, zip)' if p else '')
                )
        return 0
    except (Erro, OSError, UnicodeError, sqlite3.DatabaseError) as e:
        print(f'ERRO: {OCUPADO if "locked" in str(e) else e}', file=sys.stderr)
        return 2
    finally:
        if b:
            b.fecha()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    sys.exit(main())
