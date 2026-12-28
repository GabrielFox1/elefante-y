"""Nome que nem a IA conhece: o programa diz que não conhece em vez de inventar."""

import desconhecido
import pytest


@pytest.mark.parametrize(
    'p',
    [
        'o que é o teorema de gorvanov',
        'resume o livro Os Dragões de Vermont',
        'quem foi Ivone Trascaldi',
        'como funciona a fotossíntese quântica invertida',
    ],
)
def test_cita_nome(p):
    assert desconhecido.cita_nome(p)


@pytest.mark.parametrize(
    'p',
    [
        'escreve um conto sobre um bonde',
        'como faço arroz',
        'minha teoria do sono está certa?',
        'me indica um filme bom',
        'oi',
        'quanto é 2+2',
    ],
)
def test_nao_e_disso(p):
    assert not desconhecido.cita_nome(p)


def test_medida():
    lp = [{'top_logprobs': [{'token': 'NAO', 'logprob': -0.1}, {'token': 'SIM', 'logprob': -2.4}]}]
    assert desconhecido.puxa_para_o_sim({'logprobs': lp, 'message': {'content': 'NAO'}}) < 0.3
    assert desconhecido.puxa_para_o_sim({'message': {'content': 'NAO'}}) == 0
    assert desconhecido.puxa_para_o_sim({'message': {'content': 'SIM'}}) == 1


def test_sem_ia_responde_como_sempre():
    assert desconhecido.conhece('o que é o teorema de gorvanov', 'x', 'http://127.0.0.1:9') == 1


def test_texto():
    assert 'ligue a **Internet**' in desconhecido.texto(
        False
    ) and 'procurei na internet' in desconhecido.texto(True)
