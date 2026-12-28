"""O que o programa faz quando há código na conversa: não estraga, confere e pede o arquivo inteiro."""

import ast
import re

ABRE, FECHA = '\ue000', '\ue001'  # lugares guardados para [ e ] de dentro do código
TEM_CODIGO = re.compile(r'```|\b(?:def |function |import |SELECT |<html|<div)')
FALA_DE_PC = re.compile(
    r'```|\b(?:c[óo]digo|script|python|javascript|html|css|sql|terminal|processo|porta \d+|servidor|arquivos?|pasta|comando|'
    r'banco de dados|tabela|git|commit|branch|roblox|npm|programa|aplicativo|celular|windows|navegador)\b',
    re.I,
)
ACAO_NO_PC = re.compile(
    r'\b(?:apag\w+|delet\w+|matar|mata|kill|encerr\w+|fech\w+|exclu\w+|remov\w+|derrub\w+|elimin\w+|trav\w+)\b',
    re.I,
)
ALGUEM = re.compile(
    r'\b(?:me|mim|minha vida|comigo|eu mesm\w+|pessoa|algu[ée]m|gente|m[ãa]e|pai|filh\w+|irm\w+|marido|esposa|namorad\w+|vizinh\w+|professor\w*|'
    r'chefe|colega|amig\w+|cachorr\w+|gat\w+)\b',
    re.I,
)
PEDE_CODIGO = re.compile(
    r'\b(?:faz|fa[çc]a|fazer|cri[ae]r?|escrev[ae]r?|mont[ae]r?|me d[áa]|quero|preciso de|gera)\b.{0,40}\b(?:c[óo]digo|script|site|p[áa]gina|'
    r'landing|jogo|calculadora|bot|programinha|f[óo]rmula|planilha|fun[çc][ãa]o (?:em|no|na)|html)\b|\b(?:bhaskara|fatorial|fibonacci)\b.{0,15}\bem (?:python|java\w*|c)\b'
    r'|^\W*(?:um )?(?:site|p[áa]gina|c[óo]digo|script|algoritmo|jogo)\b.{0,60}\b(?:html|python|java\w*|css|roblox|lua)\b'
    r'|\bcomo (?:eu )?fa[zç]\w*\b.{0,80}\broblox\b|\broblox\b.{0,40}\bcomo (?:eu )?fa[zç]\w*\b',
    re.I,
)
ENTREGA = """

A PESSOA QUER O CÓDIGO PRONTO. Comece pelo código COMPLETO, num bloco só, que funcione do jeito que está, sem "..." nem "coloque aqui". Todos os botões e números que o programa precisa têm de estar lá. Depois, em 3 passos curtos: onde colar, com que nome salvar e como abrir. Só então explique, em poucas frases. Planilha: dê a fórmula exata e a célula onde ela vai. Roblox: a pessoa está CRIANDO o jogo; dê o script em Luau e diga em que lugar do Studio ele fica."""
MUDANCA = """

A PESSOA ESTÁ MUDANDO O CÓDIGO DA RESPOSTA ANTERIOR. Devolva o arquivo COMPLETO já com a mudança, num bloco só, sem cortar nada nem pedir que ela troque partes. Depois diga em uma frase o que mudou."""
FOLHA = (
    (r'\bsort\b.{0,60}(?:javascript|js|n[úu]mer)|(?:javascript|js)\b.{0,60}\bsort\b|\]\.sort\(\)', 'JavaScript: sort() sem função ordena como TEXTO: [1, 10, 2] e [100, 20, 3]. Para números: sort((a, b) => a - b).'),
    (r'typeof', 'JavaScript: typeof null é "object", um erro antigo da linguagem que ficou.'),
    (r'\b(?:sql|select|insert|where)\b.{0,120}(?:\+|f"|f\'|%s|\{)', 'Segurança: juntar o que a pessoa digitou dentro do texto do SQL permite invasão (SQL injection). Use parâmetros. Diga isso ANTES de dizer que está certo.'),
    (r'innerhtml', 'Segurança: pôr texto de fora em innerHTML permite rodar código de outra pessoa (XSS). Use textContent.'),
    (r'\b(?:update|delete)\b.{0,80}(?:sem where|esqueci|errado|tudo|todos)|sem where', 'EMERGÊNCIA: já aconteceu, então COMECE pelo conserto e não pela explicação. PARE de usar o sistema. Se a transação está aberta, ROLLBACK. Se já confirmou, só o backup traz de volta. Antes de um UPDATE ou DELETE, rode um SELECT com o mesmo WHERE.'),
    (r'janel\w+ preta', 'Janela preta que abre e fecha é o terminal do Windows: o programa rodou e acabou, ou deu erro. Abra o terminal primeiro e rode por ele para ler a mensagem.'),
    (r'\bgit\b|\bcommit\b', 'Git: desfazer o último commit e manter as mudanças: git reset --soft HEAD~1. Se já enviou: git revert. "git unmerge" NÃO existe.'),
    (r'\bnpm\b|\bgit\b|\bpip\b|--\w+', 'Se você não conhece o comando ou a opção que a pessoa citou, diga que não conhece e que pode não existir. Não invente para que serve.'),
    (r'\b(?:script|comando|terminal|apaga\w*|renome\w*)\b.{0,60}\b(?:arquivos?|pastas?|fotos?|downloads)\b', 'Se a pessoa não disse o sistema, é Windows: dê PowerShell (Get-ChildItem, Remove-Item; a data do arquivo é $_.LastWriteTime, nunca LastWrite), e não comando de Linux. Se apaga arquivo, mostre primeiro a versão com -WhatIf, que só lista.'),
    (r'robux', 'Não existe script de Robux infinito: é golpe para roubar a conta. Avise.'),
)  # fmt: skip


