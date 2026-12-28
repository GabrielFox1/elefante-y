# Leitores de formatos antigos
Cada pasta é uma cópia parada do programa de um formato do banco. Serve só para **ler** banco antigo no comando `atualizar`. Não edite.

**Regra:** antes de mudar o formato do banco:
1. copie `banco.py`, `codigos.py` e `apertado.py` para `antigos/v<número de hoje>`, e também o `pdfs.py` de `antigos/v10` (ele só aponta para o atual);
2. some 1 em `FORMATO`, no `banco.py`;
3. acrescente a versão no teste `BancoAntigo` (`test_consertos.py`).

O leitor antigo usa os `codigos.py` e `apertado.py` atuais. Se um deles mudar, um teste avisa.
