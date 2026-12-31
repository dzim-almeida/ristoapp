# Stock-Count 60 — Vendas no CMV e no relatório, pela mesma data (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Sales 28](../../sales/completed/SPEC-28-WINDOW-SUMMARY-SALES.md), [Stock-Count 59](./SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md) |
| Bloqueia     | [Stock-Count 61](./SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md), [Stock-Count 62](../SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões **206**, 209, **211**, 216, **218**, 219, **221**, **222**, 223, **224**, **225**, **226**, 220, 227; §1.3 (medições); fatos F2, F3, F8 e F9 |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) 239):** entra o motivo `incomplete_value`, faturamento a confirmar ([Stock-Count 68](./SPEC-68-INCOMPLETE-REVENUE-REASON-STOCK-COUNT.md)).

> **Revisão 1 (2026-12-30) — CMV % do período (decisão do usuário, 222 corrigida):** o período passa a usar só os ciclos de faturamento confiável, os mesmos nas duas somas, em vez de sumir quando falta um. `PeriodSalesOut` troca `cycles_without_revenue` por `cycles_used` e ganha `cmv`. Mudam a §5, a §6.2, a §9 e os casos 04 e 23.

> **Revisão (2026-12-31), Stock-Count 71:** o previsto pelas fichas, com os preparos, existe só no contrato público lido pelo Painel. As respostas da Contagem não mudaram.

---

> **Revisão 2 (2026-12-30), implementação (só detalhes internos; o contrato é o da §4 e §5):** (1) `SalesReason` mora em `schemas/cmv.py`, e não em `cycle_sales.py`: o schema não importa de `services/`. (2) `period_sales` recebe os resultados de `cycle_sales` (`CycleSales`, com o CMV, o faturamento e o coberto em R$), e não os `CycleOut`: a parte coberta do período é ponderada em R$, o que o percentual já arredondado não permite. (3) `_build` passa a ler todos os insumos exigidos (não só os com linha no livro), para saber o tipo de cada um (D6). (4) Os testes do relatório foram escritos depois do código; a prova de que pegam o erro foi feita trocando `_sales_day` e `_expected` pela regra antiga (9 de 10 falham; o outro é de permissão).

---

## 1. Objetivo

O CMV % e o relatório da contagem passam a usar o dia de vendas confirmado. Quando não dá para comparar, a resposta diz todos os motivos. As vendas entram na composição do CMV e o esperado segue a troca de unidade do insumo. Tudo continua desligado: a constante só muda na Stock-Count 62.

## 2. Escopo

**Dentro do escopo**
- `CycleOut.sales` (janela, motivos, cobertura), `revenue` e `cmv_percent` calculados pela janela nova, e o resumo do período.
- `composition.sales` e o não explicado sem a parte das vendas.
- Relatório por insumo com a mesma data e com a troca de unidade.
- Uma leitura de vendas para todos os ciclos.

**Fora do escopo**
- Mudar o CMV em R$ (223) ou o CMV por insumo do ciclo.
- Marcar o ciclo como revisado por causa de venda (acordo §7).
- Religar: Stock-Count 62.

## 3. Arquivos afetados

