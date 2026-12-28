"""Poe a IA para funcionar com um clique: instala o Ollama (do GitHub oficial, conferindo o codigo do arquivo e a assinatura) e baixa o Gemma.
O tamanho do modelo depende do computador. Se ja existe Ollama ou Gemma, usa o que tem."""

import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import winreg
from pathlib import Path

import adicionar as AD
import ias_catalogo as CAT
import problemas as PB

R = Path(__file__).parents[2]
PEDIDO = R / 'bancos/baixar-ia.txt'
CHEGA = R / 'temp-ia'
TR = threading.Lock()
API = os.environ.get('EY_OLLAMA_API', 'https://api.github.com/repos/ollama/ollama/releases/latest')
DE = os.environ.get('EY_OLLAMA_DE', 'https://github.com/ollama/ollama/releases/download/')
# (modelo, nome, bytes para baixar, GB que ocupa ao rodar (estimativa), testada por nos, para que serve). Tamanhos conferidos no registro do Ollama em 26/12/2026
IAS = [
    ('gemma4:e4b-it-qat', 'Gemma 4 média', 6.15e9, 5.3, True, 'Conversa, pesquisa e olha fotos.'),
    (
        'gemma4:12b-it-qat',
        'Gemma 4 grande',
        7.15e9,
        8.5,
        False,
        'Costuma responder melhor. Pede placa de 10 GB ou mais.',
    ),
    ('gemma4:e2b-it-qat', 'Gemma 4 pequena', 4.34e9, 3.6, False, 'Para placa menor. Olha fotos.'),
    (
        'qwen3.5:4b',
        'Qwen 3.5 pequena',
        3.32e9,
        4.2,
        False,
        'Outra opção para placa de 6 GB. Olha fotos.',
    ),
    ('qwen3.5:2b', 'Qwen 3.5 mini', 2.68e9, 3.3, False, 'Leve. Erra mais.'),
    (
        'gemma3:1b-it-qat',
        'Gemma 3 mínima',
        1.0e9,
        1.6,
        False,
        'A mais leve. Só conversa simples, sem fotos, e erra bastante.',
    ),
]
PREFERE = ('gemma4:e4b-it-qat', 'gemma4:e2b-it-qat')
TODAS = IAS + CAT.EXTRAS  # a indicada sai so de PREFERE; as outras entram pelos filtros
A = dict(vivo=False, ligar='', passo='', feito=0, total=0, erro='', para=False, quer='')


def memoria():
    """(RAM, placa de video) em GB. A placa vem do registro do Windows, que serve para NVIDIA, AMD e Intel."""

    class M(ctypes.Structure):
        _fields_ = [('n', ctypes.c_ulong), ('uso', ctypes.c_ulong)] + [
            (f'x{i}', ctypes.c_ulonglong) for i in range(7)
        ]

    m = M()
    m.n = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    v = 0
    for i in range(12):
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
                + f'\\{i:04d}',
            ) as k:
                v = max(v, int(winreg.QueryValueEx(k, 'HardwareInformation.qwMemorySize')[0]))
        except OSError, TypeError, ValueError:
            pass
    return m.x0 / 2**30, v / 2**30


def escolhe():
    """A indicada para este PC: (modelo, bytes). None: melhor usar uma IA da internet."""
    if A['quer']:
        return A['quer'], next((x[2] for x in TODAS if x[0] == A['quer']), ACHADAS.get(A['quer'], 0))
    for quer in ('boa', 'lenta'):
        for m in PREFERE:
            x = next(x for x in IAS if x[0] == m)
            if roda_como(x) == quer:
                return x[0], x[2]
    return None


def roda_como(x):
    """boa: cabe na placa de video. lenta: cabe na memoria, e o processador faz o trabalho. nao: falta memoria. E uma conta, nao um teste."""
    n = nota(x[3])
    return 'boa' if n >= 8 else 'lenta' if n >= 4 else 'nao'


def nota(g):
    """0 a 10 para uma IA que ocupa g GB. 8 a 10: cabe na placa. 4 a 7: divide com o processador, mais devagar. 0 a 3: falta memoria."""
    ram, placa = memoria()
    ram += 0.3
    placa += 0.3
    if placa >= g + 0.4:
        return min(10, 8 + int((placa - g) / placa * 5))
    if ram >= g + 4:
        return 4 + int(3 * min(1, max(0, placa - 0.5) / g))
    return 3 if ram >= g + 2.5 else 2 if ram >= g + 1 else 0


ACHADAS = {}
REG = os.environ.get('EY_OLLAMA_REG', 'https://registry.ollama.ai/v2/')
SITE = os.environ.get('EY_OLLAMA_SITE', 'https://ollama.com/')
NOME = re.compile(r'(?:[a-z0-9][\w.-]{0,60}/)?[a-z0-9][\w.-]{0,60}(?::[\w.-]{1,60})?', re.I)


