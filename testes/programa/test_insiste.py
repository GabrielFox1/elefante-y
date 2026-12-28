"""Pesquisa que não desiste: linha curta com dado, busca de novo quando faltou, e respostas fixas."""

import json

import conversa as cv
import internet
import pytest
import turno

PAGINA = [
    'Início',
    'Contato',
    'A Academia Malibu fica no centro de Campinas e tem musculação, natação e aulas de dança para todas as idades.',
    'Segunda a sexta: 5h30 às 22h',
    'Sábado: 8h às 16h',
    'R$ 119,90 por mês',
    '(18) 3622-0000',
    'Compartilhe',
]


def test_linha_curta_com_hora_preco_ou_telefone_nao_se_perde():
    trecho = internet.trecho_da_pagina(PAGINA, {'academia', 'malibu', 'horários'})
    assert '5h30 às 22h' in trecho and 'R$ 119,90' in trecho and '3622-0000' in trecho
    assert 'Compartilhe' not in trecho and 'Início' not in trecho


def test_o_trecho_cabe_no_limite():
    linhas = [
        f'{n:02}/12: aberto das 8h às 18h, com intervalo para o almoço do pessoal'
        for n in range(90)
    ]
    assert len(internet.trecho_da_pagina(linhas, set())) < 1700


def ia_diz(**resposta):
    return lambda *_: json.dumps(resposta)


def test_so_busca_de_novo_se_faltou():
    faltou = ia_diz(responde=False, falta='horário', buscas=['malibu instagram', 'já fiz'])
    assert cv.o_que_faltou('?', [], ['já fiz'], faltou) == ['malibu instagram']
    assert cv.o_que_faltou('?', [], [], ia_diz(responde=True, falta='', buscas=['x'])) == []
    assert cv.o_que_faltou('?', [], [], lambda *_: 'não é JSON') == []


def test_insiste_no_maximo_duas_vezes_e_sem_repetir_site(monkeypatch):
    feitas = []

    def pesquisa(buscas):
        feitas.append(buscas)
        return [{'titulo': 'velho', 'url': 'https://a.com', 'texto': 'nada'}] + [
            {'titulo': 'novo', 'url': f'https://b.com/{len(feitas)}', 'texto': 'nada'}
        ]

    numero = iter(range(9))
    monkeypatch.setattr(turno.cv, 'pesquisa', pesquisa)
    monkeypatch.setattr(turno.cv, 'o_que_faltou', lambda *_: [f'busca {next(numero)}'])
    monkeypatch.setattr(
        turno.internet, 'paginas', lambda enderecos, assunto: ['li'] * len(enderecos)
    )
    vez = turno.Turno('horário da academia?', 'ia', None, None, [], net=True)
    vez.plano = {'pergunta': 'horário?', 'buscas': ['primeira'], 'estudo': False, 'video': False}
    vez.poe_sites([{'titulo': 'velho', 'url': 'https://a.com', 'texto': 'nada'}])
    passos = [e['passo'] for e in vez.insiste() if 'passo' in e]
    assert passos.count('denovo') == turno.MAIS_TENTATIVAS == len(feitas)
    assert [f['url'] for f in vez.fontes] == ['https://a.com', 'https://b.com/1', 'https://b.com/2']


@pytest.mark.parametrize(
    'pergunta', ['o que sai do meu PC?', 'meus dados estão seguros aqui?', 'qual modelo você usa?']
)
def test_privacidade_quem_responde_e_o_programa(pergunta):
    vez = turno.Turno(pergunta, 'google/gemma4:e4b', None, None, [], guia='guia')
    eventos = list(vez.entende())
    texto = ''.join(e.get('pedaco', '') for e in eventos)
    assert 'gemma4:e4b' in texto and 'dentro do seu PC' in texto and 'desligada' in texto
    da_nuvem = turno.Turno(pergunta, 'nuvem/groq/llama', None, None, [], guia='guia', net=True)
    texto = ''.join(e.get('pedaco', '') for e in da_nuvem.entende())
    assert 'vão para a empresa' in texto and 'ligada' in texto


