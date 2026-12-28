"""O plano de estudo: dia a dia, até a prova, pronto para começar.

Quem faz o plano é este programa, só com contas. A IA não escreve nada aqui: assim nenhuma tarefa,
data ou conselho é inventado, e o plano aparece na hora.

O que fica guardado é o que a pessoa respondeu e o que ela já fez. Os dias seguintes são sempre
calculados de novo a partir disso; por isso falhar um dia só rearruma, sem dívida nem bronca.
"""

import re
from datetime import date, timedelta

import arquivos
from bases import limpa
from estudar_guarda import TRAVA, abre, grava

MAIS_SEMANAS = 40
SEM_DATA = 12  # semanas do plano de quem ainda não sabe o dia da prova
DIAS = ('segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado', 'domingo')
VOLTA_EM = (1, 7, 21)  # dias depois de aprender para revisar
ATRAPALHA = ('celular', 'cansaço', 'não entendo', 'não sei começar', 'falta de tempo')
SABE = ('nada', 'um pouco', 'bastante')

# Temas das redações do ENEM, aplicação regular.
TEMAS = (
    (2025, 'Perspectivas acerca do envelhecimento na sociedade brasileira'),
    (2024, 'Desafios para a valorização da herança africana no Brasil'),
    (
        2023,
        'Desafios para o enfrentamento da invisibilidade do trabalho de cuidado realizado pela '
        'mulher no Brasil',
    ),
    (2022, 'Desafios para a valorização de comunidades e povos tradicionais no Brasil'),
    (2021, 'Invisibilidade e registro civil: garantia de acesso à cidadania no Brasil'),
    (2020, 'O estigma associado às doenças mentais na sociedade brasileira'),
    (2019, 'Democratização do acesso ao cinema no Brasil'),
)
FAZ = {
    'teste': 'Descobrir o que você já sabe',  # umas 12 perguntas
    'aprender': 'Aprender: {t}',
    'treinar': '{n} perguntas de {t}',
    'revisar': 'Rever: {t}',
    'redacao': 'Redação',
    'simulado': 'Simulado de {n} questões',
}

# Uma ação pequena para cada motivo. 'abre' é o que o botão faz na tela.
TRAVAS = {
    'celular': {
        'diz': 'Ponha o celular em outro cômodo, no silencioso. São só 10 minutos, com o relógio '
        'na tela. Depois você pega de volta.',
        'botao': 'Já deixei longe. Começar',
        'abre': 'tarefa',
        'minutos': 10,
    },
    'cansaço': {
        'diz': 'Levante, beba água e respire por 2 minutos. Depois responda só uma pergunta. Se '
        'ainda estiver sem energia, pare: dormir também ajuda a lembrar.',
        'botao': 'Só uma pergunta',
        'abre': 'pergunta',
        'minutos': 5,
    },
    'não entendo': {
        'diz': 'Então o passo está grande demais. Leia só a primeira parte da aula, que explica do '
        'zero. O que ficar confuso, pergunte.',
        'botao': 'Ler só a parte 1',
        'abre': 'aula',
        'minutos': 5,
    },
    'não sei começar': {
        'diz': 'Você não precisa escolher nada. Eu já separei: é uma pergunta só, e ela mostra por '
        'onde ir.',
        'botao': 'Só uma pergunta',
        'abre': 'pergunta',
        'minutos': 5,
    },
    'falta de tempo': {
        'diz': 'Dá para encolher o plano pela metade agora. Pouco todo dia vale mais do que muito '
        'de vez em quando.',
        'botao': 'Encolher o plano',
        'abre': 'encolher',
        'minutos': 10,
    },
}


# ---------- as respostas da pessoa ----------


