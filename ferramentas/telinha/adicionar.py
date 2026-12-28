"""Adicionar ferramentas: ve o que a pessoa ja tem e baixa o que falta, sempre do site oficial.
Cada arquivo tem o endereco e a impressao digital (sha256) anotados em catalogo.json: se o que chegou for diferente, nao entra."""

import hashlib
import importlib
import importlib.util
import json
import os
import shutil
import ssl
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import disco
import leitor as LT
import perguntar as PG
import versao as VE

try:
    import bases as BS
except ImportError:
    BS = None
OFICIAIS = (
    'https://files.pythonhosted.org/',
    'https://huggingface.co/',
    'https://download.kiwix.org/',
    'https://github.com/leejet/stable-diffusion.cpp/releases/',
)
NOSSO = os.environ.get(
    'EY_NOSSO', 'https://github.com/GabrielFox1/elefante-y/releases/'
)  # de onde vem o que e nosso
R = Path(__file__).parents[2]
PECAS = R / 'pecas'
LIG = R / 'bancos/bases.json'
TR = threading.Lock()
ANDA = {}
CONFERINDO = 15 * 60  # segundos: o Ollama pode ficar calado enquanto confere gigas num HD lento
ELEFANTE = dict(
    nome='Elefante Y',
    diz='Guarda os seus textos e PDFs em menos espaço, com busca e mapa. O Anacoreta passa a responder com eles. Já veio neste pacote: não baixa nada.',
)


def catalogo():
    L = le_catalogo()
    if VE.le()['modo'] != 'eremita' and ja_veio():
        return [
            dict(x, diz=x['diz'] + ' Já veio neste programa: é só ligar.', arquivos=[], tam=1)
            if x['tipo'] == 'nosso'
            else x
            for x in L
        ]
    e = VE.le()['modo'] == 'eremita'
    return [dict(x, **ELEFANTE, arquivos=[], tam=1) if e and x['tipo'] == 'nosso' else x for x in L]


def ja_veio():
    """No instalador único, as peças do Anacoreta já estão aqui: ligar não baixa nada."""
    pecas_dele = Path(sys.executable).parent / 'Lib/site-packages/primp'
    return pecas_dele.is_dir() and (R / 'versao.json').exists()


def le_catalogo():
    return [
        x
        for n in ('catalogo.json', 'catalogo-extras.json')
        if (f := Path(__file__).parent / n).exists()
        for x in json.loads(f.read_text('utf-8'))
    ]


def ligadas():
    """Bancos de dados ligados. Sem escolha feita, vale o padrao de cada um."""
    if not BS:
        return []
    try:
        d = json.loads(LIG.read_text('utf-8'))
    except OSError, ValueError:
        d = {}
    return [b['id'] for b in BS.BASES if d.get(b['id'], True) is True]


def modelos():
    try:
        return {
            m['name']
            for m in json.load(urllib.request.urlopen(PG.OL + '/api/tags', timeout=4))['models']
        }
    except OSError, ValueError, KeyError:
        return None


def situacao(x, M):
    """(situacao, explicacao): tem, falta ou semollama."""
    if x['tipo'] == 'nosso':
        return ('tem', 'Já está no programa.') if VE.le()['modo'] == 'junto' else ('falta', '')
    if x.get('precisa') and VE.le()['modo'] == 'guardador':
        return 'precisa', 'Precisa de O Anacoreta. Adicione ele primeiro.'
    if x['tipo'] == 'modelo':
        return (
            ('semollama', 'Precisa do Ollama aberto.')
            if M is None
            else ('tem', 'Já está no seu PC.')
            if x['modelo'] in M
            else ('falta', '')
        )
    if x['tipo'] == 'embutida':
        return 'tem', 'Já vem junto.'
    if (PECAS / x['id'] / 'pronto.txt').exists():
        return 'tem', 'Baixado por aqui.'
    if x.get('so_daqui'):  # quem sabe se esta completo e a propria ferramenta
        try:
            return (
                ('tem', 'Achei no seu PC. Não precisa baixar.')
                if importlib.import_module(
                    dict(calculadora='calcula').get(x['id'], x['id'])
                ).pronto()[0]
                else ('falta', '')
            )
        except ImportError, OSError, AttributeError:
            return 'falta', ''
    if importlib.util.find_spec(x['modulo']) or any(
        p.is_file() and (p.parents[1] / 'Lib/site-packages' / x['modulo']).is_dir() for p in LT.FORA
    ):
        return 'tem', 'Achei no seu PC. Não precisa baixar.'
    return 'falta', ''


