"""O servidor de verdade, numa pasta de mentira: um banco pequeno, sem IA e sem internet.

Confere cada endereco nos tres modos (junto, guardador, eremita): o que responde e o que recusa.
"""

import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

RAIZ = Path(__file__).parents[2]
PORTAS = {'junto': 18767, 'guardador': 18768, 'eremita': 18769}
SEM_JANELA = 0x08000000


class Programa:
    def __init__(self, pasta, modo):
        self.pasta, self.modo, self.porta = pasta, modo, PORTAS[modo]
        self.url = f'http://127.0.0.1:{self.porta}'

    def pede(self, caminho, dados=None, **cabecalhos):
        """Devolve (codigo, corpo). O corpo vira objeto quando e JSON."""
        corpo = None if dados is None else json.dumps(dados).encode()
        if dados is not None:
            cabecalhos = {'Content-Type': 'application/json', 'Origin': self.url, **cabecalhos}
        pedido = urllib.request.Request(self.url + caminho, corpo, cabecalhos)
        try:
            with urllib.request.urlopen(pedido, timeout=40) as r:
                codigo, texto = r.status, r.read()
        except urllib.error.HTTPError as e:
            codigo, texto = e.code, e.read()
        try:
            return codigo, json.loads(texto)
        except ValueError:
            return codigo, texto


def monta(pasta, modo):
    telinha = pasta / 'ferramentas/telinha'
    banco = pasta / 'ferramentas/elefante-y-1.2'
    telinha.mkdir(parents=True)
    for f in (RAIZ / 'ferramentas/telinha').iterdir():
        if f.is_file() and f.suffix in ('.py', '.html', '.js', '.json', '.mp3'):
            shutil.copy2(f, telinha)
    shutil.copytree(
        RAIZ / 'ferramentas/elefante-y-1.2',
        banco,
        ignore=shutil.ignore_patterns('__pycache__', 'antigos', '*.banco'),
    )
    shutil.copytree(RAIZ / 'como-usar', pasta / 'como-usar')
    (pasta / 'bancos').mkdir()
    versao = {'modo': modo, 'nome': 'Elefante Y', 'porta': PORTAS[modo], 'versao': '0.0.1'}
    (pasta / 'versao.json').write_text(json.dumps(versao), 'utf-8')
    texto = pasta / 'gato.txt'
    texto.write_text('O gato azul subiu no telhado da casa velha.\n', 'utf-8')
    comando = [sys.executable, '-X', 'utf8', str(banco / 'banco.py')]
    comando += [
        str(pasta / 'bancos/demonstracao.banco'),
        'guardar',
        str(texto),
        '--galho',
        'Bichos',
    ]
    subprocess.run(comando, check=True, capture_output=True)


