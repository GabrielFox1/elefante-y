import random, unittest
from codigos import Codigos, valida, acha_repetidos


class T(unittest.TestCase):
    def test_exemplo_do_nome_comprido(self):
        c = Codigos({'1': 'José Cardoso', '2': 'banana'})
        self.assertEqual(c.encurta('José Cardoso gosta de banana'), '1 gosta de 2')
        self.assertEqual(c.expande('1 gosta de 2'), 'José Cardoso gosta de banana')
        self.assertEqual(
            c.encurta('Banana BANANA bananas Jose Cardoso'), '^2 ^^2 bananas Jose Cardoso'
        )
        self.assertEqual(
            c.encurta('tenho 1 real e 1,5 kg, 2 de 10/2'), r'tenho \1 real e 1,5 kg, \2 de 10/2'
        )

    def test_nome_dentro_de_nome(self):
        c = Codigos({'a': 'Ana', 'b': 'Ana Paula', 'c': 'ana'})
        t = 'Ana Paula e Ana, ana, Anabela, ANA, Mariana, Ana-Paula'
        e = c.encurta(t)
        self.assertTrue(e.startswith('b e a, c, Anabela'))
        self.assertEqual(c.expande(e), t)

    def test_sorteado(self):
        r = random.Random(1)
        ped = [
            '1',
            '2',
            '12',
            'BBB',
            'bbb',
            'banana',
            'Banana',
            'BANANA',
            'José',
            'Cardoso',
            'José Cardoso',
            'Jose\u0301',
            'fase 1',
            'ß',
            'ǆ',
            'ŉ',
            'İ',
            'ana',
            'Ana',
            ' ',
            ' ',
            ' ',
            '\n',
            '\r\n',
            '.',
            ',',
            '-',
            ':',
            '/',
            '\\',
            '\\\\',
            '^',
            '^^',
            '^^^',
            '\u0301',
            '_',
            '=',
            '🐘',
            '\ud800',
        ]
        sign = [
            'José Cardoso',
            'José',
            'banana',
            'ana',
            'Ana',
            'fase 1',
            'ß',
            'ǆ',
            'ŉa',
            'İ',
            '12',
            'x.y',
            'cobertura morna',
        ]
        cods = ['1', '2', '12', 'BBB', 'b', 'é', 'José1', '7']
        n = 0
        for _ in range(25000):
            m = {}
            for _ in range(r.randint(1, 5)):
                c, s = r.choice(cods), r.choice(sign)
                if not valida(c, s, m):
                    m[c] = s
            if not m:
                continue
            t = ''.join(r.choice(ped) for _ in range(r.randint(0, 14)))
            k = Codigos(m)
            e = k.encurta(t)
            self.assertEqual(k.expande(e), t, (m, t, e))
            n += e != t
        self.assertGreater(n, 3000)

    def test_repetidos(self):
        t = 'espalhar cobertura morna; cobertura morna gruda; cobertura morna QQ\n' * 3
        c = acha_repetidos(t)
        e = c.encurta(t)
        self.assertEqual(c.expande(e), t)
        self.assertLess(len(e) + len(c.legenda(e)), len(t))
        self.assertNotIn('QQ', c.mapa)
        self.assertEqual(acha_repetidos('').mapa, {})

    def test_recusa(self):
        for c, s in (
            ('1 2', 'x y'),
            ('', 'ab'),
            ('a', ''),
            ('a', 'fim.'),
            ('a', 'd\ne'),
            ('ab', 'AB'),
            ('1', 'outro'),
            ('9', 'JOSÉ'),
            ('josé', 'zz'),
            ('8', '1'),
        ):
            self.assertTrue(valida(c, s, {'1': 'José'}), (c, s))


if __name__ == '__main__':
    unittest.main()
