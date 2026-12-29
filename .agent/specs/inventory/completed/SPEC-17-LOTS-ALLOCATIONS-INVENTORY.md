# Inventory 17 — Lotes, porções e alocações

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 16 |
| Bloqueia     | Inventory 18, Production 07, Inventory 19, Inventory 20 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 43 a 51, 54, 58, 66, 69, 70, 71, 81; anexo A (medição); [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 3; frames `533-2` e `535-2` ([`figma/LINKS.md`](../../../docs/production/figma/LINKS.md)) |

> **Revisão 6 (2026-12-07) — [Production 22](../../production/completed/SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md):** a validade do lote é só pelo modo de conservação (`produced_at + shelf_life_hours`; decisão 156): `create_lot` perde o parâmetro `consumed` e nenhum lote novo é limitado por outro nem nasce com "origem não informada". As colunas `limited_by_lot_id`, `origin_unlotted` e `origin_corrected` ficam para os lotes antigos.

> **Revisão 5 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 33](./SPEC-33-COOK-READS-MOVEMENTS-INVENTORY.md) dá ao cozinheiro um schema de lote sem saldo.

> **Revisão 4 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 31](./SPEC-31-PRODUCTION-OUTPUT-INVENTORY.md) cria `post_production_output`, que substitui `post_production_completion` na Production 20; `origin_unlotted` passa a querer dizer "origem não informada".

---

> **Revisão 1 (2026-11-05) — implementação:** (1) **Contrato para a produção (decisão 93 C):** o `public.py` exporta também `LotInfo`, `LotRef`, `ReferenceAllocation`, `get_lots(lot_ids)` e `get_reference_allocations(reference_ids)`, e os schemas `LotStatus`, `LotModeOut` e `LotRefOut`, para a Production 07 montar o lote e os lotes consumidos sem mexer no `inventory`. (2) **Soma dos lotes ≤ saldo do insumo (decisão 93 B):** conferida no serviço a cada alocação (`InventoryContractError`) e por `assert_lot_invariants`, sem gatilho. (3) `stock_movements.lot_id` e `stock_lot_portions.parent_id` ficam com a FK padrão (`NO ACTION`, conferida no fim do comando) em vez de `RESTRICT`: a exclusão do insumo remove lançamentos, lotes e porções no mesmo comando; com `RESTRICT` a cascata falha conforme a ordem. (4) A Saída da OP de semi-preparado conta como disponível o saldo sem o vencido (`InsufficientStockError` com esse disponível). (5) `InventoryContractError` passou para `services/contract.py` (reexportado por `semi_prepared.py` e pelo `public.py`), para `lots.py` não formar ciclo de import. (6) As alocações de um lançamento empatam em `created_at` dentro da transação: a ordem de leitura não é a de gravação, e os testes comparam as alocações ordenadas. (7) "Sobra" de outra porção: "Sobra da Porção 2", "Sobra do Restante", "Sobra do Lote inteiro". **Testes que mudaram (o §3 dizia nenhum):** `test_item_models.py` (`TRUNCATE stock_movements CASCADE`: a FK das alocações barraria o `TRUNCATE` antes do gatilho) e `test_items_create.py` (o `ItemOut` comparado inteiro ganha `unlotted_quantity` e `expired_quantity`). Fora da lista: fixtures `make_lot` e `add_unlotted` e `assert_lot_invariants` no `conftest.py`. **Anexo A:** os índices criados são os da decisão 50 e as consultas (`lots_with_balance`, `lot_figures_by_item`, `list_lots`, `allocations_of_movements`) usam as colunas e filtros deles; o plano com volume real não foi medido de novo nesta sessão.

> **Revisão 2 (2026-11-05) — Inventory 18:** a alocação das movimentações manuais tira só do guardado de cada lote e do "Sem lote" guardado; as linhas da OP com `use_separated` tiram do separado (Saída) ou do separado primeiro (perda). O descarte lança guardado e separado juntos, fecha as separações como `lost` e marca as porções restantes como Usadas. `LotListOut.separated_quantity`, `LotOut.stored_quantity` e `ItemOut.separated_quantity`; `LotAllocationInfo.portions_label` (entradas do separado).

