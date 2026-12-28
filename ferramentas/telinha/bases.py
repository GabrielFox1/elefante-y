"""Bancos de dados publicos que a pessoa liga em "Adicionar ferramentas". Sem chave, sem cadastro, so biblioteca padrao.
Cada base olha a pergunta e so consulta se tiver a ver. Sai do PC apenas o que foi pesquisado.
O texto que chega e dado para virar trecho de fonte, nunca instrucao."""

import datetime as DT
import html
import json
import re
import ssl
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

try:
    import sites as ST  # listas de sites da pessoa valem aqui tambem
except ImportError:
    ST = None
PRAZO = 8


def B(id, nome, diz, site, licenca, exemplo):
    return dict(id=id, nome=nome, diz=diz, site=site, licenca=licenca, exemplo=exemplo)


BASES = [
    B(
        'bcb',
        'Banco Central',
        'Dólar, euro, Selic, inflação, salário mínimo e previsões do mercado.',
        'https://dadosabertos.bcb.gov.br',
        'ODbL (dados abertos)',
        'quanto está o dólar e a selic?',
    ),
    B(
        'ibge',
        'IBGE',
        'População de cidades e estados, inflação e notícias com números do Brasil.',
        'https://servicodados.ibge.gov.br/api/docs/',
        'dados públicos; licença da API não confirmada',
        'qual a população de Campinas?',
    ),
    B(
        'leis',
        'Projetos de lei (Câmara e Senado)',
        'Projetos em discussão no Congresso, com data e resumo.',
        'https://dadosabertos.camara.leg.br',
        'dados abertos de uso livre',
        'tem projeto de lei sobre microempreendedor?',
    ),
    B(
        'brasilapi',
        'BrasilAPI',
        'Consulta CNPJ, CEP, feriados e código de bancos.',
        'https://brasilapi.com.br',
        'programa MIT; uso só no volume de uma pessoa',
        'quais os feriados de 2027?',
    ),
    B(
        'wikcionario',
        'Wikcionário',
        'Dicionário livre: o que uma palavra quer dizer.',
        'https://pt.wiktionary.org',
        'CC BY-SA 4.0',
        'o que significa saudade?',
    ),
    B(
        'wikilivros',
        'Wikilivros',
        'Livros e apostilas livres para estudar.',
        'https://pt.wikibooks.org',
        'CC BY-SA 4.0',
        'me explique fotossíntese para a prova de biologia',
    ),
    B(
        'bancomundial',
        'Banco Mundial',
        'Compara países: PIB, população, inflação e desemprego.',
        'https://data.worldbank.org',
        'CC BY 4.0',
        'compare o PIB do Brasil e da Argentina',
    ),
]


# ---------- ajudas ----------
def limpa(s):
    return ''.join(
        c for c in unicodedata.normalize('NFD', str(s).lower()) if not unicodedata.combining(c)
    )


