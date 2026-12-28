"""Criar arquivo: cada formato é lido de volta, e nada que a IA escreva vira comando."""

import re
import sys
import zipfile
from pathlib import Path
from xml.dom import minidom

import arquivos
import documentos
import pytest
import resposta
from servidor import Pedido

RAIZ = Path(__file__).parents[2]
TEXTO = '''# Gastos da casa: março
Este é o **resumo** do mês, com *atenção* à água e ao pão. A conta é $\\frac{1}{2} \\times 10 = 5$ [1].

## Tabela
| Item | Valor | Quanto do total | Código |
|---|---:|---|---|
| Pão de açúcar | R$ 1.234,56 | 12,5% | 007 |
| Café \\| chá | -5 | 3 | =1+1 |
| =HYPERLINK("http://x") | 1.000 | @soma | 12345678901234567890 |

1. Primeiro
   - por dentro
2. Segundo

Um texto no meio.

3. Terceiro

> Uma citação

```
<script>alert(1)</script>
  recuo
```
Fim com R$ 5,00 e R$ 7,00 & <b>nada</b>.'''
FONTES = [{'n': 1, 'livro': 'Relatório *do* IBGE', 'url': 'https://ibge.gov.br/a_b_c?x=1&y=2'}]


@pytest.fixture(autouse=True)
def pasta(tmp_path, monkeypatch):
    monkeypatch.setenv('EY_DOCUMENTOS', str(tmp_path / 'Elefante Y'))
    return tmp_path / 'Elefante Y'


def faz(formato, texto=TEXTO, **opcoes):
    return arquivos.pasta() / arquivos.cria(formato, texto, **opcoes)


# ---------- cada formato, lido de volta ----------


def test_word_lido_de_volta():
    arquivo = faz('docx', fontes=FONTES)
    assert arquivo.name == 'Gastos da casa março.docx'
    lido = documentos.le(arquivo)
    for trecho in (
        'Gastos da casa: março', 'resumo do mês, com atenção à água e ao pão', '1/2 × 10 = 5 [1]',
        'Pão de açúcar', 'R$ 1.234,56', 'Café | chá', '=1+1', 'Uma citação',
        '<script>alert(1)</script>\n  recuo', 'R$ 5,00 e R$ 7,00 & <b>nada</b>', 'Fontes',
        '[1] Relatório do IBGE https://ibge.gov.br/a_b_c?x=1&y=2',
    ):  # fmt: skip
        assert trecho in lido, trecho
    with zipfile.ZipFile(arquivo) as z:
        for nome in z.namelist():
            minidom.parseString(z.read(nome))
        corpo, listas = (z.read(f'word/{n}.xml').decode() for n in ('document', 'numbering'))
    assert corpo.count('<w:tr>') == 4 and '<w:b/>' in corpo and '<w:i/>' in corpo
    assert '<w:startOverride w:val="3"/>' in listas  # a lista continua no 3 depois do texto


def test_excel_numero_vira_numero_e_conta_vira_texto():
    arquivo = faz('xlsx')
    with zipfile.ZipFile(arquivo) as z:
        for nome in z.namelist():
            minidom.parseString(z.read(nome))
        folha = z.read('xl/worksheets/sheet1.xml').decode()
        assert 'name="Tabela"' in z.read('xl/workbook.xml').decode()
    assert '<v>1234.56</v>' in folha and '<v>0.125</v>' in folha and '<v>-5</v>' in folha
    assert '<f>' not in folha  # nenhuma fórmula, nunca
    for texto in ('=1+1', '007', '12345678901234567890', '@soma'):
        assert f'<t xml:space="preserve">{texto}</t>' in folha
    lido = documentos.le(arquivo)
    assert 'Pão de açúcar\t1234.56' in lido and '## Aba Texto' in lido


def test_excel_so_com_tabela_tem_uma_aba_so():
    tabela = '# Notas\n| A | B |\n|---|---|\n| 1 | 2 |'
    assert documentos.le(faz('xlsx', tabela)).count('## Aba') == 1
    assert 'Só texto' in documentos.le(faz('xlsx', 'Só texto'))