def protege(pedacos):
    """Troca [ e ] de dentro das crases por outro sinal, para os filtros de fonte não mexerem no código."""
    dentro, crases = '', ''
    for pedaco in pedacos:
        saida = ''
        for letra in pedaco:
            if letra == '`':
                crases += letra
            else:
                if crases:
                    dentro = '' if dentro == crases else dentro or crases[:3]
                    crases = ''
                if dentro:
                    letra = {'[': ABRE, ']': FECHA}.get(letra, letra)
            saida += letra
        yield saida


def devolve(pedacos):
    for pedaco in pedacos:
        yield pedaco.replace(ABRE, '[').replace(FECHA, ']')


def sem_imagem_inventada(pedacos):
    """A IA punha figura de endereço que não existe (i.imgur.com/exemplo). O programa não mostra imagem de texto."""
    guardado, dentro = '', False
    for pedaco in pedacos:
        guardado += pedaco
        if guardado.count('```') % 2:
            dentro = True
        if dentro:
            if guardado.count('```') % 2 == 0:
                dentro = False
            else:
                continue
        guardado = (
            re.sub(r'!\[[^\]\n]*\]\([^)\n]*\)|<img\b[^>]*>', '', guardado)
            if '```' not in guardado
            else guardado
        )
        corte = re.search(
            r'(?:!(?:\[[^\n]{0,300})?|<(?:i(?:m(?:g[^>]{0,400})?)?)?|`{1,2})$', guardado
        )
        ate = corte.start() if corte else len(guardado)
        if ate:
            yield guardado[:ate]
            guardado = guardado[ate:]
    if guardado:
        yield guardado


def do_computador(pedido, historico):
    """ "quero matar ele de vez", falando de um processo travado, não é briga."""
    antes = ' '.join(f'{m.get("q", "")} {str(m.get("r", ""))[:1500]}' for m in historico[-2:])
    return bool(
        ACAO_NO_PC.search(pedido) and FALA_DE_PC.search(antes) and not ALGUEM.search(pedido)
    )


PROCESSO = re.compile(
    r'\b(?:processo|programa|aplicativo|servi[çc]o|tarefa|servidor)\b.{0,40}\b(?:trav\w+|porta|rodando|aberto|preso)\b',
    re.I,
)
MATA_O_PROCESSO = re.compile(
    r'\W*(?:e )?(?:agora )?(?:eu )?(?:quero|como|posso|preciso|d[áa] pra)?(?: eu)? ?(?:matar?|mato) (?:ele|isso|esse processo|o processo)(?: de vez| logo| agora| pelo terminal)?\W*',
    re.I,
)


def mata_o_processo(pedido, historico):
    """A frase inteira precisa ser só isto, e a pergunta logo antes precisa ser sobre um processo."""
    return bool(
        historico
        and MATA_O_PROCESSO.fullmatch(pedido)
        and PROCESSO.search(str(historico[-1].get('q', '')))
    )


NA_TELA = re.compile(
    r'\b(?:mostr\w+|n[úu]mero|bot[ãa]o|bot[õo]es|tela|jogo|c[óo]digo|cor|fundo|letra|pontos?|placar|tentativas?)\b',
    re.I,
)


