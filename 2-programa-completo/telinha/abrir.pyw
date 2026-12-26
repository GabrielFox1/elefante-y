"""Abre o Elefante Y como programa: liga o motor (se ainda nao estiver ligado) e mostra a janela."""
import os, subprocess, sys, time, urllib.request
from pathlib import Path
A = Path(__file__).parent; U = 'http://127.0.0.1:8767/'
def vivo():
    try: return urllib.request.urlopen(U+'info', timeout=4).status == 200
    except OSError: return False
if not vivo():
    subprocess.Popen([sys.executable.replace('pythonw', 'python'), '-X', 'utf8', str(A/'servidor.py')], cwd=A, creationflags=0x08000000, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if vivo(): break
        time.sleep(.25)
E_ = [Path(os.environ.get(v, 'C:/'))/r'Microsoft\Edge\Application\msedge.exe' for v in ('ProgramFiles(x86)', 'ProgramFiles')]
e = next((x for x in E_ if x.exists()), None)
subprocess.Popen([str(e), '--app='+U, '--window-size=1150,850']) if e else os.startfile(U)
