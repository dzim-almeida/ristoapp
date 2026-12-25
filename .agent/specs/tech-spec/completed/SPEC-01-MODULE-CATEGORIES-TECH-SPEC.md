# Tech-spec 01 — Módulo `recipes` e categorias de ficha

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 12 (`clean_name` e `normalize_name` pelo `inventory/public.py`) |
| Bloqueia     | Tech-spec 02, Tech-spec 05 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 1, 25, 31 e 33; PDF de contexto, "Conceitos" (Categoria de ficha) e D8; padrão de [Inventory 01](../../inventory/completed/SPEC-01-STRUCTURE-CATEGORIES-INVENTORY.md) |

> **Revisão 1 (2026-10-21) — fixtures de teste (lote 2):** o `tests/modules/recipes/conftest.py` importa as fixtures do estoque em vez de duplicá-las, porque as specs seguintes precisam de insumos com saldo e custo (`make_item`, `add_balance`, `add_movement`). §6.8 reescrito.

> **Revisão 2 (2026-10-22) — implementação:** (1) Os `__init__.py` vazios da §3 foram criados como pede a spec; os outros módulos de negócio não os têm (pacotes de namespace), e os dois formatos convivem sem efeito no import. (2) Casos 17 e 18: o `now()` do Postgres fica congelado na transação única do `db_session`, então o teste leva o `updated_at` para o passado antes da escrita e confere que ele avança (rename) ou não muda (status atual). (3) Migração `16af38b96385`, idêntica ao §6.7; validada no banco local com `upgrade` → `downgrade -1` → `upgrade` e `alembic check` limpo.

> **Revisão 3 (2026-10-22) — Tech-spec 02:** `RecipeCategoryOut` ganhou `recipe_count` (fichas ativas e inativas, uma consulta por resposta) e a exclusão de categoria com fichas responde `409 CATEGORY_IN_USE`, também quando a ficha chega entre a contagem e o `DELETE` (FK `RESTRICT`), cumprindo o §8.

---

## 1. Objetivo

Criar o módulo `recipes` no backend com o **cadastro de categorias de ficha** (Massas, Sobremesas, Bases e Molhos…), separado das categorias de insumo (D8 do PDF), nas rotas do padrão das categorias de insumo.

## 2. Escopo

**Dentro:** estrutura de `src/modules/recipes/` (`public.py`, `constants.py`, `errors.py`, `database/`, `schemas/`, `services/`, `routers/`), router no `main.py` e no `alembic/env.py`; tabela `recipe_categories` e migração; rotas listar (paginada, busca, status), opções, cadastrar, sugeridas, renomear, ativar/inativar e excluir; `Cache-Control: no-store` em `/api/v1/recipes`.

**Fora:** fichas, composição e custeio (Tech-spec 02 a 04); `recipe_count` e `409 CATEGORY_IN_USE` (entram na Tech-spec 02, §8; até lá toda categoria pode ser excluída); auditoria (decisão 33); tela (Tech-spec 05).

## 3. Arquivos afetados

Em `backend/src/modules/recipes/` (todos criar): `__init__.py`; `public.py` (contrato vazio, §6.1); `constants.py` (§6.2); `errors.py` (§6.6); `database/__init__.py`, `database/model.py` (`RecipeCategory`, §6.3); `database/repository.py` (§6.4); `schemas/__init__.py`, `schemas/categories.py` (§5); `services/__init__.py`, `services/categories.py` (§6.5); `routers/__init__.py`, `routers/categories.py` (§4).

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev>_recipes_create_categories.py` | criar | §6.7; `down_revision` = cabeça atual |
| `backend/alembic/env.py` | alterar | `import src.modules.recipes.database.model  # noqa: F401` (sem ele o `autogenerate` propõe apagar tabelas) |
| `backend/src/main.py` | alterar | `include_router` e `"/api/v1/recipes"` em `NO_STORE_PREFIXES` |
| `backend/tests/modules/recipes/conftest.py` | criar | Empresas A e B, três papéis, `headers_of`, `make_recipe_category` (§6.8) |
| `backend/tests/modules/recipes/test_recipe_categories.py`, `test_recipe_category_models.py` | criar | Casos da §10 (nomes únicos em `tests/`, [aprendizado](../../../docs/_shared/learn/2026-10-07-pytest-unique-test-basenames.md)) |

## 4. Contrato da API

Prefixo `/api/v1/recipes`, `Cache-Control: no-store`. Leitura para todos os papéis; escrita só para o admin (decisão 31). Mesmo contrato das categorias de insumo (Inventory 01 §4), sem `item_count` e sem auditoria.

