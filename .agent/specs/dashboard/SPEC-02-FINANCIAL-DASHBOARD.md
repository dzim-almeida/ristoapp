# Dashboard 02 — Visão financeira: `GET /dashboard/financial`

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (módulo, período, `load_period`); Inventory 38 (posição em uma data), 39 (perdas declaradas com custo) e 40 (movimentações pela data do fato); Stock-Count 29; Sales 22 (`get_sales_status`, `get_sales_totals`) |
| Bloqueia     | Dashboard 06 (reaproveita o cálculo de compras), Dashboard 08, Dashboard 13 (reaproveita `ReportRef`) |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 3, 4, 6, 7, 9, 35, 36, 39 a 43, 49, 59 e 60; mapa dos campos (§3); Figma GH1 `1764:1521`, GH2 `1764:2137`, E1 a E4 (`figma/LINKS.md`) |

> **Revisão 1 (2026-12-04) — decisão 58 do acordo:** a lista que confere "Compras recebidas" pede os estornos (`include_reversals`).

> **Revisão 2 (2026-12-04) — decisões 59 a 61 (telas GH1 e GH2 aprovadas):** saiu o gráfico por dia (`chart`, `ChartDay`, `percent_available`); o Teórico passa a vir também parcial e com percentual. A evolução por contagem é outra rota (Dashboard 13).

> Os contratos de outros módulos citados vêm das specs de dependência (ainda não implementadas) e do código de `origin/feat/count-and-label` (2026-12-03).

---

## 1. Objetivo

Entregar os números da seção "Visão financeira" do painel numa só rota que falha sozinha (decisão 37): os **quatro cards do topo** (CMV do período, valor do estoque no fim, compras recebidas e perdas declaradas), o **Teórico e a diferença** do card "CMV REAL × TEÓRICO" do período (o Real é o do card do CMV) e **"Perdas declaradas por causa"**. Cada card traz a variação contra o período de comparação (Dashboard 01), calculada aqui, uma vez, para o frontend só exibir.

## 2. Escopo

**Dentro do escopo**
- A rota e os schemas da §5.
- Cálculo da variação e do tom (favorável, desfavorável ou neutro) de cada card (§6.2).
- O CMV Real vem do `stock_count`, o Teórico e o faturamento do `sales`, o estoque, as compras e as perdas do `inventory`. Nada é lido de outro lugar.

**Fora do escopo**
- Mudar qualquer regra do CMV, do selo, do rateio ou do consumo esperado (Stock-Count 23, Sales 20).
- O CMV unitário do cardápio e o desempenho de vendas (Dashboard 04); a confiabilidade (Dashboard 05); as maiores compras (Dashboard 06); a evolução por contagem (Dashboard 13).
- Ocultar blocos para quem nunca lançou venda: o backend devolve `uses_sales` e **omite** os campos de venda (decisão 42, §6.4); a decisão de desenhar é do frontend.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/common.py` | criar | `Direction`, `Tone`, `Variation`, `SalesCoverage` e `ReportRef` (§5; a Dashboard 04 reaproveita a cobertura e a Dashboard 13, o `ReportRef`) |
| `backend/src/modules/dashboard/schemas/financial.py` | criar | Os schemas da §5 |
| `backend/src/modules/dashboard/services/variation.py` | criar | `make_variation` (§6.2) |
| `backend/src/modules/dashboard/services/purchases.py` | criar | `net_purchases(totals)` e `purchases_by_item(totals)`: soma líquida de `PURCHASE` (Dashboard 06 reaproveita) |
| `backend/src/modules/dashboard/services/financial.py` | criar | `get_financial` e as leituras de cada card (§6) |
| `backend/src/modules/dashboard/routers/financial.py` | criar | `GET /dashboard/financial` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador novo |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_variation.py` | criar | Casos 1 a 12 (§10) |
| `backend/tests/modules/dashboard/test_financial.py` | criar | Casos 13 a 45 (§10) |

