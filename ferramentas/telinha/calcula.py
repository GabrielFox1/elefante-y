"""Calculadora: a IA só monta a conta, quem calcula é o programa. Sem eval, sempre com passos curtos.
resolve(pedido) -> dict(resultado, passos), no formato de ESQUEMA. conta(expr) -> (resultado, passos). acha_contas(texto) confere respostas.
Conta comum, porcentagem, juros, parcelas e unidades usam só o Python. Equação, sistema, derivada e integral usam a peça "calculadora" (SymPy)."""

import ast
import importlib.util
import json
import math
import operator
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

PECAS = Path(os.environ.get('EY_PECAS') or Path(__file__).parents[2] / 'pecas')
AQUI = PECAS / 'calculadora'
MAX_SEG_SYMPY = 5
MAX_LETRAS, MAX_NOS, MAX_BITS, MAX_FAT, MAX_SEG = 300, 120, 10000, 1000, 1.0
NUM = r'(?<![\w.,])(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)'  # número como se escreve no Brasil
GRANDE = 'Conta grande demais para fazer aqui.'


def numero(s):
    """'1.234,5' -> 1234.5; '1.500' -> 1500; '1.5' -> 1.5."""
    if re.fullmatch(r'[1-9]\d{0,2}(\.\d{3})+(,\d+)?', s):
        s = s.replace('.', '')
    s = s.replace(',', '.')
    return float(s) if '.' in s else int(s)


def fmt(x):
    """Número no jeito brasileiro."""
    if isinstance(x, int):
        if abs(x) < 10**30:
            return f'{x:,}'.replace(',', '.')
        s = str(abs(x))
        return f"{'-' if x < 0 else ''}≈ {s[0]},{s[1:6]} × 10^{len(s) - 1} ({len(s)} algarismos)"
    if x == 0:
        return '0'
    if abs(x) >= 1e15 or abs(x) < 1e-6:
        m, e = f'{x:.6e}'.split('e')
        return f"{m.rstrip('0').rstrip('.').replace('.', ',')} × 10^{int(e)}"
    casas = max(0, min(12, 11 - int(math.floor(math.log10(abs(x))))))
    s = f'{x:,.{casas}f}'
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    return ('0' if s == '-0' else s).translate(str.maketrans(',.', '.,'))


def _limite(v):
    if isinstance(v, complex):
        raise ValueError('Esse resultado não é um número real (raiz de número negativo).')
    if isinstance(v, int):
        if v.bit_length() > MAX_BITS:
            raise ValueError(GRANDE)
    elif math.isnan(v) or math.isinf(v):
        raise ValueError(GRANDE)
    return v


def _pot(a, b):
    if a not in (0, 1, -1) and abs(b) * abs(math.log2(abs(a))) > MAX_BITS:
        raise ValueError(GRANDE)  # olha antes de calcular
    return a**b


def _fat(n):
    if n != int(n) or n < 0:
        raise ValueError('Fatorial só de número inteiro, de 0 para cima.')
    if n > MAX_FAT:
        raise ValueError(f'Fatorial só até {MAX_FAT}.')
    return math.factorial(int(n))


def _raiz(x, n=2):
    if x < 0 and n % 2 == 0:
        raise ValueError('Não existe raiz par de número negativo.')
    if not n:
        raise ValueError('Não existe raiz de índice zero.')
    r = math.copysign(abs(x) ** (1 / n), x)
    return round(r) if abs(r - round(r)) < 1e-9 else r


OPS = {
    ast.Add: (operator.add, '+'),
    ast.Sub: (operator.sub, '−'),
    ast.Mult: (operator.mul, '×'),
    ast.Div: (operator.truediv, '÷'),
    ast.FloorDiv: (operator.floordiv, '÷ inteira'),
    ast.Mod: (operator.mod, 'resto'),
    ast.Pow: (_pot, '^'),
}


def _trig(f):
    return lambda x, rad: f(x if rad else math.radians(x))


def _atrig(f):
    return lambda x: math.degrees(f(x))


FUNS = {
    'raiz': _raiz,
    'sqrt': _raiz,
    'raizcubica': lambda x: _raiz(x, 3),
    'fat': _fat,
    'fatorial': _fat,
    'abs': abs,
    'log': lambda x, b=10: math.log(x, b),
    'ln': math.log,
    'exp': lambda x: _limite(math.exp(x)),
    'arredonda': lambda x, n=0: round(x, min(int(n), 12)),
    'asen': _atrig(math.asin),
    'acos': _atrig(math.acos),
    'atan': _atrig(math.atan),
}
TRIG = {
    'sen': _trig(math.sin),
    'sin': _trig(math.sin),
    'cos': _trig(math.cos),
    'tan': _trig(math.tan),
    'tg': _trig(math.tan),
}