| Método e rota | Papéis | Sucesso | Erros |
|---------------|--------|---------|-------|
| `GET /categories` | todos | `200` `PaginatedResponse[RecipeCategoryOut]` | `422` |
| `GET /categories/options` | todos | `200` `SuccessResponse[list[RecipeCategoryOptionOut]]`, só ativas, por nome | — |
| `POST /categories` | admin | `201` `SuccessResponse[RecipeCategoryOut]` | `409 CATEGORY_ALREADY_EXISTS`, `409 CATEGORY_LIMIT_REACHED`, `422` |
| `POST /categories/suggested` | admin | `200` `SuccessResponse[SuggestedRecipeCategoriesOut]` | `409 CATEGORY_LIMIT_REACHED` |
| `PATCH /categories/{category_id}` | admin | `200` `SuccessResponse[RecipeCategoryOut]` | `404 CATEGORY_NOT_FOUND`, `409 CATEGORY_ALREADY_EXISTS`, `422` |
| `PATCH /categories/{category_id}/status` | admin | `200` `SuccessResponse[RecipeCategoryOut]` | `404 CATEGORY_NOT_FOUND`, `422` |
| `DELETE /categories/{category_id}` | admin | `204` | `404 CATEGORY_NOT_FOUND` |

Estoquista e cozinheiro nas escritas: `403 FORBIDDEN_ROLE` (`AdminContext`). Sem token: `401`.

- **`GET /categories`:** query `page`, `page_size`, `search` (até 80, sem acento, sem diferenciar maiúsculas, `%` e `_` literais), `status` (`active` · `inactive`; ausente = todas). Ordem: ativas primeiro, nome normalizado, `id`.
- **Corpo de `POST` e `PATCH`:** `{"name": "Massas"}` (1 a 80 caracteres depois de limpar os espaços). **`PATCH .../status`:** `{"is_active": false}` (booleano estrito).
- **`RecipeCategoryOut`:** `id`, `name`, `is_active`, `created_at`, `updated_at`. **`RecipeCategoryOptionOut`:** `id`, `name`.
- **`POST /categories/suggested`:** cria as sugeridas que faltam, na ordem da §6.2, tudo ou nada contra o limite: `{"created": [RecipeCategoryOut…], "skipped": ["Massas"]}`.

| Código | Mensagem (PT-BR) |
|--------|------------------|
| `CATEGORY_NOT_FOUND` | "Categoria não encontrada." |
| `CATEGORY_ALREADY_EXISTS` (campo `name`) | "Já existe uma categoria com este nome." · inativa: "Já existe uma categoria inativa com este nome. Reative-a na lista de categorias." |
| `CATEGORY_LIMIT_REACHED` | "Limite de 200 categorias atingido. Exclua ou reaproveite uma categoria existente." |

## 5. Schemas

`schemas/categories.py`, no padrão de `inventory/schemas/categories.py`; `clean_name` e `normalize_name` vêm de `src.modules.inventory.public` (Inventory 12 §6.1). Se esta spec for implementada antes da Inventory 12, a ordem do [roteiro](../ROTEIRO-IMPLEMENTACAO.md) está errada: pare e avise.

- `RecipeCategoryName`: `str`, `BeforeValidator(clean_name)`, `min_length=1`, `max_length=CATEGORY_NAME_MAX_LENGTH`.
- `RecipeCategoryStatus(StrEnum)`: `active`, `inactive`.
- `ListRecipeCategoriesQuery(PaginationParams)`, `extra="forbid"`: `search` (strip, máx. 80; em branco → `None`), `status`.
- `CreateRecipeCategoryRequest` e `UpdateRecipeCategoryRequest` (`extra="forbid"`): `name`. `UpdateRecipeCategoryStatusRequest` (`extra="forbid"`): `is_active: StrictBool`.
- `RecipeCategoryOut`, `RecipeCategoryOptionOut` (`from_attributes`), `SuggestedRecipeCategoriesOut(created: list[RecipeCategoryOut], skipped: list[str])`.

## 6. Especificação técnica

