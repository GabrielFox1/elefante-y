"""Abre o Elefante Y como programa: liga o motor (se ainda nao estiver ligado) e mostra a janela."""

import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

A = Path(__file__).parent
sys.path.insert(0, str(A))
import rede  # tira do proxy o que e deste PC
import porta
import versao

V = versao.le()
if (A.parents[1] / 'versao.json').exists():  # outro programa na mesma porta: a janela dele abria no lugar desta
    V['porta'] = porta.escolhe(V['porta'])
U = f"http://127.0.0.1:{V['porta']}/"


def vivo():
    try:
        return urllib.request.urlopen(U + 'info', timeout=4).status == 200
    except OSError:
        return False


def atualiza():
    """Na pasta do projeto: se algum programa mudou depois que o motor ligou, desliga o motor antigo para o novo entrar."""
    try:
        i = json.load(urllib.request.urlopen(U + 'info', timeout=4))
    except OSError, ValueError:
        return
    if (
        (A.parents[1] / 'versao.json').exists()
        or 'pid' not in i
        or max(f.stat().st_mtime for f in A.glob('*.py')) <= i['desde']
    ):
        return
    subprocess.run(
        ['taskkill', '/PID', str(int(i['pid'])), '/F'],
        creationflags=0x08000000,
        capture_output=True,
    )
    time.sleep(0.6)


atualiza()
if not vivo():
    subprocess.Popen(
        [sys.executable.replace('pythonw', 'python'), '-X', 'utf8', str(A / 'servidor.py')],
        cwd=A,
        creationflags=0x08000000,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(40):
        if vivo():
            break
        time.sleep(0.25)
E_ = [
    Path(os.environ.get(v, 'C:/')) / r'Microsoft\Edge\Application\msedge.exe'
    for v in ('ProgramFiles(x86)', 'ProgramFiles')
]
e = next((x for x in E_ if x.exists()), None)
subprocess.Popen([str(e), '--app=' + U, '--window-size=1150,850']) if e else os.startfile(U)
