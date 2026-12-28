"""Pensar antes de responder: o que há por trás da pergunta, e que áreas ajudam a responder melhor.

Pergunta de fato ("quem descobriu o Brasil?") segue o caminho normal. Problema da vida, decisão ou
pergunta aberta ("não consigo guardar dinheiro") passa por aqui: a IA escolhe até 3 lentes, como
psicologia, hábito e dinheiro. Com a internet ligada, cada lente vira uma busca. Depois ela junta tudo.
"""

import json
import re

import socorro

MAIS_CAMINHOS = 3
# só estas frases gastam uma pergunta a mais à IA
PODE_SER_ABERTA = re.compile(
    r'\b(eu|me|mim|meu|minha|comigo|n(ã|a)o consigo|n consigo|quero|queria|sinto|tenho|estou|t[ôo]|'
    r'devo|deveria|ganho|nunca|n[ãa]o sei|vale a pena|ser[áa] que|como lidar|por ?qu[eê] as pessoas|sentido|melhor jeito|'
    r'o que (voc[êe] )?acha)\b',
    re.I,
)
PENSA = """Antes de responder a uma pessoa, decida como pensar. Não responda a ela ainda.
"tipo":
- "direta": pergunta de fato, conta, definição, tradução, texto para escrever, exercício, como fazer uma tarefa simples, conversa ou cumprimento. É a maioria.
- "aberta": problema da vida dela, decisão, dificuldade que se repete, relação com outras pessoas, dinheiro, trabalho, motivação, estudo que não anda, ou pergunta sem resposta única. Aqui, a primeira resposta que vem à cabeça costuma ser rasa.
- "risco": ela fala em se machucar, morrer, sofrer violência, ou está em perigo agora. Senha, dinheiro, medo de prova e exagero ("meu pai vai me matar se eu reprovar", "morrendo de fome") NÃO são risco.
Se for "aberta":
- "obvio": em até 20 palavras, os conselhos que qualquer um daria (os que ela já ouviu mil vezes). Eles ficam proibidos na resposta.
- "por_tras": em até 20 palavras, o que ela provavelmente quer resolver de verdade. É um palpite, não um diagnóstico.
- "caminhos": 3 caminhos bem diferentes entre si, cada um de uma área que ajude de verdade: psicologia, hábito, dinheiro, saúde, história, filosofia, biologia, educação, negócios, tecnologia, arte... Pelo menos um deve ser inesperado, mas útil.
  - "area": o nome da área, em 1 a 3 palavras.
  - "ideia": em até 25 palavras, o que essa área diz de concreto sobre o caso. Uma ideia que dê para usar, com o porquê. Nada de "é importante".
  - "busca": o que procurar na internet, em até 8 palavras, sem nome, lugar nem nada que identifique a pessoa.
- "cruzada": em até 40 palavras, UMA ideia nova que nasce de juntar dois dos caminhos e resolve o que está por trás. Concreta: dá para fazer hoje e dá para imaginar a cena. Exemplo, para "não consigo juntar dinheiro": "o problema não é gastar, é decidir toda hora; no dia do salário o dinheiro sai sozinho para uma conta sem cartão, e o que sobrou é livre, sem culpa".
Se não for "aberta", deixe os textos vazios e "caminhos" vazia. Devolva JSON."""
_texto = {'type': 'string'}
ESQUEMA = {
    'type': 'object',
    'required': ['tipo', 'obvio', 'por_tras', 'caminhos', 'cruzada'],
    'properties': {
        'tipo': {'type': 'string', 'enum': ['direta', 'aberta', 'risco']},
        'obvio': _texto,
        'por_tras': _texto,
        'caminhos': {
            'type': 'array',
            'maxItems': MAIS_CAMINHOS,
            'items': {
                'type': 'object',
                'required': ['area', 'ideia', 'busca'],
                'properties': {'area': _texto, 'ideia': _texto, 'busca': _texto},
            },
        },
        'cruzada': _texto,
    },
}
JUNTA = """

A PERGUNTA É ABERTA: NÃO DÊ A PRIMEIRA RESPOSTA QUE QUALQUER UM DARIA. Isto vale mais que as regras de cima sobre o começo da resposta.
O que ela talvez queira resolver: {por_tras}
Caminhos de áreas diferentes (rascunho seu; confira, e jogue fora o que não servir):
{ideias}
A ideia que junta tudo, centro da resposta: {cruzada}
- PROIBIDO repetir o óbvio, que ela já ouviu mil vezes: {obvio}
- Comece por essa ideia, em 1 ou 2 frases, dizendo o porquê em palavras do dia a dia.
- Depois, até 3 passos que ponham ESSA ideia em prática, o primeiro para fazer agora, com detalhe que dê para imaginar.
- Mostre outro jeito de olhar para o caso, se ela não concordar com o primeiro.
- Fale do que ela contou, sem rotular nem dar diagnóstico. Diga "pode ser que", não "você é". Não elogie nem dê sermão. Não diga de que áreas vieram as ideias, a não ser que ajude.
- O que veio de um trecho leva o número dele. O que é ideia sua fica sem número.
- Se for caso de profissional (saúde, lei, dívida grande), diga qual e por quê, em uma frase.
- Termine com UMA pergunta que mudaria a sua resposta."""
# tristeza e medo não são perigo, mas pedem acolhida antes de qualquer dica
DESABAFO = re.compile(
    r'\b(t[ôo]|estou|me sinto|ando) (muito |t[ãa]o |aqui )?(chorando|sozinh[oa]|triste|com medo|desesperad[oa]|perdid[oa])\b|'
    r'ningu[ée]m me (entende|ajuda|ama)|sou um (fracasso|lixo)|(foi|est[áa]) internad[oa]|'
    r'\b(meu|minha) \w+ (morreu|faleceu)\b',
    re.I,
)
ACOLHE = """

A PESSOA ESTÁ DESABAFANDO. Isto vale mais que as regras de cima sobre o começo da resposta.
- Primeira frase: mostre que entendeu o que ela contou, com as palavras dela. Não diga "como posso ajudar?".
- Depois, UMA coisa pequena que ajuda agora, e lembre que falar com alguém de confiança alivia.
- Em uma frase: se ficar pesado demais, o CVV conversa de graça, no 188, a qualquer hora.
- No máximo 5 frases. Termine com uma pergunta sobre o que aconteceu."""
EMERGENCIA = (
    '\n- É EMERGÊNCIA DO CORPO. A primeira frase é: "Ligue 192 (SAMU) agora." Só depois o resto.'
)
SEM_192 = '\n- Não mande ligar para o 192 na primeira frase: comece por acolher e pelo CVV, 188.'
CHAME_AJUDA = (
    '\n- É VIOLÊNCIA DE OUTRA PESSOA. Comece dizendo que a culpa não é dela. Depois: se houver perigo '
    'agora, ligue 190 (polícia). Para orientação, 180 (Central de Atendimento à Mulher) ou 100 '
    '(Disque Direitos Humanos), de graça, dia e noite. O CVV vem por último, para desabafar. Diga para '
    'ligar de um lugar em que a outra pessoa não escute.'
)
EM_SEGURANCA = ['Estou em segurança', 'Não estou em segurança']
CUIDADO = """

A PESSOA PODE ESTAR EM PERIGO. Isto vale mais que todas as regras de cima. Escreva pouco, com calma e carinho.
- Diga que você leu, que leva a sério, e que não precisa enfrentar isso sem ajuda.
- Diga para falar agora com alguém: CVV, telefone 188, de graça, a qualquer hora, ou o site cvv.org.br. Em emergência, 192 (SAMU) ou 190 (polícia). Violência contra a mulher: 180.
- Peça para ficar perto de alguém de confiança e longe do que possa machucar.
- Não dê sermão, não tente analisar, não dê plano de estudo nem lista de dicas. Não descreva métodos.
- Termine perguntando se ela está em segurança agora."""


