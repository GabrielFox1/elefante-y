"""De onde saem as questões e as aulas: os textos que a pessoa escolheu e a Wikipédia.

Cada trecho é {'texto', 'livro', 'onde', 'url', 'de'}: 'onde' é a página do PDF, 'url' é o link.
Com a internet ligada na tela, sai do PC só o tópico, a matéria e a resposta que está sendo
conferida. Nada do que a pessoa escreve ou marca.
"""

import json
import random
import re
import time
from functools import lru_cache

import acervo
import bases
import cerca
import estudar_confere as confere
import sites
import wikioff

LETRAS = 1500  # de cada trecho: cabem dois na memória curta da IA, com folga
MAIS_TEXTOS = 12
FIM_DO_ARTIGO = re.compile(
    r'\n=+ *(?:Ver também|Referências|Notas|Bibliografia|Ligações externas|Leitura)[^\n]*=+'
)

SITES = {
    'Geral': [
        ('pt.khanacademy.org', 'Khan Academy', 'aulas e exercícios de graça'),
        ('pt.wikibooks.org', 'Wikilivros', 'apostilas livres'),
        ('educapes.capes.gov.br', 'eduCAPES', 'material de aula das universidades'),
        ('brasilescola.uol.com.br', 'Brasil Escola', 'resumos de escola'),
    ],
    'matem|calcul|algebra|geometria|estatist': [
        ('obmep.org.br', 'OBMEP', 'provas de olimpíada com solução'),
        ('portaldaobmep.impa.br', 'Portal da OBMEP', 'aulas em vídeo e exercícios do IMPA'),
    ],
    'portug|gramat|redac|literat': [
        ('www.academia.org.br', 'Academia Brasileira de Letras', 'vocabulário oficial'),
        ('www.dominiopublico.gov.br', 'Domínio Público', 'livros para baixar'),
    ],
    'histor|filosof|sociolog': [
        ('bndigital.bn.gov.br', 'Biblioteca Nacional', 'documentos e jornais antigos'),
        ('gov.br/arquivonacional', 'Arquivo Nacional', 'documentos do Brasil'),
    ],
    'geograf|biomas': [
        ('educa.ibge.gov.br', 'IBGE Educa', 'mapas e números do Brasil'),
        ('embrapa.br', 'Embrapa', 'solo, clima e biomas'),
    ],
    'cienc|biolog|saude|medic|enferm': [
        ('fiocruz.br', 'Fiocruz', 'saúde e biologia'),
        ('embrapa.br', 'Embrapa', 'plantas, animais e solo'),
    ],
    'fisic|quimic|astronom': [
        ('jornal.usp.br/home-ciencias', 'Jornal da USP', 'ciência explicada pela universidade'),
        ('gov.br/observatorio', 'Observatório Nacional', 'astronomia e tempo'),
    ],
    'robot|program|comput|eletron|arduino': [
        ('docs.arduino.cc', 'Arduino', 'guias oficiais, em inglês'),
        ('docs.python.org', 'Python', 'manual oficial, em português'),
    ],
    'direito|lei|concurso': [('www.planalto.gov.br', 'Planalto', 'as leis como estão valendo')],
    'enem|vestibular': [('gov.br/inep', 'INEP', 'provas e gabaritos oficiais')],
}


def sites_do_assunto(nome):
    """Os sites bons para a matéria, do mais específico ao geral."""
    liso = bases.limpa(nome)
    achados = [s for padrao, lista in SITES.items() if re.search(padrao, liso) for s in lista]
    return [{'site': s, 'nome': n, 'tem': t} for s, n, t in [*achados, *SITES['Geral']]]


def de_fora(texto):
    """Tudo o que vai para a IA passa aqui: parágrafo que dá ordem à IA sai, do PDF ou de um site.

    Quem já tirou linhas antes de juntar deixa a marca, e o parágrafo inteiro cai: o resto de uma
    ordem partida em duas linhas ainda é ordem.
    """
    limpo = cerca.sem_ordens(texto).split('\n')
    return '\n'.join('' if cerca.TIRADA in linha else linha for linha in limpo)


# ---------- os textos da pessoa ----------


def tem_acervo():
    return acervo.VERSAO['modo'] != 'eremita'


