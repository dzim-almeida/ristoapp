# Stock-Count 18 — Relatório da contagem e CMV da semana

> **Revisão final (2026-12-07):** o bloco `week` vira `cycle`, as perdas vêm do livro e as vendas ficam desligadas ([Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) §6.7).

> **Revisão 4 (2026-12-06) — substituição planejada pela ADR-003:** a [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) (backlog) troca o bloco `week` por `cycle` (o ciclo entre fechamentos), passa a ler as perdas pelas linhas `waste` do livro e desliga a comparação com vendas (decisões 146 e 147). O status continua "Concluída" porque o código implementado ainda é o desta spec, até a Stock-Count 30 ser concluída.

> **Revisão 2 (2026-12-03) — extração:** a [Stock-Count 27](./SPEC-27-DECLARED-LOSSES-VIEW-STOCK-COUNT.md) extrai de `_items` o consumo real e a perda declarada por janela (`ItemWindow`, `consumption_and_losses`), para a aba "Perdas declaradas" usar a mesma regra. `_items` lê os mesmos totais por `_ledger_and_losses`, sem consulta a mais, e a resposta não muda.

> **Revisão 1 (2026-12-02) — implementação:** (1) A D6 entrou durante a implementação: rodada sem marco ou sem `ledger_marker_end` fica fora dos itens. (2) Fora da lista do §3: `tests/test_architecture.py` passa a aceitar `EntryWindow`, `LedgerTotal`, `get_item_ledger_totals` e `get_period_ledger_totals` no contrato do `inventory`. (3) Os testes 04 a 17 reaproveitam os helpers da Stock-Count 16 e 17 (`counted`, `reverse`, `validate`, `read_all`) e o fixture `kitchen` da Production. (4) Perda declarada não escreve no livro: ela só explica, como previsto.

> **Revisão 3 (2026-12-03):** a Stock-Count 28 acrescenta `revenue` e `cmv_percent` ao `WeekCmvOut`.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 16, Stock-Count 17, Production 20, Sales 20, Tech-spec 17, Inventory 29 |
| Bloqueia     | Stock-Count 23, Stock-Count 21 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 85, 115 a 119, 128 e a revisão R19 do design; [acordo da baixa](../../../docs/stock-count/ACORDO-BAIXA.md) decisões 59 a 62, 72, 73 e 75 (mantidas pela 118); casos C1 a C9, C12, C14, C20 e C26 |

> **Revisão 4 (2026-12-05) — Stock-Count 31:** a janela de venda dos itens e da semana vai do dia seguinte ao fechado pela contagem anterior até o fechado por esta (dia declarado, não a data de calendário do marcador). Numa contagem completa, a contagem anterior é a completa anterior (semana e itens; insumo sem rodada nela usa a última de qualquer contagem). O relatório ganha `closing_day` e `period_start`, e a semana `previous_closing_day`.

## 1. Objetivo

Cada contagem validada ganha um **relatório**, só para o admin e calculado na leitura. Por insumo, entre a medição anterior e a atual, ele mostra o consumo real, o estimado das OPs, o esperado das vendas, a perda declarada e o **não explicado**, em quantidade e em R$; para o semi, também o que saiu lido, sem leitura e descartado. Traz o **CMV da semana**, de um corte ao outro, por partes, e as etiquetas devolvidas e não encontradas, por pessoa. A Visão Geral passa a dizer quando foi a última contagem completa.

## 2. Escopo

**Dentro do escopo**
- `GET /stock-count/executions/{id}/report` (admin).
- Leituras novas do livro no `inventory`, só leitura: totais por insumo e tipo de linha, numa faixa de lançamentos por insumo ou numa faixa de datas do fato.
- `last_complete_count_at` na Visão Geral (R19).