def mede(n):
    """Tamanho oficial de um modelo, sem baixar. None se nao existe ou so roda na nuvem."""
    b, _, tag = n.partition(':')
    try:
        with AD.abre(
            REG + (b if '/' in b else 'library/' + b) + '/manifests/' + (tag or 'latest')
        ) as r:
            d = json.load(r)
    except OSError, ValueError:
        return None
    L = d.get('layers') or []
    t = sum(l.get('size', 0) for l in L)
    m = [l.get('mediaType', '') for l in L]
    if t < 5e7 or not any(x.endswith('.model') for x in m):
        return None
    ACHADAS[n] = t
    return dict(modelo=n, tam=t, fotos=any('projector' in x for x in m))


def procura(q):
    """Procura pelo nome no site do Ollama. O que sai do PC: so o nome digitado."""
    q = q.strip().lower().removeprefix('ollama run ').removeprefix('ollama pull ').strip()
    if not NOME.fullmatch(q.replace(' ', '-')):
        raise ValueError('Escreva só o nome da IA, como gemma3 ou qwen3.5:4b.')
    import urllib.parse
    from concurrent.futures import ThreadPoolExecutor

    def pagina(u):
        try:
            with AD.abre(SITE + u) as r:
                return r.read(2_000_000).decode('utf-8', 'replace')
        except OSError:
            return ''

    q = q.replace(' ', '-')
    C = [q]
    if ':' not in q:
        base = q if '/' in q else 'library/' + q
        h = pagina(base + '/tags')
        C = list(
            dict.fromkeys(
                re.findall(
                    r'href="/'
                    + re.escape(base.removeprefix('library/') if '/' in q else base)
                    + r'(:[\w.-]+)"',
                    h,
                )
            )
        )
        C = [
            q + x
            for x in C
            if 'cloud' not in x and not re.search(r'bf16|fp16|mlx|-q[358]|int8|-q4_0', x)
        ][:14] or [q]
        if not h:
            s = pagina('search?q=' + urllib.parse.quote(q))
            C = [
                x.removeprefix('library/')
                for x in dict.fromkeys(re.findall(r'href="/(library/[\w.-]+|[\w.-]+/[\w.-]+)"', s))
                if NOME.fullmatch(x) and x.startswith('library/')
            ][:8] or [q]
    with ThreadPoolExecutor(6) as e:
        V = [x for x in e.map(mede, C) if x]
    if not V:
        raise ValueError('Não achei essa IA no Ollama. Confira o nome no site ollama.com.')
    M = AD.modelos() or set()
    o = []
    vistos = set()
    for x in V:
        if (x['modelo'].split(':')[0], x['tam']) in vistos:
            continue
        vistos.add((x['modelo'].split(':')[0], x['tam']))
        g = next((i[3] for i in TODAS if i[0] == x['modelo']), x['tam'] / 1e9 * 1.12 + 0.5)
        b = x['modelo'].split(':')[0]
        o.append(
            dict(
                x,
                nome=x['modelo'],
                nota=nota(g),
                tem=x['modelo'] in M or x['modelo'] + ':latest' in M,
                diz=('Olha fotos.' if x['fotos'] else 'Só texto.')
                + (' Feita por outra pessoa, fora do catálogo oficial.' if '/' in b else ''),
                site='https://ollama.com/' + (b if '/' in b else 'library/' + b),
            )
        )
    return sorted(o, key=lambda x: (-x['nota'], -x['tam']))[:10]


def conversa(M):
    return [n for n in M or () if not re.search(r'embed|bge|minilm', n)]


def lista():
    M = AD.modelos()
    C = conversa(M)
    ram, placa = memoria()
    i = escolhe()
    o = []
    for m, n, t, g, te, diz in TODAS:
        x = roda_como((m, n, t, g))
        o.append(
            dict(
                modelo=m,
                nome=n,
                tam=t,
                roda=x,
                nota=nota(g),
                testada=te,
                diz=diz,
                tem=m in C,
                indicada=bool(i) and m == i[0],
                site='https://ollama.com/library/' + m.split(':')[0],
                licenca=CAT.LICENCAS[m.split(':')[0]],
            )
        )
    return dict(
        ram=round(ram),
        placa=round(placa),
        ias=sorted(o, key=lambda x: (not x['indicada'], -x['nota'])),
        filtros=filtros(o),
        outras=[n for n in C if n not in {x[0] for x in TODAS}],
        internet=i is None,
        **estado(),
    )


def filtros(ias):
    """Para cada botao, as IAs dele: primeiro as que rodam bem, depois as lentas, depois as que nao cabem.
    Dentro de cada grupo fica a ordem do catalogo (a melhor antes da mais leve)."""
    por = {x['modelo']: x for x in ias}
    ordem = dict(boa=0, lenta=1, nao=2)
    return [
        dict(id=i, nome=n, frase=f, modelos=sorted(M, key=lambda m: ordem[por[m]['roda']]))
        for i, n, f, M in CAT.FILTROS
    ]


def estado():
    M = AD.modelos()
    e = escolhe()
    m, t = e or ('', 0)
    inst = M is not None or PB.OLLAMA.is_file()
    return dict(
        precisa=not conversa(M) if M is not None else not inst,
        fraco=e is None,
        ollama=inst,
        aberto=M is not None,
        modelo=m,
        tam=round(t + (0 if inst else 2.1e9)),
        **{k: A[k] for k in ('vivo', 'passo', 'feito', 'total', 'erro', 'ligar')},
    )


