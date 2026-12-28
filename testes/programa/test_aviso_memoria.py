"""Resposta que saiu da memória da IA avisa que pode estar errada; conversa e tarefa não avisam."""

import pytest
import turno


def feito(p, plano=None, resposta='Foi ele.', **muda):
    t = turno.Turno(
        p, 'ia', lambda *_: {'itens': []}, lambda *_: [], [], net=muda.pop('net', False)
    )
    t.plano, t.resposta = plano, resposta
    for nome, valor in muda.items():
        setattr(t, nome, valor)
    return list(t.avisos([]))


@pytest.mark.parametrize('plano', [None, {'procurar': True}])
def test_fato_sem_fonte_avisa(plano):
    aviso = feito('primeiro presidente do Brasil?', plano)
    assert aviso == [turno.DE_MEMORIA + ' Para conferir, ligue a internet.']


def test_com_a_internet_ligada_nao_manda_ligar():
    assert feito('primeiro presidente do Brasil?', {'procurar': True}, net=True) == [
        turno.DE_MEMORIA
    ]


@pytest.mark.parametrize(
    'caso',
    [
        {'p': 'oi'},
        {'p': 'oi, tudo bem com você?'},
        {'p': 'obrigado!'},
        {'p': 'você gosta de música?', 'plano': {'procurar': False}},
        {'p': 'quanto é 12 vezes 8?', 'conta': '96'},
        {'p': 'como ligo a internet aqui?', 'sobre_o_programa': True},
        {'p': 'o que os meus textos dizem de Capitu?', 'plano': {'procurar': True}},
        {'p': 'quem foi ele nesta foto?', 'imgs': ['x']},
    ],
)
def test_o_resto_nao_avisa(caso):
    assert feito(**caso) == []
