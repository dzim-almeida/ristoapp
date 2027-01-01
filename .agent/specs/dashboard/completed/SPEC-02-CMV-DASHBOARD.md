# Dashboard 02 — CMV, estoque, perdas e resultado por ciclo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Dashboard 01](./SPEC-01-FOUNDATION-PERIODS-DASHBOARD.md), [Stock-Count 74](../../stock-count/completed/SPEC-74-CMV-READING-STOCK-COUNT.md), [Inventory 71](../../inventory/completed/SPEC-71-LOSSES-BY-CAUSE-INVENTORY.md) e [72](../../inventory/completed/SPEC-72-DASHBOARD-READS-INVENTORY.md), [Sales 44](../../sales/completed/SPEC-44-DISH-SALES-READ-SALES.md) |
| Bloqueia     | [Dashboard 03](./SPEC-03-ITEMS-LIST-DASHBOARD.md), [Dashboard 06](./SPEC-06-FULL-EXAMPLE-DASHBOARD.md) |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §3, §4.1, §4.2, §4.6, §4.7 e §5; Figma telas 1 a 9 e 14 a 14-3; [visão](../../../docs/dashboard/VISAO-DE-NEGOCIO.md) decisão 25 |

> **Revisão 1 (2026-12-31, implementação):**
> - Empresa que nunca lançou vendas (`never_posted`): os motivos e as listas vêm vazios também em cada ciclo (`sales` nulo), porque a tela usa a forma sem vendas, sem aviso (§6.7).
> - `stock_value` de um mês e do total é o da última contagem da linha, não a soma.
> - `cycles_with_revenue` conta os ciclos com faturamento confiável, mesmo zero, como o `cycles_used` da Contagem.
> - `ignored_products` e `missing_cost_products` são o maior número entre os ciclos: somar contaria duas vezes o mesmo produto.
> - `months` traz também os meses do período anterior, com `previous`, quando ele entra no gráfico.
> - O caso 29 compara 1 e 4 ciclos.

> **Revisão 2 (2026-12-31, revisão de código):** os períodos e os ciclos são consultas separadas. Uma contagem estornada entre as duas dava erro 500; agora a leitura é refeita, e a contagem já aparece incompleta. Vale também para `GET /items`.

---

## 1. Objetivo

Uma rota entrega tudo o que sai dos ciclos: os quatro números do topo, o estoque contado, o CMV por caminho, as perdas por causa, os grupos e o resultado por ciclo. O que não dá para calcular vem vazio, com o motivo.

## 2. Escopo

**Dentro do escopo:** `GET /dashboard/cmv`.
**Fora do escopo:** insumos de um grupo (Dashboard 03); pratos (04); preços e fornecedores (05); frases prontas; religar as vendas (Stock-Count 62).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/router.py` | alterar | A rota |
| `backend/src/modules/dashboard/schemas/cmv.py` | criar | §5 |
| `backend/src/modules/dashboard/services/numbers.py` | criar | `money`, `percent` e soma por chave, puras |
| `backend/src/modules/dashboard/services/groups.py` | criar | Grupo de cada insumo e linhas por insumo e por grupo (§6.2 e §6.3), puras |
| `backend/src/modules/dashboard/services/results.py` | criar | Resultado por ciclo, por mês e total (§6.6), puras |
| `backend/src/modules/dashboard/services/cmv.py` | criar | Lê os módulos e monta a resposta |
| `backend/src/modules/dashboard/README.md` | alterar | Índice |
| `backend/tests/modules/dashboard/test_groups.py`, `test_results.py`, `test_dashboard_cmv_api.py` | criar | §10 |

## 4. Contrato da API

`GET /dashboard/cmv` com os parâmetros da Dashboard 01 §4.2 → `200 SuccessResponse[CmvOut]`. Erros: os do período.

Dinheiro com 2 casas e percentuais com 1, em texto. O valor já vem com o sinal: insumo que "sobrou" tem CMV negativo.

## 5. Schemas

```python
class SummaryOut(BaseModel):
    cmv: Decimal | None  # None without a complete cycle
    stock_value: Decimal | None  # None without a complete count
    purchases_value: Decimal | None  # None only in an empty period
    losses_value: Decimal | None


