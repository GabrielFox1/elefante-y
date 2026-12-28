"""Arquivos na conversa (anexos.py): ler cada tipo, escolher os pedaços certos e responder a partir deles."""

import base64
import io
import json
import zipfile

import anexos
import arquivos
import pytest


@pytest.fixture(autouse=True)
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(anexos, 'PASTA', tmp_path / 'anexos')


def poe(nome, dados):
    dados = dados.encode() if isinstance(dados, str) else dados
    return anexos.guarda(nome, base64.b64encode(dados).decode())


def pdf_com(*paginas):
    """Um PDF mínimo, com uma frase em cada página."""
    objetos = ['<</Type/Catalog/Pages 2 0 R>>', '']
    filhos = []
    objetos.append('<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>')
    for frase in paginas:
        desenho = f'BT /F1 14 Tf 40 700 Td ({frase}) Tj ET'
        objetos.append(f'<</Length {len(desenho)}>>stream\n{desenho}\nendstream')
        objetos.append(
            f'<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]/Contents {len(objetos)} 0 R'
            '/Resources<</Font<</F1 3 0 R>>>>>>'
        )
        filhos.append(f'{len(objetos)} 0 R')
    objetos[1] = f'<</Type/Pages/Count {len(filhos)}/Kids[{" ".join(filhos)}]>>'
    saida, lugares = b'%PDF-1.4\n', []
    for n, objeto in enumerate(objetos, 1):
        lugares.append(len(saida))
        saida += f'{n} 0 obj\n{objeto}\nendobj\n'.encode('latin-1')
    tabela = len(saida)
    saida += f'xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n'.encode()
    saida += b''.join(b'%010d 00000 n \n' % lugar for lugar in lugares)
    saida += f'trailer<</Size {len(objetos) + 1}/Root 1 0 R>>\nstartxref\n{tabela}\n%%EOF'.encode()
    return saida


def do_formato(formato, texto):
    """O mesmo arquivo que a ferramenta Criar arquivo entrega."""
    documento = arquivos.Documento('Contrato', arquivos.le(texto), texto)
    return {'docx': arquivos.word, 'xlsx': arquivos.excel}[formato](documento)


TEXTO = '# Contrato\n\nO aluguel vence no dia 17 de cada mês.\n\n| Item | Valor |\n|---|---|\n| Luz | 90 |'


@pytest.mark.parametrize('formato', ['docx', 'xlsx'])
def test_le_word_e_excel(formato):
    cartao = poe(f'contrato.{formato}', do_formato(formato, TEXTO))
    achados, avisos = anexos.fontes([cartao['id']], 'quanto é a luz?')
    assert 'Luz' in achados[0]['texto'] and '90' in achados[0]['texto']
    assert achados[0]['livro'] == f'contrato.{formato}' and not avisos


def test_le_slides():
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, 'w') as z:
        a = 'http://schemas.openxmlformats.org/drawingml/2006/main'
        z.writestr(
            'ppt/slides/slide1.xml',
            f'<s xmlns:a="{a}"><a:p><a:r><a:t>Meta de 2027</a:t></a:r></a:p></s>',
        )
    achados, _ = anexos.fontes([poe('aula.pptx', memoria.getvalue())['id']], 'qual a meta?')
    assert 'Meta de 2027' in achados[0]['texto']


def test_pdf_diz_a_pagina():
    paginas = [f'Assunto comum da pagina {n}, com texto de enchimento.' for n in range(1, 4)]
    paginas[1] = 'A multa por atraso no pagamento custa 350 reais.'
    cartao = poe('contrato.pdf', pdf_com(*paginas))
    achados, _ = anexos.fontes([cartao['id']], 'quanto custa a multa?', cabe=100)
    assert [f['livro'] for f in achados] == ['contrato.pdf (página 2)']
    assert '350' in achados[0]['texto']


@pytest.mark.parametrize(
    'nome, dados, espera',
    [
        ('conta.py', 'def soma(a, b):\n    return a + b', 'return a + b'),
        ('dados.json', '{"cidade": "Olinda"}', 'Olinda'),
        ('antigo.txt', 'São João'.encode('cp1252'), 'São João'),
        ('gastos.csv', 'item;valor\nluz;90', 'luz\t90'),
        (
            'pagina.html',
            '<html><head><style>x{}</style></head><body><p>Olá <b>mundo</b></p>',
            'Olá mundo',
        ),
        ('sem-nome', 'só texto', 'só texto'),
    ],
)
def test_le_outros_tipos(nome, dados, espera):
    achados, _ = anexos.fontes([poe(nome, dados)['id']], 'o que é?')
    assert espera in achados[0]['texto']