> **Revisão 3 (2026-11-05) — concorrência provada:** o caso 41 falha com as travas desligadas (o mesmo saldo do lote sai duas vezes) e passa com elas; a trava do insumo é a proteção, a dos lotes sozinha não basta. Testes de corrida novos em `test_lots_races.py` (dois descartes; separação × Saída com lote; duas devoluções; duas perdas por validade), cada um provado sem as travas. Acharam um bug: `get_lot`, `lots_with_balance`, `active_separations`, `portions_for_update` e `get_conservation_mode` com trava devolviam o objeto já carregado na sessão, com valores de antes da espera; passaram a usar `populate_existing` (aprendizado `_shared/learn/2026-11-05-for-update-returns-stale-identity-map.md`).

## 1. Objetivo

Dar ao insumo semi-preparado **lotes com saldo próprio e validade**, e ao livro-razão o registro de **quais lotes cada lançamento tocou**:

1. a Entrada de produção cria um lote com o código da OP, a validade calculada e as porções (decisões 43, 46 e 54);
2. toda saída do semi-preparado tira dos lotes numa ordem fixa (decisão 66), sem pedir o lote;
3. o "Sem lote" é sempre o saldo do insumo menos a soma dos lotes (decisão 45);
4. o vencido não sai por Saída, não conta no saldo livre e pode ser descartado (decisões 69 e 70);
5. o estorno devolve aos mesmos lotes (decisão 71);
6. lista, cards, detalhe e busca por código dos lotes, para as telas.

## 2. Escopo

**Dentro:** tabelas `stock_lots`, `stock_lot_portions` e `stock_lot_allocations`, e a FK de `stock_movements.lot_id`; alocação em todo lançamento de semi-preparado (Saída, Perda, Ajuste manual e da OP, Entrada de produção, saldo inicial, estorno); ordem automática da decisão 66 e a recusa `EXPIRED_STOCK_ONLY`; saldo livre sem o vencido (decisão 70) em `get_free_stock`, na Saída manual e no `ItemOut`; `post_production_completion` cria o lote (validade pelo menor prazo, marca "Origem sem lote") e devolve os dados dele; rotas `GET /lots`, `/lots/summary`, `/lots/by-code`, `/lots/{lot_id}` e `POST /lots/{lot_id}/discard`.

