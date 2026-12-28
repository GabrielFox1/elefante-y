"""Defeitos que já aconteceram: placa pequena, proxy, disco cheio, dois cliques, arquivo preso.

Sem IA, sem internet e sem tocar nos dados da pessoa. O instalador tem arquivo próprio.
"""

import contextlib
import errno
import hashlib
import http.server
import io
import json
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from pathlib import Path
from types import SimpleNamespace

import acervo
import adicionar
import atualizar
import biblioteca
import conversas
import disco
import documentos
import problemas
import pytest
import resposta
import servidor
import turno

RAIZ = Path(__file__).parents[2]
CHEIO = OSError(errno.ENOSPC, 'No space left on device')


@contextlib.contextmanager
def no_ar(responde):
    """Um site de mentira. responde(atendente) escreve a resposta."""

    class Atende(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            responde(self)

        do_POST = do_GET

    site = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Atende)
    threading.Thread(target=site.serve_forever, daemon=True).start()
    try:
        yield f'http://127.0.0.1:{site.server_port}'
    finally:
        site.shutdown()
        site.server_close()


def manda(atendente, corpo, tamanho=None):
    atendente.send_response(200)
    atendente.send_header('Content-Length', str(tamanho or len(corpo)))
    atendente.end_headers()
    atendente.wfile.write(corpo)


# ---------- placa pequena ----------


def poe_placa(monkeypatch, livre, inteira):
    valores = {'memory.free': livre, 'memory.total': inteira}

    def nvidia(comando, **_):
        pedidos = comando[1].split('=')[1].split(',')
        return SimpleNamespace(stdout=', '.join(str(valores[x]) for x in pedidos) + '\n')

    monkeypatch.setattr(problemas.subprocess, 'run', nvidia)
    monkeypatch.setattr(problemas, 'carregada', lambda _: False)


def espera_a_vez():
    voltas = problemas.pede_a_vez('http://x', ate=0.05, passo=0.01)
    avisos = []
    return resposta.solta_tudo(avisos.append, voltas), avisos


@pytest.mark.parametrize('livre, inteira', [(1900, 2048), (2400, 4096), (100, 4096)])
def test_placa_pequena_nunca_faz_esperar(monkeypatch, tmp_path, livre, inteira):
    monkeypatch.setattr(problemas, 'PEDIDO', tmp_path / 'pedido.txt')
    poe_placa(monkeypatch, livre, inteira)
    assert espera_a_vez() == (True, [])


def test_placa_grande_e_ocupada_ainda_faz_esperar(monkeypatch, tmp_path):
    monkeypatch.setattr(problemas, 'PEDIDO', tmp_path / 'pedido.txt')
    poe_placa(monkeypatch, 700, 6144)
    liberou, avisos = espera_a_vez()
    assert not liberou and avisos


@pytest.mark.parametrize('livre, inteira, da', [(3500, 4096, True), (3500, 6144, False)])
def test_pronto_com_placa_pequena(monkeypatch, livre, inteira, da):
    def ollama(a):
        manda(a, json.dumps({'models': [] if 'ps' in a.path else [{'name': 'g'}]}).encode())

    poe_placa(monkeypatch, livre, inteira)
    de_verdade = problemas.livre
    monkeypatch.setattr(problemas, 'livre', lambda: (de_verdade()[0], 12000))
    with no_ar(ollama) as endereco:
        assert problemas.pronto(endereco, 'g')['ok'] is da


# ---------- proxy ----------