@pytest.mark.parametrize(
    'nome, dados, aviso',
    [
        ('velho.doc', b'\xd0\xcf\x11\xe0', 'salve como .docx'),
        ('foto.png', b'\x89PNG', 'botão Imagem'),
        ('jogo.exe', b'MZ\0\0\0', 'Ainda não sei ler'),
        ('vazio.txt', b'', 'vazio'),
        ('branco.txt', b'  \n ', 'Não achei texto'),
        ('quebrado.docx', b'PK nada', 'quebrado'),
        ('quebrado.pdf', b'%PDF-1.4 nada', 'Não consegui ler'),
    ],
)
def test_explica_o_que_nao_le(nome, dados, aviso):
    with pytest.raises(ValueError, match=aviso):
        poe(nome, dados)


def test_arquivo_grande_vai_pelas_partes_da_pergunta():
    texto = '\n'.join(f'Linha {n} fala de coisas comuns do dia.' for n in range(3000))
    texto = texto.replace('Linha 2500 fala', 'O gerador diesel da linha 2500 fala')
    cartao = poe('grande.txt', texto)
    achados, avisos = anexos.fontes([cartao['id']], 'o que diz do gerador diesel?')
    assert any('gerador diesel' in f['texto'] for f in achados)
    assert sum(len(f['texto']) for f in achados) <= anexos.CABE
    assert 'só as partes' in avisos[0]


def test_resumo_do_arquivo_grande_passa_por_todas_as_partes():
    cartao = poe('livro.txt', '\n'.join(f'Fato numero {n} do livro.' for n in range(2500)))
    achados, avisos = anexos.fontes([cartao['id']], 'resuma este arquivo')
    ultimo = achados[-1]['texto']
    assert 'Fato numero 2499' in ultimo and 'resumi cada parte' in avisos[0]
    andamento = list(anexos.resume(achados, lambda mensagens, limite, esquema: 'resumo curto'))
    assert len(andamento) == len(achados) and {f['texto'] for f in achados} == {'resumo curto'}


def test_avisa_quando_so_leu_o_comeco():
    cartao = poe('enorme.txt', 'palavra comum\n' * 40_000)
    achados, avisos = anexos.fontes([cartao['id']], 'resuma')
    assert len(achados) == anexos.MAIS_PARTES and 'só o começo' in avisos[0]


def test_varios_arquivos_e_id_ruim():
    um, dois = poe('a.txt', 'texto a')['id'], poe('b.txt', 'texto b')['id']
    achados, avisos = anexos.fontes([um, dois, '../../senha', '1' * 19], 'compare')
    assert [f['livro'] for f in achados] == ['a.txt', 'b.txt'] and len(avisos) == 2


def test_texto_velho_e_apagado(monkeypatch):
    velho = poe('a.txt', 'texto')['id']
    monkeypatch.setattr(anexos, 'GUARDADO_POR', -1)
    novo = poe('b.txt', 'texto')['id']
    assert anexos.abre(velho) is None and anexos.abre(novo)


def test_a_ia_recebe_o_arquivo(monkeypatch):
    """A conversa inteira, com IA de mentira: sem pesquisa e com o rótulo certo."""
    import conversa as cv
    import turno

    cartao = poe('nota.txt', 'A reunião é na sala 12.')
    recebido = []

    def chama(ia, mensagens, limite, fluxo, *resto):
        recebido.append(mensagens)
        return io.BytesIO(
            json.dumps({'message': {'content': 'Na sala 12 [1].'}, 'done': True}).encode() + b'\n'
        )

    monkeypatch.setattr(cv, 'chama', chama)
    monkeypatch.setattr(cv, 'acordada', lambda ia: True)
    monkeypatch.setattr(turno.perguntar, 'ocupada', lambda ia: '')

    def proibido(*_, **__):
        pytest.fail('não era para procurar')

    eventos = list(
        turno.conversa(
            'onde é a reunião?',
            'ia',
            proibido,
            proibido,
            [],
            net=True,
            guia='guia',
            arquivos=[cartao['id']],
        )
    )
    pergunta = recebido[-1][-1]['content']
    assert 'ARQUIVO QUE A PESSOA MANDOU: nota.txt' in pergunta and 'sala 12' in pergunta
    # uma pergunta para ver se é socorro, outra para responder
    assert len(recebido) == 2 and eventos[-1]['usadas'] == [1]
