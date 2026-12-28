"""Conta de calendário: a IA disse que faltavam 365 dias para o Natal, e eram 363."""

import re
from datetime import date

FESTAS = {
    'natal': (25, 12), 'ano novo': (1, 1), 'ano-novo': (1, 1), 'r[ée]veillon': (31, 12), 'dia das crian[çc]as': (12, 10),
    'dia dos namorados': (12, 6), 'tiradentes': (21, 4), 'halloween': (31, 10),
}  # fmt: skip
MESES = 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split()
SEMANA = 'segunda-feira terça-feira quarta-feira quinta-feira sexta-feira sábado domingo'.split()
QUANTO_FALTA = re.compile(
    r'\bquant\w+ (?:dias?|tempo) (?:falta\w*|tem|at[ée])\b|\bfaltam? quant\w+ dias?\b', re.I
)
QUE_DIA = re.compile(
    r'\b(?:que|qual) dia (?:da semana )?(?:cai|caiu|vai cair|foi|[ée]|era)\b', re.I
)


def por_extenso(d):
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def acha(p, hoje):
    """A data de que a frase fala, ou None. Sem ano, é a próxima."""
    for festa, (dia, mes) in FESTAS.items():
        if re.search(rf'\b{festa}\b', p, re.I):
            break
    else:
        m = re.search(r'\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}))?\b', p)
        n = re.search(
            rf'\b(\d{{1,2}})(?:º|°)? de ({"|".join(MESES)}|marco)(?: de (\d{{4}}))?\b', p, re.I
        )
        if not (m or n):
            return None
        achado = m or n
        dia = int(achado[1])
        mes = int(achado[2]) if m else MESES.index(achado[2].lower().replace('marco', 'março')) + 1
        if achado[3]:
            try:
                return date(int(achado[3]), mes, dia)
            except ValueError:
                return None
    ano = re.search(r'\b(20\d\d)\b', p)
    try:
        d = date(int(ano[1]) if ano else hoje.year, mes, dia)
        return d if ano or d >= hoje else date(hoje.year + 1, mes, dia)
    except ValueError:
        return None


def resposta(p, hoje=None):
    """O resultado pronto, no formato da calculadora, ou ''."""
    hoje = hoje or date.today()
    if len(p) > 160 or not (QUANTO_FALTA.search(p) or QUE_DIA.search(p)):
        return ''
    d = acha(p, hoje)
    if not d:
        return ''
    if QUANTO_FALTA.search(p):
        if d < hoje:
            return ''
        n = (d - hoje).days
        falta = 'É hoje' if n == 0 else 'Falta 1 dia' if n == 1 else f'Faltam {n} dias'
        return f'Resultado: {falta}\nHoje é {por_extenso(hoje)}; a data é {por_extenso(d)}, {SEMANA[d.weekday()]}'
    return f'Resultado: {SEMANA[d.weekday()]}\nA data é {por_extenso(d)}'
