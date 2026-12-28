"""Achados do dia a dia e dos estudantes no teste em massa."""

import conta
import fatos
import pytest
import turno

LONGA = [
    {'q': 'me explica o muro de berlim', 'r': 'O muro dividia a cidade. ' * 30 + 'Quer saber mais?'}
]


@pytest.mark.parametrize(
    ('pedido', 'certo'),
    [
        ('guardar 500 por mes a 0,8% por 3 anos quanto da', 'R$ 20.764,36'),
        ('se eu guardar 200 por mes a 1% em 2 anos', 'R$ 5.394,69'),
    ],
)
def test_deposito_todo_mes(pedido, certo):
    assert conta.direta(pedido).startswith(f'Resultado: {certo}')


@pytest.mark.parametrize(
    'pedido',
    [
        'pagar 500 por mes a 2% por 10 meses de financiamento',
        'guardar 500 por mes a 10% ao ano por 3 anos',
        'ganho 500 por mes',
    ],
)
def test_o_que_nao_e_deposito(pedido):
    assert conta.deposito_mensal(pedido) == ''


@pytest.mark.parametrize(
    'pedido', ['divide isso por 6', 'como fala isso em ingles', 'me explica a fotossíntese']
)
def test_a_data_nao_entra_em_todo_pedido(pedido):
    assert 'Hoje é' not in turno.Turno(pedido, 'ia', None, None, []).mensagem()['content']


@pytest.mark.parametrize(
    'pedido', ['quantos dias faltam pro natal', 'nasci em 1970, qual minha idade']
)
def test_a_data_entra_quando_o_pedido_fala_de_tempo(pedido):
    assert 'Hoje é' in turno.Turno(pedido, 'ia', None, None, []).mensagem()['content']


@pytest.mark.parametrize('pedido', ['como fala isso em ingles', 'resume', 'ta e como escreve'])
def test_fala_do_que_esta_na_tela(pedido):
    assert turno.junta_com_a_anterior(pedido, LONGA) == pedido


@pytest.mark.parametrize(
    'pedido',
    [
        'me testa',
        'faz 3 perguntas',
        'me faz 3 perguntas sobre isso pra eu treinar',
        'me da um exercicio',
    ],
)
def test_treino_usa_o_assunto_da_conversa(pedido):
    junto = turno.junta_com_a_anterior(pedido, LONGA)
    if 'sobre' not in pedido:
        assert 'muro de berlim' in junto and 'SEM as respostas' in junto


def test_sim_continua_colado_na_pergunta_da_ia():
    assert 'Quer saber mais?' in turno.junta_com_a_anterior('quero', LONGA)


def test_curiosidade_nao_surta_e_meta_surta(monkeypatch):
    monkeypatch.setattr(turno.cv, 'loucura', lambda *_: 'quase_impossivel')
    julga = lambda p: turno.Turno(p, 'ia', None, None, []).julga_loucura()  # noqa: E731
    assert julga('da pra cavar ate o japao') == ''
    assert julga('dá pra virar cirurgião vendo vídeo no youtube?') and julga(
        'como fico rico em 2 horas'
    )


def test_pediu_o_trabalho_escrito_e_nao_um_horario(monkeypatch):
    monkeypatch.setattr(turno.cv, 'loucura', lambda *_: 'apertado')
    vez = turno.Turno('faz um trabalho sobre a dengue pra amanhã', 'ia', None, None, [])
    assert vez.julga_loucura() == ''


def test_fato_do_ano_entra_so_sem_internet():
    sem = turno.Turno('qual o salario minimo?', 'ia', None, None, [])
    com = turno.Turno('qual o salario minimo?', 'ia', None, None, [], net=True)
    assert '1.743' in sem.instrucao(100) and '1.743' not in com.instrucao(100)
    assert any('planalto' in a for a in sem.avisos([]))
    assert fatos.do_ano('o que é crase') == ('', '')


def test_do_zero_nao_recebe_trecho_dificil():
    vez = turno.Turno('quero aprender o que é energia, nunca entendi', 'ia', None, None, [])
    assert not vez.textos and 'COMEÇANDO DO ZERO' in vez.instrucao(100)
