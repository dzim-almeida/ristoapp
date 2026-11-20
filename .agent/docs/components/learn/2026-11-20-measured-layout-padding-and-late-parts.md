# Layout medido: `clientWidth` inclui o padding, e parte que aparece depois não é observada

- **Data:** 2026-11-20
- **Módulo:** components
- **Spec relacionada:** UI 15 (`BaseFilterBar`)
- **Tipo:** armadilha

## Contexto
O `BaseFilterBar` escolhe entre uma linha e a busca em cima medindo as partes. No pareamento, a barra marcava `inline` e o "Aceitar todas" quebrava mesmo assim; no estoque, o contador caía numa terceira linha. Os testes de unidade passavam, porque o jsdom não tem padding nem `ResizeObserver` de verdade.

## Aprendizado
- `clientWidth` conta o padding. As telas passam `p-5` à barra, então a conta via 40 px a mais do que o espaço dos itens.
- O `ResizeObserver` só observa o que existia na montagem. Uma parte com `v-if` que aparece depois (o botão que só surge com os dados) nunca entra na conta.

## Como aplicar
- Espaço útil = `clientWidth` menos `padding-left` e `padding-right` do `getComputedStyle`.
- `watch` nos template refs (`flush: 'post'`) para `observe`/`unobserve` as partes que entram ou saem, e medir de novo.
- Layout medido se confere no navegador (Storybook com Playwright), nas larguras das telas reais: o teste de unidade só cobre a conta.
