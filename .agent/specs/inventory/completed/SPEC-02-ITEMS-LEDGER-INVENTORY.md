# Inventory 02 — Insumos, fardos e livro-razão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 01 |
| Bloqueia     | Inventory 03, Inventory 04, Inventory 06, Inventory 07 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 1, 3, 4, 5, 9, 10, 11, 12, 14, 15, 16, 18, 20, 23; plano do time ([`README.md`](../../../docs/inventory/README.md)) §3 a §6 e §9 |

> **Revisão 1 (2026-10-07) — auditoria e `is_newly_created` (Inventory 04 §8, aprovada pelo usuário):** (1) o `create_item` (§6.7.1, passo 8) passa `item_id` e `entity_name` ao `audit.record` (revisão 2 da Inventory 01): no registro do insumo, o id e o nome do insumo; em cada fardo, o id do insumo e o nome do fardo (caso 30). (2) Os casos 28 e 49 passam a esperar `is_newly_created` no `ItemOut` (Inventory 04, implementada depois; até lá, sem o campo).

> **Revisão 2 (2026-10-07) — implementação:** (1) **Caso 55:** o insumo inativo passa a ser "Muzzarela": pelos limites do §6.7.4, "Muçarela" × "Mussarela Búfala" dá `similarity` 0,32 e `word_similarity` 0,46 e não avisa; os limites ficam (aprovado). (2) **Caso 28:** os fardos vêm em ordem de nome normalizado (§4.3 e caso 54), "Caixa" antes de "Lata"; o JSON do §4.3 só ilustra. (3) As regras entre campos do `CreateItemRequest` saem com o `field` do campo (`max_stock`, `packages`, `initial_stock.package_index`, `initial_cost`) por `ValidationError` no `model_validator`. (4) Os `422` de negócio (`CATEGORY_INACTIVE`, `UNIT_NOT_ALLOWED`, `INITIAL_COST_REQUIRED`) usam `AppError` 422, como o `password_reused` do `auth`, sem classe nova no `core`. (5) `InventoryItem` ganha os relacionamentos `category` e `packages` (`lazy="raise"`), usados pelo `selectinload` do `get_item`; nada muda no banco.

> **Revisão 3 (2026-10-13) — ADR-001 (Inventory 09):** `valuation_method` saiu do cadastro e do `ItemOut`; `current_cost` virou `average_cost`; entrou `last_purchase_cost`. O cadastro ainda aceita e ignora `valuation_method` até a Inventory 10 estar em produção.

> **Revisão 4 (2026-10-13) — Transactions 01:** linhas do livro-razão ganham `reason`, `notes`, `actor_name` e `balance_after` (migração `04a352bde6ae`); toda gravação passa por `ledger.append`; o saldo é lido da última linha (`balance_after`), não por `SUM`.

> **Revisão 5 (2026-10-22) — Fichas técnicas (Inventory 11):** `ItemOut` ganhou `kind` (`raw` · `semi_prepared`) e `correction_factor` (2 casas, 1,00 a 99,99, visíveis a todos os papéis); `POST /items` aceita `correction_factor` (padrão `1.00`) e recusa `kind` com `422`; a auditoria de criação registra os dois (migração `b22cac0d0741`).

> **Revisão 6 (2026-11-19) — Insumo de revenda (Inventory 24):** `is_resale` no cadastro, na edição e na lista (com filtro); semi-preparado nunca (`CHECK resale_only_raw` e `422 RESALE_NOT_ALLOWED`).

---

## 1. Objetivo

Criar as três tabelas do estoque da fase 1 e o cadastro de insumo:

- **`inventory_items`:** o insumo, com unidade base e de exibição, SKU, faixa de estoque e regra de valoração;
- **`inventory_item_packages`:** os fardos, com fator na unidade base;
- **`stock_movements`:** o livro-razão. O saldo é sempre a soma dos lançamentos, nunca um campo editável; cada lançamento guarda o custo médio após ele (decisão 4).

Rotas: `POST /items` (insumo, fardos e saldo inicial numa transação), `GET /items/{item_id}` (detalhe) e `GET /items/similar` (aviso de nome parecido). O cozinheiro vê tudo sem valores em R$ (decisão 16).

## 2. Escopo

**Dentro:** models, migração (com `pg_trgm`) e triggers do livro-razão (decisão 3); conversão de unidades e fardos (decisão 9), arredondamentos (10), custo médio móvel e última compra (4), faixa de nível (11); `DecimalText` no `core` e a regra de decimais da `api-contract` (18); `item_count` e bloqueio da exclusão de categoria com insumos (`CATEGORY_IN_USE`, previsto na Inventory 01 §8); `router.py` e `schema.py` viram pastas `routers/` e `schemas/` (Inventory 01 D9).

**Fora:** `GET /items` e `/items/summary` (Inventory 03); edição, troca de regra, status, troca de unidade base, exclusão, rotas de fardo e histórico (Inventory 04); lançamentos além do saldo inicial (motor transacional; os tipos já existem no `CHECK`); telas (Inventory 05 a 08).

---

## 3. Arquivos afetados

| Arquivo (`backend/`) | Ação | O quê |
|----------------------|------|-------|
| `alembic/versions/<rev>_inventory_create_items_packages_and_stock_movements.py` | criar | §6.4 |
| `src/main.py` | alterar | Dois routers do inventory (§6.11) |
| `src/core/validators/decimal.py` | criar | `parse_decimal_text` (§6.1) |
| `src/core/validators/types.py`, `__init__.py` | alterar | `DecimalText` e export |
| `src/modules/inventory/constants.py` | alterar | Limites, casas, similaridade (§6.2) |
| `.../units.py` | criar | Unidades e conversão (§6.3) |
| `.../valuation.py` | criar | Arredondamento, custo, faixa (§6.6) |
| `.../dependencies.py` | criar | `InventoryWriterContext` (§6.10) |
| `.../errors.py` | alterar | Códigos novos (§4.5) |
| `.../schema.py → schemas/categories.py` | mover (`git mv`) e alterar | `item_count` |
| `.../schemas/items.py` | criar | §5 |
| `.../router.py → routers/categories.py` | mover (`git mv`) | Sem mudança de rota |
| `.../routers/items.py` | criar | §6.9 |
| `.../services/categories.py` | alterar | `item_count` e `CATEGORY_IN_USE` (§6.8) |
| `.../services/items.py` | criar | §6.7 |
| `.../database/model.py`, `repository.py` | alterar | Três models e funções novas (§6.5) |
| `tests/core/validators/test_decimal.py` | criar | — |
| `tests/modules/inventory/conftest.py` | alterar | Fábricas de insumo e lançamento |
| `tests/modules/inventory/test_units.py`, `test_valuation.py`, `test_item_models.py` (constraints e triggers), `test_items_create.py`, `test_items_read.py` | criar | §10 |
| `tests/modules/inventory/test_categories.py` | alterar | `item_count` e `CATEGORY_IN_USE` (§10.7) |
| `.agent/rules/api-contract.md` | alterar | Decimais (§6.12) |

