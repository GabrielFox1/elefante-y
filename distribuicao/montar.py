"""Monta os downloads para outras pessoas: py -3.14 -X utf8 distribuicao/montar.py guardador|eremita|junto
guardador = Elefante Y sozinho, sem IA; eremita = so a pesquisa com IA; junto = os dois. Mesmo codigo; muda o versao.json e o que vai dentro.
Leva: Python enxuto, programa, peca de pesquisa e banco de demonstracao FEITO DO ZERO (nunca o banco em uso, que pode ter coisa pessoal)."""

import importlib.metadata as M
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

A = Path(__file__).parent
R = A.parent
PEDIDO = sys.argv[1] if len(sys.argv) > 1 else 'unico'
MODO = (
    'junto' if PEDIDO == 'unico' else PEDIDO
)  # unico: o que vai para as pessoas, um instalador so
NOME, ARQ, PORTA = dict(
    unico=('Elefante Y', 'Elefante-Y', 8770),
    guardador=('Elefante Y', 'Elefante-Y-sem-IA', 8770),
    eremita=('O Anacoreta', 'O-Anacoreta', 8768),
    junto=('Elefante Y e O Anacoreta', 'Elefante-Y-e-O-Anacoreta', 8769),
)[PEDIDO]
S = A / 'pacotes' / ARQ
SAIDA = A / 'pacotes' / f'Instalar-{ARQ}.exe'
W = Path('D:/OpenWebUI/venv/Lib/site-packages')
B = Path(sys.base_prefix)
CSC = r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
FORA = shutil.ignore_patterns(
    '__pycache__',
    '*.pyc',
    'test',
    'tests',
    'idlelib',
    'tkinter',
    'turtledemo',
    'ensurepip',
    'site-packages',
    'pydoc_data',
    'lib2to3',
    'venv',
    '_tkinter*',
    'tcl*',
    'tk8*',
    'tk9*',
    '_test*',
    '*.pdb',
)
VERSAO = '1.2.0'  # mudar a cada publicacao: e por ela que o programa sabe que ha versao nova


def fonte(n):
    f = A / 'pacotes' / f'{ARQ}-{n}'
    x = (
        (A / n)
        .read_text('utf-8')
        .replace('Instalar o Elefante Y', 'Instalar ' + NOME)
        .replace('Elefante Y', NOME)
    )
    x = x.replace('COM_IA=true', 'COM_IA=' + ('false' if MODO == 'guardador' else 'true')).replace(
        'VERSAO="0.0.0"', f'VERSAO="{VERSAO}"'
    )
    # o que aparece em Propriedades, Detalhes: quem fez, o que e e qual versao
    titulo = 'Instalador do ' + NOME if n == 'instalador.cs' else NOME
    ficha = (
        f'[assembly:System.Reflection.AssemblyTitle("{titulo}")]'
        f'[assembly:System.Reflection.AssemblyProduct("{NOME}")]'
        '[assembly:System.Reflection.AssemblyCompany("GabrielFox1")]'
        '[assembly:System.Reflection.AssemblyCopyright("GabrielFox1. GPL 3 ou posterior")]'
        '[assembly:System.Reflection.AssemblyDescription("https://github.com/GabrielFox1/elefante-y")]'
        f'[assembly:System.Reflection.AssemblyVersion("{VERSAO}.0")]'
        f'[assembly:System.Reflection.AssemblyFileVersion("{VERSAO}.0")]'
    )
    linhas = x.split('\n')
    ultima = max(i for i, l in enumerate(linhas[:12]) if l.startswith('using '))
    linhas[ultima] += ficha
    x = '\n'.join(linhas)
    f.write_text(x, 'utf-8')
    return str(f)


if S.exists():
    shutil.rmtree(S)
P = S / 'python'
P.mkdir(parents=True)
for f in (
    'python.exe',
    'pythonw.exe',
    'python3.dll',
    'python314.dll',
    'vcruntime140.dll',
    'vcruntime140_1.dll',
    'LICENSE.txt',
):
    shutil.copy2(B / f, P)
shutil.copytree(B / 'Lib', P / 'Lib', ignore=FORA)
shutil.copytree(B / 'DLLs', P / 'DLLs', ignore=FORA)
SP = P / 'Lib/site-packages'
SP.mkdir()


