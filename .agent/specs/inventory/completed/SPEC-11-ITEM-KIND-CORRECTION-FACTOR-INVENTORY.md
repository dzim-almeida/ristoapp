# Inventory 11 — Tipo do insumo e Fator de Correção padrão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 09, Transactions 01 (concluídas) |
| Bloqueia     | Inventory 12, Inventory 13 |
| Referência   | [Acordo do `tech-spec`](../../../docs/tech-spec/ACORDO.md) decisões 3, 35, 37 e 38; PDF de contexto, "Impactos no módulo de estoque" |

> **Revisão 1 (2026-10-22) — nomes dos tipos de insumo (acordo, decisão 41, decisão do usuário): "Matéria-prima" virou **Insumo bruto** e "Sub-produção"/"sub-produto" virou **Insumo semi-preparado**, nos textos e no código (`kind` `raw` · `semi_prepared`; `semi_prepared`/`SemiPrepared`/`SEMI_PREPARED` nos nomes; categoria padrão "Semi-preparados"). Texto da spec atualizado.

> **Revisão 2 (2026-10-22) — implementação:** (1) O `downgrade` da migração usa `op.f("ck_inventory_items_...")` nos dois `drop_constraint`: com o nome completo sem `op.f`, a `NAMING_CONVENTION` acrescenta o prefixo de novo ([aprendizado](../../../docs/_shared/learn/2026-10-13-alembic-chain-hides-failed-upgrade.md)); o trecho da §6.1 fica corrigido por esta nota. (2) O FC é gravado e devolvido com 2 casas fixas (`CORRECTION_FACTOR_PLACES`): `"1.2"` vira `1.20` no banco, na resposta e na auditoria. (3) Revisão `b22cac0d0741`.

---

## 1. Objetivo

Preparar o insumo para as fichas técnicas: todo insumo passa a ter um **tipo** (`raw` · `semi_prepared`) e um **Fator de Correção padrão** (`correction_factor`, padrão 1,00), e a lista e o resumo do estoque passam a filtrar pelo tipo.

## 2. Escopo

**Dentro do escopo**
- Migração com as colunas `kind` e `correction_factor` em `inventory_items`, com os `CHECK`.
- `correction_factor` no cadastro (`POST /items`) e na edição (`PATCH /items/{item_id}`), auditado.
- `kind` e `correction_factor` no `ItemOut` e no `ItemListOut`.
- Filtro `kind` em `GET /items` e em `GET /items/summary`.

**Fora do escopo**
- Criar insumo semi-preparado, travas do insumo semi-preparado e `public.py`: Inventory 12.
- Telas: Inventory 13 (até lá, o histórico mostra "correction_factor alterado" pela regra genérica do frontend, `SUMMARY.md` "Como usar").

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `alembic/versions/<rev>_inventory_add_item_kind_and_correction_factor.py` | criar | §6.1. `down_revision = "04a352bde6ae"` |
| `src/modules/inventory/database/model.py` | alterar | Colunas e `CHECK` em `InventoryItem` (§6.2) |
| `src/modules/inventory/schemas/items.py` | alterar | `ItemKind`, `CorrectionFactor`, campos novos, `ItemsSummaryQuery` (§5) |
| `src/modules/inventory/database/repository.py` | alterar | Filtro `kind` em `list_items` e `list_item_states` (§6.4) |
| `src/modules/inventory/services/items.py` | alterar | `create_item`, `update_item`, `item_snapshot`, `build_item_out`, `_to_list_out`, `get_summary` (§6.3) |
| `src/modules/inventory/routers/items.py` | alterar | `GET /items/summary` com `ItemsSummaryQuery` (§6.5) |
| `tests/modules/inventory/test_items_create.py`, `test_items_list.py`, `test_items_summary.py` | alterar | Testes existentes que mudam (§6.6) e casos novos (§10) |
| `tests/modules/inventory/test_items_update.py`, `test_items_read.py`, `test_item_models.py` | alterar | Casos novos (§10) |

Conferido no código: `grep -rn "item_snapshot\|_UPDATE_FIELDS\|list_item_states\|ItemsSummaryOut"` em `src/` e `tests/` só encontra os arquivos acima. `alembic/env.py`, `docker-compose.yml` e `tests/conftest.py` não mudam; o `make_item` do `conftest.py` não precisa mudar (as duas colunas têm valor padrão no banco).

