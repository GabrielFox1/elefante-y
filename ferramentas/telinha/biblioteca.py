"""Biblioteca: PDFs de sites que a pessoa liberou.
Site aberto: procura "filetype:pdf" so nos sites da lista e baixa um por vez, quando a pessoa clica.
Site com login: abre um navegador separado, a pessoa entra na conta dela, e o PDF que ela baixar ali cai numa pasta que o programa olha.
A senha nunca passa por aqui, e o programa nao baixa nada sozinho usando a conta de ninguem."""

import html
import json
import os
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import adicionar as AD
import internet as NET
import sites as ST

R = Path(__file__).parents[2]
LISTA = R / 'bancos/biblioteca.json'
ENTRA = R / 'bancos/pdfs-chegando'
PERFIL = R / 'bancos/navegador-da-biblioteca'
FICA = R / 'bancos/pdfs'
MAX = 80_000_000
TR = threading.Lock()
VIGIA = dict(ate=0, vivo=False, feitos=[])


def le():
    try:
        L = json.loads(LISTA.read_text('utf-8'))
    except OSError, ValueError:
        return []
    return [str(x) for x in L if isinstance(x, str)][:40]


def muda(site, tirar=False):
    h = (
        (urllib.parse.urlsplit(site if '://' in site else 'https://' + site).hostname or '')
        .lower()
        .removeprefix('www.')
    )
    if not re.fullmatch(r'([a-z0-9-]+\.)+[a-z]{2,}', h):
        raise ValueError('Escreva o endereço do site, como scielo.br.')
    with TR:
        L = [x for x in le() if x != h] + ([] if tirar else [h])
        LISTA.parent.mkdir(exist_ok=True)
        LISTA.write_text(json.dumps(sorted(L), ensure_ascii=False), 'utf-8')
    return sorted(L)


def dentro(u, L):
    h = (urllib.parse.urlsplit(u).hostname or '').lower()
    return any(h == s or h.endswith('.' + s) for s in L)


def procura(tema):
    """Ate 12 PDFs, so dos sites da lista. O tema vai para os buscadores."""
    L = le()
    tema = re.sub(r'\s+', ' ', re.sub(r'[^\w \-]', ' ', tema)).strip()[:120]
    if not L:
        raise ValueError('Libere pelo menos um site primeiro.')
    if len(tema) < 3:
        raise ValueError('Escreva o assunto dos PDFs.')
    from concurrent.futures import ThreadPoolExecutor

    def busca(q, onde, n):
        try:
            return NET.uma_(q, onde, n)
        except OSError, ValueError, subprocess.TimeoutExpired:
            return None

    def um(s):
        a = busca(f'{tema} filetype:pdf site:{s}', 'yahoo', 8)
        o = [
            x for x in a or [] if eh_pdf(x['url'])
        ]  # so o Yahoo respeitou "filetype" (medido em 26/12/2026)
        if len(o) >= 4:
            return o
        b = busca(f'{tema} site:{s}', 'auto', 8)
        for x in (b or [])[:6]:
            if eh_pdf(x['url']):
                o.append(x)
            elif dentro(x['url'], L) and (p := na_pagina(x['url'], L)):
                o.append(dict(x, url=p))
        return None if a is None and b is None else o

    with ThreadPoolExecutor(3) as e:
        X = list(e.map(um, L[:9]))
    if all(x is None for x in X):
        raise ValueError('A internet não respondeu. Tente de novo.')
    o = []
    v = set()
    for k in range(5):
        for x in X:
            if (
                x
                and k < len(x)
                and x[k]['url'] not in v
                and dentro(x[k]['url'], L)
                and ST.permitido(x[k]['url'])
            ):
                v.add(x[k]['url'])
                o.append(
                    dict(
                        titulo=x[k]['titulo'],
                        url=re.sub(r'^http:', 'https:', x[k]['url']),
                        texto=x[k]['texto'][:220],
                        pdf=True,
                    )
                )
    return sorted(o, key=lambda x: not x['pdf'])[:12]


def eh_pdf(u):
    return bool(re.search(r'\.pdf($|[?#])|format=pdf', u, re.I))


def na_pagina(u, L):
    """O PDF costuma ser um botao dentro da pagina do artigo. Devolve o endereco dele, se for de um site liberado."""
    u = re.sub(r'^http:', 'https:', u)
    try:
        if not NET.publico(u):
            return ''
        with urllib.request.build_opener(
            SoDaLista, urllib.request.HTTPSHandler(context=AD.BS.contexto_raiz())
        ).open(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=9) as r:
            if 'html' not in r.headers.get('Content-Type', ''):
                return ''
            h = r.read(1_500_000).decode('utf-8', 'replace')
            u = r.url
    except OSError, ValueError:
        return ''
    m = re.search(r'citation_pdf_url"[^>]*content="([^"]+)', h) or re.search(
        r'href="([^"]+(?:\.pdf|format=pdf)[^"]*)"', h, re.I
    )
    p = (
        re.sub(r'^http:', 'https:', urllib.parse.urljoin(u, html.unescape(m[1]).strip()))
        if m
        else ''
    )
    return p if dentro(p, L) else ''