def leva(nome, base):
    d = next(
        x
        for x in M.distributions(path=[str(base)])
        if x.metadata['Name'].lower().replace('_', '-') == nome
    )
    for f in d.files:
        if '..' in f.parts or '__pycache__' in f.parts or not (base / f).exists():
            continue
        (SP / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(base / f, SP / f)
    m = d.metadata
    licenca = m.get('License-Expression') or (m.get('License') or '').split('\n')[0]
    if licenca in ('', 'UNKNOWN'):  # alguns só dizem a licença na classificação
        licenca = next(c for c in m.get_all('Classifier') if c.startswith('License')).split(' :: ')[
            -1
        ]
    pasta = next(f.parts[0] for f in d.files if f.parts[0].endswith('.dist-info'))
    extra = A / 'licencas-que-faltavam' / f'{nome}-LICENSE.txt'
    if extra.exists():
        shutil.copy2(extra, SP / pasta / 'LICENSE')
    if not any(re.search('licen|copying', f.name, re.I) for f in (SP / pasta).rglob('*')):
        sys.exit(f'PAROU: {nome} foi sem o texto da licença')
    return f"- {m['Name']} {d.version}: {licenca}. https://pypi.org/project/{m['Name']}/"


import lxml

L = (
    []
    if MODO == 'guardador'
    else [
        leva(n, W)
        for n in (
            'ddgs',
            'primp',
            'httpx',
            'httpcore',
            'h11',
            'h2',
            'hpack',
            'hyperframe',
            'anyio',
            'idna',
            'certifi',
            'socksio',
            'fake-useragent',
            'typing-extensions',
            'youtube-transcript-api',
            'defusedxml',
            'requests',
            'urllib3',
            'charset-normalizer',
        )
    ]
    + [leva(n, Path(lxml.__file__).parents[1]) for n in ('lxml', 'click', 'colorama')]
)
T = S / 'ferramentas/telinha'
T.mkdir(parents=True)
for f in (R / 'ferramentas/telinha').glob('*'):
    if (
        f.is_file()
        and f.suffix in ('.py', '.pyw', '.html', '.ico')
        or f.name
        in (
            'catalogo.json',
            'catalogo-extras.json',
            'exemplos.json',
            'pacotes-prontos.json',
            'enem-assuntos.json',
            'poder.mp3',
        )
        or f.name == 'abertura-eremita.js'
        and MODO != 'guardador'
    ):
        shutil.copy2(f, T)
(T / 'tela.html').write_text(
    (R / 'ferramentas/telinha-vidro/tela.html')
    .read_text('utf-8')
    .replace('AGUENTO SIM!', 'AGUENTO SIM!'),
    'utf-8',
    newline='\n',
)  # a tela sempre sai da fonte; sem palavrao para os outros
Y = S / 'ferramentas/elefante-y-1.2'
shutil.copytree(
    R / 'ferramentas/elefante-y-1.2', Y, ignore=shutil.ignore_patterns('__pycache__', '*.banco')
)
shutil.copy2(T / 'elefante-y.ico', S)
(S / 'bancos').mkdir()
b = S / 'bancos/demonstracao.banco'
(S / 'versao.json').write_text(
    json.dumps(dict(modo=MODO, nome=NOME, porta=PORTA, versao=VERSAO), ensure_ascii=False), 'utf-8'
)
# vem LIMPO: nenhum texto de exemplo. A pessoa só vê o que ela mesma guardou
subprocess.run(
    [
        sys.executable,
        '-X',
        'utf8',
        '-c',
        'import sys; sys.path.insert(0, sys.argv[1]); import banco; banco.Banco(sys.argv[2], criar=True).fecha()',
        str(Y),
        str(b),
    ],
    check=True,
)
# um texto so, que ensina a usar. Atualizar nunca mexe em bancos: apagado, nao volta
inicial = A / 'pacotes/Como usar.txt'
shutil.copy2(A / 'texto-inicial.txt', inicial)
subprocess.run(
    [
        sys.executable,
        '-X',
        'utf8',
        str(Y / 'banco.py'),
        str(b),
        'guardar',
        str(inicial),
        '--galho',
        'Comece aqui',
    ],
    check=True,
    stdout=subprocess.DEVNULL,
)
inicial.unlink()
(S / 'bancos/ligacoes.json').write_text('{"prox": 1, "itens": []}', 'utf-8')
(S / 'bancos/escolhas.json').write_text(
    '{}', 'utf-8'
)  # instalacao nova comeca no padrao, e nao com sobras de outra
(S / 'bancos/sem-exemplos.txt').write_text('Este programa veio sem textos de exemplo.\n', 'utf-8')
# complemento: as pecas de O Anacoreta, para o Elefante Y sozinho puxar do GitHub. Monte o eremita antes do guardador
import hashlib

COMP = A / 'pacotes/O-Anacoreta-complemento.zip'
REPO = 'GabrielFox1/elefante-y'
VER = 'v1.2'
if MODO == 'eremita':
    with zipfile.ZipFile(COMP, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as k:
        for f in sorted(SP.rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts:
                k.write(f, 'pecas/' + f.relative_to(SP).as_posix())
ct = json.loads((T / 'catalogo.json').read_text('utf-8'))
if COMP.exists() and PEDIDO != 'unico':
    ct[0]['arquivos'] = [
        dict(
            url=f'https://github.com/{REPO}/releases/download/{VER}/{COMP.name}',
            sha256=hashlib.sha256(COMP.read_bytes()).hexdigest(),
            tam=COMP.stat().st_size,
        )
    ]
(T / 'catalogo.json').write_text(json.dumps(ct, ensure_ascii=False), 'utf-8')
for f in ('LICENSE', 'CREDITOS-E-PERMISSOES.md'):
    shutil.copy2(A / f, S)
shutil.copytree(R / 'como-usar', S / 'como-usar')
CREDITOS = [
    f'CRÉDITOS DE {NOME.upper()}',
    'Projeto idealizado e dirigido por GabrielFox1. https://github.com/GabrielFox1/elefante-y',
    'Licença do projeto: GPL 3 ou posterior (arquivo LICENSE).',
    '',
    'PEÇAS DE OUTRAS PESSOAS QUE VÊM JUNTO',
    'Cada uma continua com a licença dela. O texto completo vai na pasta de cada peça.',
    '',
    '- Python 3.14: PSF-2.0. https://www.python.org (python/LICENSE.txt)',
    '  Dentro dele: OpenSSL (Apache-2.0), SQLite (domínio público), libffi (MIT), zlib (Zlib) e o vcruntime da Microsoft.',
]
if L:
    CREDITOS += ['', 'Pesquisa na internet (python/Lib/site-packages):', *L]
    CREDITOS += ['  O primp junta mais de 200 peças menores, listadas na pasta dele, em "sboms".']
if MODO != 'eremita':
    CREDITOS += [
        '',
        'Leitor de PDF:',
        '- pypdf 7.2.0: BSD-3-Clause. https://pypi.org/project/pypdf/',
    ]
CREDITOS += [
    '',
    'BAIXADO DEPOIS, DO SITE OFICIAL, SÓ SE VOCÊ QUISER',
    'O Ollama, as IAs e as ferramentas da aba Ferramentas não vêm no pacote. O site e a licença aparecem ao lado de cada uma.',
]
(S / 'LICENCAS.txt').write_text('\n'.join(CREDITOS) + '\n', 'utf-8')
subprocess.run(
    [
        CSC,
        '/nologo',
        '/codepage:65001',
        '/target:winexe',
        '/win32icon:' + str(S / 'elefante-y.ico'),
        '/r:System.Windows.Forms.dll',
        '/out:' + str(S / (NOME + '.exe')),
        fonte('abridor.cs'),
    ],
    check=True,
)
PESSOAL = '|'.join(
    [re.escape(os.environ['USERNAME']), r'C:[\\/]Users']
    + [
        re.escape(l)
        for l in (
            (A / 'pessoal.txt').read_text('utf-8').split() if (A / 'pessoal.txt').exists() else []
        )
    ]
)  # pessoal.txt fica so aqui, fora do repositorio
ruim = [
    f
    for f in S.rglob('*')
    if f.is_file()
    and f.suffix in ('.py', '.pyw', '.html', '.js', '.txt', '.json', '.md')
    and 'python' not in f.relative_to(S).parts
    and re.search(
        PESSOAL, f.read_text('utf-8', 'ignore').replace(REPO, '').replace('GabrielFox1', ''), re.I
    )
]
if ruim:
    sys.exit('PAROU: dado pessoal em ' + ', '.join(map(str, ruim)))
z = A / 'pacotes' / f'{ARQ}.zip'
z.unlink(missing_ok=True)
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as k:
    for f in sorted(S.rglob('*')):
        if f.is_file() and '__pycache__' not in f.parts:
            k.write(f, f.relative_to(S).as_posix())
subprocess.run(
    [
        CSC,
        '/nologo',
        '/codepage:65001',
        '/target:winexe',
        '/win32icon:' + str(S / 'elefante-y.ico'),
        '/r:System.Windows.Forms.dll',
        '/r:System.Drawing.dll',
        '/r:System.IO.Compression.dll',
        '/r:System.IO.Compression.FileSystem.dll',
        '/r:Microsoft.CSharp.dll',
        '/r:System.Core.dll',
        '/res:' + str(z) + ',pacote.zip',
        '/out:' + str(SAIDA),
        fonte('instalador.cs'),
    ],
    check=True,
)
z.unlink()
[f.unlink() for f in (A / 'pacotes').glob(ARQ + '-*.cs')]
print(
    NOME,
    '| pasta',
    sum(f.stat().st_size for f in S.rglob('*') if f.is_file()) // 2**20,
    'MB | instalador',
    SAIDA.stat().st_size // 2**20,
    'MB',
)