def test_csv_nao_deixa_o_excel_calcular():
    lido = documentos.le(faz('csv'))
    assert lido.split('\n')[0] == 'Item\tValor\tQuanto do total\tCódigo'
    assert "\t'=1+1" in lido and "'@soma" in lido and "'=HYPERLINK" in lido
    assert '\t-5\t' in lido  # número negativo continua número


def test_texto_e_markdown():
    assert 'Pão de açúcar' in documentos.le(faz('txt'))
    assert '3. Terceiro' in documentos.le(faz('txt')) and '**' not in documentos.le(faz('txt'))
    assert faz('md').read_text('utf-8').startswith('# Gastos da casa: março')


def test_pagina_nao_roda_nada():
    ruim = '# <img src=x onerror=alert(1)>\n**<script>x</script>** [a](https://x.com/"onclick="y)\n| <b> | c |\n|---|---|\n| <i> | d |'
    texto = faz('html', ruim).read_text('utf-8')
    corpo = texto.partition('<body>')[2]
    assert not re.search(r'<(script|img|b|i|a)\b', corpo)
    assert "default-src 'none'" in texto
    assert faz('html').read_text('utf-8').count('<li>') == 4


@pytest.mark.skipif(sys.platform != 'win32', reason='o PDF usa o Edge do Windows')
def test_pdf_lido_de_volta():
    sys.path.insert(0, str(RAIZ / 'ferramentas/elefante-y-1.2'))
    import pdfs

    arquivo = faz('pdf', fontes=FONTES)
    dados = arquivo.read_bytes()
    assert dados.startswith(b'%PDF') and dados.rstrip().endswith(b'%%EOF')
    lido = re.sub(r'\s+', ' ', str(pdfs.extrai(dados)))
    for trecho in ('Gastos da casa', 'março', 'Pão de açúcar', 'R$ 1.234,56', 'Fontes'):
        assert trecho in lido, trecho


# ---------- guardar no PC ----------


def test_nunca_grava_por_cima(pasta):
    nomes = [arquivos.cria('txt', '# Lista\num') for _ in range(3)]
    assert nomes == ['Lista.txt', 'Lista 2.txt', 'Lista 3.txt']
    assert len(list(pasta.iterdir())) == 3


@pytest.mark.parametrize(
    'nome',
    ['../../fora', 'C:\\Windows\\x', 'con', 'NUL.txt', '...', 'a' * 300, 'oi\u202egpj.exe', 'x:y'],
)
def test_nome_nao_sai_da_pasta(pasta, nome):
    arquivo = pasta / arquivos.cria('txt', f'# {nome}\num')
    assert arquivo.resolve().parent == pasta.resolve() and arquivo.is_file()
    assert len(arquivo.name) < 100 and '\u202e' not in arquivo.name


@pytest.mark.parametrize('nome', ['../segredo.txt', 'C:/x.txt', 'a.exe', 'nada.pdf', '', 'a.txt:b.txt'])  # fmt: skip
def test_so_abre_o_que_e_da_pasta(pasta, nome):
    pasta.mkdir()
    (pasta.parent / 'segredo.txt').write_text('x')
    (pasta / 'a.exe').write_text('x')
    (pasta / 'a.txt').write_text('x')
    with pytest.raises(ValueError, match='Não achei'):
        arquivos.acha(nome)


def test_recusas():
    for formato, texto in (('exe', 'a'), ('pdf', '  '), ('txt', 'a' * 500_001)):
        with pytest.raises(ValueError):
            arquivos.cria(formato, texto)


def test_letra_que_quebra_o_xml():
    assert 'oi tudo' in documentos.le(faz('docx', 'oi\x00\x0b\ud800 tudo\uffff'))


def test_fonte_estranha_nao_entra():
    fontes = [{'n': 'x'}, 5, {'n': 2, 'livro': 'Livro', 'url': 'javascript:alert(1)'}]
    lido = documentos.le(faz('txt', 'oi', fontes=fontes))
    assert '[2] Livro' in lido and 'javascript' not in lido


# ---------- entender o pedido ----------