@pytest.mark.parametrize('excecoes', ['', '<local>'])
def test_proxy_do_windows_nao_pega_o_que_e_deste_pc(monkeypatch, excecoes):
    import rede

    monkeypatch.setattr(urllib.request, 'getproxies_environment', dict)
    monkeypatch.setattr(
        rede,
        'regra_do_windows',
        lambda host: urllib.request._proxy_bypass_winreg_override(host, excecoes),
    )
    passou = []

    def proxy(a):
        passou.append(a.path)
        manda(a, b'proxy')

    with no_ar(proxy) as do_proxy, no_ar(lambda a: manda(a, b'direto')) as local:
        abre = urllib.request.build_opener(urllib.request.ProxyHandler({'http': do_proxy})).open
        assert abre(local, timeout=5).read() == b'direto'
        assert abre(local.replace('127.0.0.1', 'localhost'), timeout=5).read() == b'direto'
        assert abre('http://site.invalid/a', timeout=5).read() == b'proxy'
    assert passou == ['http://site.invalid/a']


def test_quem_liga_o_programa_carrega_a_regra_do_proxy():
    for arquivo in ('servidor.py', 'abrir.pyw'):
        codigo = (RAIZ / 'ferramentas/telinha' / arquivo).read_text('utf-8')
        assert '\nimport rede' in codigo


# ---------- disco ----------


def test_anotar_o_defeito_nunca_da_defeito(monkeypatch):
    def abre(*_, **__):
        raise CHEIO

    monkeypatch.setattr(resposta, 'ERROS', SimpleNamespace(open=abre))
    resposta.anota_defeito(ValueError('x'))


def test_disco_cheio_tem_aviso_proprio(monkeypatch):
    enviado = []
    monkeypatch.setattr(resposta, 'anota_defeito', lambda _: None)
    tela = SimpleNamespace(envia_json=lambda codigo, dados: enviado.append(dados))
    servidor.Atendente.defeito(tela, CHEIO)
    assert enviado[0]['aviso'].startswith('O disco está cheio')
    assert problemas.tipo(CHEIO) == problemas.tipo(OSError(112, 'x')) == 'disco'


def test_disco_cheio_nao_deixa_nota_pela_metade(monkeypatch, tmp_path):
    monkeypatch.setattr(acervo, 'NOTAS', tmp_path)
    grava = Path.write_text

    def enche(self, texto, *a, **k):
        grava(self, texto[:3], *a, **k)
        raise CHEIO

    monkeypatch.setattr(Path, 'write_text', enche)
    with pytest.raises(OSError):
        acervo.guarda('Nota', 'conteúdo importante')
    assert not list(tmp_path.iterdir())


# ---------- conversas ----------


@pytest.fixture
def pasta_de_conversas(monkeypatch, tmp_path):
    monkeypatch.setattr(conversas, 'D', tmp_path)
    return tmp_path


def test_mudar_o_nome_nao_apaga_a_resposta_que_chega(monkeypatch, pasta_de_conversas):
    qual = '1700000000000'
    uma, duas = {'id': '1', 'q': 'a', 'r': 'b'}, {'id': '2', 'q': 'c', 'r': 'd'}
    conversas.guarda(qual, [uma], 'T', [])
    le = conversas.abre

    def le_devagar(i):
        d = le(i)
        time.sleep(0.3)
        return d

    monkeypatch.setattr(conversas, 'abre', le_devagar)
    muda = threading.Thread(target=conversas.muda, args=(qual, None, 'F'))
    muda.start()
    time.sleep(0.1)
    conversas.guarda(qual, [uma, duas], '', ['1', '2'])
    muda.join()
    d = le(qual)
    assert len(d['msgs']) == 2 and d['pasta'] == 'F'


def test_conversa_presa_por_pouco_tempo_e_guardada(pasta_de_conversas):
    qual = '1700000000000'
    conversas.guarda(qual, [{'id': '1', 'q': 'a'}])
    preso = (pasta_de_conversas / f'{qual}.json').open('rb')
    threading.Timer(0.5, preso.close).start()
    assert conversas.guarda(qual, [{'id': '1', 'q': 'a'}, {'id': '2', 'q': 'b'}])['ok']


def test_conversa_comprida_avisa(pasta_de_conversas):
    msgs = [{'id': str(n), 'q': 'x'} for n in range(1, 206)]
    assert '200 mensagens' in conversas.guarda('1700000000000', msgs)['aviso']
    assert 'aviso' not in conversas.guarda('1700000000001', msgs[:200])


