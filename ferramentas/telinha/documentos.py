"""Tira o texto de documentos, só com a biblioteca padrão: docx, odt, xlsx, pptx, epub, csv, rtf, txt.
le(caminho) -> texto. Tem limite contra "bomba de zip" e não aceita entidade de XML."""

import codecs
import csv
import io
import posixpath
import re
import zipfile
import zlib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from xml.parsers import expat

MAX_ARQ, MAX_TOTAL, MAX_PARTE, MAX_PARTES, MAX_TEXTO = (
    50 * 10**6,
    100 * 10**6,
    30 * 10**6,
    5000,
    2 * 10**6,
)
CORTADO = '[o texto foi cortado: era grande demais]'
GRANDE = 'Esse arquivo abre grande demais (pode ser uma armadilha). Não li.'


class Sai(list):
    """Junta o texto e para quando passa do limite."""

    n = 0

    def poe(s, t):
        if s.n < MAX_TEXTO:
            s.append(t[: MAX_TEXTO - s.n])
            s.n += len(t)

    def texto(s):
        t = re.sub(r'\n{3,}', '\n\n', ''.join(s)).strip()
        return t + ('\n\n' + CORTADO if s.n >= MAX_TEXTO else '')


class Zip:
    """Zip com conta do que já foi aberto: vale o tamanho de verdade, não o que o arquivo diz."""

    def __init__(s, f):
        s.z = zipfile.ZipFile(f)
        s.lidos = 0
        L = s.z.infolist()
        if len(L) > MAX_PARTES:
            raise ValueError(GRANDE)
        s.nomes = {i.filename: i for i in L}

    def le(s, nome):
        if nome not in s.nomes:
            raise ValueError(
                'Falta um pedaço dentro do documento: ele está quebrado ou não é desse tipo.'
            )
        lim = min(MAX_PARTE, MAX_TOTAL - s.lidos)
        if s.nomes[nome].file_size > lim:
            raise ValueError(GRANDE)
        with s.z.open(nome) as a:
            b = a.read(lim + 1)
        if len(b) > lim:
            raise ValueError(GRANDE)
        s.lidos += len(b)
        return b


def xml(b, abre=None, fecha=None, letras=None):
    """Lê XML passo a passo (sem árvore, sem recursão). Nomes sem o prefixo."""

    def nao(*a):
        raise ValueError('Esse documento traz comandos de XML que não aceito.')

    p = expat.ParserCreate(namespace_separator='}')
    p.EntityDeclHandler = nao
    p.UnparsedEntityDeclHandler = nao
    p.ExternalEntityRefHandler = nao
    curto = lambda n: n.rsplit('}', 1)[-1]
    if abre:
        p.StartElementHandler = lambda n, a: abre(curto(n), {curto(k): v for k, v in a.items()})
    if fecha:
        p.EndElementHandler = lambda n: fecha(curto(n))
    if letras:
        p.CharacterDataHandler = letras
    p.Parse(b, True)


def _paragrafos(b, o, dentro, fim=('p',)):
    """docx e pptx: o texto fica em <t>; </p> quebra a linha."""
    on = [0]

    def abre(n, a):
        if n == dentro:
            on[0] += 1
        elif n == 'tab':
            o.poe('\t')
        elif n in ('br', 'cr'):
            o.poe('\n')

    def fecha(n):
        if n == dentro:
            on[0] -= 1
        elif n in fim:
            o.poe('\n')

    xml(b, abre, fecha, lambda t: on[0] and o.poe(t))


def docx(z, o):
    for n in [
        'word/document.xml',
        *sorted(x for x in z.nomes if re.fullmatch(r'word/(footnotes|endnotes)\.xml', x)),
    ]:
        _paragrafos(z.le(n), o, 't')


def pptx(z, o):
    for i, n in enumerate(
        sorted(
            (x for x in z.nomes if re.fullmatch(r'ppt/slides/slide\d+\.xml', x)),
            key=lambda x: int(re.findall(r'\d+', x)[-1]),
        ),
        1,
    ):
        o.poe(f'\n\n## Slide {i}\n')
        _paragrafos(z.le(n), o, 't')


def odt(z, o):
    on = [0, 0]  # dentro do corpo, dentro de parágrafo

    def abre(n, a):
        if n == 'body':
            on[0] += 1
        elif n in ('p', 'h'):
            on[1] += 1
        elif n == 's':
            o.poe(' ' * min(int(a.get('c', 1)), 100))
        elif n == 'tab':
            o.poe('\t')
        elif n == 'line-break':
            o.poe('\n')

    def fecha(n):
        if n == 'body':
            on[0] -= 1
        elif n in ('p', 'h'):
            on[1] -= 1
            o.poe('\n')

    xml(z.le('content.xml'), abre, fecha, lambda t: on[0] and on[1] and o.poe(t))


