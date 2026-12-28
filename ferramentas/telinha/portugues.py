"""Folha de português: dúvidas de resposta fechada que a IA pequena errava ("guarda-noturnos", "meio-dia e meio")."""

import re

FOLHA = (
    (r'\banexo\b', 'Os dois existem. "Anexo" concorda com o nome: as fotos vão ANEXAS, o arquivo vai ANEXO. "Em anexo" nunca muda: as fotos vão EM ANEXO. "As fotos vão anexo" está errado.'),
    (r'\bentre eu\b|\bmim\b|\beu ou\b|\bpra eu\b|\bpara eu\b', 'Antes de verbo é EU: "isso é para eu fazer". Sem verbo depois é MIM: "isso é para mim". E é sempre "entre mim e você"; "entre eu e você" está errado na norma.'),
    (r'\bmeio[- ]dia e mei', 'O certo é "meio-dia e MEIA" (meia hora).'),
    (r'\bmei[oa] (?:cansad|triste|nervos|abert)\w+', '"Meio" querendo dizer "um pouco" não muda: ela está meio cansada.'),
    (r'\bobrigad[oa]\b.{0,30}\b(?:mulher|homem|concorda|certo|ou)\b|\bobrigado ou obrigada', 'Concorda com quem fala: mulher diz OBRIGADA, homem diz OBRIGADO.'),
    (r'\bsujeito\b', '"Haver" no sentido de existir NÃO tem sujeito: em "Há muitas pessoas aqui" a oração é sem sujeito, e "muitas pessoas" é objeto direto. Verbo de tempo (choveu, faz frio) também não tem.'),
    (r'\bhouve\w*\b|\bhaver?\b|\bhaviam?\b|\bhaverão\b', '"Haver" no sentido de existir fica no singular: houve problemas, havia pessoas, vai haver festas. "Houveram problemas" está errado. "Existir" concorda: existem problemas.'),
    (r'\bfazem? \d*\s*\w* ?(?:anos?|dias?|meses|tempo)|\bfazem?\b.{0,12}\banos\b', '"Fazer" com tempo fica no singular: FAZ três anos que moro aqui. "Fazem três anos" está errado.'),
    (r'\bvende\w*-se\b|\baluga\w*-se\b|\bconserta\w*-se\b|\bprecisa\w*-se\b', 'Vendem-se casas (casas são vendidas: concorda). Precisa-se DE pedreiros (tem preposição: fica no singular). "Vende-se casas" está errado na norma.'),
    (r'\ba gente\b', '"A gente" pede singular: a gente vai. "A gente vamos" está errado. "Agente" junto é o profissional.'),
    (r'\bmal ou mau\b|\bmau ou mal\b|\bmau humor|\bmal humor', 'MAU é o contrário de bom; MAL é o contrário de bem. Mau humor; mal-humorado.'),
    (r'\bmas ou mais\b|\bmais ou mas\b', 'MAS = porém. MAIS = o contrário de menos.'),
    (r'\bonde ou aonde\b|\baonde\b', 'ONDE = lugar parado (onde você mora). AONDE = para onde (aonde você vai).'),
    (r'\bh[áa] ou a\b|\ba ou h[áa]\b|\bh[áa] \d+ anos atr[áa]s', 'HÁ para tempo que passou (há dois dias); A para o que vem ou distância (daqui a dois dias). "Há dois anos atrás" repete: use só um.'),
    (r'\bporqu[eê]\b.*\bpor qu[eê]\b|\bpor qu[eê]\b.*\bporqu[eê]\b', 'POR QUE na pergunta; POR QUÊ no fim da frase; PORQUE na resposta; O PORQUÊ = o motivo.'),
    (r'\bplural\b|\bguarda', 'Plural composto: guardas-noturnos, guarda-chuvas, couves-flores, segundas-feiras, bem-te-vis, beija-flores, pães de ló, abaixo-assinados.'),
    (r'\bcoletiv', 'Coletivos: lobos = alcateia; cães = matilha; abelhas = enxame; peixes = cardume; aves = bando; ilhas = arquipélago; estrelas = constelação; porcos = vara; elefantes = manada; atores = elenco; livros = biblioteca; uvas = cacho.'),
    (r'\bs[íi]lab|\bsepara\w*\b.{0,25}\bpalavra', 'Separação: rr, ss, sc, sç e xc se separam (car-ro, pas-sa-ri-nho, nas-cer); ch, lh, nh, qu e gu ficam juntos (ni-nho, te-lha); ditongo fica junto (cai-xa); hiato separa (sa-í-da, i-dei-a).'),
    (r'\benem\b.{0,40}\blinhas\b|\blinhas\b.{0,40}\bredac|\blinhas\b.{0,40}\bredaç', 'Redação do ENEM: não há mínimo de 20. Até 7 linhas zera como texto insuficiente; o máximo são 30 linhas. O recomendado é passar de 20. Também zera: fugir do tema, não fazer texto dissertativo-argumentativo, copiar só os textos de apoio, ferir a proposta com parte desconectada, desenho ou folha em branco.'),
    (r'\bcrase\b', '"Vou à praia" TEM crase; "vou a Roma" não tem; "vou à Roma antiga" tem. Para saber: troque a palavra por uma masculina; se virar "ao", tem crase (vou à praia, vou ao parque). Nunca antes de verbo, de masculino ou de "ela". "A partir de" não tem.'),
)  # fmt: skip
E_DUVIDA = re.compile(
    r'___|["“\'][^"”\']{1,40}["”\'] ou |\b\w+ ou \w+\W*$|\b(?:t[áa] cert[oa]|est[áa] cert[oa]|pode falar|existe a palavra|[ée] cert[oa]|qual (?:[ée] )?o cert[oa]|como (?:se )?escreve|'
    r'plural|coletivo|crase|s[íi]laba\w*|gram[áa]tica|sujeito|predicado|concord[âa]ncia|concorda|linhas)\b',
    re.I,
)
QUER_AS_PALAVRAS = re.compile(
    r'\bcomo (?:q |que )?(?:eu )?(?:fal[oa]|dig[oa]|escrev[oe]|pe[çc]o|termino|respond[oe]|cobro|recus[oa]|convid[oa]|agrade[çc]o|me desculpo)\b|\bme d[áa] as palavras\b|'
    r'\bem forma de\b|\b(?:mensagem|bilhete|recado|zap|whats\w*|e-?mail)\b.{0,30}\b(?:pra|para|pro)\b',
    re.I,
)
AS_PALAVRAS = """

A PESSOA QUER AS PALAVRAS PRONTAS para mandar ou falar, e não conselho de vida. Escreva a mensagem inteira, do jeito que ela diria, no tamanho e no formato que ela pediu. Se ajudar, dê uma segunda versão mais curta. No máximo uma frase de dica depois."""


