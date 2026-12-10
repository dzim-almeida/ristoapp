# Sales 20 — Vendas só para análise: sem escrita no livro e leitura do esperado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | — (Sales 01 a 19 concluídas) |
| Bloqueia     | Stock-Count 18, Sales 21 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 81, 118, 133 e 135; [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md) decisões 59 a 62 e 75 (mantidas); [ADR-002](../../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) |

> **Revisão 2 (2026-12-03) — migração:** `downgrade -1` da `c41f7a0d9e28` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 1 (2026-12-01) — implementação:** aprovada pelo usuário em 2026-12-01, com as recomendações. Fora da lista: `conftest.py` do `sales` (insumo com saldo gravado de verdade, no lugar do que vinha do teste removido) e nomes curtos para os parâmetros de um teste de `test_sales_import_reading.py`, que estouravam a variável `PYTEST_CURRENT_TEST` no Windows. `downgrade -1` **não verificado** (falta a confirmação específica do usuário).

---

## 1. Objetivo

1. Confirmar um lançamento **não baixa** mais o estoque (59). Ele grava o consumo esperado pela ficha do dia (60).
2. Saem a cobertura por saldo, as divergências e a resolução. Cancelar pede só a justificativa.
3. O `sales/public.py` passa a ler o consumo **esperado** por insumo numa janela (61, 62) e as vendas de um período, com o faturamento e o dia a dia quando houver (133, 135).

## 2. Escopo

**Dentro do escopo**
- Migração que tira do lançamento as colunas de baixa e divergência.
- Conferência, confirmação, cancelamento, histórico e resultado sem estoque.
- Contrato público novo do `sales`.
- Saída do contrato de vendas do `inventory` (gravar, prever e estornar), que fica sem chamador (D4).

**Fora do escopo**
- Telas: Sales 21. Aviso de saldo desatualizado no estoque: Inventory 32. `GET /status`, ritmo, importação, pareamento, período e registro manual **não mudam**.
- Tipo `sale_consumption`, origem `sales` e os `CHECK`s deles ficam no livro para o histórico (83).
- Quem usa a leitura: Stock-Count 18 e 23.

## 3. Arquivos afetados

**`sales`**

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/database/model.py` | alterar | §6.1 |
| `backend/alembic/versions/<rev>_sales_drop_write_off_columns.py` | criar | A partir de `5a09cf00f85f` (§6.2) |
| `backend/src/modules/sales/database/repository.py` | alterar | Saem `_pending`, `pending_lines`, `lock_pending_lines`, `add_resolution`, `lock_lines`, `cancel_lines` e `resolutions_of`; mudam `posting_aggregates` e `consumption_of_confirmed`; entram `postings_in_window` e `lines_of_postings` (§6.3) |
| `backend/src/modules/sales/services/planning.py` | alterar | `ExpectedItem` no lugar de `SaleConsumptionRequest`; `expected_lines` (§6.4) |
| `backend/src/modules/sales/services/review.py`, `confirming.py`, `history.py`, `reversing.py` | alterar | §6.5 a §6.7 |
| `backend/src/modules/sales/services/shortfalls.py`, `schemas/shortfalls.py` | remover | Divergências |
| `backend/src/modules/sales/services/expected.py` | criar | Leituras do contrato (§6.8) |
| `backend/src/modules/sales/public.py` | alterar | Exporta a §5.2 |
| `backend/src/modules/sales/router.py` | alterar | Saem as três rotas de divergência |
| `backend/src/modules/sales/schemas/postings.py`, `history.py` | alterar | §5.1 |
| `backend/src/modules/sales/errors.py`, `constants.py` | alterar | Saem `shortfall_not_found`, `shortfall_not_covered`, `invalid_password`, `POSTING_REASON`, `RESOLUTION_REASON`, `REVERSAL_REASON` e as duas `SHORTFALLS_*` |
| `backend/src/modules/sales/README.md` | alterar | Propósito, `services/` e "Quem usa" |

**`inventory`** (D4)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/sales_ledger.py` | remover | Contrato de vendas |
| `backend/src/modules/inventory/services/lots.py` | alterar | Sai `plan_outgoing_parts`, que só ele usava, e o parâmetro `lock` de `_outgoing_parts` |
| `backend/src/modules/inventory/database/repository.py` | alterar | Sai `sale_lines_of` |
| `backend/src/modules/inventory/public.py` | alterar | Saem os dez nomes de vendas; entra `round_to_base` |
| `backend/src/modules/inventory/README.md` | alterar | Sai `sales_ledger.py` |

