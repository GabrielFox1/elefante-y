"""As escolhas da tela (cor, letra, mapa, pastas) guardadas na pasta bancos, e não só no navegador.

Limpar o navegador ou mudar de porta fazia tudo voltar ao padrão; e um programa antigo na mesma porta deixava as
escolhas dele para o novo. Aqui cada instalação tem as suas.
"""

import json
import threading
from pathlib import Path

import porta

ARQUIVO = Path(__file__).parents[2] / 'bancos/escolhas.json'
DA_CONVERSA = {
    'ey-cid',
    'ey-cv',
    'ey-cvid',
    'ey-filas',
    'ey-depois',
    'ey-casa',
}  # é do momento, não escolha
LIMITE = 2_000_000
VEZ = threading.Lock()


def le(arquivo=None):
    """None quando nunca foram guardadas: aí vale o que já está no navegador."""
    try:
        d = json.loads((arquivo or ARQUIVO).read_text('utf-8'))
    except OSError, ValueError:
        return None
    return {k: v for k, v in d.items() if isinstance(v, str)} if isinstance(d, dict) else None


def guarda(novas, arquivo=None):
    arquivo = arquivo or ARQUIVO
    if not isinstance(novas, dict):
        raise ValueError('Escolhas em formato estranho.')
    limpas = {
        k: v
        for k, v in novas.items()
        if str(k).startswith('ey-') and k not in DA_CONVERSA and isinstance(v, str)
    }
    texto = json.dumps(limpas, ensure_ascii=False)
    if len(texto) > LIMITE:
        raise ValueError('Escolhas grandes demais.')
    with VEZ:
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        novo = arquivo.with_suffix('.novo')
        novo.write_text(texto, 'utf-8')
        novo.replace(arquivo)
    return len(limpas)


def para_a_pagina():
    """O que a tela lê antes de se pintar. "<" vai escapado: um nome de pasta não pode fechar o script."""
    return json.dumps({'casa': porta.CASA, 'valem': le()}, ensure_ascii=False).replace(
        '<', '\\u003c'
    )
