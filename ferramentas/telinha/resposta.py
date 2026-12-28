"""Atende uma pergunta da tela: confere o pedido, espera a vez da placa de vídeo e solta os eventos.

O raciocínio fica em turno.py (e em mapas.py, para "Criar mapa"). Aqui fica o que é do pedido:
limites, escolha da ferramenta e o que mostrar quando algo dá errado.
"""

import contextlib
import json
import re
import subprocess
import time
import traceback
from dataclasses import dataclass, field

import acervo
import adicionar
import arquivos
import cerca
import conversa
import guia
import ligacoes
import mapas
import nuvem
import pacotes
import perguntar
import problemas
import socorro
import turno
from acervo import RAIZ, VERSAO, buscar, colunas, guarda, linhas, titulos

MAIOR_PERGUNTA = 12_000
MAIS_FOTOS = 3
MENSAGENS_LEMBRADAS = 4
ERROS = RAIZ / 'bancos/erros.txt'
AVISO_LONGA = 'A sua mensagem é muito longa. Li só as primeiras 12.000 letras.'
AVISO_MAPA = 'As anotações foram escritas pela IA. Abra e confira o que for importante.'


@dataclass
class Pergunta:
    """O pedido já limpo, com cada valor dentro do limite."""

    texto: str
    ia: str
    revisora: str = ''
    ferramenta: str = ''  # '', 'documento' ou 'mapa'
    fotos: list = field(default_factory=list)
    historico: list = field(default_factory=list)
    internet: bool = False
    textos: bool = True
    revisar: bool = False
    afundo: bool = False
    agentes: int = 3
    minutos: int = 0
    nivel: int = 5
    cortada: bool = False
    arquivos: list = field(default_factory=list)  # ids do que a pessoa anexou (anexos.py)
    formato: str = ''  # 'pdf', 'docx'...: a resposta vai virar um arquivo (arquivos.py)

    @property
    def usa_a_placa(self):
        """IA da internet não ocupa a placa, a não ser que uma IA local vá conferir."""
        if not self.ia.startswith('nuvem/'):
            return True
        confere = self.revisar or self.afundo or self.ferramenta
        return bool(self.revisora and not self.revisora.startswith('nuvem/') and confere)


def pergunta_curta(ia):
    """Uma função que pergunta à IA e devolve só o texto, sem mostrar aos poucos."""

    def pergunta(mensagens, limite, esquema):
        r = json.load(conversa.chama(ia, mensagens, limite, False, esquema))
        return r['message']['content']

    return pergunta


def pergunta_na_vez(ia):
    """Como pergunta_curta, mas espera a placa ficar livre e explica o que deu errado."""

    def pergunta(mensagens, limite, esquema):
        if ia not in conversa.ias()['ias']:
            raise ValueError('Escolha uma IA em Configurações.')
        try:
            if not ia.startswith('nuvem/'):
                livre = solta_tudo(lambda _: None, problemas.pede_a_vez(perguntar.OL))
                if not livre:
                    raise problemas.Falha('placa')
            return pergunta_curta(ia)(mensagens, limite, esquema)
        except nuvem.Erro as e:
            raise ValueError(e.aviso) from e
        except (OSError, problemas.Falha) as e:
            raise ValueError(
                'A IA não respondeu. Veja se o Ollama está aberto e tente de novo.'
            ) from e
        finally:
            problemas.PEDIDO.unlink(missing_ok=True)

    return pergunta


def inteiro(valor, menor, maior, padrao):
    return valor if isinstance(valor, int) and menor <= valor <= maior else padrao


def so_fotos(lista):
    """No máximo três fotos, e só o que tem cara de base64."""
    lista = lista if isinstance(lista, list) else []
    eh_foto = re.compile(r'[A-Za-z0-9+/]+=*').fullmatch
    return [x for x in lista[:MAIS_FOTOS] if isinstance(x, str) and eh_foto(x)]


