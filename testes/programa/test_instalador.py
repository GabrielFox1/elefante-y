"""O instalador de verdade, com um pacote de mentira: ou troca tudo, ou não muda nada."""

import ctypes
import json
import re
import subprocess
import time
import zipfile
from pathlib import Path

import pytest

FONTE = Path(__file__).parents[2] / 'distribuicao/instalador.cs'
CSC = Path(r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe')
PECAS = ['System.Windows.Forms', 'System.Drawing', 'System.IO.Compression']
PECAS += ['System.IO.Compression.FileSystem', 'Microsoft.CSharp', 'System.Core']
CODIGOS = [f'ferramentas/telinha/p{n}.py' for n in range(6)]
SEM_JANELA = 0x08000000
TODOS = '*S-1-1-0'  # o grupo "Todos", em qualquer idioma do Windows
pytestmark = pytest.mark.skipif(not CSC.exists(), reason='precisa do compilador do Windows')


@pytest.fixture(scope='module')
def exe(tmp_path_factory):
    pasta = tmp_path_factory.mktemp('instalador')
    nome = re.search(r'NOME="([^"]+)"', FONTE.read_text('utf-8'))[1]
    with zipfile.ZipFile(pasta / 'pacote.zip', 'w') as z:
        for codigo in CODIGOS:
            z.writestr(codigo, 'novo')
        z.writestr(nome + '.exe', 'novo')
        z.writestr('python/python.exe', 'novo')
        z.writestr('versao.json', json.dumps({'modo': 'guardador', 'versao': '2'}))
        z.writestr('bancos/demonstracao.banco', 'novo')
        z.writestr('bancos/ligacoes.json', 'novo')
    comando = [str(CSC), '/nologo', '/codepage:65001', '/target:winexe']
    comando += [f'/r:{peca}.dll' for peca in PECAS]
    comando += [f'/res:{pasta / "pacote.zip"},pacote.zip', f'/out:{pasta / "i.exe"}', str(FONTE)]
    r = subprocess.run(comando, capture_output=True, text=True, errors='replace')
    assert r.returncode == 0, r.stdout
    return pasta / 'i.exe'


@pytest.fixture
def instalado(exe, tmp_path):
    """Uma versão antiga já instalada, com coisas da pessoa."""
    d = tmp_path / 'inst ção'
    assert roda(exe, d) == 0
    for f in d.rglob('*'):
        if f.is_file() and f.name != 'versao.json':
            f.write_text('velho', 'utf-8')
    (d / 'versao.json').write_text(json.dumps({'modo': 'junto', 'versao': '1'}), 'utf-8')
    (d / 'pecas/x').mkdir(parents=True)
    (d / 'pecas/x/a.txt').write_text('velho', 'utf-8')
    return d


def roda(exe, d, *resto):
    comando = [str(exe), '/teste', str(d), *resto]
    return subprocess.run(comando, timeout=60, creationflags=SEM_JANELA).returncode


def conteudo(d):
    return {f.relative_to(d).as_posix(): f.read_text('utf-8') for f in d.rglob('*') if f.is_file()}


def prende(arquivo):
    """Como um antivírus: lê e não deixa trocar. Devolve a função que solta."""
    k = ctypes.windll.kernel32
    k.CreateFileW.restype = ctypes.c_void_p
    h = k.CreateFileW(str(arquivo), 0x80000000, 1, None, 3, 0, None)
    return lambda: k.CloseHandle(ctypes.c_void_p(h))


def test_atualiza_e_deixa_o_que_e_da_pessoa(exe, instalado):
    assert roda(exe, instalado) == 0
    c = conteudo(instalado)
    assert all(c[x] == 'novo' for x in CODIGOS)
    assert c['bancos/demonstracao.banco'] == c['bancos/ligacoes.json'] == 'velho'
    assert c['pecas/x/a.txt'] == 'velho'
    assert json.loads(c['versao.json']) == {'modo': 'junto', 'versao': '2'}
    assert not (instalado / 'temp-instalar').exists()


@pytest.mark.parametrize('zero', [(), ('zero',)])
def test_arquivo_preso_nao_deixa_metade_nova(exe, instalado, zero):
    """Já falhou: 17 arquivos ficavam novos e 10 velhos."""
    antes = conteudo(instalado)
    solta = prende(instalado / CODIGOS[3])
    try:
        assert roda(exe, instalado, *zero) == 1
    finally:
        solta()
    assert conteudo(instalado) == antes
    assert 'continua como era' in Path(f'{instalado}-erro.txt').read_text('utf-8')
    assert roda(exe, instalado) == 0


def test_acesso_negado_por_pouco_tempo_tambem_tenta_de_novo(exe, instalado):
    pasta, preso = instalado / 'ferramentas/telinha', instalado / CODIGOS[3]
    for lugar, regra in ((pasta, 'DC'), (preso, 'DE,W')):
        subprocess.run(
            ['icacls', str(lugar), '/deny', f'{TODOS}:({regra})'], check=True, capture_output=True
        )
    p = subprocess.Popen([str(exe), '/teste', str(instalado)], creationflags=SEM_JANELA)
    try:
        time.sleep(2.5)
        ainda_tentando = p.poll() is None
    finally:
        for lugar in (preso, pasta):
            subprocess.run(['icacls', str(lugar), '/remove:d', TODOS], capture_output=True)
    assert ainda_tentando
    assert p.wait(30) == 0
    assert conteudo(instalado)[CODIGOS[3]] == 'novo'


@pytest.mark.parametrize(
    'argumentos',
    [['C:/Program Files/Git/teste', 'x'], ['/teste'], ['/teste', 'x', 'y'], ['/nada'], ['/foto']],
)
def test_argumento_desconhecido_sai_sem_abrir_janela(exe, tmp_path, argumentos):
    """Já falhou: o Git Bash trocou "/teste" por um caminho, e a janela abriu na tela da pessoa."""
    r = subprocess.run([str(exe), *argumentos], cwd=tmp_path, timeout=10)  # com janela, não sairia
    assert r.returncode == 2 and not list(tmp_path.iterdir())


def test_do_zero_tira_as_pecas_e_deixa_os_bancos(exe, instalado):
    assert roda(exe, instalado, 'zero') == 0
    c = conteudo(instalado)
    assert 'pecas/x/a.txt' not in c and c['bancos/ligacoes.json'] == 'velho'
    # o pacote agora traz O Anacoreta: quem tinha continua com ele, mesmo do zero
    assert json.loads(c['versao.json'])['modo'] == 'junto'


def modo(d):
    return json.loads((d / 'versao.json').read_text('utf-8'))['modo']


def test_caixinha_do_anacoreta(exe, tmp_path):
    """Marcada liga; desmarcada não; e atualizar nunca liga sozinho para quem não quis."""
    com, sem = tmp_path / 'com', tmp_path / 'sem'
    assert roda(exe, com) == 0 and modo(com) == 'junto'
    assert roda(exe, sem, 'so') == 0 and modo(sem) == 'guardador'
    assert roda(exe, sem) == 0 and modo(sem) == 'guardador'
    assert roda(exe, com) == 0 and modo(com) == 'junto'


def test_banco_que_sumiu_nao_apaga_as_ligacoes(exe, instalado):
    (instalado / 'bancos/demonstracao.banco').unlink()
    assert roda(exe, instalado) == 0
    c = conteudo(instalado)
    assert c['bancos/demonstracao.banco'] == 'novo' and c['bancos/ligacoes.json'] == 'velho'


def test_faltou_luz_no_meio(exe, instalado):
    """Sobrou um arquivo antigo guardado: a próxima instalação começa devolvendo ele."""
    guardado = instalado / 'temp-instalar/a' / CODIGOS[0]
    antes = conteudo(instalado)
    guardado.parent.mkdir(parents=True)
    guardado.write_text('velho', 'utf-8')
    (instalado / CODIGOS[0]).write_text('novo', 'utf-8')
    solta = prende(instalado / CODIGOS[5])
    try:
        assert roda(exe, instalado) == 1
    finally:
        solta()
    assert conteudo(instalado) == antes
