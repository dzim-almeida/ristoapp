# Inventory 28 — Livro-razão da contagem: data do fato, gravar e estornar

> **Reescrita (2026-12-01)** para o [acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md). A versão anterior, de 2026-11-30, era do modelo da ADR-001 e nunca foi implementada.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 20 (tira o contrato de vendas do livro) |
| Bloqueia     | Inventory 29, Inventory 30, Stock-Count 15, 16 e 17, Transactions 20 |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 81 a 85, 87, 109, 111, 112, 114, 120, 121, 129 e 130; [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md) decisões 41, 52, 53 e 55 a 57 (mantidas); [ADR-002](../../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) |

> **Revisão 4 (2026-12-03) — migração:** `downgrade -1` da `7d20b5c9e6f1` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 3 (2026-12-01):** a marca de suíte verde da conclusão não valia: no commit da spec, dois testes de chaves exatas falhavam (`test_items_list.py` e `test_items_create.py`, corrigidos na Inventory 30). Confirmada no commit `8c1dfc2`: 2.501 passaram. A falha de `test_server_commands_trust_the_proxy_headers` era só da cópia do código usada na suíte.

> **Revisão 1 (2026-12-01) — implementação:** aprovada pelo usuário em 2026-12-01. O caso 50 são **duas** consultas fixas (marcadores e linhas), não uma. `lock_stock_items` usa `count_ledger.lock_items`. Testes provados por mutação (dez proteções removidas uma a uma). `downgrade -1` **não verificado** (falta a confirmação específica do usuário).

> **Revisão 2 (2026-12-01) — correção:** a nota "nenhum teste monta `ItemOut` à mão" estava errada: `test_items_list.py` e `test_items_create.py` comparam o conjunto exato de chaves e quebraram com `last_counted_at`; corrigidos junto da Inventory 30.

> **Revisão 5 (2026-12-04) — F18 da verificação ponta a ponta, aprovada pelo usuário:** o estorno de uma contagem conta **uma vez** no card "Estornos" (`reversals_count`), quantas linhas desfizer. O caso 54 passa a esperar `reversals_count` 1 depois do estorno.

---

## 1. Objetivo

Dar ao livro-razão o que a série precisa, sem que o `inventory` conheça a Contagem:

1. a **data do fato** em toda linha (130), que nasce aqui porque o livro não aceita alteração;
2. os **quatro tipos** novos e a origem `stock_count` (83);
3. uma função que **grava** a contagem validada, tudo ou nada: bruto, semi sem lote, pote de lote inteiro e etiquetas;
4. uma função que **estorna** a contagem inteira, com as etiquetas (129);
5. as leituras da validação e a data da **última contagem** do insumo.

Nada chama as funções de escrita ainda: são das Stock-Count 16 e 17.

## 2. Escopo

**Dentro do escopo**
- Coluna `effective_at`, tipos, origem, `CHECK`s, `portion_id` na alocação, `last_counted_at` e a migração.
- `post_stock_count`, `reverse_stock_count`, `lock_stock_items`, `get_lines_since`.
- O que os tipos novos mudam: rótulos do histórico do lote, recusa do estorno manual e card "Saídas".

