"""Questão com alternativa trocada na transcrição não chega ao aluno; a vizinha certa chega."""

import enem


def crua(prova, numero):
    return {
        'id': f'questao_{numero}', 'exam': prova, 'question': 'Pergunta?', 'alternatives': list('vwxyz'), 'figures': [], 'IU': False, 'label': 'A',
    }  # fmt: skip


def test_pula_so_as_quatro():
    for prova, numero in (('2023', 119), ('2023', 120), ('2024', 9), ('2024', 13)):
        assert enem.arruma(crua(prova, numero)) is None
    assert enem.arruma(crua('2023', 121)) and enem.arruma(crua('2022', 119))