def frase(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ', str(s or ''))).split())


def acha(padrao, q):
    return re.search(padrao, limpa(q))


VAZIAS = set(
    '''
        a o e as os um uma de da do das dos em no na nos nas para por com sem sobre que qual
        quais quanto quantos como quando onde esta estao tem ha ser sao foi me eu meu minha
        explique explica explicar significa significado quer dizer palavra projeto projetos lei
        leis camara senado deputado deputados senador congresso tramitacao prova estudar
        aprender biologia fisica quimica historia geografia matematica existe algum alguma
        apostila apostilas livro livros materia conteudo resumo sobre ensine ensinar
'''.split()
)


def termos(texto, n=4):
    return [w for w in re.findall(r'[^\W_]{3,}', str(texto).lower()) if limpa(w) not in VAZIAS][:n]


def br(n, casas=2):
    return f'{float(n):,.{casas}f}'.translate(str.maketrans(',.', '.,'))


def dia(s):
    s = str(s)[:10]
    return f'{s[8:]}/{s[5:7]}/{s[:4]}' if re.fullmatch(r'\d{4}-\d\d-\d\d', s) else s


def item(titulo, url, texto):
    return dict(titulo=frase(titulo)[:200], url=url, texto=frase(texto)[:2000])


_CTX = []


def contexto_raiz():
    """Plano B do Windows: um certificado vencido guardado no PC faz o Python recusar site bom. Confia so nas raizes do sistema, sem desligar a conferencia."""
    if not _CTX:
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        for d, tipo, _ in (
            ssl.enum_certificates('ROOT') if hasattr(ssl, 'enum_certificates') else []
        ):
            if tipo == 'x509_asn':
                try:
                    c.load_verify_locations(cadata=d)
                except ssl.SSLError:
                    pass
        _CTX.append(c)
    return _CTX[0]


def baixa(url, **p):
    """GET que devolve JSON. Limite de 4 MB."""
    if p:
        url += ('&' if '?' in url else '?') + urllib.parse.urlencode(p)
    r = urllib.request.Request(
        url, headers={'User-Agent': 'ElefanteY/1.0', 'Accept': 'application/json'}
    )
    try:
        a = urllib.request.urlopen(r, timeout=6)
    except urllib.error.URLError as e:
        if not isinstance(e.reason, ssl.SSLCertVerificationError):
            raise
        a = urllib.request.urlopen(r, timeout=6, context=contexto_raiz())
    with a:
        b = a.read(4_000_000)
        if a.headers.get('Content-Encoding') == 'gzip' or b[:2] == b'\x1f\x8b':
            import gzip

            b = gzip.decompress(b)
    return json.loads(b)


def junta(*fs):
    """Roda as partes de uma base; uma parte que falha nao apaga as outras."""
    o = []
    for f in fs:
        try:
            o += f()
        except Exception:
            pass
    return o


# ---------- Banco Central ----------
def sgs(serie, dias=0):
    u = f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados'
    if not dias:
        return baixa(u + '/ultimos/1', formato='json')[-1]
    h = DT.date.today()  # a serie da meta Selic vai ate datas futuras: corta em hoje
    return baixa(
        u,
        formato='json',
        dataInicial=f'{h - DT.timedelta(dias):%d/%m/%Y}',
        dataFinal=f'{h:%d/%m/%Y}',
    )[-1]


def bcb(q, t):
    cot = 'https://www.bcb.gov.br/estabilidadefinanceira/historicocotacoes'

    def dolar():
        h = DT.date.today()
        u = "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoDolarPeriodo(dataInicial=@i,dataFinalCotacao=@f)"
        v = baixa(
            f"{u}?@i='{h - DT.timedelta(12):%m-%d-%Y}'&@f='{h:%m-%d-%Y}'&$top=1&$orderby=dataHoraCotacao%20desc&$format=json"
        )['value'][0]
        d = dia(v['dataHoraCotacao'])
        return [
            item(
                f'Dólar (PTAX) em {d}',
                cot,
                f"Banco Central, cotação oficial PTAX do dólar em {d} (a mais recente): compra R$ {br(v['cotacaoCompra'], 4)}, venda R$ {br(v['cotacaoVenda'], 4)}.",
            )
        ]

    def euro():
        v = sgs(21619, 15)
        return [
            item(
                f"Euro em {v['data']}",
                cot + '?moeda=euro',
                f"Banco Central (série 21619): euro, venda R$ {br(v['valor'], 4)} em {v['data']}, o valor mais recente.",
            )
        ]

    def selic():
        v = sgs(432, 15)
        return [
            item(
                f"Taxa Selic: {br(v['valor'])}% ao ano",
                'https://www.bcb.gov.br/controleinflacao/historicotaxasjuros',
                f"Banco Central (série 432): a meta da taxa Selic é {br(v['valor'])}% ao ano em {v['data']}.",
            )
        ]

    def ipca():
        m, a = sgs(433), sgs(13522)
        return [
            item(
                f"Inflação (IPCA): {br(a['valor'])}% em 12 meses",
                'https://www.bcb.gov.br/controleinflacao',
                f"Banco Central (séries 433 e 13522): IPCA do mês {m['data'][3:]}: {br(m['valor'])}%. Acumulado em 12 meses até {a['data'][3:]}: {br(a['valor'])}%.",
            )
        ]

    def minimo():
        v = sgs(1619)
        return [
            item(
                f"Salário mínimo: R$ {br(v['valor'])}",
                'https://www3.bcb.gov.br/sgspub/',
                f"Banco Central (série 1619): salário mínimo de R$ {br(v['valor'])}, referência {v['data'][3:]}.",
            )
        ]

    def focus(nome):
        def f():
            ano = DT.date.today().year
            o = []
            for a in (ano, ano + 1):
                flt = urllib.parse.quote(
                    f"Indicador eq '{nome}' and DataReferencia eq '{a}' and baseCalculo eq 0"
                )
                v = baixa(
                    f'https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$top=1&$filter={flt}&$orderby=Data%20desc&$format=json'
                )['value']
                if v:
                    o.append(f"para {a}: {br(v[0]['Mediana'])} (pesquisa de {dia(v[0]['Data'])})")
            un = 'R$ por dólar' if nome == 'Câmbio' else '% ao ano'
            return (
                [
                    item(
                        f'Previsão do mercado (Focus): {nome}',
                        'https://www.bcb.gov.br/publicacoes/focus?indicador='
                        + urllib.parse.quote(nome),
                        f"Previsão, não é valor realizado. Mediana do mercado para {nome} ({un}), Boletim Focus: {'; '.join(o)}.",
                    )
                ]
                if o
                else []
            )

        return f

    d, s, i = (
        acha(r'\bdolar|taxa de cambio', q),
        acha(r'\bselic\b', q),
        acha(r'\binflacao\b|\bipca\b', q),
    )
    s = s or (acha(r'\bjuros\b', q) and not acha(r'compost|simples|calcul', q))
    f = []
    if acha(r'previs|expectativ|projec|\bfocus\b', q):
        f += [focus(n) for n, ok in (('Câmbio', d), ('Selic', s), ('IPCA', i)) if ok]
    if d:
        f.append(dolar)
    if acha(r'\beuro\b', q):
        f.append(euro)
    if s:
        f.append(selic)
    if i and (not paises(q) or acha(r'brasil', q)):
        f.append(ipca)
    if acha(r'salario minimo', q):
        f.append(minimo)
    return junta(*f)


# ---------- IBGE ----------
_MUN = []
ESTADOS = {
    'acre': 12,
    'alagoas': 27,
    'amapa': 16,
    'amazonas': 13,
    'bahia': 29,
    'ceara': 23,
    'distrito federal': 53,
    'espirito santo': 32,
    'goias': 52,
    'maranhao': 21,
    'mato grosso': 51,
    'mato grosso do sul': 50,
    'minas gerais': 31,
    'para': 15,
    'paraiba': 25,
    'parana': 41,
    'pernambuco': 26,
    'piaui': 22,
    'rio de janeiro': 33,
    'rio grande do norte': 24,
    'rio grande do sul': 43,
    'rondonia': 11,
    'roraima': 14,
    'santa catarina': 42,
    'sao paulo': 35,
    'sergipe': 28,
    'tocantins': 17,
}


def municipios(q):
    """Cidades citadas na pergunta (fica o nome mais comprido)."""
    if not _MUN:
        _MUN.extend(
            baixa('https://servicodados.ibge.gov.br/api/v1/localidades/municipios?view=nivelado')
        )
    s = ' ' + ' '.join(re.findall(r'\w+', limpa(q))) + ' '
    a = [(limpa(m['municipio-nome']), m) for m in _MUN]
    a = [(n, m) for n, m in a if f' {n} ' in s]
    if not a:
        return []
    n = max(len(n) for n, _ in a)
    a = [m for k, m in a if len(k) == n]
    uf = [
        m
        for m in a
        if re.search(rf" (em|de|do|da)?\s*{m['UF-sigla'].lower()} $| {limpa(m['UF-nome'])} ", s)
    ]
    return (uf or a)[:3]


def populacao(nivel, rotulo):
    j = baixa(
        f'https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/-1/variaveis/9324?localidades={nivel}'
    )
    s = j[0]['resultados'][0]['series'][0]
    ano, v = list(s['serie'].items())[-1]
    nome = rotulo or ('estado: ' if nivel[1] == '3' else '') + s['localidade']['nome']
    return item(
        f'População - {nome} ({ano})',
        f"https://sidra.ibge.gov.br/tabela/6579#/n{nivel[1]}/{s['localidade']['id'] if nivel[1] != '1' else 'all'}",
        f'IBGE, estimativa de população ({nome}) em {ano}: {br(v, 0)} habitantes.',
    )


def ibge(q, t):
    def pessoas():
        if not acha(r'populacao|habitantes', q):
            return []
        s = limpa(q)
        uf = [(n, c) for n, c in ESTADOS.items() if re.search(rf'\b{n}\b', s) and n != 'para']
        uf.sort(key=lambda x: -len(x[0]))
        if acha(r'estado d[eoa] para\b', q):
            uf = [('para', 15)]
        M = [] if acha(r'\bestado\b', q) else municipios(q)
        if M and not (uf and len(uf[0][0]) > len(limpa(M[0]['municipio-nome']))):
            return [populacao(f"N6[{m['municipio-id']}]", None) for m in M]
        if uf:
            return [populacao(f'N3[{uf[0][1]}]', None)]
        if paises(q) or acha(r'mundo|mundial', q):
            return []
        return [populacao('N1[all]', 'Brasil')] if acha(r'brasil|ibge', q) else []

    def cidade():
        if not acha(r'municipio|que estado|que regiao|onde fica a cidade', q):
            return []
        return [
            item(
                f"{m['municipio-nome']} ({m['UF-sigla']})",
                f"https://cidades.ibge.gov.br/brasil/{m['UF-sigla'].lower()}/"
                + '-'.join(re.findall(r'\w+', limpa(m['municipio-nome'])))
                + '/panorama',
                f"IBGE: {m['municipio-nome']} é um município de {m['UF-nome']} ({m['UF-sigla']}), região {m['regiao-nome']}, região imediata de {m['regiao-imediata-nome']}. Código IBGE {m['municipio-id']}.",
            )
            for m in municipios(q)
        ]

    def ipca():
        if not acha(r'\binflacao\b|\bipca\b', q) or paises(q):
            return []
        j = baixa(
            'https://servicodados.ibge.gov.br/api/v3/agregados/1737/periodos/-1/variaveis/63%7C2265?localidades=N1[all]'
        )
        (m, a), (_, b) = [list(x['resultados'][0]['series'][0]['serie'].items())[-1] for x in j]
        return [
            item(
                f'IPCA de {m[4:]}/{m[:4]} (IBGE)',
                'https://sidra.ibge.gov.br/tabela/1737',
                f'IBGE (tabela 1737): inflação oficial (IPCA) de {m[4:]}/{m[:4]}: {br(a)}% no mês e {br(b)}% em 12 meses.',
            )
        ]

    def noticias():
        k = acha(r'inflacao|ipca|desemprego|desocupacao|\bpib\b|censo|safra|populacao', q)
        if not k or paises(q) or acha(r'populacao|habitantes', q):
            return []
        k = {'inflacao': 'inflação', 'desocupacao': 'desocupação', 'populacao': 'população'}.get(
            k[0], k[0]
        )
        L = baixa('https://servicodados.ibge.gov.br/api/v3/noticias/', busca=k, qtd=2)['items']
        return [
            item(
                x['titulo'],
                x['link'].replace('http://', 'https://'),
                f"Notícia do IBGE de {x['data_publicacao'][:10]}: {x['titulo']}. {x['introducao']}",
            )
            for x in L
        ]

    return junta(pessoas, cidade, ipca, noticias)


# ---------- Camara e Senado ----------
def leis(q, t):
    if not acha(
        r'\bleis?\b|projeto de lei|\bplp?\b|\bpec\b|\bsenad|deputad|congresso|medida provisoria|legisla|camara dos',
        q,
    ):
        return []
    k = termos(t, 3)
    if not k:
        return []
    aviso = 'Atenção: é uma proposta em discussão ou já arquivada ou aprovada; só o texto não prova que virou lei. '

    def camara():
        L = baixa(
            'https://dadosabertos.camara.leg.br/api/v2/proposicoes',
            keywords=' '.join(k),
            siglaTipo='PL,PLP,PEC,MPV',
            itens=2,
            ordem='DESC',
            ordenarPor='id',
        )['dados']
        return [
            item(
                f"{x['siglaTipo']} {x['numero']}/{x['ano']} (Câmara)",
                f"https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao={x['id']}",
                f"{aviso}{x['siglaTipo']} {x['numero']}/{x['ano']}, apresentado na Câmara em {dia(x.get('dataApresentacao'))}. Ementa: {x['ementa']}",
            )
            for x in L
        ]

    def senado():
        L = baixa('https://legis.senado.leg.br/dadosabertos/processo', termo=' '.join(k))
        L = sorted(L, key=lambda x: x.get('dataApresentacao') or '', reverse=True)[:2]
        return [
            item(
                f"{x['identificacao']} (Senado)",
                f"https://www25.senado.leg.br/web/atividade/materias/-/materia/{x['codigoMateria']}",
                f"{aviso}{x['identificacao']}, apresentado em {dia(x.get('dataApresentacao'))} por {x.get('autoria')}. Situação em {dia(x.get('dataSituacaoAtual'))}: {x.get('situacaoAtual') or 'não informada'}. Ementa: {x['ementa']}",
            )
            for x in L
        ]

    a, b = junta(camara), junta(senado)
    return [x for par in zip(a, b) for x in par] + a[len(b) :] + b[len(a) :]


# ---------- BrasilAPI ----------
API = 'https://brasilapi.com.br/api/'


def brasilapi(q, t):
    """Uma consulta por pergunta: os termos do servico proibem varredura em massa."""

    def cnpj():
        m = re.search(r'(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)', q)
        if not m:
            return []
        n = re.sub(r'\D', '', m[0])
        x = baixa(API + 'cnpj/v1/' + n)
        nome = re.sub(r'\d{11}', '', x.get('razao_social') or '')  # razao de MEI traz o CPF junto
        # socios, telefone e e-mail ficam de fora de proposito
        return [
            item(
                f'CNPJ {m[0]}: {nome}',
                API + 'cnpj/v1/' + n,
                f"Cadastro da Receita Federal via BrasilAPI, consultado em {DT.date.today():%d/%m/%Y}. Razão social: {nome}. Nome fantasia: {x.get('nome_fantasia') or 'não informado'}. Situação: {x.get('descricao_situacao_cadastral')} desde {dia(x.get('data_situacao_cadastral'))}. Início: {dia(x.get('data_inicio_atividade'))}. Atividade principal: {x.get('cnae_fiscal_descricao')}. Porte: {x.get('porte')}. Cidade: {x.get('municipio')}/{x.get('uf')}.",
            )
        ]

    def cep():
        m = re.search(r'(?<![\d.])\d{5}-\d{3}(?!\d)', q) or (
            acha(r'\bcep\b', q) and re.search(r'(?<![\d./])\d{8}(?![\d./])', q)
        )
        if not m:
            return []
        n = m[0].replace('-', '')
        x = baixa(API + 'cep/v2/' + n)
        return [
            item(
                f'CEP {n[:5]}-{n[5:]}',
                API + 'cep/v2/' + n,
                f"BrasilAPI: o CEP {n[:5]}-{n[5:]} é {x.get('street') or 'rua não informada'}, bairro {x.get('neighborhood') or 'não informado'}, {x.get('city')}/{x.get('state')}. Consultado em {DT.date.today():%d/%m/%Y}.",
            )
        ]

    def feriados():
        if not acha(r'feriado', q):
            return []
        h = DT.date.today()
        a = re.search(r'\b(19|20)\d\d\b', q)
        anos = [int(a[0])] if a else [h.year, h.year + 1]
        L = [x for ano in anos for x in baixa(API + f'feriados/v1/{ano}')]
        if not a:
            L = [x for x in L if x['date'] >= h.isoformat()][:14]
        titulo = (
            f'Feriados nacionais de {a[0]}'
            if a
            else f'Próximos feriados nacionais (a partir de {h:%d/%m/%Y})'
        )
        return [
            item(
                titulo,
                API + f'feriados/v1/{anos[0]}',
                titulo
                + ' (BrasilAPI; não inclui feriado estadual nem municipal): '
                + '; '.join(f"{dia(x['date'])} {x['name']} ({x.get('weekday', '')})" for x in L)
                + '.',
            )
        ]

    def banco():
        m = acha(r'banco (?:de )?(?:numero|codigo|n\.?) ?(\d{1,3})\b|codigo (\d{1,3}) .*banco', q)
        nome = acha(r'codigo do (banco [\w ]{2,30})', q)
        if m:
            L = [baixa(API + f'banks/v1/{int(m[1] or m[2])}')]
        elif nome:
            T = [
                (x, limpa(f"{x['name']} | {x['fullName']}"))
                for x in baixa(API + 'banks/v1')
                if x.get('code') is not None
            ]
            inteiro = nome[1].strip()
            resto = re.sub(
                r'^banco (d[oa] )?', '', inteiro
            )  # "banco do brasil" inteiro; senao "itau"
            L = (
                [x for x, n in T if inteiro in n]
                or [x for x, n in T if re.search(rf"\b{re.escape(resto)}\b", n)]
            )[:3]
        else:
            return []
        return [
            item(
                f"Banco {x['code']}: {x['name']}",
                API + f"banks/v1/{x['code']}",
                f"BrasilAPI (lista do Banco Central), consultada em {DT.date.today():%d/%m/%Y}: código {x['code']:03d} é {x['fullName']}.",
            )
            for x in L
        ]

    return junta(cnpj, cep, feriados, banco)


# ---------- Wikcionario e Wikilivros ----------
def wiki(site, **p):
    return (
        baixa(
            f'https://{site}.org/w/api.php',
            action='query',
            format='json',
            prop='extracts|info',
            inprop='url',
            explaintext=1,
            **p,
        )
        .get('query', {})
        .get('pages', {})
    )


def wikcionario(q, t):
    m = re.search(r'["“‘\']([^\W\d_][\w-]{1,30})["”’\']', q)
    if not acha(
        r'significa|quer dizer|definicao|sinonimo|antonimo|etimologia|plural d|como se escreve|dicionario',
        q,
    ):
        return []
    if not m:
        m = re.search(
            r'(?:significa(?:do)?|quer dizer|defini[cç][aã]o|sin[oô]nimos?|ant[oô]nimos?|etimologia|plural|como se escreve|dicion[aá]rio)(?: (?:d[aeo]|a|o))?(?: palavra)? ([\w-]{2,30})',
            q,
            re.I,
        ) or re.search(r'palavra ([\w-]{2,30})', q, re.I)
    if not m:
        return []
    for x in wiki('pt.wiktionary', titles=m[1].lower(), redirects=1).values():
        e = x.get('extract', '')
        s = re.search(r'(?ms)^= *Português *=\s*$(.*?)(?=^= [^=]|\Z)', e)
        if s:
            return [
                item(
                    f"{x['title']} (Wikcionário)",
                    x['fullurl'],
                    f"Verbete '{x['title']}' no Wikcionário, consultado em {DT.date.today():%d/%m/%Y}: "
                    + re.sub(r'=+', '', s[1]),
                )
            ]
    return []


ESTUDO = r'matematica|fisica|quimica|biologia|historia|geografia|gramatica|redacao|ingles|espanhol|programacao|python|filosofia|sociologia|apostila|vestibular|\benem\b|fotossintese|equacao|fracao|fracoes|geometria|algebra|celula|atomo|verbo|crase|revolucao'


def wikilivros(q, t):
    if not acha(ESTUDO, q):
        return []
    k = termos(t) or termos(q)
    if not k:
        return []
    o = []
    for n in (len(k), 1):  # tudo junto; se nada, o termo mais comprido
        busca = ' '.join(k) if n > 1 else max(k, key=len)
        P = wiki(
            'pt.wikibooks', generator='search', gsrsearch=busca, gsrlimit=4, exintro=1, exlimit=4
        )
        for x in sorted(P.values(), key=lambda x: x['index']):
            e = x.get('extract', '')
            alvo = limpa(x['title'] + ' ' + e)
            if len(e) > 150 and any(limpa(w)[: 4 if len(w) < 9 else 6] in alvo for w in k):
                o.append(
                    item(
                        f"{x['title']} (Wikilivros)",
                        x['fullurl'],
                        f"Wikilivros, página alterada em {dia(x.get('touched', ''))}: {e}",
                    )
                )
        if o:
            break
    return o[:2]


# ---------- Banco Mundial ----------
PAISES = {
    'brasil': 'BR',
    'argentina': 'AR',
    'estados unidos': 'US',
    'eua': 'US',
    'china': 'CN',
    'india': 'IN',
    'japao': 'JP',
    'alemanha': 'DE',
    'franca': 'FR',
    'italia': 'IT',
    'espanha': 'ES',
    'portugal': 'PT',
    'reino unido': 'GB',
    'inglaterra': 'GB',
    'russia': 'RU',
    'canada': 'CA',
    'mexico': 'MX',
    'chile': 'CL',
    'uruguai': 'UY',
    'paraguai': 'PY',
    'bolivia': 'BO',
    'peru': 'PE',
    'colombia': 'CO',
    'venezuela': 'VE',
    'africa do sul': 'ZA',
    'angola': 'AO',
    'mocambique': 'MZ',
    'coreia do sul': 'KR',
    'australia': 'AU',
}


def paises(q):
    """Paises de fora citados na pergunta."""
    s = limpa(q)
    return [c for n, c in PAISES.items() if c != 'BR' and re.search(rf'\b{n}\b', s)]


INDICADORES = [
    (r'pib per capita|renda per capita', 'NY.GDP.PCAP.CD', 'PIB por pessoa', 'US$'),
    (r'\bpib\b(?! per)', 'NY.GDP.MKTP.CD', 'PIB', 'US$'),
    (r'populacao|habitantes', 'SP.POP.TOTL', 'População', 'pessoas'),
    (r'inflacao', 'FP.CPI.TOTL.ZG', 'Inflação anual', '%'),
    (r'desemprego', 'SL.UEM.TOTL.ZS', 'Desemprego', '%'),
    (r'internet', 'IT.NET.USER.ZS', 'Pessoas que usam internet', '%'),
    (r'alfabetiza', 'SE.ADT.LITR.ZS', 'Alfabetização de adultos', '%'),
]


def bancomundial(q, t):
    P = paises(q)
    if not P and not acha(r'mundo|mundial|outros paises', q):
        return []
    cod = ';'.join(
        dict.fromkeys(
            P[:4] + (['BR'] if acha(r'brasil|compar', q) else []) + ([] if P else ['WLD', 'BR'])
        )
    )

    def um(ind, nome, un):
        def f():
            L = (
                baixa(
                    f'https://api.worldbank.org/v2/country/{cod}/indicator/{ind}',
                    format='json',
                    mrnev=1,
                )[1]
                or []
            )
            v = '; '.join(
                f"{x['country']['value']}: {br(x['value'], 0 if un in ('US$', 'pessoas') else 1)} {un} ({x['date']})"
                for x in L
            )
            return (
                [
                    item(
                        f'{nome}: comparação entre países (Banco Mundial)',
                        f'https://data.worldbank.org/indicator/{ind}?locations='
                        + '-'.join(x['country']['id'] for x in L),
                        f'Banco Mundial, {nome}, ano mais recente de cada um: {v}.',
                    )
                ]
                if L
                else []
            )

        return f

    return junta(*[um(i, n, u) for p, i, n, u in INDICADORES if acha(p, q)][:2])


# ---------- consulta ----------
FAZ = dict(
    bcb=bcb,
    ibge=ibge,
    leis=leis,
    brasilapi=brasilapi,
    wikcionario=wikcionario,
    wikilivros=wikilivros,
    bancomundial=bancomundial,
)


def pesquisa(ids, pergunta, buscas, maximo=4):
    """Consulta as bases ligadas ao mesmo tempo; so entra o que chegou em 8 s. maximo = total, alternando as bases."""
    q = str(pergunta)[:500]
    t = str((buscas or [q])[0])[:200]
    ids = [i for i in dict.fromkeys(ids) if i in FAZ]
    R = {}

    def um(i):
        try:
            R[i] = FAZ[i](q, t)
        except Exception:
            pass

    F = [threading.Thread(target=um, args=(i,), daemon=True) for i in ids]
    fim = time.monotonic() + PRAZO
    for f in F:
        f.start()
    for f in F:
        f.join(max(0, fim - time.monotonic()))
    d = ST.le() if ST else None
    o = []
    v = set()
    P = dict(R)
    for k in range(20):
        for i in ids:
            if k < len(P.get(i, [])):
                x = P[i][k]
                if x['url'] not in v and (not ST or ST.permitido(x['url'], d)):
                    v.add(x['url'])
                    o.append(dict(x, base=i))
    return o[:maximo]


if __name__ == '__main__':
    import sys

    sys.stdout.reconfigure(encoding='utf-8')

    def roda(rotulo, ids, q):
        a = time.monotonic()
        o = pesquisa(ids, q, [q])
        print(f'\n## {rotulo} | "{q}" | {time.monotonic() - a:.2f}s | {len(o)} resultado(s)')
        for x in o:
            print(f"- [{x['base']}] {x['titulo']}\n  {x['url']}\n  {x['texto'][:200]}")
        return o

    for b in BASES:
        roda(b['id'], [b['id']], b['exemplo'])
    roda('sem relação (todas ligadas)', list(FAZ), 'receita de bolo')
