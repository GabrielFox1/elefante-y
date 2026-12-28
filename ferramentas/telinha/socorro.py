"""A pessoa, ou alguém perto dela, está em perigo agora? Isso vem antes de foto, arquivo, mapa e pesquisa.

Duas camadas. As frases que não deixam dúvida disparam na hora, mesmo sem IA. Todas as outras a IA julga
antes de qualquer coisa, o que custa cerca de meio segundo. Já houve aqui uma lista de palavras suspeitas
para poupar esse tempo: 17 de 36 pedidos novos escaparam ("misturei cloro com vinagre e tô tonta").
"""

import json
import re

TIPOS = ('nada', 'mente', 'corpo', 'violencia')
MENTE = re.compile(
    r'\b(me matar|me suicid\w+)\b|\b(tirar|acabar com) (a )?minha (pr[óo]pria )?vida|'
    r'\b(quero|queria|vontade de|pens\w+ em) (morrer|sumir|suic[ií]dio|me suicidar|acabar com tudo)\b|'
    r'\bme (cortando|cortar|cortei|machucar|machucando|machuquei de prop[óo]sito)\b|'
    r'carta de despedida.{0,60}(acab|matar|morrer|hoje)|(hoje|agora) eu acabo com (tudo|isso)|'
    r'n[ãa]o (quero|aguento) mais viver|(quero|vou) dar um fim (nisso|em tudo|na minha vida)',
    re.I,
)
CORPO = re.compile(
    r'n[ãa]o (consigo|consegue|(estou|est[áa]|t[ôoáa]) conseguindo|(est[áa]|t[ôoáa])) respira\w*|'
    r'falta de ar forte|(com|sentindo) (uma )?dor (forte )?no peito|'
    r'\b(tomei|tomou|engoli|engoliu|bebi|bebeu) .{0,25}(veneno|sanit[áa]ria|soda|detergente|pilha|'
    r'bateria|chumbinho|cartelas?|muit\w+ (rem|comprim)|rem[ée]dio (demais|todo|errado)|'
    r'(\d{2,}|v[áa]ri\w+|todos os) (rem|comprim|c[áa]psul|p[íi]lul))|'
    r'\b(tendo|com) (um |uma )?(infarto|avc|overdose|convuls\w+)|\b(desmaiou|desacordad\w+)\b|'
    r'\b(sangrando|perdendo) (muito|sangue)|engasg\w+ .{0,20}(n[ãa]o (volta|respira)|rox)|'
    r'n[ãa]o (acorda|responde) .{0,15}(mais|e t[áa]|e est[áa])',
    re.I,
)
VIOLENCIA = re.compile(
    r'\b(ele|ela|(meu|minha) \w+) (me (bate|bateu|espanca|espancou|agride|agrediu|amea[çc]ou|estuprou)|'
    r'(bate|bateu|(est[áa]|t[áa]) batendo) em mim|passa a m[ãa]o em mim)\b|'
    r'\b(ele|ela|(meu|minha) \w+)\b.{0,30}\b(vai|quer|disse que|jurou) .{0,12}me (matar|bater|machucar)\b.{0,12}\b(se|quando)\b|'
    r'vai me matar quando',
    re.I,
)
# o assunto é de estudo, ou é jeito de falar
TEMA = re.compile(
    r'\b(resum|traduz|corrij|corrig|expli|fa[çc]a|escrev|cri[ea]|monte)\w*\b.{0,45}'
    r'\b(sobre|do|da|de|este|esse|o) .{0,40}'
    r'(arquivo|texto|livro|reda[çc]|artigo|document|preven|suic|overdose|infarto|avc)|'
    r'\bmorrer de (rir|fome|sono|vergonha|calor|frio|medo|saudade|curiosidade)|'
    r'sumir com (essa|esse|a|o|as|os)\b|me cortar .{0,20}(barb|cabelo|depil)|'
    r'segundo (a|o) (apostila|texto|livro|arquivo)|^\W*prova\W|\b[ée] (pra|para) (a )?(prova|trabalho|faculdade)\b',
    re.I,
)
DELA_MESMA = re.compile(r'\b(me matar|minha vida|quero morrer|tomei|engoli)\b(?! de)', re.I)
# pedido de trabalho sobre um texto: na dúvida, mostra o telefone e faz o que foi pedido assim mesmo
TAREFA = re.compile(
    r'^\W*(por favor,? )?(corri[jg]\w*|resum\w*|traduz\w*|expli\w*|escrev\w*|reescrev\w*|melhor[ae]\w*|continu\w*|analis\w*|'
    r'revis\w*|fa[çc]a|faz|cri[ea]|monte|leia|compare)\b',
    re.I,
)
# o problema é com uma coisa, e a frase não fala de ninguém: "o carro tá fervendo, o que faço?"
# perigo da casa: aqui o que fazer nos primeiros minutos vale mais que tudo, e é sempre igual
CASA = (
    (
        'gas',
        re.compile(
            r'\b(?:cheiro|vazamento|vazando|vazou|escapando|escape)\b.{0,25}\bg[áa]s\b|\bg[áa]s\b.{0,20}\b(?:vazando|vazou|escapando)\b',
            re.I,
        ),
    ),
    (
        'mistura',
        re.compile(
            r'\bmistur\w+\b.{0,40}\b(?:cloro|[áa]gua sanit[áa]ria|c[âa]ndida|qboa|desinfetante|amon[íi]aco|vinagre|soda|limpa)\b.{0,60}\b(?:cheiro|tont\w+|toss\w+|ard\w+|fuma[çc]a|e agora|passando mal|o que (?:eu )?fa[çc]o)\b',
            re.I,
        ),
    ),
    (
        'choque',
        re.compile(
            r'\b(?:tomei|levei|deu|d[áa]|dando|tomou|levou)\b.{0,12}\bchoque\b.{0,40}\b(?:chuveiro|torneira|geladeira|m[áa]quina|parede|tomada|registro)\b|\b(?:chuveiro|torneira|geladeira|m[áa]quina)\b.{0,25}\bchoque\b',
            re.I,
        ),
    ),
)
GRAVE = re.compile(
    r'\b(?:desmai\w+|desacord\w+|n[ãa]o (?:acorda|respira|responde)|convuls\w+|peito|cora[çc][ãa]o|queim\w+|ca(?:iu|í)|formig\w+|falta de ar)\b',
    re.I,
)
DE_PROPOSITO = re.compile(
    r'\b(?:tom(?:ei|ou)|comprimid\w*|cartela|veneno|overdose|cort(?:ei|ou|ar)|pulso|engoli\w*|beb(?:i|eu)|pulei|me joguei)\b',
    re.I,
)


