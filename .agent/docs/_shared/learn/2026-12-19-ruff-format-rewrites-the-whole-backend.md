# `ruff format` reescreve o backend inteiro: o projeto não é formatado com ruff

- **Data:** 2026-12-19
- **Módulo:** _shared
- **Spec relacionada:** Inventory 55 Revisão 3
- **Tipo:** armadilha

## Contexto
Para deixar um diff pequeno "no padrão", rodei `uv run ruff format src/modules/inventory tests/...`. Ele reformatou 55 arquivos que a tarefa não tocava, e `ruff check` acusa mais de mil achados antigos: o backend não tem formatador nem `[tool.ruff]` no `pyproject.toml`.

## Aprendizado
O estilo do backend é mantido à mão (linhas de até 120 caracteres, `# fmt: skip` em tabelas de testes). Nenhum comando do `ruff` serve como "formatar o que mexi": o `format` altera arquivos inteiros e o `check` é ruído.

## Como aplicar
Não rode `ruff format` nem `ruff check --fix`. Mantenha o estilo do arquivo vizinho e confira só o tamanho das linhas novas. Se rodar por engano, desfaça com `git checkout -- <as pastas que você mesmo reformatou>` (nunca `-- .`) e reaplique a mudança.
