# Inventory 01 — Estrutura do módulo, categorias e log de auditoria

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 08 (`SecurityContext`, mixins de tenant), CORE-01 |
| Bloqueia     | Inventory 02, Inventory 06 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 1, 2, 3, 13, 16, 17, 18, 19; plano do time ([`README.md`](../../../docs/inventory/README.md)) §2 e §8 |

> **Revisão 1 (2026-10-07) — exceção do trigger (verificação ao escrever a Inventory 02):** o `RAISE` do PL/pgSQL (SQLSTATE `P0001`) chega pelo psycopg 3 como `psycopg.errors.RaiseException`, subclasse de `ProgrammingError`, e o SQLAlchemy o entrega como `sqlalchemy.exc.ProgrammingError`, **não** `InternalError`. Onde esta spec diz `InternalError` (§6.3, D10 e casos 10 a 12), leia-se `ProgrammingError`. A conclusão não muda: não é `IntegrityError`, então nunca é confundido com duplicidade e sobe como `500`.

> **Revisão 2 (2026-10-07) — log de auditoria ligado ao insumo (Inventory 04 §8, aprovada pelo usuário):** (1) `InventoryAuditLog` ganha `item_id: UUID | None` (sem FK, como `entity_id`): o próprio insumo quando `entity_type = item`, o insumo dono quando `package`, `NULL` para categoria; e `entity_name: String(120)` (`NOT NULL`): o nome da entidade no momento da ação, para o histórico mostrar o nome depois de exclusão ou renomeação. (2) O índice `ix_inventory_audit_logs_entity` sai; entra `Index("ix_inventory_audit_logs_item", "company_id", "item_id", "created_at")`, o único usado por leitura (histórico do insumo, Inventory 04). (3) `audit.record(...)` ganha os parâmetros obrigatórios `item_id` e `entity_name`; as categorias passam `item_id=None` e o nome depois da ação (no `update`, o novo; no `delete`, o apagado). (4) Casos 08 e 09 inserem os dois campos; os 34, 38, 45 e 48 conferem `entity_name` e `item_id = null` nos registros de categoria.

> **Revisão 3 (2026-10-07) — implementação:** (1) `tests/modules/inventory/test_models.py` passa a ser `test_category_models.py`: o pytest (import padrão, pastas sem `__init__.py`) recusa dois arquivos de teste com o mesmo nome, e já existe `tests/modules/auth/test_models.py` (aprovado). (2) `repository.list_categories` recebe `is_active: bool | None` em vez do `status`: o service traduz o enum e o repository não depende do schema.

> **Revisão 4 (2026-10-07) — `item_count` e `CATEGORY_IN_USE` entregues pela Inventory 02:** o `CategoryOut` tem `item_count` (insumos ativos e inativos) em todas as rotas, e `DELETE /categories/{category_id}` com insumos responde `409 CATEGORY_IN_USE` (§4.7 deixa de ser futuro). O caso 18 confere a lista exata de campos com `item_count`.

---

## 1. Objetivo

Criar o módulo `inventory` no backend com as duas primeiras tabelas da fase 1:

- **`inventory_categories`:** categorias de insumo de cada restaurante, com cadastro, renomeação, inativação, reativação, exclusão e as categorias sugeridas;
- **`inventory_audit_logs`:** log de auditoria somente-inserção (decisão 2), protegido por trigger no banco (decisão 3), usado já pelas categorias e, depois, por insumos e fardos.

Ler categorias é permitido a todos os papéis; escrever, só ao admin (decisão 16).

## 2. Escopo

**Dentro:** estrutura `backend/src/modules/inventory/`, router registrado e `Cache-Control: no-store` em `/api/v1/inventory/*`; normalização de nomes (sem acento, minúsculas, espaços colapsados), reutilizada pelos insumos na Inventory 02; models, migração e triggers das duas tabelas; as sete rotas de categorias do acordo §4.1; auditoria de toda escrita em categoria; regra `api-contract`: ordenação e lista sem paginação saem das pendências (§9) e entram no corpo (decisão 18).

**Fora:** bloqueio de exclusão com insumos (`CATEGORY_IN_USE`) e contagem de insumos por categoria (a tabela de insumos nasce na Inventory 02, §8); leitura do histórico (`GET /items/{item_id}/history`, Inventory 04); decimais como string na `api-contract` (Inventory 02); `inventory/public.py` e `dependencies.py` (nenhum outro módulo importa o `inventory`, e as dependências de papel já existem no `auth`: nascem quando houver uso, regra de backend §4.2); tela de categorias (Inventory 06).

---

## 3. Arquivos afetados

