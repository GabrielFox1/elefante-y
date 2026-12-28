"""O programa começa vazio: só tem o que a pessoa guardou.

Até 27/12/2026 ele vinha com textos de exemplo (aerodinâmica, Machado de Assis). Quem atualiza deixa de ver esses
textos, uma vez só, e apenas os idênticos aos que vieram junto. Vão para a lixeira do Mapa: dá para recuperar.
"""

import contextlib
import hashlib
import io
import json
from pathlib import Path

AQUI = Path(__file__).parent


def cria_vazio(banco, Y):
    """Sem banco, o programa falhava em todas as abas."""
    if not banco.exists():
        banco.parent.mkdir(parents=True, exist_ok=True)
        Y.Banco(str(banco), criar=True).fecha()


def tira_exemplos(banco, Y, ligacoes):
    """Quantos textos de exemplo saíram. A marca impede de mexer outra vez."""
    marca = banco.with_name('sem-exemplos.txt')
    if marca.exists() or not banco.exists():
        return 0
    conhecidos = json.loads((AQUI / 'exemplos.json').read_text('utf-8'))
    b = Y.Banco(str(banco))
    try:
        achados = [
            (n, Path(nome.replace('\\', '/')).name)
            for n, nome in b.c.execute(
                'select id, nome from doc where apagado is null and por is null'
            ).fetchall()
            if hashlib.sha256(b.original(n)).hexdigest() in conhecidos
        ]
    finally:
        b.fecha()
    for n, _ in achados:
        with contextlib.redirect_stdout(io.StringIO()):
            Y.main([str(banco), 'apagar', f'D{n}'])
    nomes = {nome.removesuffix('.txt') for _, nome in achados}
    for x in list(ligacoes.le()['itens']):
        if x['a'] in nomes and x['b'] in nomes and x['quem'] == 'ia':
            ligacoes.apaga(x['id'])
    marca.write_text(f'{len(achados)} textos de exemplo foram para a lixeira do Mapa.\n', 'utf-8')
    return len(achados)