@pytest.mark.parametrize(
    'pedido, formato, texto',
    [
        ('cria um PDF sobre a história do café', 'pdf', 'Escreva um documento sobre a história do café'),
        ('você pode criar um pdf com 10 dicas?', 'pdf', 'Escreva um documento com 10 dicas?'),
        ('faz uma planilha de gastos do mês', 'xlsx', 'Escreva uma tabela de gastos do mês'),
        ('quero um doc.word sobre inflação', 'docx', 'Escreva um documento sobre inflação'),
        ('faça um resumo de fotossíntese em PDF', 'pdf', 'faça um resumo de fotossíntese'),
        ('cria um arquivo sobre abelhas', 'docx', 'Escreva um documento sobre abelhas'),
        ('cria um txt com a lista de compras', 'txt', 'Escreva um documento com a lista de compras'),
    ],
)  # fmt: skip
def test_pedido_com_assunto(pedido, formato, texto):
    achado = arquivos.entende(pedido)
    assert (achado.formato, achado.texto, achado.anterior) == (formato, texto, False)


@pytest.mark.parametrize(
    'pedido, formato',
    [
        ('passa isso para Word', 'docx'), ('cria um pdf', 'pdf'), ('salva a resposta em pdf', 'pdf'),
        ('transforma em pdf por favor', 'pdf'), ('coloca tudo num pdf', 'pdf'),
        ('passa essa resposta pra planilha', 'xlsx'), ('cria o pdf', 'pdf'),
    ],
)  # fmt: skip
def test_pedido_da_resposta_anterior(pedido, formato):
    achado = arquivos.entende(pedido)
    assert achado.formato == formato and achado.anterior


@pytest.mark.parametrize(
    'pedido',
    [
        'o que é um PDF?', 'como cria um PDF?', 'resume o PDF que guardei', 'faz um resumo do pdf',
        'escreva um código em python que cria um pdf', 'quero saber sobre o PDF da prova de ontem à tarde',
        'cria um mapa sobre abelhas', 'fala do excel', 'passa a limpo essa redação', 'oi',
        'quero um resumo de um pdf', 'dá para criar pdf?', 'explique o documento que mandei',
    ],
)  # fmt: skip
def test_nao_e_pedido_de_arquivo(pedido):
    assert arquivos.entende(pedido) is None


def test_o_cartao_ja_diz_o_formato():
    achado = arquivos.entende('a história do café', 'xlsx')
    assert achado == arquivos.Pedido('xlsx', 'a história do café', False)
    assert arquivos.entende('a história do café', 'exe') is None


# ---------- o encaixe na conversa ----------


def responde(monkeypatch, pergunta, **dados):
    recebido, saiu = {}, []

    def ia(texto, *_, **opcoes):
        recebido.update(opcoes, texto=texto)
        yield {'pedaco': '# Café\nTexto.'}
        yield {'fim': True, 'usadas': [], 'avisos': []}

    monkeypatch.setattr(resposta.conversa, 'ias', lambda: {'ias': ['nuvem/x'], 've': []})
    monkeypatch.setattr(resposta.turno, 'conversa', ia)
    monkeypatch.setattr(resposta.acervo, 'banco_parado', lambda: 'parado')
    pedido = Pedido('/conversar', {'pergunta': pergunta, 'ia': 'nuvem/x', **dados})
    resposta.responde(pedido, saiu.append)
    return recebido, saiu


def test_a_ia_escreve_e_a_tela_recebe_a_ordem_de_criar(monkeypatch):
    recebido, saiu = responde(monkeypatch, 'cria um PDF sobre café')
    assert recebido['texto'] == 'Escreva um documento sobre café' and not recebido['guia']
    assert 'VAI VIRAR UM ARQUIVO' in recebido['jeito']
    assert saiu[-2:] == [
        {'criar': {'formato': 'pdf', 'anterior': False}},
        {'fim': True, 'usadas': [], 'avisos': []},
    ]


def test_conversa_comum_continua_igual(monkeypatch):
    recebido, saiu = responde(monkeypatch, 'me fala do café')
    assert recebido['guia'] and 'ARQUIVO' not in recebido['jeito']
    assert not any('criar' in e for e in saiu)


def test_passar_a_anterior_nao_chama_a_ia(monkeypatch):
    recebido, saiu = responde(monkeypatch, 'passa isso para Word', hist=[{'q': 'a', 'r': 'b'}])
    assert not recebido and {'criar': {'formato': 'docx', 'anterior': True}} in saiu
    recebido, saiu = responde(monkeypatch, 'cria um pdf')
    assert not recebido and 'Sobre o que' in saiu[0]['pedaco']
    assert not any('criar' in e for e in saiu)
