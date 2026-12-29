# Printing — Impressão de etiquetas

Módulo **em planejamento**, sem código. Vai imprimir as etiquetas de lote numa impressora do restaurante a partir de qualquer aparelho, inclusive o celular.

## Visão geral

O RistoApp guarda uma fila de impressão. Um agente, instalado num computador do restaurante, busca os trabalhos e os manda para a impressora (piloto: Zebra ZD220, só USB). A etiqueta é montada no backend.

Hoje a impressão é a do navegador (`useLabelPrint`), descrita no [acordo da produção, parte 3](../production/ACORDO-LOTES.md), decisões 74 a 80.

## Ordem de leitura

1. [`ACORDO.md`](./ACORDO.md): fatos, decisões, specs previstas e perguntas abertas.
2. [`learn/README.md`](./learn/README.md): aprendizados.

## Estado do planejamento

Acordo em discussão desde 2026-12-29, com o lote 1 aberto. As specs são escritas depois de o acordo fechar.
