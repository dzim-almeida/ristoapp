# "Imprimir etiquetas" chama `window.print()` e trava a aba do painel do navegador

- **Data:** 2026-12-04
- **Módulo:** _shared
- **Spec relacionada:** verificação da série da contagem e etiqueta
- **Tipo:** ambiente

## Contexto
Na verificação ponta a ponta, o botão "Imprimir etiquetas" (prévia, lote e aparelho) abre o diálogo de impressão do navegador pelo `useLabelPrint`.

## Aprendizado
No painel do app, o diálogo de impressão não aparece e a aba deixa de responder: screenshots e cliques param, e a aba se perde. A impressão já foi gravada no servidor antes do `window.print`, então as etiquetas ficam marcadas como impressas mesmo assim.

## Como aplicar
Depois de cada carga completa da página (navigate ou reload), antes de clicar em qualquer "Imprimir": `window.print = () => console.info('[verify] print skipped')` pelo `javascript_tool`. Recarregar desfaz o stub. Registre a impressão física como "não verificado".
