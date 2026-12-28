"""Le as letras de uma foto antes de a IA olhar. Dois leitores, os dois sem internet:
1) RapidOCR, se ja existir num Python deste PC (melhor em letra pequena e formula); 2) o leitor do proprio Windows. Nenhum e baixado por aqui."""

import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

FORA = [
    Path(x) for x in (os.environ.get('EY_LEITOR', ''), 'D:/OpenWebUI/venv/Scripts/python.exe') if x
]
AQUI = Path(__file__).parents[2] / 'pecas/leitor'  # baixado em Adicionar ferramentas
RAPIDO = r'''
import json, math, sys, logging
logging.disable(50)
from rapidocr import RapidOCR
e = RapidOCR(); o = []
for a in sys.argv[1:]:
    r = e(a, use_cls=False)  # o palpite de "linha virada" errava em foto torta
    B = [(c, t) for c, t, s in zip(r.boxes if r.boxes is not None else [], r.txts or [], r.scores or []) if s > .5]
    def linhas(g):  # gira as posicoes por g graus e junta na mesma linha o que esta na mesma altura
        cs, sn = math.cos(-g*.01745), math.sin(-g*.01745); L = []; o = []
        for c, t in B: P = [(float(p[0]*cs-p[1]*sn), float(p[0]*sn+p[1]*cs)) for p in c]; L.append((sum(p[1] for p in P)/4, math.dist(c[0], c[3]), min(p[0] for p in P), t))
        for y, h, x, t in sorted(L):
            if o and abs(y-o[-1][0]) < .45*min(h, o[-1][1]): o[-1][2].append((x, t))
            else: o.append([y, h, [(x, t)]])
        return o
    G = [x/4 for x in range(-40, 41)]; m = sorted((math.degrees(math.atan2(c[1][1]-c[0][1], c[1][0]-c[0][0])) for c, t in B), key=abs) or [0]; m = sorted(m)[len(m)//2]
    g = min(G, key=lambda g: (len(linhas(g)), abs(g-m))) if B else 0  # foto torta: fica o giro que deixa as linhas mais alinhadas
    o.append('\n'.join('   '.join(t for _, t in sorted(q)) for _, _, q in linhas(g)))
sys.stdout.buffer.write(json.dumps(o).encode())
'''
WIN = r'''$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.Encoding]::UTF8;Add-Type -AssemblyName System.Runtime.WindowsRuntime
$op=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
function Espera($x,$t){$k=$op.MakeGenericMethod($t).Invoke($null,@($x));[void]$k.Wait(60000);$k.Result}
[void][Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime];[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime];[void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime];[void][Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
$e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language 'pt-BR'));if(!$e){$e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()}
$o=@();foreach($a in ($env:EY_FOTOS -split '\|')){$f=Espera ([Windows.Storage.StorageFile]::GetFileFromPathAsync($a)) ([Windows.Storage.StorageFile]);$s=Espera ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream]);$d=Espera ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder]);$b=Espera ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap]);$r=Espera ($e.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult]);$o+=(($r.Lines|%{$_.Text}) -join "`n");$s.Dispose()}
ConvertTo-Json -Compress -InputObject @($o)'''


def le(imgs):
    """imgs: fotos em base64. Devolve (texto de cada uma, nome do leitor); ([], '') se nenhum leitor funcionou."""
    with tempfile.TemporaryDirectory(prefix='ey-foto-', ignore_cleanup_errors=True) as d:
        A = []
        for i, x in enumerate(imgs):
            f = Path(d) / f'{i}.png'
            f.write_bytes(base64.b64decode(x))
            A.append(str(f))
        for py, amb in [
            (
                Path(sys.executable.replace('pythonw', 'python')),
                dict(os.environ, PYTHONPATH=str(AQUI)),
            )
        ] * (AQUI / 'pronto.txt').exists() + [(x, None) for x in FORA]:
            if not py.is_file():
                continue
            try:
                r = subprocess.run(
                    [str(py), '-X', 'utf8', '-c', RAPIDO, *A],
                    capture_output=True,
                    timeout=90,
                    creationflags=0x08000000,
                    env=amb,
                )
                return json.loads(r.stdout), 'RapidOCR'
            except OSError, ValueError, subprocess.TimeoutExpired:
                pass
        try:
            r = subprocess.run(
                ['powershell', '-NoProfile', '-Command', WIN],
                capture_output=True,
                timeout=90,
                creationflags=0x08000000,
                env=dict(os.environ, EY_FOTOS='|'.join(A)),
            )
            t = json.loads(r.stdout.decode('utf-8-sig', 'replace'))
            return ([t] if isinstance(t, str) else [str(x or '') for x in t]), 'leitor do Windows'
        except OSError, ValueError, subprocess.TimeoutExpired:
            return [], ''


if __name__ == '__main__':
    import sys
    import time

    for a in sys.argv[1:]:
        t = time.time()
        L, m = le([base64.b64encode(Path(a).read_bytes()).decode()])
        print(f'== {a} | {m} | {time.time() - t:.1f} s\n' + '\n'.join(L))
