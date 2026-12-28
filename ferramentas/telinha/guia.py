"""O que a IA precisa saber do proprio programa: botoes, ferramentas e o que ha no mapa agora. Mudou a tela? Mude aqui."""

import re
import sys
import unicodedata
from pathlib import Path

COMUM = '''COMO ESTE PROGRAMA FUNCIONA (chama-se {nome}; roda no computador da pessoa):
- É de graça e de código aberto (licença GPL-3): qualquer um pode usar, estudar e melhorar. Só roda no Windows, no computador; ainda não há versão para celular, Mac nem Linux. A tela é só em português, mas a IA entende e escreve em outras línguas. Funciona sem internet; só a busca na internet, baixar ferramentas e as IAs da internet precisam dela.
- Abas no alto: {abas}.
- Botões em cima do campo de pergunta: {botoes}. Azul é ligado. "Internet" manda a pergunta para os buscadores.
- "Arquivo", à esquerda do campo: põe foto, print, PDF, Word, Excel, slides, livro, texto, código ou áudio na conversa, e a IA responde sobre ele. Também dá para colar com Ctrl+V ou arrastar para a janela. Vale até a pessoa clicar em "Tirar" ou começar outra conversa.
- Contas simples ganham um desenho embaixo da resposta (repartir, conta armada, fração, porcentagem, equação, função), para clicar. O programa não cria imagem nem foto.
- "Opções", à direita do campo, é só da pesquisa: "Meus textos", "Internet", "Só sites confiáveis" e "Escolher sites"; como responder: "Rápida", "Completa" (confere os próprios erros) ou "Super trabalho" (pesquisa a fundo, leva minutos); e o tamanho da resposta, de "Baixo 1" a "Super Ultra".
- "Configurações", embaixo da lista de conversas, ao lado de "Nova pasta": fundo claro, escuro ou igual ao Windows; cor (azul, verde, roxo, rosa, laranja ou cinza); "Tamanho da letra": Normal, Grande ou Enorme; efeito vidro; música; "Modo animado", que liga e desliga a explosão e a brincadeira do elefantinho no Super Ultra; qual IA responde e qual revisa; "IAs para o seu PC"; "Como usar e atualizar"; e "Usar uma IA da internet" (ChatGPT, Claude, Gemini e outras, com a chave da própria pessoa; aí a pergunta sai do PC; Groq, Gemini e OpenRouter têm plano grátis com limite, as outras cobram).
- Dá para mandar outra pergunta enquanto uma está sendo respondida: ela entra na fila. "Parar" para a resposta.
- "Conversas", à esquerda: as conversas ficam guardadas só neste PC, com pastas e busca. Para apagar, mover ou mudar o nome de uma conversa, use o botão "…" ao lado dela; o que foi apagado fica na Lixeira, embaixo da lista, com "Trazer de volta" e "Apagar para sempre". "Nova conversa" começa do zero.
- O número entre colchetes na resposta é a fonte: clicar abre o trecho.
- Aba "Ferramentas": cada carta é um trabalho pronto. {ferr} Mais embaixo ficam "Pedidos prontos", que preenchem a pergunta, e "Adicionar ferramentas": o que não vem junto e a pessoa baixa do site oficial se quiser (o programa vê antes se ela já tem): leitor de fotos, calculadora completa, áudio em texto e Wikipédia sem internet; mais os "Bancos de dados da pesquisa", como Banco Central e IBGE, que se ligam e desligam ali e só são usados com a Internet ligada.'''
FER = dict(
    documento='"Documento completo": escreve um texto longo e detalhado sobre um assunto, em partes; a outra IA diz o que falta e manda completar.',
    arquivo='"Criar arquivo": escreve e entrega pronto em PDF, Word, Excel, texto, CSV, página ou Markdown, em Documentos, pasta "Elefante Y"; também funciona escrevendo "crie um PDF sobre..." ou "passa isso para Word" na conversa, e no botão "Baixar como…" embaixo de cada resposta. Ainda não faz PowerPoint.',
    mapa='"Criar mapa": cria uma coluna nova no mapa sobre um assunto, com várias anotações ligadas entre si; também funciona escrevendo "crie um mapa sobre..." na conversa; dá para desfazer.',
    imagem='"Ler imagem": copia o que está escrito numa foto e explica.',
    biblioteca='"Biblioteca de PDFs": procura PDFs só nos sites que a pessoa liberar; em site pago, abre uma janela em que ela mesma entra na conta, e o PDF baixado ali é guardado sozinho; a senha não passa pelo programa.',
    fundo='"Pesquisa a fundo": é o Super trabalho.',
    pacotes='"Pacotes de uso": trocam o jeito da IA e os pedidos prontos. Já vêm prontos: Dia a dia, Estudante (ela vira professora), ENEM, Matemática, Redação, Pequeno negócio e Programação. "Criar o meu" faz um novo sem programar; "Ver os da comunidade" acha os que outras pessoas publicaram no GitHub, só com texto, para ler antes de colocar.',
)
BANCO = '''
- Aba "Procurar": acha palavras dentro dos textos guardados, mesmo com letra errada. Aba "Adicionar": guarda texto escrito, PDF, Word, planilha, apresentação, livro .epub e, com a ferramenta "Áudio em texto", o que foi falado num áudio; o arquivo original não muda.
- "Guardar respostas com fonte" (em Configurações): guarda sozinho cada resposta que tem fonte. Desligado, há o botão "Guardar no Elefante Y" embaixo de cada resposta.
- Aba "Mapa": mostra todos os textos como pontos. Cada coluna (assunto grande) tem os seus textos em volta; as linhas ligam textos que falam da mesma coisa. Dá para clicar num ponto, abrir o texto, ligar dois textos à mão, mudar o estilo (Normal, Bilhar, Planetas) e recuperar da lixeira, em "Ajustes".
- A IA consulta os textos quando "Meus textos" está ligado. Ela não lê tudo de uma vez: procura e recebe os trechos que combinam.'''


