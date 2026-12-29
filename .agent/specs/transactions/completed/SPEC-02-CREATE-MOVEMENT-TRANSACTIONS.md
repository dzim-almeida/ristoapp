# Transactions 02 — Lançar movimentação (`POST /movements`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 01 |
| Bloqueia     | Transactions 03, Transactions 04, Transactions 06 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 2, 5, 16 a 23, 25 e 28; [documento do módulo](../../../docs/transactions/README.md) §3; [ADR-001 do `inventory`](../../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md) |

> **Revisão 1 (2026-10-13):** em `g` e `ml` a quantidade só aceita inteiros (acordo, decisão 22 revisada), para o saldo sempre caber nas 3 casas de kg e L; validador em `_MovementRequest`, caso 18 ampliado, D7 e D8 novas.
> **Revisão 2 (2026-10-13):** o router valida o corpo com um `TypeAdapter` numa dependência (`create_movement_body`) e tira a tag do tipo do caminho do erro (`unit_price`, `quantity`, não `stock_adjustment.unit_price`), como os casos 13, 15 e 18 esperam; o contrato não muda (efeito: o OpenAPI mostra o corpo como objeto genérico). O builder já nasce em lote (`build_movement_outs`; o `get_movement_out` o chama com uma linha). `REVERSIBLE_TYPES` entra em `constants.py` já aqui, como strings. `units.unit_label` dá o rótulo "L". Prova do caso 25 sem a trava feita uma vez (falhou com `[201, 201]`).
> **Revisão 3 (2026-10-13):** `errors.insufficient_stock` ganhou o parâmetro `field` (padrão `"quantity"`); o estorno passa `field=None`.
> **Revisão 4 (2026-10-14) — Transactions 08:** a Entrada aceita `package_id` no lugar de `unit`; `unit` passa a `_UnitMovementRequest` nas baixas e no Ajuste; `MovementOut.stock_quantity` (quantidade na unidade de exibição).
> **Revisão 5 (2026-10-22) — Inventory 12:** Entrada por compra de insumo semi-preparado recusada com `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, logo depois da checagem de insumo inativo.
> **Revisão 6 (2026-10-29) — Inventory 14:** Saída acima do saldo livre recusada com `409 INSUFFICIENT_FREE_STOCK`; Perda, Ajuste e Entrada não conferem a reserva (acordo do `production`, decisão 5).
> **Revisão 7 (2026-11-05) — Transactions 13:** Saída e Ajuste positivo de insumo semi-preparado aceitam `lot_id` opcional; `MovementOut.lots` traz os lotes tocados.
> **Revisão 8 (2026-12-01) — [Inventory 29](../../inventory/completed/SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md):** só a Entrada fica nesta rota, com `received_at`; Saída, Perda e Ajuste respondem `MANUAL_MOVEMENT_NOT_ALLOWED`.
> **Revisão 9 (2026-12-06) — Inventory 40:** Saída, Perda e Ajuste manuais voltam em `POST /inventory/movements`, sem `lot_id` e com a data de agora; só a Entrada leva `received_at` (decisões 149, 152 e 164). Semi-preparado com lote só mexe no "Sem lote".
> **Revisão 10 (2026-12-18) — Inventory 54:** o corpo da Entrada aceita `supplier_id` opcional (fornecedor ativo e vinculado ao insumo), que atualiza o preço dele na mesma transação; `MovementOut.supplier`.

---

## 1. Objetivo

Lançar Entrada, Saída, Perda e Ajuste por uma rota única, na hora: o servidor trava o insumo, confere o saldo, calcula o custo pelo custo médio móvel e grava a linha por `ledger.append` (Transactions 01). Define também o `MovementOut`, reaproveitado pelas Transactions 03 e 04.

## 2. Escopo

**Dentro:** `POST /api/v1/inventory/movements` com corpo discriminado por `movement_type`; regras das decisões 16 a 23 (tipo como categoria, motivo, saldo nunca negativo, custo da Entrada e do Ajuste para acrescentar, baixas pelo custo médio); `MovementOut` e o código `MV-` (decisão 29); teste de concorrência real.

**Fora:** histórico e cards (Transactions 03); estorno (04); fardo no lançamento (decisão 22), lote (decisão 4), dispositivo (decisão 15), idempotência (decisão 28): acordo §7.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | criar | Requests e `MovementOut` (§5) |
| `backend/src/modules/inventory/services/movements.py` | criar | `create_movement`, `build_movement_out` (§6.2, §6.3) |
| `backend/src/modules/inventory/routers/movements.py` | criar | Router com `POST /movements` (§6.4) |
| `backend/src/modules/inventory/errors.py` | alterar | `insufficient_stock` (§4.3) |
| `backend/src/modules/inventory/units.py` | alterar | `format_quantity` para mensagens (§6.5) |
| `backend/src/modules/inventory/constants.py` | alterar | `MOVEMENT_REASON_MIN_LENGTH = 3`, `MOVEMENT_REASON_TYPED_MAX_LENGTH = 200`, `MOVEMENT_CODE_LENGTH = 8` |
| `backend/src/main.py` | alterar | `include_router` do router de movimentações (o prefixo `/api/v1/inventory` já está em `NO_STORE_PREFIXES`) |
| `backend/tests/modules/inventory/test_movements_create.py` | criar | Casos 01 a 24 |
| `backend/tests/modules/inventory/test_movements_concurrency.py` | criar | Caso 25 |

Conferido: `InventoryWriterContext` já é admin e estoquista; `lock_item`, `units.to_base`/`to_display`/`factor_to_base`/`is_compatible` e `valuation.entry_total`/`unit_cost`/`moving_average_after`/`round_half_up` existem; `InitialCostRequest` já valida "valor total **ou** preço". Nenhum símbolo existente muda; nenhum teste existente quebra.

## 4. Contrato da API

`POST /api/v1/inventory/movements` · `Authorization: Bearer` · admin e estoquista (`InventoryWriterContext`; cozinheiro: `403 FORBIDDEN_ROLE`).

### 4.1. Corpos

Campos comuns: `item_id` (UUID), `quantity` (decimal em string, > 0, até 999999.999; até 3 casas em `kg`, `l` e `un`, **inteiro em `g` e `ml`**), `unit` (`kg`, `g`, `l`, `ml`, `un`), `notes` (opcional, até 1.000; vazio vira `null`).

- **Entrada** (`movement_type` `purchase`): `reason` opcional (até 200); `cost` obrigatório, com exatamente um de `total_value` (2 casas) ou `unit_price` (por unidade digitada, até 4 casas), > 0 (decisão 20). Ex.: `{"movement_type":"purchase","item_id":"6f1c…","quantity":"15","unit":"kg","cost":{"unit_price":"100.00"},"reason":"Recebimento fornecedor JB","notes":"Pedido #PO-3419"}`.
- **Saída** (`production_use`) e **Perda** (`waste`): `reason` obrigatório (3 a 200 caracteres, sem os espaços das pontas; decisão 17).
- **Ajuste** (`stock_adjustment`): `direction` (`increase` ou `decrease`), `reason` obrigatório; `unit_price` obrigatório em `increase` (por unidade digitada, > 0; a tela pré-preenche com o custo médio, decisão 21) e proibido em `decrease`.

`movement_type` fora dos quatro (inclusive `initial_balance` e `reversal`) e campo extra: `422 VALIDATION_ERROR`.

### 4.2. Resposta `201`

`SuccessResponse[MovementOut]` (§5.2). Exemplo da Entrada acima, num insumo com 45,5 kg a R$ 89,90/kg: `id`, `code` `"MV-3F2A9C1B"`, `created_at`, `movement_type` `purchase`, `item` `{id, name "Filé mignon", sku "PROD-0012", category_name "Carnes", unit "kg"}`, `quantity` `"15.000"`, `quantity_unit` `"kg"`, `unit_cost` `"100.0000"`, `total_value` `"1500.00"`, `balance_after` `"60.500"`, `actor_name` `"Admin A"`, `reason`, `notes`, `reversal_of` `null`, `reversed_by` `null`, `is_reversible` `true`.

### 4.3. Erros

| Status | Código | `field` | Quando | Mensagem |
|--------|--------|---------|--------|----------|
| `404` | `ITEM_NOT_FOUND` | — | Insumo inexistente ou de outra empresa | "Insumo não encontrado." (existente) |
| `409` | `ITEM_INACTIVE` | — | Insumo inativo | "Este insumo está inativo. Reative-o antes de continuar." (existente) |
| `409` | `INSUFFICIENT_STOCK` | `quantity` | Saída, Perda ou Ajuste para retirar maior que o saldo | "Saldo insuficiente. Disponível: 45,5 kg." (saldo na unidade de exibição) |
| `422` | `UNIT_NOT_ALLOWED` | `unit` | Unidade de outra grandeza | "Esta unidade não combina com a unidade de medida do insumo." (existente) |
| `422` | `VALIDATION_ERROR` | do campo | Corpo inválido (§5.1) | Do schema |
| `403` | `FORBIDDEN_ROLE` | — | Cozinheiro | (existente) |

Ordem das verificações: corpo (schema) → insumo existe (com trava) → ativo → unidade → saldo.

## 5. Schemas

### 5.1. Requests (`schemas/movements.py`)

- `AdjustmentDirection` (`StrEnum`: `increase`, `decrease`).
- `MovementQuantity`: `Decimal` (`DecimalText`), `gt=0`, `le=999999.999`, `decimal_places=3`. `RequiredReason`: `strip_text` (novo, nesse arquivo) e depois `min_length=MOVEMENT_REASON_MIN_LENGTH`, `max_length=MOVEMENT_REASON_TYPED_MAX_LENGTH`. `OptionalReason` e `NotesText`: `blank_to_none` com os máximos (200 e `MOVEMENT_NOTES_MAX_LENGTH`). `blank_to_none`, `field_error`, `UnitPrice`, `Unit` e `InitialCostRequest` vêm de `schemas/items.py`.
- `_MovementRequest` (`extra="forbid"`): `item_id`, `quantity`, `unit`, `notes`; validador `whole_quantity_in_base_units`: unidade em `WHOLE_QUANTITY_UNITS` (`frozenset({Unit.G, Unit.ML})`, definido no próprio `schemas/movements.py`; em `constants.py` criaria import circular) com `quantity` não inteira → `field_error` em `quantity`: "Em g e ml, informe a quantidade sem casas decimais." (decisão 22). Roda antes dos validadores das subclasses.
- `PurchaseRequest` (`movement_type: Literal["purchase"]`, `cost: InitialCostRequest`, `reason: OptionalReason`), `ProductionUseRequest` e `WasteRequest` (`reason: RequiredReason`), `StockAdjustmentRequest` (`direction`, `unit_price: UnitPrice | None`, `reason: RequiredReason`; validador `price_follows_direction`: `increase` sem preço → "Informe o preço por unidade."; `decrease` com preço → "A retirada sai pelo custo médio: não informe o preço.", ambos em `unit_price`).
- `CreateMovementRequest` = união das quatro, discriminada por `movement_type`.
- Mensagens de validação em PT-BR (aparecem na tela).

### 5.2. `MovementOut`

- `MovementItemOut`: `id`, `name`, `sku | None`, `category_name`, `unit` (de exibição). `MovementRefOut`: `id`, `code`.
- `MovementOut`: `id`; `code` (`"MV-"` + 8 primeiros hex do id, maiúsculas; decisão 29); `created_at`; `movement_type` (os seis tipos do livro); `item`; `quantity` (como digitada, com sinal, 3 casas); `quantity_unit` (rótulo da unidade digitada, `"kg"`, `"L"`, `"un"`, ou o nome do fardo de linha antiga); `unit_cost` (R$ por unidade digitada, 4 casas, ou `null`); `total_value` (com sinal, 2 casas, ou `null`); `balance_after` (unidade de exibição; `null` quando a linha pode estar numa base antiga, §6.3); `actor_name`; `reason | None`; `notes | None`; `reversal_of | None` e `reversed_by | None` (`MovementRefOut`); `is_reversible` (tipo reversível e ainda não estornado; decisão 11).

## 6. Especificação técnica

### 6.1. Sinal e custo por tipo

| Tipo | Sinal | `total_value` | `unit_cost` (por unidade base) | `average_cost_after` |
|------|-------|---------------|--------------------------------|----------------------|
| `purchase` | + | `entry_total(cost, quantity)` | `unit_cost(total, base_qty)` | `moving_average_after(balance, average, base_qty, total)` |
| `stock_adjustment` + `increase` | + | `round_half_up(unit_price × quantity, 0,01)` | `unit_cost(total, base_qty)` | `moving_average_after(...)` |
| `production_use`, `waste`, `stock_adjustment` + `decrease` | − | `−round_half_up(base_qty × average, 0,01)` | `average` | `average` (não muda) |

- `base_qty = to_base(quantity, factor_to_base(unit))`; `quantity` e `input_quantity` gravados com o sinal do tipo; `input_unit = unit`, `package_id = None`, `applied_factor = factor_to_base(unit)`.
- `balance` e `average` vêm de `repository.latest_line` com o insumo travado.
- Baixa com saldo > 0 sempre tem `average`. Se for `None` com saldo positivo, é dado inconsistente: deixar estourar (`500`), sem tratamento.

### 6.2. `create_movement`

`create_movement(session, ctx, payload) -> MovementOut`: `lock_item` (`404 ITEM_NOT_FOUND`) → `item_inactive` se inativo → `unit_not_allowed("unit")` se `is_compatible` falha → `factor`, `base_qty` → `latest_line` (saldo e média; saldo 0 e média `None` sem linha) → se o sinal é negativo e `base_qty > balance`, `insufficient_stock(to_display(balance, item.unit), item.unit)` → custos pela §6.1 → monta o `StockMovement` (`item_id`, `movement_type`, `input_quantity` e `quantity` com sinal, `input_unit`, `applied_factor`, `total_value`, `unit_cost`, `average_cost_after`, `reason`, `notes`) → `ledger.append` → `commit` → log `inventory_movement_created` (`company_id`, `item_id`, `movement_id`, `movement_type`, `actor_id`; sem valores em R$ nem textos digitados) → `get_movement_out`.

A trava do insumo vale até o `commit`: dois lançamentos simultâneos no mesmo insumo nunca leem o mesmo saldo (decisão 20 do `inventory`).

### 6.3. `build_movement_out` e `get_movement_out`

- `code = "MV-" + str(movement.id).replace("-", "")[:8].upper()`.
- `quantity = input_quantity` (com sinal, 3 casas); `quantity_unit` = rótulo da unidade (`l` → `"L"`) ou, sem `input_unit`, o nome do fardo (saldo inicial da fase 1).
- `unit_cost = round_half_up(abs(total_value) / abs(input_quantity), 0,0001)` — **por unidade digitada**, o número que o usuário viu; `null` se `total_value` for `null`.
- `balance_after = to_display(balance_after, item.unit)`, **exceto** em saldo inicial estornado e em estorno de saldo inicial (vêm da troca de unidade base e podem estar numa base antiga; aprendizado do `inventory` de 2026-10-08): aí `null`.
- `reversal_of`: id e código da linha apontada por `reversal_of_id`. `reversed_by`: a linha cujo `reversal_of_id` aponta para esta (no máximo uma).
- `is_reversible = movement_type in {purchase, production_use, waste, stock_adjustment} and reversed_by is None`.
- `get_movement_out(session, ctx, movement_id)` lê a linha com insumo e categoria (filtrando por `company_id`), resolve `reversal_of`/`reversed_by` e chama o builder (em lote na Transactions 03).

### 6.4. Router

`APIRouter(prefix="/api/v1/inventory", tags=["inventory"])`; `POST /movements`, `201`, `response_model=SuccessResponse[MovementOut]`, corpo `CreateMovementRequest`, `ctx: InventoryWriterContext`, `session = Depends(get_db)`; devolve `SuccessResponse(data=await movements.create_movement(session, ctx, payload))`.

### 6.5. `units.format_quantity` e `errors.insufficient_stock`

`format_quantity(value, unit)`: `Decimal(45.500)` + kg → `"45,5 kg"`; `Decimal(12000.000)` + g → `"12.000 g"` (pt-BR, sem zeros à direita). `insufficient_stock(available, unit)`: `ConflictError`, código `INSUFFICIENT_STOCK`, mensagem "Saldo insuficiente. Disponível: {format_quantity}.", `field="quantity"`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Corpo discriminado por `movement_type` (união do Pydantic) | Um schema por tipo, com a regra de cada um, numa rota só (decisão 25) |
| D2 | `cost` da Entrada reaproveita `InitialCostRequest` | Mesma regra e mesmas mensagens do custo inicial (decisão 20) |
| D3 | `unit_cost` da resposta por **unidade digitada** | É o número que a tela mostrou ao lançar; independe de a unidade de exibição mudar depois |
| D4 | `quantity` da resposta como digitada | Sempre correta, mesmo para linhas antigas lançadas por fardo ou noutra base |
| D5 | `balance_after` nulo nas linhas da troca de unidade base | Podem estar noutra base; o resto do livro está sempre na base atual |
| D6 | `409 INSUFFICIENT_STOCK` com `field: "quantity"` | A tela mostra o erro no campo da quantidade |
| D7 | Código `MV-` depende de ids aleatórios (`uuid4` do `UUIDPrimaryKeyMixin`) (revisão 1) | Com `uuid7` os 8 primeiros caracteres seriam o relógio e repetiriam no mesmo minuto. Trocar o gerador de id de `stock_movements` exige rever a decisão 29 |
| D8 | Quantidade inteira em `g` e `ml` (revisão 1) | Saldo sempre exato nas 3 casas de kg e L: a prévia e o "Tudo" da tela usam o mesmo número que a API compara (decisão 22 revisada) |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Os quatro tipos gravam a linha com sinal, custo, `average_cost_after`, `balance_after`, `actor_name`, `reason` e `notes` conforme a §6.1.
- [x] Baixa maior que o saldo: `409 INSUFFICIENT_STOCK`; baixa exatamente igual ao saldo zera o insumo.
- [x] Concorrência real: duas baixas simultâneas que juntas passam do saldo resultam em um `201` e um `409` (caso 25).
- [x] Depois de uma Entrada, `GET /items/{id}` mostra o custo médio e a última compra novos; depois de um Ajuste positivo, a última compra não muda.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Insumo base: "Filé mignon" (base g, exibição kg) com saldo inicial de 45.500 g a R$ 0,0899/g (`add_balance` com custo próprio).

**`test_movements_create.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Entrada de 15 kg a `unit_price` 100.00 | `201`; `quantity` `15.000`, `unit_cost` `100.0000`, `total_value` `1500.00`, `balance_after` `60.500`; `GET /items/{id}`: `average_cost` `92.4041`, `last_purchase_cost` `100.0000` |
| 02 | Entrada por `total_value` 1500.00 | Mesmo resultado do 01 |
| 03 | Entrada sem `cost` ou com os dois campos de custo | `422 VALIDATION_ERROR` |
| 04 | Saída de 10 kg | `quantity` `-10.000`, `total_value` `-899.00`, `unit_cost` `89.9000`, `balance_after` `35.500`; custo médio do insumo inalterado |
| 05 | Perda de 2,45 kg com motivo "Validade vencida" | `movement_type` `waste`, `balance_after` `43.050` |
| 06 | Saída igual ao saldo (45,5 kg) | `201`, `balance_after` `0.000`; nível `out_of_stock` no detalhe |
| 07 | Saída de 50 kg | `409 INSUFFICIENT_STOCK`, `field` `quantity`, mensagem "Saldo insuficiente. Disponível: 45,5 kg."; nada gravado |
| 08 | Saída em gramas (500 g) num insumo exibido em kg | `quantity` `-500.000`, `quantity_unit` `g`, `balance_after` `45.000` |
| 09 | Saída em `ml` num insumo de base g | `422 UNIT_NOT_ALLOWED`, `field` `unit` |
| 10 | Saída sem `reason`, com `reason` "  ab  " e com 201 caracteres | `422 VALIDATION_ERROR` nos três |
| 11 | Entrada sem `reason` | `201`, `reason` `null` |
| 12 | Ajuste `increase` de 2 kg a 95.00 | `+2.000`, `total_value` `190.00`; `average_cost` do insumo `90.1147`; `last_purchase_cost` inalterado (`89.9000`) |
| 13 | Ajuste `increase` sem `unit_price` | `422`, `field` `unit_price` |
| 14 | Ajuste `decrease` de 1 kg | `-1.000`, pelo custo médio, sem mudar a média |
| 15 | Ajuste `decrease` com `unit_price` | `422`, `field` `unit_price` |
| 16 | Ajuste `decrease` maior que o saldo | `409 INSUFFICIENT_STOCK` |
| 17 | `movement_type` `initial_balance` e `reversal` | `422 VALIDATION_ERROR` |
| 18 | `quantity` `0`, negativo, com 4 casas, como número JSON, e `500.5` em `g` | `422 VALIDATION_ERROR` (no último, `field` `quantity` e "Em g e ml, informe a quantidade sem casas decimais."); `500.000` em `g` e `0.5` em `kg` são aceitos |
| 19 | Insumo inativo | `409 ITEM_INACTIVE` |
| 20 | Insumo da empresa B com o admin da A | `404 ITEM_NOT_FOUND` |
| 21 | Cozinheiro | `403 FORBIDDEN_ROLE` |
| 22 | Estoquista lança Saída | `201`, `actor_name` com o nome do estoquista |
| 23 | Resposta | `code` = `"MV-"` + 8 primeiros caracteres hexadecimais do id em maiúsculas; `reversal_of` e `reversed_by` `null`; `is_reversible` `true` |
| 24 | `notes` "   " e com 1.001 caracteres | `null` no primeiro; `422` no segundo |

**`test_movements_concurrency.py`** (`committed_company`, sessões reais)

| # | Caso | Esperado |
|---|------|----------|
| 25 | Saldo de 10 kg; duas Saídas de 7 kg disparadas juntas (`asyncio.gather`) | Um `201` e um `409 INSUFFICIENT_STOCK`; saldo final 3 kg; soma das quantidades = último `balance_after`. A prova de que o teste falha sem a trava é feita uma vez e não fica na suíte (skill `tdd` §5.1) |
