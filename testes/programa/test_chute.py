"""O número chutado na primeira frase de uma conta não aparece."""

import pytest
import turno

PEDIDO = 'quantos mols tem em 90 g de agua? H=1 O=16'
CONTA = '**Dados:** 90 g e 18 g/mol.\n\n90 ÷ 18 = 5\n\n**Resposta:** 5 mol'


def junta(texto, tamanho):
    return ''.join(
        turno.sem_chute((texto[i : i + tamanho] for i in range(0, len(texto), tamanho)), PEDIDO)
    )


@pytest.mark.parametrize('tamanho', [1, 7, 900])
def test_corta_o_chute(tamanho):
    assert junta('Em 90 gramas de água existem 0,5 mol.\n\n' + CONTA, tamanho) == CONTA


@pytest.mark.parametrize('tamanho', [1, 7, 900])
@pytest.mark.parametrize(
    'texto',
    [
        'Vamos achar os mols em 90 g de água.\n\n' + CONTA,
        CONTA,
        'São 5 mol.',
        'A massa molar é $2 \\times 1 + 16 = 18$.\n\n**Resposta:** 5 mol',
    ],
)
def test_deixa_o_resto(texto, tamanho):
    assert junta(texto, tamanho) == texto