**Fora do escopo**
- Data do recebimento na Entrada e a saída dela na API: Inventory 29.
- Registro da leitura, devolução e sobra, e quem grava `label_use` e `label_return`: Inventory 30. Aqui só nascem os tipos e os `CHECK`s.
- Conferência "saldo do lote = soma das etiquetas" em toda gravação (121): Inventory 30 (D8).
- Leituras do relatório e do CMV (somas por tipo e por data do fato): Stock-Count 18 e 23, que listam o arquivo do `inventory` (D9).
- Marco, pendências, tolerância e atestado: Stock-Count 15 e 16. Senha do estorno: Stock-Count 17. Telas: Transactions 20 e Inventory 32.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | §6.1 |
| `backend/alembic/versions/<rev>_inventory_add_stock_count_ledger.py` | criar | A partir da migração da Sales 20 (§6.2) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `count_lines_of`, `later_count_items`, `lines_after`, `set_last_counted`, `portions_by_ids`; `_CARD_TYPES` (§6.3) |
| `backend/src/modules/inventory/services/ledger.py` | alterar | `effective_at` (§6.4) |
| `backend/src/modules/inventory/services/count_ledger.py` | criar | Gravar e estornar (§6.5 e §6.6) |
| `backend/src/modules/inventory/services/count_reads.py` | alterar | `lock_stock_items` e `get_lines_since` (§6.7); o topo deixa de dizer "no lock" |
| `backend/src/modules/inventory/services/lots.py` | alterar | `write_parts` aceita `portion_id` (§6.5) |
| `backend/src/modules/inventory/services/production_ledger.py` | alterar | `effective_at=now` nas linhas da OP (D3) |
| `backend/src/modules/inventory/services/movements.py` | alterar | Estorno copia a data; recusa da origem; card (§6.8) |
| `backend/src/modules/inventory/services/items.py` | alterar | Estorno da troca de unidade copia a data; `last_counted_at` nas saídas |
| `backend/src/modules/inventory/services/labels.py` | alterar | Quatro rótulos (§6.8) |
| `backend/src/modules/inventory/errors.py` | alterar | `count_movement_not_reversible` |
| `backend/src/modules/inventory/schemas/items.py` | alterar | `last_counted_at` em `ItemOut` e `ItemListOut` |
| `backend/src/modules/inventory/public.py` | alterar | §6.10 |
| `backend/src/modules/inventory/README.md` | alterar | `count_ledger.py` |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` |
| `backend/tests/modules/inventory/` | criar | `test_effective_at.py`, `test_count_ledger_checks.py`, `test_count_ledger_public.py`, `test_count_ledger_reversal.py`, `test_count_ledger_concurrency.py`, `test_count_validation_reads.py`, `test_count_origin_api.py` |
| `backend/tests/modules/inventory/conftest.py` | alterar | Fixtures de lote com etiquetas, se a existente não bastar |
| `.agent/rules/backend-architecture.md` | alterar | §8 |

Conferido no código (2026-12-01):
- **Dez** pontos chamam `ledger.append`; depois da Sales 20 sobram oito (`items` ×2, `lots`, `movements` ×2, `production_ledger` ×2, `separations`). Dois são estornos (`movements.reverse_movement` e `items.change_base_unit`).
- O gatilho `stock_movements_no_update` recusa `UPDATE`. A `04a352bde6ae` já fez um preenchimento desligando só esse gatilho dentro da transação da migração: é o modelo.
- `created_at` é o `now()` do banco (início da transação) e `produced_at`/`closed_at` da OP é o relógio do Python, que vem **depois**. Um `CHECK effective_at <= created_at` recusaria linhas certas (D2).
- `write_parts` soma as partes do mesmo lote numa alocação só: por isso uma linha por etiqueta (D4).
- `labels._LABELS[MovementType(...)]` levanta `KeyError` com tipo sem rótulo.
- `reverse_movement` manda qualquer origem que não seja `sales` para a mensagem de OP: a linha de contagem receberia a mensagem errada.
- `replay_average` devolve `None` quando o saldo refeito é zero. O fato F27 ("o custo médio fica na última linha, mesmo com saldo zero") **não vale depois de um estorno** assim (D6).
- `get_item(for_update=True)` usa `populate_existing` (aprendizado `for-update-returns-stale-identity-map`); `get_lot(for_update=True)` e `portions_for_update` também.
- Nenhum teste monta `ItemOut` ou `ItemListOut` à mão. `add_movement` do `conftest` insere sem `ledger.append`: a coluna precisa de `server_default`.
- O zod de Movimentações recusa tipo desconhecido. Nenhuma linha nova é gravada antes da Stock-Count 16, e a Transactions 20 vem no mesmo PR.

## 4. Contrato da API

Nenhuma rota nova.

| Rota | Mudança |
|------|---------|
| `GET /items`, `GET /items/{id}` e as do dispositivo com o mesmo schema | Campo novo `last_counted_at: datetime \| null` |
| `GET /movements` | `movement_type` pode ser `count_consumption`, `count_surplus`, `label_use` ou `label_return`; `origin` pode ser `stock_count`; os filtros aceitam os valores novos |
| `GET /movements/summary` | `production_use_value` soma `count_consumption` e `label_use` e desconta `count_surplus` e `label_return` (D7) |
| `POST /movements/{id}/reversal` | Linha de contagem → `409 COUNT_MOVEMENT_NOT_REVERSIBLE` |

O frontend (Transactions 20 e Inventory 32) ajusta os enums de tipo e origem e o campo `last_counted_at`. Campo opcional novo na saída não quebra o zod atual.

## 5. DTOs (`dataclass(frozen=True, slots=True)`)

| DTO | Campos |
|-----|--------|
| `CountLotLine` | `lot_id`; `quantity` (base, com sinal): peso − saldo do lote no marco (120) |
| `CountLine` | `item_id`; `measured_at: datetime` (o marco do insumo); `quantity: Decimal = 0` (base, com sinal: bruto, ou "Sem lote" do semi); `lots: tuple[CountLotLine, ...] = ()`; `missing_portions: tuple[UUID, ...] = ()` (111); `found_portions: tuple[UUID, ...] = ()` (112) |
| `PostedCountLine` | `movement_id`; `item_id`; `lot_id \| None`; `portion_id \| None`; `quantity`; `total_value` (2 casas, sinal da quantidade); `unit_cost` (8 casas); `balance_after` |
| `CountPosting` | `lines: list[PostedCountLine]`, em ordem de gravação; `consumption_value` e `surplus_value`, positivos |
| `ReversedCountLine` | `movement_id`; `reversal_of_id`; `item_id`; `lot_id`; `portion_id`; `quantity`; `total_value`; `average_cost_after` |
| `CountReversal` | `lines: list[ReversedCountLine]` |
| `LedgerLineInfo` | `movement_id`; `item_id`; `entry_number`; `movement_type: MovementType`; `origin: StockOrigin \| None`; `reference_id`; `reference_code`; `reversal_of_id`; `reversed: bool`; `quantity` (base, com sinal); `actor_name`; `reason`; `effective_at`; `created_at` |

Exceções, todas de `InventoryContractError`:

| Exceção | Campos | Quando |
|---------|--------|--------|
| `CountBalanceNegativeError` | `shortages: list[StockShortage]` | Gravar deixaria negativo o insumo, o "Sem lote" ou um lote |
| `CountSurplusWithoutCostError` | `item_ids` | Sobra em insumo sem custo médio (87) |
| `CountLabelStateError` | `portion_ids` | Etiqueta que faltou não está em estoque, ou etiqueta achada não está usada |
| `CountReversalConflictError` | — | Já estornada, inclusive em corrida |
| `CountSupersededError` | `item_ids` | Outra contagem posterior, não estornada, gravou para o insumo (57) |
| `CountReversalBalanceError` | `item_ids`; `lot_ids` | Desfazer uma sobra deixaria o insumo ou o lote negativo (57, 129) |
| `CountReversalLabelError` | `portion_ids` | Etiqueta devolvida pela contagem já foi lida de novo, descartada ou trocada (129) |

`MovementType` passa a ser exportado pelo `public.py` (enum, não model).

## 6. Especificação técnica

### 6.1. `database/model.py`

```python
class StockOrigin(StrEnum):
    ...
    STOCK_COUNT = "stock_count"  # validated counts (count decision 83)