# ---------- uma porta, um programa ----------


def test_so_um_programa_por_porta(monkeypatch):
    primeiro = servidor.pega_a_porta(0)
    porta = primeiro.server_port
    monkeypatch.setitem(servidor.VERSAO, 'porta', porta)
    monkeypatch.setattr(servidor.atualizar, 'limpa', lambda: pytest.fail('mexeu nos arquivos'))
    try:
        assert servidor.main() is None  # sai sem erro
    finally:
        primeiro.server_close()
    segundo = servidor.pega_a_porta(porta, 5)
    assert segundo
    segundo.server_close()


# ---------- baixar ----------


def test_ollama_pode_ficar_calado_conferindo(monkeypatch):
    prazos = []

    def abre(_, timeout, **__):
        prazos.append(timeout)
        return io.BytesIO(b'{"status":"success"}\n')

    monkeypatch.setattr(adicionar.urllib.request, 'urlopen', abre)
    adicionar.modelo({'modelo': 'x'}, {})
    adicionar.abre('https://site')
    assert prazos == [900, 60]


def baixa_ferramenta(monkeypatch, tmp_path, solta_em):
    """Instala um zip com um arquivo preso pelo "antivírus" durante solta_em segundos."""
    pacote = io.BytesIO()
    with zipfile.ZipFile(pacote, 'w') as z:
        z.writestr('mod/a.pyd', 'x' * 1000)
    dados = pacote.getvalue()
    monkeypatch.setattr(adicionar, 'PECAS', tmp_path)
    monkeypatch.setattr(adicionar, 'abre', lambda *_: io.BytesIO(dados))
    extrai, presos = zipfile.ZipFile.extractall, []

    def extrai_e_prende(self, onde):
        extrai(self, onde)
        presos.append((Path(onde) / 'mod/a.pyd').open('rb'))
        if solta_em:
            threading.Timer(solta_em, presos[0].close).start()

    monkeypatch.setattr(zipfile.ZipFile, 'extractall', extrai_e_prende)
    arquivo = {
        'url': adicionar.OFICIAIS[0] + 'x.zip',
        'tam': len(dados),
        'sha256': hashlib.sha256(dados).hexdigest(),
    }
    andamento = {'vivo': True, 'feito': 0, 'total': 0}
    adicionar.trabalha({'id': 'av', 'tipo': 'pecas', 'arquivos': [arquivo]}, andamento)
    presos[0].close()
    return andamento.get('erro')


def test_antivirus_que_solta_logo_nao_atrapalha(monkeypatch, tmp_path):
    assert baixa_ferramenta(monkeypatch, tmp_path, 0.5) is None
    assert (tmp_path / 'av/mod/a.pyd').exists()


def test_arquivo_preso_nao_culpa_a_internet(monkeypatch, tmp_path):
    relogio = SimpleNamespace(monotonic=iter(range(0, 1000, 6)).__next__, sleep=lambda _: None)
    monkeypatch.setattr(disco, 'time', relogio)
    assert baixa_ferramenta(monkeypatch, tmp_path, 0) == disco.PRESO


@pytest.mark.parametrize(
    'erro, texto',
    [
        (urllib.error.URLError('x'), 'A internet caiu'),
        (TimeoutError(), 'A internet caiu'),
        (ConnectionResetError(), 'A internet caiu'),
        (CHEIO, 'O disco está cheio'),
    ],
)
def test_cada_erro_com_o_seu_nome(monkeypatch, erro, texto):
    def pecas(*_):
        raise erro

    monkeypatch.setattr(adicionar, 'pecas', pecas)
    andamento = {}
    adicionar.trabalha({'tipo': 'pecas'}, andamento)
    assert andamento['erro'].startswith(texto)


