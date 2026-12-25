# Stock-Count 30 — CMV por ciclo fechado e relatório sem vendas

> **Revisão 1 (2026-12-07) — implementação:** (1) **`hypothesis` não entrou:** o `uv add --dev hypothesis` foi recusado pelo classificador de permissões da sessão (mesmo com a dependência autorizada pelo usuário); `pyproject.toml` e `uv.lock` ficam como estavam. Os casos 01 a 08 de `test_cycles_properties.py` rodam como propriedades sobre 200 exemplos de um `random.Random` com semente fixa (mesma geração da spec: 1 a 4 insumos, 2 a 6 fechamentos, todos os tipos de linha, duas casas, sinal coerente com o tipo); trocar o laço por `@given` é mecânico. Dois mutantes (parte de perdas com o sinal errado, saldo inicial fora das entradas) foram mortos. (2) Os testes de API (`cycle_world.py`) escrevem o livro à mão, com datas, e fazem fechamentos, parciais e tardias reais pela API, medidos pelo saldo do livro (sem linha de contagem) e com o corte, o início e os marcos movidos para o passado; as linhas de contagem do planejamento são lançadas à mão na data do corte. O caso 13 (custo médio) fixa os valores do ADR §3 como linhas já valoradas: o cálculo do custo médio em si é das specs do `inventory`. O caso 15 usa o terceiro fechamento "agora" para o estorno de hoje cair no ciclo seguinte; o caso 16 usa dois fechamentos, porque o estorno do fechamento do meio é recusado com um fechamento posterior (`COUNT_SUPERSEDED`) e a tardia só vale antes do próximo fechamento (Stock-Count 29 D3): o ciclo 8–15 aparece depois, com `closing_reversed`. O caso 17 (T9) é o do livro: a estimativa da OP não entra no livro; o teste mostra o semi (`production_output` e `label_use` do mesmo ciclo) sem efeito no total. (3) `consumption_and_losses` e `ItemWindow`-por-perdas saíram do `report.py` junto com a aba; `repository.complete_cuts` e `items_of_orders`/`completed_orders` (produção) ficam: `complete_cuts` saiu, os da produção ainda servem à contagem. `StockDeclaredLoss` e a tabela continuam (Inventory 39). (4) Testes antigos reescritos em vez de removidos: `test_report_api.py` (cases 05, 07, 08, 09, 12, 13 e 28 da Stock-Count 18 e 28 acompanham a mudança; os cinco casos de faturamento da semana saíram). (5) Sem migração.

> **Revisão 2 (2026-12-07) — hypothesis:** a dependência entrou: `uv add --dev hypothesis` (6.170.32) rodou com a autorização do usuário na conversa e só alterou o grupo `dev` de `backend/pyproject.toml` (`hypothesis>=6.170.32`) e o `backend/uv.lock`. Os casos 01 a 08 de `test_cycles_properties.py` (identidade, aditividade sem o fechamento do meio, período como soma dos ciclos, compras e saldo inicial fora do CMV, itens independentes, fechamento incompleto, CMV negativo, ordem dos totais) passaram do laço sobre `random.Random` para `@given`, com `@settings(max_examples=200, derandomize=True, deadline=None)` (suíte determinística) e a mesma geração (1 a 4 insumos, 2 a 6 fechamentos, todos os tipos de linha, duas casas, sinal coerente com o tipo); os nomes dos testes não mudaram. Os dois mutantes da Revisão 1 (parte de perdas com o sinal errado e saldo inicial fora das entradas) continuam mortos, agora pelo `hypothesis` (casos 01 e 04). Nenhuma propriedade falhou, sem mudança na regra de negócio. Suíte completa do backend (`TEST_DB=local uv run pytest`): 2703 passaram, 0 falharam. A Revisão 1 acima fica como estava; o que ela diz sobre a dependência não ter entrado vale até esta revisão.