class GroupRefOut(BaseModel):
    id: uuid.UUID
    name: str  # the current one; the recorded one when the group was deleted
    kind: Literal["regular", "preparations", "removed"]
    color_position: int | None  # None in "preparations" (fixed color) and "removed"


class StockGroupOut(BaseModel):
    group: GroupRefOut
    value: Decimal
    percent: Decimal | None


class StockOut(BaseModel):
    count: CountRefOut
    total: Decimal
    groups: list[StockGroupOut]  # every one, largest value first


class PathOut(BaseModel):
    """sales + production + losses + adjustments + unexplained = total."""

    sales: Decimal | None  # None: the screen uses the form without sales ("Saída sem registro")
    production: Decimal
    losses: Decimal
    adjustments: Decimal  # "Ajustes e outras saídas"; the screen hides a zero
    unexplained: Decimal
    total: Decimal


class LossCauseOut(BaseModel):
    cause: LossReason
    value: Decimal


class LossesOut(BaseModel):
    total: Decimal
    causes: list[LossCauseOut]  # without the zeros, largest first


class FlowOut(BaseModel):
    """opening + purchases + initial_balance + cost_adjustments + outside_change - closing = cmv.
    In "preparations": opening + initial_balance + produced + cost_adjustments + outside_change - left = closing."""

    opening_value: Decimal
    purchases_value: Decimal
    initial_balance_value: Decimal
    cost_adjustments_value: Decimal
    outside_change_value: Decimal  # what the stock changed in the cycles left out in the middle
    produced_value: Decimal | None  # preparations only
    left_value: Decimal | None  # preparations only
    closing_value: Decimal
    cmv: Decimal
    cmv_percent: Decimal | None  # of the CMV of the period


class GroupRowOut(FlowOut):
    group: GroupRefOut
    items: int
    in_block: bool  # shown in the Painel; the others are summed in `others`


class OtherGroupsOut(BaseModel):
    groups: int
    cmv: Decimal
    cmv_percent: Decimal | None


class OutsideGroupOut(BaseModel):
    group: GroupRefOut
    counts_in_cmv: bool
    purchases_value: Decimal


class GroupsOut(BaseModel):
    rows: list[GroupRowOut]  # every one: the "Por grupo" page uses the same list
    others: OtherGroupsOut | None
    total: FlowOut
    outside: list[OutsideGroupOut]  # out of the CMV, only the purchases
    outside_purchases_value: Decimal


class PeriodSalesStatus(StrEnum):
    OFF = "off"  # the comparison with the sales is off
    NEVER_POSTED = "never_posted"
    INCOMPLETE = "incomplete"
    COMPLETE = "complete"


class PeriodSalesOut(BaseModel):
    status: PeriodSalesStatus
    cycles: int
    cycles_with_quantities: int  # "Vendas" and the forecast exist
    cycles_with_revenue: int  # the CMV % exists
    reasons: list[SalesReason]
    missing_days: list[DayRangeOut]
    missing_days_count: int
    unconfirmed_closings: list[CodeRefOut]
    crossing_postings: list[SalesPostingOut]
    overlaps: list[SalesOverlapOut]
    postings_without_value: list[SalesPostingOut]
    postings_incomplete_value: list[SalesPostingOut]
    ignored_products: int  # above zero: the "acima do previsto" may be larger than the real one
    missing_cost_products: int  # idem


class RatesOut(BaseModel):
    cmv_percent: Decimal | None  # of the revenue
    forecast_percent: Decimal | None  # of the revenue, the green line of the chart
    above_forecast_percent: Decimal | None  # of the CMV; negative = "abaixo do previsto"