class SoDaLista(urllib.request.HTTPRedirectHandler):
    def redirect_request(s, req, fp, cod, msg, h, nova):
        if not dentro(nova, le()) or not NET.publico(nova):
            raise ValueError('O link levou para fora dos sites que você liberou.')
        return super().redirect_request(req, fp, cod, msg, h, nova)


def baixa(u, guarda):
    """Um PDF aberto, por clique. guarda: servidor.guarda_pdf. O original fica em bancos/pdfs."""
    if not u.startswith('https://') or not dentro(u, le()) or not NET.publico(u):
        raise ValueError('Esse endereço não está nos sites que você liberou.')
    n = (
        re.sub(r'[^\w \-.]', '', urllib.parse.unquote(u.split('?')[0].rstrip('/').split('/')[-1]))[
            -70:
        ]
        or 'documento'
    )
    n = n if n.lower().endswith('.pdf') else n + '.pdf'
    FICA.mkdir(exist_ok=True)
    f = FICA / n
    k = 2
    ab = urllib.request.build_opener(
        SoDaLista, urllib.request.HTTPSHandler(context=AD.BS.contexto_raiz())
    )
    try:
        with ab.open(
            urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40
        ) as r:
            b = r.read(MAX + 1)
            anunciado = r.headers.get('Content-Length') or ''
    except urllib.error.HTTPError as e:
        raise ValueError(
            'Esse site pede login para este PDF. Use "Entrar no site".'
            if e.code in (401, 402, 403)
            else 'O site não entregou o arquivo.'
        )
    except OSError:
        raise ValueError('Não consegui baixar. Tente "Entrar no site".')
    if len(b) > MAX:
        raise ValueError('O PDF passa de 80 MB.')
    if anunciado.isdigit() and len(b) < int(anunciado):
        raise ValueError('A internet caiu no meio e o PDF chegou incompleto. Tente de novo.')
    if not b.lstrip()[:5].startswith(b'%PDF'):
        raise ValueError('O site mostrou uma página em vez do PDF. Use "Entrar no site".')
    while f.exists() and f.read_bytes() != b:
        f = FICA / f'{n[:-4]} {k}.pdf'
        k += 1
    f.write_bytes(b)
    return guarda([f])


def abre(u, guarda):
    """Abre o navegador da biblioteca no site. Quem entra na conta e a pessoa."""
    if not u.startswith('https://') or not dentro(u, le()):
        raise ValueError('Libere esse site primeiro.')
    ENTRA.mkdir(parents=True, exist_ok=True)
    p = PERFIL / 'Default/Preferences'
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps(
                dict(
                    download=dict(
                        default_directory=str(ENTRA),
                        prompt_for_download=False,
                        directory_upgrade=True,
                    ),
                    savefile=dict(default_directory=str(ENTRA)),
                    plugins=dict(always_open_pdf_externally=True),
                )
            ),
            'utf-8',
        )
    e = next(
        (
            x
            for v in ('ProgramFiles(x86)', 'ProgramFiles')
            if (
                x := Path(os.environ.get(v, 'C:/')) / r'Microsoft\Edge\Application\msedge.exe'
            ).exists()
        ),
        None,
    )
    if not e:
        raise ValueError('Não achei o Edge neste PC.')
    subprocess.Popen(
        [str(e), '--user-data-dir=' + str(PERFIL), '--no-first-run', '--new-window', u]
    )
    VIGIA['ate'] = time.time() + 3 * 3600
    with TR:
        if not VIGIA['vivo']:
            VIGIA['vivo'] = True
            threading.Thread(target=vigia, args=(guarda,), daemon=True).start()


def vigia(guarda):
    """Enquanto a janela pode estar em uso, olha a pasta: PDF que terminou de baixar entra no banco e vai para bancos/pdfs."""
    tam = {}
    try:
        while time.time() < VIGIA['ate']:
            for f in ENTRA.glob('*.pdf'):
                try:
                    s = f.stat().st_size
                    if s == 0 or tam.get(f) != s or f.with_name(f.name + '.crdownload').exists():
                        tam[f] = s
                        continue
                    with f.open('rb') as a:
                        ok = a.read(1024).lstrip()[:5].startswith(b'%PDF')
                    FICA.mkdir(exist_ok=True)
                    g = FICA / f.name
                    k = 2
                    while g.exists():
                        g = FICA / f'{f.stem} {k}.pdf'
                        k += 1
                    os.replace(f, g)
                    tam.pop(f, None)
                    r = guarda([g]) if ok else dict(aviso=f'{f.name}: não é um PDF de verdade.')
                    VIGIA['feitos'] = (
                        VIGIA['feitos']
                        + [dict(nome=g.name, aviso=r['aviso'][:200], hora=time.strftime('%H:%M'))]
                    )[-20:]
                except OSError, ValueError:
                    pass
            time.sleep(2)
    finally:
        VIGIA['vivo'] = False


def estado():
    return dict(sites=le(), feitos=VIGIA['feitos'][::-1], olhando=VIGIA['vivo'])
