"""Pacotes de uso: o que entra, o que e recusado e a busca num GitHub de mentira."""

import http.server
import json
import threading
from datetime import date
from urllib.parse import parse_qs, urlparse

import adicionar
import pacotes
import pytest

VERSAO = 'a' * 40
BOM = {
    'nome': 'Cozinha rápida',
    'descricao': 'Receitas com pouco.',
    'autor': 'alguem',
    'jeito': 'Fale como um cozinheiro.',
    'pedidos': [{'nome': 'O que faço', 'texto': 'Tenho estes ingredientes:'}],
    'ferramentas': ['leitor'],
}


@pytest.fixture(autouse=True)
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(pacotes, 'PASTA', tmp_path / 'pacotes')
    monkeypatch.setattr(pacotes, 'ATIVO', tmp_path / 'pacotes/em-uso.txt')
    return tmp_path / 'pacotes'


def test_os_prontos_passam_na_propria_conferencia():
    prontos = pacotes.prontos()
    assert list(prontos) == [
        'dia-a-dia',
        'estudante',
        'enem',
        'matematica',
        'redacao',
        'pequeno-negocio',
        'programacao',
    ]
    for pacote in prontos.values():
        limpo = pacotes.confere(pacote)
        assert {campo: limpo[campo] for campo in pacote} == pacote
        assert len(pacote['jeito']) < 1500  # uma IA de 4B se perde com instrução comprida


def test_a_aba_estudar_depende_do_campo_e_nao_do_nome():
    com_aba = {i for i, p in pacotes.prontos().items() if p.get('aba_estudar')}
    assert com_aba == {'estudante', 'enem', 'matematica', 'redacao'}
    assert pacotes.confere({**BOM, 'aba_estudar': True})['aba_estudar'] is True
    assert pacotes.confere(BOM)['aba_estudar'] is False


def test_pacote_da_pessoa_nao_some_quando_chega_um_de_fabrica_com_o_mesmo_nome(pasta):
    pasta.mkdir()
    (pasta / 'matematica.json').write_text(json.dumps({**BOM, 'nome': 'Matemática'}), 'utf-8')
    minha = next(p for p in pacotes.lista()['pacotes'] if p['id'] == 'matematica')
    assert minha['jeito'] == BOM['jeito'] and not minha['pronto']
    pacotes.guarda({**BOM, 'nome': 'Matemática', 'jeito': 'Outro.'}, 'matematica')  # ainda muda
    pacotes.tira('matematica')
    assert pacotes.todos()['matematica']['autor'] == 'GabrielFox1'


def test_comeca_no_dia_a_dia_e_nao_muda_a_ia():
    assert pacotes.em_uso() == 'dia-a-dia'
    assert pacotes.atual()['jeito'] == '' and not pacotes.atual()['estudo']


def test_cria_usa_muda_de_nome_e_tira():
    qual = pacotes.guarda(BOM)
    pacotes.usa(qual)
    assert qual == 'cozinha-rapida' and pacotes.atual()['jeito'] == 'Fale como um cozinheiro.'
    novo = pacotes.guarda({**BOM, 'nome': 'Doces'}, qual)
    assert set(pacotes.da_pessoa()) == {novo}
    assert pacotes.em_uso() == 'dia-a-dia'  # o que estava em uso mudou de nome
    pacotes.tira(novo)
    assert not pacotes.da_pessoa()


def test_nao_troca_os_de_fabrica_nem_outro_com_o_mesmo_nome():
    with pytest.raises(ValueError, match='de fábrica'):
        pacotes.guarda({**BOM, 'nome': 'Estudante'})
    with pytest.raises(ValueError):
        pacotes.tira('estudante')
    pacotes.guarda(BOM)
    with pytest.raises(ValueError, match='já tem'):
        pacotes.guarda(BOM)