| Arquivo (`backend/`) | Ação | O quê |
|----------------------|------|-------|
| `alembic/env.py` | alterar | Importa os models do inventory |
| `alembic/versions/<rev>_inventory_create_categories_and_audit_logs.py` | criar | Tabelas, função e triggers (§6.3) |
| `src/main.py` | alterar | `include_router` e no-store em `/api/v1/inventory` (§6.9) |
| `src/modules/inventory/constants.py` | criar | Sugeridas, limite, tamanhos (§6.1) |
| `.../normalization.py` | criar | `clean_name`, `normalize_name` (§6.2) |
| `.../errors.py` | criar | Códigos de erro (§4.8) |
| `.../schema.py` | criar | DTOs de categoria (§5) |
| `.../router.py` | criar | Rotas de categorias (§6.8) |
| `.../services/audit.py`, `categories.py` | criar | Diff e registro de auditoria; casos de uso (§6.6, §6.7) |
| `.../database/model.py`, `repository.py` | criar | `InventoryCategory`, `InventoryAuditLog`; consultas e escritas (§6.4, §6.5) |
| `tests/modules/inventory/conftest.py` | criar | Empresas, papéis, tokens |
| `tests/modules/inventory/test_normalization.py`, `test_category_models.py` (constraints e triggers, Revisão 3), `test_categories.py` (rotas) | criar | §10 |
| `.agent/rules/api-contract.md` | alterar | §4 e §9 (§6.10) |

Sem `__init__.py` nos pacotes novos, como o `auth` e o `team` (Team 01, revisão 1). `services/` é pasta desde o início (a camada já tem dois arquivos, regra de backend §1); `router.py` e `schema.py` têm um assunto só e viram pasta na Inventory 02, com os insumos. O logger `src.modules.inventory` e `logs/inventory.log` **já existem** em `core/logging.py`. Nenhum arquivo do `auth` ou do `team` muda; o `inventory` importa do `auth` só o `public.py`, e o `tests/test_architecture.py` (parametrizado pelas pastas de `src/modules/`) já cobre o módulo novo.

---

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todas exigem `Authorization: Bearer <access_token>` (sem token: `401 ACCESS_TOKEN_INVALID`); escrita por não admin: `403 FORBIDDEN_ROLE` (Spec 08 §4); `Cache-Control: no-store` em tudo, erros incluídos.

`CategoryOut`: `id`, `name`, `is_active`, `created_at`, `updated_at`.

### 4.1. `GET /categories` — todos os papéis

`page`, `page_size` (`1`, `20`, `PaginationParams`, 1 a 100); `search`: parte do nome, **sem diferenciar maiúsculas nem acentos** (`laticinios` acha "Laticínios"), espaços nas pontas saem, vazio = sem busca, até 80 caracteres, `%` e `_` literais; `status` (`active` \| `inactive`, sem filtro: todas). `200` `PaginatedResponse[CategoryOut]`, ordem fixa: **ativas primeiro**, nome normalizado crescente, `id` como desempate.

### 4.2. `GET /categories/options` — todos os papéis

Só as **ativas**, em ordem de nome normalizado, para o select do formulário de insumo. `200` `SuccessResponse[list[CategoryOptionOut]]` (`id`, `name`). Sem paginação: o limite de 200 categorias por empresa (§6.7) garante o tamanho (decisão 18).

### 4.3. `POST /categories` — admin

Corpo `{ "name": "Congelados" }`; `201` `SuccessResponse[CategoryOut]`.

| Situação | Resposta |
|----------|----------|
| Nome vazio ou só espaços, acima de 80 caracteres, campo extra | `422 VALIDATION_ERROR` |
| Já existe categoria **ativa** com o mesmo nome normalizado | `409 CATEGORY_ALREADY_EXISTS`, `field: "name"`, "Já existe uma categoria com este nome." |
| Já existe categoria **inativa** com o mesmo nome normalizado | `409 CATEGORY_ALREADY_EXISTS`, `field: "name"`, "Já existe uma categoria inativa com este nome. Reative-a na lista de categorias." |
| A empresa já tem 200 categorias (ativas e inativas) | `409 CATEGORY_LIMIT_REACHED` |

### 4.4. `POST /categories/suggested` — admin

Sem corpo. Cria as sugeridas do plano (§2): Laticínios, Carnes, Hortifrúti, Secos, Bebidas, Descartáveis, ignorando as que já existem pelo nome normalizado, ativas ou inativas (decisão 13); chamar duas vezes não duplica. `200` `SuccessResponse[SuggestedCategoriesOut]`: `created` (`CategoryOut[]` na ordem da lista sugerida) e `skipped` (os nomes sugeridos que já existiam, na mesma ordem). `200` e não `201`, porque a ação pode não criar nada (`api-contract` §2, ação que não é CRUD). Se as que faltam não cabem no limite de 200: `409 CATEGORY_LIMIT_REACHED`, sem criar nenhuma.

