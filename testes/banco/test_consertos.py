"""Um teste para cada defeito achado na revisao de 25/12/2026. Todos falhavam no programa anterior (antigos/v8).
Rodar: py -3.14 -X utf8 -m unittest test_consertos"""

import http.client, os, random, re, shutil, socket, sqlite3, subprocess, sys, threading, time, unittest
from unittest import mock
import banco
from test_banco import AQUI, Base, escreve, le, prosa, texto

R = random.Random(3)
V = [''.join(R.choice('bcdfglmnprst') + R.choice('aeiou') for _ in range(3)) for _ in range(3000)]


def par(n, sem=1):
    r = random.Random(sem)
    return ''.join(' '.join(r.choice(V) for _ in range(12)) + '\n' for _ in range(n))


class C(Base):
    def g(self, *a):
        return self.roda('guardar', self.o, *a)

    def docs(self):
        c = sqlite3.connect(self.b)
        try:
            return c.execute('select id,nome,apagado from doc order by id').fetchall()
        finally:
            c.close()

    def abre(self):
        b = banco.Banco(self.b)
        self.addCleanup(b.fecha)
        return b


class Perda(C):
    def test_1_1_apagar_e_guardar_de_novo_com_codigos(self):
        self.roda('codigo', 'criar', '1', 'José Cardoso')
        self.poe(a=b'1 gosta de pao\n')
        self.g('--com-codigos')
        self.roda('apagar', 'D1')
        self.g('--com-codigos')
        self.assertIsNone(self.docs()[0][2])
        self.roda('limpar')
        self.assertEqual(len(self.docs()), 1)

    @unittest.skipUnless(os.name == 'nt', 'so no Windows')
    def test_1_2_pasta_sem_permissao_avisa(self):
        d = os.path.join(self.o, 'fechada')
        os.mkdir(d)
        escreve(os.path.join(d, 'a'), b'alfa')
        self.poe(boa=b'boa')
        u = os.environ['USERNAME']
        subprocess.run(['icacls', d, '/deny', f'{u}:(RD)'], capture_output=True)
        try:
            s = self.roda('guardar', self.o, codigo=1)
        finally:
            subprocess.run(['icacls', d, '/remove:d', u], capture_output=True)
        self.assertIn('NAO GUARDADO', s)
        self.assertIn('fechada', s)
        self.assertEqual(len(self.docs()), 1)

    def test_1_3_arquivo_que_muda_enquanto_e_lido(self):
        self.roda('codigo', 'criar', '1', 'José Cardoso')
        t = 'José Cardoso e 1\n'.encode()
        self.poe(a=t)
        o = banco.le_arquivo

        def le2(x):
            r = o(x)
            escreve(x, b'outro texto\n')
            return r

        with mock.patch.object(banco, 'le_arquivo', le2):
            self.g('--com-codigos')
        b = self.abre()
        self.assertIn(t, [b.original(i) for i, *_ in self.docs()])

    def test_1_4_voltam_todas_as_versoes(self):
        for v in (b'v1\n', b'v2\n'):
            self.poe(a=v)
            self.g()
        self.roda('apagar', 'D2')
        self.g()
        self.roda('limpar')
        self.assertEqual([i for i, *_ in self.docs()], [1, 2])

    def test_1_5_codigo_removido_nao_trava(self):
        self.roda('codigo', 'criar', '1', 'José Cardoso')
        self.roda('codigo', 'remover', '1')
        self.poe(a=b'oi mundo\n')
        self.g('--com-codigos')
        self.roda('conferir')
        self.roda('compactar')

    def test_1_6_numero_nao_e_reaproveitado(self):
        self.poe(a=b'um\n', b=b'dois\n')
        self.g()
        self.roda('apagar', 'D2')
        self.roda('limpar')
        os.remove(os.path.join(self.o, 'b'))
        self.poe(c=b'tres\n')
        self.g()
        self.assertEqual([i for i, *_ in self.docs()], [1, 3])
        self.roda('compactar')
        self.poe(d=b'quatro\n')
        self.g()
        self.assertEqual(self.docs()[-1][0], 4)


