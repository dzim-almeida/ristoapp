# Stock-Count 36 — Fechamento de ciclo e CMV pelos grupos de insumo que contam no CMV

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-13) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 50](../../inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md), [Stock-Count 35](./SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md) (`cmv_item_ids`), [Stock-Count 29](./SPEC-29-CLOSING-CYCLES-STOCK-COUNT.md), [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) |
| Bloqueia     | Spec de frontend da série (escrita depois do design) |
| Referência   | [Acordo dos grupos CMV](../../../docs/stock-count/ACORDO-GRUPOS-CMV.md) decisões 181 e 183 e leves L4 e L5, Revisão 1; [acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 115, 142, 145 e 150 (revistas); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.1 (nota de revisão) |

> "Grupo" nesta spec é o **grupo de insumo do inventory** (`inventory_groups`, opção da [Inventory 50](../../inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md)). Os grupos de contagem não mudam nesta série.

> **Revisão 1 (2026-12-13) — implementação:** o conjunto exigido (`required`) é lido uma vez em `validation._plan` e viaja no `WriteOffPlan.required`; o `record_closing` o recebe dali (mesma leitura, sem segunda consulta). No `_build` do CMV os totais de insumos que nenhum fechamento exige nem são lidos. Testes de hoje: nenhum ajuste. Na prova de Red, o caso 12 aceita Arroz e Feijão no cartão (Arroz entra com saldo de abertura e fechamento, mesmo sem movimento no ciclo): só o Óleo sai. **Numeração:** a série nasceu como Stock-Count 33, 34 e 35 e foi renumerada para 35, 36 e 37 em 2026-12-14, porque outra sessão já tinha concluído a 33 (estoque do ciclo) e a 34 (anéis do cartão).

---

## 1. Objetivo

O fechamento de ciclo e o CMV passam a seguir a opção "conta no CMV" do grupo de insumo (181). Uma contagem fecha o ciclo quando cobre os insumos dos grupos marcados (não mais todos os contáveis). O fechamento só exige esses insumos; o que a contagem trouxer além deles é baixado do estoque normalmente (183), mas fica fora do fechamento e do CMV. O CMV de cada ciclo soma só os insumos que o fechamento do fim do ciclo exigiu, então mudar a opção ou trocar o grupo de um insumo não altera ciclo fechado (L5). Como todos os grupos começam marcados (L1), o comportamento só muda quando o admin desmarca um grupo.

## 2. Escopo

**Dentro do escopo**
- Classificação da contagem como fechamento (`_classify`) e o `closing` da prévia pela cobertura dos insumos CMV (142 revista).
- Itens gravados no fechamento (`stock_count_closing_items`): só os da contagem que são CMV (181); o insumo CMV sem medição segue a 145.
- Completude da baixa (`complete` / `partial`, faltam N) pelos insumos CMV (115 revista) e a lista `missing_at_closing` só com insumos exigidos.
- CMV por ciclo (`get_cmv`, `get_cycle`, `cycle_for_report`) pelos insumos do fechamento do fim do ciclo.
- Nota de revisão na ADR-003 e notas nas specs 29 e 30.

**Fora do escopo**
- Baixa, movimentos e saldo dos insumos fora do CMV: não mudam (183, L4). Esta spec só garante isso por teste.
- O relatório da contagem (`report.py`, itens e consumo da contagem): continua mostrando todo insumo contado; só o cartão do ciclo segue o CMV filtrado.
- Telas (aviso de "fora do CMV", textos do cartão): spec de frontend, depois do design.
- Recalcular ou migrar fechamentos já gravados: não há (D3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/composition.py` | alterar | `covers_all_ids` e `covers_all` viram `covers_cmv_ids` e `covers_cmv` (§6.1) |
| `backend/src/modules/stock_count/services/executions/writing.py` | alterar | `_classify` usa `covers_cmv_ids` |
| `backend/src/modules/stock_count/services/executions/ad_hoc.py` | alterar | `preview` usa `covers_cmv` |
| `backend/src/modules/stock_count/services/closings.py` | alterar | `record_closing` grava só os insumos CMV (§6.2) |
| `backend/src/modules/stock_count/services/validation.py` | alterar | Passa o conjunto CMV ao `record_closing` e ao plano (§6.2) |
| `backend/src/modules/stock_count/services/write_off.py` | alterar | `_completeness` e `missing_at_closing` pelo conjunto CMV (§6.3) |
| `backend/src/modules/stock_count/services/cmv.py` | alterar | `build_cycles` com o escopo de cada ciclo; `_build` lê o escopo (§6.4) |
| `backend/src/modules/stock_count/database/repository/report.py` | alterar | `closing_item_ids(closing_ids)` (§6.4) |
| `backend/src/modules/stock_count/database/repository/__init__.py` | alterar | Reexporta a função nova |
| `backend/src/modules/stock_count/README.md` | alterar | Linhas de `closings` e `cmv` (fechamento e CMV pela opção do grupo de insumo) |
| `backend/tests/modules/stock_count/test_cmv_closing_api.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/stock_count/test_cmv_cycles_scope.py` | criar | Casos 15 a 24 |
| `backend/tests/modules/stock_count/test_cycles_properties.py` | alterar | Caso 25 (propriedade com escopo) |
| `.agent/docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md` | alterar | Nota de revisão (já aplicada na escrita desta spec, §8) |

Conferido no código (2026-12-13):
- `covers_all_ids` é usado em `executions/writing.py:97` (`_classify`) e, por `covers_all`, em `executions/ad_hoc.py:39` (prévia). `grep` em `src/` e `tests/` não acha outro uso.
- `record_closing(session, ctx, execution, items)` grava uma linha por item da composição (`services/closings.py`), chamado em `services/validation.py:264` com todos os itens da contagem.
- `_completeness` (`services/write_off.py:349`) lê `list_countable_item_ids(limit=1001)`; o resultado vai para `execution.completeness` e `missing_items` (`validation.py:341`) e para a prévia das pendências (`validation.py:112`). `missing_at_closing` do plano lista os itens excluídos de um fechamento (`write_off.py:401`).
- `build_cycles(closings, totals, kinds)` é pura e usada em `_build` e em `_changed_revisions` (`services/cmv.py`); `test_cycles_properties.py` a chama direto. `closing_markers` e `unmeasured_items` já partem de `stock_count_closing_items`, então as revisões e o "faltam N" de um ciclo incompleto já seguem o escopo do fechamento.
- Todo fechamento validado tem linhas em `stock_count_closing_items` desde a Stock-Count 29 (a migração `92cabb983d32` criou a tabela; o `test_closings_migration.py` cobre os fechamentos anteriores).

## 4. Contrato da API

Nenhuma rota, campo ou código de erro novo. Muda o **valor** de campos existentes:

| Rota | Campo | Antes | Agora |
|------|-------|-------|-------|
| `POST /executions/preview` | `closing` | Cobre todos os contáveis | Cobre os insumos CMV (e há ao menos um) |
| Execução iniciada | `kind` | `closing` se cobre todos os contáveis | `closing` se cobre os insumos CMV |
| Pendências e validação | `completeness`, `missing_items` | Contra todos os contáveis | Contra os insumos CMV |
| Pendências e validação | `missing_at_closing` | Itens excluídos do fechamento | Itens excluídos do fechamento que ele exige |
| `GET /cmv`, `GET /cmv/cycles/{execution_id}`, relatório da contagem | totais e itens do ciclo | Todo insumo com movimento | Só os insumos exigidos pelo fechamento do fim do ciclo |

## 5. Schemas

Sem mudança.

## 6. Especificação técnica

### 6.1. Cobertura (`services/composition.py`)

```python
async def covers_cmv_ids(session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]) -> bool:
    """Count decision 142, revised by 181: a count that holds every item of the CMV groups closes a
    cycle, whatever its scope and day. No CMV item: never a closing."""
    required = await cmv_item_ids(session, ctx)
    return bool(required) and set(required) <= set(item_ids)


async def covers_cmv(session: AsyncSession, ctx: SecurityContext, composition: Composition) -> bool:
    return await covers_cmv_ids(session, ctx, [item.id for item in composition.items])
```

`_classify` e `preview` trocam a chamada. Uma seleção por itens, categorias ou grupos que cubra os insumos CMV também fecha (142, Q1A, mantida).

### 6.2. Itens do fechamento (`services/closings.py`, `services/validation.py`)

```python
async def record_closing(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, items: list[StockCountItem],
    *, required: set[uuid.UUID],
) -> None:
    """On the validation of a closing: one row per item of the composition that the closing requires
    (decision 181: the CMV items at the validation). Counted = measured by the closing; excluded =
    without measurement (145)."""
```

- `validation.py` lê `required = set(await cmv_item_ids(session, ctx))` **uma vez** no caso de uso da validação e passa ao `record_closing` e ao `write_off.plan` (§6.3).
- Desmarcar um grupo enquanto a validação roda não trava nem recusa nada: se a mudança foi gravada antes da leitura de `required`, os insumos do grupo ficam fora deste fechamento; se depois, ficam dentro deste e fora do próximo. Nos dois casos a baixa de todos os insumos contados é gravada igual (183).
- O conjunto é o do momento da validação (D2): um insumo que saiu do CMV durante a contagem não é exigido; um que entrou e não está na contagem fica para o próximo fechamento (L3, L5).
- Insumo da contagem fora do conjunto: medido e baixado como hoje (183), sem linha em `stock_count_closing_items`.
- Se nenhum insumo da contagem estiver no conjunto (o admin desmarcou todos os grupos durante a contagem), o fechamento é gravado sem linhas e fica `complete` pela regra de hoje (nenhuma linha sem medição). Confirmado pelo usuário em 2026-12-13 (Q5).

### 6.3. Completude (`services/write_off.py`)

```python
async def _completeness(
    counted: list[StockCountItem], required: set[uuid.UUID]
) -> tuple[Completeness, int]:
    """Complete: every CMV item counted, none of them excluded (decision 115, revised by 181)."""
    missing = len(required - {item.item_id for item in counted})  # excluded CMV items are missing too
    return (Completeness.COMPLETE if missing == 0 else Completeness.PARTIAL), missing
```

- Hoje um item excluído conta como faltante mesmo se deixou de ser contável; agora só conta se for CMV (fora do CMV, a falta não impede o corte do CMV). `plan(..., required: set[uuid.UUID])` recebe o conjunto; deixa de chamar `list_countable_item_ids` (o import sai se não sobrar uso).
- `missing_at_closing`: só os itens excluídos cujo `item_id` está em `required`.
- O plano lido nas pendências (`validation.py:88` e `:100`, sem trava) também recebe `required`, lido do mesmo jeito.

### 6.4. CMV por ciclo (`services/cmv.py`, `repository/report.py`)

```python
# repository/report.py
async def closing_item_ids(
    session: AsyncSession, *, company_id: uuid.UUID, closing_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, set[uuid.UUID]]:
    """{closing: the stock items it required}, measured or not (Stock-Count 29)."""


# services/cmv.py
def build_cycles(
    closings: Sequence[ClosingInfo],
    totals: Sequence[CycleLedgerTotal],
    kinds: Mapping[uuid.UUID, ItemKind],
    scope: Mapping[uuid.UUID, set[uuid.UUID]] | None = None,
) -> list[Cycle]:
    """... With `scope` ({closing: items}), the cycle k holds only the items its end closing required
    (decision 181, L5). Without it, every item (the old behavior, kept for the property tests)."""
```

- No laço do ciclo `k`, com `scope`, pula o `item_id` que não estiver em `scope.get(closings[k].execution_id, set())`.
- `_build` lê `closing_item_ids` para os fechamentos e passa como `scope`; `_changed_revisions` passa o mesmo `scope` à segunda chamada de `build_cycles`.
- `get_stock_items` em `_build` pode ser lido só para os insumos de algum escopo (menos leitura); o resultado não muda.
- Fechamentos gravados antes desta spec exigiram todos os contáveis: os ciclos que terminam neles continuam com o mesmo CMV (D3).

### 6.5. Testes existentes que a mudança toca

| Teste | Por quê | O que fazer |
|-------|---------|-------------|
| `test_closings_api.py`, `test_cmv_cycles_api.py`, `test_report_cycle.py`, `test_pendings_api.py` e os que usam `cycle_world.py` | O fechamento passa a depender da opção do grupo | Nada: os grupos dos testes nascem marcados (Inventory 50), então "insumos CMV" = "contáveis" e os totais esperados não mudam. Se algum falhar, investigar antes de ajustar |
| `test_cycles_properties.py` | `build_cycles` ganha parâmetro opcional | Nada quebra; o caso 25 acrescenta a propriedade com escopo |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O CMV de um ciclo soma os insumos que o **fechamento do fim** exigiu (`stock_count_closing_items`) | O fechamento define o ciclo; o conjunto fica gravado, então mudar a opção não reescreve ciclo fechado (L5). Confirmada pelo usuário em 2026-12-13 (Q3) |
| D2 | Os itens exigidos são os da contagem que são CMV **na validação**. Um grupo desmarcado durante a contagem ou a validação não quebra o fechamento: o insumo dele continua medido e baixado do estoque como os outros (183), só fica fora de `stock_count_closing_items`, da completude e do CMV | Confirmada pelo usuário em 2026-12-13 (Q4). É quando o fechamento é gravado; a composição congelada não muda (decisão 23) |
| D3 | Sem migração de dados: fechamentos antigos exigiram todos os contáveis e mantêm o CMV que já mostram | L5; ciclo fechado é histórico (ADR-003) |
| D4 | `covers_all*` são renomeadas para `covers_cmv*` | O nome antigo diria o contrário do que a função faz |
| D5 | Sem insumo CMV na empresa, nenhuma contagem é fechamento | Coerente com a L3: contagem completa sem grupo marcado é recusada |
| D6 | O relatório da contagem continua listando todo insumo contado; só o cartão do ciclo segue o CMV filtrado | 183: o insumo fora do CMV continua no estoque e na contagem |

## 8. Ajustes em outras specs e docs

Aplicados na escrita desta spec (2026-12-13), porque registram decisões já fechadas do acordo:
- [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md): nota de revisão no topo (§2.1 itens 1, 4 e 5 pela 181).
- [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md): Revisão 11, para as decisões 115, 136, 142, 145 e 150. A decisão 16 (grupos de contagem) não muda nesta série.

A aplicar ao concluir esta spec:
- [Stock-Count 29](./SPEC-29-CLOSING-CYCLES-STOCK-COUNT.md): revisão — cobertura e itens do fechamento pelos insumos CMV (§6.1, §6.2).
- [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md): revisão — CMV do ciclo pelo escopo do fechamento do fim (§6.4).
- [COMO-FUNCIONA](../../../docs/stock-count/COMO-FUNCIONA.md): seções de contagem completa, fechamento e CMV.

## 9. Critérios de aceite

- [ ] Contagem que cobre os insumos CMV fecha o ciclo, mesmo com insumos ativos fora do CMV sem contar; sem grupo marcado, nada fecha (casos 01 a 05).
- [ ] O fechamento grava só os insumos CMV; insumo CMV sem medição deixa o ciclo incompleto e a contagem tardia completa (145) (casos 06 a 10).
- [ ] Insumo fora do CMV contado num fechamento é baixado e aparece no relatório da contagem, mas não no CMV (casos 11 a 13).
- [ ] O CMV do ciclo soma só os insumos do fechamento do fim; desmarcar o grupo ou trocar o grupo do insumo não muda ciclo fechado (casos 15 a 22).
- [ ] Isolamento por empresa (casos 14 e 24).
- [ ] Suíte completa do backend verde (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

### `test_cmv_closing_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Grupo marcado "Secos" com Arroz e Feijão; Óleo ativo no grupo desmarcado "Óleos"; contagem `scope="all"` | Prévia `closing=true`; ao iniciar, `kind="closing"` |
| 02 | Contagem `scope="items"` com Arroz e Feijão | `kind="closing"` (Q1A mantida) |
| 03 | Contagem `scope="items"` só com Arroz | `kind="regular"` |
| 04 | Contagem `scope="items"` com Arroz, Feijão e Óleo | `kind="closing"` |
| 05 | Todos os grupos desmarcados; contagem `scope="items"` com todos os insumos | `kind="regular"`; prévia `closing=false` |
| 06 | Insumo inativo com saldo em grupo marcado, não medido no fechamento | Linha no fechamento sem medição; ciclo incompleto (145, 150) |
| 07 | Validar o caso 04 | `stock_count_closing_items` com Arroz e Feijão, sem Óleo; `completeness="complete"` |
| 08 | Fechamento com Feijão excluído | `completeness="partial"`, `missing_items=1`, `missing_at_closing=[Feijão]`; ciclo incompleto |
| 09 | Contagem tardia do Feijão no fechamento do caso 08 | Ciclo completo |
| 10 | Durante o fechamento, o admin desmarca o grupo do Feijão (Feijão excluído); validar | Feijão fora de `stock_count_closing_items` e de `missing_at_closing`; `complete` |
| 11 | Óleo contado no fechamento do caso 04 com diferença | Baixa do Óleo gravada no livro-razão (183) |
| 12 | Relatório da contagem do caso 11 | Óleo nos itens da contagem; cartão do ciclo sem o Óleo |
| 13 | Óleo excluído no fechamento do caso 04 | `missing_at_closing` sem o Óleo; `complete` se Arroz e Feijão foram contados |
| 10b | Feijão **contado**; o grupo dele é desmarcado antes de validar; validar | Validação `200`; baixa do Feijão gravada no livro-razão; Feijão fora de `stock_count_closing_items`; `complete`; o ciclo e o CMV não têm o Feijão |
| 14 | Grupo marcado da empresa B com Arroz da B | Não muda a classificação nem a completude da empresa A |

### `test_cmv_cycles_scope.py`

| # | Caso | Esperado |
|---|------|----------|
| 15 | Dois fechamentos com Arroz e Feijão em grupo marcado; Óleo com compra e consumo no ciclo | `GET /cmv`: total = CMV de Arroz + Feijão; `GET /cmv/cycles/{id}` sem o Óleo nos itens |
| 16 | Partes (`raw_counted`, perdas etc.) do caso 15 | Somam só Arroz e Feijão |
| 17 | Depois do segundo fechamento, o admin desmarca o grupo | `GET /cmv` igual ao caso 15 (L5) |
| 18 | Depois do segundo fechamento, o Feijão muda para um grupo desmarcado (edição do insumo) | Ciclo fechado igual; o próximo fechamento não exige o Feijão |
| 19 | Ciclo cujo fechamento do fim exigiu um insumo novo que o do início não exigiu | O insumo entra no ciclo, com abertura pelo livro-razão no corte do início |
| 20 | Ciclo cujo fechamento do início exigiu o Óleo e o do fim não | O Óleo fica fora do ciclo |
| 21 | Fechamentos gravados antes da opção (linhas com todos os contáveis, montadas como no `test_closings_migration.py`) | Ciclo com todos os insumos, como hoje (D3) |
| 22 | Revisão "changed_since_validation" de um insumo fora do escopo | Não aparece |
| 23 | Ciclo incompleto pelo Feijão do caso 08 | `incomplete[].missing_items=1` |
| 24 | Empresa B com ciclo fechado | Não entra no CMV da empresa A |

### `test_cycles_properties.py`

| # | Caso | Esperado |
|---|------|----------|
| 25 | Propriedade: com `scope` igual a todos os insumos dos totais, `build_cycles` dá o mesmo que sem `scope`; com `scope` menor, o total do ciclo é a soma do CMV dos itens do escopo | Verdadeiro para os exemplos gerados |
