"""Servidor local do programa. Só atende este computador (127.0.0.1).

Cada endereço é uma função marcada com @leitura (GET) ou @acao (POST). A função recebe o Pedido e
devolve o que vira JSON. Para recusar, ela levanta Recusa(código); um ValueError vira aviso na tela.
Os textos guardados ficam em acervo.py e a conversa com a IA em resposta.py.
"""

import html
import http.server
import json
import os
import re
import socket
import struct
import time
import urllib.parse
from pathlib import Path

import adicionar
import anexos
import arquivos
import atualizar
import biblioteca
import conversa
import conversas
import disco
import estudar
import fontes
import fundo
import guia
import iapronta
import escolhas
import icone_janela
import ligacoes
import nuvem
import pacotes
import perguntar
import problemas
import leitura_previa
import porta as PT
import rede  # noqa: F401  (basta importar: tira do proxy o que é deste PC)
import resposta
import sites
from acervo import (
    BANCO,
    BANCO_PY,
    PARADO,
    RAIZ,
    VERSAO,
    BancoParado,
    buscar,
    colunas,
    confere_banco,
    consulta,
    desfaz_mapa,
    escolhe_pdf,
    fichas,
    guarda,
    guarda_pdf,
    linhas,
    mapa,
    roda,
    textos_apagados,
    titulos,
    traduz,
)
from versao import le as le_versao

__all__ = ['buscar', 'colunas', 'desfaz_mapa', 'guarda', 'linhas', 'mapa', 'titulos']

AQUI = Path(__file__).parent
LIGADO_EM = time.time()
MAIOR_PEDIDO = 9_000_000
MAIOR_ANEXO = anexos.MAIOR * 4 // 3 + 10_000  # em base64 cresce um terço
MUSICA_DA_PESSOA = RAIZ / 'bancos/som/super-ultra.mp3'  # não vai no instalador
EFEITOS = AQUI / 'poder.mp3'
NAO_ENTENDI = 'Não entendi o pedido.'

LEITURAS = {}
ACOES = {}


class Recusa(Exception):
    """O pedido não será atendido; o código é o do HTTP (400, 404...)."""

    def __init__(self, codigo):
        super().__init__(codigo)
        self.codigo = codigo


class Arquivo:
    """Resposta que não é JSON: a página ou o som."""

    def __init__(self, conteudo, tipo):
        self.conteudo, self.tipo = conteudo, tipo


class Pedido:
    """Os dados de um pedido, já com o cuidado de tipo que a tela não garante."""

    def __init__(self, caminho, dados):
        self.caminho, self.dados = caminho, dados

    def texto(self, campo):
        return str(self.dados.get(campo, ''))

    def lista(self, campo):
        valor = self.dados.get(campo)
        return valor if isinstance(valor, list) else []

    def ligado(self, campo):
        return self.dados.get(campo) is True


def leitura(caminho, fora=()):
    """Marca a função que responde a um GET. fora: modos em que o endereço não existe."""

    def marca(funcao):
        LEITURAS[caminho] = (funcao, fora)
        return funcao

    return marca


def acao(*caminhos, fora=()):
    """Marca a função que responde a um POST."""

    def marca(funcao):
        for caminho in caminhos:
            ACOES[caminho] = (funcao, fora)
        return funcao

    return marca


def acha(tabela, caminho, codigo):
    """A função do endereço. codigo: o que devolver se ele não existe."""
    if caminho not in tabela:
        raise Recusa(codigo)
    funcao, fora = tabela[caminho]
    if VERSAO['modo'] in fora:
        raise Recusa(404)
    return funcao


# ---------- leituras ----------


@leitura('/')
def pagina(_):
    if icone_janela.LIGADO:
        icone_janela.cuida(VERSAO['nome'])
    texto = (AQUI / 'tela.html').read_bytes()
    marca = f'data-modo="{VERSAO["modo"]}" data-nome="{html.escape(VERSAO["nome"])}"'
    texto = texto.replace(b'data-modo="" data-nome=""', marca.encode(), 1)
    texto = texto.replace(
        b'/*ESCOLHAS*/', f'window.ESCOLHAS={escolhas.para_a_pagina()};'.encode(), 1
    )
    abertura = AQUI / 'abertura-eremita.js'
    if 'Anacoreta' in VERSAO['nome'] and abertura.exists():
        script = b'</style><body><script>' + abertura.read_bytes() + b'</script>'
        texto = texto.replace(b'</style>', script, 1)
    return Arquivo(texto, 'text/html')


