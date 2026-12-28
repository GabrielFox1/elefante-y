"""Conversas guardadas no PC da pessoa, uma por arquivo, em bancos/conversas/. Nada vai para a internet. As imagens nao sao guardadas."""

import json
import os
import re
import threading
import time
from pathlib import Path

import disco

D = Path(__file__).parents[2] / 'bancos/conversas'
TR = threading.Lock()
RE = re.compile(r'[0-9]{13,16}')
MAIS_MENSAGENS = 200
PASSOU = (
    f'Esta conversa passou de {MAIS_MENSAGENS} mensagens: só as últimas {MAIS_MENSAGENS} ficam '
    'guardadas. Para não perder as antigas, comece uma conversa nova.'
)


def arq(i):
    if not isinstance(i, str) or not RE.fullmatch(i):
        raise ValueError('Conversa desconhecida.')
    return D / (i + '.json')


def lista(D=D):
    o = []
    for f in D.glob('*.json') if D.exists() else []:
        try:
            d = json.loads(f.read_text('utf-8'))
            o.append(
                dict(
                    id=f.stem,
                    titulo=d['titulo'],
                    quando=d['quando'],
                    n=len(d['msgs']),
                    pasta=d.get('pasta', ''),
                )
            )
        except OSError, ValueError, KeyError:
            pass
    return sorted(o, key=lambda x: -x['quando'])


def abre(i):
    try:
        return json.loads(arq(i).read_text('utf-8'))
    except FileNotFoundError:
        raise ValueError('Essa conversa não existe mais.')


def junta(velhas, novas, viu):
    """Duas janelas na mesma conversa: mantem o que a outra gravou e esta ainda nao viu. Mensagem sem 'id' (conversa antiga) segue a regra de antes: vale o que chegou."""
    tem = {m.get('id') for m in novas}
    falta = [m for m in velhas if m.get('id') and m['id'] not in tem and m['id'] not in viu]
    if not falta:
        return novas, False
    o = novas + falta
    ant = 0
    ch = []
    for m in o:  # sem id fica onde estava
        ant = int(m['id']) if str(m.get('id') or '').isdigit() else ant
        ch.append(ant)
    return [m for _, _, m in sorted(zip(ch, range(len(o)), o))], True


def insiste(faz, segundos=2):
    """Antivírus e OneDrive seguram o arquivo por instantes: tenta de novo e, se não der, avisa."""
    fim = time.monotonic() + segundos
    while True:
        try:
            return faz()
        except FileNotFoundError:
            raise
        except OSError as erro:
            if time.monotonic() > fim:
                raise ValueError(
                    'Outro programa está usando o arquivo desta conversa. Tente de novo.'
                ) from erro
            time.sleep(0.1)


def guardada(f, segundos=2):
    """O que já está no arquivo, ou {} se ele não existe. Arquivo preso não é conversa vazia, e o
    estragado ganha uma cópia ao lado: gravar por cima perderia as mensagens."""
    try:
        d = json.loads(insiste(lambda: f.read_text('utf-8'), segundos))
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError, UnicodeDecodeError:
        d = None
    if isinstance(d, dict) and isinstance(d.get('msgs'), list):
        d['msgs'] = [m for m in d['msgs'] if isinstance(m, dict)]
        return d
    disco.troca(f, f.with_name(f'{f.stem}-{time.time_ns()}.estragada'))
    return {}


def une(velha, nova):
    """As duas cópias numa só, na ordem em que as mensagens foram feitas. Mensagem antiga, sem id, só
    conta como repetida se for igual inteira."""
    cara = lambda m: str(m['id']) if m.get('id') else json.dumps(m, sort_keys=True)
    msgs_da_nova = nova.get('msgs', [])
    tem = {cara(m) for m in msgs_da_nova}
    faltam = [m for m in velha.get('msgs', []) if cara(m) not in tem]
    juntas = [m for m in faltam if not m.get('id')]  # as sem id são as mais antigas
    com_id = [m for m in faltam if m.get('id')]
    msgs, _ = junta(com_id, msgs_da_nova, set())
    return {
        'titulo': 'Conversa',
        'pasta': '',
        'quando': time.time(),
        **velha,
        **nova,
        'msgs': juntas + msgs,
    }


