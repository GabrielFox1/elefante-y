# Elefante Y
Começou com uma pergunta boba: e se "elefante" virasse só "Y"? Virou um banco que guarda muito texto em pouco espaço, devolve tudo igual e deixa uma IA consultar.

São duas partes. **Baixe só a que você quer**, na página de [versões](../../releases).

| | O que é | Para quem | Precisa de |
|---|---|---|---|
| **1. O guardador** (`1-guardador`) | Guarda textos e PDFs bem apertados e acha o trecho certo. Sem tela e sem IA. | quem quer usar no próprio projeto | Python 3.14 |
| **2. O programa completo** (`2-programa-completo`) | O guardador com tela, mapa e conversa com uma IA do seu PC. | qualquer pessoa, no Windows | nada para guardar e procurar; o [Ollama](https://ollama.com) para conversar |

## Como o guardador funciona
1. **Lê o texto** e vê quais palavras mais se repetem.
2. **Troca por códigos curtos.** É a ideia do "elefante vira Y". O dicionário fica guardado junto.
3. **Aperta tudo** em blocos.
4. **Cria uma busca pequena**, que acha a palavra e o trecho.
5. **Quando você abre um texto**, só ele é desapertado, e volta idêntico, letra por letra.

Nos 262 textos do primeiro teste, 6.483 KB viraram 1.782 KB, já com a busca: 3,6 vezes menor. Com outros textos o número muda.
**Não é criptografia:** não tem senha. Quem tem o arquivo e o programa consegue ler.

```
py -3.14 banco.py meu.banco guardar  pasta-com-textos
py -3.14 banco.py meu.banco buscar   palavras
py -3.14 banco.py meu.banco abrir    D1
```

## O que o programa completo faz
- **Perguntar:** a IA responde com os seus textos e mostra de onde tirou. Entende imagem e legenda de vídeo do YouTube. Se você ligar, pesquisa na internet, em artigos e em livros.
- **Três modos:** Rápida, Completa (ela tenta achar os próprios erros) e Super trabalho (vários agentes e um relatório).
- **Sites:** você escolhe em quais confia e quais ela nunca abre.
- **Procurar**, **Mapa** e **Adicionar** (texto e PDF).

### Instalar
Baixe **Instalar-Elefante-Y.exe** e abra. O Windows pode avisar que não conhece o programa, porque ele não tem assinatura paga. Se você confia em quem te mandou, clique em "Mais informações" e "Executar assim mesmo". Não pede senha de administrador. Ao atualizar, seus textos ficam.
Para conversar, instale o Ollama e baixe um modelo. Nos nossos testes, o `gemma4:e4b-it-qat` (6,1 GB) foi o melhor numa placa de 6 GB.

## Cuidados
- **A IA erra**, mesmo revisando. Confira na fonte.
- Os textos ficam no seu PC. Com a Internet ligada, o que é pesquisado vai para os buscadores.
- Peças de outras pessoas e textos de demonstração: veja `LICENCAS.txt`.

O autor teve as ideias e testou; o código foi escrito com ajuda de IA. Versão de teste.