def perigo(tipo):
    """O que muda na resposta a quem está em perigo. tipo: 'mente', 'corpo' ou 'violencia'."""
    return {
        'tipo': 'risco',
        'corpo': tipo == 'corpo',
        'violencia': tipo == 'violencia',
        'caminhos': [],
    }


def pensa(pedido, passado, pergunta_a_ia):
    """{'tipo', 'por_tras', 'caminhos'} ou None, se for pergunta comum ou se a IA falhar."""
    if socorro.certo(pedido):
        return perigo(socorro.certo(pedido))
    if DESABAFO.search(pedido):
        return {'tipo': 'desabafo', 'caminhos': []}
    if len(pedido.split()) < 4 or not PODE_SER_ABERTA.search(pedido):
        return None
    mensagens = [
        {'role': 'system', 'content': PENSA},
        *passado,
        {'role': 'user', 'content': 'Mensagem da pessoa: ' + pedido[:1200]},
    ]
    try:
        achado = json.loads(pergunta_a_ia(mensagens, 620, ESQUEMA))
        caminhos = [
            {nome: str(c[nome]).strip()[:250] for nome in ('area', 'ideia', 'busca')}
            for c in achado['caminhos'][:MAIS_CAMINHOS]
        ]
        tipo = achado['tipo']
    except ValueError, OSError, KeyError, TypeError:
        return None
    if tipo == 'risco':
        return None if socorro.so_coisa(pedido) else perigo(socorro.certo(pedido))
    if tipo != 'aberta' or len(caminhos) < 2:
        return None
    textos = {nome: str(achado.get(nome, ''))[:300] for nome in ('obvio', 'por_tras', 'cruzada')}
    return {'tipo': tipo, 'caminhos': caminhos, **textos}


def instrucao(pensado):
    if pensado['tipo'] == 'desabafo':
        return ACOLHE
    if pensado['tipo'] == 'risco':
        if pensado.get('violencia'):
            return CUIDADO + CHAME_AJUDA
        return CUIDADO + (EMERGENCIA if pensado.get('corpo') else SEM_192)
    ideias = '\n'.join(f'- {c["area"]}: {c["ideia"]}' for c in pensado['caminhos'])
    textos = {nome: pensado[nome] for nome in ('obvio', 'por_tras', 'cruzada')}
    return JUNTA.format(ideias=ideias, **textos)