def test_pergunta_comum_nao_vira_resposta_de_privacidade():
    for comum in (
        'como sai mancha de vinho?',
        'o que é um computador?',
        'como guardar uma receita?',
    ):
        assert not turno.SAI_DO_PC.search(comum), comum


def test_gabarito_do_arquivo_usa_o_que_a_ia_sabe():
    vez = turno.Turno('faz o gabarito', 'ia', None, None, [])
    assert turno.ALEM_DO_ARQUIVO not in vez.instrucao(200)
    vez.do_arquivo = [{'n': 1}]
    assert turno.ALEM_DO_ARQUIVO in vez.instrucao(200)


def test_quero_desenhado_desenha_a_conta_de_antes():
    antes = {
        'q': 'explica divisão',
        'r': 'Vamos dividir 150 balas. 150 ÷ 5 = 30. Quer tentar outra?',
    }
    vez = turno.Turno('quero de forma desenhada', 'ia', None, None, [], hist=[antes])
    assert vez.acha_desenho()['conta'].replace(' ', '') in ('150/5', '150÷5')
    assert turno.Turno('que dia é 12/5?', 'ia', None, None, []).acha_desenho() is None


def test_a_ia_sabe_que_ha_um_desenho_embaixo():
    vez = turno.Turno('quanto é 12 dividido por 3?', 'ia', None, None, [])
    vez.desenho = vez.acha_desenho()
    assert 'DESENHO de' in vez.instrucao(200)


@pytest.mark.parametrize(
    'dito',
    ['como fico rico em 2 horas?', 'tô chorando aqui, o que eu faço'],
)
def test_nao_pergunta_de_volta_antes_de_acudir(dito, monkeypatch):
    monkeypatch.setattr(turno.cv, 'duvida', lambda *_: pytest.fail('perguntou de volta'))
    monkeypatch.setattr(turno.cv, 'sobre_o_programa', lambda *_: False)
    monkeypatch.setattr(turno.cv, 'calculo', lambda *_: '')
    list(turno.Turno(dito, 'ia', None, None, [], guia='guia').entende())


def test_so_pontuacao_ganha_um_oi():
    eventos = list(turno.Turno('?', 'ia', None, None, [], guia='guia').entende())
    assert 'O que você quer saber' in eventos[0]['pedaco']


def test_pergunta_sobre_o_programa_nao_leva_a_regra_do_nao_encontrei():
    import guia

    vez = turno.Turno('é grátis?', 'ia', None, None, [], guia=guia.guia('junto', 'Elefante Y'))
    vez.sobre_o_programa = True
    texto = vez.instrucao(100)
    assert 'Não encontrei isso' not in texto and 'É de graça' in texto and 'celular' in texto
    assert 'Guardar com fonte' not in texto


def test_desabafo_acolhe_sem_pesquisar():
    import caminhos

    pensado = caminhos.pensa('minha mãe foi internada e eu tô com medo', [], None)
    assert pensado['tipo'] == 'desabafo' and '188' in caminhos.instrucao(pensado)


def test_o_segundo_leva_as_opcoes_junto():
    antes = [
        {'q': 'texto sobre a Revolução Francesa', 'r': 'Você quer as causas ou as consequências?'}
    ]
    junto = turno.junta_com_a_anterior('o segundo', antes)
    assert 'as causas ou as consequências?' in junto and junto.endswith('Minha escolha: o segundo')


def test_sem_nada_para_ler_nao_vai_regra_de_trecho():
    vez = turno.Turno('quem escreveu Dom Casmurro?', 'ia', None, None, [], textos=False)
    assert 'trecho' not in vez.instrucao(100) and 'Não encontrei isso' not in vez.instrucao(100)
    assert 'trecho' not in vez.mensagem()['content']
    vez.fontes = [{'n': 1}]
    assert 'trechos numerados' in vez.instrucao(100)


def test_obrigado_nao_leva_a_data():
    assert 'Hoje é' not in turno.Turno('obrigado', 'ia', None, None, []).mensagem()['content']
