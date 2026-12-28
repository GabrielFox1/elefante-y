"""A conversa inteira com uma IA de mentira: o que ela recebe e o que a tela mostra, em varias situacoes.

O resultado esperado fica em conversa_esperada.json. Mudou de proposito? Confira a diferenca e rode:
    py -3.14 -X utf8 testes/programa/test_conversa.py gravar
"""

import copy
import io
import json
import sys
import time
from pathlib import Path

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).parents[1]))
    import conftest  # noqa: F401

import conversa as cv
import pytest
import turno

ESPERADO = Path(__file__).with_name('conversa_esperada.json')
PLANO = {
    'pergunta': 'O que é energia solar?',
    'itens': ['definição'],
    'fora': '',
    'procurar': True,
    'usar_textos': True,
    'palavras': ['energia', 'solar', 'painel'],
    'buscas': ['energia solar o que é'],
    'video': False,
    'estudo': False,
    'ingles': '',
}
TEXTO = {'doc': 'D1', 'a': 1, 'b': 9, 'livro': 'Física', 'texto': 'Energia solar vem do sol. 42'}
NOTA = {
    **TEXTO,
    'doc': 'D2',
    'livro': '[Pesquisas da IA] sol',
    'texto': 'Energia solar e painel [7].',
}
SITE = {'titulo': 'Site', 'url': 'https://site.com/a', 'texto': 'Energia solar no painel.'}
ARTIGO = {**SITE, 'titulo': 'Artigo', 'url': 'https://scielo.br/b', 'estudo': True}
PERGUNTA_DA_IA = [{'q': 'me ajuda com um trabalho', 'r': 'Sobre qual tema?', 'imgs': []}]