## 4. Contrato da API

Prefixo `/api/v1/inventory`. O resto do contrato das Inventory 02 a 04 e 09 continua.

### 4.1. `POST /items`

Campo novo, opcional: `correction_factor` (string decimal), ≥ `"1.00"`, ≤ `"99.99"`, até 2 casas; padrão `"1.00"`. O `kind` **não** é aceito (`extra="forbid"` → `422`): todo insumo cadastrado pelo estoque é `raw` (decisão 38).

### 4.2. `PATCH /items/{item_id}`

Aceita `correction_factor` com a mesma regra. `null` explícito → `422` "Este campo não pode ficar vazio." Valor igual ao atual não grava nem audita (regra atual da rota).

### 4.3. `ItemOut` e `ItemListOut`

Dois campos novos, visíveis para todos os papéis (não são valores em R$): `"kind": "raw"` e `"correction_factor": "1.00"`.

### 4.4. `GET /items`

Filtro novo `kind` (`raw` · `semi_prepared`); ausente = os dois tipos. Valor fora do enum → `422`.

### 4.5. `GET /items/summary`

Aceita só o parâmetro `kind`, com a mesma regra. Com `kind`, `total_stock_value`, `active_items` e `below_minimum` contam só os insumos daquele tipo (decisão 37: os cards respeitam a seleção). `active_categories` continua sendo da empresa inteira. Sem `kind`, o resultado é o de hoje. Qualquer outro parâmetro → `422` (D4).

## 5. Schemas

| Schema | Mudança |
|--------|---------|
| `ItemKind` (`StrEnum`) | `RAW = "raw"`; `SEMI_PREPARED = "semi_prepared"` (criado só pelo contrato público, Inventory 12) |
| `CorrectionFactor` | `Annotated[Decimal, DecimalText, Field(ge=1, le=Decimal("99.99"), decimal_places=2)]`: o FC padrão do insumo; a linha da ficha pode sobrescrevê-lo (decisão 12 do `tech-spec`) |
| `CreateItemRequest` | `correction_factor: CorrectionFactor = Decimal("1.00")` |
| `UpdateItemRequest` | `correction_factor: CorrectionFactor \| None = None`; entra em `partial_rules` junto de `name` e `category_id` na checagem de "não nulo" |
| `ItemOut` | `kind: ItemKind`; `correction_factor: Decimal` (2 casas) |
| `ItemListOut` | `kind: ItemKind`; `correction_factor: Decimal` (o formulário da ficha pré-preenche a linha com ele) |
| `ListItemsQuery` | `kind: ItemKind \| None = None` |
| `ItemsSummaryQuery` (`extra="forbid"`) | `kind: ItemKind \| None = None` |

## 6. Especificação técnica

### 6.1. Migração

Ler antes [`2026-10-08-host-alembic-uses-neon.md`](../../../docs/_shared/learn/2026-10-08-host-alembic-uses-neon.md) e [`2026-10-13-alembic-chain-hides-failed-upgrade.md`](../../../docs/_shared/learn/2026-10-13-alembic-chain-hides-failed-upgrade.md). Skill `migration`. Docstring: "inventory: add item kind and default correction factor (tech-spec decisions 3 and 35); every existing item is a raw material with FC 1.00."

`upgrade`:
1. `add_column("inventory_items", Column("kind", String(20), nullable=False, server_default="raw"))` e `create_check_constraint("kind_valid", ..., "kind IN ('raw', 'semi_prepared')")`.
2. `add_column("inventory_items", Column("correction_factor", Numeric(4, 2), nullable=False, server_default="1.00"))` e `create_check_constraint("correction_factor_min", ..., "correction_factor >= 1")`.

`downgrade`: os mesmos passos ao contrário (`drop_constraint` de `ck_inventory_items_correction_factor_min`, `drop_column` do FC, depois `ck_inventory_items_kind_valid` e `kind`), com `op.f` (Revisão 2).

