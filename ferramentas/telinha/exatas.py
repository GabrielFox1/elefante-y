"""O que a IA não pode dizer de memória: livro com autor e ano, artigo de lei, súmula, questão de prova.

A IA pequena inventa com cara de certo: três livros que não existem para um TCC, o "artigo 500" de um
código que acaba no 341. Com a internet ligada o caminho é o de sempre: procurar e mostrar a fonte.
"""

import re

LIVROS = re.compile(
    r'\b(?:\d+|uns|umas|alguns|algumas|dois|duas|tr[êe]s|cinco) (?:\w+ )?(?:livros?|autores|refer[êe]ncias?|artigos? cient[íi]ficos?|bibliografias?|fontes)\b|'
    r'\b(?:refer[êe]ncias?|bibliografia) (?:pro|pra|para|sobre|do|de) (?:o |a |meu |minha |um |uma )?(?:trabalho|tcc|artigo|pesquisa|monografia|projeto)\b|'
    r'\b(?:indica|recomenda|sugere|me passa|me d[áa]|lista)\w*\b.{0,20}\b(?:livros?|autores|refer[êe]ncias|artigos cient)',
    re.I,
)
COMO_CITAR = re.compile(
    r'\b(?:como (?:fa[çz]|cit|escrev|coloc|p[õo]e)|abnt|formato|modelo)\w*', re.I
)
QUESTAO = re.compile(
    r'\bquest[ãa]o (?:n[úu]mero )?\d+ (?:do|da) (?:enem|fuvest|vestibular|oab|prova)', re.I
)
SUMULA = re.compile(r'\bs[úu]mula (?:vinculante )?(?:n[ºo°.]* ?)?(\d+)', re.I)
ELEMENTO = re.compile(
    r'\belemento(?: qu[íi]mico)?(?: de)?(?: n[úu]mero(?: at[ôo]mico)?)? ?(\d{2,4})\b', re.I
)
ARTIGO = re.compile(r'\bart(?:igo|\.)? ?(?:n[ºo°.]* ?)?(\d[\d.]*)', re.I)
LEI = re.compile(
    r'\blei (?:complementar |federal )?(?:n[ºo°.]* ?)?(\d[\d.]{2,})(?:/| de |-)?(\d{2,4})?', re.I
)
# (como as pessoas chamam, nome, último artigo)
CODIGOS = (
    (r'constitui[çc][ãa]o|\bcf\b|\bcf/?88', 'Constituição Federal', 250),
    (r'c[óo]digo de tr[âa]nsito|\bctb\b', 'Código de Trânsito', 341),
    (r'c[óo]digo penal|\bcp\b', 'Código Penal', 361),
    (r'c[óo]digo civil|\bcc\b', 'Código Civil', 2046),
    (r'c[óo]digo de defesa do consumidor|\bcdc\b', 'Código de Defesa do Consumidor', 119),
    (r'\bclt\b', 'CLT', 922),
    (r'estatuto da crian[çc]a|\beca\b', 'Estatuto da Criança e do Adolescente', 267),
)
# as leis que todo mundo cita: a IA acerta o assunto
CONHECIDAS = {
    '8069',
    '8078',
    '9394',
    '9503',
    '10406',
    '11340',
    '11788',
    '8112',
    '13709',
    '10741',
    '9605',
    '8213',
    '13146',
    '14133',
    '8080',
}
LIGA = (
    'Ligue a **Internet**, no botão embaixo, e mande de novo: aí eu procuro e mostro de onde tirei.'
)


def resposta(p):
    """O texto certo para o pedido que só se responde com fonte, ou ''. Só vale sem internet e sem textos."""
    if LIVROS.search(p) and not COMO_CITAR.search(p) and len(p) < 300:
        return (
            'Livro, autor, ano e editora eu não digo de memória: é justo onde uma IA inventa, e num trabalho isso '
            f'custa caro.\n\n{LIGA}\n\nPara procurar sozinho, funcionam bem o **Google Acadêmico**, o **SciELO** e a '
            'biblioteca da sua escola ou faculdade. Se quiser, eu explico o assunto com o que sei, sem citar fonte.'
        )
    if QUESTAO.search(p):
        return f'Não sei de cor as questões das provas, e chutar seria inventar.\n\n{LIGA}\n\nOu cole aqui o texto da questão, que eu resolvo com você.'
    if (m := ELEMENTO.search(p)) and int(m[1]) > 118:
        return f'Esse elemento **não foi descoberto**. A tabela periódica vai até o 118, o oganessônio. O {m[1]} só existe em contas de teoria.'
    if m := ARTIGO.search(p):
        numero = int(m[1].replace('.', '') or 0)
        for padrao, nome, ultimo in CODIGOS:
            if re.search(padrao, p, re.I) and numero > ultimo:
                return (
                    f'Pelo que sei, **esse artigo não existe**: o último artigo da parte principal da {nome} é o {ultimo}.'.replace(
                        'da Código', 'do Código'
                    ).replace('da Estatuto', 'do Estatuto')
                    + f' Confira o número.\n\n{LIGA}'
                )
    if m := SUMULA.search(p):
        if 'vinculante' in p.lower() and int(m[1]) > 100:
            return f'Não conheço essa súmula, e o número está muito acima das súmulas vinculantes que existem, que são poucas dezenas. Confira o número.\n\n{LIGA}'
    if (m := LEI.search(p)) and m[1].replace('.', '') not in CONHECIDAS:
        return f'Essa lei eu não conheço de memória, e não vou adivinhar o que ela diz.\n\n{LIGA}\n\nO texto oficial de toda lei federal está em **planalto.gov.br**.'
    return ''