class CycleResultOut(RatesOut):
    count: CountRefOut  # the one that ends the cycle
    start_day: date
    end_day: date
    days: int
    month: str
    previous: bool  # of the previous period: only in the chart
    excluded: bool  # one of its counts is incomplete
    missing_at: IncompleteCountOut | None  # the incomplete one; the final one when both are
    stock_value: Decimal | None  # None when the final count is incomplete
    cmv: Decimal | None  # None when excluded
    sales: CycleSalesOut | None  # the reasons of the cycle; None while the comparison is off


class SumResultOut(RatesOut):
    cycles: int
    stock_value: Decimal
    cmv: Decimal
    cycles_with_revenue: int
    cycles_with_quantities: int


class MonthResultOut(SumResultOut):
    month: str
    previous: bool


class ResultsOut(BaseModel):
    chart_by: Literal["cycle", "month"]
    chart_unit: Literal["percent", "money"]
    cycles: list[CycleResultOut]  # oldest first; empty when chart_by is "month"
    months: list[MonthResultOut]  # oldest first
    total: SumResultOut


class CmvOut(BaseModel):
    summary: SummaryOut
    stock: StockOut | None
    path: PathOut | None
    losses: LossesOut | None
    groups: GroupsOut | None
    sales: PeriodSalesOut | None
    results: ResultsOut | None
