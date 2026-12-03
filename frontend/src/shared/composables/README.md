# `frontend/src/shared/composables/` — Composables compartilhados

> Impressão de etiquetas pelo navegador, detecção de entrada por toque e as pontes do painel de ajuste de estoque e do diálogo de perda declarada.

## Propósito

Só entram aqui composables sem regra de nenhuma feature.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `useLabelPrint.ts` | `useLabelPrint`: monta e imprime `BaseLabel` pelo navegador (`print.css`) |
| `useTouchInput.ts` | `useTouchInput`: `true` em telas de toque; o teclado de PIN só aparece nelas |
| `useStockAdjustment.ts` | Ponte do painel de ajuste de estoque (Stock-Count 14 §6.3): uma tela pede o painel (`useStockAdjustment`, `requestStockAdjustment`) e espera a resposta (`created`, `cancelled`, `unavailable`); a feature dona do painel registra o host (`registerStockAdjustmentHost`). Só o contrato, sem regra de negócio, como a ponte de sessão |
| `useDeclaredLoss.ts` | Ponte do diálogo de perda declarada (Transactions 20 §6.1): uma tela pede para declarar ou corrigir (`useDeclaredLoss`, `requestDeclaredLoss`) e espera `saved`, `cancelled` ou `unavailable`; a feature `movements` registra o host (`registerDeclaredLossHost`) |
| `useLabelReading.ts` | Ponte do diálogo "Ler etiqueta" (Inventory 32 §12.1): uma tela pede para abrir a leitura, por ids, pelo código do lote e o rótulo da porção ou numa OP (`useLabelReading`, `requestLabelReading`) e espera `closed` (com `changed`) ou `unavailable`; a feature `inventory` registra o host (`registerLabelReadingHost`) |

## Dependências

- Usa `shared/components` e `shared/assets`.
- Não importa de `features/`. Os hosts do ajuste e da perda declarada são `features/movements/components/StockAdjustmentHost.vue` e `DeclaredLossHost.vue`, montados pelo `App.vue` (camada de composição).

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/shared/composables`.

## Docs e specs

- [`components/SUMMARY.md`](../../../../.agent/docs/components/SUMMARY.md): etiquetas e leitor de QR (UI-08 e UI-09)
