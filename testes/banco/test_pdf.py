"""Testes de PDF: texto, paginas, figuras e PDF ruim. Os PDFs sao feitos aqui mesmo.
Rodar: py -3.14 -X utf8 -m unittest test_pdf"""

import hashlib, os, re, shutil, subprocess, sys, time, unittest, zlib
from unittest import mock
import banco, pdfs
from test_banco import AQUI, le
from test_consertos import C, par


def faz_pdf(pags, imagens=(), extra=b'', molde=None):
    """pags: lista de listas de (x, y, texto) ou bytes crus de comandos. imagens: (largura, altura, bytes rgb, paginas, tamanho na folha)"""
    o = []
    novo = lambda b: o.append(b) or len(o)
    esc = lambda t: (
        t.encode('cp1252').replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)')
    )
    novo(b'')
    novo(b'')
    f = novo(
        b'<</Type/Font/Subtype/Type1/BaseFont/Courier/Encoding/WinAnsiEncoding/FirstChar 32/LastChar 255/Widths['
        + b'600 ' * 224
        + b']>>'
    )
    gm = novo(
        b'<</Type/Font/Subtype/Type1/BaseFont/ABCDEF+CMMI10/Encoding/WinAnsiEncoding/FirstChar 32/LastChar 255/Widths['
        + b'600 ' * 224
        + b']>>'
    )
    im = []
    for w, h, d, ps, t in imagens:
        z = zlib.compress(d)
        im.append(
            (
                novo(
                    b'<</Type/XObject/Subtype/Image/Width %d/Height %d/ColorSpace/DeviceRGB/BitsPerComponent 8/Filter/FlateDecode/Length %d>>stream\n'
                    % (w, h, len(z))
                    + z
                    + b'\nendstream'
                ),
                ps,
                t,
            )
        )
    mo = (
        novo(
            b'<</Type/XObject/Subtype/Form/BBox[0 0 600 800]/Resources<</Font<</F %d 0 R>>>>/Length %d>>stream\n'
            % (f, len(molde))
            + molde
            + b'\nendstream'
        )
        if molde
        else 0
    )
    kids = []
    for n, p in enumerate(pags, 1):
        c = (
            p
            if isinstance(p, bytes)
            else b''.join(
                b'BT /F 10 Tf 1 0 0 1 %d %d Tm (%s) Tj ET\n' % (x, y, esc(t)) for x, y, t in p
            )
        )
        xs = b'/M %d 0 R' % mo if mo else b''
        c = b'/M Do\n' + c if mo else c
        for k, (i, ps, t) in enumerate(im):
            if n in ps:
                c += b'q %d 0 0 %d 50 50 cm /I%d Do Q\n' % (t, t, k)
                xs += b'/I%d %d 0 R' % (k, i)
        s = novo(b'<</Length %d>>stream\n' % len(c) + c + b'\nendstream')
        kids.append(
            novo(
                b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]/Contents %d 0 R/Resources<</Font<</F %d 0 R/G %d 0 R>>/XObject<<%s>>>>>>'
                % (s, f, gm, xs)
            )
        )
    o[0] = b'<</Type/Catalog/Pages 2 0 R>>'
    o[1] = b'<</Type/Pages/Count %d/Kids[%s]>>' % (
        len(kids),
        b' '.join(b'%d 0 R' % k for k in kids),
    )
    r = b'%PDF-1.4\n'
    pos = []
    for i, b in enumerate(o, 1):
        pos.append(len(r))
        r += b'%d 0 obj' % i + b + b'endobj\n'
    x = len(r)
    return (
        r
        + b'xref\n0 %d\n0000000000 65535 f \n' % (len(o) + 1)
        + b''.join(b'%010d 00000 n \n' % p for p in pos)
        + b'trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF' % (len(o) + 1, x)
        + extra
    )


def folha(p, linhas, cab='', pe=''):
    return (
        ([(50, 780, cab)] if cab else [])
        + [(50, 760 - 12 * i, l) for i, l in enumerate(linhas)]
        + ([(300, 20, pe)] if pe else [])
    )


def livro(n=8, **k):
    return [
        folha(
            p,
            [f'A promoção número{p} começa.'] + par(20, p).split('\n')[:20],
            **{a: v.format(p=p, q=p + 30) for a, v in k.items()},
        )
        for p in range(1, n + 1)
    ]