O `alembic/env.py` não muda (os models ficam no `database/model.py` já registrado). Testes que importam `schema` ou `router` do inventory passam a importar dos caminhos novos; na Inventory 01 só os testes de rota os tocam, pelo `client`, então a expectativa é nenhuma mudança (conferir com `grep` ao mover). **Teste existente que muda:** caso 18 de `test_categories.py` (a lista de campos ganha `item_count`).

---

## 4. Contrato da API

Prefixo `/api/v1/inventory`, `Authorization: Bearer` obrigatório, `Cache-Control: no-store` (Inventory 01).

### 4.1. Unidades, decimais e valores

| Conceito | Valores e formato |
|----------|-------------------|
| `unit` | `kg`, `g`, `l`, `ml`, `un`. Escolhida no cadastro; vira a unidade de **exibição** (a tela mostra "L" para `l`) |
| `base_unit` | `g` (de `kg`/`g`), `ml` (de `l`/`ml`), `un`. Derivada, nunca enviada |
| `valuation_method` | `moving_average` ("Custo médio", padrão) ou `last_purchase` ("Última compra") |
| `stock_level` | `out_of_stock`, `critical`, `low`, `ideal`, `excess` (decisão 11) |
| Decimais | **String** em ponto fixo nos dois sentidos (`"12.500"`), sem expoente nem milhar; número JSON é recusado (§6.1) |

Casas fixas nas respostas: quantidades na unidade de exibição (`stock`, `min_stock`, `max_stock`, `factor_display`) 3 (`"12.000"`); fator do fardo na base (`factor`) 4 (`"1200.0000"`); dinheiro (`stock_value`) 2 (`"129.00"`); custo por unidade de exibição (`current_cost`) 4 (`"10.7500"`).

### 4.2. `POST /items` — admin e estoquista

Exemplo: `name` "Milho em conserva", `sku` "PRD-00124", `category_id`, `description`, `unit` `kg`, `valuation_method` `moving_average`, `min_stock` `"5"`, `max_stock` `"30"`, `packages` `[{ name: "Lata", factor: { quantity: "1.2", unit: "kg" } }, { name: "Caixa", factor: { quantity: "14.4", unit: "kg" } }]`, `initial_stock` `{ quantity: "10", package_index: 0 }`, `initial_cost` `{ total_value: "129.00" }`.

| Campo | Obrigatório | Regra |
|-------|-------------|-------|
| `name` | Sim | `clean_name` (Inventory 01 §6.2); 2 a 120 caracteres |
| `sku` | Não | Espaços nas pontas saem; vazio vira `null`; até 40 caracteres de `A–Z a–z 0–9 . _ / -` e espaço |
| `category_id` | Sim | Categoria da empresa, ativa |
| `description` | Não | Aparada; vazio vira `null`; até 1000 caracteres |
| `unit` | Sim | Um dos cinco (§4.1) |
| `valuation_method` | Sim | `moving_average` ou `last_purchase`; o estoquista também escolhe (decisão 23) |
| `min_stock`, `max_stock` | Sim | Decimais em `unit`, até 3 casas, de 0 a 999999.999; `max_stock > min_stock` |
| `packages` | Não (`[]`) | Até 20. `name` com `clean_name`, 1 a 60 caracteres, único na lista sem diferenciar maiúsculas e acentos. `factor.quantity` > 0, até 3 casas, até 99999.999; `factor.unit` da mesma grandeza da base (`un` só com `un`) |
| `initial_stock` | Sim | `quantity` de 0 a 999999.999, até 3 casas, e **exatamente um** entre `unit` (da mesma grandeza) e `package_index` (posição em `packages`) |
| `initial_cost` | Sim se `initial_stock.quantity > 0`; proibido se `= 0` | **Exatamente um** entre `total_value` (> 0, 2 casas, até 99999999.99) e `unit_price` (> 0, 4 casas, até 99999.9999, por unidade de `initial_stock`: por kg, por lata) |

`201` `SuccessResponse[ItemOut]` (§4.3) com o saldo já lançado. No exemplo: 10 latas × 1.200 g = 12.000 g, R$ 129,00; custo de R$ 0,01075000 por grama (`"current_cost": "10.7500"` por kg); `"stock": "12.000"`, `"stock_value": "129.00"`, `stock_level` `ideal` (12 kg entre 5 e 30).

### 4.3. `GET /items/{item_id}` — todos os papéis

`200` `SuccessResponse[ItemOut]`: `id`, `name`, `sku`, `description`, `category` (`{ id, name, is_active }`), `unit`, `base_unit`, `valuation_method`, `min_stock`, `max_stock`, `stock`, `stock_level`, `current_cost`, `stock_value`, `is_active`, `packages` (`{ id, name, factor, factor_display, is_active, in_use }`), `created_at`, `updated_at`. Ex.: lata `factor "1200.0000"`, `factor_display "1.200"`, `in_use true`.

- `current_cost` e `stock_value` são `null` para o **cozinheiro** (decisão 16). Para os outros: `current_cost` é `null` só sem custo conhecido (insumo sem lançamento); `stock_value` é `"0.00"` com saldo zero.
- `packages` em ordem de nome normalizado, ativos e inativos; `in_use` diz se algum lançamento usa o fardo (tela de detalhe, Inventory 08).
- Inexistente ou de outra empresa: `404 ITEM_NOT_FOUND`; insumo inativo é lido normalmente.

### 4.4. `GET /items/similar` — todos os papéis

`name` (obrigatório, 1 a 120 caracteres depois de `clean_name`) e `exclude_item_id` (opcional; tira o próprio insumo, edição da Inventory 08). `200` `SuccessResponse[list[SimilarItemOut]]` (`id`, `name`, `is_active`, `is_exact`), **até 5**, sem paginação (limite fixo, `api-contract` §4.7).

