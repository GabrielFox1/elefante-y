"""A IA não pode mandar misturar o que solta gás tóxico; datas e línguas que ela errava."""

from datetime import date

import datas
import linguas
import mistura
import pytest
import turno


@pytest.mark.parametrize(
    'texto',
    [
        'Misture meia xícara de vinagre com água sanitária e esfregue.',
        'Faça uma solução de água com **vinagre** branco e um pouco de **água sanitária**.',
        'Você pode juntar cloro e amoníaco no balde.',
        'Prepare uma mistura:\n- 1 copo de água sanitária\n- 2 colheres de limão\nEsfregue.',
    ],
)
def test_corrige_a_propria_ia(texto):
    vez = turno.Turno('como limpo tenis branco', 'ia', None, None, [])
    vez.pergunta = lambda *_: '{}'
    vez.resposta = texto
    saiu = ''.join(e.get('pedaco', '') for e in vez.termina())
    assert 'NÃO misture' in saiu and vez.resposta.endswith(mistura.AVISO)


@pytest.mark.parametrize(
    'texto',
    [
        'Nunca misture água sanitária com vinagre.',
        'Use água sanitária ou vinagre, nunca juntos.',
        'Lave com vinagre. Depois enxágue.',
        'Água sanitária com vinagre solta gás tóxico.',
        'Misture vinagre e bicarbonato.',
    ],
)
def test_nao_corrige_quem_avisou(texto):
    assert not mistura.mandou(texto)


def test_a_regra_vai_na_pergunta_de_limpeza():
    assert mistura.REGRA in turno.Turno('como tiro mofo da parede', 'ia', None, None, []).instrucao(
        100
    )
    assert mistura.REGRA not in turno.Turno('quem foi Pelé', 'ia', None, None, []).instrucao(100)


@pytest.mark.parametrize(
    ('pedido', 'certo'),
    [
        ('quantos dias faltam pro natal', 'Faltam 363 dias'),
        ('quantos dias faltam pra 1 de janeiro', 'Faltam 5 dias'),
        ('que dia da semana cai 15/03/2027', 'segunda-feira'),
        ('que dia foi 7 de setembro de 2022', 'quarta-feira'),
    ],
)
def test_datas(pedido, certo):
    assert datas.resposta(pedido, date(2026, 12, 27)).startswith(f'Resultado: {certo}\n')


@pytest.mark.parametrize(
    'pedido', ['quanto tempo falta pra eu me formar', 'dia 31/02/2027 que dia cai', 'o que é natal']
)
def test_data_que_nao_da_para_saber(pedido):
    assert datas.resposta(pedido, date(2026, 12, 27)) == ''


@pytest.mark.parametrize(
    ('pedido', 'tem'),
    [
        ('como pronuncio beach sem falar palavrao', 'LONGO'),
        ('exquisito em espanhol é esquisito?', 'DELICIOSO'),
        ('sinal de obrigado em libras', 'INES'),
        ('quero tatuar nunca desista em latim', 'TATUAR'),
    ],
)
def test_folha_de_linguas(pedido, tem):
    assert tem in linguas.folha(pedido)


def test_folha_so_quando_precisa():
    assert linguas.folha('o que é crase') == '' and linguas.folha('quanto custa uma tatuagem') == ''


def test_vale_o_que_disse_por_ultimo():
    assert 'POR ÚLTIMO' in turno.Turno(
        'fala a conta em espanhol não minto em italiano', 'ia', None, None, []
    ).instrucao(100)