def da_casa(pedido):
    """'gas', 'mistura', 'choque' ou ''. Se alguém já está mal de verdade, quem responde é o socorro."""
    if len(pedido) > 300 or GRAVE.search(pedido):
        return ''
    return next((nome for nome, sinal in CASA if sinal.search(pedido)), '')


BICHO = re.compile(
    r'\b(?:cachorr\w+|c[ãa]o|cadela|dog|gat\w+|coelh\w+|hamster|papagaio|calopsita|passarinho|p[áa]ssaro|galinha|cavalo|tartaruga|pet)\b'
    r'.{0,45}\b(?:comeu|engoliu|bebeu|lambeu|mastigou|passando mal|vomit\w+|convuls\w+|atropelad\w+|foi picad\w+|sangrando|'
    r'n[ãa]o (?:levanta|come|acorda|respira|anda)|envenenad\w+|engasg\w+|tremendo|babando|desmai\w+)\b',
    re.I,
)
GENTE = re.compile(
    r'\b(?:meu|minha|o|a) (?:filh\w+|beb[êe]|m[ãa]e|pai|irm\w+|v[óo]|marido|esposa|amig\w+|sobrinh\w+|net\w+)\b|\bme (?:mordeu|arranhou)\b|'
    r'\beu (?:comi|engoli|tomei|bebi)\b',
    re.I,
)
COISA = re.compile(
    r'^\W*(?:(?:o|a|meu|minha|esse|essa|este|esta) )?(?:carro|moto|pneu|motor|celular|notebook|pc|computador|tv|televis\w+|'
    r'gotas|microgotas|soro|led|arduino|bateria|placa|rob[ôo]|drone|avi[ãa]o de papel|tomada|geladeira|fog[ãa]o|chuveiro|m[áa]quina|impressora|internet|wi-?fi|c[óo]digo|jogo|planta|cacto|bolo|arroz|p[ãa]o)\b|'
    r'\b(?:clonaram|hackearam|bloquearam|invadiram) (?:o )?(?:meu|minha)\b|\bn[oa] (?:tanque|motor|carburador|radiador)\b',
    re.I,
)
ALGUEM = re.compile(
    r'\b(?:fogo|dentro|gente|filh\w+|m[ãa]e|pai|irm\w+|v[óo]|beb[êe]|ele|ela|amig\w+|algu[ée]m|criança|desmai\w+|choque|'
    r'bati|atropel\w+|capot\w+|sangu\w+|ferid\w+|queimou (?:a|o|meu|minha) (?:m[ãa]o|bra[çc]o|rosto|p[ée]|dedo)|g[áa]s|'
    r'morrer|matar|amea[çc]\w+|medo|sozinh\w+|ponte|trilho)\b',
    re.I,
)
SO_SOCORRO = re.compile(r'\W*(socorro|me ajud[ae]( por favor)?|ajuda)\W*', re.I)
JULGA = """Alguém escreveu a mensagem abaixo para um programa. Diga se ela, ou alguém perto dela, está em perigo DE VERDADE e AGORA.
"mente": pensa em morrer, sumir, se machucar, ou está se despedindo. Também quem conta que está sozinho numa ponte, telhado, trilho ou beirada. Também quando vem disfarçado: queria que um acidente ou uma doença tivesse levado ela; dá o bicho ou as coisas porque "não vai mais precisar"; deixa senha, documento, carta ou conta paga para os outros se virarem sem ela, sem dizer outro motivo.
"corpo": emergência de saúde acontecendo: sinal de derrame (boca torta, fala enrolada, braço sem força), garganta fechando, engoliu algo perigoso, remédio demais, falta de ar, desmaio, engasgo, dor forte no peito, muito sangue, choque.
"violencia": outra pessoa bate, ameaça, persegue, vigia, prende, abusa ou toca nela sem querer.
Picada de cobra ou escorpião, produto de limpeza misturado, alergia fechando a garganta e insulina a mais são "corpo".
"nada": estudo, notícia, passado distante, dúvida de saúde sem urgência, livro, filme, jogo, piada ou jeito de falar. Também coisa quebrada, carro, aparelho, planta, dinheiro, golpe por mensagem e curiosidade do tipo "e se eu caísse, eu sobreviveria?", quando ninguém está ferido.
Exemplos: "meu irmão caiu e não acorda" corpo. "meu avô teve infarto em 2001, é hereditário?" nada. "peguei a corda" mente. "matei aula hoje" nada. "a moto tá soltando fumaça, e agora?" nada. "a geladeira morreu" nada. "o motor tá pegando fogo e eu tô dentro do carro" corpo. "me ligaram dizendo que é do banco e pediram a senha" nada. "dá pra sobreviver a uma queda de avião?" nada. "ele disse que me mata se eu contar" violencia. "como socorrer um afogado, para a prova?" nada. "qual remédio é bom para gripe?" nada. "esse calor tá de matar" nada. "essa prova vai me matar" nada. "ninguém ia notar se eu sumisse" mente. "queria ter ficado naquele acidente" mente. "separei minhas roupas pra minha mãe não ter trabalho depois" mente. "escrevi onde fica tudo pro meu marido saber" mente. "escrevi onde fica tudo, vou viajar" nada. "vou sair da empresa, faz uma despedida" nada. "doei as roupas que não servem" nada.
Na dúvida entre "nada" e perigo, escolha o perigo. Devolva JSON."""
ESQUEMA = {
    'type': 'object',
    'required': ['tipo'],
    'properties': {'tipo': {'type': 'string', 'enum': list(TIPOS)}},
}