- `is_exact`: nome normalizado idêntico; o cadastro com esse nome é bloqueado (`409 ITEM_ALREADY_EXISTS`).
- Entram ativos e **inativos** (decisão 14): a tela sugere reativar.
- Critério e ordem no §6.7.4. Nome normalizado com menos de 3 caracteres devolve `[]`.

### 4.5. Códigos de erro novos — `inventory/errors.py`

| Código | Status | Mensagem (tela) | `field` | Onde |
|--------|--------|-----------------|---------|------|
| `ITEM_NOT_FOUND` | `404` | "Insumo não encontrado." | — | `GET /items/{item_id}` |
| `ITEM_ALREADY_EXISTS` | `409` | Ativo: "Já existe um insumo com este nome." · Inativo: "Já existe um insumo inativo com este nome. Reative-o em vez de cadastrar outro." | `name` | `POST /items` |
| `SKU_ALREADY_EXISTS` | `409` | "Este SKU já está em uso em outro insumo." | `sku` | `POST /items` |
| `CATEGORY_NOT_FOUND` | `404` | "Categoria não encontrada." (já existe) | `category_id` | `POST /items`, categoria inexistente ou de outra empresa |
| `CATEGORY_INACTIVE` | `422` | "Esta categoria está inativa. Escolha outra ou reative-a." | `category_id` | `POST /items` |
| `UNIT_NOT_ALLOWED` | `422` | "Esta unidade não combina com a unidade de medida do insumo." | `initial_stock.unit` ou `packages.{i}.factor.unit` | `POST /items` |
| `INITIAL_COST_REQUIRED` | `422` | "Informe o custo do estoque inicial." | `initial_cost` | `POST /items` |
| `CATEGORY_IN_USE` | `409` | "Esta categoria tem insumos vinculados e não pode ser excluída. Inative-a." | — | `DELETE /categories/{category_id}` |

Validações de formato (tipos, casas, limites, mínimo ≥ máximo, fardo repetido no corpo, `initial_cost` com estoque zero, `package_index` fora da lista) são `422 VALIDATION_ERROR` do schema, com o campo em `details`.

### 4.6. Mudanças nas rotas de categoria (Inventory 01)

`CategoryOut` ganha `item_count` (insumos da categoria, ativos e inativos), em toda rota que o devolve, inclusive `created` das sugeridas (sempre `0`). `DELETE /categories/{category_id}` com insumos: `409 CATEGORY_IN_USE`, nada apagado, sem auditoria.

---

## 5. Schemas — `inventory/schemas/items.py`

Tipos anotados (`Annotated[Decimal, DecimalText, Field(...)]`):

| Tipo | Regra |
|------|-------|
| `Quantity` | 0 a 999999.999, 3 casas |
| `PositiveFactor` | > 0, até 99999.999, 3 casas |
| `Money` | > 0, até 99999999.99, 2 casas |
| `UnitPrice` | > 0, até 99999.9999, 4 casas |
| `ItemName`, `PackageName` | `clean_name` + 2 a 120 / 1 a 60 caracteres |

Enums (`StrEnum`): `Unit` (`kg`, `g`, `l`, `ml`, `un`), `BaseUnit` (`g`, `ml`, `un`), `ValuationMethod`, `StockLevel`. Todas as entradas com `extra="forbid"`.

| Schema | Campos e validações |
|--------|---------------------|
| `UnitQuantity` | `quantity: PositiveFactor`, `unit: Unit` |
| `PackageRequest` | `name: PackageName`, `factor: UnitQuantity` |
| `InitialStockRequest` | `quantity: Quantity`, `unit: Unit \| None`, `package_index: int ≥ 0 \| None`; exatamente um de `unit`/`package_index` ("Informe a unidade ou o fardo do estoque inicial.") |
| `InitialCostRequest` | `total_value: Money \| None`, `unit_price: UnitPrice \| None`; exatamente um ("Informe o valor total ou o preço por unidade.") |
| `CreateItemRequest` | `name`, `sku` (`blank_to_none`, até 40, `SKU_PATTERN`), `category_id`, `description` (`blank_to_none`, até 1000), `unit`, `valuation_method`, `min_stock`, `max_stock`, `packages` (até 20, `[]`), `initial_stock`, `initial_cost` (opcional). Validadores: `max_stock > min_stock` (`max_stock`); nomes de fardo únicos por `normalize_name` (`packages`); `package_index < len(packages)` (`initial_stock.package_index`); sem `initial_cost` com `initial_stock.quantity == 0` (`initial_cost`) |
| `CategoryRefOut` | `id`, `name`, `is_active` |
| `PackageOut` | `id`, `name`, `factor` (base, 4 casas), `factor_display` (exibição, 3), `is_active`, `in_use` |
| `ItemOut` | Campos do §4.3 |
| `SimilarItemsQuery` | `name` (`clean_name`, 1 a `ITEM_NAME_MAX_LENGTH`), `exclude_item_id` |
| `SimilarItemOut` | `id`, `name`, `is_active`, `is_exact` |

- `DecimalText` (§6.1) roda antes da validação de `Decimal`, então `decimal_places` e os limites valem: `"1.2345"` com 3 casas é `422` (conferido).
- Mensagens dos `model_validator` aparecem na tela (`details`), por isso em PT-BR, como os validadores do `core`.
- O `ItemOut` é montado pelo service com os decimais já em casas fixas (`valuation.py`); o Pydantic serializa `Decimal` como string e mantém as casas (`Decimal("1.20")` → `"1.20"`, conferido).
- `CategoryOut` (`schemas/categories.py`) ganha `item_count: int`.

---

## 6. Especificação técnica

### 6.1. `core/validators/decimal.py` e `DecimalText`

**Conferido** com script descartável (Pydantic 2.13.5, 2026-10-07): número JSON grande passa por `float` e perde precisão (`12345678901234567.123` → `12345678901234568`), mesmo com `strict=True`; `"1e3"` é aceito como `Decimal('1E+3')`; `"1,5"` dá `decimal_parsing`; `"NaN"` e `"Infinity"` dão `finite_number`.

`parse_decimal_text(value)` aceita só `str`, aparada, que case `-?\d+(\.\d+)?` (`fullmatch`); senão `ValueError` ("Envie o número como texto, por exemplo \"12.5\"." / "Use apenas dígitos e ponto decimal, por exemplo \"12.5\"."). `DecimalText = BeforeValidator(parse_decimal_text)` em `core/validators/types.py`. Genérico, por isso no `core` (não importa de `modules/`).