### 4.5. `PATCH /categories/{category_id}` — admin

Corpo `{ "name": "Laticínios e Ovos" }`; `200` `SuccessResponse[CategoryOut]` já alterada. Mesmas validações de nome do §4.3; outra categoria com o mesmo nome normalizado: `409 CATEGORY_ALREADY_EXISTS` (mensagem de ativa ou inativa). Mudar só maiúsculas ou acentos da própria categoria ("laticinios" → "Laticínios") é permitido; nome idêntico ao atual: `200` sem alteração e sem auditoria; inexistente ou de outra empresa: `404 CATEGORY_NOT_FOUND`.

### 4.6. `PATCH /categories/{category_id}/status` — admin

Corpo `{ "is_active": false }`; `200` `SuccessResponse[CategoryOut]`. Mesmo estado atual: `200` sem alteração e sem auditoria; `404 CATEGORY_NOT_FOUND` como no §4.5. Inativar não mexe nos insumos que a usam (plano §2: continua exibida neles).

### 4.7. `DELETE /categories/{category_id}` — admin

`204`, exclusão física, com o snapshot no log de auditoria; `404 CATEGORY_NOT_FOUND` como no §4.5. O bloqueio com insumos vinculados (`409 CATEGORY_IN_USE`) entra na Inventory 02 (§8).

### 4.8. Códigos de erro — `inventory/errors.py`

| Código | Status | Mensagem (tela) | `field` |
|--------|--------|-----------------|---------|
| `CATEGORY_NOT_FOUND` | `404` | "Categoria não encontrada." | — |
| `CATEGORY_ALREADY_EXISTS` | `409` | Ativa: "Já existe uma categoria com este nome." · Inativa: "Já existe uma categoria inativa com este nome. Reative-a na lista de categorias." | `name` |
| `CATEGORY_LIMIT_REACHED` | `409` | "Limite de 200 categorias atingido. Exclua ou reaproveite uma categoria existente." | — |

`CATEGORY_LIMIT_REACHED` é código novo em relação ao acordo §4.4: nasce da garantia de tamanho da lista sem paginação (decisão 18); ver pergunta 1 da entrega.

---

## 5. Schemas — `inventory/schema.py`

| Schema | Campos |
|--------|--------|
| `CategoryName` | `str` com `clean_name` (`BeforeValidator`) e 1 a `CATEGORY_NAME_MAX_LENGTH` caracteres |
| `CategoryStatus` | `StrEnum`: `active`, `inactive` |
| `ListCategoriesQuery(PaginationParams)` | `extra="forbid"`; `search` (aparado, até 80; vazio vira `None`), `status` (opcional). Carrega também a página: o FastAPI aceita um único modelo de query |
| `CreateCategoryRequest`, `UpdateCategoryRequest` | `extra="forbid"`; `name: CategoryName` |
| `UpdateCategoryStatusRequest` | `extra="forbid"`; `is_active: StrictBool` (recusa `"false"` e `0`: o frontend sempre manda booleano) |
| `CategoryOut` | `from_attributes`; `id`, `name`, `is_active`, `created_at`, `updated_at` |
| `CategoryOptionOut` | `from_attributes`; `id`, `name` |
| `SuggestedCategoriesOut` | `created: list[CategoryOut]`, `skipped: list[str]` |

- `clean_name` (§6.2) roda **antes** do limite: "  Carnes   Bovinas " vira "Carnes Bovinas" e só então é medido; só espaços vira `""`, recusado por `min_length=1`.
- Nenhuma entrada aceita `company_id` nem `created_by` (regra de backend §2): vêm do `SecurityContext`.

---

## 6. Especificação técnica

### 6.1. `inventory/constants.py`

`CATEGORY_NAME_MAX_LENGTH = 80`; `CATEGORY_LIMIT_PER_COMPANY = 200` (limita o `GET /categories/options`, decisão 18); `SUGGESTED_CATEGORIES = ("Laticínios", "Carnes", "Hortifrúti", "Secos", "Bebidas", "Descartáveis")` (plano §2; a ordem vale na resposta de `POST /categories/suggested`; texto de tela, em PT-BR).

### 6.2. `inventory/normalization.py`

- `clean_name(value)`: colapsa `\s+` em um espaço e apara (o nome como gravado e exibido); valor que não é `str` volta como veio (a validação de tipo reporta).
- `normalize_name(value)`: chave de unicidade e busca: `clean_name`, `NFKD`, sem marcas combinantes, `casefold`.

| Entrada | `clean_name` | `normalize_name` |
|---------|--------------|------------------|
| `"  Laticínios  "` | `"Laticínios"` | `"laticinios"` |
| `"HORTIFRÚTI"` | `"HORTIFRÚTI"` | `"hortifruti"` |
| `"Muçarela"` | `"Muçarela"` | `"mucarela"` |
| `"Carnes\t  Bovinas"` | `"Carnes Bovinas"` | `"carnes bovinas"` |

