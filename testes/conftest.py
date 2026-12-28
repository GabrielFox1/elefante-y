"""Deixa os testes acharem o programa e o banco sem instalar nada."""

import sys
from pathlib import Path

RAIZ = Path(__file__).parents[1]
for pasta in ('ferramentas/telinha', 'ferramentas/elefante-y-1.2'):
    sys.path.insert(0, str(RAIZ / pasta))