def lista():
    M = modelos()
    o = []
    for x in catalogo():
        s, e = situacao(x, M)
        a = ANDA.get(x['id']) or {}
        o.append(
            dict(
                id=x['id'],
                nome=x['nome'],
                diz=x['diz'],
                site=x['site'],
                licenca=x['licenca'],
                tam=x.get('tam') or sum(f['tam'] for f in x.get('arquivos', [])),
                reabrir=bool(a.get('reabrir')),
                estado='baixando' if a.get('vivo') else s,
                explica=a.get('erro') or e,
                feito=a.get('feito', 0),
                total=a.get('total', 0),
                tirar=(PECAS / x['id']).exists() and not a.get('vivo'),
            )
        )
    L = ligadas()
    return dict(
        itens=o,
        bases=[
            dict({k: b[k] for k in ('id', 'nome', 'diz', 'site', 'licenca')}, ligada=b['id'] in L)
            for b in (BS.BASES if BS else [])
        ],
    )


def liga(i, v):
    if not BS or i not in {b['id'] for b in BS.BASES}:
        raise ValueError('Banco de dados desconhecido.')
    with TR:
        L = ligadas()
        d = {b['id']: (v if b['id'] == i else b['id'] in L) for b in BS.BASES}
        LIG.parent.mkdir(exist_ok=True)
        LIG.write_text(json.dumps(d), 'utf-8')


def abre(u, corpo=None, prazo=60):
    r = urllib.request.Request(
        u,
        corpo,
        {'User-Agent': 'ElefanteY/1.0', **({'Content-Type': 'application/json'} if corpo else {})},
    )
    try:
        return urllib.request.urlopen(r, timeout=prazo)
    except urllib.error.URLError as e:  # certificado vencido guardado no Windows: tenta so com as raizes, sem desligar a conferencia
        if not BS or not isinstance(e.reason, ssl.SSLCertVerificationError):
            raise
        return urllib.request.urlopen(r, timeout=prazo, context=BS.contexto_raiz())


def pecas(x, a):
    """Baixa para uma pasta ao lado, confere tudo e so entao troca o nome. Se parar no meio, nada fica pela metade."""
    fim = PECAS / x['id']
    tmp = PECAS / (x['id'] + '-chegando')
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    tot = sum(f['tam'] for f in x['arquivos'])
    a['total'] = tot
    precisa = (
        sum(f['tam'] * (1.1 if f.get('como') == 'arquivo' else 5) for f in x['arquivos']) + 3e8
    )
    try:
        if shutil.disk_usage(tmp).free < precisa:
            raise ValueError(
                f'Falta espaço no disco: precisa de uns {precisa / 1e9:.1f} GB livres.'.replace(
                    '.', ',', 1
                )
            )
        for f in x['arquivos']:
            if not f['url'].startswith(NOSSO if x['tipo'] == 'nosso' else OFICIAIS):
                raise ValueError('Endereço fora do site oficial.')
            z = tmp / 'x.zip'
            h = hashlib.sha256()
            with abre(f['url']) as r, z.open('wb') as s:
                while k := r.read(1 << 17):
                    if a.get('para'):
                        raise ValueError('Você parou.')
                    s.write(k)
                    h.update(k)
                    a['feito'] += len(k)
            if h.hexdigest() != f['sha256']:
                raise ValueError('O arquivo chegou diferente do original. Não instalei.')
            onde = (tmp / f.get('destino', '.')).resolve()
            if onde != tmp.resolve() and tmp.resolve() not in onde.parents:
                raise ValueError('Pacote com caminho estranho. Não instalei.')
            if f.get('como') == 'arquivo':
                onde.parent.mkdir(parents=True, exist_ok=True)
                z.replace(onde)
                continue
            with zipfile.ZipFile(z) as k:
                if any(
                    n.startswith(('/', '\\')) or '..' in Path(n).parts or ':' in n
                    for n in k.namelist()
                ):
                    raise ValueError('Pacote com caminho estranho. Não instalei.')
                k.extractall(onde)
            z.unlink()
        (tmp / 'pronto.txt').write_text('ok', 'utf-8')
        shutil.rmtree(fim, ignore_errors=True)
        disco.troca(tmp, fim, 10)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def nosso(x, a):
    """O complemento traz so as pecas que faltam; o programa ja esta aqui. Depois de conferido, muda o versao.json."""
    v = R / 'versao.json'
    d = json.loads(v.read_text('utf-8'))
    if d['modo'] == 'eremita' or ja_veio():
        return junta(v, d, a)
    if not x['arquivos']:
        raise ValueError('Este complemento ainda não foi publicado.')
    pecas(x, a)
    de = PECAS / x['id']
    sp = Path(sys.executable).parent / 'Lib/site-packages'
    shutil.copytree(de / 'pecas', sp, dirs_exist_ok=True)
    shutil.rmtree(de, ignore_errors=True)
    importlib.invalidate_caches()
    junta(v, d, a)


