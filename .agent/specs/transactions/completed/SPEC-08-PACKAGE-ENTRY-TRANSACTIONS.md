# Transactions 08 — Entrada por fardo (`POST /movements`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-14) — revisão 2 |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 02 |
| Bloqueia     | Transactions 09 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 22 (revisada), 41 e 20; Transactions 02 §4 e §6; Inventory 04 (fardos) |

> **Revisão 1 (2026-10-14) — `stock_quantity` no `MovementOut` (Transactions 09 §12, aprovada pelo usuário):** cada lançamento traz `stock_quantity`, a quantidade com sinal na unidade de exibição do insumo (3 casas), nula nas linhas da troca de unidade base (Transactions 02 D5), como o `balance_after`. Motivo: o diálogo de estorno convertia `quantity` por `quantity_unit`, que numa linha por fardo é um nome ("Caixa 12 kg"), e o fator pode ter mudado. Em `build_movement_outs`: `stock_quantity=None if old_base else to_display(movement.quantity, unit)`. Arquivos: `schemas/movements.py` (`MovementOut`) e `services/movements.py`. Casos: 26 com `stock_quantity` `24.000`; 36 (Saída de 500 g, `-0.500`); estorno 21 com `-24.000`.
> **Revisão 2 (2026-10-14):** o código das regras de erro (`_input_of`, exatidão, quantidade inteira) entrou junto com o caso 26; a falha dos casos 29, 31 e 33 foi provada desligando cada proteção. O caso 21 do estorno usa o `client` direto (o `move` do arquivo do estorno sempre manda `unit`). No caso 30, o fardo da empresa B fica num insumo e numa categoria criados para a B (`make_item(company=company_b)`).

---

## 1. Objetivo

Deixar a Entrada ser lançada por um fardo cadastrado do insumo ("2 Caixas de 12 kg a R$ 1.080,00 a caixa"), no lugar da unidade. O servidor confere o fardo, converte a quantidade para a base pelo fator e grava a linha com o fardo e uma cópia do fator, como o saldo inicial já faz. Saída, Perda e Ajuste não mudam.

## 2. Escopo

**Dentro:** `PurchaseRequest` com `unit` **ou** `package_id` (exatamente um), quantidade de fardos só inteira; conferências do fardo (do insumo e da empresa, `404 PACKAGE_NOT_FOUND`; ativo, `409 PACKAGE_INACTIVE`); quantidade na base exata (`422 PACKAGE_QUANTITY_NOT_EXACT`, decisão 22); linha gravada com `package_id`, `applied_factor` e `input_unit` vazio, resposta com o nome do fardo e o custo por fardo; testes da Entrada por fardo e do estorno dela.

**Fora:** a tela (bloco "Fardo / unidade" e quadro de equivalência: Transactions 09); fardo na Saída, Perda e Ajuste; criar fardo pelo lançamento (decisão 41); leitura do histórico e estorno já tratam linhas por fardo (`build_movement_outs` busca o nome em `package_names`; `reverse_movement` copia `package_id` e `applied_factor`) — esta spec só prova isso com testes.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `unit` sai de `_MovementRequest` para `_UnitMovementRequest`; `PurchaseRequest` com `unit` ou `package_id` (§5.1); `MovementOut.stock_quantity: Decimal \| None` (revisão 1) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `_input_of` (unidade ou fardo e o fator) e a conferência da quantidade exata em `create_movement` (§6.2); `stock_quantity` em `build_movement_outs` (revisão 1) |
| `backend/src/modules/inventory/units.py` | alterar | `is_exact_in_base` (§6.1) |
| `backend/src/modules/inventory/errors.py` | alterar | `package_inactive`, `package_quantity_not_exact` (§6.3) |
| `backend/tests/modules/inventory/test_movements_create.py` | alterar | Casos 26 a 36 (§10) |
| `backend/tests/modules/inventory/test_movements_reversal.py` | alterar | Caso 21 (§10) |
| `backend/tests/modules/inventory/test_units.py` | alterar | Caso de `is_exact_in_base` (§10) |

