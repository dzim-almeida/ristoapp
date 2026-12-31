# Specs com o mesmo número em branches paralelas: renumere na branch de trabalho antes do merge

- **Data:** 2026-12-31
- **Módulo:** _shared
- **Spec relacionada:** Stock-Count 68 e 69 (merge da `develop` na `feat/sales-remodel`)
- **Tipo:** armadilha

## Contexto
A `develop` e a `feat/sales-remodel` criaram, cada uma, uma Stock-Count 63 e uma 64. O git não acusa conflito: os arquivos têm nomes diferentes. O validador do Harness também não acusa.

## Aprendizado
Antes do merge, toda menção a "Stock-Count 63" na branch de trabalho é dela, e a troca do número é mecânica. Depois do merge, as menções dos dois lados se misturam em índices, CHANGELOG, comentários e testes, e cada uma precisa ser lida.

## Como aplicar
Ao levar a `develop` para uma série: compare os números de spec criados dos dois lados. Se houver repetição, renumere na branch de trabalho num commit próprio (`git mv` e as referências, inclusive "63 e 64", `[63](...)` e os nós dos diagramas), registre a troca no roteiro da série e só então faça o merge.