- Os nomes reais dos `CHECK` seguem a convenção de nomes (`ck_inventory_items_<nome>`, skill `migration` §2, regra 6); conferir no banco local (`\d inventory_items`) antes de escrever o `downgrade`.
- Os valores padrão ficam no banco (`server_default`) de propósito: preenchem as linhas existentes e mantêm os inserts diretos dos testes (`make_item`) válidos.
- `alembic check` limpo depois do `upgrade`.

### 6.2. `database/model.py`

`InventoryItem` ganha `CheckConstraint("kind IN ('raw', 'semi_prepared')", name="kind_valid")` e `CheckConstraint("correction_factor >= 1", name="correction_factor_min")`, e as colunas `kind: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'raw'"))` (decisão 3 do `tech-spec`: o semi-preparado é criado e mantido em sincronia por uma ficha) e `correction_factor: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False, server_default=text("1.00"))` (FC padrão, bruto ÷ líquido, das linhas da ficha, decisão 35). O `CHECK` do `kind` usa literais, como o `base_unit_valid` (o model não importa os schemas).

### 6.3. `services/items.py`

- `item_snapshot`: a tupla de campos ganha `"kind"` e `"correction_factor"` (auditoria de criação e exclusão).
- `create_item`: `kind=ItemKind.RAW`, `correction_factor=payload.correction_factor`.
- `_UPDATE_FIELDS` ganha `"correction_factor"`; em `update_item`, `proposed["correction_factor"] = payload.correction_factor if payload.correction_factor is not None else item.correction_factor`. O diff e a auditoria seguem o fluxo atual.
- `build_item_out` e `_to_list_out`: `kind=ItemKind(item.kind)`, `correction_factor=item.correction_factor`.
- `get_summary(session, ctx, query: ItemsSummaryQuery)`: passa `kind=query.kind` para `repository.list_item_states`. O resto do cálculo não muda.

### 6.4. `database/repository.py`

- `list_items`: `if query.kind is not None: stmt = stmt.where(InventoryItem.kind == query.kind)`.
- `list_item_states(session, *, company_id, kind: str | None = None)`: mesmo filtro quando `kind` vier.

Sem índice novo: o filtro sempre anda junto com `company_id` e o volume por empresa é pequeno (Inventory 02 §6.7.4).

### 6.5. `routers/items.py`

`GET /items/summary` (`response_model=SuccessResponse[ItemsSummaryOut]`) recebe `query: Annotated[ItemsSummaryQuery, Query()]` e devolve `SuccessResponse(data=await items.get_summary(session, ctx, query))`, com `CurrentContext`.

### 6.6. Testes existentes que mudam

| Arquivo | Teste | Mudança |
|---------|-------|---------|
| `test_items_create.py` | Resposta completa do cadastro do Milho (linha ~56) | O dicionário esperado ganha `"kind": "raw"` e `"correction_factor": "1.00"` |
| `test_items_create.py` | Campos da auditoria de criação (linha ~128) | O conjunto ganha `"kind"` e `"correction_factor"` |
| `test_items_list.py` | Item esperado da busca "batata" (Inventory 03 · caso 04) | Ganha `"kind": "raw"` e `"correction_factor": "1.00"` |
| `test_items_summary.py` | `test_summary_ignores_list_filters` (Inventory 03 · caso 28) | Vira o caso 13: `status=all` no resumo → `422` (D4) |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `correction_factor` com 2 casas (`Numeric(4,2)`) | É o que o operador digita e o que o design mostra ("1.05"); o FC derivado de bruta ÷ líquida, com 4 casas, mora na linha da ficha (decisão 12), não no insumo |
| D2 | Teto de 99,99 | Cobre qualquer aproveitamento real (FC 2,5 em camarão com casca) e cabe em `Numeric(4,2)` |
| D3 | `kind` e `correction_factor` visíveis para o cozinheiro | Não são valores em R$ (decisão 16 do `inventory`) |
| D4 | `GET /items/summary` passa a ter um schema de query com `extra="forbid"`, que aceita só `kind` | `rules/api-contract.md` §3 exige `extra="forbid"` em todo schema de entrada. Hoje a rota não tem schema e ignora qualquer parâmetro (Inventory 03 · caso 28). O frontend não envia parâmetros ao resumo (`features/inventory/service.ts`), então nada quebra. A confirmar na revisão do lote 1 (acordo, P4) |
| D5 | Sem índice para `kind` | Mesmo motivo do filtro de categoria: volume pequeno por empresa |

