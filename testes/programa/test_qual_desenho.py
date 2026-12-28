"""Quando o programa desenha sozinho e, mais importante, quando NÃO desenha.

py -3.14 -X utf8 -m pytest -q testes/programa/test_qual_desenho.py
"""

import json
from pathlib import Path

import pytest

from qual_desenho import qual_desenho

DESENHA = [
    ('quanto é 150 dividido por 5', 'divisao', '150/5'),
    ('como divide 84 por 4', 'divisao', '84/4'),
    ('nao sei fazer 96 ÷ 8', 'divisao', '96/8'),
    ('1.236 dividido por 12 como faz', 'conta', '1236/12'),
    ('quanto é 150/5?', 'divisao', '150/5'),
    ('Quanto é 347 + 85', 'conta', '347+85'),
    ('como faz 1002 menos 37', 'conta', '1002-37'),
    ('quanto é 1002 − 37', 'conta', '1002-37'),
    ('47 vezes 36', 'conta', '47x36'),
    ('me ensina a armar a conta 256 x 4', 'conta', '256x4'),
    ('quanto é 12×12', 'conta', '12x12'),
    ('o que é 3/4', 'fracao', '3/4'),
    ('nao entendo fração tipo 5/8', 'fracao', '5/8'),
    ('qual é maior 1/2 ou 1/3', 'fracao', '1/2 e 1/3'),
    ('2/4 é igual a 1/2?', 'fracao', '2/4 e 1/2'),
    ('a fração 7/4 existe?', 'fracao', '7/4'),
    ('quanto é 15% de 80', 'porcentagem', '15% de 80'),
    ('20 por cento de 250', 'porcentagem', '20% de 250'),
    ('como calcula 30% de R$ 90', 'porcentagem', '30% de 90'),
    ('desconto de 10% em 120 reais', 'porcentagem', '10% de 120'),
    ('o que é 25%', 'porcentagem', '25% de 100'),
    ('resolve 2x+3=11', 'equacao', '2x+3=11'),
    ('como acho o x em 3x - 5 = 10', 'equacao', '3x-5=10'),
    ('5x+1=2x+97', 'equacao', '5x+1=2x+97'),
    ('x + 7 = 12 quanto é x', 'equacao', 'x+7=12'),
    ('4x = 20', 'equacao', '4x=20'),
    ('o que é a função f(x) = 2x + 5', 'funcao', '2x+5'),
    ('como é o gráfico de y = 3x - 2', 'funcao', '3x-2'),
    ('desenha a reta y=-2x+20', 'funcao', '-2x+20'),
    ('função y = x', 'funcao', 'x'),
    ('como fica o gráfico de 4x + 1', 'funcao', '4x+1'),
]

NAO_DESENHA = [
    # datas
    'que dia é 12/5?',
    'a prova é dia 3/4',
    'o prazo vai até 10/12',
    'nasci em 12/5/1990',
    'o que aconteceu em 7/9?',
    'marca pra 15/3 às 14:30',
    'quanto falta para 25/12',
    # placar, medida e tamanho
    'o jogo foi 3 x 1',
    'quanto foi o jogo? 2x1 pro flamengo',
    'o brasil ganhou de 7 x 1?',
    'quero uma foto 10x15',
    'o quarto tem 3 x 4 metros, quanto é?',
    'tv de 50 polegadas 4k',
    'ficou 2 a 1',
    # preço e número solto
    'o tênis custa R$ 150',
    'quanto custa um iphone 15',
    'paguei 80 reais na conta de luz',
    'tenho 19 anos',
    'a inflação subiu 5% este ano',
    'meu telefone é 99999-1234',
    'de 2020-2024 o que mudou',
    'moro na rua 7 número 150',
    'o ônibus 474 passa aqui?',
    'são 12:30',
    'versão 1.2 do programa',
    # matemática que os desenhos não fazem
    'x² - 4 = 0',
    'raiz quadrada de 144',
    '2(x+3)=10',
    'x/2 = 4',
    'quanto é 10 dividido por 0',
    'quanto é 150% de 80',
    'quanto é 2,5 dividido por 5',
    'quanto é 3 - 8',
    # conversa
    'oi tudo bem',
    'qual a capital da França',
    'me conta uma piada',
    '',
]

# a pessoa não escreveu a conta: o programa lê a conta que a resposta fez
PELA_RESPOSTA = [
    (
        'tenho 150 reais pra dividir em 5 pessoas quanto da pra cada',
        'Cada um fica com 30.\n150 ÷ 5 = 30',
        'divisao',
        '150/5',
    ),
    (
        'a blusa custa 60 e ta com 20% off, quanto é o desconto',
        'O desconto é 20% de 60, que dá 12.',
        'porcentagem',
        '20% de 60',
    ),
    (
        'ganhei 1250 e gastei 480 quanto sobrou',
        'Sobrou 770, porque 1250 - 480 = 770.',
        'conta',
        '1250-480',
    ),
]
RESPOSTA_QUE_NAO_VALE = [
    # a resposta inventou números que a pessoa não deu
    ('me ensina a dividir', 'Por exemplo: 12 ÷ 3 = 4.'),
    ('qual a capital da França', 'Paris. A cidade tem 20 distritos e 2 + 2 = 4.'),
    ('o tênis custa R$ 150', 'Se fosse dividir em 3 vezes: 150 ÷ 3 = 50.'),
    ('que dia é 12/5?', 'É 12 de maio. 12 ÷ 5 = 2,4.'),
]


@pytest.mark.parametrize('pergunta, desenho, conta', DESENHA)
def test_desenha(pergunta, desenho, conta):
    assert qual_desenho(pergunta, '') == {'desenho': desenho, 'conta': conta}


@pytest.mark.parametrize('pergunta', NAO_DESENHA)
def test_nao_desenha(pergunta):
    assert qual_desenho(pergunta, '') is None


@pytest.mark.parametrize('pergunta, resposta, desenho, conta', PELA_RESPOSTA)
def test_le_a_conta_da_resposta(pergunta, resposta, desenho, conta):
    assert qual_desenho(pergunta, resposta) == {'desenho': desenho, 'conta': conta}


@pytest.mark.parametrize('pergunta, resposta', RESPOSTA_QUE_NAO_VALE)
def test_resposta_com_numero_inventado_nao_desenha(pergunta, resposta):
    assert qual_desenho(pergunta, resposta) is None


def test_texto_colado_nao_desenha():
    assert qual_desenho('quanto é 150 dividido por 5? ' + 'bla ' * 200, '') is None


def test_nunca_desenha_onde_a_prova_da_ia_diz_nenhum():
    casos = json.loads(Path(__file__).with_name('desenho_casos.json').read_text('utf-8'))
    errados = [
        c['q'] for c in casos if c['quer']['desenho'] == 'nenhum' and qual_desenho(c['q'], '')
    ]
    assert errados == []
