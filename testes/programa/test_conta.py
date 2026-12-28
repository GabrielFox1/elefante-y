"""A calculadora só pode carimbar como certa a conta que a pessoa pediu."""

import json

import conta
import conversa
import pytest
import qual_desenho

PRONTAS = [
    ('calcule a derivada de 3x^2 + 5x', '6·x + 5'),
    ('integral de x^2 dx', 'x^3/3 + C'),
    ('integral de 2x de 0 a 3', '9'),
    ('qual a derivada de sen(x)*x', 'x·cos(x) + sen(x)'),
    ('resolva 2x + 6 = 14', 'x = 4'),
    ('raiz de 144', '12'),
    ('derive x³ - 2x', '3·x^2 - 2'),
    ('derivada da função f(x) = 4x^3 - x', '12·x^2 - 1'),
]


@pytest.mark.parametrize(('pedido', 'certo'), PRONTAS)
def test_le_a_conta_sem_a_ia(pedido, certo):
    if not (conta.calcula.AQUI).exists():
        pytest.skip('sem a peça calculadora')
    assert conta.direta(pedido).split('\n')[0] == 'Resultado: ' + certo


@pytest.mark.parametrize(
    'pedido',
    [
        'segunda derivada de x^4',
        'derivada segunda de x^4',
        'derivada de x^2 no ponto x = 3',
        'derivada de x^2 e 3x',
        'derivada parcial de x*y em relação a y',
        'derivada de x*y',
        'integral dupla de x*y',
        'o que é uma derivada?',
        'me explica integral',
    ],
)
def test_na_duvida_nao_calcula(pedido):
    assert conta.direta(pedido) == ''


@pytest.mark.parametrize(
    ('tipo', 'dados', 'pedido', 'vale'),
    [
        ('derivada', {'conta': '6x+5'}, 'calcule a derivada de 3x^2 + 5x', False),
        ('derivada', {'conta': '3x'}, 'calcule a derivada de 3x^2 + 5x', False),
        ('derivada', {'conta': '3x^2+5x'}, 'calcule a derivada de 3x^2 + 5x', False),
        ('derivada', {'conta': 'x+1^2'}, 'derivada de (x+1)^2', False),
        ('derivada', {'conta': 'x^4'}, 'segunda derivada de x^4', False),
        ('derivada', {'conta': 'x'}, 'derivada de sen(x)*x', False),
        ('integral', {'conta': 'x^3/3'}, 'integral de x^2 dx', False),
        ('integral', {'conta': '2x', 'de_x': '0', 'ate_x': '3'}, 'integral de 2x de 0 a 3', False),
        ('integral', {'conta': '2x', 'de_x': '', 'ate_x': ''}, 'integral de 2x de 0 a 3', False),
        ('equacao', {'equacoes': ['2x=8']}, 'resolva 2x + 6 = 14', False),
        ('equacao', {'equacoes': ['2x+6=14']}, 'o dobro de um número mais 6 dá 14', True),
        ('porcentagem', {'valor': 1}, 'x', True),
        ('conta', {'conta': '144'}, 'raiz de 144', False),
        ('conta', {'conta': 'raiz(16)+9'}, 'raiz de 16 + 9', True),
        ('conta', {'conta': '5+3'}, 'quanto é 5 ao quadrado mais 3', False),
    ],
)
def test_a_ia_nao_pode_trocar_a_conta(tipo, dados, pedido, vale):
    assert conta.igual_ao_pedido(tipo, dados, pedido) is vale


def test_conta_trocada_pela_ia_nao_chega_na_calculadora(monkeypatch):
    respostas = iter([{'tipo': 'derivada'}, {'conta': '6x+5'}])
    monkeypatch.setattr(conversa.CA, 'resolve', lambda _: pytest.fail('calculou a conta trocada'))
    pedido = 'calcule a derivada de 3x^2 + 5x'
    assert conversa.calculo(pedido, lambda *_: json.dumps(next(respostas))) == ''


def test_integral_nao_vira_conta_armada():
    assert qual_desenho.qual_desenho('integral de x^2 + 3x', 'fica 2 + 3') is None


