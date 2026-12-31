# Stock-Count 63 — Motivo "faturamento a confirmar" no CMV (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Sales 31](../../sales/completed/SPEC-31-INCOMPLETE-REVENUE-SALES.md), [Stock-Count 60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) |
| Bloqueia     | [Stock-Count 64](./SPEC-64-FRONT-REVENUE-LABELS-STOCK-COUNT.md), [Stock-Count 62](../SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **239**, 234, 269; decisão 218 do [acordo do CMV](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) |

> **Revisão 1 (2026-12-31), implementação.** Como a spec pede. O caso 07 ganhou um teste próprio, além do de papéis que já existia. A suíte completa fica para o fim do grupo C ([roteiro da remodelagem](../../sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).

---

## 1. Objetivo

Um ciclo com lançamento de faturamento incompleto fica sem CMV % e diz por quê. Sem esta spec, ele ficaria sem porcentagem e **sem motivo**, porque `cycle_sales` só olha `gaps` e `without_value`.

## 2. Escopo

**Dentro do escopo:** o motivo, a lista de lançamentos e a soma do período. **Fora do escopo:** religar a leitura (Stock-Count 62); texto da tela (Stock-Count 64).

## 3. Arquivos afetados

| Arquivo (em `backend/`) | Ação | O quê |
|---------|------|-------|
| `src/modules/stock_count/schemas/cmv.py` | alterar | `SalesReason.INCOMPLETE_VALUE`, `CycleSalesOut.postings_incomplete_value` |
| `src/modules/stock_count/services/cycle_sales.py` | alterar | §6 |
| `tests/modules/stock_count/test_cycle_sales_api.py` | alterar | §10 |

## 4. Contrato da API

`GET /stock-count/cmv`, `/cmv/cycles/{id}` e o relatório da contagem, só admin. `sales.reasons` pode trazer `incomplete_value`, e `sales` ganha `postings_incomplete_value: list[SalesPostingOut]`. O frontend atual lê `reasons` como texto livre e mostra a frase geral para motivo desconhecido (`salesReasonLines`): a troca não quebra a tela.

## 5. Schemas

```python
class SalesReason(StrEnum):
    ...
    MISSING_VALUE = "missing_value"  # a posting without value
    INCOMPLETE_VALUE = "incomplete_value"  # part of the products has no value and nobody confirmed the total
    NO_REVENUE = "no_revenue"
```

A ordem é a das respostas: entra logo depois de `MISSING_VALUE`.

## 6. Especificação técnica

Em `cycle_sales`, depois do teste de `summary.without_value`:

```python
if summary.incomplete_value:
    reasons.append(SalesReason.INCOMPLETE_VALUE)
```

`postings_incomplete_value=_postings(summary.incomplete_value)`, e lista vazia no ramo sem `summary`. `period_sales` não muda: já usa só quem tem `revenue`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Motivo próprio, e não `missing_value` | A saída é outra: confirmar no detalhe, sem cancelar nem lançar de novo |

## 8. Ajustes em outras specs

Nota já aplicada na [Stock-Count 60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) e na [Stock-Count 62](../SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) (dependência).

## 9. Critérios de aceite

- [x] Com a leitura ligada por `monkeypatch`, nenhum ciclo fechado fica sem porcentagem e sem motivo.
- [x] Com a leitura desligada, as respostas são as de hoje.
- [x] CMV em R$ igual antes e depois de confirmar.
- [x] Suíte inteira verde com `TEST_DB=local`. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

Com `SALES_COMPARISON_ENABLED` ligada por `monkeypatch`, como os vizinhos.

| # | Caso | Esperado |
|---|------|----------|
| 01 | Ciclo com um lançamento pendente | `reasons=["incomplete_value"]`, o código dele, sem porcentagem |
| 02 | Confirmar o faturamento | Porcentagem aparece; CMV em R$ igual |
| 03 | Um lançamento sem valor e outro pendente | Os dois motivos, nessa ordem |
| 04 | Dois ciclos, um pendente | O período usa só o confiável: `cycles_used=1` |
| 05 | Pendente cancelado | `missing_days`, não `incomplete_value` |
| 06 | Lançamento pendente de outra empresa nos mesmos dias | Não aparece |
| 07 | Estoquista e cozinheiro | `403`, como hoje |
| 08 | Leitura desligada | `sales` nulo |