Conferido no código (2026-12-03):
- `get_period_cmv(session, ctx, CmvQuery(start, end))` devolve `total`, `seal`, `inexact_days`, `inexact_value`, `days_without_cmv`, `revenue`, `cmv_percent` e `days[]` (`day`, `status`, `value`, `known`); `cmv_percent` só existe com receita positiva e **sem** dia sem CMV; `revenue` só com lançamentos inteiros cobrindo todos os dias (F15).
- `get_sales_totals(session, ctx, [SalesWindow])` (Sales 22) traz, por janela, `expected_value` (R$ dos lançamentos inteiros, mesmo com lacuna), `revenue` (nulo com lacuna), `covered_days`, `days`, `gaps` (`CROSSING_POSTING`, `MISSING_DAYS`, `EMPTY_WINDOW`) e `missing_days`.
- `get_period_ledger_totals(start, end)` lê `(start, end]` e devolve por insumo, tipo e estorno a soma de `value` com sinal; o estorno vem com o tipo da original e o sinal contrário. A compra entra (`MovementType.PURCHASE`), o saldo inicial também, mas só a compra interessa aqui.
- Inventory 38 e 39 dão `get_stock_position_at` e `get_declared_loss_totals` (intervalo `[start, end)`).

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/financial` | `admin` | `200` com `SuccessResponse[FinancialOut]` |

Query: a do período (Dashboard 01 §4). Erros: `403 FORBIDDEN_ROLE`, `422 DASHBOARD_PERIOD_INVALID`. Período sem contagem, sem venda ou sem dado responde `200` com `state` e `reason` (decisão 49: o frontend desenha o estado vazio).

## 5. Schemas

```python
class Direction(StrEnum): UP = "up"; DOWN = "down"; FLAT = "flat"
class Tone(StrEnum): FAVORABLE = "favorable"; UNFAVORABLE = "unfavorable"; NEUTRAL = "neutral"

class Variation(BaseModel):
    previous: Decimal                 # R$, 2 places
    change_percent: Decimal | None    # (current - previous) / previous x 100, 1 place; None when previous is zero
    difference: Decimal | None        # current - previous, R$; only when previous is zero (decision 41)
    direction: Direction              # of the R$ value
    tone: Tone

class ReportRef(BaseModel):     # the count whose report a CMV click opens (decision 35); in common.py
    execution_id: uuid.UUID
    code: str
    cut_at: datetime

class CardState(StrEnum):
    READY = "ready"
    INCOMPLETE = "incomplete"   # some days have no CMV
    WAITING = "waiting"         # no CMV at all: wait for the next complete count (decision 6)

class CmvCard(BaseModel):
    state: CardState
    value: Decimal | None             # R$, the days that have a CMV
    seal: CmvSeal | None              # the frontend shows it only for prorated and estimated (decision 40)
    percent: Decimal | None           # CMV / revenue x 100: only with revenue above zero and state ready
    revenue: Decimal | None
    inexact_days: int
    inexact_value: Decimal
    days_without_cmv: int
    report: ReportRef | None
    variation: Variation | None

class StockEndCard(BaseModel):
    state: Literal["ready", "no_position"]   # no_position: no complete count closes the last day of the period
    at: datetime | None                       # the cut of the count that closes the period
    value: Decimal | None
    items_with_balance: int
    items_without_cost: int                   # balance without cost: the value shown is the known part
    variation: Variation | None

class PurchasesCard(BaseModel):
    state: Literal["ready", "no_interval"]   # no_interval: first complete count only (§6.5)
    value: Decimal | None                     # R$, net of reversals, by the date of the fact; None without an interval
    variation: Variation | None

class LossCause(BaseModel):
    cause: str                                # LossCause value of the inventory
    value: Decimal
    count: int
    without_value_count: int

class LossesCard(BaseModel):
    state: Literal["ready", "no_interval"]
    value: Decimal | None
    count: int
    without_value_count: int                  # declarations with no recorded cost (decision 36)
    by_cause: list[LossCause]                 # only causes with count > 0
    variation: Variation | None

class SalesCoverage(BaseModel):
    covered_days: int
    days: int
    gaps: list[str]                           # SalesGap values
    missing_days: list[date]

class TheoreticalBlock(BaseModel):
    value: Decimal | None           # R$ of the sales posted whole inside the period; None without any
    partial: bool                   # the sales have a gap: the value covers only part of the period (decision 60)
    percent: Decimal | None         # value / revenue x 100, 2 places; only without a gap and revenue above zero
    revenue: Decimal | None         # None with a gap or a posting without values
    coverage: SalesCoverage