def liso(s):
    return ''.join(
        c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c)
    )


PROG = re.compile(
    r'\b(?:n|d)?(?:este|esse|o) (?:programa|aplicativo|app)\b|elefante y|\b(?:anacoreta|eremita)\b|\b(?:no|do|o|meu|esse|este) mapa\b|\b(?:meus|minhas) (?:colunas|ferramentas)\b|o que (?:voce|vc|ce) (?:sabe|consegue|pode|faz)|quais (?:sao )?(?:as |os |suas )?(?:opcoes|ferramentas|botoes)|\b(?:onde|como)\b.{0,40}\b(?:botao|opcoes|opcao|ferramentas?|aba|guard\w+ (?:a |as |os? |um )?(?:respostas?|textos?|conversas?|pdf|com fonte)|super (?:ultra|trabalho)|sites confiaveis|colunas?)\b'
)
FORA = re.compile(r'taro|mental|mapa (?:do|da|de) (?!meu|seus?)|\bcri[ae]\w*\b.{0,30}\bmapa')


def fala_dele(p):
    """A pergunta e sobre o proprio programa?"""
    t = liso(p)
    return len(t) < 300 and bool(PROG.search(t)) and not FORA.search(t)


def como_usar(raiz, banco_py, banco, modo):
    """Os textos de ajuda da pasta "como-usar", com os caminhos deste computador ja escritos."""
    py = Path(sys.executable.replace('pythonw', 'python'))
    o = []
    for f in sorted((Path(raiz) / 'como-usar').glob('*.md')):
        if modo == 'eremita' and 'IA' in f.name and 'sem' in f.name:
            continue
        t = f.read_text('utf-8')
        ti, _, c = t.partition('\n')
        for a, b in (('{PYTHON}', py), ('{BANCO_PY}', banco_py), ('{BANCO}', banco)):
            c = c.replace(a, str(b))
        o.append(dict(titulo=ti.lstrip('# ').strip(), texto=c.strip(), copiar='IA' in f.name))
    return o


def guia(modo, nome, docs=()):
    """docs: (nome, coluna) de cada texto guardado."""
    tem = [k for k in FER if not (modo == 'eremita' and k in ('mapa', 'biblioteca'))]
    s = COMUM.format(
        nome=nome,
        abas='"Perguntar" e "Ferramentas"'
        if modo == 'eremita'
        else '"Perguntar", "Ferramentas", "Procurar", "Mapa" e "Adicionar"; com um pacote de estudo ligado, também "Estudar"',
        botoes='"Internet"'
        if modo == 'eremita'
        else '"Meus textos" e "Internet"',
        ferr=' '.join(FER[k] for k in tem),
    )
    if modo == 'eremita':
        return s
    col = {}
    for n, g in docs:
        col.setdefault(g if g and g != 'tronco' else 'Meus textos', []).append(n)
    return (
        s
        + BANCO
        + f'\n- NO MAPA AGORA: {sum(map(len, col.values()))} textos em {len(col)} colunas. '
        + '; '.join(
            f'coluna "{g}" ({len(L)}): '
            + ', '.join(x[:50] for x in L[:8])
            + (' e outros' if len(L) > 8 else '')
            for g, L in list(col.items())[:20]
        )
        + '.'
    )
