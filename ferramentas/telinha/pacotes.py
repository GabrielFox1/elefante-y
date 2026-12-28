"""Pacotes de uso: cada um muda o jeito da IA falar, os pedidos prontos e as ferramentas indicadas.

Um pacote é só um arquivo de texto (pacote.json). Ele nunca leva programa, endereço para abrir nem
ordem para baixar sozinho: por isso um pacote feito por um desconhecido não roda nada no PC.
Os prontos vêm em pacotes-prontos.json. Os outros a pessoa cria aqui ou acha no GitHub, nos
repositórios com a etiqueta "elefante-y-pacote", e lê tudo antes de colocar.

Ferramenta da comunidade (etiqueta "elefante-y-ferramenta") é outra coisa: é código e pode fazer mal.
Daqui o programa só mostra a lista e o endereço da página. Ele não baixa, não instala e não roda.
"""

import json
import math
import os
import re
import unicodedata
import urllib.error
import urllib.parse
from datetime import date
from pathlib import Path

import adicionar

RAIZ = Path(__file__).parents[2]
PRONTOS = Path(__file__).with_name('pacotes-prontos.json')
PASTA = RAIZ / 'bancos/pacotes'
ATIVO = PASTA / 'em-uso.txt'
PADRAO = 'dia-a-dia'
ETIQUETA = 'elefante-y-pacote'
ETIQUETA_FERRAMENTA = 'elefante-y-ferramenta'
API = os.environ.get('EY_PACOTES_API', 'https://api.github.com/')
CRU = os.environ.get('EY_PACOTES_CRU', 'https://raw.githubusercontent.com/')

MAIOR_ARQUIVO = 40_000
MAIOR_JEITO = 3_000
MAIS_PEDIDOS = 12
CAMPOS = {'nome', 'descricao', 'autor', 'jeito', 'pedidos', 'ferramentas', 'estudo', 'aba_estudar'}
AVISO_INTERNET = 'O GitHub não respondeu. Veja a internet e tente de novo.'


def texto(valor, campo, maior, obrigatorio=True):
    """Texto limpo e dentro do limite, sem letras de controle nem as que escondem o sentido."""
    if not isinstance(valor, str):
        raise ValueError(f'O pacote está errado: “{campo}” precisa ser um texto.')
    limpo = ''.join(c for c in valor if c == '\n' or unicodedata.category(c) not in ('Cc', 'Cf'))
    limpo = limpo.strip()
    if obrigatorio and not limpo:
        raise ValueError(f'Falta preencher “{campo}”.')
    if len(limpo) > maior:
        raise ValueError(f'“{campo}” passa do limite de {maior} letras.')
    return limpo


def confere(dados):
    """Devolve só os campos conhecidos, já limpos. Um campo a mais é recusado, não ignorado."""
    if not isinstance(dados, dict):
        raise ValueError('O pacote está errado: não é um pacote.json.')
    if estranhos := set(dados) - CAMPOS:
        raise ValueError(f'O pacote tem algo que eu não conheço: {", ".join(sorted(estranhos))}.')
    pedidos = dados.get('pedidos', [])
    ferramentas = dados.get('ferramentas', [])
    if not isinstance(pedidos, list) or len(pedidos) > MAIS_PEDIDOS:
        raise ValueError(f'O pacote pode ter até {MAIS_PEDIDOS} pedidos prontos.')
    if not all(isinstance(p, dict) and set(p) == {'nome', 'texto'} for p in pedidos):
        raise ValueError('Cada pedido pronto precisa de “nome” e “texto”.')
    apelido(str(dados.get('nome', '')))  # o nome precisa virar um nome de arquivo
    conhecidas = {f['id'] for f in adicionar.catalogo()}
    if not isinstance(ferramentas, list) or not all(f in conhecidas for f in ferramentas):
        raise ValueError('O pacote indica uma ferramenta que este programa não tem.')
    return {
        'nome': texto(dados.get('nome', ''), 'nome', 40),
        'descricao': texto(dados.get('descricao', ''), 'descrição', 300),
        'autor': texto(dados.get('autor', ''), 'autor', 60, obrigatorio=False),
        'jeito': texto(dados.get('jeito', ''), 'jeito de responder', MAIOR_JEITO, False),
        'pedidos': [
            {
                'nome': texto(p['nome'], 'nome do pedido', 60),
                'texto': texto(p['texto'], 'texto do pedido', 600) + ' ',
            }
            for p in pedidos
        ],
        'ferramentas': list(dict.fromkeys(ferramentas)),
        'estudo': dados.get('estudo') is True,
        'aba_estudar': dados.get('aba_estudar') is True,
    }


