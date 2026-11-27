# `frontend/src/shared/composables/` — Composables compartilhados

> Impressão de etiquetas pelo navegador, detecção de entrada por toque e a ponte do painel de ajuste de estoque.

## Propósito

Só entram aqui composables sem regra de nenhuma feature.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `useLabelPrint.ts` | `useLabelPrint`: monta e imprime `BaseLabel` pelo navegador (`print.css`) |
| `useTouchInput.ts` | `useTouchInput`: `true` em telas de toque; o teclado de PIN só aparece nelas |
| `useStockAdjustment.ts` | Ponte do painel de ajuste de estoque (Stock-Count 14 §6.3): uma tela pede o painel (`useStockAdjustment`, `requestStockAdjustment`) e espera a resposta (`created`, `cancelled`, `unavailable`); a feature dona do painel registra o host (`registerStockAdjustmentHost`). Só o contrato, sem regra de negócio, como a ponte de sessão |

## Dependências

- Usa `shared/components` e `shared/assets`.
- Não importa de `features/`. O host do ajuste é `features/movements/components/StockAdjustmentHost.vue`, montado pelo `App.vue` (camada de composição).

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/shared/composables`.

## Docs e specs

- [`components/SUMMARY.md`](../../../../.agent/docs/components/SUMMARY.md): etiquetas e leitor de QR (UI-08 e UI-09)
