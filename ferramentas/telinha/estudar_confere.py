"""O que o programa confere sozinho numa questão, sem perguntar à IA.

- Conta: refeita na calculadora (calcula.py) e comparada com cada alternativa.
- Fato: a frase que prova a resposta tem de existir no texto, e os números da resposta também.
- O JSON da IA: a barra das fórmulas (\\times) chega sem escapar e viraria uma tabulação.
"""

import json
import re

import calcula
import ligacoes

# Barra que o JSON leria como \\b, \\f, \\r, \\t ou \\n, mas é o começo de um comando de fórmula.
# Com b, f e r, qualquer letra depois já prova que é fórmula: ninguém usa esses sinais num texto.
# \\ne e \\nu ficam de fora: seriam confundidos com uma linha nova seguida de "e" ou "u".
COM_T = 'times|text[a-z]*|tfrac|theta|tan|tanh|tau|to|triangle[a-z]*|top|tilde|therefore'
COM_N = 'neq|neg|ngeq|nleq|nabla|not|notin|nsubseteq'
SEM_ESCAPE = re.compile(
    rf'(?<!\\)((?:\\\\)*)\\(?=[bfr][A-Za-z]|(?:{COM_T}|{COM_N})(?![A-Za-z])|'
    r'u(?![0-9a-fA-F]{4})|[^"\\/bfnrtu])'
)

TROCAS_DE_FORMULA = (
    (r'\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', r'((\1)/(\2))'),
    (r'\\sqrt\s*\{([^{}]*)\}', r'raiz(\1)'),
    (r'\\sqrt\s*(\d+)', r'raiz(\1)'),
    (r'\\(?:text|mathrm|mathbf|textbf)\s*\{([^{}]*)\}', r'\1'),
    (r'\^\s*\{?\s*\\circ\s*\}?', '°'),
    (r'\^\s*\{([^{}]*)\}', r'^(\1)'),
    (r'\\(?:times|cdot|ast)(?![A-Za-z])', '*'),
    (r'\\div(?![A-Za-z])', '/'),
    (r'\\pi(?![A-Za-z])', 'pi'),
    (r'\\%', '%'),
    (r'\\(?:left|right|displaystyle)(?![A-Za-z])|\\[,;! ()\[\]]|(?<!R)\$', ''),
    (r'(?<=[\d)])\s*(raiz|pi|π)', r'*\1'),
    ('−', '-'),
)
NUMERO = r'-?\s?(?:R\$\s?)?\d[\d.,]*'
SO_NUMERO = re.compile(
    rf'(?:[a-zA-Z]\s?=\s?)?((?:{NUMERO}|[-\d.,\s()/*^]|raiz|pi|√|π|²(?=\s*$)|³(?=\s*$))+?)\s*(%?)\s*'
    r'((?![²³π]|pi\b|raiz)[^\W\d_][^\d=]{0,24}|°[CF]?)?'
)
CITA_O_TRECHO = re.compile(
    r'\b(?:segundo|conforme|de acordo com|no|do|pelo) (?:os? )?(?:trechos?|textos? (?:acima|dado))\b|'
    r'\b(?:segundo|conforme|de acordo com) o texto\b|'
    r'\b(?:regras?|exemplos?|usos?|trechos?|textos?|informaç\w+|sinais|dados) (?:[\wçãõéí]+ ){0,3}'
    r'(?:apresentad|mencionad|citad|descrit|fornecid)[oa]s?\b(?! (?:por|em|na))|\bacima\b(?! d)',
    re.I,
)
# Números que uma conta pode ter sem estarem no enunciado: porcentagem, metade, ângulo, hora, pi.
DE_SEMPRE = {1, 2, 100, 0.5, 3.14, 3.1416, 180, 360, 60, 24, 7, 12, 1000, 3600}
POR_EXTENSO = dict(
    zip(
        'dois duas três quatro cinco seis sete oito nove dez doze quinze vinte cem'.split(),
        (2, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 100),
        strict=True,
    )
)


# ---------- o que a IA mandou ----------


def le_json(texto):
    return json.loads(SEM_ESCAPE.sub(r'\1\\\\', texto))


def sem_formula(texto):
    """'$\\frac{1}{2} \\times 4$' -> '((1)/(2)) * 4', para a calculadora entender."""
    for _ in range(3):  # uma fração dentro da outra
        antes = texto
        for padrao, novo in TROCAS_DE_FORMULA:
            texto = re.sub(padrao, novo, texto)
        if texto == antes:
            break
    return texto.strip()