def xlsx(z, o):
    S, buf, on = [], [], [0]  # textos repetidos da planilha
    if 'xl/sharedStrings.xml' in z.nomes:

        def abre(n, a):
            if n == 'si':
                buf.clear()
            elif n == 't':
                on[0] = 1

        def fecha(n):
            if n == 't':
                on[0] = 0
            elif n == 'si':
                S.append(''.join(buf))

        xml(z.le('xl/sharedStrings.xml'), abre, fecha, lambda t: on[0] and buf.append(t))
    abas, rel = [], {}
    xml(
        z.le('xl/workbook.xml'),
        lambda n, a: n == 'sheet' and abas.append((a.get('name', ''), a.get('id'))),
    )
    xml(
        z.le('xl/_rels/workbook.xml.rels'),
        lambda n, a: n == 'Relationship' and rel.update({a.get('Id'): a.get('Target', '')}),
    )
    for nome, i in abas:
        alvo = rel.get(i, '')
        alvo = alvo.lstrip('/') if alvo.startswith('/') else 'xl/' + alvo
        o.poe(f'\n\n## Aba {nome}\n')
        c = dict(t='', col=0, on=0, v=[], linha=[], cabe=MAX_TEXTO)

        def abre(n, a):
            if n == 'row':
                c['linha'] = []
                c['col'] = 0
                c['cabe'] = MAX_TEXTO - min(o.n, MAX_TEXTO)
            elif n == 'c':
                c['t'] = a.get('t', '')
                c['v'] = []
                m = re.match('[A-Z]{1,3}', a.get('r', ''))
                if m:  # respeita coluna vazia
                    k = 0
                    for x in m[0]:
                        k = k * 26 + ord(x) - 64
                    c['linha'] += [''] * max(0, min(k - 1, 200) - len(c['linha']))
            elif n in ('v', 't'):
                c['on'] = 1

        def fecha(n):
            if n in ('v', 't'):
                c['on'] = 0
            elif n == 'c':
                v = ''.join(c['v'])
                if c['t'] == 's':
                    v = S[int(v)] if v.isdigit() and int(v) < len(S) else ''
                elif c['t'] == 'b':
                    v = 'VERDADEIRO' if v == '1' else 'FALSO'
                v = v[: c['cabe']]  # um texto repetido em mil células encheria a memória
                c['cabe'] -= len(v)
                c['linha'].append(v)
            elif n == 'row' and any(c['linha']):
                o.poe('\t'.join(c['linha']).rstrip('\t') + '\n')

        xml(z.le(alvo), abre, fecha, lambda t: c['on'] and c['v'].append(t))


class Pagina(HTMLParser):
    def __init__(s, o):
        super().__init__()
        s.o, s.fora = o, 0

    def handle_starttag(s, t, a):
        if t in ('script', 'style', 'head'):
            s.fora += 1
        elif t == 'br':
            s.o.poe('\n')

    def handle_endtag(s, t):
        if t in ('script', 'style', 'head'):
            s.fora -= 1
        elif t in ('p', 'div', 'li', 'tr', 'blockquote') or re.fullmatch('h[1-6]', t):
            s.o.poe('\n')

    def handle_data(s, d):
        if s.fora <= 0:
            s.o.poe(re.sub(r'\s+', ' ', d))


def epub(z, o):
    if (
        'META-INF/encryption.xml' in z.nomes
        and b'EncryptedData' in z.le('META-INF/encryption.xml')
        and 'META-INF/rights.xml' in z.nomes
    ):
        raise ValueError('Esse livro tem proteção de cópia; não dá para ler.')
    raiz, itens, ordem = [], {}, []
    xml(
        z.le('META-INF/container.xml'),
        lambda n, a: n == 'rootfile' and raiz.append(a.get('full-path', '')),
    )
    if not raiz:
        raise ValueError('Livro sem índice.')

    def abre(n, a):
        if n == 'item':
            itens[a.get('id')] = a.get('href', '')
        elif n == 'itemref':
            ordem.append(a.get('idref'))

    xml(z.le(raiz[0]), abre)
    for i in ordem[:2000]:
        if i in itens and o.n < MAX_TEXTO:
            p = Pagina(o)
            p.feed(
                z.le(
                    posixpath.normpath(
                        posixpath.join(posixpath.dirname(raiz[0]), unquote(itens[i].split('#')[0]))
                    )
                ).decode('utf-8', 'replace')
            )
            p.close()
            o.poe('\n\n')


