# Stock-Count 23 — CMV por período

> **Revisão final (2026-12-07):** substituída pela [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) (ADR-003): janelas, rateio, estimativa, selo e CMV % saem; o CMV passa a ser por ciclo fechado.

> **Revisão 2 (2026-12-06) — substituição planejada pela ADR-003:** a [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) (backlog) troca as janelas, o rateio, a estimativa, o selo e o CMV % pelo CMV por ciclo fechado (decisões 142 a 148; ADR-003 §2.2 e §2.9). O status continua "Concluída" porque o código implementado ainda é o desta spec, até a Stock-Count 30 ser concluída.

> **Revisão 1 (2026-12-02) — implementação:** (1) Os testes da API criam as contagens pela rota e movem o corte e a completude no banco; o estorno do caso 09 é gravado direto, porque a rota recusaria estornar a contagem do meio (`COUNT_SUPERSEDED`). (2) O caso 12 confirma que a produção entra no estoque pelo bruto da ficha: com a OP sem semi, a parte conhecida do dia fica em R$ 0,00. (3) `total` e `inexact_value` saem sempre com duas casas.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 18, Inventory 28 (data do fato), Production 20 (`get_completed_order_costs`), Sales 20 (`get_sales_period`) |
| Bloqueia     | Stock-Count 21 (frontend do relatório e do CMV) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 9, 85, 117, 119 e 130 a 135; casos C27 a C31 |

> **Revisão 2 (2026-12-05) — Stock-Count 31:** os dias das janelas saem do dia declarado de cada contagem completa (`closing_day_of`); dois cortes que fecham o mesmo dia, ou um mais tarde que fecha um dia anterior, ficam com o mais tarde (`keep_last_cut_per_day`, no lugar do `_cuts_by_day`). As linhas seguem divididas pelos instantes.

## 1. Objetivo

O admin escolhe um período de dias (dia, semana, quinzena, mês ou datas livres de até 366 dias) e vê o **CMV** dele, dia a dia, com um **selo**: exato, rateado ou estimado. O CMV é a soma das linhas do livro pela data do fato (85, 130). Entre dois cortes de contagens completas, o que tem dia conhecido fica no dia; o resto da janela é rateado pelos dias. Depois do último corte, o dia é estimado. Quando as vendas cobrem todos os dias, o CMV vem também em % do faturamento.

## 2. Escopo

**Dentro do escopo**
- `GET /stock-count/cmv?start=&end=` (admin), calculado na leitura (135).
- Leitura nova do livro no `inventory`: totais por dia operacional, por tipo e por trecho entre cortes (§6.1).
- Leitura nova no `stock_count`: os cortes das contagens completas e não estornadas.

**Fora do escopo**
- Os atalhos de período (dia, semana, quinzena de 1 a 15 e de 16 ao fim, mês): o frontend calcula as datas e chama a mesma rota.
- Totais gravados: só se a medição mostrar necessidade (135).
- Tela: Stock-Count 21.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/count_reads.py`, `database/repository.py`, `public.py` | alterar | `get_daily_ledger_totals` (§6.1), só leitura |
| `backend/src/modules/stock_count/database/repository.py` | alterar | `complete_cuts` (§6.2) |
| `backend/src/modules/stock_count/services/cmv.py` | criar | §6.3 a §6.7 |
| `backend/src/modules/stock_count/schemas/cmv.py` | criar | §5 |
| `backend/src/modules/stock_count/constants.py` | alterar | `OPERATIONAL_DAY_START_HOUR = 4`, `CMV_PERIOD_MAX_DAYS = 366` |
| `backend/src/modules/stock_count/routers/routines.py`, `errors.py`, `README.md` | alterar | §4 |
| `backend/tests/modules/stock_count/test_cmv_api.py`, `tests/modules/inventory/test_daily_ledger_totals.py` | criar | §10 |
| `backend/tests/test_architecture.py` | alterar | Contrato do `inventory` com a leitura nova |

Conferido no código (2026-12-02):
- Toda linha do livro tem `effective_at` (Inventory 28); as da contagem têm o corte, as do estorno da contagem também (Stock-Count 17).
- A leitura de etiqueta dentro de uma OP grava `production_use` com a referência da OP; fora dela, `label_use`.
- `get_completed_order_costs(start, end)` devolve, por OP concluída em `(start, end]`, `closed_at`, `raw_value` (bruto da ficha), `semi_value` e `output_value` (o que entrou no estoque).
- `get_sales_period(SalesWindow)` diz, por dia, se há lançamento de um dia só (`single_day`) e o esperado do dia por insumo (`items[].value`), e o faturamento do período (`revenue`, `None` com lacuna ou lançamento sem valor). Até 366 dias.

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `GET /stock-count/cmv?start=YYYY-MM-DD&end=YYYY-MM-DD` (admin) | Nova. `200` com `CmvPeriodOut`. Dias operacionais, pontas inclusas |

**Erros:**

| Código | Status | Mensagem |
|--------|--------|----------|
| `CMV_PERIOD_INVALID` | `422` | "Escolha um período de até 366 dias, que não termine depois de hoje." (campo `start`) |

`start` depois de `end`, mais de 366 dias ou `end` depois do dia operacional de hoje: `CMV_PERIOD_INVALID`. Estoquista: `403`.

## 5. Schemas

```python
class CmvSeal(StrEnum):  # decisão 132
    EXACT = "exact"; PRORATED = "prorated"; ESTIMATED = "estimated"