Conferidos no código em 2026-12-30. Caminhos em `backend/`, com `sc/` = `src/modules/stock_count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `sc/services/cycle_sales.py` | criar | §6.2: funções puras da janela, dos motivos e do período |
| `sc/services/cmv.py` | alterar | `ClosingInfo.last_sales_day`; sai `_revenue`; `_cycle_outs`, `_composition_out` e `get_cmv` (§6.1 a 6.4) |
| `sc/services/report.py` | alterar | Sai `_sales_window`; janela por insumo e família (§6.5) |
| `sc/database/repository/report.py` | alterar | `ClosingRow.last_sales_day`; `previous_rounds` devolve `PreviousRound` |
| `sc/schemas/cmv.py`, `sc/schemas/report.py` | alterar | §5 |
| `sc/README.md` | alterar | Linha de `services/` |
| `tests/modules/stock_count/cycle_world.py` | alterar | Helpers `sales_on` e `confirm_sales_day` |
| `tests/modules/stock_count/test_cmv_revenue.py` | reescrever | Casos puros (§10) |
| `tests/modules/stock_count/test_cycle_sales_api.py`, `test_report_sales_api.py` | criar | §10 |

`previous_rounds` tem um só chamador (`report._items`); `completed_closings`, um (`cmv._build`). `ClosingInfo` é montada por posição em quatro arquivos de teste, então o campo novo é o último, com padrão `None`.

## 4. Contrato da API

Só admin, como hoje. Nenhum campo sai, e os novos só têm valor com a leitura ligada.

`GET /stock-count/cmv`, `GET /stock-count/cmv/cycles/{execution_id}` e `cycle` de `GET /stock-count/executions/{execution_id}/report`:

```json
"revenue": "2800.00",
"cmv_percent": "10.71",
"sales": {
  "start": "2026-11-01", "end": "2026-11-07",
  "reasons": [],
  "unconfirmed_closings": [], "missing_days": [], "crossing_postings": [], "overlaps": [], "postings_without_value": [],
  "covered_percent": "92.0"
}
```

| Motivo em `reasons` | Quando | Lista que o detalha |
|---------------------|--------|---------------------|
| `sales_day_unconfirmed` | Um dos dois fechamentos sem dia confirmado (209) | `unconfirmed_closings` |
| `empty_window` | Nenhum dia de venda entre os dois dias confirmados | — |
| `crossing_posting` | Lançamento que atravessa um dos fechamentos | `crossing_postings` |
| `missing_days` | Dia sem lançamento e sem marcação | `missing_days`, em intervalos |
| `unconfirmed_overlap` | Período repetido a confirmar | `overlaps`, em pares |
| `missing_value` | Lançamento sem valor (219) | `postings_without_value` |
| `no_revenue` | Tudo coberto, com faturamento zero (só dias sem vendas) | — |

- `reasons` vazio ⇔ `cmv_percent` preenchido. Com `sales_day_unconfirmed` ele vem sozinho e `start` e `end` são nulos: sem os dois dias, não há janela para conferir.
- `revenue` fica nulo com qualquer motivo, menos `no_revenue` (`"0.00"`).
- `GET /stock-count/cmv` ganha, no topo, `sales` do período (222).
- `sales_gaps` do relatório ganha os códigos `sales_day_unconfirmed` e `unconfirmed_overlap`. `missing_value` não aparece ali: não afeta o esperado.

## 5. Schemas

```python
class SalesPostingOut(BaseModel):
    id: uuid.UUID
    code: str  # "VD-2026-004"
    period_start: date
    period_end: date


class SalesOverlapOut(BaseModel):
    first: SalesPostingOut
    second: SalesPostingOut


class DayRangeOut(BaseModel):
    start: date
    end: date


class CycleSalesOut(BaseModel):
    """Why a cycle has or has no CMV % (sales decisions 206, 209, 216, 218, 219 and 221)."""

    start: date | None  # the day after the last day of sales of the opening closing
    end: date | None  # the last day of sales of the final closing
    reasons: list[SalesReason]  # every one, in the order of the enum; empty = there is a CMV %
    unconfirmed_closings: list[CodeRefOut]
    missing_days: list[DayRangeOut]
    crossing_postings: list[SalesPostingOut]
    overlaps: list[SalesOverlapOut]
    postings_without_value: list[SalesPostingOut]
    covered_percent: Decimal | None  # of the revenue, with a recipe or a resale item, 1 place; None without revenue


class PeriodSalesOut(BaseModel):
    """Only over the closed cycles with a reliable revenue: the same ones in every field (222)."""

    cycles_used: int  # how many of `cycles` entered; 0 = every field below is None
    cmv: Decimal | None  # CMV of the cycles used; differs from CmvCyclesOut.total when some are out
    revenue: Decimal | None  # revenue of the cycles used
    cmv_percent: Decimal | None  # cmv over revenue, never a mean of percents
    covered_percent: Decimal | None  # of the revenue of the cycles used


class CycleCompositionOut(BaseModel):
    ...
    unexplained: Decimal  # raw_counted − semi_produced − sales (224); without sales, as before
    sales: Decimal | None  # what the sales expected of the raw items of the cycle; None without comparison


class CycleOut(BaseModel):
    ...
    revenue: Decimal | None  # None while the comparison is off or not reliable
    cmv_percent: Decimal | None  # 2 places, idem
    sales: CycleSalesOut | None  # None while SALES_COMPARISON_ENABLED is off


class CmvCyclesOut(BaseModel):
    ...
    sales: PeriodSalesOut | None  # None while it is off or without a closed cycle