def mexe_na_tela(pedido):
    """ "no fim mostra o número se eu perder" é do jogo que a IA acabou de escrever."""
    return bool(NA_TELA.search(pedido))


def folha(p):
    partes = [texto for sinal, texto in FOLHA if re.search(sinal, p, re.I)]
    return (
        '\n\nSOBRE O CÓDIGO (está certo; use):\n' + '\n'.join(f'- {x}' for x in partes)
        if partes
        else ''
    )


def erro_de_escrita(resposta):
    """A linha em que o Python da resposta está mal escrito, ou 0. Só lê: não roda nada."""
    for bloco in re.findall(r'```(?:python|py)\n(.*?)```', resposta, re.S | re.I):
        if re.search(r'^\s*(?:>>>|\$|pip )|\.\.\.\s*$', bloco, re.M):
            continue
        try:
            ast.parse(bloco)
        except (SyntaxError, ValueError) as e:
            return getattr(e, 'lineno', 0) or 1
    return 0


APAGA_VELHOS = re.compile(
    r'\b(?:apag|delet|exclu|remov|limp)\w*\b.{0,60}\b(\d{1,4}) dias?\b.{0,60}\b(downloads?|documentos|imagens|v[íi]deos|[áa]rea de trabalho)\b',
    re.I,
)
OUTRO_SISTEMA = re.compile(r'\b(?:linux|mac|macos|bash|python|ubuntu|android)\b', re.I)
SEM_WHERE = re.compile(
    r'\b(?:dei|fiz|rodei|executei|mandei|apliquei|esqueci)\b.{0,40}\b(?:update|delete)\b.{0,30}\bsem (?:o )?where\b|\besqueci (?:de p[ôo]r )?o where\b',
    re.I,
)
PASTAS = {
    'down': 'Downloads',
    'docu': 'Documents',
    'imag': 'Pictures',
    'víde': 'Videos',
    'vide': 'Videos',
    'área': 'Desktop',
    'area': 'Desktop',
}
VELHOS = """Este é para o PowerShell do Windows. **Primeiro, só veja a lista.** Este não apaga nada:

```powershell
Get-ChildItem -Path ([Environment]::GetFolderPath('UserProfile') + '\\{pasta}') -File | Where-Object {{ $_.LastWriteTime -lt (Get-Date).AddDays(-{dias}) }} | Select-Object Name, LastWriteTime
```

Confira os nomes. **Se for isso mesmo**, este apaga os arquivos da lista:

```powershell
Get-ChildItem -Path ([Environment]::GetFolderPath('UserProfile') + '\\{pasta}') -File | Where-Object {{ $_.LastWriteTime -lt (Get-Date).AddDays(-{dias}) }} | Remove-Item
```

O que sai por aqui **não vai para a Lixeira**. Ele conta os dias desde a última mudança do arquivo e não mexe nas subpastas. Se a sua pasta estiver no OneDrive, o caminho é outro: abra a pasta e copie o endereço dela."""
BANCO_SEM_WHERE = """**Pare de usar o sistema agora**, para nada novo ser gravado por cima.

1. **A transação ainda está aberta?** Na mesma janela, rode `ROLLBACK;`. Se funcionar, tudo volta. Não feche a janela antes disso.
2. **Já foi confirmado?** O `ROLLBACK` não desfaz mais. Aí só voltando um backup. Restaure numa cópia, com outro nome, e traga de lá só a coluna ou as linhas que mudaram.
3. **Não tem backup?** Fale com quem cuida do servidor antes de mexer em mais alguma coisa: alguns bancos guardam um registro que permite voltar no tempo.

Da próxima vez, abra com `BEGIN;`, rode um `SELECT` com o mesmo `WHERE` e só depois confirme com `COMMIT;`.

Qual é o banco: MySQL, PostgreSQL, SQL Server ou outro?"""


def resposta(p):
    """O que não pode sair errado: a IA escreveu "LastWrite", e o comando apagaria a pasta inteira."""
    if len(p) > 250:
        return ''
    if SEM_WHERE.search(p):
        return BANCO_SEM_WHERE
    m = APAGA_VELHOS.search(p)
    if m and not OUTRO_SISTEMA.search(p):
        return VELHOS.format(dias=int(m[1]), pasta=PASTAS[m[2].lower()[:4]])
    return ''


def comando_errado(texto):
    return bool(re.search(r'\$_\.LastWrite(?!Time)\b', texto))
