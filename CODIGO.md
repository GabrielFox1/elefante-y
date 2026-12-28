# Como o código está organizado
O programa é um servidor local em Python, que só atende este computador, e uma tela em HTML aberta numa janela do Edge.

| Pasta | O que tem |
|---|---|
| `ferramentas/elefante-y-1.2` | O Elefante Y: o banco que encolhe, guarda e procura textos |
| `ferramentas/telinha` | O programa: servidor, conversa com a IA e ferramentas |
| `ferramentas/telinha-vidro` | O código da tela, que vira um `tela.html` só |
| `distribuicao` | Monta os três instaladores |
| `ferramentas/telinha/pacotes.py` | Os [pacotes de uso](PACOTES.md): só texto, nunca código |
| `como-usar` | Os textos de ajuda, para a pessoa e para outras IAs |
| `testes` | Os testes |

## O caminho de uma pergunta
1. `servidor.py` recebe o pedido da tela.
2. `resposta.py` confere os limites e espera a vez da placa de vídeo.
3. `turno.py` entende o pedido, procura, escreve e confere. Cada etapa é uma função.
4. `conversa.py` tem as instruções que a IA recebe; `acervo.py` cuida dos textos guardados.

## Rodar e testar
Precisa do Windows e do Python 3.14.

```
py -3.14 -m pip install ruff pytest
py -3.14 testes/roda.py rapido
py -3.14 testes/roda.py
py -3.14 -m ruff format .
```

Os testes não usam IA nem internet. Mudou a conversa de propósito? O próprio `testes/programa/test_conversa.py` ensina a gravar o novo esperado.
