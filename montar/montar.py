"""Monta o Elefante Y para outras pessoas: py -3.14 -X utf8 distribuicao/montar.py
Leva: Python enxuto, programa, peca de pesquisa e banco de demonstracao FEITO DO ZERO (nunca o banco em uso, que pode ter coisa pessoal)."""
import importlib.metadata as M, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
A = Path(__file__).parent; R = A.parent; S = A/'Elefante Y'; W = Path('D:/OpenWebUI/venv/Lib/site-packages'); B = Path(sys.base_prefix); CSC = r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
FORA = shutil.ignore_patterns('__pycache__', '*.pyc', 'test', 'tests', 'idlelib', 'tkinter', 'turtledemo', 'ensurepip', 'site-packages', 'pydoc_data', 'lib2to3', 'venv', '_tkinter*', 'tcl*', 'tk8*', 'tk9*', '_test*', '*.pdb')
if S.exists(): shutil.rmtree(S)
P = S/'python'; P.mkdir(parents=True)
for f in ('python.exe', 'pythonw.exe', 'python3.dll', 'python314.dll', 'vcruntime140.dll', 'vcruntime140_1.dll', 'LICENSE.txt'): shutil.copy2(B/f, P)
shutil.copytree(B/'Lib', P/'Lib', ignore=FORA); shutil.copytree(B/'DLLs', P/'DLLs', ignore=FORA); SP = P/'Lib/site-packages'; SP.mkdir()
def leva(nome, base):
    d = next(x for x in M.distributions(path=[str(base)]) if x.metadata['Name'].lower().replace('_', '-') == nome)
    for f in d.files:
        if '..' in f.parts or '__pycache__' in f.parts or not (base/f).exists(): continue
        (SP/f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(base/f, SP/f)
    return f"{d.metadata['Name']} {d.version} - {d.metadata.get('License-Expression') or (d.metadata.get('License') or '').splitlines()[0:1] or 'ver a pasta dele'}"
import lxml; L = [leva(n, W) for n in ('ddgs', 'primp', 'httpx', 'httpcore', 'h11', 'h2', 'hpack', 'hyperframe', 'anyio', 'idna', 'certifi', 'socksio', 'fake-useragent', 'typing-extensions', 'youtube-transcript-api', 'defusedxml', 'requests', 'urllib3', 'charset-normalizer')]+[leva(n, Path(lxml.__file__).parents[1]) for n in ('lxml', 'click', 'colorama')]
T = S/'ferramentas/telinha'; T.mkdir(parents=True)
for f in (R/'ferramentas/telinha').glob('*'):
    if f.is_file() and f.suffix in ('.py', '.pyw', '.html', '.ico'): shutil.copy2(f, T)
Y = S/'ferramentas/elefante-y-1.1'; shutil.copytree(R/'ferramentas/elefante-y-1.1', Y, ignore=shutil.ignore_patterns('__pycache__', '*.banco'))
shutil.copy2(T/'elefante-y.ico', S); (S/'bancos').mkdir(); b = S/'bancos/demonstracao.banco'
for g in ('Enem - literatura', 'Faculdade - 1o semestre', 'Aeronautica'): subprocess.run([sys.executable, '-X', 'utf8', str(Y/'banco.py'), str(b), 'guardar', str(R/'bancos/acervo'/g), '--galho', g], check=True, capture_output=True)
if (R/'bancos/ligacoes.json').exists(): shutil.copy2(R/'bancos/ligacoes.json', S/'bancos')
(S/'LICENCAS.txt').write_text('Elefante Y usa estas pecas de outras pessoas:\nPython 3.14 - licenca PSF (python/LICENSE.txt)\n'+'\n'.join(L)+'\n\nTextos de demonstracao: Wikipedia (CC BY-SA 4.0), Projeto Gutenberg (dominio publico) e SciELO (CC BY-NC-SA: nao pode vender). A fonte esta no comeco de cada texto.\n', 'utf-8')
subprocess.run([CSC, '/nologo', '/codepage:65001', '/target:winexe', '/win32icon:'+str(S/'elefante-y.ico'), '/r:System.Windows.Forms.dll', '/out:'+str(S/'Elefante Y.exe'), str(A/'abridor.cs')], check=True)
PESSOAL = '|'.join([re.escape(os.environ['USERNAME']), r'C:[\\/]Users']+[re.escape(l) for l in ((A/'pessoal.txt').read_text('utf-8').split() if (A/'pessoal.txt').exists() else [])])  # pessoal.txt fica so aqui, fora do repositorio
ruim = [f for f in S.rglob('*') if f.is_file() and f.suffix in ('.py', '.pyw', '.html', '.txt', '.json') and 'python' not in f.relative_to(S).parts and re.search(PESSOAL, f.read_text('utf-8', 'ignore'), re.I)]
if ruim: sys.exit('PAROU: dado pessoal em '+', '.join(map(str, ruim)))
z = A/'pacote.zip'; z.unlink(missing_ok=True)
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as k:
    for f in sorted(S.rglob('*')):
        if f.is_file() and '__pycache__' not in f.parts: k.write(f, f.relative_to(S).as_posix())
subprocess.run([CSC, '/nologo', '/codepage:65001', '/target:winexe', '/win32icon:'+str(S/'elefante-y.ico'), '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll', '/r:System.IO.Compression.dll', '/r:System.IO.Compression.FileSystem.dll', '/r:Microsoft.CSharp.dll', '/r:System.Core.dll', '/res:'+str(z)+',pacote.zip', '/out:'+str(A/'Instalar Elefante Y.exe'), str(A/'instalador.cs')], check=True)
z.unlink(); print('pasta', sum(f.stat().st_size for f in S.rglob('*') if f.is_file())//2**20, 'MB | instalador', (A/'Instalar Elefante Y.exe').stat().st_size//2**20, 'MB')