# ---------- contas ----------


def calcula_uma(expressao):
    """O número, ou None se a calculadora não entende."""
    try:
        return float(calcula.calcula(calcula.traduz(expressao)))
    except ValueError, TypeError, OverflowError, ZeroDivisionError, SyntaxError:
        return None


def valor(alternativa):
    """(número, unidade) de uma alternativa que é só um número: 'R$ 180,00', '3/4', 'x = 5', '25 cm²'."""
    limpa = sem_formula(alternativa).rstrip('. ')
    achado = SO_NUMERO.fullmatch(limpa)
    if not achado or not re.search(r'\d', achado[1]):
        return None
    numero = calcula_uma(achado[1].replace('R$', ''))
    if numero is None:
        return None
    dinheiro = 'r$' if 'R$' in limpa else ''
    unidade = dinheiro + re.sub(r'\s+', ' ', (achado[3] or '').strip().lower())
    return (numero / 100 if achado[2] else numero), unidade


def casas(alternativa):
    achado = re.search(r'\d,(\d+)', alternativa) or re.search(r'\d\.(\d{1,2})(?!\d)', alternativa)
    return len(achado[1]) if achado else 0


def mesmo_numero(conta, alternativa, em_cem=False, casas_da_certa=None):
    """em_cem: a conta já deu a porcentagem (30/120*100 = 25), e não a fração (0,25)."""
    dito, _ = valor(alternativa)
    por_cento = '%' in alternativa
    if por_cento and em_cem:
        conta /= 100
    ha = casas(alternativa)
    # 0,3 não é 1/3 arredondado quando a resposta certa é 0,33
    folga = 0.5 * 10**-ha if ha and ha >= (casas_da_certa or 0) else 0
    return abs(conta - dito) <= (folga / 100 if por_cento else folga) * 1.000001 + abs(conta) * 1e-9


def tem_operacao(expressao):
    return bool(re.search(r'[\d)%]\s*(?:[-+*/^×÷]|x(?=\s*\d))|%\s*d[eo]\b|raiz|√', expressao))


def usa_os_numeros(conta, enunciado):
    """A conta tem de ser a da questão: “10/5” não mostra que a metade de dez é dois."""
    tem = {calcula_uma(n) for n in re.findall(r'\d[\d.,]*\d|\d', sem_formula(enunciado))}
    tem |= {
        n for palavra, n in POR_EXTENSO.items() if re.search(rf'\b{palavra}\b', enunciado, re.I)
    }
    tem |= DE_SEMPRE | {len(tem)}  # a média de quatro notas divide por quatro
    tem |= {f(n / 100) for n in tem if n for f in (float, lambda p: 1 - p, lambda p: 1 + p)}
    dela = {calcula_uma(n) for n in re.findall(r'\d[\d.,]*\d|\d', sem_formula(conta))}
    return all(any(abs(d - n) < 1e-9 for n in tem if n is not None) for d in dela if d is not None)


def serve_na_equacao(equacao, letra, numero):
    """Troca a letra pelo número e vê se os dois lados ficam iguais."""
    com_numero = re.sub(rf'(?<=[\d)])\s*{letra}(?![a-z])', f'*({numero!r})', equacao)
    com_numero = re.sub(rf'(?<![a-z]){letra}(?![a-z])', f'({numero!r})', com_numero)
    lados = [calcula_uma(lado) for lado in com_numero.split('=')]
    return None if None in lados else abs(lados[0] - lados[1]) <= 1e-6 * max(1, abs(lados[0]))


def resultado(conta):
    """O que dá uma conta sem letra, ou None."""
    expressao = sem_formula(conta).lower().replace('r$', '')
    return calcula_uma(expressao.split('=')[0]) if conta.strip() else None