class MovementType(StrEnum):
    ...
    COUNT_CONSUMPTION = "count_consumption"  # what a validated count takes out; always negative
    COUNT_SURPLUS = "count_surplus"          # what a validated count puts back; always positive
    LABEL_USE = "label_use"                  # a label read; always negative (Inventory 30)
    LABEL_RETURN = "label_return"            # a label or a leftover put back; always positive
```

`stock_movements.effective_at: DateTime(timezone=True)`, `NOT NULL`, `server_default=func.now()`. Índice `ix_stock_movements_company_effective (company_id, effective_at)`.

| `CHECK` em `stock_movements` | Regra |
|------|-------|
| `count_types_have_count_origin` | `movement_type NOT IN ('count_consumption', 'count_surplus') OR (origin IS NOT NULL AND origin = 'stock_count')` |
| `count_origin_types` | `origin IS DISTINCT FROM 'stock_count' OR movement_type IN ('count_consumption', 'count_surplus', 'reversal')` |
| `count_line_signs` | `(movement_type <> 'count_consumption' OR quantity < 0) AND (movement_type <> 'count_surplus' OR quantity > 0)` |
| `label_line_signs` | `(movement_type <> 'label_use' OR quantity < 0) AND (movement_type <> 'label_return' OR quantity > 0)` |

- `stock_lot_allocations.portion_id`: FK para `stock_lot_portions`, `ondelete="CASCADE"`, nula; índice parcial `ix_stock_lot_allocations_portion` onde não é nula. `CHECK portion_with_lot`: `portion_id IS NULL OR lot_id IS NOT NULL`.
- `inventory_items.last_counted_at: DateTime(timezone=True) | None`.

Reservas e lotes continuam só com `production` (`_RESERVATION_ORIGINS`).

### 6.2. Migração

1. `effective_at` nula; desliga `stock_movements_no_update`; `effective_at = created_at` em tudo e, nos `reversal`, o `created_at` da linha estornada; religa; `NOT NULL` e `server_default now()`; índice.
2. Recria `movement_type_valid` e `origin_valid`; cria os quatro `CHECK`s.
3. `portion_id` com FK, índice e `CHECK`; `last_counted_at`.

`downgrade`: recusa (bloco `DO $$`) com linha dos tipos ou da origem novos; depois desfaz na ordem inversa. A migração antiga não é editada.

### 6.3. `database/repository.py`

| Função | O que faz |
|--------|-----------|
| `count_lines_of(company_id, reference_id)` | Linhas `count_*` da contagem com a alocação (lote e etiqueta), por `entry_number` |
| `later_count_items(company_id, after: dict[item_id, entry_number], exclude_reference_id)` | Insumos com linha `count_*` de outra referência, posterior e não estornada; uma consulta |
| `lines_after(company_id, markers: dict[item_id, entry_number])` | Linhas com `entry_number` maior que o marcador, em ordem, com "já estornada"; uma consulta |
| `set_last_counted(company_id, values)` | `UPDATE` que mantém `updated_at = inventory_items.updated_at` |
| `portions_by_ids(company_id, portion_ids)` | Etiquetas com o lote, para achar o lote de cada uma |

`_CARD_TYPES` ganha os quatro tipos.

### 6.4. `services/ledger.py`

```python
async def append(
    session, ctx, movement, *, device_id: uuid.UUID | None = None, effective_at: datetime | None = None
) -> StockMovement:
    """... effective_at: when the fact happened (count decision 130); None = now. It never changes
    the ledger order, the balance nor the average cost."""