@leitura('/favicon.ico')
def icone(_):
    return Arquivo((AQUI / 'elefante-y.ico').read_bytes(), 'image/x-icon')


@leitura('/icone.png')
def icone_grande(_):
    """O maior desenho de dentro do .ico: com ele o Windows não estica o pequeno, que ficava borrado na barra."""
    b = (AQUI / 'elefante-y.ico').read_bytes()
    tamanho, onde = max(struct.unpack('<II', b[14 + 16 * i : 22 + 16 * i]) for i in range(b[4]))
    return Arquivo(b[onde : onde + tamanho], 'image/png')


@leitura('/som')
def som(_):
    if not EFEITOS.exists():
        raise Recusa(404)
    escolhido = MUSICA_DA_PESSOA if MUSICA_DA_PESSOA.exists() else EFEITOS
    return Arquivo(escolhido.read_bytes(), 'audio/mpeg')


@leitura('/info')
def info(_):
    guardados = [] if PARADO['aviso'] else fichas()
    return {
        **PARADO,
        'musica': MUSICA_DA_PESSOA.exists(),
        'desde': LIGADO_EM,
        'pid': os.getpid(),
        'casa': PT.CASA,
        'modo': VERSAO['modo'],
        'nome': VERSAO['nome'],
        'normal': sum(tamanho for *_, tamanho in guardados),
        'livros': len(guardados),
        'banco': BANCO.stat().st_size,
    }


@leitura('/buscar')
def busca(p):
    try:
        return buscar(p.texto('q')[:200])
    except BancoParado as e:
        return {'itens': [], 'seg': 0, 'aviso': str(e)}


@leitura('/abrir')
def abre_trecho(p):
    documento, linha = p.texto('d'), p.texto('a')
    if not re.fullmatch(r'D\d{1,6}', documento) or not linha.isdigit():
        raise Recusa(404)
    linha = int(linha)
    return {'texto': consulta('abrir', f'{documento}:{max(1, linha - 12)}-{linha + 30}')}


@leitura('/traduz')
def abre_traducao(p):
    try:
        documento, inicio, fim = (int(p.dados[campo]) for campo in 'daz')
        return traduz(documento, max(1, inicio), min(fim, inicio + 60))
    except (KeyError, ValueError, TypeError) as e:
        raise Recusa(400) from e


@leitura('/conversas')
def lista_conversas(p):
    return conversas.apagadas() if p.texto('apagadas') else conversas.lista()


@leitura('/conversa')
def abre_conversa(p):
    try:
        return conversas.abre(p.texto('id'))
    except ValueError as e:
        raise Recusa(404) from e


@leitura('/ia-pronta', fora=('guardador',))
def ve_ia(p):
    return iapronta.lista() if p.texto('lista') else iapronta.estado()


@leitura('/adicionar')
def ve_ferramentas(_):
    VERSAO.update(le_versao())  # o complemento pode ter acabado de mudar o modo
    return adicionar.lista()


@leitura('/ias')
def ve_ias(_):
    return dict(conversa.ias(), net=perguntar.NET.tem())


@leitura('/nuvem')
def ve_nuvem(_):
    return {'servicos': nuvem.SERVICOS, 'lista': nuvem.lista()}


@leitura('/como-usar')
def ve_ajuda(_):
    return {'textos': guia.como_usar(RAIZ, BANCO_PY, BANCO, VERSAO['modo'])}


leitura('/mapa')(lambda _: mapa())
leitura('/estudar', fora=('guardador',))(lambda _: estudar.lista())
leitura('/pacotes', fora=('guardador',))(lambda _: pacotes.lista())
leitura('/sites')(lambda _: sites.le())
leitura('/fontes')(lambda _: fontes.prontas())
leitura('/textos-apagados')(lambda _: textos_apagados())
leitura('/biblioteca', fora=('eremita',))(lambda _: biblioteca.estado())
leitura('/atualizar')(lambda p: atualizar.estado(p.texto('ver') == '1'))
leitura('/pronto')(lambda p: problemas.pronto(perguntar.OL, p.texto('ia')))


# ---------- ações ----------


@acao('/ia-pronta', fora=('guardador',))
def prepara_ia(p):
    achadas = []
    if p.texto('acao') == 'parar':
        iapronta.A['para'] = True
    elif p.texto('acao') == 'procurar':
        achadas = iapronta.procura(p.texto('nome')[:120])
    else:
        iapronta.comeca(p.texto('modelo'))
    return dict(ok=True, achadas=achadas, **iapronta.estado())