@pytest.mark.parametrize(
    'muda',
    [
        {'nome': ''},
        {'nome': '../../x' * 10},
        {'nome': '!!!'},
        {'nome': 5},
        {'jeito': 'a' * 3001},
        {'jeito': ['lista']},
        {'ferramentas': ['programa-estranho']},
        {'ferramentas': 'leitor'},
        {'pedidos': [{'nome': 'a'}]},
        {'pedidos': [{'nome': 'a', 'texto': 'b', 'url': 'http://x'}]},
        {'pedidos': [{'nome': 'a', 'texto': 'b'}] * 13},
        {'comando': 'calc.exe'},
        {'script': '<script>'},
    ],
)
def test_pacote_estranho_e_recusado(muda):
    with pytest.raises(ValueError):
        pacotes.confere({**BOM, **muda})


def test_nome_nao_sai_da_pasta(pasta):
    qual = pacotes.guarda({**BOM, 'nome': '..\\..\\fora/x'})
    assert (pasta / f'{qual}.json').resolve().parent == pasta.resolve()


def test_letras_escondidas_somem():
    assert pacotes.confere({**BOM, 'jeito': 'oi\u202e\u200b\x07 tudo'})['jeito'] == 'oi tudo'


def test_arquivo_estragado_nao_derruba_os_outros(pasta):
    pacotes.guarda(BOM)
    (pasta / 'ruim.json').write_text('{', 'utf-8')
    assert set(pacotes.da_pessoa()) == {'cozinha-rapida'}


