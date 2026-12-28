"""O que pode dar errado numa pergunta, com nome certo. A tela usa o 'tipo' para escolher a cena do elefante; o texto serve sozinho."""

import ctypes
import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import disco

OLLAMA = Path(os.environ.get('LOCALAPPDATA', 'C:/')) / 'Programs/Ollama/ollama app.exe'
PLACA_PEQUENA = 5000  # MB na placa inteira. Com menos que isso a IA nunca cabe toda nela
# tipo: (titulo, explicacao, botao). botao: esperar, abrir, trocar, repetir, nenhum
T = {
    'placa': (
        'Não coube na placa',
        'Outro programa pesado está usando a placa de vídeo ou a memória, e a IA não coube junto. O Ollama está aberto.',
        'esperar',
    ),
    'fechado': (
        'A IA está fechada',
        'O Ollama, o programa que faz a IA funcionar, está fechado.',
        'abrir',
    ),
    'demora': (
        'Demorou demais',
        'A IA não respondeu a tempo. O PC pode estar ocupado com outro programa.',
        'repetir',
    ),
    'semia': (
        'Não achei essa IA',
        'A IA escolhida não está mais neste PC. Escolha outra em Configurações.',
        'trocar',
    ),
    'imagem': (
        'Essa IA não enxerga',
        'A IA escolhida só lê texto, então não consegue ver a sua imagem. Escolha outra em Configurações.',
        'trocar',
    ),
    'vazio': ('Voltou em branco', 'A IA terminou sem escrever nada.', 'repetir'),
    'cortou': (
        'Parou no meio',
        'A IA começou a responder e parou. O que chegou ficou na tela, mas está incompleto.',
        'repetir',
    ),
    'semnet': (
        'Sem internet',
        'O PC está sem internet. Continuo só com os seus textos e com o que a IA sabe.',
        'nenhum',
    ),
    'disco': (
        'Disco cheio',
        'Não há espaço no disco para guardar. Libere espaço e tente de novo.',
        'repetir',
    ),
    'outro': (
        'Algo deu errado',
        'A IA deu um erro que eu não conheço. Tente de novo; se repetir, feche e abra o Ollama.',
        'repetir',
    ),
}


class Falha(Exception):
    def __init__(s, tipo):
        s.tipo = tipo
        super().__init__(tipo)


def cheia(x):
    x = x.lower()
    return any(
        k in x
        for k in ('out of memory', 'unable to allocate', 'failed to allocate', 'more system memory')
    )


def tipo(e, comecou=False):
    if isinstance(e, Falha):
        return e.tipo
    if isinstance(e, urllib.error.HTTPError):
        try:
            x = e.read(6000).decode('utf-8', 'replace')
        except Exception:
            x = ''
        return 'placa' if cheia(x) else 'semia' if e.code == 404 else 'outro'
    r = getattr(e, 'reason', e)
    if isinstance(r, (TimeoutError, subprocess.TimeoutExpired)):
        return 'demora'
    if disco.cheio(e):
        return 'disco'
    if comecou:
        return 'cortou'
    if isinstance(r, ConnectionRefusedError):
        return 'fechado'
    return 'outro'


def conta(t):
    a, b, c = T[t]
    return dict(tipo=t, titulo=a, texto=b, botao=c)


def erro(t):
    return dict(erro=T[t][0] + '. ' + T[t][1], problema=conta(t))


def online():
    for h in ('1.1.1.1', '8.8.8.8'):
        try:
            socket.create_connection((h, 443), 1.5).close()
            return True
        except OSError:
            pass
    return False


def livre():
    """MB livres na placa e na memoria do PC. A placa vem None se nao der para saber ou se ela for pequena: ai nao adianta esperar por ela, o Ollama divide a IA com o processador."""
    try:
        saida = subprocess.run(
            ['nvidia-smi', '--query-gpu=memory.free,memory.total', '--format=csv,noheader,nounits'],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=0x08000000,
        ).stdout
        g, inteira = map(int, saida.splitlines()[0].split(','))
        if inteira < PLACA_PEQUENA:
            g = None
    except OSError, ValueError, IndexError, subprocess.TimeoutExpired:
        g = None

    class M(ctypes.Structure):
        _fields_ = [('n', ctypes.c_ulong), ('p', ctypes.c_ulong)] + [
            (k, ctypes.c_ulonglong) for k in 'abcdefg'
        ]

    m = M()
    m.n = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return g, m.b // 2**20


def pronto(ol, ia):
    """Da para perguntar agora? Usado enquanto a tela espera a placa. E uma estimativa: quem manda e a tentativa."""
    try:
        if ia not in [
            m['name']
            for m in json.load(urllib.request.urlopen(ol + '/api/tags', timeout=4))['models']
        ]:
            return dict(ok=False, tipo='semia')
        if json.load(urllib.request.urlopen(ol + '/api/ps', timeout=4))['models']:
            return dict(ok=True)
    except (OSError, ValueError, KeyError) as e:
        return dict(ok=False, tipo=tipo(e))
    g, r = livre()
    return dict(ok=(g is None or g >= 3800) and r >= 3000, tipo='placa')


def abre():
    if not OLLAMA.is_file():
        return False
    subprocess.Popen(
        [str(OLLAMA)],
        cwd=OLLAMA.parent,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return True


PEDIDO = Path(__file__).resolve().parents[2] / 'bancos/quero-a-placa.txt'


def carregada(ol):
    try:
        return bool(json.load(urllib.request.urlopen(ol + '/api/ps', timeout=4))['models'])
    except OSError, ValueError, KeyError:
        return False


def pede_a_vez(ol, ate=300, passo=3):
    """Placa cheia por outro programa: deixa um pedido (a gravacao de voz do canal le este arquivo e sai da placa) e espera. Solta um aviso por volta; termina com True se liberou."""
    g, r = livre()
    if g is None or g >= 2500 or carregada(ol):
        return True
    t0 = time.monotonic()
    try:
        while time.monotonic() - t0 < ate:
            PEDIDO.write_text(
                'O Elefante Y precisa da placa de video. Este pedido vale 3 minutos.', 'utf-8'
            )
            yield dict(
                espera='outro programa',
                segundos=round(time.monotonic() - t0),
                problema=conta('placa'),
            )
            time.sleep(passo)
            g, r = livre()
            if g is None or g >= 4200 or carregada(ol):
                return True
    except GeneratorExit:
        PEDIDO.unlink(missing_ok=True)
        raise
    PEDIDO.unlink(missing_ok=True)
    return False
