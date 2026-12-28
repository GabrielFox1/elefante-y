"""Testes do banco. Tudo em pasta temporaria, com texto inventado.
Rodar: py -3.14 -X utf8 -m unittest test_banco   (ou uma classe so: test_banco.Queda)"""

import contextlib, io, os, random, sqlite3, subprocess, sys, tempfile, time, unittest
import banco

AQUI = os.path.dirname(os.path.abspath(banco.__file__))  # a pasta do banco.py


def le(p):
    with open(p, 'rb') as f:
        return f.read()


def escreve(p, v):
    with open(p, 'wb') as f:
        f.write(v)


def texto(n, sem):
    r = random.Random(sem)
    v = [
        ''.join(
            r.choice(['ca', 'ção', 'ro', 'li', 'ã', 'mento', 'é', 'tri', 'bo', 'sa'])
            for _ in range(r.randint(1, 4))
        )
        for _ in range(4000)
    ]
    o = []
    k = 0
    while k < n:
        l = ' '.join(
            v[min(int(r.expovariate(1 / 400)), 3999)] for _ in range(r.randint(3, 25))
        ) + r.choice(['.\n', '\n\n', '\r\n'])
        o.append(l)
        k += len(l.encode())
    return ''.join(o).encode()


def prosa(n, sem):
    """Como texto(), mas com frases que voltam longe dali, como em texto de verdade: e isso que o lote frio aproveita."""
    L = texto(n, sem).split(b'\n')
    r = random.Random(sem)
    for i in range(50, len(L), 4):
        L[i] = L[r.randrange(i)] + b' %d' % i
    return b'\n'.join(L)


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.p = self.t.name
        self.o = os.path.join(self.p, 'orig')
        os.mkdir(self.o)
        self.b = os.path.join(self.p, 'x.banco')
        self.addCleanup(self.t.cleanup)

    def poe(self, **a):
        for k, v in a.items():
            with open(os.path.join(self.o, k), 'wb') as f:
                f.write(v)

    def arq(self, t):
        self.k = getattr(self, 'k', 0) + 1
        p = os.path.join(self.p, f'arq{self.k}')
        escreve(p, t.encode())
        return p

    def roda(self, *a, codigo=0):
        s = io.TextIOWrapper(io.BytesIO(), encoding='utf-8', newline='')
        e = io.StringIO()
        with contextlib.redirect_stdout(s), contextlib.redirect_stderr(e):
            r = banco.main([self.b, *a])
        s.flush()
        self.saida = s.buffer.getvalue()
        self.assertEqual(r, codigo, self.saida[-500:].decode('utf-8', 'replace') + e.getvalue())
        return self.saida.decode('utf-8', 'surrogateescape')

    def falha(self, *a):
        e = io.StringIO()
        s = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')
        with contextlib.redirect_stdout(s), contextlib.redirect_stderr(e):
            banco.main([self.b, *a])
        return e.getvalue()

    def um(self, q):
        c = sqlite3.connect(self.b)
        try:
            return c.execute(q).fetchone()[0]
        finally:
            c.close()

    def confere(self, originais):
        b = banco.Banco(self.b)
        try:
            self.assertEqual(b.conferir(), [])
            at = {}
            for i, n in b.c.execute('select id,nome from doc order by id'):
                at[n] = i
            self.assertEqual(set(at), set(originais))
            for n, v in originais.items():
                self.assertEqual(b.original(at[n]), v, n)
        finally:
            b.fecha()


class VoltaIdentica(Base):
    def casos(self):
        r = random.Random(3)
        return dict(
            vazio=b'',
            quebra=b'\n',
            acento='ação, coração, ÀÉÎÕÜ ç'.encode(),
            solto='a\u0301c\u0327a\u0303o decomposto'.encode(),
            emoji='🐘 elefante 👩‍👩‍👧 fim🔥'.encode(),
            crlf=b'a\r\nb\rc\n\n',
            bom=b'\xef\xbb\xbfoi',
            codigos=bytes(range(256)) * 3
            + b'\xc0\xc0\xf5\x00\xf5\xf6 elefante \xc0'
            + bytes((0xF5, 1)) * 50,
            privado='\ue000\uf8ff Y elefante Y'.encode(),
            caixa='Casa casa CASA cASA iPhone Élan élan \x0b\x0ccasa Casa'.encode() * 9,
            latin='ação'.encode('latin-1'),
            utf16='elefante ação'.encode('utf-16'),
            binario=r.randbytes(200000),
            linhona=('é' * 60000).encode(),
            linhona2=b'abc def ' * 9000,
            zeros=b'\0' * 50000,
            so_final=b'\xf5',
            so_escape=b'\xc0',
        )

    def test_sem_dicionario(self):
        c = self.casos()
        self.poe(**c)
        self.roda('guardar', self.o)
        self.confere(c)
        self.roda('conferir')
        self.roda('compactar')
        self.confere(c)

    def test_com_dicionario(self):
        c = self.casos() | {f'g{i}': texto(700_000, i) for i in range(4)}
        self.poe(**c)
        self.roda('guardar', self.o)
        q = sqlite3.connect(self.b)
        self.assertEqual(q.execute('select count(*) from dic').fetchone()[0], 1)
        self.assertIn((3,), q.execute('select distinct metodo from bloco').fetchall())
        q.close()
        self.confere(c)
        self.roda('resumir', '--titulo', 'T', '--resumo', 'R', '--aponta', 'D3:1')
        self.roda('compactar')
        self.confere(c)

    def test_abrir(self):
        c = dict(a=b'um\ndois\r\ntres', vazio=b'')
        self.poe(**c)
        self.roda('guardar', self.o)
        for e, v in (
            ('D1', c['a']),
            ('D1:2', b'dois\r\n'),
            ('D1:2-9', b'dois\r\ntres'),
            ('D2', b''),
        ):
            self.roda('abrir', e)
            self.assertEqual(self.saida, v)
        self.roda('abrir', 'D1:4', codigo=2)
        self.roda('abrir', 'D9', codigo=2)
        self.roda('abrir', 'x', codigo=2)
        f = os.path.join(self.p, 'copia')
        self.roda('abrir', 'D1', '--para', f)
        self.assertEqual(le(f), c['a'])
        self.roda('abrir', 'D1', '--para', f, codigo=2)