Sem migração: `stock_movements.package_id`, `applied_factor` e o `CHECK unit_or_package` já existem (acordo F3). Sem mudança no router: o corpo segue validado pelo `TypeAdapter` de `create_movement_body` (Transactions 02 revisão 2). Quem usa os símbolos alterados (`grep`): `PurchaseRequest` só em `services/movements.py` (`_sign_of`, `_costs`); `payload.unit` só em `create_movement`; `_MovementRequest` só no próprio schema. Os testes atuais mandam sempre `unit`: nenhum quebra.

## 4. Contrato da API

`POST /api/v1/inventory/movements` · admin e estoquista (sem mudança).

### 4.1. Corpo da Entrada

Igual à Transactions 02 §4.1, com **exatamente um** de `unit` (`kg`, `g`, `l`, `ml`, `un`), como hoje, ou `package_id` (UUID de um fardo ativo do insumo; `quantity` é o número de fardos, **inteiro**: `"2"` ou `"2.000"`; `"1.5"` é recusado). Com fardo, `cost.unit_price` é o **preço por fardo**; `cost.total_value` é o total, como hoje (decisão 41). Ex.: `{"movement_type":"purchase","item_id":"6f1c…","quantity":"2","package_id":"a7d2…","cost":{"unit_price":"1080.00"},"reason":"Recebimento fornecedor JB"}`.

Saída, Perda e Ajuste com `package_id`: `422 VALIDATION_ERROR` (campo extra).

### 4.2. Resposta `201`

`MovementOut` sem mudança de formato. Ex., "Caixa 12 kg" (fator 12.000 g) num insumo com 45,5 kg a R$ 89,90/kg: `quantity` `"2.000"`, `quantity_unit` `"Caixa 12 kg"`, `unit_cost` `"1080.0000"`, `total_value` `"2160.00"`, `balance_after` `"69.500"`. `quantity_unit` é o nome atual do fardo (renomear muda o rótulo do histórico, não a conta); `unit_cost` é por fardo (Transactions 02 D3).

### 4.3. Erros novos

| Status | Código | `field` | Quando | Mensagem |
|--------|--------|---------|--------|----------|
| `404` | `PACKAGE_NOT_FOUND` | — | Fardo inexistente, de outro insumo ou de outra empresa | "Fardo não encontrado." (existente) |
| `409` | `PACKAGE_INACTIVE` | `package_id` | Fardo inativo | "Este fardo está inativo. Escolha outro ou reative-o no cadastro do insumo." |
| `422` | `PACKAGE_QUANTITY_NOT_EXACT` | `quantity` | A quantidade na base não fica exata (§6.1) | "Com este fardo, a quantidade não fecha num valor exato do estoque. Lance pela unidade." |
| `422` | `VALIDATION_ERROR` | `unit`, `package_id` ou `quantity` | Nenhum dos dois, os dois, ou quantidade de fardos com casas (§5.1) | Do schema |

Ordem: corpo (schema) → insumo existe (com trava) → ativo → **fardo existe → fardo ativo** (ou unidade da grandeza) → **quantidade exata na base** → saldo (só nas baixas).

## 5. Schemas

### 5.1. Requests (`schemas/movements.py`)

- `_whole_base_quantity(title, quantity, unit)`: em `WHOLE_QUANTITY_UNITS` com quantidade não inteira → `field_error` em `quantity` "Em g e ml, informe a quantidade sem casas decimais.".
- `_MovementRequest` (`extra="forbid"`): `item_id`, `quantity`, `notes` (sem `unit`; sem `company_id`, `created_by` nem custo de baixa: vêm do token e do livro).
- `_UnitMovementRequest(_MovementRequest)` (Saída, Perda, Ajuste; decisão 41 deixa fardo fora delas): `unit: Unit` e o validador `whole_quantity_in_base_units` (`_whole_base_quantity`). `ProductionUseRequest`, `WasteRequest` e `StockAdjustmentRequest` só trocam a classe base, mantendo campos e validadores.
- `PurchaseRequest(_MovementRequest)`: `movement_type: Literal["purchase"]`, `unit: Unit | None`, `package_id: UUID | None`, `cost: InitialCostRequest` (`unit_price` por unidade digitada ou por fardo; decisões 20 e 41), `reason: OptionalReason`. Validador `unit_or_package`: os dois → `package_id` "Informe a unidade ou o fardo, não as duas."; nenhum → `unit` "Informe a unidade ou o fardo."; com `unit` → `_whole_base_quantity`; com `package_id` e quantidade não inteira → `quantity` "Informe a quantidade de fardos sem casas decimais.".