def test_dois_cliques_em_atualizar(monkeypatch):
    foi, trabalhos = [], []

    def ve(_):
        foi.append(1)
        time.sleep(0.3)
        return {'tem': True}

    monkeypatch.setattr(atualizar, 've', ve)
    monkeypatch.setattr(atualizar, 'trabalha', trabalhos.append)
    monkeypatch.setitem(atualizar.A, 'vivo', False)
    cliques = [threading.Thread(target=atualizar.comeca) for _ in range(2)]
    for c in cliques:
        c.start()
    for c in cliques:
        c.join()
    assert len(foi) == 1 and atualizar.A['vivo']


def test_atualizar_sem_versao_nova_pode_tentar_de_novo(monkeypatch):
    monkeypatch.setattr(atualizar, 've', lambda _: {'tem': False, 'aviso': 'Nada novo.'})
    monkeypatch.setitem(atualizar.A, 'vivo', False)
    for _ in range(2):
        with pytest.raises(ValueError, match='Nada novo'):
            atualizar.comeca()


@pytest.mark.parametrize('anunciado, inteiro', [(1_000_000, False), (200_005, True)])
def test_pdf_cortado_na_rede_nao_entra(monkeypatch, tmp_path, anunciado, inteiro):
    pdf = b'%PDF-' + b'x' * 200_000
    monkeypatch.setattr(biblioteca, 'FICA', tmp_path)
    monkeypatch.setattr(biblioteca, 'dentro', lambda *_: True)
    monkeypatch.setattr(biblioteca.NET, 'publico', lambda _: True)
    direto = urllib.request.build_opener()
    with no_ar(lambda a: manda(a, pdf, anunciado)) as site:
        abridor = SimpleNamespace(open=lambda *_, **__: direto.open(site, timeout=5))
        monkeypatch.setattr(biblioteca.urllib.request, 'build_opener', lambda *_: abridor)
        if inteiro:
            assert biblioteca.baixa('https://x.br/a.pdf', lambda _: 'guardou') == 'guardou'
            return
        with pytest.raises(ValueError, match='incompleto'):
            biblioteca.baixa('https://x.br/a.pdf', lambda _: pytest.fail('guardou'))
    assert not list(tmp_path.iterdir())


# ---------- ler documentos ----------


def test_texto_cortado_e_avisado(monkeypatch, tmp_path):
    monkeypatch.setattr(documentos, 'MAX_TEXTO', 1000)
    monkeypatch.setattr(acervo, 'guarda', lambda *_: {'ok': True})
    for nome, letras in (('grande', 1500), ('normal', 500)):
        (tmp_path / f'{nome}.txt').write_text('a' * letras, 'utf-8')
    assert 'só o começo' in acervo.guarda_pdf([tmp_path / 'grande.txt'])['aviso']
    assert 'só o começo' not in acervo.guarda_pdf([tmp_path / 'normal.txt'])['aviso']


def test_emoji_em_rtf(tmp_path):
    f = tmp_path / 'a.rtf'
    f.write_bytes(rb'{\rtf1 oi \u-10179?\u-8704? fim \u-10179? x}')
    texto = documentos.le(f)
    assert '\U0001f600' in texto and texto.encode('utf-8')


def test_planilha_que_repete_um_texto_enorme(tmp_path):
    """Um texto de 1 MB em 400 células da mesma linha: 400 MB se ninguém limitar."""
    import tracemalloc

    casa = '<c t="s"><v>0</v></c>'
    f = tmp_path / 'a.xlsx'
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('xl/sharedStrings.xml', f'<sst><si><t>{"a" * 10**6}</t></si></sst>')
        z.writestr('xl/workbook.xml', '<workbook><sheet name="A" id="r1"/></workbook>')
        rel = '<r><Relationship Id="r1" Target="s.xml"/></r>'
        z.writestr('xl/_rels/workbook.xml.rels', rel)
        z.writestr('xl/s.xml', f'<s><row>{casa * 400}</row></s>')
    tracemalloc.start()
    texto = documentos.le(f)
    pico = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert texto.endswith(documentos.CORTADO) and pico < 30_000_000


# ---------- banco ----------