def calcula(codigo, passos=None):
    """Anda pela árvore da conta; só o que está na lista passa."""
    try:
        if len(codigo) > MAX_LETRAS:
            raise ValueError('Conta comprida demais.')
        arv = ast.parse(codigo.strip(), mode='eval')
    except SyntaxError, RecursionError, MemoryError:
        raise ValueError('Não entendi a conta.') from None
    if sum(1 for _ in ast.walk(arv)) > MAX_NOS:
        raise ValueError('Conta comprida demais.')
    fim = time.monotonic() + MAX_SEG

    def v(n):
        if time.monotonic() > fim:
            raise ValueError('A conta demorou demais.')
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return _limite(n.value)
        if isinstance(n, ast.Name) and n.id in ('pi', 'e'):
            return getattr(math, n.id)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            x = v(n.operand)
            return -x if isinstance(n.op, ast.USub) else x
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = v(n.left), v(n.right)
            f, s = OPS[type(n.op)]
            r = _limite(f(a, b))
            if passos is not None:
                passos.append(f'{fmt(a)} {s} {fmt(b)} = {fmt(r)}')
            return r
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
            nome = n.func.id
            A = [v(x) for x in n.args]
            nota = ''
            if nome in TRIG and len(A) == 1:
                rad = any(isinstance(x, ast.Name) and x.id == 'pi' for x in ast.walk(n))
                r = TRIG[nome](A[0], rad)
                nota = ' rad' if rad else '°'
                if abs(r) < 1e-12:
                    r = 0
                elif abs(r - round(r, 12)) < 1e-15:
                    r = round(r, 12)
                if abs(r) > 1e12:
                    raise ValueError('A tangente desse ângulo não existe.')
            elif nome in FUNS:
                r = FUNS[nome](*A)
            else:
                raise ValueError(f'Não conheço "{nome}".')
            r = _limite(r)
            if passos is not None:
                passos.append(f"{nome}({'; '.join(map(fmt, A))}{nota}) = {fmt(r)}")
            return r
        raise ValueError('Não entendi a conta.')

    try:
        return v(arv.body)
    except ZeroDivisionError:
        raise ValueError('Não dá para dividir por zero.') from None
    except OverflowError:
        raise ValueError(GRANDE) from None
    except TypeError:
        raise ValueError('Faltou ou sobrou número numa função.') from None
    except RecursionError:
        raise ValueError('Conta comprida demais.') from None
    except ValueError as e:
        raise ValueError(
            'Esse número não vale para essa função.'
            if 'math domain' in str(e) or 'expected a' in str(e)
            else str(e)
        ) from None


def traduz(s):
    """Da escrita de gente para a escrita que o programa lê."""
    s = s.lower().strip().rstrip('?=. ').replace('r$', ' ')
    s = re.sub(r'^\s*(quanto\s+(é|e|dá|da|vale|fica)|calcule?|calcula|resolva)\b:?', '', s)
    for a, b in (
        ('×', '*'),
        ('·', '*'),
        ('÷', '/'),
        ('−', '-'),
        ('^', '**'),
        ('²', '**2'),
        ('³', '**3'),
        ('π', 'pi'),
    ):
        s = s.replace(a, b)
    s = re.sub(NUM, lambda m: repr(numero(m[0])), s).replace(';', ',')
    s = re.sub(r'(?<=[\d)])\s*x\s*(?=[\d(])', '*', s)
    s = re.sub(r'\b(vezes)\b', '*', s)
    s = re.sub(r'\bdividido por\b', '/', s)
    s = re.sub(r'\bmais\b', '+', s)
    s = re.sub(r'\bmenos\b', '-', s)
    s = re.sub(r'\belevado a\b', '**', s)
    s = re.sub(r'\braiz (quadrada )?de\s+([\d.]+)', r'raiz(\2)', s)
    s = re.sub(r'\braiz c[uú]bica de\s+([\d.]+)', r'raizcubica(\1)', s)
    s = re.sub(r'√\s*([\d.]+)', r'raiz(\1)', s).replace('√', 'raiz')
    s = re.sub(r'\b(sen|sin|cos|tan|tg|ln|log)\s+(?:de\s+)?([\d.]+)°?', r'\1(\2)', s).replace(
        '°', ''
    )
    s = re.sub(r'([\d.]+)\s*!', r'fat(\1)', s)
    s = re.sub(r'(\)|[\d.]+)\s*%\s*d[eo]\b', r'\1/100*', s)  # 15% de 230
    s = re.sub(
        r'^(.*[\d)])\s*([+-])\s*([\d.]+)\s*%$', r'(\1)*(1\2\3/100)', s
    )  # 200 + 10% = acréscimo
    s = re.sub(
        r'([\d.]+)\s*%(?!\s*[\d(])', r'(\1/100)', s
    )  # % seguido de número continua sendo resto
    return s