CASOS = {
    'so a ia': {'pede': {'p': 'oi', 'textos': False}},
    'com textos': {'pede': {'p': 'o que é energia solar?'}, 'textos': [TEXTO, NOTA]},
    'textos que nao servem': {
        'pede': {'p': 'o que é energia solar?'},
        'plano': {'usar_textos': False},
    },
    'nada nos meus textos': {'pede': {'p': 'o que meus textos dizem sobre energia solar?'}},
    'meus textos, mas os titulos nao servem': {
        'pede': {'p': 'o que meus textos dizem sobre energia solar?'},
        'plano': {'usar_textos': False},
    },
    'nao precisa pesquisar': {'pede': {'p': 'obrigado'}, 'plano': {'procurar': False}},
    'internet': {'pede': {'p': 'energia solar', 'net': True, 'textos': False}, 'sites': [SITE]},
    'internet e estudos': {
        'pede': {'p': 'energia solar', 'net': True},
        'plano': {'estudo': True, 'ingles': 'solar energy'},
        'textos': [TEXTO],
        'sites': [SITE],
        'artigos': [ARTIGO],
        'escreve': 'Vem do sol [1, 2]. Existe desde 1954 [3].',
    },
    'pacote de estudo': {
        'pede': {
            'p': 'energia solar',
            'net': True,
            'jeito': 'Seja professor.',
            'prefere_estudo': True,
        },
        'sites': [SITE],
        'artigos': [ARTIGO],
    },
    'programa com colchetes': {
        'pede': {'p': 'onde liga?', 'guia': 'GUIA'},
        'programa': True,
        'escreve': 'Fica em Opções [Botões do alto: "Opções"]. Clique ali [Opções].',
    },
    'internet caiu': {'pede': {'p': 'energia solar', 'net': True}, 'sites': None},
    'bancos de dados': {
        'pede': {'p': 'energia solar', 'net': True, 'bases': ['ibge']},
        'sites': [SITE],
        'bases': [{**SITE, 'base': 'IBGE', 'url': 'https://ibge.gov.br'}],
    },
    'sobre o programa': {'pede': {'p': 'onde liga?', 'guia': 'GUIA DO PROGRAMA'}, 'programa': True},
    'pedido vago': {'pede': {'p': 'me ajuda com um trabalho', 'guia': 'GUIA'}, 'vago': True},
    'respondeu a ia': {'pede': {'p': 'energia solar', 'guia': 'GUIA', 'hist': PERGUNTA_DA_IA}},
    'conta': {'pede': {'p': 'quanto é 15% de 230?', 'textos': False}, 'conta': 'Resultado: 34,5'},
    'foto': {'pede': {'p': 'quantos gatos?', 'imgs': ['Zm90bw=='], 'textos': False}},
    'foto que ficou muda': {
        'pede': {'p': 'o que é?', 'imgs': ['Zm90bw=='], 'textos': False},
        'escreve': '',
    },
    'resposta sem fonte': {
        'pede': {'p': 'energia solar', 'nivel': 9},
        'textos': [TEXTO],
        'escreve': 'Não usei nada.',
    },
    'wikipedia com erro': {'pede': {'p': 'energia solar'}, 'textos': [TEXTO], 'wiki': 'quebrada'},
    'video pelo link': {
        'pede': {'p': 'resuma youtu.be/abc', 'net': True},
        'videos': ['abc'],
        'legenda': [{**TEXTO, 'video': True, 'texto': 'fala ' * 2000}],
    },
    'video que nao abre': {'pede': {'p': 'resuma youtu.be/abc'}, 'videos': ['abc']},
    'acha video': {
        'pede': {'p': 'um vídeo de energia solar', 'net': True},
        'plano': {'video': True},
        'legenda': [{**TEXTO, 'video': True}],
    },
    'pesquisa a fundo': {
        'pede': {'p': 'energia solar', 'net': True, 'afundo': True, 'revisar': True, 'ia2': 'b:2b'},
        'fundo': [
            {'passo': 'rodada'},
            {'fontes': [{**TEXTO, 'n': 1}]},
            {'fatos': [{'fonte': 1, 'prova': 'x'}, {'fonte': 1, 'prova': 'y', 'voto': 'reprovo'}]},
            {'pedaco': 'Vem do sol [1].'},
        ],
    },
    'a fundo que nao escreveu': {
        'pede': {'p': 'energia solar', 'afundo': True},
        'fundo': [{'fontes': [{**TEXTO, 'n': 1}]}],
    },
    'revisar': {'pede': {'p': 'energia solar', 'revisar': True}, 'textos': [TEXTO]},
    'wikipedia guardada': {'pede': {'p': 'energia solar'}, 'wiki': [SITE]},
}


class IADeMentira:
    """Responde conforme a instrucao que recebeu e guarda tudo o que mandaram para ela."""

    def __init__(self, caso):
        self.caso, self.recebeu = caso, []

    def __call__(self, ia, mensagens, limite, fluxo, esquema=None, pensa=False):
        self.recebeu.append(copy.deepcopy([ia, mensagens, limite, fluxo, pensa]))
        if fluxo:
            texto = self.caso.get('escreve', 'Energia solar vem do sol [1].')
            partes = [texto[i : i + 7] for i in range(0, len(texto), 7)]
            linhas = [json.dumps({'message': {'content': x}}) for x in partes]
            return io.BytesIO('\n'.join(linhas).encode())
        return io.BytesIO(json.dumps({'message': {'content': self.decide(esquema)}}).encode())

    def decide(self, esquema):
        if esquema is cv.ESQ:
            return json.dumps({**PLANO, **self.caso.get('plano', {})})
        if esquema is cv.ESQF:
            return json.dumps({'servem': [1, 2, 3, 4]})
        if esquema is cv.EQ:
            return json.dumps({'tipo': 'programa' if self.caso.get('programa') else 'assunto'})
        if esquema is cv.EVG:
            vago = {
                'tipo': 'vago',
                'pergunta': 'O que sobre pão?',
                'opcoes': ['receita', 'história'],
            }
            return json.dumps(vago if self.caso.get('vago') else {'tipo': 'claro'})
        return 'Resposta direta.'


