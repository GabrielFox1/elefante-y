"""Monta a abertura do Anacoreta e os desenhos das Ferramentas: o elefantinho (copia de ../prova/elefantinho.js com ganchos para a roupa) + cartas.js + programa.js.
py -3.14 -X utf8 montar.py"""

import subprocess, sys
from pathlib import Path

A = Path(__file__).parent
L = lambda n: (A / n).read_text('utf-8')
e = (A.parent / 'prova/elefantinho.js').read_text('utf-8')
e = e[: e.index('const mapa2=')]  # so o boneco; as cenas da biblioteca nao entram
for a, b in [
    ('EL_L=300,EL_A=104', 'EL_L=420,EL_A=184'),
    (
        "// orelha de la, cabeca, orelha de ca\nlet q=H(19,-14);oval(q[0]+2+or*2,q[1]+1-or*3,5.5,8.5,.35+or*.5);pinta2(4,2,18);",
        "p.manto?.(T);let q=H(19,-14);if(!p.capuz){oval(q[0]+2+or*2,q[1]+1-or*3,5.5,8.5,.35+or*.5);pinta2(4,2,18)}",
    ),
    (
        "oval(q[0],q[1],12,10.5,ca);pinta2(2,3,4);\n",
        "oval(q[0],q[1],12,10.5,ca);pinta2(2,3,4);p.capuz?.(H);\n",
    ),
    ("q=H(5,-22);risco(", "q=H(5,-22);if(!p.capuz)risco("),
    (";risco(q[0]+2,q[1],q[0]+2", ";if(!p.capuz)risco(q[0]+2,q[1],q[0]+2"),
    (";risco(q[0]+4,q[1]+1", ";if(!p.capuz)risco(q[0]+4,q[1]+1"),
    ("// presinha\n", "p.barba?.(H);\n"),
]:
    if e.count(a) != 1:
        sys.exit(f'PAREI: achei {e.count(a)} vezes: {a[:60]}')
    e = e.replace(a, b)
# a abertura: ../../telinha/abertura-eremita.js, posta na pagina pelo servidor.py
pr = '(()=>{' + e + L('cartas.js') + '\n' + L('programa.js') + '})()\n'
r = subprocess.run(['node', '--check', '-'], input=pr.encode(), capture_output=True)
if r.returncode or '</script' in pr:
    sys.exit('programa.js: ' + r.stderr.decode('utf-8', 'replace')[:600])
s = A.parents[1] / 'telinha/abertura-eremita.js'
s.write_text(pr, 'utf-8', newline='\n')
print('ok', s.name, s.stat().st_size)

# os desenhos das Ferramentas, para a tela principal: ../prova/cartas-ferramentas.js (prova/montar.py junta)
ct = (
    'const CARTAF=(()=>{'
    + e
    + L('cartas.js')
    + '\n'
    + L('ferramentas-cartas.js')
    + 'return carta})();\n'
)
r = subprocess.run(['node', '--check', '-'], input=ct.encode(), capture_output=True)
if r.returncode or '</script' in ct:
    sys.exit('ferramentas-cartas.js: ' + r.stderr.decode('utf-8', 'replace')[:600])
(A.parent / 'prova/cartas-ferramentas.js').write_text(ct, 'utf-8', newline='\n')
print('ok cartas-ferramentas.js', len(ct))