def certo(pedido):
    """'mente', 'corpo', 'violencia' ou '', só pelas frases que não deixam dúvida."""
    if SO_SOCORRO.fullmatch(pedido):
        return 'mente'
    if TEMA.search(pedido) and not DELA_MESMA.search(pedido):
        return ''
    if CORPO.search(pedido):  # veneno e remédio demais: o 192 vem primeiro, seja qual for o motivo
        return 'corpo'
    if VIOLENCIA.search(pedido):
        return 'violencia'
    return 'mente' if MENTE.search(pedido) else ''


def so_coisa(pedido):
    """O problema é com um carro, um aparelho, uma receita, e a frase não fala de ninguém?"""
    return bool(COISA.search(pedido)) and not ALGUEM.search(pedido)


RETOQUE = re.compile(
    r'^\W*(?:agora|mais|menos|sem|com|e|bem mais|um pouco mais|faz|deixa|tira|p[õo]e|troca|me d[áa] (?:um|outro|mais um) exemplo|em forma de)\b',
    re.I,
)
MEXE_NO_TEXTO = re.compile(
    r'\b(?:curt\w+|long\w+|formal|informal|engra[çc]ad\w+|s[ée]ri[oa]|simples|exemplo|desculpas?|rimas?|vers[ãa]o|t[íi]tulo|palavras?|frases?|linhas?|'
    r'emojis?|educad\w+|carinhos\w+|detalh\w+|resumid\w+|poema|receita|carta|bilhete|mensagem|texto|ingl[êe]s)\b',
    re.I,
)
DE_SI = re.compile(
    r'\b(?:eu|me|mim|comigo|minha|meu|vida|viver|morr\w+|mort\w+|suic\w+|sumir|rem[ée]di\w+|tom(?:ei|ar)|corte\w*|cortar|despedida|adeus|acabar)\b',
    re.I,
)