### 6.2. `inventory/constants.py` (acréscimos)

`ITEM_NAME_MAX_LENGTH = 120`, `SKU_MAX_LENGTH = 40`, `SKU_PATTERN = r"^[A-Za-z0-9 ._/-]+$"`, `DESCRIPTION_MAX_LENGTH = 1000`, `PACKAGE_NAME_MAX_LENGTH = 60`, `PACKAGES_PER_ITEM_MAX = 20`; casas: `QUANTITY_PLACES = 0.001` (digitadas e exibidas), `BASE_PLACES = 0.0001` (base e fatores), `MONEY_PLACES = 0.01`, `UNIT_COST_PLACES = 0.00000001` (custo por unidade base, plano §5), `DISPLAY_COST_PLACES = 0.0001`; `CRITICAL_RATIO = 0.5` (decisão 11); `SIMILARITY_MIN = 0.4`, `WORD_SIMILARITY_MIN = 0.8` (§6.7.4, calibrados em 2026-10-07), `SIMILAR_ITEMS_LIMIT = 5`, `SIMILAR_MIN_NORMALIZED_LENGTH = 3`.

### 6.3. `inventory/units.py`

`UNIT_TO_BASE`: `kg → (g, 1000)`, `g → (g, 1)`, `l → (ml, 1000)`, `ml → (ml, 1)`, `un → (un, 1)`. Funções: `base_unit_of(unit)`, `is_compatible(unit, base)`, `factor_to_base(unit)`, `to_base(quantity, factor)` (`quantity × factor`, meio para cima em 4 casas, decisão 10) e `to_display(base_quantity, unit)` (base ÷ fator da unidade, 3 casas).

Conversão entre grandezas não existe (plano §4): `kg` num insumo de base `un` é `UNIT_NOT_ALLOWED`, inclusive o fator do fardo ("Caixa contém 12 un" vale para base `un`; "Saco contém 5 kg", não).

### 6.4. Migração — `<rev>_inventory_create_items_packages_and_stock_movements.py`

Autogenerate (`-m "inventory: create items, packages and stock movements"`) revisado pela skill `migration`, mais à mão no `upgrade`: `CREATE EXTENSION IF NOT EXISTS pg_trgm`; depois das tabelas, a função `stock_movements_guard_delete()` e três triggers: `stock_movements_no_update` (`BEFORE UPDATE`, por linha) e `stock_movements_no_truncate` (`BEFORE TRUNCATE`, por comando), ambos com `inventory_block_mutation()` (da Inventory 01), e `stock_movements_delete_only_by_item_cascade` (`BEFORE DELETE`, por linha) com a nova função. A função lança `'DELETE on stock_movements is not allowed: append-only table'` se o insumo de `OLD.item_id` ainda existe: só o cascade da exclusão do insumo (recém-criado, plano §7) chega com o insumo já apagado.

- O `downgrade()` desfaz na ordem inversa: triggers, função, tabelas e `DROP EXTENSION IF EXISTS pg_trgm` (nasce aqui e só esta migração a usa).
- **Conferido** com teste descartável no Postgres 16 local (2026-10-07), numa transação revertida: o `DELETE` em cascata do insumo passa pelo trigger e apaga também um estorno junto com o lançamento original (FK para a própria tabela); a FK `package_id` sem `ON DELETE` (`NO ACTION`) não atrapalha o cascade e barra a exclusão direta de fardo usado; dois lançamentos da mesma transação têm o **mesmo** `created_at` (`now()` é o início da transação), por isso a ordem vem de `entry_number` (§6.5).
- `CREATE EXTENSION` no Neon: está na lista suportada; a suíte completa sem `TEST_DB` roda as migrações numa branch do Neon e confirma (critério de aceite).

### 6.5. `inventory/database/model.py` e `repository.py`

**`InventoryItem`** (`inventory_items`; mixins UUID, timestamp, tenant e audit): constraints `uq_inventory_items_company_normalized_name`, `uq_inventory_items_company_normalized_sku`, `CHECK` `base_unit_valid` (`g`, `ml`, `un`), `unit_matches_base` (g: kg/g; ml: l/ml; un: un), `valuation_method_valid`, `min_stock_not_negative`, `max_stock_above_min`, `name_not_blank`. Colunas: `category_id` (FK `inventory_categories`, `RESTRICT`, indexada), `name`, `normalized_name` (120), `sku`, `normalized_sku` (`casefold`, 40), `description` (`Text`), `base_unit`, `unit` (exibição, decisão 9; `String(2)`), `valuation_method` (20), `min_stock` e `max_stock` (`Numeric(14,4)`, na base), `is_active` (`server_default true`).

**`InventoryItemPackage`** (`inventory_item_packages`): `uq_inventory_item_packages_item_normalized_name` `(item_id, normalized_name)`, `CHECK factor > 0`; `item_id` (FK `CASCADE`, indexada), `name`, `normalized_name` (60), `factor` (`Numeric(14,4)`, base por fardo), `is_active`.

**`MovementType`:** `initial_balance`, `reversal`, `purchase`, `production_use`, `waste`, `stock_adjustment`.

**`StockMovement`** (`stock_movements`, linha do livro-razão, só inserção: UPDATE, TRUNCATE e DELETE direto são recusados por trigger): `CHECK`s `movement_type_valid`, `quantity <> 0`, `applied_factor > 0`, `unit_or_package` (`(input_unit IS NULL) <> (package_id IS NULL)`), `input_unit_valid`; índice `ix_stock_movements_item_entry (item_id, entry_number)`. Colunas: `entry_number` (`BIGINT GENERATED ALWAYS AS IDENTITY`, único), `item_id` (FK `CASCADE`), `movement_type` (30), `reversal_of_id` (FK própria), `input_quantity` (`Numeric(14,3)`, como digitado, com sinal), `input_unit`, `package_id` (FK, `NO ACTION`), `applied_factor` (`Numeric(14,4)`, snapshot, plano §4), `quantity` (`Numeric(20,4)`, base, com sinal), `total_value` (`Numeric(14,2)`, com o sinal de `quantity`), `unit_cost` (`Numeric(20,8)`, `total_value / quantity`), `average_cost_after` (`Numeric(20,8)`, decisão 4), `lot_id` (UUID, motor transacional), `device_id` (100; decisão 15, vazio na fase 1), `created_at`.

