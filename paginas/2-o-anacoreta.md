# O Anacoreta
> Versão 1.2, nova e em teste.

![O Anacoreta na biblioteca](../imagens/anacoreta.png)

*Anacoreta: quem vive sozinho, longe do mundo. Combina com uma IA que funciona no seu PC, sem depender da internet.*

É a parte do [Elefante Y](1-elefante-y.md) que conversa e pesquisa.

**Para que serve:** pesquisar e conversar com uma IA que roda no seu computador, de graça e sem conta.

## O que ele faz
- **Responde e mostra a fonte.** Clique no número para ver de onde saiu.
- **Pesquisa**, se você ligar a Internet: sites, artigos científicos, livros e legenda de vídeo do YouTube. Você escolhe em quais sites confia.
- **Olha fotos:** nota, gráfico, exercício.
- **Confere a si mesmo** no modo Completa, e faz pesquisa longa no Super trabalho.
- **Escreve documentos** em partes, com uma segunda leitura.
- **Pergunta antes**, quando o pedido está vago.

## Com os seus textos
- **Meus textos:** a IA procura no que você guardou e mostra o trecho.
- **Guardar no Elefante Y:** uma resposta boa vira texto guardado, com a origem.
- **Criar mapa:** peça um assunto e ganhe uma coluna nova, com anotações ligadas entre si.
- **Biblioteca de PDFs:** procura PDFs só nos sites que você liberar. Em site que você assina, abre uma janela, você mesmo entra na sua conta, e o PDF que baixar ali é guardado sozinho. A senha não passa pelo programa.

## Como funciona
Você pergunta. Ele entende o pedido, procura, joga fora o que não serve e só então escreve. A IA é o **Gemma**, do Google, e quem faz ela rodar é o **Ollama**. Os dois são grátis.

## Baixar e instalar
Ele vem dentro do Elefante Y: é um arquivo só.

1. Baixe **[Instalar-Elefante-Y.exe](https://github.com/GabrielFox1/elefante-y/releases/latest/download/Instalar-Elefante-Y.exe)**.
2. Abra. Se o Windows avisar que não conhece o programa e você confiar, clique em **Mais informações** e **Executar assim mesmo**.
3. O instalador olha o seu PC e diz qual IA combina com ele. Deixe marcado **O Anacoreta: conversar e pesquisar com IA**.
4. Marque **Baixar já a IA grátis indicada**, se quiser sair usando, e clique em **Instalar**. Ela vem dos sites oficiais e tem de 6 a 9 GB: pode demorar.

**Instalou sem O Anacoreta?** Ligue na aba **Ferramentas**, com um clique e sem baixar o programa de novo.

**Já tem o Ollama ou outra IA?** Ele percebe e usa o que você tem.

## Escolher outra IA
Em **IAs para o seu PC**, na lateral, você escolhe a IA pelo assunto: programar, matemática, traduzir e outros. Cada IA tem uma nota de 0 a 10 para o seu computador: verde roda bem, amarelo roda devagar, vermelho falta memória. Dá para procurar qualquer IA do Ollama pelo nome. A nota é uma conta com a memória do PC; não é um teste e não mede se a IA é inteligente.

![Notas das IAs](../imagens/ias.png)

**PC fraco?** O programa avisa e indica usar uma IA da internet, com a sua chave. Estas têm plano grátis (conferido em 26/12/2026; pode mudar):

| Empresa | Limite no grátis | O que fazem com os dados |
|---|---|---|
| Groq | umas 20 a 30 perguntas por dia, na nossa conta | diz que, por padrão, não guarda |
| Google Gemini | tem limite; veja no site | **pode ler e usar** para melhorar os produtos. Só para maiores de 18 |
| OpenRouter | 50 pedidos por dia, umas 10 perguntas aqui | muda de modelo para modelo |

Cada pergunta usa mais de um pedido, porque o programa entende, procura e só depois escreve. Ainda não testamos com chaves de verdade.

## O computador precisa de quê
| | Recomendado | Mínimo que tentamos atender |
|---|---|---|
| Sistema | Windows 11 | Windows 10 |
| Memória | 16 GB | 8 GB, com uma IA menor |
| Placa de vídeo | 6 GB ou mais | sem placa funciona, mas fica lento |
| Disco | 15 GB livres | 10 GB livres |

Testamos numa **RTX 2060 de 6 GB** com 16 GB de memória, no Windows 11. As outras placas e as outras IAs da lista ainda não foram testadas por nós. Se você testar, conte em [Issues](https://github.com/GabrielFox1/elefante-y/issues).

## Usar outra IA
- **Da internet, com a sua chave:** Opções, **Usar uma IA da internet**. Groq, Gemini e OpenRouter têm plano grátis, com limite; as outras cobram. A pergunta sai do seu PC. Ainda não testamos com chave de verdade.
- **Direto nos arquivos, sem a tela:** [texto pronto para colar na sua IA](../como-usar/3-IA-sem-o-painel.md).

## Atualizar
O programa avisa quando sai versão nova, e é só clicar em **Atualizar**. O instalador novo também pergunta: **Atualizar** ou **Instalar do zero**. Nos dois casos, os seus textos e conversas ficam.

[Voltar](../README.md)