@pytest.fixture
def banco(monkeypatch, tmp_path):
    """Um banco de mentira no lugar do da pessoa."""
    caminho = tmp_path / 'demonstracao.banco'
    monkeypatch.setattr(acervo, 'BANCO', caminho)
    monkeypatch.setattr(acervo, 'NOTAS', tmp_path / 'notas')
    monkeypatch.setattr(acervo, 'PARADO', {'aviso': '', 'arrumando': False})
    monkeypatch.setattr(acervo, 'MAPA', {})
    monkeypatch.setattr(acervo, 'PALAVRAS', {})
    return caminho


def poe_no_banco(caminho, programa, nome, texto):
    f = caminho.with_name(nome + '.txt')
    f.write_text(texto, 'utf-8', newline='\n')
    comando = [sys.executable, '-X', 'utf8', str(programa), str(caminho), 'guardar', str(f)]
    subprocess.run(comando, check=True, capture_output=True)


def test_banco_de_formato_antigo_e_atualizado_sozinho(banco):
    antigo = acervo.BANCO_PY.parent / 'antigos/v10/banco.py'
    poe_no_banco(banco, antigo, 'gato', 'O gato azul subiu no telhado da casa velha.')
    assert acervo.Y.formato(str(banco)) == 10
    trabalho = acervo.confere_banco()
    with pytest.raises(acervo.BancoParado, match='jeito novo'):
        acervo.fichas()
    trabalho.join(60)
    assert not acervo.banco_parado()
    assert [x[1] for x in acervo.fichas()] == ['gato']
    assert banco.with_name(banco.name + '.v10-antes').exists()


@pytest.mark.parametrize('formato, aviso', [(3, 'Nada se perdeu'), (99, 'versão mais nova')])
def test_banco_que_nao_da_para_atualizar_explica(banco, formato, aviso):
    import sqlite3

    poe_no_banco(banco, acervo.BANCO_PY, 'gato', 'O gato azul.')
    c = sqlite3.connect(banco)
    c.execute(f'pragma user_version={formato}')
    c.commit()
    c.close()
    if trabalho := acervo.confere_banco():
        trabalho.join(60)
    assert aviso in acervo.banco_parado()
    with pytest.raises(acervo.BancoParado):
        acervo.guarda('a', 'b')
    assert not acervo.NOTAS.exists()


def test_banco_no_formato_certo_nao_e_tocado(banco):
    poe_no_banco(banco, acervo.BANCO_PY, 'gato', 'O gato azul.')
    antes = banco.read_bytes()
    assert acervo.confere_banco() is None and banco.read_bytes() == antes


def test_ler_um_trecho_conta_como_uso(banco):
    """Texto em uso não pode ser tratado como parado."""
    poe_no_banco(banco, acervo.BANCO_PY, 'gato', 'O gato azul.\nSubiu no telhado.\n')
    b = acervo.abre_banco()
    b.c.execute('delete from uso')
    b.fecha()
    assert acervo.linhas(1, 1, 2) == ['O gato azul.', 'Subiu no telhado.']
    b = acervo.abre_banco()
    assert b.c.execute('select count(*) from uso').fetchone()[0] == 1
    b.fecha()


def test_mapa_so_conta_o_texto_que_chegou(banco, monkeypatch):
    poe_no_banco(banco, acervo.BANCO_PY, 'gato', 'gato gato telhado telhado Árvore árvore')
    poe_no_banco(banco, acervo.BANCO_PY, 'sol', 'sol painel painel energia energia')
    contados, conta = [], acervo.conta_palavras
    monkeypatch.setattr(acervo, 'conta_palavras', lambda t: contados.append(t) or conta(t))
    acervo.mapa()
    assert len(contados) == 2
    poe_no_banco(banco, acervo.BANCO_PY, 'lua', 'painel painel energia energia lunar')
    guardado = acervo.mapa()
    assert len(contados) == 3
    acervo.MAPA.clear()
    acervo.PALAVRAS.clear()
    assert acervo.mapa() == guardado