def monta(pedido, ias):
    """Do pedido cru para a Pergunta."""
    completa, ia = pedido.texto('pergunta').strip(), pedido.texto('ia')
    texto, ve_fotos = completa[:MAIOR_PERGUNTA], ia in ias['ve']
    fotos = so_fotos(pedido.dados.get('imgs')) if ve_fotos else []
    historico = [
        {
            'q': str(m.get('q', '')),
            'r': str(m.get('r', '')),
            'imgs': so_fotos(m.get('imgs')) if ve_fotos else [],
        }
        for m in pedido.lista('hist')[-MENSAGENS_LEMBRADAS:]
        if isinstance(m, dict)
    ]
    arquivo = arquivos.entende(texto, formato_do_cartao(pedido))
    if arquivo:
        texto = arquivo.texto  # sem "em PDF": senão a IA responde que não sabe criar arquivos
    revisora = pedido.texto('ia2')
    p = Pergunta(
        texto=texto,
        ia=ia,
        revisora=revisora if revisora in ias['ias'] else '',
        ferramenta=qual_ferramenta(pedido.texto('ferramenta'), texto, fotos),
        fotos=fotos,
        historico=historico,
        internet=pedido.ligado('net') and perguntar.NET.tem(),
        textos=pedido.dados.get('textos') is not False and VERSAO['modo'] != 'eremita',
        revisar=pedido.ligado('revisar'),
        afundo=pedido.ligado('afundo'),
        agentes=inteiro(pedido.dados.get('agentes'), -1_000_000, 1_000_000, 3),
        minutos=inteiro(pedido.dados.get('minutos'), 1, 120, 0),
        nivel=inteiro(pedido.dados.get('nivel'), 1, 13, 5),
        cortada=len(completa) > MAIOR_PERGUNTA,
        formato=arquivo.formato if arquivo else '',
        arquivos=[str(x) for x in pedido.lista('anexos')],
    )
    if p.ferramenta == 'documento':
        p.nivel, p.minutos = max(10, p.nivel), p.minutos or 25
        p.revisar = p.afundo = True
    return p


def formato_do_cartao(pedido):
    """O cartão Criar arquivo manda "arquivo-pdf", "arquivo-docx"..."""
    nome, _, formato = pedido.texto('ferramenta').partition('-')
    return formato if nome == 'arquivo' else ''


def so_vira_arquivo(pedido):
    """ "Passa isso para Word": o texto já está na tela, e a IA não precisa escrever de novo."""
    if pedido.dados.get('imgs') or pedido.lista('anexos'):
        return None
    texto = pedido.texto('pergunta').strip()[:MAIOR_PERGUNTA]
    arquivo = arquivos.entende(texto, formato_do_cartao(pedido))
    if not arquivo or not arquivo.anterior:
        return None
    anteriores = [m for m in pedido.lista('hist') if isinstance(m, dict) and m.get('r')]
    if not anteriores:
        return [{'pedaco': 'Sobre o que é o arquivo? Escreva o assunto junto com o pedido.'}]
    nome = arquivos.FORMATOS[arquivo.formato].nome
    return [
        {'pedaco': f'Vou passar a resposta anterior para {nome}.'},
        {'criar': {'formato': arquivo.formato, 'anterior': True}},
    ]


def qual_ferramenta(pedida, texto, fotos):
    ferramenta = pedida if pedida in ('documento', 'mapa') else ''
    if not ferramenta and not fotos and mapas.pediu(texto):
        ferramenta = 'mapa'  # "crie um mapa sobre..." escrito na conversa
    return '' if ferramenta == 'mapa' and VERSAO['modo'] == 'eremita' else ferramenta


def impedimento(pedido, ias):
    """O tipo do problema que impede de começar, ou ''."""
    ia = pedido.texto('ia')
    if ia not in ias['ias']:
        tipo = problemas.pronto(perguntar.OL, ia).get('tipo')
        return 'semia' if tipo == 'placa' else tipo
    return 'imagem' if pedido.dados.get('imgs') and ia not in ias['ve'] else ''


def se_der(le):
    """Lê do banco, ou devolve vazio enquanto ele não pode ser aberto: dá para conversar sem ele."""
    return [] if acervo.banco_parado() else le()


def so_leitura(achados):
    """O resultado da busca que vai para a IA, sem ordens escondidas no texto."""
    for item in achados.get('itens', []):
        item['texto'] = cerca.sem_ordens(item['texto'])
    return achados


def busca_da_ia(pergunta):
    return so_leitura(buscar(pergunta))


def linhas_da_ia(*lugar):
    return [cerca.sem_ordens(linha) for linha in linhas(*lugar)]