@acao('/atualizar')
def atualiza(_):
    atualizar.comeca()
    return dict(ok=True, **atualizar.estado())


acao('/nao-oficial', fora=('guardador',))(leitura_previa.atende)


@acao('/escolhas')
def guarda_escolhas(p):
    try:
        return {'ok': True, 'quantas': escolhas.guarda(p.dados.get('escolhas'))}
    except (OSError, ValueError) as e:
        return {'ok': False, 'aviso': str(e)}


@acao('/abrir-ollama')
def abre_ollama(_):
    return {'ok': problemas.abre()}


@acao('/guardar', fora=('eremita',))
def guarda_texto(p):
    if not p.texto('texto').strip():
        raise ValueError('Escreva alguma coisa primeiro.')
    return guarda(p.texto('titulo'), p.texto('texto'))


@acao('/anexo', fora=('guardador',))
def le_anexo(p):
    return anexos.guarda(p.texto('nome'), p.texto('dados'))


@acao('/pdf', fora=('eremita',))
def guarda_arquivo(_):
    return escolhe_pdf()


@acao('/sites', fora=('guardador',))
def muda_sites(p):
    dados = p.dados
    if 'confiaveis' in dados:
        # Um botão só liga e desliga o filtro. A lista que a pessoa já mexeu fica como está;
        # a vazia começa com as fontes prontas.
        atual, ligar = sites.le(), p.ligado('confiaveis')
        permitidos = atual['pode']
        if ligar and not permitidos:
            prontas = [x['site'] for x in fontes.prontas()]
            permitidos = [x for x in prontas if not sites.dentro(x, atual['nao'])]
        dados = dict(atual, so_pode=ligar, pode=permitidos)
    return dict(ok=True, **sites.grava(dados))


@acao('/fontes', fora=('guardador',))
def procura_fontes(p):
    ia = p.texto('ia')
    if not p.texto('tema').strip() or ia not in conversa.ias()['ias']:
        raise ValueError('Escreva o tema e escolha uma IA.')
    return {'ok': True, 'fontes': fontes.procura(p.texto('tema'), resposta.pergunta_curta(ia))}


@acao('/anotar')
def guarda_resposta(p):
    """Uma resposta da IA vira texto guardado, com as fontes e as provas."""
    if not p.texto('r').strip():
        raise ValueError('Não há resposta para guardar.')
    usadas = [
        dict(f, livro=str(f.get('livro', '')))
        for f in p.lista('F')
        if isinstance(f, dict) and isinstance(f.get('n'), int)
    ]
    fatos = [
        dict(f, fato=str(f.get('fato', '')), prova=str(f.get('prova', '')))
        for f in p.lista('fatos')
        if isinstance(f, dict) and isinstance(f.get('fonte'), int)
    ]
    texto = fundo.em_texto(p.texto('q')[:400], p.texto('r'), usadas, fatos, p.texto('ia'))
    return guarda(p.texto('q')[:60], texto, 'Pesquisas da IA')


@acao('/conversa', fora=('guardador',))
def muda_conversa(p):
    qual, dados = p.texto('id'), p.dados
    if p.ligado('apagar'):
        return conversas.apaga(qual)
    if p.ligado('voltar'):
        return conversas.volta(qual)
    if p.ligado('para_sempre'):
        return conversas.apaga_para_sempre(qual)
    if 'msgs' not in dados:
        return conversas.muda(qual, dados.get('titulo'), dados.get('pasta'))
    viu = dados['viu'] if isinstance(dados.get('viu'), list) else None
    return conversas.guarda(qual, p.lista('msgs'), p.texto('titulo'), viu)


@acao('/biblioteca', fora=('eremita',))
def usa_biblioteca(p):
    r = {'ok': True, 'aviso': ''}
    match p.texto('acao'):
        case 'site':
            biblioteca.muda(p.texto('site'), p.ligado('tirar'))
        case 'procurar':
            r['achados'] = biblioteca.procura(p.texto('tema'))
        case 'baixar':
            r.update(biblioteca.baixa(p.texto('url'), guarda_pdf))
        case 'entrar':
            biblioteca.abre(p.texto('url'), guarda_pdf)
            r['aviso'] = (
                'Abri a janela. Entre na sua conta e baixe o PDF por lá: ele chega aqui sozinho.'
            )
        case _:
            raise ValueError(NAO_ENTENDI)
    return dict(r, **biblioteca.estado())


