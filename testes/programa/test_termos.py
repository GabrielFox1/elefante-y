"""Palavra solta: nada de botão inventado, e termo de escola não vira outra coisa."""

import json

import conversa
import pytest
import turno


@pytest.mark.parametrize(
    'escrito', ['baskara', 'Bhaskara', 'bhaskhara', 'báscara', 'o que é baskara?']
)
def test_bhaskara_e_matematica(escrito):
    vez = turno.Turno(escrito, 'ia', None, None, [])
    assert '2º grau' in vez.p and vez.dito == escrito


def test_explica_uma_vez_so_e_nao_mexe_no_resto():
    uma = conversa.explica_termos('baskara e baskara')
    assert uma.count('2º grau') == 1 and conversa.explica_termos(uma).count('2º grau') == 1
    assert conversa.explica_termos('máscara de carnaval') == 'máscara de carnaval'


def ia(*_):
    return json.dumps(
        {
            'tipo': 'vago',
            'pergunta': 'O que quer?',
            'opcoes': ['Como instalar', 'Recursos do Linux'],
        }
    )


@pytest.mark.parametrize('escrito', ['xuxulu', 'crase', 'pão'])
def test_palavra_solta_e_respondida_e_nao_perguntada(escrito):
    assert conversa.duvida(escrito, [], ia) is None and conversa.palavra_solta(escrito, [])


@pytest.mark.parametrize('escrito', ['oi', 'Olá!', 'kkkk', 'sim', 'duas palavras'])
def test_cumprimento_nao_e_palavra_solta(escrito):
    assert not conversa.palavra_solta(escrito, [])


@pytest.mark.parametrize(
    'pedido',
    [
        'perdi meu rg como tira outro',
        'capitu traiu ou nao',
        'mas ou mais',
        'quanto custa pra ser piloto',
        'qual o maior oceano do mundo',
        'cores em ingles',
        'chuveiro nao esquenta mais oq pode ser',
    ],
)
def test_responde_primeiro(pedido):
    assert conversa.duvida(pedido, [], ia) is None


@pytest.mark.parametrize(
    'pedido', ['qual a receita daquele negocio', 'faz aquilo', 'qual é o melhor?']
)
def test_sem_assunto_ainda_pergunta(pedido):
    assert conversa.duvida(pedido, [], ia)


def test_pedido_maior_fica_com_os_botoes_da_ia():
    assert conversa.duvida('me ajuda com um trabalho', [], ia)[1][0] == 'Como instalar'