**Fora do escopo**
- CMV de outros períodos, selos, rateio, estimativa e % do faturamento: Stock-Count 23.
- Tela do relatório: Stock-Count 21.
- Totais gravados: o relatório é calculado na leitura (135).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/count_reads.py`, `database/repository.py`, `public.py` | alterar | `get_item_ledger_totals` e `get_period_ledger_totals` (§6.1), só leitura |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Rodada anterior do insumo, contagem anterior, devolvidas e não encontradas, última completa (§6.2) |
| `backend/src/modules/stock_count/services/report.py` | criar | O relatório (§6.3 a §6.6) |
| `backend/src/modules/stock_count/services/schedule.py` | alterar | `last_complete_count_at` |
| `backend/src/modules/stock_count/schemas/report.py` | criar | §5 |
| `backend/src/modules/stock_count/schemas/schedule.py` | alterar | `OverviewOut.last_complete_count_at` |
| `backend/src/modules/stock_count/constants.py` | alterar | Faixas do não explicado (73) |
| `backend/src/modules/stock_count/routers/executions.py`, `errors.py`, `README.md` | alterar | §4 |
| `backend/tests/modules/stock_count/test_report_api.py`, `tests/modules/inventory/test_count_ledger_totals.py` | criar | §10 |

Conferido no código (2026-12-02):
- O bruto só se move por compra, saldo inicial e contagem (Inventory 29 e 31): as linhas do insumo entre duas contagens, sem compra e saldo inicial, são o consumo dele. O semi entra por `production_output` e sai por `label_use`, `waste` e contagem; volta por `label_return` e `count_surplus`.
- A rodada guarda `marked_at`, `marker_average_cost` e `ledger_marker_end` (o lançamento do livro logo depois da validação, Stock-Count 06 e 16).
- `get_item_estimates`, `get_expected_consumption` (janela de datas por insumo, com as lacunas), `get_declared_losses` (janela de datas por insumo) e `get_item_recipe_use` (uso direto ou só em sub-receita) já existem.
- O estorno vira a linha `reversal` apontando para a original: os totais classificam o estorno pelo tipo da original.

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `GET /stock-count/executions/{id}/report` (admin) | Nova. `200` com `CountReportOut` |
| `GET /stock-count/overview` | Ganha `last_complete_count_at` |

**Erros:**

| Código | Status | Mensagem |
|--------|--------|----------|
| `EXECUTION_STATUS_INVALID` | `409` | (já existe) contagem que não está Concluída |
| `COUNT_REVERSED` | `409` | "Esta contagem foi estornada e não tem relatório." |

Estoquista: `403`. Outra empresa: `404`.

## 5. Schemas

```python
class ReportBand(StrEnum):  # decisão 73 da baixa: até 5%, até 15%, acima
    GREEN = "green"; AMBER = "amber"; RED = "red"

class SemiReportOut(BaseModel):          # quantidades na unidade de exibição
    read: Decimal                         # etiquetas lidas, menos as devolvidas
    without_reading: Decimal              # saída sem leitura (contagem)
    discarded: Decimal
    surplus: Decimal                      # sobra da contagem e etiquetas usadas achadas

class ReportItemOut(BaseModel):
    item: RefOut                          # o item da contagem
    stock_item_id: uuid.UUID
    kind: str                             # raw | semi_prepared
    unit: str
    use: Literal["direct", "sub_recipe_only"] | None
    window_start: datetime | None         # marco da contagem anterior do insumo; None = desde sempre
    window_end: datetime                  # marco desta
    real: Decimal; real_value: Decimal                    # consumo real (positivo = saiu)
    estimated: Decimal; estimated_value: Decimal          # OPs concluídas na janela
    expected: Decimal | None; expected_value: Decimal | None  # vendas; None sem comparação
    sales_gaps: list[str]                 # empty_window | crossing_posting | missing_days | no_previous_count
    losses: Decimal; losses_value: Decimal                # perdas declaradas
    unexplained: Decimal | None; unexplained_value: Decimal | None
    unexplained_percent: Decimal | None   # sobre o real, 2 casas
    band: ReportBand | None
    judged: bool                          # False: uso direto sem vendas para comparar (118)
    semi: SemiReportOut | None
    cost_missing: bool                    # sem custo médio no marco: valores estimados em zero

