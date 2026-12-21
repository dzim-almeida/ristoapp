# `structuredClone` falha em valores reativos do Vue; copie com função própria

- **Data:** 2026-12-18
- **Módulo:** purchasing
- **Spec relacionada:** Purchasing 03 e 04
- **Tipo:** armadilha

## Contexto
O formulário único de edição do fornecedor guarda uma cópia (`baseline`) dos valores para contar alterações. A primeira versão usava `structuredClone(values)` e os testes quebraram com `DataCloneError`.

## Aprendizado
Objetos vindos de `ref`/`reactive` (e do estado do TanStack Form) são `Proxy`, e `structuredClone` não copia `Proxy`. O erro só aparece com dados reativos, não com objetos literais de teste.

## Como aplicar
Copie por função própria que reconstrói o objeto (`cloneEditValues` em `features/purchasing/utils.ts`) ou use `toRaw` antes de clonar. Nos testes de formulário, dê aos mocks de erro do `ApiError` o corpo completo (`field: null`, `details: []`), senão o zod rejeita a resposta e o erro vira genérico.