class DifferenceReason(StrEnum):
    NO_CMV = "no_cmv"               # no Real: wait for the next count
    INCOMPLETE_CMV = "incomplete_cmv"
    SALES_GAP = "sales_gap"         # partial or missing sales coverage
    NO_REVENUE = "no_revenue"       # sales without values

class DifferenceCard(BaseModel):
    available: bool
    reason: DifferenceReason | None
    value: Decimal | None           # Real - Theoretical, R$
    percent_points: Decimal | None  # (Real - Theoretical) / revenue x 100, 2 places: the Real% minus the Theoretical% of the same revenue

class FinancialOut(BaseModel):
    generated_at: datetime
    period: PeriodOut
    comparison: PeriodOut | None
    awaiting_day: date | None                 # state E2 (§6.5)
    uses_sales: bool
    cmv: CmvCard
    stock_end: StockEndCard
    purchases: PurchasesCard
    declared_losses: LossesCard
    theoretical: TheoreticalBlock | None      # None when uses_sales is false (decision 42) or awaiting_day
    difference: DifferenceCard | None         # None when uses_sales is false or awaiting_day
```

## 6. Especificação técnica

`get_financial(session, ctx, query)` usa `load_period` (Dashboard 01 §6.3) e faz as leituras **em sequência na mesma sessão** (`AsyncSession` não é concorrente). Nenhuma consulta recebe empresa do cliente; tudo isola por `ctx.company_id`. Não commita.

### 6.1. Instantes do período

`period_instants(span) -> (start_at, end_at)` (criada na Dashboard 01; é o que preenche `PeriodOut.start_at` e `end_at`): `start_at` é o dia `span.start` às 4 h locais (`DEFAULT_TIMEZONE`, `OPERATIONAL_DAY_START_HOUR`, do `stock_count.public`), em UTC; `end_at` é o dia `span.end + 1` às 4 h, **exclusivo**. Os contratos de intervalo `[start, end)` (perdas, movimentações, rendimento) recebem `(start_at, end_at)`. O contrato de livro `(start, end]` (`get_period_ledger_totals`) recebe `(start_at − 1 µs, end_at − 1 µs)`, o que equivale a `[start_at, end_at)` e faz o card de compras bater com a lista de Movimentações (decisão 11 do acordo; Inventory 40).

### 6.2. Variação

`make_variation(current, previous, *, tone_rule)`:
- `change_percent = round_half_up((current − previous) / previous × 100, 1)`; com `previous == 0`, `None`, e `difference = current − previous` (decisão 41). `direction` é `up`, `down` ou `flat` pelo sinal de `current − previous` (R$).
- `tone` vem da regra de cada card e vale `neutral` quando a regra não tem como julgar.
- Sem `comparison` (Dashboard 01), a variação do card é `None`. Quando `current` e `previous` são zero, a variação é `None` (nada a comparar).

| Card | Valor comparado | Tom |
|------|-----------------|-----|
| CMV do período | R$ do CMV | `favorable` se o **CMV%** atual é menor que o anterior, `unfavorable` se maior, `neutral` se igual **ou** se qualquer um dos dois % não existe (decisão 41, "sem faturamento comparável, neutro"); a seta é do R$ |
| Valor do estoque no fim | R$ da posição | sempre `neutral` |
| Compras recebidas | R$ líquido | sempre `neutral` |
| Perdas declaradas | R$ das perdas com custo | `favorable` se caiu, `unfavorable` se subiu, `neutral` se igual |

**Quando o período anterior não comparável:** o CMV só tem variação se o anterior tem `state == ready` (nenhum dia sem CMV) e `seal != estimated`; o estoque, se o anterior tem posição; compras e perdas sempre têm base (zero é base válida, decisão 4: "base anterior zero: diferença em R$"). Histórico ausente, incompleto ou estimado: `variation = None` (decisão 4).

**Quando o valor mostrado não se compara** (acordo, decisão 68; frames E4, GH2 e P1): o CMV com `seal == estimated` no período vem sem variação; as perdas vêm sem variação quando o período **ou** a comparação têm `without_value_count > 0` (a soma está incompleta).

### 6.3. Os quatro cards

**CMV do período.** `get_period_cmv` do período (e do anterior, para a variação). `state`: `waiting` quando `total` é `None`; `incomplete` quando `days_without_cmv > 0`; senão `ready`. `value` é `total` (a soma dos dias com CMV). `percent` é `cmv_percent` (só com `ready` e receita positiva). `report`: a contagem completa mais nova, dentre as que `load_period` já leu, cujo `closing_day` (decisão 63) está em `[period.start, period.end]`; se nenhuma, a mais nova que fecha um dia em ou antes de `period.end`; sem contagem, `None` (decisão 35).

**Valor do estoque no fim.** Só quando o período **termina numa contagem** (acordo, decisão 69): uma contagem completa fecha o dia `period.end`. O corte dela vem das contagens de `load_period` (`closing_day == period.end`, depois de `keep_last_cut_per_day`) ou, para períodos mais antigos que elas, da janela de `cmv.windows` com `last_day == period.end`. `at` é esse instante, e `get_stock_position_at(at=at)` inclui a baixa da contagem, que tem a data do corte. Sem contagem nesse dia, `no_position`, com `at`, `value` e `variation` nulos. Com ela, `ready`, com o valor conhecido (zero é valor) e `items_without_cost` (a cobertura que o painel avisa, decisão 10). Variação: a posição no corte que fecha `comparison.end`, achado do mesmo jeito; sem ele, `None`.

**Compras recebidas.** `get_period_ledger_totals(start_at − 1 µs, end_at − 1 µs)`; `value` é a soma de `value` das linhas do tipo `PURCHASE`, estornos incluídos (já vêm negativos), arredondada a 2 casas. O resultado nunca é negativo em dado válido, mas se um estorno de compra de outro período o tornar, vale o número líquido assim mesmo (D3).

**Perdas declaradas.** `get_declared_loss_totals(start_at, end_at)`: `value`, `count`, `without_value_count` e `by_cause` vêm do contrato; `by_cause` só com causas de `count > 0` (decisões 9 e 36). O descarte de lote de semi-preparado fica fora (já está fora do contrato).

### 6.4. Teórico e diferença

Para quem usa vendas (`uses_sales`, via `get_sales_status`):
- `window = SalesWindow(period.start, period.end)` e `sales = (await get_sales_totals(session, ctx, [window]))[window]`.
- `theoretical.value = sales.expected_value`; `partial = bool(sales.gaps)`; `revenue = sales.revenue`; `percent = value / revenue × 100` (2 casas) só sem lacuna e com `revenue > 0`; `coverage` com `covered_days`, `days`, `gaps` e `missing_days`.
- `difference`: `available` quando há `cmv.state == ready`, `theoretical.partial == false` e `revenue` não nulo (o Real pode ser rateado ou estimado; o selo diz). `value = cmv.value − theoretical.value`; `percent_points = value / revenue × 100` (2 casas) com `revenue > 0`. Não disponível, `reason`: `no_cmv` (sem CMV), `incomplete_cmv`, `sales_gap` (qualquer lacuna) ou `no_revenue` (receita nula ou zero). A ordem de checagem é essa. Tom da diferença: sempre neutro (D4).

Sem `uses_sales` (nunca lançou venda), `theoretical` e `difference` vêm `None` (decisão 42). Quem usa vendas mas não lançou no período mantém os blocos, com `theoretical.value` nulo, `partial` verdadeiro e `difference.available = false`.

### 6.5. Só a primeira contagem completa (decisão 70; frame E2)

Com `awaiting_day` (Dashboard 01), a rota não lê CMV, compras, perdas nem vendas do período:
- `cmv`: `state = waiting`, tudo nulo ou zero, sem `report` e sem variação;
- `stock_end`: `ready`, a posição no corte da contagem que fecha `awaiting_day`, sem variação (a regra da decisão 69 aplicada a esse dia);
- `purchases` e `declared_losses`: `state = no_interval`, `value` nulo, sem variação, contadores zero e `by_cause` vazio;
- `theoretical` e `difference`: `None`;
- `period` continua o da semana do recuo e `comparison`, `None`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma rota por seção, mesmo que o cálculo de compras seja reaproveitado pela Dashboard 06 | Decisão 37; a função de compras fica num módulo interno (`services/purchases.py`, criado aqui e reusado pela 06) |
| D2 | O CMV da comparação é lido com `get_period_cmv` do período anterior | É a mesma conta do período atual; reimplementar duplicaria o rateio (Stock-Count 23) |
| D3 | Compras = soma líquida de `PURCHASE`, estornos inclusos, pela data do fato | Decisão 3 e Inventory 40: o card e o atalho de Movimentações dão o mesmo número |
| D4 | Tom da diferença neutro | A decisão 41 colore pelo CMV% e não define cor para a diferença; um Real maior que o Teórico pode ser perda e um Real menor, falta de contagem. O frame GH1, aprovado, mostra a diferença sem cor |
| ~~D5~~ | ~~Regra do gráfico em %~~ | Saiu com o gráfico por dia (decisões 59 e 61) |
| ~~D6~~ | ~~Percentuais por dia no backend~~ | Idem |
| D7 | A posição é a do corte da contagem que fecha o período, e não a do fim do dia | O bruto só baixa na contagem (F7): no meio de um intervalo o livro ainda tem o que a cozinha já usou, e o valor sairia maior. A baixa leva a data do corte, que pode ser na manhã seguinte ao dia fechado |
| D8 | As leituras ficam em sequência | Uma `AsyncSession` não admite consultas concorrentes; o ganho de paralelizar viria de sessões separadas, fora do escopo |

## 8. Ajustes em outras specs

- Nenhuma nota de revisão em spec concluída.
- Acordo: a rota `/dashboard/financial` devolve também `report` (decisão 35), `uses_sales` e `coverage`.
- Sales 22: o `expected_value` deixou de ser campo do `SalesPeriod` e virou a leitura `get_sales_totals`.

## 9. Critérios de aceite

- [ ] Os quatro cards, o Teórico, a diferença e as perdas por causa vêm numa só resposta.
- [ ] O estoque no fim só vem quando o período termina numa contagem, e é a posição no corte dela (decisão 69).
- [ ] Com vendas incompletas, `theoretical.value` traz o lançado, `partial` é verdadeiro e não há diferença.
- [ ] `cmv.value`, `seal`, `percent` e `revenue` são iguais aos de `GET /stock-count/cmv` para o mesmo período.
- [ ] `purchases.value` é igual à soma das linhas que `GET /inventory/movements?movement_type=purchase&include_reversals=true` devolve para o mesmo período (decisões 11 e 58 do acordo).
- [ ] `declared_losses` é igual ao total e à divisão por causa da aba "Perdas declaradas" para o mesmo período.
- [ ] A variação segue a base anterior zero (diferença em R$) e some quando o histórico é ausente, incompleto ou estimado.
- [ ] Quem nunca lançou venda recebe `theoretical` e `difference` nulos.
- [ ] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [ ] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_variation.py`**

