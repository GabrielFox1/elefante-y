"""Troca frases por codigos curtos e desfaz, sempre identico. Ex.: {"1": "José Cardoso", "2": "banana"}
"José Cardoso gosta de banana. Nota 1." -> "1 gosta de 2. Nota \\1."   e volta igualzinho.

Regras: ^2 = Banana (primeira maiuscula), ^^2 = BANANA. Uma barra antes do codigo diz "isto e o texto mesmo".
So troca palavra inteira; em "1,5", "10/1" ou "x-banana" nao mexe. Nome maior ganha do menor.
"""

import re
from collections import Counter

L = r'[\w\u0300-\u036f]'
ANTES = rf'(?<!{L})(?<!{L}[.,:/\-])(?<![\\^])'
DEPOIS = rf'(?!{L})(?![.,:/\-]{L})'


def valida(cod, texto, outros):
    """-> mensagem de erro ou None. outros = codigos que ja valem."""
    if not re.fullmatch(r'\w{1,12}', cod) or '_' in cod:
        return 'O código deve ter de 1 a 12 letras ou números, sem espaco.'
    if not re.fullmatch(rf'\w(?:.*{L})?', texto) or len(texto) > 200:
        return 'O significado deve começar e terminar com letra ou número, em uma linha so (até 200 letras).'
    if texto.casefold() == cod.casefold():
        return 'O código e o significado são iguais.'
    for c, t in outros.items():
        if c == cod:
            return f'O código {cod} já existe ({t}). Use trocar.'
        if t.casefold() == texto.casefold():
            return f'"{texto}" já tem o código {c}.'
        if t.casefold() == cod.casefold() or c.casefold() == texto.casefold():
            return f'Confuso: {c} = {t} usa a mesma palavra.'


class Codigos:
    def __init__(self, mapa):
        self.mapa = dict(mapa)
        self.ida = {}
        for c, t in self.mapa.items():
            for pre, f in (('^^', t.upper()), ('^', t[:1].upper() + t[1:]), ('', t)):
                self.ida[f] = pre + c  # a forma exata vence
        # se duas frases dao a mesma forma (ex.: "ana" e "Ana"), a escrita exata de cada uma tem prioridade
        for c, t in self.mapa.items():
            self.ida[t] = c
        cs = '|'.join(map(re.escape, sorted(self.mapa, key=len, reverse=True)))
        fs = '|'.join(map(re.escape, sorted(self.ida, key=len, reverse=True)))
        self.r_frase = (
            re.compile(rf'{ANTES}(?:(?P<f>{fs})|(?P<b>\\*\^{{0,2}}(?:{cs}))){DEPOIS}')
            if cs
            else None
        )
        self.r_volta = re.compile(rf'{ANTES}(\\*)(\^{{0,2}})({cs}){DEPOIS}') if cs else None

    def encurta(self, t):
        if not self.mapa:
            return t
        return self.r_frase.sub(
            lambda m: self.ida[m['f']] if m['f'] is not None else '\\' + m['b'], t
        )

    def expande(self, t):
        if not self.mapa:
            return t

        def f(m):
            if m[1]:
                return m[1][1:] + m[2] + m[3]
            x = self.mapa[m[3]]
            return x.upper() if m[2] == '^^' else x[:1].upper() + x[1:] if m[2] else x

        return self.r_volta.sub(f, t)

    def seguro(self, t):
        """Encurta e confere na hora. Se nao voltar identico, devolve o texto sem codigos."""
        e = self.encurta(t)
        return (e, True) if self.expande(e) == t else (t, False)

    def usados(self, curto):
        return (
            {m[3]: self.mapa[m[3]] for m in self.r_volta.finditer(curto) if not m[1]}
            if self.mapa
            else {}
        )

    def legenda(self, curto):
        return '; '.join(f'{c} = {t}' for c, t in self.usados(curto).items())


def acha_repetidos(t, maximo=40):
    """Cria codigos so para o que se repete e compensa, ja descontando a linha da legenda."""
    pal = [(m.start(), m.end()) for m in re.finditer(rf'{L}+', t)]
    c = Counter()
    for n in range(1, 8):
        for i in range(len(pal) - n + 1):
            f = t[pal[i][0] : pal[i + n - 1][1]]
            if len(f) > 4 and '\n' not in f and len(f) < 120:
                c[f] += 1
    B = lambda s: len(s.encode())
    mapa = {}
    livre = (a + b for a in 'QWXYZKJVHGFDBCLMNPRST' for b in 'QWXZKJVHYGFDBCLMNPRST')
    cand = [
        f for f, k in sorted(c.items(), key=lambda x: (-(B(x[0]) - 2) * (x[1] - 1), x[0])) if k > 1
    ][:400]
    atual = B(t)
    for f in cand:
        if len(mapa) >= maximo:
            break
        cod = next((x for x in livre if x not in t), None)
        if not cod or valida(cod, f, mapa):
            continue
        novo = mapa | {cod: f}
        e, ok = Codigos(novo).seguro(t)
        custo = B(e) + B(Codigos(novo).legenda(e)) + 1
        if ok and custo < atual:
            mapa = novo
            atual = custo
    return Codigos(mapa)