```

`effective_at` sem fuso ou no futuro → `InventoryContractError`. Regra única do estorno: **a linha `reversal` leva o `effective_at` da linha estornada**. Vale para a contagem (o corte), a Entrada e a troca de unidade base.

### 6.5. `post_stock_count` (`services/count_ledger.py`)

```python
async def post_stock_count(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    lines: Sequence[CountLine],
    *,
    reason: str,
    cut_at: datetime,
) -> CountPosting:
    """Writes a validated count, all or nothing (count decisions 81, 82, 87, 109, 111, 112 and 120).
    Every line belongs to the cut (decision 130). Never commits."""
```

1. **Pedido:** `InventoryContractError` se a origem não é `stock_count`, o código ou o motivo estão fora do limite, não há linhas, um insumo, lote ou etiqueta se repete, `cut_at` ou `measured_at` está no futuro, ou a referência já tem linha `count_*`.
2. **Trava** os insumos em ordem de id (`lock_stock_items`), depois os lotes citados em ordem de id, depois as etiquetas (`portions_for_update`). Insumo, lote ou etiqueta de outra empresa, ou lote/etiqueta de outro insumo: `InventoryContractError`. Insumo **inativo** é aceito.
3. **Por tipo:** bruto só tem `quantity`. No semi, `quantity` é o "Sem lote"; `lots` aceita só lote inteiro; `missing_portions` e `found_portions`, só lote porcionado. Fora disso: `InventoryContractError`.
4. **Exatidão:** `is_exact_in_base(abs(q), base)` para cada quantidade; senão `InventoryContractError`.
5. **Etiquetas:** a que faltou precisa estar `stored` ou `label_pending`; a achada, `used`. Senão `CountLabelStateError` com todas as erradas.
6. **Saldos, antes de gravar:** insumo, "Sem lote" e cada lote, já somando as linhas do próprio pedido; negativo → `CountBalanceNegativeError` com todos. Alguma entrada e custo médio nulo → `CountSurplusWithoutCostError`.
7. **Grava uma linha por parte** (D4), nesta ordem por insumo: `quantity`, `lots`, `missing_portions`, `found_portions`. Quantidade zero não grava. Tipo pelo sinal; `unit_cost = average_cost_after =` custo médio do momento; `total_value = round_half_up(q × custo, 2)`; `input_quantity` na unidade de exibição; origem e referência; `effective_at = cut_at`. No semi, `write_parts` com o lote ("Sem lote" = nulo) e o `portion_id` da etiqueta.
8. **Etiquetas depois de gravar:** a que faltou vira `used`; a achada, `stored`. No lote inteiro, saldo zero deixa a etiqueta `used`; saldo maior que zero com a etiqueta `used` a devolve a `stored`. `replaced` e `label_pending` não mudam.
9. **`last_counted_at = measured_at`** de cada linha recebida, inclusive sem diferença, se mais recente que o atual.
10. Log `inventory_stock_count_posted` (empresa, ator, referência, quantidade de linhas e de sobras), sem valores.

### 6.6. `reverse_stock_count`

```python
async def reverse_stock_count(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    *,
    reason: str,
    previous_counted_at: Mapping[uuid.UUID, datetime | None],
) -> CountReversal:
    """Reverses every line of a count and its labels, as a whole or not at all (write-off decisions
    56 and 57; count decision 129). Never commits."""