def limpa_perfil(cru, topicos):
    """As respostas conferidas. O que ela pulou ganha um valor comum, e não um erro."""
    dias = sorted({d for d in cru.get('dias') or [] if type(d) is int and 0 <= d <= 6})
    minutos = cru.get('minutos')
    grupos = {t['nome'] for t in topicos} | {t.get('area', '') for t in topicos}
    return {
        'data': limpa_data(cru.get('data')),
        'dias': dias or [0, 1, 2, 3, 4],
        'minutos': max(10, min(minutos, 300)) if type(minutos) is int else 30,
        'dificeis': [
            d for d in cru.get('dificeis') or [] if isinstance(d, str) and d and d in grupos
        ],
        'atrapalha': cru['atrapalha'] if cru.get('atrapalha') in ATRAPALHA else '',
        'sabe': cru['sabe'] if cru.get('sabe') in SABE else '',
    }


def limpa_data(texto):
    if not texto:
        return ''
    try:
        dia = date.fromisoformat(str(texto))
    except ValueError as e:
        raise ValueError('Não entendi a data da prova.') from e
    if dia <= date.today():
        raise ValueError('Essa data já passou. Ponha o dia da próxima prova.')
    return dia.isoformat()


def fim_do_plano(perfil):
    """O último dia de estudo: a véspera da prova."""
    longe = date.today() + timedelta(weeks=MAIS_SEMANAS)
    if perfil['data']:
        return min(date.fromisoformat(perfil['data']) - timedelta(days=1), longe)
    return date.today() + timedelta(weeks=SEM_DATA)


# ---------- montar os dias ----------