def roda(caso, troca):
    """troca(objeto, nome, valor) e o monkeypatch do pytest, ou setattr na hora de gravar."""
    caso = copy.deepcopy(caso)
    ia = IADeMentira(caso)

    def sites(_):
        if caso.get('sites', []) is None:
            raise OSError('sem internet')
        return caso.get('sites', [])

    def wiki(*_):
        if caso['wiki'] == 'quebrada':
            raise RuntimeError('arquivo estragado')
        return caso['wiki']

    def legenda(*pedido):
        if 'legenda' not in caso:
            raise OSError('sem video')
        return caso['legenda'], [f'resumo: {pedido[2]}']

    def simples(valor):
        return 'função' if callable(valor) else 'módulo' if hasattr(valor, '__name__') else valor

    def fundo(*pedido):
        yield {'pediu': [simples(x) for x in pedido]}
        yield from caso['fundo']

    def revisa(*pedido):
        yield {'revisou': [simples(x) for x in pedido]}

    troca(cv, 'chama', ia)
    troca(cv, 'pesquisa', sites)
    troca(cv, 'acordada', lambda _: True)
    troca(cv, 'calculo', lambda *_: caso.get('conta', ''))
    troca(turno.perguntar, 'ocupada', lambda _: '')
    troca(turno.perguntar, 'procura', lambda *_: (caso.get('textos', []), ''))
    troca(turno.estudos, 'pesquisa', lambda *_: (caso.get('artigos', []), ''))
    troca(turno.estudos, 'como_web', lambda x: x)
    troca(turno.bases, 'pesquisa', lambda *_: caso.get('bases', []))
    troca(turno.internet, 'paginas', lambda enderecos, _: ['Página inteira.' for _ in enderecos])
    troca(turno.internet.ST, 'le', lambda: {'so_pode': False, 'pode': [], 'nao': []})
    troca(turno.wikioff, 'pronto', lambda: (bool(caso.get('wiki')), ''))
    troca(turno.wikioff, 'busca', wiki)
    troca(turno.videos, 'ids', lambda _: caso.get('videos', []))
    troca(turno.videos, 'acha', lambda _: ['achado'])
    troca(turno.videos, 'le', legenda)
    troca(turno.videos, 'encolhe', lambda fontes, _: fontes[0].update(texto='encolhido'))
    troca(turno.fundo, 'fundo', fundo)
    troca(turno.revisa, 'revisa', revisa)
    troca(turno.leitor, 'le', lambda _: (['tres gatos'], 'leitor'))
    troca(time, 'strftime', lambda *_: '26/12/2026')
    pede = {'ia': 'teste:1b', 'buscar': None, 'linhas': None, 'titulos': [], **caso['pede']}
    eventos = [copy.deepcopy(e) for e in turno.conversa(**pede)]
    return json.loads(json.dumps({'eventos': eventos, 'recebeu': ia.recebeu}))


@pytest.mark.parametrize('nome', list(CASOS))
def test_conversa(nome, monkeypatch):
    esperado = json.loads(ESPERADO.read_text('utf-8'))
    assert roda(CASOS[nome], monkeypatch.setattr) == esperado[nome]


def test_fala_do_programa_sem_colchetes(monkeypatch):
    r = roda(CASOS['programa com colchetes'], monkeypatch.setattr)
    assert ''.join(e.get('pedaco', '') for e in r['eventos']) == 'Fica em Opções. Clique ali.'


def test_avisa_quando_nao_ha_nada_nos_textos(monkeypatch):
    """Ja falhou: se os titulos nao serviam, a IA esquecia de dizer que nao achou."""
    r = roda(CASOS['meus textos, mas os titulos nao servem'], monkeypatch.setattr)
    ultima = r['recebeu'][-1][1][-1]['content']
    assert 'não achou nada sobre isso' in ultima


if __name__ == '__main__' and sys.argv[1:] == ['gravar']:
    data = {nome: roda(caso, setattr) for nome, caso in CASOS.items()}
    ESPERADO.write_text(json.dumps(data, ensure_ascii=False, indent=1), 'utf-8')
    for nome, r in data.items():
        print(f'{nome}:', [e.get('passo') or next(iter(e)) for e in r['eventos']])
