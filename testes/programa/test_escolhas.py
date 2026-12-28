"""As escolhas da tela sobrevivem ao navegador, e uma instalação não herda as de outra."""

import json

import escolhas
import pytest


def test_vai_e_volta(tmp_path):
    a = tmp_path / 'b/escolhas.json'
    assert escolhas.le(a) is None
    assert (
        escolhas.guarda(
            {'ey-cor': '"verde"', 'ey-em': '"bilhar"', 'ey-cv': '[1]', 'outra': '1', 'ey-x': 3}, a
        )
        == 2
    )
    assert escolhas.le(a) == {'ey-cor': '"verde"', 'ey-em': '"bilhar"'}


@pytest.mark.parametrize('ruim', [None, [], 'x'])
def test_formato_estranho(tmp_path, ruim):
    with pytest.raises(ValueError):
        escolhas.guarda(ruim, tmp_path / 'e.json')


def test_grande_demais_nao_estraga_o_que_havia(tmp_path):
    a = tmp_path / 'e.json'
    escolhas.guarda({'ey-cor': '"rosa"'}, a)
    with pytest.raises(ValueError):
        escolhas.guarda({'ey-pos': 'x' * escolhas.LIMITE}, a)
    assert escolhas.le(a) == {'ey-cor': '"rosa"'}


def test_arquivo_estragado_vale_como_nunca_guardado(tmp_path):
    a = tmp_path / 'e.json'
    a.write_text('{meia', 'utf-8')
    assert escolhas.le(a) is None


def test_nome_de_pasta_nao_fecha_o_script(monkeypatch, tmp_path):
    monkeypatch.setattr(escolhas, 'ARQUIVO', tmp_path / 'e.json')
    escolhas.guarda({'ey-pastas': '"</script><b>"'})
    p = escolhas.para_a_pagina()
    assert '<' not in p and json.loads(p)['valem']['ey-pastas'] == '"</script><b>"'