def blocos(minutos, curto):
    """O tempo do dia em pedaços: 60 vira 20+20+20; para quem cansa, pedaços de até 15."""
    maior = 15 if curto else 25
    quantos = max(1, -(-minutos // maior))
    base, sobra = divmod(minutos, quantos)
    return [base + (i < sobra) for i in range(quantos)]


def em_ordem(topicos, dificeis):
    """Primeiro o que ela acha difícil; depois o que mais cai; depois o que ela menos sabe.

    As áreas se alternam: um mês inteiro da mesma área cansa e faz esquecer as outras.
    """
    notas = [
        (
            not dificil(t, dificeis),
            -t.get('caiu', 0),
            t['nivel'],
            i,
        )
        for i, t in enumerate(topicos)
    ]
    ordenados = [t for _, t in sorted(zip(notas, topicos, strict=True), key=lambda x: x[0])]
    filas = {}
    for t in ordenados:
        filas.setdefault((not dificil(t, dificeis), t.get('area', '')), []).append(t)
    saida = []
    for grupo in (False, True):
        deste = [fila for (g, _), fila in filas.items() if g is grupo]
        while any(deste):
            saida += [fila.pop(0) for fila in deste if fila]
    return saida


def dias_de_estudo(perfil, comeca_hoje):
    """comeca_hoje: quem acabou de montar o plano quer começar já, mesmo que hoje seja folga."""
    dia, fim = date.today(), fim_do_plano(perfil)
    dias = []
    while dia <= fim:
        if dia.weekday() in perfil['dias'] or (comeca_hoje and dia == date.today()):
            dias.append(dia)
        dia += timedelta(days=1)
    # prova muito perto e nenhum dia marcado antes dela: hoje já serve
    return dias or [date.today()]


def tarefa(tipo, minutos, topico='', **mais):
    faz = FAZ[tipo].format(t=topico, n=mais.get('questoes', 0))
    return {'tipo': tipo, 'topico': topico, 'minutos': minutos, 'faz': faz, 'feita': False, **mais}


def monta(materia):
    """{'2027-03-01': [tarefas]} de hoje até a véspera, e os tópicos que não couberam."""
    perfil, feitas = materia['plano']['perfil'], materia['plano']['feitas']
    curto = perfil['atrapalha'] in ('cansaço', 'falta de tempo', 'celular')
    dias = dias_de_estudo(perfil, materia['plano']['criado'] == date.today().isoformat())
    fila = Fila(materia, perfil, feitas, len(dias))
    voltas = revisoes_marcadas(feitas)
    ultimo_da_semana = {d.isocalendar()[:2]: d for d in dias}
    plano, semana_n, fim = {}, 0, fim_do_plano(perfil)
    ja_hoje = sum(f['dia'] == date.today().isoformat() for f in feitas)
    for d in dias:
        pedacos = blocos(perfil['minutos'], curto)
        if d == date.today():  # o que ela já fez hoje ocupa o lugar no dia
            pedacos = pedacos[ja_hoje:]
            if not pedacos:
                continue
        do_dia = []
        if materia['enem'] and d == ultimo_da_semana[d.isocalendar()[:2]] and d != dias[0]:
            semana_n += 1
            # com um ou dois dias por semana, a redação não pode comer a metade do estudo
            if len(perfil['dias']) > 2 or semana_n % 2:
                n = semana_n if len(perfil['dias']) > 2 else (semana_n + 1) // 2
                grande = grande_da_semana(n, (fim - d).days, sum(pedacos))
                do_dia.append(grande)
                cabem = sum(pedacos) - grande['minutos']
                pedacos = blocos(cabem, curto) if cabem >= 10 else []
        vencidas = list(dict.fromkeys(t for quando, t in voltas if quando <= d))[:3]
        if vencidas and pedacos and (len(pedacos) > 1 or not fila.tem_novo()):
            voltas = [v for v in voltas if v[0] > d or v[1] not in vencidas]
            nomes = '; '.join(vencidas)
            do_dia.append(tarefa('revisar', min(15, pedacos.pop()), nomes, topicos=vencidas))
        fila.novo_dia()
        for minutos in pedacos:
            t = fila.tira(minutos)
            do_dia.append(t)
            if t['tipo'] == 'aprender':
                voltas += [(d + timedelta(days=n), t['topico']) for n in VOLTA_EM]
        plano[d.isoformat()] = do_dia
    return plano, fila.novos


class Fila:
    """O que entra em cada pedaço de tempo: ensinar um tópico novo ou treinar um já visto."""

    def __init__(self, materia, perfil, feitas, quantos_dias):
        topicos = em_ordem(materia['topicos'], perfil['dificeis'])
        ja = {f['topico'] for f in feitas if f['tipo'] == 'aprender'}
        # quem já sabe bastante aprende mais tentando do que relendo
        sabe = {t['nome'] for t in topicos if perfil['sabe'] == 'bastante' or t['nivel'] >= 2}
        self.novos = [t['nome'] for t in topicos if t['nome'] not in ja | sabe]
        self.vistos = [t['nome'] for t in topicos if t['nome'] not in self.novos]
        self.peso = {
            t['nome']: (t.get('caiu') or 1) * (2 if dificil(t, perfil['dificeis']) else 1)
            for t in topicos
        }
        self.treinos = {t['nome']: 0 for t in topicos}
        for f in feitas:
            if f['tipo'] == 'treinar' and f['topico'] in self.treinos:
                self.treinos[f['topico']] += 1
        comecou = feitas or any(t['certas'] or t['erradas'] for t in topicos)
        self.falta_teste = not perfil['sabe'] and not comecou
        # os tópicos novos se espalham pelos primeiros dois terços: sobra tempo para treinar
        dias_uteis = max(1, quantos_dias * 2 // 3)
        self.por_dia = max(1, -(-len(self.novos) // dias_uteis))
        self.pausa = min(3, dias_uteis // len(self.novos)) if self.novos else 1
        self.dia, self.ultimo_novo, self.novos_hoje = 0, -9, 0
        self.acabou_de_ver, self.hoje, self.quando = '', set(), {}

    def tem_novo(self):
        return bool(self.novos)

    def novo_dia(self):
        self.dia += 1
        self.novos_hoje, self.hoje = 0, set()

    def tira(self, minutos):
        if self.falta_teste:
            self.falta_teste = False
            return tarefa('teste', minutos)
        if self.acabou_de_ver:  # ver sem praticar não fica: a prática vem logo depois da aula
            return self.treina(self.acabou_de_ver, minutos)
        outros = [t for t in self.vistos if t not in self.hoje]
        na_vez = self.novos_hoje or self.dia - self.ultimo_novo >= self.pausa
        if self.novos and (not outros or (self.novos_hoje < self.por_dia and na_vez)):
            self.acabou_de_ver = self.novos.pop(0)
            self.vistos.append(self.acabou_de_ver)
            self.ultimo_novo = self.dia
            self.novos_hoje += 1
            return tarefa('aprender', minutos, self.acabou_de_ver)
        return self.treina(min(outros or self.vistos, key=self.vontade), minutos)

    def treina(self, topico, minutos):
        self.acabou_de_ver = ''
        self.hoje.add(topico)
        self.treinos[topico] += 1
        self.quando[topico] = self.dia
        return tarefa('treinar', minutos, topico, questoes=max(3, minutos // 3))

    def vontade(self, topico):
        """O que mais cai volta mais vezes, mas não dois dias seguidos se houver outro."""
        ontem = self.dia - self.quando.get(topico, -9) <= 1
        return ontem, (self.treinos[topico] + 1) / self.peso[topico]


def dificil(topico, dificeis):
    return topico['nome'] in dificeis or topico.get('area') in dificeis


def revisoes_marcadas(feitas):
    """O que ela já aprendeu e ainda vai voltar. Revisão feita sai da lista."""
    voltas = []
    for f in feitas:
        if f['tipo'] == 'aprender':
            dia = date.fromisoformat(f['dia'])
            quantas = sum(
                r['tipo'] == 'revisar' and r['dia'] > f['dia'] and f['topico'] in r['topicos']
                for r in feitas
            )
            voltas += [(dia + timedelta(days=n), f['topico']) for n in VOLTA_EM[quantas:]]
    return sorted(voltas)


def grande_da_semana(n, falta, minutos):
    """No último dia da semana: redação; a cada quatro semanas e na reta final, simulado."""
    if n % 4 == 0 or (falta <= 14 and n % 2):
        questoes = max(3, min(45, minutos // 3))  # a prova dá uns 3 minutos por questão
        return tarefa('simulado', questoes * 3, questoes=questoes)
    ano, tema = TEMAS[(n - 1) % len(TEMAS)]
    inteira = minutos >= 50
    return tarefa(
        'redacao',
        min(minutos, 60),
        tema=f'{tema} (ENEM {ano})',
        passo='Escreva a redação inteira, com até 30 linhas, à mão.'
        if inteira
        else 'Escreva só a sua opinião em uma frase e dois motivos. A redação inteira fica para um '
        'dia com mais tempo.',
    )


# ---------- guardar, marcar e rearrumar ----------


def cria(qual, cru):
    with TRAVA:
        materia = abre(qual)
        antigas = (materia.get('plano') or {}).get('feitas', [])
        perfil = limpa_perfil(cru, materia['topicos'])
        dias = (materia.get('plano') or {}).get('dias', {})
        materia['plano'] = {'dias': dias, 'perfil': perfil, 'feitas': antigas, 'aviso': ''}
        materia['plano']['criado'] = date.today().isoformat()
        calcula(materia)
        grava(materia)


def calcula(materia):
    plano = materia['plano']
    prontas = {d: [t for t in lista if t['feita']] for d, lista in plano.get('dias', {}).items()}
    novos, plano['fora'] = monta(materia)
    # o que ela fez continua no calendário, no dia em que estava marcado
    juntos = {d: feitas for d, feitas in prontas.items() if feitas}
    for d, lista in novos.items():
        juntos[d] = juntos.get(d, []) + lista
    plano['dias'] = dict(sorted(juntos.items()))
    plano['montado'] = date.today().isoformat()


def em_dia(materia):
    """Virou o dia: o que ficou para trás entra de novo na frente. True se mudou."""
    plano = materia.get('plano')
    if not plano or plano['montado'] == date.today().isoformat():
        return False
    hoje = date.today().isoformat()
    ficou = [
        t for dia, lista in plano['dias'].items() if dia < hoje for t in lista if not t['feita']
    ]
    calcula(materia)
    plano['aviso'] = (
        'Rearrumei o plano a partir de hoje. Não ficou nada acumulado.' if ficou else ''
    )
    return True


def abre_em_dia(qual):
    with TRAVA:
        materia = abre(qual)
        if em_dia(materia):
            grava(materia)
        return materia


def marca(qual, dia, numero, feita):
    """A caixa do calendário. Desmarcar também vale."""
    with TRAVA:
        materia = abre(qual)
        plano = materia.get('plano') or {}
        lista = plano.get('dias', {}).get(dia, [])
        if type(numero) is not int or not 0 <= numero < len(lista):
            raise ValueError('Não achei essa tarefa. O plano pode ter mudado.')
        t = lista[numero]
        if t['feita'] == feita:
            return
        t['feita'] = feita
        ficha = {'dia': date.today().isoformat(), 'tipo': t['tipo'], 'topico': t['topico']}
        ficha['topicos'] = t.get('topicos', [])
        if feita:
            plano['feitas'].append(ficha)
        else:
            iguais = [
                f for f in plano['feitas'] if (f['tipo'], f['topico']) == (t['tipo'], t['topico'])
            ]
            if iguais:
                plano['feitas'].remove(iguais[-1])
        grava(materia)


def encolhe(qual):
    """Metade do tempo por dia, sem mexer no que já foi feito."""
    with TRAVA:
        materia = abre(qual)
        if not materia.get('plano'):
            raise ValueError('Monte o plano primeiro.')
        perfil = materia['plano']['perfil']
        perfil['minutos'] = max(10, perfil['minutos'] // 2)
        calcula(materia)
        materia['plano']['aviso'] = f'Agora são {perfil["minutos"]} minutos por dia.'
        grava(materia)


def apaga(qual):
    with TRAVA:
        materia = abre(qual)
        materia['plano'] = None
        grava(materia)


# ---------- mostrar ----------


def agora(plano):
    """A próxima tarefa: de hoje; ou, se hoje é folga, a do próximo dia, para quem quiser adiantar."""
    for dia, lista in plano['dias'].items():
        for i, t in enumerate(lista):
            if not t['feita']:
                return dict(t, dia=dia, numero=i, hoje=dia == date.today().isoformat())
    return None


def para_a_tela(materia):
    plano = materia.get('plano')
    if not plano:
        return None
    todas = [t for lista in plano['dias'].values() for t in lista]
    prova = plano['perfil']['data']
    return {
        'perfil': plano['perfil'],
        'aviso': plano['aviso'],
        'agora': agora(plano),
        'semanas': semanas(plano, date.today()),
        'fora': plano['fora'],
        'faltam': (date.fromisoformat(prova) - date.today()).days if prova else None,
        'horas': round(sum(t['minutos'] for t in todas) / 60),
        'feitas': len(plano['feitas']),
        'feitas_hoje': sum(f['dia'] == date.today().isoformat() for f in plano['feitas']),
        'trava': {'motivo': plano['perfil']['atrapalha']},
        'travas': TRAVAS,
    }


def semanas(plano, desde=None):
    """O calendário: semanas de segunda a domingo, com os dias de folga também.

    desde: a tela começa nesta semana; o arquivo traz também o que já passou.
    """
    if not plano['dias']:
        return []
    primeiro = desde or date.fromisoformat(min(plano['dias']))
    ultimo = date.fromisoformat(max(plano['dias']))
    segunda = min(primeiro, date.today())
    segunda -= timedelta(days=segunda.weekday())
    saida = []
    while segunda <= ultimo:
        dias = [segunda + timedelta(days=i) for i in range(7)]
        saida.append(
            [
                {
                    'dia': d.isoformat(),
                    'nome': DIAS[d.weekday()],
                    'hoje': d == date.today(),
                    'tarefas': plano['dias'].get(d.isoformat(), []),
                }
                for d in dias
            ]
        )
        segunda += timedelta(weeks=1)
    return saida


# ---------- levar para o Excel, o Word ou o PDF ----------


def em_markdown(materia):
    plano = materia['plano']
    perfil = plano['perfil']
    prova = (
        f'{date.fromisoformat(perfil["data"]):%d/%m/%Y}' if perfil['data'] else 'sem data marcada'
    )
    linhas = [
        f'# Plano de estudo {"do" if materia["enem"] else "de"} {materia["nome"]}',
        '',
        f'Prova: {prova}. Estudo: {perfil["minutos"]} minutos por dia, '
        f'{len(perfil["dias"])} dias por semana.',
        '',
        '| Semana | Data | Dia | O que fazer | Minutos | Feito |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for n, semana in enumerate(semanas(plano), 1):
        for d in semana:
            for t in d['tarefas']:
                faz = t['faz'] + (f': {t["tema"]}. {t["passo"]}' if t.get('tema') else '')
                faz = faz.replace('|', '/').replace('\n', ' ')
                dia = date.fromisoformat(d['dia'])
                feito = 'sim' if t['feita'] else ''
                linhas.append(
                    f'| {n} | {dia:%d/%m/%Y} | {d["nome"]} | {faz} | {t["minutos"]} | {feito} |'
                )
    return '\n'.join(linhas) + '\n'


def vira_arquivo(qual, formato):
    materia = abre_em_dia(qual)
    if not materia.get('plano'):
        raise ValueError('Monte o plano primeiro.')
    return arquivos.cria(formato, em_markdown(materia))


# ---------- o pedido que vem da conversa ----------


PALAVRAS_DO_DIA = ('segunda', 'terca', 'quarta', 'quinta', 'sexta', 'sabado', 'domingo')
PALAVRAS_DA_AREA = {
    'Matemática': r'matematica|\bcontas?\b|\bmat\b',
    'Linguagens': r'portugues|linguagens|literatura|interpretacao',
    'Ciências Humanas': r'humanas|historia|geografia|filosofia|sociologia',
    'Ciências da Natureza': r'natureza|fisica|quimica|biologia|ciencias',
}


def ja_disse(pedido):
    """O que ela já contou na conversa não se pergunta de novo: dias, tempo e o que é difícil."""
    liso = limpa(pedido)
    disse = {}
    if re.search(r'fi(?:m|ns) de semana', liso):
        disse['dias'] = [5, 6]
    elif re.search(r'todo dia|todos os dias|por semana inteira', liso):
        disse['dias'] = list(range(7))
    elif dias := [i for i, d in enumerate(PALAVRAS_DO_DIA) if re.search(rf'\b{d}s?\b', liso)]:
        faixa = re.search(r'segunda(?:-feira)? a (sexta|sabado)', liso)
        disse['dias'] = list(range(PALAVRAS_DO_DIA.index(faixa[1]) + 1)) if faixa else dias
    if tempo := re.search(r'(\d{1,3})\s*(h\b|hs\b|hrs?\b|horas?|min)', liso):
        minutos = int(tempo[1]) * (1 if tempo[2].startswith('min') else 60)
        if 10 <= minutos <= 300:
            disse['minutos'] = minutos
    if parte := re.search(r'(?:dificul|dificil|mal em|ruim em|nao sei|medo de).{0,80}', liso):
        dificeis = [a for a, padrao in PALAVRAS_DA_AREA.items() if re.search(padrao, parte[0])]
        if dificeis:
            disse['dificeis'] = dificeis
    return disse


def materia_do_pedido(pedido, materias, tem_enem):
    """'monte um plano para o ENEM' -> qual matéria abrir. {'id'}, {'enem': True} ou {'nova': True}."""
    liso = f' {limpa(pedido)} '
    for m in materias:
        if f' {limpa(m["nome"])} ' in liso.replace(',', ' ').replace('.', ' ').replace('?', ' '):
            return {'id': m['id']}
    if 'enem' in liso or 'vestibular' in liso:
        return {'enem': True, 'baixado': tem_enem}
    return {'id': materias[0]['id']} if len(materias) == 1 else {'nova': True}
