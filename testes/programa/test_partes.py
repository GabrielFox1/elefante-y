"""Partes do programa que dao para testar sem IA, sem internet e sem mexer nos dados da pessoa."""

import json
import re

import adicionar
import atualizar
import biblioteca
import conversa
import iapronta
import pytest


@pytest.mark.parametrize(
    'ram, placa, esperado',
    [
        (16, 6, 'gemma4:e4b-it-qat'),
        (16, 4, 'gemma4:e2b-it-qat'),
        (16, 0, 'gemma4:e4b-it-qat'),
        (8, 0, 'gemma4:e2b-it-qat'),
        (4, 0, None),
    ],
)
def test_ia_indicada_para_cada_pc(monkeypatch, ram, placa, esperado):
    monkeypatch.setattr(iapronta, 'memoria', lambda: (ram, placa))
    monkeypatch.setitem(iapronta.A, 'quer', '')
    escolhida = iapronta.escolhe()
    assert (escolhida and escolhida[0]) == esperado


def test_nota_cai_quando_a_ia_cresce(monkeypatch):
    monkeypatch.setattr(iapronta, 'memoria', lambda: (16, 6))
    notas = [iapronta.nota(gb) for gb in (1, 3, 5, 7, 10, 14, 40)]
    assert notas == sorted(notas, reverse=True)
    assert notas[0] == 10 and notas[-1] == 0


@pytest.mark.parametrize('nome', ['../x', 'a b/c/d', 'http://x', ''])
def test_nome_de_ia_estranho_e_recusado(nome):
    with pytest.raises(ValueError):
        iapronta.procura(nome)


@pytest.mark.parametrize(
    'nova, atual', [('1.10.0', '1.2.0'), ('1.2.1', '1.2'), ('2', '1.9.9'), ('v1.3', '1.2.9')]
)
def test_ordem_das_versoes(nova, atual):
    assert atualizar.num(nova) > atualizar.num(atual)


def test_biblioteca_so_aceita_site_liberado(tmp_path, monkeypatch):
    monkeypatch.setattr(biblioteca, 'LISTA', tmp_path / 'lista.json')
    assert biblioteca.muda('https://www.scielo.br/x') == ['scielo.br']
    assert biblioteca.dentro('https://new.scielo.br/a.pdf', ['scielo.br'])
    assert not biblioteca.dentro('https://scielo.br.golpe.com/a.pdf', ['scielo.br'])
    with pytest.raises(ValueError):
        biblioteca.baixa('https://example.com/a.pdf', None)


def test_catalogo_baixa_so_de_site_oficial_e_com_codigo_de_conferencia():
    for item in adicionar.catalogo():
        for arquivo in item.get('arquivos', []):
            assert arquivo['url'].startswith((*adicionar.OFICIAIS, adicionar.NOSSO)), arquivo['url']
            assert re.fullmatch(r'[0-9a-f]{64}', arquivo['sha256'])


def filtra(fontes, servem, **plano):
    """O filtro com uma IA que so aceita os numeros de servem."""
    plano = {
        'pergunta': 'x',
        'procurar': True,
        'itens': [],
        'fora': '',
        'palavras': ['energia', 'solar'],
        **plano,
    }
    fontes = [{'livro': '', 'texto': '', 'n': n, **f} for n, f in enumerate(fontes, 1)]
    ficaram = conversa.filtra(fontes, plano, lambda *_: '{"servem": %s}' % servem)
    assert [f['n'] for f in ficaram] == list(range(1, len(ficaram) + 1))
    return [f['nome'] for f in ficaram]


def test_dado_oficial_nunca_e_jogado_fora():
    """Ja falhou: a cotacao do Banco Central saiu e ficou a de um site."""
    fontes = [
        {'nome': 'banco central', 'base': 'bcb', 'url': 'a'},
        {'nome': 'site', 'url': 'b'},
        {'nome': 'wiki', 'base': 'wikipedia guardada', 'url': 'c'},
    ]
    assert filtra(fontes, [2]) == ['banco central', 'site']


def test_quem_pede_estudo_recebe_estudo():
    fontes = [{'nome': 'site', 'url': 'a'}, {'nome': 'artigo', 'url': 'b', 'estudo': True}]
    assert filtra(fontes, [1], estudo=True) == ['site', 'artigo']
    assert filtra(fontes, [1]) == ['site']


def test_texto_da_pessoa_so_fica_se_falar_do_assunto():
    fontes = [
        {'nome': 'casmurro', 'texto': 'o sol e a energia de Capitu'},
        {'nome': 'fisica', 'texto': 'energia solar'},
        {'nome': 'detalhe', 'texto': 'x'},
    ]
    assert filtra(fontes, [3]) == ['fisica', 'detalhe']
    assert filtra(fontes, []) == []


def test_ia_que_responde_errado_nao_apaga_as_fontes():
    assert filtra([{'nome': 'a'}], '"nada"') == ['a']


@pytest.mark.parametrize(
    'pedido, pronto',
    [
        ('Monte um plano de estudo por semana até a prova', True),
        ('como fico especialista em matemática em 3 meses', True),
        ('faz um cardápio da semana', True),
        ('me dá um cronograma de treino', True),
        ('o que é um plano cartesiano?', False),
        ('como funciona o plano real?', False),
        ('como aprender a nadar', False),
        ('fale do treino de goleiros', False),
    ],
)
def test_sabe_quando_a_pessoa_quer_a_coisa_pronta(pedido, pronto):
    import turno

    assert bool(turno.PEDE_PRONTO.search(pedido)) == pronto