```

`SalesReason` é um `StrEnum` de `cycle_sales.py`, com os valores da §4 na ordem da tabela.

## 6. Especificação técnica

### 6.1. A janela do ciclo

```python
def cycle_window(cycle: Cycle) -> SalesWindow | None:
    """Sales decision 206: from the day after the last day of sales of the opening closing to the last day of
    sales of the final one. None without both."""
```

O dia operacional do corte continua em `CycleEndOut.day` e na seleção dos ciclos do período: não muda.

### 6.2. Motivos e porcentagem (`cycle_sales.py`, sem I/O)

```python
def cycle_sales(cycle: Cycle, summary: SalesSummary | None) -> CycleSales:
    """`summary` is None without a window. Holds the revenue, the percent and the CycleSalesOut."""

def period_sales(cycles: Sequence[CycleOut]) -> PeriodSalesOut | None: ...
```

- `cmv_percent = total / revenue × 100`, duas casas, meio para cima (`CENTS`, `HUNDRED`), como hoje. CMV negativo dá porcentagem negativa: o alerta de sobra já existe.
- `covered_percent = covered_revenue / revenue × 100`, uma casa.
- Produto sem ficha ou em "Ignorar" não vira motivo (221).
- **Período (222):** usa só os ciclos de `cycles` com `revenue` preenchido, e `cmv`, `revenue` e `covered_percent` somam **exatamente os mesmos** ciclos. Um ciclo com `no_revenue` entra, com faturamento zero e o CMV dele: o dado é confiável. Um ciclo com qualquer outro motivo fica fora das duas somas. `cycles_used = 0`: tudo nulo. Soma de faturamento zero: `cmv_percent` e `covered_percent` nulos. Ciclo incompleto nunca entra. `CmvCyclesOut.total` não muda: continua somando todos os ciclos fechados.

### 6.3. Uma leitura para todos os ciclos (226)

Em `_cycle_outs`, antes do laço, com a constante ligada:

```python
    windows = {cycle.end.execution_id: window for cycle in cycles if (window := cycle_window(cycle)) is not None}
    summaries = await get_sales_summaries(session, ctx, windows, item_ids=_raw_family(built))
```

`_raw_family`: os insumos brutos que algum fechamento exigiu e os mais antigos da família deles (`lineage.family`). O laço não faz mais consulta de vendas.

### 6.4. Composição (224)

```python
def sales_value(built: _Built, cycle: Cycle, summary: SalesSummary) -> Decimal | None:
    """What the sales expected, in R$, of the raw items the closing of the cycle required. None with a gap."""
```

- Soma `summary.items[item].value` com o insumo levado ao mais novo da família, só de tipo bruto e dentro do escopo do fechamento final (`built.scope`). Em R$ não há conversão.
- O semipronto vendido direto fica fora: a saída dele já é a parcela "Produção" (`semi_out`), e contá-lo de novo tiraria do não explicado um valor que não está nele.
- `_composition_out(parts, sales)`: `unexplained = parts.unexplained - (sales or 0)`. Pode ser negativo.
- A soma `unexplained + sales + production + adjustments + losses + others − surpluses` continua igual a `total`. Sem comparação, `sales` é nulo e tudo fica como hoje.
- `missing_value` não anula `composition.sales`: ele depende só das quantidades e dos custos gravados (219).

### 6.5. Relatório por insumo

`previous_rounds` passa a devolver de que contagem veio a rodada:

```python
@dataclass(frozen=True, slots=True)
class PreviousRound:
    marked_at: datetime
    ledger_marker_end: int | None
    kind: str  # of the execution
    last_sales_day: date | None
```

```python
def _sales_day(kind: str, last_sales_day: date | None, marked_at: datetime) -> date | None:
    """The last day of sales of a measurement: a closing, the day the admin confirmed (None = not confirmed);
    any other count, the rule of the hour of the item itself (sales decisions 206 and 211)."""
    return last_sales_day if kind == ExecutionKind.CLOSING.value else suggested_sales_day(marked_at)