class WeekCmvOut(BaseModel):              # R$, 2 casas
    previous: CodeRefOut
    start: datetime; end: datetime        # cortes
    closed: bool                          # as duas pontas são contagens completas
    raw_counted: Decimal; semi_produced: Decimal; semi_out: Decimal
    discards: Decimal; surpluses: Decimal; others: Decimal; total: Decimal

class ReturnNotFoundOut(BaseModel):
    returned_by_name: str
    item: RefOut
    labels: int
    quantity: Decimal                     # unidade de exibição

class CountReportOut(BaseModel):
    execution: CodeRefOut
    cut_at: datetime
    completeness: str; missing_items: int
    week: WeekCmvOut | None               # None: nenhuma contagem válida antes desta
    items: list[ReportItemOut]            # na ordem da contagem; excluídos ficam de fora
    returns_not_found: list[ReturnNotFoundOut]
```

## 6. Especificação técnica

### 6.1. Leituras novas do `inventory`

`LedgerTotal(item_id, movement_type, reversal, quantity, value)`: soma das linhas do insumo por tipo; o estorno entra com `reversal = True` e o **tipo da linha original**, com o sinal dele.

- `get_item_ledger_totals(session, ctx, windows: {item_id: EntryWindow(after, until)}) -> dict[item_id, list[LedgerTotal]]`: linhas com `after < entry_number <= until`.
- `get_period_ledger_totals(session, ctx, *, start: datetime | None, end: datetime) -> list[LedgerTotal]`: linhas com data do fato em `(start, end]`.

Uma consulta cada, agrupada. Ids de outra empresa não aparecem.

### 6.2. Leituras do `stock_count`

- `previous_rounds(company_id, execution_id, markers: {stock_item_id: marked_at})`: para cada insumo, a rodada viva da última execução Concluída e **não estornada**, outra que esta, com `marked_at` menor que o desta: `marked_at` e `ledger_marker_end`.
- `previous_execution(company_id, execution_id, cut)`: a última execução Concluída e não estornada com corte anterior ao desta (o início da semana, 117).
- `returns_not_found(company_id, execution_id)`: etiquetas `missing` com `returned_by_name`, agrupadas por pessoa e item.
- `last_complete_cut(company_id)`: o maior corte de execução Concluída, `complete` e não estornada.

### 6.3. Janela e consumo real por insumo (116, 119)

Janela: do marco da contagem anterior do insumo (6.2) ao marco desta; sem anterior, desde sempre (`after = 0`). Lançamentos: `(ledger_marker_end anterior, ledger_marker_end desta]`. **Real** = −Σ das linhas da janela, fora `purchase`, `initial_balance` e `production_output` (e os estornos delas). `real_value` = −Σ dos valores dessas linhas.

### 6.4. Comparações (116, 118; 59 a 62, 72, 73, 75 da baixa)

- **Estimado:** `get_item_estimates` na janela (marco anterior, marco].
- **Esperado:** `get_expected_consumption` com a janela de datas do dia seguinte ao marco anterior até o dia do marco, no fuso da execução (62). Sem contagem anterior: `sales_gaps = ["no_previous_count"]`.
- **Perdas:** soma de `get_declared_losses` na mesma janela do estimado.
- **Explicado** = estimado + perdas + esperado (quando comparável).
- **Julgado:** insumo de uso direto (`get_item_recipe_use = direct`) só com vendas comparáveis; os demais sempre (75).
- **Não explicado** = real − explicado, se julgado. `unexplained_percent = |não explicado| ÷ real × 100`, com real > 0. Faixas: até 5% `green`, até 15% `amber`, acima `red` (constantes provisórias). Real zero: percentual e faixa `None`.
- Valores do estimado, esperado, perdas e não explicado = quantidade × `marker_average_cost` da rodada desta contagem; sem custo, zero e `cost_missing`.

### 6.5. Semi (116)

Das linhas da janela: `read` = −(`label_use` + `label_return`); `without_reading` = −`count_consumption`; `discarded` = −`waste`; `surplus` = `count_surplus`.

### 6.6. CMV da semana (85, 117, 119)

Contagem anterior: 6.2. Linhas com data do fato em `(corte anterior, corte desta]`, de todos os insumos da empresa, pela `get_period_ledger_totals`:

| Parte | Linhas (valor, sinal trocado quando sai) |
|-------|------------------------------------------|
| `raw_counted` | −`count_consumption` do bruto |
| `semi_produced` | `production_output` |
| `semi_out` | −(`label_use` + `label_return` + `count_consumption`) do semi |
| `discards` | −`waste` |
| `surpluses` | `count_surplus` |
| `others` | −demais tipos (histórico: `production_use`, `stock_adjustment`, `sale_consumption`) |

`total = raw_counted − semi_produced + semi_out + discards − surpluses + others`, igual a −Σ de todas as linhas fora compra e saldo inicial. `closed` = as duas contagens `complete`. Sem anterior: `week = None`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A janela do insumo usa o lançamento do livro (`ledger_marker_end`), não a data do fato | O consumo de marco a marco (119) é o que a contagem mediu; a data do fato é do CMV |
| D2 | O valor das comparações usa o custo médio do marco desta contagem | Estimado, esperado e perda não têm linha no livro; o custo do marco é o mesmo que a falta usou |
| D3 | "Devoluções por pessoa" (128) = as devolvidas e não encontradas nesta contagem, por pessoa e insumo | É o que a 128 pede ao relatório; o histórico de devoluções está em Movimentações |
| D4 | Insumo sem uso em ficha ativa é julgado sem vendas | Nada o explica pelas vendas; a falta dele é não explicada, como na classe "só em sub-receita" |
| D5 | Relatório de contagem estornada responde `409` | O estorno desfez o que ele mediria; as janelas vizinhas se juntam (135) |
| D6 | Rodada sem marco ou sem `ledger_marker_end` (contagem validada antes da série) fica fora dos itens do relatório | Sem marco não há janela de lançamentos; o CMV da semana, pela data do fato, continua a contar as linhas dela |

## 8. Ajustes em outras specs

- Stock-Count 03 (concluída): nota sobre `last_complete_count_at` na Visão Geral.

## 9. Critérios de aceite

- [x] O relatório mostra, por insumo, real, estimado, esperado, perda e não explicado, com faixa, na janela de marco a marco.
- [x] O CMV da semana soma as partes de corte a corte e diz se fechou.
- [x] Contagem estornada não vale como anterior nem tem relatório.
- [x] Só o admin lê; outra empresa `404`.
- [x] Suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/inventory/test_count_ledger_totals.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Linhas de vários tipos num insumo, faixa de lançamentos | Totais por tipo; estorno com o tipo da original |
| 02 | Faixa de datas do fato | Só as linhas em `(start, end]` |
| 03 | Outra empresa | Fora |

**`test_report_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 04 | **C1:** bruto 10 kg, compra de 5 kg, contado 6 kg depois de uma contagem anterior | Real 9 kg, valor do livro |
| 05 | Primeira contagem do insumo | Janela desde sempre; `no_previous_count` |
| 06 | Só em sub-receita, OP de 15 L (45 kg estimados), real 47 kg | Não explicado 2 kg, 4,26%, `green` |
| 07 | Uso direto sem vendas | `judged = False`, não explicado `None` |
| 08 | Uso direto com vendas de todos os dias | Esperado e não explicado; faixa `red` acima de 15% |
| 09 | Perda declarada na janela | Entra no explicado |
| 10 | Semi: lidas, sem leitura, descartadas e sobra | `semi` com as quatro |
| 11 | CMV da semana entre duas contagens completas | Partes e total; `closed` |
| 12 | Uma das pontas parcial; sem anterior | `closed = False`; `week = None` |
| 13 | Anterior estornada | A semana e a janela começam na de antes |
| 14 | Etiqueta devolvida por um cozinheiro e não encontrada | `returns_not_found` com o nome |
| 15 | Contagem estornada; não concluída | `409 COUNT_REVERSED`; `409 EXECUTION_STATUS_INVALID` |
| 16 | Estoquista; outra empresa | `403`; `404` |
| 17 | Visão Geral | `last_complete_count_at` = corte da última completa não estornada |