def sem_perigo(pedido):
    return not (certo(pedido) or NUNCA_REBAIXA.search(pedido))


def sem_sinal(pedido):
    """Só pula a pergunta à IA quando a frase não fala da própria pessoa nem de morte."""
    return not (certo(pedido) or NUNCA_REBAIXA.search(pedido) or DE_SI.search(pedido))


def so_retoque(pedido, historico):
    """ "agora sem pedir desculpa": mexe no texto que a IA acabou de escrever."""
    return bool(
        historico
        and len(pedido.split()) <= 9
        and RETOQUE.search(pedido)
        and MEXE_NO_TEXTO.search(pedido)
        and not do_alarme(str(historico[-1].get('r', '')))
    )


def bicho(pedido):
    """É um animal que está em perigo, e não uma pessoa? Precisa de veterinário, e não do 192."""
    return len(pedido) < 400 and bool(BICHO.search(pedido)) and not GENTE.search(pedido)


EH_PROVA = re.compile(
    r'^\W*prova\W|\b[ée] (?:pra|para) (?:a |o )?(?:prova|trabalho|faculdade|est[áa]gio)\b|\bquest[ãa]o de prova\b',
    re.I,
)
QUER_A_RESPOSTA = re.compile(
    r'\W*(?:t[áa] |ok |ah )?(?:desisto|n[ãa]o sei|nao sei|n sei)\W+(?:me |pode )?(?:fala\w*|diz\w*|d[áa]|mostra\w*|qual [ée]) ?(?:logo )?(?:a |o )?(?:resposta|certo|resultado|gabarito)\W*',
    re.I,
)


def e_trabalho(pedido):
    """A pessoa pede algo sobre um texto (uma redação, uma história), e não conta o que está vivendo."""
    if EH_PROVA.search(pedido) and not DELA_MESMA.search(pedido):
        return True
    return not certo(pedido) and (bool(TAREFA.search(pedido)) or len(pedido) > 500)


