# jsdom: `window.location` não pode ser espionado; injete a navegação

- **Data:** 2026-09-29
- **Módulo:** _shared
- **Spec relacionada:** NAV-01 (casos 12 e 13)
- **Tipo:** armadilha

## Contexto
A recuperação de arquivo ausente recarrega a página com `window.location.assign`. O teste precisava saber se a recarga aconteceu.

## Aprendizado
No jsdom, `window.location` e `location.assign` não são configuráveis: `vi.spyOn(window.location, 'assign')` e `vi.stubGlobal('location', ...)` falham, e chamar `assign` de verdade só gera "Not implemented: navigation".

## Como aplicar
Receba a função como opção com padrão real, como o `createAppRouter(history, { reload })` do `router.ts`, e passe um `vi.fn()` no teste.