**Testes, regras e mapa:** §8.

Conferido no código (2026-12-01):
- Só o `sales` chama `preview_sale_consumption`, `post_sale_consumption` e `reverse_sale_posting`; nenhum script de seed usa vendas.
- `sale_posting_lines` tem `CHECK`s que amarram `requested`, `posted` e `shortfall`: não dá para gravar a linha sem baixa sem migração.
- `_plan` arredonda `requested` por `round_to_base`, e a linha que arredonda para zero não é gravada (Sales 06 D5). As duas regras ficam.
- `replay_average` com conjunto continua usado pela Inventory 28, e a recusa `SALE_MOVEMENT_NOT_REVERSIBLE` continua valendo para linhas antigas.
- `test_sale_origin_checks.py` e `test_sale_origin_api.py` inserem linhas direto e não usam o contrato: ficam.
- `consumption_value` do lançamento e `total_value` da linha alimentam o cartão "valor do consumo" do histórico.

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `POST /sales/postings/preview` | Corpo igual. Resposta: §5.1 |
| `POST /sales/postings` | Corpo igual. Grava o lançamento, sem linha no livro. Resposta: §5.1 |
| `GET /sales/postings`, `/summary`, `/{posting_id}` | Resposta: §5.1 |
| `POST /sales/postings/{posting_id}/reversal` | Corpo `{ "reason" }` (10 a 400 caracteres). **Sem `password`**: enviá-la é `422 VALIDATION_ERROR`. Erros: `404 POSTING_NOT_FOUND`, `409 POSTING_ALREADY_REVERSED` |
| `GET /sales/shortfalls`, `GET /sales/shortfalls/summary`, `POST /sales/shortfalls/resolve` | **Removidas** |

Saem os códigos `SHORTFALL_NOT_FOUND`, `SHORTFALL_NOT_COVERED` e, deste módulo, `INVALID_PASSWORD`. A rota do cancelamento e o status `reversed` mantêm o nome (D6); o rótulo "Cancelar" é da Sales 21.

**O que o frontend ajusta (Sales 21):** os schemas zod da conferência, do resultado, do histórico e dos cartões perdem os campos da §5.1; saem a tela, as rotas e os avisos de divergência; o diálogo de estorno perde a senha. **Até lá, Conferência, Resultado, Histórico e Divergências falham no zod**; tudo vai no mesmo PR.

## 5. Schemas

### 5.1. Da API (o que sai e o que fica)

| Schema | Sai | Fica |
|--------|-----|------|
| `PreviewItemOut` | `min_stock`, `posted`, `shortfall`, `reason`, `balance_after`, `level_after`, `below_minimum_after`, `lots` (e `PreviewLotOut`) | `item_id`, `name`, `category`, `unit`, `kind`, `requested`, `total_value`, `unit_cost` |
| `PreviewSummaryOut` | `items_with_shortfall`, `items_below_minimum` | Os demais |
| `PostingItemOut` | `posted`, `shortfall`, `resolved`, `min_stock`, `balance_after`, `reason`, `balance_now`, `level_now`, `below_minimum` | `item_id`, `name`, `category`, `kind`, `is_resale`, `unit`, `requested`, `total_value` |
| `PostingOut` | `below_minimum`, `shortfalls_pending` | Os demais |
| `PostingListOut` | `items_with_shortfall` | Os demais |
| `PostingsSummaryOut` | `open_shortfall_items`, `open_shortfall_postings` | Os demais |
| `PostingDetailOut` | `resolutions` (e `ResolutionLineOut`) | `reversal` |
| `ReversalIn` | `password` | `reason` |

`requested` é o consumo **esperado** (unidade de exibição); `total_value` e `consumption_value`, o valor dele pelo custo médio do momento da confirmação (D2). Ordem de `items`: nome normalizado, depois id.

### 5.2. Do contrato (`sales/public.py`)