@acao('/nuvem', fora=('guardador',))
def usa_nuvem(p):
    r = {'ok': True, 'aviso': ''}
    match p.texto('acao'):
        case 'guardar':
            campos = (p.texto(c).strip() for c in ('chave', 'modelo', 'url'))
            r['id'] = nuvem.guarda(p.texto('servico'), *campos)
            r.update(nuvem.testa(r['id']))
        case 'testar':
            r.update(nuvem.testa(p.texto('id')))
        case 'apagar':
            nuvem.apaga(p.texto('id'))
        case _:
            raise ValueError(NAO_ENTENDI)
    r['lista'] = nuvem.lista()
    return r


@acao('/adicionar')
def usa_ferramentas(p):
    r, qual = {'ok': True}, p.texto('id')
    match p.texto('acao'):
        case 'por':
            r = adicionar.poe(qual)
        case 'por-todas':
            r = adicionar.poe_todas(p.lista('ids'))
        case 'parar':
            adicionar.para(qual)
        case 'tirar':
            adicionar.tira(qual)
        case 'ligar':
            adicionar.liga(qual, p.ligado('valor'))
        case _:
            raise ValueError(NAO_ENTENDI)
    r.update(adicionar.lista())
    return r


@acao('/pacotes', fora=('guardador',))
def usa_pacotes(p):
    r = {'ok': True, 'aviso': ''}
    qual = p.texto('id')
    match p.texto('acao'):
        case 'usar':
            pacotes.usa(qual)
        case 'guardar':
            r['id'] = pacotes.guarda(p.dados.get('pacote'), qual)
        case 'tirar':
            pacotes.tira(qual)
        case 'procurar':
            r['achados'] = pacotes.procura(p.texto('palavras'))
        case 'procurar-ferramentas':
            r['achados'] = pacotes.procura_ferramentas(p.texto('palavras'))
        case 'ver':
            r['visto'] = pacotes.espia(p.texto('repo'))
        case 'por':
            r['id'] = pacotes.poe(p.texto('repo'), p.texto('versao'))
        case _:
            raise ValueError(NAO_ENTENDI)
    return dict(r, **pacotes.lista())


@acao('/arquivo', fora=('guardador',))
def cria_arquivo(p):
    return arquivos.atende(p)


@acao('/estudar', fora=('guardador',))
def estuda(p):
    return estudar.atende(p, resposta.pergunta_na_vez(p.texto('ia')))


@acao('/desfazer-mapa', fora=('eremita',))
def desfaz(p):
    return desfaz_mapa(p.lista('notas'), p.lista('ligacoes'))


@acao('/ligar', fora=('eremita',))
def liga_textos(p):
    ligacoes.cria(p.texto('a'), p.texto('b'), p.texto('como'), 'pessoa')
    return {'ok': True}


@acao('/desligar', fora=('eremita',))
def desliga_textos(p):
    ligacoes.apaga(p.texto('id'))
    return {'ok': True}


@acao('/apagar', '/recuperar')
def apaga_ou_recupera(p):
    if not re.fullmatch(r'D\d{1,6}', p.texto('d')):
        raise ValueError('Texto desconhecido.')
    saida = roda(p.caminho[1:], p.texto('d')).strip()
    return {'ok': bool(saida), 'aviso': saida[:200]}


# ---------- HTTP ----------


