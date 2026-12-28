"""Folha de línguas: o que a IA pequena erra com cara de certo. Vai junto só quando o pedido fala daquilo."""

import re

FOLHA = (
    (r'\bbeach\b|\bbitch\b', '"beach" (praia) tem o i LONGO: "biitch", com sorriso, segurando o som. O palavrão "bitch" tem o i curto e solto. NUNCA diga que os dois soam igual.'),
    (r'\bsheet\b|\bshit\b', '"sheet" (folha, lençol) tem o i LONGO: "xiit". O palavrão "shit" tem o i curto.'),
    (r'\bexquisit[oa]\b', 'Em espanhol "exquisito" quer dizer DELICIOSO, refinado. "Esquisito" do português é "raro" ou "extraño". São palavras falsas amigas.'),
    (
        r'\bfals\w+ (?:amig|cognat)\w+.{0,30}(?:espanhol|espa[ñn]ol)|(?:espanhol|espa[ñn]ol).{0,40}fals\w+ (?:amig|cognat)\w+',
        'Falsos amigos do espanhol: exquisito = delicioso; embarazada = grávida; apellido = sobrenome; vaso = copo; oficina = escritório; '
        'taller = oficina; largo = comprido; rato = momento; cola = fila (ou rabo); borracha = bêbada; pelado = careca ou sem pelo.',
    ),
    (
        r'\bfals\w+ (?:amig|cognat)\w+.{0,30}ingl[êe]s|ingl[êe]s.{0,40}fals\w+ (?:amig|cognat)\w+|\b(?:actually|pretend|push|parents|fabric|college)\b',
        'Falsos amigos do inglês: actually = na verdade; pretend = fingir; push = empurrar; parents = pais; fabric = tecido; college = faculdade; '
        'library = biblioteca; lunch = almoço; realize = perceber; attend = comparecer.',
    ),
    (r'\b-?ed\b.{0,40}(?:pron[úu]nci|som|fala)|(?:pron[úu]nci|som|fala)\w*.{0,40}\b-?ed\b', 'O -ed do inglês tem três sons: "t" depois de som mudo (worked = uârkt), "d" depois de som com voz (played = pleid), "id" só depois de t ou d (wanted = uóntid).'),
)  # fmt: skip
LIBRAS = re.compile(r'\blibras\b|\bl[íi]ngua de sinais\b', re.I)
GESTO = re.compile(r'\b(?:sinal|sinais|como (?:fa[çz]|se faz|diz|fala|digo)|gesto)\b', re.I)
TATUAR = re.compile(r'\btatu\w+\b', re.I)
IDIOMA = re.compile(
    r'\b(?:latim|[áa]rabe|japon[êe]s|chin[êe]s|coreano|hebraico|grego|s[âa]nscrito|ingl[êe]s|franc[êe]s|italiano|traduz\w*|escrev\w+)\b',
    re.I,
)


def folha(p):
    """O que a IA precisa saber para este pedido, ou ''."""
    partes = [texto for sinal, texto in FOLHA if re.search(sinal, p, re.I)]
    if LIBRAS.search(p) and GESTO.search(p):
        partes.append(
            'Você NÃO sabe descrever sinais de Libras com segurança, e gesto errado confunde. Não descreva o gesto. Diga isso em uma frase e '
            'indique ver em vídeo: o dicionário de Libras do INES (gov.br/ines), o aplicativo VLibras, do governo, ou o Hand Talk.'
        )
    if TATUAR.search(p) and IDIOMA.search(p):
        partes.append(
            'É para TATUAR. Dê a tradução com aviso claro no começo: você pode errar, e tatuagem não se apaga. Mande confirmar com um '
            'professor ou tradutor dessa língua antes.'
        )
    return (
        '\n\nSOBRE A LÍNGUA (está certo; use):\n' + '\n'.join(f'- {x}' for x in partes)
        if partes
        else ''
    )