# unidades: grupo -> nome: quanto vale na unidade base
UN = dict(
    comprimento=dict(
        mm=0.001,
        cm=0.01,
        m=1,
        km=1000,
        pol=0.0254,
        polegada=0.0254,
        pe=0.3048,
        pé=0.3048,
        jarda=0.9144,
        milha=1609.344,
    ),
    massa={
        'mg': 1e-6,
        'g': 0.001,
        'kg': 1,
        't': 1000,
        'tonelada': 1000,
        'lb': 0.45359237,
        'libra': 0.45359237,
        'oz': 0.028349523125,
        'arroba': 15,
        'quilo': 1,
        'grama': 0.001,
    },
    volume={
        'ml': 0.001,
        'l': 1,
        'litro': 1,
        'm3': 1000,
        'm³': 1000,
        'galao': 3.785411784,
        'galão': 3.785411784,
    },
    tempo={
        's': 1,
        'segundo': 1,
        'min': 60,
        'minuto': 60,
        'h': 3600,
        'hora': 3600,
        'dia': 86400,
        'semana': 604800,
    },
    velocidade={'m/s': 1, 'km/h': 1 / 3.6, 'mph': 0.44704},
    area={
        'cm2': 1e-4,
        'm2': 1,
        'km2': 1e6,
        'cm²': 1e-4,
        'm²': 1,
        'km²': 1e6,
        'ha': 1e4,
        'hectare': 1e4,
    },
    dados=dict(byte=1, kb=1024, mb=1024**2, gb=1024**3, tb=1024**4),
)
TEMP = {
    'c': 'c',
    '°c': 'c',
    'celsius': 'c',
    'f': 'f',
    '°f': 'f',
    'fahrenheit': 'f',
    'k': 'k',
    'kelvin': 'k',
}


def _unidade(u):
    u = u.strip().replace('graus ', '')
    for t in (
        u,
        u[:-1] if u.endswith('s') else u,
        re.sub('^quilômetro|^quilometro', 'km', u).rstrip('s'),
        re.sub('^metro', 'm', u).rstrip('s'),
    ):
        for g, d in UN.items():
            if t in d:
                return g, t
    return ('temperatura', TEMP[u]) if u in TEMP else (None, u)


def _converte(s):
    m = re.fullmatch(
        rf'(?:converte\w*\s+|quanto (?:é|são|sao)\s+)?(-?\s*{NUM})\s*(.+?)\s+(?:em|para|pra)\s+(.+)',
        s,
    )
    if not m:
        return None
    (g1, a), (g2, b) = _unidade(m[2]), _unidade(m[3])
    if not g1 or not g2:
        return None
    if g1 != g2:
        raise ValueError(f'Não dá para converter {g1} em {g2}.')
    x = numero(m[1].replace('-', '').strip()) * (-1 if m[1].startswith('-') else 1)
    if abs(x) > 1e15:
        raise ValueError(GRANDE)
    if g1 == 'temperatura':
        c = x if a == 'c' else (x - 32) * 5 / 9 if a == 'f' else x - 273.15
        r = c if b == 'c' else c * 9 / 5 + 32 if b == 'f' else c + 273.15
        return f'{fmt(r)} °{b.upper()}'.replace('°K', 'K'), [
            f'Passei por Celsius: {fmt(c)} °C',
            f'Resultado: {fmt(r)}',
        ]
    r = x * UN[g1][a] / UN[g1][b]
    return f'{fmt(r)} {b}', [
        f'1 {a} = {fmt(UN[g1][a] / UN[g1][b])} {b}',
        f'{fmt(x)} × {fmt(UN[g1][a] / UN[g1][b])} = {fmt(r)}',
    ]


def _juros(s):
    m = re.search(
        rf'juros\s+(simples|composto)s?\D*?({NUM})\s*(?:reais\s*)?(?:,\s*)?(?:a|com taxa de|taxa de)\s+({NUM})\s*%\s*(ao m[eê]s|ao ano|ao dia|a\.?m\.?|a\.?a\.?|a\.?d\.?)?\D*?({NUM})\s*(m[eê]s(?:es)?|anos?|dias?)',
        s,
    )
    if not m:
        return None
    tipo, c, i, por, t, un = m.groups()
    c, i, t = numero(c), numero(i) / 100, numero(t)
    dias = lambda u: (
        1 if 'd' in u else 360 if u.startswith(('an', 'ao an', 'a.a', 'aa')) else 30
    )  # ano comercial
    un = un.replace('ê', 'e')
    por = (por or 'ao ' + ('dia' if un[0] == 'd' else 'ano' if un[0] == 'a' else 'mes')).replace(
        'ê', 'e'
    )
    n = t * dias(un) / dias(por)
    if c > 1e15 or i > 10 or n > 1200:
        raise ValueError(GRANDE)
    M = c * (1 + i * n) if tipo == 'simples' else c * _pot(1 + i, n)
    P = [f'Capital R$ {fmt(c)}, taxa {fmt(i * 100)}% {por}, tempo {fmt(float(n))} período(s)']
    if dias(un) != dias(por):
        P.append('Ajustei o tempo para a unidade da taxa (mês de 30 dias, ano de 360).')
    P += [
        f'Montante = {fmt(c)} × '
        + (
            f'(1 + {fmt(i)} × {fmt(float(n))})'
            if tipo == 'simples'
            else f'(1 + {fmt(i)})^{fmt(float(n))}'
        )
        + f' = {fmt(round(M, 2))}',
        f'Juros = {fmt(round(M, 2))} − {fmt(c)} = {fmt(round(M - c, 2))}',
    ]
    return f'R$ {fmt(round(M, 2))} (juros de R$ {fmt(round(M - c, 2))})', P


def conta(expr):
    """Devolve (resultado, passos). Erro vira ValueError com explicação simples."""
    if not isinstance(expr, str) or not expr.strip():
        raise ValueError('Escreva uma conta.')
    if len(expr) > MAX_LETRAS:
        raise ValueError('Conta comprida demais.')
    s = expr.lower().strip().rstrip('?=. ').replace('r$', '')
    r = _juros(s) or _converte(s)
    if r:
        return r
    P = []
    c = traduz(expr)
    v = calcula(c, P)
    return fmt(v), P