def junta(v, d, a):
    n = v.with_suffix('.novo')
    n.write_text(json.dumps(dict(d, modo='junto'), ensure_ascii=False), 'utf-8')
    os.replace(n, v)
    a['reabrir'] = True


def modelo(x, a):
    pedido = json.dumps(dict(model=x['modelo'], stream=True)).encode()
    with abre(PG.OL + '/api/pull', pedido, CONFERINDO) as r:
        P = {}
        for l in r:
            if a.get('para'):
                raise ValueError(
                    'Você parou. O que já baixou fica guardado e continua de onde parou.'
                )
            d = json.loads(l)
            if d.get('error'):
                raise ValueError('O Ollama não conseguiu: ' + str(d['error'])[:120])
            if d.get('digest'):
                P[d['digest']] = (d.get('completed', 0), d.get('total', 0))
                a['feito'], a['total'] = (sum(v[i] for v in P.values()) for i in (0, 1))


def trabalha(x, a):
    try:
        dict(modelo=modelo, nosso=nosso).get(x['tipo'], pecas)(x, a)
    except ValueError as e:
        a['erro'] = str(e)
    except urllib.error.HTTPError as e:
        a['erro'] = (
            'Ainda não foi publicado no GitHub.'
            if e.code == 404 and x['tipo'] == 'nosso'
            else 'O site não respondeu direito. Tente mais tarde.'
        )
    except (OSError, zipfile.BadZipFile) as e:
        if disco.cheio(e):
            a['erro'] = disco.CHEIO
        elif isinstance(e, zipfile.BadZipFile) or disco.de_rede(e):
            a['erro'] = 'A internet caiu ou o site não respondeu. Tente de novo.'
        else:
            a['erro'] = disco.PRESO
    finally:
        a['vivo'] = False


def poe(i):
    x = next((x for x in catalogo() if x['id'] == i), None)
    if not x:
        raise ValueError('Ferramenta desconhecida.')
    with TR:
        if any(a.get('vivo') for a in ANDA.values()):
            raise ValueError('Espere a outra terminar de baixar.')
        s, e = situacao(x, modelos())
        if s == 'tem':
            return dict(ok=True, aviso=e)
        if s == 'precisa':
            raise ValueError(e)
        if s == 'semollama':
            raise ValueError('Abra o Ollama primeiro. Se não tiver, baixe em ollama.com.')
        ANDA[i] = a = dict(vivo=True, feito=0, total=0)
    threading.Thread(target=trabalha, args=(x, a), daemon=True).start()
    return dict(ok=True, aviso='Baixando do site oficial.')


def poe_todas(ids):
    """As ferramentas de um pacote, uma depois da outra. Se uma falha, as outras continuam."""
    with TR:
        if any(a.get('vivo') for a in ANDA.values()):
            raise ValueError('Espere a outra terminar de baixar.')
        instaladas = modelos()
        faltam = [x for x in catalogo() if x['id'] in ids and situacao(x, instaladas)[0] == 'falta']
        for x in faltam:
            ANDA[x['id']] = dict(vivo=True, feito=0, total=0)
    if not faltam:
        return dict(ok=True, aviso='Você já tem todas.')

    def uma_por_vez():
        for x in faltam:
            trabalha(x, ANDA[x['id']])

    threading.Thread(target=uma_por_vez, daemon=True).start()
    return dict(ok=True, aviso='Baixando dos sites oficiais, uma por vez.')


def para(i):
    if i in ANDA:
        ANDA[i]['para'] = True


def tira(i):
    """So apaga o que foi baixado por aqui; o que a pessoa ja tinha fica."""
    if i not in {x['id'] for x in catalogo()} or (ANDA.get(i) or {}).get('vivo'):
        raise ValueError('Não dá para tirar agora.')
    shutil.rmtree(PECAS / i, ignore_errors=True)
    ANDA.pop(i, None)
