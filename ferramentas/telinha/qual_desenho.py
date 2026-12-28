"""Descobre, sem IA, que desenho ajuda a explicar uma conta.

    qual_desenho('quanto é 150 dividido por 5', '')  ->  {'desenho': 'divisao', 'conta': '150/5'}
    qual_desenho('que dia é 12/5?', '')              ->  None

Primeiro olha a pergunta da pessoa. Se ela não escreveu a conta ("tenho 150 reais para 5 amigos"),
olha a resposta, e só aceita a conta se os números dela estiverem na pergunta.
Na dúvida, não desenha: desenho errado ensina errado, e a falta de desenho só deixa como está.
O desenho confere tudo de novo antes de aparecer (Desenhos.valida, em desenhos.js).
"""

import re
import unicodedata

N = r'\d+(?:\.\d{3})*(?:,\d+)?'  # 150, 1.250 e 2,5
SO = r'(?<![\d.,/:x-])'  # o número começa aqui: não é pedaço de data, hora, placar ou outro número
FIM = r'(?![\d/:]|[.,]\d)'
TERMO = rf'(?:{N}\s*\*?\s*x|x|{N})'
LADO = rf'-?\s*{TERMO}(?:\s*[+-]\s*{TERMO})*'

FUNCAO = re.compile(rf'(?:\by|f\s*\(\s*x\s*\))\s*=\s*({LADO})(?![\w=])')
REGRA = re.compile(rf'(?<![\w=,.])(-?\s*(?:{N}\s*)?x\s*[+-]\s*{N}|-?\s*{N}\s*x)(?![\w=]|\s*=)')
EQUACAO = re.compile(rf'(?<![\w=,.])({LADO})\s*=\s*({LADO})(?![\w=]|[.,]\d)')
PORCENTO = re.compile(
    rf'{SO}({N})\s*(?:%|por cento)\s*(?:de desconto\s*)?(?:de|do|da|em|sobre)\s*(?:r\$\s*)?({N}){FIM}'
)
SO_PORCENTO = re.compile(
    rf'^\W*(?:o que (?:e|significa|quer dizer)|quanto e|como e)?\s*({N})\s*(?:%|por cento)\W*$'
)
DIVIDE = re.compile(rf'{SO}({N})\s*(?:÷|dividid[oa]s?\s+(?:por|em|entre|para|pra))\s*({N}){FIM}')
DIVIDIR = re.compile(
    rf'\b(?:divid\w+|repart\w+)\s+(?:o\s+|a\s+)?({N})\s+(?:por|em|entre|para|pra)\s+({N}){FIM}'
)
VEZES = re.compile(rf'{SO}({N})\s*(?:×|\*|vezes)\s*({N}){FIM}')
XIS = re.compile(rf'{SO}({N})\s*x\s*({N}){FIM}(?!\s*x)')
MAIS = re.compile(rf'{SO}({N})\s*(?:\+|mais)\s*({N}){FIM}')
MENOS = re.compile(rf'{SO}({N})\s*(?:-|menos)\s*({N}){FIM}')
BARRA = re.compile(rf'{SO}(\d{{1,4}})\s*/\s*(\d{{1,2}}){FIM}')
DUAS = re.compile(
    rf'{SO}(\d{{1,2}})\s*/\s*(\d{{1,2}})\s*[^\d/]{{1,25}}?\s*(\d{{1,2}})\s*/\s*(\d{{1,2}}){FIM}'
)

# a pessoa está pedindo uma conta, e não contando uma história com números
PEDE_CONTA = re.compile(
    r'quanto\s+(?:e|da|fica|sao|vale)|quanto\b.*\?|calcul|resolv|\bconta\b|\barma|como\s+(?:faz|faco|se faz|divid|multiplic|som|calcul)'
    r'|nao sei (?:fazer|dividir|somar|multiplicar)|me (?:ensina|explica|ajuda)|tabuada|\bfaz\b|resultado'
)
PEDE_FRACAO = re.compile(
    r'frac|maior|menor|igual|equival|simplific|metade|o que (?:e|significa)|significa|me explica|pinte|entend'
)
FALA_DE_FUNCAO = re.compile(r'func|grafico|\breta\b|regra')
# com estas palavras por perto, "12/5", "3 x 1" e "2020-2024" não são conta
DATA = re.compile(
    r'\bdia\b|\bdata\b|\bate\b|prazo|venc|nasc|feriad|anivers|quando|\bhoje\b|amanha|semana|\bmes\b|\bano\b|agend|marca'
    r'|\b(?:janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b'
    r'|\d\s*/\s*\d+\s*/\s*\d'
)
PLACAR = re.compile(
    r'jogo|placar|ganhou (?:de|por|do|da)|venceu|perdeu|empat|\bgols?\b|\btime\b|partida|campeonato|\bcopa\b'
    r'|\bfoto\b|metros?\b|\bcm\b|polegad|\btela\b'
)


def simples(texto):
    """Minúsculas, sem acento e com um só tipo de traço: 'Divisão — 3 × 4' vira 'divisao - 3 × 4'."""
    sem_acento = unicodedata.normalize('NFD', str(texto or '').lower())
    limpo = ''.join(letra for letra in sem_acento if not unicodedata.combining(letra))
    return re.sub(r'[−–—]', '-', limpo)


def numero(texto):
    return float(texto.replace('.', '').replace(',', '.'))


def inteiro(texto):
    valor = numero(texto)
    return int(valor) if valor == int(valor) else None


def numeros_de(texto):
    return {numero(n) for n in re.findall(N, texto)}


# ---------- cada desenho: devolve o pedido ou None ----------