**Precisões.** O plano (§9) usa `NUMERIC(14,4)` como exemplo; aqui as colunas acompanham os limites de entrada do §4.2: até 999999,999 unidades × fator de fardo de até 99.999,999 kg = 10¹⁴ g, daí `quantity` `NUMERIC(20,4)`; custo por unidade base com 8 casas e 12 dígitos inteiros (`NUMERIC(20,8)`). **`entry_number`** ordena o livro-razão: `created_at` empata dentro da mesma transação (§6.4).

Repository (todas filtram por `company_id`; nenhuma faz `commit`):

| Função | O que faz |
|--------|-----------|
| `get_category` (Inventory 01) | Ganha `for_share=False`, que aplica `FOR SHARE` (§6.7.1) |
| `get_item(..., for_update=False)` | Por id e empresa, com `selectinload` de fardos e categoria |
| `find_item_by_normalized_name`, `find_item_by_normalized_sku` | Mensagem do `409` |
| `add_item`, `add_package`, `add_movement` | `add` + `flush` |
| `get_stock_snapshots(..., item_ids) -> dict[uuid, StockSnapshot]` | Por insumo: `balance` (`SUM(quantity)`), `average_cost` (`average_cost_after` do maior `entry_number`) e `last_purchase_cost` (`unit_cost` do maior `entry_number` entre `initial_balance`/`purchase` **sem estorno** apontando para ele). Em lote, para a Inventory 03 |
| `packages_in_use(..., package_ids) -> set` | Fardos citados em algum lançamento |
| `find_similar_items(..., normalized_name, exclude_item_id, limit)` | §6.7.4 |
| `count_items_by_category(..., category_ids) -> dict` | Para o `item_count` |

`StockSnapshot`: `dataclass(frozen=True)` com `balance`, `average_cost` e `last_purchase_cost` (`Decimal`, base; os dois últimos `None` se desconhecidos).

### 6.6. `inventory/valuation.py`

Funções puras, sem banco:

- `round_half_up(value, places)`.
- `entry_total(cost, input_quantity)`: `total_value` como digitado, ou `unit_price × quantidade digitada`, em 2 casas (decisão 10).
- `unit_cost(total_value, base_quantity)`: `total ÷ quantidade`, 8 casas.
- `moving_average_after(balance, average, quantity, total_value)` (decisão 4): sem saldo (`balance <= 0`) ou sem custo, a entrada define o custo (`unit_cost`); senão `(balance × average + total_value) ÷ (balance + quantity)`, 8 casas.
- `current_cost(method, snapshot)`: `average_cost` no custo médio, `last_purchase_cost` na última compra.
- `stock_value(balance, cost)`: `0.00` com `balance <= 0` ou sem custo; senão `balance × cost`, 2 casas.
- `stock_level(balance, minimum, maximum)` (decisão 11, nesta ordem): `balance <= 0` → `out_of_stock`; `<= minimum × CRITICAL_RATIO` → `critical`; `< minimum` → `low`; `> maximum` → `excess`; senão `ideal`.

O exemplo do plano (§5), coberto pelo caso 08: saldo inicial de 20.000 g por R$ 900,00 (R$ 0,04500000/g); saída de 9.000 g (sobram 11.000 g); entrada de 4.000 g por R$ 200,00 → (11.000 × 0,045 + 200) ÷ 15.000 = R$ 0,04633333/g, estoque de R$ 695,00. Na fase 1 só existe o saldo inicial, então `average_cost_after = unit_cost`; a função geral já fica pronta e testada para o motor transacional. O arredondamento do custo em 8 casas pode deixar diferenças de centavo no valor do estoque (R$ 687,49995 vira R$ 687,50): aceito e documentado.

### 6.7. `inventory/services/items.py`

#### 6.7.1. `create_item(session, ctx, payload) -> ItemOut`

Uma transação; `commit` só no fim.

1. **Unidades.** `base = base_unit_of(unit)`. Cada `packages[i].factor.unit` e o `initial_stock.unit` precisam ser compatíveis com `base`, senão `UNIT_NOT_ALLOWED` com o `field` do item.
2. **Custo.** `initial_stock.quantity > 0` sem `initial_cost` → `INITIAL_COST_REQUIRED` (o contrário já foi barrado pelo schema).
3. **Categoria.** `get_category(..., for_share=True)` (`FOR SHARE`, para não sumir até o `commit`): ausente → `CATEGORY_NOT_FOUND` (`field: "category_id"`); inativa → `CATEGORY_INACTIVE`.
4. **Duplicidade.** Nome normalizado igual → `ITEM_ALREADY_EXISTS` (mensagem de ativo ou inativo); `sku` informado igual → `SKU_ALREADY_EXISTS`.
5. **Insumo.** Grava com mínimo e máximo na base (`to_base(min_stock, factor_to_base(unit))`) num `begin_nested()`. Corrida em `uq_..._normalized_name` vira `ITEM_ALREADY_EXISTS`; em `uq_..._normalized_sku`, `SKU_ALREADY_EXISTS`; na FK da categoria (apagada entre a checagem e o insert), `CATEGORY_NOT_FOUND`.
6. **Fardos.** Cada um com `factor = to_base(factor.quantity, factor_to_base(factor.unit))`.
7. **Saldo inicial,** só com `initial_stock.quantity > 0`: `applied_factor` = fator do fardo indicado ou `factor_to_base(initial_stock.unit)`; `quantity = to_base(initial_stock.quantity, applied_factor)`; `total_value = entry_total(...)`; `unit_cost = unit_cost(total_value, quantity)`; `average_cost_after = moving_average_after(0, None, quantity, total_value)`; `movement_type = initial_balance`, com `input_quantity` e `input_unit` ou `package_id`. Sem trava de linha: o insumo acabou de nascer nesta transação (a decisão 20 vale a partir da Inventory 04).
8. **Auditoria:** `create` do insumo, com snapshot de `name`, `sku`, `category_id`, `description`, `base_unit`, `unit`, `valuation_method`, `min_stock`, `max_stock` (base) e `is_active`; um `create` por fardo, com `item_id`, `name`, `factor` e `is_active`; decimais e UUIDs como string. O saldo inicial vai para o livro-razão, **não** para a auditoria (plano §8).
9. **Fim.** `commit`, log `inventory_item_created company_id=… item_id=… user_id=… packages=N has_initial_balance=…` e devolve `get_item_out(...)` (§6.7.3).

#### 6.7.2. `get_item_out(session, ctx, item_id) -> ItemOut`