class Atual(C):
    def cofre(self, guarda1, guarda2):
        self.poe(**{'a.txt': b'a senha do cofre vale 111\n'})
        guarda1()
        self.poe(**{'a.txt': b'a senha do cofre vale 222\n'})
        guarda2()
        for m in ((), ('--qualquer',)):
            s = self.roda('buscar', 'senha', 'cofre', *m)
            self.assertLess(s.index('222'), s.find('111') % 10**6)
            self.assertIn('D1 = a.txt [versao antiga; a nova e D2]', s)
        self.roda('apagar', 'D2')
        self.assertIn('Nenhum', self.roda('buscar', 'senha', 'cofre', codigo=1))
        self.roda('recuperar', 'D1')
        self.assertEqual({x[2] for x in self.docs()}, {None})
        self.roda('galho', 'mover', 'D2', 'casa')
        self.assertEqual(
            self.um("select count(distinct galho) from doc where nome like '%a.txt'"), 1
        )

    def test_2_1_outra_pasta_de_partida(self):
        self.cofre(
            lambda: self.roda('guardar', self.p),
            lambda: self.roda('guardar', os.path.join(self.o, 'a.txt')),
        )

    def test_2_1_pasta_de_cima(self):
        self.cofre(lambda: self.roda('guardar', self.p), lambda: self.roda('guardar', self.o))

    @unittest.skipUnless(os.name == 'nt', 'so no Windows')
    def test_2_1_outra_maiuscula(self):
        self.cofre(self.g, lambda: self.roda('guardar', os.path.join(self.o, 'a.txt').upper()))

    def test_2_3_oito_versoes_mostra_a_atual_primeiro(self):
        for i in range(1, 9):
            self.poe(**{'a.txt': f'a senha do cofre vale {i * 111}\n'.encode()})
            self.g()
        for m in ((), ('--qualquer',)):
            s = self.roda('buscar', 'senha', 'cofre', *m)
            self.assertIn('888', s)
            self.assertTrue(s.startswith('D8 = '), s)

    def test_2_8_etiqueta_velha_e_marcada(self):
        self.poe(a=b'o aluguel custa 900 reais\n')
        self.g()
        self.roda(
            'resumir',
            '--titulo',
            'Valor do aluguel',
            '--resumo',
            'o aluguel custa 900 reais',
            '--aponta',
            'D1:1',
        )
        self.assertNotIn('ANTIGA', self.roda('buscar', 'aluguel'))
        self.poe(a=b'o aluguel custa 1500 reais\n')
        self.g()
        self.assertIn('(ANTIGA, o texto ja mudou) N1', self.roda('buscar', 'aluguel'))

    def test_2_12_arquivos_iguais(self):
        self.poe(a=b'receita do bolo de fuba\n', b=b'receita do bolo de fuba\n')
        self.g()
        for m in ((), ('--qualquer',)):
            self.assertIn('(tambem em D1)', self.roda('buscar', 'fuba', *m))

    def test_substituto_apagado(self):
        self.poe(a=b'aluguel 900\n', b=b'aluguel 1500\n')
        self.g()
        self.roda('substituir', 'D1', 'D2')
        self.assertIn('substituido por D2', self.roda('buscar', 'aluguel'))
        self.roda('apagar', 'D2')
        self.assertNotIn('substituido', self.roda('buscar', 'aluguel'))