def grava(f, d):
    novo = f.with_suffix('.novo')
    novo.write_text(json.dumps(d, ensure_ascii=False), 'utf-8')
    disco.troca(novo, f)


def muda_de_lugar(de, para):
    """Leva a conversa. Se já existe uma lá, junta as duas."""
    if not de.exists():
        return
    if not para.exists():
        return disco.troca(de, para)
    velha, nova = sorted((guardada(de), guardada(para)), key=lambda d: d.get('quando', 0))
    if velha or nova:
        grava(para, une(velha, nova))
    insiste(lambda: de.unlink(missing_ok=True))


def guarda(i, msgs, titulo='', viu=None):
    f = arq(i)
    msgs = [m for m in msgs if isinstance(m, dict)]
    if not msgs:
        raise ValueError('Conversa vazia.')
    with TR:
        velho = guardada(f)
        juntou = False
        if viu is not None:
            msgs, juntou = junta(velho.get('msgs', []), msgs, {str(x) for x in viu})
        passou = len(msgs) > MAIS_MENSAGENS
        msgs = msgs[-MAIS_MENSAGENS:]
        t = re.sub(
            r'\s+', ' ', titulo or velho.get('titulo') or str(msgs[0].get('q') or 'Imagem')
        ).strip()[:70]
        D.mkdir(parents=True, exist_ok=True)
        n = f.with_suffix('.novo')
        n.write_text(
            json.dumps(
                dict(
                    titulo=t,
                    pasta=velho.get('pasta', ''),
                    quando=time.time(),
                    msgs=[{k: v for k, v in m.items() if k != 'imgs'} for m in msgs],
                ),
                ensure_ascii=False,
            ),
            'utf-8',
        )
        disco.troca(n, f)
    return dict(
        ok=True,
        titulo=t,
        **(dict(juntou=True, msgs=msgs) if juntou else {}),
        **(dict(aviso=PASSOU) if passou else {}),
    )


def muda(i, titulo=None, pasta=None):
    """Troca o nome ou a pasta, sem mexer nas mensagens nem na data. Pasta vazia = sem pasta."""
    lim = lambda s, n: re.sub(r'\s+', ' ', str(s)).strip()[:n]
    with TR:  # ler aqui dentro: uma resposta pode estar sendo gravada agora
        d = abre(i)
        if titulo is not None:
            d['titulo'] = lim(titulo, 70) or d['titulo']
        if pasta is not None:
            d['pasta'] = lim(pasta, 40)
        f = arq(i)
        n = f.with_suffix('.novo')
        n.write_text(json.dumps(d, ensure_ascii=False), 'utf-8')
        disco.troca(n, f)
    return dict(ok=True, titulo=d['titulo'], pasta=d.get('pasta', ''))


def apaga(i):
    """Vai para uma pasta ao lado; da para voltar."""
    f = arq(i)
    L = D / 'apagadas'
    L.mkdir(parents=True, exist_ok=True)
    with TR:
        muda_de_lugar(f, L / f.name)
    return dict(ok=True)


def apaga_para_sempre(i):
    """Só o que já está na lixeira. Não volta mais."""
    f = D / 'apagadas' / arq(i).name
    with TR:
        insiste(lambda: f.unlink(missing_ok=True))
    return dict(ok=True)


def volta(i):
    with TR:
        muda_de_lugar(D / 'apagadas' / arq(i).name, arq(i))
    return dict(ok=True)


def anexos_em_uso():
    """Os números dos arquivos que alguma conversa cita, inclusive as da lixeira."""
    usados = set()
    for f in D.glob('**/*.json') if D.exists() else ():
        try:
            texto = f.read_text('utf-8')
        except OSError:
            continue
        usados.update(re.findall(r'"id": ?"(\d{17,22})"', texto))
    return usados


def apagadas():
    return lista(D / 'apagadas')