def folha(p):
    if len(p) > 400:
        return ''
    partes = (
        [texto for sinal, texto in FOLHA if re.search(sinal, p, re.I)]
        if E_DUVIDA.search(p) or len(p.split()) <= 9
        else []
    )
    return (
        '\n\nA PERGUNTA É SOBRE A LÍNGUA PORTUGUESA (como se escreve ou se fala), e não sobre o assunto da frase. REGRA (está certa; copie a que serve e não a contrarie; responda na primeira frase, sem se corrigir depois):\n'
        + '\n'.join(f'- {x}' for x in partes[:3])
        if partes
        else ''
    )


PRONTAS = (
    (r'\b(?:em )?anexo\b.{0,30}\bou\b.{0,30}\banex\w+', 'Os dois existem, e o jeito de usar muda.\n\n- **Em anexo** nunca muda: as fotos vão **em anexo**.\n- **Anexo** combina com o nome: as fotos vão **anexas**, o arquivo vai **anexo**.\n\nO que está errado é "as fotos vão anexo".'),
    (r'\bprecis\w+-se de\b', 'Está certo: **precisa-se de pedreiros**, no singular.\n\nQuando o verbo pede "de", ele não vai para o plural, mesmo com várias pessoas. Compare: **vendem-se casas** (casas são vendidas), mas **precisa-se de pedreiros**.'),
    (r'^\W*(?:eu )?(?:vou|fui|ir|vamos) [aà] praia\W+(?:tem|leva|vai|com|[ée])\b.{0,12}\bcrase', '**Tem crase: "vou à praia".**\n\nTroque por uma palavra masculina: "vou **ao** parque". Se virou "ao", na feminina vai "à".'),
    (r'\b(?:quant\w+|m[íi]nim\w+|m[áa]xim\w+)\b.{0,15}\blinhas\b.{0,40}\benem\b|\benem\b.{0,40}\bquantas linhas\b', 'A redação do ENEM vai até **30 linhas**. Com **7 linhas ou menos**, ela zera por texto insuficiente. Não existe mínimo de 20, mas passar de 20 ajuda a desenvolver bem.\n\n**Também zera:** fugir do tema, não escrever um texto dissertativo-argumentativo, só copiar os textos de apoio, pôr uma parte sem ligação com o tema de propósito, ou entregar em branco.\n\nAs regras saem no edital de cada ano, então confira o seu.'),
)  # fmt: skip


def resposta(p):
    """Dúvida fechada em que a IA contrariava a própria regra ("não tem crase... o certo é à praia")."""
    return (
        next((texto for sinal, texto in PRONTAS if re.search(sinal, p, re.I)), '')
        if len(p) < 160
        else ''
    )