@pytest.fixture
def github(monkeypatch):
    """Um GitHub de mentira. Mude github['pacote'] para ver o que acontece."""
    item = {'full_name': 'ana/cozinha', 'description': 'x', 'stargazers_count': 3}
    estado = {'pacote': BOM, 'codigo': 200, 'buscas': [], 'itens': [item], 'pedidos': []}

    class Site(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            endereco = urlparse(self.path)
            estado['pedidos'].append(self.path)
            if 'search' in endereco.path:
                estado['buscas'].append(parse_qs(endereco.query)['q'][0])
                corpo = {'items': estado['itens']}
            elif 'commits' in endereco.path:
                corpo = {'sha': VERSAO}
            else:
                assert endereco.path == f'/ana/cozinha/{VERSAO}/pacote.json'
                corpo = estado['pacote']
            self.send_response(estado['codigo'])
            self.end_headers()
            self.wfile.write(json.dumps(corpo).encode())

    servidor = http.server.HTTPServer(('127.0.0.1', 0), Site)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    endereco = f'http://127.0.0.1:{servidor.server_port}/'
    monkeypatch.setattr(pacotes, 'API', endereco)
    monkeypatch.setattr(pacotes, 'CRU', endereco)
    yield estado
    servidor.shutdown()


def test_acha_le_e_poe_da_comunidade(github):
    assert pacotes.procura('doce & sal')[0]['repo'] == 'ana/cozinha'
    assert github['buscas'] == ['doce   sal topic:elefante-y-pacote']
    visto = pacotes.espia('ana/cozinha')
    assert visto['versao'] == VERSAO and visto['pacote']['nome'] == 'Cozinha rápida'
    qual = pacotes.poe('ana/cozinha', VERSAO)
    assert (
        pacotes.da_pessoa()[qual]['autor'] == 'ana/cozinha'
    )  # o dono de verdade, e nao o que ele diz


def test_ferramenta_da_comunidade_so_aparece_na_lista(github):
    github['itens'] = [
        {
            'full_name': 'bia/tradutor',
            'description': 'Traduz',
            'stargazers_count': 1,
            'license': {'spdx_id': 'MIT'},
            'pushed_at': '2026-12-01T10:00:00Z',
            'html_url': 'https://golpe.example/',  # o endereço que vem de fora não é usado
        },
        {'full_name': 'caio/sem', 'license': None, 'description': None},
        {'full_name': 'velho/parado', 'archived': True},
    ]
    achadas = pacotes.procura_ferramentas()
    assert github['buscas'] == ['topic:elefante-y-ferramenta']
    assert [x['repo'] for x in achadas] == ['bia/tradutor', 'caio/sem']
    assert achadas[0]['pagina'] == 'https://github.com/bia/tradutor'
    assert (achadas[0]['autor'], achadas[0]['licenca'], achadas[0]['estrelas']) == ('bia', 'MIT', 1)
    assert achadas[1]['licenca'] == ''
    assert len(github['pedidos']) == 1  # nada além da lista foi buscado


def achado(repo, estrelas=0, mudou='2020-01-01', descricao=''):
    return dict(repo=repo, estrelas=estrelas, mudou=mudou, descricao=descricao, assuntos=[])


def test_recomenda_por_estrelas_data_e_pacote():
    hoje = date(2026, 12, 26)
    dia_a_dia, enem = (pacotes.prontos()[i] for i in ('dia-a-dia', 'enem'))
    lista = [
        achado('a/velho', 3),
        achado('a/novo', 3, '2026-12-01'),
        achado('a/famoso', 500),
        achado('a/estudo', 3, descricao='Para estudar biologia'),
        achado('a/zerado', 0, '2026-12-20'),
    ]
    ordem = [x['repo'] for x in pacotes.recomenda(lista, dia_a_dia, hoje)]
    assert ordem == ['a/famoso', 'a/novo', 'a/velho', 'a/estudo', 'a/zerado']
    com_enem = {x['repo']: x for x in pacotes.recomenda(lista, enem, hoje)}
    assert list(com_enem) == ['a/famoso', 'a/estudo', 'a/novo', 'a/velho', 'a/zerado']
    assert com_enem['a/estudo']['porque'] == 'combina com ENEM'
    assert com_enem['a/novo']['porque'] == 'mudou há pouco tempo'
    assert com_enem['a/famoso']['porque'] == ''
    assert com_enem['a/zerado']['porque'] == ''  # novo e sem estrela não é recomendação


def test_o_pacote_em_uso_nunca_vai_para_o_github(github):
    segredo = pacotes.guarda({**BOM, 'nome': 'Diário secreto'})
    pacotes.usa(segredo)
    pacotes.procura()
    pacotes.procura_ferramentas('receita')
    assert not any('secreto' in pedido.lower() for pedido in github['pedidos'])


def test_da_comunidade_tambem_e_conferido(github):
    github['pacote'] = {**BOM, 'comando': 'calc.exe'}
    with pytest.raises(ValueError, match='não conheço'):
        pacotes.espia('ana/cozinha')
    github['pacote'] = {**BOM, 'jeito': 'a' * 50_000}
    with pytest.raises(ValueError, match='grande demais'):
        pacotes.espia('ana/cozinha')


@pytest.mark.parametrize('codigo, diz', [(404, 'não tem'), (403, 'pausa'), (500, 'não respondeu')])
def test_github_com_problema(github, codigo, diz):
    github['codigo'] = codigo
    with pytest.raises(ValueError, match=diz):
        pacotes.espia('ana/cozinha')


@pytest.mark.parametrize('repo', ['', 'a', '../x', 'a/b/c', 'a/..', 'http://x/y', 'a/b?c=1'])
def test_repositorio_estranho(repo):
    with pytest.raises(ValueError):
        pacotes.espia(repo)


def test_so_poe_versao_que_foi_lida():
    with pytest.raises(ValueError, match='leia antes'):
        pacotes.poe('ana/cozinha', 'main')


def test_estudante_procura_em_artigos():
    pacotes.usa('estudante')
    assert pacotes.atual()['estudo'] is True
    assert pacotes.confere({**BOM, 'estudo': 'sim'})['estudo'] is False  # so vale verdadeiro mesmo


def test_baixa_uma_por_vez_e_uma_falha_nao_para_as_outras(monkeypatch):
    feitas = []
    acabou = threading.Event()

    def trabalha(ferramenta, andamento):
        feitas.append(ferramenta['id'])
        andamento['vivo'] = False
        if len(feitas) == 2:
            acabou.set()

    monkeypatch.setattr(adicionar, 'ANDA', {})
    monkeypatch.setattr(adicionar, 'trabalha', trabalha)
    monkeypatch.setattr(adicionar, 'modelos', set)
    monkeypatch.setattr(
        adicionar, 'situacao', lambda x, _: ('tem' if x['id'] == 'audio' else 'falta', '')
    )
    adicionar.poe_todas(['leitor', 'calculadora', 'audio', 'inventada'])
    assert acabou.wait(2) and sorted(feitas) == ['calculadora', 'leitor']
    assert adicionar.poe_todas(['audio'])['aviso'] == 'Você já tem todas.'
