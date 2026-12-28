"""Roda todos os testes, alguns arquivos ao mesmo tempo.

py -3.14 testes/roda.py          tudo (uns 2 minutos)
py -3.14 testes/roda.py rapido   so o que leva segundos
"""

import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
LENTOS = {'test_banco.py', 'test_consertos.py'}


def roda(arquivo):
    comando = [sys.executable, '-X', 'utf8', '-m', 'pytest', '-q', '--no-header', '-p']
    comando += ['no:cacheprovider', str(arquivo)]
    saida = subprocess.run(comando, capture_output=True, text=True, encoding='utf-8')
    return arquivo.name, saida.returncode, saida.stdout


def main():
    arquivos = sorted(AQUI.rglob('test_*.py'))
    if 'rapido' in sys.argv[1:]:
        arquivos = [a for a in arquivos if a.name not in LENTOS]
    inicio = time.time()
    falhas = 0
    with ThreadPoolExecutor(4) as fila:
        for nome, codigo, texto in fila.map(roda, arquivos):
            linhas = texto.strip().splitlines() or ['sem saída']
            print('ok   ' if codigo == 0 else 'FALHA', nome, '|', linhas[-1])
            if codigo:
                falhas += 1
                print(texto)
    print(f'{falhas} arquivos com falha, em {time.time() - inicio:.0f} s')
    return bool(falhas)


if __name__ == '__main__':
    sys.exit(main())
