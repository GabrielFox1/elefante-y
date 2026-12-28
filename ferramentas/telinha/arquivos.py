"""Cria arquivos (PDF, Word, Excel e outros) a partir do que a IA escreveu.

A IA só escreve texto em Markdown. Quem monta o arquivo é este programa: ela não gera código, não
escolhe a pasta e não vê o caminho. Tudo o que vem dela entra como texto, nunca como HTML nem conta.

Para um formato novo: uma função(documento) -> bytes e uma linha em FORMATOS.
"""

import csv
import ctypes
import html
import io
import os
import re
import subprocess
import tempfile
import time
import unicodedata
import uuid
import zipfile
from collections import namedtuple
from dataclasses import dataclass, field
from pathlib import Path

MAIOR_TEXTO = 500_000
MAIS_FONTES = 200
SEM_JANELA = 0x08000000
ESPERA_DO_PDF = 60


@dataclass
class Bloco:
    """tipo: titulo, texto, item, tabela, codigo ou citacao."""

    tipo: str
    texto: str = ''
    nivel: int = 1
    numerado: bool = False
    numero: int = 1  # o que a IA escreveu: a lista pode continuar depois de um texto
    lista: int = 0  # itens seguidos têm o mesmo número: cada lista recomeça do 1
    linhas: list = field(default_factory=list)


@dataclass
class Documento:
    titulo: str
    blocos: list
    cru: str  # o Markdown, como a IA escreveu


# ---------- ler o Markdown ----------

