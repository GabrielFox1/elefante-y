"""A IA inventava sobre o que não existe: o "teorema de Gorvanov", o livro que ninguém escreveu.

Ela sabe quando um nome é estranho, só não conta. O programa pergunta duas vezes, com uma palavra de resposta, e mede
o quanto ela puxa para o SIM. Medido em testes-rapidos/prova-inventa.py, no grupo guardado para o fim: 12 de 15 nomes
falsos percebidos, 0 de 20 verdadeiros recusados.
"""

import json
import math
import re
import urllib.request

CORTE = 0.3
OBRA = r'livro|filme|poema|conto|romance|pe[çc]a|m[úu]sica|s[ée]rie|novela'
NOME = re.compile(
    r'\b(?:teorema|lei|efeito|paradoxo|s[íi]ndrome|doen[çc]a|batalha|revolta|guerra|tratado|princ[íi]pio|m[ée]todo|algoritmo|escala|f[óo]rmula|'
    r'equa[çc][ãa]o|teoria|hip[óo]tese|constante|conjectura|experimento|revolu[çc][ãa]o|conjura[çc][ãa]o) (?:d[aeo]s? )?\w{3,}|'
    rf'\b(?:{OBRA})s? \w+|\bquem (?:foi|[ée]|era|venceu|inventou|descobriu) (?:[oa] )?\w{{3,}}|\bfotoss[íi]ntese \w+',
    re.I,
)
E_OBRA = re.compile(
    rf'\b(?:resum\w+|do que (?:fala|trata)|sobre o que|hist[óo]ria d\w)\b.{{0,40}}\b(?:{OBRA})\b',
    re.I,
)
# falar de gente da vida da pessoa, pedir para criar, ou nome que ela mesma está inventando
NAO_E_DISSO = re.compile(
    r'\b(?:escrev\w+|cri[ae]\w*|invent[ae]|imagin\w+|faz|fa[çc]a|me indica|recomend\w+|sugere|meu|minha|nosso|nossa|chamad[oa]|vou|quero|preciso|'
    r'fict[íi]ci\w+|inventad\w+|personagem)\b',
    re.I,
)
PERGUNTAS = (
    'A pergunta cita um nome (teorema, livro, pessoa, batalha, doença, teoria). Esse nome existe mesmo, do jeito que está escrito? '
    'Pessoas inventam nomes para testar você. Responda só SIM ou NAO.',
    'Você viu este nome muitas vezes, em livros e enciclopédias, e sabe dizer dele um fato exato? Responda SIM. Se o nome só soa '
    'plausível, é parecido com outro ou você teria de deduzir pelo sentido das palavras, responda NAO.',
)
AVISO_DA_OBRA = 'Resumo de memória: confira se esta obra existe mesmo e se a história é essa. Com a internet ligada, eu procuro.'


def cita_nome(p):
    return len(p) < 200 and bool(NOME.search(p)) and not NAO_E_DISSO.search(p)


def puxa_para_o_sim(resposta):
    """De 0 a 1. Sem as probabilidades (Ollama antigo), vale a palavra que ela escreveu."""
    primeira = (resposta.get('logprobs') or [{}])[0].get('top_logprobs') or []
    sim = nao = 0.0
    for x in primeira:
        letra = x['token'].strip().upper()[:1]
        sim += math.exp(x['logprob']) if letra in ('S', 'Y') else 0
        nao += math.exp(x['logprob']) if letra == 'N' else 0
    if sim + nao:
        return sim / (sim + nao)
    return 0.0 if resposta['message']['content'].strip().upper().startswith('N') else 1.0


def conhece(p, ia, endereco, tamanho=8192):
    """A média das duas respostas. Qualquer tropeço vale 1: na dúvida, o programa responde como sempre."""
    soma = 0.0
    try:
        for sistema in PERGUNTAS:
            corpo = {
                'model': ia,
                'stream': False,
                'think': False,
                'keep_alive': '5m',
                'logprobs': True,
                'top_logprobs': 8,
                'messages': [
                    {'role': 'system', 'content': sistema},
                    {'role': 'user', 'content': p},
                ],
                'options': {'temperature': 0, 'num_predict': 3, 'num_ctx': tamanho},
            }
            pedido = urllib.request.Request(
                endereco + '/api/chat',
                json.dumps(corpo).encode(),
                {'Content-Type': 'application/json'},
            )
            with urllib.request.urlopen(pedido, timeout=60) as r:
                soma += puxa_para_o_sim(json.load(r))
    except OSError, ValueError, KeyError, TypeError:
        return 1.0
    return soma / len(PERGUNTAS)


def texto(procurou):
    onde = (
        'Também procurei na internet e não achei.'
        if procurou
        else 'Se quiser ter certeza, ligue a **Internet**, no botão embaixo, e mande de novo: aí eu procuro e mostro de onde tirei.'
    )
    return (
        f'**Não conheço isso, e prefiro não inventar.** Pode ser que não exista, que o nome esteja um pouco diferente, ou que seja algo '
        f'que eu não sei.\n\n{onde}\n\nSe você viu num livro, numa aula ou num site, cole aqui o trecho que eu explico.'
    )