class Acha(C):
    def test_2_2_apagar_um_nao_some_com_os_outros(self):
        t = par(1500)
        ps = banco.corta(t.encode())
        self.poe(livro=t.encode(), z=b'lixo\n', **{f't{k}': ps[k] for k in range(10, 22)})
        self.g()
        d = next(i for i, n, _ in self.docs() if n == 'z')
        self.roda('apagar', f'D{d}')
        b = self.abre()
        self.assertEqual([w for w in sorted(set(t.split())) if not b.buscar(w, 1)[0]], [])
        self.roda('galho', 'mover', 'D1', 'g')
        g = b.galho('g')
        self.assertEqual(
            [w for w in sorted(set(t.split()))[::5] if not b.buscar(w, 1, galho=g)[0]], []
        )

    def acentos(self, cod):
        t = 'A promoção de amanhã\r\né na recepção — “já”\r\n'.encode(cod)
        self.poe(a=t, b='nada aqui\n'.encode())
        s = self.g()
        self.assertNotIn('sem busca', s)
        s = self.roda('buscar', 'promocao', 'recepção', '--todas')
        self.assertIn('promoção de amanhã é na recepção — “já”', s)
        self.assertIn('D1:1-2', s)
        self.assertIn('promoção', self.roda('buscar', 'promoção', '--qualquer'))
        self.assertEqual(self.roda('abrir', 'D1:2'), 'é na recepção — “já”\r\n')
        self.roda('abrir', 'D1')
        self.assertEqual(self.saida, t)
        self.assertIn('promoção', self.roda('mapa', 'D1'))
        self.assertIn('promoção', self.roda('etiquetas', 'proxima', 'D1'))
        self.roda('conferir')
        self.roda('compactar')
        self.assertIn('D1:', self.roda('buscar', 'promoção', '--todas'))
        self.roda('abrir', 'D1')
        self.assertEqual(self.saida, t)

    def test_2_4_ansi(self):
        self.acentos('cp1252')

    def test_2_4_utf16(self):
        self.acentos('utf-16')

    def test_2_4_utf16_be(self):
        self.acentos('utf-16-be')

    def test_2_4_grandes_e_misturados(self):
        t = '\r\n'.join(f'linha {i} da reunião número{i} {V[i % 3000]}ção' for i in range(9000))
        cs = dict(ansi='cp1252', u16='utf-16', u8='utf-8')
        self.poe(**{n: t.encode(c) for n, c in cs.items()})
        self.g()
        self.confere({n: t.encode(c) for n, c in cs.items()})
        b = self.abre()
        for i in (0, 4321, 8999):
            self.assertEqual(
                {(x.doc, x.linha) for x in b.buscar(f'número{i}', 9)[0]},
                {(d, i + 1) for d in (1, 2, 3)},
            )

    def test_2_5_todas_por_documento(self):
        t = (
            'o contrato alfazema\n'
            + par(150)
            + 'linha velha\n'
            + par(150, 2)
            + 'clausula berinjela\n'
            + par(20, 3)
        )
        self.poe(a=t.encode())
        self.g()
        self.roda('buscar', 'alfazema', 'berinjela', '--todas')
        self.poe(a=t.replace('velha', 'nova').encode())
        self.g()
        s = self.roda('buscar', 'alfazema', 'berinjela', '--todas')
        self.assertTrue(s.startswith('D2 = '), s)
        s = self.roda('buscar', 'alfazema', 'berinjela')
        self.assertTrue(s.startswith('Nada com tudo isso junto'), s)
        self.assertIn('alfazema', s.split('\n', 1)[1])
        self.assertIn('berinjela', s.split('\n', 1)[1])

    def test_2_5_todas_em_documento_grande(self):
        self.poe(
            a=('alfazema\n' + par(9000) + 'berinjela\n').encode(), b=b'alfazema\n', c=b'berinjela\n'
        )
        self.g()
        s = self.roda('buscar', 'alfazema', 'berinjela', '--todas')
        self.assertIn('D1:1-', s)
        self.assertNotIn('D2', s)
        self.assertNotIn('D3', s)

    def test_2_6_frase_na_divisa(self):
        t = par(9000)
        self.poe(a=t.encode())
        self.g()
        b = self.abre()
        L = t.split('\n')
        ids = [i for (i,) in b.c.execute('select id from bloco')]
        self.assertGreater(len(ids), 1)
        for i in ids[:-1]:
            f = b.bloco(i)[0].decode().split()[-1] + ' ' + b.bloco(i + 1)[0].decode().split()[0]
            r = b.buscar(f'"{f}"')[0]
            self.assertTrue(r, f)
            self.assertTrue(all(f in ' '.join(L[x.linha - 1 : x.linha + 1]) for x in r))

    def test_2_6_frase_em_trecho_editado(self):
        ps = banco.corta(par(300).encode())
        self.poe(a=b''.join(ps))
        self.g()
        self.poe(a=b''.join(ps[:3]) + b'comeco novo ' + b''.join(ps[3:]))
        self.g()
        f = ps[2].decode().split()[-1]
        self.assertIn('D2:', self.roda('buscar', f, 'comeco', 'novo', '--frase', '--todas'))

    def test_2_7_linha_gigante_sem_espaco(self):
        r = random.Random(4)
        t = (
            '{'
            + ','.join(f'"{r.choice(V)}{r.choice(V)}":"{r.choice(V)}{i}"' for i in range(4000))
            + '}'
        )
        self.poe(a=t.encode())
        self.g()
        b = self.abre()
        self.assertEqual(
            [w for w in sorted(set(re.findall(r'\w+', t))) if not b.buscar(w, 1)[0]], []
        )

    def test_2_9_texto_apagado_nao_vaza(self):
        self.poe(a=b'o gato dorme\n', b=b'segredo do banco\n')
        self.g()
        self.roda('apagar', 'D2')
        x = self.abre().procurar('gato segredo')[0][0]
        self.assertNotIn('segredo', x[8])
        self.assertLess(x[5], 0.9)
        self.assertEqual(x[6:8], (1, 1))

    def test_2_10_avisa_quando_pula_lote(self):
        r = random.Random(9)
        T = [
            ' '.join(''.join(r.choice('abcdefgh') for _ in range(8)) for _ in range(4000))
            for _ in range(8)
        ]
        T[0] = 'zebra ' + T[0]
        T[7] += ' girafa'
        with (
            mock.patch.object(banco, 'BLOCO', 16 << 10),
            mock.patch.dict(banco.LOTES, apertado=40 << 10),
        ):
            self.poe(**{f'd{i}': t.encode() for i, t in enumerate(T)})
            self.g()
            self.roda('esfriar', '--apertado')
            self.assertIn('nao olhei', self.roda('buscar', 'zebra', 'girafa', '--qualquer'))

    def test_2_11_faixa_de_linhas(self):
        t = par(400)
        self.poe(a=t.encode(), b=b'oi mundo\n')
        self.g()
        b = self.abre()
        o = t.split('\n')
        self.assertIn('D2:1-1', self.roda('buscar', 'mundo'))
        for w in V[:300]:
            for f in (b.buscar, b.procurar):
                for x in f(w)[0]:
                    self.assertIn(w[:5], o[x[2] - 1])
                    self.assertLessEqual(x[7], 400)
                    (f == b.procurar) and self.assertIn(x[8].split('\n')[-1], o[x[7] - 1])
                    self.assertTrue(x[6] <= x[2] <= x[7])

    def test_palavra_partida(self):
        [texto(3000, i) for i in range(3)]
        self.poe(
            a='o pre-\nparo do bolo\nVaza-\nBarris\n'.encode(),
            b=b'inter-  \r\n   nacional\n',
            c='de-\nsenvolvimento'.encode('utf-16'),
        )
        self.g()
        for w, d in (
            ('preparo', 1),
            ('barris', 1),
            ('"Vaza-Barris"', 1),
            ('internacional', 2),
            ('desenvolvimento', 3),
            ('"o preparo do"', 1),
            ('internac*', 2),
        ):
            r = self.abre().buscar(w)[0]
            self.assertEqual([x[1] for x in r], [d], w)
        self.assertEqual(self.abre().procurar('preparo')[0][0][1:3], (1, 1))
        self.roda('conferir')

    def test_palavra_partida_entre_pecas(self):
        ps = [p for p in banco.corta(par(3000).encode())]
        t = b''.join(ps)
        k = [len(b''.join(ps[:i])) for i in range(1, len(ps))]
        for lista in (-1, 1 << 40):
            with mock.patch.object(banco, 'SEM_LISTA_ATE', lista):
                self.b = os.path.join(self.p, f'{lista}.banco')
                x = bytearray(t)
                [x.__setitem__(slice(q - 1, q), b'-\n') for q in reversed(k)]
                self.poe(a=bytes(x))
                self.g()
                b = self.abre()
                L = bytes(x).decode().split('\n')
                self.assertEqual(b.conferir(), [])
            alvo = [
                (i + 1, a.split()[-1][:-1] + z.split()[0])
                for i, (a, z) in enumerate(zip(L, L[1:]))
                if a.endswith('-')
            ]
            self.assertGreater(len(alvo), 20)
            for n, w in alvo:
                self.assertIn((1, n), [(q[1], q[2]) for q in b.buscar(w)[0]], w)
                self.assertTrue(b.procurar(w)[0], w)

    def test_so_simbolo(self):
        self.poe(a='tudo certo 👍 por aqui\n'.encode(), b='a → b ❤️\n'.encode())
        self.g()
        for q, d in (('👍', 1), ('→', 2), ('❤', 2)):
            for m in ((), ('--qualquer',), ('--todas',), ('--frase',)):
                self.assertIn(f'D{d}:1-1', self.roda('buscar', q, *m))
        self.roda('buscar', '🐘', codigo=1)
        self.roda('buscar', ' ', codigo=2)

    def test_endereco_dentro_da_linha_gigante(self):
        t = ' '.join(V[i % 3000] + str(i) for i in range(30000))
        self.poe(a=('curta\n' + t + '\nfim').encode())
        self.g()
        for m in ((), ('--qualquer',)):
            s = self.roda('buscar', V[2345] + '20345', *m)
            e = re.search(r'D1:2@(\d+)', s)
            self.assertTrue(e, s[:200])
            self.assertEqual(t[int(e[1]) - 1 :].split()[0], V[20345 % 3000] + '20345')
            s = self.roda('abrir', e[0])
            self.assertIn(V[2345] + '20345', s)
            self.assertLess(len(s), 1600)
        self.roda('abrir', 'D1:2@999999999', codigo=2)
        self.assertNotIn('@', self.roda('buscar', 'curta'))