A normalização fica no Python, e não na extensão `unaccent` do Postgres: o resultado vai para a coluna `normalized_name` e a busca compara a mesma normalização dos dois lados. O arquivo fica no módulo porque só o `inventory` usa; se outro módulo precisar, sobe para `core/` numa spec própria.

### 6.3. Migração — `alembic/versions/<rev>_inventory_create_categories_and_audit_logs.py`

Gerada com `uv run alembic revision --autogenerate -m "inventory: create categories and audit logs"` depois de registrar o model no `env.py` (`import src.modules.inventory.database.model  # noqa: F401`); revisão manual pela skill `migration` §1.5. O autogenerate não enxerga funções nem triggers: entram à mão no fim do `upgrade()` (e o inverso no começo do `downgrade()`):

- função `inventory_block_mutation()` (`plpgsql`): `RAISE EXCEPTION '% on % is not allowed: append-only table', TG_OP, TG_TABLE_NAME`;
- `inventory_audit_logs_no_update_delete` (`BEFORE UPDATE OR DELETE`, por linha) e `inventory_audit_logs_no_truncate` (`BEFORE TRUNCATE`, por comando), ambos com a função;
- `downgrade`: `DROP TRIGGER` dos dois, `DROP FUNCTION` e `drop_table`.

- A função é genérica e será reaproveitada pela Inventory 02 no `UPDATE` do livro-razão; o `DELETE` do livro-razão terá função própria (exceção do cascade, decisão 3).
- O `RAISE` usa o SQLSTATE padrão (`P0001`), entregue pelo SQLAlchemy como `InternalError` (ver Revisão 1: `ProgrammingError`), **não** como `IntegrityError`: escrita indevida nunca é confundida com duplicidade (§6.7) e sobe como `500` (bug, não regra de negócio).
- **Conferido** com teste descartável no Postgres 16 local (2026-10-07), numa transação revertida: o trigger barra `UPDATE`, `DELETE` e `TRUNCATE`, e o dono da tabela consegue `ALTER TABLE ... DISABLE TRIGGER USER` (só para a limpeza de testes com `commit`, a partir da Inventory 04).
- Validar com `upgrade head`, `downgrade -1` (pede confirmação, `AGENT.md` §6.2), `upgrade head` e `alembic check` no banco local.

### 6.4. `inventory/database/model.py`

- `AuditEntityType` (`category`, `item`, `package`) e `AuditAction` (`create`, `update`, `deactivate`, `reactivate`, `delete`); `_values(enum)` monta a lista do `CHECK`.
- **`InventoryCategory`** (`inventory_categories`; mixins UUID, timestamp, tenant e audit): unicidade `uq_inventory_categories_company_normalized_name` `(company_id, normalized_name)`, `CHECK name <> ''` (`name_not_blank`); `name` e `normalized_name` (`String(CATEGORY_NAME_MAX_LENGTH)`), `is_active` (`server_default true`).
- **`InventoryAuditLog`** (`inventory_audit_logs`; UUID, tenant e audit; sem `TimestampMixin`: registro imutável não tem `updated_at`; só inserção, trigger recusa UPDATE, DELETE e TRUNCATE, decisão 3): `CHECK`s `entity_type_valid` e `action_valid` (viram `ck_inventory_audit_logs_entity_type_valid` e `..._action_valid` pela `NAMING_CONVENTION`), índice `ix_inventory_audit_logs_entity (company_id, entity_type, entity_id, created_at)` (trocado na Revisão 2). Colunas: `actor_name` (150; o nome na hora, decisão 19), `entity_type` (20), `entity_id` (UUID), `action` (20), `changes` (`JSONB`, nulo), `device_id` (100, nulo; decisão 15: vazio na fase 1), `created_at` (`server_default now()`).

Enums em `VARCHAR` + `CHECK` com nome, nunca `ENUM` do Postgres (decisão 1). `created_by` (do `AuditMixin`) é quem fez a alteração; `actor_name` guarda o nome dele naquele momento. `entity_id` **não** tem FK: aponta para categoria, insumo ou fardo, e o registro sobrevive à exclusão física da entidade. `company_id` e `created_by` com `ON DELETE RESTRICT` (mixins): empresa e usuário com histórico não são apagados.

### 6.5. `inventory/database/repository.py`

Todas recebem `company_id` e filtram por ele (regra de backend §5); nenhuma faz `commit`.

