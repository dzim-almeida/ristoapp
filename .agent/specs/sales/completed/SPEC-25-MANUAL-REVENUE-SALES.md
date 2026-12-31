# Sales 25 — Valor opcional no registro manual (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Sales 20](./SPEC-20-ANALYTIC-SALES-SALES.md) (concluída) |
| Bloqueia     | [Sales 28](./SPEC-28-WINDOW-SUMMARY-SALES.md), [Sales 29](./SPEC-29-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões **219**, 220, 221, 227; fatos F6 e F10; Vendas 29 do [acordo de vendas](../../../docs/sales/ACORDO.md) |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** nenhuma mudança na regra; na tela, "Valor total vendido" vira "Faturamento do período" ([Sales 37](../SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md), 258).

---

## 1. Objetivo

O registro manual passa a aceitar o **total vendido no período**. Hoje ele grava `total_revenue = null` sempre, e um lançamento sem valor anula o faturamento da janela inteira. O campo é opcional: sem ele, tudo fica como hoje.

## 2. Escopo

**Dentro do escopo**
- Campo `revenue` no corpo de `POST /sales/postings` e `/preview`, só com `source = "manual"`.
- Cobertura da receita de 100% quando há valor.

**Fora do escopo**
- Valor por item do registro manual: a decisão 219 é um total por registro.
- Editar o valor de um lançamento já confirmado: lançamento não é editado (F10). Cancela e registra de novo.
- Motivo "registro sem valor" na leitura: Sales 28 e [Stock-Count 60](../../stock-count/completed/SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md).
- Tela: Sales 29.

## 3. Arquivos afetados

Conferidos no código em 2026-12-30 (commit `e10f6896`). Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/schemas/postings.py` | alterar | Tipo `ManualRevenue`, campo `PostingRequest.revenue`, regra no `body_matches_the_source` |
| `src/modules/sales/services/planning.py` | alterar | `compute_coverage(products, revenue=None)`; `build_plan` passa `request.revenue` |
| `tests/modules/sales/conftest.py` | alterar | `manual_body(..., revenue=None)` só inclui a chave quando vier valor |
| `tests/modules/sales/test_sales_manual_revenue_api.py` | criar | §10 |

**Sem mudança, conferido:** `services/confirming.py` (`_posting_row` já grava `total_revenue` e `covered_revenue` quando `coverage.revenue.total > 0`), `services/review.py` (devolve `plan.coverage`), `services/history.py`, models e migração. O `CHECK coverage_valid` aceita `covered = total`.

`compute_coverage` tem um só chamador (`build_plan`), e nenhum teste a usa direto. Nenhum teste existente quebra: o campo é novo e opcional.

## 4. Contrato da API

`POST /sales/postings/preview` e `POST /sales/postings`, corpo ganha:

```json
{ "source": "manual", "period_start": "2026-11-09", "period_end": "2026-11-15", "revenue": "2800.00", "lines": [ ... ] }
```

| Situação | Resposta |
|----------|----------|
| Sem `revenue`, ou `null` | Como hoje |
| `revenue` com `source = "file"` | `422 VALIDATION_ERROR` |
| Zero, negativo, mais de 2 casas, acima de 999.999.999.999,99 ou número JSON | `422 VALIDATION_ERROR` com `details[].field = "revenue"` |
| Estoquista ou cozinheiro | `403 FORBIDDEN_ROLE` (como hoje) |

Resposta sem campo novo: o valor aparece em `coverage.revenue` (`covered` = `total` = valor, `percent` = `"100.0"`), na conferência, no lançamento, no detalhe e, em `revenue_percent`, na lista.

## 5. Schemas

```python
ManualRevenue = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999999999.99"), decimal_places=2)]


class PostingRequest(BaseModel):
    ...
    # The total sold in the period, manual entry only (decision 219). None = the posting has no value
    revenue: ManualRevenue | None = None
```

No `body_matches_the_source`:

```python
        if self.source == "file" and self.revenue is not None:
            raise ValueError("O valor total é só do registro manual.")
```

## 6. Especificação técnica

```python
def compute_coverage(products: list[PlanProduct], revenue: Decimal | None = None) -> CoverageOut:
    """Recipes and resale items cover; "Ignorar" does not (Sales 03 §6.1). A manual entry has no value per
    product: its total, when given, is all covered, because every line has a destination (decision 219)."""
    coverage = pairing.coverage_of([(p.target_kind != LinkTarget.IGNORE, p.quantity, p.revenue) for p in products])
    if revenue is None:
        return coverage
    return coverage.model_copy(update={"revenue": pairing.share(revenue, revenue)})
```

- `sale_posting_products.revenue` continua nulo nas linhas do registro manual: o total não é rateado entre os itens.
- O log de confirmação não ganha o valor.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Cobertura de 100% com valor | O registro manual não tem "Ignorar": toda linha é ficha ou revenda. O total pode incluir itens que a pessoa não digitou, e a tela pede o total do caixa. Não há como medir essa diferença sem inventar dado |
| D2 | Zero é recusado, não tratado como "sem valor" | O `CHECK` grava nulo para faturamento zero (F10). Aceitar zero e mostrar "sem valor" confundiria. Dia sem venda é marcação própria (Sales 26) |
| D3 | Nenhum campo novo na saída | `coverage.revenue.total` já carrega o valor |

## 8. Ajustes em outras specs

Ao concluir: nota de revisão na [Sales 04](./SPEC-04-MANUAL-ENTRY-PERIOD-SALES.md) e na [Sales 05](./SPEC-05-REVIEW-SALES.md) (o corpo aceita `revenue`) e na decisão 29 do [acordo de vendas](../../../docs/sales/ACORDO.md).

## 9. Critérios de aceite

- [x] Registro manual com valor grava `total_revenue = covered_revenue = valor`, e sem valor grava os dois nulos.
- [x] A conferência mostra a mesma cobertura que a confirmação grava.
- [x] Arquivo com `revenue` no corpo responde `422`.
- [x] Nenhuma migração nova (`uv run alembic check` sem operações).
- [x] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

`tests/modules/sales/test_sales_manual_revenue_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Confirmar manual com `"2800.00"` | `201`; `coverage.revenue` = 2800.00 / 2800.00 / `"100.0"`; linha do banco com os dois valores |
| 02 | Conferência com o mesmo corpo | Mesma cobertura do caso 01; nada gravado |
| 03 | Manual sem `revenue` e com `null` | `total_revenue` e `covered_revenue` nulos; `percent` nulo |
| 04 | Arquivo com `revenue` | `422 VALIDATION_ERROR`; nada gravado |
| 05 | `"0"`, `"-1.00"`, `"10.001"`, `"1000000000000.00"` e `2800` (número) | `422` em cada um, com `revenue` em `details[].field` |
| 06 | Limite `"0.01"` e `"999999999999.99"` | `201` |
| 07 | Lista e detalhe do lançamento do caso 01 | `revenue_percent = "100.0"`; os produtos com `revenue` nulo |
| 08 | Estoquista e cozinheiro, com valor, em `/preview` e `/postings` | `403`; nada gravado |
| 09 | Admin da empresa B lê o lançamento da A | `404 POSTING_NOT_FOUND`; a lista da B não o traz |
| 10 | Cancelar o lançamento do caso 01 e registrar de novo com outro valor | Os dois existem; só o segundo está confirmado, com o valor novo |

**Concorrência (decisão 220):** não se aplica. A spec não cria regra de corrida; a serialização das confirmações continua coberta por `test_sales_confirm_concurrency.py`.