# ---------- a IA procura quando a pessoa manda ----------


def test_plano_nao_desliga_os_textos_que_a_pessoa_pediu(monkeypatch):
    """Já falhou: a IA dizia que procurou sem ter procurado."""
    plano = {'textos': False, 'procurar': False, 'estudo': False}
    monkeypatch.setattr(turno.cv, 'planeja', lambda *_: dict(plano))
    pedido = turno.Turno('o que meus textos falam de foguetes?', 'x', None, None, [])
    pedido.planeja()
    assert pedido.plano['textos'] and pedido.plano['procurar']
    comum = turno.Turno('obrigado', 'x', None, None, [])
    comum.planeja()
    assert not comum.plano['textos'] and not comum.plano['procurar']


def test_nao_diz_que_procurou_se_nao_procurou():
    t = turno.Turno('resuma o vídeo e os meus textos', 'x', None, None, [])
    assert 'procurou nos textos' not in t.mensagem()['content']
    t.poe_textos([])
    assert 'procurou nos textos' in t.mensagem()['content']


# ---------- achados da equipe Opus e da Haiku, 26/12/2026 ----------


@pytest.fixture
def conversas_daqui(tmp_path, monkeypatch):
    import conversas

    monkeypatch.setattr(conversas, 'D', tmp_path)
    return conversas


UM, OUTRO, NOVA = ({'id': str(n), 'q': f'pergunta {n}', 'r': 'r'} for n in (1, 2, 3))
QUAL = '1700000000000'


def test_arquivo_preso_nao_apaga_a_conversa(conversas_daqui, monkeypatch):
    c = conversas_daqui
    c.guarda(QUAL, [UM, OUTRO], 'Título')
    le, presas = type(c.D).read_text, iter([True, True])

    def preso(self, *a, **k):
        if self.name == f'{QUAL}.json' and next(presas, False):
            raise PermissionError
        return le(self, *a, **k)

    monkeypatch.setattr(type(c.D), 'read_text', preso)
    c.guarda(QUAL, [UM, NOVA], viu=['1'])
    assert [m['id'] for m in c.abre(QUAL)['msgs']] == ['1', '2', '3'] and c.abre(QUAL)[
        'titulo'
    ] == 'Título'


def test_arquivo_preso_demais_avisa_em_vez_de_gravar(conversas_daqui, monkeypatch):
    c = conversas_daqui
    c.guarda(QUAL, [UM])
    monkeypatch.setattr(
        type(c.D), 'read_text', lambda *a, **k: (_ for _ in ()).throw(PermissionError())
    )
    with pytest.raises(ValueError, match='Outro programa'):
        c.guardada(c.arq(QUAL), segundos=0)


def test_trazer_de_volta_junta_com_a_que_continuou(conversas_daqui):
    c = conversas_daqui
    c.guarda(QUAL, [UM, OUTRO])
    c.apaga(QUAL)
    c.guarda(QUAL, [NOVA])  # outra janela ainda estava aberta
    c.volta(QUAL)
    assert [m['id'] for m in c.abre(QUAL)['msgs']] == ['1', '2', '3'] and not c.apagadas()


def test_apagar_para_sempre_so_mexe_na_lixeira(conversas_daqui):
    c = conversas_daqui
    c.guarda(QUAL, [UM])
    c.apaga_para_sempre(QUAL)
    assert c.abre(QUAL)
    c.apaga(QUAL)
    c.apaga_para_sempre(QUAL)
    assert not c.apagadas()


@pytest.mark.parametrize(
    'dito, contem',
    [
        ('n', 'Não explique isso'),
        ('quero', 'Minha resposta: quero'),
        ('pode ser', 'Minha resposta: pode ser'),
    ],
)
def test_resposta_curta_nao_reabre_o_assunto(dito, contem):
    import turno

    junto = turno.junta_com_a_anterior(
        dito, [{'q': 'fotossíntese', 'r': 'Oi. Quer que eu explique?'}]
    )
    assert contem in junto and junto.startswith('Quer que eu explique?')


