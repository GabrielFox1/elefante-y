"""Elefante Y: tira o texto e as figuras de um PDF. O leitor (pypdf, em pecas/) roda num processo separado, com limite de tempo e de memoria,
porque PDF e arquivo de fora: um estragado ou malicioso nao pode derrubar o programa.
Uso interno: extrai(bytes) -> dict; figuras(bytes, pasta, quais); foto_da_pagina(caminho, pagina, destino)"""

import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unicodedata
import zlib

AQUI = os.path.dirname(os.path.abspath(__file__))
MEMORIA = 1 << 30  # 1 GB para o leitor
TEMPO = 60, 1.5  # segundos: base, e mais isto por MB de PDF
MAX_TEXTO = 200 << 20
MAX_PAGINAS = 20_000
VAO = (
    170,
    50,
)  # vao que vale como espaco, em milesimos do tamanho da letra. O segundo so entra na folha onde as palavras sairam grudadas
POUCO = 25  # pagina com menos letras que isso conta como "sem texto"


def eh_pdf(t):
    return b'%PDF-' in t[:1024]


class Ruim(Exception):
    pass


# ---------- lado de fora: chama o leitor ----------
def roda(modo, dados, *a, tempo=None):
    try:
        p = subprocess.run(
            [
                sys.executable,
                '-I',
                '-S',
                '-X',
                'utf8',
                os.path.abspath(__file__),
                modo,
                *map(str, a),
            ],
            input=dados,
            capture_output=True,
            timeout=tempo or TEMPO[0] + TEMPO[1] * len(dados) / (1 << 20),
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
    except subprocess.TimeoutExpired:
        raise Ruim('demorou demais para ler; parei')
    try:
        r = json.loads(p.stdout)
    except ValueError:
        raise Ruim('o PDF esta estragado ou pede memoria demais')
    if 'erro' in r:
        raise Ruim(r['erro'])
    return r


def extrai(dados):
    return roda('texto', dados)


def figuras(dados, pasta, quais):
    return roda('figuras', dados, pasta, ','.join(quais))['feitas']


FOTO = r'''
$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Runtime.WindowsRuntime
$T=[System.WindowsRuntimeSystemExtensions].GetMethods()
$op=($T|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
$ac=($T|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'})[0]
function Espera($x,$t){$k=$op.MakeGenericMethod($t).Invoke($null,@($x));[void]$k.Wait(60000);$k.Result}
[void][Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime];[void][Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime];[void][Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$f=Espera ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:EY_PDF)) ([Windows.Storage.StorageFile]); $d=Espera ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($f)) ([Windows.Data.Pdf.PdfDocument])
foreach($l in [IO.File]::ReadAllLines($env:EY_LISTA)){ $q=$l.Split('|'); $p=$d.GetPage([uint32]$q[0]); $s=New-Object Windows.Storage.Streams.InMemoryRandomAccessStream; $o=New-Object Windows.Data.Pdf.PdfPageRenderOptions
 if($q[1]){ $c=[Globalization.CultureInfo]::InvariantCulture; $n=$q[1].Split(',')|%{[double]::Parse($_,$c)}; $e=$p.Size.Width/$n[4]; $x=[Math]::Max(0,$n[0]*$e); $y=[Math]::Max(0,$p.Size.Height-$n[3]*$e); $w=[Math]::Min($p.Size.Width-$x,($n[2]-$n[0])*$e); $h=[Math]::Min($p.Size.Height-$y,($n[3]-$n[1])*$e); $o.SourceRect=New-Object Windows.Foundation.Rect $x,$y,$w,$h; $o.DestinationWidth=[uint32][Math]::Min(1400,[Math]::Max(200,$w*3)) } else { $o.DestinationWidth=[uint32]$env:EY_LARG }
 [void]$ac.Invoke($null,@($p.RenderToStreamAsync($s,$o))).Wait(60000); $m=[System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($s.GetInputStreamAt(0)); $w=[IO.File]::Create($q[2]); $m.CopyTo($w); $w.Close(); $p.Dispose() }
'''


def foto_da_pagina(caminho, pagina, destino, largura=1400):
    fotos(caminho, [(pagina, None, destino)], largura)


def fotos(caminho, quais, largura=1400):
    """Pagina inteira, ou so um pedaco dela (x0, y0, x1, y1, largura da folha), como foto. Usa o leitor de PDF que ja vem no Windows. quais: [(pagina, area, destino)]"""
    if os.name != 'nt':
        raise Ruim('foto da pagina so funciona no Windows')
    with tempfile.TemporaryDirectory() as tmp:
        l = os.path.join(tmp, 'l.txt')
        open(l, 'w', encoding='utf-8').write(
            '\n'.join(
                f"{p - 1}|{','.join(map(str, a)) if a else ''}|{os.path.abspath(d)}"
                for p, a, d in quais
            )
        )
        e = dict(os.environ, EY_PDF=os.path.abspath(caminho), EY_LISTA=l, EY_LARG=str(largura))
        try:
            p = subprocess.run(
                ['powershell', '-NoProfile', '-NonInteractive', '-Command', FOTO],
                env=e,
                capture_output=True,
                timeout=120 + 2 * len(quais),
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except subprocess.TimeoutExpired:
            raise Ruim('a foto da pagina demorou demais')
    if p.returncode or not all(os.path.exists(d) and os.path.getsize(d) for _, _, d in quais):
        raise Ruim('nao consegui fotografar a pagina')


# ---------- limpeza do texto ----------
ACENTO = {'´': '\u0301', '`': '\u0300', '˜': '\u0303', 'ˆ': '\u0302', '¨': '\u0308'}
RE_SOLTO = re.compile('([´˜ˆ¨]) ?([A-Za-zı])')
RE_CEDILHA = re.compile('¸ ?([cC])|([cC])¸')


def arruma(t):
    """Conserta so o que a extracao entorta: letras grudadas (ﬁ), acento solto antes da letra (¸c˜ao) e hifen invisivel."""
    t = (
        re.sub(
            '[\ufb00-\ufb06\u210e\U0001d400-\U0001d7ff]',
            lambda m: unicodedata.normalize('NFKC', m[0]),
            t,
        )
        .replace('\xad\n', '-\n')
        .replace('\xad', '')
        .replace('\0', '')
    )
    if len(RE_SOLTO.findall(t)) + len(RE_CEDILHA.findall(t)) > 5:
        t = RE_CEDILHA.sub(lambda m: 'ç' if (m[1] or m[2]) == 'c' else 'Ç', t)
        t = RE_SOLTO.sub(
            lambda m: unicodedata.normalize('NFC', ('i' if m[2] == 'ı' else m[2]) + ACENTO[m[1]]), t
        )
    return (
        ''.join(c if not 0xD800 <= ord(c) < 0xE000 else '\ufffd' for c in t)
        if re.search('[\ud800-\udfff]', t)
        else t
    )


def molde(l, n=True):
    l = ' '.join(l.split())
    return re.sub(r'\d+', '#', l) if n else l


def regular(ls):
    """Numero de pagina volta a cada tantas linhas. Numero de questao ou de lista, nao."""
    g = sorted(b - a for a, b in zip(ls, ls[1:]))
    m = g[len(g) // 2] if g else 0
    return m >= 15 and sum(m * 0.5 <= x <= m * 1.5 for x in g) >= len(g) * 0.8


def monta(pags):
    """Paginas -> (texto, linha onde comeca cada pagina, [(linha, numero impresso)], cabecalhos tirados)
    Nada some calado: cabecalho ou rodape igual em metade das paginas fica so na primeira vez, e o aviso diz qual era. Numero de pagina continua no texto."""
    P = [
        [l.rstrip() for l in arruma(p.replace('\r\n', '\n').replace('\r', '\n')).split('\n')]
        for p in pags
    ]
    n = len(P)
    conta = {}

    def pontas(L):
        v = [i for i, l in enumerate(L) if l.strip()]
        return {*v[:2], *v[-2:]}

    for L in P:
        for m in {molde(L[i], n) for i in pontas(L) for n in (True, False)}:
            conta[m] = conta.get(m, 0) + 1
    rep = {m for m, k in conta.items() if n >= 5 and k >= n * 0.5 and re.search(r'[^\W\d_]{2}', m)}
    tirados = {}
    texto = []
    ini = []
    grupos = {}
    for p, L in enumerate(P):
        ini.append(len(texto) + 1)
        pt = pontas(L)
        fim = max(pt, default=0)
        for i, l in enumerate(L):
            r = i in pt and (m := molde(l)) in rep
            q = re.findall(r'\d+', l)
            if l.strip().isdecimal() and len(l.strip()) < 5 or r and q and len(q[-1]) < 5:
                grupos.setdefault('' if l.strip().isdecimal() else m, []).append(
                    (p, len(texto) + 1, int(q[-1]), i == fim)
                )
            m = molde(
                l, False
            )  # so sai o que e igual ate nos numeros: "Exercicio 3" no alto da folha e conteudo
            if i in pt and m in rep:
                if m in tirados:
                    continue
                tirados[m] = m
            texto.append(l)
        while len(texto) >= ini[-1] and not texto[-1]:
            texto.pop()
        texto.append('')
    imp = []
    for _, v in sorted(
        grupos.items(), key=lambda x: x[0] != ''
    ):  # primeiro os numeros sozinhos na linha; depois os que estao no cabecalho
        seq = []
        for (
            x
        ) in v:  # numeros impressos: 1, 2, 3... (pode haver duas paginas do livro em cada folha)
            if not seq or x[2] == seq[-1][2] + 1:
                seq.append(x)
            elif len(seq) < 3:
                seq = [x]
        c = [0] * n
        for x in seq:
            c[x[0]] += 1
        moda = max(set(c), key=c.count) if c else 0
        if (
            len(seq) >= 5
            and moda
            and sum(x == moda for x in c) >= n * 0.85
            and regular([x[1] for x in seq])
        ):
            if sum(x[3] for x in seq) > len(seq) * 0.5:
                imp = [(ini[x[0]], x[2]) for x in seq]  # no pe: vale desde o comeco da folha
            else:
                imp = [(x[1], x[2]) for x in seq]
        if imp:
            break
    t = '\n'.join(texto)
    return t if t.strip() else '', ini, imp, list(tirados.values())


# ---------- formula ----------
# Formula quase sempre se estraga ao virar texto: "V²/2 + P/ρ" sai "V22+Pρ". Aqui a posicao e o tamanho de cada pedaco dizem a verdade:
# expoente e indice simples sao escritos certo (x², 10⁻⁶, E_c); fracao, raiz, soma e integral saem marcadas, para uma IA olhar a imagem.
FONTE_MAT = re.compile(
    r'Math|CMMI|CMSY|CMEX|CMBSY|MSAM|MSBM|EUFM|EUSM|RSFS|LMMI|LMSY|LMEX|MTExtra|MT-Extra|MTSY|MTMI|Symbol|Euclid|KaTeX|MathJax|TeX_|Mathematica',
    re.I,
)
SINAL = '∑∏∫∬∮√∛∂∇∞≤≥≠≈≡±∓×÷→⇒⇔∈∉⊂∪∩∀∃∝∴′″ℎℝ⎛⎝⎞⎠⎡⎣⎤⎦∣∥⟨⟩−'
GRANDE = re.compile('[∑∏∫∬∮√∛⎛⎝⎞⎠⎡⎣⎤⎦]')
CIMA = dict(zip('0123456789+-=()ni', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ'))
BAIXO = dict(zip('0123456789+-=()aeoxhklmnpstijruv', '₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼᵣᵤᵥ'))


def simples(t):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', t)).replace('−', '-')


def eh_mat(t, fonte):
    t = t.strip()
    n = sum(c in SINAL or 'Α' <= c <= 'ω' or '\U0001d400' <= c <= '\U0001d7ff' for c in t)
    return bool(t) and (
        bool(FONTE_MAT.search(fonte or '')) and not re.search(r'[^\W\d_]{12}', t) or n * 2 >= len(t)
    )


def cola(t):
    return len(t.strip()) <= 14 and not re.search(r'[^\W\d_]{4}', t)


def formulas(fs, folha):
    """fs: pedacos da folha (texto, x, y, tamanho, fonte), na ordem do texto. -> (texto novo, [formula])"""
    v = [i for i, f in enumerate(fs) if f[0].strip()]
    novo = [f[0] for f in fs]
    achadas = []
    usado = set()
    visto = set()
    larg = lambda f: max(1, len(f[0].strip())) * f[3] * 0.5
    if not v:
        return ''.join(novo), []
    conta = {}
    for i in v:
        conta[round(fs[i][3])] = conta.get(round(fs[i][3]), 0) + len(fs[i][0])
    corpo = max(conta, key=conta.get) or 10

    def perto(a, b):
        m = max(a[3], b[3], corpo * 0.7)
        return abs(a[2] - b[2]) <= 2.4 * m and -40 * m < b[1] - a[1] - larg(a) < 6 * m

    grade = {}  # matriz em letra comum: o colchete abre e fecha na mesma altura, com pedacos acima e abaixo dele
    for n, i in enumerate(v):
        A = fs[i]
        fim = {'[': ']', '(': ')', '|': '|'}.get(A[0].strip())
        if not fim:
            continue
        cima = baixo = False
        for m in range(n + 1, min(n + 80, len(v))):
            B = fs[v[m]]
            d = B[2] - A[2]
            if B[0].strip() == fim and abs(d) < 0.15 * A[3] and B[1] > A[1]:
                if cima and baixo:
                    grade[n] = m
                break
            if not cola(B[0]) or B[1] < A[1] or abs(d) > 8 * corpo:
                break
            if B[3] > corpo * 0.8:
                cima |= d > 0.35 * B[3]
                baixo |= d < -0.35 * B[3]
    k = 0
    while k < len(v):
        f = fs[v[k]]
        if not eh_mat(f[0], f[4]) and k not in grade:
            k += 1
            continue
        a = k
        z = grade.get(k, k)
        tem = k in grade
        while (
            a
            and v[a - 1] not in visto
            and cola(fs[v[a - 1]][0])
            and perto(fs[v[a - 1]], fs[v[a]])
            and abs(fs[v[a - 1]][2] - fs[v[a]][2]) < corpo * 1.2
        ):
            a -= 1
        while z + 1 < len(v):
            g = fs[v[z + 1]]
            if z + 1 in grade and perto(fs[v[z]], g):
                z = grade[z + 1]
                tem = True
                continue
            if z + 2 in grade and cola(g[0]) and perto(fs[v[z]], g):
                z += 1
                continue
            if not perto(fs[v[z]], g) and not any(
                perto(fs[v[q]], g) for q in range(max(a, z - 6), z)
            ):
                break
            if (
                eh_mat(g[0], g[4])
                or cola(g[0])
                and (
                    g[3] < corpo * 0.85
                    or any(
                        eh_mat(fs[v[q]][0], fs[v[q]][4]) and perto(g, fs[v[q]])
                        for q in range(z + 2, min(z + 5, len(v)))
                    )
                )
                or cola(g[0])
                and abs(g[2] - fs[v[z]][2]) > corpo * 0.3
            ):
                z += 1
            else:
                break
        ids = v[a : z + 1]
        visto.update(ids)
        k = z + 1
        G = [fs[i] for i in ids]
        main = max(g[3] for g in G)
        pilha = any(
            abs(p[2] - q[2]) > 0.75 * min(p[3], q[3])
            and min(p[1] + larg(p), q[1] + larg(q)) - max(p[1], q[1]) > 0.25 * min(larg(p), larg(q))
            for n, p in enumerate(G)
            for q in G[n + 1 :]
        )
        nivel = {round(g[3] / main, 1) for g in G if g[3] < main * 0.88}
        bruto = ' '.join(''.join(fs[i][0] for i in range(ids[0], ids[-1] + 1)).split())
        if not (
            tem
            or pilha
            or any(GRANDE.search(g[0]) for g in G)
            or len(nivel) > 1
            and min(nivel) < 0.6
        ):
            continue  # numa linha so: o texto ja esta certo
        if sum(c.isalnum() for c in bruto) < max(2, bruto.count('√')):
            continue  # √ usado como sinal de "sim" numa tabela

        def resto(
            i, j
        ):  # "+ 1)" ou "y =" na mesma linha tambem e da formula; "a", "e" e "o" sao palavras
            w = simples(fs[j][0])
            return (
                j not in visto
                and '\n' not in ''.join(fs[x][0] for x in range(min(i, j), max(i, j) + 1))
                and cola(fs[j][0])
                and w not in ['a', 'e', 'o', 'à', 'é', 'ó', 'A', 'E', 'O', '.', ',', ';', ':']
                and not re.search(r'[^\W\d_]{3}', w)
                and perto(fs[min(i, j)], fs[max(i, j)])
            )

        while z + 1 < len(v) and resto(v[z], v[z + 1]):
            z += 1
        while a and resto(v[a], v[a - 1]):
            a -= 1
        ids = v[a : z + 1]
        visto.update(ids)
        k = z + 1
        G = [fs[i] for i in ids]
        bruto = ' '.join(''.join(fs[i][0] for i in range(ids[0], ids[-1] + 1)).split())
        x0 = min(g[1] for g in G)
        usado.update(ids)
        base = [g for g in G if g[3] >= main * 0.88] or G
        x0 = min(g[1] for g in G)
        x1 = max(g[1] + larg(g) * 1.4 for g in G)
        y0 = min(g[2] - g[3] * 0.5 for g in G)
        y1 = max(g[2] + g[3] * 1.2 for g in G)
        chave = (
            'formula:'
            + hashlib.sha256(
                json.dumps(
                    [
                        [
                            simples(g[0]),
                            round((g[1] - x0) / main, 1),
                            round((g[2] - base[0][2]) / main, 1),
                            round(g[3] / main, 1),
                        ]
                        for g in G
                    ]
                ).encode()
            ).hexdigest()[:20]
        )
        achadas.append(
            dict(
                sha=chave,
                bruto=simples(bruto)[:120],
                area=[
                    round(q, 1)
                    for q in (x0 - main * 0.3, y0 - main * 0.4, x1 + main, y1 + main * 0.6)
                ],
            )
        )
        novo[ids[0]] = f' \ue010{len(achadas) - 1}\ue011 '
        for i in range(ids[0] + 1, ids[-1] + 1):
            novo[i] = ''
        if (
            ids[-1] + 1 < len(fs)
            and '\n' in ''.join(fs[i][0] for i in range(ids[0], ids[-1] + 1))
            and not novo[ids[-1] + 1].startswith('\n')
            and abs(fs[v[k]][2] - G[-1][2]) > corpo * 0.8
            if k < len(v)
            else False
        ):
            novo[ids[-1]] += '\n'
    q = 0
    while q + 1 < len(v):  # "−", "k" e "t" do mesmo expoente viram um pedaco so
        a, b = v[q], v[q + 1]
        A, B = fs[a], fs[b]
        if (
            q
            and a not in usado
            and b not in usado
            and A[3] < fs[v[q - 1]][3] * 0.88
            and abs(A[3] - B[3]) < 0.3
            and abs(A[2] - B[2]) < 0.1 * A[3]
            and 0 <= B[1] - A[1] < larg(A) * 1.6 + A[3]
            and not any('\n' in fs[i][0] for i in range(a, b + 1))
            and cola(A[0] + B[0])
        ):
            fs[a] = (A[0].rstrip() + B[0].strip() + (' ' if B[0][-1:] == ' ' else ''), *A[1:])
            novo[a] = fs[a][0]
            for i in range(a + 1, b + 1):
                novo[i] = ''
            del v[q + 1]
        else:
            q += 1
    ant = None  # expoente e indice simples: so muda a escrita, sem adivinhar nada
    for q, i in enumerate(v):
        t, x, y, tam, fo = fs[i]
        if i in usado and not novo[i]:
            ant = None
            continue
        if '\ue010' in novo[i]:
            ant = None
            continue
        if (
            ant
            and tam < ant[3] * 0.88
            and abs(y - ant[2]) < 0.9 * ant[3]
            and abs(x - ant[1] - larg(ant)) < 3 * ant[3] + larg(ant) * 0.6
        ):
            d = (y - ant[2]) / ant[3]
            w = simples(t)
            mat = eh_mat(ant[0], ant[4]) or eh_mat(t, fo)
            mapa = CIMA if 0.15 < d < 0.75 else BAIXO if -0.5 < d < -0.08 else None
            if mapa and w and len(w) < 13:
                if all(c in mapa for c in w) and (mat or re.fullmatch(r'[-+]?\d+', w)):
                    novo[i] = ''.join(mapa[c] for c in w) + (' ' if t[-1:] == ' ' else '')
                elif mat and '\n' not in t:
                    novo[i] = (
                        ('^' if mapa is CIMA else '_')
                        + (w if len(w) == 1 else f'({w})')
                        + (' ' if t[-1:] == ' ' else '')
                    )
                if novo[i] != t:
                    if i and not fs[i - 1][0].strip() and '\n' not in fs[i - 1][0]:
                        novo[i - 1] = ''
                    j = v[q - 1]
                    novo[j] = novo[j].rstrip(' ')
            continue
        ant = fs[i]
    return ''.join(novo), achadas


# ---------- lado de dentro: so roda no processo separado ----------
def prende():
    """O proprio processo se poe um limite de memoria antes de tocar no PDF."""
    if os.name != 'nt':
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (MEMORIA, MEMORIA))
        return
    import ctypes as c
    from ctypes import wintypes as w

    class B(c.Structure):
        _fields_ = [
            ('a', c.c_int64),
            ('b', c.c_int64),
            ('flags', w.DWORD),
            ('d', c.c_size_t),
            ('e', c.c_size_t),
            ('f', w.DWORD),
            ('g', c.c_size_t),
            ('h', w.DWORD),
            ('i', w.DWORD),
        ]

    class E(c.Structure):
        _fields_ = [
            ('basic', B),
            ('io', c.c_uint64 * 6),
            ('proc', c.c_size_t),
            ('job', c.c_size_t),
            ('p1', c.c_size_t),
            ('p2', c.c_size_t),
        ]

    k = c.WinDLL('kernel32', use_last_error=True)
    k.CreateJobObjectW.restype = w.HANDLE
    k.GetCurrentProcess.restype = w.HANDLE
    k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    j = k.CreateJobObjectW(None, None)
    e = E()
    e.basic.flags = 0x100 | 0x8
    e.basic.f = 1
    e.proc = MEMORIA  # memoria por processo; nao pode abrir outro programa
    if not (
        k.SetInformationJobObject(j, 9, c.byref(e), c.sizeof(e))
        and k.AssignProcessToJobObject(j, k.GetCurrentProcess())
    ):
        raise Ruim('nao consegui limitar a memoria do leitor')


def liga():
    """pypdf com um ajuste nosso: fonte com espaco largo demais no papel faz ele grudar palavras; aqui o vao que conta como espaco tem um teto."""
    import logging

    logging.disable(50)
    sys.path.insert(0, os.path.join(AQUI, 'pecas'))
    import pypdf
    import pypdf._page as pg
    from pypdf._text_extraction._text_extractor import TextExtraction as TE

    class Nosso(TE):
        vao = VAO[0]

        def _handle_tf(s, o):
            super()._handle_tf(o)
            s._space_width = min(s._space_width, Nosso.vao)

    pg.TextExtraction = Nosso
    return pypdf, Nosso


def abre(dados):
    import io

    pypdf, N = liga()
    try:
        r = pypdf.PdfReader(io.BytesIO(dados))
    except MemoryError:
        raise
    except Exception:
        raise Ruim('o PDF esta estragado e nao abre')
    if r.is_encrypted:
        try:
            ok = r.decrypt('')
        except Exception:
            raise Ruim('o PDF e protegido, de um tipo que ainda nao sei abrir')
        if not ok:
            raise Ruim('o PDF tem senha')
    try:
        n = len(r.pages)
    except MemoryError:
        raise
    except Exception:
        raise Ruim('o PDF esta estragado: nao consegui contar as paginas')
    if not n:
        raise Ruim('o PDF nao tem paginas')
    if n > MAX_PAGINAS:
        raise Ruim(f'o PDF tem paginas demais ({n})')
    return r, n, N


def imagens(pg, fundo=0, vistos=None):
    """Imagens da pagina, inclusive dentro de moldes -> (nome, objeto)"""
    vistos = set() if vistos is None else vistos
    try:
        xs = pg['/Resources'].get_object()['/XObject'].get_object()
    except Exception:
        return
    for k in list(xs):
        try:
            ref = xs.raw_get(k)
            i = getattr(ref, 'idnum', id(ref))
            if i in vistos:
                continue
            vistos.add(i)
            o = ref.get_object()
            st = o.get('/Subtype')
            if st == '/Image':
                yield str(k), o
            elif st == '/Form' and fundo < 5:
                yield from imagens(o, fundo + 1, vistos)
        except MemoryError:
            raise
        except Exception:
            continue


def grudado(t):
    """Parte das letras que esta em "palavras" compridas demais para ser verdade"""
    w = re.findall(r'[^\W\d_]+', t)
    return sum(len(x) for x in w if len(x) > 22) / (sum(map(len, w)) or 1)


def digital(o):
    return hashlib.sha256(o._data + f"{o.get('/Width')}x{o.get('/Height')}".encode()).hexdigest()[
        :24
    ]


def texto(dados):
    r, n, N = abre(dados)
    T = []
    ruins = []
    figs = {}
    des = []
    tot = 0
    ordem = {}
    for p in range(n):
        area = {}
        riscos = [0]
        fs = []

        def pedaco(t, c, m, fr, tam):
            if t:
                try:
                    fs.append(
                        (
                            t,
                            m[4] * c[0] + m[5] * c[2] + c[4],
                            m[4] * c[1] + m[5] * c[3] + c[5],
                            tam
                            * abs((m[0] * m[3] - m[1] * m[2]) * (c[0] * c[3] - c[1] * c[2])) ** 0.5,
                            str((fr or {}).get('/BaseFont', '')),
                        )
                    )
                except Exception:
                    fs.append((t, 0, 0, 0, ''))

        def antes(op, o, cm, tm):
            if op in (b'l', b'c', b're'):
                riscos[0] += 1
            elif op == b'Do' and o:
                area[str(o[0])] = max(area.get(str(o[0]), 0), abs(cm[0] * cm[3] - cm[1] * cm[2]))

        largura = 600
        try:
            pg = r.pages[p]
            largura = float(pg.mediabox.width) or 600
        except MemoryError:
            raise
        except Exception:
            T.append('')
            ruins.append(p + 1)
            des.append(0)
            continue
        try:
            N.vao = VAO[0]
            t = pg.extract_text(visitor_operand_before=antes, visitor_text=pedaco)
            if (g := grudado(t)) > 0.03:
                N.vao = VAO[1]
                velho = fs[:]
                fs.clear()
                u = pg.extract_text(visitor_operand_before=antes, visitor_text=pedaco)
                riscos[0] //= 2
                if grudado(u) < g / 2:
                    t = u
                else:
                    fs[:] = velho
        except MemoryError:
            raise
        except Exception:
            try:
                t = pg.extract_text()
            except MemoryError:
                raise
            except Exception:
                t = ''
                ruins.append(p + 1)
        if ''.join(f[0] for f in fs) == t:  # so mexe se os pedacos contam a folha inteira
            try:
                t, fo = formulas(fs, p + 1)
            except MemoryError:
                raise
            except Exception:
                fo = []
            for f in fo:
                g = figs.setdefault(
                    f['sha'],
                    dict(
                        sha=f['sha'],
                        larg=0,
                        alt=0,
                        pags=[],
                        parte=0.0,
                        bruto=f['bruto'],
                        area=f['area'],
                        numero=ordem.setdefault(f['sha'], len(ordem) + 1),
                    ),
                )
                if p + 1 not in g['pags']:
                    g['pags'].append(p + 1)
                if len(g['area']) == 4:
                    g['area'].append(round(largura, 1))
            t = re.sub(
                '\ue010(\\d+)\ue011',
                lambda m: (
                    f"[formula {figs[fo[int(m[1])]['sha']]['numero']}, pag. {p + 1} do PDF, conferir: {fo[int(m[1])]['bruto']}]"
                ),
                t,
            )
        T.append(t)
        des.append(riscos[0])
        tot += len(t)
        if tot > MAX_TEXTO:
            raise Ruim('o PDF tem texto demais')
        try:
            folha = float(abs(pg.mediabox.width * pg.mediabox.height)) or 1
        except Exception:
            folha = 1
        for k, o in imagens(pg):
            try:
                w, h = int(o['/Width']), int(o['/Height'])
                g = digital(o)
            except MemoryError:
                raise
            except Exception:
                continue
            f = figs.setdefault(g, dict(sha=g, larg=w, alt=h, pags=[], parte=0.0))
            f['pags'].append(p + 1)
            f['parte'] = max(f['parte'], min(1.0, area.get(k, 0) / folha))
    t, ini, imp, tir = monta(T)
    vazias = [i + 1 for i, x in enumerate(T) if len(re.sub(r'\W', '', x)) < POUCO]
    letras = sum(map(len, T)) or 1
    return dict(
        texto=t,
        inicios=ini,
        impressas=imp,
        tirados=tir,
        paginas=n,
        vazias=vazias,
        ruins=ruins,
        figuras=list(figs.values()),
        desenhos=[i + 1 for i, x in enumerate(des) if x > 60],
        estranhos=sum(c == '\ufffd' or 0xE000 <= ord(c) < 0xF900 for x in T for c in x) / letras,
    )


def png(w, h, cor, bits, linhas, paleta=None):
    def b(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))

    return (
        b'\x89PNG\r\n\x1a\n'
        + b(b'IHDR', struct.pack('>IIBBBBB', w, h, bits, cor, 0, 0, 0))
        + (b(b'PLTE', paleta) if paleta else b'')
        + b(b'IDAT', zlib.compress(linhas, 6))
        + b(b'IEND', b'')
    )


def salva_figura(o, base):
    """Grava a imagem sem precisar de outro programa: jpg e jp2 saem como estao; o resto vira png. -> caminho ou None"""
    f = o.get('/Filter')
    f = f.get_object() if f is not None else None
    f = [str(x) for x in f] if isinstance(f, list) else [str(f)] if f else []
    if f and f[-1] in ('/DCTDecode', '/JPXDecode'):
        d = o._data
        if len(f) > 1:
            if f[:-1] != ['/FlateDecode']:
                return None
            z = zlib.decompressobj()
            d = z.decompress(d, 200 << 20)
        c = base + ('.jpg' if f[-1] == '/DCTDecode' else '.jp2')
        open(c, 'wb').write(d)
        return c
    if any(x in ('/JBIG2Decode', '/CCITTFaxDecode') for x in f):
        return None
    w, h = int(o['/Width']), int(o['/Height'])
    bits = int(o.get('/BitsPerComponent', 1 if o.get('/ImageMask') else 8))
    cs = o.get('/ColorSpace')
    cs = cs.get_object() if cs is not None else '/DeviceGray'
    d = o.get_data()
    pal = None
    if w * h > 100_000_000:
        return None

    def canais(c):
        c = c.get_object() if hasattr(c, 'get_object') else c
        if isinstance(c, list):
            return (
                int(c[1].get_object().get('/N', 3))
                if c[0] == '/ICCBased'
                else {'/CalRGB': 3, '/Lab': 3, '/CalGray': 1, '/Separation': 1}.get(str(c[0]), 0)
            )
        return {'/DeviceRGB': 3, '/DeviceGray': 1, '/DeviceCMYK': 4}.get(str(c), 0)

    if isinstance(cs, list) and cs[0] == '/Indexed':
        q = cs[3].get_object()
        q = (
            q.get_data()
            if hasattr(q, 'get_data')
            else getattr(q, 'original_bytes', None) or bytes(q)
        )
        k = canais(cs[1])
        n = 1
        cor = 3
        if k not in (1, 3):
            return None
        pal = bytes(
            x
            for i in range(0, len(q) - k + 1, k)
            for x in (q[i : i + 3] if k == 3 else q[i : i + 1] * 3)
        )[:768]
    else:
        n = canais(cs)
        cor = 0 if n == 1 else 2
        if n == 4 and bits == 8:
            d = bytes(
                v
                for i in range(0, len(d) - 3, 4)
                for v in (
                    (255 - d[i]) * (255 - d[i + 3]) // 255,
                    (255 - d[i + 1]) * (255 - d[i + 3]) // 255,
                    (255 - d[i + 2]) * (255 - d[i + 3]) // 255,
                )
            )
            n = 3
        if n not in (1, 3) or bits not in (1, 2, 4, 8, 16):
            return None
    passo = (w * n * bits + 7) // 8
    if len(d) < passo * h:
        return None
    c = base + '.png'
    open(c, 'wb').write(
        png(
            w, h, cor, bits, b''.join(b'\0' + d[i * passo : (i + 1) * passo] for i in range(h)), pal
        )
    )
    return c


def tira_figuras(dados, pasta, quais):
    r, n, _ = abre(dados)
    quer = set(quais.split(','))
    feitas = {}
    for p in range(n):
        if not quer - set(feitas):
            break
        try:
            pg = r.pages[p]
        except MemoryError:
            raise
        except Exception:
            continue
        for _, o in imagens(pg):
            g = digital(o)
            if g in quer and g not in feitas:
                try:
                    feitas[g] = salva_figura(o, os.path.join(pasta, g))
                except MemoryError:
                    raise
                except Exception:
                    feitas[g] = None
    return dict(feitas=feitas)


if __name__ == '__main__':
    try:
        prende()
        d = sys.stdin.buffer.read()
        s = texto(d) if sys.argv[1] == 'texto' else tira_figuras(d, *sys.argv[2:4])
    except Ruim as e:
        s = dict(erro=str(e))
    except MemoryError:
        s = dict(erro='o PDF pede memoria demais; parei')
    except RecursionError:
        s = dict(erro='o PDF esta estragado')
    except Exception as e:
        s = dict(erro=f'nao consegui ler o PDF ({type(e).__name__})')
    sys.stdout.buffer.write(json.dumps(s).encode())