1. `current=120`, `previous=100`: `change_percent == 20.0`, `direction == up`.
2. `current=80`, `previous=100`: `-20.0`, `down`.
3. `previous=0`, `current=50`: `change_percent` nulo, `difference == 50.00`, `up`.
4. `current == previous`: `flat`, `change_percent == 0.0`.
5. `current == previous == 0`: nenhuma variação (`None`).
6. Arredondamento de uma casa (`33.33` vira `33.3`; `0.05` meio para cima).
7. Tom do CMV: CMV% menor → `favorable`; maior → `unfavorable`; igual → `neutral`; algum dos dois nulo → `neutral`.
8. Tom das perdas: caiu → `favorable`; subiu → `unfavorable`.
9. Estoque e compras: `neutral` mesmo quando sobem muito.
10. Sem `comparison`: variação nula em todos os cards.
11. CMV anterior estimado, incompleto ou sem CMV: variação nula; anterior rateado: variação existe.
11a. CMV do período estimado, com anterior exato: variação nula.
11b. Perdas com declaração sem valor no período ou na comparação: variação nula; sem nenhuma, variação normal.
12. A seta do CMV vem do R$ mesmo quando o tom vem do percentual (R$ sobe, % cai: `up` e `favorable`).

**`tests/modules/dashboard/test_financial.py`**

