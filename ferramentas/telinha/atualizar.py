"""Atualiza o programa por dentro: ve a ultima versao no GitHub, baixa o instalador, confere e deixa ele trocar os arquivos.
Os textos, as conversas e as escolhas (pasta bancos) nunca sao trocados. So vale na copia instalada, que tem versao.json."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.error
from pathlib import Path

import adicionar as AD
import versao as VE

R = Path(__file__).parents[2]
API = os.environ.get(
    'EY_API', 'https://api.github.com/repos/GabrielFox1/elefante-y/releases/latest'
)
ONDE = R / 'temp-atualizar'
A = dict(vivo=False, feito=0, total=0, erro='', pronto=False)
CACHE = dict(hora=0, r=None)
TR = threading.Lock()


def num(v):
    return tuple(int(x) for x in re.findall(r'\d+', str(v))[:3]) + (0,) * (
        3 - len(re.findall(r'\d+', str(v))[:3])
    )


def minha():
    try:
        return str(json.loads((R / 'versao.json').read_text('utf-8')).get('versao') or '')
    except OSError, ValueError:
        return ''


def arquivo():
    """O instalador de quem baixou so uma parte e o dela; a pasta diz qual foi (o nome nao muda quando chega complemento)."""
    return 'Instalar-' + re.sub(r'[^A-Za-z0-9]+', '-', VE.le()['nome']) + '.exe'


def ve(forca=False):
    m = minha()
    if not m:
        return dict(
            tem=False, versao='', aviso='Esta é a cópia de criação: ela já recebe tudo primeiro.'
        )
    if not forca and CACHE['r'] and time.time() - CACHE['hora'] < 6 * 3600:
        return CACHE['r']
    try:
        with AD.abre(API) as r:
            d = json.load(r)
        a = next((a for a in d['assets'] if a['name'] == arquivo()), None)
    except urllib.error.HTTPError as e:
        return dict(
            tem=False,
            versao=m,
            aviso='Ainda não há versão publicada.'
            if e.code == 404
            else 'O GitHub não respondeu. Tente mais tarde.',
        )
    except OSError, ValueError, KeyError:
        return dict(tem=False, versao=m, aviso='Sem internet para ver se há versão nova.')
    n = d['tag_name'].lstrip('v')
    tem = bool(a) and num(n) > num(m)
    CACHE.update(
        hora=time.time(),
        r=dict(
            tem=tem,
            versao=m,
            nova=n,
            novidades=str(d.get('body') or '')[:1500],
            tam=a['size'] if a else 0,
            url=a['browser_download_url'] if a else '',
            sha=str(a.get('digest') or '') if a else '',
            aviso='' if tem else 'Você já está na versão mais nova.',
        ),
    )
    return CACHE['r']


def trabalha(x):
    try:
        if not x['url'].startswith(AD.NOSSO + 'download/') or not x['sha'].startswith('sha256:'):
            raise ValueError('O arquivo da versão nova não veio do lugar certo. Não baixei.')
        if shutil.disk_usage(R).free < x['tam'] * 6:
            raise ValueError('Falta espaço no disco para atualizar.')
        shutil.rmtree(ONDE, ignore_errors=True)
        ONDE.mkdir()
        f = ONDE / arquivo()
        h = hashlib.sha256()
        A['total'] = x['tam']
        with AD.abre(x['url']) as r, f.open('wb') as s:
            while k := r.read(1 << 17):
                s.write(k)
                h.update(k)
                A['feito'] += len(k)
        if 'sha256:' + h.hexdigest() != x['sha']:
            raise ValueError('O arquivo chegou diferente do original. Não instalei.')
        A['pronto'] = True
        time.sleep(2.5)  # tempo de a tela avisar
        subprocess.Popen(
            [str(f), '/atualizar', str(R), str(os.getpid())],
            cwd=R.parent,
            creationflags=0x00000008,
            close_fds=True,
        )
        time.sleep(0.5)
        os._exit(0)
    except ValueError as e:
        A['erro'] = str(e)
    except OSError, urllib.error.URLError:
        A['erro'] = 'A internet caiu no meio. Nada mudou. Tente de novo.'
    finally:
        A['vivo'] = False


def comeca():
    with TR:  # marca antes de ir a internet: o segundo clique so acompanha o primeiro
        if A['vivo']:
            return
        if any(a.get('vivo') for a in AD.ANDA.values()):
            raise ValueError('Espere a ferramenta terminar de baixar.')
        A.update(vivo=True, feito=0, total=0, erro='', pronto=False)
    try:
        x = ve(True)
        if not x['tem']:
            raise ValueError(x['aviso'])
        threading.Thread(target=trabalha, args=(x,), daemon=True).start()
    except BaseException:
        A['vivo'] = False
        raise


def estado(forca=False):
    r = ve(forca)
    return dict(
        {k: r.get(k, '') for k in ('tem', 'versao', 'nova', 'novidades', 'tam', 'aviso')}, **A
    )


def limpa():
    shutil.rmtree(ONDE, ignore_errors=True)
