"""Fio e disjuntor de chuveiro: conta feita pelo programa. A IA pequena calculou 34 A e indicou disjuntor de 32."""

import re

APARELHO = re.compile(r'\b(?:chuveiro|ducha|torneira el[ée]trica|aquecedor)\b', re.I)
PEDE = re.compile(
    r'\b(?:disjuntor\w*|fio|fios|fia[çc][ãa]o|cabo|cabos|bitola|amper\w*|amp[èe]r\w*|corrente)\b',
    re.I,
)
POTENCIA = re.compile(r'(\d{1,2}[.]?\d{3})\s*(?:w|watts?)?\b', re.I)
TENSAO = re.compile(r'\b(110|127|220)\s*(?:v|volts?)?\b', re.I)
# (disjuntor em ampères, fio de cobre em mm² que o aguenta com sobra)
FAIXAS = ((16, '1,5'), (20, '2,5'), (25, '4'), (32, '4'), (40, '6'), (50, '10'), (63, '16'))


def br(x):
    return f'{x:.1f}'.replace('.', ',').removesuffix(',0')


def escolha(watts, volts):
    """(corrente, disjuntor, fio) com 10% de folga, ou None se não couber na tabela."""
    corrente = watts / volts
    return next(((corrente, a, fio) for a, fio in FAIXAS if a >= corrente * 1.1), None)


def resposta(p):
    if len(p) > 250 or not (APARELHO.search(p) and PEDE.search(p)):
        return ''
    achada = next(
        (
            int(m[1].replace('.', ''))
            for m in POTENCIA.finditer(p)
            if 2000 <= int(m[1].replace('.', '')) <= 12000
        ),
        0,
    )
    if not achada:
        return ''
    dita = TENSAO.search(p)
    tensoes = [127 if dita[1] == '110' else int(dita[1])] if dita else [220, 127]
    linhas = []
    for volts in tensoes:
        if not (e := escolha(achada, volts)):
            return ''
        corrente, disjuntor, fio = e
        linhas.append(
            f'| {volts} V | {achada} ÷ {volts} = {br(corrente)} A | **{disjuntor} A** | **{fio} mm²** |'
        )
    return (
        f'Para um aparelho de **{achada} W**:\n\n| Tensão | Corrente | Disjuntor | Fio de cobre |\n|---|---|---|---|\n'
        + '\n'.join(linhas)
        + '\n\nO disjuntor fica um pouco acima da corrente, e o fio tem de aguentar o disjuntor. **Nunca troque só o disjuntor por um '
        'maior:** é assim que o fio esquenta e pega fogo.\n\n'
        'Se o fio passa de uns 20 metros ou divide o cano com outros, pode precisar ser mais grosso. Vale o que está no '
        '**manual do aparelho**, e quem instala é um **eletricista**: precisa de fio terra e de circuito só para ele.'
    )