```

1. Valida origem, código e motivo. Contagem **sem linhas** é válida: só volta o `last_counted_at`.
2. Trava insumos (das linhas e de `previous_counted_at`), lotes e etiquetas, na ordem da §6.5.
3. **Depois da trava, nada gravado se:** linha já estornada → `CountReversalConflictError`; contagem posterior → `CountSupersededError`; etiqueta que a contagem devolveu não está `stored`, ou etiqueta que ela baixou não está `used` → `CountReversalLabelError`; insumo, "Sem lote" ou lote ficaria negativo → `CountReversalBalanceError`.
4. Por linha, um `reversal`: mesmo lote e mesma etiqueta, origem, referência, custo e `effective_at` da original; `average_cost_after = replay_average(history, skip=linhas da contagem no insumo)`. Se o saldo refeito é zero, **mantém o custo médio atual** (D6). Corrida perdida no `uq_stock_movements_reversal_of_id` vira `CountReversalConflictError`, com `begin_nested`.
5. Etiqueta que a contagem baixou volta a `stored`; a que ela devolveu, a `used`; lote inteiro pela regra do item 8 da §6.5.
6. `set_last_counted(previous_counted_at)`. Quem chama calcula a contagem anterior não estornada.
7. Log `inventory_stock_count_reversed`, sem valores.

### 6.7. Leituras (`services/count_reads.py`)

```python
async def lock_stock_items(session, ctx: SecurityContext, item_ids: Collection[uuid.UUID]) -> None:
    """Locks the items one at a time in id order, as every writer does. Unknown ids raise
    InventoryContractError. The caller reads the markers again after this (write-off decision 52)."""

