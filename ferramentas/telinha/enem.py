"""Questões do ENEM com o gabarito oficial, guardadas no PC.

Vêm do conjunto maritaca-ai/enem (Hugging Face), que transcreveu as provas do INEP. O INEP deixa
mostrar com o crédito e sem mudar o enunciado, por isso aqui nada é reescrito. Questão que depende
de figura fica de fora: sem a imagem ela enganaria a pessoa.

O INEP não diz o assunto de cada questão. enem-assuntos.json traz a nossa divisão, feita lendo uma
por uma as provas de 2022 a 2024 (com figura também): só o número da questão e o assunto.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

PASTA = Path(__file__).parents[2] / 'pecas/enem'
DIVISAO = Path(__file__).parent / 'enem-assuntos.json'
# a transcrição que baixamos trocou o texto de uma alternativa nestas; conferido com a prova do Inep em 28/12/2026
COM_ERRO = {'2023-119', '2023-120', '2024-9', '2024-13'}
AREAS = {
    'Linguagens': range(6, 46),  # da 1 à 5 é inglês ou espanhol
    'Ciências Humanas': range(46, 91),
    'Ciências da Natureza': range(91, 136),
    'Matemática': range(136, 181),
}


def pronto():
    return (True, '') if any(PASTA.glob('*.jsonl')) else (False, 'Falta baixar.')


def area_de(numero):
    return next((nome for nome, numeros in AREAS.items() if numero in numeros), '')


@lru_cache(1)
def assuntos():
    """{área: {assunto: [ids]}}, do que mais caiu ao que menos caiu."""
    cru = json.loads(DIVISAO.read_text('utf-8'))
    return {a: dict(sorted(d.items(), key=lambda x: -len(x[1]))) for a, d in cru.items()}


def topicos():
    """Os assuntos da matéria ENEM, com a área e quantas vezes cada um caiu em três provas."""
    return [
        {'nome': nome, 'area': area, 'caiu': len(ids)}
        for area, deles in assuntos().items()
        for nome, ids in deles.items()
    ]


@lru_cache(1)
def assunto_por_id():
    return {i: nome for deles in assuntos().values() for nome, ids in deles.items() for i in ids}


def arruma(crua):
    """Uma questão no formato da aba Estudar, ou None se não serve sem a figura."""
    numero = int(re.sub(r'\D', '', crua['id']))
    enunciado, letras = crua['question'], crua['alternatives']
    if crua['figures'] or crua['IU'] or '[[placeholder]]' in enunciado:
        return None
    if (
        crua['label'] not in tuple('ABCDE')
        or len(letras) != 5
        or not all(letras)
        or not area_de(numero)
    ):
        return None  # anulada ou com alternativa em imagem
    qual = f'enem-{crua["exam"]}-{numero}'
    if qual.removeprefix('enem-') in COM_ERRO:
        return None
    return {
        'id': qual,
        'area': area_de(numero),
        'topico': assunto_por_id().get(qual, area_de(numero)),
        'enunciado': re.sub(r'(?m)^#+ ?', '', enunciado).strip(),
        'alternativas': letras,
        'certa': 'ABCDE'.index(crua['label']),
        'explicacao': '',
        'fonte': f'ENEM {crua["exam"]}, questão {numero}. INEP, gabarito oficial.',
        'oficial': True,
    }


@lru_cache(1)
def questoes():
    achadas = {}
    for arquivo in sorted(PASTA.glob('*.jsonl')):
        for linha in arquivo.read_text('utf-8').splitlines():
            if linha.strip() and (questao := arruma(json.loads(linha))):
                achadas[questao['id']] = questao
    return achadas