> **Revisão 3 (2026-12-07) — decisões do usuário:** (a) **`get_period_ledger_totals` removida.** Ficou sem chamador quando a §3 tirou o `_week` (o único que a usava) e fica fora da lista da §3; a remoção é divergência pela AGENT.md §7 (código do `inventory` pelo `public.py`), **decidida explicitamente pelo usuário**. Saíram a função (`inventory/services/count_reads.py`), a re-exportação e o item de `__all__` (`inventory/public.py`), o filtro por data (`start` e `end`) do `repository.ledger_totals`, que só ela usava, o nome na lista do contrato em `tests/test_architecture.py` e o teste `test_by_date_of_the_fact` (caso 02 da Stock-Count 18); o `test_another_company` perdeu só a leitura por data. `get_item_ledger_totals` e o resto ficam. (b) **Caso 13 aceito como está** (R$ 85,00 e R$ 91,00, `test_cmv_cycles_api.py`): as linhas já vêm valoradas pela ADR e o custo médio é coberto pelas specs do `inventory`; o caso não é reescrito e a regra não muda.

> **Revisão 4 (2026-12-13) — campos aditivos:** `CycleOut` ganhou `stock_value`, `stock_cmv_percent` e `composition` (Stock-Count 33). Nada do que esta spec descreve mudou.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 37, Stock-Count 29, Inventory 39 (perdas no livro) |
| Bloqueia     | Stock-Count 32 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 85, 116, 117, 130, 131, 142 a 148, 164 e 167; [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.2, §2.9, §3, §5.3 e §8 (1, 2 e 4); [planejamento do CMV](../../../docs/stock-count/archive/PLANEJAMENTO-CMV.md) §3 a §6, §9, §10, §12 e §13; respostas do usuário de 2026-12-06: Q2A, Q3 e Q10A (aplicadas), Q9A (aplicada) |

> **Revisão 5 (2026-12-13) — grupos que contam no CMV ([Stock-Count 36](./SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md)):** o CMV de cada ciclo soma só os insumos que o fechamento do fim do ciclo exigiu (`build_cycles(..., scope)`, `closing_item_ids`); mudar a opção do grupo não reescreve ciclo fechado.

> **Revisão 6 (2026-12-22) — ajuste de custo ([Stock-Count 42](./SPEC-42-COST-ADJUSTMENT-CMV-STOCK-COUNT.md)):** a fórmula do CMV ganha a parcela do ajuste manual de custo (Inventory 60): saldo inicial + entradas + ajuste de custo − saldo final. O ajuste fica fora de `parts`, da composição e do consumo; `CycleOut` e `CycleItemOut` ganham `cost_adjustments_value`.

---

## 1. Objetivo

Trocar o CMV por período (janelas, rateio, estimativa e selo da Stock-Count 23) pelo **CMV por ciclo fechado**: de um fechamento ao seguinte, só quando os dois estão completos, em R$, como soma dos insumos (146). Para cada insumo do ciclo: saldo valorado no fechamento anterior, entradas, saldo valorado no fechamento e CMV, com a identidade `S0 + C − S1 = CMV` (planejamento §3). O ciclo tocado por um estorno datado depois dele, cujo fechamento foi estornado, ou em que o total de algum insumo mudou desde a validação (comparado pelo `ledger_marker_end`, resposta Q2A), mostra "revisado em", com data e motivo (148). Vendas e CMV % ficam escondidos (147). O relatório da contagem troca o "CMV da semana" pelo ciclo que a contagem fecha, e passa a ler as perdas do livro.

## 2. Escopo

**Dentro do escopo**
- `GET /stock-count/cmv?start=&end=`: ciclos fechados dentro do período, com total, partes e revisões; ciclos incompletos só com a contagem do que falta, sem valor (§6.4).
- `GET /stock-count/cmv/cycles/{execution_id}`: um ciclo, por insumo (§6.5).
- Núcleo puro `build_cycles` testado por propriedades com `hypothesis` (T1 a T4, T6 a T8) e testes de API para T5, T9 a T12, os exemplos do planejamento §12 e o caso de custo médio da ADR-003 §3.
- Relatório da contagem (`GET .../report`): `cycle` no lugar de `week`, perdas pelas linhas `waste`, comparação com vendas atrás de uma constante desligada (§6.7).
- Remoção da aba "Perdas declaradas" do `stock_count` (Stock-Count 27) e das leituras que ficam sem uso (§6.8).
- `hypothesis` como dependência de teste (167).

**Fora do escopo**
- Telas: Stock-Count 32.
- Estimar ciclo incompleto, ratear ou mostrar dia a dia: proibido pela 146.
- Mudar a valoração por custo médio: a diferença com parcial é aceita e explicada (ADR-003 §8, 1).
- Voltar a mostrar vendas e CMV %: quando o módulo de vendas voltar, em spec própria (147).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/cmv.py` | alterar (reescrever) | Janelas, rateio, estimativa e selo saem; entram `build_cycles` (puro) e as duas leituras (§6.1 a §6.5) |
| `backend/src/modules/stock_count/schemas/cmv.py` | alterar (reescrever) | §5 |
| `backend/src/modules/stock_count/services/report.py` | alterar | `cycle` no lugar de `_week`; perdas pelo livro; vendas atrás de `SALES_COMPARISON_ENABLED` (§6.7) |
| `backend/src/modules/stock_count/schemas/report.py` | alterar | `CountReportOut.cycle` e `cycle_status`; `WeekCmvOut` sai |
| `backend/src/modules/stock_count/database/repository.py` | alterar | `completed_closings` e `partial_counts_between` entram; `complete_cuts` sai |
| `backend/src/modules/stock_count/constants.py` | alterar | `SALES_COMPARISON_ENABLED = False`. `CMV_PERIOD_MAX_DAYS` fica como está (D6) |
| `backend/src/modules/stock_count/routers/routines.py` | alterar | `GET /cmv` com a saída nova; `GET /cmv/cycles/{execution_id}` |
| `backend/src/modules/stock_count/errors.py` | alterar | `CYCLE_NOT_CLOSED`, `CYCLE_NOT_FOUND` |
| `backend/src/modules/stock_count/routers/declared_losses.py`, `services/declared_losses.py`, `schemas/declared_losses.py` | remover | Aba "Perdas declaradas" (164) |
| `backend/src/main.py` | alterar | Sai o router de `declared_losses` do `stock_count` |
| `backend/src/modules/stock_count/README.md` | alterar | Linhas de `routers/`, `schemas/` e `services/` |
| `backend/src/modules/inventory/services/count_reads.py`, `database/repository.py`, `public.py` | alterar (limpeza) | Sai `get_daily_ledger_totals`, sem uso depois da reescrita |
| `backend/src/modules/inventory/services/declared_losses.py`, `public.py` | alterar (limpeza) | Saem `get_declared_losses`, `list_declared_loss_rows`, `list_declared_loss_actors` e os tipos só deles (`DeclaredLossInfo`, `DeclaredLossRow`, `LossRowFilters`, `LossWindow`) |
| `backend/src/modules/production/services/estimates.py`, `public.py` | alterar (limpeza) | Sai `get_completed_order_costs`, sem uso |
| `backend/pyproject.toml`, `backend/uv.lock` | alterar | `hypothesis` no grupo `dev` (`uv add --dev hypothesis`, prevista nesta spec) |
| `backend/tests/modules/stock_count/test_cycles_properties.py` | criar | §10, casos 01 a 08 |
| `backend/tests/modules/stock_count/test_cmv_cycles_api.py` | criar | §10, casos 09 a 24 e 30 a 32 |
| `backend/tests/modules/stock_count/test_report_cycle.py` | criar | §10, casos 25 a 29 |
| `backend/tests/modules/stock_count/test_cmv_api.py`, `test_declared_losses_view_api.py` | remover | Testes das rotas e regras que saem |
| `backend/tests/modules/inventory/test_daily_ledger_totals.py`, `test_declared_loss_rows.py`; os casos de `get_completed_order_costs` em `tests/modules/production/test_production_count_reads.py` | remover | Leituras que saem |
| `backend/tests/modules/stock_count/test_report_api.py` | alterar | `week` → `cycle`; perdas pelo livro; sem campos de vendas preenchidos |
| `backend/tests/test_architecture.py` | alterar | Contratos de `inventory` e `production` sem as leituras removidas |

**Testes existentes que quebram** (conferir os nomes ao implementar com `grep`): todos os de `test_cmv_api.py` (rota com saída nova), os da aba "Perdas declaradas" do `stock_count`, os de `test_daily_ledger_totals.py`, e os do relatório que leem `week`, `revenue`, `cmv_percent` ou `expected`. Cada um sai ou é reescrito como está na tabela.

## 4. Contrato da API

Prefixo `/api/v1/stock-count`, sem cache, **só admin** (estoquista e cozinheiro: `403 FORBIDDEN_ROLE`).

> **Contrato aprovado (Q9A, 2026-12-06):** as mudanças de contrato desta seção estão aprovadas pelo usuário, como listadas na tabela "Endpoints da série" do índice do `stock-count`.

| Rota | Resposta | Erros |
|------|----------|-------|
| `GET /cmv?start=&end=` | `200` `CmvCyclesOut` | `422 CMV_PERIOD_INVALID` (início depois do fim, mais de `CMV_PERIOD_MAX_DAYS` dias, fim depois de hoje) |
| `GET /cmv/cycles/{execution_id}` | `200` `CycleDetailOut` (`execution_id` = o fechamento que termina o ciclo) | `404 CYCLE_NOT_FOUND` (não é fechamento concluído desta empresa, ou é o primeiro, sem anterior); `409 CYCLE_NOT_CLOSED` ("Este ciclo está incompleto: faltam insumos sem medição.") |
| `GET /executions/{id}/report` | `200` `CountReportOut` com `cycle` e `cycle_status` | Os de hoje |
| `GET /declared-losses` e `GET /declared-losses/summary` | **Removidas** (164) | — |

## 5. Schemas

```python
class CycleEndOut(BaseModel):
    execution: CodeRefOut  # the closing
    cut_at: datetime
    day: date  # operational day of the cut (4 a.m., count decision 131)


class CyclePartsOut(BaseModel):
    """R$ that left the stock, by part (count decision 85); total = raw_counted − semi_produced +
    semi_out + losses − surpluses + adjustments + others."""

    raw_counted: Decimal
    semi_produced: Decimal
    semi_out: Decimal  # labels read and semi written off by a count
    losses: Decimal  # every waste line: cook, lot, discard and manual
    surpluses: Decimal
    adjustments: Decimal  # stock_adjustment (Inventory 40)
    others: Decimal  # production_use by hand, sale_consumption of the history


class CycleRevisionOut(BaseModel):
    kind: Literal["reversal", "closing_reversed", "changed_since_validation"]
    at: datetime
    reason: str | None
    item: RefOut | None  # reversal and changed_since_validation: the stock item
    movement_type: str | None  # reversal: the type of the original line; changed: of the latest line
    value: Decimal | None  # reversal: R$ of the reversal line; changed: CMV now − CMV at the validation


class CycleOut(BaseModel):
    start: CycleEndOut
    end: CycleEndOut
    total: Decimal  # "CMV fechado" (146)
    parts: CyclePartsOut
    opening_value: Decimal  # S0, every item
    entries_value: Decimal  # C: purchases and initial balances
    closing_value: Decimal  # S1
    partial_counts: int  # partial counts validated inside it: the screen explains the average cost (ADR-003 §3)
    revisions: list[CycleRevisionOut]  # oldest first; empty = never revised
    revenue: Decimal | None  # always None while SALES_COMPARISON_ENABLED is off (147)
    cmv_percent: Decimal | None  # idem


class IncompleteCycleOut(BaseModel):
    start: CycleEndOut
    end: CycleEndOut
    missing_items: int  # items without a measurement at either closing; never a value (146)


class CmvCyclesOut(BaseModel):
    start: date
    end: date
    total: Decimal | None  # sum of the closed cycles inside; None without any
    cycles: list[CycleOut]  # closed and whole inside the period, oldest first
    incomplete: list[IncompleteCycleOut]


class CycleItemOut(BaseModel):
    item_id: uuid.UUID
    name: str
    unit: str
    kind: str
    opening_value: Decimal
    entries_value: Decimal
    closing_value: Decimal
    cmv: Decimal  # opening + entries − closing
    parts: CyclePartsOut
    negative: bool  # cmv < 0: a surplus, shown as an alert, never blocking (T8)


class CycleDetailOut(CycleOut):
    items: list[CycleItemOut]  # every item with a line or a balance in the cycle, by name
```

`CountReportOut`: sai `week: WeekCmvOut | None`; entram `cycle: CycleOut | None` e `cycle_status: Literal["closed", "incomplete", "first_closing", "not_a_closing"]`.

## 6. Especificação técnica

### 6.1. Fechamentos

`repository.completed_closings(company_id)`: contagens `kind = 'closing'`, `status = 'completed'` (estornadas também, D3), por corte, com `complete` = nenhuma linha de `stock_count_closing_items` sem medição.

### 6.2. Núcleo puro

```python
@dataclass(frozen=True, slots=True)
class ClosingInfo:
    execution_id: uuid.UUID
    code: str
    cut_at: datetime
    complete: bool
    reversed_at: datetime | None
    reversal_reason: str | None


def build_cycles(
    closings: Sequence[ClosingInfo],
    totals: Sequence[CycleLedgerTotal],
    kinds: Mapping[uuid.UUID, ItemKind],
) -> list[Cycle]:
    """Pure (no I/O): the cycles between consecutive closings. For each item, S at closing k is the
    sum of segments 0..k; entries are the purchase and initial balance lines of the segment; the parts
    are the other lines, with the signs of count decision 85. A cycle is closed when both closings
    are complete."""
```

- `totals` vem de `get_cycle_ledger_totals(breaks=[c.cut_at for c in closings])` (Inventory 37).
- Partes (como o `_week` atual, com `adjustments` separado de `others`): `COUNT_CONSUMPTION` do bruto → `raw_counted`; `PRODUCTION_OUTPUT` → `semi_produced`; `COUNT_CONSUMPTION` do semi, `LABEL_USE`, `LABEL_RETURN` → `semi_out`; `WASTE` → `losses`; `COUNT_SURPLUS` → `surpluses`; `STOCK_ADJUSTMENT` → `adjustments`; demais, exceto compra e saldo inicial → `others`.
- Os valores das linhas já têm duas casas; as somas são exatas, sem arredondamento.

### 6.3. Revisões

Para cada ciclo fechado `(c0, c1]`:
- `get_dated_reversals(original_after=c0.cut_at, original_until=c1.cut_at)`, só os com `effective_at > c1.cut_at` → `kind = "reversal"`.
- `c0` ou `c1` com `reversed_at` → `kind = "closing_reversed"`, com `reversal_reason`. Só aparece quando o ciclo voltou a fechar por tardias (Stock-Count 29 D5).
- **Insumo que mudou desde a validação (Q2A)** → `kind = "changed_since_validation"`, por insumo, para que o movimento de outro insumo não marque o ciclo:
  1. Para cada insumo exigido em `c1`, o marcador é o `ledger_marker_end` da rodada que o mediu: a do próprio fechamento ou a da tardia que o completou (`stock_count_closing_items.measured_by_execution_id`).
  2. O CMV do insumo no ciclo é calculado duas vezes: com todas as linhas e com `get_cycle_ledger_totals(..., entries_until={item: marcador})` (Inventory 37 §6.2). Diferentes → revisão, com `value` = a diferença.
  3. Data e motivo: a linha mais recente do insumo depois do marcador com `effective_at` dentro do ciclo, lida por `get_lines_since` (já pública; traz `created_at` e `reason`).
  Entrada retroativa (149) muda `entries` e `closing_value`, mas não o CMV: não marca o ciclo por esta regra.

### 6.4. `GET /cmv`

1. Valida o período (`CMV_PERIOD_MAX_DAYS`, fim até hoje no dia operacional).
2. Lê os fechamentos e os totais; `build_cycles`.
3. Ciclo dentro do período: `start.day >= query.start` e `end.day <= query.end`. Fechado → `cycles`; não fechado → `incomplete` (só a contagem dos insumos sem medição nas duas pontas).
4. `total` = soma dos `cycles`; `None` sem nenhum.
5. `partial_counts`: contagens `regular` concluídas, não estornadas, com corte dentro do ciclo.
6. `revenue` e `cmv_percent` ficam `None` com `SALES_COMPARISON_ENABLED = False`; o código que os calcula, a partir de `get_sales_period`, fica atrás dessa constante (147).

### 6.5. `GET /cmv/cycles/{execution_id}`

O ciclo que termina no fechamento pedido, com `items` (`CycleItemOut`) e os nomes pelo `get_stock_items`. Incompleto: `409 CYCLE_NOT_CLOSED`. Primeiro fechamento, contagem que não é fechamento ou de outra empresa: `404 CYCLE_NOT_FOUND`.

### 6.6. Limite do custo médio (ADR-003 §3 e §8, 1)

Nada muda no cálculo. `partial_counts > 0` deixa a tela explicar: "Este ciclo teve contagem parcial. Com custo médio, a parcial muda o custo das saídas seguintes, e o valor do ciclo pode ser diferente do que seria sem ela. A conta (saldo inicial + entradas − saldo final) continua fechando." O caso de teste 13 fixa o exemplo.

### 6.7. Relatório da contagem

- `cycle`: contagem `closing` → o ciclo que termina nela; `late` → o ciclo que termina no fechamento dela; `regular` → `None` com `cycle_status = "not_a_closing"`. Primeiro fechamento → `"first_closing"`. Ciclo não fechado → `None` com `"incomplete"`.
- Perdas por insumo: linhas `WASTE` da janela do insumo, pelos totais do livro que o relatório já lê (`get_item_ledger_totals`), no lugar de `get_declared_losses`.
- Vendas: com `SALES_COMPARISON_ENABLED = False`, `_items` não chama o `sales`; `expected` e `expected_value` vêm `None`, `sales_gaps` vazio, e o insumo de uso direto fica "sem vendas para comparar" (118), como hoje sem vendas.

### 6.8. Remoções

- Aba "Perdas declaradas" do `stock_count` (Stock-Count 27): rotas, service, schemas e testes (164).
- Leituras que só a aba, o relatório antigo e o CMV antigo usavam: as do `inventory` e do `production` listadas em §3. A tabela `inventory_declared_losses` continua (Inventory 39).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Valores calculados na leitura, a partir do livro; o snapshot do fechamento é a estrutura (quem foi exigido e quem mediu), gravada na Stock-Count 29. A mudança desde a validação é detectada por insumo, pelo `ledger_marker_end` (§6.3) | Resposta Q2A do usuário (2026-12-06), registrada na ADR-003 §2.2 (8). Atende também à 135 (totais gravados só se a medição pedir) |
| D2 | Ciclo dentro do período = os dois fechamentos dentro dele | "Os ciclos fechados que estão dentro dele" (planejamento §5); garante T3 |
| D3 | Fechamento estornado continua fronteira | Stock-Count 29 D5; o ciclo some até a tardia e volta com "revisado em" (T5) |
| D4 | Ciclo incompleto aparece só como contagem de insumos sem medição, sem valor | A 146 proíbe número não fechado; o admin precisa saber por que a semana não aparece |
| D5 | Vendas e CMV % atrás de `SALES_COMPARISON_ENABLED = False`, com os campos nulos | "Guardada e escondida" (147): religar é trocar a constante e revisar a tela |
| D6 | `CMV_PERIOD_MAX_DAYS` fica 366, como no código e na decisão 131 | Resposta Q3 do usuário (2026-12-06): a ADR-003 §8 (2) foi corrigida para 366 (o 135 era erro) |
| D7 | Perda no relatório = toda linha `WASTE` da janela | Com a Inventory 39 a perda do cozinheiro grava no livro; a do admin (Inventory 40), o descarte e a do lote também são perda |

## 8. Ajustes em outras specs

Notas de planejamento já aplicadas em 2026-12-06 nas specs concluídas citadas abaixo, que dizem "substituição planejada". Ao concluir esta spec, cada uma recebe a nota de revisão final (skill `doc`).

- **Stock-Count 23** (concluída): nota de revisão "substituída pela Stock-Count 30 (ADR-003): janelas, rateio, estimativa, selo e CMV % saem".
- **Stock-Count 18** (concluída): nota de revisão "o bloco `week` vira `cycle`, as perdas vêm do livro e as vendas ficam desligadas (Stock-Count 30 §6.7)".
- **Stock-Count 27** e **Inventory 35** (concluídas): nota de revisão "removidas pela 164 (Stock-Count 30 §6.8)".
- **Stock-Count 28** (concluída): nota de revisão "o faturamento da semana fica desligado (147)".

## 9. Critérios de aceite

- [ ] `GET /cmv` devolve só ciclos fechados inteiros no período, com total = soma dos insumos, e os incompletos sem valor.
- [ ] Em todo ciclo e insumo, `opening + entries − closing = cmv = soma das partes` (T1), provado por propriedade.
- [ ] Aditividade, conservação, neutralidade de compra e saldo inicial, independência por insumo e sinal (T2 a T4, T6 a T8) por propriedade.
- [ ] Estorno datado hoje, estorno de fechamento e insumo cujo CMV mudou desde a validação (Q2A, por `ledger_marker_end`) aparecem como "revisado em", só para o insumo afetado (T5, T12); tardia completa o ciclo (T11); parcial não cria ciclo (T10).
- [ ] O caso de custo médio dá R$ 85,00 com a parcial e R$ 91,00 sem ela, com a identidade nos dois.
- [ ] Relatório com `cycle` e `cycle_status`, perdas do livro e campos de vendas nulos.
- [ ] Aba "Perdas declaradas" do `stock_count` removida; nada de outra empresa entra; só admin.
- [x] `hypothesis` só no grupo `dev`; suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/stock_count/test_cycles_properties.py`** (`hypothesis`, `build_cycles` puro, `@settings(max_examples=200, deadline=None)`; geração: 1 a 4 insumos, 2 a 6 fechamentos, linhas de todos os tipos com valores de duas casas, sinal coerente com o tipo)

| # | Propriedade | Esperado |
|---|-------------|----------|
| 01 | T1 identidade | Em todo ciclo e insumo, `opening + entries − closing == cmv == soma das partes` |
| 02 | T2 aditividade | Tirar o fechamento do meio de três: o ciclo único vale a soma dos dois |
| 03 | T3 conservação | Total de um período = soma dos ciclos dentro dele |
| 04 | T4 neutralidade | Somar compra, saldo inicial ou o estorno deles em qualquer trecho muda `entries` e `closing`, nunca o `cmv` |
| 05 | T6 independência | Mudar as linhas do insumo A não muda nenhum número do insumo B |
| 06 | T7 fechamento incompleto | Fechamento com `complete=False`: os dois ciclos vizinhos não são fechados |
| 07 | T8 sinal | `cmv < 0` aceito, com `negative=True` |
| 08 | Ordem | A ordem das linhas em `totals` não muda nada |

**`tests/modules/stock_count/test_cmv_cycles_api.py`** (fluxos pela API, com fechamentos, parciais e tardias reais)

| # | Caso | Esperado |
|---|------|----------|
| 09 | Planejamento §12.1 (carne a R$ 40/kg): fechamentos nos dias 1, 8 e 15, parcial no dia 5 | Ciclos 1–8 = R$ 2.400,00 e 8–15 = R$ 1.600,00; `partial_counts` 1 e 0; total 1–15 = R$ 4.000,00 |
| 10 | Planejamento §12.2 (queijo) antes da tardia | Ciclo 1–8 em `incomplete` com `missing_items = 1`; ciclo 8–15 também incompleto |
| 11 | O mesmo depois da tardia do dia 9 datada no dia 8 (T11) | Ciclos 1–8 = R$ 600,00 e 8–15 = R$ 840,00, fechados |
| 12 | Planejamento §12.3 (carne e queijo juntos) | 1–8 = R$ 3.000,00; 8–15 = R$ 2.440,00; total R$ 5.440,00; S0 6.400, C 6.200, S1 7.160 |
| 13 | **Custo médio, ADR-003 §3.** Insumo com 10 kg a R$ 5,00/kg (R$ 50,00) no fechamento do dia 1. Com parcial: parcial no dia 3 acha 2 kg (−8 kg, −R$ 40,00); Entrada no dia 4 de 10 kg a R$ 8,00/kg (R$ 80,00), média R$ 7,50; fechamento no dia 8 acha 6 kg (−6 kg, −R$ 45,00). Sem parcial (outra empresa, mesmos dados): Entrada no dia 4, média R$ 6,50; fechamento acha 6 kg (−14 kg, −R$ 91,00) | Com parcial: `cmv` R$ 85,00 = 50 + 80 − 45, `partial_counts = 1`. Sem parcial: `cmv` R$ 91,00 = 50 + 80 − 39, `partial_counts = 0`. Consumo de 14 kg nos dois |
| 14 | T10: parcial validada no meio do ciclo | Nenhum ciclo novo; os dois fechamentos continuam as pontas |
| 15 | T12: perda do dia 3 (ciclo 1–8 fechado) estornada no dia 10 | Linha do estorno com data do dia 10; ciclo 1–8 com o mesmo total e `revisions` com `reversal`, data e motivo; o ciclo 8–15 recebe o estorno |
| 16 | T5: estorno do fechamento do dia 8 | Ciclos 1–8 e 8–15 em `incomplete`; soma das linhas do trecho 1–8 volta ao valor sem as linhas da contagem; depois das tardias do dia 8, os ciclos voltam com `closing_reversed` |
| 17 | T9: OP de semi concluída no ciclo e o semi todo lido no mesmo ciclo; repetir com ficha de bruto diferente | Mesmo `cmv`: a estimativa da OP não entra no livro; só a Entrada do semi, que sai na leitura |
| 18 | Período com um ciclo cortado na ponta | Só os ciclos inteiros; o cortado fica fora |
| 19 | Sem fechamento, ou com um só | `cycles` e `incomplete` vazios, `total` nulo |
| 20 | Período inválido (invertido, 367 dias, fim depois de hoje) | `422 CMV_PERIOD_INVALID` |
| 21 | `GET /cmv/cycles/{id}` de ciclo fechado | Itens com `opening`, `entries`, `closing`, `cmv` e partes; `negative` no insumo com sobra |
| 22 | `GET /cmv/cycles/{id}` de ciclo incompleto; do primeiro fechamento; de contagem `regular` | `409 CYCLE_NOT_CLOSED`; `404 CYCLE_NOT_FOUND`; `404 CYCLE_NOT_FOUND` |
| 23 | `revenue` e `cmv_percent` com vendas lançadas | Nulos (147) |
| 24 | Estoquista; dados de outra empresa | `403`; a outra empresa não entra em nenhuma soma |
| 30 | Q2A: depois de validado o fechamento do dia 8, uma linha `waste` do queijo com data no ciclo 1–8 é gravada direto no livro (como na Revisão 1 da Stock-Count 23, porque a API não permite) | Ciclo 1–8 com `changed_since_validation` só para o queijo, com `value` = a diferença, a data de gravação e o motivo da linha; a carne do mesmo ciclo não aparece |
| 31 | Q2A: Entrada retroativa da carne com recebimento no dia 3, lançada depois do fechamento do dia 8 | `entries_value` e `closing_value` da carne mudam; o CMV não; sem `changed_since_validation` |
| 32 | Q2A: insumo completado por tardia | O marcador usado é o da rodada da tardia; as linhas da própria tardia não marcam o ciclo |

**`tests/modules/stock_count/test_report_cycle.py`**

| # | Caso | Esperado |
|---|------|----------|
| 25 | Relatório do fechamento que fecha um ciclo | `cycle_status = "closed"`, `cycle` igual ao de `GET /cmv` |
| 26 | Relatório de parcial; do primeiro fechamento; de fechamento incompleto | `not_a_closing`, `first_closing`, `incomplete`, com `cycle` nulo |
| 27 | Relatório da tardia | O ciclo do fechamento dela |
| 28 | Perda do cozinheiro, descarte e perda manual na janela do insumo | `losses` soma as três linhas `waste` |
| 29 | Vendas lançadas para o insumo | `expected`, `expected_value` nulos e `sales_gaps` vazio |