async def get_lines_since(
    session, ctx: TenantContext, markers: Mapping[uuid.UUID, int]
) -> dict[uuid.UUID, list[LedgerLineInfo]]:
    """Ledger lines of each item written after its marker, in ledger order, with the date of the fact:
    the reference of decision 109 needs both. Items of the company without new lines map to [];
    ids of other companies are absent."""
```

### 6.8. Movimentações e histórico do lote

- Rótulos (`labels._LABELS`): `COUNT_CONSUMPTION` "Saída sem leitura", `COUNT_SURPLUS` "Devolução pela contagem", `LABEL_USE` "Leitura de etiqueta", `LABEL_RETURN` "Devolução". O mapa só serve ao histórico do lote, que é sempre de semi-preparado.
- `reverse_movement`: antes da recusa genérica, `origin == STOCK_COUNT` → `count_movement_not_reversible()` (`409 COUNT_MOVEMENT_NOT_REVERSIBLE`, "Lançamentos de contagem só podem ser estornados pela contagem inteira, na tela de Contagens."). `label_use` e `label_return` caem no `MOVEMENT_NOT_REVERSIBLE` existente.
- `get_summary`: `production_use_value` ganha `card(COUNT_CONSUMPTION, -1) + card(COUNT_SURPLUS, -1) + card(LABEL_USE, -1) + card(LABEL_RETURN, -1)`. As positivas no livro descontam.

### 6.9. `last_counted_at`

Ao fim de `ItemListOut` e antes de `created_at` em `ItemOut`, de `item.last_counted_at`. É data: todos os papéis recebem aqui; as leituras do cozinheiro mudam na Inventory 33.

### 6.10. `public.py`

Comentário "Ledger of validated counts (Inventory 28): the stock count module is the only writer". Nomes: os sete DTOs e as sete exceções da §5, `MovementType`, `post_stock_count`, `reverse_stock_count`, `lock_stock_items` e `get_lines_since`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A função recebe as diferenças prontas, não o físico | A referência (109) é da Contagem |
| D2 | "Nunca no futuro" é conferido em `ledger.append`, sem `CHECK` | `created_at` é o início da transação e vem antes do relógio do Python: o `CHECK` recusaria uma OP concluída no mesmo segundo |
| D3 | As linhas da OP usam o mesmo instante do fechamento | `closed_at`, lote e livro ficam do mesmo lado do corte (119) |
| D4 | Uma linha por parte: insumo, pote ou etiqueta | O estorno e a "devolvida e não encontrada" (128) precisam saber qual etiqueta saiu; a alocação guarda o `portion_id` |
| D5 | `CountSupersededError` sai do livro; contagem posterior só com zeros não impede | O livro sabe quem gravou |
| D6 | No estorno, com saldo refeito zero, o custo médio atual fica | Sem isso a decisão 84 perderia o último custo conhecido e a OP seguinte marcaria "custo incompleto" à toa |
| D7 | Contagem e etiqueta entram no card "Saídas", líquidas | Mesma regra que pôs o consumo por venda ali (Transactions 16 D1) |
| D8 | A conferência da 121 entra na Inventory 30 | Até a Inventory 29 e a 31, a Saída manual e a separação ainda mexem no lote sem tocar na etiqueta; ligada aqui, bloquearia fluxos de hoje. Na entrega da série vale em toda gravação, inclusive nas desta spec |
| D9 | Somas do CMV ficam nas Stock-Count 18 e 23 | Elas fixam janela, dia e agrupamento; aqui seria adivinhar |
| D10 | `last_counted_at` é a hora do marco do insumo, não a do corte nem a da validação | "Contado há X dias" e a recusa da devolução (124) falam de quando se mediu |
| D11 | Sem `device_id` | Validar contagem não existe no aparelho |

## 8. Ajustes em outras specs e regras

- `rules/backend-architecture.md` §4: linha "Livro-razão da contagem, para o `stock_count` (Inventory 28)". §5 ou §6: "toda linha do livro tem data do fato, passada a `ledger.append`".
- Transactions 04 e 16 (concluídas): notas sobre a recusa nova e o card.
- **Para a Inventory 30:** a etiqueta que gerou sobra precisa ficar `replaced`, não `used`, para não voltar inteira pela contagem (112).
- Testes existentes que mudam: `test_architecture.py`.

## 9. Critérios de aceite

- [x] Toda linha nova tem `effective_at`; as antigas, o `created_at`; estorno, o da linha estornada.
- [x] Ordem, saldo e custo médio não mudam com uma data no passado.
- [x] `post_stock_count` grava tudo ou nada, não muda o custo médio e nunca deixa insumo, lote ou "Sem lote" negativo.
- [x] Depois de gravar e de estornar, em lote porcionado o saldo é a soma das etiquetas `stored` e `label_pending`.
- [x] `reverse_stock_count` devolve saldo, custo médio e etiquetas; cada recusa da §5 ocorre sem nada gravado.
- [x] `upgrade head` e `alembic check` limpos no banco de testes; `downgrade -1` não verificado.
- [x] `test_architecture`, suíte completa do backend (`TEST_DB=local uv run pytest`) e `check_harness.py` verdes.

## 10. Casos de teste

**`test_effective_at.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Entrada, Saída, Perda, saldo inicial e descarte | `effective_at` perto de agora, com fuso |
| 02 | Conclusão de OP | Saídas e Entrada com o `produced_at` do lote |
| 03 | Estorno de Entrada; troca de unidade base | Data da linha estornada |
| 04 | `append` com data passada entre duas compras | Ordem, `balance_after` e média iguais aos de sem a data |
| 05 | `append` com data futura; sem fuso | `InventoryContractError` |
| 06 | Inserir direto sem a coluna; com nulo | `now()`; `IntegrityError` |