@pytest.mark.parametrize(
    'pedido',
    [
        '3 vezes a derivada de x^2',
        'metade da integral de x de 0 a 2',
        'o inverso da derivada de x^2',
        '- derivada de x^2',
        '5 + integral de x de 0 a 2',
        'qual função tem derivada 2x',
        'função com derivada 3x^2',
        'integral de x de 0 a 1/2',
        'integral de x^2 de 0 a 10^2',
        'integral de x^2 de 0 a 2 + 5',
        'integral de x^2 de 0 a 3 dividido por 2',
        'integral de 1/x de -1 a 1',
        'integral de sen x de 0 a 180',
        'derivada de sen x^2',
        'derivada de x^1/2',
        'derivada de 1/2x',
        'log x = 3',
        'sen x = 1',
        '10 : 2x = 5',
        '2x + 3 = 7 = y',
        '3 + 4 = 8',
        '(x-1)/(x-1) = 1',
        'se x + 2 = 5, 3x = 9',
    ],
)
def test_sobrou_algo_que_nao_entendi_entao_nao_carimbo(pedido):
    assert not conta.le(pedido) or conta.outra_conta(pedido)


@pytest.mark.parametrize(
    ('pedido', 'lido'),
    [
        ('derivada de sen 2x', 'sen(2x)'),
        ('derivada de e^2x', 'e^(2x)'),
        ('derivada de ln 3x', 'ln(3x)'),
        ('oi, me ajuda com a derivada de x^2 por favor', 'x^2'),
        ('você pode calcular a integral de 2x?', '2x'),
        ('resolva a equação x/2 + x/3 = 10', 'x/2 + x/3 = 10'),
        ('2x + 6 = 14, quanto vale x?', '2x + 6 = 14'),
    ],
)
def test_le_como_a_pessoa_quis(pedido, lido):
    assert conta.le(pedido)['conta'].replace(' ', '') == lido.replace(' ', '')


@pytest.mark.parametrize(
    ('pedido', 'certo'),
    [
        ('um tênis com 25% de desconto custou 150 reais, quanto era?', '200'),
        ('depois de subir 10% a conta foi pra 220. quanto era?', '200'),
        ('80 é 20% de quanto?', '400'),
        ('de 1.500 para 1.800 aumentou quantos %?', '20%'),
        ('de 150 pra 120 caiu quantos %?', '20%'),
    ],
)
def test_porcentagem_ao_contrario(pedido, certo):
    assert conta.direta(pedido).split('\n')[0] == f'Resultado: {certo}'


@pytest.mark.parametrize(
    ('tipo', 'dados', 'pedido', 'sobrou'),
    [
        ('porcentagem', {'percentual': 15, 'valor': 230}, '15% de 230', False),
        ('conta', {'conta': '200+200*0,15'}, 'aumentar 200 em 15%', False),
        ('porcentagem', {'percentual': 10, 'valor': 20}, '10% de 20% de 500', True),
        (
            'conta',
            {'conta': '120-(120*0,20)'},
            'vendi por 120 com lucro de 20%, quanto paguei?',
            True,
        ),
        ('conta', {'conta': '1200-200'}, '1200 em 12x sem juros com entrada de 200', True),
        ('juros', {'capital': 1000, 'taxa': 1, 'tempo': 24}, '1000 a 1% ao mês por 2 anos', False),
        ('juros', {'capital': 1000, 'taxa': 10, 'tempo': 6}, '1000 a 10% ao ano por 6 meses', True),
        (
            'juros',
            {'capital': 20000, 'taxa': 1.5, 'tempo': 48},
            'financiar 20000 em 48x a 1,5% ao mês',
            True,
        ),
        ('conta', {'conta': '2/2+2'}, 'metade de 2 + 2', True),
    ],
)
def test_a_conta_da_ia_tem_de_usar_tudo(tipo, dados, pedido, sobrou):
    assert conta.sobrou_algo(tipo, dados, pedido) is sobrou


@pytest.mark.parametrize(
    'pedido',
    [
        'com 25% de desconto economizei 50, quanto custava?',
        'dei 20% de desconto e perdi 30 reais, quanto era o preço?',
        'custou 150 com 25% de desconto, quanto era o desconto em reais?',
        'custava 80 e subiu 20%, quanto era antes?',
        'o preço era 100, agora com 20% de aumento, quanto era?',
        '-20 é 10% de quanto?',
    ],
)
def test_ao_contrario_so_quando_e_certo(pedido):
    assert conta.percentual_ao_contrario(pedido) is None


def test_problema_de_fisica_nao_ganha_carimbo():
    bola = 'bola solta de 45 m de altura g=10 quanto tempo demora'
    assert conta.sobrou_algo('conta', {'conta': '45/10'}, bola)
    assert not conta.sobrou_algo('conta', {'conta': '3*15+2*20'}, '3 de 15 e 2 de 20')