class Atendente(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        """Nada vai para o terminal: o programa roda sem janela."""

    def do_GET(self):
        if self.headers.get('Host', '').split(':')[0] not in ('127.0.0.1', 'localhost'):
            return self.send_error(403)
        endereco = urllib.parse.urlparse(self.path)
        if self.headers.get('Sec-Fetch-Site') == 'cross-site' and endereco.path != '/':
            return self.send_error(403)  # outro site aberto no navegador
        dados = {k: v[0] for k, v in urllib.parse.parse_qs(endereco.query).items()}
        try:
            r = acha(LEITURAS, endereco.path, 404)(Pedido(endereco.path, dados))
        except Recusa as e:
            return self.send_error(e.codigo)
        except BancoParado as e:
            return self.envia_json(503, {'ok': False, 'aviso': str(e)})
        except Exception as e:
            return self.defeito(e)
        if isinstance(r, Arquivo):
            return self.envia(200, r.conteudo, r.tipo)
        return self.envia_json(200, r)

    def do_POST(self):
        if not self.veio_da_tela():
            return self.send_error(403)
        tamanho = int(self.headers.get('Content-Length') or 0)
        try:
            if tamanho <= 0 or self.path not in (*ACOES, '/conversar'):
                raise Recusa(400)
            maior = MAIOR_ANEXO if self.path == '/anexo' else MAIOR_PEDIDO
            if tamanho >= maior:  # antes do modo: o corpo precisa ser lido até o fim
                return self.grande_demais(tamanho, maior)
            if self.path != '/conversar':
                funcao = acha(ACOES, self.path, 400)
            elif VERSAO['modo'] == 'guardador':
                raise Recusa(404)
            pedido = Pedido(self.path, json.loads(self.rfile.read(tamanho)))
            if self.path == '/conversar':
                return self.conversa(pedido)
            return self.envia_json(200, funcao(pedido))
        except Recusa as e:
            return self.send_error(e.codigo)
        except ValueError as e:
            return self.envia_json(200, {'ok': False, 'aviso': str(e)})
        except ConnectionError:
            return None  # a janela foi fechada no meio
        except Exception as e:
            return self.defeito(e)

    def defeito(self, erro):
        """Erro nosso: anota em bancos/erros.txt e avisa, em vez de derrubar a conexão."""
        resposta.anota_defeito(erro)
        aviso = 'O programa falhou neste pedido. Tente de novo.'
        if disco.cheio(erro):
            aviso = disco.CHEIO
        self.envia_json(500, {'ok': False, 'aviso': aviso})

    def veio_da_tela(self):
        """Só a própria tela pode mandar fazer coisas: outro site aberto no navegador não."""
        donos = [f'http://{nome}:{VERSAO["porta"]}' for nome in ('127.0.0.1', 'localhost')]
        tipo = self.headers.get('Content-Type', '')
        return self.headers.get('Origin') in donos and 'application/json' in tipo

    def conversa(self, pedido):
        """A resposta sai aos poucos: uma linha de JSON para cada acontecimento."""
        if not pedido.texto('pergunta').strip() and not pedido.dados.get('imgs'):
            raise Recusa(400)
        self.cabecalho(200, 'application/x-ndjson')

        def solta(evento):
            self.wfile.write(json.dumps(evento, ensure_ascii=False).encode() + b'\n')
            self.wfile.flush()

        resposta.responde(pedido, solta)

    def grande_demais(self, tamanho, maior):
        while tamanho > 0 and (lido := len(self.rfile.read(min(tamanho, 1 << 20)))):
            tamanho -= lido  # lê e descarta, para o navegador receber a resposta
        limite = 50 if maior == MAIOR_ANEXO else 9
        aviso = f'É grande demais: o limite é uns {limite} MB. Divida em partes menores.'
        self.envia_json(413, {'ok': False, 'erro': 'Grande demais.', 'aviso': aviso})

    def envia_json(self, codigo, dados):
        self.envia(codigo, json.dumps(dados, ensure_ascii=False).encode(), 'application/json')

    def envia(self, codigo, conteudo, tipo):
        self.cabecalho(codigo, tipo)
        self.wfile.write(conteudo)

    def cabecalho(self, codigo, tipo):
        self.send_response(codigo)
        self.send_header('Content-Type', tipo + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')  # outro site não pode pôr a tela numa moldura
        self.end_headers()


class Servidor(http.server.ThreadingHTTPServer):
    """No Windows, dois programas podem escutar a mesma porta se nenhum pedir exclusividade."""

    allow_reuse_address = False

    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def tem_dono(porta):
    try:
        socket.create_connection(('127.0.0.1', porta), 1).close()
        return True
    except OSError:
        return False


def pega_a_porta(porta, segundos=15):
    """O servidor, ou None se o programa já está aberto.

    Logo depois de fechar, o Windows ainda segura a porta por uns segundos: aí vale insistir.
    """
    fim = time.monotonic() + segundos
    while True:
        try:
            return Servidor(('127.0.0.1', porta), Atendente)
        except OSError:
            if tem_dono(porta):
                return None
            if time.monotonic() > fim:
                raise
            time.sleep(0.3)


def main():
    servidor = pega_a_porta(VERSAO['porta'])
    if not servidor:
        return  # clicaram duas vezes no ícone: quem chegou primeiro atende
    icone_janela.LIGADO = True  # só o programa de verdade: um teste não mexe na janela da pessoa
    atualizar.limpa()
    confere_banco()
    if VERSAO['modo'] != 'guardador':
        iapronta.ao_ligar()
    servidor.serve_forever()


if __name__ == '__main__':
    main()