class CmvDayStatus(StrEnum):
    EXACT = "exact"          # a janela do dia está inteira no período
    PRORATED = "prorated"    # a janela do dia cruza a ponta do período
    ESTIMATED = "estimated"  # depois do último corte completo (134)
    NONE = "none"            # antes do primeiro corte completo, ou sem janela fechada para estimar

class CmvSpread(StrEnum):  # como o resto da janela foi dividido (133)
    SALES = "sales"; EVEN = "even"

class CmvDayOut(BaseModel):
    day: date
    status: CmvDayStatus
    value: Decimal | None      # R$, 2 casas; None em "none"
    known: Decimal | None      # parte de dia conhecido, R$

class CmvWindowOut(BaseModel):  # as janelas fechadas que tocam o período
    start: datetime            # corte que abre
    end: datetime              # corte que fecha
    first_day: date
    last_day: date
    total: Decimal             # CMV da janela inteira, R$
    known: Decimal
    spread: CmvSpread

class CmvPeriodOut(BaseModel):
    start: date
    end: date
    seal: CmvSeal | None       # None: nenhum dia com CMV
    total: Decimal | None      # soma dos dias com valor
    inexact_days: int          # dias rateados ou estimados
    inexact_value: Decimal     # valor desses dias
    days_without_cmv: int
    revenue: Decimal | None    # faturamento, se lançamentos inteiros cobrem todos os dias (135)
    cmv_percent: Decimal | None  # total / revenue × 100, 2 casas
    days: list[CmvDayOut]
    windows: list[CmvWindowOut]