_N = r'(?:R\$\s?)?\d(?:[\d.,]*\d)?%?'
_T = rf'-?\(*\s?-?{_N}\s?\)*'
_CONTA = re.compile(
    rf'(?<![\w.,/^])({_T}(?:\s?(?:\*\*|[-+*/×÷−^·]| x | de )\s?{_T})+)\s*(=|≈)\s*(-?(?:R\$\s?)?-?\d(?:[\d.,]*\d)?(?:\s?%)?)(?![\w^]|[.,]\d|\s?(?:[*/×÷^(]|[-+] ?\d))'
)


def acha_contas(texto):
    """Contas escritas num texto: [{'conta', 'dito', 'certo', 'bate'}]. Só julga o que consegue ler inteiro."""
    o = []
    for m in _CONTA.finditer(str(texto)[:100000]):
        antes = texto[: m.start()].rstrip()
        if antes and (
            antes[-1] in '+*/×÷^=(√−·'
            or re.search(r'(\b[a-zA-Z]|\d)\s*-$|\b[b-df-hj-np-tv-z]$', antes)
        ):
            continue  # pedaço de conta maior ou de álgebra
        e, sinal, dito = m.groups()
        try:
            v = calcula(traduz(e))
            d = dito.replace('R$', '').replace(' ', '')
            pct = d.endswith('%')
            d = d.rstrip('%')
            neg = d.startswith('-')
            d = d.lstrip('-')
            n = numero(d) * (-1 if neg else 1)
            casas = (
                len(d.split(',')[1])
                if ',' in d
                else len(d.split('.')[1])
                if isinstance(numero(d), float)
                else 0
            )
            if pct and '%' not in e:
                v = v * 100
            elif pct:
                n = n / 100
                casas += 2
            if isinstance(v, int) and isinstance(n, int):
                bate = v == n
            else:
                bate = abs(v - n) <= 0.5 * 10**-casas * 1.0000001 + abs(v) * 1e-12 or (
                    sinal == '≈' and abs(v - n) <= abs(v) * 0.01
                )
        except ValueError, OverflowError, IndexError:
            continue
        o.append(
            dict(
                conta=m[0].strip(),
                dito=dito,
                certo=fmt(v) + ('%' if pct and '%' not in e else ''),
                bate=bool(bate),
            )
        )
    return o


# ---------- pedidos montados pela IA ----------
TIPOS = [
    'conta',
    'porcentagem',
    'juros',
    'parcelas',
    'conversao',
    'equacao',
    'sistema',
    'derivada',
    'integral',
]
_S, _V = {'type': 'string'}, {'type': ['number', 'string']}
ESQUEMA = {
    'type': 'object',
    'required': ['tipo'],
    'properties': {
        'tipo': {'type': 'string', 'enum': TIPOS},
        'conta': dict(
            _S, description='conta, derivada ou integral. Ex.: "3/4 + raiz(8)", "x^2 + 2x"'
        ),
        'equacoes': {
            'type': 'array',
            'items': _S,
            'description': 'equacao: 1; sistema: 2 a 5. Ex.: "2x + y = 5"',
        },
        'variavel': _S,
        'ordem': {'type': 'integer'},
        'de_x': _V,
        'ate_x': _V,
        'valor': _V,
        'percentual': _V,
        'operacao': {'type': 'string', 'enum': ['de', 'acrescimo', 'desconto', 'quanto_por_cento']},
        'total': _V,
        'capital': _V,
        'taxa': dict(_V, description='em %, por período'),
        'tempo': _V,
        'regime': {'type': 'string', 'enum': ['simples', 'composto']},
        'parcelas': {'type': 'integer'},
        'a_vista': _V,
        'valor_parcela': _V,
        'entrada': _V,
        'rendimento': dict(_V, description='quanto o dinheiro guardado rende, % ao mês'),
        'de': _S,
        'para': _S,
    },
}


def _n(p, campo, padrao=None):
    """Campo numérico do pedido: número ou texto no jeito brasileiro."""
    v = p.get(campo, padrao)
    if isinstance(v, str):
        t = v.replace('R$', '').replace('%', '').strip()
        sinal = -1 if t.startswith('-') else 1
        t = t.lstrip('-').strip()
        v = sinal * numero(t) if re.fullmatch(NUM, t) else None
    if type(v) not in (int, float) or not abs(v) <= 1e15:
        raise ValueError(f'Falta um número válido em "{campo}".')
    return v


def _r(x):
    return 'R$ ' + f'{x:,.2f}'.translate(str.maketrans(',.', '.,'))