## 6. Especificação técnica

### 6.1. `units.is_exact_in_base`

`is_exact_in_base(base_quantity, base) -> bool`: em base `un`, `base_quantity == base_quantity.quantize(QUANTITY_PLACES)` (até 3 casas); nas demais, `== to_integral_value()` (g e ml inteiros; decisões 22 e 41). Um fator fracionado (fardo "333,3333 g", ou "2,5005 un") pode dar fração mesmo com fardos inteiros (3 × 333,3333 g = 999,9999 g): a regra recusa, em vez de gravar o resíduo que impediria o "Tudo" de zerar.

### 6.2. `create_movement`

`_input_of(session, ctx, item, payload) -> (unit | None, package | None, factor)`, chamado com o insumo travado (edição de fardo também trava o insumo: o fator lido é o gravado):
- Entrada com `package_id`: `repository.get_package(company_id, item_id, package_id)`; ausente → `package_not_found`; inativo → `package_inactive`; devolve `(None, package, package.factor)`.
- Senão (`payload.unit` garantido pelo schema): `is_compatible(unit, BaseUnit(item.base_unit))` falso → `unit_not_allowed("unit")`; devolve `(unit, None, factor_to_base(unit))`.

Em `create_movement`: `unit, package, factor = await _input_of(...)`; `base_qty = to_base(payload.quantity, factor)`; com fardo e `not is_exact_in_base(base_qty, BaseUnit(item.base_unit))` → `package_quantity_not_exact`; o `StockMovement` leva `input_unit=unit`, `package_id=package.id if package else None`, `applied_factor=factor`.

O resto não muda: `_costs` usa `entry_total(payload.cost, payload.quantity)` (preço × quantidade digitada, aqui fardos); `unit_cost` e o custo médio vêm do total e da quantidade na base; "Última compra" por unidade base; o log `inventory_movement_created` segue sem valores nem textos digitados.

### 6.3. `errors.py`

`package_inactive()`: `ConflictError`, `PACKAGE_INACTIVE`, "Este fardo está inativo. Escolha outro ou reative-o no cadastro do insumo.", `field="package_id"`. `package_quantity_not_exact()`: `_unprocessable("PACKAGE_QUANTITY_NOT_EXACT", "Com este fardo, a quantidade não fecha num valor exato do estoque. Lance pela unidade.", "quantity")`. `package_not_found` já existe (Inventory 04) e vale também para fardo de outro insumo ou empresa.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `unit` sai da base comum para `_UnitMovementRequest`; só a Entrada aceita `package_id` | O schema das baixas e do Ajuste fica igual e recusa `package_id` como campo extra, sem regra nova |
| D2 | Erro de "nenhum dos dois" no campo `unit`; de "os dois" no `package_id` | A tela mostra o erro no seletor de unidade ou fardo, que é um campo só (Transactions 09) |
| D3 | `PACKAGE_NOT_FOUND` sem `field` | Mesmo padrão do `ITEM_NOT_FOUND` (decisão 28); a tela trata pelo código |
| D4 | `PACKAGE_INACTIVE` como `409` com `field` `package_id` | Mesmo status do `ITEM_INACTIVE`; o campo deixa a tela marcar o seletor |
| D5 | O fardo é lido depois da trava do insumo; sem teste de concorrência novo | Edição, inativação e exclusão de fardo também travam o insumo (`services/packages.py`): o fator gravado é sempre o vigente; a ordem de trava já é provada pela Transactions 02 (caso 25) |
| D6 | Exatidão conferida no servidor, não só na tela | O fator pode mudar entre abrir o modal e confirmar; a decisão 22 vale para todo lançamento |
| D7 | O histórico mostra o nome **atual** do fardo | Já é o comportamento de `build_movement_outs`; quantidade e custo da linha não dependem do nome |

## 8. Ajustes em outras specs

- **Transactions 02:** nota de revisão — "A Entrada aceita `package_id` no lugar de `unit` (Transactions 08); `unit` mudou para `_UnitMovementRequest` nas baixas e no Ajuste."
- **Acordo:** decisão 22 revisada e decisão 41 (já aplicado em 2026-10-14).

