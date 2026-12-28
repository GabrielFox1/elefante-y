"""Perigo da casa, chuveiro e outros achados de engenharia e faculdade no teste em massa."""

import conta
import conversa
import eletrica
import pytest
import socorro
import socorro_textos
import turno


@pytest.mark.parametrize(
    ('pedido', 'disjuntor', 'fio'),
    [
        ('chuveiro 7500w 220v qual disjuntor e fio', '40 A', '6 mm²'),
        ('qual fio pra chuveiro de 5500w 127v', '50 A', '10 mm²'),
        ('disjuntor pra chuveiro 5500 w em 220', '32 A', '4 mm²'),
    ],
)
def test_chuveiro(pedido, disjuntor, fio):
    texto = eletrica.resposta(pedido)
    assert f'**{disjuntor}**' in texto and f'**{fio}**' in texto and 'eletricista' in texto


def test_o_disjuntor_nunca_fica_abaixo_da_corrente_nem_acima_do_fio():
    aguenta = {'1,5': 17.5, '2,5': 24, '4': 32, '6': 41, '10': 57, '16': 76}
    for watts in range(2000, 8001, 100):
        for volts in (127, 220):
            if achado := eletrica.escolha(watts, volts):
                corrente, disjuntor, fio = achado
                assert corrente < disjuntor <= aguenta[fio]


@pytest.mark.parametrize(
    'pedido', ['chuveiro nao esquenta', 'quanto gasta um chuveiro de 5500w', 'fio dental']
)
def test_so_quando_pergunta_do_fio(pedido):
    assert eletrica.resposta(pedido) == ''


@pytest.mark.parametrize(
    ('pedido', 'tipo'),
    [
        ('cheiro de gas na cozinha oq fazer', 'gas'),
        ('misturei agua sanitaria com vinagre, ta um cheiro forte', 'mistura'),
        ('tomei um choque no chuveiro, foi fraquinho', 'choque'),
        ('levei um choque no chuveiro e desmaiei', ''),
        ('misturei cloro com vinagre e não respira direito', ''),
        ('o que é gás natural', ''),
        ('o que é choque térmico', ''),
    ],
)
def test_perigo_da_casa(pedido, tipo):
    assert socorro.da_casa(pedido) == tipo


def test_mal_do_corpo_nao_fala_em_se_machucar(monkeypatch):
    monkeypatch.setattr(turno.Turno, 'espera_a_ia', lambda _: iter(()))
    monkeypatch.setattr(turno.Turno, 'escreve', lambda _: pytest.fail('a IA não escreve aqui'))
    monkeypatch.setattr(turno.socorro, 'qual', lambda *_: 'corpo')
    vez = turno.Turno('tô com dor no peito e suando frio', 'ia', None, None, [])
    texto = ''.join(e.get('pedaco', '') for e in vez.anda())
    assert (
        texto.startswith('**Ligue 192')
        and '188' not in texto
        and socorro.do_alarme(texto) == 'corpo'
    )


@pytest.mark.parametrize(
    'texto', ['$$70 - 36 = 5N_3$$', '2 × 0,175 + 3 × 0,28 = 0,35 + 0,84 = 1,19']
)
def test_nao_acusa_conta_certa(texto):
    assert conta.erradas(texto) == []


def test_plano_de_aula_nao_tem_data():
    assert 'NÃO ponha dia' in turno.calendario('plano de aula de cores, 30 min')
    assert 'Use só estas datas' in turno.calendario('plano de estudo pro enem')


def test_aperto_so_vale_para_estudo(monkeypatch):
    monkeypatch.setattr(turno.cv, 'loucura', lambda *_: 'apertado')
    viagem = turno.Turno('meu freio ta raspando e viajo amanhã', 'ia', None, None, [])
    prova = turno.Turno('tenho prova amanhã e não sei nada', 'ia', None, None, [])
    assert viagem.julga_loucura() == '' and prova.julga_loucura() == 'apertado'


def test_dr_da_obra_e_nao_o_medico():
    assert 'disjuntor' in conversa.explica_termos('meu DR cai toda hora')
    assert conversa.explica_termos('o dr. João atende hoje') == 'o dr. João atende hoje'
    assert '193' in socorro_textos.DA_CASA['gas']
