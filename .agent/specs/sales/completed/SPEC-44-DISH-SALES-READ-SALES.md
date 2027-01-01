# Sales 44 — Quanto cada prato vendeu no período (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração e sem rota |
| Dependências | [Sales 23](./SPEC-23-DISH-COST-ON-SALE-SALES.md), [Sales 28](./SPEC-28-WINDOW-SUMMARY-SALES.md) |
| Bloqueia     | [Dashboard 02](../../dashboard/completed/SPEC-02-CMV-DASHBOARD.md), [Dashboard 04](../../dashboard/completed/SPEC-04-DISHES-DASHBOARD.md) |
| Referência   | [Especificação do Painel](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.3 e §5; [acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões 216, 218, 219 e 221 |

> **Revisão 1 (2026-12-31), implementação:** `get_posted_days` usa as consultas que já existiam (`first_period_start` e `posting_status_figures`), sem `posted_range`. `missing_cost_products` conta pratos e itens distintos, não linhas.

---

## 1. Objetivo

Responder, para várias janelas de dias, quanto cada prato ou item de revenda vendeu e a que custo, com o mesmo julgamento que o CMV usa. Somar os lançamentos direto contaria em dobro uma semana lançada duas vezes.

## 2. Escopo

**Dentro do escopo:** `get_dish_sales` e `get_posted_days` no `public.py`.
**Fora do escopo:** custo atual da ficha para vendas antigas, selo e gráfico (Dashboard 04); mudar `get_sales_summaries`.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/services/expected.py` | alterar | O começo de `get_sales_summaries` vira `read_windows(session, ctx, windows)`, usado pelas duas leituras |
| `backend/src/modules/sales/services/dish_sales.py` | criar | Tipos e as duas funções |
| `backend/src/modules/sales/database/repository.py` | alterar | `products_of_postings`; `posted_range` |
| `backend/src/modules/sales/public.py`, `README.md` | alterar | Exporta os quatro nomes; índice |
| `backend/tests/test_architecture.py` | alterar | `SALES_PUBLIC_API` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `sales` |
| `backend/tests/modules/sales/test_sales_dish_sales.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota.

## 5. Tipos e funções públicas

```python
@dataclass(frozen=True, slots=True)
class DishSales:
    """A dish or a resale item inside one window. Exactly one of the ids is filled."""

    recipe_id: uuid.UUID | None
    item_id: uuid.UUID | None  # resale item, as recorded
    sold: Decimal  # units, 3 places
    costed_units: Decimal  # the ones with a whole cost recorded (Sales 23)
    cost_value: Decimal  # R$ of costed_units
    menu_value: Decimal  # menu price x units, over costed_units; zero for a resale item
    priced_units: Decimal  # the ones with a revenue
    revenue: Decimal  # R$ of priced_units


@dataclass(frozen=True, slots=True)
class WindowDishSales:
    dishes: tuple[DishSales, ...] | None  # None when the days cannot be compared
    ignored_products: int  # sold products marked as "Ignorar": the recipes expected nothing for them
    missing_cost_products: int  # sold products recorded with some ingredient without cost


async def get_dish_sales[K: Hashable](
    session: AsyncSession, ctx: TenantContext, windows: Mapping[K, SalesWindow]
) -> dict[K, WindowDishSales]: ...
async def get_posted_days(session: AsyncSession, ctx: TenantContext) -> SalesWindow | None:
    """From the first to the last day of the confirmed postings; None when nothing was ever posted."""
```

## 6. Especificação técnica

### 6.1. O mesmo julgamento

`read_windows` faz as consultas 1 a 3 da Sales 28 §6.1 (lançamentos, dias sem vendas, pares confirmados) e devolve o julgamento de cada janela. As duas leituras partem dele: se `get_sales_summaries` diz que não dá para comparar, `dishes` é nulo.

A quantidade não depende do valor em R$: lançamento sem faturamento, ou com faturamento a confirmar, conta (decisão 219).

### 6.2. Somas

Uma consulta (`products_of_postings`) lê os produtos dos lançamentos das janelas sem impedimento: destino, quantidade, `unit_cost`, `menu_price`, `missing_cost` e `revenue`. A soma por destino é em Python, porque o mesmo lançamento pode servir a mais de uma janela.

| Campo | Linhas que somam |
|-------|------------------|
| `sold` | Todas as do prato |
| `costed_units`, `cost_value`, `menu_value` | Só com `missing_cost` falso. Custo nulo (venda anterior à Sales 23) ou incompleto fica fora |
| `priced_units`, `revenue` | Só com `revenue` preenchido |

Produto em "Ignorar" não vira prato: conta em `ignored_products`, por código do caixa ou, sem código, por nome.

### 6.3. Limites

Até quatro consultas, quaisquer que sejam as janelas; nenhuma quando não há janela com dias. Só leitura, sem trava.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Função separada de `get_sales_summaries` | O CMV não precisa dos produtos, e a Contagem não deve pagar essa consulta |
| D2 | Devolve quantidades e valores, não médias | Quem soma ciclos precisa dividir uma vez só, no fim |
| D3 | `cost_value` nunca é comparado com o esperado por insumo | Vêm de tabelas diferentes (`sale_posting_products` e `sale_posting_lines`) e não batem por arredondamento |

## 8. Ajustes em outras specs

Nenhum. `test_sales_expected.py` continua igual: é a prova de que a divisão de `get_sales_summaries` não mudou nada.

## 9. Critérios de aceite

- [x] Casos da §10, `test_sales_expected.py` e `test_architecture.py` verdes (só estes; a suíte completa roda no fim do lote).
- [x] Mesmo número de consultas para 1 e para 30 janelas (até 4).

## 10. Casos de teste

`test_sales_dish_sales.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Dois lançamentos do mesmo prato na janela | `sold`, `cost_value` e `menu_value` somados |
| 2 | Prato e item de revenda | Um com `recipe_id`; o outro com `item_id` e `menu_value` zero |
| 3 | Semana lançada duas vezes, sem confirmar; e confirmada | `dishes` nulo; soma das duas |
| 4 | Falta dia; lançamento cruza; janela vazia | `dishes` nulo |
| 5 | Dia sem vendas no meio | Comparável |
| 6 | Lançamento sem valor em R$ | Quantidade conta; `priced_units` e `revenue` zero |
| 7 | Venda anterior à Sales 23 (custo nulo) e uma nova | `sold` com as duas; `costed_units` só com a nova |
| 8 | Venda com custo incompleto | Fora de `costed_units`; conta em `missing_cost_products` |
| 9 | Dois produtos em "Ignorar", um em dois lançamentos | `ignored_products` 2; nenhum prato a mais |
| 10 | Duas janelas seguidas | Cada lançamento só na janela dele |
| 11 | Lançamento cancelado | Fora |
| 12 | `get_posted_days` com lançamentos, só cancelados e nenhum | Primeiro e último dia; `None`; `None` |
| 13 | Empresa B | Nada aparece para A |
| 14 | 1 e 30 janelas; nenhuma janela | Até 4 consultas; zero |
