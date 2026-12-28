"""Qual dos tres downloads e este. Sem versao.json (uso direto da pasta) e tudo junto, na porta de sempre.
modo: junto | guardador (Elefante Y sozinho, sem IA) | eremita (so a pesquisa com IA)"""

import json
from pathlib import Path

import porta as PT

PADRAO = dict(modo='junto', nome='Elefante Y', porta=8767)


def le():
    try:
        d = json.loads((Path(__file__).parents[2] / 'versao.json').read_text('utf-8'))
    except OSError, ValueError:
        return dict(PADRAO)
    m = d.get('modo')
    return (
        dict(modo=m, nome=str(d.get('nome'))[:40], porta=PT.guardada() or int(d['porta']))
        if m in ('junto', 'guardador', 'eremita')
        and isinstance(d.get('porta'), int)
        and 1024 < d['porta'] < 65536
        else dict(PADRAO)
    )