def funcao(texto, _pede):
    achado = FUNCAO.search(texto)
    if not achado and FALA_DE_FUNCAO.search(texto):
        achado = REGRA.search(texto)
    if achado and 'x' in achado[1]:
        return {'desenho': 'funcao', 'conta': re.sub(r'\s', '', achado[1])}
    return None


def equacao(texto, _pede):
    for achado in EQUACAO.finditer(texto):
        esquerda, direita = achado[1], achado[2]
        if 'x' not in esquerda + direita:
            continue  # "2 + 3 = 5" não tem número escondido
        return {'desenho': 'equacao', 'conta': re.sub(r'\s', '', f'{esquerda}={direita}')}
    return None


def porcentagem(texto, _pede):
    achado = PORCENTO.search(texto)
    if achado:
        parte, total = achado[1], achado[2]
    else:
        achado = SO_PORCENTO.match(texto)  # "o que é 25%": 25 de cada 100
        if not achado:
            return None
        parte, total = achado[1], '100'
    if (
        inteiro(parte) is None
        or not 0 <= inteiro(parte) <= 100
        or not 0 < numero(total) <= 1_000_000
    ):
        return None
    return {'desenho': 'porcentagem', 'conta': f'{parte}% de {total}'}


def divisao(texto, _pede):
    achado = DIVIDE.search(texto) or DIVIDIR.search(texto)
    return reparte(achado[1], achado[2]) if achado else None


def reparte(tudo, grupos):
    a, b = inteiro(tudo), inteiro(grupos)
    if a is None or b is None or b < 1 or not 1 <= a <= 99_999:
        return None
    if a <= 9_999 and b <= 10:
        return {'desenho': 'divisao', 'conta': f'{a}/{b}'}
    # repartir em mais de 10 grupos não cabe em bolinhas: vai de conta armada
    return {'desenho': 'conta', 'conta': f'{a}/{b}'} if b <= 99 else None


def conta(texto, pede):
    achado = VEZES.search(texto)
    if not achado and pede and not PLACAR.search(texto):
        achado = XIS.search(texto)  # "47x36" só é conta se ela pediu conta: "3x1" pode ser placar
    if achado:
        a, b = inteiro(achado[1]), inteiro(achado[2])
        cabe = a is not None and b is not None and max(a, b) <= 99_999 and min(a, b) <= 99
        return {'desenho': 'conta', 'conta': f'{a}x{b}'} if cabe else None
    achado = MAIS.search(texto)
    sinal = '+'
    if not achado and pede and not DATA.search(texto):
        achado, sinal = MENOS.search(texto), '-'  # "2020-2024" e "26-12" não são conta
    if not achado:
        return None
    a, b = inteiro(achado[1]), inteiro(achado[2])
    if a is None or b is None or max(a, b) > 99_999 or (sinal == '-' and a < b):
        return None
    return {'desenho': 'conta', 'conta': f'{a}{sinal}{b}'}


def barra(texto, pede):
    """'3/4' pode ser fração, divisão ou o dia 3 de abril. Só desenha se o resto da frase disser qual."""
    if DATA.search(texto):
        return None
    duas = DUAS.search(texto)
    if (
        duas
        and PEDE_FRACAO.search(texto)
        and all(cabe_na_barra(duas[i], duas[i + 1]) for i in (1, 3))
    ):
        return {'desenho': 'fracao', 'conta': f'{duas[1]}/{duas[2]} e {duas[3]}/{duas[4]}'}
    achado = BARRA.search(texto)
    if not achado:
        return None
    cima, baixo = int(achado[1]), int(achado[2])
    if 'frac' in texto or (cima < baixo and PEDE_FRACAO.search(texto)):
        return (
            {'desenho': 'fracao', 'conta': f'{cima}/{baixo}'}
            if cabe_na_barra(cima, baixo)
            else None
        )
    if cima >= baixo and pede:
        return reparte(achado[1], achado[2])
    return None


def cabe_na_barra(cima, baixo):
    cima, baixo = int(cima), int(baixo)
    return 1 <= baixo <= 20 and cima <= baixo * 3


ORDEM = (funcao, equacao, porcentagem, divisao, conta, barra)


def acha(texto, pede=False):
    pede = pede or bool(PEDE_CONTA.search(texto))
    for tenta in ORDEM:
        pedido = tenta(texto, pede)
        if pedido:
            return pedido
    return None


def qual_desenho(pergunta, resposta=''):
    """O pedido para desenhar ({'desenho': ..., 'conta': ...}) ou None."""
    dela = simples(pergunta)
    # texto colado; ou derivada e integral, que não viram a conta armada de um pedaço
    quimica = re.search(r'->|→|⟶|\b[A-Z][a-z]?\d?[A-Z][a-z]?\d?\b.*\+', str(pergunta or ''))
    if (
        len(dela) > 400
        or quimica
        or re.search(r'\b(?:deriv[a-z]*|integral|integre|integrar)\b', dela)
    ):
        return None
    pedido = acha(dela)
    if pedido:
        return pedido
    if DATA.search(dela) or PLACAR.search(dela):  # "que dia é 12/5?": a resposta não muda isso
        return None
    # a conta que a resposta fez só vale se usa os números que a pessoa deu
    for linha in simples(resposta)[:3000].splitlines():
        pedido = acha(linha, pede='=' in linha)  # "1250 - 480 = 770" é conta feita
        if (
            pedido
            and len(numeros_de(pedido['conta'])) > 1
            and numeros_de(pedido['conta']) <= numeros_de(dela)
        ):
            return pedido
    return None