def _porcentagem(p):
    op = p.get('operacao', 'de')
    v = _n(p, 'valor')
    if op == 'quanto_por_cento':
        t = _n(p, 'total')
        if not t:
            raise ValueError('O total não pode ser zero.')
        return f'{fmt(v / t * 100)}%', [f'{fmt(v)} ÷ {fmt(t)} × 100 = {fmt(v / t * 100)}%']
    pc = _n(p, 'percentual')
    parte = v * pc / 100
    P = [f'{fmt(pc)}% de {fmt(v)} = {fmt(v)} × {fmt(pc)} ÷ 100 = {fmt(parte)}']
    if op == 'de':
        return fmt(parte), P
    if op not in ('acrescimo', 'desconto'):
        raise ValueError('Operação de porcentagem desconhecida.')
    r = v + parte if op == 'acrescimo' else v - parte
    return fmt(r), P + [f"{fmt(v)} {'+' if op == 'acrescimo' else '−'} {fmt(parte)} = {fmt(r)}"]


def _jurosp(p):
    c, i, t = _n(p, 'capital'), _n(p, 'taxa') / 100, _n(p, 'tempo')
    reg = p.get('regime', 'composto')
    if reg not in ('simples', 'composto'):
        raise ValueError('Regime tem de ser "simples" ou "composto".')
    if c < 0 or not 0 <= i <= 10 or not 0 <= t <= 1200:
        raise ValueError('Capital, taxa ou tempo fora do limite.')
    M = c * (1 + i * t) if reg == 'simples' else c * _pot(1 + i, t)
    F = (
        f'{fmt(c)} × (1 + {fmt(i)} × {fmt(t)})'
        if reg == 'simples'
        else f'{fmt(c)} × (1 + {fmt(i)})^{fmt(t)}'
    )
    return f'{_r(M)} (juros de {_r(M - c)})', [
        f'Juros {"simples" if reg == "simples" else "compostos"}: taxa {fmt(i * 100)}% por período, {fmt(t)} período(s)',
        f'Montante = {F} = {_r(M)}',
        f'Juros = {_r(M)} − {_r(c)} = {_r(M - c)}',
    ]


def _presente(parc, i, n):
    return parc * n if i == 0 else parc * (1 - (1 + i) ** -n) / i


def _parcelas(p):
    n = _n(p, 'parcelas')
    if n != int(n) or not 1 <= n <= 600:
        raise ValueError('Número de parcelas de 1 a 600.')
    n = int(n)
    ent = _n(p, 'entrada', 0)
    if p.get('a_vista') is not None and p.get('valor_parcela') is not None:  # à vista x parcelado
        av, parc = _n(p, 'a_vista'), _n(p, 'valor_parcela')
        if not (av > 0 and parc > 0 and 0 <= ent < av):
            raise ValueError('Confira o preço à vista, a entrada e a parcela.')
        tot = ent + n * parc
        dif = tot - av
        P = [
            f'Parcelado: {_r(ent)} + {n} × {_r(parc)} = {_r(tot)}',
            f'Diferença para o à vista: {_r(tot)} − {_r(av)} = {_r(dif)}',
        ]
        if dif <= 0.005:
            return 'O parcelado não sai mais caro que o à vista.', P
        a, b = 0.0, 10.0
        for _ in range(100):  # acha a taxa que iguala os dois
            m = (a + b) / 2
            a, b = (m, b) if _presente(parc, m, n) > av - ent else (a, m)
        res = f'Parcelado custa {_r(dif)} a mais (juros de {fmt(round(a * 100, 2))}% ao mês).'
        P.append(f'Juros escondidos: {fmt(round(a * 100, 2))}% ao mês')
        if p.get('rendimento') is not None:
            y = _n(p, 'rendimento') / 100
            if not 0 <= y <= 1:
                raise ValueError('Rendimento fora do limite.')
            vp = ent + _presente(parc, y, n)
            P.append(
                f'Guardando o dinheiro a {fmt(y * 100)}% ao mês, o parcelado equivale a {_r(vp)} hoje'
            )
            res += ' Vale mais ' + ('pagar à vista.' if vp > av else 'parcelar.')
        return res, P
    c, i = _n(p, 'capital') - ent, _n(p, 'taxa') / 100  # tabela Price
    if not (c > 0 and 0 <= i <= 1):
        raise ValueError('Valor ou taxa fora do limite (até 100% ao mês).')
    parc = c / _presente(1, i, n)
    j = c * i
    P = [f'Financiado: {_r(c + ent)} − entrada {_r(ent)} = {_r(c)}'] if ent else []
    P += [
        f'Parcela (Price) = {_r(c)} × {fmt(i)} ÷ (1 − (1 + {fmt(i)})^−{n})'
        if i
        else f'Parcela = {_r(c)} ÷ {n}',
        f'1ª parcela: {_r(j)} de juros e {_r(parc - j)} abatendo a dívida',
        f'Total: {n} × {_r(parc)} = {_r(n * parc)}; juros no total: {_r(n * parc - c)}',
    ]
    return f'{n} parcelas de {_r(parc)}', P


def _conv(p):
    r = _converte(
        f"{fmt(_n(p, 'valor'))} {str(p.get('de', ''))[:30].lower()} para {str(p.get('para', ''))[:30].lower()}"
    )
    if not r:
        raise ValueError('Não conheço essa unidade.')
    return r


# ---------- com SymPy (processo separado) ----------
def pronto():
    """(a peça de matemática está disponível?, explicação)."""
    if (AQUI / 'pronto.txt').exists() or importlib.util.find_spec('sympy'):
        return True, ''
    return False, 'Falta a calculadora completa. Baixe em Adicionar ferramentas.'


