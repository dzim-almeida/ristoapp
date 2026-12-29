# Em teste, abrir outro menu logo após escolher um item pede um timer a mais

- **Data:** 2026-12-13
- **Módulo:** _shared
- **Spec relacionada:** Stock-Count 34
- **Tipo:** armadilha

## Contexto
Um caso de `ExecutionsTable.test.ts` abria três menus de linha em sequência. Passava sozinho (`-t`) e falhava com o arquivo inteiro: o terceiro menu ficava com `aria-expanded="false"`.

## Aprendizado
Depois do clique num item, um `flushPromises()` não basta para o menu (`reka-ui`) terminar de fechar. A causa provável é a devolução do foco ao gatilho, um timer depois, que fecha o menu recém-aberto.

## Como aplicar
No helper que escolhe o item, depois do `flushPromises()`: `await new Promise((resolve) => setTimeout(resolve))` e outro `flushPromises()`.
