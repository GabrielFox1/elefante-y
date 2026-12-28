"""Onde ficam as matérias da aba Estudar: um arquivo por matéria em bancos/estudo, só neste PC."""

import json
import re
import threading
import time
from datetime import date, timedelta
from pathlib import Path

PASTA = Path(__file__).parents[2] / 'bancos/estudo'
TRAVA = threading.RLock()

# Cada acerto afasta a próxima vez; um erro traz de volta para perto. Vale para tópico e cartão.
INTERVALOS = (0, 1, 3, 7, 16, 35)
NOVOS_CAMPOS = {
    'meus': list,
    'cartoes': list,
    'aulas': dict,
    'plano': lambda: None,
}  # matéria antiga não tem


def hoje():
    return date.today().isoformat()


def daqui_a(dias):
    return (date.today() + timedelta(days=dias)).isoformat()


def arquivo(qual):
    if not re.fullmatch(r'[a-z0-9-]{1,48}', qual):
        raise ValueError('Não achei essa matéria.')
    return PASTA / f'{qual}.json'


def abre(qual):
    try:
        with TRAVA:  # no Windows, ler e trocar o arquivo ao mesmo tempo falha
            materia = json.loads(arquivo(qual).read_text('utf-8'))
    except (OSError, ValueError) as e:
        raise ValueError('Não achei essa matéria.') from e
    return {**{k: vazio() for k, vazio in NOVOS_CAMPOS.items()}, **materia}


def grava(materia):
    PASTA.mkdir(parents=True, exist_ok=True)
    destino = arquivo(materia['id'])
    novo = destino.with_suffix('.novo')
    with TRAVA:
        novo.write_text(json.dumps(materia, ensure_ascii=False, indent=1), 'utf-8')
        for tentativa in range(20):
            try:
                novo.replace(destino)
                return
            except PermissionError:  # o antivírus ou uma cópia de segurança está com ele aberto
                if tentativa == 19:
                    raise
                time.sleep(0.05)


def acha_topico(materia, nome):
    return next((t for t in materia['topicos'] if t['nome'] == nome), None)


def na_hora(volta):
    """Já é dia de rever? Data longe demais só existe se o relógio do PC esteve errado: vale hoje."""
    return bool(volta) and (volta <= hoje() or volta > daqui_a(INTERVALOS[-1]))


def anda(coisa, acertou, passo=1):
    """Sobe um nível no acerto. No erro cai dois e volta amanhã."""
    if acertou:
        coisa['nivel'] = min(len(INTERVALOS) - 1, coisa['nivel'] + passo)
        coisa['volta'] = daqui_a(INTERVALOS[coisa['nivel']])
    else:
        coisa['nivel'] = max(0, coisa['nivel'] - 2)
        coisa['volta'] = daqui_a(1)