class Uso(C):
    def test_3_1_nome_quebrado_nao_para_a_pasta(self):
        try:
            self.poe(**{'nota\ud83d.txt': b'x', 'boa.txt': b'boa'})
        except OSError, UnicodeError:
            self.skipTest('este sistema nao aceita esse nome')
        self.assertIn('NAO GUARDADO', self.roda('guardar', self.o, codigo=1))
        self.assertEqual([n for _, n, _ in self.docs()], ['boa.txt'])

    def test_3_2_mapa_depois_de_apagar(self):
        self.poe(a=b'um\n', b=b'dois\n')
        self.g()
        [
            self.roda('resumir', '--titulo', x, '--resumo', x, '--aponta', f'D{i}:1')
            for i, x in ((1, 'um'), (2, 'dois'))
        ]
        self.roda('ligar', 'N1', 'N2')
        self.roda('apagar', 'D2')
        self.assertIn('N1 um', self.roda('mapa', 'N1'))
        self.roda('mapa', 'N2')
        self.roda('mapa', '--desenho')

    def test_3_3_faxina_que_falha_vira_aviso(self):
        self.poe(a=par(300).encode())
        self.g()
        self.poe(b=b'novo\n')
        con = sqlite3.connect

        class K(sqlite3.Connection):
            def execute(s, q, *a):
                if q == 'vacuum':
                    raise sqlite3.OperationalError('database or disk is full')
                if q == 'pragma freelist_count':
                    q = 'select 10000'
                return super().execute(q, *a)

        with mock.patch.object(banco.sqlite3, 'connect', lambda *a, **k: con(*a, factory=K, **k)):
            self.assertIn('AVISO', self.g())
        self.assertEqual(len(self.docs()), 2)

    def test_3_4_abrir_nao_espera_quem_grava(self):
        self.poe(a=b'oi mundo\n')
        self.g()
        c = sqlite3.connect(self.b, isolation_level=None)
        c.execute('begin immediate')
        t = time.time()
        self.assertEqual(self.roda('abrir', 'D1'), 'oi mundo\n')
        t = time.time() - t
        c.execute('rollback')
        c.close()
        self.assertLess(t, 5)

    def test_3_5_ocupado_diz_ocupado(self):
        self.poe(a=b'oi mundo\n')
        self.g()
        c = sqlite3.connect(self.b, isolation_level=None)
        c.execute('begin exclusive')
        con = sqlite3.connect
        with mock.patch.object(
            banco.sqlite3, 'connect', lambda p, timeout=0, **k: con(p, timeout=0.1, **k)
        ):
            e = self.falha('buscar', 'mundo')
        c.execute('rollback')
        c.close()
        self.assertIn('em uso', e)
        self.assertNotIn('legivel', e)

    def test_3_6_linha_gigante_nao_fica_lenta(self):
        def mede(mb):
            x = b'ab ,' * (mb << 18)
            t = time.process_time()
            self.assertEqual(b''.join(banco.corta(x)), x)
            return time.process_time() - t

        self.assertLess(mede(48), 3)

    def test_3_7_numero_absurdo(self):
        self.poe(a=b'x')
        self.g()
        self.roda('abrir', 'D' + '9' * 20, codigo=2)
        self.roda('mapa', 'N' + '9' * 20)

    def test_marca_invisivel_no_comeco(self):
        self.poe(a=b'\xef\xbb\xbf# Bolo\nfarinha\n')
        self.g()
        self.assertIn('  Bolo  -> D1:1-2', self.roda('mapa', 'D1'))
        self.assertNotIn('\ufeff', self.roda('buscar', 'bolo'))
        self.roda('abrir', 'D1')
        self.assertEqual(self.saida, b'\xef\xbb\xbf# Bolo\nfarinha\n')

    def test_4_1_painel_nao_congela(self):
        import painel

        s, u = painel.servidor(self.b)
        banco.Banco(self.b, True).fecha()
        threading.Thread(target=s.serve_forever, daemon=True).start()
        z = socket.create_connection(('127.0.0.1', s.server_port))
        time.sleep(0.3)
        try:
            q = http.client.HTTPConnection('127.0.0.1', s.server_port, timeout=5)
            q.request('POST', '/lista', '{}', {'X-Chave': u.split('?')[1]})
            self.assertEqual(q.getresponse().status, 200)
            q.close()
        finally:
            z.close()
            s.shutdown()
            s.server_close()

    def test_4_2_texto_nao_manda_no_terminal(self):
        self.poe(a=b'oi \x1b]0;TITULO\x07\x1b[31m vermelho\x1b[2J fim\n')
        self.g()
        for m in ((), ('--qualquer',), ('--inteiro',)):
            self.assertNotRegex(
                self.roda('buscar', 'vermelho', *m), r'[\x00-\x08\x0b-\x1f\x7f-\x9f]'
            )
        self.roda('abrir', 'D1')
        self.assertIn(b'\x1b[31m', self.saida)

    def test_gravacao_no_meio_do_compactar_nao_se_perde(self):
        """Outro programa grava no instante entre soltar a trava e trocar o arquivo: o compactar desiste, a gravacao fica."""
        self.poe(a=texto(400_000, 1), b=texto(400_000, 1)[:-5])
        self.g()
        self.roda('apagar', 'D2')
        o = os.path.getsize
        caminho = self.b

        def intruso(p):
            if str(p).endswith('.novo'):
                c = sqlite3.connect(caminho)
                c.execute("insert into meta values('intruso',1)")
                c.commit()
                c.close()
            return o(p)

        with mock.patch.object(banco.os.path, 'getsize', intruso):
            self.roda('limpar', codigo=2)
        self.assertEqual(self.um("select count(*) from meta where chave='intruso'"), 1)
        self.roda('conferir')
        self.assertFalse(os.path.exists(self.b + '.novo'))
        self.roda('limpar')
        self.assertEqual(len(self.docs()), 1)