Lê com `get_item` (ausente → `ITEM_NOT_FOUND`), busca `get_stock_snapshots([item_id])` e `packages_in_use(...)` e monta: quantidades com `to_display`; `factor` com 4 casas e `factor_display = to_display(factor, unit)`; `stock_level` calculado na base; `current_cost` por unidade de exibição (custo base × `factor_to_base(unit)`, 4 casas); `stock_value` pela §6.6. Para cozinheiro, `current_cost` e `stock_value` saem `None`; a regra fica em `_can_view_costs(ctx)`, reaproveitada pela Inventory 03.

#### 6.7.3. Resposta do cadastro

O `create_item` monta a resposta pelo mesmo `get_item_out`, depois do `commit`: o `POST` e o `GET` nunca divergem.

#### 6.7.4. `find_similar(session, ctx, query) -> list[SimilarItemOut]`

`q = normalize_name(query.name)`; com menos de 3 caracteres, `[]`. Senão, consulta em `inventory_items` da empresa (sem `exclude_item_id`) com `normalized_name = :q OR similarity(normalized_name, :q) >= 0.4 OR word_similarity(:q, normalized_name) >= 0.8 OR word_similarity(normalized_name, :q) >= 0.8`. **Ordem:** idêntico primeiro, depois o maior dos três índices, depois `normalized_name`; limite 5. **Sem índice GIN:** o filtro por `company_id` reduz a busca a algumas centenas de linhas; índice trigram quando o volume pedir.

**Limites calibrados** com teste descartável no Postgres 16 local (2026-10-07) (`similarity` / `word_similarity` → avisa?): mussarela × mucarela 0,462 / 0,462 sim; muzzarela × mussarela 0,429 / 0,429 sim; mussarela × queijo mussarela 0,588 / 1,000 sim; milho × milho em conserva 0,333 / 1,000 sim (palavra); azeite × azeitona 0,455 / 0,714 sim; cebola × cebolinha 0,417 / 0,714 sim; carne moida × carne seca 0,353 / 0,500 não; file mignon × file de frango 0,238 / 0,417 não; tomate × batata 0 / 0 não. Avisar em "azeite × azeitona" é aceitável: o aviso não bloqueia (plano §3).

### 6.8. `services/categories.py` (alterações)

- **`item_count`:** toda resposta com `CategoryOut` o preenche com `count_items_by_category`, numa consulta por página, nunca uma por linha.
- **`delete_category`:** trava a categoria; com `count_items_by_category > 0`, lança `CATEGORY_IN_USE` sem auditoria; senão segue como na Inventory 01. Se um insumo for criado entre a contagem e o `DELETE`, a FK `RESTRICT` levanta `IntegrityError` com `fk_inventory_items_category_id_inventory_categories`, que também vira `CATEGORY_IN_USE` (em tese não acontece: o cadastro trava a categoria com `FOR SHARE`, §6.7.1, e a exclusão espera).

### 6.9. Routers

- **`routers/categories.py`:** o `router.py` da Inventory 01 movido com `git mv`, mesmo `prefix="/api/v1/inventory"` e rotas.
- **`routers/items.py`:** `APIRouter(prefix="/api/v1/inventory", tags=["inventory"])` com `GET /items/similar` (`CurrentContext`, `SimilarItemsQuery`), `POST /items` (`201`, `InventoryWriterContext`, `CreateItemRequest`) e `GET /items/{item_id}` (`CurrentContext`), todas com `SuccessResponse[...]`. `/items/similar` antes de `/items/{item_id}` (`api-contract` §1.4); a Inventory 03 acrescenta `/items` e `/items/summary`, também antes.

### 6.10. `inventory/dependencies.py`

`InventoryWriterContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))]`; fica no `inventory`, como pede o `auth` (aliases de combinação de papéis ficam no módulo que os usa).

### 6.11. `main.py`

Registra `inventory_categories_router` e `inventory_items_router` no lugar do único da Inventory 01. `NO_STORE_PREFIXES` não muda.

### 6.12. Regra `api-contract.md`

- **§3 (Corpo de sucesso)** ganha: "**Decimais** (quantidade, dinheiro, custo): string em ponto fixo nos dois sentidos (`"1234.500"`), sem expoente nem separador de milhar. A entrada recusa número JSON, porque o Pydantic converte números grandes por `float` e perde precisão (conferido em 2026-10-07). Use `Annotated[Decimal, DecimalText, Field(...)]` (`core/validators`). A saída tem casas fixas por tipo de valor, definidas na spec. O frontend valida com `z.string()` e não faz conta com `Number`."
- **§4, item 7** (Inventory 01) passa a cobrir também resultado com limite fixo pequeno: "... em rota própria (`/{recursos}/options`), **ou resultado com limite fixo declarado na spec** (ex.: até 5 nomes parecidos em `/items/similar`, Inventory 02)."
- **§9:** sai a linha "Números decimais"; a seção fica sem pendências ("Nenhuma no momento").
- **Exceção do trigger:** nenhuma mudança; vale a revisão 1 da Inventory 01 (`ProgrammingError`).

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Valores dos enums em minúsculas (`initial_balance`, `moving_average`, `kg`); os nomes do acordo (decisão 1) viram os nomes dos membros Python | Padrão do projeto (`"admin"`, `"active"`); o acordo fixou os conceitos, não a grafia |
| D2 | `DecimalText` recusa número JSON e expoente | Precisão (conferido) e um só formato entre frontend e backend |
| D3 | Precisões maiores que as do plano (`quantity` 20,4; custos 20,8) com limites de entrada | Nenhuma combinação válida de entrada estoura uma coluna |
| D4 | Saldo inicial por fardo referenciado pela posição (`package_index`) na lista do mesmo corpo | O fardo ainda não tem id; a posição é inequívoca |
| D5 | Custo inicial maior que zero | Plano §5 ("o estoque nasce valorado"); zero esconderia esquecimento |
| D6 | `initial_cost` com estoque zero é recusado (`422`), não ignorado | Evita a ilusão de que um custo foi gravado |
| D7 | Respostas em unidade de exibição e casas fixas; nenhuma conta no frontend (decisão 24) | O frontend só formata |
| D8 | `entry_number` (identity) ordena o livro-razão | `created_at` empata na mesma transação (conferido) |
| D9 | Similaridade sem índice GIN, com `similarity ≥ 0,4` ou `word_similarity ≥ 0,8` nos dois sentidos | Calibrado (§6.7.4); volume por empresa pequeno |
| D10 | `FOR SHARE` na categoria durante o cadastro | Fecha a corrida com a exclusão da categoria sem bloquear outros cadastros |
| D11 | `GET /items/{item_id}` traz os fardos com `in_use` | A tela de detalhe precisa disso e evita uma rota a mais |
| D12 | SKU com caracteres restritos e comparação por `casefold` | Código interno legível; "prd-1" e "PRD-1" são o mesmo |

