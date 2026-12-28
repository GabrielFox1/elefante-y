"""Qual endereço interno (porta) este programa usa, sem abrir a janela de OUTRO programa por engano.

Em 27/12/2026 a instalação nova abriu a janela da antiga: as duas usavam a mesma porta, e a antiga estava ligada.
Agora o servidor diz de que pasta ele é. Se quem atende é outro, este procura uma porta livre e guarda a escolha.
"""

import hashlib
import json
import socket
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).parents[2]
CASA = hashlib.sha256(str(RAIZ.resolve()).lower().encode()).hexdigest()[:16]


def guardada(raiz=RAIZ):
    try:
        n = int((raiz / 'bancos/porta.txt').read_text('utf-8'))
    except OSError, ValueError:
        return 0
    return n if 1024 < n < 65536 else 0


def quem(porta, casa=CASA):
    """'livre', 'eu' ou 'outro'. Sem resposta a tempo conta como 'eu': pode ser só o meu servidor ocupado."""
    try:
        socket.create_connection(('127.0.0.1', porta), 1).close()
    except OSError:
        return 'livre'
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{porta}/info', timeout=4) as r:
            return 'eu' if json.load(r).get('casa') == casa else 'outro'
    except urllib.error.HTTPError, ValueError, AttributeError:
        return 'outro'
    except OSError:
        return 'eu'


def escolhe(padrao, raiz=RAIZ, olha=quem):
    """A porta deste programa. Muda só quando outro programa já está nela, e aí fica guardada."""
    atual = guardada(raiz) or padrao
    if olha(atual) != 'outro':
        return atual
    for nova in range(8771, 8791):
        if nova != atual and olha(nova) != 'outro':
            (raiz / 'bancos').mkdir(exist_ok=True)
            (raiz / 'bancos/porta.txt').write_text(str(nova), 'utf-8')
            return nova
    return atual
