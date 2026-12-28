# Pacotes de uso: monte o seu
Um pacote muda **o jeito da IA**, os **pedidos prontos** e as **ferramentas indicadas**. É como trocar uma peça de quebra-cabeça: põe, tira e troca quando quiser.

Já vêm sete. O resto é com você e com a comunidade.

| Pacote | Para quê | Aba Estudar |
|---|---|---|
| **Dia a dia** | qualquer assunto | |
| **Estudante** | aprender com uma professora | sim |
| **ENEM** | treinar questão por questão e ter um plano | sim |
| **Matemática** | conta passo a passo e dica antes da resposta | sim |
| **Redação** | pensar, montar e melhorar o seu texto | sim |
| **Pequeno negócio** | preço, cliente, anúncio e organização | |
| **Programação** | código explicado e conserto de erro | |

## Criar o seu
No programa: **Ferramentas**, **Pacotes de uso**, **Criar o meu**. Dê um nome, diga como a IA deve responder, marque as ferramentas e escreva os pedidos prontos.

A lista de ferramentas diz quais você já tem e o tamanho das que faltam. Marcar não baixa nada: depois de guardar, aparece o botão para baixar. Para trocar as peças depois, clique em **Mudar**.

## Publicar para os outros
1. No seu pacote, clique em **Mudar** e depois em **Copiar para publicar**.
2. Crie um repositório público no GitHub com um arquivo chamado `pacote.json` e cole nele.
3. Na página do repositório, em **About**, adicione o tópico `elefante-y-pacote`.

Pronto: ele passa a aparecer em **Ver os da comunidade**, dentro do programa. O GitHub pode levar um tempo para mostrar.

## O que aparece primeiro
Vêm antes os que têm mais estrelas, os que mudaram há pouco tempo e os que combinam com o pacote em uso. **Ninguém é vigiado:** o programa usa só o que o GitHub mostra para todo mundo e faz a conta no seu PC. Ele não conta downloads e não envia qual pacote você usa. Só as palavras que você digitar na busca vão para o GitHub.

## O arquivo
```json
{
  "nome": "Cozinha rápida",
  "descricao": "Receitas com o que você tem em casa.",
  "autor": "seu nome",
  "jeito": "Fale como um cozinheiro. Diga o tempo de cada passo.",
  "pedidos": [
    {"nome": "O que faço com isto", "texto": "Tenho estes ingredientes em casa:"}
  ],
  "ferramentas": ["leitor"],
  "estudo": false,
  "aba_estudar": false
}
```

| Campo | Limite |
|---|---|
| `nome` | 40 letras |
| `descricao` | 300 letras |
| `jeito` | 3.000 letras |
| `pedidos` | até 12, com 600 letras cada |
| `ferramentas` | `leitor`, `documentos`, `calculadora`, `audio`, `wikioff`, `enem` |
| `estudo` | `true` faz procurar também em artigos e livros, com a Internet ligada |
| `aba_estudar` | `true` mostra a aba Estudar. Só da versão 1.2 em diante: na 1.1, o pacote com este campo é recusado |

## Segurança
- **Um pacote só tem texto.** Ele não roda programa, não baixa nada sozinho e não abre endereço. Qualquer campo diferente destes é recusado.
- **Leia antes de colocar.** O programa mostra tudo o que o pacote diz para a IA. Entra exatamente a versão que você leu; se o autor mudar depois, nada muda no seu PC.
- Os pacotes da comunidade são de outras pessoas e não foram conferidos por nós.
- **Ferramenta é outra coisa:** é código e pode fazer mal. Veja [Ferramentas da comunidade](FERRAMENTAS.md).

[Voltar](README.md)