class BuscaSorteada(C):
    """Sorteia textos, edicoes, apagados e jeitos de gravar; a busca tem de achar exatamente os documentos que uma leitura simples acha."""

    sementes = range(1, 5)
    lista = 1 << 40

    def test_sorteio(self):
        P = ['ação', 'casa', 'pão', 'zé'] + V[:60]
        for sem in self.sementes:
            r = random.Random(sem)
            self.b = os.path.join(self.p, f's{sem}.banco')
            fs = {}
            todos = {}
            dono = {}
            with (
                mock.patch.object(banco, 'BLOCO', 8 << 10),
                mock.patch.object(banco, 'TREINA_A_PARTIR', 20 << 10),
                mock.patch.object(banco, 'SEM_LISTA_ATE', self.lista),
            ):
                b = banco.Banco(self.b, True)
                self.addCleanup(b.fecha)

                def texto1():
                    return r.choice(['\n', '\r\n']).join(
                        ' '.join(
                            r.choice(P) if r.random() < 0.6 else r.choice(V)
                            for _ in range(r.randint(1, 12))
                        )
                        + ('-' if r.random() < 0.1 else '')
                        for _ in range(r.choice([1, 5, 80, 300]))
                    )

                for passo in range(10):
                    its = {}
                    for _ in range(4):
                        n = f'f{r.randrange(8)}'
                        t = fs.get(n)
                        if t and r.random() < 0.7:
                            k = r.randrange(len(t))
                            t = t[:k] + r.choice([' novo ', '\n', '']) + t[k + r.randint(0, 40) :]
                        else:
                            t = r.choice(list(fs.values())) if fs and r.random() < 0.3 else texto1()
                        its[n] = t
                    cod = {n: r.choice(['utf-8', 'cp1252', 'utf-16']) for n in its}
                    b.guardar(
                        [('R', n, lambda t=t, n=n: t.encode(cod[n])) for n, t in its.items()],
                        lambda: [t.encode() for t in its.values()],
                        sum(map(len, its.values())),
                    )
                    fs.update(its)
                    for i, n in b.c.execute('select id,nome from doc').fetchall():
                        if i not in todos:
                            todos[i] = its[n]
                            dono[i] = n
                    if r.random() < 0.3:
                        n = r.choice(list(fs))
                        b.c.execute('update doc set apagado=1 where nome=?', (n,))
                    if r.random() < 0.3:
                        b.esfriar()
                    if r.random() < 0.15:
                        b.compactar()
                    vivos = {i for (i,) in b.c.execute('select id from doc where apagado is null')}
                    atual = {}
                    for i in sorted(vivos):
                        atual[dono[i]] = i
                    pal = {i: banco.palavras(todos[i]) for i in vivos}
                    self.assertEqual(b.conferir(), [])
                    for _ in range(12):
                        ws = [r.choice(P + V) for _ in range(r.choice([1, 1, 2, 3]))]
                        certo = {
                            i for i in atual.values() if all(banco.norma(w) in pal[i] for w in ws)
                        }
                        achou, _, _ = b.buscar(' '.join(ws), 200)
                        novos = {i for x in achou if not x.antigo for i in (x.doc, *x.tambem)}
                        self.assertEqual(novos & certo, certo, (sem, ws))
                        self.assertLessEqual(
                            {x.doc for x in achou if not x.antigo}, certo, (sem, ws)
                        )
                        for x in achou:
                            self.assertIn(x.doc, vivos)
                            self.assertEqual(x.antigo, x.doc not in atual.values())
                            L = todos[x.doc].split('\n')
                            self.assertTrue(
                                {banco.norma(w) for w in ws}
                                & banco.palavras('\n'.join(L[x.linha - 1 : x.linha + 1])),
                                (sem, ws, x),
                            )
                        i = r.choice(sorted(vivos))
                        q = re.findall(r'\w+', todos[i])
                        k = r.randrange(len(q) + 1)
                        f = q[k : k + r.randint(2, 4)]
                        if len(f) > 1:
                            ac = b.buscar('"' + ' '.join(f) + '"', 200)[0]
                            self.assertTrue(
                                any(
                                    i in (x.doc, *x.tambem) or x.antigo or i not in atual.values()
                                    for x in ac
                                )
                                and ac,
                                (sem, f, i),
                            )
                b.fecha()


