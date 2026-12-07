# Production 24 — Rendimento por período e filtros da lista de Produções

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Production 03 (lista e resumo) e Production 20, na `feat/count-and-label`, que entra na `develop` (acordo do dashboard, decisão 38) |
| Bloqueia     | Dashboard 05, Production 25 (frontend dos filtros) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 24, 25, 37 e 46; fatos F9 e F20; Figma P1 `1677:1513` (Desvio de rendimento) e P3 `1704:1349` (R3) |

> **Revisão 3 (2026-12-07) — renumeração (acordo do dashboard, decisões 91 e 101):** era a Production 22; o número 22 é da Production 22 da `feat/count-and-label` (`LABEL-CHECK-LOSS`). O cálculo do rendimento e o contrato não mudam. Referências atualizadas: Production 23 → 25. Com o período por ciclo (decisões 11 e 86), o painel passa a janela do ciclo `(corte anterior, corte]` como `start` e `end`, com a mesma regra de borda da Inventory 46 (D6 dela): `start = corte anterior + 1 µs` e `end = corte + 1 µs`, que no intervalo `[start, end)` desta spec dão exatamente `(corte anterior, corte]`.

> **Revisão 1 (2026-12-05) — decisão 76 do acordo do dashboard:** a espera pela `feat/count-and-label` na `develop` deixou de valer. A `feat/dashboard` recebeu a `feat/count-and-label` (merges `fb44024` e `a162bcc`) e a série é implementada sobre ela: o código a conferir é o da `feat/dashboard`, não mais o de `origin/feat/count-and-label`.

> **Revisão 2 (2026-12-05) — implementação:** (1) `yield_condition` (pública no repositório) alimenta o filtro e `yield_counts`. (2) O caso 20 é coberto pelos testes de Production 03 e 17 que seguem verdes. (3) Os testes montam as ordens pela rota e acertam `yield_variance_percent` e `closed_at` direto no banco. (4) Fora da lista: `.agent/rules/backend-architecture.md` §4 e a nota da Production 03 (§8).

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (2026-12-03).

---

## 1. Objetivo

O card de rendimento do painel diz "N de M ordens renderam menos que o planejado" e mostra uma barra de três faixas (rendimento baixo, um pouco abaixo, no planejado ou acima) sobre as ordens **concluídas** do período (decisões 25 e 46). O atalho "Ver na tabela de produções" abre a lista com a mesma população. Hoje o `production` não conta isso por faixa, e a lista só filtra o período pela **abertura** e não filtra rendimento (F20). Esta spec cria a leitura do resumo e os dois filtros da lista.

## 2. Escopo

**Dentro do escopo**
- Função pública `get_yield_summary` (§6.1).
- `GET /production/orders` ganha `closed_from`, `closed_to` e `yield` (§4 e §6.2).
- Teste de arquitetura do contrato do `production`.