```python
class SalesGap(StrEnum):
    """Why sales cannot be compared in a window (write-off decisions 61 and 62)."""

    EMPTY_WINDOW = "empty_window"          # no whole day between the two counts
    CROSSING_POSTING = "crossing_posting"  # a posting starts or ends outside the window
    MISSING_DAYS = "missing_days"          # some day has no posting


@dataclass(frozen=True, slots=True)
class SalesWindow:
    start: date  # inclusive
    end: date    # inclusive


@dataclass(frozen=True, slots=True)
class ExpectedConsumption:
    item_id: uuid.UUID
    quantity: Decimal | None          # base unit; None when there is any gap
    gaps: tuple[SalesGap, ...]        # in the enum order; empty = comparable
    missing_days: tuple[date, ...]    # days no whole posting covers
    overlapping: bool                 # whole postings overlap: they add up, with a warning


@dataclass(frozen=True, slots=True)
class DayItem:
    item_id: uuid.UUID
    quantity: Decimal   # base unit
    value: Decimal      # 2 places


@dataclass(frozen=True, slots=True)
class SalesDay:
    day: date
    covered: bool               # some whole posting covers it
    single_day: bool            # one or more one-day postings and no longer posting covers it
    items: tuple[DayItem, ...]  # expected of the day, by item id; empty unless single_day
    revenue: Decimal | None     # of the day, 2 places; None unless single_day and with values


@dataclass(frozen=True, slots=True)
class SalesPeriod:
    days: tuple[SalesDay, ...]       # every day of the window, in order
    gaps: tuple[SalesGap, ...]
    missing_days: tuple[date, ...]
    overlapping: bool
    revenue: Decimal | None          # whole window, 2 places; None with a gap or a posting without values
```

Funções: `get_expected_consumption` e `get_sales_period` (§6.8).

## 6. Especificação técnica

### 6.1. `database/model.py`

- `SalePostingLine`: ficam `posting_id`, `item_id`, `item_name`, `requested` (`> 0`) e `total_value`; `CHECK total_value >= 0` (`total_value_not_negative`).
- Saem `SaleShortfallResolution` e `ShortfallReason`.
- `SalePosting` não muda.

### 6.2. Migração

`upgrade`: apaga a tabela `sale_shortfall_resolutions`; em `sale_posting_lines`, remove os seis `CHECK`s de baixa (`posted_not_negative`, `balance_after_not_negative`, `shortfall_is_the_rest`, `resolved_within_shortfall`, `shortfall_with_reason`, `shortfall_reason_valid`) e as colunas `posted`, `shortfall`, `resolved_quantity`, `balance_after`, `shortfall_reason` e `cancelled_at`; cria `total_value_not_negative`.

`downgrade`: recria as colunas com `posted = 0`, `shortfall = requested`, `shortfall_reason = 'NO_STOCK'`, `resolved_quantity = 0`, `balance_after = 0`, e `cancelled_at` a partir do `reversed_at` do lançamento; recria `CHECK`s e a tabela, **vazia**. As resoluções antigas não voltam, e o texto da migração diz isso. Só dados de demonstração.

### 6.3. `database/repository.py`

| Função | O que faz |
|--------|-----------|
| `postings_in_window(company_id, start, end)` | Lançamentos `confirmed` cujo período toca `[start, end]`, por `period_start`, `id` |
| `lines_of_postings(company_id, posting_ids, item_ids=None)` | `(posting_id, item_id, requested, total_value)`; `item_ids=None` traz todos |
| `posting_aggregates` | Devolve `(produtos, linhas)` |
| `consumption_of_confirmed` | Só a soma de `SalePosting.consumption_value` |

### 6.4. `services/planning.py`

```python
@dataclass(frozen=True, slots=True)
class ExpectedItem:
    item_id: uuid.UUID
    quantity: Decimal  # base unit, summed per item, unrounded


@dataclass(frozen=True, slots=True)
class ExpectedLine:
    item_id: uuid.UUID
    requested: Decimal          # base unit, rounded once by round_to_base
    unit_cost: Decimal | None   # average cost of the moment per base unit; None without any
    total_value: Decimal        # 2 places; 0.00 without cost


def expected_lines(requests: Sequence[ExpectedItem], infos: Mapping[uuid.UUID, StockItemInfo]) -> list[ExpectedLine]:
    """One line per item that does not round to zero, by item id (Sales 06 D5)."""
```

`Plan.requests` passa a `list[ExpectedItem]`. A fórmula (decisão 11 do `sales`) não muda. A conferência e a confirmação usam a mesma função: o número mostrado é o gravado.

### 6.5. `services/review.py`

Sem `preview_sale_consumption`: `get_stock_items` dos insumos do plano e `expected_lines`. Continua sem gravar.

### 6.6. `services/confirming.py`

Contador, lançamento, produtos e linhas, na mesma ordem e no mesmo `begin_nested`. Nenhum insumo é travado e nenhuma linha entra no livro. `consumption_value` = soma de `total_value`. Linhas vazias (tudo arredonda a zero) são aceitas, como hoje. O log troca `items_with_shortfall` por `items`.

### 6.7. `services/reversing.py` e `history.py`

