"""O programa começa vazio, e quem atualiza deixa de ver só os exemplos que vieram junto."""

import hashlib
import json

import limpo
import pytest


class Ligacoes:
    def __init__(self, itens):
        self.itens = itens

    def le(self):
        return {'itens': self.itens}

    def apaga(self, i):
        self.itens = [x for x in self.itens if x['id'] != i]


@pytest.fixture
def cena(tmp_path, monkeypatch):
    import banco as Y

    (tmp_path / 'aqui').mkdir()
    exemplo = 'Texto de exemplo sobre aviões.\n'
    marca = {hashlib.sha256(exemplo.encode()).hexdigest(): 'Avião.txt'}
    (tmp_path / 'aqui/exemplos.json').write_text(json.dumps(marca), 'utf-8')
    monkeypatch.setattr(limpo, 'AQUI', tmp_path / 'aqui')
    banco = tmp_path / 'bancos/b.banco'
    limpo.cria_vazio(banco, Y)
    for nome, texto in (
        ('Avião', exemplo),
        ('Minha nota', 'Eu escrevi isto.\n'),
        ('Asa', exemplo + 'Mudei.\n'),
    ):
        f = tmp_path / f'{nome}.txt'
        f.write_text(texto, 'utf-8', newline='\n')
        Y.main([str(banco), 'guardar', str(f), '--galho', 'X'])
    return banco, Y


def nomes(banco, Y):
    b = Y.Banco(str(banco))
    try:
        return sorted(
            n.split('\\')[-1].split('/')[-1]
            for (n,) in b.c.execute('select nome from doc where apagado is null')
        )
    finally:
        b.fecha()


def test_tira_so_o_exemplo_identico_e_uma_vez(cena):
    banco, Y = cena
    ligas = Ligacoes(
        [
            {'id': 'L1', 'a': 'Avião', 'b': 'Avião', 'quem': 'ia'},
            {'id': 'L2', 'a': 'Avião', 'b': 'Minha nota', 'quem': 'pessoa'},
        ]
    )
    assert limpo.tira_exemplos(banco, Y, ligas) == 1
    assert nomes(banco, Y) == ['Asa.txt', 'Minha nota.txt']
    assert [x['id'] for x in ligas.itens] == ['L2']
    Y.main([str(banco), 'recuperar', 'D1'])  # a pessoa quis de volta: não some de novo
    assert limpo.tira_exemplos(banco, Y, ligas) == 0 and 'Avião.txt' in nomes(banco, Y)


def test_vazio_abre(tmp_path):
    import banco as Y

    banco = tmp_path / 'novo/b.banco'
    limpo.cria_vazio(banco, Y)
    assert nomes(banco, Y) == [] and Y.formato(str(banco)) == Y.FORMATO
