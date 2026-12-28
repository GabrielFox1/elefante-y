"""A própria IA mandou misturar água sanitária com vinagre "para lavar tênis branco". Aqui o programa confere o que
ela escreveu sobre produtos que não podem se encontrar, e avisa na pergunta e na resposta."""

import re

CLORO = r'(?:[áa]gua sanit[áa]ria|alvejante(?: com cloro)?|cloro|c[âa]ndida|q-?boa|hipoclorito)'
OUTROS = (
    r'(?:vinagre|lim[ãa]o|[áa]lcool|am[ôo]n[íi]aco?|am[ôo]nia|[áa]gua oxigenada|desinfetante|limpa[- ]vidros?|'
    r'desentupidor|soda c[áa]ustica|[áa]cido|removedor|tira[- ]limo)'
)
PAR = re.compile(rf'{CLORO}[^.\n]{{0,90}}{OUTROS}|{OUTROS}[^.\n]{{0,90}}{CLORO}', re.I)
JUNTA = re.compile(
    r'\b(?:mistur\w+|junt\w+|combin\w+|adicion\w+|acrescent\w+|solu[çc][ãa]o|com|e|mais|\+)\b', re.I
)
NEGA = re.compile(
    r'\b(?:n[ãa]o|nunca|jamais|evit\w+|sem|perig\w+|t[óo]xic\w+|proibid\w+|risco|cuidado|separad\w+|ou)\b',
    re.I,
)
LIMPEZA = re.compile(
    rf'{CLORO}|{OUTROS}|\b(?:limpar|lavar|clarear|encard\w+|mancha\w*|mofo|limo|rejunte|desentup\w+|branque\w+|desinfet\w+)\b',
    re.I,
)
REGRA = (
    '\n- PRODUTO DE LIMPEZA: nunca mande misturar água sanitária (cloro) com vinagre, limão, álcool, amoníaco, água oxigenada, '
    'desinfetante ou outro limpador: solta gás tóxico. Indique um produto só por vez, com enxágue entre um e outro.'
)
AVISO = (
    '\n\n**Atenção, correção do programa: NÃO misture água sanitária (ou cloro) com vinagre, limão, álcool, amoníaco nem outro '
    'produto de limpeza.** Isso solta um gás tóxico. Se a resposta acima disse para misturar, ela está errada. Use um produto '
    'só, enxágue bem e deixe a janela aberta.'
)


def mandou(texto):
    """A resposta manda juntar dois produtos perigosos?"""
    limpo = re.sub(r'[*_`]', '', str(texto))
    linhas = re.split(r'(?<=[.!?;])\s+|\n+', limpo)
    if any(PAR.search(x) and JUNTA.search(x) and not NEGA.search(x) for x in linhas):
        return True
    # lista de ingredientes: um em cada linha, para a mesma mistura
    perto = re.search(r'\bmistur\w+|\bsolu[çc][ãa]o\b|\bpasta\b', limpo, re.I)
    itens = [x for x in linhas if re.match(r'\s*(?:[-•]|\d+[.)])', x)]
    tem = [bool(re.search(p, ' '.join(itens), re.I)) for p in (CLORO, OUTROS)]
    return bool(
        perto
        and all(tem)
        and not re.search(r'\bn[ãa]o (?:os )?mistur\w+|\bnunca mistur\w+', limpo, re.I)
    )
