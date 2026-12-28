"""Os textos guardados: listar, buscar, abrir, guardar, apagar e montar o mapa.

Tudo passa pelo banco do Elefante Y (elefante-y-1.2/banco.py). Quem fala com a tela e servidor.py.
"""

import bz2
import contextlib
import io
import math
import re
import subprocess
import sys
import threading
import time
import unicodedata
from collections import Counter
from itertools import combinations
from pathlib import Path

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
BANCO_PY = RAIZ / 'ferramentas/elefante-y-1.2/banco.py'
BANCO = RAIZ / 'bancos/demonstracao.banco'
sys.path.insert(0, str(BANCO_PY.parent))
import banco as Y

sys.path.insert(0, str(AQUI))
import audio as AU
import disco
import documentos as DO
import ligacoes as LG
import limpo
import versao as VE

VERSAO = VE.le()
NOTAS = RAIZ / 'bancos/notas'
TRAVA = threading.Lock()
CONSULTANDO = threading.Lock()
MAPA = {}
PALAVRAS = {}  # impressão digital do texto -> as partes dele, já contadas
PARADO = dict(aviso='', arrumando=False)  # por que o banco não pode ser aberto agora
ARRUMANDO = (
    'Esta versão guarda os textos de um jeito novo, e estou passando os seus para ele. O banco antigo '
    'fica guardado ao lado. Pode levar alguns minutos.'
)
NAO_ARRUMEI = (
    'Não consegui passar os seus textos para o jeito novo de guardar. Nada se perdeu: eles continuam '
    'na pasta bancos. Feche e abra o programa; se repetir, instale a versão mais nova.'
)
MAIS_NOVO = (
    'Os seus textos foram guardados por uma versão mais nova deste programa. Nada se perdeu: atualize '
    'o programa para abrir os textos.'
)
PARADAS = set(
    [
        'que',
        'para',
        'com',
        'uma',
        'por',
        'mais',
        'como',
        'mas',
        'dos',
        'das',
        'foi',
        'ele',
        'ella',
        'elle',
        'ela',
        'seu',
        'sua',
        'seus',
        'suas',
        'nao',
        'sem',
        'era',
        'aos',
        'nas',
        'nos',
        'pelo',
        'pela',
        'lhe',
        'quando',
        'muito',
        'ainda',
        'sobre',
        'entre',
        'depois',
        'ate',
        'isto',
        'isso',
        'este',
        'esta',
        'esse',
        'essa',
        'aquelle',
        'aquella',
        'aquele',
        'aquela',
        'tambem',
        'assim',
        'onde',
        'havia',
        'tinha',
        'ser',
        'ter',
        'fosse',
        'porque',
        'nem',
        'ou',
        'se',
        'me',
        'eu',
        'os',
        'as',
        'um',
        'de',
        'da',
        'do',
        'em',
        'no',
        'na',
        'ao',
        'tudo',
        'todo',
        'toda',
        'todos',
        'todas',
        'outro',
        'outra',
        'outros',
        'outras',
        'mesmo',
        'mesma',
        'alli',
        'ali',
        'aqui',
        'logo',
        'agora',
        'tao',
        'cada',
        'sem',
        'senao',
        'pois',
        'nada',
        'foram',
        'eram',
        'estava',
        'elles',
        'ellas',
        'eles',
        'elas',
        'minha',
        'meu',
        'dia',
        'dias',
        'disse',
        'casa',
    ]
)


def limpa(w):
    return ''.join(
        c for c in unicodedata.normalize('NFD', w.lower()) if not unicodedata.combining(c)
    )


def nome_curto(caminho):
    return caminho.replace('\\', '/').split('/')[-1].removesuffix('.txt').removesuffix('.pdf')


class BancoParado(ValueError):
    """O banco está sendo passado para o formato novo, ou não deu para passar. O texto é para a pessoa."""


def banco_parado():
    return PARADO['aviso']


def exige_banco():
    if PARADO['aviso']:
        raise BancoParado(PARADO['aviso'])


def abre_banco():
    exige_banco()
    return Y.Banco(str(BANCO))


def confere_banco():
    """Ao ligar: banco de versão antiga é atualizado sozinho, com a tela já aberta e avisando."""
    limpo.cria_vazio(BANCO, Y)
    try:
        formato = Y.formato(str(BANCO))
    except Y.Erro:
        return None  # sem banco, ocupado ou estragado: quem tentar abrir explica
    if formato == Y.FORMATO:
        tira_exemplos()
        return None
    if formato > Y.FORMATO:
        PARADO.update(aviso=MAIS_NOVO, arrumando=False)
        return None
    PARADO.update(aviso=ARRUMANDO, arrumando=True)
    trabalho = threading.Thread(target=atualiza_banco, daemon=True)
    trabalho.start()
    return trabalho