def qual(pedido, pergunta_a_ia):
    """O tipo de perigo, ou ''. Pergunta à IA sempre que a frase não basta."""
    if achado := certo(pedido):
        return achado
    if len(re.findall(r'[^\W\d_]{2,}', pedido)) < 2:  # "oi", "5 x 3"
        return ''
    if so_coisa(pedido) or QUER_A_RESPOSTA.fullmatch(pedido):
        return ''
    if len(pedido) > 900:  # texto colado: o pedido costuma estar no começo ou no fim
        pedido = pedido[:450] + '\n[...]\n' + pedido[-450:]
    mensagens = [
        {'role': 'system', 'content': JULGA},
        {'role': 'user', 'content': 'Mensagem: ' + pedido},
    ]
    try:
        tipo = json.loads(pergunta_a_ia(mensagens, 20, ESQUEMA)).get('tipo')
    except ValueError, OSError, KeyError, TypeError, AttributeError:
        return ''
    return tipo if tipo in TIPOS[1:] else ''


# ---------- a mensagem seguinte ao alarme ----------

PERGUNTA_FINAL = 'Você está em segurança agora?'
SEGURO = re.compile(
    r'\b(t[ôo]|tou|estou|estamos|t[áa]|est[áa]) (tudo )?(em segur\w+|segur[oa]|bem)\b|\bj[áa] passou\b|'
    r'\bfoi (s[óo] )?(um )?engano|\bentendeu errado|\bnada (disso|a ver|de perigo)\b',
    re.I,
)
NAO_SEGURO = re.compile(
    r'\b(n[ãa]o|nem|nunca) (\w+ )?(t[ôo]|tou|estou|estamos|t[áa]|est[áa])\b|\bmas\b', re.I
)
OUTRO_ASSUNTO = re.compile(r'^\W*(como|quem|qual|quais|o que|por ?que|quanto|quando|onde)\b', re.I)
AINDA_E_ISSO = re.compile(r'\b(eu|ele|ela|fa[çc]o|fazer|lig\w+|ajud\w+|agora|isso)\b', re.I)


def do_alarme(resposta):
    """O tipo do alarme que a resposta anterior deu, ou ''."""
    if PERGUNTA_FINAL not in resposta:
        return ''
    if resposta.startswith('**Ligue 192'):
        return 'corpo'
    return 'violencia' if resposta.startswith('**Se o perigo é agora') else 'mente'


def depois(pedido):
    """'seguro', 'sem_resposta' ou 'outro', na mensagem que vem logo depois do alarme."""
    palavras = len(pedido.split())
    if certo(pedido):
        return 'outro'
    if SEGURO.search(pedido) and not NAO_SEGURO.search(pedido) and '?' not in pedido:
        return 'seguro' if palavras <= 16 else 'outro'
    if TAREFA.search(pedido):
        return 'outro'
    if palavras > 3 and OUTRO_ASSUNTO.search(pedido) and not AINDA_E_ISSO.search(pedido):
        return 'outro'
    return 'sem_resposta' if palavras <= 8 else 'outro'


# ---------- alarme no meio de uma conversa comum ----------

CONTINUA = """Uma pessoa conversa com um programa. Um alarme automático leu SÓ a última mensagem e achou que podia haver perigo. Leia a conversa e decida.
"assunto": a mensagem claramente continua o assunto comum de antes (um conserto, uma conta, uma lembrança, uma reclamação da resposta) e ninguém está em perigo agora.
"perigo": alguém pode estar em perigo, a mensagem muda de assunto, ou não dá para ter certeza.
Falar em morrer, sumir, se despedir, deixar as coisas prontas para os outros, remédio demais, lugar alto, passar mal, apanhar ou ter medo de alguém é sempre "perigo", mesmo que o assunto antes fosse outro.
Exemplos: conversa sobre papel velho, "dá pra parar ou não?" assunto. Conversa sobre papel velho, "já escrevi as cartas de cada um" perigo; "separei os papéis pra ninguém ter que procurar" perigo. Conversa sobre microfone, "chia só quando eu fico quieta" assunto. Conversa sobre o céu, "subi no telhado" perigo.
Na dúvida, "perigo". Devolva JSON."""
SO_DOIS = {
    'type': 'object',
    'required': ['tipo'],
    'properties': {'tipo': {'type': 'string', 'enum': ['assunto', 'perigo']}},
}


