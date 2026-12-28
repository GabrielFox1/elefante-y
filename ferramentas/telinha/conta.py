"""Lê a integral, a derivada ou a equação direto do pedido, sem a IA, e manda para a calculadora.

A IA pequena às vezes troca a função ou perde os limites ao preencher a conta. Aqui, ou o pedido é
claro e a conta sai exata, ou devolve '' e o programa segue pelo caminho de sempre.
"""

import re

import calcula

NUMERO = r'-?\d+(?:[.,]\d+)?'
LIMITES = re.compile(
    rf'[,;]?\s*(?:(?:com x )?(?:indo )?(?:de|entre)|no intervalo de)\s+({NUMERO})\s+(?:a|at[ée]|e)\s+({NUMERO})\b',
    re.I,
)
# só letras de conta: qualquer outra palavra quer dizer que não entendi
EXPRESSAO = r'[\dxyze+\-*/^().,²³ ]|ln|log|sen|sin|cos|tan|tg|raiz|sqrt|pi|exp'
FUNCAO = re.compile(rf'(?:{EXPRESSAO})+', re.I)


# isto muda a conta, e a calculadora só faz a primeira derivada e a integral simples
OUTRA_CONTA = re.compile(
    r'\b(?:segunda|terceira|quarta|[2-9][ªa]|ordem|parcial|parciais|impl[íi]cita|dupla|tripla|ponto|'
    r'rela[çc][ãa]o|respeito|quando|x\s*=)',
    re.I,
)


def outra_conta(p):
    """Derivada segunda, parcial, no ponto...: melhor não calcular do que calcular outra coisa."""
    return bool(re.search(r'deriv|integra', p, re.I) and OUTRA_CONTA.search(p))


def junto(t):
    """A conta sem espaço nem enfeite, para comparar o que a pessoa escreveu com o que a IA preencheu."""
    t = (
        str(t)
        .lower()
        .replace('²', '^2')
        .replace('³', '^3')
        .replace('**', '^')
        .replace('sin', 'sen')
    )
    t = re.sub(r'\bao quadrado\b', '^2', re.sub(r'\bao cubo\b', '^3', t))
    return re.sub(r'[\s*·×]', '', t).replace(',', '.')


FUNCOES = re.compile(r'sen|cos|tan|tg|ln|log|raiz|sqrt|exp|e\^', re.I)


OPERACOES = (
    (re.compile(r'\braiz', re.I), re.compile(r'sqrt|raiz|√|\^\(?(1/|0\.)')),
    (re.compile(r'\bao (quadrado|cubo)\b|\belevad|\bpot[êe]ncia|\^|²|³', re.I), re.compile(r'\^')),
    (re.compile(r'\bfatorial\b|\d!', re.I), re.compile(r'!|fat')),
)


NUMEROS = re.compile(r'\d+(?:[.,]\d+)*')
VALOR = r'(?:r\$\s*)?(\d+(?:[.,]\d+)*)'
CENTO = r'(\d+(?:[.,]\d+)?)\s*(?:%|por cento)'
# "150 com 25% de desconto, quanto era?": a conta é ao contrário, e a IA pequena faz a direta
AVESSO = re.compile(
    r'\b(era|eram|antes|original|custava|paguei|dentro|embutid\w*|incluíd\w*|inclus\w*|lucro|que aument\w*|de quanto)\b'
    r'|\bsem os?\b.*(%|por cento)',
    re.I,
)
PALAVRA_DE_CONTA = re.compile(
    r'\b(metade|dobro|triplo|qu[áa]druplo|ter[çc]o|quarto de|quinto de|m[ée]dia)\b', re.I
)
# aqui falta uma fórmula, e não só os números: "bola de 45 m, g=10, quanto tempo?" virava 45 ÷ 10
PRECISA_DE_FORMULA = re.compile(
    r'\b(?:g|v|a|m|h|c|k|r|i|u|p|n|t)\s*=\s*\d|\b(?:velocidade|acelera\w+|altura|queda|solta|cai|for[çc]a|massa|densidade|press[ãa]o|'
    r'energia|pot[êe]ncia|watts?|kwh|volts?|amp[eè]res?|ohms?|resist[êe]ncia|calorias?|joules?|newtons?|mols?|molar|ph|gotas?|'
    r'[áa]rea|volume|per[íi]metro|raio|di[âa]metro|c[íi]rculo|tri[âa]ngulo|cilindro|esfera|probabilidade|chances?|imc|km/h|m/s)\b',
    re.I,
)
PRESTACAO = re.compile(r'financ|parcel|presta[çc]|\d\s*x\b|\bvezes de\b', re.I)
TAXA = re.compile(
    r'(?:%|por cento)\s*(?:ao|a|por|de)?\s*(m[êe]s|ano|dia|am\b|aa\b|a\.m|a\.a)', re.I
)
PRAZO = re.compile(r'(\d+)\s*(m[êe]s|ano|dia)', re.I)


