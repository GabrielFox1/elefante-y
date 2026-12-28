"""Os botoes "Para que voce quer a IA?": o catalogo e a ordem em que aparecem."""

import ias_catalogo as CAT
import iapronta
import pytest

NOMES = [x[0] for x in iapronta.TODAS]


def test_nao_repete_e_todo_modelo_tem_nome_tamanho_e_licenca():
    assert len(NOMES) == len(set(NOMES))
    for modelo, nome, tam, gb, _, diz in iapronta.TODAS:
        assert iapronta.NOME.fullmatch(modelo) and ':' in modelo and nome and diz
        assert tam > 5e8 and 1 < gb < 20
        assert CAT.LICENCAS[modelo.split(':')[0]]


@pytest.mark.parametrize(('botao', 'modelos'), [(f[0], f[3]) for f in CAT.FILTROS])
def test_cada_botao_tem_de_2_a_4_e_uma_leve(botao, modelos):
    gb = {x[0]: x[3] for x in iapronta.TODAS}
    assert 2 <= len(modelos) <= 4 and set(modelos) <= set(NOMES), botao
    assert min(gb[m] for m in modelos) <= 6, botao


@pytest.fixture
def pc(monkeypatch):
    def poe(ram, placa, instaladas=()):
        monkeypatch.setattr(iapronta, 'memoria', lambda: (ram, placa))
        monkeypatch.setattr(iapronta.AD, 'modelos', lambda: set(instaladas))
        monkeypatch.setitem(iapronta.A, 'quer', '')
        return iapronta.lista()

    return poe


@pytest.mark.parametrize(('ram', 'placa'), [(8, 0), (16, 6), (32, 12), (4, 0)])
def test_as_que_rodam_vem_primeiro(pc, ram, placa):
    d = pc(ram, placa)
    roda = {x['modelo']: x['roda'] for x in d['ias']}
    assert set(roda) == set(NOMES)
    for f in d['filtros']:
        ordem = [['boa', 'lenta', 'nao'].index(roda[m]) for m in f['modelos']]
        assert ordem == sorted(ordem), f['id']


def test_o_que_ja_esta_no_pc_nao_vai_para_outras(pc):
    d = pc(16, 6, {'qwen2.5-coder:7b', 'minha:latest'})
    assert d['outras'] == ['minha:latest']
    assert next(x for x in d['ias'] if x['modelo'] == 'qwen2.5-coder:7b')['tem']


def test_a_indicada_continua_sendo_a_gemma(pc):
    d = pc(32, 24)
    assert d['ias'][0]['modelo'] == 'gemma4:e4b-it-qat' and d['ias'][0]['indicada']


def test_da_para_pedir_uma_do_catalogo(pc, monkeypatch):
    pc(32, 12)
    monkeypatch.setattr(iapronta.threading, 'Thread', lambda **k: type('T', (), {'start': lambda s: None})())
    monkeypatch.setitem(iapronta.A, 'vivo', False)
    iapronta.comeca('translategemma:4b')
    assert iapronta.escolhe() == ('translategemma:4b', 3298875218)
    monkeypatch.setitem(iapronta.A, 'quer', '')
