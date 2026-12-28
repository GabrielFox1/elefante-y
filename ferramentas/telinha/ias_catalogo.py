"""A lista por tras dos botoes "Para que voce quer a IA?". So entra IA que da para baixar pelo Ollama.

Conferido em 27/12/2026: nome e tamanho no registro oficial (registry.ollama.ai), licenca no mesmo registro,
e a especialidade na pagina de quem fez, publicada em ollama.com/library/<nome>.
Nenhuma especialidade foi testada por nos: onde nao ha "testada", a tela diz "Ainda nao testamos".
Ficaram de fora: glm-ocr (quem fez nao cita portugues), qwen2.5-coder:3b (licenca so para pesquisa)."""

# (modelo, nome, bytes para baixar, GB ao rodar (estimativa), testada por nos, para que serve)
# Entram alem das que ja estao em iapronta.IAS.
EXTRAS = [
    ('qwen2.5-coder:1.5b', 'Qwen Coder mínima', 986061602, 1.6, False, 'Feita para programar. Leve, erra mais.'),
    ('qwen2.5-coder:7b', 'Qwen Coder média', 4683087074, 5.7, False, 'Feita para programar e consertar código.'),
    ('qwen2.5-coder:14b', 'Qwen Coder grande', 8988123810, 10.6, False, 'Feita para programar. Pede placa grande.'),
    ('phi4-mini-reasoning:3.8b', 'Phi 4 de matemática', 3152478906, 4.0, False,
     'Feita para resolver em passos. Em português pode ir pior.'),
    ('deepseek-r1:8b', 'DeepSeek R1 média', 5225375560, 6.4, False, 'Pensa antes de responder. Demora mais.'),
    ('translategemma:4b', 'TranslateGemma pequena', 3298875218, 4.2, False, 'Só traduz. 55 idiomas.'),
    ('translategemma:12b', 'TranslateGemma grande', 8109827122, 9.6, False, 'Só traduz. 55 idiomas, com mais cuidado.'),
    ('qwen3-vl:4b', 'Qwen de imagens pequena', 3336618981, 4.2, False, 'Lê fotos, telas e documentos.'),
    ('qwen3-vl:8b', 'Qwen de imagens média', 6190971493, 7.4, False, 'Lê fotos, telas e documentos com mais detalhe.'),
    ('ministral-3:3b', 'Ministral pequena', 2953840294, 3.8, False, 'Geral e leve. Fala português.'),
    ('ministral-3:8b', 'Ministral média', 6022236102, 7.2, False, 'Geral. Fala português.'),
]

# de qual licenca e cada familia (nome antes dos dois-pontos)
LICENCAS = {
    'gemma4': 'Apache 2.0',
    'gemma3': 'termos da Gemma',
    'qwen3.5': 'Apache 2.0',
    'qwen2.5-coder': 'Apache 2.0',
    'qwen3-vl': 'Apache 2.0',
    'ministral-3': 'Apache 2.0',
    'deepseek-r1': 'MIT',
    'phi4-mini-reasoning': 'MIT',
    'translategemma': 'termos da Gemma',
}

GERAL = ('gemma4:e4b-it-qat', 'gemma4:12b-it-qat', 'gemma4:e2b-it-qat')

# (id, botao, frase que aparece em cima da lista, as IAs, da melhor para a mais leve)
FILTROS = [
    ('conversar', 'Conversar', 'IAs de uso geral, boas de conversa.',
     ('gemma4:e4b-it-qat', 'gemma4:12b-it-qat', 'gemma4:e2b-it-qat', 'qwen3.5:4b')),
    ('programar', 'Programar', 'Feitas para escrever e consertar código.',
     ('qwen2.5-coder:14b', 'qwen2.5-coder:7b', 'qwen2.5-coder:1.5b')),
    ('matematica', 'Matemática', 'Boas de conta e raciocínio. Confira o resultado.',
     ('deepseek-r1:8b', 'phi4-mini-reasoning:3.8b')),
    ('estudar', 'Estudar',
     'Não achei uma IA só de estudo que caiba num PC comum. Estas são as gerais melhores.', GERAL),
    ('traduzir', 'Traduzir',
     'Feitas só para traduzir. Ainda não testamos se funcionam bem dentro deste programa.',
     ('translategemma:12b', 'translategemma:4b')),
    ('imagem', 'Ler imagem e documento', 'Entendem foto, tela e página.',
     ('qwen3-vl:8b', 'gemma4:e4b-it-qat', 'qwen3-vl:4b')),
    ('escrever', 'Escrever',
     'Não achei uma IA só de escrita que caiba num PC comum. Estas são gerais.',
     ('gemma4:e4b-it-qat', 'ministral-3:8b', 'ministral-3:3b')),
]