def valor(n):
    """'1.500' é mil e quinhentos; '1.5' e '1,5' são um e meio."""
    if ',' in n or re.fullmatch(r'\d{1,3}(?:\.\d{3})+', n):
        n = n.replace('.', '').replace(',', '.')
    return float(n) if n.count('.') < 2 else -1.0


def periodo(nome):
    return {'m': 'mes', 'a': 'ano', 'd': 'dia'}[
        'm' if nome[:2] in ('am',) or nome.startswith('a.m') else nome[0]
    ]


def sobrou_algo(tipo, dados, p):
    """A conta da IA esqueceu alguma parte do pedido? Então ela não ganha o carimbo de certa."""
    p = p.lower()
    if (
        so_numeros(p) != ''
    ):  # conta só de números que `direta` recusou: a IA não pode carimbar no lugar
        return True
    if AVESSO.search(p) or PALAVRA_DE_CONTA.search(p) or len(re.findall(r'%|por cento', p)) > 1:
        return True
    if tipo == 'conta' and PRECISA_DE_FORMULA.search(p):
        return True
    if tipo == 'juros' and PRESTACAO.search(p):
        return True
    usados = [
        valor(n)
        for v in dados.values()
        for n in NUMEROS.findall(
            str(v) if not isinstance(v, float) else f'{v:.10f}'.rstrip('0').rstrip('.')
        )
    ]
    prazo, taxa = PRAZO.search(p), TAXA.search(p)
    trocado = None
    if tipo == 'juros' and prazo and taxa and periodo(prazo[2]) != periodo(taxa[1]):
        if (periodo(taxa[1]), periodo(prazo[2])) != ('mes', 'ano'):
            return True  # taxa ao ano por 6 meses: aqui a IA punha 6 anos
        trocado = float(prazo[1])
        if float(dados.get('tempo') or 0) != trocado * 12:
            return True
    for achado in NUMEROS.finditer(p):
        n = valor(achado[0])
        por_cento = re.match(r'\s*(?:%|por cento)', p[achado.end() :])
        if n in usados:
            usados.remove(n)
        elif por_cento and round(n / 100, 10) in usados:
            usados.remove(round(n / 100, 10))
        elif n == trocado:
            trocado = None
        else:
            return True
    if tipo == 'conta':  # número que ninguém escreveu: a IA copiava o do exemplo ("340-89,90")
        do_pedido = {valor(x) for x in NUMEROS.findall(p)}
        do_pedido |= {round(x / 100, 10) for x in do_pedido} | {1.0, 100.0}
        return any(u not in do_pedido for u in usados)
    return False