## 9. Critérios de aceite

- [x] Entrada por fardo grava `package_id`, `applied_factor` igual ao fator do fardo, `input_unit` vazio e a quantidade na base (caso 26).
- [x] Custo médio e última compra do insumo saem certos depois da Entrada por fardo (caso 26).
- [x] Fardo de outro insumo, de outra empresa ou inexistente: `404 PACKAGE_NOT_FOUND`. Fardo inativo: `409 PACKAGE_INACTIVE`. Nada gravado em nenhum dos casos (casos 30 e 31).
- [x] Quantidade fracionada de fardos e fator que dá fração de grama são recusados (casos 29 e 33).
- [x] O estorno de uma Entrada por fardo volta saldo e custos (caso 21 do estorno).
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Insumo base: "Filé mignon" (base g, exibição kg) com 45.500 g a R$ 0,0899/g (fixture `filet`). Fardo "Caixa 12 kg" com fator `12000` (`make_package`). Os corpos com fardo mandam `unit` `null` ou sem `unit`.

**`test_movements_create.py`** (continua a numeração da Transactions 02, que vai até o 25; docstring "Transactions 08 · case NN")

| # | Caso | Esperado |
|---|------|----------|
| 26 | Entrada de 2 "Caixa 12 kg" a `unit_price` 1080.00 | `201`; `quantity` `2.000`, `quantity_unit` `Caixa 12 kg`, `stock_quantity` `24.000`, `unit_cost` `1080.0000`, `total_value` `2160.00`, `balance_after` `69.500`. Linha: `input_unit` nulo, `package_id` da caixa, `applied_factor` `12000.0000`, `quantity` `24000.0000`. `GET /items/{id}`: `average_cost` `89.9345`, `last_purchase_cost` `90.0000`, o fardo com `in_use` `true` |
| 27 | Mesma Entrada por `total_value` 2160.00 | Mesmo resultado do 26 |
| 28 | `unit` e `package_id` juntos; nenhum dos dois | `422 VALIDATION_ERROR`, `field` `package_id` ("Informe a unidade ou o fardo, não as duas.") e `unit` ("Informe a unidade ou o fardo.") |
| 29 | 1.5 caixa | `422 VALIDATION_ERROR`, `field` `quantity`, "Informe a quantidade de fardos sem casas decimais."; `2.000` é aceito |
| 30 | Fardo de outro insumo da empresa A; de um insumo da empresa B; UUID inexistente | `404 PACKAGE_NOT_FOUND` nos três; nenhuma linha gravada |
| 31 | Fardo inativo | `409 PACKAGE_INACTIVE`, `field` `package_id`; nenhuma linha gravada |
| 32 | Insumo inativo com fardo ativo | `409 ITEM_INACTIVE` (vem antes do fardo) |
| 33 | "Pote" com fator `333.3333` (g): 3 potes; insumo de base `un` com "Fardo" de fator `2.5005`: 1 e 2 fardos | `422 PACKAGE_QUANTITY_NOT_EXACT`, `field` `quantity`, nos potes e em 1 fardo; 2 fardos (5,001 un) `201` |
| 34 | `package_id` numa Saída, numa Perda e num Ajuste | `422 VALIDATION_ERROR` nos três |
| 35 | Entrada de 2 caixas; o fator muda para `10000` (`PATCH` do fardo); nova Entrada de 1 caixa | A primeira linha mantém `applied_factor` `12000.0000`; a segunda grava `10000.0000`; saldo final `79.500` |
| 36 | Saída de 500 g (revisão 1) | `stock_quantity` `-0.500` (em kg, a unidade de exibição) |

**`test_movements_reversal.py`**

| # | Caso | Esperado |
|---|------|----------|
| 21 | Estorno da Entrada do caso 26 | `201`; linha do estorno com `quantity` `-2.000`, `quantity_unit` `Caixa 12 kg`, `stock_quantity` `-24.000`; insumo volta a `stock` `45.500`, `average_cost` `89.9000` e `last_purchase_cost` `89.9000` |

**`test_units.py`**

| # | Caso | Esperado |
|---|------|----------|
| — | `is_exact_in_base`: `999.9999` g, `1000` g, `5.001` un, `2.5005` un, `500` ml | `False`, `True`, `True`, `False`, `True` |
