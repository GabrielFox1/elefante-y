"""A resposta termina na resposta, sem "Você gostaria de saber mais?"."""

import pytest
import turno

RESPOSTA = 'A fotossíntese é como a planta faz o próprio alimento com luz.'


def junta(texto, tamanho):
    return ''.join(turno.sem_convite(texto[i : i + tamanho] for i in range(0, len(texto), tamanho)))


@pytest.mark.parametrize('tamanho', [1, 3, 7, 500])
@pytest.mark.parametrize(
    'convite',
    [
        'Você gostaria de saber mais?',
        'Quer que eu explique a fase clara?',
        '**Posso ajudar em algo mais?**',
        'Qual outro estado você gostaria de saber a capital?',
        'Você tem alguma dúvida sobre esse ponto?',
        'Você já tentou acessar o site?',
    ],
)
def test_tira_o_convite_do_fim(convite, tamanho):
    assert junta(f'{RESPOSTA}\n\n{convite}', tamanho).strip() == RESPOSTA


@pytest.mark.parametrize('tamanho', [1, 5, 500])
@pytest.mark.parametrize(
    'texto',
    [
        RESPOSTA,
        RESPOSTA + ' Quer dizer que ela não come. Usa a luz.',
        RESPOSTA + ' Você quer passar? Então estude todo dia.',
        RESPOSTA + '\n\nQuer tentar resolver uma?',
        RESPOSTA + ' Qual é a sua turma?',
        RESPOSTA + '\n\nVocê prefere estudar de manhã ou à noite?',
        RESPOSTA + '\n\nQue horas é a prova?',
        'Quer dizer "gato".',
        'Você quer o de 2 ou o de 3?',
        'Custa R$ 2.500,00 e 3.14 é pi.\n\n- um\n- dois',
    ],
)
def test_nao_mexe_no_resto(texto, tamanho):
    assert junta(texto, tamanho) == texto