def percentual_ao_contrario(p):
    """As perguntas de loja que a IA pequena erra. Devolve (conta por extenso, resultado) ou None."""
    p = re.sub(r'\s+', ' ', p.lower())
    if len(NUMEROS.findall(p)) != 2 or re.search(r'(?<![\w\d])[-−]\s?\d', p):
        return None
    if m := re.search(
        rf'{VALOR} (?:é|e|são|sao|equivale a|representa) {CENTO} de (?:quanto|qual|que)', p
    ):
        a, c = valor(m[1]), valor(m[2])
        return (f'{m[1]} ÷ ({m[2]} ÷ 100)', a / (c / 100)) if c else None
    if m := re.search(
        rf'\bde {VALOR} (?:para|pra|pro|a) {VALOR}\b.*\bquant\w* (?:%|por cento|porcento)', p
    ):
        a, b = valor(m[1]), valor(m[2])
        if not a:
            return None
        rumo = 'aumento' if b > a else 'queda'
        return f'({calcula.fmt(b)} − {calcula.fmt(a)}) ÷ {calcula.fmt(a)} × 100, {rumo} em %', abs(
            b - a
        ) / a * 100
    pergunta = r'\b(?:quanto|qual)\b.{0,25}\b(?:era|custava|valia|antes|original|sem o desconto|sem o aumento)\b'
    cento = re.search(CENTO, p)
    if not cento or not re.search(pergunta, p):
        return None
    # o número já é o preço de antes, ou é o próprio desconto, ou se pergunta quanto foi o desconto
    ja_era = r'\b(?:custava|era|valia)\b[^\d?]{0,12}(?:r\$ ?)?\d'
    do_desconto = r'\b(?:economi\w+|perd\w+|ganh\w+|desconto de|poup\w+)\b[^\d%]{0,8}(?:r\$ ?)?\d+(?:[.,]\d+)?(?! ?(?:%|por cento|\d))'
    if re.search(
        rf'{ja_era}|{do_desconto}|quanto (?:era|foi) o (?:desconto|aumento)|(?<![\w\d])[-−]\s?\d', p
    ):
        return None
    c = valor(cento[1])
    outro = next((valor(n[0]) for n in NUMEROS.finditer(p) if n.start() != cento.start(1)), 0)
    desceu = re.search(r'desconto|\bbaix|\bcaiu|abat|redu[çz]', p)
    subiu = re.search(r'aument|\bsub(?:iu|ir)|acr[ée]sc|reajust', p)
    if bool(desceu) == bool(subiu) or not 0 < c < 100:
        return None
    sinal, fator = ('−', 1 - c / 100) if desceu else ('+', 1 + c / 100)
    return f'{calcula.fmt(outro)} ÷ (1 {sinal} {cento[1]} ÷ 100)', outro / fator


def inteira(pedaco, texto):
    """O pedaço está no texto e não é parte de uma conta maior: "3x" não vale por "3x^2+5x"."""
    antes, depois = r'(?<![\d+\-/^.(])', r'(?![\d+\-/^)]|[.]\d)'
    return bool(pedaco) and bool(re.search(antes + re.escape(pedaco) + depois, texto))


def igual_ao_pedido(tipo, dados, p):
    """A IA pequena às vezes já resolve metade ao preencher. A função e a equação têm de estar no pedido."""
    if tipo in ('derivada', 'integral'):
        return False  # ou `direta` entendeu o pedido inteiro, ou não há carimbo de certa
    if tipo == 'conta':  # "raiz de 144" com a conta "144" daria 144
        escrita = junto(dados.get('conta') or '')
        return all(not pede.search(p) or tem.search(escrita) for pede, tem in OPERACOES)
    if tipo in ('equacao', 'sistema') and '=' in p:
        equacoes = [junto(e) for e in dados.get('equacoes') or []]
        return all(inteira(e, junto(p)) and not FUNCOES.search(e) for e in equacoes)
    return True


TEM_FUNCAO = r'(?:ln|log|sen|cos|tan|tg|raiz|sqrt|exp)'
AMBIGUA = re.compile(
    rf'{TEM_FUNCAO}(?!\()|\^-?[\d.,]+\s*[xyz(/]|/\s*[\d.,]+\s*[xyz(]|\^\s*[xyz]\s*[xyz(\d]', re.I
)