def _fora(p):
    ok, por = pronto()
    if not ok:
        raise ValueError(por)
    amb = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    if (AQUI / 'pronto.txt').exists():
        amb['PYTHONPATH'] = str(AQUI)
    try:  # os 90 s cobrem abrir a peça num disco lento; a conta em si tem 5 s
        r = subprocess.run(
            [
                sys.executable.replace('pythonw', 'python'),
                '-X',
                'utf8',
                '-c',
                'import sys; sys.path.append(sys.argv[1]); import calcula; calcula._trabalha()',
                str(Path(__file__).parent),
            ],
            input=json.dumps(p).encode(),
            capture_output=True,
            timeout=90,
            creationflags=0x08000000,
            env=amb,
            cwd=Path(__file__).parent,
        )
    except subprocess.TimeoutExpired:
        raise ValueError('A calculadora não respondeu a tempo.') from None
    if r.returncode == 3:
        raise ValueError('A conta demorou demais e parei.')
    try:
        d = json.loads(r.stdout)
    except ValueError:
        raise ValueError('Não consegui fazer essa conta.') from None
    if 'erro' in d:
        raise ValueError(d['erro'])
    return d['r'], d['p']


def _trabalha():
    try:
        p = json.load(sys.stdin.buffer)
        import sympy as sp

        t = threading.Timer(MAX_SEG_SYMPY, os._exit, [3])
        t.daemon = True
        t.start()  # o relógio começa depois de abrir a peça
        r, passos = _sympy(sp, p)
        o = dict(r=r, p=passos)
    except ValueError as e:
        o = dict(erro=str(e))
    except Exception:
        o = dict(erro='Não consegui fazer essa conta.')
    sys.stdout.buffer.write(json.dumps(o).encode())


def _monta(sp, texto):
    """Lê a conta pela árvore e monta a expressão peça por peça: nada de sympify, que roda código."""
    if not isinstance(texto, str) or not texto.strip() or len(texto) > 200:
        raise ValueError('Falta a conta, ou ela é comprida demais.')
    s = traduz(texto)
    s = re.sub(r'(?<![a-z_])(\d+(?:\.\d+)?|\))\s*(?=[a-z(])', r'\1*', s)  # 2x -> 2*x
    try:
        arv = ast.parse(s.strip(), mode='eval')
    except SyntaxError, RecursionError, MemoryError:
        raise ValueError('Não entendi a conta.') from None
    if sum(1 for _ in ast.walk(arv)) > 80:
        raise ValueError('Conta comprida demais.')
    F = {
        'raiz': sp.sqrt,
        'sqrt': sp.sqrt,
        'raizcubica': sp.cbrt,
        'ln': sp.log,
        'log': lambda x, b=10: sp.log(x) / sp.log(b),
        'exp': sp.exp,
        'abs': sp.Abs,
        'sen': sp.sin,
        'sin': sp.sin,
        'cos': sp.cos,
        'tan': sp.tan,
        'tg': sp.tan,
    }

    def v(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            if not abs(n.value) <= 1e15:
                raise ValueError(GRANDE)
            return sp.Rational(repr(n.value))
        if isinstance(n, ast.Name):
            if n.id == 'pi':
                return sp.pi
            if n.id == 'e':
                return sp.E
            if len(n.id) == 1 and 'a' <= n.id <= 'z':
                return sp.Symbol(n.id, real=True)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            return -v(n.operand) if isinstance(n.op, ast.USub) else v(n.operand)
        if isinstance(n, ast.BinOp):
            a, b = v(n.left), v(n.right)
            if isinstance(n.op, ast.Add):
                r = a + b
            elif isinstance(n.op, ast.Sub):
                r = a - b
            elif isinstance(n.op, ast.Mult):
                r = a * b
            elif isinstance(n.op, ast.Div):
                if b == 0:
                    raise ValueError('Não dá para dividir por zero.')
                r = a / b
            elif isinstance(n.op, ast.Pow):
                if not b.free_symbols:  # olha o tamanho antes de calcular
                    if not abs(float(b)) <= 100:
                        raise ValueError(GRANDE)
                    if a.is_Rational and max(abs(a.p), a.q).bit_length() * abs(float(b)) > MAX_BITS:
                        raise ValueError(GRANDE)
                r = a**b
            else:
                raise ValueError('Essa operação não vale aqui.')
            if r.is_Rational and max(abs(r.p), r.q).bit_length() > MAX_BITS:
                raise ValueError(GRANDE)
            return r
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in F
            and not n.keywords
            and 1 <= len(n.args) <= (2 if n.func.id == 'log' else 1)
        ):
            return F[n.func.id](*map(v, n.args))
        raise ValueError('Não entendi a conta. Use letras soltas para as incógnitas.')

    r = v(arv.body)
    if r.has(sp.zoo, sp.nan, sp.oo):
        raise ValueError('Essa conta não tem valor (divisão por zero?).')
    return r