@pytest.fixture(scope='module', params=list(PORTAS))
def programa(request, tmp_path_factory):
    pasta = tmp_path_factory.mktemp(request.param)
    monta(pasta, request.param)
    servidor = subprocess.Popen(
        [sys.executable, '-X', 'utf8', str(pasta / 'ferramentas/telinha/servidor.py')],
        creationflags=SEM_JANELA,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    p = Programa(pasta, request.param)
    for _ in range(80):
        try:
            p.pede('/info')
            break
        except OSError:
            time.sleep(0.25)
    yield p
    servidor.kill()
    servidor.wait()


def test_pagina_inicial_sabe_o_modo(programa):
    codigo, pagina = programa.pede('/')
    assert codigo == 200
    assert f'data-modo="{programa.modo}"'.encode() in pagina


def test_info(programa):
    codigo, info = programa.pede('/info')
    assert codigo == 200
    assert info['modo'] == programa.modo and info['livros'] >= 1 and info['normal'] > 40


@pytest.mark.parametrize(
    'caminho, campo',
    [
        ('/buscar?q=gato+telhado', None),
        ('/sites', 'pode'),
        ('/fontes', None),
        ('/textos-apagados', None),
        ('/conversas', None),
        ('/conversas?apagadas=1', None),
        ('/adicionar', 'itens'),
        ('/mapa', 'nos'),
        ('/nuvem', 'servicos'),
        ('/como-usar', 'textos'),
        ('/ias', 'ias'),
        ('/traduz?d=1&a=1&z=1', None),
        ('/abrir?d=D1&a=1', 'texto'),
    ],
)
def test_enderecos_de_leitura(programa, caminho, campo):
    codigo, corpo = programa.pede(caminho)
    assert codigo == 200, caminho
    assert isinstance(corpo, (dict, list))
    if campo:
        assert campo in corpo


def test_som(programa):
    codigo, som = programa.pede('/som')
    assert codigo == 200 and len(som) > 1000


@pytest.mark.parametrize(
    'caminho, codigo',
    [
        ('/nada', 404),
        ('/../servidor.py', 404),
        ('/abrir?d=x&a=1', 404),
        ('/abrir?d=D1', 404),
        ('/conversa?id=../../x', 404),
        ('/traduz?d=a', 400),
        ('/traduz', 400),
    ],
)
def test_leitura_estranha_e_recusada(programa, caminho, codigo):
    assert programa.pede(caminho)[0] == codigo


def test_enderecos_de_cada_modo(programa):
    assert programa.pede('/biblioteca')[0] == (404 if programa.modo == 'eremita' else 200)
    assert programa.pede('/ia-pronta')[0] == (404 if programa.modo == 'guardador' else 200)
    guarda, _ = programa.pede('/guardar', {'titulo': '', 'texto': ''})
    assert guarda == (404 if programa.modo == 'eremita' else 200)
    conversa, _ = programa.pede('/conversa', {'id': 'x', 'apagar': True})
    assert conversa == (404 if programa.modo == 'guardador' else 200)


def test_outro_site_nao_manda_no_programa(programa):
    assert programa.pede('/guardar', {'texto': 'x'}, Origin='https://golpe.com')[0] == 403
    assert programa.pede('/guardar', {'texto': 'x'}, **{'Content-Type': 'text/plain'})[0] == 403
    assert programa.pede('/info', Host='golpe.com')[0] == 403


def test_outro_site_nao_ocupa_a_busca(programa):
    de_fora = {'Sec-Fetch-Site': 'cross-site'}
    assert programa.pede('/buscar?q=gato', **de_fora)[0] == 403
    assert programa.pede('/', **de_fora)[0] == 200  # um link para o programa ainda abre
    assert programa.pede('/buscar?q=gato', **{'Sec-Fetch-Site': 'same-origin'})[0] == 200


def test_a_tela_nao_entra_na_moldura_de_outro_site(programa):
    with urllib.request.urlopen(programa.url, timeout=20) as r:
        assert r.headers['X-Frame-Options'] == 'DENY'


def test_abrir_duas_vezes_liga_um_so(programa):
    segundo = [
        sys.executable,
        '-X',
        'utf8',
        str(programa.pasta / 'ferramentas/telinha/servidor.py'),
    ]
    r = subprocess.run(segundo, creationflags=SEM_JANELA, capture_output=True, timeout=30)
    assert r.returncode == 0 and not r.stderr
    assert programa.pede('/info')[0] == 200


def test_pedido_desconhecido(programa):
    assert programa.pede('/inventado', {'a': 1})[0] == 400
    codigo, corpo = programa.pede('/apagar', {'d': 'D1; del'})
    assert codigo == 200 and corpo == {'ok': False, 'aviso': 'Texto desconhecido.'}
    for caminho in ('/adicionar', '/nuvem', '/biblioteca'):
        codigo, corpo = programa.pede(caminho, {'acao': 'inventada'})
        if codigo != 404:
            assert corpo == {'ok': False, 'aviso': 'Não entendi o pedido.'}


def test_pedido_grande_demais(programa):
    codigo, corpo = programa.pede('/guardar', {'texto': 'a' * 9_100_000})
    assert codigo == 413 and not corpo['ok']


def test_conversar_sem_pergunta_ou_sem_ia(programa):
    if programa.modo == 'guardador':
        assert programa.pede('/conversar', {'pergunta': 'oi'})[0] == 404
        return
    assert programa.pede('/conversar', {'pergunta': ' '})[0] == 400
    codigo, corpo = programa.pede('/conversar', {'pergunta': 'oi', 'ia': 'nao-existe:1b'})
    assert codigo == 200 and 'problema' in json.dumps(corpo)


def test_guarda_acha_apaga_e_recupera(programa):
    if programa.modo == 'eremita':
        pytest.skip('O Anacoreta sozinho nao guarda textos')
    frase = 'O rinoceronte roxo mora na varanda da biblioteca.'
    _, r = programa.pede('/guardar', {'titulo': 'Prova', 'texto': frase})
    assert r['ok'], r
    achados = json.dumps(programa.pede('/buscar?q=rinoceronte+varanda')[1], ensure_ascii=False)
    assert 'rinoceronte' in achados
    nos = programa.pede('/mapa')[1]['nos']
    doc = next(n['doc'] for n in nos if n['nome'].startswith('Prova'))
    assert programa.pede('/apagar', {'d': doc})[1]['ok']
    assert doc not in json.dumps(programa.pede('/mapa')[1]['nos'])
    assert programa.pede('/recuperar', {'d': doc})[1]['ok']


def test_lista_de_sites_confiaveis(programa):
    if programa.modo == 'guardador':
        pytest.skip('sem IA nao ha lista de sites')
    ligado = programa.pede('/sites', {'confiaveis': True})[1]
    assert ligado['ok'] and ligado['so_pode'] and len(ligado['pode']) > 5
    assert not programa.pede('/sites', {'confiaveis': False})[1]['so_pode']


def test_guarda_e_apaga_conversa(programa):
    if programa.modo == 'guardador':
        pytest.skip('sem IA nao ha conversa')
    codigo, r = programa.pede(
        '/conversa', {'id': '', 'msgs': [{'q': 'oi', 'r': 'olá'}], 'titulo': 'Prova'}
    )
    assert codigo == 200, r
    assert isinstance(r, dict)


def test_defeito_vira_aviso_e_nao_derruba(programa):
    """Banco sumiu: a tela recebe um aviso e o programa continua de pe."""
    banco = programa.pasta / 'bancos/demonstracao.banco'
    guardado = banco.rename(banco.with_suffix('.guardado'))
    try:
        codigo, corpo = programa.pede('/info')
        assert codigo == 500 and 'Tente de novo' in corpo['aviso']
        assert programa.pede('/sites')[0] == 200
    finally:
        guardado.rename(banco)
    assert programa.pede('/info')[0] == 200
    assert (programa.pasta / 'bancos/erros.txt').exists()


def test_busca_ao_mesmo_tempo_nao_mistura(programa):
    """A busca desvia o print do programa inteiro: dois pedidos juntos nao podem se misturar."""
    from concurrent.futures import ThreadPoolExecutor

    caminhos = ['/buscar?q=gato+telhado', '/abrir?d=D1&a=1'] * 8
    with ThreadPoolExecutor(8) as fila:
        respostas = list(fila.map(programa.pede, caminhos))
    for caminho, (codigo, corpo) in zip(caminhos, respostas, strict=True):
        assert codigo == 200
        if 'abrir' in caminho:
            assert corpo['texto'].strip() == 'O gato azul subiu no telhado da casa velha.'
        else:
            assert [x['doc'] for x in corpo['itens']] == ['D1']