def cores(n, w=200, h=200):
    return bytes((i * n + j) % 256 for i in range(w * h) for j in range(3))


class Texto(C):
    def test_guarda_so_o_texto_e_a_pagina(self):
        d = faz_pdf(livro(pe='{q}'))
        self.poe(**{'l.pdf': d})
        p = os.path.join(self.o, 'l.pdf')
        antes = os.stat(p)
        s = self.g()
        self.assertIn('guardei so o texto', s)
        self.assertIn('nao foi tocado', s)
        self.assertEqual((le(p), os.stat(p).st_mtime_ns), (d, antes.st_mtime_ns))
        for n in (1, 5, 8):
            self.assertIn(f'(pag. {n + 30} (folha {n} do PDF))', self.roda('buscar', f'número{n}'))
        self.assertIn('promoção', self.roda('abrir', 'D1'))
        self.assertIn('PDF de 8 folhas', self.roda('listar'))
        self.assertIn('nao a aparencia', self.roda('conferir'))
        b = self.abre()
        x = b.c.execute('select sha,tam,paginas,data from pdf').fetchone()
        self.assertEqual(x, (hashlib.sha256(d).digest(), len(d), 8, int(antes.st_mtime)))
        self.assertIn('0 novos, 0 versoes novas, 1 ja', self.g())
        self.roda('compactar')
        self.roda('conferir')
        self.assertIn('(pag. 35 (folha 5 do PDF))', self.roda('buscar', 'número5'))

    def test_sem_numero_impresso_vale_a_folha(self):
        self.poe(**{'l.pdf': faz_pdf(livro())})
        self.g()
        self.assertIn('(pag. 5)', self.roda('buscar', 'número5'))

    def test_numero_de_questao_nao_e_pagina_e_nao_some(self):
        k = iter(range(1, 99))
        P = [
            folha(
                p,
                [
                    x
                    for _ in range(1 + p % 3)
                    for x in (str(next(k)), f'Pergunta da folha{p}', *par(4, p).split('\n')[:4])
                ],
            )
            for p in range(1, 9)
        ]
        self.poe(**{'q.pdf': faz_pdf(P)})
        self.g()
        self.assertIn('(pag. 6)', self.roda('buscar', 'folha6'))
        L = self.roda('abrir', 'D1').split('\n')
        self.assertEqual([x for x in L if x.isdigit()], [str(i) for i in range(1, next(k))])

    def test_cabecalho_repetido_fica_uma_vez_e_avisa(self):
        self.poe(**{'l.pdf': faz_pdf(livro(cab='Revista Zebra 2024'))})
        s = self.g()
        self.assertIn('Revista Zebra', s)
        self.assertEqual(self.roda('abrir', 'D1').count('Zebra'), 1)
        self.assertIn('(pag. 5', self.roda('buscar', 'número5'))

    def test_cabecalho_com_numero_da_pagina(self):
        self.poe(**{'l.pdf': faz_pdf(livro(cab='Revista Zebra pagina {q}'))})
        self.g()
        self.assertEqual(self.roda('abrir', 'D1').count('Zebra'), 8)
        self.assertIn('(pag. 35 (folha 5 do PDF))', self.roda('buscar', 'número5'))

    def test_frase_que_passa_de_uma_folha_para_outra(self):
        P = [
            folha(p, par(20, p).split('\n')[:20] + [f'inicio{p} da frase'], pe=str(p))
            for p in range(1, 9)
        ]
        for p in range(1, 8):
            P[p].insert(0, (50, 775, f'continua{p} aqui'))
        self.poe(**{'l.pdf': faz_pdf(P)})
        self.g()
        for p in (1, 4, 7):
            self.assertIn(
                'D1:', self.roda('buscar', '--frase', '--todas', f'inicio{p} da frase continua{p}')
            )

    def test_espaco_entre_letras_nao_corta_palavra(self):
        c = b'BT /F 1 Tf 10 0 0 10 50 700 Tm 0.05 Tc 0.3 Tw [(uns bra)-20(vos e lon)-30(gos esgrouvi)] TJ 21.3 0 TD (ados) Tj 5 0 TD (fim) Tj ET'
        25 * 0.6 + 25 * 0.05 + 4 * 0.3 + 0.05
        c = c.replace(
            b'21.3', b'%.3f' % (len('uns bravos e longos esgrouvi') * 0.65 + 4 * 0.3 + 0.05)
        )
        self.poe(**{'a.pdf': faz_pdf([c])})
        self.g()
        self.assertIn('uns bravos e longos esgrouviados fim', self.roda('abrir', 'D1'))

    def test_molde_na_folha_nao_gruda_as_palavras(self):
        """Manual de verdade: cabecalho num molde, cada palavra posta no lugar, com recuo entre as letras. O pypdf puro gruda tudo."""
        ps = 'texto de verdade com palavras compridas grudadas'.split()
        x = 50
        c = b''
        for p in ps:
            c += (
                b'BT /F 10 Tf 1 0 0 1 %.2f 600 Tm [' % x
                + b''.join(b'(%s)60' % l.encode() for l in p)
                + b'] TJ ET\n'
            )
            x += len(p) * 5.4 + 2.6
        self.poe(**{'m.pdf': faz_pdf([c], molde=b'BT /F 10 Tf 50 780 Td (cabeca) Tj ET')})
        self.g()
        self.assertIn(' '.join(ps), self.roda('abrir', 'D1'))

    def test_acento_solto_e_letra_grudada(self):
        self.assertEqual(
            pdfs.arruma('informa¸c˜ao, ´e, voc^e' + ' ¸c˜ao' * 4 + ' o\ufb01cial pa\xad\nlavra'),
            'informação, é, voc^e' + ' ção' * 4 + ' oficial pa-\nlavra',
        )
        self.assertEqual(pdfs.arruma('5 ˜ 6'), '5 ˜ 6')

    def test_duas_colunas(self):
        P = [
            [(50, 760 - 12 * i, f'esquerda{i} a') for i in range(20)]
            + [(320, 760 - 12 * i, f'direita{i} b') for i in range(20)]
        ]
        self.poe(**{'c.pdf': faz_pdf(P)})
        self.g()
        t = self.roda('abrir', 'D1')
        self.assertLess(t.index('esquerda19'), t.index('direita0'))

    def test_versao_nova(self):
        self.poe(**{'l.pdf': faz_pdf(livro())})
        self.g()
        self.poe(**{'l.pdf': faz_pdf(livro(9))})
        self.assertIn('1 versoes novas', self.g())
        self.assertIn('versao antiga', self.roda('listar'))
        self.roda('conferir')
        self.poe(**{'l.pdf': faz_pdf(livro(9), extra=b'\n%nada')})
        self.assertIn('1 ja estavam', self.g())
        self.assertEqual(
            self.um('select tam from pdf where doc=2'), len(le(os.path.join(self.o, 'l.pdf')))
        )
        self.roda('apagar', 'D2')
        self.g()
        self.roda('limpar', codigo=0)
        self.assertEqual(len(self.docs()), 2)

    def test_com_original(self):
        d = faz_pdf(livro())
        self.poe(**{'l.pdf': d})
        self.g('--com-original')
        i = next(i for i, n, _ in self.docs() if 'original' in n)
        self.roda('abrir', f'D{i}')
        self.assertEqual(self.saida, d)
        os.remove(os.path.join(self.o, 'l.pdf'))
        b = self.abre()
        self.assertEqual(b.pdf_original(1), d)

    def test_com_codigos(self):
        self.roda('codigo', 'criar', '1', 'José Cardoso')
        self.poe(**{'l.pdf': faz_pdf([folha(1, ['tem 1 bolo na mesa hoje'] * 5)])})
        self.g('--com-codigos')
        self.assertIn('tem 1 bolo', self.roda('abrir', 'D1'))

    def test_o_que_vem_junto_e_so_a_peca_nossa(self):
        self.assertTrue(os.path.exists(os.path.join(AQUI, 'pecas', 'pypdf', 'LICENSE')))
        p = subprocess.run(
            [
                sys.executable,
                '-I',
                '-S',
                '-c',
                f'import sys;sys.path.insert(0,{os.path.join(AQUI, "pecas")!r});import pypdf;print(pypdf.__version__,pypdf.__file__)',
            ],
            capture_output=True,
            text=True,
        )
        self.assertIn('7.2.0', p.stdout)
        self.assertIn('pecas', p.stdout)
        import base64, csv

        for a, h, _ in csv.reader(
            open(os.path.join(AQUI, 'pecas', 'pypdf', 'RECORD-original.txt'), encoding='utf-8')
        ):
            if h and a.startswith('pypdf/'):
                self.assertEqual(
                    h,
                    'sha256='
                    + base64.urlsafe_b64encode(
                        hashlib.sha256(le(os.path.join(AQUI, 'pecas', a))).digest()
                    )
                    .rstrip(b'=')
                    .decode(),
                    a,
                )