def _sympy(sp, p):
    def e(x):
        """Expressão escrita para gente."""
        s = (
            str(x)
            .replace('**', '^')
            .replace('sqrt', '√')
            .replace('*', '·')
            .replace('log(', 'ln(')
            .replace('E', 'e')
            .replace('Abs', 'abs')
            .replace('sin(', 'sen(')
        )
        return re.sub(r'(?<=\d)\.(?=\d)', ',', s)

    def val(x):
        """Valor exato e, se não for inteiro, o decimal."""
        if x.is_Integer:
            return fmt(int(x))
        n = x.evalf(15)
        d = x.is_Rational and 10**12 % x.q == 0  # decimal que termina
        return f"{e(x)} {'=' if d else '≈'} {fmt(float(n))}" if n.is_real else e(x)

    def eq(t):
        if not isinstance(t, str) or t.count('=') != 1:
            raise ValueError('Cada equação precisa de um "=".')
        a, b = t.split('=')
        return _monta(sp, a) - _monta(sp, b)

    def var(x):
        nome = p.get('variavel')
        if nome:
            nome = str(nome).lower()
            if not re.fullmatch('[a-df-z]', nome):
                raise ValueError('A variável é uma letra só.')
            return sp.Symbol(nome, real=True)
        L = sorted(x.free_symbols, key=str)
        if len(L) != 1:
            raise ValueError('Diga qual é a variável.')
        return L[0]

    tipo = p['tipo']
    if tipo == 'conta':
        x = _monta(sp, p.get('conta'))
        if x.free_symbols:
            x = sp.simplify(x)
            return e(x), [f'Simplifiquei: {e(x)}']
        x = sp.radsimp(x)
        return val(x), [f'Forma exata: {e(x)}']
    if tipo == 'equacao':
        L = p.get('equacoes') or [p.get('conta')]
        if not isinstance(L, list) or len(L) != 1:
            raise ValueError('Mande uma equação (para várias, use "sistema").')
        f = eq(L[0])
        if not sp.expand(f).free_symbols:  # a letra sumiu
            return (
                ('Vale para qualquer valor.', ['Os dois lados são iguais.'])
                if sp.expand(f) == 0
                else ('Não tem solução.', ['Cortando as letras, os dois lados nunca são iguais.'])
            )
        x = var(f)
        if f.free_symbols - {x}:
            raise ValueError('Tem mais de uma letra: mande todas as equações e use "sistema".')
        num, den = sp.together(f).as_numer_denom()
        if (
            den.has(x)
            or not num.is_polynomial(x)
            or any(q.exp.is_number and abs(q.exp) > 20 for q in num.atoms(sp.Pow))
        ):
            raise ValueError('Só resolvo equação de 1º e 2º grau.')
        P = sp.Poly(sp.expand(num / den), x)
        if P.is_zero:
            return f'Vale para qualquer {x}.', ['Os dois lados são iguais.']
        g = P.degree()
        if g == 0:
            return 'Não tem solução.', ['Os dois lados nunca são iguais.']
        if g > 2:
            raise ValueError('Só resolvo equação de 1º e 2º grau.')
        passos = [f'Passei tudo para um lado: {e(P.as_expr())} = 0']
        if g == 1:
            a, b = P.all_coeffs()
            r = sp.radsimp(-b / a)
            return f'{x} = {val(r)}', passos + [
                f'{e(a * x)} = {e(-b)}',
                f'{x} = ({e(-b)}) ÷ ({e(a)}) = {val(r)}',
            ]
        a, b, c = P.all_coeffs()
        D = sp.expand(b**2 - 4 * a * c)
        passos += [f'a = {e(a)}, b = {e(b)}, c = {e(c)}', f'Δ = b² − 4ac = {val(D)}']
        if D.evalf() < 0:
            return 'Não tem solução nos números reais.', passos + ['Δ é negativo.']
        R = sorted(
            {sp.radsimp((-b + s * sp.sqrt(D)) / (2 * a)) for s in (1, -1)},
            key=lambda r: float(r.evalf()),
        )
        res = ' ou '.join(f'{x} = {val(r)}' for r in R)
        return res, passos + [f'{x} = (−b ± √Δ) ÷ 2a', res]
    if tipo == 'sistema':
        L = p.get('equacoes')
        if not isinstance(L, list) or not 2 <= len(L) <= 5:
            raise ValueError('O sistema leva de 2 a 5 equações.')
        F = [sp.expand(eq(t)) for t in L]
        X = sorted(set().union(*(f.free_symbols for f in F)), key=str)
        if not 1 <= len(X) <= 5 or any(
            not f.is_polynomial(*X) or (f.free_symbols and sp.Poly(f, *X).total_degree() > 1)
            for f in F
        ):
            raise ValueError('Só resolvo sistema de 1º grau (até 5 letras).')
        M, B = sp.linear_eq_to_matrix(F, X)
        A = M.row_join(B)
        n = len(X)
        passos, lin = [], 0

        def mostra(i):
            return f"{e(sum((A[i, j] * X[j] for j in range(n)), sp.S.Zero))} = {e(A[i, n])}"

        for col in range(n):  # elimina uma letra por vez
            piv = next((i for i in range(lin, A.rows) if A[i, col] != 0), None)
            if piv is None:
                continue
            A.row_swap(lin, piv)
            d = A[lin, col]
            for j in range(n + 1):
                A[lin, j] = sp.radsimp(A[lin, j] / d)
            for i in range(A.rows):
                k = A[i, col]
                if i != lin and k != 0:
                    for j in range(n + 1):
                        A[i, j] = sp.radsimp(A[i, j] - k * A[lin, j])
            passos.append(f'Isolei {X[col]}: {mostra(lin)}; tirei {X[col]} das outras')
            lin += 1
        if any(all(A[i, j] == 0 for j in range(n)) and A[i, n] != 0 for i in range(A.rows)):
            return 'O sistema não tem solução.', passos + [
                'Uma equação virou uma falsidade, tipo 0 = 1.'
            ]
        if lin < n:
            return 'O sistema tem infinitas soluções.', passos + [mostra(i) for i in range(lin)]
        res = ', '.join(f'{X[i]} = {val(A[i, n])}' for i in range(lin))
        return res, passos + [res]
    if tipo not in ('derivada', 'integral'):
        raise ValueError('Tipo de conta desconhecido.')
    f = _monta(sp, p.get('conta'))
    x = var(f)
    termos = f.as_ordered_terms()
    if len(termos) > 15:
        raise ValueError('Conta comprida demais.')
    if tipo == 'derivada':
        k = p.get('ordem', 1)
        if type(k) is not int or not 1 <= k <= 5:
            raise ValueError('A ordem da derivada vai de 1 a 5.')
        passos = [f'd/d{x} de {e(t)} = {e(sp.diff(t, x, k))}' for t in termos]
        r = sp.diff(f, x, k)
        if r.count_ops() > 200:
            raise ValueError('O resultado ficou grande demais para mostrar.')
        return e(r), passos + [f'Somando: {e(r)}'] * (len(termos) > 1)
    partes, passos = [], []
    for t in termos:
        F = sp.integrate(t, x)
        if F.has(sp.Integral) or F.has(sp.Piecewise):
            raise ValueError('Essa integral é complicada demais para mim.')
        partes.append(F)
        passos.append(f'∫ {e(t)} d{x} = {e(F)}')
    F = sum(partes, sp.S.Zero)
    if F.count_ops() > 200:
        raise ValueError('O resultado ficou grande demais para mostrar.')
    if p.get('de_x') is None and p.get('ate_x') is None:
        return f'{e(F)} + C', passos
    a, b = (
        _monta(sp, fmt(v).replace('.', '') if type(v) in (int, float) else v)
        for v in (p.get('de_x'), p.get('ate_x'))
    )
    if a.free_symbols or b.free_symbols:
        raise ValueError('Os limites da integral são números.')
    lo, hi = sorted([a, b], key=float)
    if lo != hi:  # função com buraco no meio não pode ser integrada assim
        try:
            dom = sp.calculus.util.continuous_domain(f, x, sp.S.Reals)
            inteiro = (
                sp.Interval.open(lo, hi).is_subset(dom)
                and sp.singularities(f, x, sp.Interval(lo, hi)) == sp.S.EmptySet
            )
        except NotImplementedError, ValueError:
            inteiro = False
        if not inteiro:
            raise ValueError(
                'A função tem um buraco nesse intervalo (ou não consigo garantir): não calculei.'
            )
    r = sp.radsimp(sp.integrate(f, (x, a, b)))
    if r.has(sp.Integral, sp.oo, sp.zoo, sp.nan) or not r.evalf().is_real:
        raise ValueError('Essa integral não tem um valor real.')
    return val(r), passos + [f'F({e(b)}) − F({e(a)}) = {val(r)}']