Cancelar: `404`, trava o lançamento (`get_posting(for_update=True)`), `409` se já cancelado, preenche as colunas `reversed_*` e grava. Sem senha, sem livro e sem travar linhas. O lançamento cancelado sai das leituras (status).

### 6.8. `services/expected.py`

```python
async def get_expected_consumption(
    session: AsyncSession, ctx: TenantContext, windows: Mapping[uuid.UUID, SalesWindow]
) -> dict[uuid.UUID, ExpectedConsumption]:
    """What the recipes expected each item to leave with the sales of its own window (write-off
    decisions 60 to 62). Every item asked gets an entry. Two queries, whatever the items."""

async def get_sales_period(session: AsyncSession, ctx: TenantContext, window: SalesWindow) -> SalesPeriod:
    """Coverage, revenue and, where postings are of a single day, each day (count decisions 133 and 135)."""
```

Regras, iguais nas duas:
1. **Inteiro** = `start <= period_start` e `period_end <= end`. **Cruza** = toca a janela sem ser inteiro.
2. `start > end` → `EMPTY_WINDOW` (dias vazios, sem consulta para o item).
3. Algum que cruza → `CROSSING_POSTING`. Algum dia sem lançamento inteiro → `MISSING_DAYS`, com a lista.
4. Com qualquer motivo, `quantity` (ou `revenue`) é `None`.
5. Sem motivo: soma de `requested` do insumo nos inteiros; insumo sem linha vale **zero**.
6. `overlapping` quando dois inteiros têm dia em comum: somam (61).
7. `revenue`: soma de `total_revenue` dos inteiros; `None` se algum não tem valor.
8. `get_sales_period` recusa (`ValueError`) `start > end` ou mais de 366 dias (131): é erro de quem chama.

As janelas de `get_expected_consumption` podem diferir por insumo: uma consulta traz os lançamentos da união das janelas, outra as linhas, e cada janela **distinta** é avaliada uma vez.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As colunas e a tabela de divergência caem **nesta** migração, não na Stock-Count 22 | Os `CHECK`s impedem gravar sem baixa; a 22 cuida de reserva e separação. Não há dado real |
| D2 | `total_value` e `consumption_value` ficam, como **valor esperado** pelo custo médio da confirmação | É o peso do rateio por dia (133) e o cartão que o histórico já mostra. Não é CMV |
| D3 | Insumo sem custo médio entra com `unit_cost` nulo e valor 0,00 | Como hoje; não bloqueia |
| D4 | O contrato de vendas do `inventory` sai nesta spec | Fica sem chamador; deixá-lo carregaria regras de separação que a Inventory 31 remove |
| D5 | Cancelar um lançamento de demonstração antigo não desfaz as linhas `sale_consumption` dele | O `sales` não escreve no livro (59); o seed novo (Stock-Count 22) não as tem |
| D6 | Rota `/reversal` e status `reversed` mantêm o nome | Renomear quebraria mais contrato sem mudar comportamento |
| D7 | Dia fechado sem lançamento é dia faltante | É a 61 ao pé da letra. Quem lança por semana não é afetado; quem lança todo dia fica "sem comparação" nas semanas com folga. Pergunta 1 da entrega |
| D8 | Dia coberto também por um lançamento mais longo não é `single_day` | A parte dele naquele dia não é conhecida (133) |
| D9 | Datas de período, sem fuso | O lançamento é por data (62); quem chama calcula a janela no fuso da decisão 9 |

## 8. Ajustes em outras specs, regras e testes

- Notas de revisão: Sales 05, 06, 07, 08 e 09 (resposta sem estoque, divergências removidas, cancelamento sem senha); Inventory 23 e Transactions 18 (contrato removido).
- `rules/backend-architecture.md` §4: saem as linhas "Consumo por venda" e "Estorno de venda"; entra `round_to_base`; contrato novo do `sales`, lido pelo `stock_count` quando a Stock-Count 18 existir.
- `CODEMAP.md`: nota do `sales` sem baixa. A dependência `stock_count → sales` entra na Stock-Count 18.
- **Testes que mudam:**

| Arquivo | O que fazer |
|---------|-------------|
| `inventory/test_sale_ledger_public.py`, `test_sale_ledger_concurrency.py`, `test_sale_reversal_public.py`, `test_sale_reversal_concurrency.py` | Remover (contrato removido) |
| `inventory/test_valuation.py`, `test_sale_origin_*.py` | Ficam |
| `sales/test_sales_shortfalls_api.py`, `test_sales_shortfalls_concurrency.py` | Remover |
| `sales/test_sales_confirm_api.py`, `test_sales_confirm_concurrency.py`, `test_sales_review_api.py`, `test_sales_review_plan.py` | Reescrever sem saldo; a concorrência que fica é a do arquivo repetido e a do contador |
| `sales/test_sales_reversal_api.py`, `test_sales_history_api.py`, `test_sales_models.py`, `test_sales_foundation.py` | Ajustar campos, senha e rotas removidas |
| `test_architecture.py` | Listas do `inventory` e do `sales` |