| Função | O que faz |
|--------|-----------|
| `count_categories` | Total da empresa (ativas e inativas) |
| `get_category(..., for_update=False)` | Por id **e** empresa; `FOR UPDATE` quando pedido |
| `find_category_by_normalized_name` | Para a mensagem de ativa/inativa do `409` |
| `list_categories(..., search, is_active, params) -> (list, total)` | Busca em `normalized_name` com `normalize_name(search)` e `ILIKE` escapado (`%`, `_`, `\`, como o `_escape_like` do `auth`); ordem do §4.1; `LIMIT`/`OFFSET` |
| `list_active_categories` | Ativas, por `normalized_name` |
| `add_category` | `add` + `flush` |
| `insert_categories_skipping_existing(..., created_by, names)` | `INSERT ... ON CONFLICT ON CONSTRAINT uq_inventory_categories_company_normalized_name DO NOTHING RETURNING *` |
| `delete_category` | `delete` + `flush` |
| `add_audit_log` | `add` + `flush` |

O `ON CONFLICT DO NOTHING` torna as sugeridas seguras mesmo com duas chamadas simultâneas: a segunda não recebe as linhas de volta.

### 6.6. `inventory/services/audit.py`

- `diff(before, after)` → `{"field": {"from": old, "to": new}}` só dos campos que mudaram (chaves ordenadas).
- `record(session, ctx, *, entity_type, entity_id, action, changes)` (mais `item_id` e `entity_name`, Revisão 2) grava um `InventoryAuditLog` com `company_id`, `created_by` e `actor_name` do contexto.

`changes` (plano §8, "de/para"; chaves em inglês):

| Ação | `changes` |
|------|-----------|
| `create` | Snapshot: `{"name": {"from": null, "to": "Carnes"}, "is_active": {"from": null, "to": true}}` |
| `update` | Só o que mudou: `{"name": {"from": "Carnes", "to": "Carnes Bovinas"}}` |
| `deactivate` / `reactivate` | `{"is_active": {"from": true, "to": false}}` e o inverso |
| `delete` | Snapshot: `{"name": {"from": "Carnes", "to": null}, "is_active": {"from": true, "to": null}}` |

`record` não faz `commit`: entra na mesma transação da alteração (as duas coisas acontecem ou nenhuma). Valores de `changes` são sempre serializáveis em JSON (decimais e datas viram string antes, a partir da Inventory 02).

### 6.7. `inventory/services/categories.py`

`create_category(session, ctx, payload) -> CategoryOut`: `normalize_name` → `find_category_by_normalized_name` (existe → `category_already_exists(inactive=not existing.is_active)`) → `count_categories >= CATEGORY_LIMIT_PER_COMPANY` → `category_limit_reached()` → monta a `InventoryCategory` com `company_id` e `created_by` do contexto → `add_category` num `begin_nested()` (savepoint: depois de nome duplicado a sessão segue usável, como `create_member_user` do `auth`); `IntegrityError` com `_constraint_name(exc)` (lê `exc.orig.diag.constraint_name`, como no `auth`) igual à unicidade → `category_already_exists(inactive=False)` (perdeu a corrida) → `audit.record(create, audit.diff({}, snapshot))` → `commit` → log `inventory_category_created` → `CategoryOut`.

| Caso de uso | Regra |
|-------------|-------|
| `list_categories` | Repassa filtros e paginação; leitura sem `commit` |
| `list_category_options` | Ativas por nome |
| `create_category` | Como acima |
| `create_suggested_categories` | Normaliza as 6 sugeridas; separa as que já existem; se `total + faltantes > 200`, `CATEGORY_LIMIT_REACHED` sem criar nada; insere com `insert_categories_skipping_existing`; um registro `create` por categoria **devolvida** pelo `RETURNING`; `created` na ordem sugerida e `skipped` com o restante |
| `rename_category` | `get_category(for_update=True)` ou `404`; nome idêntico → devolve sem auditoria; outro registro com o mesmo `normalized_name` → `409` (ativa/inativa); grava `name` e `normalized_name`; auditoria `update` com o diff; mesma captura de corrida do `create` |
| `set_category_status` | `get_category(for_update=True)` ou `404`; mesmo estado → devolve sem auditoria; senão grava e audita `deactivate` ou `reactivate` |
| `delete_category` | `get_category(for_update=True)` ou `404`; auditoria `delete` com snapshot **antes** do `DELETE`; `delete_category`; `commit`; devolve `None` |

- **`updated_at` depois de alterar.** No `INSERT`, o SQLAlchemy 2.0 já traz `created_at` e `updated_at` pelo `RETURNING`; no `UPDATE`, o `onupdate=func.now()` deixa `updated_at` vencido e lê-lo na sessão async levanta `MissingGreenlet`. `rename_category` e `set_category_status` fazem `await session.refresh(category, ["updated_at"])` depois do `commit`, antes do `CategoryOut` (**conferido** no Postgres 16 local, 2026-10-07).
- **Limite de 200.** Contagem e insert não são atômicos: duas criações simultâneas com 199 podem chegar a 201. Aceito: o limite só mantém pequena a lista sem paginação. Sem trava extra.
- **Logs:** `inventory_category_created`, `_renamed`, `_status_changed`, `_deleted` e `inventory_suggested_categories_created`, só com ids e contagens (nunca nomes de pessoas). O `company_id` vem **só** do `SecurityContext`.

### 6.8. `inventory/router.py`

`APIRouter(prefix="/api/v1/inventory", tags=["inventory"])`, uma chamada de service por rota (o router só embrulha a resposta): `GET /categories` (`CurrentContext`, `ListCategoriesQuery`, `PaginatedResponse.build(items, total, query)`), `GET /categories/options`, `POST /categories` (`201`, `AdminContext`), `POST /categories/suggested`, `PATCH /categories/{category_id}`, `PATCH /categories/{category_id}/status` e `DELETE /categories/{category_id}` (`204`, `Response(status_code=204)`). `CurrentContext` e `AdminContext` vêm de `src.modules.auth.public`. `/categories/options` e `/categories/suggested` são declaradas **antes** das rotas com `{category_id}` (`api-contract` §1.4; o `suggested` é `POST` e não colide com `PATCH`/`DELETE`, mas segue a ordem por clareza).

### 6.9. `main.py`

`from src.modules.inventory.router import router as inventory_router`; `NO_STORE_PREFIXES = ("/api/v1/auth", "/api/v1/team", "/api/v1/inventory")`; `app.include_router(inventory_router)`. O comentário do middleware cita também o `inventory`: as respostas trazem custos do restaurante e, a partir da Inventory 04, nomes de funcionários no histórico.

### 6.10. Regra `api-contract.md`

- **§4 (Listas e paginação)** ganha: "6. **Ordenação.** Quando a lista aceita ordenação, o parâmetro é `sort`, com o campo em `snake_case` (crescente) ou precedido de `-` (decrescente). Os valores aceitos ficam num enum do schema de query de cada rota; valor fora dele é `422`. Sem `sort`, a lista tem ordem fixa documentada na spec, sempre com `id` como último desempate." e "7. **Lista sem paginação.** Só para opções de seleção com tamanho limitado por uma regra de negócio da spec (ex.: até 200 categorias por empresa, Inventory 01). Resposta `SuccessResponse[list[T]]`, em rota própria (`/{recursos}/options`)."
- **§9:** saem "Ordenação de listas" e "Lista sem paginação"; fica só "Números decimais", fechada pela Inventory 02.
- **Cabeçalho (Origem):** acrescentar "acordo do `inventory`, decisão 18 (2026-10-07)".

A aprovação desta spec vale como aprovação dessa mudança na regra (decisão 18 do acordo).

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `CATEGORY_LIMIT_REACHED` com 200 categorias por empresa (ativas e inativas) | A lista sem paginação precisa de limite garantido (decisão 18); um restaurante usa dezenas, não centenas |
| D2 | Mensagem de `409` diferente para nome igual a uma categoria **inativa**, com o mesmo código | O admin descobre que basta reativar; o código continua estável para o frontend |
| D3 | `POST /categories/suggested` responde `200` com `created` e `skipped` | A ação pode não criar nada; a tela mostra quantas entraram |
| D4 | Busca sem diferenciar acentos, pela coluna `normalized_name` | Cozinha digita sem acento; a coluna já existe para a unicidade |
| D5 | Renomear para o mesmo nome e mudar para o mesmo status não geram auditoria | O log registra mudanças, não cliques |
| D6 | Snapshot da auditoria gravado **antes** do `DELETE` | O registro sobrevive à exclusão (sem FK em `entity_id`) e guarda o que foi apagado (plano §8) |
| D7 | `normalization.py` no módulo, não em `core/` | Só o `inventory` usa (YAGNI) |
| D8 | `no-store` em `/api/v1/inventory/*` | Custos do negócio e nomes de funcionários no histórico não devem ficar em cache |
| D9 | `services/` como pasta desde já; `router.py` e `schema.py` viram pasta na Inventory 02 | Regra de backend §1: camada com mais de um arquivo vira pasta, nem antes nem depois |
| D10 | Trigger levanta `P0001`, não um código de integridade | Escrita indevida no log é bug (`500`), nunca confundida com duplicidade |

---

## 8. Ajustes em outras specs

A aplicar quando as specs forem escritas (já registrado no acordo §5):

- **Inventory 02:** a exclusão de categoria recusa quando há insumos vinculados (`409 CATEGORY_IN_USE`, "Esta categoria tem insumos vinculados e não pode ser excluída. Inative-a."), e o `CategoryOut` ganha `item_count` (insumos ativos e inativos). Acrescentar campo de saída não quebra o contrato (`api-contract` §7.2).
- **Inventory 06 (tela de categorias):** depende também da Inventory 02, por causa do `item_count` e do `CATEGORY_IN_USE`.

---
## 9. Critérios de aceite

- [x] O módulo `inventory` existe com a estrutura do §3, registrado no `main.py`, e importa do `auth` só o `public.py` (`tests/test_architecture.py` verde).
- [x] A migração cria as duas tabelas, a função e os dois triggers; `upgrade head` → `downgrade -1` → `upgrade head` funciona no banco local, e `uv run alembic check` não acusa diferença.
- [x] `UPDATE`, `DELETE` e `TRUNCATE` em `inventory_audit_logs` falham no banco.
- [x] Leituras de categoria funcionam para os três papéis; escritas recusam estoquista e cozinheiro com `403 FORBIDDEN_ROLE`; sem token, `401`.
- [x] Nenhuma rota lê ou altera categoria de outra empresa: leitura não a lista, escrita responde `404 CATEGORY_NOT_FOUND`.
- [x] Nomes duplicados são barrados sem diferenciar maiúsculas, acentos e espaços, com a mensagem de ativa ou inativa; a corrida também vira `409` (constraint).
- [x] As sugeridas criam só as que faltam, são idempotentes e respeitam o limite.
- [x] Toda escrita efetiva gera exatamente um registro de auditoria por categoria afetada, com `created_by`, `actor_name`, `entity_type`, `action` e `changes` no formato do §6.6; escritas sem mudança não geram registro.
- [x] Respostas de `/api/v1/inventory/*`, inclusive erros, têm `Cache-Control: no-store`.
- [x] A regra `api-contract.md` foi atualizada conforme o §6.10.
- [x] Suíte completa verde (ciclos com `TEST_DB=local`, conclusão sem `TEST_DB`, skill `tdd` §5.1).

## 10. Casos de teste

**Banco dos testes.** `db_session` com rollback por teste. Um teste que espera erro do banco embrulha o comando em `async with db_session.begin_nested():`, para a falha não abortar a transação externa. Nenhum teste desta spec faz `commit` real.

**Fixtures (`tests/modules/inventory/conftest.py`).** Reaproveita `create_company`, `create_member` e `bearer` de `tests/modules/team/conftest.py` (importados, sem mudar o arquivo do `team`). Empresas A e B; admin, estoquista e cozinheiro de A; admin de B; headers `as_admin`, `as_stockist`, `as_cook`, `as_admin_b`; fábrica `make_category(company, name=..., is_active=...)` que insere direto no banco; `audit_rows(company)` que lê os registros de auditoria.

### 10.1. `test_normalization.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `clean_name("  Carnes\t  Bovinas ")` | `"Carnes Bovinas"` |
| 02 | `normalize_name` dos quatro exemplos da tabela do §6.2 | Valores da tabela |
| 03 | `normalize_name("Ação")` e `normalize_name("ACAO")` | Iguais (`"acao"`) |
| 04 | `clean_name(123)` | Devolve `123` sem mudar (a validação de tipo reclama depois) |

### 10.2. `test_category_models.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 05 | Duas categorias da mesma empresa com o mesmo `normalized_name` | `IntegrityError` com `uq_inventory_categories_company_normalized_name` |
| 06 | Mesmo `normalized_name` em empresas diferentes | Aceito |
| 07 | Categoria com `name = ''` | `IntegrityError` com `ck_inventory_categories_name_not_blank` |
| 08 | Registro de auditoria com `entity_type = 'supplier'` | `IntegrityError` com `ck_inventory_audit_logs_entity_type_valid` |
| 09 | Registro de auditoria com `action = 'purge'` | `IntegrityError` com `ck_inventory_audit_logs_action_valid` |
| 10 | `UPDATE inventory_audit_logs SET action = 'update'` | `InternalError` com "UPDATE on inventory_audit_logs is not allowed" |
| 11 | `DELETE FROM inventory_audit_logs WHERE id = ...` | `InternalError` com "DELETE on inventory_audit_logs is not allowed" |
| 12 | `TRUNCATE inventory_audit_logs` | `InternalError` com "TRUNCATE on inventory_audit_logs is not allowed" |
| 13 | `is_active` sem valor informado | `true` (`server_default`) |

### 10.3. `test_categories.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 14 | `GET /categories` sem token | `401 ACCESS_TOKEN_INVALID` |
| 15 | `GET /categories` e `GET /categories/options` com admin, estoquista e cozinheiro | `200` nos três |
| 16 | `POST /categories`, `POST /categories/suggested`, `PATCH /categories/{id}`, `PATCH /categories/{id}/status` e `DELETE /categories/{id}` com estoquista e com cozinheiro | `403 FORBIDDEN_ROLE` em todas, nada gravado |
| 17 | Admin de A lista com categorias em A e em B | Só as de A |
| 18 | Conferir campos de um item da lista | `id`, `name`, `is_active`, `created_at`, `updated_at`; sem `company_id`, `normalized_name` ou `created_by` |
| 19 | Ordem com ativas e inativas de nomes misturados ("Secos" inativa, "Bebidas", "Carnes") | "Bebidas", "Carnes", "Secos" |
| 20 | `search=laticinios` com "Laticínios" cadastrada | Encontra |
| 21 | `search=%` e `search=_` com "Secos" e "100%_Natural" | Só "100%_Natural" |
| 22 | `search="   "` | Mesma resposta de sem busca |
| 23 | `status=inactive` | Só as inativas |
| 24 | `page_size=2` com 5 categorias | 2 itens, `total_items = 5`, `total_pages = 3` |
| 25 | `status=deleted` e parâmetro desconhecido (`company_id=...`) | `422 VALIDATION_ERROR` |
| 26 | `GET /categories/options` com ativas e inativas, A e B | Só as ativas de A, por nome; cada item só com `id` e `name` |
| 27 | `POST /categories` `{"name": "  Congelados  "}` | `201`, `name = "Congelados"`, `is_active = true`; linha no banco com `normalized_name = "congelados"`, `company_id` e `created_by` do token |
| 28 | `POST` com nome vazio, só espaços, 81 caracteres e campo extra (`company_id`) | `422` em cada um |
| 29 | `POST` "LATICINIOS" com "Laticínios" ativa | `409 CATEGORY_ALREADY_EXISTS`, `field = "name"`, mensagem de ativa |
| 30 | `POST` "Laticínios" com "laticinios" inativa | `409 CATEGORY_ALREADY_EXISTS`, mensagem de inativa |
| 31 | `POST` "Laticínios" em A com "Laticínios" só em B | `201` |
| 32 | `POST` com 200 categorias na empresa | `409 CATEGORY_LIMIT_REACHED` |
| 33 | Corrida: a checagem prévia é contornada (`monkeypatch` em `find_category_by_normalized_name` devolvendo `None`) e o nome já existe | `409 CATEGORY_ALREADY_EXISTS` vindo da constraint; nenhum registro de auditoria novo |
| 34 | `POST /categories/suggested` em empresa sem categorias | `200`, `created` com as 6 na ordem do §6.1, `skipped = []`; 6 registros `create` na auditoria |
| 35 | `POST /categories/suggested` com "laticinios" (inativa) e "Carnes" já cadastradas | `created` com as outras 4; `skipped = ["Laticínios", "Carnes"]` |
| 36 | `POST /categories/suggested` duas vezes seguidas | Segunda: `created = []`, `skipped` com as 6; nenhum registro de auditoria novo |
| 37 | `POST /categories/suggested` com 197 categorias e nenhuma sugerida | `409 CATEGORY_LIMIT_REACHED`, nada criado |
| 38 | `PATCH /categories/{id}` "Carnes" → "Carnes Bovinas" | `200` com o nome novo; auditoria `update` com `{"name": {"from": "Carnes", "to": "Carnes Bovinas"}}`, `actor_name` e `created_by` do admin |
| 39 | `PATCH` "laticinios" → "Laticínios" (mesma categoria) | `200`, nome trocado |
| 40 | `PATCH` para o nome de outra categoria (sem diferenciar acento) | `409 CATEGORY_ALREADY_EXISTS` |
| 41 | `PATCH` com o mesmo nome atual | `200`, nenhum registro de auditoria |
| 42 | `PATCH`, `PATCH /status` e `DELETE` de categoria de B pelo admin de A | `404 CATEGORY_NOT_FOUND`; nada muda em B |
| 43 | `PATCH`, `PATCH /status` e `DELETE` com id inexistente | `404 CATEGORY_NOT_FOUND` |
| 44 | `PATCH /categories/{id}` com id que não é UUID | `422 VALIDATION_ERROR` |
| 45 | `PATCH /status` `{"is_active": false}` em ativa e depois `{"is_active": true}` | `200` nas duas, com `updated_at` presente; auditoria `deactivate` e `reactivate` com o diff de `is_active` |
| 46 | `PATCH /status` com o estado atual | `200`, nenhum registro de auditoria |
| 47 | `PATCH /status` com `{"is_active": "false"}` | `422` (`StrictBool`) |
| 48 | `DELETE /categories/{id}` | `204` sem corpo; a categoria some da lista; auditoria `delete` com o snapshot (§6.6) e `entity_id` igual ao id apagado |
| 49 | Headers de um `200`, de um `403` e de um `404` em `/api/v1/inventory/categories` | `Cache-Control: no-store` |
