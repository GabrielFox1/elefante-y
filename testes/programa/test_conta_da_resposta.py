"""O programa confere as contas que a IA escreveu, e nunca acusa a que está certa."""

import conta
import pytest
import turno


@pytest.mark.parametrize(
    ('texto', 'certo'),
    [
        ('$d = 80 \\text{ km/h} \\times 2,5 \\text{ h}$\n$d = 300 \\text{ km}$', '200'),
        ('São 2 + 3 × 4 = 20.', '14'),
        ('Total: R$ 6.000 + R$ 3.000 = R$ 8.000.', '9.000'),
        ('$\\frac{90}{18} = 6$', '5'),
    ],
)
def test_acha_a_conta_errada(texto, certo):
    assert [c for _, c in conta.erradas(texto)] == [certo]


@pytest.mark.parametrize(
    'texto',
    [
        '7500 / 220 ≈ 34.09 A',
        'Q = 500 × 4.184 × 60 = 125.520 joules',
        '1/3 = 0,33',
        'A área é 3 × 4 = 12 m^2, e 12 m^2 × 0.10 = 1.2 m^3.',
        '$3 \\times 2 = 6$ e $x^2 - 5x + 6 = 0$',
        '750mg / 1000mg/2ml = 0,75',
        '280 × 15/100 = 280 × 0,15 = 42',
        'x_1 = (5 + 1)/2 = 6/2 = 3',
        '| 2 + 2 | = 5 |',
        'Em 2024 - 2020 = 4 anos',
    ],
)
def test_nao_acusa_conta_certa(texto):
    assert conta.erradas(texto) == []


def test_o_aviso_chega_na_tela():
    vez = turno.Turno('x', 'ia', None, None, [])
    vez.resposta = 'Você andou 80 × 2,5 = 300 km.'
    assert any('O certo é 200' in a for a in vez.avisos([]))