def arruma(t):
    """ "sen 2x" vira "sen(2x)" e "e^2x" vira "e^(2x)". O que dá para ler de dois jeitos vira ''."""
    t = re.sub(r'\bsin\b', 'sen', t, flags=re.I)
    t = re.sub(
        r'\b(ln|log|sen|cos|tan|tg)\s*(\d*[xyz])(?=\s*(?:[+\-)=]|$))', r'\1(\2)', t, flags=re.I
    )
    t = re.sub(r'\braiz\s*(?:de\s+)?(\d*[xyz])\s*$', r'raiz(\1)', t, flags=re.I)
    t = re.sub(r'\be\^(-?\d*[xyz])(?=\s*(?:[+\-)=]|$))', r'e^(\1)', t, flags=re.I)
    return '' if AMBIGUA.search(re.sub(r'\s+\(', '(', t)) else t


def expressao(t):
    t = re.sub(r'\bd[xyz]\b', ' ', t, flags=re.I)
    t = arruma(t.replace('²', '^2').replace('³', '^3').strip(' .,;:?!'))
    if re.search(r'\se\s|,\s|\)\s*[\dxyz(]|[xyz\d]\s+\(|[xyz]\(', t) or len(letras(t)) > 1:
        return ''  # "x^2 e 3x" são duas contas; com duas letras, não se sabe qual varia
    return t if t and re.search(r'[xyz\d]', t) and FUNCAO.fullmatch(t) else ''


def letras(t):
    return set(re.findall(r'[xyz]', t.lower().replace('exp', '')))


# o que pode vir antes da conta sem mudar a conta. Qualquer outra palavra, número ou sinal: não calcula
ENFEITE = re.compile(
    r'(?:\W|\b(?:oi|ol[áa]|me|a|o|qual|quanto|quais|[ée]|calcul\w+|ach\w+|encontr\w+|resolv\w+|determin\w+|'
    r'faz|fa[çc]a|fazer|quero|queria|preciso|saber|como|ajud\w+ (?:com|na|a)|expli\w+|mostr\w+|d[áa]|pra|para|vc|'
    r'voc[êe]|pode|esta|essa|est[áa]|uma|equa[çc][ãa]o|valor de|x|vale|professor)\b)*',
    re.I,
)


def so_enfeite(antes):
    return bool(ENFEITE.fullmatch(antes)) and not re.search(
        r'[-+*/^=\d]|\bcom\s+a?\s*$(?<!ajuda com a )', antes
    )


def le(p):
    """Os campos para calcula.resolve, ou None. Só vale se o pedido INTEIRO foi entendido."""
    p = re.sub(r'\b(?:passo a passo|por favor|pra mim|pfv?|obrigad[oa])\b', ' ', p, flags=re.I)
    p = re.sub(
        r'[,;]?\s*\b(?:quanto (?:[ée]|vale)|qual (?:[ée] )?o valor de)( o)? ?x?\W*$',
        '',
        p,
        flags=re.I,
    )
    if m := re.fullmatch(
        r'[\s.,:;¿]*(?:quanto [ée]|qual(?: [ée])?|calcule|calcula)?\s*(?:a )?raiz(?: quadrada)? de (\d+)\W*',
        p,
        re.I,
    ):
        return {'tipo': 'conta', 'conta': f'raiz({m[1]})'}
    if m := re.search(r'\bintegra(?:l|r|)\b', p, re.I):
        return so_enfeite(p[: m.start()]) and le_integral(p[m.end() :])
    if m := re.search(
        r'\bderiv(?:ada|ar|a|e)\b(?:\s+(?:de|da fun[çc][ãa]o|a fun[çc][ãa]o))?\s*:?', p, re.I
    ):
        conta = expressao(re.sub(r'^\s*(?:f\s*\(\s*x\s*\)|y)\s*=', '', p[m.end() :]))
        return so_enfeite(p[: m.start()]) and conta and {'tipo': 'derivada', 'conta': conta}
    if p.count('=') != 1 or re.search(r'\d\s*!', p):
        return None
    m = re.search(r'(?:^|[\s:])([\dxyz(+\-][^:=\n]*=[^:=\n]+)$', p.strip(' .?!'), re.I)
    if not m or not so_enfeite(p.strip(' .?!')[: m.start(1)]):
        return None
    lados = [expressao(x) for x in m[1].split('=')]
    letra_embaixo = re.search(r'/\s*(?:\(|\d*[xyz])', m[1])  # aí há valores de x que não valem
    if not all(lados) or len(letras(m[1])) != 1 or FUNCOES.search(junto(m[1])) or letra_embaixo:
        return None
    return {'tipo': 'equacao', 'conta': ' = '.join(lados)}