**`test_count_ledger_checks.py`**

| # | Caso | Esperado |
|---|------|----------|
| 07 | `count_consumption` sem origem, com `sales` e com `production` | `IntegrityError` |
| 08 | Origem `stock_count` com `stock_adjustment` e com `purchase` | `IntegrityError` |
| 09 | Sinal trocado em cada um dos quatro tipos | `IntegrityError` |
| 10 | Linha válida de cada tipo e o `reversal` da contagem | Aceitas |
| 11 | Reserva com origem `stock_count` | `InventoryContractError` |
| 12 | Alocação com etiqueta e sem lote | `IntegrityError` |

**`test_count_ledger_public.py`**

| # | Caso | Esperado |
|---|------|----------|
| 13 | Bruto: 10 kg a R$ 20,00/kg, −3 kg | `count_consumption` de −3000 g, R$ −60,00; saldo 7 kg; média igual; data = corte |
| 14 | Bruto: +0,5 kg | `count_surplus` de R$ 10,00; média igual |
| 15 | Sem diferença | Nenhuma linha; `last_counted_at` = `measured_at`; `updated_at` igual |
| 16 | Três insumos, um sem saldo | `CountBalanceNegativeError` só com ele; nada gravado |
| 17 | Sobra sem custo médio | `CountSurplusWithoutCostError`; nada gravado |
| 18 | Semi sem lote: −0,2 kg; maior que o "Sem lote" com lotes cheios | Linha sem lote; `CountBalanceNegativeError` |
| 19 | **C15:** pote de 5 kg a R$ 12,80/kg com 1 kg lido; marco 4 kg, pesado 3,5 kg | Linha −500 g, R$ −6,40; lote e saldo 3,5 kg; etiqueta `stored` |
| 20 | Pote pesado zero | Saldo do lote 0; etiqueta `used` |
| 21 | Pote com saldo zero, pesado 1 kg | `count_surplus`; etiqueta volta a `stored` |
| 22 | Duas etiquetas que faltaram em lotes diferentes | Uma linha por etiqueta, com `portion_id`; `used`; saldo do lote = soma das etiquetas |
| 23 | **C16:** porção usada achada | `count_surplus` com a quantidade da etiqueta; `stored` |
| 24 | Faltou uma já `used`; achada uma `stored`; uma `replaced` | `CountLabelStateError` com as três; nada gravado |
| 25 | Etiqueta `label_pending` que faltou | Aceita |
| 26 | `lots` com lote porcionado; `missing_portions` com lote inteiro; bruto com `lots`; lote de outro insumo | `InventoryContractError` em cada um |
| 27 | Insumo, lote e etiqueta repetidos; sem linhas; 0,5 g; origem errada; corte futuro | `InventoryContractError` em cada um |
| 28 | Mesma referência duas vezes | `InventoryContractError` |
| 29 | Insumo inativo; de revenda | Gravam |
| 30 | Insumo, lote e etiqueta de outra empresa | `InventoryContractError`; nada gravado |
| 31 | `measured_at` mais antigo que o atual | `last_counted_at` não volta |
| 32 | **C29:** corte em 31/10, gravação em 01/11 | Soma por `effective_at` de outubro contém as linhas; por `created_at`, não |

