"""Antes de dar a peça ou a medida, o programa pergunta à IA se a ideia funciona e é segura."""

import json

import conversa
import pytest
import turno


def ia(tipo, motivo):
    return lambda *_: json.dumps({'tipo': tipo, 'motivo': motivo})


def test_motivo_entra_na_instrucao():
    vez = turno.Turno('trocar o fusivel por papel aluminio', 'ia', None, None, [])
    vez.porque_nao = conversa.porque_nao(vez.p, ia('perigoso', 'não corta a corrente'))
    assert 'não corta a corrente' in vez.instrucao(100)


@pytest.mark.parametrize(
    'pedido', ['quem descobriu o Brasil?', 'como faz bolo de cenoura', 'o que é crase']
)
def test_so_pergunta_quando_e_de_construir(pedido):
    assert conversa.porque_nao(pedido, lambda *_: pytest.fail('gastou a IA à toa')) == ''


def test_tudo_bem_ou_falha_nao_muda_nada():
    assert conversa.porque_nao('montar um robô', ia('tudo_bem', 'x')) == ''
    assert conversa.porque_nao('montar um robô', lambda *_: 'quebrou') == ''
