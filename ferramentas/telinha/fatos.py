"""Fatos do ano que a IA não tem como saber, ou erra: conferidos em 27/12/2026, com a fonte.

Vão junto da pergunta quando a palavra aparece e a internet está desligada. Ao mudar o ano, reveja a lista.
"""

import re
from datetime import date

CONFERIDO, VENCE = date(2026, 12, 27), date(2027, 12, 31)
FATOS = (
    (
        r'sal[áa]rio m[íi]nimo',
        'Salário mínimo: R$ 1.621,00 em 2026 e R$ 1.743,00 a partir de 1º de janeiro de 2027 (Decreto 13.219, de 23/12/2026).',
        'planalto.gov.br',
    ),
    (
        r'imposto de renda|\bir\b|\birpf\b|isen[çc][ãa]o.{0,20}(?:renda|imposto)|isent[oa]',
        'Imposto de renda: desde janeiro de 2026, quem ganha até R$ 5.000,00 por mês não paga; de R$ 5.000,01 a R$ 7.350,00 paga menos; '
        'acima disso vale a tabela normal, de até 27,5% (Lei 15.270/2025).',
        'gov.br/receitafederal',
    ),
    (
        r'\bmei\b|microempreendedor',
        'MEI: limite de R$ 81.000,00 de faturamento por ano em 2026. Mensalidade (DAS) de 2026: R$ 82,05 no comércio, R$ 86,05 em '
        'serviços e R$ 87,05 nos dois, com vencimento no dia 20. O valor sobe quando o salário mínimo sobe.',
        'gov.br/mei',
    ),
    (
        r'pontos? (?:na|da|pra|para|de) (?:cnh|carteira|habilita)|(?:cnh|carteira|habilita\w+).{0,30}pontos',
        'Pontos na CNH, em 12 meses: suspende com 40 pontos sem nenhuma infração gravíssima, 30 com uma e 20 com duas ou mais. Algumas '
        'infrações suspendem direto, sem depender dos pontos.',
        'site do Detran do seu estado',
    ),
    (
        r'\bvot(?:ar|o|ei|ou)\b.{0,30}(?:obrigat|idade|anos|precis)|(?:obrigat|precis).{0,20}\bvot(?:ar|o)\b',
        'Voto: obrigatório dos 18 aos 70 anos; opcional para quem tem 16 ou 17 anos, mais de 70, ou não sabe ler e escrever '
        '(Constituição, artigo 14).',
        'tse.jus.br',
    ),
)


def do_ano(p):
    """(fatos para a IA, aviso para a pessoa), ou ('', '')."""
    achados = [(fato, fonte) for sinal, fato, fonte in FATOS if re.search(sinal, p, re.I)][:3]
    if not achados:
        return '', ''
    velho = date.today() > VENCE
    texto = (
        '\n\nFATOS CONFERIDOS PELO PROGRAMA (estão certos; use estes valores, e não outros):\n'
        + '\n'.join(f'- {fato}' for fato, _ in achados)
    )
    fontes = ' e '.join(dict.fromkeys(fonte for _, fonte in achados))
    quando = f'{CONFERIDO:%d/%m/%Y}'
    aviso = f'Valores conferidos em {quando}. Para confirmar: {fontes}.'
    return texto, aviso + (' Já faz tempo: podem ter mudado.' if velho else '')