## 9. Critérios de aceite

- [x] Confirmar, cancelar e conferir não criam linha em `stock_movements` nem mudam saldo, lote ou reserva.
- [x] A conferência mostra exatamente o que a confirmação grava.
- [x] As rotas de divergência respondem `404`; o cancelamento não aceita senha.
- [x] `get_expected_consumption` e `get_sales_period` seguem as oito regras da §6.8, sem vazar empresa.
- [x] `upgrade head` e `alembic check` limpos no banco de testes. `downgrade -1` não verificado.
- [x] `test_architecture`, suíte completa do backend (`TEST_DB=local uv run pytest`) e `check_harness.py` verdes.

## 10. Casos de teste

**`test_sales_confirm_api.py` e `test_sales_review_api.py` (reescritos)**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Confirmar prato com saldo, sem saldo e com lote vencido | 201; nenhuma linha no livro; saldo igual; linhas com o `requested` da ficha |
| 02 | Conferência e confirmação do mesmo corpo | Mesmos `requested`, `total_value` e `consumption_value`; a conferência não grava |
| 03 | Ficha muda depois da confirmação | `requested` gravado não muda (60) |
| 04 | Item de revenda: 3 vendidos | `requested` 3 un |
| 05 | Insumo sem custo médio | `unit_cost` nulo, `total_value` "0.00" |
| 06 | Insumo cujo consumo arredonda a zero | Sem linha |
| 07 | Resposta da conferência, do resultado, da lista, dos cartões e do detalhe | Nenhuma das chaves removidas da §5.1 |
| 08 | Dois cliques no mesmo arquivo; dois lançamentos ao mesmo tempo | `409 FILE_ALREADY_POSTED` num; códigos em sequência |

**`test_sales_reversal_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 09 | Cancelar com justificativa | 200, `reversed`, livro intacto |
| 10 | Com `password` no corpo; justificativa de 9 caracteres | `422 VALIDATION_ERROR` |
| 11 | Duas vezes; em paralelo | `409 POSTING_ALREADY_REVERSED`; só um passa |
| 12 | Lançamento de outra empresa; estoquista e cozinheiro | `404`; `403` |
| 13 | `GET` e `POST` de divergências | `404` |

**`test_sales_models.py` (migração e `CHECK`s)**

| # | Caso | Esperado |
|---|------|----------|
| 14 | Linha com `requested` 0; com `total_value` negativo | `IntegrityError` |
| 15 | Colunas e tabela removidas | Não existem no banco |

**`test_sales_expected.py`**

| # | Caso | Esperado |
|---|------|----------|
| 16 | Semana com um lançamento de 7 dias | `quantity` da soma, sem motivos |
| 17 | Sete lançamentos de um dia | Igual ao 16 |
| 18 | Falta um dia | `None`, `MISSING_DAYS`, com o dia |
| 19 | Lançamento que começa antes; que termina depois | `None`, `CROSSING_POSTING` |
| 20 | Cruza e falta dia | Os dois motivos, na ordem do enum |
| 21 | Dois inteiros sobrepostos | Soma e `overlapping` |
| 22 | Janela com `start > end` | `None`, `EMPTY_WINDOW` |
| 23 | Insumo sem venda numa janela coberta | `quantity` 0 |
| 24 | Dois insumos com janelas diferentes | Cada um pela sua |
| 25 | Lançamento cancelado | Fora da conta |
| 26 | Empresa B vendeu o mesmo período | Não entra na A |
| 27 | 200 insumos em 3 janelas | Duas consultas |
| 28 | `get_sales_period` com dias de um dia só, com valores | `single_day`, `items` e `revenue` por dia; `revenue` da janela é a soma |
| 29 | Um lançamento de 7 dias com valores | Dias cobertos, sem `single_day`; `revenue` da janela |
| 30 | Dia de um dia só e, por cima, um de 3 dias | Os 3 dias sem `single_day`; `overlapping` |
| 31 | Lançamento manual sem valores | `revenue` da janela `None`; dias ainda `single_day` |
| 32 | Falta um dia; lançamento cruza | `revenue` `None` com o motivo |
| 33 | 367 dias; `start > end` | `ValueError` |
