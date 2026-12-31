# Stock-Count 63 — Pote não encontrado pode ser descartado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI) e Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 31](./SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md), [Stock-Count 16](./SPEC-16-VALIDATE-AND-WRITE-OFF-STOCK-COUNT.md) |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisão 205 |

## 1. Objetivo

Um pote estragado é lançado como desperdício, e não como consumo.

## 2. Escopo

**Dentro:** prévia e validação aceitam o pote em `discards`; `post_count_discards` aceita lote inteiro; sugestão "Descartada" para lote vencido; as duas opções na gaveta. **Fora:** pote pesado, irregular ou já usado; contrato da API (o corpo de `discards` não muda); contagens já validadas (nada é recalculado).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/write_off.py` | alterar | `discardable()`, `written_lots()`, sugestão do pote |
| `backend/src/modules/stock_count/services/validation.py` | alterar | `_apply_discards` usa `discardable()` |
| `backend/src/modules/inventory/services/count_ledger.py` | alterar | `post_count_discards` aceita lote inteiro |
| `frontend/.../stock-count/components/PendingUnreadLabelCard.vue` | alterar | opções e textos do pote |

## 7. Decisões desta spec

1. A quantidade é o saldo do lote na validação. A linha leva o lote, sem etiqueta, como a linha de consumo do pote; a etiqueta acompanha o saldo (fica fora do estoque; o estorno a devolve).
2. O pote descartado sai de `lots`: nunca é baixado duas vezes nem entra na diferença de consumo.
3. Pote sem saldo não é listado, e um descarte dele é recusado (`PENDING_ITEM_INVALID`).
4. Causa e justificativa como nas porções, sem PIN, com a referência da contagem.

## 9. Critérios de aceite

- [x] Prévia e validação aceitam o pote; o saldo do lote zera uma vez só.
- [x] A etiqueta fica fora do estoque; o estorno desfaz a linha e a devolve.
- [x] Relatório e CMV contam o pote em perdas, não em consumo.
- [x] Pote vazio recusado; outra empresa não alcança o pote.
- [x] A gaveta mostra as duas opções, com o texto "O pote...".

## 10. Casos de teste

`test_count_discards.py` (lote inteiro e estorno), `test_write_off_label_discards.py` (descarte, estorno, pote vazio, outra empresa), `test_pendings_preview.py` e `test_unread_labels.py` (prévia e sugestão), `test_cmv_cycles_api.py` (perdas), `PendingsDrawer.test.ts`.
