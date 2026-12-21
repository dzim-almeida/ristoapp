# Fixtures do frontend: a contagem padrão tem nome; a antiga de rotina é `oldRoutineExecution()`

- **Data:** 2026-12-21
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 54
- **Tipo:** armadilha

## Contexto

Com `name` e `display_name` na execução (Stock-Count 49) e as rotinas fora do produto (Stock-Count 53), a fixture `execution()` do frontend deixou de ser "a contagem da rotina Bebidas e Bar". Os testes das telas que esperavam o título pela origem (`ExecutionProgressView`, `ReviewView`, `ResultView`, `CancelExecutionDialog`) passaram a esperar o `display_name`, e os de cabeçalho mostram "Contagem avulsa".

## Aprendizado

- `execution()` e `EXECUTIONS` são contagens avulsas **com nome** (`name` e `display_name` "Câmara fria — sexta"). Para a contagem antiga, sem nome, use `oldRoutineExecution()` (`name: null`, `display_name: 'CT-0040'`, rotina "Semanal").
- O título da contagem é sempre `executionTitle(execution)` (o `display_name`); a origem só aparece como nota nas contagens sem nome (`executionOriginNote`). Teste de tela não monta o título pela origem.
- Na tabela da Visão Geral a primeira linha tem `data-part="title"` e a nota `data-part="origin-note"`; `origin` não existe mais ali.
- Os seletores de responsável da contagem recebem a lista sem o cozinheiro: `useResponsibles` filtra por padrão, e `RESPONSIBLES` das fixtures traz um cozinheiro para provar isso.

## Como aplicar

Ao escrever teste de tela com título, parta de `execution()`; para o caso "contagem antiga", `oldRoutineExecution()`. Não reintroduza `routine` na fixture padrão.