def resolve(pedido):
    """pedido no formato de ESQUEMA -> {'resultado', 'passos'} ou {'erro': frase simples}."""
    try:
        if not isinstance(pedido, dict) or pedido.get('tipo') not in TIPOS:
            raise ValueError('Pedido sem tipo válido. Tipos: ' + ', '.join(TIPOS) + '.')
        if len(json.dumps(pedido)) > 3000:
            raise ValueError('Pedido grande demais.')
        t = pedido['tipo']
        if t == 'conta':
            c = pedido.get('conta')
            try:
                r, P = conta(c)
            except ValueError as x:
                if str(x) != 'Não entendi a conta.' or not pronto()[0]:
                    raise
                r, P = _fora(pedido)  # conta com letra: simplifica
            else:
                if (
                    re.search(r'raiz|√|sqrt|\d\s*/\s*\d', c)
                    and 'juros' not in c.lower()
                    and pronto()[0]
                ):  # mostra fração ou raiz exata
                    try:
                        ex = _fora(pedido)[0]
                        if ex != r:
                            P = P + [f'Forma exata: {ex}']
                    except ValueError:
                        pass
        else:
            r, P = {
                'porcentagem': _porcentagem,
                'juros': _jurosp,
                'parcelas': _parcelas,
                'conversao': _conv,
            }.get(t, _fora)(pedido)
        return dict(resultado=r, passos=P)
    except ValueError as x:
        return dict(erro=str(x))
    except OverflowError, ZeroDivisionError:
        return dict(erro=GRANDE)
    except TypeError, KeyError, AttributeError, RecursionError, OSError:
        return dict(erro='Pedido inválido.')


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        r, p = conta(' '.join(sys.argv[1:]))
        print('\n'.join(p))
        print('=', r)
    except ValueError as e:
        print(e)
