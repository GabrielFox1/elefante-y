# Ferramentas da comunidade
**Pacote é só texto. Ferramenta é código, e código pode fazer mal ao PC.** Por isso as duas têm etiquetas e regras diferentes.

| | Pacote de uso | Ferramenta |
|---|---|---|
| Etiqueta no GitHub | `elefante-y-pacote` | `elefante-y-ferramenta` |
| O que é | texto que muda o jeito da IA | um programa |
| O Elefante Y instala? | sim, depois de você ler | **não** |

## Como é hoje
Em **Ferramentas**, **Adicionar ferramentas**, **Ver as da comunidade**, o programa mostra a lista, o autor, a licença, as estrelas e a data. O botão abre a página no GitHub. **Ele não baixa, não instala e não roda nenhuma.**

Estrela quer dizer que alguém gostou, não que alguém conferiu.

## Publicar a sua
1. Crie um repositório público no GitHub, com um README que diga o que ela faz e uma licença.
2. Ponha na raiz um arquivo `ferramenta.json`, como o de baixo.
3. Em **About**, adicione o tópico `elefante-y-ferramenta`.

O programa ainda não lê o `ferramenta.json`. Ele serve para as pessoas lerem e para o dia em que der para instalar.

## O arquivo
```json
{
  "formato": 1,
  "nome": "Tradutor local",
  "descricao": "Traduz um texto sem internet.",
  "versao": "1.0.0",
  "licenca": "GPL-3.0",
  "precisa_do_elefante": "1.2.0",
  "entrada": "texto",
  "saida": "texto",
  "comando": ["tradutor.py"],
  "pede": {
    "internet": [],
    "pastas": [],
    "placa_de_video": false
  },
  "arquivos": [
    {
      "url": "https://github.com/dono/tradutor/releases/download/v1.0.0/tradutor.zip",
      "tam": 1200000,
      "sha256": "a impressão digital do arquivo, com 64 letras e números"
    }
  ]
}
```

| Campo | Regra |
|---|---|
| `formato` | sempre `1`, por enquanto |
| `nome`, `descricao` | até 40 e 300 letras |
| `versao` | três números; cada mudança ganha um número novo |
| `entrada`, `saida` | `texto`, `imagem` ou `arquivo` |
| `comando` | o arquivo Python que abre e os argumentos, em lista, nunca uma linha de terminal |
| `pede.internet` | os sites que ela usa; vazio quer dizer nenhum |
| `pede.pastas` | as pastas que ela lê; vazio quer dizer só o que a pessoa entregar |
| `arquivos` | endereço, tamanho e `sha256` de cada arquivo, só de Releases do próprio repositório |

## Como seria instalar com segurança
**Nada disto existe ainda.** Só ligamos a instalação quando os quatro estiverem prontos e testados.

1. **Versão presa.** Entra exatamente a versão que a pessoa viu, pelo código do commit. O autor mudou depois? Nada muda no PC. Atualizar é outro pedido, que mostra o que mudou.
2. **Conferência.** O tamanho e o `sha256` precisam bater. Endereço de fora do repositório, arquivo que tenta sair da pasta e campo desconhecido são recusados. Isso prova que o arquivo é o mesmo, **não prova que ele é bom**.
3. **Aviso claro.** Antes de instalar, uma tela com o autor, a licença, o que a ferramenta pede e a frase "Este programa foi feito por outra pessoa e pode ler ou apagar os seus arquivos". O botão não vem marcado e nenhum pacote instala ferramenta sozinho.
4. **Isolamento.** Ela roda separada do Elefante Y, numa caixa do Windows (AppContainer) sem internet, sem ver as pastas da pessoa e com limite de tempo e memória. Recebe só o texto ou o arquivo entregue e devolve só o resultado. O que ela pedir a mais, a pessoa libera um por um.

Python sozinho não isola nada: separar a pasta ou o processo não impede o código de ler o disco. Sem a caixa do Windows funcionando, a instalação continua desligada.

Tirar a ferramenta apaga a pasta dela inteira. E uma lista de ferramentas ruins, publicada no nosso GitHub, serve para avisar quem já instalou.

[Voltar](README.md)