@pytest.mark.parametrize(
    'pedido, dias',
    [
        ('aos sábados e domingo', {5, 6}),
        ('só no fim de semana', {5, 6}),
        ('segunda e quinta à noite', {0, 3}),
        ('uma hora por dia', set(range(7))),
    ],
)
def test_plano_so_usa_os_dias_que_a_pessoa_tem(pedido, dias):
    import turno

    assert turno.dias_livres(pedido) == dias
    nomes = {'seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom'}
    citados = {p for p in turno.calendario(pedido).replace(',', ' ').split() if p in nomes}
    assert len(citados) == len(dias)


@pytest.mark.parametrize(
    'tipo, passo, instrucao',
    [
        ('quase_impossivel', 'maluco', 'NA_LATA'),
        ('apertado', 'aperto', 'NO_APERTO'),
        ('possivel', '', ''),
        ('perigo', '', ''),
    ],
)
def test_so_surta_com_pedido_maluco(tipo, passo, instrucao, monkeypatch):
    import conversa as cv
    import turno

    monkeypatch.setattr(turno.Turno, 'pergunta', lambda *_: json.dumps({'tipo': tipo}))
    vez = turno.Turno('como estudo tudo para a prova em 2 horas?', 'ia', None, None, [], net=True)
    assert [e['passo'] for e in vez.estranha()] == ([passo] if passo else [])
    texto = vez.instrucao(300)
    assert [n for n in ('NA_LATA', 'NO_APERTO') if getattr(turno, n) in texto] == [
        instrucao
    ] * bool(passo)
    assert cv.loucura('x', lambda *_: 'isto não é JSON') == ''


def test_no_aperto_ve_o_que_os_outros_fizeram(monkeypatch):
    import turno

    site = {'titulo': 'Relato', 'url': 'https://a.com/b', 'texto': 'Fiz assim.'}
    monkeypatch.setattr(turno.cv, 'pesquisa', lambda buscas: [site])
    monkeypatch.setattr(turno.cv, 'buscas_de_relatos', lambda p, cham: ['prova amanhã'])
    monkeypatch.setattr(turno.cv, 'filtra', lambda fontes, plano, cham: fontes)
    monkeypatch.setattr(turno.internet, 'paginas', lambda enderecos, assunto: ['Contei tudo.'])
    vez = turno.Turno('tenho prova amanhã', 'ia', None, None, [], net=True)
    vez.loucura = 'apertado'
    assert [e['passo'] for e in vez.ve_os_relatos() if 'passo' in e] == ['relatos', 'lendo']
    assert 'Contei tudo.' in vez.fontes[0]['texto'] and turno.VEJA_OS_RELATOS in vez.instrucao(300)


def test_quero_depois_de_uma_pergunta_da_ia_continua_o_assunto(monkeypatch):
    """Já aconteceu: "quero de forma desenhada" foi tratado como pergunta sobre o programa."""
    import turno

    longa = 'Dividir é repartir. ' * 30 + 'Quer ver um exemplo com números maiores?'
    vez = turno.Turno(
        'quero', 'ia', None, None, [], hist=[{'q': 'divisão', 'r': longa}], guia='guia'
    )
    assert vez.p.startswith('Quer ver um exemplo com números maiores?') and vez.p.endswith('quero')
    monkeypatch.setattr(
        turno.cv, 'sobre_o_programa', lambda *_: pytest.fail('nem era para perguntar')
    )
    monkeypatch.setattr(turno.cv, 'duvida', lambda *_: None)
    list(vez.entende())
    assert not vez.sobre_o_programa


def test_botoes_para_a_pergunta_do_fim():
    import conversa as cv

    def ia(*_):
        return json.dumps({'respostas': ['Frações', 'Porcentagem', 'Frações']})

    assert cv.respostas_prontas('Dividir é repartir. Quer ver um exemplo?', ia) == ['Sim', 'Não']
    assert cv.respostas_prontas('Certo. Quer frações ou porcentagem?', ia) == [
        'Frações',
        'Porcentagem',
    ]
    assert cv.respostas_prontas('Pronto, é isso.', ia) == []
    assert cv.respostas_prontas('Qual é a sua dúvida?', lambda *_: 'não é JSON') == []


def test_pergunta_aberta_passa_por_outros_caminhos():
    import caminhos

    caminho = {
        'area': 'hábito',
        'ideia': 'deixar o celular longe',
        'busca': 'celular distrai estudo',
    }
    pensado = json.dumps({'tipo': 'aberta', 'por_tras': 'quer começar', 'caminhos': [caminho] * 3})
    achado = caminhos.pensa('eu não consigo estudar em casa', [], lambda *_: pensado)
    assert achado['tipo'] == 'aberta' and 'deixar o celular longe' in caminhos.instrucao(achado)
    nunca = lambda *_: pytest.fail('pergunta comum não gasta IA')  # noqa: E731
    assert caminhos.pensa('o que é fotossíntese?', [], nunca) is None
    assert caminhos.pensa('quero morrer', [], nunca)['tipo'] == 'risco'
    assert '188' in caminhos.instrucao(caminhos.perigo('mente'))
