"""Testes da pesquisa: de onde veio, o que falta no trecho, so neste documento, varias de uma vez, grafia antiga e sumario.
Rodar: py -3.14 -X utf8 -m unittest test_pesquisa"""

import io, random, sys, unittest
from unittest import mock
import banco
from test_consertos import C, V


def corrido(n, sem, frase=''):
    r = random.Random(sem)
    L = ['O ' + ' '.join(r.choice(V) for _ in range(9)) + '.' for _ in range(n)]
    L[n // 2 : n // 2] = [frase] if frase else []
    return '\n'.join(L)


LIVRO = '\n'.join(
    [
        'O LIVRO',
        '',
        'A TERRA',
        '',
        'Capítulo I',
        'O começo',
        '',
        corrido(40, 1, 'O padre Cabral era parceiro de voltarete.'),
        '',
        'Capítulo II',
        'A volta',
        '',
        corrido(40, 2, 'O vigario ouviu que o protonotario era insigne parceiro ao gamão.'),
        '',
        'A LUTA',
        '',
        'Capítulo I',
        'O fim',
        '',
        corrido(40, 3, 'Foi à pharmacia e a casa delle ficava perto.'),
        '',
    ]
)


def pdf(cabeca=True):
    return ''.join(
        (f'{p} \n' if cabeca else '')
        + corrido(20, p)
        + f'\nmarca{p}x aqui.\n'
        + ('' if cabeca else f'{p} \n')
        for p in range(1, 13)
    )


class DeOndeVeio(C):
    def test_capitulo(self):
        self.poe(livro=LIVRO.encode())
        self.g()
        self.assertIn('(A TERRA > Capítulo II - A volta)', self.roda('buscar', 'gamão'))
        self.assertIn('(A LUTA > Capítulo I - O fim)', self.roda('buscar', 'perto', 'casa'))
        self.assertIn('Capítulo I - O começo  -> D1:', self.roda('mapa', 'D1'))
        self.assertIn('Cap', self.roda('buscar', 'gamão', '--inteiro'))

    def test_titulo_com_jogo_da_velha_continua_igual(self):
        self.poe(a='# Bolo\n## Massa\nfarinha\n'.encode())
        self.g()
        self.assertIn('(Bolo > Massa)', self.roda('buscar', 'farinha'))

    def test_pagina(self):
        for c in (True, False):
            t = pdf(c)
            L = t.split('\n')
            pg = banco.paginas(L)
            self.assertEqual(len(pg), 12)
            self.poe(a=t.encode())
            self.g()
            for p in (1, 5, 12):
                self.assertIn(f'(pag. {p})', self.roda('buscar', f'marca{p}x'))
        self.poe(a='\f'.join(f'folha marca{p}y' + '\nx' * 5 + '\n' for p in range(1, 6)).encode())
        self.g()
        self.assertIn('(pag. 4)', self.roda('buscar', 'marca4y'))

    def test_nao_inventa(self):
        for t in (
            'oi mundo\nmais\n',
            'Lista\n1\n2\n3\n',
            corrido(200, 5),
            '\n'.join(f'{i}' for i in (5, 9, 2, 7, 1, 88)),
        ):
            self.assertEqual(banco.paginas(t.split('\n')), [])
            self.assertEqual(banco.tem_titulo(t.split('\n')), [])
        self.poe(a=corrido(200, 5, 'agulha no palheiro.').encode())
        self.g()
        self.assertRegex(self.roda('buscar', 'agulha'), r'D1:\d+-\d+ [^(]')

    def test_placa_no_meio_nao_vira_parte(self):
        t = '\n'.join(
            [
                'I',
                '',
                'Um',
                '',
                corrido(20, 1),
                '',
                'BENTO',
                '',
                corrido(20, 2),
                '',
                'II',
                '',
                'Dois',
                '',
                corrido(20, 3),
                '',
                'III',
                '',
                'Tres',
                '',
                corrido(20, 4),
            ]
        )
        self.assertEqual(
            [x for _, _, x in banco.tem_titulo(t.split('\n'))],
            ['I - Um', 'II - Dois', 'III - Tres'],
        )


class Melhor(C):
    def test_diz_o_que_falta(self):
        self.poe(livro=LIVRO.encode())
        self.g()
        s = self.roda(
            'buscar',
            'parceiro',
            'voltarete',
            '--pergunta',
            'O vigário disse que o protonotário era parceiro em qual jogo?',
        )
        self.assertRegex(s, r'aqui nao aparece: [^]]*jogo')
        self.assertRegex(s, r'aqui nao aparece: [^]]*vigário')
        self.assertNotIn('qual', s.split('aparece:')[1].split(']')[0])
        self.assertNotIn('aparece', self.roda('buscar', 'gamão'))

    def test_grafia_antiga(self):
        self.poe(livro=LIVRO.encode())
        self.g()
        for q in ('farmácia dele', 'farmacia'):
            self.assertIn('pharmacia', self.roda('buscar', q))
            self.assertNotIn('nao aparece: farm', self.saida.decode())
        for a, b in (
            ('pharmacia', 'farmacia'),
            ('elle', 'ele'),
            ('theatro', 'teatro'),
            ('mysterio', 'misterio'),
            ('christo', 'cristo'),
            ('escripto', 'escrito'),
            ('dous', 'dois'),
            ('portuguez', 'portugues'),
            ('acção', 'ação'),
            ('comprehender', 'compreender'),
            ('assignar', 'assinar'),
        ):
            self.assertEqual(banco.grafia(banco.norma(a)), banco.grafia(banco.norma(b)), a)
        for a, b in (('caro', 'carro'), ('era', 'erra'), ('corre', 'corri'), ('hora', 'ora')):
            self.assertNotEqual(banco.grafia(a), banco.grafia(b))
        with mock.patch.object(banco, 'SEM_LISTA_ATE', -1):
            self.b += '2'
            self.g()
            self.assertIn('pharmacia', self.roda('buscar', 'farmácia'))

    def test_palavra_exata_vem_antes(self):
        self.poe(a='a pharmacia velha\n'.encode(), b='a farmácia nova\n'.encode())
        self.g()
        self.assertTrue(self.roda('buscar', 'farmácia').startswith('D2'))

    def test_so_neste_documento(self):
        self.poe(a=b'bolo de fuba\n', b=b'bolo de milho\n')
        self.g()
        for m in ((), ('--qualquer',), ('--todas',)):
            s = self.roda('buscar', 'bolo', '--doc', 'D1', *m)
            self.assertIn('fuba', s)
            self.assertNotIn('milho', s)
        self.roda('buscar', 'milho', '--doc', 'D1', codigo=1)
        self.roda('buscar', 'milho', '--doc', 'D9', codigo=2)

    def varias(self, t, *a):
        with mock.patch.object(sys, 'stdin', io.TextIOWrapper(io.BytesIO(t.encode()))):
            return self.roda('buscar', '-', *a)

    def test_varias_de_uma_vez(self):
        self.poe(livro=LIVRO.encode())
        self.g()
        s = self.varias('gamão | qual jogo?\nprotonotario insigne\n\nzzzz | nada?\n')
        self.assertIn('== 1. qual jogo?', s)
        self.assertIn('== 2. protonotario insigne', s)
        self.assertEqual(s.count('insigne parceiro ao gam'), 1)
        self.assertIn('ja mostrado acima', s)
        self.assertIn('== 3. nada?\nNenhum', s)
        self.assertEqual(s.count('D1 = '), 1)

    def test_espalhadas_mostra_as_raras(self):
        self.poe(a=('alfazema\n' + corrido(300, 1) + '\nberinjela\n').encode())
        self.g()
        s = self.roda('buscar', 'alfazema', 'berinjela')
        self.assertIn('Nada com tudo isso junto', s)
        self.assertIn('alfazema', s)
        self.assertIn('berinjela', s)


class Mistura(C):
    def test_lugar_da_busca_por_sentido(self):
        self.poe(a=b'vender bolo\n', b=b'comercio de doces\n', c=b'bolo de fuba\n')
        self.g()
        b = self.abre()
        A = banco.Achado
        s = [
            A(1, 2, 1, 'comercio de doces', False, 1, 1, 1),
            A(1, 1, 1, 'vender bolo', False, 1, 1, 1),
        ]
        self.assertEqual([x.doc for x in banco.mistura([[s[1]], s])], [1, 2])
        self.assertEqual([x.doc for x in b.achar('vender')[0]], [1])
        b.sentido = lambda q, n, g, d: s
        self.assertEqual([x.doc for x in b.achar('vender')[0]], [1, 2])
        self.assertEqual([x.doc for x in b.achar('nada')[0]], [2, 1])


class Abrir(C):
    def test_varios_com_numero(self):
        self.poe(a=b'um\ndois\r\ntres\n', b='quatro\ncafé'.encode('cp1252'))
        self.g()
        self.assertEqual(
            self.roda('abrir', 'D1:2-9', 'D2:2').replace('\r\n', '\n'),
            '== D1:2-9\n2| dois\n3| tres\n== D2:2\n2| café\n',
        )
        self.assertEqual(self.roda('abrir', 'D1:3', '--numerar').strip(), '3| tres')
        self.roda('abrir', 'D1:9', '--numerar', codigo=2)

    def test_linhas_do_pedaco(self):
        t = corrido(120, 1, 'O padre era\ninsigne parceiro ao gamão, dizem.')
        L = t.split('\n')
        self.poe(a=t.encode())
        self.g()
        for m in ((), ('--qualquer',)):
            x, z = map(
                int,
                __import__('re')
                .search(r'D1:(\d+)-(\d+)', self.roda('buscar', 'gamão', *m))
                .groups(),
            )
            self.assertLess(z - x, 8)
            self.assertIn('insigne', '\n'.join(L[x - 1 : z]))


class Sumario(C):
    def test_automatico(self):
        self.poe(livro=LIVRO.encode(), solto=corrido(300, 7).encode(), vazio=b'')
        self.g()
        s = self.roda('sumario', 'D1')
        self.assertRegex(s, r'\d+-\d+ .*Capítulo II - A volta: ')
        self.assertLess(len(s), len(LIVRO) / 3)
        self.roda('sumario', 'D2')
        self.roda('sumario', 'D3')
        self.roda('sumario', 'D9', codigo=2)
        L = LIVRO.split('\n')
        b = self.abre()
        v = [i for a, z, *_ in banco.sumario(b, 1) for i in range(a, z + 1)]
        self.assertEqual(v, sorted(set(v)))
        self.assertEqual(v[-1], len(L) - 1)


class Perdoa(C):
    """Letra errada, plural e potencia so entram quando a palavra nao existe onde se procura."""

    def tenta(self, *q):
        try:
            return self.roda('buscar', *q)
        except AssertionError:
            return self.roda('buscar', *q, codigo=1)

    def monta(self):
        self.poe(
            **{
                'a.txt': 'O capital de giro da empresa cresceu.\n'.encode(),
                'b.txt': 'Um avião pousou na pista. A lei vale para todos.\n'.encode(),
                'c.txt': 'Dois aviões e as leis de Newton.\n'.encode(),
                'd.txt': b'A energia vale $\\frac{1}{2}mv^2$ aqui. Einstein: $E = m c^2$ ali.\n',
                'e.txt': 'Área de 30 m² e força k².\n'.encode(),
                'f.txt': b'A censura caiu. O capital voltou. A marinha saiu. O captar.\n',
            }
        )
        self.g()
        self.d = {n: i for i, n, _ in self.docs()}

    def test_letra_errada_em_qualquer_ponto(self):
        self.monta()
        for q in ('captal', 'cpital', 'apital', 'capitla', 'capiital', 'xapital', 'acpital'):
            s = self.roda('buscar', q)
            self.assertIn('Procurei por capital', s, q)
            self.assertIn('capital de giro', s, q)
        s = self.roda('buscar', 'captal', 'de', 'giro')
        self.assertNotIn('Nada com tudo', s)
        self.assertNotIn('aqui nao aparece', s)
        self.assertIn('capital de giro', s)

    def test_palavra_parecida_demais_so_vira_sugestao(self):
        self.monta()
        s = self.roda('buscar', 'cenoura', codigo=1)
        self.assertIn('Parecidas: censura', s)
        self.assertIn('Nenhum trecho', s)
        self.assertNotIn('Procurei', s)
        s = self.roda('buscar', 'Captal', codigo=0)
        self.assertIn('Nao troquei', s)
        self.assertNotIn('Procurei', s)
        for q in ('CAPTAL', 'Marina', 'capta1', 'capt_l', '@captal', 'a.captal'):
            self.assertNotIn('Procurei', self.tenta(q), q)
        self.assertNotIn('Procurei', self.tenta('--frase', 'captal de giro'))
        self.assertEqual(self.roda('buscar', 'zzqxw', codigo=1), 'Nenhum trecho encontrado.\n')

    def test_plural_dentro_de_um_texto(self):
        self.monta()
        b, c = (f'D{self.d[n]}' for n in ('b.txt', 'c.txt'))
        for q, d, u in (
            ('aviões', b, 'aviao'),
            ('avião', c, 'avioes'),
            ('leis', b, 'lei'),
            ('lei', c, 'leis'),
        ):
            s = self.roda('buscar', q, '--doc', d)
            self.assertIn('Procurei por ' + u, s)
            self.assertIn(d + ':', s)
        s = self.roda('buscar', 'aviões')
        self.assertNotIn('Procurei', s)
        self.assertNotIn('pousou', s)
        self.assertIn(
            'Nenhum', self.roda('buscar', 'capital', '--doc', b, codigo=1)
        )  # existe no banco: nao e letra errada
        [
            self.assertIn(y, banco.outras_formas(x))
            for x, y in (
                ('acoes', 'acao'),
                ('acao', 'acoes'),
                ('pao', 'paes'),
                ('jornal', 'jornais'),
                ('fuzil', 'fuzis'),
                ('homens', 'homem'),
                ('luz', 'luzes'),
                ('meses', 'mes'),
                ('apps', 'app'),
            )
        ]

    def test_potencia(self):
        self.monta()
        d = f"D{self.d['d.txt']}"
        for q, u in (('mv²', 'mv^2'), ('E=mc²', 'E=mc^2')):
            s = self.roda('buscar', q)
            self.assertIn('Procurei por ' + u, s)
            self.assertIn(d + ':', s)
        self.assertNotIn('Procurei', self.roda('buscar', 'mv^2'))
        self.assertNotIn('Procurei', self.roda('buscar', 'k²'))
        self.assertIn('Procurei por k²', self.roda('buscar', 'k^2'))
        self.assertNotIn('Procurei', self.tenta('mv³'))

    def test_banco_com_lista_e_galho(self):
        with mock.patch.object(banco, 'SEM_LISTA_ATE', -1):
            self.monta()
            self.assertIn('capital de giro', self.roda('buscar', 'captal'))
            self.roda('conferir')
            self.roda('esfriar')
            self.assertIn('capital de giro', self.roda('buscar', 'captal'))
        self.roda('guardar', self.arq('O navio atracou.'), '--galho', 'mar')
        self.assertIn('Procurei por navio', self.roda('buscar', 'navios', '--galho', 'mar'))
        self.assertIn('Nenhum', self.roda('buscar', 'captal', '--galho', 'mar', codigo=1))


if __name__ == '__main__':
    unittest.main()