class BuscaSorteada2(BuscaSorteada):
    sementes = range(5, 9)
    lista = -1


class BancoAntigo(C):
    """Banco feito pelo programa de antes abre, atualiza e volta identico. O leitor antigo fica em antigos/vN."""

    def monta(self, v):
        self.c = dict(
            a=prosa(700_000, 1),
            b=prosa(300_000, 2),
            ansi='promoção já\r\n'.encode('cp1252'),
            foto=random.Random(1).randbytes(50_000),
            vazio=b'',
        )
        self.poe(**self.c)
        P = os.path.join(AQUI, 'antigos', f'v{v}', 'banco.py')

        def velho(*a):
            r = subprocess.run([sys.executable, '-X', 'utf8', P, self.b, *a], capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout

        velho('codigo', 'criar', '1', 'José Cardoso')
        velho('guardar', self.o, '--galho', 'livros')
        self.poe(b=self.c['b'] + b'fim\n')
        velho('guardar', self.o)
        velho('guardar', self.arq('1 comeu'), '--com-codigos', '--galho', 'outro')
        velho('resumir', '--titulo', 'T', '--resumo', 'R', '--aponta', 'D1:1-3')
        velho(
            'resumir',
            '--titulo',
            'T2',
            '--resumo',
            'R2',
            '--aponta',
            'D3:1',
            '--liga',
            'N1',
            '--como',
            'detalha',
        )
        velho('encurtar', 'D1', '--de', self.arq('@1-2 oi\nfato'))
        velho('esfriar', '--galho', 'livros')
        velho('apagar', 'D4')
        velho('abrir', 'D2')
        self.assertGreater(self.um('select count(*) from bloco where z is null'), 0)
        return self.foto(P)

    def foto(self, P):
        c = sqlite3.connect(self.b)
        r = [
            c.execute(q).fetchall()
            for q in (
                'select d.id,caminho,nome,sha,tam,data,versao,entrada,galho,apagado,por from doc d join raiz r on r.id=raiz order by d.id',
                'select * from no order by id',
                'select * from liga',
                'select * from codigo',
                'select id,nome from galho order by id',
            )
        ]
        c.close()
        return r

    def vai(self, v):
        antes = self.monta(v)
        arq = le(self.b)
        self.assertIn('atualizar', self.falha('listar'))
        self.assertEqual(le(self.b), arq)
        s = self.roda('atualizar')
        self.assertIn(f'.v{v}-antes', s)
        self.assertEqual(le(self.b + f'.v{v}-antes'), arq)
        self.assertEqual(self.foto(None), antes)
        self.roda('conferir')
        b = self.abre()
        import hashlib

        for i, _, _, sha, tam, *_ in antes[0]:
            t = b.original(i)
            self.assertEqual((len(t), hashlib.sha256(t).digest()), (tam, sha))
        self.assertIn('fato', self.roda('curta', 'D1'))
        self.assertGreater(self.um('select count(*) from uso'), 0)
        self.assertGreater(self.um('select count(*) from bloco where z is null'), 0)
        self.roda('recuperar', 'D4')
        self.assertIn('promoção', self.roda('buscar', 'promoção', '--todas'))
        self.assertIn('ja esta no formato', self.roda('atualizar'))
        self.assertEqual(
            sorted(os.listdir(self.p)),
            sorted({'orig', 'x.banco', f'x.banco.v{v}-antes', 'arq1', 'arq2'}),
        )

    def test_v8(self):
        self.vai(8)

    def test_v7(self):
        self.vai(7)

    def test_v9(self):
        self.vai(9)

    def test_v10(self):
        self.vai(10)

    def test_mais_novo_e_estranho(self):
        self.poe(a=b'x')
        self.g()
        c = sqlite3.connect(self.b)
        c.execute('pragma user_version=99')
        c.close()
        self.assertIn('mais novo', self.falha('listar'))
        self.assertIn('mais novo', self.falha('atualizar'))
        c = sqlite3.connect(self.b)
        c.execute('pragma user_version=3')
        c.close()
        self.assertIn('Nao tenho o leitor', self.falha('atualizar'))
        self.b = os.path.join(self.p, 'nada')
        self.assertIn('Nao achei', self.falha('atualizar'))

    def test_banco_antigo_estragado_nao_e_trocado(self):
        self.monta(8)
        c = sqlite3.connect(self.b)
        c.execute('update doc set sha=zeroblob(32) where id=1')
        c.commit()
        c.close()
        x = le(self.b)
        self.assertIn('ERRO', self.falha('atualizar'))
        self.assertEqual(le(self.b), x)
        self.assertEqual([f for f in os.listdir(self.p) if 'novo' in f or 'antes' in f], [])

    def test_leitor_antigo_usa_os_mesmos_ajudantes(self):
        """Compara o programa (AST), e nao os espacos: formatar o arquivo nao muda o ajudante."""
        import ast

        def corpo(*partes):
            arvore = ast.parse(le(os.path.join(AQUI, *partes)))
            return [
                ast.dump(n) for n in arvore.body if not isinstance(n, (ast.Import, ast.ImportFrom))
            ]

        for v in (7, 8, 9, 10):
            for f in ('codigos.py', 'apertado.py'):
                self.assertEqual(
                    corpo('antigos', f'v{v}', f),
                    corpo(f),
                    'mudou o ajudante: o leitor antigo precisa da copia dele',
                )


class QuedaAtualizar(BancoAntigo):
    """Mata o programa em cada passo da atualizacao. Sobra sempre um banco inteiro: o antigo ou o novo."""

    test_v8 = test_v7 = test_v9 = test_v10 = test_mais_novo_e_estranho = (
        test_banco_antigo_estragado_nao_e_trocado
    ) = test_leitor_antigo_usa_os_mesmos_ajudantes = None
    vez = 0

    def test_passos(self):
        antes = self.monta(8)
        arq = le(self.b)
        prog = "import sys,os;sys.path.insert(0,sys.argv[1]);import banco\nn=[0];alvo=int(sys.argv[3])\ndef m(o):\n def f(*a,**k):\n  n[0]+=1\n  if n[0]==alvo:os._exit(9)\n  r=o(*a,**k)\n  n[0]+=1\n  if n[0]==alvo:os._exit(9)\n  return r\n return f\nbanco.Banco.guardar=m(banco.Banco.guardar);banco.Banco.esfriar=m(banco.Banco.esfriar);banco.Banco.conferir=m(banco.Banco.conferir);banco.contador=m(banco.contador);os.fsync=m(os.fsync);os.replace=m(os.replace)\nif __name__=='__main__':sys.exit(banco.main([sys.argv[2],'atualizar']))"
        fonte = self.b
        import threading
        from concurrent.futures import ThreadPoolExecutor

        tranca = threading.Lock()

        def um(k):
            d = os.path.join(self.p, f'q{k}')
            os.mkdir(d)
            b = os.path.join(d, 'x.banco')
            shutil.copy(fonte, b)
            r = subprocess.run(
                [sys.executable, '-X', 'utf8', '-c', prog, AQUI, b, str(k)], capture_output=True
            ).returncode
            x = le(b)
            velho = x == arq
            if not velho:
                self.assertEqual(banco.formato(b), banco.FORMATO)
                self.assertEqual(le(b + '.v8-antes'), arq)
            q = subprocess.run(
                [sys.executable, '-X', 'utf8', os.path.join(AQUI, 'banco.py'), b, 'atualizar'],
                capture_output=True,
            )
            self.assertEqual(q.returncode, 0, q.stderr)
            q = subprocess.run(
                [sys.executable, '-X', 'utf8', os.path.join(AQUI, 'banco.py'), b, 'conferir'],
                capture_output=True,
            )
            self.assertEqual(q.returncode, 0, q.stdout)
            with tranca:
                self.b = b
                f = self.foto(None)
                self.b = fonte
            self.assertEqual(f, antes)
            return r, velho

        rs = {}
        with ThreadPoolExecutor(3) as ex:  # tres quedas por vez, cada uma na sua pasta
            for k in range(2 - self.vez, 40, 6):
                ks = [k, k + 2, k + 4]
                rs.update(zip(ks, ex.map(um, ks)))
                if any(rs[x][0] == 0 for x in ks):
                    break
        mortos = [v for r, v in rs.values() if r == 9]
        self.assertGreater(len(mortos), 7)
        self.assertIn(True, mortos)
        self.vez or self.assertIn(False, mortos)
        print(
            f'{len(mortos)} quedas na atualizacao: {sum(mortos)} ficaram no antigo, {len(mortos) - sum(mortos)} no novo, 0 corrompidos'
        )


class QuedaAtualizar2(QuedaAtualizar):
    vez = 1


if __name__ == '__main__':
    unittest.main()