**`test_count_ledger_reversal.py`**

| # | Caso | Esperado |
|---|------|----------|
| 33 | Consumo e sobra de bruto | Um `reversal` por linha; saldo e média de antes; data = corte |
| 34 | Compra entre a contagem e o estorno | Média igual à de nunca ter havido contagem |
| 35 | Estorno que zera o saldo | Custo médio conhecido fica na última linha (D6) |
| 36 | **C24:** contagem que baixou uma etiqueta e devolveu outra | Etiquetas voltam; saldo 4,5 kg = soma das etiquetas, antes e depois |
| 37 | **C25:** a devolvida já foi lida de novo | `CountReversalLabelError` com ela; nada gravado |
| 38 | A devolvida saiu no descarte do lote | `CountReversalLabelError` |
| 39 | Pote: leitura comum de 0,5 kg depois da contagem | Estorno passa; só a diferença volta (129) |
| 40 | Sobra de pote já consumida | `CountReversalBalanceError` com o lote |
| 41 | Estornar duas vezes | `CountReversalConflictError` |
| 42 | Contagem posterior gravou; depois é estornada | `CountSupersededError`; em seguida passa |
| 43 | Contagem só de zeros | Sem linhas; `last_counted_at` volta ao anterior |
| 44 | Referência de outra empresa | Não lê nem estorna as linhas da A |

**`test_count_ledger_concurrency.py`**

| # | Caso | Esperado |
|---|------|----------|
| 45 | Duas gravações dos mesmos insumos em ordem inversa | Sem deadlock; uma recebe `CountBalanceNegativeError` ou as duas passam |
| 46 | Dois estornos da mesma contagem | Um passa; o outro, `CountReversalConflictError` |
| 47 | Descarte do lote concorrente com a etiqueta que faltou | Saldo nunca negativo; etiqueta sai uma vez |

**`test_count_validation_reads.py`**

| # | Caso | Esperado |
|---|------|----------|
| 48 | Compra, linha de OP e estorno depois do marco | As três em ordem, com tipo, origem, `reversal_of_id`, `reversed` e `effective_at` |
| 49 | Sem linha nova; marcador 0; id de outra empresa | `[]`; todas; ausente |
| 50 | Dez insumos | Duas consultas fixas |
| 51 | `lock_stock_items` com id desconhecido; fora de ordem | `InventoryContractError`; trava em ordem de id (`before_cursor_execute`) |

**`test_count_origin_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 52 | `GET /movements` com os tipos novos e filtros | Linhas com referência e `is_reversible` falso |
| 53 | Estorno manual de linha de contagem, senha certa | `409 COUNT_MOVEMENT_NOT_REVERSIBLE` |
| 54 | Consumo de R$ 60,00 e sobra de R$ 10,00 no resumo | `production_use_value` R$ 50,00; depois do estorno, R$ 0,00 |
| 55 | Histórico do lote com os quatro tipos | Rótulos da §6.8 |
| 56 | `last_counted_at` na lista e no detalhe | Nulo antes da primeira contagem; depois, a hora do marco |