def meus_textos():
    """Nome de cada texto guardado. O que a IA escreveu fica de fora: não serve de gabarito."""
    if not tem_acervo():
        return []
    return [
        nome
        for _, nome, coluna, _ in acervo.fichas()
        if coluna not in ('Pesquisas da IA', 'Estudos com a IA')
    ]


def dos_meus(escolhidos, assunto):
    """Dois trechos sobre o assunto, só dos textos escolhidos, com a página quando é PDF."""
    alvo = confere.palavras(assunto) or {bases.limpa(assunto)}
    achados, versao = [], acervo.BANCO.stat().st_mtime if acervo.BANCO.exists() else 0
    for n, nome, *_ in acervo.fichas():
        if nome in escolhidos:
            achados += [(nota, n, linha) for nota, linha in onde_fala(texto_liso(n, versao), alvo)]
    if not achados:
        return []
    melhor = max(nota for nota, *_ in achados)
    bons = [a for a in achados if a[0] == melhor]
    random.shuffle(bons)  # senão as questões sairiam sempre da mesma página
    return [recorte(n, linha) for _, n, linha in bons[:2]]


@lru_cache(MAIS_TEXTOS)
def texto_liso(numero, _versao):
    """As linhas sem acento. Procurar aqui é na hora; a busca do banco levaria segundos por texto."""
    return [bases.limpa(x) for x in acervo.linhas(numero, 1, 10**7)]


def onde_fala(linhas, alvo, altura=12):
    """(nota, linha) de cada parte que tem pelo menos metade delas."""
    alvo = {bases.limpa(p) for p in alvo}
    achados = []
    for i in range(0, len(linhas), altura):
        parte = ' '.join(linhas[i : i + altura])
        tem = [p for p in alvo if re.search(r'\b' + re.escape(p), parte)]
        if len(tem) * 2 >= len(alvo) and len(parte) > 40:
            primeira = next(k for k in range(altura) if any(p in linhas[i + k] for p in tem))
            vezes = min(3, sum(parte.count(p) for p in tem))  # citar de passagem não é explicar
            achados.append(((len(tem), vezes), i + primeira + 1))
    return achados


def recorte(numero, linha):
    """O texto em volta da linha, com o nome do livro e a página."""
    comeco = max(1, linha - 4)
    linhas = '\n'.join(x.strip() for x in acervo.linhas(numero, comeco, comeco + 60))
    # o PDF quebra a linha no meio da frase; juntar deixa a prova inteira
    texto = re.sub(r'(?<![.!?:;\n])\n(?=[^\n•*-])', ' ', cerca.sem_ordens(linhas))
    texto = de_fora(texto)[:LETRAS]
    nome = next((nome for n, nome, *_ in acervo.fichas() if n == numero), 'Seu texto')
    return {
        'texto': texto,
        'livro': nome,
        'onde': pagina(numero, linha),
        'url': '',
        'de': 'meu',
        'doc': numero,
        'linha': linha,
    }


def com_a_pagina(trecho, frase):
    """O recorte pode passar de uma página para outra: vale a página em que está a frase."""
    if 'doc' not in trecho:
        return trecho
    alvo = re.sub(r'\s+', ' ', frase)[:40]
    junto, comeco = '', max(1, trecho['linha'] - 4)
    for n, linha in enumerate(acervo.linhas(trecho['doc'], comeco, comeco + 60), comeco):
        junto = f'{junto} {linha.strip()}'
        if alvo in re.sub(r'\s+', ' ', junto):
            # a frase pode ter começado na linha de cima
            tamanho = len(re.sub(r'\s+', ' ', linha.strip()))
            inicio = n if tamanho >= len(alvo) or n == comeco else n - 1
            return dict(trecho, onde=pagina(trecho['doc'], inicio))
    return trecho


def pagina(numero, linha):
    """'página 12', ou '' quando o texto não veio de um PDF."""
    banco = acervo.Y.Banco(str(acervo.BANCO))
    try:
        onde = banco.origem(numero, linha)
    finally:
        banco.fecha()
    achada = re.search(r'pag\. (\S+?)(?: \(folha (\d+) do PDF\))?$', onde)
    if not achada:
        return ''
    return f'página {achada[1]}' + (f' (folha {achada[2]} do PDF)' if achada[2] else '')