LINHA_DA_TABELA = re.compile(r'\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*')
ITEM = re.compile(r'(\s*)(?:([-*•+])|(\d{1,3})[.)])\s+(.*)')
SINAIS = {
    'times': '×', 'cdot': '·', 'div': '÷', 'pm': '±', 'leq': '≤', 'geq': '≥', 'le': '≤', 'ge': '≥',
    'neq': '≠', 'approx': '≈', 'infty': '∞', 'pi': 'π', 'Delta': 'Δ', 'delta': 'δ', 'alpha': 'α',
    'beta': 'β', 'gamma': 'γ', 'theta': 'θ', 'lambda': 'λ', 'mu': 'μ', 'rho': 'ρ', 'sigma': 'σ',
    'omega': 'ω', 'Omega': 'Ω', 'sum': 'Σ', 'int': '∫', 'to': '→', 'rightarrow': '→',
    'Rightarrow': '⇒', 'left': '', 'right': '', 'quad': ' ', 'circ': '°',
}  # fmt: skip
EM_CIMA = str.maketrans('0123456789+-n', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ')
EM_BAIXO = str.maketrans('0123456789+-', '₀₁₂₃₄₅₆₇₈₉₊₋')


def formula(t):
    r"""LaTeX simples em letras comuns: \frac{1}{2} vira 1/2. O que não conhece, deixa legível."""
    t = re.sub(r'\\(?:text|mathrm|mathbf|operatorname)\s*\{([^{}]*)\}', r'\1', t)

    def fracao(m):
        em_volta = [f'({x})' if re.search(r'[+\-\s]', x.strip()) else x.strip() for x in m.groups()]
        return '/'.join(em_volta)

    for _ in range(4):  # uma fração pode ter outra dentro
        t = re.sub(r'\\sqrt\s*\{([^{}]*)\}', r'√(\1)', t)
        t = re.sub(r'\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', fracao, t)
    t = re.sub(r'\\([A-Za-z]+)', lambda m: SINAIS.get(m[1], m[1]), t)
    for sinal, letras, troca in (
        (r'\^', '0-9+\\-n', EM_CIMA),
        ('_', '0-9+\\-', EM_BAIXO),
    ):
        t = re.sub(
            rf'{sinal}(?:\{{([{letras}]+)\}}|([{letras}]))',
            lambda m, troca=troca: (m[1] or m[2]).translate(troca),
            t,
        )
    return re.sub(r'\\[,;:! ]', ' ', t).replace('\\%', '%').replace('{', '').replace('}', '')


def sem_formulas(t):
    r"""Troca o que está entre cifrões. "R$ 5,00" é dinheiro, e não fórmula."""
    t = re.sub(r'\$\$(.+?)\$\$', lambda m: formula(m[1]), t, flags=re.S)
    t = re.sub(r'\\[(\[](.+?)\\[)\]]', lambda m: formula(m[1]), t, flags=re.S)
    t = re.sub(r'(?<![A-Za-z\\$])\$(?=\S)([^$\n]+?)(?<=\S)\$(?![\d$])', lambda m: formula(m[1]), t)
    return t.replace('\\$', '$')


def limpa(t):
    """Fora as letras de controle, que estragam o XML, e as que escondem o sentido do texto."""
    t = str(t).replace('\r\n', '\n').replace('\r', '\n').replace('\t', '    ')
    return ''.join(
        c
        for c in t
        if c == '\n' or c == '\u200d' or unicodedata.category(c) not in ('Cc', 'Cf', 'Cs', 'Cn')
    )


def celulas(linha):
    meio = re.sub(r'(?<!\\)\|$', '', linha.strip().removeprefix('|'))
    return [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', meio)]


def le(texto):
    """O Markdown em blocos."""
    linhas, blocos, juntando, lista, i = texto.split('\n'), [], [], 0, 0

    def solta():
        if juntando:
            blocos.append(Bloco('texto', sem_formulas('\n'.join(juntando))))
            juntando.clear()

    while i < len(linhas):
        linha = linhas[i]
        i += 1
        if cerca := re.match(r'\s*(```+|~~~+)', linha):
            solta()
            dentro = []
            while i < len(linhas) and not linhas[i].strip().startswith(cerca[1]):
                dentro.append(linhas[i])
                i += 1
            i += 1
            blocos.append(Bloco('codigo', '\n'.join(dentro)))
        elif '|' in linha and i < len(linhas) and '|' in linhas[i] and LINHA_DA_TABELA.fullmatch(linhas[i]):  # fmt: skip
            solta()
            tabela = [celulas(linha)]
            i += 1
            while i < len(linhas) and '|' in linhas[i]:
                tabela.append(celulas(linhas[i]))
                i += 1
            colunas = max(map(len, tabela))
            tabela = [[sem_formulas(c) for c in t] + [''] * (colunas - len(t)) for t in tabela]
            blocos.append(Bloco('tabela', linhas=tabela))
        elif titulo := re.match(r'\s{0,3}(#{1,6})\s+(.+?)\s*#*$', linha):
            solta()
            blocos.append(Bloco('titulo', sem_formulas(titulo[2]), min(4, len(titulo[1]))))
        elif re.fullmatch(r'\s*([-*_])(\s*\1){2,}\s*', linha):
            solta()  # um traço de separar: o espaço entre os blocos já separa
        elif item := ITEM.fullmatch(linha):
            solta()
            anterior = blocos[-1] if blocos else None
            numerado = bool(item[3])
            continua = anterior and anterior.tipo == 'item'
            if not continua or (anterior.numerado != numerado and not item[1]):
                lista += 1
            nivel = min(3, len(item[1]) // 2 + 1)
            blocos.append(
                Bloco('item', sem_formulas(item[4]), nivel, numerado, int(item[3] or 1), lista)
            )
        elif citacao := re.match(r'\s{0,3}>\s?(.*)', linha):
            solta()
            if citacao[1].strip():
                blocos.append(Bloco('citacao', sem_formulas(citacao[1])))
        elif not linha.strip():
            solta()
        else:
            juntando.append(linha.strip())
    solta()
    return blocos


Pedaco = namedtuple('Pedaco', 'texto negrito italico codigo')
MARCAS = re.compile(
    r'(https?://[^\s<>()]+)|`([^`\n]+)`|\*\*\*(.+?)\*\*\*|\*\*(.+?)\*\*|__(.+?)__|(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])'
    r'|(?<!\w)_(?=\S)([^_\n]+?)(?<=\S)_(?!\w)|\[([^\]\n]+)\]\((https?://[^\s)]+)\)',
    re.S,
)


def pedacos(t):
    """O texto cortado onde muda o jeito da letra."""
    partes, fim = [], 0
    for m in MARCAS.finditer(t):
        if m.start() > fim:
            partes.append(Pedaco(t[fim : m.start()], False, False, False))
        solto, codigo, os_dois, forte, forte2, leve, leve2, nome, endereco = m.groups()
        if solto:  # um endereço pode ter _ e *, que ali não são marcas
            partes.append(Pedaco(solto, False, False, False))
        elif nome:
            partes.append(Pedaco(f'{nome} ({endereco})', False, False, False))
        else:
            dentro = codigo or os_dois or forte or forte2 or leve or leve2
            negrito = bool(os_dois or forte or forte2)
            partes.append(Pedaco(dentro, negrito, bool(os_dois or leve or leve2), bool(codigo)))
        fim = m.end()
    if fim < len(t):
        partes.append(Pedaco(t[fim:], False, False, False))
    return partes


def liso(t):
    return ''.join(p.texto for p in pedacos(t))


# ---------- Word ----------

ABRE_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
ESPACO_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
RELACOES = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
TIPO_REL = 'application/vnd.openxmlformats-package.relationships+xml'


def junta_zip(partes):
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, 'w', zipfile.ZIP_DEFLATED) as z:
        for nome, texto in partes.items():
            z.writestr(nome, ABRE_XML + texto)
    return saida.getvalue()


def tipos(partes):
    """[Content_Types].xml: o Office exige dizer o que é cada pedaço."""
    return (
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        f'<Default Extension="rels" ContentType="{TIPO_REL}"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        + ''.join(f'<Override PartName="/{n}" ContentType="{t}"/>' for n, t in partes.items())
        + '</Types>'
    )


def relacoes(alvos):
    return (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + ''.join(
            f'<Relationship Id="rId{i}" Type="{RELACOES}/{tipo}" Target="{alvo}"/>'
            for i, (tipo, alvo) in enumerate(alvos, 1)
        )
        + '</Relationships>'
    )


def letras_do_word(t, negrito=False):
    saida = []
    for p in pedacos(t):
        jeito = '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>' * p.codigo
        jeito += '<w:b/>' * (p.negrito or negrito) + '<w:i/>' * p.italico
        texto = '<w:br/>'.join(
            f'<w:t xml:space="preserve">{html.escape(x)}</w:t>' for x in p.texto.split('\n')
        )
        saida.append(f'<w:r>{f"<w:rPr>{jeito}</w:rPr>" if jeito else ""}{texto}</w:r>')
    return ''.join(saida)


def paragrafo(t, estilo='', extra='', negrito=False):
    jeito = f'<w:pStyle w:val="{estilo}"/>' if estilo else ''
    jeito = f'<w:pPr>{jeito}{extra}</w:pPr>' if jeito or extra else ''
    return f'<w:p>{jeito}{letras_do_word(t, negrito)}</w:p>'


def tabela_do_word(linhas):
    largura = 9000 // len(linhas[0])
    lados = ('top', 'left', 'bottom', 'right', 'insideH', 'insideV')
    bordas = ''.join(
        f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>' for x in lados
    )
    saida = (
        f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{bordas}</w:tblBorders>'
    )
    saida += '<w:tblCellMar><w:left w:w="110" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar></w:tblPr>'
    saida += f'<w:tblGrid>{f"<w:gridCol w:w=\"{largura}\"/>" * len(linhas[0])}</w:tblGrid>'
    for n, linha in enumerate(linhas):
        fundo = '' if n else '<w:shd w:val="clear" w:color="auto" w:fill="EAEFF7"/>'
        saida += f'<w:tr><w:trPr><w:cantSplit/>{"" if n else "<w:tblHeader/>"}</w:trPr>'
        for c in linha:
            saida += f'<w:tc><w:tcPr><w:tcW w:w="{largura}" w:type="dxa"/>{fundo}</w:tcPr>'
            saida += paragrafo(c, 'Tabela', negrito=not n) + '</w:tc>'
        saida += '</w:tr>'
    return saida + '</w:tbl>' + paragrafo('')  # sem isto, duas tabelas seguidas grudam


def estilos_do_word():
    def estilo(nome, chamado, tamanho, antes, depois, extra='', letra='', base='Normal'):
        return (
            f'<w:style w:type="paragraph" w:styleId="{nome}"><w:name w:val="{chamado}"/>'
            f'<w:basedOn w:val="{base}"/><w:qFormat/><w:pPr>{extra.partition("|")[0]}'
            f'<w:spacing w:before="{antes}" w:after="{depois}"/>{extra.partition("|")[2]}</w:pPr>'
            f'<w:rPr>{letra}<w:sz w:val="{tamanho}"/></w:rPr></w:style>'
        )

    titulos = ''.join(
        estilo(
            f'Titulo{n}', f'heading {n}', tamanho, 120 if n == 1 else 280, 120,
            f'<w:keepNext/>|<w:outlineLvl w:val="{n - 1}"/>', '<w:b/><w:color w:val="1F3864"/>',
        )
        for n, tamanho in enumerate((36, 28, 24, 22), 1)
    )  # fmt: skip
    return (
        f'<w:styles {ESPACO_W}><w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/>'
        '<w:sz w:val="22"/><w:lang w:val="pt-BR"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
        '<w:spacing w:after="140" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        + titulos
        + estilo('Item', 'List Paragraph', 22, 0, 60)
        + estilo('Tabela', 'Texto da tabela', 20, 40, 40)
        + estilo('Citacao', 'Quote', 22, 60, 140, '|<w:ind w:left="560" w:right="560"/>', '<w:i/>')
        + estilo(
            'Codigo', 'Codigo', 18, 60, 140, '<w:shd w:val="clear" w:color="auto" w:fill="F3F3F3"/>|',
            '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>',
        )
        + '</w:styles>'
    )  # fmt: skip


def listas_do_word(blocos):
    """Cada lista numerada ganha um número próprio, para recomeçar do 1."""

    def niveis(numerada):
        saida = ''
        for n in range(3):
            jeito, letra = ('decimal', f'%{n + 1}.') if numerada else ('bullet', '•–·'[n])
            saida += (
                f'<w:lvl w:ilvl="{n}"><w:start w:val="1"/><w:numFmt w:val="{jeito}"/>'
                f'<w:lvlText w:val="{letra}"/><w:lvlJc w:val="left"/><w:pPr>'
                f'<w:ind w:left="{(n + 1) * 400 + 100}" w:hanging="360"/></w:pPr></w:lvl>'
            )
        return saida

    comeca = {}
    for b in blocos:
        if b.tipo == 'item' and b.numerado:
            comeca.setdefault((b.lista, b.nivel - 1), b.numero)

    def recomeca(lista):
        return ''.join(
            f'<w:lvlOverride w:ilvl="{n}">'
            f'<w:startOverride w:val="{comeca.get((lista, n), 1)}"/></w:lvlOverride>'
            for n in range(3)
        )

    return (
        f'<w:numbering {ESPACO_W}>'
        f'<w:abstractNum w:abstractNumId="0">{niveis(False)}</w:abstractNum>'
        f'<w:abstractNum w:abstractNumId="1">{niveis(True)}</w:abstractNum>'
        + ''.join(
            f'<w:num w:numId="{n * 2 + tipo}"><w:abstractNumId w:val="{tipo}"/>{recomeca(n) if tipo else ""}</w:num>'
            for n in sorted({b.lista for b in blocos if b.tipo == 'item'})
            for tipo in (0, 1)
        )
        + '</w:numbering>'
    )


def word(doc):
    corpo = []
    for b in doc.blocos:
        if b.tipo == 'titulo':
            corpo.append(paragrafo(b.texto, f'Titulo{b.nivel}'))
        elif b.tipo == 'item':
            numero = f'<w:ilvl w:val="{b.nivel - 1}"/><w:numId w:val="{b.lista * 2 + b.numerado}"/>'
            corpo.append(paragrafo(b.texto, 'Item', f'<w:numPr>{numero}</w:numPr>'))
        elif b.tipo == 'tabela':
            corpo.append(tabela_do_word(b.linhas))
        elif b.tipo == 'codigo':
            linhas = '<w:br/>'.join(
                f'<w:t xml:space="preserve">{html.escape(x)}</w:t>' for x in b.texto.split('\n')
            )
            corpo.append(f'<w:p><w:pPr><w:pStyle w:val="Codigo"/></w:pPr><w:r>{linhas}</w:r></w:p>')
        else:
            corpo.append(paragrafo(b.texto, 'Citacao' if b.tipo == 'citacao' else ''))
    pagina = (
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1300" w:right="1300" '
        'w:bottom="1300" w:left="1300" w:header="700" w:footer="700" w:gutter="0"/></w:sectPr>'
    )
    base = 'application/vnd.openxmlformats-officedocument.wordprocessingml.'
    return junta_zip(
        {
            '[Content_Types].xml': tipos(
                {
                    'word/document.xml': base + 'document.main+xml',
                    'word/styles.xml': base + 'styles+xml',
                    'word/numbering.xml': base + 'numbering+xml',
                }
            ),
            '_rels/.rels': relacoes([('officeDocument', 'word/document.xml')]),
            'word/_rels/document.xml.rels': relacoes(
                [('styles', 'styles.xml'), ('numbering', 'numbering.xml')]
            ),
            'word/styles.xml': estilos_do_word(),
            'word/numbering.xml': listas_do_word(doc.blocos),
            'word/document.xml': f'<w:document {ESPACO_W}><w:body>{"".join(corpo)}{pagina}</w:body></w:document>',
        }
    )


# ---------- Excel e CSV ----------

NUMERO, DINHEIRO, PORCENTO = 1, 2, 3  # posições em cellXfs, no estilo da planilha


def numero(t):
    """(valor, estilo) de um número escrito à brasileira, ou None. "007" e CPF continuam texto."""
    t = t.strip().replace('\u2212', '-').replace('\xa0', ' ')
    dinheiro = re.fullmatch(r'(-?)\s*R\$\s*([\d.,]+)', t)
    sinal, resto = dinheiro.groups() if dinheiro else ('', t)
    porcento = resto.endswith('%')
    resto = resto.removesuffix('%').strip()
    if re.fullmatch(r'-?\d{1,3}(\.\d{3})+(,\d+)?', resto):
        resto = resto.replace('.', '')
    if not re.fullmatch(r'-?(0|[1-9]\d{0,14})([.,]\d{1,10})?', resto):
        return None
    valor = float(sinal + resto.replace(',', '.'))
    if porcento:
        return valor / 100, PORCENTO
    return valor, DINHEIRO if dinheiro else NUMERO


def coluna(n):
    letras = ''
    while n >= 0:
        letras = chr(65 + n % 26) + letras
        n = n // 26 - 1
    return letras


def celula(lugar, t, cabecalho):
    """Número vira número. Todo o resto é texto declarado: "=1+1" aparece escrito, nunca calculado."""
    t = liso(t)
    if not t:
        return ''
    if not cabecalho and (achado := numero(t)):
        return f'<c r="{lugar}" s="{achado[1]}"><v>{achado[0]:.15g}</v></c>'
    estilo = 4 if cabecalho else 5
    return (
        f'<c r="{lugar}" s="{estilo}" t="inlineStr"><is>'
        f'<t xml:space="preserve">{html.escape(t[:32_000])}</t></is></c>'
    )


def folha(linhas, com_cabecalho):
    larguras = [
        min(60, max(10, *(max(map(len, liso(linha[c]).split('\n'))) + 2 for linha in linhas)))
        for c in range(len(linhas[0]))
    ]
    fixa = '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
    return (
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews>'
        f'<sheetView workbookViewId="0">{fixa * com_cabecalho}</sheetView></sheetViews><cols>'
        + ''.join(
            f'<col min="{n}" max="{n}" width="{x}" customWidth="1"/>'
            for n, x in enumerate(larguras, 1)
        )
        + '</cols><sheetData>'
        + ''.join(
            f'<row r="{n}">'
            + ''.join(
                celula(f'{coluna(c)}{n}', t, com_cabecalho and n == 1) for c, t in enumerate(linha)
            )
            + '</row>'
            for n, linha in enumerate(linhas, 1)
        )
        + '</sheetData></worksheet>'
    )


def nome_de_aba(nome, usados):
    """O Excel recusa : \\ / ? * [ ], mais de 31 letras e nome repetido."""
    base = re.sub(r"[:\\/?*\[\]']", ' ', liso(nome)).strip()[:31].strip() or 'Tabela'
    nome, n = base, 2
    while nome.lower() in usados:
        nome = f'{base[:27]} {n}'
        n += 1
    usados.add(nome.lower())
    return nome


def abas(doc):
    """Cada tabela numa aba, com o nome do título de cima. O texto em volta vai na aba "Texto"."""
    prontas, soltas, usados, titulo = [], [], set(), ''
    for b in doc.blocos:
        if b.tipo == 'tabela':
            prontas.append((nome_de_aba(titulo or 'Tabela', usados), b.linhas, True))
        else:
            titulo = b.texto if b.tipo == 'titulo' else titulo
            soltas += [[x] for x in b.texto.split('\n')]
    if not prontas or any(b.tipo not in ('tabela', 'titulo') for b in doc.blocos):
        prontas.append((nome_de_aba('Texto', usados), soltas or [['']], False))
    return prontas


def estilos_do_excel():
    def jeito(formato=0, letra=0, fundo=0, quebra=False):
        alinha = '<alignment vertical="top" wrapText="1"/>' if quebra else ''
        return (
            f'<xf numFmtId="{formato}" fontId="{letra}" fillId="{fundo}" borderId="0" xfId="0" '
            f'applyNumberFormat="1" applyFont="1" applyFill="1" applyAlignment="1">{alinha}</xf>'
        )

    return (
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<numFmts count="1"><numFmt numFmtId="164" formatCode="&quot;R$&quot;\\ #,##0.00"/></numFmts>'
        '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="3"><fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFEAEFF7"/></patternFill></fill></fills>'
        '<borders count="1"><border/></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        f'<cellXfs count="6">{jeito()}{jeito()}{jeito(164)}{jeito(10)}{jeito(0, 1, 2, True)}'
        f'{jeito(49, quebra=True)}</cellXfs></styleSheet>'
    )


def excel(doc):
    folhas = abas(doc)
    base = 'application/vnd.openxmlformats-officedocument.spreadsheetml.'
    nomes = [f'worksheets/sheet{n}.xml' for n in range(1, len(folhas) + 1)]
    partes = {
        '[Content_Types].xml': tipos(
            {
                'xl/workbook.xml': base + 'sheet.main+xml',
                'xl/styles.xml': base + 'styles+xml',
                **{f'xl/{n}': base + 'worksheet+xml' for n in nomes},
            }
        ),
        '_rels/.rels': relacoes([('officeDocument', 'xl/workbook.xml')]),
        'xl/_rels/workbook.xml.rels': relacoes(
            [*(('worksheet', n) for n in nomes), ('styles', 'styles.xml')]
        ),
        'xl/styles.xml': estilos_do_excel(),
        'xl/workbook.xml': '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'xmlns:r="{RELACOES}"><sheets>'
        + ''.join(
            f'<sheet name="{html.escape(nome)}" sheetId="{n}" r:id="rId{n}"/>'
            for n, (nome, *_) in enumerate(folhas, 1)
        )
        + '</sheets></workbook>',
    }
    for nome, (_, linhas, com_cabecalho) in zip(nomes, folhas, strict=True):
        partes[f'xl/{nome}'] = folha(linhas, com_cabecalho)
    return junta_zip(partes)


def para_csv(doc):
    """Separado por ; para o Excel em português. Só as tabelas; sem tabela, uma linha por parágrafo."""

    def segura(
        t,
    ):  # aqui não dá para declarar "isto é texto": o apóstrofo impede o Excel de calcular
        t = liso(t)
        return "'" + t if t[:1] in tuple('=+-@') and not numero(t) else t

    folhas = [linhas for _, linhas, tabela in abas(doc) if tabela] or [abas(doc)[0][1]]
    saida = io.StringIO(newline='')
    for n, linhas in enumerate(folhas):
        saida.write('\r\n' * bool(n))
        csv.writer(saida, delimiter=';').writerows([[segura(c) for c in x] for x in linhas])
    return saida.getvalue().encode('utf-8-sig')


# ---------- página, PDF e texto ----------

APARENCIA = '''@page{size:A4;margin:20mm 18mm}
body{font:11pt/1.55 "Segoe UI",Calibri,sans-serif;color:#1b1b1f;max-width:760px;margin:0 auto;padding:24px;overflow-wrap:anywhere}
@media print{body{max-width:none;padding:0}}
h1,h2,h3,h4{color:#1f3864;line-height:1.25;break-after:avoid;margin:1.3em 0 .4em}h1{font-size:20pt;margin-top:0}h2{font-size:15pt}h3{font-size:12.5pt}h4{font-size:11pt}
p{margin:0 0 .8em}li{margin:.2em 0}
table{border-collapse:collapse;width:100%;margin:.6em 0 1.2em;font-size:10pt}th,td{border:1px solid #bfbfbf;padding:5px 8px;text-align:left;vertical-align:top}th{background:#eaeff7}tr{break-inside:avoid}
pre{background:#f3f3f3;padding:10px 12px;font:9pt/1.45 Consolas,monospace;white-space:pre-wrap}code{font-family:Consolas,monospace}
blockquote{margin:0 0 .8em;padding-left:14px;border-left:3px solid #bfbfbf;font-style:italic}'''


def letras_da_pagina(t):
    saida = ''
    for p in pedacos(t):
        x = html.escape(p.texto).replace('\n', '<br>')
        for liga, nome in ((p.codigo, 'code'), (p.italico, 'em'), (p.negrito, 'strong')):
            x = f'<{nome}>{x}</{nome}>' if liga else x
        saida += x
    return saida


def lista_da_pagina(itens):
    """Itens seguidos em <ul> e <ol>, um dentro do outro conforme o recuo."""
    saida, abertas = '', []
    for b in itens:
        while len(abertas) > b.nivel:
            saida += f'</li></{abertas.pop()}>'
        if len(abertas) == b.nivel:
            saida += '</li>'
        while len(abertas) < b.nivel:
            abertas.append('ol' if b.numerado else 'ul')
            comeca = f' start="{b.numero}"' if b.numerado and b.numero != 1 else ''
            saida += f'<{abertas[-1]}{comeca}>' + '<li>' * (len(abertas) < b.nivel)
        saida += '<li>' + letras_da_pagina(b.texto)
    while abertas:
        saida += f'</li></{abertas.pop()}>'
    return saida


def pagina(doc):
    corpo, i = '', 0
    while i < len(doc.blocos):
        b = doc.blocos[i]
        i += 1
        if b.tipo == 'item':
            itens = [b]
            while i < len(doc.blocos) and doc.blocos[i].lista == b.lista:
                itens.append(doc.blocos[i])
                i += 1
            corpo += lista_da_pagina(itens)
        elif b.tipo == 'tabela':
            corpo += '<table>'
            for n, linha in enumerate(b.linhas):
                nome = 'td' if n else 'th'
                corpo += '<thead>' * (not n) + '<tr>'
                corpo += ''.join(f'<{nome}>{letras_da_pagina(c)}</{nome}>' for c in linha)
                corpo += '</tr>' + '</thead><tbody>' * (not n)
            corpo += '</tbody></table>'
        elif b.tipo == 'codigo':
            corpo += f'<pre>{html.escape(b.texto)}</pre>'
        else:
            nome = {'titulo': f'h{b.nivel}', 'citacao': 'blockquote'}.get(b.tipo, 'p')
            corpo += f'<{nome}>{letras_da_pagina(b.texto)}</{nome}>'
    return (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        # segunda tranca: mesmo que algo escapasse, a página não roda script nem busca nada fora
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
        '<meta name="viewport" content="width=device-width">'
        f'<title>{html.escape(doc.titulo)}</title><style>{APARENCIA}</style></head>'
        f'<body>{corpo}</body></html>\n'
    ).encode()


def edge():
    for pasta in ('ProgramFiles(x86)', 'ProgramFiles'):
        programa = Path(os.environ.get(pasta, 'C:/')) / r'Microsoft\Edge\Application\msedge.exe'
        if programa.exists():
            return programa
    raise ValueError('Para criar PDF eu uso o Edge, e não achei neste PC. Tente em Word.')


def pdf(doc):
    """O Edge imprime a página, sem janela, sem internet e com um perfil que some no fim."""
    programa = edge()
    with tempfile.TemporaryDirectory(prefix='ey-pdf-', ignore_cleanup_errors=True) as pasta:
        pasta = Path(pasta)
        (pasta / 'pagina.html').write_bytes(pagina(doc))
        pronto = pasta / 'pronto.pdf'
        comando = [str(programa), '--headless=new', '--disable-gpu', '--no-first-run']
        comando += ['--disable-extensions', '--disable-sync', '--disable-background-networking']
        comando += ['--host-resolver-rules=MAP * ~NOTFOUND', '--no-pdf-header-footer']
        comando += [f'--user-data-dir={pasta / "perfil"}', f'--print-to-pdf={pronto}']
        processo = subprocess.Popen(
            [*comando, (pasta / 'pagina.html').as_uri()],
            creationflags=SEM_JANELA,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        fim = time.monotonic() + ESPERA_DO_PDF
        try:
            while time.monotonic() < fim:
                acabou = processo.poll() is not None
                if pronto.exists() and b'%%EOF' in (dados := pronto.read_bytes())[-64:]:
                    return dados
                if acabou and processo.returncode:
                    break
                time.sleep(0.15)
        finally:
            if processo.poll() is None:
                fecha = ['taskkill', '/PID', str(processo.pid), '/T', '/F']
                subprocess.run(fecha, capture_output=True, creationflags=SEM_JANELA)
    raise ValueError('O Edge não conseguiu criar o PDF. Tente de novo ou escolha Word.')


def texto_puro(doc):
    saida, contagem = [], {}
    for b in doc.blocos:
        if b.tipo == 'tabela':
            larguras = [max(len(liso(x[c])) for x in b.linhas) for c in range(len(b.linhas[0]))]
            linhas = [
                '  '.join(liso(c).ljust(n) for c, n in zip(x, larguras, strict=True)).rstrip()
                for x in b.linhas
            ]
            saida.append('\n'.join([linhas[0], '-' * len(linhas[0]), *linhas[1:]]) + '\n')
        elif b.tipo == 'item':
            chave = (b.lista, b.nivel)
            contagem[chave] = contagem.get(chave, b.numero - 1) + 1
            marca = f'{contagem[chave]}.' if b.numerado else '-'
            saida.append(f'{"  " * (b.nivel - 1)}{marca} {liso(b.texto)}')
        elif b.tipo == 'codigo':
            saida.append('\n' + b.texto + '\n')
        else:
            saida.append('\n' * (b.tipo == 'titulo') + liso(b.texto) + '\n')
    return ('\n'.join(saida).strip() + '\n').replace('\n', '\r\n').encode('utf-8-sig')


def markdown(doc):
    return (doc.cru.strip() + '\n').encode()


# nome: como a pessoa chama. Um formato novo (PowerPoint, por exemplo) entra aqui.
Formato = namedtuple('Formato', 'nome faz')
FORMATOS = {
    'pdf': Formato('PDF', pdf),
    'docx': Formato('Word', word),
    'xlsx': Formato('Excel', excel),
    'txt': Formato('Texto', texto_puro),
    'csv': Formato('CSV', para_csv),
    'html': Formato('Página', pagina),
    'md': Formato('Markdown', markdown),
}


# ---------- entender o pedido ----------

NOMES = {
    'pdf': r'pdfs?',
    'docx': r'doc\.word|word|docx?|(?:arquivo|documento|texto) (?:de |do |em |no )?word|doc\.word',
    'xlsx': r'excel|xlsx?|planilhas?(?: (?:de |do |em |no )?excel)?',
    'csv': r'csv',
    'txt': r'txt|arquivo de texto|bloco de notas',
    'html': r'html|p[áa]gina (?:html|web|de internet)',
    'md': r'markdown',
}
ALGUM = '|'.join(f'(?P<{k}>{v})' for k, v in NOMES.items())
QUAL = rf'(?:(?:arquivo|documento|texto|formato)s? (?:em |de |do )?)?(?:{ALGUM})\b'
VERBO = (
    r'(?:cri[ae]r?|crie|fa[çz][ao]?|fazer|faz|ger[ae]r?|mont[ae]r?|prepar[ae]r?|escrev[ae]r?|escreve|'
    r'export[ae]r?|salv[ae]r?|transform[ae]r?|convert[ae]r?|converte|pass[ae]r?|mand[ae]r?|coloc[ae]r?|'
    r'p[õo]e|quero|preciso de|baix[ae]r?)'
)
QUER_APRENDER = re.compile(
    r'\b(ajuda (com|em|no|na)|aprend\w+|usar|mexer|entender|converter|transformar|abrir)\b', re.I
)
CRIA = re.compile(rf'\b{VERBO}\b(?P<meio>[^.?!\n]{{0,40}}?)(?<!de )(?<!do )\b(?:uma?\s+|outr[oa]\s+|[oa]\s+(?=[^\n]{{0,25}}$))(?:nov[oa]\s+)?{QUAL}', re.I)  # fmt: skip
EM = re.compile(
    rf'\s*\b(?:em|no formato|para|pra|pro|num|numa|como)\s+(?:uma?\s+|o\s+)?{QUAL}', re.I
)
SO_ARQUIVO = re.compile(rf'\b{VERBO}\b[^.?!\n]{{0,20}}?\bum\s+(?:nov[oa]\s+)?(?:arquivo|documento)\b', re.I)  # fmt: skip
SO_PERGUNTA = re.compile(r'\s*(?:como|onde|o que|por ?que|qual|quais|quando|posso|d[áa] (?:para|pra))\b', re.I)  # fmt: skip
E_CODIGO = re.compile(r'\b(?:c[óo]digo|script|programa|python|javascript|fun[çc][ãa]o)\b', re.I)
A_ANTERIOR = re.compile(
    r'\b(?:isso|isto|esse texto|essa resposta|esta resposta|a resposta|a (?:sua )?[úu]ltima|'
    r'o que (?:voc[êe]|vc) (?:escreveu|respondeu|disse)|o texto (?:acima|de cima)|tudo)\b',
    re.I,
)
SOBRA = re.compile(
    r'^[\s,.!]*(?:(?:por favor|pfv?|agora|ent[ãa]o|a[íi]|me|pra mim|para mim|um|uma|o|a|com|de|e|voc[êe]|vc|'
    r'pode|consegue|poderia|ok|sim)[\s,.!?]*)*$',
    re.I,
)


@dataclass
class Pedido:
    formato: str
    texto: str  # o pedido sem falar do arquivo: é o que a IA recebe
    anterior: bool = False  # quer o arquivo da resposta que já está na tela


def formato_de(achado):
    return next((k for k in NOMES if achado.group(k)), '')


def entende(p, escolhido=''):
    """O arquivo que a pessoa pediu, ou None. escolhido: o formato marcado no cartão da ferramenta."""
    if not escolhido and QUER_APRENDER.search(p):
        return None
    if escolhido not in FORMATOS and (SO_PERGUNTA.match(p) or E_CODIGO.search(p)):
        return None
    formato, texto = escolhido if escolhido in FORMATOS else '', p
    if m := CRIA.search(p):
        formato = formato or formato_de(m)
        novo = 'Escreva uma tabela' if formato in ('xlsx', 'csv') else 'Escreva um documento'
        meio = m['meio'].strip(' ,')
        texto = p[: m.start()] + (f'{novo} {meio}' if len(meio) > 12 else novo) + p[m.end() :]
        resto = p[: m.start()] + p[m.end() :]
    elif (m := EM.search(p)) and (escolhido or re.search(rf'\b{VERBO}\b|\bresum', p[: m.start()], re.I)):  # fmt: skip
        formato = formato or formato_de(m)
        texto = p[: m.start()] + p[m.end() :]
        resto = re.sub(rf'\b{VERBO}\b', '', texto, flags=re.I)
    elif m := SO_ARQUIVO.search(p):
        formato = formato or 'docx'
        texto = p[: m.start()] + 'Escreva um documento' + p[m.end() :]
        resto = p[: m.start()] + p[m.end() :]
    elif formato:
        resto = p
    else:
        return None
    texto = re.sub(
        r'^\s*(?:por favor,?\s*)?(?:voc[êe]|vc)\s+(?:pode|consegue|poderia)\s+', '', texto
    )
    curto = len(resto.split()) <= 8
    anterior = bool(SOBRA.match(resto)) or (curto and bool(A_ANTERIOR.search(resto)))
    return Pedido(formato, texto.strip(), anterior)


def instrucao(formato):
    """O que a IA precisa saber para escrever algo que vira arquivo."""
    tabela = formato in ('xlsx', 'csv')
    return (
        '\n\nA SUA RESPOSTA VAI VIRAR UM ARQUIVO, feito pelo programa. Isto vale mais que o jeito '
        'acima.\n- Escreva só o conteúdo, completo e pronto para usar. Comece com um título, assim: '
        '"# Título".\n- Não cumprimente, não fale do arquivo, não diga que não consegue criar '
        'arquivos e não termine com pergunta.\n'
        + (
            '- Ponha tudo numa tabela em Markdown, com uma linha de títulos. CADA informação pedida tem '
            'a sua coluna: nunca junte duas na mesma célula. A unidade (km, R$) vai no título da '
            'coluna, e na célula só o número. Nada de texto depois da tabela.'
            if tabela
            else '- Use "## " nas partes, listas com "- " e tabela em Markdown quando ajudar.'
        )
    )


# ---------- guardar no PC ----------


def pasta():
    """Documentos\\Elefante Y. O Windows diz onde fica Documentos, que pode estar no OneDrive."""
    if escolhida := os.environ.get('EY_DOCUMENTOS'):
        return Path(escolhida)
    guid = (ctypes.c_byte * 16).from_buffer_copy(
        uuid.UUID('FDD39AD0-238F-46AF-ADB4-6C85480369C7').bytes_le
    )
    lugar = ctypes.c_wchar_p()
    ruim = ctypes.windll.shell32.SHGetKnownFolderPath(guid, 0, None, ctypes.byref(lugar))
    documentos = Path(lugar.value) if not ruim and lugar.value else Path.home() / 'Documents'
    ctypes.windll.ole32.CoTaskMemFree(lugar)
    return documentos / 'Elefante Y'


def nome_limpo(t):
    """Um nome que o Windows aceita, sem barra nem pontos que levem a outra pasta."""
    t = re.sub(r'[\\/:*?"<>|\n]+', ' ', liso(limpa(t)))
    t = re.sub(r'\s+', ' ', t).strip(' .')[:80].strip(' .')
    if not t or re.fullmatch(r'(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?', t):
        t = ('Arquivo ' + t).strip()
    return t


def grava(nome, formato, dados):
    """Nunca por cima: se já existe, vira "Nome 2"."""
    lugar = pasta()
    lugar.mkdir(parents=True, exist_ok=True)
    for n in range(1, 1000):
        arquivo = lugar / f'{nome}{f" {n}" if n > 1 else ""}.{formato}'
        try:
            with arquivo.open('xb') as f:
                f.write(dados)
        except FileExistsError:
            continue
        except OSError:
            arquivo.unlink(missing_ok=True)  # disco cheio no meio: não deixa pela metade
            raise
        return arquivo.name
    raise ValueError('Já há arquivos demais com esse nome.')


def com_fontes(texto, fontes):
    """As fontes citadas, no fim, com o mesmo número que aparece no texto."""
    linhas = []
    for f in fontes[:MAIS_FONTES]:
        if not isinstance(f, dict) or not isinstance(f.get('n'), int):
            continue
        nome = re.sub(r'[\s*_`|]+', ' ', limpa(f.get('livro', ''))).strip()[:300]
        endereco = str(f.get('url') or '')
        endereco = ' ' + endereco if re.fullmatch(r'https?://[^\s<>"|`*]{3,1000}', endereco) else ''
        linhas.append(f'[{f["n"]}] {nome}{endereco}')
    return texto + ('\n\n## Fontes\n\n' + '\n\n'.join(linhas) if linhas else '')


def titulo_de(blocos, pedido):
    """O título que a IA deu; sem ele, o que a pessoa pediu."""
    if titulo := next((b.texto for b in blocos if b.tipo == 'titulo' and b.texto != 'Fontes'), ''):
        return liso(titulo)
    achado = entende(pedido)
    limpo = achado.texto if achado and not achado.anterior else pedido
    limpo = re.sub(r'^\s*escreva (?:um documento|uma tabela)\s*(?:sobre|de|com)?\s*', '', limpo)
    return ' '.join(limpo.split()[:10]) or 'Arquivo do Elefante Y'


def cria(formato, texto, pedido='', fontes=()):
    if formato not in FORMATOS:
        raise ValueError('Não sei criar esse tipo de arquivo.')
    texto = limpa(texto).strip()
    if not texto:
        raise ValueError('Não há texto para colocar no arquivo.')
    if len(texto) > MAIOR_TEXTO:
        raise ValueError('O texto é grande demais para um arquivo só.')
    texto = com_fontes(texto, list(fontes))
    blocos = le(texto)
    titulo = titulo_de(blocos, limpa(pedido)[:2000])
    try:
        dados = FORMATOS[formato].faz(Documento(titulo, blocos, texto))
        return grava(nome_limpo(titulo), formato, dados)
    except PermissionError as e:
        raise ValueError('O Windows não deixou gravar na pasta Documentos.') from e
    except OSError as e:
        raise ValueError('Não consegui gravar. Veja se há espaço no disco.') from e


def acha(nome):
    """Só arquivo que está direto na nossa pasta e tem um formato nosso."""
    arquivo = pasta() / nome
    de_fora = nome != Path(nome).name or ':' in nome or arquivo.suffix[1:] not in FORMATOS
    if de_fora or not arquivo.is_file():
        raise ValueError('Não achei esse arquivo. Ele pode ter mudado de lugar.')
    return arquivo


def abre(nome):
    os.startfile(acha(nome))


def mostra(nome):
    subprocess.Popen(
        f'explorer /select,"{acha(nome)}"'
    )  # em lista, o Explorer não entende as aspas


def atende(p):
    """O que a tela pede em /arquivo."""
    match p.texto('acao'):
        case 'criar':
            nome = cria(p.texto('formato'), p.texto('texto'), p.texto('pedido'), p.lista('fontes'))
            return {'ok': True, 'nome': nome, 'aviso': ''}
        case 'abrir':
            abre(p.texto('nome'))
        case 'mostrar':
            mostra(p.texto('nome'))
        case _:
            raise ValueError('Não entendi o pedido.')
    return {'ok': True, 'aviso': ''}