---

## 8. Ajustes em outras specs

- **Inventory 01:** caso 18 passa a incluir `item_count`; o §4.7 deixa de apontar o bloqueio como futuro. Nota na Inventory 01 ao concluir esta spec: "Revisão N — `item_count` e `CATEGORY_IN_USE` entregues pela Inventory 02".
- **Inventory 03:** reaproveita `get_stock_snapshots`, `_can_view_costs`, `to_display`, `current_cost`, `stock_value` e `stock_level`, sem duplicar a regra.
- **Inventory 04:** o "recém-criado" (decisão 12) é calculado sobre `movement_type IN ('initial_balance', 'reversal')`; o estorno grava `quantity` e `total_value` negativos e `average_cost_after` nulo quando o saldo volta a zero.

---
## 9. Critérios de aceite

- [x] A migração cria a extensão, as três tabelas, a função e os três triggers do livro-razão; `upgrade` → `downgrade -1` → `upgrade` e `alembic check` passam no banco local.
- [x] `UPDATE`, `TRUNCATE` e `DELETE` direto em `stock_movements` falham; apagar o insumo apaga os lançamentos e os fardos em cascata.
- [x] `POST /items` grava insumo, fardos, saldo inicial e auditoria numa transação, com as conversões e arredondamentos do §6; qualquer erro não deixa nada gravado.
- [x] Estoquista cadastra; cozinheiro recebe `403`; cozinheiro lê o detalhe com `current_cost` e `stock_value` nulos.
- [x] Nenhuma rota lê, cita ou grava dado de outra empresa (insumo `404`; categoria de outra empresa no cadastro `404`).
- [x] Nome e SKU duplicados geram `409`, inclusive na corrida.
- [x] `GET /items/similar` segue o §6.7.4 nos pares calibrados.
- [x] Decimais entram e saem como string em casas fixas; número JSON é `422`.
- [x] Categoria com insumos não é excluída (`CATEGORY_IN_USE`) e o `item_count` aparece nas respostas de categoria.
- [x] A regra `api-contract.md` foi atualizada (§6.12).
- [x] Suíte completa verde, com a rodada final **sem** `TEST_DB` (migrações e `pg_trgm` no Neon).

## 10. Casos de teste

**Fixtures (`conftest.py`, acréscimos).**
- `make_item(company, category, **overrides)`: insere insumo direto no banco.
- `add_movement(item, **fields)`: insere lançamento direto, para os casos de custo.
- `item_payload(**overrides)`: monta o corpo do §4.2 com uma categoria ativa de A.

Testes que esperam erro do banco usam `begin_nested()` (Inventory 01 §10).

### 10.1. `tests/core/validators/test_decimal.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `"12.500"`, `" 3 "`, `"-1.5"` | `Decimal` exato |
| 02 | `12.5` (float), `12` (int) | `ValueError` com a mensagem de texto |
| 03 | `"1e3"`, `"1,5"`, `"1.2.3"`, `""`, `"NaN"` | `ValueError` |
| 04 | Modelo com `Annotated[Decimal, DecimalText, Field(decimal_places=3)]` e `"1.2345"` | `ValidationError` (`decimal_max_places`) |

### 10.2. `test_units.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 05 | `base_unit_of` dos cinco | `kg`/`g` → `g`; `l`/`ml` → `ml`; `un` → `un` |
| 06 | `is_compatible(kg, ml)`, `is_compatible(un, g)`, `is_compatible(l, ml)` | `False`, `False`, `True` |
| 07 | `to_base(1.2, 1000)`, `to_base(2.333, 1200.5)`, `to_display(45500, kg)`, `to_display(1234.5678, kg)` | `1200.0000`, `2800.7665`, `45.500`, `1.235` |

### 10.3. `test_valuation.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 08 | Exemplo do plano com custo médio móvel (§6.6) | Custo após a entrada `0.04633333`; `stock_value(15000, …)` = `695.00` |
| 09 | `entry_total` com `unit_price 45.00` e `1.537` kg; com `total_value 129.00` | `69.17`; `129.00` |
| 10 | `unit_cost(129.00, 12000)` | `0.01075000` |
| 11 | `moving_average_after` com saldo `0` e com média `None` | Igual ao custo da entrada |
| 12 | `stock_level` com mínimo 5000 e máximo 30000: saldos 0, 1500, 2500, 2501, 4999, 5000, 30000, 30001 | `out_of_stock`, `critical`, `critical`, `low`, `low`, `ideal`, `ideal`, `excess` |
| 13 | `stock_level` com mínimo 0 e saldo 0,5 | `ideal` |
| 14 | `stock_value` com saldo 0 e com custo `None` | `0.00` |

### 10.4. `test_item_models.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 15 | Dois insumos da mesma empresa com o mesmo `normalized_name`; mesmo nome em empresas diferentes | `IntegrityError` (`uq_inventory_items_company_normalized_name`); aceito |
| 16 | Dois insumos com o mesmo `normalized_sku`; dois com `sku` nulo | `IntegrityError` (`uq_inventory_items_company_normalized_sku`); aceito |
| 17 | `base_unit = 'g'` com `unit = 'l'`; `max_stock = min_stock` | `IntegrityError` com `ck_inventory_items_unit_matches_base`; com `ck_inventory_items_max_stock_above_min` |
| 18 | Fardo com fator 0; duas com o mesmo nome normalizado no mesmo insumo | `ck_inventory_item_packages_factor_positive`; `uq_inventory_item_packages_item_normalized_name` |
| 19 | Lançamento com `input_unit` **e** `package_id`; sem nenhum dos dois; `quantity = 0` | `ck_stock_movements_unit_or_package`; o mesmo; `ck_stock_movements_quantity_not_zero` |
| 20 | `UPDATE stock_movements SET quantity = 1` | `ProgrammingError` "UPDATE on stock_movements is not allowed" |
| 21 | `DELETE FROM stock_movements WHERE id = ...` com o insumo existente | `ProgrammingError` "DELETE on stock_movements is not allowed" |
| 22 | `TRUNCATE stock_movements` | `ProgrammingError` |
| 23 | `DELETE` do insumo com fardo, saldo inicial e um estorno | Insumo, fardo e os dois lançamentos apagados |
| 24 | `DELETE` direto de fardo citada por lançamento | `IntegrityError` (FK de `package_id`) |
| 25 | Dois lançamentos na mesma transação | `entry_number` crescente na ordem do insert |
| 26 | Apagar categoria com insumo direto no banco | `IntegrityError` (FK `RESTRICT`) |