13. Admin: `200` com todos os blocos; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`.
14. `cmv` é igual ao corpo de `GET /stock-count/cmv` no mesmo período (`value`, `seal`, `percent`, `revenue`, `days_without_cmv`).
15. Sem contagem completa: `cmv.state == waiting`, `value` nulo, `difference.reason == no_cmv`, nenhuma variação de CMV.
15a. Uma só contagem completa, modo padrão: `awaiting_day`, CMV `waiting`, estoque no fim na posição do corte dela, compras e perdas `no_interval`, sem Teórico; o mesmo restaurante em `mode=week` recebe os valores da semana.
16. Período com um dia sem CMV: `cmv.state == incomplete`, `percent` nulo, `difference.reason == incomplete_cmv`.
17. `report` aponta a contagem completa certa no último intervalo; contagem estornada some e a anterior assume; sem contagem, `report` é nulo.
18. Período que termina numa contagem: `stock_end.at` é o corte dela e o valor já tem a baixa, inclusive com o corte na manhã seguinte ao dia fechado; uma compra posterior ao corte não entra.
19. `stock_end.items_without_cost` conta insumo com saldo e sem custo, e o valor mostra só a parte conhecida.
20. Período que não termina em contagem (meio do intervalo, só parcial nesse dia, contagem estornada): `no_position`, sem variação. Estoque zero no corte: `ready` com `0.00`. Período antigo, fora das contagens lidas por `load_period`, que termina numa contagem: `ready` pela janela do CMV.
21. `purchases.value` líquido de estorno; compra lançada hoje com recebimento no período antigo cai no período antigo (data do fato).
22. `purchases.value` do período é igual à soma das linhas da lista de Movimentações com `movement_type=purchase&include_reversals=true` no mesmo período (mesmas pontas, linha às 04:00 exatas entra no dia que começa).
23. Original e estorno com a mesma data do fato: compras zeram.
24. `declared_losses` soma só com custo gravado; `without_value_count` conta as sem custo; divisão por causa só com `count > 0`.
25. Perda cancelada e perda de outra empresa não entram.
26. Variação de compras com base anterior zero: `difference` em R$ e `change_percent` nulo.
27. Variação de perdas: queda é `favorable`.
28. Nunca lançou venda: `uses_sales == false`; `theoretical` e `difference` nulos.
29. Cobertura completa, com lançamentos diários e com um semanal: `theoretical.value` é a soma das linhas dos lançamentos, `partial == false` e `percent == value / revenue × 100`.
30. Com lacuna (dia sem lançamento): `value` soma só o lançado, `partial == true`, `percent` nulo, `reason == sales_gap`, `coverage.covered_days < coverage.days` e `missing_days` lista os dias.
31. Usa vendas, mas nenhum lançamento inteiro no período: `value` nulo, `partial == true`, `covered_days == 0`.
32. Lançamento que cruza a borda fica fora de `value`, e `coverage.gaps` traz `crossing_posting`.
33. Vendas sem valor (receita nula): `difference.reason == no_revenue`.
34. `difference.value == cmv.value − theoretical.value` e `percent_points == difference.value / revenue × 100` com 2 casas.
35. Período estimado com vendas completas: `cmv.seal == estimated` e a diferença disponível.
36. Vendas incompletas: `cmv.percent` nulo, com `cmv.value` preenchido.
37. Período `custom` inválido: `422 DASHBOARD_PERIOD_INVALID`.
38. Período parcial (semana em andamento): `period.is_partial`; sem contagem fechando hoje, o estoque no fim é `no_position`.
39. Comparação do `last_interval`: variação do CMV contra a janela anterior; sem terceiro corte, variação nula.
40. Variação do CMV nula quando o anterior é estimado (período anterior depois do último corte).
41. Empresa B com dados não aparece em nenhum card, nem no Teórico, nem nas perdas.
42. A rota faz um número limitado de consultas (sem laço por dia ou por insumo): CMV (atual e anterior), posição (2), livro (2), perdas (2), status e totais de vendas.
43. Resposta com `Cache-Control: no-store`.
44. A rota não commita nem escreve (nenhum `INSERT`/`UPDATE`).
45. Estoque, compras e perdas ficam coerentes com a Visão Geral do mesmo dia (estoque de hoje igual a `get_stock_position` quando o período termina hoje).
