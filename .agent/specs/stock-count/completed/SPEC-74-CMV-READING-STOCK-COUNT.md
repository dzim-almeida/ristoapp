# Stock-Count 74 — CMV dos ciclos no contrato público (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração e sem rota |
| Dependências | [Stock-Count 73](./SPEC-73-CLOSINGS-READ-STOCK-COUNT.md), [Production 27](../../production/completed/SPEC-27-NESTED-SEMI-USE-PRODUCTION.md), [Sales 28](../../sales/completed/SPEC-28-WINDOW-SUMMARY-SALES.md) |
| Bloqueia     | [Stock-Count 72](./SPEC-72-NESTED-PRODUCTION-STOCK-COUNT.md), [Dashboard 02](../../dashboard/completed/SPEC-02-CMV-DASHBOARD.md), [Dashboard 03](../../dashboard/completed/SPEC-03-ITEMS-LIST-DASHBOARD.md) |
| Referência   | [Especificação do Painel](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §3.2, §4.1, §4.2 e §4.6; [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) |

> **Numeração (2027-01-01):** era a Stock-Count 71. Mudou na união com a `develop`, que já usava esse número.

> **Revisão 1 (2026-12-31), implementação:** `_build` e `_Built` viraram `read_book` e `CycleBook`, porque outro arquivo passou a usá-los. O previsto é calculado em `cmv_reading.py`, sem a função `forecast_value`. `nested_of` fica em `cmv.py`, para a Stock-Count 72.

> **Revisão 2 (2026-12-31):** `get_cmv_reading` ganhou `with_sales`, verdadeiro por padrão. Falso, não consulta as vendas (Dashboard 03, Revisão 1).

---

## 1. Objetivo

Entregar ao Painel, numa leitura só, o que cada ciclo completo gastou: por insumo, por caminho (vendas, produção, perdas, não explicado) e, com vendas, o faturamento e o previsto pelas fichas. Entrega também o estoque contado em cada contagem. **Nenhuma conta nova de CMV:** é o mesmo cálculo da tela da Contagem.

## 2. Escopo

**Dentro do escopo:** `get_cmv_reading` no `public.py` e o previsto pelas fichas.
**Fora do escopo:** somar ciclos, agrupar e calcular percentuais (Dashboard 02); mudar o que a Contagem mostra (Stock-Count 72); revisões do ciclo ("revisado em"), que o Painel não mostra; religar as vendas, que é a última spec do lote (Stock-Count 62).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/cmv.py` | alterar | `ItemCycle.initial_balance`; `_Built.totals`; `_build(minimum=2)`; `stock_at` e `forecast_value` (§6) |
| `backend/src/modules/stock_count/services/cmv_reading.py` | criar | DTOs e `get_cmv_reading` |
| `backend/src/modules/stock_count/public.py`, `README.md` | alterar | Exporta os nomes da §5, mais `SalesReason` e os schemas `CycleSalesOut`, `CodeRefOut`, `DayRangeOut`, `SalesPostingOut` e `SalesOverlapOut`, que o Painel devolve iguais; índice |
| `backend/tests/test_architecture.py` | alterar | `STOCK_COUNT_PUBLIC_API` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `stock_count` e uso de `get_nested_semi_use` |
| `backend/tests/modules/stock_count/test_cmv_reading_public.py` | criar | §10 |

`build_cycles` e `ItemCycle` também são usados por `test_cycles_properties.py`: o campo novo tem valor padrão zero, então nada quebra.

## 4. Contrato da API

Nenhuma rota.

## 5. Tipos e função pública

```python
@dataclass(frozen=True, slots=True)
class ItemFigures:
    """An item inside one cycle, in R$. opening + purchases + initial_balance + cost_adjustments - closing = cmv."""

    item_id: uuid.UUID  # the newest item of the family
    name: str
    is_semi_prepared: bool
    opening: Decimal
    purchases: Decimal
    initial_balance: Decimal  # an item registered with stock in the middle of the cycle
    cost_adjustments: Decimal  # signed
    produced: Decimal  # semi-prepared only: what the orders put in the stock
    losses: Decimal
    closing: Decimal

    @property
    def cmv(self) -> Decimal: ...


@dataclass(frozen=True, slots=True)
class CmvPath:
    """The CMV of a cycle by where it left the stock. The five parts add up to the total."""

    production: Decimal  # semi-prepared items that left, without the ones used in other ones
    losses: Decimal
    adjustments: Decimal  # stock adjustments + other exits - count surpluses; signed
    unexplained: Decimal  # without taking the sales out: the reader does it, when it can
    total: Decimal


@dataclass(frozen=True, slots=True)
class CycleSalesReading:
    detail: CycleSalesOut  # the same reasons, days and postings of the count screen
    revenue: Decimal | None  # None without a reliable revenue
    expected_raw: Decimal | None  # "Vendas" of the path; None when the days cannot be compared
    forecast: Decimal | None  # everything the recipes expected; None along with expected_raw


@dataclass(frozen=True, slots=True)
class CycleReading:
    start: ClosingRef
    end: ClosingRef
    items: tuple[ItemFigures, ...]
    path: CmvPath
    sales: CycleSalesReading | None  # None while the comparison is off


@dataclass(frozen=True, slots=True)
class CmvReading:
    cycles: Mapping[uuid.UUID, CycleReading]  # by the count that ends the cycle; only complete cycles
    stocks: Mapping[uuid.UUID, Mapping[uuid.UUID, Decimal]]  # {count: {item: R$ in stock at its cut}}


async def get_cmv_reading(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    cycles: Collection[uuid.UUID] = (),
    stocks: Collection[uuid.UUID] = (),
) -> CmvReading: ...
```

## 6. Especificação técnica

### 6.1. Uma leitura do livro

`_build` ganha `minimum: int = 2` e guarda os totais já juntados por família (`_Built.totals`). A Contagem chama como hoje. `get_cmv_reading` chama com `minimum=1`: com uma contagem só não há ciclo, mas há estoque contado.

`stock_at(totals, index, items)` (pura): soma dos segmentos `0..index` de cada insumo exigido pela contagem. É a mesma soma que `build_cycles` usa no fim do ciclo.

Ciclo incompleto, id desconhecido ou de outra empresa: ausente da resposta. `stocks` só responde contagem completa.

### 6.2. Compras e saldo inicial separados

`ItemCycle.entries` continua somando compras e saldo inicial, e a Contagem não muda. O campo novo `initial_balance` permite `purchases = entries − initial_balance`. Sem a separação, "Compras recebidas" não bateria com o anel de fornecedores ([Inventory 67](../../inventory/completed/SPEC-67-PURCHASE-TOTALS-REFERENCE-PRICE-INVENTORY.md) §6.4).

### 6.3. Caminho do CMV

`N` = soma de `get_nested_semi_use(breaks=cortes)` no segmento do ciclo, só dos preparos que estão no ciclo (Production 27 §6.4).

| Campo | De `Parts` |
|-------|------------|
| `production` | `semi_out − N` |
| `losses` | `losses` |
| `adjustments` | `adjustments + others − surpluses` |
| `unexplained` | `raw_counted − semi_produced + N` |

A soma dos quatro é o `total`. As vendas saem de `unexplained` em quem lê, porque um período de vários ciclos só desconta quando **todos** os ciclos têm vendas comparáveis.

### 6.4. Vendas e previsto pelas fichas

Só com `sales_comparison_on()`. Mesma janela (`cycle_window`), mesmo julgamento (`get_sales_summaries`) e mesmos motivos (`cycle_sales`) da Contagem. A diferença é ler **todos** os insumos vendidos (`item_ids=None`), porque o previsto inclui os preparos.

- `expected_raw` = `sales_value(...)`, sem mudança: insumos comprados que a contagem do fim exigiu.
- `forecast` = `expected_raw` + o valor dos preparos vendidos nos pratos (`forecast_value`). O tipo de cada insumo vendido fora do ciclo vem de uma chamada de `get_stock_items`.
- O preparo entra no previsto mesmo quando o grupo Preparos não conta no CMV: o que ele levou de insumo comprado está no CMV do ciclo.
- Lançamento sem valor em R$ tira só `revenue`; `expected_raw` e `forecast` continuam (decisão 219 de vendas).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma função para ciclos e estoques | O livro da empresa é lido uma vez só; duas funções leriam duas vezes |
| D2 | `unexplained` sai sem descontar as vendas | §6.3. Evita desfazer a conta quando um dos ciclos não tem vendas |
| D3 | O preparo usado em outro preparo é descontado aqui | A mesma regra serve à Contagem (Stock-Count 72) sem ser escrita duas vezes |
| D4 | Reusa `CycleSalesOut` e `SalesReason` | Uma lista de motivos só, igual nas duas telas |
| D5 | Sem revisões do ciclo | Custam consultas por ciclo e o Painel não as mostra |

## 8. Ajustes em outras specs

Ao concluir, nota na [Stock-Count 60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md): o previsto pelas fichas (com preparos) existe só no contrato público.

## 9. Critérios de aceite

- [x] Casos da §10 verdes; `test_cmv_*.py`, `test_cycle*.py`, `test_item_replacement_cmv.py`, `test_report_cycle.py` e `test_architecture.py` verdes sem mudança (arquivos que usam `cmv.py`; a suíte completa roda no fim do lote).
- [x] O total de cada ciclo é igual ao de `GET /stock-count/cmv`.
- [x] Mesmo número de consultas com 1 e com 5 ciclos, nenhuma com trava.

## 10. Casos de teste

`test_cmv_reading_public.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Dois ciclos do mundo planejado | Total, insumos e estoque iguais aos da rota da Contagem |
| 2 | Compra e insumo cadastrado com saldo no mesmo ciclo | `purchases` e `initial_balance` separados; a conta fecha |
| 3 | Ajuste de custo para cima e para baixo | `cost_adjustments` com sinal; a conta fecha |
| 4 | Preparo produzido, lido e perdido | `produced` e `losses` do insumo; `production` só com o que saiu por etiqueta ou contagem |
| 5 | Exemplo da Production 27 §6.4 (N = 40) | `production` 80, `unexplained` 0, total 80 |
| 6 | O mesmo, com o grupo Preparos fora do CMV | N não é descontado; as partes somam o total |
| 7 | Sobra de contagem, ajuste e saída manual para produção | Os três em `adjustments`, a sobra com sinal negativo |
| 8 | Vendas desligadas | `sales` nulo; o resto igual ao ligado |
| 9 | Vendas ligadas: prato com R$ 60 de insumo e R$ 40 de preparo | `expected_raw` 60, `forecast` 100, `revenue` do lançamento |
| 10 | Faltam dias; fechamento sem dia confirmado; semana repetida sem confirmar | Motivo em `detail`; os três valores nulos |
| 11 | Lançamento sem valor; faturamento a confirmar | `revenue` nulo; `expected_raw` e `forecast` preenchidos |
| 12 | Preparo vendido com o grupo Preparos fora do CMV | Entra em `forecast`, não em `expected_raw` |
| 13 | Uma contagem só | `cycles` vazio; `stocks` com o valor de cada insumo |
| 14 | Ciclo incompleto e contagem incompleta pedidos | Ausentes |
| 15 | Contagem tardia completa o ciclo | Aparece, com o valor dela |
| 16 | Insumo que trocou de unidade no meio do ciclo | Uma linha, pelo id novo |
| 17 | Contagem da empresa B pedida por A | Ausente |
| 18 | 1 e 5 ciclos, com vendas ligadas | Mesmo número de consultas, sem `FOR UPDATE` |