class Repeticao(Base):
    def test_duas_vezes(self):
        c = dict(a=texto(300_000, 1), b=texto(300_000, 2))
        self.poe(**c)
        self.roda('guardar', self.o)
        a = le(self.b)
        self.assertIn('0 novos, 0 versoes novas, 2 ja', self.roda('guardar', self.o))
        self.roda('guardar', os.path.join(self.o, 'a'))
        self.assertEqual(le(self.b), a)
        self.poe(copia=c['a'])
        self.roda('guardar', self.o)
        self.assertLess(os.path.getsize(self.b), len(a) + 3000)
        self.confere(c | {'copia': c['a']})

    def test_versoes(self):
        v1 = texto(400_000, 1)
        m = v1.index(b'\n', len(v1) // 2) + 1
        v2 = v1[:m] + 'palavrinhanova\n'.encode() + v1[m:]
        self.poe(a=v1)
        self.roda('guardar', self.o)
        t = os.path.getsize(self.b)
        self.poe(a=v2)
        self.assertIn('1 versoes novas', self.roda('guardar', self.o))
        self.assertLess(os.path.getsize(self.b) - t, 25_000)
        b = banco.Banco(self.b)
        self.assertEqual((b.original(1), b.original(2)), (v1, v2))
        b.fecha()
        self.assertIn('D2:', self.roda('buscar', 'palavrinhanova'))
        self.poe(a=v1)
        self.roda('guardar', self.o)
        self.roda('compactar')
        b = banco.Banco(self.b)
        self.assertEqual([b.original(i) for i in (1, 2, 3)], [v1, v2, v1])
        self.assertEqual(b.conferir(), [])
        b.fecha()

    def test_aos_poucos(self):
        c = {}
        for i in range(60):
            c[f'f{i:02}'] = texto(9000, i) + f'marca{i}x\n'.encode()
            self.poe(**{f'f{i:02}': c[f'f{i:02}']})
            self.roda('guardar', os.path.join(self.o, f'f{i:02}'))
        self.confere(c)
        q = sqlite3.connect(self.b)
        self.assertLess(q.execute('select count(*) from bloco').fetchone()[0], 9)
        self.assertLess(q.execute('select count(distinct seg) from ind').fetchone()[0], 8)
        q.close()
        for i in range(60):
            self.assertIn(f'D{i + 1}:', self.roda('buscar', f'marca{i}x'))

    def test_digital_igual_texto_diferente(self):
        from unittest import mock

        class H:
            def __init__(s, b):
                s.d = __import__('_hashlib').openssl_sha256(b).digest()

            def digest(s):
                return b'colide' + s.d[6:]

        c = dict(a=texto(200_000, 1), b=texto(200_000, 2))
        self.poe(**c)
        with mock.patch.object(banco.hashlib, 'sha256', H):
            self.roda('guardar', self.o)
            self.confere(c)


class Busca(Base):
    def test_buscas(self):
        self.poe(
            a='A Narração começa aqui.\nO elefante_azul anda.\nfoo—coração!\n'.encode(),
            b='narrar é bom\numa pasta  dentro\nde pasta\n'.encode(),
            c='cora\u0301gem X\nCORAÇÃO\n'.encode(),
            bin=b'\0segredo',
            d=('x' * 90).encode(),
        )
        self.roda('guardar', self.o)
        b = banco.Banco(self.b)
        self.addCleanup(b.fecha)
        f = lambda q: sorted((d, l) for _, d, l, *_ in b.buscar(q, 9)[0])
        D = {n: i for i, n in b.c.execute('select id,nome from doc')}
        self.assertEqual(f('narracao'), [(D['a'], 1)])
        self.assertEqual(f('NARRAÇÃO'), [(D['a'], 1)])
        self.assertEqual(f('narra*'), [(D['a'], 1), (D['b'], 1)])
        self.assertEqual(f('azul'), [(D['a'], 2)])
        self.assertEqual(f('elefante_azul'), [(D['a'], 2)])
        self.assertEqual(f('"pasta dentro de pasta"'), [(D['b'], 2)])
        self.assertEqual(f('"dentro pasta"'), [])
        self.assertEqual(f('coragem'), [(D['c'], 1)])
        self.assertEqual(f('coracao'), [(D['a'], 3), (D['c'], 2)])
        self.assertEqual(f('narracao pasta'), [])
        self.assertEqual(f('"dentro de pasta cora*"'), [])
        self.assertEqual(f('segredo'), [])
        self.assertEqual(f('narr'), [])
        self.assertEqual(len(f('x' * 90)), 1)
        self.roda('buscar', 'zzzzz', codigo=1)
        self.roda('buscar', '!!!', codigo=1)
        self.assertIn('Procurei por elefante', self.roda('buscar', 'elefantes'))
        self.assertIn('Parecidos', self.roda('buscar', 'elefantear'))

    def test_igual_a_procurar_no_texto_puro(self):
        c = {f'f{i}': texto(500_000, i) for i in range(5)}
        self.poe(**c)
        self.roda('guardar', self.o)
        b = banco.Banco(self.b)
        self.addCleanup(b.fecha)
        r = random.Random(1)
        todas = {n: banco.palavras(v.decode()) for n, v in c.items()}
        vocab = sorted(set().union(*todas.values()))
        nomes = dict(b.c.execute('select id,nome from doc'))
        porb = {
            i: banco.palavras(b.bloco(i)[0].decode())
            for (i,) in b.c.execute('select id from bloco').fetchall()
        }
        for w in r.sample(vocab, 200):
            blocos = b.onde(w)
            certo = {i for i, q in porb.items() if w in q}
            self.assertEqual(blocos, certo, w)
            for _, d, l, *_ in b.buscar(w)[0]:
                self.assertIn(
                    w, banco.palavras('\n'.join(c[nomes[d]].decode().split('\n')[l - 1 : l]))
                )

    def test_peca_que_entrou_por_arquivo_sem_busca(self):
        t = texto(60_000, 1) + b'palavraunica\n' + texto(60_000, 2)
        self.poe(a=t + b'\0')
        self.roda('guardar', self.o)
        self.poe(b=t)
        self.roda('guardar', self.o)
        self.assertIn('D2:', self.roda('buscar', 'palavraunica'))
        self.confere(dict(a=t + b'\0', b=t))


class BuscaSemLista(Busca):
    """As mesmas buscas, com o banco sem lista (abre tudo e procura) e com lista: tem de dar igual."""

    limite = 1 << 40

    def setUp(self):
        from unittest import mock

        super().setUp()
        p = mock.patch.object(banco, 'SEM_LISTA_ATE', self.limite)
        p.start()
        self.addCleanup(p.stop)


class BuscaComLista(BuscaSemLista):
    limite = -1


class NasceLista(Base):
    def test_passa_do_limite(self):
        c = dict(a=texto(900_000, 1) + b'marcaum\n')
        self.poe(**c)
        self.roda('guardar', self.o)
        n = lambda: self.um('select count(*) from ind')
        self.assertEqual(n(), 0)
        self.assertIn('D1:', self.roda('buscar', 'marcaum'))
        self.roda('conferir')
        c['b'] = texto(900_000, 2) + b'marcadois\n'
        self.poe(**c)
        self.roda('guardar', self.o)
        self.assertGreater(n(), 0)
        self.assertIn('D1:', self.roda('buscar', 'marcaum'))
        self.assertIn('D2:', self.roda('buscar', 'marcadois'))
        self.confere(c)
        c['c'] = b'marcatres'
        self.poe(**c)
        self.roda('guardar', self.o)
        self.assertIn('D3:', self.roda('buscar', 'marcatres'))
        self.roda('compactar')
        self.confere(c)
        self.assertGreater(n(), 0)

    def test_quebras_de_pdf(self):
        r = random.Random(2)
        for x in (
            b'',
            b'a \nb',
            b' \n \n',
            b'a \n',
            b'a  \nb c \nd\ne \n\nf',
            b' \na b \nc',
            b''.join(
                r.choice([b'a', b' ', b'\n', b' \n', b'bc', b'\r', b'\t', b'\xc3\xa9'])
                for _ in range(20000)
            ),
        ):
            self.assertEqual(banco.poe_quebras(*banco.tira_quebras(x)), x)
        w = prosa(900_000, 1).replace(b'\r\n', b' ').replace(b'\n', b' ').split()
        L = []
        while w:
            k = r.randint(7, 12)
            L.append(b' '.join(w[:k]))
            w = w[k:]
        c = dict(pdf=b' \n'.join(L), t=prosa(300_000, 3))
        self.poe(**c)
        self.roda('guardar', self.o)
        self.roda('esfriar')
        q = sqlite3.connect(self.b)
        self.assertEqual(
            q.execute('select count(*) from lote where quebras is not null').fetchone()[0], 1
        )
        q.close()
        self.confere(c)


class Mapa(Base):
    def test_mapa(self):
        self.poe(a='# Título\ntexto\n```\n# nao\n```\n## Parte\nfim\n'.encode())
        self.roda('guardar', self.o)
        s = self.roda('mapa', 'D1')
        self.assertIn('Título  -> D1:1-5', s)
        self.assertIn('Parte  -> D1:6-7', s)
        self.assertNotIn('# nao', s)
        self.roda('mapa')
        self.roda('resumir', '--titulo', 'Voz "x"', '--resumo', 'curto', '--aponta', 'D1:1-5')
        self.roda(
            'resumir',
            '--titulo',
            'Imagem',
            '--resumo',
            'outro',
            '--aponta',
            'D1:6-7',
            '--liga',
            'N1',
            '--como',
            'leva a',
        )
        s = self.roda('mapa', 'voz')
        self.assertIn('original: D1:1-5', s)
        self.assertIn('-> N2 Imagem (leva a)', s)
        self.assertIn('N1 -->|"leva a"| N2', self.roda('mapa', '--desenho'))
        for ruim in (
            ['--aponta', 'D1:1-99'],
            ['--aponta', 'D7'],
            ['--aponta', 'D1', '--liga', 'N9'],
        ):
            self.roda('resumir', '--titulo', 't', '--resumo', 'r', *ruim, codigo=2)
        self.roda('resumir', '--titulo', 't', '--resumo', 'r' * 501, '--aponta', 'D1', codigo=2)
        self.roda('conferir')
        self.poe(a=b'# Novo\n')
        self.roda('guardar', self.o)
        self.assertIn('versao antiga; a nova e D2', self.roda('mapa', 'N1'))
        self.roda('compactar')
        self.assertIn('versao antiga', self.roda('mapa', 'N1'))


class Dano(Base):
    def test_percebe_dano(self):
        self.poe(a=texto(600_000, 1))
        self.roda('guardar', self.o)
        d = le(self.b)
        random.Random(5)
        q = sqlite3.connect(self.b)
        z = q.execute('select z from bloco where id=2').fetchone()[0]
        q.close()
        k = max(d.find(z[i : i + 30]) for i in range(2000, 2100, 30))
        self.assertGreater(k, 0)
        x = bytearray(d)
        x[k + 5] ^= 0x55
        escreve(self.b, x)
        self.roda('conferir', codigo=1)
        escreve(self.b, d[: len(d) // 2])
        self.assertIn(banco.main([self.b, 'conferir']), (1, 2))
        escreve(self.b, b'isto nao e um banco' * 200)
        self.roda('conferir', codigo=2)
        self.roda('guardar', self.o, codigo=2)

    def test_nao_cria_sem_querer(self):
        self.roda('buscar', 'x', codigo=2)
        self.assertFalse(os.path.exists(self.b))
        self.roda('guardar', os.path.join(self.p, 'nada'), codigo=2)


class Queda(Base):
    """Mata o programa de verdade (sem aviso) no meio da gravacao."""

    def mata(self, trecho, *a):
        cod = f"import sys,time,banco\nbanco_antes=banco.sqlite3.connect\ndef con(*x,**k):\n c=banco_antes(*x,**k);c.execute('pragma cache_size=5');return c\nbanco.sqlite3.connect=con\ndef para(*x):print('AGORA',flush=True);time.sleep(60)\n{trecho}\nbanco.main(sys.argv[1:])"
        p = subprocess.Popen(
            [sys.executable, '-X', 'utf8', '-c', cod, self.b, *a], cwd=AQUI, stdout=subprocess.PIPE
        )
        l = p.stdout.readline()
        p.kill()
        p.wait()
        p.stdout.close()
        self.assertIn(b'AGORA', l)

    def prepara(self):
        self.v = dict(a=texto(900_000, 1))
        self.poe(**self.v)
        self.roda('guardar', self.o)
        self.n = dict(b=texto(2_500_000, 2))
        self.poe(**self.n)

    def test_blocos_escritos_sem_fechar(self):
        self.prepara()
        d = le(self.b)
        self.mata('banco.Banco.grava_indice=para', 'guardar', self.o)
        self.assertTrue(os.path.exists(self.b + '-journal'))
        self.assertNotEqual(le(self.b), d, 'o teste precisa parar com o arquivo ja mexido')
        self.confere(self.v)
        self.roda('guardar', self.o)
        self.confere(self.v | self.n)

    def test_no_meio_do_indice(self):
        self.prepara()
        self.mata(
            'g=banco.Banco.grava_indice\ndef f(*x):g(*x);para()\nbanco.Banco.grava_indice=f',
            'guardar',
            self.o,
        )
        self.confere(self.v)
        self.roda('guardar', self.o)
        self.confere(self.v | self.n)

    def test_compactar(self):
        self.prepara()
        self.roda('guardar', self.o)
        self.mata('banco.Banco.conferir=para', 'compactar')
        self.confere(self.v | self.n)
        self.roda('compactar', codigo=2)
        os.remove(self.b + '.novo')
        self.roda('compactar')
        self.confere(self.v | self.n)

    def test_primeiro_guardar(self):
        self.poe(a=texto(1_800_000, 1))
        self.mata('banco.Banco.grava_indice=para', 'guardar', self.o)
        self.confere({})
        self.roda('guardar', self.o)
        self.confere(dict(a=texto(1_800_000, 1)))


class QuedaFrio(Queda):
    """Mata o programa em cada passo da troca entre quente e frio."""

    parte = 0
    test_blocos_escritos_sem_fechar = test_no_meio_do_indice = test_compactar = (
        test_primeiro_guardar
    ) = None

    def vai(self, trecho, *a):
        self.mata(trecho, *a)
        self.confere(self.v)

    def test_passos(self):
        self.v = dict(a=prosa(1_500_000, 1), b=prosa(900_000, 2))
        self.poe(**self.v)
        self.roda('guardar', self.o)
        self.vai(
            'f=banco.lzma.compress\ndef g(x,*a,**k):\n if len(x)>100000: para()\n return f(x,*a,**k)\nbanco.lzma.compress=g',
            'esfriar',
        )  # apertando
        self.vai('banco.Banco.adianta=para', 'esfriar')  # lote gravado, quente ainda nao solto
        self.vai(
            'f=banco.Banco.do_lote\nn=[0]\ndef g(*a):\n n[0]+=1\n if n[0]>2: para()\n return f(*a)\nbanco.Banco.do_lote=g',
            'esfriar',
        )  # soltando
        self.vai('banco.Banco.encolhe=para', 'esfriar')
        self.roda('esfriar')
        self.confere(self.v)  # ja frio, antes de encolher
        self.vai(
            'f=banco.Banco.compacta_varios\ndef g(*a):\n x=f(*a);para();return x\nbanco.Banco.compacta_varios=g',
            'esquentar',
        )
        self.vai('banco.Banco.encolhe=para', 'esquentar')

    def test_horas_sorteadas(self):
        self.v = dict(a=prosa(2_500_000, 1), b=prosa(900_000, 2))
        self.poe(**self.v)
        self.roda('guardar', self.o)
        base = le(self.b)
        r = random.Random(3)
        cmd = [sys.executable, '-X', 'utf8', 'banco.py', self.b, 'esfriar']
        t = time.perf_counter()
        subprocess.run(cmd, cwd=AQUI, capture_output=True)
        dur = time.perf_counter() - t
        frios = 0
        for i in range(self.parte, 12, 2):
            for x in ('', '-journal'):
                with contextlib.suppress(FileNotFoundError):
                    os.remove(self.b + x)
            escreve(self.b, base)
            p = subprocess.Popen(cmd, cwd=AQUI, stdout=subprocess.DEVNULL)
            time.sleep(dur * (0.25 + 0.8 * (i + r.random()) / 12))
            p.kill()
            p.wait()
            self.confere(self.v)
            q = sqlite3.connect(self.b)
            frios += q.execute('select count(*) from bloco where z is null').fetchone()[0] > 0
            q.close()
        print(
            f'\n6 quedas durante a troca: {6 - frios} ficaram quentes, {frios} ja estavam frios, 0 corrompidos'
        )


class QuedaFrio2(QuedaFrio):
    test_passos = None
    parte = 1


class QuedaSorteada(Queda):
    parte = 0
    test_blocos_escritos_sem_fechar = test_no_meio_do_indice = test_compactar = (
        test_primeiro_guardar
    ) = None

    def test_horas_sorteadas(self):  # 24 momentos, divididos em 3 grupos que rodam juntos
        self.prepara()
        base = le(self.b)
        r = random.Random(9 + self.parte)
        cmd = [sys.executable, '-X', 'utf8', 'banco.py', self.b, 'guardar', self.o]
        t = time.perf_counter()
        subprocess.run(cmd, cwd=AQUI, capture_output=True)
        dur = time.perf_counter() - t
        meio = fim = 0
        for i in range(self.parte, 24, 3):
            for s in ('', '-journal'):
                with contextlib.suppress(FileNotFoundError):
                    os.remove(self.b + s)
            escreve(self.b, base)
            p = subprocess.Popen(cmd, cwd=AQUI, stdout=subprocess.DEVNULL)
            time.sleep(dur * (0.15 + 0.75 * (i + r.random()) / 24))
            p.kill()
            p.wait()
            b = banco.Banco(self.b)
            n = b.c.execute('select count(*) from doc').fetchone()[0]
            b.fecha()
            meio += n == 1
            fim += n == 2
            self.confere(self.v if n == 1 else self.v | self.n)
        print(
            f'\n8 quedas: {meio} ficaram no estado de antes, {fim} ja tinham terminado, 0 corrompidos'
        )
        self.assertGreater(meio, 0)


class QuedaSorteada2(QuedaSorteada):
    parte = 1


class QuedaSorteada3(QuedaSorteada):
    parte = 2


class Frio(Base):
    def conta(self):
        q = sqlite3.connect(self.b)
        x = q.execute(
            'select sum(z is not null and metodo<>10),sum(z is null),(select count(*) from lote) from bloco'
        ).fetchone()
        q.close()
        return x

    def monta(self):
        self.c = VoltaIdentica.casos(self) | {
            f'g{i}': prosa(700_000, i) + f'marca{i}x'.encode() for i in range(4)
        }
        self.poe(**self.c)
        self.roda('guardar', self.o)

    def test_vai_e_volta(self):
        self.monta()
        a = os.path.getsize(self.b)
        q0 = self.conta()
        self.assertIn('esfriaram', self.roda('esfriar'))
        self.assertLess(os.path.getsize(self.b), a)
        q = self.conta()
        self.assertLessEqual(q[0], 2)
        self.assertEqual(q[0] + q[1], q0[0])
        self.confere(self.c)
        self.assertIn('marca2x', self.roda('buscar', 'marca2x'))
        self.assertIn('frios', self.roda('temperatura'))
        self.poe(novo=b'chegou depois\n')
        self.roda('guardar', self.o)
        self.assertIn('chegou', self.roda('buscar', 'chegou'))
        c = self.c | {'novo': b'chegou depois\n'}
        self.confere(c)
        self.roda('compactar')
        self.confere(c)
        self.assertGreater(self.conta()[1], q[1] - 3)
        self.assertLessEqual(self.conta()[0], 4)
        self.roda('esquentar')
        q = self.conta()
        self.assertEqual((q[1], q[2]), (0, 0))
        self.confere(c)

    def test_por_galho(self):
        c = dict(a=prosa(1_200_000, 1), b=prosa(1_200_000, 2))
        self.poe(**c)
        for n in c:
            self.roda('guardar', '--galho', n, os.path.join(self.o, n))
        self.roda('esfriar', '--galho', 'a')
        s = self.roda('temperatura')
        self.assertRegex(s, r'a: 0 blocos quentes, \d+ frios')
        self.assertRegex(s, r'b: \d+ blocos quentes, 0 frios')
        self.confere(c)

    def test_regra_do_tempo(self):
        from unittest import mock

        self.poe(a=prosa(1_500_000, 1), b=prosa(1_500_000, 2))
        self.roda('guardar', self.o)
        h = banco.hoje()
        dia = lambda n: mock.patch.object(banco, 'hoje', lambda: h + n)
        D = dict((n, i) for i, n in sqlite3.connect(self.b).execute('select id,nome from doc'))
        with dia(29):
            self.assertIn(
                ' 0 esfriaram', self.roda('arrumar').replace('e 0', 'e  0').replace('e  0', ' 0')
            )
        with dia(20):
            self.roda('abrir', f"D{D['a']}")
        with dia(40):
            self.roda('arrumar')
        q = self.conta()
        self.assertGreater(q[0], 2)
        self.assertGreater(q[1], 2)
        os.path.getsize(self.b)
        for n in (41, 41, 41, 42):  # lido em 2 dias diferentes: ainda nao esquenta
            with dia(n):
                m = le(self.b)
                self.roda('abrir', f"D{D['b']}:4000")
        with dia(42):
            self.roda('arrumar')
            self.assertEqual(self.conta()[1], q[1])
        with dia(43):
            self.roda('abrir', f"D{D['b']}:4000")
            m = le(self.b)
            self.roda('abrir', f"D{D['b']}:4000")
            self.assertEqual(le(self.b), m, 'segunda leitura no mesmo dia nao pode gravar')
            self.assertIn('1 blocos esquentaram', self.roda('arrumar'))
            self.assertEqual(self.conta()[1], q[1] - 1)
            self.roda('conferir')
        with dia(44):
            self.conta()[2]
        with dia(90):
            self.roda('arrumar')
            self.assertEqual(self.conta()[0], 0)
        self.confere(dict(a=prosa(1_500_000, 1), b=prosa(1_500_000, 2)))
        with dia(90):
            self.poe(c=b'guardar arruma sozinho uma vez por semana')
            self.roda('guardar', self.o)
            q = sqlite3.connect(self.b)
            self.assertEqual(
                q.execute("select valor from meta where chave='arrumado'").fetchone()[0], h + 90
            )
            q.close()

    def test_apertado(self):
        c = dict(a=prosa(60_000, 1), vazio=b'', b=bytes(range(256)) * 20, c='🐘 ação'.encode())
        self.poe(**c)
        self.roda('guardar', self.o)
        self.roda('esfriar', '--apertado')
        self.assertGreater(self.um('select count(*) from lote where metodo=4'), 0)
        self.confere(c)
        self.assertIn('D', self.roda('buscar', 'ação'))

    def test_aritmetico(self):
        import apertado

        r = random.Random(1)
        for x in (
            b'',
            b'a',
            b'\xff' * 3000,
            b'\0' * 3000,
            r.randbytes(3000),
            b'ab' * 2000,
            prosa(20000, 1),
        ):
            self.assertEqual(apertado.abre(apertado.compacta(x), len(x)), x)
        self.assertEqual(
            __import__('hashlib').sha256(apertado.compacta(texto(5000, 2))).hexdigest()[:16],
            'cc4f2d3595228cfc',
            'o formato do modo apertado mudou: bancos antigos nao abririam',
        )

    def test_foto_fica_sem_compactar(self):
        r = random.Random(4)
        c = dict(a=prosa(300_000, 1), foto=r.randbytes(400_000), b=prosa(300_000, 2))
        self.poe(**c)
        self.roda('guardar', self.o)
        q = sqlite3.connect(self.b)
        self.assertGreater(
            q.execute('select count(*) from bloco where metodo=10 and texto=0').fetchone()[0], 0
        )
        self.assertEqual(
            q.execute('select count(*) from bloco where metodo=10 and texto=1').fetchone()[0], 0
        )
        q.close()
        self.roda('esfriar')
        self.confere(c)
        self.assertIn('ja vem apertados', self.roda('temperatura'))

    def test_som_e_programa(self):
        import math, struct

        som = b''.join(
            struct.pack('<hh', int(9000 * math.sin(i / 40)), int(7000 * math.sin(i / 55)))
            for i in range(90_000)
        )
        c = dict(som=som, prog=le(sys.executable)[:600_000], t=prosa(200_000, 1))
        self.poe(**c)
        self.roda('guardar', self.o)
        self.roda('esfriar')
        q = sqlite3.connect(self.b)
        self.assertEqual(q.execute('select count(*) from lote').fetchone()[0], 1)
        self.assertTrue({m for (m,) in q.execute('select metodo from lote')} & {6, 7})
        q.close()
        self.confere(c)
        self.roda('esquentar')
        self.confere(c)

    def test_percebe_lote_estragado(self):
        self.monta()
        self.roda('esfriar')
        q = sqlite3.connect(self.b)
        z = q.execute('select z from lote').fetchone()[0]
        x = bytearray(z)
        x[len(x) // 2] ^= 1
        q.execute('update lote set z=?', (bytes(x),))
        q.commit()
        q.close()
        self.assertIn('PROBLEMA', self.roda('conferir', codigo=1))

    def test_lote_ruim_nao_solta_o_quente(self):
        from unittest import mock

        self.monta()
        q = self.conta()
        f = banco.lzma.compress

        def ruim(x, *a, **k):
            z = f(x, *a, **k)
            return f(x[:-1] + b'?', *a, **k) if len(x) > 100_000 else z

        with mock.patch.object(banco.lzma, 'compress', ruim):
            self.assertIn('texto quente foi mantido', self.falha('esfriar'))
        self.assertEqual(self.conta()[:2], q[:2])
        b = banco.Banco(self.b)
        [
            self.assertEqual(b.original(i), self.c[n])
            for i, n in b.c.execute('select id,nome from doc').fetchall()
        ]
        b.fecha()


class Galhos(Base):
    def test_galhos(self):
        h = os.path.join(self.p, 'hist')
        os.mkdir(h)
        escreve(
            os.path.join(h, 'rep.txt'), 'A República veio em 1889, depois do Império.\n'.encode()
        )
        self.poe(a='A república romana é outra coisa.\n'.encode(), b=b'maca\n')
        self.roda('guardar', '--galho', 'História do Brasil', h)
        self.roda('guardar', self.o)
        s = self.roda('buscar', 'republica')
        self.assertIn('= [História do Brasil] rep.txt', s)
        self.assertIn('romana', s)
        s = self.roda('buscar', 'republica', '--galho', 'historia do brasil')
        self.assertIn('1889', s)
        self.assertNotIn('romana', s)
        self.roda('buscar', 'maca', '--galho', 'História do Brasil', codigo=1)
        self.roda('buscar', 'x', '--galho', 'nada', codigo=2)
        self.assertIn('História do Brasil: 1 documentos', self.roda('galhos'))
        self.roda('galho', 'mover', 'D2', 'Roma')
        s = self.roda('buscar', 'republica', '--galho', 'Roma')
        self.assertIn('romana', s)
        self.assertNotIn('1889', s)
        self.roda('conferir')
        self.roda('galho', 'renomear', 'Roma', 'historia DO brasil', codigo=2)
        self.roda('galho', 'renomear', 'Roma', 'Roma Antiga')
        (self.roda('esfriar'), self.roda('compactar'))
        self.assertIn('romana', self.roda('buscar', 'republica', '--galho', 'Roma Antiga'))
        escreve(os.path.join(h, 'rep.txt'), b'A Republica e Dom Pedro.\n')
        self.roda('guardar', h)
        self.assertIn(
            'Dom Pedro', self.roda('buscar', 'republica', '--galho', 'História do Brasil')
        )
        self.assertIn(
            '1 documentos passaram',
            self.roda('guardar', '--galho', 'Frutas', os.path.join(self.o, 'b')),
        )
        self.assertIn('maca', self.roda('buscar', 'maca', '--galho', 'Frutas'))
        self.roda('conferir')

    def test_repetido_em_dois_galhos(self):
        t = texto(40_000, 1) + b'unica\n'
        self.poe(a=t)
        self.roda('guardar', '--galho', 'Um', self.o)
        os.rename(os.path.join(self.o, 'a'), os.path.join(self.o, 'b'))
        self.roda('guardar', '--galho', 'Dois', self.o)
        self.assertIn('D1:', self.roda('buscar', 'unica', '--galho', 'Um'))
        self.assertIn('D2:', self.roda('buscar', 'unica', '--galho', 'Dois'))
        self.roda('compactar')
        self.confere(dict(a=t, b=t))
        self.assertIn('D2:', self.roda('buscar', 'unica', '--galho', 'Dois'))

    def test_crescem_intercalados(self):
        c = {}
        for i in range(16):
            n = f'f{i:02}'
            c[n] = texto(30_000, i) + f'marca{i}x\n'.encode()
            self.poe(**{n: c[n]})
            self.roda('guardar', '--galho', f'G{i % 2}', os.path.join(self.o, n))
        self.confere(c)
        q = sqlite3.connect(self.b)
        self.assertLessEqual(q.execute('select count(*) from bloco').fetchone()[0], 6)
        q.close()
        [
            self.assertIn(f'D{i + 1}:', self.roda('buscar', f'marca{i}x', '--galho', f'G{i % 2}'))
            for i in range(16)
        ]

    def test_dicionario_proprio_e_versoes(self):
        random.Random(1)
        c = dict(a=texto(1_300_000, 1), b=texto(1_300_000, 2))
        self.poe(**c)
        for n in c:
            self.roda('guardar', '--galho', n, os.path.join(self.o, n))
        from unittest import mock

        f = banco.treina
        with mock.patch.object(banco, 'treina', lambda am: b'\n'.join(f(am).split(b'\n')[:800])):
            self.roda('compactar')
        s = self.roda('galhos')
        self.assertIn('proprio', s)
        q = sqlite3.connect(self.b)
        self.assertGreater(q.execute('select count(*) from dic').fetchone()[0], 1)
        d = q.execute('select min(id) from dic where id in(select dic from bloco)').fetchone()[0]
        self.confere(c)
        self.poe(c=texto(20_000, 3))
        self.roda('guardar', '--galho', 'a', os.path.join(self.o, 'c'))
        self.confere(c | {'c': texto(20_000, 3)})
        q.execute('delete from dic where id=?', (d,))
        q.commit()
        q.close()
        self.assertIn('falta um dicionario', self.roda('conferir', codigo=1))
        self.assertIn('dicionário', self.falha('abrir', 'D1') + self.falha('abrir', 'D2'))


class Etiquetas(Base):
    def test_etiquetas(self):
        p = lambda x: 'palavra ' * 40 + x + '\n'
        self.poe(a=('# Um\n' + p('nasceu em 1822') + '# Dois\n## Filho\n' + p('fim')).encode())
        self.roda('guardar', self.o)
        s = self.roda('etiquetas', 'faltam')
        self.assertIn('D1:1-2 Um', s)
        self.assertIn('D1:3-5 Dois / Filho', s)
        self.assertIn('2 partes', s)
        s = self.roda('etiquetas', 'proxima')
        self.assertIn('REGRA DAS ETIQUETAS', s)
        self.assertIn('nasceu em 1822', s)
        self.assertNotIn('Filho', s)
        self.roda('resumir', '--titulo', 't', '--resumo', 'r', '--aponta', 'D1', codigo=2)
        self.assertIn(
            'nao estao no trecho apontado: 1922',
            self.roda(
                'resumir',
                '--titulo',
                'Nascimento',
                '--resumo',
                'Nasceu em 1922',
                '--aponta',
                'D1:1-2',
            ),
        )
        self.assertNotIn(
            'ATENCAO',
            self.roda(
                'resumir',
                '--titulo',
                'Nascimento',
                '--resumo',
                'Nasceu em 1822',
                '--aponta',
                'D1:1-2',
                '--troca',
                'N1',
            ),
        )
        self.roda('resumir', '--titulo', 'Filho', '--resumo', 'Fim', '--aponta', 'D1:3-5')
        self.assertIn('Nao falta', self.roda('etiquetas', 'proxima'))
        self.assertIn('N1 Nascimento', self.roda('buscar', 'nascimento'))
        self.poe(
            a=(
                'novo comeco\n# Um\n' + p('nasceu em 1822') + '# Dois\n## Filho\n' + p('MUDOU')
            ).encode()
        )
        self.assertIn('1 etiquetas precisam', self.roda('guardar', self.o))
        self.assertIn('D2:2-3', self.roda('mapa', 'N1'))
        s = self.roda('etiquetas', 'refazer')
        self.assertIn('N2 Filho', s)
        self.assertNotIn('N1', s)
        self.assertIn('Filho', self.roda('etiquetas', 'faltam', 'D2'))
        self.roda('conferir')

    def test_pular_e_ligar(self):
        p = 'palavra ' * 40 + '\n'
        self.poe(
            a=('# Um\n' + p + '# Dois\n' + p + '# Tres\n' + p + '# Referencias\n' + p).encode()
        )
        self.roda('guardar', self.o)
        self.roda('etiquetas', 'pular', 'D1:7-7', codigo=2)
        self.roda('etiquetas', 'pular', codigo=2)
        self.roda('etiquetas', 'pular', 'D1:7-8')
        self.assertIn('3 partes', self.roda('etiquetas', 'faltam'))
        g = lambda t, l, *x, **k: self.roda(
            'resumir', '--titulo', t, '--resumo', 'r', '--aponta', l, *x, **k
        )
        g('Um', 'D1:1-2')
        g('Dois', 'D1:3-4')
        g('Tres', 'D1:5-6', '--liga', 'N1', '--como', 'causa', '--liga', 'N2', '--como', 'completa')
        g('x', 'D1:5-6', '--liga', 'N1', '--como', 'a', '--como', 'b', codigo=2)
        s = self.roda('mapa')
        self.assertIn('-> N3 Tres (causa)', s)
        self.assertIn('-> N3 Tres (completa)', s)
        (self.roda('esfriar'), self.roda('compactar'))
        self.assertIn('Nao falta', self.roda('etiquetas', 'proxima'))
        self.roda('conferir')

    def test_pedaco_que_faltou(self):
        p = 'palavra ' * 50 + '\n'
        self.poe(a=('# Um\n' + p * 6).encode())
        self.roda('guardar', self.o)
        self.roda('resumir', '--titulo', 't', '--resumo', 'r', '--aponta', 'D1:1-3')
        self.assertIn('D1:4-7 Um (o que faltou)', self.roda('etiquetas', 'faltam'))
        s = self.roda('etiquetas', 'proxima')
        self.assertIn('4| palavra', s)
        self.assertNotIn('3| palavra', s)
        self.roda('etiquetas', 'pular', 'D1:4-7')
        self.assertIn('0 partes', self.roda('etiquetas', 'faltam'))

    def test_partes_cobrem_tudo(self):
        for t in (
            b'',
            b'x',
            b'\n\n',
            texto(60_000, 1),
            b'# a\n# b\n# c\n',
            ('intro\n' * 60 + '# A\n' + 'linha de texto comum aqui\n' * 900).encode(),
            b'x' * 30_000,
        ):
            v = [i for a, z, _ in banco.partes(t) for i in range(a, z + 1)]
            self.assertEqual(v, sorted(set(v)))
            L = t.split(b'\n')
            self.assertTrue(all(not L[i].strip() for i in range(len(L)) if i + 1 not in v), t[:30])


class Apagar(Base):
    def numeros(self):
        """O numero de cada documento. Fecha o banco: aberto, o limpar nao consegue trocar o arquivo."""
        with contextlib.closing(sqlite3.connect(self.b)) as c:
            return {nome: f'D{i}' for i, nome in c.execute('select id,nome from doc')}

    def test_dois_passos(self):
        fica = texto(300_000, 1) + b'fica aqui\n'
        seg = texto(60_000, 2) + 'segredinho do José\n'.encode() * 9
        self.poe(a=fica, s=seg, igual=fica[:200_000])
        self.roda('guardar', self.o)
        D = self.numeros()
        self.roda('resumir', '--titulo', 'segredinho', '--resumo', 'r', '--aponta', D['s'] + ':1-2')
        self.roda(
            'resumir',
            '--titulo',
            'outro',
            '--resumo',
            'r',
            '--aponta',
            D['a'] + ':1-2',
            '--liga',
            'N1',
        )
        self.roda('encurtar', D['s'], '--de', self.arq('@1-2 segredinho'))
        self.assertIn(D['s'] + ':', self.roda('buscar', 'segredinho'))
        self.roda('limpar')
        self.assertIn(D['s'], self.roda('listar'))
        self.assertIn('ainda esta no disco', self.roda('apagar', D['s']))
        self.assertNotIn(D['s'] + ':', self.roda('buscar', 'segredinho', codigo=1))
        self.assertNotIn(D['s'] + ' ', self.roda('listar'))
        self.assertIn(D['s'], self.roda('listar', '--apagados'))
        self.assertNotIn('segredinho', self.roda('mapa'))
        self.roda('abrir', D['s'])
        self.assertEqual(self.saida, seg)
        self.roda('conferir')
        (self.roda('esfriar'), self.roda('compactar'))
        self.assertIn(D['s'], self.roda('listar', '--apagados'))
        self.roda('recuperar', D['s'])
        self.assertIn(D['s'] + ':', self.roda('buscar', 'segredinho'))
        self.roda('apagar', D['s'])
        self.assertIn('1 novos', self.roda('guardar', os.path.join(self.o, 's')))
        self.roda('apagar', D['s'])
        self.assertIn('1 documento(s) tirados', self.roda('limpar'))
        self.confere(dict(a=fica, igual=fica[:200_000]))
        self.roda('abrir', D['s'], codigo=2)
        b = banco.Banco(self.b)
        self.addCleanup(b.fecha)
        self.assertEqual(b.onde('segredinho'), set())
        tudo = b''.join(
            b.bloco(i)[0] for (i,) in b.c.execute('select id from bloco').fetchall()
        ) + b''.join(
            banco.desempacota(x) for r in b.c.execute('select palavras from dic') for x in r
        )
        self.assertNotIn(b'segredinho', tudo)
        self.assertNotIn(b'segredinho', le(self.b))
        self.assertEqual(b.c.execute('select count(*) from no').fetchone()[0], 1)
        self.assertEqual(
            b.c.execute('select count(*) from curta').fetchone()[0]
            + b.c.execute('select count(*) from liga').fetchone()[0],
            0,
        )

    def test_substituir_e_desligar(self):
        self.poe(
            a='A taxa do frete é 10 reais.\n'.encode(),
            b='A taxa do frete agora: 25 reais.\n'.encode(),
        )
        self.roda('guardar', self.o)
        self.roda('substituir', 'D1', 'D2')
        s = self.roda('buscar', 'taxa', 'frete')
        self.assertLess(s.index('D2:'), s.index('D1:'))
        self.assertIn('substituido por D2', s)
        self.roda('substituir', 'D2', 'D1', codigo=2)
        self.roda('substituir', 'D1', 'D1', codigo=2)
        for n in '12':
            self.roda('resumir', '--titulo', 't' + n, '--resumo', 'r', '--aponta', f'D{n}:1')
        self.roda('ligar', 'N1', 'N2')
        self.roda('desligar', 'N2', 'N1', codigo=2)
        self.roda('desligar', 'N1', 'N2')
        self.assertNotIn('->', self.roda('mapa'))
        self.roda('apagar', 'N1')
        self.assertNotIn('N1', self.roda('mapa'))
        self.roda('apagar', 'D2')
        self.roda('limpar')
        self.assertNotIn('substituido', self.roda('listar'))
        self.roda('conferir')


class Procurar(Base):
    def test_ordem(self):
        self.poe(
            a=(
                'nada aqui sobre isso. ' * 60 + '\nO forno murcha o bolo quando abre cedo.\n'
            ).encode(),
            b=('bolo ' * 50 + '\n').encode(),
            c='# Vendas\nComo vender mais rápido\n'.encode(),
        )
        self.roda('guardar', self.o)
        s = self.roda('buscar', '--qualquer', 'por que o bolo murcha no forno')
        self.assertTrue(s.startswith('D1 = a'), s)
        self.assertIn('D3:', self.roda('buscar', '--qualquer', 'vendemos rapidamente'))
        self.assertIn('D3 = c', self.roda('buscar', '--qualquer', 'vendemos rapidamente'))
        self.roda('buscar', '--frase', 'forno murcha')
        self.assertTrue(self.saida.startswith(b'D1 = a'))
        self.assertIn(b'forno murcha', self.saida)
        self.assertIn('Parecidos', self.roda('buscar', '--frase', 'murcha forno'))
        self.assertIn('Nenhum', self.roda('buscar', '--todas', 'forno', 'rápido', codigo=1))
        self.assertIn(
            'ATENCAO',
            self.roda('buscar', '--qualquer', 'bolo zebra girafa rinoceronte hipopotamo jacare'),
        )
        self.assertLess(len(self.roda('buscar', 'forno')), 700)
        self.roda('resumir', '--titulo', 'Receita queimada', '--resumo', 'x', '--aponta', 'D1:2')
        s = self.roda('buscar', '--qualquer', 'queimada')
        self.assertIn('D1:2-2', s)
        self.assertIn('N1 Receita', s)
        self.assertIn('N1 Receita', self.roda('buscar', 'queimada'))
        self.roda('apagar', 'D1')
        self.assertNotIn('D1:', self.roda('buscar', '--qualquer', 'bolo forno queimada'))


class Curta(Base):
    def test_curta(self):
        o = 'Leva 1.150 gramas.\nEspere 0,30 bar e 25 minutos.\n'.encode()
        self.poe(a=o)
        self.roda('guardar', self.o)
        self.roda('curta', 'D1', codigo=2)
        self.assertNotIn(
            'ATENCAO',
            self.roda(
                'encurtar', 'D1', '--de', self.arq('@1-2 X\n1150 g; esperar 0.3 bar, 25 min\n')
            ),
        )
        s = self.roda('curta', 'D1')
        self.assertIn('ORIGINAL: D1', s)
        self.assertIn('CURTA v2', s)
        self.assertNotIn('CURTA v2', self.roda('curta', 'D1', '--sem-legenda'))
        s = self.roda(
            'encurtar', 'D1', '--lingua', 'en', '--de', self.arq('@1-2 X\n1150 g; wait 52 min\n')
        )
        self.assertIn('nao aparecem na curta: 25, 0.3', s)
        self.assertIn('nao aparecem no original: 52', s)
        self.assertIn('52', self.roda('curta', 'D1', '--lingua', 'en'))
        self.assertIn('ATENCAO', self.saida.decode())
        for ruim in ('sem ponteiro', '@1-9 x', '@2-1 x'):
            self.roda('encurtar', 'D1', '--de', self.arq(ruim), codigo=2)
        self.assertIn('esperar 0.3', self.roda('curta', 'D1'))
        self.roda('conferir')
        self.roda('compactar')
        self.confere(dict(a=o))
        self.assertIn('esperar 0.3 bar', self.roda('curta', 'D1', '--lingua', 'pt'))
        self.roda('curta')
        self.poe(a=b'novo\n')
        self.roda('guardar', self.o)
        self.assertIn('versao antiga', self.roda('curta', 'D1'))


class CodigosNoBanco(Base):
    def test_tudo(self):
        self.roda('codigo', 'criar', '1', 'José Cardoso')
        self.roda('codigo', 'criar', '2', 'banana')
        self.roda('codigo', 'criar', '1', 'x y', codigo=2)
        self.roda('codigo', 'criar', '9', 'Banana', codigo=2)
        dig = '1 gosta de 2. Nota \\1.\r\n'.encode()
        cheio = 'José Cardoso gosta de banana. Nota 1.\r\n'.encode()
        self.poe(a=dig, bin=b'\0\xff', lat='ação 1'.encode('latin-1'))
        self.roda('guardar', '--com-codigos', self.o)
        self.roda('abrir', 'D1')
        self.assertEqual(self.saida, cheio)
        self.roda('abrir', 'D1', '--como-entrou')
        self.assertEqual(self.saida, dig)
        self.assertIn('D1:1', self.roda('buscar', 'banana'))
        self.assertIn('D1:1', self.roda('buscar', 'BANANA', '--com-codigos'))
        s = self.roda('buscar', '2', '--com-codigos')
        self.assertIn('1 gosta de 2', s)
        self.assertIn('2 = banana', s)
        self.assertIn('3 ja estavam', self.roda('guardar', '--com-codigos', self.o))
        self.roda('codigo', 'trocar', '1', 'Maria')
        self.roda('codigo', 'remover', '2')
        self.roda('codigo', 'remover', '2', codigo=2)
        self.assertIn('3 ja estavam', self.roda('guardar', '--com-codigos', self.o))
        self.roda('abrir', 'D1')
        self.assertEqual(self.saida, cheio)
        self.roda('abrir', 'D1', '--como-entrou')
        self.assertEqual(self.saida, dig)
        self.assertIn(
            'José Cardoso gosta de banana. Nota \\1.', self.roda('abrir', 'D1', '--com-codigos')
        )
        self.assertIn('1 = José Cardoso', self.roda('codigo', 'listar', '--versao', '2'))
        self.assertNotIn('José', self.roda('codigo', 'listar'))
        self.roda('conferir')
        (self.roda('esfriar'), self.roda('compactar'))
        self.roda('abrir', 'D1', '--como-entrou')
        self.assertEqual(self.saida, dig)
        self.roda('conferir')
        f = self.arq('Maria viu 1 real')
        self.roda('traduzir', 'ida', f)
        self.assertEqual(self.saida.decode(), '1 viu \\1 real')
        g = self.arq(self.saida.decode())
        self.roda('traduzir', 'volta', g)
        self.assertEqual(self.saida.decode(), 'Maria viu 1 real')
        self.roda('traduzir', 'volta', self.arq('1'), '--versao', '2')
        self.assertEqual(self.saida.decode(), 'José Cardoso')

    def test_misturado(self):
        self.roda('codigo', 'criar', '2', 'banana')
        self.poe(a=b'2 e banana')
        self.roda('guardar', '--com-codigos', self.o)
        self.roda('abrir', 'D1')
        self.assertEqual(self.saida, b'banana e banana')
        self.roda('abrir', 'D1', '--como-entrou', codigo=2)
        self.roda('abrir', 'D2')
        self.assertEqual(self.saida, b'2 e banana')
        self.assertIn('0 novos', self.roda('guardar', '--com-codigos', self.o))
        self.roda('conferir')

    def test_painel(self):
        import json, threading, urllib.error, urllib.request, painel

        banco.Banco(self.b, True).fecha()
        s, url = painel.servidor(self.b)
        t = threading.Thread(target=s.serve_forever)
        t.start()
        base, ch = url.split('/?')

        def pede(u, b, **h):
            try:
                with urllib.request.urlopen(
                    urllib.request.Request(base + u, json.dumps(b).encode(), {'X-Chave': ch} | h)
                ) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, json.load(e)

        try:
            with urllib.request.urlopen(url) as r:
                self.assertIn('Meus códigos', r.read().decode())
            self.assertEqual(
                pede('/muda', dict(acao='criar', codigo='1', texto='José Cardoso'))[1]['codigos'],
                [['1', 'José Cardoso']],
            )
            self.assertEqual(
                pede('/previa', dict(texto='José Cardoso 1'))[1],
                dict(depois='1 \\1', antes=14, agora=4, volta=True),
            )
            self.assertEqual(pede('/muda', dict(acao='criar', codigo='1', texto='b c'))[0], 400)
            self.assertEqual(pede('/muda', dict(acao='criar', codigo=[1], texto=3))[0], 400)
            self.assertEqual(pede('/lista', {}, **{'X-Chave': 'errada'})[0], 403)
            self.assertEqual(pede('/lista', {}, Host='site.ruim')[0], 403)
            self.assertEqual(pede('/muda', dict(acao='remover', codigo='1'))[1]['codigos'], [])
        finally:
            s.shutdown()
            t.join()
            s.server_close()


if __name__ == '__main__':
    unittest.main()