def apelido(nome):
    """O nome do arquivo: "Estudante de Direito" vira "estudante-de-direito"."""
    sem_acento = unicodedata.normalize('NFD', nome.lower()).encode('ascii', 'ignore').decode()
    curto = re.sub(r'[^a-z0-9]+', '-', sem_acento).strip('-')[:40]
    if not curto:
        raise ValueError('O nome do pacote precisa ter letras.')
    return curto


def prontos():
    return {apelido(p['nome']): p for p in json.loads(PRONTOS.read_text('utf-8'))}


def da_pessoa():
    """Os que ela criou ou colocou. Arquivo estragado não derruba os outros."""
    achados = {}
    for arquivo in sorted(PASTA.glob('*.json')):
        try:
            achados[arquivo.stem] = confere(json.loads(arquivo.read_text('utf-8')))
        except OSError, ValueError:
            continue
    return achados


def todos():
    """Se um pronto novo tem o nome de um que a pessoa já tinha, fica o dela."""
    dela = da_pessoa()
    return {**dela, **{i: p for i, p in prontos().items() if i not in dela}}


def em_uso():
    try:
        qual = ATIVO.read_text('utf-8').strip()
    except OSError:
        qual = PADRAO
    return qual if qual in todos() else PADRAO


def atual():
    """O pacote em uso: a IA recebe o 'jeito', e 'estudo' manda procurar em artigos e livros."""
    return {'jeito': '', 'estudo': False, **todos()[em_uso()]}


def lista():
    dela, atual = da_pessoa(), em_uso()
    return {
        'em_uso': atual,
        'pacotes': [
            dict(p, id=i, pronto=i not in dela, em_uso=i == atual) for i, p in todos().items()
        ],
    }


def usa(qual):
    if qual not in todos():
        raise ValueError('Não achei esse pacote.')
    PASTA.mkdir(parents=True, exist_ok=True)
    ATIVO.write_text(qual, 'utf-8')


def guarda(dados, no_lugar_de=''):
    """Cria ou muda um pacote da pessoa. Nunca troca um pronto nem outro com o mesmo nome."""
    limpo = confere(dados)
    qual = apelido(limpo['nome'])
    if qual in prontos() and qual not in da_pessoa():
        raise ValueError('Já existe um pacote de fábrica com esse nome. Escolha outro.')
    if qual != no_lugar_de and (PASTA / f'{qual}.json').exists():
        raise ValueError('Você já tem um pacote com esse nome.')
    PASTA.mkdir(parents=True, exist_ok=True)
    novo = PASTA / f'{qual}.novo'
    novo.write_text(json.dumps(limpo, ensure_ascii=False, indent=2), 'utf-8')
    novo.replace(PASTA / f'{qual}.json')
    if no_lugar_de != qual and no_lugar_de in da_pessoa():
        (PASTA / f'{no_lugar_de}.json').unlink()  # mudou de nome
    return qual


def tira(qual):
    if qual not in da_pessoa():
        raise ValueError('Só dá para tirar pacotes que você criou ou colocou.')
    (PASTA / f'{qual}.json').unlink()


# ---------- a comunidade, no GitHub ----------


