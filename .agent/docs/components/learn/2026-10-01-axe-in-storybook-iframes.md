# Axe em lote nas stories: `axe-core` servido pelo Storybook, um iframe por story

- **Data:** 2026-10-01
- **Módulo:** components
- **Spec relacionada:** UI-04 (critério "axe sem violações em todas as stories")
- **Tipo:** padrão validado

## Contexto
Conferir o painel de acessibilidade story por story não escala. O `axe-core` (dependência do `@storybook/addon-a11y`) é servido pelo Storybook em `/node_modules/axe-core/axe.min.js`.

## Aprendizado
Na aba do Storybook (`npm run storybook`), um script cria um iframe `/iframe.html?id=<story>&viewMode=story`, espera cerca de 1,5 s, injeta o `axe.min.js` no documento do iframe e roda `axe.run(document, { rules: { region, landmark-one-main, page-has-heading-one: desligadas } })`. Rode em lotes de até 10 stories: o JavaScript do navegador do app tem limite de 45 s por chamada.

## Como aplicar
Use esse lote para o critério de axe das specs de UI; as exceções de regras da story (parâmetro `a11y`) precisam ser repetidas no `axe.run`.