- **6.1. `public.py`:** `__all__ = []`; nada exposto ainda (decisão 5: o estoque nunca importa `recipes`). Regras: expor funções e tipos, nunca models ORM; nunca `commit`.
- **6.2. `constants.py`:** `CATEGORY_NAME_MAX_LENGTH = 80`; `CATEGORY_LIMIT_PER_COMPANY = 200` (limita `GET /categories/options`, como Inventory 01); `SUGGESTED_CATEGORIES` (decisão 25, nesta ordem): "Entradas", "Pratos Principais", "Massas", "Sobremesas", "Bebidas", "Bases, Molhos & Caldos".
- **6.3. `database/model.py`:** `RecipeCategory(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base)`, tabela `recipe_categories`: `name` String(80), `normalized_name` String(80), `is_active` Boolean (`server_default true`); `UniqueConstraint(company_id, normalized_name)` = `uq_recipe_categories_company_normalized_name`; `CheckConstraint("name <> ''")` = `name_not_blank` (`ck_recipe_categories_name_not_blank`).
- **6.4. `database/repository.py`:** toda função filtra por `company_id` e nenhuma faz `commit`: `count_categories`, `get_category(…, for_update)`, `find_category_by_normalized_name`, `list_categories(…, search, is_active, params)` (busca por `normalized_name ILIKE` com `escape_like` próprio do módulo; ordem `is_active DESC, normalized_name, id`), `list_active_categories`, `add_category`, `insert_categories_skipping_existing` (`ON CONFLICT DO NOTHING` na constraint única), `delete_category`.
- **6.5. `services/categories.py`:** mesmo fluxo de `inventory/services/categories.py`, sem auditoria e sem contagem de itens.
  - `create_category`: nome normalizado existente → `409 CATEGORY_ALREADY_EXISTS` (texto de inativa quando for o caso); limite → `409 CATEGORY_LIMIT_REACHED`; gravação em `begin_nested` para a corrida cair no mesmo `409` pela constraint.
  - `create_suggested_categories`: só as que faltam; tudo ou nada contra o limite; idempotente.
  - `rename_category`: `FOR UPDATE`; mesmo nome exibido → nada muda; nome de outra → `409`; `session.refresh(category, ["updated_at"])` depois do `commit`.
  - `set_category_status`: trava; mesmo status → nada; senão grava. Inativar não mexe nas fichas que já usam a categoria.
  - `delete_category`: trava e apaga (a regra "com fichas não pode" entra na Tech-spec 02).
  - Logs `recipes_category_created`, `recipes_suggested_categories_created`, `recipes_category_renamed`, `recipes_category_status_changed`, `recipes_category_deleted`, só com ids e contagens.
- **6.6. `errors.py`:** `category_not_found`, `category_already_exists(*, inactive)`, `category_limit_reached`, com códigos e mensagens da §4.
- **6.7. Migração:** `uv run alembic revision --autogenerate -m "recipes: create recipe_categories"` e conferir (skill `migration`; ler [`2026-10-08-host-alembic-uses-neon.md`](../../../docs/_shared/learn/2026-10-08-host-alembic-uses-neon.md)). `upgrade`: tabela `recipe_categories` com `id` UUID PK, `company_id` UUID, `created_by` UUID, `name` String(80), `normalized_name` String(80), `is_active` Boolean (`server_default true`), `created_at`/`updated_at` (TimestampMixin); `name_not_blank`; FK `company_id → companies.id` e `created_by → users.id`, ambas `ON DELETE RESTRICT`; unique `uq_recipe_categories_company_normalized_name`; índice `ix_recipe_categories_company_id`. `downgrade`: apaga o índice e a tabela.
- **6.8. `tests/modules/recipes/conftest.py`:** as fixtures do estoque não são visíveis por escopo de pasta; o conftest as **importa** por nome de `tests.modules.inventory.conftest` (`add_balance`, `add_movement`, `admin_a`, `admin_b`, `as_admin`, `as_admin_b`, `as_cook`, `as_stockist`, `category_a`, `company_a`, `company_b`, `cook_a`, `error`, `headers_of`, `make_category`, `make_item`, `stockist_a`, com `# noqa: F401`). Fixture própria: `make_recipe_category(company=None, **overrides)` (insert direto, empresa A por padrão). O teste de arquitetura só lê `src/`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Mesmos códigos de erro das categorias de insumo (cada feature chama as suas rotas) |
| D2 | Sem `recipe_count` e sem `CATEGORY_IN_USE` (a tabela `recipes` só nasce na Tech-spec 02); o campo novo só acrescenta ao contrato |
| D3 | Sem auditoria (decisão 33 do acordo) |
| D4 | Pastas `routers/`, `schemas/`, `services/` desde já (formato do `inventory`) |
| D5 | Rotas em `/api/v1/recipes/categories` (`rules/api-contract.md` §1) |

