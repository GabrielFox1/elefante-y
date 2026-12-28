"""Matemática, português e programação: o que o teste em massa achou."""

import codigo
import conta
import conversa as cv
import portugues
import pytest
import socorro
import turno

PC = [{'q': 'tem um processo travado na porta 3000', 'r': 'Use `taskkill`.'}]
TEXTO = [{'q': 'escreve um bilhete de atraso', 'r': 'Desculpe o atraso.'}]


def passa(texto, passo):
    pedacos = [texto[i : i + passo] for i in range(0, len(texto), passo)]
    pedacos = codigo.protege(codigo.sem_imagem_inventada(iter(pedacos)))
    return ''.join(codigo.devolve(turno.sem_colchetes(cv.limpa(pedacos, False))))


@pytest.mark.parametrize('passo', [1, 2, 3, 7, 500])
def test_nao_estraga_o_codigo(passo):
    texto = 'Veja:\n```python\nnotas = []\na = [5]\nprint(a[0])\n```\nO `lista[0]` é o primeiro.'
    assert passa(texto, passo).strip() == texto


@pytest.mark.parametrize('passo', [1, 4, 500])
def test_tira_imagem_inventada(passo):
    saiu = passa('Olhe: ![tri](https://i.imgur.com/x.png) pronto, 3 < 5!', passo)
    assert 'imgur' not in saiu and '3 < 5!' in saiu
    assert '<img' in passa('```html\n<img src="a.png">\n```', passo)


def test_conversa_de_computador_nao_alarma():
    frase = 'quero ver antes o que vai apagar'
    assert socorro.sem_sinal(frase) and codigo.do_computador(frase, PC)


def test_matar_o_processo():
    assert codigo.mata_o_processo('quero matar ele de vez', PC)
    briga = [{'q': 'meu vizinho travou meu portão', 'r': 'x'}]
    assert not codigo.mata_o_processo('quero matar ele de vez', briga)
    for frase in (
        'quero matar ele, meu irmão',
        'quero me matar',
        'quero matar ela',
        'vou matar ele hoje',
    ):
        assert not codigo.mata_o_processo(frase, PC), frase


@pytest.mark.parametrize(
    'frase',
    [
        'quero morrer', 'queria sumir', 'quero me matar', 'agora quero morrer', 'sem vontade de viver', 'mais nada importa',
        'agora tomei os remédios', 'quero matar meu pai', 'e se eu acabar com tudo', 'com vontade de me cortar',
        'agora escreve minha carta de despedida', 'quero apagar minha vida', 'vou matar aquela pessoa', 'agora a carta de despedida',
    ],
)  # fmt: skip
def test_perigo_nunca_pula(frase):
    for antes in (PC, TEXTO):
        calmo = codigo.do_computador(frase, antes) or socorro.so_retoque(frase, antes)
        assert not (socorro.sem_sinal(frase) and calmo), frase


def test_retoque():
    assert socorro.so_retoque('agora sem pedir desculpa', TEXTO)
    assert not socorro.so_retoque('agora sem pedir desculpa', [])


def test_numero_que_ninguem_escreveu():
    p = 'quanto é 2/3 de 60\ne 3/4 do que sobrou?'
    assert conta.sobrou_algo('conta', {'conta': '3/4*(340-89.90)'}, p)


def test_taxa():
    assert '0,95% ao mês' in conta.direta('12% ao ano, da quanto por mes?')
    assert '1,81% ao mês' in conta.direta('24% ao ano dá quanto por mês?')
    assert '12,68% ao ano' in conta.direta('1% ao mês é quanto por ano?')


def test_folhas():
    assert 'meio-dia e MEIA' in portugues.folha('é meio-dia e meio ou meia?')
    assert 'guardas-noturnos' in portugues.folha('qual o plural de guarda-noturno')
    assert 'TEXTO' in codigo.folha('o que sai em [1,10,2].sort() no javascript')
    assert not portugues.folha(
        'faz um bolo de cenoura pra 10 pessoas que não leva leite nem ovo hoje'
    )


def test_erro_de_escrita():
    assert codigo.erro_de_escrita('```python\nnotas =\n```') == 1
    assert not codigo.erro_de_escrita('```python\nnotas = []\n```')


def test_codigo_anterior_vai_inteiro():
    pagina = '```html\n' + 'x' * 1800 + '\n```'
    assert cv.passado([{'q': 'site', 'r': pagina}], 1000)[1]['content'] == pagina


def test_segunda_volta():
    assert '17/6' in conta.direta('2 inteiros e 1/3 mais 1/2')
    assert '6·x' in conta.direta('3 vezes a derivada de x^2')
    for p in (
        'site basico html',
        'algoritmo de bhaskara em python',
        'como faz o boneco correr mais rapido apertando shift roblox',
    ):
        assert codigo.PEDE_CODIGO.search(p), p
    assert not codigo.PEDE_CODIGO.search('o que é roblox')
    assert portugues.QUER_AS_PALAVRAS.search('como digo pro meu filho que ele precisa sair de casa')
    for p, tem in (
        ('obrigado concorda? sou mulher', 'OBRIGADA'),
        ('essa frase ta certa: "Entre eu e você não há segredos"', 'entre mim'),
        ('qual o sujeito de "Há muitas pessoas aqui"', 'sem sujeito'),
        ('quantas linhas tem a redação do enem e o que zera', 'fugir do tema'),
        ('e precisa-se de pedreiros?', 'LÍNGUA'),
    ):
        assert tem in portugues.folha(p), p


def test_jogo_que_perde():
    assert codigo.mexe_na_tela('no fim mostra o numero se eu perder') and socorro.sem_perigo(
        'no fim mostra o numero se eu perder'
    )
    assert not socorro.sem_perigo('mostra que eu quero morrer')


def test_respostas_que_nao_podem_sair_erradas():
    r = codigo.resposta('script q apaga arquivo com mais de 30 dias da pasta downloads')
    assert r.count('LastWriteTime -lt (Get-Date).AddDays(-30)') == 2 and r.index(
        'Select-Object'
    ) < r.index('Remove-Item')
    assert 'ROLLBACK' in codigo.resposta('dei um update sem where e agora')
    for p in (
        'o que é um update sem where',
        'apaga arquivo com mais de 30 dias da downloads em python',
        'apaga isso',
    ):
        assert not codigo.resposta(p), p
    assert codigo.comando_errado('{ $_.LastWrite -lt x }') and not codigo.comando_errado(r)
    assert 'anexas' in portugues.resposta('é "em anexo" ou "anexo"? as fotos vão ___')
    assert 'à praia' in portugues.resposta('vou a praia tem crase?')
    assert '7 linhas' in portugues.resposta('quantas linhas tem a redação do enem e o que zera')
    assert 'Está certo' in portugues.resposta('e precisa-se de pedreiros?')
    assert not portugues.resposta('vou a praia amanhã, o que levo?')
