"""Ligacoes entre textos do Elefante Y, feitas pela IA ou pela pessoa. Ficam em bancos/ligacoes.json.
A IA usa assim (nomes como aparecem em "listar"):
  py -3.14 -X utf8 ligacoes.py listar
  py -3.14 -X utf8 ligacoes.py criar "Derivada" "Leis de Newton" --como "a aceleracao e a derivada da velocidade" --prova1 "frase exata do texto 1" --prova2 "frase exata do texto 2"
  py -3.14 -X utf8 ligacoes.py apagar L3
Regras: as provas tem de existir nos textos, palavra por palavra; sem prova, nao liga. A ligacao diz O QUE une os dois, nao so "sao parecidos"."""

import argparse
import json
import os
import re
import sys
import threading
import time
import unicodedata
from pathlib import Path

import disco

R = Path(__file__).parents[2]
ARQ = R / 'bancos/ligacoes.json'
TR = threading.Lock()
sys.path.insert(0, str(R / 'ferramentas/elefante-y-1.2'))


def docs():
    import banco as Y

    b = Y.Banco(str(R / 'bancos/demonstracao.banco'))
    try:
        return {
            n.replace('\\', '/')
            .split('/')[-1]
            .removesuffix('.txt')
            .removesuffix('.pdf'): b.original(i).decode('utf-8', 'replace')
            for i, n in b.c.execute(
                'select id,nome from doc where apagado is null and por is null order by id'
            ).fetchall()
        }
    finally:
        b.fecha()


def le():
    try:
        return json.loads(ARQ.read_text('utf-8'))
    except FileNotFoundError:
        return dict(prox=1, itens=[])
    except ValueError:  # queda de luz no meio da gravação
        disco.troca(ARQ, ARQ.with_suffix('.estragado'))
        return dict(prox=1, itens=[])


def grava(d):
    t = ARQ.with_suffix('.novo')
    t.write_text(json.dumps(d, ensure_ascii=False, indent=1), 'utf-8')
    os.replace(t, ARQ)


def liso(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', s)).strip().lower()


def cria(a, b, como, quem, p1='', p2=''):
    D = docs()
    como = re.sub(r'\s+', ' ', como).strip()[:240]
    for n in (a, b):
        if n not in D:
            raise ValueError(f'Nao existe texto chamado "{n}".')
    if a == b:
        raise ValueError('Os dois textos sao o mesmo.')
    if len(como) < 8:
        raise ValueError('Diga em uma frase o que liga os dois.')
    if quem == 'ia':
        for n, p in ((a, p1), (b, p2)):
            if len(liso(p)) < 15 or liso(p) not in liso(D[n]):
                raise ValueError(f'A prova nao esta em "{n}", palavra por palavra: {p[:80]}')
    with TR:
        d = le()
        if any({x['a'], x['b']} == {a, b} and x['quem'] == quem for x in d['itens']):
            raise ValueError('Essa ligacao ja existe.')
        x = dict(
            id=f"L{d['prox']}",
            a=a,
            b=b,
            como=como,
            quem=quem,
            prova1=p1.strip(),
            prova2=p2.strip(),
            dia=time.strftime('%Y-%m-%d'),
        )
        d['prox'] += 1
        d['itens'].append(x)
        grava(d)
    return x


def apaga(i):
    with TR:
        d = le()
        n = len(d['itens'])
        d['itens'] = [x for x in d['itens'] if x['id'] != i]
        if len(d['itens']) == n:
            raise ValueError(f'Nao existe {i}.')
        grava(d)


if __name__ == '__main__':
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    s = p.add_subparsers(dest='c', required=True)
    s.add_parser('listar')
    c = s.add_parser('criar')
    c.add_argument('a')
    c.add_argument('b')
    c.add_argument('--como', required=True)
    c.add_argument('--prova1', required=True)
    c.add_argument('--prova2', required=True)
    s.add_parser('apagar').add_argument('id')
    a = p.parse_args()
    try:
        if a.c == 'listar':
            print('TEXTOS:', *docs(), sep='\n  ')
            print('LIGACOES:')
            [
                print(f"  {x['id']} {x['a']} <-> {x['b']} ({x['quem']}): {x['como']}")
                for x in le()['itens']
            ]
        elif a.c == 'criar':
            x = cria(a.a, a.b, a.como, 'ia', a.prova1, a.prova2)
            print('Criada', x['id'])
        else:
            apaga(a.id)
            print('Apagada')
    except ValueError as e:
        sys.exit(f'NAO LIGOU: {e}')