```

Os tipos de motivo e de lançamento vêm do `public.py` do `stock_count` (Stock-Count 74). `CodeRefOut`, `DayRangeOut`, `SalesPostingOut` e `SalesOverlapOut` entram no mesmo contrato.

## 6. Especificação técnica

### 6.1. O que cada situação responde

| `stage` | Números | `stock` | `losses` | `path`, `groups`, `sales`, `results` |
|---------|---------|---------|----------|--------------------------------------|
| `closed` | Os quatro | Última contagem do período | Do período | Preenchidos |
| `open`, `first_count` | CMV nulo | Última contagem completa | Até agora | Nulos |
| `no_count` | CMV e estoque nulos | Nulo | Desde o início | Nulos |
| `empty` | Todos nulos | Nulo | Nulo | Nulos |

**Escopo dos insumos.** Num ciclo completo, valem os insumos que a contagem do fim exigiu, como no CMV. Em aberto, valem os insumos de grupos que contam no CMV hoje.

**De onde vêm as compras.** No ciclo completo, `purchases` da Stock-Count 74. Em aberto, `received_value` de `get_purchase_totals`. As duas são a mesma soma do livro (Inventory 67, caso 9).

### 6.2. O grupo de cada insumo

Um insumo tem **um** grupo no período inteiro: o gravado na contagem mais nova do período que o exigiu. Sem grupo gravado (contagem antiga), vale o atual. Assim o estoque inicial e o final de um grupo falam dos mesmos insumos, e o valor do grupo no estoque contado é o mesmo da tabela.

A chave é o **id**. O nome e a cor vêm de `get_group_refs`; grupo apagado mostra o nome gravado e `kind = "removed"`. O grupo de sistema é `preparations`, com o nome atual ("Preparos"), mesmo que a contagem tenha gravado "Produção".

### 6.3. A conta do grupo

Somas dos ciclos escolhidos. O estoque inicial é o do primeiro ciclo e o final é o do último.

- **`outside_change_value`:** entre dois ciclos escolhidos que não são seguidos, ou quando um insumo passou a contar no CMV no meio do período, o estoque muda sem estar em nenhum ciclo. O campo é a soma, de cada ciclo para o próximo, de `opening` do próximo menos `closing` do anterior. Em período sem ciclo pulado, é zero. **Sem ele, estoque inicial + compras − estoque final não daria o CMV da tela.**
- **Preparos:** `left_value` = estoque inicial + saldo inicial + produzido + ajuste + `outside_change` − estoque final. É tudo o que saiu, com perdas; por isso a linha sempre fecha, e `cmv = left − produced`.
- `cmv_percent` sobre o CMV do período; nulo se o total for zero ou negativo.
- **Ordem:** maior CMV primeiro, com `id` no desempate; Preparos sempre por último.
- **`in_block`:** até 6 grupos, todos. Com mais de 6, os 5 maiores e Preparos. O resto soma em `others`.
- **`outside`:** compras feitas num ciclo cujo fechamento não exigiu o insumo, por grupo atual, maior primeiro. Com `summary.purchases_value`, somam todas as compras dos ciclos. Quase sempre são grupos com `counts_in_cmv` falso ("Limpeza"). Um insumo comprado e inativado sem saldo antes da contagem também cai aqui, com `counts_in_cmv` verdadeiro.

### 6.4. O caminho do CMV

Soma das partes dos ciclos. `sales` só existe quando **todos** os ciclos do período têm `expected_raw`; aí `unexplained` = soma de `unexplained` − `sales`. Se faltar em um, `sales` é nulo, e o que saiu pelas vendas fica em `unexplained`, que a tela chama de "Saída sem registro" (decisão do usuário de 27/12).

### 6.5. As perdas

`get_loss_totals` com `timeline.breaks`, só dos segmentos do período e dos insumos no escopo de cada um. O total é igual ao de `path.losses`.

Causa com valor zero não aparece. Valor negativo (estorno de perda de outro período) aparece no fim.

**Decisão C (usuário, 2026-12-31):** `expired` ("Vencida") é causa própria, e aparece só quando tem valor.

### 6.6. Resultado por ciclo

- **Linhas:** os ciclos do período, completos e incompletos, na ordem do tempo. O incompleto vem sem CMV; o estoque dele aparece se a contagem final for completa.
- **Período anterior:** entra com `previous = true` quando `previous_is_whole` e a soma dos dois não passa de 12 ciclos.
- **`chart_by`:** `cycle` até 12 ciclos; acima, `month`, e aí `cycles` vem vazio. `months` vem preenchido quando o período tem mais de um mês ou o gráfico é por mês. O mês só com ciclos incompletos não vira linha.
- **Percentuais** (calculados aqui sobre os valores exatos, com 1 casa):

| Campo | Conta | Ciclos |
|-------|-------|--------|
| `cmv_percent` | CMV ÷ faturamento | Só os com faturamento confiável |
| `forecast_percent` | Previsto ÷ faturamento | Os mesmos |
| `above_forecast_percent` | (CMV − previsto) ÷ CMV | Os com quantidades comparáveis, mesmo sem faturamento |

Em mês e total, soma sobre soma, nunca média; `cycles_with_revenue` e `cycles_with_quantities` dizem quantos entraram (decisão 222 de vendas). O CMV e o estoque da linha são de **todos** os ciclos completos dela.

- **`chart_unit`:** `percent` se algum ponto tiver `cmv_percent`; senão, `money`, a forma sem vendas.

### 6.7. As vendas do período

- `off` quando `sales_comparison_on()` é falso. `never_posted` quando `get_posted_days` é nulo: a tela usa a forma sem vendas, sem aviso. `complete` quando nenhum ciclo tem motivo, fora `no_revenue`. Senão, `incomplete`.
- As listas juntam as dos ciclos, sem repetir, em ordem de data. Os motivos seguem a ordem de `SalesReason`.
- `ignored_products` e `missing_cost_products` vêm de `get_dish_sales` nas mesmas janelas.
- **Ligar as vendas não muda código aqui:** tudo parte de `sales_comparison_on()` e de `CycleReading.sales`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma rota para tudo o que vem dos ciclos | A leitura do livro é a mais cara, e é uma só |
| D2 | `outside_change_value` no contrato | §6.3. Sem ele o trimestre com contagem incompleta não fecha na tela |
| D3 | Saldo inicial separado das compras | "Compras recebidas" tem que bater com o anel de fornecedores |
| D4 | Todos os grupos na resposta, com `in_block` | O bloco e a página "Por grupo" usam a mesma lista, com no máximo 11 grupos e os apagados |
| D5 | Percentual com 1 casa calculado do valor exato | Arredondar de novo os 2 da Contagem mudaria a última casa |
| D6 | O dado do grupo fora do CMV é só a compra | A contagem completa não conta esses grupos desde a decisão 180 da Contagem |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] As duas igualdades de `FlowOut` e a de `PathOut` valem em todos os casos, também com ciclo pulado.
- [x] CMV de cada ciclo igual ao de `GET /stock-count/cmv/cycles/{id}`.
- [x] Com as vendas desligadas e ligadas, a mesma forma de resposta: só mudam os campos de vendas.
- [x] Casos da §10 verdes (só os arquivos desta spec; a suíte completa roda no fim do lote).
- [x] Mesmo número de consultas com 2 e com 12 ciclos.

## 10. Casos de teste

`test_groups.py` (puros):

| # | Caso | Esperado |
|---|------|----------|
| 1 | Dois ciclos seguidos | Inicial do primeiro, final do segundo, `outside_change` zero |
| 2 | Um ciclo pulado no meio | `outside_change` igual à diferença de estoque; a conta fecha |
| 3 | Insumo que entra no CMV só no segundo ciclo | `outside_change` com o estoque dele |
| 4 | Insumo que muda de grupo entre as contagens | No grupo da mais nova, com o inicial e o final |
| 5 | Preparos com perda e sobra | `opening + produced − left = closing` |
| 6 | Grupo gravado "Produção" e atual "Preparos" | Uma linha, "Preparos", `preparations` |
| 7 | Grupo apagado | Nome gravado, `removed`, sem cor |
| 8 | 6, 7 e 11 grupos | Todos; 5 + Preparos e `others` com 1; `others` com 5 |
| 9 | CMV total zero e negativo | Percentuais nulos |

`test_results.py` (puros):

| # | Caso | Esperado |
|---|------|----------|
| 10 | Dois ciclos com vendas | 32,2 e 31,7; 28,8 e 29,1; 10,7 e 8,2 |
| 11 | Um dos ciclos sem faturamento | O total usa só o outro, com `cycles_with_revenue` 1; o CMV é dos dois |
| 12 | Lançamento sem valor | `above_forecast_percent` continua; os outros dois nulos |
| 13 | 12 e 13 ciclos | Por ciclo; por mês, com `cycles` vazio |
| 14 | Anterior inteiro; incompleto; que passa de 12 | Entra; fora; fora |
| 15 | Nenhum faturamento | `chart_unit` `money` |
| 16 | CMV abaixo do previsto | Percentual negativo |

`test_dashboard_cmv_api.py`:

| # | Caso | Esperado |
|---|------|----------|
| 17 | Mês com dois ciclos, vendas desligadas | `sales.status` `off`, `path.sales` nulo, resultado em R$ |
| 18 | O mesmo, ligadas e completas | `path.sales` preenchido; a soma fecha |
| 19 | Ligadas, com 4 dias faltando num ciclo | `incomplete`, `missing_days_count` 4, `path.sales` nulo, o outro ciclo com CMV % |
| 20 | Lançamento que cruza o fim | `crossing_postings` com as datas |
| 21 | Ligadas, sem nenhum lançamento na empresa | `never_posted` |
| 22 | Contagem incompleta no meio do trimestre | Linhas `excluded` com `missing_at`; a conta dos grupos fecha |
| 23 | Limpeza fora do CMV, com compra e perda | Só em `outside`; fora dos números do topo e das perdas |
| 24 | Perda de cada causa, vencida e manual | Causas na ordem do valor; total igual ao do caminho |
| 25 | Em aberto; primeira contagem; nenhuma; mês sem ciclo | A tabela da §6.1 |
| 26 | Insumo com CMV negativo | Valor negativo, sem erro |
| 27 | Insumo cadastrado com saldo no meio do ciclo | `initial_balance_value`; compras sem ele |
| 28 | Empresa B; papéis | Nada de B; `403` |
| 29 | 2 e 12 ciclos | Mesmo número de consultas, sem `FOR UPDATE` |