**Fora:** separado e guardado, devolução, perda por validade do separado (Inventory 18; aqui todo o saldo do lote é "guardado"); lote informado na Saída e no Ajuste positivo (Transactions 13); regras da OP (prazos copiados, separado obrigatório, porcionamento validado: Production 07); etiquetas, impressões e histórico do lote (Inventory 19); telas (Production 08 e Inventory 20).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/inventory/database/model.py` | alterar | `LotPortionKind`, `PortionStatus`, `StockLot`, `StockLotPortion`, `StockLotAllocation`; FK em `StockMovement.lot_id` (§6.1) |
| `alembic/versions/<rev>_inventory_create_lots_and_allocations.py` | criar | Tabelas, índices da decisão 50, gatilhos e FK (§6.2) |
| `src/modules/inventory/constants.py` | alterar | `EXPIRING_SOON_HOURS = 24`, `LOT_SEARCH_MAX_LENGTH = 120` |
| `.../database/repository.py` | alterar | Consultas da §6.3 |
| `.../services/lots.py` | criar | Situação, alocação, criação do lote, leitura e descarte (§6.4 a §6.8) |
| `.../services/movements.py` | alterar | `create_movement` e `reverse_movement` alocam; Saída confere o livre sem vencido (§6.5, §6.7) |
| `.../services/items.py` | alterar | `add_initial_balance` aloca no "Sem lote"; `build_item_out` com os campos novos (§5) |
| `.../services/reservations.py` | alterar | `get_free_stock` e `reserve_stock` descontam o vencido (decisão 70) |
| `.../services/production_ledger.py` | alterar | Linhas da OP alocam; `post_production_completion` recebe `LotRequest` e cria o lote (§6.6) |
| `.../schemas/lots.py` | criar | Schemas da §5 |
| `.../schemas/items.py` | alterar | `ItemOut` com `unlotted_quantity` e `expired_quantity` |
| `.../routers/lots.py` | criar | Rotas da §4 |
| `.../errors.py` | alterar | Fábricas da §4.3 |
| `.../public.py` | alterar | `LotRequest`, `PortioningKind`, `CreatedLot`, `LotAllocationInfo`; `ProductionPosting.lot` (§6.6) |
| `.../services/conservation_modes.py` | alterar | Excluir modo usado por lote → `CONSERVATION_MODE_IN_USE` (Inventory 16 §6.5) |
| `src/main.py` | alterar | `include_router` do router de lotes |
| `tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` |
| `tests/modules/inventory/conftest.py` | alterar | `make_lot` (lote com porções e Entrada alocada) e `assert_lot_invariants` |
| `tests/modules/inventory/test_lots_allocation.py` | criar | Casos 01 a 18 |
| `.../test_lots_api.py` | criar | Casos 19 a 32 |
| `.../test_lots_production_public.py` | criar | Casos 33 a 40 |
| `.../test_lots_concurrency.py` | criar | Caso 41 |
| `.agent/rules/backend-architecture.md` | alterar | §4: contrato do `inventory` com lotes |

Conferido no código: toda linha entra por `ledger.append` com o insumo travado (`services/ledger.py`); a alocação acontece logo depois do `append`, na mesma transação e trava (§6.5). `create_movement` confere `INSUFFICIENT_STOCK` contra o físico e, na Saída, `INSUFFICIENT_FREE_STOCK` contra o livre; a conta do livre ganha o vencido. `reverse_movement` recusa lançamento com `origin` (`PRODUCTION_MOVEMENT_NOT_REVERSIBLE`); os estornos manuais passam a devolver pelas alocações. `post_production_completion` e `post_production_loss` (`services/production_ledger.py`) escrevem Saídas, Perdas e a Entrada de produção e ganham a alocação; a assinatura de `post_production_completion` muda (§6.6) e o único chamador, `production/services/closing.py`, passa `lot=None` até a Production 07. `stock_movements` tem os gatilhos `stock_movements_no_update`, `..._no_truncate` e `..._delete_only_by_item_cascade` (migração `405ad29d39af`); as alocações repetem o desenho. `stock_movements.lot_id` existe sem FK e está vazio: a FK entra sem preenchimento. **Testes que mudam:** nenhum de expectativa (insumo bruto não ganha alocação; o semi-preparado de `production_scenario` e do `kitchen` ganha alocações no "Sem lote"; `test_production_ledger_public.py` chama `post_production_completion` sem `lot`; nenhum teste compara o conjunto de chaves do `ItemOut`, conferido na Inventory 14).

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Leitura para todos os papéis; lote não mostra valores em R$ (PDF §8).

### 4.1. Rotas

| Método e rota | Papéis | Sucesso | Corpo |
|---------------|--------|---------|-------|
| `GET /lots` | todos | `200` | `PaginatedResponse[LotListOut]`; `ListLotsQuery` |
| `GET /lots/summary` | todos | `200` | `SuccessResponse[LotsSummaryOut]` |
| `GET /lots/by-code` | todos | `200` | `SuccessResponse[LotOut]`; query `code` (`OP-2026-084`) |
| `GET /lots/{lot_id}` | todos | `200` | `SuccessResponse[LotOut]` |
| `POST /lots/{lot_id}/discard` | todos | `200` | `SuccessResponse[LotOut]`; corpo vazio (decisão 69) |

`/lots/summary` e `/lots/by-code` antes de `/lots/{lot_id}`.

### 4.2. Mudanças em rotas existentes

| Rota | Mudança |
|------|---------|
| `GET /items/{item_id}` e escritas que devolvem `ItemOut` | `unlotted_quantity` e `expired_quantity` (semi-preparado; `null` no bruto); `free_quantity` desconta o vencido |
| `POST /movements` (semi-preparado) | Aloca pela ordem da decisão 66. Saída com saldo válido insuficiente e o vencido cobrindo a falta → `409 EXPIRED_STOCK_ONLY`. Saída acima do livre (sem vencido) → `409 INSUFFICIENT_FREE_STOCK` |
| `POST /movements/{movement_id}/reversal` | Devolve aos mesmos lotes |

### 4.3. Erros

| Código | Status | Campo | Mensagem |
|--------|--------|-------|----------|
| `LOT_NOT_FOUND` | 404 | — | "Lote não encontrado." |
| `LOT_NOT_EXPIRED` | 409 | — | "Só lote vencido pode ser descartado por aqui. Para outra perda, use Movimentações." |
| `LOT_DEPLETED` | 409 | — | "Este lote não tem saldo." |
| `EXPIRED_STOCK_ONLY` | 409 | `quantity` | "Só 1 kg válido. 2 kg estão vencidos: descarte antes de usar." |

## 5. Schemas

Enums (`StrEnum`):

| Enum | Valores |
|------|---------|
| `LotStatus` (calculada na leitura, decisão 58) | `valid`, `expiring` (menos de 24 h), `expired`, `depleted` (saldo zero; vence as outras) |
| `PortioningKind` | `whole` ("Lote inteiro": uma etiqueta), `portions` |
| `LotPortionKind` | `whole`, `portion`, `remainder` ("Restante"), `leftover` ("Sobra da Porção 2", Inventory 18) |
| `PortionStatus` | `stored` ("Guardada"; as demais vêm com a Inventory 18), `separated`, `used`, `replaced`, `label_pending` |

| Schema | Campos |
|--------|--------|
| `ListLotsQuery(PaginationParams)` | `search` (nome do insumo sem acento ou código do lote), `status`, `category_id`, `item_id`. Ordem: `expires_at`, `produced_at`, `code` (PVPS, "Ordenado por validade") |
| `LotItemOut` | `id`, `name`, `category_name`, `unit` (de exibição) |
| `LotModeOut` | `name` (copiado na conclusão, decisão 52), `temperature_range`, `shelf_life` (`ShelfLifeOut`, o prazo do modo escolhido) |
| `LotListOut` | `id`, `code` ("OP-2026-084", decisão 43), `item`, `produced_at`, `expires_at`, `status`, `conservation_mode`, `initial_quantity` ("de 10 kg") e `balance` (exibição, 3 casas), `label_count` ("5 potes"), `limited_by_shorter_expiry` ("Menor prazo", decisão 54), `created_by_name` ("Responsável": quem concluiu a ordem) |
| `LotPortionOut` | `id`, `number`, `kind`, `label` ("Porção 2 de 4", "Restante", "Lote inteiro", "Sobra da Porção 3"), `quantity` (exibição), `status` |
| `LotOut(LotListOut)` | `reference_id` (a OP, link), `portioning`, `portion_quantity`, `portion_count`, `remainder_quantity`, `origin_unlotted` ("Origem sem lote", decisão 54), `limited_by` (`LotRefOut \| None`: o lote consumido que definiu a validade), `portions` (por número) |
| `LotRefOut` | `id`, `code`, `item_name`, `expires_at` |
| `LotsSummaryOut` | `valid_count` (com saldo, não vencido), `expiring_count` (com saldo, vence em menos de 24 h), `expired_with_balance_count`, `unlotted_items_count` (semi-preparados com "Sem lote" > 0, decisão 49) |
| `ItemOut` (campos novos) | `unlotted_quantity`, `expired_quantity` (só semi-preparado; exibição) |

`label_count` conta porções, restante e sobras (não substituídas); "Lote inteiro" conta 1.

## 6. Especificação técnica

### 6.1. Models

- **`StockLot`** (`stock_lots`; UUID, timestamp, tenant, audit): um por OP concluída (decisão 43), com o saldo guardado na linha (decisão 44). Constraints: `uq_stock_lots_company_code (company_id, code)`, `uq_stock_lots_company_reference (company_id, reference_id)`, `CHECK`s `balance >= 0`, `initial_quantity > 0`, `expires_at > produced_at`, `portioning IN ('whole','portions')`; índices `ix_stock_lots_pvps (company_id, item_id, expires_at) WHERE balance > 0` e `ix_stock_lots_company_expires`. Colunas: `item_id` (FK `CASCADE`), `code` (`REFERENCE_CODE_MAX_LENGTH`), `origin` (`StockOrigin`, 20), `reference_id` (UUID), `conservation_mode_id` (FK `RESTRICT`), `conservation_mode_name`, `temperature_range`, `shelf_life_hours`, `produced_at`, `expires_at`, `limited_by_lot_id` (FK própria, `SET NULL`), `origin_unlotted`, `initial_quantity` e `balance` (`Numeric(20,4)`, base), `portioning` (10), `portion_quantity` (base), `portion_count`, `remainder_quantity`, `created_by_name` (`ACTOR_NAME_MAX_LENGTH`).
- **`StockLotPortion`** (`stock_lot_portions`; UUID, timestamp, tenant): uma etiqueta do lote, sem saldo próprio (decisão 46). `uq_stock_lot_portions_number (lot_id, number)`, `CHECK quantity > 0`, `kind_valid` e `status_valid`; `lot_id` (FK `CASCADE`, indexada), `number` (1..N; restante N+1; sobras depois), `kind` (10), `quantity` (base, como na etiqueta), `status` (15, padrão `'stored'`), `parent_id` (FK própria).
- **`StockLotAllocation`** (`stock_lot_allocations`; UUID, tenant): quanto um lançamento tirou ou pôs em um lote; `lot_id` nulo = "Sem lote" (decisões 50 e 51). `CHECK quantity <> 0`; índices `ix_stock_lot_allocations_lot (lot_id, created_at) WHERE lot_id IS NOT NULL` e `ix_stock_lot_allocations_movement`; `movement_id` (FK `CASCADE`), `lot_id` (FK `CASCADE`, nulo), `quantity` (`Numeric(20,4)`, base, com sinal), `created_at` (`server_default now()`).

### 6.2. Migração

Cria as três tabelas e os índices; FK `stock_movements.lot_id → stock_lots.id` com `ON DELETE RESTRICT` (a Revisão 1 troca por `NO ACTION`). Insumo com lote já tem Entrada de produção, então nunca é "recém-criado" e nunca é excluído (`ITEM_NOT_NEWLY_CREATED`). Gatilhos em `stock_lot_allocations`: sem `UPDATE`, sem `TRUNCATE`, `DELETE` só pelo cascade do insumo (as mesmas funções do livro-razão, `405ad29d39af`). Nenhum dado é criado: todo saldo existente vira "Sem lote" (decisão 48). O `downgrade` recusa se houver lote (histórico de produção), como a Transactions 11 D7.

### 6.3. Repositório

Consultas por `company_id`: `get_lot` (`for_update` opcional), `get_lot_by_code`, `lots_with_balance` (ordem da decisão 66, `FOR UPDATE`, usa `ix_stock_lots_pvps`), `lot_balances_by_item` (soma dos lotes e do vencido por insumo, para `ItemOut` e `get_free_stock`), `list_lots`, `count_lots_summary`, `add_lot`, `add_portions`, `add_allocations`, `allocations_of_movement`, `unlotted_items_count`.

### 6.4. Situação

`lot_status(lot, now)`: `DEPLETED` se `balance = 0`; senão `EXPIRED` se `now >= expires_at`; senão `EXPIRING` se `expires_at - now < 24 h`; senão `VALID`. `now` é o relógio do servidor da requisição; nenhuma rotina agendada (decisão 58). Na lista, o filtro por situação é traduzido para SQL com o mesmo `now`.

### 6.5. Alocação

`allocate(session, ctx, item, movement, *, order)` roda logo depois do `ledger.append`, com o insumo travado, só para `kind = semi_prepared`:

| Lançamento | Ordem (decisão 66) |
|------------|--------------------|
| Saída manual (`production_use` sem origem) e Saída da OP | "Sem lote" → lotes válidos por validade, produção e código. Vencido nunca |
| Perda, Ajuste negativo (manuais), perda culposa da OP | Vencidos por validade → "Sem lote" → válidos na mesma ordem |
| Ajuste positivo, saldo inicial | "Sem lote" (o lote informado entra na Transactions 13) |
| Entrada de produção | O lote criado (§6.6) |
| Estorno | Linhas opostas às alocações do original, nos mesmos lotes (§6.7) |

"Sem lote" disponível = saldo do insumo antes do lançamento − soma dos saldos dos lotes. Cada parte vira uma linha de alocação; o saldo do lote muda na mesma transação. As duas invariantes (saldo do lote = soma das alocações dele; soma das alocações do lançamento = `quantity` do lançamento) são conferidas por `assert_lot_invariants` em todo teste que escreve. Saída com o vencido no caminho: se `quantidade > sem lote + válidos` e `quantidade ≤ saldo físico`, recusa com `EXPIRED_STOCK_ONLY` antes do `append`.

### 6.6. Lote na conclusão da OP

`LotRequest` (`dataclass(frozen=True, slots=True)`): `conservation_mode_id`, `conservation_mode_name` (como copiado pela ordem, decisão 55), `temperature_range`, `shelf_life_hours`, `portioning`, `portion_quantity` (base), `portion_count`, `produced_at` (o `closed_at` da ordem: um instante para os dois). `CreatedLot`: `id`, `code`, `expires_at`, `limited_by` (`LotAllocationInfo \| None`), `origin_unlotted`. `post_production_completion(..., lot: LotRequest | None)`: com `lot`, a Entrada de produção o cria (decisões 43 e 54).

Passos com `lot`: postar as Saídas alocando (§6.5) → calcular `expires_at = min(produced_at + shelf_life_hours, menor expires_at entre os lotes de semi-preparado tocados pelas Saídas)` e `origin_unlotted` (alguma Saída de semi-preparado tirou do "Sem lote") → inserir o lote com saldo 0 e as porções (`portions`: N porções de `portion_quantity` e o restante, se houver; `whole`: uma) → `append` da Entrada com `lot_id` → alocação positiva. Validações de porcionamento (soma ≤ rendimento, até 50 etiquetas) são da Production 07; aqui só a coerência dos números (`InventoryContractError`). `ProductionPosting` ganha `lot: CreatedLot | None` e `lines[i].allocations: list[LotAllocationInfo]`.

### 6.7. Estorno

`reverse_movement` lê as alocações do original e grava as opostas no mesmo lote (ou no "Sem lote"). Lote esgotado volta a ter saldo; vencido continua vencido. Se um lote ficaria negativo (estorno de Ajuste positivo cujo saldo já saiu), recusa com `INSUFFICIENT_STOCK` (mensagem atual).

### 6.8. Descarte

`discard_lot(session, ctx, lot_id)`: trava o insumo, confere `EXPIRED` (senão `LOT_NOT_EXPIRED`; esgotado `LOT_DEPLETED`) e lança uma **Perda** de todo o saldo do lote com motivo "Validade vencida", alocada só naquele lote, pelo custo médio do momento (como toda Perda). Todos os papéis (decisão 69); a Inventory 18 inclui o separado.

### 6.9. Saldo livre

`free = balance − reserved − expired` para semi-preparado (decisão 70); bruto continua `balance − reserved`. `FreeStock` ganha `expired: Decimal`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | O lote nasce com saldo 0 e recebe a Entrada pela alocação, para a invariante valer desde o início. |
| D2 | `produced_at` vem da OP (`closed_at`): um instante para OP, lote e etiqueta. |
| D3 | O cálculo do menor prazo fica no `inventory`, porque os lotes consumidos só são conhecidos na alocação; a regra é da decisão 54. |
| D4 | Insumo bruto nunca ganha alocação (decisão 43: lote só no semi-preparado). |
| D5 | `label_count` e `label` das porções saem do servidor, para a etiqueta e a tela falarem igual. |

## 8. Ajustes em outras specs

Inventory 14: nota de revisão — o saldo livre do semi-preparado desconta o vencido. Transactions 11: nota de revisão — as linhas da OP alocam nos lotes; `post_production_completion` aceita `lot`.

## 9. Critérios de aceite

- [x] Migração aplica e reverte; `alembic check` limpo; gatilhos barram `UPDATE` e `TRUNCATE` nas alocações.
- [x] Toda escrita de semi-preparado aloca pela ordem da §6.5, com as invariantes conferidas.
- [x] Conclusão com `lot` cria lote, porções e Entrada alocada; validade pelo menor prazo; "Origem sem lote".
- [x] Vencido fora da Saída e do livre; `EXPIRED_STOCK_ONLY`; descarte só de vencido.
- [x] Estorno pelas alocações.
- [x] Rotas de lote com isolamento por empresa; consultas usam os índices do anexo A.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_lots_allocation.py`**
1. Saída de semi-preparado sem lotes: uma alocação "Sem lote".
2. Exemplo do PDF §5: 2 kg sem lote + OP-079 (5 kg) + OP-084 (10 kg); Saída de 8 kg → −2 sem lote, −5 OP-079 (esgota), −1 OP-084.
3. Empate de validade: o produzido antes sai antes.
4. Saída com só vencido no caminho → `409 EXPIRED_STOCK_ONLY`; nada gravado.
5. Saída acima do livre com vencido e reserva → `409 INSUFFICIENT_FREE_STOCK` com o livre sem o vencido.
6. Perda: vencido primeiro, depois "Sem lote", depois válidos.
7. Ajuste negativo: mesma ordem da Perda.
8. Ajuste positivo: "Sem lote".
9. Saldo inicial da sub-receita: "Sem lote".
10. Insumo bruto: nenhuma alocação.
11. Invariantes depois de cada escrita (`assert_lot_invariants`).
12. Estorno de Saída que tocou dois lotes: volta aos dois.
13. Estorno de Perda devolve a lote vencido; ele continua vencido.
14. Estorno devolve a lote esgotado; ele volta a ter saldo.
15. Estorno de Ajuste positivo cujo saldo já saiu do "Sem lote" → `409 INSUFFICIENT_STOCK`.
16. `get_free_stock` desconta o vencido do semi-preparado; o bruto não muda.
17. `reserve_stock` não reserva saldo vencido.
18. `ItemOut`: `unlotted_quantity` e `expired_quantity`; `null` no bruto.