def eventos(p):
    """Quem trabalha: o mapa ou a conversa. Os dois devolvem os mesmos tipos de evento."""
    if p.ferramenta == 'mapa' and socorro.qual(p.texto, pergunta_curta(p.ia)):  # não vira mapa
        p.ferramenta = ''
    if p.ferramenta == 'mapa':
        return mapas.faz(
            p.texto,
            pergunta_curta(p.ia),
            busca_da_ia,
            linhas_da_ia,
            se_der(titulos),
            p.textos,
            p.internet,
            guarda,
            lambda a, b, como, frase_a, frase_b: ligacoes.cria(a, b, como, 'ia', frase_a, frase_b),
            p.nivel,
            sorted({coluna for _, coluna in se_der(colunas)}),
        )
    pacote = pacotes.atual()
    return turno.conversa(
        p.texto,
        p.ia,
        busca_da_ia,
        linhas_da_ia,
        se_der(titulos),
        textos=p.textos,
        net=p.internet,
        hist=p.historico,
        imgs=p.fotos,
        revisar=p.revisar,
        afundo=p.afundo,
        ia2=p.revisora,
        agentes=p.agentes,
        minutos=p.minutos,
        nivel=p.nivel,
        completo=p.ferramenta == 'documento',
        guia='' if p.formato else guia.guia(VERSAO['modo'], VERSAO['nome'], se_der(colunas)),
        bases=adicionar.ligadas(),
        jeito=pacote['jeito'] + (arquivos.instrucao(p.formato) if p.formato else ''),
        prefere_estudo=pacote['estudo'],
        arquivos=p.arquivos,
    )


def anota_defeito(erro):
    """Nunca levanta erro: com o disco cheio, a anotação se perde, mas a pessoa recebe o aviso."""
    detalhe = ''.join(traceback.format_exception(erro))[-1500:]
    with (
        contextlib.suppress(OSError, ValueError),
        ERROS.open('a', encoding='utf-8', errors='replace') as f,
    ):
        f.write(time.strftime('%d/%m %H:%M ') + detalhe + '\n')


def responde(pedido, solta):
    """Manda para a tela, com solta(evento), tudo o que acontece até o fim da resposta."""
    if prontos := so_vira_arquivo(pedido):
        for evento in [*prontos, {'fim': True, 'usadas': [], 'avisos': []}]:
            solta(evento)
        return
    ias = conversa.ias()
    if ruim := impedimento(pedido, ias):
        solta(problemas.erro(ruim))
        return
    p = monta(pedido, ias)
    escreveu = terminou = False
    try:
        if p.usa_a_placa:
            conseguiu = solta_tudo(solta, problemas.pede_a_vez(perguntar.OL))
            if not conseguiu:
                raise problemas.Falha('placa')
        if p.cortada:
            solta({'aviso': AVISO_LONGA})
        if p.internet and not problemas.online():
            p.internet = False
            solta({'aviso': problemas.T['semnet'][1], 'problema': problemas.conta('semnet')})
        if p.textos and (parado := acervo.banco_parado()):
            p.textos = False
            solta({'aviso': parado})
        for evento in eventos(p):
            escreveu |= bool(evento.get('pedaco'))
            terminou |= bool(evento.get('fim'))
            if evento.get('fim') and not escreveu and not evento.get('revisao'):
                raise problemas.Falha('vazio')
            if evento.get('fim') and p.formato and p.ferramenta != 'mapa':
                solta({'criar': {'formato': p.formato, 'anterior': False}})
            solta(evento)
        if p.ferramenta == 'mapa' and not terminou:
            solta({'fim': True, 'usadas': [], 'avisos': [AVISO_MAPA] if escreveu else []})
    except BrokenPipeError, ConnectionError:
        pass  # a pessoa fechou a janela ou parou a resposta
    except nuvem.Erro as e:
        solta({'erro': e.aviso, 'problema': problema_da_nuvem(e)})
    except (OSError, ValueError, subprocess.TimeoutExpired, problemas.Falha) as e:
        solta(problemas.erro(problemas.tipo(e, escreveu)))
    except Exception as e:  # defeito nosso: anota, e nunca deixa a pessoa olhando para o vazio
        anota_defeito(e)
        tipo = 'outro' if 'outro' in problemas.T else problemas.tipo(OSError(str(e)), escreveu)
        solta(problemas.erro(tipo))
    finally:
        problemas.PEDIDO.unlink(missing_ok=True)


def solta_tudo(solta, gerador):
    """Solta tudo o que o gerador produz e devolve o que ele retorna no fim."""
    while True:
        try:
            solta(next(gerador))
        except StopIteration as fim:
            return fim.value


def problema_da_nuvem(e):
    return {
        'tipo': e.tipo if e.tipo in problemas.T else 'outro',
        'titulo': 'A IA da internet não respondeu',
        'texto': e.aviso,
        'botao': 'repetir',
    }