def test_resposta_de_exercicio_nao_vira_conta(monkeypatch):
    import turno

    monkeypatch.setattr(turno.cv, 'calculo', lambda *_: pytest.fail('não era conta'))
    monkeypatch.setattr(turno.cv, 'duvida', lambda *_: None)
    vez = turno.Turno(
        '12/5', 'ia', None, None, [], hist=[{'q': 'x', 'r': 'Quanto é 1/4 + 1/6?'}], guia='g'
    )
    list(vez.entende())


def test_falta_de_ar_manda_ligar_para_o_samu():
    import caminhos

    assert caminhos.pensa('não consigo respirar direito', [], None)['tipo'] == 'risco'
    corpo = caminhos.instrucao(caminhos.pensa('não consigo respirar direito', [], None))
    assert caminhos.EMERGENCIA in corpo


def test_dor_emocional_comeca_pelo_cvv_e_sem_botao_inventado(monkeypatch):
    import caminhos
    import turno

    pensado = caminhos.pensa('não aguento mais viver assim', [], None)
    assert caminhos.EMERGENCIA not in caminhos.instrucao(pensado)
    monkeypatch.setattr(
        turno.cv, 'respostas_prontas', lambda *_: pytest.fail('a IA não inventa botão aqui')
    )
    vez = turno.Turno('x', 'ia', None, None, [])
    vez.pensado, vez.resposta = pensado, 'Você está em segurança agora?'
    assert {'respostas': caminhos.EM_SEGURANCA} in list(vez.termina())


def test_o_instalador_leva_todos_os_dados():
    from pathlib import Path

    raiz = Path(__file__).parents[2]
    montar = (raiz / 'distribuicao/montar.py').read_text('utf-8')
    for arquivo in (raiz / 'ferramentas/telinha').glob('*.json'):
        assert arquivo.name in montar, arquivo.name


SEM_ID_1, SEM_ID_2 = {'q': 'antiga 1', 'r': 'a'}, {'q': 'antiga 2', 'r': 'b'}


def test_juntar_nao_perde_mensagem_antiga_sem_id(conversas_daqui):
    c = conversas_daqui
    c.guarda(QUAL, [SEM_ID_1, UM])
    c.apaga(QUAL)
    c.guarda(QUAL, [SEM_ID_2, NOVA])
    c.volta(QUAL)
    assert {m['q'] for m in c.abre(QUAL)['msgs']} == {
        'antiga 1',
        'antiga 2',
        'pergunta 1',
        'pergunta 3',
    }


def test_apagar_de_novo_junta_na_lixeira_e_em_ordem(conversas_daqui):
    c = conversas_daqui
    c.guarda(QUAL, [UM, NOVA])
    c.apaga(QUAL)
    c.guarda(QUAL, [OUTRO])
    c.apaga(QUAL)
    c.volta(QUAL)
    assert [m['id'] for m in c.abre(QUAL)['msgs']] == ['1', '2', '3']


@pytest.mark.parametrize('lixo', ['{"tit', '[]', 'null', '{"msgs": null}'])
def test_conversa_estragada_nao_derruba_nem_some(conversas_daqui, lixo):
    c = conversas_daqui
    c.guarda(QUAL, [UM])
    c.apaga(QUAL)
    for _ in range(2):
        c.arq(QUAL).write_text(lixo, 'utf-8')
        c.guarda(QUAL, [NOVA])
    c.arq(QUAL).write_text(lixo, 'utf-8')
    c.volta(QUAL)
    assert [m['id'] for m in c.abre(QUAL)['msgs']] == ['1']
    assert len(list(c.D.glob('*.estragada'))) == 3


def test_violencia_comeca_pelo_190_e_180():
    import caminhos

    pensado = caminhos.pensa('meu marido me bateu ontem de novo', [], None)
    assert caminhos.CHAME_AJUDA in caminhos.instrucao(pensado)
