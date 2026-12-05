# Trocar tabela por cartão: `matchMedia` lido na criação, desktop sem ele

- **Data:** 2026-11-26
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 13
- **Tipo:** padrão validado

## Contexto
O responsivo das contagens troca tabelas por cartões, a barra de filtros por um painel e ações de lugar conforme a largura. A feature já usava o `useMediaQuery` da VueUse em dois componentes.

## Aprendizado
- O `useMediaQuery` da VueUse começa `false` até a montagem e fica `false` no jsdom (sem `matchMedia`): com "celular = não largo", o desktop pisca o layout de celular e todos os testes existentes passam a montar a versão de celular.
- Trocar por CSS (`hidden sm:block` / `sm:hidden`, como o `DeviceTable` do operational) deixa as duas versões no DOM: cada texto aparece duas vezes para o leitor de tela e o `getByText` dos testes acha dois.
- O `composables/useScreen.ts` (`usePhone`, `useTablet`) lê o `matchMedia` na criação e devolve `false` sem ele: a tela é a de desktop nos testes antigos, e os testes do responsivo chamam `mockScreenWidth(390 | 768 | 1280)` (`test-screen.ts`, só dos testes, porque importa o `vitest` e as stories importam o `test-utils.ts`).

## Como aplicar
Para uma variação de layout por largura nas telas de contagem, use `usePhone`/`useTablet` com `v-if`, e o `BaseTable` com `:stacked="phone"` e o slot `card` para cartões. Nos testes, `mockScreenWidth` e `vi.unstubAllGlobals()` no `afterEach`; num `describe` interno que limpa o `document.body`, desmonte o `wrapper` antes (o `afterEach` interno roda antes do externo, e um teleporte desmontado depois do `body` vazio quebra com "reading 'nextSibling'").