**Fora do escopo**
- Mudar a conta do desvio (`yield_variance_percent`) ou o limite de rendimento baixo (`LOW_YIELD_PERCENT = −20`, estrito).
- Desvio médio por receita e lista de receitas: **saíram** do painel (decisão 46).
- Telas da lista: Production 25.
- Perda das ordens canceladas: já está em "Perdas declaradas" (decisão 25).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/services/yield_summary.py` | criar | `YieldSummary` e `get_yield_summary` (§6.1) |
| `backend/src/modules/production/database/repository.py` | alterar | `yield_counts`; filtros em `list_orders` (§6.2) |
| `backend/src/modules/production/schemas/orders.py` | alterar | `YieldFilter`; `OrdersQuery` ganha `closed_from`, `closed_to` e `yield_filter` (§5) |
| `backend/src/modules/production/constants.py` | alterar | Nenhuma constante nova; só leitura de `LOW_YIELD_PERCENT` |
| `backend/src/modules/production/public.py` | alterar | Exportar `YieldSummary`, `YieldFilter` e `get_yield_summary` |
| `backend/tests/test_architecture.py` | alterar | `PRODUCTION_PUBLIC_API` ganha as três entradas |
| `backend/tests/modules/production/test_yield_summary.py` | criar | Casos 1 a 12 (§10) |
| `backend/tests/modules/production/test_orders_list.py` | alterar | Casos 13 a 20 (§10) |
| `backend/src/modules/production/README.md` | alterar | Linha de `services/yield_summary.py` |

Conferido no código (2026-12-03):
- `ProductionOrder` guarda `status` (`pending`, `completed`, `cancelled`), `closed_at`, `planned_base`, `actual_base` e `yield_variance_percent` (2 casas, `(real − previsto) ÷ previsto × 100`), gravados ao concluir (`services/closing.py`). Ordem concluída sempre tem os três.
- `LOW_YIELD_PERCENT = Decimal("-20")` e rendimento baixo é **estritamente** abaixo: −20,00 não é baixo (decisão 14 da produção).
- `OrdersQuery` filtra `created_from` e `created_to` (abertura), `status`, `category_id` e `search`; `list_orders` (repositório) é compartilhada com o `list_orders` do `public.py`, usado pelo aparelho da cozinha (Production 17), então os campos novos precisam ter padrão `None`.
- `count_summary` já usa o intervalo `[day_from, day_to)` sobre `closed_at` para os contadores de concluídas.
- `PRODUCTION_PUBLIC_API` em `tests/test_architecture.py` fixa o contrato.

## 4. Contrato da API

| Rota | Papéis | Mudança |
|------|--------|---------|
| `GET /production/orders?closed_from&closed_to&yield` | Os que já leem a lista (admin, estoquista e cozinheiro, como hoje) | Três filtros novos, todos opcionais, que se combinam com os atuais |

- `closed_from` inclusivo e `closed_to` exclusivo, ambos com fuso, **sobre `closed_at`**. Quando algum é dado, só ordens fechadas (concluídas ou canceladas) podem aparecer; combinado com `status=completed`, fica só as concluídas.
- `yield`: `below_planned` (concluídas com desvio menor que zero) ou `low` (concluídas com desvio abaixo de −20,00). Qualquer valor exige ordens concluídas: ordem pendente ou cancelada nunca passa por ele.
- `closed_to` menor ou igual a `closed_from`: `422 VALIDATION_ERROR` (como `created_to`).
- `yield` fora do enum: `422 VALIDATION_ERROR`. Sem erro novo.

## 5. Schemas

```python
class YieldFilter(StrEnum):
    BELOW_PLANNED = "below_planned"  # completed, variance < 0
    LOW = "low"                      # completed, variance < -20.00 (the "Rendimento baixo" badge)

class OrdersQuery(PaginationParams):
    ...
    closed_from: AwareDatetime | None = None
    closed_to: AwareDatetime | None = None
    yield_filter: YieldFilter | None = Field(default=None, alias="yield")
```

`yield` é palavra reservada em Python, então o campo se chama `yield_filter` e a query string usa `yield` (alias). `populate_by_name=True` mantém o nome do campo para quem monta o modelo em código.

```python
@dataclass(frozen=True, slots=True)
class YieldSummary:
    total: int           # orders completed in the period
    below_planned: int   # variance < 0 (low + slightly_below)
    low: int             # variance < -20.00
    slightly_below: int  # -20.00 <= variance < 0
    on_target: int       # variance >= 0
```

Invariantes: `below_planned = low + slightly_below` e `total = below_planned + on_target`.

## 6. Especificação técnica

### 6.1. `get_yield_summary`

```python
async def get_yield_summary(
    session: AsyncSession, ctx: TenantContext, *, start: datetime, end: datetime
) -> YieldSummary: ...
```

- Ordens da empresa **concluídas** com `closed_at` em `[start, end)`. `start` e `end` precisam de fuso (sem fuso, `ValueError`); `start >= end` devolve zeros.
- Uma consulta com `COUNT(*) FILTER` por faixa (`yield_counts`), usando `yield_variance_percent` e `LOW_YIELD_PERCENT`; o limite é estrito (−20,00 cai em "um pouco abaixo").
- Ordem cancelada e pendente nunca entram. Faixas e filtro usam a **mesma** expressão SQL (§6.2), para o contador e a lista darem a mesma população (decisão 11 do acordo).

### 6.2. Filtros da lista

`list_orders` (repositório) soma às condições:

```python
if query.closed_from is not None:
    stmt = stmt.where(ProductionOrder.closed_at >= query.closed_from)
if query.closed_to is not None:
    stmt = stmt.where(ProductionOrder.closed_at < query.closed_to)
if query.yield_filter is not None:
    stmt = stmt.where(ProductionOrder.status == OrderStatus.COMPLETED, _yield_condition(query.yield_filter))