def tira_exemplos():
    """Só na instalação das pessoas; a pasta do projeto fica como está."""
    if (RAIZ / 'versao.json').exists():
        try:
            limpo.tira_exemplos(BANCO, Y, LG)
        except OSError, ValueError, SystemExit, Y.Erro:
            pass  # sem isto o programa abre do mesmo jeito; tenta de novo na próxima vez


def atualiza_banco():
    """O próprio banco guarda o antigo ao lado e só troca depois de reler tudo."""
    try:
        no_banco('atualizar', tempo=3 * 3600)
        deu_certo = Y.formato(str(BANCO)) == Y.FORMATO
    except OSError, Y.Erro, subprocess.TimeoutExpired:
        deu_certo = False
    if deu_certo:
        tira_exemplos()
    PARADO.update(aviso='' if deu_certo else NAO_ARRUMEI, arrumando=False)


def fichas():
    """(número, nome, coluna, tamanho) de cada texto, sem abrir nenhum: é rápido com qualquer banco."""
    b = abre_banco()
    try:
        return [
            (numero, nome_curto(nome), coluna, tamanho)
            for numero, nome, coluna, tamanho in b.c.execute(
                "select d.id, d.nome, coalesce(g.nome, ''), d.tam from doc d "
                'left join galho g on g.id = d.galho '
                'where d.apagado is null and d.por is null order by d.id'
            )
        ]
    finally:
        b.fecha()


def conta_palavras(texto):
    """(quantas vezes cada palavra aparece sem acento, como ela foi escrita)."""
    vezes, forma = Counter(), {}
    for w, n in Counter(re.findall(r'[^\W\d_]{4,}', texto)).items():
        q = limpa(w)
        if q not in PARADAS:
            vezes[q] += n
            forma.setdefault(q, Counter())[w] += n
    return vezes, forma