class Ruim(C):
    def com_bom(self, d, diz, **k):
        self.poe(**{'bom.txt': b'texto bom aqui\n', 'ruim.pdf': d, 'z.pdf': faz_pdf(livro(2))})
        s = self.roda('guardar', self.o, codigo=1)
        self.assertRegex(s, 'NAO GUARDADO: ruim.pdf.*' + diz)
        self.assertEqual({n for _, n, _ in self.docs()}, {'bom.txt', 'z.pdf'})
        self.roda('conferir')
        return s

    def test_foto_de_pagina(self):
        self.com_bom(faz_pdf([b''] * 3, [(200, 200, cores(3), (1, 2, 3), 500)]), 'foto de pagina')

    def test_algumas_folhas_sem_texto(self):
        P = livro(8)
        P[3] = []
        self.poe(**{'a.pdf': faz_pdf(P)})
        self.assertIn('1 de 8 folhas quase sem texto (podem ser foto ou capa): 4', self.g())

    def test_estragado(self):
        for d in (b'%PDF-1.4\nlixo', faz_pdf(livro())[:300], b'%PDF-1.7' + os.urandom(5000)):
            self.com_bom(d, 'PDF')
            shutil.rmtree(self.o)
            os.mkdir(self.o)
            os.remove(self.b)

    def test_senha(self):
        sys.path.insert(0, os.path.join(AQUI, 'pecas'))
        self.addCleanup(sys.path.pop, 0)
        import io, pypdf

        def com(s):
            w = pypdf.PdfWriter(clone_from=io.BytesIO(faz_pdf(livro())))
            w.encrypt(s, 'dono', algorithm='RC4-128')
            x = io.BytesIO()
            w.write(x)
            return x.getvalue()

        self.com_bom(com('abc'), 'tem senha')
        self.poe(**{'ruim.pdf': com('')})
        self.g()
        self.assertIn('ruim.pdf', self.roda('listar'))

    def test_bomba_de_memoria(self):
        z = zlib.compress(b'0 0 m ' * (1 << 28), 9) if False else None
        c = zlib.compressobj(9)
        z = b''.join(c.compress(b'(a) Tj ' * (1 << 20)) for _ in range(400)) + c.flush()
        d = faz_pdf([b'BT /F 10 Tf (oi) Tj ET'])
        a = re.search(rb'<</Length \d+>>stream\n.*?endstream', d, re.S)
        d = (
            d[: a.start()]
            + b'<</Filter/FlateDecode/Length %d>>stream\n' % len(z)
            + z
            + b'\nendstream'
            + d[a.end() :]
        )
        t = time.time()
        self.com_bom(d, '')
        self.assertLess(time.time() - t, 75)

    def test_limite_de_memoria_vale(self):
        p = subprocess.run(
            [
                sys.executable,
                '-I',
                '-S',
                '-c',
                f'import sys;sys.path.insert(0,{AQUI!r});import pdfs;pdfs.prende()\ntry:x=bytearray(1200<<20);print("passou")\nexcept MemoryError:print("barrou")',
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.stdout.strip(), 'barrou', p.stderr)

    def test_demora(self):
        with mock.patch.object(pdfs, 'TEMPO', (0.01, 0)):
            self.poe(**{'a.pdf': faz_pdf(livro())})
            self.assertIn('demorou demais', self.roda('guardar', self.o, codigo=1))

    def test_extensao_pdf_que_nao_e(self):
        self.poe(**{'a.pdf': b'so um texto comum\n'})
        self.g()
        self.assertIn('D1:', self.roda('buscar', 'comum'))


class Figuras(C):
    def monta(self):
        self.poe(
            **{
                'f.pdf': faz_pdf(
                    livro(8),
                    [
                        (200, 200, cores(3), (2,), 200),
                        (200, 200, cores(5), (3, 6), 200),
                        (200, 200, cores(7), tuple(range(1, 9)), 60),
                        (20, 20, cores(9, 20, 20), (4,), 20),
                    ],
                )
            }
        )
        return self.g()

    def test_vai_e_volta(self):
        self.assertIn('2 figuras ou formulas de PDF sem descricao', self.monta())
        s = s0 = self.roda('figuras', '--faltando')
        self.assertIn(' pag. 2 (', s)
        self.assertIn(' pag. 3, 6 (', s)
        self.assertIn('2 faltam', s)
        self.assertIn('1 minusculas e 1 que se repetem', s)
        p = os.path.join(self.p, 'fig')
        s = self.roda('figuras', 'D1', '--salvar', p)
        fs = os.listdir(p)
        self.assertIn('a folha 2 fala de: A promoção número2', s)
        self.assertEqual(len(fs), 2)
        self.assertTrue(all(le(os.path.join(p, f))[:4] == b'\x89PNG' for f in fs))
        a, z = [re.search(rf'(F\d+) pag. {k} ', s0)[1] for k in ('2', '3, 6')]
        self.roda(
            'figura', a, '--descrever', 'Gráfico de barras: 2019 com 12 vendas e 2020 com 30.'
        )
        self.roda('figura', z, '--enfeite')
        s = self.roda('buscar', 'grafico', 'vendas', '2020')
        self.assertIn(f'[FIGURA {a}, D1 pag. 2, descrita por IA] Gráfico de barras', s)
        self.assertNotIn('Gráfico de barras', self.roda('abrir', 'D1'))
        self.assertIn('0 faltam, 1 descritas, 1 enfeites', self.roda('figuras', '--faltando'))
        self.assertIn('Gráfico', self.roda('figura', a))
        self.roda('conferir')
        self.roda('compactar')
        self.assertIn('FIGURA', self.roda('buscar', 'barras'))
        self.roda('figura', 'F99', '--enfeite', codigo=2)
        self.roda('figura', a, '--descrever', '', codigo=2)
        self.poe(**{'f.pdf': faz_pdf(livro(9), [(200, 200, cores(3), (4,), 200)])})
        self.assertNotIn('sem descricao', self.g())
        s = self.roda('buscar', 'barras')
        self.assertIn('D2 pag. 4, descrita por IA', s)
        self.assertEqual(s.count('[FIGURA'), 1)
        self.roda('apagar', 'D2')
        self.roda('buscar', 'barras', codigo=1)
        self.roda('limpar')
        self.roda('conferir')
        self.assertEqual(
            self.um('select count(*) from figura') + self.um('select count(*) from pdf'), 0
        )

    @unittest.skipUnless(os.name == 'nt', 'so no Windows')
    def test_folha_inteira(self):
        self.monta()
        p = os.path.join(self.p, 'fig')
        self.roda('figuras', 'D1', '--pagina', '2', '--salvar', p)
        self.assertEqual(le(os.path.join(p, 'D1-pagina2.png'))[:4], b'\x89PNG')
        self.roda('figura', 'D1', '--pagina', '2', '--descrever', 'Tabela com girafas: 7')
        self.assertIn('D1 pag. 2, descrita por IA] Tabela', self.roda('buscar', 'girafas'))
        self.roda('figuras', 'D1', '--pagina', '99', codigo=2)
        self.roda('conferir')

    def test_banco_v10_com_figura_descrita(self):
        """Banco do formato 10, feito pelo programa de antes: o PDF, as paginas e a descricao da figura passam para o formato de hoje."""
        self.poe(
            **{
                'f.pdf': faz_pdf(
                    livro(8), [(200, 200, cores(3), (2,), 200), (200, 200, cores(5), (3, 6), 200)]
                )
            }
        )
        V = os.path.join(AQUI, 'antigos', 'v10', 'banco.py')

        def velho(*a):
            r = subprocess.run(
                [sys.executable, '-X', 'utf8', V, self.b, *a],
                capture_output=True,
                text=True,
                encoding='utf-8',
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout

        velho('guardar', self.o)
        a = re.search(r'(F\d+) pag. 2 ', velho('figuras', '--faltando'))[1]
        velho('figura', a, '--descrever', 'Mapa com girafas')
        self.assertEqual(banco.formato(self.b), 10)
        texto = velho('abrir', 'D1')
        self.roda('atualizar')
        self.assertEqual(banco.formato(self.b), banco.FORMATO)
        self.roda('conferir')
        self.assertEqual(self.roda('abrir', 'D1'), texto)
        self.assertIn('D1 pag. 2, descrita por IA] Mapa', self.roda('buscar', 'girafas'))
        self.assertIn('1 faltam', self.roda('figuras'))
        self.assertIn('(pag. 5)', self.roda('buscar', 'número5'))
        self.assertIn('1 ja estavam', self.g())

    def test_original_sumiu(self):
        self.monta()
        os.remove(os.path.join(self.o, 'f.pdf'))
        self.assertIn('mudou ou saiu do lugar', self.falha('figuras', 'D1', '--salvar', self.p))
        self.assertIn('número5', self.roda('buscar', 'número5'))


def tx(*ps):
    return b''.join(
        b'BT /%s %d Tf 1 0 0 1 %.1f %.1f Tm (%s) Tj ET\n'
        % (f.encode(), t, x, y, s.encode('cp1252').replace(b'(', b'\\(').replace(b')', b'\\)'))
        for f, t, x, y, s in ps
    )


BERNOULLI = [
    ('F', 10, 50, 700, 'A conta do fluido fica assim.'),
    ('G', 10, 200, 677, 'V'),
    ('F', 7, 206, 681, '2'),
    ('F', 10, 201, 663, '2'),
    ('F', 10, 214, 670, '+'),
    ('G', 10, 226, 677, 'P'),
    ('G', 10, 226, 663, 'r'),
    ('F', 10, 238, 670, '+'),
    ('G', 10, 250, 670, 'gh'),
    ('F', 10, 50, 640, 'Depois o texto segue normalmente aqui.'),
]


class Formulas(C):
    def monta(self, *ps):
        self.poe(**{'m.pdf': faz_pdf([tx(*p) for p in ps])})
        return self.g()

    def test_fracao_nao_entra_como_se_estivesse_certa(self):
        s = self.monta(BERNOULLI)
        self.assertIn('FORMULAS: m.pdf: 1 ', s)
        L = self.roda('abrir', 'D1').split('\n')
        m = next(l for l in L if 'formula' in l)
        self.assertRegex(m, r'\[formula 1, pag\. 1 do PDF, conferir: V22\+Pr\+gh\]')
        self.assertEqual(sum('V' in l for l in L), 1)
        self.assertIn('A conta do fluido fica assim.', L)
        self.assertIn('Depois o texto segue normalmente aqui.', L)
        self.assertIn('(formula 1: V22+Pr+gh) falta descrever', self.roda('figuras', '--faltando'))
        self.assertIn('conferir', self.roda('buscar', 'conta', 'fluido'))
        with mock.patch.object(
            sys,
            'stdin',
            __import__('io').TextIOWrapper(
                __import__('io').BytesIO(b'F1: $\\frac{V^2}{2} + \\frac{P}{\\rho} + gh$\n')
            ),
        ):
            self.roda('figura', '-')
        for q in (
            ('buscar', 'conta', 'fluido'),
            ('buscar', 'conta', 'fluido', '--qualquer'),
            ('abrir', 'D1:1-9', '--numerar'),
        ):
            s = self.roda(*q)
            self.assertIn('LaTeX feito por IA: $\\frac{V^2}{2} + \\frac{P}{\\rho} + gh$]', s)
            self.assertNotIn('conferir: V22', s)
        self.assertIn('conferir: V22', self.roda('abrir', 'D1'))
        self.roda('conferir')
        self.roda('compactar')
        self.assertIn('LaTeX feito', self.roda('buscar', 'conta', 'fluido'))
        self.assertIn('0 faltam', self.roda('figuras'))
        self.poe(
            **{
                'm.pdf': faz_pdf(
                    [tx(('F', 10, 50, 700, 'Uma folha nova na frente de tudo.')), tx(*BERNOULLI)]
                )
            }
        )
        self.assertNotIn('sem descricao', self.g())
        self.assertIn('LaTeX feito', self.roda('buscar', 'conta', 'fluido'))

    def test_mesma_formula_duas_vezes_vale_uma(self):
        self.assertIn(': 1 se estragam', self.monta(BERNOULLI, BERNOULLI))
        self.assertEqual(self.roda('abrir', 'D1').count('[formula 1, pag.'), 2)

    def test_expoente_e_indice_saem_certos(self):
        self.monta(
            [
                ('F', 10, 50, 700, 'A área é 30 m'),
                ('F', 7, 128, 704, '2'),
                ('F', 10, 133, 700, ' e a água é H'),
                ('F', 7, 211, 697, '2'),
                ('F', 10, 216, 700, 'O.'),
                ('G', 10, 50, 670, 'E'),
                ('F', 7, 56, 667, 'c'),
                ('F', 10, 62, 670, '='),
                ('G', 10, 74, 670, 'e'),
                ('G', 7, 80, 674, '-kt'),
                ('F', 10, 50, 640, 'Isto foi em 2024.'),
                ('F', 7, 152, 644, '3'),
                ('F', 10, 50, 610, 'A 1'),
                ('F', 7, 68, 614, 'a'),
                ('F', 10, 73, 610, ' vez de M'),
                ('F', 7, 127, 614, 'lle'),
                ('F', 10, 141, 610, ' Dupont.'),
            ]
        )
        t = self.roda('abrir', 'D1')
        self.assertIn('30 m² e a água é H₂O.', t)
        self.assertRegex(t, r'E_c ?= ?e\^\(-kt\)')
        self.assertIn('2024.³', t)
        self.assertIn('A 1a vez de Mlle Dupont.', t)
        self.assertNotIn('formula', t)

    def test_matriz_em_letra_comum(self):
        M = [
            ('F', 10, 50, 700, 'Veja a tabela de numeros:'),
            ('F', 10, 60, 670, 'B ='),
            ('F', 10, 84, 670, '['),
            ('F', 10, 94, 677, '1'),
            ('F', 10, 110, 677, '2'),
            ('F', 10, 94, 663, '3'),
            ('F', 10, 110, 663, '4'),
            ('F', 10, 120, 670, ']'),
            ('F', 10, 50, 640, 'E segue o texto.'),
        ]
        s = self.monta(M)
        self.assertIn('FORMULAS: m.pdf: 1 ', s)
        t = self.roda('abrir', 'D1')
        self.assertRegex(t, r'conferir: (B=)?\[1234\]\]')
        self.assertIn('E segue o texto.', t)
        s = self.monta(
            [
                (
                    'F',
                    10,
                    50,
                    740,
                    'Um texto comum, com alguns sinais no meio dele, para encher a folha.',
                ),
                ('F', 10, 50, 700, 'Leia ('),
                ('F', 10, 90, 700, 'a'),
                ('F', 10, 100, 700, 'b'),
                ('F', 10, 110, 700, ') e ['),
                ('F', 10, 150, 700, '12'),
                ('F', 10, 165, 700, ']'),
                ('F', 10, 50, 688, '('),
                ('F', 10, 60, 688, 'x'),
                ('F', 10, 50, 676, 'y'),
                ('F', 10, 60, 676, ')'),
            ]
        )
        self.assertNotIn('FORMULAS', s)

    def test_texto_comum_nao_da_alarme(self):
        s = self.monta(
            [
                ('F', 14, 50, 740, 'Título grande'),
                ('F', 10, 50, 715, 'Se a < b e x = 5, imprime a + b = c.'),
                ('F', 10, 50, 700, 'for i in range(10): total += i*2'),
                ('F', 10, 50, 685, 'R$ 1.250,00 (10% a menos)'),
                ('F', 7, 50, 670, 'Nota pequena: ver página 12.'),
            ],
            [
                ('G', 10, 50, 700, 'y'),
                ('F', 10, 60, 700, '='),
                ('F', 10, 70, 700, '2'),
                ('G', 10, 76, 700, 'x'),
                ('F', 10, 86, 700, '+ 3'),
            ],
        )
        self.assertNotIn('FORMULAS', s)
        t = self.roda('abrir', 'D1')
        self.assertNotIn('[formula', t)
        self.assertRegex(t, r'y ?= ?2 ?x ?\+ 3')

    @unittest.skipUnless(os.name == 'nt', 'so no Windows')
    def test_foto_so_da_formula(self):
        self.monta(BERNOULLI)
        p = os.path.join(self.p, 'fo')
        s = self.roda('figuras', '--salvar', p)
        self.assertIn('no texto saiu: V22+Pr+gh', s)
        d = le(os.path.join(p, 'F1.png'))
        w, h = int.from_bytes(d[16:20], 'big'), int.from_bytes(d[20:24], 'big')
        self.assertGreater(w, 100)
        self.assertLess(h, w)


if __name__ == '__main__':
    unittest.main()
