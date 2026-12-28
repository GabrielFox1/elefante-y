"""O elefantinho maluco: que frases fazem o programa perguntar à IA se o pedido é quase impossível."""

import pytest
import turno

COM_DOIS_ESPACOS = (
    'como posso ficar especialista e foda, melhor que um professor de matemática '
    'que tem experiência de 10 anos, em  1 semana ja'
)


@pytest.mark.parametrize(
    'pedido',
    [
        COM_DOIS_ESPACOS,
        'virar médico em apenas 3 dias',
        'aprender a programar numa semana',
        'ser o melhor do mundo no xadrez',
        'quero construir um foguete no quintal',
        'fazer um jogo igual GTA sozinho',
    ],
)
def test_desconfia(pedido):
    assert turno.PODE_SER_LOUCURA.search(turno.Turno(pedido, 'ia', None, None, []).p)


@pytest.mark.parametrize('pedido', ['o que é fotossíntese?', 'quem descobriu o Brasil?'])
def test_pergunta_comum_nao_gasta_a_ia(pedido):
    assert not turno.PODE_SER_LOUCURA.search(pedido)


def test_texto_com_linhas_fica_como_veio():
    codigo = 'arrume:\n    a  =  1'
    assert turno.Turno(codigo, 'ia', None, None, []).dito == codigo


CONVERSA = [{'q': 'matemática', 'r': 'x. ' * 200 + 'Quer saber mais sobre técnicas de estudo?'}]


def test_assunto_novo_nao_gruda_no_anterior():
    pedido = 'como eu fico rico em 2 horas'
    assert turno.junta_com_a_anterior(pedido, CONVERSA) == pedido


@pytest.mark.parametrize('resposta', ['quero', 'pode ser'])
def test_resposta_ainda_gruda(resposta):
    assert 'técnicas de estudo' in turno.junta_com_a_anterior(resposta, CONVERSA)


def julga(monkeypatch, pedido, tipo):
    chamadas = []
    monkeypatch.setattr(turno.cv, 'loucura', lambda p, _: chamadas.append(p) or tipo)
    vez = turno.Turno(pedido, 'ia', None, None, [])
    vez.julga_loucura()
    return vez.julga_loucura(), len(chamadas)


ENEM = 'como eu gabarito o Enem com estudo de 1 minuto por dia'


def test_sem_prazo_a_ia_julga_o_pedido_inteiro_uma_vez_so(monkeypatch):
    assert julga(monkeypatch, ENEM, 'quase_impossivel') == ('quase_impossivel', 1)


def test_sem_prazo_aperto_nao_conta(monkeypatch):
    assert julga(monkeypatch, 'quero aprender violão', 'apertado') == ('', 1)
    assert julga(monkeypatch, 'tenho prova amanhã', 'apertado') == ('apertado', 1)


def test_pergunta_de_fato_nao_chama_a_ia(monkeypatch):
    assert julga(monkeypatch, 'quem descobriu o Brasil?', 'quase_impossivel') == ('', 0)