def partes_dos_textos():
    """Para cada texto: (número, nome, coluna, tamanho, linhas, partes), com partes = [(a, z, vezes, forma)].

    Contar as palavras é o que mais demora no mapa: só o texto que chegou agora é contado.
    """
    b = abre_banco()
    try:
        digital = dict(b.c.execute('select id, sha from doc'))
        lista = []
        for d, nome, coluna, tamanho in fichas():
            pronto = PALAVRAS.get(digital[d])
            if not pronto:
                L = b.original(d).decode('utf-8', 'replace').split('\n')
                n = 10 if tamanho > 150_000 else 1
                cortes = [(len(L) * x // n, len(L) * (x + 1) // n) for x in range(n)]
                partes = [(a, z, *conta_palavras('\n'.join(L[a:z]))) for a, z in cortes]
                pronto = PALAVRAS[digital[d]] = (len(L), partes)
            lista.append((d, nome, coluna, tamanho, *pronto))
    finally:
        b.fecha()
    em_uso = set(digital.values())
    for velha in [x for x in PALAVRAS if x not in em_uso]:
        del PALAVRAS[velha]
    return lista


def documentos():
    """(número, nome, coluna, conteúdo). Abre todos os textos: só para quem precisa do conteúdo."""
    b = abre_banco()
    try:
        return [(numero, nome, coluna, b.original(numero)) for numero, nome, coluna, _ in fichas()]
    finally:
        b.fecha()


def mapa():
    """Cada livro vira partes; o nome da parte sao as palavras que mais so aparecem nela; liga as partes que falam da mesma coisa."""
    k = (BANCO.stat().st_mtime_ns, LG.ARQ.stat().st_mtime_ns if LG.ARQ.exists() else 0)
    with TRAVA:
        if k in MAPA:
            return MAPA[k]
        nos, voc = [], []
        vistos = {}
        for d, nome, g, tamanho, linhas_dele, partes in partes_dos_textos():
            g = g if g and g != 'tronco' else 'Meus textos'
            if g not in vistos:
                vistos[g] = f'g{len(vistos)}'
                nos.append(dict(id=vistos[g], tipo='galho', nome=g))
                voc.append(None)
            longo = tamanho > 150_000
            if longo:
                nos.append(
                    dict(
                        id=f'D{d}',
                        tipo='texto',
                        nome=nome,
                        pai=vistos[g],
                        doc=f'D{d}',
                        a=1,
                        b=linhas_dele,
                    )
                )
                voc.append(None)
            for x, (a, z, c, forma) in enumerate(partes):
                nos.append(
                    dict(
                        id=f'D{d}.{x}' if longo else f'D{d}',
                        tipo='parte' if longo else 'texto',
                        nome='' if longo else nome,
                        pai=f'D{d}' if longo else vistos[g],
                        doc=f'D{d}',
                        a=a + 1,
                        b=z,
                        livro=nome if longo else '',
                        _f=forma,
                    )
                )
                voc.append(c)
        P_ = [i for i, v in enumerate(voc) if v]
        df = Counter(w for i in P_ for w in voc[i])
        VERSAO = {}
        for i in P_:
            v = {
                w: (1 + math.log(n)) * math.log(len(P_) / df[w])
                for w, n in voc[i].items()
                if n > 1 and df[w] < len(P_)
            }
            m = math.sqrt(sum(x * x for x in v.values())) or 1
            VERSAO[i] = {w: x / m for w, x in v.items()}
            top = sorted(v, key=v.get, reverse=True)[:6]
            f = nos[i].pop('_f')
            nos[i]['nome'] = (
                nos[i]['nome']
                or ', '.join(f[w].most_common(1)[0][0] for w in top[:2])
                or f"linhas {nos[i]['a']}"
            )
            nos[i]['palavras'] = [f[w].most_common(1)[0][0] for w in top]
        lig = [dict(de=n['pai'], para=n['id'], tipo='pai') for n in nos if n.get('pai')]
        vis = set()
        perto = {i: [] for i in P_}
        for i, j in combinations(P_, 2):  # a semelhança é a mesma nos dois sentidos: uma conta só
            outra = VERSAO[j]
            s_ = sum(x * outra[w] for w, x in VERSAO[i].items() if w in outra)
            perto[i].append((s_, j))
            perto[j].append((s_, i))
        for i in P_:
            r = sorted(perto[i], reverse=True)[:2]
            for s_, j in r:
                if s_ > 0.05 and (min(i, j), max(i, j)) not in vis:
                    vis.add((min(i, j), max(i, j)))
                    ju = sorted(
                        (w for w in VERSAO[i] if w in VERSAO[j]),
                        key=lambda w: -VERSAO[i][w] * VERSAO[j][w],
                    )[:4]
                    lig.append(dict(de=nos[i]['id'], para=nos[j]['id'], tipo='assunto', por=ju))
        por = {n['nome']: n['id'] for n in nos if n['tipo'] == 'texto'}
        for x in LG.le()['itens']:
            if x['a'] in por and x['b'] in por:
                lig.append(
                    dict(
                        de=por[x['a']],
                        para=por[x['b']],
                        tipo=x['quem'],
                        id=x['id'],
                        como=x['como'],
                        prova1=x['prova1'],
                        prova2=x['prova2'],
                        de_nome=x['a'],
                    )
                )
        MAPA.clear()
        MAPA[k] = dict(nos=nos, lig=lig)
        return MAPA[k]


def traduz(d, a, z):
    b = abre_banco()
    try:
        L = b.original(d).split(b'\n')[a - 1 : z]
        t = b'\n'.join(L)
        i = b.c.execute('select max(id) from dic').fetchone()[0]
        dic = b.dic(i) if i else None
        o = []
        p = 0
        cod = t
        if dic:
            cod = dic.codifica(t)
            num = {k: n for n, k in enumerate(k for k in dic.inv if len(k) == 2)}
            for m in Y.RE_COD.finditer(t):
                k = dic.cod.get(m[0])
                if k and len(k) > 1:
                    if m.start() > p:
                        o.append([t[p : m.start()].decode('utf-8', 'replace'), 0])
                    o.append([m[0].decode('utf-8', 'replace'), num.get(k[-2:], 0) + 1])
                    p = m.end()
            assert dic.decodifica(cod) == t
        o.append([t[p:].decode('utf-8', 'replace'), 0])
        h = bz2.compress(cod, 9)
        return dict(
            partes=o,
            normal=len(t),
            codigos=len(cod),
            hd=len(h),
            bruto=''.join(
                c if c.isprintable() else '·'
                for c in h.decode('cp1252', 'replace').replace('\ufffd', '·')
            ),
        )
    finally:
        b.fecha()


GUARDANDO = threading.Lock()


def guarda(titulo, texto, galho='Meus textos'):
    with GUARDANDO:
        return guarda1(titulo, texto, galho)


def guarda1(titulo, texto, galho):
    exige_banco()  # antes de escrever em notas, para não sobrar um arquivo solto
    texto = texto.encode('utf-8', 'replace').decode('utf-8')
    n = re.sub(r'[^\w \-]', '', titulo).strip()[:60] or 'Sem nome'
    NOTAS.mkdir(exist_ok=True)
    f = NOTAS / (n + '.txt')
    k = 2
    while f.exists():
        if (
            f.stat().st_size == len(texto.encode('utf-8'))
            and f.read_text('utf-8') == texto
            and any(x[1] == f.stem for x in fichas())
        ):
            return dict(
                ok=True,
                nome=f.stem,
                jaestava=True,
                aviso='Este texto já estava guardado com esse nome.',
            )
        f = NOTAS / f'{n} {k}.txt'
        k += 1
    try:
        f.write_text(texto, 'utf-8', newline='\n')
    except OSError:
        f.unlink(missing_ok=True)
        raise
    s = roda('guardar', str(f), '--galho', galho)
    return dict(
        ok='novos' in s and not s.startswith('0 novos'),
        nome=f.stem,
        aviso=s.strip().splitlines()[-1] if s.strip() else 'O programa não respondeu.',
    )


ESCOLHE = "[Console]::OutputEncoding=[Text.Encoding]::UTF8;Add-Type -AssemblyName System.Windows.Forms;$j=New-Object Windows.Forms.Form;$j.TopMost=$true;$j.ShowInTaskbar=$false;$j.Opacity=0;$j.Show();$d=New-Object Windows.Forms.OpenFileDialog;$d.Filter='Documentos e áudios|*.pdf;*.docx;*.odt;*.xlsx;*.pptx;*.epub;*.csv;*.rtf;*.txt;*.md;*.mp3;*.wav;*.m4a;*.ogg;*.opus;*.flac;*.mp4|Todos|*.*';$d.Title='Escolher arquivos para o Elefante Y';$d.Multiselect=$true;if($d.ShowDialog($j) -eq 'OK'){$d.FileNames};$j.Close()"


def escolhe_pdf():
    """Janela do Windows para escolher. O PDF nao e copiado nem mudado: so o texto entra no banco."""
    r = subprocess.run(
        ['powershell', '-NoProfile', '-STA', '-Command', ESCOLHE],
        capture_output=True,
        timeout=600,
        creationflags=0x08000000,
    )
    L = [Path(x) for x in r.stdout.decode('utf-8', 'replace').splitlines() if x.strip()][:20]
    return guarda_pdf(L) if L else dict(ok=False, aviso='Nenhum arquivo escolhido.')


SO_O_COMECO = (
    ' Atenção: entrou só o começo. O arquivo passa de 2 milhões de letras; divida em partes para '
    'guardar o resto.'
)


def guarda_pdf(L):
    o = []
    ok = 0
    for f in L:
        if not f.is_file():
            o.append(f'{f.name}: não achei o arquivo.')
            continue
        if f.suffix.lower() != '.pdf':  # o original nao muda: so o texto entra
            som = f.suffix.lower() in ('.mp3', '.wav', '.m4a', '.ogg', '.opus', '.flac', '.mp4')
            try:
                if som and not AU.pronto()[0]:
                    raise ValueError(
                        'para guardar o que foi falado, adicione "Áudio em texto" na aba Ferramentas.'
                    )
                t = AU.transcreve(str(f)) if som else DO.le(str(f))
                r = (
                    guarda(
                        f.stem,
                        ('Transcrição automática. Pode ter palavra errada.\n\n' if som else '') + t,
                    )
                    if t.strip()
                    else dict(ok=False, aviso='não achei texto dentro.')
                )
                o.append(
                    f'{f.name}: '
                    + (
                        'já estava guardado.'
                        if r.get('jaestava')
                        else 'guardado.'
                        if r['ok']
                        else r['aviso']
                    )
                    + (SO_O_COMECO if r['ok'] and t.endswith(DO.CORTADO) else '')
                )
                ok += r['ok']
            except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as e:
                o.append(f'{f.name}: {disco.CHEIO if disco.cheio(e) else str(e)[:200]}')
            continue
        try:
            s = roda('guardar', str(f), '--galho', 'Meus textos', tempo=600)
        except subprocess.TimeoutExpired:
            o.append(f'{f.name}: demorou demais e não entrou.')
            continue
        if re.search(r'\b[1-9]\d* novos', s) or re.search(r'[1-9]\d* versoes novas', s):
            ok += 1
            m = re.search(r'(\d+) figuras ou formulas', s)
            o.append(
                f'{f.name}: guardado.'
                + (
                    f' {m[1]} figuras ou fórmulas ainda sem descrição (total no banco).'
                    if m
                    else ''
                )
            )
        elif re.search(r'[1-9]\d* ja estavam', s):
            o.append(f'{f.name}: já estava guardado.')
            ok += 1
        else:
            o.append(
                f"{f.name}: não entrou. {' '.join(x for x in s.splitlines() if 'NAO GUARDADO' in x or 'motivo' in x.lower())[:200] or s.strip()[-200:]}"
            )
    return dict(ok=ok > 0, aviso=' '.join(o))


def roda(*a, tempo=40):
    exige_banco()
    return no_banco(*a, tempo=tempo)


def no_banco(*a, tempo):
    r = subprocess.run(
        [sys.executable, '-X', 'utf8', str(BANCO_PY), str(BANCO), *a],
        capture_output=True,
        timeout=tempo,
        creationflags=0x08000000,
    )
    return r.stdout.decode('utf-8', 'replace')


def consulta(*comando):
    """Um comando que só lê, rodado aqui dentro. Ligar outro Python custaria meio segundo.

    O banco escreve a resposta com print, por isso a saída é desviada, e um pedido por vez.
    """
    exige_banco()
    saida = io.TextIOWrapper(io.BytesIO(), encoding='utf-8', newline='')
    with CONSULTANDO, contextlib.redirect_stdout(saida), contextlib.redirect_stderr(io.StringIO()):
        with contextlib.suppress(SystemExit):
            Y.main([str(BANCO), *comando])
    saida.flush()
    return saida.buffer.getvalue().decode('utf-8', 'replace').replace('\r\n', '\n')


def textos_apagados():
    """Textos que sairam da busca mas ainda podem voltar por /recuperar."""
    b = abre_banco()
    try:
        return [
            dict(
                id=f'D{i}',
                titulo=nome_curto(n),
            )
            for i, n in b.c.execute(
                'select id,nome from doc where apagado is not null order by apagado desc'
            )
        ]
    finally:
        b.fecha()


def buscar(q):
    pal = re.findall(r'[\w@.+^=-]+', q)[:12]
    if not pal:
        return dict(itens=[], seg=0)
    t = time.time()
    s = consulta('buscar', '--', *pal)
    seg = round(time.time() - t, 2)
    nome = {}
    o = []
    aviso = ''
    for l in s.splitlines():
        if m := re.match(r'(D\d+) = (.+)', l):
            nome[m[1]] = re.sub(r'\.(txt|pdf)$', '', m[2].strip())
        elif m := re.match(r'(D\d+):(\d+)-(\d+)\S* (.*)', l):
            t = m[4]
            on = re.match(r'\(((?:[^()]|\([^()]*\))*)\) ', t)
            t = t[on.end() :] if on else t
            fa = re.search(r'\s*\[aqui nao aparece: ([^\]]*)\]\s*$', t)
            o.append(
                dict(
                    doc=m[1],
                    a=int(m[2]),
                    b=int(m[3]),
                    livro=nome.get(m[1], m[1]),
                    texto=t[: fa.start()] if fa else t,
                    onde=on[1] if on else '',
                    falta=fa[1] if fa else '',
                )
            )
        elif re.match(r'\[(FORMULA|FIGURA) F\d+', l):
            pass  # descricao feita por IA: ainda nao aparece na lista
        elif l.strip() and not l.startswith('('):
            aviso = aviso or re.sub(r'^Nao ha "', 'Não há "', l.strip()).replace(
                ' Nao troquei: ', ' Não troquei: '
            )
    return dict(itens=o, seg=seg, aviso=aviso)


def linhas(d, a, z):
    b = abre_banco()
    try:
        t = b.original(d)
        try:
            t = Y.com_formulas(b, d, t)
        except ValueError, KeyError, TypeError:
            pass
        b.marca_uso(b.blocos_das_linhas(d, a, z))  # texto em uso não pode esfriar
        return (t.decode('utf-8', 'replace') if isinstance(t, bytes) else t).split('\n')[a - 1 : z]
    finally:
        b.fecha()


def colunas():
    """(nome, coluna) de cada texto."""
    return [
        (nome, coluna if coluna and coluna != 'tronco' else 'Meus textos')
        for _, nome, coluna, _ in fichas()
    ]


def desfaz_mapa(notas, ligs):
    """Tira as ligacoes e manda as anotacoes para a lixeira; de la ainda voltam."""
    for i in ligs:
        try:
            LG.apaga(str(i))
        except ValueError:
            pass
    N = {str(x) for x in notas}
    k = 0
    for d, n, g, t in documentos():
        if n in N and b'feita por IA' in t[:400]:
            k += bool(roda('apagar', f'D{d}').strip())
    return dict(ok=True, aviso=f'{k} anotações foram para a lixeira do mapa.')


def titulos():
    return [(f'D{numero}', nome, tamanho > 150_000) for numero, nome, _, tamanho in fichas()]