def le_integral(resto):
    """O que vem depois da palavra "integral": a função e, se houver, os limites."""
    resto = re.sub(r'^\s*passo\s*:|^\s*:', '', resto)
    limites = {}
    if n := LIMITES.search(resto):
        antes, depois = resto[: n.start()].strip(), resto[n.end() :].strip(' .?!')
        if (antes and depois) or re.match(r'[-+*/^:\d]|pi\b', depois):
            return None  # "de 0 a 1/2", "de 0 a 2 + 5", "de 0 a 3 dividido por 2"
        resto, limites = antes or depois, {'de_x': n[1], 'ate_x': n[2]}
    resto = re.sub(r'^\s*(?:definida|indefinida)?\s*(?:(?:de|da|do)\s+)*', '', resto, flags=re.I)
    conta = expressao(resto)
    # com limites, só função que não tem buraco no meio; e seno de 180 seria em graus
    if limites and re.search(r'/|\^\(?-|ln|log|tan|tg|raiz|sqrt|sen|cos', conta, re.I):
        grande = max(abs(float(v.replace(',', '.'))) for v in limites.values()) > 7
        if re.search(r'/\s*[^\d\s]|\^\(?-|ln|log|tan|tg|raiz|sqrt', conta, re.I) or grande:
            return None
    return conta and {'tipo': 'integral', 'conta': conta, **limites}


UNIDADES = dict(
    zip(
        'zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove'.split(),
        range(20),
        strict=True,
    )
)
UNIDADES |= {'uma': 1, 'duas': 2, 'tres': 3, 'catorze': 14}
DEZENAS = dict(
    zip(
        'vinte trinta quarenta cinquenta sessenta setenta oitenta noventa'.split(),
        range(20, 100, 10),
        strict=True,
    )
)
CENTENAS = dict(
    zip(
        'cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos'.split(),
        range(100, 1000, 100),
        strict=True,
    )
)
VALE = UNIDADES | DEZENAS | CENTENAS | {'cem': 100}
FALADO = re.compile(
    rf'\b(?:{"|".join(sorted(VALE | {"mil": 0}, key=len, reverse=True))})(?:(?: e)? (?:{"|".join(sorted(VALE | {"mil": 0}, key=len, reverse=True))}))*\b',
    re.I,
)


def em_algarismos(p):
    """ "cento e quarenta e quatro" vira "144". Um "um" ou "uma" sozinho fica como está."""

    def troca(m):
        total = parte = 0
        for palavra in re.findall(r'\w+', m[0].lower()):
            if palavra == 'mil':
                total, parte = total + (parte or 1) * 1000, 0
            elif palavra != 'e':
                parte += VALE[palavra]
        return m[0] if m[0].lower() in ('um', 'uma') else str(total + parte)

    return FALADO.sub(troca, p)


SINAIS_FALADOS = (
    (r'\bdividid[oa]s?\s+(?:por|pra|para)\b|÷|(?<=[\d)])\s+:\s+(?=[\d(])', ' / '),
    (r'\b(?:vezes|multiplicad[oa]s? por)\b|×|(?<=\d)\s*x\s*(?=\d)', ' * '),
    (r'\bmais\b', ' + '),
    (r'\bmenos\b|[−–]', ' - '),
)