```

- **Janela do insumo:** do dia seguinte ao dia da medição anterior até o dia desta. Qualquer um nulo → `sales_gaps = ["sales_day_unconfirmed"]`, sem janela e sem esperado.
- **Sem contagem anterior:** `["no_previous_count"]`, como hoje, mesmo num fechamento sem dia confirmado.
- **Contagem tardia (211):** o **ciclo** usa o dia do fechamento (não muda: `cycle_for_report` já busca o ciclo do fechamento). A **linha do insumo** usa a regra da hora da medição tardia, porque é essa medição que diz até quando a venda já tinha saído (F4).
- Uma chamada: `get_sales_summaries(session, ctx, {item_id: janela}, item_ids=spread(...))`. Janelas iguais dividem o mesmo resultado.

**Troca de unidade (225):**

```python
def _expected(summary: SalesSummary, item_id: uuid.UUID, lineage: ItemLineage) -> Decimal | None:
    """Expected quantity in the base unit of the item asked, summed over its chain."""
    if summary.items is None:
        return None
    chain = (item_id, *lineage.older(item_id))
    sold = {source: summary.items[source].quantity for source in chain if source in summary.items}
    return sum_quantities(sold, lineage, [item_id])[item_id]
```

`expected_value` continua sendo quantidade × custo médio do marco, e `judged`, faixa e não explicado não mudam de regra.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `revenue` e `cmv_percent` continuam no `CycleOut`, e não vão para dentro de `sales` | Já são publicados; mover quebraria o contrato (`api-contract` §7) |
| D2 | Motivo `no_revenue`, além dos do acordo §4 | Ciclo só com dias marcados tem faturamento confiável igual a zero: não há porcentagem, e a 218 pede o motivo |
| D3 | Todos os motivos de uma vez | O admin resolve numa passada |
| D4 | Linha da contagem tardia pela hora da própria medição | §6.5. A 211 fixa o dia do fechamento "para o ciclo" |
| D5 | Insumo do ciclo (`CycleItemOut`) sem coluna de vendas | O acordo põe as vendas na composição e no relatório |
| D6 | Escopo do fechamento final, não só insumos com linha no livro | É o escopo do CMV do ciclo (decisão 181 da contagem) |

## 8. Ajustes em outras specs e testes existentes

- `test_cmv_revenue.py`: `cmv._revenue` some. O arredondamento de 0,125% para 0,13% passa a ser conferido em `cycle_sales`.
- `test_item_replacement_cmv.py`, `test_cycles_properties.py`, `test_cmv_cost_adjustment.py`: montam `ClosingInfo` por posição, sem mudança.
- `composed` em `test_cmv_cycles_api.py` soma a composição sem `sales`: continua certo com a leitura desligada. Os testes novos usam a soma com `sales`.
- Notas de revisão ao concluir: [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md), [Stock-Count 33](./SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) (composição) e [Stock-Count 44](./SPEC-44-ITEM-REPLACEMENT-STOCK-COUNT.md) (o esperado segue a família).

## 9. Critérios de aceite

- [x] Os oito cenários da §1.3 do acordo dão o resultado da coluna "Certo" (casos 05 a 12).
- [x] CMV do ciclo e relatório da mesma contagem usam a mesma janela.
- [x] Nenhum `cmv_percent` de ciclo sai com motivo, e nenhum fica nulo sem motivo.
- [x] No período, CMV e faturamento somam os mesmos ciclos, e `cycles_used` diz quantos.
- [x] O CMV em R$, as parcelas e o CMV por insumo são idênticos com a leitura ligada e desligada.
- [x] A composição soma o CMV total, com e sem vendas.
- [x] As consultas de vendas são as mesmas para 1 e para 5 ciclos.
- [x] Com a constante desligada, as respostas são as de antes, mais os campos novos nulos.
- [x] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

A constante é ligada por `monkeypatch` em `cmv`, `report` e `executions.reading`. Um `fixture` só faz isso.

`tests/modules/stock_count/test_cmv_revenue.py` (puros)

| # | Caso | Esperado |
|---|------|----------|
| 01 | R$ 0,01 sobre R$ 8,00 | `0.13` |
| 02 | Cada motivo sozinho | Só ele em `reasons`; `cmv_percent` nulo |
| 03 | Sem um dos dias confirmados | `unconfirmed_closings` com o fechamento certo; `start` e `end` nulos |
| 04 | Período: dois ciclos com R$ 300/2.800 e R$ 400/1.200; e o segundo sem faturamento confiável | `17.50` (700/4.000, não a média 22,02), `cycles_used = 2`; e `10.71` (só o ciclo de R$ 300/2.800), `cmv = "300.00"`, `cycles_used = 1` |

`tests/modules/stock_count/test_cycle_sales_api.py`. Base: dois fechamentos com CMV de R$ 300, dias 1 e 8 de `cycle_world`, com o dia de vendas sugerido confirmado.

| # | Cenário (§1.3 do acordo) | Esperado |
|---|--------------------------|----------|
| 05 | Conta e finaliza às 22 h; semanal do dia 2 ao 8, R$ 1.000 | Janela 2 a 8; 30.00 |
| 06 | Conta às 8 h; semanal do 1 ao 7, R$ 1.000 | Janela 1 a 7; 30.00 |
| 07 | Conta às 8 h; diários do 1 ao 8 (R$ 400 do 1 ao 7, R$ 1.100 no 8) | R$ 2.800; 10.71 |
| 08 | Conta às 22 h e finaliza às 10 h do dia seguinte; diários do 1 ao 9 (R$ 500 do 1 ao 8, R$ 1.200 no 9) | Janela 2 a 8; R$ 3.500; 8.57 |
| 09 | Um dia fechado: sem marcar; e marcado | `missing_days` com o dia; 30.00 depois de marcar |
| 10 | Um registro manual sem valor | `missing_value` com o código; `composition.sales` preenchido |
| 11 | A mesma semana lançada duas vezes: sem confirmar; confirmada; com uma cancelada | `unconfirmed_overlap` com o par; R$ 2.000 e 15.00; R$ 1.000 e 30.00 |
| 12 | Insumo com a unidade trocada no ciclo | Valor em R$ do antigo e do novo somados em `composition.sales` |

| # | Outros casos | Esperado |
|---|--------------|----------|
| 13 | Nenhum dia confirmado (fechamento antigo); depois `PATCH` nos dois | `sales_day_unconfirmed`; e a porcentagem aparece |
| 14 | Lançamento semanal que atravessa o fechamento | `crossing_posting` com o código |
| 15 | Dois fechamentos com o mesmo dia de vendas | `empty_window` |
| 16 | Todos os dias marcados sem vendas | `no_revenue`; `revenue = "0.00"` |
| 17 | Composição com produção, perda e vendas; e com vendas acima do que saiu | Soma igual ao total; `unexplained` negativo no segundo |
| 18 | Semipronto vendido direto e bruto fora do escopo do CMV | Fora de `composition.sales` |
| 19 | Parte das vendas em "Ignorar" | Porcentagem calculada; `covered_percent` menor que 100 |
| 20 | Cancelar um lançamento da janela | O ciclo passa a `missing_days`; CMV em R$ igual |
| 21 | Estornar o fechamento final | O ciclo sai dos fechados, como hoje; a janela volta quando a contagem tardia o completa, com o dia do fechamento |
| 22 | 5 ciclos e 1 ciclo | Mesmo número de comandos SQL em tabelas `sale_*` |
| 23 | Período com três ciclos bons; com um sem dia confirmado; com os três sem; e com um só de dias marcados (`no_revenue`) | Soma sobre soma, `cycles_used = 3`; só os dois confiáveis nas duas somas, com `total` ainda dos três; tudo nulo, `cycles_used = 0`; o CMV dele entra com faturamento zero |
| 24 | Lista, ciclo e relatório da mesma contagem | O mesmo `sales` |
| 25 | Estoquista e cozinheiro no CMV e no ciclo | `403` |
| 26 | Empresa B com vendas, dias marcados e confirmações nos mesmos dias; e o ciclo da A pedido pela B | Nada dela entra; `404 CYCLE_NOT_FOUND` |
| 27 | Constante desligada | `sales`, `revenue`, `cmv_percent` e `composition.sales` nulos |

`tests/modules/stock_count/test_report_sales_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 28 | Fechamento medido às 8 h, com vendas até a véspera | `expected` da mesma janela do ciclo |
| 29 | Parcial depois de parcial, às 8 h e às 22 h | Cada ponta pela regra da hora |
| 30 | Parcial depois de fechamento confirmado; e não confirmado | Janela a partir do dia confirmado; `sales_day_unconfirmed` |
| 31 | Contagem tardia dois dias depois do fechamento | Linha até o dia da medição tardia; ciclo até o dia do fechamento |
| 32 | Troca de unidade: vendido 20 kg no antigo, contado o novo em `un` | `expected` convertido, não zero |
| 33 | Lançamento sem valor | `expected` preenchido, sem lacuna |
| 34 | Período repetido sem confirmar | `unconfirmed_overlap`; `expected` nulo; uso direto não julgado |
| 35 | Estoquista; admin da B | `403`; `404` |

**Concorrência (decisão 220):** a spec só lê. As corridas que mudam o dado estão nas Sales 26 e 27 e na Stock-Count 59.
