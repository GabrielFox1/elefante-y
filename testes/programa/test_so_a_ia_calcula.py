"""Conta que só a IA faz: nada de número chutado no começo, nem desenho em HTML."""

import pytest
import qual_desenho
import turno


@pytest.mark.parametrize(
    'pedido',
    [
        'quantos mols tem em 90 g de agua? H=1 O=16',
        'quantas calorias pra esquentar 500 g de agua de 20 pra 80 graus',
        'bola solta de 45 m de altura g=10 quanto tempo demora',
    ],
)
def test_pede_conta(pedido):
    assert turno.pede_conta(pedido)
    instrucao = turno.Turno(pedido, 'ia', None, None, []).instrucao(100)
    assert turno.CONTA_POR_ULTIMO in instrucao and turno.FACIL_DE_LER not in instrucao


@pytest.mark.parametrize('pedido', ['quanto tempo dura a gripe?', 'o que foi 1964 e 1968?'])
def test_nao_pede_conta(pedido):
    assert not turno.pede_conta(pedido)


@pytest.mark.parametrize('tamanho', [1, 4, 900])
def test_corta_o_html_e_deixa_o_resto(tamanho):
    def junta(t):
        return ''.join(
            turno.sem_desenho_em_codigo(t[i : i + tamanho] for i in range(0, len(t), tamanho))
        )

    assert junta('São 12.\n\n<div style="a">\n<p>1</p>') == 'São 12.'
    assert junta('São 12.\n\n```html\n<b>1</b>\n```') == 'São 12.'
    assert junta('Se x < 3 e y > 2, use `x`.') == 'Se x < 3 e y > 2, use `x`.'


def test_quimica_nao_vira_conta_armada():
    assert qual_desenho.qual_desenho('C3H8 + 5 O2 -> 3 CO2 + 4 H2O', '8 + 5') is None
    assert qual_desenho.qual_desenho('quanto é 25 + 17?')