def pega(endereco, maior=2_000_000):
    try:
        with adicionar.abre(endereco) as r:
            corpo = r.read(maior + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ValueError('Esse repositório não tem um pacote.json.') from e
        if e.code in (403, 429):
            raise ValueError('O GitHub pediu uma pausa. Tente daqui a um minuto.') from e
        raise ValueError(AVISO_INTERNET) from e
    except OSError as e:
        raise ValueError(AVISO_INTERNET) from e
    if len(corpo) > maior:
        raise ValueError('O pacote é grande demais.')
    try:
        return json.loads(corpo)
    except ValueError as e:
        raise ValueError('O pacote.json desse repositório está com defeito.') from e


def repositorio(nome):
    if not re.fullmatch(r'[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}', nome) or '..' in nome:
        raise ValueError('Escreva o repositório como “dono/nome”.')
    return nome


def procura(palavras='', etiqueta=ETIQUETA):
    """Repositórios com a etiqueta, os recomendados primeiro. Só as palavras digitadas saem do PC."""
    palavras = re.sub(r'[^\w -]', ' ', palavras).strip()[:80]
    busca = urllib.parse.quote(f'{palavras} topic:{etiqueta}'.strip())
    achados = pega(f'{API}search/repositories?q={busca}&sort=stars&per_page=100')
    vivos = [r for r in achados.get('items', []) if not r.get('archived')]
    return recomenda([resumo(r) for r in vivos], todos()[em_uso()])[:30]


def procura_ferramentas(palavras=''):
    """Só a lista e o endereço da página: nada é baixado nem roda."""
    achados = procura(palavras, ETIQUETA_FERRAMENTA)
    return [dict(x, pagina=f'https://github.com/{repositorio(x["repo"])}') for x in achados]


def resumo(r):
    licenca = str((r.get('license') or {}).get('spdx_id') or '')
    return {
        'repo': r['full_name'],
        'autor': r['full_name'].split('/')[0],
        'descricao': str(r.get('description') or '')[:200],
        'licenca': '' if licenca == 'NOASSERTION' else licenca[:40],
        'estrelas': int(r.get('stargazers_count') or 0),
        'mudou': str(r.get('pushed_at') or '')[:10],
        'assuntos': [str(a)[:50] for a in r.get('topics') or []],
    }


# ---------- recomendar sem espiar ninguém ----------

SEM_ASSUNTO = {'pequeno', 'pequena', 'minha', 'para', 'meus', 'minhas', 'pacote', 'elefante'}


def comecos(frase):
    """O começo das palavras, sem acento: "estudante", "estudar" e "estudo" viram "estud"."""
    simples = unicodedata.normalize('NFD', frase.lower()).encode('ascii', 'ignore').decode()
    return {p[:5] for p in re.findall(r'[a-z0-9]{4,}', simples) if p not in SEM_ASSUNTO}


def recomenda(achados, pacote, hoje=None):
    """Põe em ordem por estrelas, data e o que combina com o pacote em uso.

    A conta é feita aqui no PC, com o que o GitHub mostra para todo mundo. O pacote em uso não é
    enviado, e o programa não conta quem baixou o quê.
    """
    hoje = hoje or date.today()
    procurados = comecos(pacote['nome'] + (' estudar' if pacote.get('aba_estudar') else ''))

    def nota(x):
        combina = bool(procurados & comecos(' '.join([x['repo'], x['descricao'], *x['assuntos']])))
        try:
            dias = (hoje - date.fromisoformat(x['mudou'])).days
        except ValueError:
            dias = 9999
        recente = 2 if dias <= 90 else 1 if dias <= 365 else 0
        motivos = [f'combina com {pacote["nome"]}'] if combina else []
        motivos += ['mudou há pouco tempo'] if recente == 2 and (combina or x['estrelas']) else []
        x['porque'] = ' e '.join(motivos)
        # logaritmo: a diferença de 0 para 10 estrelas pesa mais que a de 1.000 para 1.010
        return math.log2(1 + x['estrelas']) + recente + 4 * combina

    return sorted(achados, key=nota, reverse=True)


def espia(repo):
    """O pacote inteiro, para a pessoa ler antes, preso à versão exata que ela viu."""
    repo = repositorio(repo)
    versao = str(pega(f'{API}repos/{repo}/commits/HEAD').get('sha', ''))
    if not re.fullmatch(r'[0-9a-f]{40}', versao):
        raise ValueError(AVISO_INTERNET)
    return {
        'repo': repo,
        'versao': versao,
        'pacote': confere(pega(f'{CRU}{repo}/{versao}/pacote.json', MAIOR_ARQUIVO)),
    }


def poe(repo, versao):
    """Coloca exatamente a versão que a pessoa leu."""
    repo = repositorio(repo)
    if not re.fullmatch(r'[0-9a-f]{40}', versao):
        raise ValueError('Abra o pacote e leia antes de colocar.')
    pacote = confere(pega(f'{CRU}{repo}/{versao}/pacote.json', MAIOR_ARQUIVO))
    return guarda(dict(pacote, autor=repo[:60]))