```

## 6. Especificação técnica

### 6.1. Totais por dia no `inventory`

`get_daily_ledger_totals(session, ctx, *, start, end, timezone, day_start_hour, breaks) -> list[DailyLedgerTotal]`, com `DailyLedgerTotal(segment, day, movement_type, value)`. Linhas da empresa com data do fato em `(start, end]`, fora compra e saldo inicial (e os estornos delas). O estorno leva o tipo da original. `day` = data local de `effective_at − day_start_hour` no fuso dado. `segment` = quantos `breaks` são anteriores à linha (`break < effective_at`): a linha no corte é do trecho que ele fecha. Uma consulta.

### 6.2. Cortes

`complete_cuts(company_id)`: os cortes (`cut_at`, ou `submitted_at` sem corte) das contagens Concluídas, `complete` e não estornadas, em ordem. Contagem estornada não é corte: as janelas vizinhas se juntam (135, C30).

### 6.3. Dia operacional e janelas

- Dia operacional: das 4 h às 4 h do dia seguinte, no fuso padrão do módulo (decisão 9). `day(t)` = data local de `t − 4 h`.
- Se dois cortes caem no mesmo dia, vale o último. Os cortes `c0 < c1 < … < cn` definem as **janelas fechadas** `(ci, ci+1]`. A janela fica com os dias `day(ci) + 1` a `day(ci+1)`.
- Toda linha da janela vai para o seu dia, preso aos dias da janela: a linha depois do corte no dia do corte vai para o primeiro dia da janela seguinte. Assim a soma dos dias de uma janela é o CMV dela.
- Dias até `day(c0)`: sem CMV (`none`). Dias depois de `day(cn)`: estimados (§6.6).

### 6.4. Parte de dia conhecido

Por janela, cada linha que não é de contagem (`count_consumption`, `count_surplus` e os estornos delas) soma no seu dia com o sinal trocado: leitura fora da OP, leitura na OP, devolução, descarte, produção, ajuste e venda de revenda. Cada OP concluída na janela soma o `raw_value` (bruto da ficha) no dia do `closed_at`. Na OP, leitura + bruto da ficha − produção é a diferença entre o semi lido e o da ficha (133).

### 6.5. Rateio do resto

`resto = CMV da janela − Σ conhecido` (= bruto contado − bruto da ficha nas OPs + saídas sem leitura − sobras da contagem). Divisão:
- **Pelas vendas** (`sales`), se **todos** os dias da janela têm lançamento de um dia só e a soma do esperado deles é positiva: peso do dia = Σ `items[].value` do dia.
- Senão, **em partes iguais** (`even`). Janela de mais de 366 dias: partes iguais.

O valor do dia = conhecido + resto × peso, arredondado a centavos; o **último dia da janela recebe os centavos**, e a soma dos dias é igual ao CMV da janela arredondado.

### 6.6. Estimativa depois do último corte (134)

Com pelo menos uma janela fechada, o dia depois de `day(cn)` vale a parte conhecida dele (linhas depois de `cn` e OPs concluídas depois de `cn`) mais `resto da última janela ÷ dias dela`. Sem janela fechada, `none`.

### 6.7. Período, selo e faturamento

- `total` = Σ dos dias com valor. `days_without_cmv` = dias `none`. Nenhum dia com valor: `seal` e `total` `None`.
- Dia `exact` se a janela dele está inteira no período; `prorated` se ela cruza uma ponta; `estimated` depois do último corte. `inexact_days` e `inexact_value` somam os `prorated` e os `estimated`.
- Selo: `estimated` se algum dia é estimado; senão `prorated` se algum é rateado; senão `exact`.
- `revenue` = `get_sales_period(start, end).revenue`; `cmv_percent` = `total ÷ revenue × 100` quando os dois existem, `revenue > 0` e nenhum dia é `none`; senão `None` ("sem faturamento para comparar").

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O período é de dias operacionais; o corte vale para o dia dele, e as linhas depois do corte no mesmo dia vão para o dia seguinte | Cada dia fica numa janela só; o período de um dia depois de um corte a um dia de corte é exato |
| D2 | Dois cortes no mesmo dia: vale o último | A janela entre eles não teria dia |
| D3 | Sem janela fechada, o dia depois do único corte é `none` | Não há média do resto para estimar (134) |
| D4 | Linha que não é de contagem é de dia conhecido, inclusive ajuste e venda de revenda | Tem data real; a 133 lista as do semi, e as demais seguem a mesma ideia |
| D5 | O bruto da ficha da OP (`raw_value`) é de dia conhecido, no dia em que ela foi concluída | A 133 tira o bruto da ficha do resto; ele tem dia |
| D6 | Os atalhos de período são do frontend | O backend só precisa das datas |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] O CMV do período soma os dias, e a soma dos dias de uma janela é o CMV dela.
- [x] O selo diz exato, rateado ou estimado, com os dias não exatos e o valor deles.
- [x] Estorno de contagem completa junta as janelas vizinhas.
- [x] O % do faturamento só aparece com vendas em todos os dias.
- [x] Só o admin lê; nada de outra empresa entra.
- [x] Suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/inventory/test_daily_ledger_totals.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Linhas antes e depois das 4 h locais, de tipos diversos, e um estorno | Dia operacional certo; estorno com o tipo da original; compra fora |
| 02 | Linhas antes, no e depois de um `break` | `segment` 0, 0 e 1 |
| 03 | Outra empresa | Fora |

**`tests/modules/stock_count/test_cmv_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 04 | Sem contagem completa | `seal` `None`, todos os dias `none` |
| 05 | C27: janela de 7 dias, R$ 32,00 conhecidos na quarta e R$ 108,00 de contagem | R$ 140,00; partes iguais de 15,43 e 15,42 no último; quarta 47,43 |
| 06 | Mesma janela com lançamentos de um dia em todos os dias | Rateio pelo esperado das vendas, soma igual |
| 07 | Um dia sem lançamento | Partes iguais |
| 08 | C29: corte no último dia do mês, validação no seguinte | O valor fica no mês do corte |
| 09 | C30: estorno da contagem do meio | Uma janela só, com a soma das duas |
| 10 | C31: dia depois do último corte com R$ 12,80 lidos | Estimado 12,80 + 108,00 ÷ 7 = 28,23 |
| 11 | Período que corta uma janela | `prorated`, com `inexact_days` e `inexact_value` |
| 12 | OP concluída: bruto da ficha no dia dela | Conhecido do dia = bruto da ficha + leitura na OP − produção |
| 13 | Faturamento com vendas em todos os dias; e com um dia sem | `cmv_percent`; e `None` |
| 14 | Período inválido (invertido, 367 dias, depois de hoje) | `422 CMV_PERIOD_INVALID` |
| 15 | Estoquista; dados da outra empresa | `403`; a outra empresa não entra |