def assinado(f):
    """So roda o instalador se o Windows confirmar a assinatura da empresa Ollama."""
    c = "$s=Get-AuthenticodeSignature -LiteralPath $env:EY_ARQ; $s.Status.ToString()+'|'+$s.SignerCertificate.Subject"
    o = subprocess.run(
        ['powershell', '-NoProfile', '-NonInteractive', '-Command', c],
        env=dict(os.environ, EY_ARQ=str(f)),
        capture_output=True,
        text=True,
        timeout=120,
        creationflags=0x08000000,
    ).stdout.strip()
    return o.startswith('Valid|') and 'O=Ollama Inc.' in o


def roda(f):
    return subprocess.run(
        [str(f), '/VERYSILENT', '/NORESTART', '/SUPPRESSMSGBOXES'], timeout=1800
    ).returncode


def ollama():
    A.update(passo='Baixando o Ollama, o motor da IA', feito=0, total=0)
    with AD.abre(API) as r:
        a = next((a for a in json.load(r)['assets'] if a['name'] == 'OllamaSetup.exe'), None)
    if (
        not a
        or not str(a.get('digest', '')).startswith('sha256:')
        or not a['browser_download_url'].startswith(DE)
    ):
        raise ValueError('Não achei o instalador oficial do Ollama. Baixe em ollama.com.')
    if shutil.disk_usage(R).free < a['size'] * 1.2:
        raise ValueError('Falta espaço no disco para baixar o Ollama.')
    shutil.rmtree(CHEGA, ignore_errors=True)
    CHEGA.mkdir()
    f = CHEGA / 'OllamaSetup.exe'
    h = hashlib.sha256()
    A['total'] = a['size']
    try:
        with AD.abre(a['browser_download_url']) as r, f.open('wb') as s:
            while k := r.read(1 << 18):
                if A['para']:
                    raise ValueError('Você parou.')
                s.write(k)
                h.update(k)
                A['feito'] += len(k)
        if 'sha256:' + h.hexdigest() != a['digest'] or not assinado(f):
            raise ValueError('O instalador do Ollama chegou diferente do original. Não abri.')
        A.update(passo='Instalando o Ollama', feito=0, total=0)
        if roda(f):
            raise ValueError(
                'O Ollama não terminou de instalar. Tente de novo ou baixe em ollama.com.'
            )
    finally:
        shutil.rmtree(CHEGA, ignore_errors=True)


def acorda(ate=90):
    if AD.modelos() is not None:
        return
    A.update(passo='Abrindo o Ollama', feito=0, total=0)
    PB.abre()
    f = time.time() + ate
    while AD.modelos() is None:
        if time.time() > f:
            raise ValueError('O Ollama não abriu. Abra pelo menu Iniciar e clique de novo.')
        time.sleep(1)


def trabalha():
    try:
        if AD.modelos() is None and not PB.OLLAMA.is_file():
            ollama()
        acorda()
        m, t = escolhe()
        C = conversa(AD.modelos())
        if m not in C and (A['quer'] or not C):
            casa = Path(os.environ.get('OLLAMA_MODELS') or Path.home())
            casa = next(p for p in (casa, *casa.parents) if p.exists())
            if shutil.disk_usage(casa).free < t + 1e9:
                raise ValueError(
                    f'Falta espaço no disco: a IA precisa de {(t + 1e9) / 1e9:.0f} GB livres.'
                )
            A.update(
                passo='Baixando ' + next((x[1] for x in TODAS if x[0] == m), m), feito=0, total=0
            )
            AD.modelo(dict(modelo=m), A)
        A.update(
            passo='Pronto. Pode perguntar.',
            ligar=next((n for n in (m, m + ':latest') if n in (AD.modelos() or ())), ''),
        )
        PEDIDO.unlink(missing_ok=True)
    except ValueError as e:
        A['erro'] = str(e)
    except OSError, urllib.error.URLError, KeyError, subprocess.TimeoutExpired:
        A['erro'] = (
            'A internet caiu ou o site não respondeu. Clique de novo: o que já baixou da IA continua de onde parou.'
        )
    finally:
        A['vivo'] = False


def comeca(quer=''):
    if quer and quer not in {x[0] for x in TODAS} and quer not in ACHADAS:
        raise ValueError('IA desconhecida.')
    with TR:
        if A['vivo']:
            raise ValueError('Espere a outra terminar de baixar.')
        A['quer'] = quer
        if not escolhe():
            raise ValueError('Este PC tem pouca memória para uma IA local. Use uma IA da internet.')
        A.update(vivo=True, ligar='', erro='', passo='Começando', feito=0, total=0, para=False)
    threading.Thread(target=trabalha, daemon=True).start()


def ao_ligar():
    """O instalador deixa este aviso quando a pessoa marcou "Baixar tambem a IA"."""
    if PEDIDO.exists():
        try:
            comeca()
        except ValueError:
            PEDIDO.unlink(missing_ok=True)  # PC fraco: a tela explica e oferece a IA da internet
