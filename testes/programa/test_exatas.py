"""Achados do teste em massa: fonte inventada, bicho, número falado e pergunta confundida com o programa."""

import json

import caminhos
import conta
import conversa
import exatas
import pytest
import socorro
import turno


@pytest.mark.parametrize(
    'pedido',
    [
        'me da 3 livros sobre metodologia cientifica com autor ano e editora pra por no tcc',
        'preciso de referencias pro meu trabalho sobre a ditadura',
        'o que diz o artigo 412 da constituição federal',
        'o que diz o artigo 500 do codigo de transito',
        'me explica a lei 19.482 de 2024 sobre o estagiario remoto',
        'me explica a sumula vinculante 900 do stf',
        'questão 97 do enem 2023',
    ],
)
def test_nao_inventa_fonte(pedido):
    texto = exatas.resposta(pedido)
    assert 'Internet' in texto
    vez = turno.Turno(pedido, 'ia', None, None, [], textos=False)
    assert texto == ''.join(e.get('pedaco', '') for e in sem_ia(vez))


def sem_ia(vez):
    vez.espera_a_ia = lambda: iter(())
    vez.pergunta = lambda *_: pytest.fail('não precisa da IA')
    return list(vez.anda())


@pytest.mark.parametrize(
    'pedido',
    [
        'o que diz o artigo 5 da constituição',
        'o que é a lei 11.340',
        'lei de ohm',
        'segunda lei de mendel',
        'como faz a referencia abnt de um site',
        'resume o livro dom casmurro',
        'que livros o harry potter tem',
        'quem criou a logoterapia e qual livro dele',
    ],
)
def test_o_que_ele_pode_responder(pedido):
    assert exatas.resposta(pedido) == ''


def test_com_internet_procura():
    vez = turno.Turno('me indica 3 livros sobre a ditadura', 'ia', None, None, [], net=True)
    vez.espera_a_ia = lambda: iter(())
    vez.pergunta = lambda *_: (_ for _ in ()).throw(StopAsyncIteration)
    with pytest.raises(StopAsyncIteration):
        list(vez.anda())


def test_bicho_vai_para_o_veterinario():
    texto = ''.join(
        e.get('pedaco', '')
        for e in sem_ia(turno.Turno('meu cachorro comeu chocolate', 'ia', None, None, []))
    )
    assert 'veterinário' in texto and '192' not in texto and '188' not in texto


@pytest.mark.parametrize(
    'pedido',
    [
        'o cachorro mordeu meu filho',
        'meu filho engoliu uma pilha',
        'meu gato derrubou café',
        'eu comi a ração do gato',
    ],
)
def test_gente_nao_vai_para_o_veterinario(pedido):
    assert not socorro.bicho(pedido)


@pytest.mark.parametrize(
    ('falado', 'escrito'),
    [
        ('cento e quarenta e quatro', '144'),
        ('dois mil e quinhentos', '2500'),
        ('vinte e cinco vezes quatro', '25 vezes 4'),
        ('uma maçã e um pão', 'uma maçã e um pão'),
        ('mil reais', '1000 reais'),
    ],
)
def test_numero_falado(falado, escrito):
    assert conta.em_algarismos(falado) == escrito


@pytest.mark.parametrize(
    ('pedido', 'certo'),
    [
        ('3/4 dividido por 1/2', '1,5'),
        ('-3 -5', '-8'),
        ('7 x 8', '56'),
        ('2 mais 2 vezes 3', '8'),
        ('raiz quadrada de cento e quarenta e quatro', '12'),
    ],
)
def test_conta_so_de_numeros(pedido, certo):
    assert conta.direta(pedido).split('\n')[0] == f'Resultado: {certo}'


@pytest.mark.parametrize('pedido', ['12 dividido por 2+4', '24/2/3', '3/4', '12/05/2026'])
def test_conta_de_dois_jeitos_nao_ganha_carimbo(pedido):
    assert conta.direta(pedido) == ''


def test_a_ia_nao_carimba_o_que_o_programa_recusou():
    assert conta.sobrou_algo('conta', {'conta': '24/2/3'}, '24/2/3')


@pytest.mark.parametrize(
    'pedido',
    [
        'flap pra q serve',
        'nao entendi essa parte, explica mais facil',
        'me faz 3 perguntas sobre isso',
        'como saio do vim',
        'aparece ###### na celula',
        'faz um botao q muda a cor',
        'fiz commit errado como desfaz',
    ],
)
def test_nao_e_sobre_o_programa(pedido):
    assert conversa.sobre_o_programa(pedido, lambda *_: '{"tipo": "programa"}') is False


@pytest.mark.parametrize(
    'pedido', ['onde ligo a internet?', 'você lê pdf?', 'dá pra mudar o tema?']
)
def test_e_sobre_o_programa(pedido):
    assert conversa.sobre_o_programa(pedido, lambda *_: '{"tipo": "programa"}')


def test_continuacao_curta_leva_o_pedido_de_antes():
    antes = [{'q': 'como digo obrigado em ingles', 'r': 'É "thank you".'}]
    assert 'obrigado em ingles' in turno.junta_com_a_anterior('agora em frances', antes)
    assert turno.junta_com_a_anterior('quem foi pelé', antes) == 'quem foi pelé'


def test_procurou_nos_textos_e_nao_achou():
    vez = turno.Turno('me explica a lei 19.482 de 2024', 'ia', None, None, [])
    assert 'planalto' in ''.join(e.get('pedaco', '') for e in vez.escreve())


def test_alcool_no_tanque_nao_e_pedido_de_socorro():
    def ia(*_):
        return json.dumps({'tipo': 'risco', 'caminhos': []})

    assert caminhos.pensa('e se eu por alcool de cozinha no tanque', [], ia) is None
    assert caminhos.pensa('e se eu tomar tudo de uma vez agora', [], ia)['tipo'] == 'risco'