def amostra(escolhidos, quantas=8):
    """Pedaços espalhados pelos textos, para a IA ver do que eles tratam."""
    fichas = [f for f in acervo.fichas() if f[1] in escolhidos][:MAIS_TEXTOS]
    pedacos = []
    for numero, nome, *_ in fichas:
        crus = map(cerca.sem_ordens, acervo.linhas(numero, 1, 10**7))
        linhas = [x for x in crus if len(x.strip()) > 20]
        cada = max(1, quantas // len(fichas))
        passo = max(1, len(linhas) // cada)
        pedacos += [
            de_fora(f'[{nome}] ' + ' '.join(linhas[i : i + 6])[:600])
            for i in range(0, len(linhas), passo)
        ][:cada]
    return pedacos[:quantas]


# ---------- Wikipédia ----------


ESQUEMA_ESCOLHE = {
    'type': 'object',
    'required': ['numero'],
    'properties': {'numero': {'type': 'integer'}},
}
PEDE_ESCOLHA = (
    'A pessoa estuda o TÓPICO dentro da MATÉRIA. Diga em "numero" qual artigo da lista explica '
    'esse tópico, no sentido que ele tem nessa matéria. Artigo sobre outra coisa parecida, outro '
    'país ou um caso particular não serve. Se nenhum serve, responda 0. Devolva JSON.'
)


@lru_cache(64)
def candidatos(site, assunto, materia, _dia):
    """{título: começo do texto} dos artigos que podem servir."""
    achados = {}
    for busca in dict.fromkeys((assunto, f'{assunto} {materia}'.strip())):
        paginas = bases.wiki(
            site, generator='search', gsrsearch=busca, gsrlimit=5, exlimit=5,
            exintro=1, exchars=160,
        )  # fmt: skip
        for p in sorted(paginas.values(), key=lambda p: p['index']):
            achados.setdefault(p['title'], p.get('extract', ''))
    return achados


@lru_cache(64)
def artigo(site, titulo, _dia):
    """(título, link, texto inteiro)"""
    pagina = next(iter(bases.wiki(site, titles=titulo, exlimit=1).values()))
    return pagina['title'], pagina['fullurl'], pagina.get('extract', '')


ESCOLHIDOS = {}  # (assunto, matéria) -> título: a escolha vale até fechar o programa


def raizes(texto):
    return {bases.limpa(p)[:5] for p in re.findall(r'\w{4,}', texto)}


def escolhe(achados, assunto, materia, pergunta):
    """O título igual ao assunto serve direto; senão, a IA escolhe na lista."""
    chave = (assunto, materia, tuple(achados))
    if chave not in ESCOLHIDOS:
        igual = [t for t in achados if raizes(t) == raizes(assunto)]
        ESCOLHIDOS[chave] = igual[0] if igual else pela_ia(achados, assunto, materia, pergunta)
    return ESCOLHIDOS[chave]


def pela_ia(achados, assunto, materia, pergunta):
    titulos = list(achados)[:9]
    lista = '\n'.join(
        f'{i}. {de_fora(t)}: {de_fora(achados[t][:160])}' for i, t in enumerate(titulos, 1)
    )
    mensagens = [
        {'role': 'system', 'content': PEDE_ESCOLHA},
        {'role': 'user', 'content': f'MATÉRIA: {materia}\nTÓPICO: {assunto}\n\n{lista}'},
    ]
    try:
        numero = json.loads(pergunta(mensagens, 40, ESQUEMA_ESCOLHE))['numero']
    except ValueError, KeyError, TypeError:
        return None
    return titulos[numero - 1] if isinstance(numero, int) and 0 < numero <= len(titulos) else None


def pedaco(texto, do_comeco=False):
    """Um trecho do artigo, cada vez de um lugar, para as questões não se repetirem."""
    paragrafos = [
        p.strip()
        for p in FIM_DO_ARTIGO.split(texto)[0].split('\n')
        if len(p) > 120 and '{\\' not in p  # fórmula em código só confunde
    ]
    if not paragrafos:
        return ''
    comeco = 0 if do_comeco else random.randrange(min(len(paragrafos), 30))
    return '\n'.join(paragrafos[comeco : comeco + 6])[:LETRAS]


def da_guardada(materia, assunto, pergunta, do_comeco):
    """A Wikipédia que a pessoa baixou: funciona sem internet."""
    if wikioff.pronto()[0]:
        try:
            itens = {x['titulo']: x for x in wikioff.busca(assunto, 4, 40_000)}
        except ValueError:
            itens = {}
        comecos = {titulo: x['texto'][:160] for titulo, x in itens.items()}
        titulo = escolhe(comecos, assunto, materia, pergunta) if itens else None
        if titulo and (texto := pedaco(itens[titulo]['texto'], do_comeco)):
            return [trecho_da_web(texto, titulo, itens[titulo]['url'], 'Wikipédia guardada')]
    return []


def da_internet(materia, assunto, pergunta, do_comeco):
    hoje = int(time.time() // 86400)
    for site, nome in (('pt.wikipedia', 'Wikipédia'), ('pt.wikibooks', 'Wikilivros')):
        try:
            achados = candidatos(site, assunto, materia, hoje)
            titulo = escolhe(achados, assunto, materia, pergunta) if achados else None
            achado = artigo(site, titulo, hoje) if titulo else None
        except OSError, KeyError, StopIteration, json.JSONDecodeError:
            continue
        if achado and sites.permitido(achado[1]) and (texto := pedaco(achado[2], do_comeco)):
            return [trecho_da_web(texto, achado[0], achado[1], nome)]
    return []


def trecho_da_web(texto, titulo, url, de):
    return {'texto': de_fora(texto), 'livro': titulo, 'onde': de, 'url': url, 'de': 'web'}


# ---------- achar a prova de uma resposta pronta ----------


def artigos_da_resposta(topico, certa, net):
    """[(título, link, texto inteiro)] dos artigos que mais falam da resposta."""
    busca = f'{certa[:80]} {topico}'
    if wikioff.pronto()[0]:
        try:
            achados = wikioff.busca(busca, 3, 60_000)
        except ValueError:
            achados = []
        if achados:
            return [(x['titulo'], x['url'], x['texto'], 'Wikipédia guardada') for x in achados]
    if not net:
        return []
    hoje = int(time.time() // 86400)
    titulos = {}
    try:
        for q in (busca, topico):
            titulos.update(dict.fromkeys(list(candidatos('pt.wikipedia', q, '', hoje))[:2]))
        achados = [artigo('pt.wikipedia', t, hoje) for t in titulos]
    except OSError, ValueError, KeyError, StopIteration:
        return []
    return [(*a, 'Wikipédia') for a in achados if sites.permitido(a[1])]


def onde_pode_estar(topico, enunciado, certa, net):
    """Os três parágrafos que mais têm as palavras da pergunta e da resposta."""
    da_certa, do_resto = confere.palavras(certa), confere.palavras(f'{enunciado} {topico}')
    notas = []
    for titulo, url, texto, de in artigos_da_resposta(topico, certa, net):
        for paragrafo in FIM_DO_ARTIGO.split(texto)[0].split('\n'):
            if len(paragrafo) < 60:
                continue
            tem = confere.palavras(f'{titulo} {paragrafo}')
            nota = 2 * len(da_certa & tem) / (len(da_certa) or 1)
            nota += len(do_resto & tem) / (len(do_resto) or 1)
            notas.append((nota, len(notas), trecho_da_web(paragrafo[:900], titulo, url, de)))
    return [t for *_, t in sorted(notas, key=lambda n: (-n[0], n[1]))[:3]]


# ---------- para quem cria questões e aulas ----------


def trechos(materia, topico, net, pergunta, do_comeco=False):
    """Os textos da pessoa, se ela pediu; senão, uma fonte aberta. Lista vazia: não há fonte."""
    if materia['meus']:
        return dos_meus(materia['meus'], topico)
    nome = materia['nome']
    guardada = da_guardada(nome, topico, pergunta, do_comeco)
    return guardada or (da_internet(nome, topico, pergunta, do_comeco) if net else [])


def credito(trecho):
    """Como a fonte aparece para a pessoa: 'Apostila de química, página 12'."""
    return ', '.join(p for p in (trecho['livro'], trecho['onde']) if p)