## 8. Ajustes em outras specs

Notas de revisão a acrescentar ao concluir:
- **Inventory 02:** "Revisão N (data) — Fichas técnicas: `ItemOut` ganhou `kind` e `correction_factor`; `POST /items` aceita `correction_factor` (Inventory 11)."
- **Inventory 03:** "Revisão N — Fichas técnicas: `GET /items` e `GET /items/summary` filtram por `kind`; o resumo recusa outros parâmetros (caso 28 revisto, Inventory 11 D4)."
- **Inventory 04:** "Revisão N — `PATCH /items/{item_id}` aceita `correction_factor`, auditado (Inventory 11)."
- `specs/inventory/README.md`: linha da Inventory 11 no mapa.

## 9. Critérios de aceite

- [x] Migração: `upgrade` → `downgrade -1` (com confirmação) → `upgrade` no banco local; `alembic check` sem diferença. Depois do `upgrade`, os insumos existentes têm `kind = 'raw'` e `correction_factor = 1.00`.
- [x] `POST /items` sem `correction_factor` grava `1.00`; com `"1.15"`, grava `1.15`; com `kind` no corpo, `422`.
- [x] `PATCH /items/{item_id}` altera o `correction_factor` e audita a mudança.
- [x] `ItemOut` e `ItemListOut` trazem `kind` e `correction_factor` para todos os papéis.
- [x] `GET /items?kind=` e `GET /items/summary?kind=` filtram conforme a §4.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

**`test_items_create.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Cadastro do Milho sem `correction_factor` | `201`; `kind` `"raw"`, `correction_factor` `"1.00"` |
| 02 | Cadastro com `correction_factor` `"1.15"` | `201`; `"1.15"`; auditoria de criação com `correction_factor` `{"from": null, "to": "1.15"}` e `kind` `{"from": null, "to": "raw"}` |
| 03 | `correction_factor` `"0.99"`, `"100.00"`, `"1.155"` e o número JSON `1.2` | `422 VALIDATION_ERROR`, campo `correction_factor` |
| 04 | Corpo com `"kind": "semi_prepared"` | `422 VALIDATION_ERROR` |

**`test_items_update.py`**

| # | Caso | Esperado |
|---|------|----------|
| 05 | `PATCH` com `correction_factor` `"1.20"` | `200`; `"1.20"`; auditoria `update` com `{"correction_factor": {"from": "1.00", "to": "1.20"}}` |
| 06 | `PATCH` com `correction_factor` `null` | `422`, campo `correction_factor`, "Este campo não pode ficar vazio." |
| 07 | `PATCH` com o mesmo `correction_factor` | `200`; nenhuma linha nova de auditoria |

**`test_items_read.py`**

| # | Caso | Esperado |
|---|------|----------|
| 08 | Cozinheiro lê um insumo com FC 1,15 | `kind` `"raw"` e `correction_factor` `"1.15"` presentes (valores em R$ continuam `null`) |

**`test_items_list.py`**

| # | Caso | Esperado |
|---|------|----------|
| 09 | Dois insumos, um com `kind = 'semi_prepared'` (inserido pelo `make_item`): `kind=raw`, `kind=semi_prepared` e sem `kind` | Um, o outro e os dois, respectivamente |
| 10 | `kind=other` | `422` |

**`test_items_summary.py`**

| # | Caso | Esperado |
|---|------|----------|
| 11 | Insumo bruto com saldo abaixo do mínimo e insumo semi-preparado com saldo ideal; `kind=semi_prepared` | `active_items` 1, `below_minimum` 0, `total_stock_value` só do insumo semi-preparado; `active_categories` da empresa inteira |
| 12 | Mesmo cenário, sem `kind` | Os dois insumos contam, como hoje |
| 13 | `status=all` no resumo (antigo caso 28) | `422` |

**`test_item_models.py`**

| # | Caso | Esperado |
|---|------|----------|
| 14 | Insert direto com `kind = 'other'` e com `correction_factor = 0.99` | `IntegrityError` em `ck_inventory_items_kind_valid` e `ck_inventory_items_correction_factor_min` |
| 15 | Insert direto sem as duas colunas | `kind = 'raw'`, `correction_factor = 1.00` |