## 8. Ajustes em outras specs

- **Tech-spec 02:** `recipe_count` no `RecipeCategoryOut` (fichas ativas e inativas, uma consulta por resposta); `409 CATEGORY_IN_USE` na exclusão com fichas ("Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a."); FK `recipes.category_id → recipe_categories.id ON DELETE RESTRICT`; `422 CATEGORY_INACTIVE` ao escolher categoria inativa numa ficha.
- `specs/README.md` e `AGENT.md` §1: linha do módulo `tech-spec` (feito no planejamento).

## 9. Critérios de aceite

- [x] Migração: `upgrade` → `downgrade -1` (com confirmação) → `upgrade` no banco local; `alembic check` sem diferença.
- [x] As sete rotas da §4 respondem o contrato, com `Cache-Control: no-store`.
- [x] Escrita só pelo admin; leitura por todos; nada de outra empresa aparece nem é alterável (`404`).
- [x] `tests/test_architecture.py` verde com o módulo novo (importa do `inventory` e do `auth` só pelo `public.py`).
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

**`test_recipe_categories.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `GET /categories` sem token | `401` |
| 02 | Leitura (`GET /categories`, `/options`) por admin, estoquista e cozinheiro | `200` |
| 03 | Escritas (`POST`, `/suggested`, `PATCH`, `PATCH .../status`, `DELETE`) por estoquista e cozinheiro | `403 FORBIDDEN_ROLE` |
| 04 | Lista com categorias das empresas A e B | Só as da A; campos exatamente os do `RecipeCategoryOut` |
| 05 | Ordem com "Massas" inativa, "Entradas" e "Sobremesas" ativas | Entradas, Sobremesas, Massas |
| 06 | `search=sobremesa` e `search=SOBREMÊSA`; `search=%` e `search=_` | "Sobremesas" nos dois primeiros; os curingas são literais (nenhum resultado) |
| 07 | `status=inactive`; `status=other`; parâmetro desconhecido | Só inativas; `422`; `422` |
| 08 | Paginação com 25 categorias, `page_size=10`, `page=3` | 5 itens; `meta.total_items` 25, `total_pages` 3 |
| 09 | `/options` | Só as ativas da empresa, por nome, com `id` e `name` |
| 10 | `POST` com `"  Bases,   Molhos & Caldos  "` | `201`; `name` "Bases, Molhos & Caldos"; `created_by` = admin |
| 11 | `POST` com nome vazio, com 81 caracteres e com campo extra | `422` |
| 12 | `POST` com o nome de uma ativa ("massas" contra "Massas"); de uma inativa | `409 CATEGORY_ALREADY_EXISTS` campo `name`, com a mensagem de inativa no segundo |
| 13 | `POST` com o nome de uma categoria da empresa B | `201` |
| 14 | `POST` com 200 categorias na empresa | `409 CATEGORY_LIMIT_REACHED` |
| 15 | `POST /suggested` numa empresa vazia; de novo; com "Massas" já existente | As seis na ordem da §6.2; depois `created` vazio e as seis em `skipped`; com "Massas", cinco criadas e "Massas" em `skipped` |
| 16 | `POST /suggested` com 197 categorias (faltam 6) | `409 CATEGORY_LIMIT_REACHED`, nenhuma criada |
| 17 | `PATCH` renomeia "Massas" para "Massas Frescas"; para "massas frescas" (só caixa); para o nome de outra | `200` com `updated_at` novo; `200`; `409 CATEGORY_ALREADY_EXISTS` |
| 18 | `PATCH .../status` inativa e reativa; com o status atual | `200` nos três; o terceiro não muda `updated_at` |
| 19 | `PATCH .../status` com `"false"` (texto) | `422` |
| 20 | `DELETE` de uma categoria | `204`; some da lista |
| 21 | Escritas com id da empresa B e com id inexistente; `PATCH` com id inválido | `404 CATEGORY_NOT_FOUND`; `404`; `422` |
| 22 | Toda resposta de `/api/v1/recipes/categories` (sucesso e erro) | `Cache-Control: no-store` |

**`test_recipe_category_models.py`**

| # | Caso | Esperado |
|---|------|----------|
| 23 | Duas categorias com o mesmo `normalized_name` na mesma empresa; em empresas diferentes | `IntegrityError` em `uq_recipe_categories_company_normalized_name`; a segunda passa |
| 24 | Insert com `name = ''` | `IntegrityError` em `ck_recipe_categories_name_not_blank` |
