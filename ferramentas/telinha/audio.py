"""Passa fala para texto, em português, no processador e sem internet (faster-whisper).
transcreve(caminho) -> linhas "[min:seg - min:seg] texto". Roda num processo separado, com as peças de pecas/audio."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

PECAS = Path(os.environ.get('EY_PECAS') or Path(__file__).parents[2] / 'pecas')
AQUI = PECAS / 'audio'
MAX_MB, MAX_MIN = 500, 120
MOTOR = r'''
import sys, json
def sai(**d): sys.stdout.buffer.write(json.dumps(d).encode()); sys.exit()
try:
    import av, numpy as np
    from faster_whisper import WhisperModel
except Exception: sai(erro='Falta a peça de áudio. Baixe em Adicionar ferramentas.')
arq, modelo, fios, maximo = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
try:  # abre o som aqui mesmo (wav, mp3, m4a, ogg do WhatsApp, vídeo), com limite de duração
    P, n = [], 0
    with av.open(arq) as c:
        if not c.streams.audio: sai(erro='Esse arquivo não tem som.')
        r = av.AudioResampler(format='s16', layout='mono', rate=16000)
        for f in c.decode(audio=0):
            for g in r.resample(f): P.append(g.to_ndarray()[0]); n += g.samples
            if n > maximo*16000: sai(erro=f'Áudio grande demais: o limite é {maximo//60} minutos.')
        for g in r.resample(None): P.append(g.to_ndarray()[0]); n += g.samples
    if n < 1600: sai(erro='Esse arquivo não tem som que dê para ouvir.')
    som = np.concatenate(P).astype(np.float32)/32768
except SystemExit: raise
except Exception: sai(erro='Não consegui abrir: o arquivo não é um áudio ou está quebrado.')
try:
    m = WhisperModel(modelo, device='cpu', compute_type='int8', cpu_threads=fios, local_files_only=True)
    S, _ = m.transcribe(som, language='pt', beam_size=5, vad_filter=True, condition_on_previous_text=False)
    sai(trechos=[[s.start, s.end, s.text.strip()] for s in S])
except SystemExit: raise
except Exception as e: sai(erro='O leitor de áudio falhou: ' + str(e)[:160])
'''


def modelo():
    """Pasta do modelo: a baixada por aqui ou uma que o PC já tinha (cache do Hugging Face)."""
    hub = Path(
        os.environ.get('HF_HUB_CACHE')
        or Path(os.environ.get('HF_HOME') or Path.home() / '.cache/huggingface') / 'hub'
    )
    for p in [
        AQUI / 'modelo',
        *(
            x
            for t in ('small', 'base')
            for x in hub.glob(f'models--Systran--faster-whisper-{t}/snapshots/*')
        ),
    ]:
        if all((p / f).is_file() for f in ('model.bin', 'config.json', 'tokenizer.json')):
            return p


def pronto():
    """(dá para usar?, explicação)."""
    if not (AQUI / 'pronto.txt').exists() and not importlib.util.find_spec('faster_whisper'):
        return False, 'Falta a peça de áudio.'
    return (True, '') if modelo() else (False, 'Falta o modelo de voz.')


def trechos(caminho):
    """[(início, fim, texto)] em segundos."""
    f = Path(caminho)
    if not f.is_file():
        raise ValueError('Não achei esse arquivo.')
    if not 0 < f.stat().st_size <= MAX_MB * 10**6:
        raise ValueError(f'Arquivo vazio ou maior que {MAX_MB} MB.')
    ok, por = pronto()
    if not ok:
        raise ValueError(por + ' Baixe em Adicionar ferramentas.')
    amb = dict(os.environ, HF_HUB_OFFLINE='1', PYTHONDONTWRITEBYTECODE='1')
    if (AQUI / 'pronto.txt').exists():
        amb['PYTHONPATH'] = str(AQUI)
    try:
        r = subprocess.run(
            [
                sys.executable.replace('pythonw', 'python'),
                '-X',
                'utf8',
                '-c',
                MOTOR,
                str(f.resolve()),
                str(modelo()),
                str(min(8, max(2, (os.cpu_count() or 4) // 2))),
                str(MAX_MIN * 60),
            ],
            capture_output=True,
            timeout=3600,
            creationflags=0x08000000,
            env=amb,
            cwd=Path(__file__).parent,
        )
    except subprocess.TimeoutExpired:
        raise ValueError('Demorou demais e parei.') from None
    try:
        d = json.loads(r.stdout)
    except ValueError:
        raise ValueError('O leitor de áudio parou no meio. Pode ter faltado memória.') from None
    if 'erro' in d:
        raise ValueError(d['erro'])
    return [tuple(x) for x in d['trechos']]


def _t(s):
    h, r = divmod(int(s), 3600)
    m, s = divmod(r, 60)
    return f'{h}:{m:02}:{s:02}' if h else f'{m:02}:{s:02}'


def transcreve(caminho):
    T = trechos(caminho)
    return (
        '\n'.join(f'[{_t(a)} - {_t(b)}] {x}' for a, b, x in T) if T else '(não ouvi nenhuma fala)'
    )


if __name__ == '__main__':
    import time

    sys.stdout.reconfigure(encoding='utf-8')
    a = time.time()
    try:
        print(transcreve(sys.argv[1]))
        print(f'({time.time() - a:.1f} s)')
    except (ValueError, IndexError) as e:
        print(e)