def confere_conta(conta, certa, erradas):
    """True: a calculadora confirma. False: ela discorda. None: não deu para conferir."""
    if not conta.strip() or not valor(certa):
        return None
    expressao = sem_formula(conta).lower().replace('r$', '')
    letra = re.search(
        r'(?<![a-z])([a-z])(?![a-z])', re.sub(r'(?<=\d)\s*x\s*(?=\d)', '*', expressao)
    )
    outras = [e for e in erradas if valor(e)]
    if letra and expressao.count('=') == 1:
        for vezes in (1, 100) if '%' in certa else (1,):
            respostas = [
                serve_na_equacao(expressao, letra[1], valor(a)[0] * vezes) for a in (certa, *outras)
            ]
            if None in respostas:
                return None
            if respostas[0]:
                return not any(respostas[1:])
        return False
    deu = resultado(conta)
    if deu is None or not tem_operacao(expressao):
        return None  # repetir a resposta não é fazer a conta
    em_cem = '100' in expressao or not re.search(r'[*/^÷×]|raiz|%', expressao)
    return mesmo_numero(deu, certa, em_cem) and not any(
        mesmo_numero(deu, e, em_cem, casas(certa)) for e in outras
    )


def alternativas_iguais(alternativas):
    """1/2 e 0,5 são a mesma resposta, mesmo escritas de outro jeito."""
    crus = [re.sub(r'\s+', '', a).casefold().rstrip('.') for a in alternativas]
    numeros = [(round(v[0], 9), v[1]) for a in alternativas if (v := valor(a))]
    return len(set(crus)) < len(crus) or len(set(numeros)) < len(numeros)


def conta_errada(texto):
    """A primeira conta escrita errada num texto, ou ''."""
    contas = calcula.acha_contas(sem_formula(texto).replace('*', '×'))
    return next((c['conta'] for c in contas if not c['bate']), '')


# ---------- fatos ----------


def palavras(texto):
    """Começo das palavras com conteúdo: 'capitanias' e 'capitania' contam como a mesma."""
    return {p[:6] for p in re.findall(r'\w{4,}', ligacoes.liso(texto))}


def frases(texto):
    return [f.strip() for f in re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-Ý"“])|\n+', texto) if f.strip()]


NAO = re.compile(r'\b(?:não|nunca|nem|jamais)\b', re.I)


def acha_prova(prova, trechos):
    """(trecho, frase de verdade) de onde saiu a prova que a IA citou, ou None se ela inventou."""
    alvo = palavras(prova)
    if len(alvo) < 3:
        return None
    melhor = (0, None, 0)
    for trecho in trechos:
        partes = frases(trecho['texto'])
        for i, frase in enumerate(partes):
            dela = palavras(frase)
            igual = len(alvo & dela) / len(alvo)
            if igual > melhor[0]:
                melhor = (igual, (trecho, partes, i), len(dela))
    if melhor[0] < 0.8:
        return None
    trecho, partes, i = melhor[1]
    if bool(NAO.search(prova)) and not NAO.search(partes[i]):
        return None  # a IA citou o contrário do que está escrito
    return {'trecho': trecho, 'frase': partes[i], 'perto': ' '.join(partes[max(0, i - 1) : i + 2])}


def numeros_na_prova(certa, perto):
    """Data ou quantidade da resposta tem de estar escrita no texto."""
    return set(re.findall(r'\d+', certa)) <= set(re.findall(r'\d+', perto))


def fala_da_resposta(certa, perto):
    """A frase tem de falar da resposta. Já saiu “prova” verdadeira, mas de outro assunto."""
    da_certa = palavras(certa)
    return len(da_certa & palavras(perto)) * 2 >= len(da_certa)


def liga_a_pergunta(enunciado, certa, frase):
    """A mesma frase tem de falar da resposta E da pergunta.

    Medido: “Ao cruzar o cabo da Boa Esperança, perderam-se quatro navios” passava como prova de por
    que os portugueses vieram ao Brasil, só por citar o cabo.
    """
    da_frase = palavras(frase)
    da_pergunta = palavras(enunciado) - palavras(certa)
    return fala_da_resposta(certa, frase) and len(da_pergunta & da_frase) >= min(
        3, max(1, len(da_pergunta) // 3)
    )


def e_repetida(enunciado, vistas):
    """Quase as mesmas palavras de uma que ela já fez."""
    nova = palavras(enunciado)
    return any(
        len(nova & dela) >= 0.8 * min(len(nova), len(dela))
        for v in vistas
        if len(dela := palavras(v)) > 3
    )


def cita_o_trecho(enunciado):
    """A pessoa não vê o trecho: “segundo o texto” não faria sentido para ela."""
    return bool(CITA_O_TRECHO.search(enunciado))