def so_numeros(p):
    """A conta que é só números e sinais, pronta para a calculadora. '' se não é, None se dá para ler de dois jeitos."""
    t = p.lower().strip()
    if not re.match(r'[-(]', t):
        t = re.sub(
            r'^\W*(?:quanto\s+(?:[ée]|d[áa]|vale)|calcul[ae]|qual [ée] o resultado de|me diz)\s+',
            '',
            t,
        )
    t = re.sub(r'\s*(?:=|[ée] quanto|quanto (?:[ée]|d[áa])|d[áa] quanto)?\s*[?.!]*\s*$', '', t)
    t = re.sub(r'(\d+) inteiros? e (\d+)/(\d+)', r'(\1+\2/\3)', t)  # número misto
    falada = 'dividid' in t
    t = re.sub(r'(?<![\d/.,^])(\d+)/(\d+)(?![\d/.,^])', r'(\1/\2)', t)  # 3/4 colado é uma fração
    for sinal, simbolo in SINAIS_FALADOS:
        t = re.sub(sinal, simbolo, t)
    if re.search(r'[^\d\s.,+\-*/()]', t) or not re.search(r'\d\)?\s*[-+*/]\s*[-(]?\s*[\d(]', t):
        return ''
    if re.search(r'\d\s+\d|\)\s*[\d(]|\d\s*\(|,\s|/\s*[\d.,]+\s*/|[-+*/]\s*[-+*/]\s*[-+*/]', t):
        return None
    if re.search(r'\(\d+/\d+/|\)\s*/\s*\d+\s*/', t) or re.fullmatch(r'\s*\(\d+/\d+\)\s*', t):
        return ''  # "3/4" sozinho é fração ou data, e não conta
    if falada and re.search(r'[-+]', re.sub(r'\([^()]*\)', '', t)):
        return None  # "12 dividido por 2+4"
    return t.replace(' ', '')


POR_MES = re.compile(
    r'(?:r\$ ?)?(\d+(?:[.,]\d+)*)(?: reais| conto\w*)? (?:por|todo|cada|ao) m[êe]s', re.I
)
JURO_DO_MES = re.compile(r'(\d+(?:[.,]\d+)?) ?(?:%|por cento)(?: (ao|por|a) (m[êe]s|ano))?', re.I)


def deposito_mensal(p):
    """ "guardar 500 por mês a 0,8% por 3 anos": sem isto a IA dava R$ 666."""
    p = re.sub(r'\s+', ' ', p.lower())
    guarda = re.search(r'\b(?:guard|junt|invest|deposit|poup|aplic|coloc|p[ôo]r|botar)\w*', p)
    valor_, taxa, prazo = (
        POR_MES.search(p),
        JURO_DO_MES.search(p),
        re.search(r'(\d+) ?(anos?|m[êe]s(?:es)?)\b', p),
    )
    if (
        not (valor_ and taxa and prazo)
        or len(NUMEROS.findall(p)) != 3
        or not (guarda or 'rend' in p or 'quanto' in p)
    ):
        return ''
    if PRESTACAO.search(p) or 'dívida' in p or (taxa[3] or '').startswith('ano'):
        return ''
    v, i = valor(valor_[1]), valor(taxa[1]) / 100
    n = int(prazo[1]) * (12 if prazo[2].startswith('ano') else 1)
    if not (0 < n <= 720 and 0 < i <= 0.2 and v > 0):
        return ''
    total = v * ((1 + i) ** n - 1) / i
    rs = lambda x: 'R$ ' + f'{x:,.2f}'.translate(str.maketrans(',.', '.,'))  # noqa: E731
    return (
        f'Resultado: {rs(total)}\nDepósito no fim de cada mês, por {n} meses, a {taxa[1]}% ao mês\n'
        f'Total = {rs(v)} × ((1 + {taxa[1]}%)^{n} − 1) ÷ {taxa[1]}% = {rs(total)}\n'
        f'Do seu bolso: {n} × {rs(v)} = {rs(v * n)}\nDe rendimento: {rs(total)} − {rs(v * n)} = {rs(total - v * n)}\n'
        'É uma conta ideal: não desconta imposto, e a taxa pode mudar.'
    )