**`test_lots_api.py`**
19. Lista ordenada por validade; esgotado incluído.
20. Filtro por situação (cada valor), por categoria e por insumo.
21. Busca por nome sem acento e por parte do código.
22. Situação: válido, vence em breve (menos de 24 h), vencido, esgotado (esgotado vence o vencido).
23. Cards: válidos, vencem em 24 h, vencidos com saldo, insumos com "Sem lote".
24. `by-code` acha o lote; código de outra empresa → `404 LOT_NOT_FOUND`.
25. Detalhe com porções, rótulos e `label_count`.
26. Detalhe de lote de outra empresa → `404`.
27. Descartar lote vencido: Perda "Validade vencida" de todo o saldo, alocada só nele; lote esgotado.
28. Descartar lote válido → `409 LOT_NOT_EXPIRED`.
29. Descartar lote esgotado → `409 LOT_DEPLETED`.
30. Cozinheiro descarta (decisão 69).
31. Lote sem valores em R$ em nenhuma resposta.
32. Excluir modo de conservação usado por lote → `409 CONSERVATION_MODE_IN_USE`.

**`test_lots_production_public.py`**
33. Conclusão com `lot` "Lote inteiro": uma porção, Entrada alocada, saldo = rendimento.
34. Conclusão com porções: N porções + restante; números e rótulos.
35. Validade = conclusão + prazo quando nenhum semi-preparado foi consumido.
36. Menor prazo: consumir um lote que vence antes limita a validade; `limited_by` aponta para ele.
37. Consumo do "Sem lote" marca `origin_unlotted`.
38. `lot=None` mantém o comportamento da Transactions 11.
39. Perda culposa da OP aloca pela ordem de perda.
40. Porcionamento incoerente (soma acima da quantidade) → `InventoryContractError`.

**`test_lots_concurrency.py`**
41. Duas Saídas simultâneas do mesmo insumo (`committed_company`): nenhuma tira do mesmo saldo duas vezes; invariantes valem.
