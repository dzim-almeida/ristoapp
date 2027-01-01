# Sales 28 — Leitura única das vendas para a contagem (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI), sem migração e sem rota |
| Dependências | [Sales 25](./SPEC-25-MANUAL-REVENUE-SALES.md), [Sales 26](./SPEC-26-CLOSED-DAYS-SALES.md), [Sales 27](./SPEC-27-OVERLAP-CONFIRMATION-SALES.md) |
| Bloqueia     | [Stock-Count 60](../../stock-count/completed/SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões 212, **216**, **218**, 219, **221**, **226**, 220, 227; fatos F5 a F7, F9, F10; [Sales 20](./SPEC-20-ANALYTIC-SALES-SALES.md) §6.8 |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** `SalesSummary` ganha `incomplete_value`: lançamento com faturamento a confirmar não soma ([Sales 31](./SPEC-31-INCOMPLETE-REVENUE-SALES.md), 234).

---

> **Revisão 1 (2026-12-30), implementação:** o caso 21 lê-se assim: sem nenhuma janela, a resposta é `{}`; só com janelas vazias, cada chave vem com `EMPTY_WINDOW` (a §6.1 diz que toda chave é respondida). Nos dois, nenhuma consulta.

---

## 1. Objetivo

Uma função só responde o que as vendas dizem sobre várias janelas de dias de uma vez: se dá para comparar, por que não, o faturamento, quanto dele tem ficha e o esperado de cada insumo. Ela substitui `get_expected_consumption` e `get_sales_period`, que hoje somam período repetido sem aviso e escondem o motivo da falta de faturamento.

## 2. Escopo

**Dentro do escopo**
- `get_sales_summaries` em `services/expected.py` e no `public.py`.
- Dia marcado como sem vendas conta como coberto; par pendente bloqueia; lançamento sem valor bloqueia só o faturamento.
- Remoção das duas funções antigas e dos tipos delas.
- Adaptação mínima dos dois chamadores no `stock_count`, sem mudar resultado (a leitura segue desligada).

**Fora do escopo**
- Janela pelo dia confirmado, CMV %, composição e troca de unidade: Stock-Count 60.
- Religar a leitura: [Stock-Count 62](../../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md).

## 3. Arquivos afetados

Conferidos com `grep` em `backend/src` e `backend/tests` em 2026-12-30. Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/services/expected.py` | alterar | §6 |
| `src/modules/sales/database/repository.py` | alterar | `confirmed_pairs`; `postings_in_window` e `lines_of_postings` ficam |
| `src/modules/sales/public.py`, `README.md` | alterar | Contrato novo (§5) |
| `src/modules/sales/constants.py` | alterar | Sai `SALES_PERIOD_MAX_DAYS` (só `expected.py` a usa) |
| `src/modules/stock_count/services/cmv.py` | alterar (chamador) | `_revenue` lê `get_sales_summaries` (§6.4) |
| `src/modules/stock_count/services/report.py` | alterar (chamador) | `_items` lê `get_sales_summaries` (§6.4) |
| `tests/test_architecture.py` | alterar | `SALES_PUBLIC_API` |
| `tests/modules/sales/test_sales_expected.py` | reescrever | §8 e §10 |
| `tests/modules/stock_count/test_cmv_revenue.py` | alterar | O substituto passa a ser de `get_sales_summaries` |
| `.agent/rules/backend-architecture.md` | alterar | Contrato do `sales` (linha 126) e a menção na linha 132 |

## 4. Contrato público

Sem rota. `src/modules/sales/public.py` exporta: `ItemSales`, `PostingRef`, `SalesGap`, `SalesSummary`, `SalesWindow`, `get_sales_summaries` e `sales_replacement`.

Saem: `DayItem`, `ExpectedConsumption`, `SalesDay`, `SalesPeriod`, `get_expected_consumption` e `get_sales_period`. Ninguém além do `stock_count` as usa.

## 5. Tipos

```python
class SalesGap(StrEnum):
    """Why the sales of a window cannot be compared. The order is the one of the answers."""

    EMPTY_WINDOW = "empty_window"  # no day of sales between the two counts
    CROSSING_POSTING = "crossing_posting"  # a posting starts or ends outside the window
    MISSING_DAYS = "missing_days"  # a day with no posting and not marked as without sales
    UNCONFIRMED_OVERLAP = "unconfirmed_overlap"  # two postings share a day and nobody said they are different sales


@dataclass(frozen=True, slots=True)
class SalesWindow:
    start: date  # inclusive
    end: date  # inclusive; before start = no day


@dataclass(frozen=True, slots=True)
class PostingRef:
    id: uuid.UUID
    code: str  # "VD-2026-004"
    period_start: date
    period_end: date


@dataclass(frozen=True, slots=True)
class ItemSales:
    quantity: Decimal  # expected, in the base unit the item had at the posting
    value: Decimal  # R$, 2 places, at the average cost of each posting


@dataclass(frozen=True, slots=True)
class SalesSummary:
    window: SalesWindow
    gaps: tuple[SalesGap, ...]  # in the enum order; empty = comparable
    missing: tuple[SalesWindow, ...]  # the missing days as runs, in order
    crossing: tuple[PostingRef, ...]
    overlaps: tuple[tuple[PostingRef, PostingRef], ...]  # the pairs not confirmed
    without_value: tuple[PostingRef, ...]  # inside the window, without revenue (decision 219)
    revenue: Decimal | None  # 2 places; None with a gap or a posting without value
    covered_revenue: Decimal | None  # the part with a recipe or a resale item; None along with revenue
    items: Mapping[uuid.UUID, ItemSales] | None  # None with a gap; an item nobody sold is absent
```

## 6. Especificação técnica

### 6.1. A função

```python
async def get_sales_summaries[K: Hashable](
    session: AsyncSession,
    ctx: TenantContext,
    windows: Mapping[K, SalesWindow],
    *,
    item_ids: Collection[uuid.UUID] | None = None,
) -> dict[K, SalesSummary]:
    """What the sales say about each window, every key answered (decisions 216, 218, 219, 221 and 226).
    Up to four queries, whatever the windows. `item_ids` limits the expected items; None = every one."""
```

Consultas, nesta ordem, todas com `company_id` do contexto:
1. Lançamentos confirmados entre o menor início e o maior fim das janelas não vazias (`postings_in_window`).
2. Dias marcados ativos no mesmo intervalo (`closed_days_between`, Sales 26).
3. Pares confirmados entre esses lançamentos (`confirmed_pairs`), só quando algum par se sobrepõe.
4. Linhas dos lançamentos das janelas sem impedimento (`lines_of_postings`).

Sem janela com dias, nenhuma consulta. Janelas iguais dividem o mesmo `SalesSummary`: o relatório de uma contagem tem centenas de insumos e poucas janelas distintas.

### 6.2. O julgamento de uma janela (função pura)

```python
def _judge(window, postings, closed: set[date], confirmed: set[tuple[uuid.UUID, uuid.UUID]]) -> _Reading: ...
```

- **Tocam** a janela: `period_start <= end` e `period_end >= start`. **Inteiros**: contidos nela. **Atravessam**: os que tocam e não são inteiros.
- **Dia que falta:** nenhum lançamento inteiro o cobre e ele não está marcado. Dias seguidos viram um intervalo em `missing`.
- **Par pendente:** dois lançamentos que tocam a janela, com pelo menos um dia em comum **dentro dela**, e sem confirmação. O par sai na ordem (`period_start`, `code`).
- Janela vazia: só `EMPTY_WINDOW`, sem listas.
- `without_value` lista os inteiros com `total_revenue` nulo. Não entra em `gaps`: o esperado só depende das quantidades (219).
- `revenue` e `covered_revenue`: soma dos inteiros. Janela só com dias marcados: `0.00` e `0.00`.
- Produto sem ficha ou em "Ignorar" não aparece como impedimento (221): baixa `covered_revenue`.

### 6.3. Pares sobrepostos

`_overlapping_pairs(postings)` ordena por início e compara cada um só com os seguintes que começam antes do fim dele. Com lançamentos diários, o custo é linear.

### 6.4. Chamadores no `stock_count` (sem mudança de resultado)

- `cmv._revenue`: `summary = (await get_sales_summaries(session, ctx, {None: SalesWindow(...)}, item_ids=()))[None]` e `revenue = summary.revenue`. A janela e o teto de 366 dias ficam como estão, para a Stock-Count 60 trocar.
- `report._items`: o dicionário por insumo vira `get_sales_summaries(..., item_ids=...)`; `sales.quantity` vira `summary.items[item_id].quantity` (ausente = zero) quando não há impedimento, e `sales.gaps` vira `summary.gaps`.
- As duas chamadas continuam atrás de `SALES_COMPARISON_ENABLED`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Sai também `get_expected_consumption` | Duas leituras com regras diferentes de período repetido é o defeito F7. Uma função só garante que CMV e relatório concordam |
| D2 | "Uma consulta" é um número fixo de consultas (até 4), não uma só | São quatro tabelas sem relação de um para um; juntá-las multiplicaria linhas. O que a 226 corrige é o crescimento por ciclo (F9) |
| D3 | Sem teto de 366 dias | O teto lançava `ValueError` e o chamador escondia o CMV % sem motivo. Os dias que faltam saem em intervalos, então a resposta não cresce |
| D4 | O dia a dia (`SalesDay`) sai | Era para o rateio da decisão 133, que não existe mais na tela nem no código |
| D5 | Impedimentos saem todos, não só o primeiro | O admin resolve tudo numa passada |

## 8. Ajustes em outras specs e testes existentes

| Teste | O que fazer |
|-------|-------------|
| `test_sales_expected.py`, casos 16 a 27 | Reescrever para `get_sales_summaries`, mesma intenção. O caso 21 (sobrepostos somam) muda: agora bloqueiam até confirmar |
| Mesmos arquivo, casos 28 a 30 (dia a dia) | Remover com `SalesDay` (D4) |
| Casos 31 e 32 (sem valor; todos os dias) | Viram os casos 08 e 03 daqui |
| Caso 33 (limites com `ValueError`) | Remover (D3); entra o caso 13 |
| `test_cmv_revenue.py` | O substituto devolve `{None: SimpleNamespace(revenue=Decimal("8.00"))}` |
| `test_architecture.py::test_sales_public_contract_exposes_the_readings_and_no_model` | Conjunto novo da §4 |

Ao concluir: nota de revisão na [Sales 20](./SPEC-20-ANALYTIC-SALES-SALES.md) §6.8.

## 9. Critérios de aceite

- [x] `grep -rn "get_sales_period\|get_expected_consumption\|SalesPeriod\|SalesDay\|DayItem\|SALES_PERIOD_MAX_DAYS" backend/` não acha nada.
- [x] Mesmo número de consultas para 1 e para 30 janelas (até 4).
- [x] Período repetido sem confirmação não tem faturamento nem esperado; confirmado, soma.
- [x] Lançamento sem valor tira só o faturamento.
- [x] Com a constante desligada, CMV e relatório respondem o mesmo de antes (suíte da contagem sem mudança além de `test_cmv_revenue.py`).
- [x] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

`tests/modules/sales/test_sales_expected.py` (semana de 9 a 15/11/2026; datas fixas, sem comparar com hoje)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Semana num lançamento | Sem impedimento; quantidade, valor e faturamento dele |
| 02 | Semana em 7 lançamentos diários | Soma de quantidade, valor, faturamento e coberto |
| 03 | Faltam a quarta e a sexta | `MISSING_DAYS`; `missing` com dois intervalos de um dia; `items` e `revenue` nulos |
| 04 | Falta de quarta a sexta | Um intervalo de três dias |
| 05 | O dia que falta está marcado como sem vendas | Sem impedimento; faturamento só dos outros dias |
| 06 | Todos os dias marcados | Sem impedimento; `revenue = 0.00`, `items` vazio |
| 07 | Marcação desfeita | Volta a `MISSING_DAYS` |
| 08 | Um dos lançamentos sem valor | `gaps` vazio; `without_value` com ele; `revenue` nulo; `items` preenchido |
| 09 | Lançamento que atravessa o início; e o fim | `CROSSING_POSTING` com a referência dele |
| 10 | Mesma semana lançada duas vezes, sem confirmar | `UNCONFIRMED_OVERLAP`, o par em `overlaps`; `revenue` e `items` nulos |
| 11 | O par confirmado | Sem impedimento; os dois somam |
| 12 | Dois lançamentos que só se sobrepõem fora da janela | Sem `UNCONFIRMED_OVERLAP` (sobra `CROSSING_POSTING`) |
| 13 | Fim antes do início; e janela de 400 dias toda coberta | `EMPTY_WINDOW`; e faturamento calculado |
| 14 | Atravessa, falta dia e repete, tudo junto | Os três impedimentos, na ordem do enum |
| 15 | Produto em "Ignorar" no lançamento | `covered_revenue < revenue`; sem impedimento |
| 16 | Insumo que ninguém vendeu | Ausente de `items`, sem impedimento |
| 17 | `item_ids` com um de dois insumos | Só ele em `items` |
| 18 | Lançamento cancelado; e par pendente em que um foi cancelado | Fora da soma; o par some |
| 19 | Empresa B: lançamento, dia marcado e confirmação nos mesmos dias | Nada dela aparece nem cobre os dias da A |
| 20 | 30 chaves com 3 janelas distintas, com sobreposição | No máximo 4 comandos SQL, os mesmos de uma chave |
| 21 | Nenhuma janela; só janelas vazias | `{}`; zero consultas |

**Permissão e concorrência (decisão 220):** a função não tem rota nem grava. A permissão é da rota que a chama (Stock-Count 60), e as corridas que mudam o dado estão nas Sales 26 e 27.