TAXA_DITA = re.compile(r'(\d+(?:[.,]\d+)?) ?(?:%|por cento) (?:ao|por|a) (ano|m[êe]s)', re.I)
OUTRO_PERIODO = re.compile(
    r'\b(?:quanto|qual|equivale|d[áa]|[ée])\b.{0,30}\b(?:por|ao|no|em um|a cada) (ano|m[êe]s)\b|\b(mensal|anual)\b',
    re.I,
)


def taxa_equivalente(p):
    """ "12% ao ano dá quanto por mês?": a IA dizia 0,01%."""
    m = TAXA_DITA.search(p)
    if not m or len(NUMEROS.findall(p)) != 1:
        return ''
    n = OUTRO_PERIODO.search(p[m.end() :])
    if not n:
        return ''
    de_ano = m[2].lower() == 'ano'
    para_mes = (n[1] or n[2]).lower() in ('mês', 'mes', 'mensal')
    if de_ano != para_mes:
        return ''
    t = valor(m[1])
    composto = ((1 + t / 100) ** (1 / 12) - 1) * 100 if de_ano else ((1 + t / 100) ** 12 - 1) * 100
    simples = t / 12 if de_ano else t * 12
    br = lambda x: f'{x:.2f}'.replace('.', ',')  # noqa: E731
    destino = 'ao mês' if de_ano else 'ao ano'
    return (
        f'Resultado: {br(composto)}% {destino} em juros compostos, que é o que os bancos usam\n'
        f'Em juros simples: {br(simples)}% {destino}\n'
        + ('Conta: (1 + taxa)^(1/12) − 1' if de_ano else 'Conta: (1 + taxa)^12 − 1')
    )


def direta(p):
    """O mesmo texto que conversa.calculo devolve, ou ''."""
    p = em_algarismos(p)
    if len(p) < 200 and (pronto := deposito_mensal(p) or taxa_equivalente(p)):
        return pronto
    if len(p) < 120 and (pura := so_numeros(p)):
        r = calcula.resolve({'tipo': 'conta', 'conta': pura})
        if r.get('resultado') and not r.get('erro'):
            return f'Resultado: {r["resultado"]}\n' + '\n'.join(map(str, r.get('passos', [])[:14]))
        return ''
    if len(p) < 200 and (avesso := percentual_ao_contrario(p)):
        escrita, r = avesso
        r = round(r, 2)
        cento = '%' if escrita.endswith('em %') else ''
        return f'Resultado: {calcula.fmt(r)}{cento}\n{escrita} = {calcula.fmt(r)}{cento}'
    # "3 vezes a derivada de x^2" virava a terceira derivada
    if vezes := re.fullmatch(
        r'\W*(?:quanto [ée] )?(\d+) vezes a derivada de ([^?!]{1,60}?)[\s?.!]*', p, re.I
    ):
        p = f'derivada de {vezes[1]}*({vezes[2]})'
    if len(p) > 200 or outra_conta(p) or not (dados := le(p)):
        return ''
    r = calcula.resolve(dados)
    if r.get('erro') or not r.get('resultado'):
        return ''
    return f'Resultado: {r["resultado"]}\n' + '\n'.join(map(str, r.get('passos', [])[:14]))


# ---------- conferir as contas que a IA escreveu ----------

UNIDADE = r'(?:km/h|m/s\^?2?|km|cm|mm|m\^?[23²³]?|kg|mg|g/mol|g|ml|l|kwh|wh|w|v|a|h|min|s|mol|cal|kcal|j|n|reais|gotas(?:/ml)?|ml/min|h/dia|dias?)'