def _decodifica(b):
    if b.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return b.decode('utf-16', 'replace')
    if b'\0' in b[:8000]:
        raise ValueError('Esse arquivo não é texto.')
    try:
        return b.decode('utf-8-sig')
    except UnicodeDecodeError:
        return b.decode('cp1252', 'replace')


def _csv(b, o):
    t = _decodifica(b)
    cab = t[:5000].split('\n', 1)[0]
    sep = max(';,\t|', key=cab.count)  # o Excel em português separa com ;
    for L in csv.reader(io.StringIO(t, newline=''), delimiter=sep):
        if o.n >= MAX_TEXTO:
            break
        o.poe('\t'.join(L) + '\n')


def _rtf(b, o):
    if not b.lstrip().startswith(b'{\\rtf'):
        raise ValueError('Não é um RTF de verdade.')
    t = b.decode('cp1252', 'replace')
    pilha, fora, pula, uc = [], False, 0, 1
    ignora = {
        'fonttbl',
        'colortbl',
        'stylesheet',
        'info',
        'pict',
        'object',
        'header',
        'footer',
        'themedata',
        'datastore',
        'listtable',
        'listoverridetable',
        'generator',
    }
    for m in re.finditer(
        r"\\([a-zA-Z]{1,32})(-?\d{1,10})? ?|\\'([0-9a-fA-F]{2})|\\(.)|([{}])|[\r\n]+|([^\\{}\r\n]+)",
        t,
        re.S,
    ):
        pal, num, hexa, sim, chave, txt = m.groups()
        if chave == '{':
            if len(pilha) > 1000:
                raise ValueError('RTF estranho demais.')
            pilha.append((fora, uc))
        elif chave == '}':
            if pilha:
                fora, uc = pilha.pop()
        elif sim == '*' or pal in ignora:
            fora = True
        elif fora:
            continue
        elif pal in ('par', 'line', 'row', 'sect', 'page'):
            o.poe('\n')
        elif pal in ('tab', 'cell'):
            o.poe('\t')
        elif pal == 'uc':
            uc = int(num or 1)
        elif pal == 'u' and num:
            o.poe(chr(int(num) & 0xFFFF))
            pula = uc
        elif hexa:
            if pula:
                pula -= 1
            else:
                o.poe(bytes.fromhex(hexa).decode('cp1252', 'replace'))
        elif sim in ('\\', '{', '}'):
            o.poe(sim)
        elif sim == '~':
            o.poe(' ')
        elif txt:
            if pula:
                corta = min(pula, len(txt))
                txt = txt[corta:]
                pula -= corta
            o.poe(txt)
    # o RTF escreve cada emoji em duas metades: junta, senão o texto nem pode ser gravado
    o[:] = [''.join(o).encode('utf-16-le', 'surrogatepass').decode('utf-16-le', 'replace')]


ZIPS = {'.docx': docx, '.odt': odt, '.xlsx': xlsx, '.pptx': pptx, '.epub': epub}
TIPOS = [*ZIPS, '.csv', '.rtf', '.txt', '.md']


def le(caminho):
    """Texto do documento. Qualquer problema vira ValueError com explicação simples."""
    f = Path(caminho)
    e = f.suffix.lower()
    if e not in TIPOS:
        raise ValueError('Não sei ler esse tipo. Sei: ' + ', '.join(TIPOS) + '.')
    if not f.is_file():
        raise ValueError('Não achei esse arquivo.')
    if f.stat().st_size > MAX_ARQ:
        raise ValueError(f'Arquivo maior que {MAX_ARQ // 10**6} MB.')
    o = Sai()
    try:
        if e in ZIPS:
            z = Zip(f)
            with z.z:
                ZIPS[e](z, o)
        elif e == '.csv':
            _csv(f.read_bytes(), o)
        elif e == '.rtf':
            _rtf(f.read_bytes(), o)
        else:
            o.poe(_decodifica(f.read_bytes()))
    except ValueError:
        raise
    except (
        zipfile.BadZipFile,
        zlib.error,
        expat.ExpatError,
        csv.Error,
        KeyError,
        EOFError,
        RuntimeError,
        NotImplementedError,
        OSError,
        AssertionError,
        LookupError,
        OverflowError,
    ):
        raise ValueError(
            'Não consegui ler: o arquivo está quebrado, com senha, ou não é desse tipo.'
        ) from None
    return o.texto()


if __name__ == '__main__':
    import sys

    sys.stdout.reconfigure(encoding='utf-8')
    try:
        print(le(sys.argv[1]))
    except (ValueError, IndexError) as x:
        print(x)
