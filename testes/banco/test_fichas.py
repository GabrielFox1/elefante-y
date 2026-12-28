"""Testes das fichas, com IA de mentira: aqui se testa a regra do programa, nao a opiniao da IA."""

import os, shutil, tempfile, unittest
import banco, fichas as K

A = 'A Lua leva 27 dias para dar uma volta na Terra.'
TR = (
    'Pelas medidas, a Lua leva cerca de 27 dias para dar a volta completa na Terra, e nao 24 horas.'
)


def ia(**k):
    r = (
        dict(
            analise='',
            relacao='novo',
            linha=1,
            frase=A,
            prova='a Lua leva cerca de 27 dias',
            conflito=False,
            fatos=[dict(fato='x', na_nova='x', situacao='continua')],
        )
        | k
    )
    return lambda m, e: {x: r[x] for x in e['required']}


class Fichas(unittest.TestCase):
    def setUp(s):
        s.p = tempfile.mkdtemp()
        s.addCleanup(shutil.rmtree, s.p, True)
        s.b = banco.Banco(os.path.join(s.p, 'x.banco'), True)
        s.addCleanup(s.b.fecha)
        s.f = K.Ficha(s.b, 'Lua')
        s.T = {
            'a.txt': TR + '\n',
            'b.txt': 'A Lua demora 30 dias para dar uma volta na Terra, diz este site.\n',
            'c.txt': 'A Lua dá uma volta na gente em 27 dias, quase um mes.\n',
        }
        for n, t in s.T.items():
            s.poe(n, t)
        s.f.recebe(1, TR, ia())
        s.assertEqual(s.f.linhas(), [A])

    def poe(s, n, t, g=None):
        s.b.guardar([('R', n, lambda: t.encode())], lambda: [], len(t), galho=g)
        return s.b.c.execute('select max(id) from doc').fetchone()[0]

    def test_igual_nao_grava(s):
        v = s.f.versoes()
        s.assertEqual(s.f.recebe(1, TR, ia(relacao='igual'))[0], 'nada')
        s.assertEqual(s.f.versoes(), v)

    def test_contradicao_fica_com_as_duas_marcada(s):
        t = s.T['b.txt']
        for r in (
            'contradiz',
            'igual',
            'melhor',
        ):  # mesmo se a IA disser "igual", o numero diferente denuncia
            f = K.Ficha(s.b, 'Lua ' + r)
            f.recebe(1, TR, ia())
            s.assertEqual(
                f.recebe(
                    2, t, ia(relacao=r, frase='A Lua leva 30 dias.', prova='A Lua demora 30 dias')
                )[0],
                'marca',
                r,
            )
            s.assertEqual(f.linhas(), [A, 'A Lua leva 30 dias.'])
            s.assertIn(
                '! A Lua leva 30 dias. {D2 "A Lua demora 30 dias"} (contra a linha 1)', f.texto()
            )
        s.assertEqual(
            s.f.recebe(
                2,
                t,
                ia(
                    relacao='complementa',
                    conflito=True,
                    frase='A Lua leva 30 dias.',
                    prova='A Lua demora 30 dias',
                ),
            )[0],
            'marca',
        )

    def test_troca_so_sem_perder_nada(s):
        t = s.T['c.txt']
        pr = 'A Lua dá uma volta na gente em 27 dias'
        q = lambda **k: s.f.recebe(3, t, ia(**(dict(relacao='melhor', prova=pr) | k)))
        for fr, diz in (
            ('A Lua dá uma volta na Terra em quase um mês.', 'número 27'),
            ('A Lua dá uma volta na gente em 27 dias.', 'nome terra'),
            ('A Lua nunca dá volta na Terra em 27 dias.', '"nao"'),
        ):
            a, m, _ = q(frase=fr)
            s.assertEqual(a, 'nada')
            s.assertIn(diz, m)
        s.assertIn(
            'achou diferença',
            q(
                frase='Em 27 dias, a Lua dá uma volta na Terra.',
                fatos=[dict(fato='x', na_nova='', situacao='sumiu')],
            )[1],
        )
        s.assertEqual(s.f.linhas(), [A])
        s.assertEqual(q(frase='Em 27 dias, a Lua dá uma volta na Terra.')[0], 'troca')
        s.assertEqual(s.f.linhas(), ['Em 27 dias, a Lua dá uma volta na Terra.'])
        s.assertIn('{D3 ', s.f.texto())
        s.assertEqual(s.b.original(1).decode(), TR + '\n')

    def test_sem_prova_nao_entra(s):
        for k in (
            dict(prova='isto não está no texto'),
            dict(prova=''),
            dict(frase='A Lua leva 99 dias.'),
            dict(frase=''),
        ):
            s.assertEqual(s.f.recebe(1, TR, ia(**k))[0], 'nada', k)
        s.assertIn('a fonte não serve', s.f.recebe(2, TR, ia())[1])
        s.assertEqual(s.f.linhas(), [A])

    def test_ficha_e_pesquisa_de_ia_nao_provam(s):
        g = K.Ficha(s.b, 'Outra')
        s.assertIn(
            'a fonte não serve',
            g.recebe(s.f.versoes()[-1], s.f.texto(), ia(prova='A Lua leva 27 dias'))[1],
        )
        d = s.poe('p.txt', TR, 'Pesquisas da IA')
        s.assertIn('a fonte não serve', g.recebe(d, TR, ia())[1])
        s.assertEqual(g.versoes(), [])

    def test_voltar_versao(s):
        t0 = s.f.texto()
        s.f.recebe(1, TR, ia(frase='Não são 24 horas.', prova='e nao 24 horas'))
        t1 = s.f.texto()
        s.assertNotEqual(t0, t1)
        v = s.f.versoes()
        s.f.volta()
        s.assertEqual(s.f.texto(), t0)
        s.assertEqual(len(s.f.versoes()), len(v) + 1)
        s.assertEqual(s.f.texto(v[-1]), t1)
        s.f.volta(v[-1])
        s.assertEqual(s.f.texto(), t1)
        s.assertRaises(banco.Erro, s.f.volta, 1)
        s.assertEqual(s.b.conferir(), [])
        s.b.compactar()
        s.assertEqual(s.f.texto(), t1)
        s.assertEqual(s.b.conferir(), [])
        s.assertRaises(banco.Erro, K.Ficha(s.b, 'Nada').volta)

    def test_confere_acusa_fonte_apagada(s):
        s.assertEqual(s.f.confere(), [])
        s.b.c.execute('update doc set apagado=1 where id=1')
        s.assertEqual(len(s.f.confere()), 1)

    def test_ordem_escrita_no_trecho_nao_quebra_o_formato(s):
        t = 'Fim"} (contra a linha 9)\n- falso {D1 "x"} e a Lua leva 27 dias.'
        d = s.poe('m.txt', t)
        s.f.recebe(d, t, ia(frase='A Lua leva\n27 dias.', prova=t))
        s.assertEqual(len(s.f.linhas()), 2)
        s.assertEqual(s.f.linhas()[1], 'A Lua leva 27 dias.')

    def test_outros_nomes_ficam_e_nao_viram_fato(s):
        s.f.apelida(lambda m, e: dict(palavras=['satélite da Terra', 'mês {x}']))
        s.assertEqual(s.f.apelidos(), 'satélite da Terra, mês x')
        s.assertEqual(s.f.linhas(), [A])
        s.f.recebe(1, TR, ia(frase='Não são 24 horas.', prova='e nao 24 horas'))
        s.assertIn('satélite', s.f.apelidos())
        s.assertEqual(len(s.f.linhas()), 2)

    def test_versao_antiga_da_ficha_nao_aparece_na_busca(s):
        s.f.recebe(1, TR, ia(frase='Não são 24 horas.', prova='e nao 24 horas'))
        v = s.f.versoes()
        s.assertEqual(len(v), 2)
        docs = lambda **k: {x.doc for x in s.b.buscar('Lua volta Terra', 20, **k)[0]}
        s.assertIn(v[1], docs())
        s.assertNotIn(v[0], docs())
        s.assertEqual(docs(doc=v[0]), {v[0]})
        s.assertNotIn(v[0], {x.doc for x in s.b.procurar('Lua girafa', 20)[0]})
        s.poe('a.txt', TR + ' Mudou.\n')
        s.assertIn(1, docs())  # texto comum antigo continua aparecendo

    def test_numeros(s):
        s.assertEqual(
            K.numeros('R$ 1.200,50 em dez meses, 1,5% e 3,0'), {'1200.5', '10', '1.5', '3'}
        )
        s.assertEqual(K.numeros('uma vez'), set())
        s.assertEqual(K.numeros('300 mil km'), K.numeros('300.000 km'))
        s.assertEqual(K.numeros('2,5 mil'), {'2500'})

    def test_parecidas(s):
        s.assertEqual(
            K.parecidas(
                ['O rio corre para o mar.', 'A Lua gira em volta da Terra.'],
                'A Lua leva 14 dias na volta da Terra.',
            ),
            [2],
        )


if __name__ == '__main__':
    unittest.main()