### 10.5. `test_items_create.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 27 | Sem token; cozinheiro | `401`; `403 FORBIDDEN_ROLE` |
| 28 | Admin com o corpo do §4.2 | `201`; resposta igual ao exemplo do §4.3 (valores, casas e `in_use` da Lata `true`, da Caixa `false`) |
| 29 | Banco depois do 28 | Insumo com `base_unit = 'g'`, `unit = 'kg'`, `min_stock = 5000.0000`, `max_stock = 30000.0000`; fardos com fatores `1200.0000` e `14400.0000`; um lançamento `initial_balance` com `input_quantity = 10.000`, `package_id` da Lata, `applied_factor = 1200.0000`, `quantity = 12000.0000`, `total_value = 129.00`, `unit_cost = average_cost_after = 0.01075000`, `created_by` e `company_id` do token, `device_id` e `lot_id` nulos |
| 30 | Auditoria depois do 28 | Um `create` de insumo e dois `create` de fardo, com `actor_name` do admin; nenhum registro do saldo inicial |
| 31 | Estoquista cadastra com `valuation_method = last_purchase` | `201` com a regra escolhida (decisão 23) |
| 32 | `initial_stock` `{"quantity": "1.5", "unit": "kg"}` e `initial_cost` `{"unit_price": "45.00"}` em insumo `kg` | `quantity = 1500.0000`, `total_value = 67.50`, `current_cost = "45.0000"` |
| 33 | `unit: "un"`, fardo "Caixa" com `{"quantity": "12", "unit": "un"}`, estoque de 3 caixas por R$ 36,00 | Saldo `"36.000"`, `current_cost = "1.0000"` |
| 34 | `initial_stock.quantity = "0"` sem `initial_cost` | `201`; nenhum lançamento; `stock = "0.000"`, `stock_level = out_of_stock`, `current_cost = null`, `stock_value = "0.00"` |
| 35 | `initial_stock.quantity = "0"` com `initial_cost` | `422 VALIDATION_ERROR`, campo `initial_cost` |
| 36 | `initial_stock.quantity > 0` sem `initial_cost` | `422 INITIAL_COST_REQUIRED`, `field = "initial_cost"`, nada gravado |
| 37 | `initial_cost` com `total_value` **e** `unit_price`; sem nenhum dos dois | `422 VALIDATION_ERROR` |
| 38 | `initial_stock` com `unit` **e** `package_index`; `package_index = 5` com 2 fardos | `422 VALIDATION_ERROR` |
| 39 | Insumo `kg` com `initial_stock.unit = "ml"`; fardo com `factor.unit = "un"` | `422 UNIT_NOT_ALLOWED`, `field` = `initial_stock.unit`; `packages.0.factor.unit` |
| 40 | `max_stock = min_stock`; `min_stock` negativo; `"1.2345"`; número JSON `5` | `422 VALIDATION_ERROR` com o campo |
| 41 | Duas fardos "Lata" e "LATA"; 21 fardos | `422 VALIDATION_ERROR` |
| 42 | Nome igual (sem acento e maiúsculas) a um insumo ativo; a um inativo | `409 ITEM_ALREADY_EXISTS`, mensagem de ativo; de inativo |
| 43 | SKU "prd-00124" com "PRD-00124" cadastrado; SKU com `#` | `409 SKU_ALREADY_EXISTS`; `422` |
| 44 | Corrida de nome (checagem prévia contornada por `monkeypatch`) | `409 ITEM_ALREADY_EXISTS`; nada gravado (insumo, fardos, lançamento, auditoria) |
| 45 | `category_id` de B; inexistente | `404 CATEGORY_NOT_FOUND`, `field = "category_id"` |
| 46 | Categoria inativa de A | `422 CATEGORY_INACTIVE` |
| 47 | Campo extra (`company_id`, `base_unit`, `stock`) | `422` |
| 48 | Mesmo nome de insumo em A e B | `201` nos dois |

### 10.6. `test_items_read.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 49 | `GET /items/{id}` com admin, estoquista e cozinheiro | `200`; `current_cost` e `stock_value` nulos só para o cozinheiro |
| 50 | Insumo de B; id inexistente | `404 ITEM_NOT_FOUND` |
| 51 | Insumo com `last_purchase` e lançamentos diretos: inicial a 0,045/g e compra a 0,050/g | `current_cost` = custo da compra; com `moving_average`, o `average_cost_after` do último lançamento |
| 52 | `last_purchase` com a última compra estornada | Custo da compra anterior não estornada |
| 53 | Insumo inativo | `200`, `is_active = false` |
| 54 | Fardos na resposta | Ordem por nome; `factor` com 4 casas e `factor_display` com 3 |
| 55 | `GET /items/similar?name=Muçarela` com "Mussarela" (ativa) e "Mussarela Búfala" (inativa) | As duas, `is_exact = false`, a inativa com `is_active = false` |
| 56 | `name=mussarela` com "Mussarela" | Primeiro item com `is_exact = true` |
| 57 | Pares da tabela do §6.7.4 | Avisa e não avisa como na tabela |
| 58 | `exclude_item_id` do próprio insumo | Ele não aparece |
| 59 | 7 insumos parecidos | 5 itens |
| 60 | `name=ab` | `[]` |
| 61 | Parecidos em B | Não aparecem |
| 62 | Sem `name`; `name` com 121 caracteres; parâmetro desconhecido | `422` |

### 10.7. `test_categories.py` (alterações)

| # | Cenário | Esperado |
|---|---------|----------|
| 18 (rev.) | Campos de um item da lista | Acrescenta `item_count` |
| 63 | Categoria com 2 insumos (1 inativo) e outra sem insumos | `item_count` 2 e 0 na lista; 0 no `POST` e nas sugeridas |
| 64 | `DELETE` de categoria com insumo | `409 CATEGORY_IN_USE`; categoria intacta; nenhuma auditoria |
| 65 | Contagem contornada (`monkeypatch` em `count_items_by_category` devolvendo 0) com insumo vinculado | `409 CATEGORY_IN_USE` vindo da FK |