```

`_yield_condition` é a função que também alimenta `yield_counts`: `below_planned` é `yield_variance_percent < 0` e `low` é `yield_variance_percent < LOW_YIELD_PERCENT`. Ordem pendente tem `closed_at` nulo e fica fora de qualquer `closed_*`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A faixa "no planejado" não tem tolerância: desvio igual ou acima de zero | Decisão 46 do acordo (confirmada em 2026-12-03) |
| D2 | O período do resumo e do filtro é pela **conclusão** (`closed_at`), não pela abertura | Decisão 25: o rendimento conta no dia em que a ordem fecha; o filtro `created_*` fica como está |
| D3 | O filtro `yield` implica ordens concluídas | Cancelada e pendente não têm rendimento; um filtro de rendimento só faz sentido sobre concluídas |
| D4 | Só dois valores de `yield` (`below_planned`, `low`) | São os dois que o painel e o selo da lista usam; `slightly_below` e `on_target` não têm atalho (YAGNI) |
| D5 | O resumo é função pública sem rota | O painel é o único consumidor; a lista de Produções segue pelas rotas já existentes |
| D6 | `start` e `end` exigem fuso | Como `get_period_ledger_totals` e a lista; o `dashboard` converte o dia operacional |

## 8. Ajustes em outras specs

- **Production 03** (lista de ordens), nota de revisão a aplicar: "`OrdersQuery` ganha `closed_from`, `closed_to` e `yield` (Production 22)".
- Acordo do dashboard, decisões 24 e 25: "N de M ordens" e as três faixas (decisão 46) usam este resumo.

## 9. Critérios de aceite

- [x] `get_yield_summary` conta as ordens concluídas do período por faixa e as invariantes valem.
- [x] −20,00 cai em "um pouco abaixo"; −20,01 em "baixo"; 0,00 em "no planejado".
- [x] Ordens canceladas e pendentes não entram.
- [x] `GET /production/orders?closed_from&closed_to&status=completed&yield=below_planned` devolve exatamente a população de `below_planned` do resumo.
- [x] A lista e o `public.list_orders` do aparelho continuam respondendo igual sem os filtros novos.
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/production/test_yield_summary.py`**

1. Três ordens concluídas (−30, −10, +5): `total=3`, `low=1`, `slightly_below=1`, `below_planned=2`, `on_target=1`.
2. Desvio exatamente −20,00: `slightly_below`; −20,01: `low`.
3. Desvio 0,00: `on_target`; desvio positivo: `on_target`.
4. Ordem cancelada e ordem pendente não contam em nenhuma faixa.
5. `closed_at` exatamente em `start` entra; em `end`, não.
6. Ordem concluída fora do período não conta.
7. As invariantes `below_planned = low + slightly_below` e `total = below_planned + on_target` valem num cenário misto.
8. `start >= end` devolve zeros; `start` sem fuso levanta `ValueError`.
9. Ordem de outra empresa não conta.
10. Uma consulta SQL só, independentemente do número de ordens.
11. Período sem ordens: tudo zero.
12. Ordem concluída com `closed_at` de hoje às 03:00 locais e outra às 05:00: a decisão de dia operacional é do chamador (o resumo conta pelo instante), sem corte de meia-noite.

**`tests/modules/production/test_orders_list.py`** (alterar)

13. `closed_from` e `closed_to` filtram por `closed_at`; ordem pendente nunca aparece com eles.
14. `closed_to <= closed_from`: `422 VALIDATION_ERROR`.
15. `yield=below_planned` devolve só concluídas com desvio menor que zero; `yield=low` só as abaixo de −20,00.
16. `yield=low` é subconjunto de `yield=below_planned`.
17. Ordem cancelada nunca passa por `yield`.
18. O total de `GET /orders?closed_from&closed_to&status=completed&yield=below_planned` é igual a `below_planned` de `get_yield_summary` no mesmo período.
19. `yield=desconhecido`: `422 VALIDATION_ERROR`.
20. Sem os filtros novos, a lista e `public.list_orders` respondem como antes (regressão dos testes de Production 03 e 17).

**`tests/test_architecture.py`** (alterar)

21. `PRODUCTION_PUBLIC_API` inclui `YieldSummary`, `YieldFilter` e `get_yield_summary`, sem model exportado.