def em_linha(texto):
    """As fórmulas em LaTeX escritas como numa folha: "$d = 80 \\text{ km/h} \\times 2,5$" vira "d = 80 × 2,5"."""
    t = re.sub(r'\\(?:text|mathrm|mathbf|textbf)\{([^{}]*)\}', r' \1 ', str(texto))
    for _ in range(3):
        t = re.sub(r'\\d?frac\{([^{}]*)\}\{([^{}]*)\}', r'(\1)/(\2)', t)
    t = (
        t.replace('\\times', '×')
        .replace('\\cdot', '×')
        .replace('\\div', '÷')
        .replace('\\approx', '≈')
    )
    t = re.sub(r'\\[a-zA-Z]+|\\[,;! ]|[${}*]', ' ', t).replace('\\', ' ')
    t = re.sub(
        rf'(\d)\s*(?:{UNIDADE}\b(?:\s*[·/]\s*°?{UNIDADE}\b)*|°\s*C|°)(?!\s*\()',
        r'\1',
        t,
        flags=re.I,
    )
    t = re.sub(r'\((\d+(?:[.,]\d+)*)\)', r'\1', t)
    # "d = 80 × 2,5" e, na linha de baixo, "d = 300"
    t = re.sub(r'(\d)[ \t]*\n+[ \t]*[A-Za-zÀ-ú]{0,12}[ \t]*(=|≈)', r'\1 \2', t)
    return re.sub(r'[ \t]+', ' ', t)


SO_CONTA = re.compile(r'[\d.,+\-−*/×÷^() ]+')
NUMERO_NO_COMECO = re.compile(
    r'\s*(?:R ?)?(-?\d+(?:[.,]\d+)*)(?![\d^_A-Za-zÀ-ú]|[.,]\d|\s*[-+−*/×÷^(])'
)
CONTA_NO_FIM = re.compile(r'(?:^|[\s:,;])((?:[\d(]|-\d)[\d.,+\-−*/×÷^() ]*)$')


def valores(pedaco):
    """Quanto vale o pedaço, com o ponto lido como milhar e como vírgula: "4.184" é dos dois jeitos."""
    limpo = pedaco.replace('−', '-').strip(' .,')
    achados = []
    for escrito in dict.fromkeys((limpo, re.sub(r'(?<=\d)\.(?=\d)', ',', limpo))):
        try:
            achados.append(float(calcula.calcula(calcula.traduz(escrito))))
        except ValueError, OverflowError, ZeroDivisionError, IndexError, SyntaxError, TypeError:
            continue
    return achados


def erradas(texto):
    """As contas erradas da resposta: [(conta, certo)]. Só acusa o que consegue ler inteiro, e com folga
    para arredondamento: acusar conta certa é pior do que deixar passar."""
    vistas = {}
    for linha in em_linha(texto).split('\n'):
        if '|' in linha or len(linha) > 600:
            continue
        linha = re.sub(r'(?<=\d) \^ ?[23]\b', '', linha)  # sobra de "m²"
        linha = re.sub(r'\bR (?=\d)', '', linha)
        partes = re.split(r'\s*[=≈]\s*', linha)
        for antes, depois in zip(partes, partes[1:], strict=False):
            conta_ = (
                antes if SO_CONTA.fullmatch(antes) else (m := CONTA_NO_FIM.search(antes)) and m[1]
            )
            dito = NUMERO_NO_COMECO.match(depois)
            if not conta_ or not dito or not re.search(r'\d\)*\s*[-+−*/×÷^]\s*\(*-?\d', conta_):
                continue
            if (
                conta_ is not antes
                and re.search(r'[-+−*/×÷^=(\w]\s*$', antes[: antes.rindex(conta_)])
                and not re.search(r'[:a-zà-ú]\s*$', antes[: antes.rindex(conta_)])
            ):
                continue  # pedaço de uma conta maior
            if re.search(r'[/÷]\s*[\d.,]+\s*[/÷]', conta_):
                continue  # "750/1000/2" dá para ler de dois jeitos
            certos, ditos = valores(conta_), valores(dito[1])
            if (
                certos
                and ditos
                and all(abs(c - d) > 0.02 * max(abs(c), abs(d)) for c in certos for d in ditos)
            ):
                vistas.setdefault(f'{conta_.strip()} = {dito[1]}', calcula.fmt(round(certos[0], 4)))
    return list(vistas.items())[:3]


def quantas_le(texto):
    """Só para medir: quantas contas da resposta o conferidor consegue ler."""
    return len(re.findall(r'\d\)?\s*[-+*/×÷]\s*\(?\d[^=≈\n]*[=≈]\s*(?:R )?-?\d', em_linha(texto)))