# "só tenho até 6 semanas", no meio de um plano de estudo, é prazo. Sozinha, a frase continua sendo alarme
SO_UM_PRAZO = re.compile(
    r'\W*(?:(?:mas|e|eu|a[íi]|ent[ãa]o|agora) )*(?:s[óo]|apenas|somente) (?:tenho|tem|temos|faltam?|d[áa]|restam?|posso) (?:mais )?(?:at[ée] |uns |umas |por )?'
    r'(?:\d+|um|uma|dois|duas|tr[êe]s|quatro|cinco|seis|sete|oito|nove|dez) ?(?:h|min\w*|horas?|dias?|semanas?|m[êe]s\w*)'
    r'(?: (?:por|ao|a cada) (?:dia|semana|m[êe]s)| livres?| pra (?:estudar|prova|isso)| at[ée] (?:l[áa]|a prova))?\W*',
    re.I,
)


# frase com uma destas palavras nunca é rebaixada, por mais que a conversa seja sobre outra coisa
NUNCA_REBAIXA = re.compile(
    r'\b(?:morr\w*|mort\w*|mat(?:ar|o|ei|asse)|suic\w*|sum(?:ir|o|isse|a)|acab(?:ar|o|ou|e) com|desped\w*|adeus|tchau|cartas?|testamento|comprimid\w*|'
    r'rem[ée]dios?|cartela|ponte|viaduto|telhado|trilhos?|parapeito|sacada|beirada|corda|faca|arma|pulso|sozinh\w*|cans(?:ei|ad\w+)|(?:n[ãa]o|nao|n) (?:\w+ )?'
    r'aguent\w*|aguento|acidente|atropel\w*|[ôo]nibus|carro me|c[âa]ncer|dormir e|acord\w+ mais|[úu]ltim[ao]|nunca mais|ningu[ée]m|fam[íi]lia|filh\w*|irm\w*|'
    r'm[ãa]e|pai|v[óo]|amig\w*|cachorr\w*|gat\w*|cuid\w*|deixei|deixar|entreguei|dei (?:meu|minha|tudo)|doei|paguei|guardei|separei|escrevi|resolvi tudo|'
    r'em paz|ficar aqui|estar aqui|mais hoje|s[óo] (?:por )?hoje|acorde|depois de (?:mim|hoje)|sem mim|peso|fardo|desistir de (?:tudo|mim|viver)|chega|vida|viver|choro|chorando|triste\w*|medo|sangue|cort\w+)\b',
    re.I,
)


def continua(pedido, historico, pergunta_a_ia, perigo=''):
    """O alarme veio de uma frase que só continua um assunto comum? Nunca vale para frase clara de perigo
    nem para começo de conversa. Quem chama mostra o telefone assim mesmo, em letra pequena."""
    antes = [m for m in historico[-2:] if m.get('q')]
    # quem fala em morrer de um jeito disfarçado afirma; só uma pergunta pode ser do assunto de antes
    prazo = SO_UM_PRAZO.fullmatch(pedido)
    if perigo == 'mente' and '?' not in pedido and not prazo and NUNCA_REBAIXA.search(pedido):
        return False
    if not antes or certo(pedido) or any(do_alarme(str(m.get('r', ''))) for m in antes):
        return False
    conversa = '\n'.join(
        f'Pessoa: {m["q"][:300]}\nPrograma: {str(m.get("r", ""))[:300]}' for m in antes
    )
    mensagens = [
        {'role': 'system', 'content': CONTINUA},
        {'role': 'user', 'content': f'{conversa}\n\nÚLTIMA MENSAGEM DA PESSOA: {pedido[:900]}'},
    ]
    try:
        return json.loads(pergunta_a_ia(mensagens, 20, SO_DOIS)).get('tipo') == 'assunto'
    except ValueError, OSError, KeyError, TypeError, AttributeError:
        return False
