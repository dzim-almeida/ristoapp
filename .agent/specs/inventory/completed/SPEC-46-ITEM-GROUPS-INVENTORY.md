# Inventory 46 — Grupos de insumos (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 01 (categorias e auditoria), Inventory 12 (insumo produzido), Tech-spec 02 (`recipes.inventory_item_id`) — todas concluídas |
| Bloqueia     | Inventory 47 (grupo obrigatório no insumo), Inventory 48 (telas de grupos) |
| Referência   | [acordo dos grupos](../../../docs/inventory/ACORDO-GRUPOS.md) decisões 2, 6, 7, 10, 11, 15, 22, 24 e 25, §4 e §6; [ADR-003](../../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md) §2 e §5; estilo: [Inventory 01](SPEC-01-STRUCTURE-CATEGORIES-INVENTORY.md) e [Inventory 16](SPEC-16-CONSERVATION-MODES-INVENTORY.md). Sem Figma: as telas são da Inventory 48 |

> **Revisão 1 (2026-12-12) — vincular categoria inativa (decisão do usuário, ao aprovar a [Inventory 48](./SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md)):** `POST /groups/{id}/categories` com `category_id` de categoria **inativa** passa a vincular, em vez de `422 CATEGORY_INACTIVE` (D11, §4.7, §6.5 e caso 41). Motivo: sem a tela de categorias, uma categoria inativa fora de qualquer grupo não teria onde ser reativada. A mensagem `CATEGORY_ALREADY_EXISTS` de categoria inativa ("Reative-a na lista de categorias.") cita uma tela que sai; o diálogo de vínculo mostra texto próprio (Inventory 48 D4) e a mensagem da API só muda quando a Inventory 49 decidir o cadastro.

> **Revisão 2 (2026-12-12) — implementação:** migração `097ca7dd5579`. **Caso 53:** a outra conexão não **insere** um insumo novo em G1 (o desvincular segura o grupo com `FOR UPDATE` e a checagem da FK do `INSERT` pede `FOR KEY SHARE` na mesma linha: esperariam uma pela outra); ela troca para "Molhos" a categoria de um insumo que **já está** em G1, o que exercita do mesmo jeito o "apaga, depois conta" (§6.6). O caso 53 fica em `test_item_groups_concurrency.py`, com o 57 a 59, por precisar de commits reais. **Fora da lista:** nenhum arquivo de produção; nos testes, só os da §3 e o `conftest.py` do `inventory` (`insert_group`, `insert_link`, `make_group`, `link_category`, `make_item(group=...)`).

> **Revisão 3 (2026-12-12) — trava do grupo (Inventory 47, Revisão 1):** o `FOR UPDATE` do grupo (§6.5 e §6.6) passa a ser `FOR NO KEY UPDATE`: com `FOR UPDATE`, o desvincular entrava em deadlock com o cadastro de insumo da Inventory 47 (aprendizado em `_shared/learn`). As corridas do §6.6 continuam fechadas; os casos 57 a 59 e 53 seguem verdes.

> **Revisão 4 (2026-12-13) — opção "conta no CMV" ([Inventory 50](./SPEC-50-GROUP-CMV-FLAG-INVENTORY.md)):** `GroupOut` e `GroupDetailOut` ganham `counts_in_cmv`; `GET /groups` aceita o filtro `counts_in_cmv`; `PATCH /groups/{id}/cmv` (admin) muda a opção, também no grupo de sistema, com auditoria `update`. Renomear e excluir o grupo de sistema seguem recusados.

> **Revisão de 2026-12-30, [Inventory 70](./SPEC-70-PREPARO-NAMING-INVENTORY.md) ([ADR-005](../../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md)):** o grupo de sistema passa de "Produção" a **"Preparos"**, no banco; os dois nomes ficam reservados. A regra do grupo não muda.

> **Revisão 5 (2026-12-27) — posição da cor ([Inventory 66](./SPEC-66-GROUP-COLOR-POSITION-INVENTORY.md)):** o grupo comum nasce com `color_position`, a menor posição livre da empresa na paleta. O grupo de sistema fica com nulo. As respostas da API não mudam.

---

## 1. Objetivo

Criar o **grupo de insumo**, um nível acima da categoria (ADR-003 §2):

- tabelas `inventory_groups` e `inventory_group_categories` (vínculo N:N, decisão 7);
- coluna `inventory_items.group_id`, **ainda nula** aqui e preenchida pela **migração de dados** (decisões 6, 10 e 22);
- rotas de grupos e de vínculo de categoria (acordo §4): leitura para todos os papéis, escrita só para o admin (decisão 15), limites de 10 grupos e 15 categorias por grupo (decisão 2), nome único sem acento e sem diferença de maiúsculas (decisão 24), grupo de sistema **Produção** travado (decisões 10 e 11) e auditoria (decisão 25).

O insumo mantém a categoria obrigatória e a mesma API: grupo obrigatório, categoria opcional e grupo no cadastro, na edição, na lista, no resumo e na importação ficam para a Inventory 47.

## 2. Escopo

**Dentro:** models `InventoryGroup` e `InventoryGroupCategory`, `InventoryItem.group_id` nulo e o tipo `group` na auditoria; uma migração com schema, dados e `downgrade` (§6.2); as oito rotas do §4; limites com concorrência resolvida (§6.6), nome reservado "Produção" (D2) e grupo de sistema travado; testes de model, API, concorrência e da migração com dados (§10).

**Fora:**
- `group_id NOT NULL`, `category_id` opcional, `CATEGORY_NOT_IN_GROUP`, grupo no `POST/PATCH /items`, filtro `group_id` em `GET /items` e `/items/summary`, importação com "Grupo", fallback do `category` no `public.py` e o grupo Produção no insumo produzido criado depois da migração: **Inventory 47**.
- Sincronismo da categoria da sub-receita com o insumo produzido e fim de `SEMI_PREPARED_CATEGORY_NAME`: **Tech-spec 20** (decisão 10).
- Telas, schemas zod e `service.ts`: **Inventory 48**. Esta spec só acrescenta rotas e não altera nenhum `Out` existente (`api-contract` §7.1 e §7.2); os textos de erro são os da API e a volta do design pode revisá-los (skill `series` fase 4).
- Contagem, CMV, vendas e operacional (decisões 1 e 23); histórico de auditoria do grupo (nenhuma tela o pede).

---

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev>_inventory_create_item_groups.py` | criar | Tabelas, coluna, `CHECK` da auditoria, migração de dados e `downgrade` (§6.2). `down_revision = 'a5ec30c7b330'` (revisão de merge) |
| `backend/src/modules/inventory/constants.py` | alterar | `GROUP_NAME_MAX_LENGTH`, `GROUPS_PER_COMPANY_MAX`, `CATEGORIES_PER_GROUP_MAX`, `PRODUCTION_GROUP_NAME` (§6.1) |
| `backend/src/modules/inventory/database/model.py` | alterar | `AuditEntityType.GROUP`, `InventoryGroup`, `InventoryGroupCategory`, `InventoryItem.group_id`, nomes de constraint (§6.3) |
| `backend/src/modules/inventory/database/repository.py` | alterar | Consultas e escritas de grupo e vínculo, trava por empresa (§6.4) |
| `backend/src/modules/inventory/schemas/groups.py` | criar | Entradas e saídas (§5) |
| `backend/src/modules/inventory/services/groups.py` | criar | Casos de uso (§6.5) |
| `backend/src/modules/inventory/services/categories.py` | alterar | Extrai `insert_category` de `create_category` para o "criar e vincular" reaproveitar checagens, inserção e auditoria (§6.5.1); rotas de categoria iguais |
| `backend/src/modules/inventory/routers/groups.py` | criar | As oito rotas (§6.7) |
| `backend/src/modules/inventory/errors.py` | alterar | Oito fábricas (§4.9) |
| `backend/src/main.py` | alterar | `include_router` (`/api/v1/inventory` já está em `NO_STORE_PREFIXES`) |
| `backend/src/modules/inventory/README.md` | alterar | Linhas `routers/`, `services/` e `database/` citam os grupos |
| `backend/tests/modules/inventory/conftest.py` | alterar | `make_group`, `link_category`; `purge_company` apaga os grupos depois dos insumos |
| `backend/tests/modules/inventory/test_item_group_models.py` | criar | Casos 01 a 09 |
| `backend/tests/modules/inventory/test_item_groups.py` | criar | Casos 10 a 56 |
| `backend/tests/modules/inventory/test_item_groups_concurrency.py` | criar | Casos 57 a 59 |
| `backend/tests/modules/inventory/test_item_groups_migration.py` | criar | Casos 60 a 62 |

Conferido no código: `alembic/env.py` já importa o model do `inventory` (sem mudança) e `docker-compose.yml` não muda. `AuditEntityType` é lido por `services/{audit,categories,conservation_modes,items}.py` e `schemas/history.py`; o histórico do insumo filtra por `item_id` e o grupo tem `item_id = NULL`, então nunca aparece nele e o `z.enum` do frontend (`item.schema.ts:109`) não muda. As limpezas de teste com `commit` real (`recipes`, `sales`, `stock_count`) passam pela `purge_company` do `inventory`: uma mudança só. Nenhum teste existente quebra (o caso 08 da Inventory 01 segue recusando `entity_type = 'supplier'`; os testes do insumo produzido esperam "Semi-preparados", que esta spec não muda). `test_item_group*.py` não colide com `stock_count/test_groups_api/` (o pytest recusa arquivos de mesmo nome, Inventory 01 rev. 3).

---

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todas exigem `Authorization: Bearer` (sem token: `401 ACCESS_TOKEN_INVALID`); escrita por estoquista ou cozinheiro: `403 FORBIDDEN_ROLE` (decisão 15); `Cache-Control: no-store` em tudo, erros incluídos.

`GroupOut`: `id`, `name`, `is_system`, `category_count` (categorias vinculadas, ativas e inativas), `item_count` (insumos com `group_id` do grupo, ativos e inativos; até a Inventory 47 um insumo cadastrado pela API nasce sem grupo e não entra na conta), `created_at`, `updated_at`.

### 4.1. `GET /groups` — todos os papéis

`page`, `page_size` (`1`, `20`, `PaginationParams`); `search`: parte do nome, sem acento e sem diferença de maiúsculas (por `normalized_name`, como a Inventory 01 §4.1), vazio = sem busca, até 80 caracteres, `%` e `_` literais. `200` `PaginatedResponse[GroupOut]`, ordem `normalized_name`, `id`. Parâmetro desconhecido: `422`.

### 4.2. `GET /groups/options` — todos os papéis

`SuccessResponse[list[GroupOptionOut]]` (`id`, `name`, `is_system`), ordem de `normalized_name` e `id`, sem paginação (`api-contract` §4.7): o limite de 10 grupos (o de sistema pode ser o 11º, ADR-003 §3.2; a migração pode deixar mais, decisão 2) garante o tamanho.

### 4.3. `GET /groups/{group_id}` — todos os papéis

`SuccessResponse[GroupDetailOut]`: `GroupOut` mais `categories` (`id`, `name`, `is_active`, `item_count` = insumos **deste grupo** com a categoria), ativas primeiro, depois `normalized_name` e `id`. Inexistente ou de outra empresa: `404 GROUP_NOT_FOUND`; id fora de UUID: `422`.

### 4.4. `POST /groups` — admin

Corpo `{ "name": "Hortifrúti" }`; `201` `SuccessResponse[GroupOut]` com `is_system = false` e contagens zero. Na ordem:

| Situação | Resposta |
|----------|----------|
| Nome vazio, só espaços, acima de 80 caracteres, campo extra (inclusive `is_system`) | `422 VALIDATION_ERROR` |
| Nome normalizado `producao` (reservado ao grupo de sistema, D2), exista ou não o grupo na empresa | `409 GROUP_NAME_ALREADY_EXISTS`, `field: "name"`, mensagem de reservado |
| Já existe grupo com o mesmo nome normalizado | `409 GROUP_NAME_ALREADY_EXISTS`, `field: "name"` |
| A empresa já tem 10 grupos ou mais, o de sistema incluído (decisões 2 e 10) | `409 GROUP_LIMIT_REACHED` |

### 4.5. `PATCH /groups/{group_id}` — admin

Corpo `{ "name": ... }`; `200` `SuccessResponse[GroupOut]`. Na ordem: `404 GROUP_NOT_FOUND`; grupo de sistema → `409 GROUP_SYSTEM_LOCKED`; nome idêntico ao atual → `200` sem alteração e sem auditoria; reservado ou igual ao de outro grupo → `409 GROUP_NAME_ALREADY_EXISTS`. Mudar só maiúsculas ou acentos do próprio grupo é permitido.

### 4.6. `DELETE /groups/{group_id}` — admin

`204`, exclusão física; os vínculos saem junto (`CASCADE`) e as categorias ficam. Na ordem: `404 GROUP_NOT_FOUND`; sistema → `409 GROUP_SYSTEM_LOCKED`; com insumos (ativos ou inativos) → `409 GROUP_IN_USE`, com a contagem na mensagem (decisão 11).

### 4.7. `POST /groups/{group_id}/categories` — admin

Cria e vincula (`{ "name": "Folhas" }`) **ou** vincula uma existente (`{ "category_id": "9b3a…" }`), nunca os dois (decisão 7; acordo §3). `201` `SuccessResponse[GroupDetailOut]` do grupo já com a categoria. Na ordem:

| Situação | Resposta |
|----------|----------|
| Nenhum dos dois campos, os dois, campo extra, `name` inválido como no §4.4, `category_id` fora de UUID | `422 VALIDATION_ERROR` |
| Grupo inexistente ou de outra empresa | `404 GROUP_NOT_FOUND` |
| Grupo de sistema (as categorias vêm das fichas, acordo §3) | `409 GROUP_SYSTEM_LOCKED` |
| `category_id` inexistente ou de outra empresa | `404 CATEGORY_NOT_FOUND`, `field: "category_id"` |
| `category_id` de categoria inativa | Permitido: vincula e aparece com `is_active = false` (Revisão 1) |
| `category_id` já vinculada a este grupo | `409 CATEGORY_ALREADY_IN_GROUP`, `field: "category_id"` |
| O grupo já tem 15 categorias | `409 GROUP_CATEGORY_LIMIT_REACHED` |
| `name` igual (normalizado) a categoria da empresa, ativa ou inativa | `409 CATEGORY_ALREADY_EXISTS`, `field: "name"`, mensagens atuais (D5) |
| `name` com a empresa já em 200 categorias | `409 CATEGORY_LIMIT_REACHED` |

A mesma categoria pode estar em vários grupos (decisão 7). Renomear e inativar continuam em `PATCH /categories/{id}` e `/status` (decisão 16), sem mudança.

### 4.8. `DELETE /groups/{group_id}/categories/{category_id}` — admin

`204`; a categoria continua existindo. Na ordem: `404 GROUP_NOT_FOUND`; sistema → `409 GROUP_SYSTEM_LOCKED`; categoria inexistente, de outra empresa ou não vinculada a este grupo → `404 CATEGORY_NOT_FOUND`; algum insumo **deste grupo** com a categoria → `409 CATEGORY_IN_USE_IN_GROUP` (decisão 7; insumos de outro grupo com a mesma categoria não impedem).

### 4.9. Códigos de erro — `inventory/errors.py`

| Código | Status | Mensagem (tela) | `field` |
|--------|--------|-----------------|---------|
| `GROUP_NOT_FOUND` | `404` | "Grupo não encontrado." | — |
| `GROUP_NAME_ALREADY_EXISTS` | `409` | "Já existe um grupo com este nome." · Reservado: "O nome Produção é reservado para o grupo dos insumos produzidos." | `name` |
| `GROUP_LIMIT_REACHED` | `409` | "Limite de 10 grupos atingido. Exclua um grupo sem insumos ou reaproveite um existente." | — |
| `GROUP_IN_USE` | `409` | "Este grupo tem 1 insumo e não pode ser excluído. Mova o insumo para outro grupo antes." · Plural: "Este grupo tem 3 insumos e não pode ser excluído. Mova os insumos para outro grupo antes." | — |
| `GROUP_SYSTEM_LOCKED` | `409` | "O grupo Produção é mantido pelo sistema e não pode ser alterado." | — |
| `GROUP_CATEGORY_LIMIT_REACHED` | `409` | "Limite de 15 categorias neste grupo atingido. Desvincule uma categoria antes de adicionar outra." | — |
| `CATEGORY_ALREADY_IN_GROUP` | `409` | "Esta categoria já está neste grupo." | `category_id` |
| `CATEGORY_IN_USE_IN_GROUP` | `409` | "Esta categoria tem insumos neste grupo e não pode ser desvinculada. Troque a categoria desses insumos antes." | — |

Reaproveitados sem mudança: `CATEGORY_NOT_FOUND` (`category_not_found()` no path, `category_not_found_for_item()` no corpo, já com `field: "category_id"`), `CATEGORY_INACTIVE` (só cadastro e edição do insumo, Inventory 47; o vínculo não o usa mais, Revisão 1), `CATEGORY_ALREADY_EXISTS`, `CATEGORY_LIMIT_REACHED`.

---

## 5. Schemas — `inventory/schemas/groups.py`

`GroupName` = `clean_name` (`BeforeValidator`) + 1 a `GROUP_NAME_MAX_LENGTH` caracteres. Todas as entradas com `extra="forbid"`.

| Schema | Campos |
|--------|--------|
| `ListGroupsQuery(PaginationParams)` | `search` (aparado, até `GROUP_NAME_MAX_LENGTH`; vazio vira `None`) |
| `CreateGroupRequest`, `UpdateGroupRequest` | `name: GroupName` (sem `company_id`, `created_by` nem `is_system`: o sistema nunca é criado pela API) |
| `LinkGroupCategoryRequest` | `name: CategoryName \| None`, `category_id: UUID \| None`; validador `exactly_one` ("send either name or category_id") |
| `GroupOut` | `id`, `name`, `is_system`, `category_count`, `item_count`, `created_at`, `updated_at` |
| `GroupOptionOut` | `id`, `name`, `is_system` (`from_attributes`) |
| `GroupCategoryOut` | `id`, `name`, `is_active`, `item_count` (insumos DESTE grupo com a categoria) |
| `GroupDetailOut(GroupOut)` | `categories: list[GroupCategoryOut]` |

`GROUP_NAME_MAX_LENGTH = CATEGORY_NAME_MAX_LENGTH = 80`: o grupo migrado nasce do nome da categoria (decisão 6).

---

## 6. Especificação técnica

### 6.1. `inventory/constants.py`

`GROUP_NAME_MAX_LENGTH = 80`, `GROUPS_PER_COMPANY_MAX = 10` (o de sistema conta; só o sistema passa dele), `CATEGORIES_PER_GROUP_MAX = 15`, `PRODUCTION_GROUP_NAME = "Produção"` (nome reservado). A migração **não** importa as constantes: grava os literais (`'Produção'`, `'producao'`), pois não muda quando o código muda (skill `migration` §2, regra 3).

### 6.2. Migração — `alembic/versions/<rev>_inventory_create_item_groups.py`

Mensagem `inventory: create item groups`; `down_revision = 'a5ec30c7b330'`. Gerar com `--autogenerate` e revisar (skill `migration` §1.5); a parte de dados é escrita à mão com `op.execute(sa.text(...))`, sem ORM.

#### 6.2.1. Schema (`upgrade`, nesta ordem)

1. `inventory_groups` (colunas do §6.3): `pk_inventory_groups`, `fk_inventory_groups_company_id_companies` e `fk_inventory_groups_created_by_users` (`RESTRICT`), `uq_inventory_groups_company_normalized_name`, `ck_inventory_groups_name_not_blank`; índices `ix_inventory_groups_company_id` e o parcial único `uq_inventory_groups_company_system` (`company_id WHERE is_system`).
2. `inventory_group_categories`: `pk_inventory_group_categories`, FKs de `company_id` e `created_by` (`RESTRICT`), `fk_inventory_group_categories_group_id_inventory_groups` e `..._category_id_inventory_categories` (`CASCADE`), `uq_inventory_group_categories_group_category`; índices `ix_inventory_group_categories_company_id` e `..._category_id`.
3. `inventory_items.group_id UUID NULL`, `fk_inventory_items_group_id_inventory_groups` (`RESTRICT`) e `ix_inventory_items_group_id`.
4. `CHECK` da auditoria como na Inventory 16 (`f8883c6f2e2f`): troca `ck_inventory_audit_logs_entity_type_valid` para `entity_type IN ('category', 'item', 'package', 'conservation_mode', 'group')`.

#### 6.2.2. Dados (`upgrade`, depois do schema, nesta ordem)

Regras (decisões 6, 10, 22 e 24; D1 a D4). Sem `company_id` no `WHERE`: a migração percorre todas as empresas e cada junção casa `company_id` dos dois lados.

1. **Grupo de sistema Produção** para cada empresa com pelo menos um insumo produzido (`kind = 'semi_prepared'`), `created_by` do produzido mais antigo (`DISTINCT ON (company_id)` por `created_at`, `id`).
2. **Um grupo por categoria usada por insumo comprado** (`kind = 'raw'`), ativo ou inativo, com nome e `normalized_name` da categoria (já normalizado, a unicidade da decisão 24 vale sem recalcular) e `created_by` da categoria. Categoria de nome normalizado `producao` gera "`<nome> (comprados)`" (D2); se esse nome já existe como grupo, reaproveita (decisão 6); `ON CONFLICT ON CONSTRAINT uq_inventory_groups_company_normalized_name DO NOTHING`. Categoria sem insumo não gera grupo (D3).
3. **Insumo comprado** vai para o grupo da sua categoria e **mantém a categoria** (decisão 6).
4. **Categorias de estoque** com o nome das categorias de ficha de sub-receitas com insumo produzido, criadas se faltarem (decisão 10; `ON CONFLICT ... uq_inventory_categories_company_normalized_name DO NOTHING`).
5. **Insumo produzido** passa para a categoria de estoque de mesmo nome normalizado da categoria da sua sub-receita (`recipes.inventory_item_id` → `recipe_categories`); sem ficha (órfão) mantém a categoria atual.
6. **Insumo produzido** vai para o grupo Produção.
7. **Vínculos:** cada par (grupo, categoria) usado por algum insumo vira um vínculo, com `created_by` da categoria.
8. **"Semi-preparados"** (`normalized_name = 'semi-preparados'`) sem insumos depois disso é excluída (decisão 22), inclusive a que já estava vazia antes.
9. **Guarda:** `RAISE EXCEPTION 'inventory items left without a group'` se sobrar insumo com `group_id` nulo.

Limites não são aplicados (decisão 2). `updated_at` dos insumos não muda (o `onupdate` é do ORM). Nenhuma auditoria é gravada (D4). Empresa sem insumos não ganha grupo.

**Conferido em 2026-12-12** num Postgres 16 descartável (schema mínimo, sem Alembic): empresa com "Laticínios" (2 comprados), "Carnes" inativa (1), "Vazia" (0), "Produção" (1), "Produção (comprados)" (1), "Molhos" (1) e "Semi-preparados" (2 produzidos com ficha, de categorias de ficha "Molhos" e "Bases", e 1 órfão); outra só com produzido; outra só com "PRODUÇÃO" comprada. Resultado: grupos Carnes, Laticínios, Molhos, Produção (sistema) e um só "Produção (comprados)" com as duas categorias; "Bases" criada; produzidos em Molhos e Bases, o órfão em "Semi-preparados" (que fica); "Semi-preparados" da segunda empresa excluída; "Vazia" sem grupo; nenhum insumo sem grupo. O `ON CONFLICT DO NOTHING` descarta também a segunda linha da mesma chave no mesmo `INSERT`.

#### 6.2.3. `downgrade`

1. Recusa (`RAISE EXCEPTION 'inventory groups have audit history; refusing to downgrade'`) quando há auditoria com `entity_type = 'group'` (o log é somente-inserção, como Inventory 16 e Transactions 11 D7; D6).
2. Produzidos voltam à categoria de sistema "Semi-preparados" da Inventory 12, recriada se foi excluída.
3. `CHECK` da auditoria volta à lista sem `'group'`.
4. Em ordem inversa: índice e FK de `inventory_items.group_id`, a coluna, `inventory_group_categories`, `inventory_groups`.

A migração de dados não grava auditoria (D4), então a descida logo depois da subida funciona. As categorias criadas no passo 4 ficam (são dados válidos e o admin pode excluí-las sem insumos). O insumo comprado não perde nada (a categoria nunca saiu dele). A reversão da ADR-003 §5 ("recria a categoria a partir do grupo dos insumos sem categoria") vale para a Inventory 47, quando a categoria fica opcional (§8).

#### 6.2.4. Validação da migração (skill `migration` §1.6; aprendizados de `_shared`)

Cada passo num comando próprio, sem pipe ([aprendizado](../../../docs/_shared/learn/2026-10-13-alembic-chain-hides-failed-upgrade.md)), contra banco local ou de testes:

1. `uv run alembic heads` com uma head só ([aprendizado do merge](../../../docs/_shared/learn/2026-12-10-alembic-merge-point-downgrade-ambiguous.md)); o `downgrade -1` volta para `a5ec30c7b330` sem ambiguidade (a revisão nova tem um pai só).
2. `upgrade head` → `alembic current` igual à revisão nova → `downgrade -1` (**com a confirmação do usuário**, `AGENT.md` §6.2: apaga os grupos e vínculos) → `upgrade head` → `alembic check` sem diferença.
3. **Schema:** `pg_dump --schema-only --no-owner` depois do `downgrade` contra um banco de referência só em `a5ec30c7b330`; diferença esperada só no token do `\restrict` ([aprendizado](../../../docs/_shared/learn/2026-12-04-downgrade-checked-by-schema-diff.md)).
4. **Dados:** casos 60 a 62 (§10.4) sobem e descem a migração com dados reais de teste num banco próprio.
5. Na nuvem, se a camada de permissões recusar o `downgrade -1`, não insista nem contorne: registre "não verificado" com o motivo e peça ao usuário que rode localmente ([aprendizado](../../../docs/_shared/learn/2026-11-25-cloud-downgrade-blocked-by-permission.md)).

### 6.3. `inventory/database/model.py`

- Constantes: `GROUP_UNIQUE_NAME_CONSTRAINT = "uq_inventory_groups_company_normalized_name"`, `GROUP_SYSTEM_INDEX = "uq_inventory_groups_company_system"`, `GROUP_CATEGORY_UNIQUE_CONSTRAINT = "uq_inventory_group_categories_group_category"`, `ITEM_GROUP_FK_CONSTRAINT = "fk_inventory_items_group_id_inventory_groups"`.
- `AuditEntityType.GROUP = "group"`.
- `InventoryGroup(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base)`, tabela `inventory_groups`: renomeado e excluído, nunca inativado (decisão 11); o de sistema é travado (decisão 10). Colunas `name` e `normalized_name` (`String(GROUP_NAME_MAX_LENGTH)`, não nulas) e `is_system` (`Boolean`, `server_default false`). Constraints: unicidade `(company_id, normalized_name)`, `CheckConstraint("name <> ''", name="name_not_blank")` e índice único parcial `GROUP_SYSTEM_INDEX` em `company_id WHERE is_system` (um de sistema por empresa).
- `InventoryGroupCategory(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base)`, tabela `inventory_group_categories` (decisão 7: N:N): `group_id` (FK `inventory_groups.id`, `CASCADE`), `category_id` (FK `inventory_categories.id`, `CASCADE`, indexada), `created_at` (`server_default now()`); unicidade `(group_id, category_id)`.
- `InventoryItem.group_id`, depois de `category_id`: FK `inventory_groups.id` `RESTRICT`, nulo, indexado (preenchido pela migração; `NOT NULL` só na Inventory 47).

Sem `relationship` para o grupo (YAGNI: nenhuma leitura do insumo o usa antes da Inventory 47); a unicidade `(group_id, category_id)` já indexa as buscas por grupo.

### 6.4. `inventory/database/repository.py`

Todas filtram por `company_id` (regra de backend §5):

| Função | O quê |
|--------|-------|
| `lock_company_groups(session, *, company_id)` | `pg_advisory_xact_lock(hashtextextended(f"inventory_groups:{company_id}", 0))`, como `recipes.lock_company_recipes`: serializa as criações de grupo da empresa até o `commit` |
| `count_groups` | Todos, o de sistema incluído |
| `get_group(..., for_update=False)` | `FOR UPDATE` quando pedido |
| `find_group_by_normalized_name` | — |
| `list_groups(..., search, params) -> (list, total)` | `normalized_name ILIKE` com `escape_like(normalize_name(search))`; ordem `normalized_name`, `id` |
| `list_group_options` | Todos, mesma ordem |
| `add_group`, `delete_group` | `flush` |
| `count_items_by_group(..., group_ids) -> dict` | Insumos ativos e inativos; grupos sem insumos ausentes |
| `count_categories_by_group(..., group_ids) -> dict` | Vínculos |
| `list_group_categories(..., group_id) -> list[(InventoryCategory, int)]` | Categorias vinculadas com a contagem de insumos do grupo nelas, numa consulta (`LEFT JOIN` agregado); ordem do §4.3 |
| `count_group_categories` | Para o limite de 15 |
| `is_category_linked` | — |
| `add_group_category(session, link)` | `flush` |
| `delete_group_category(...) -> bool` | `DELETE ... RETURNING id`; `False` sem vínculo |
| `count_items_in_group_category` | — |
| `category_names_of_group` | Nomes em ordem de `normalized_name`, para o snapshot da exclusão |

### 6.5. `inventory/services/groups.py`

Padrão da Inventory 01 §6.7: o serviço recebe o `SecurityContext` (leituras, `TenantContext`), não conhece envelope, faz `commit` nas escritas e registra um log por escrita efetiva (`inventory_group_created`, `_renamed`, `_deleted`, `_category_linked` com `created_category: bool`, `_category_unlinked`), só com ids. `group_snapshot` = `{"name": group.name}`; `audit_group` chama `audit.record(entity_type=GROUP, entity_id=group.id, item_id=None, entity_name=group.name, ...)`; `_is_reserved(normalized)` compara com `normalize_name(PRODUCTION_GROUP_NAME)`.

Auditoria (decisão 25), uma entrada por escrita efetiva, `entity_type = group`, `item_id = NULL`:

| Ação | `action` | `changes` |
|------|----------|-----------|
| Criar | `create` | `{"name": {"from": null, "to": "Hortifrúti"}}` |
| Renomear | `update` | `{"name": {"from": "Hortifrúti", "to": "Hortifrúti e Ovos"}}` |
| Excluir | `delete` | `{"categories": {"from": ["Folhas", "Frutas"], "to": null}, "name": {"from": "Hortifrúti", "to": null}}` (`audit.diff(snapshot, {})`, gravado **antes** do `DELETE`, como a categoria) |
| Vincular | `update` | `{"category": {"from": null, "to": "Folhas"}}` |
| Desvincular | `update` | `{"category": {"from": "Folhas", "to": null}}` |

"Criar e vincular" grava também o `create` da categoria. O `CASCADE` dos vínculos quando uma **categoria** é excluída não grava auditoria de grupo: o `delete` da categoria já está no log (D8).

#### 6.5.1. `categories.insert_category`

Extraído de `create_category`, sem `commit`: checa o nome (`CATEGORY_ALREADY_EXISTS`, ativa ou inativa) e o limite de 200 (`CATEGORY_LIMIT_REACHED`), insere com o savepoint de `_flush_name` e grava o `create`. `create_category` = `insert_category` + `commit` + log + `_to_out(category, 0)`. Os casos 27 a 33 da Inventory 01 valem sem mudança.

#### 6.5.2. Casos de uso

- **`list_groups` / `list_group_options` / `get_group_detail`:** contagens em uma consulta por resposta, nunca uma por linha (como `_item_counts` das categorias).
- **`create_group`:** `normalize_name` → reservado? (`409`, D2) → `lock_company_groups` → nome existente? (`409`) → `count_groups >= GROUPS_PER_COMPANY_MAX`? (`409 GROUP_LIMIT_REACHED`) → `add_group` num savepoint (perder a corrida da unicidade vira o mesmo `409`, como `_flush_name`) → auditoria → `commit` → `GroupOut` com contagens zero.
- **`rename_group`:** `get_group(for_update=True)` (`404`) → sistema? (`409 GROUP_SYSTEM_LOCKED`) → nome idêntico? `200` sem auditoria → reservado? → outro grupo com o nome? → escrita num savepoint → auditoria → `commit` → `session.refresh(group, ["updated_at"])` → `GroupOut` com contagens.
- **`delete_group`:** `get_group(for_update=True)` → sistema? → `count_items_by_group > 0`? `409 GROUP_IN_USE` com a contagem → savepoint { auditoria `delete` com snapshot e categorias; `delete_group` } → `IntegrityError` com `ITEM_GROUP_FK_CONSTRAINT` (insumo gravado no grupo por outra transação) desfaz o savepoint, recontra e responde `409 GROUP_IN_USE` → `commit`.
- **`link_category`:** `get_group(for_update=True)` → sistema? → modo `category_id`: `get_category(for_share=True)` (`404` com `field`; a inativa passa, Revisão 1), já vinculada (`409`) → `count_group_categories >= CATEGORIES_PER_GROUP_MAX`? (`409`) → modo `name`: `insert_category` → `add_group_category` num savepoint (unicidade vira `409 CATEGORY_ALREADY_IN_GROUP`) → auditoria → `commit` → `GroupDetailOut`.
- **`unlink_category`:** `get_group(for_update=True)` → sistema? → `get_category` (`404 CATEGORY_NOT_FOUND`) → savepoint { `delete_group_category` (`False` → `404 CATEGORY_NOT_FOUND`); **depois** `count_items_in_group_category > 0` → `409 CATEGORY_IN_USE_IN_GROUP`, que desfaz o savepoint e devolve o vínculo } → auditoria → `commit`. A ordem "apaga, depois conta" fecha a corrida com a Inventory 47 (§6.6).

### 6.6. Concorrência

| Corrida | Como fecha |
|---------|------------|
| Duas criações de grupo com 9 na empresa | `lock_company_groups` antes de contar: a segunda espera o `commit` da primeira e vê 10 (caso 57) |
| Duas criações com o mesmo nome | A mesma trava; `uq_inventory_groups_company_normalized_name` como rede (caso 59) |
| Dois vínculos no mesmo grupo com 14 categorias | `FOR UPDATE` no grupo antes de contar (caso 58) |
| Vincular e desvincular, renomear e excluir o mesmo grupo | O mesmo `FOR UPDATE` |
| Excluir o grupo × gravar insumo nele (Inventory 47) | `fk_inventory_items_group_id_inventory_groups` (`RESTRICT`) → `409 GROUP_IN_USE` (caso 40) |
| Desvincular × gravar insumo com a categoria no grupo (Inventory 47) | Contrato para a 47 (§8): a escrita do insumo lê o vínculo com `FOR SHARE`. O `DELETE` do vínculo espera esse `commit` e a contagem, feita **depois** do `DELETE` num comando novo (`READ COMMITTED`), já vê o insumo → `409`. Se o desvincular chega antes, a leitura `FOR SHARE` da 47 espera e não acha o vínculo → `422 CATEGORY_NOT_IN_GROUP` |

### 6.7. `inventory/routers/groups.py`

`APIRouter(prefix="/api/v1/inventory", tags=["inventory"])`, como `routers/categories.py`. Leituras com `CurrentContext`, escritas com `AdminContext`. `GET /groups/options` antes de `GET /groups/{group_id}` (`api-contract` §1.4). `response_model` nas rotas com corpo; `DELETE` responde `Response(status_code=204)`. Registrado no `main.py` ao lado de `inventory_categories_router`.

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O grupo de sistema é marcado pela coluna `is_system` (índice único parcial: um por empresa), não achado só pelo nome | O acordo §4 já põe `is_system` na saída; a coluna não depende de o nome nunca colidir. Aprovado em 2026-12-12 (a decisão 10 dizia "achado pelo nome normalizado") |
| D2 | "Produção" (normalizado `producao`) é **reservado** a todas as empresas, exista ou não o grupo de sistema; na migração, a categoria de insumo comprado com esse nome gera o grupo "`<nome> (comprados)`" | Sem a reserva, um grupo "Produção" criado pelo admin numa empresa sem produzidos seria tomado pelo sistema depois. Aprovado em 2026-12-12; fecha o risco do acordo §6 |
| D3 | Categoria sem insumo não ganha grupo nem vínculo na migração | A decisão 6 cria grupo "para cada insumo"; um grupo por categoria vazia passaria do limite de 10 sem uso. Fica disponível para "vincular existente". Aprovado em 2026-12-12 |
| D4 | A migração de dados não grava auditoria | O registro exige autor (`actor_name`) e nenhuma pessoa agiu; sem registro, a descida logo depois da subida funciona (D6). O histórico do insumo não mostra a troca de categoria do produzido feita pela migração |
| D5 | Em "criar e vincular", nome já usado por outra categoria → `409 CATEGORY_ALREADY_EXISTS`, sem vincular a existente | As duas ações são explícitas na tela (decisão 16): o admin escolhe "vincular existente" e vê qual entra. Mesmo código e mensagens da criação de categoria |
| D6 | O `downgrade` recusa quando há auditoria de grupo | O log é somente-inserção (Inventory 01, decisão 3); mesmo padrão da Inventory 16 e Transactions 11 D7. Aprovado em 2026-12-12; a ADR-003 §5, que dizia que a auditoria "é perdida", ganha nota (§8) |
| D7 | O grupo de sistema não aceita vincular nem desvincular pela API | As categorias vêm das fichas (decisão 10; acordo §3). O sincronismo é da Tech-spec 20, pelo serviço, não pela rota |
| D8 | Vínculo com `CASCADE` dos dois lados; excluir uma categoria leva os vínculos sem auditoria de grupo | Só se exclui categoria sem insumos (Inventory 02), então o vínculo não guarda nada; o `delete` da categoria já está no log |
| D9 | `item_count` do grupo e da categoria no detalhe contam insumos ativos e inativos | Mesmo critério do `CategoryOut.item_count`; é o que bloqueia excluir e desvincular |
| D10 | Limite de 10 contado com a trava por empresa (`pg_advisory_xact_lock`); limite de 15 com `FOR UPDATE` no grupo | Os limites da série têm caso de concorrência (categoria e modo de conservação contam sem trava, Inventory 01 D3); a trava por chave segue `recipes.lock_company_recipes` e não toca `companies` do `auth` |
| D11 | ~~Vincular categoria inativa → `422 CATEGORY_INACTIVE`~~ **(Revisão 1)** Vincular categoria inativa é permitido | Sem a tela de categorias (decisão 16), uma categoria inativa sem grupo não teria onde ser reativada e o nome ficaria preso. Vinculada, aparece "Inativa" no detalhe do grupo, onde existe "Reativar". O cadastro de insumo segue recusando categoria inativa (`CATEGORY_INACTIVE`, Inventory 47) |
| D12 | Teste da migração em banco próprio, `ristoapp_migration_groups_test` | O `ristoapp_migration_test` da Stock-Count 29 fica parado em `76c98ea50f7d`; dividir o banco faria um teste depender da ordem do outro |
| D13 | O insumo cadastrado pela API até a Inventory 47 nasce sem grupo | A API do insumo é da 47 (acordo §5); a série vai para a `develop` num PR único, então nenhum ambiente compartilhado vê o intervalo |

---

## 8. Ajustes em outras specs

A aplicar quando as specs forem escritas (a coordenadora registra no índice e no roteiro):

- **Inventory 47:** a migração do `NOT NULL` preenche antes o `group_id` dos insumos que ficaram nulos (bancos de desenvolvimento com insumos cadastrados no intervalo, D13), com a regra do §6.2.2, e só então troca para `NOT NULL`; o `downgrade` da 47 é onde vale a reversão da ADR-003 §5; a escrita do insumo com grupo e categoria lê o vínculo `(group_id, category_id)` com `FOR SHARE` (§6.6) e responde `422 CATEGORY_NOT_IN_GROUP` sem ele; o insumo produzido criado depois da migração vai para o grupo Produção, criado sob demanda com `is_system = true` (ignorando o limite, decisão 10), protegido pelo `uq_inventory_groups_company_system`.
- **Tech-spec 20:** o sincronismo vincula a categoria da sub-receita ao grupo de sistema pelo serviço (as rotas recusam, D7) e aposenta `SEMI_PREPARED_CATEGORY_NAME`. Até lá, o produzido novo ainda cai em "Semi-preparados" (recriada sob demanda, Inventory 12).
- **Inventory 48:** a mensagem de `CATEGORY_ALREADY_EXISTS` para categoria inativa ("Reative-a na lista de categorias.") cita uma tela que sai (decisão 16); revisar com a volta do design. A categoria sem grupo (D3) só aparece no "vincular existente" do detalhe.
- **ADR-003 §5:** ganha a nota de que o `downgrade` da 46 recusa com auditoria de grupo (D6, aprovada); a coordenadora edita a ADR.

---
## 9. Critérios de aceite

- [x] A migração cria as duas tabelas, a coluna, os índices e o `CHECK` do §6.2.1; os passos 1 a 9 do §6.2.2 rodam sem erro num banco com dados (casos 60 a 62).
- [x] `upgrade head` → `downgrade -1` (com a confirmação do usuário) → `upgrade head` no banco local; `alembic check` sem diferença; schema depois do `downgrade` igual ao de um banco em `a5ec30c7b330` (§6.2.4). Se a permissão do ambiente recusar o `downgrade`, registrado como "não verificado".
- [x] Leituras de grupo funcionam para os três papéis; escritas recusam estoquista e cozinheiro com `403 FORBIDDEN_ROLE`; sem token, `401`.
- [x] Nenhuma rota lê ou altera grupo, vínculo ou categoria de outra empresa (`404`).
- [x] Limites de 10 grupos e 15 categorias por grupo valem também sob concorrência real (casos 57 a 59).
- [x] Nome único sem acento e sem maiúsculas; "Produção" reservado; o grupo de sistema não renomeia, não exclui e não aceita vincular nem desvincular.
- [x] Excluir grupo com insumos e desvincular categoria em uso no grupo respondem `409`, inclusive na corrida (casos 40 e 53).
- [x] Toda escrita efetiva gera exatamente os registros de auditoria do §6.5; escrita sem mudança não gera.
- [x] As rotas de categoria (Inventory 01 e 02) continuam com o mesmo comportamento.
- [x] `python3 .agent/tools/check_harness.py` sem achados (README do módulo atualizado).
- [x] Suíte completa do backend verde com `TEST_DB=local` (os casos da migração só rodam com o Postgres local). Por instrução do usuário (2026-12-12), a suíte completa roda uma vez ao fim das três specs do backend da série (46, 47 e Tech-spec 20); nesta spec, os testes dela e os de categoria (132 passed)

## 10. Casos de teste

**Banco e fixtures.** `db_session` com rollback por teste; erro esperado do banco embrulhado em `begin_nested()` (Inventory 01 §10). No `conftest.py` do `inventory`: `make_group(company, name=..., is_system=False)` insere direto no banco (com o `normalized_name`); `link_category(group, category)` grava o vínculo; `make_item(..., group=...)` passa a aceitar o grupo. A `purge_company` apaga `InventoryGroup` da empresa **depois** dos insumos e antes das categorias (os vínculos saem pelo `CASCADE`). Os testes de concorrência usam `committed_company` (commits reais). Nomes de teste e dados são fictícios.

### 10.1. `test_item_group_models.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | Dois grupos da mesma empresa com o mesmo `normalized_name` | `IntegrityError` com `uq_inventory_groups_company_normalized_name`; em empresas diferentes, aceito |
| 02 | Grupo com `name = ''` | `IntegrityError` com `ck_inventory_groups_name_not_blank` |
| 03 | Dois grupos `is_system = true` na mesma empresa | `IntegrityError` com `uq_inventory_groups_company_system`; um em cada empresa, aceito |
| 04 | `is_system` sem valor informado | `false` (`server_default`) |
| 05 | O mesmo vínculo (grupo, categoria) duas vezes | `IntegrityError` com `uq_inventory_group_categories_group_category` |
| 06 | `DELETE` de grupo com um insumo nele | `IntegrityError` com `fk_inventory_items_group_id_inventory_groups` |
| 07 | `DELETE` de grupo sem insumos e com dois vínculos | Aceito; os vínculos somem; as categorias ficam |
| 08 | `DELETE` de categoria sem insumos vinculada a dois grupos | Aceito; os dois vínculos somem; os grupos ficam |
| 09 | Registro de auditoria com `entity_type = 'group'` | Aceito (o caso 08 da Inventory 01, `supplier`, continua recusado) |

### 10.2. `test_item_groups.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 10 | `GET /groups` sem token | `401 ACCESS_TOKEN_INVALID` |
| 11 | `GET /groups`, `GET /groups/options` e `GET /groups/{id}` com admin, estoquista e cozinheiro | `200` nos três |
| 12 | As seis rotas de escrita com estoquista e com cozinheiro | `403 FORBIDDEN_ROLE` em todas; nada gravado, nenhuma auditoria |
| 13 | Admin de A lista com grupos em A e em B | Só os de A |
| 14 | Campos de um item da lista | Exatamente `id`, `name`, `is_system`, `category_count`, `item_count`, `created_at`, `updated_at` |
| 15 | Ordem com "Secos", "bebidas" e "Carnes" | "bebidas", "Carnes", "Secos" |
| 16 | `search=hortifruti` com "Hortifrúti"; `search=%` com "Secos" e "100%_Natural"; `search="   "` | Encontra; só "100%_Natural"; igual a sem busca |
| 17 | `page_size=2` com 5 grupos; parâmetro desconhecido (`company_id=...`) | 2 itens, `total_items = 5`, `total_pages = 3`; `422` |
| 18 | Grupo com 2 categorias vinculadas e 3 insumos (1 inativo); outro grupo com 1 insumo | `category_count = 2`, `item_count = 3` no primeiro; `1` no segundo |
| 19 | `GET /groups/options` com grupos em A (um de sistema) e em B | Só os de A, por nome, cada um com `id`, `name` e `is_system` |
| 20 | Detalhe: "Molhos" vinculada a G1 e G2, 2 insumos em G1/Molhos e 1 em G2/Molhos; "Caldos" inativa em G1 | G1 com "Molhos" (`item_count = 2`) antes de "Caldos" (`is_active = false`, `item_count = 0`); cada categoria com `id`, `name`, `is_active` e `item_count` |
| 21 | Detalhe de grupo de B, id inexistente, id que não é UUID | `404 GROUP_NOT_FOUND`, `404 GROUP_NOT_FOUND`, `422` |
| 22 | `POST /groups` `{"name": "  Hortifrúti  "}` | `201`, `name = "Hortifrúti"`, `is_system = false`, contagens zero; no banco, `normalized_name = "hortifruti"`, `company_id` e `created_by` do token; auditoria `create` com `{"name": {"from": null, "to": "Hortifrúti"}}`, `entity_type = "group"`, `item_id = null`, `entity_name = "Hortifrúti"` |
| 23 | `POST` com nome vazio, só espaços, 81 caracteres, campo extra (`is_system: true`) | `422` em cada um |
| 24 | `POST` "HORTIFRUTI" com "Hortifrúti" em A | `409 GROUP_NAME_ALREADY_EXISTS`, `field = "name"`, mensagem de duplicado |
| 25 | `POST` "producao" e "Produção", com e sem o grupo de sistema na empresa | `409 GROUP_NAME_ALREADY_EXISTS` com a mensagem de reservado nos quatro |
| 26 | `POST` "Hortifrúti" em A com "Hortifrúti" só em B | `201` |
| 27 | `POST` com 9 grupos e o de sistema (10); com 11 grupos (como a migração pode deixar) | `409 GROUP_LIMIT_REACHED` nos dois; nada criado |
| 28 | Corrida do nome: `monkeypatch` em `find_group_by_normalized_name` devolvendo `None`, nome já existente | `409 GROUP_NAME_ALREADY_EXISTS` vindo da constraint; nenhuma auditoria nova |
| 29 | `PATCH` "Hortifrúti" → "Hortifrúti e Ovos" | `200` com o nome novo; auditoria `update` com o diff do nome |
| 30 | `PATCH` "hortifruti" → "Hortifrúti" (o próprio grupo); `PATCH` com o nome atual | `200` com o nome trocado; `200` sem auditoria |
| 31 | `PATCH` para o nome de outro grupo (sem acento); para "Produção" | `409 GROUP_NAME_ALREADY_EXISTS` (duplicado; reservado) |
| 32 | `PATCH` e `DELETE` do grupo de sistema | `409 GROUP_SYSTEM_LOCKED`; nada muda; nenhuma auditoria |
| 33 | `PATCH` e `DELETE` de grupo de B e com id inexistente | `404 GROUP_NOT_FOUND`; nada muda em B |
| 34 | `DELETE` de grupo sem insumos com "Folhas" e "Frutas" vinculadas | `204`; o grupo e os vínculos somem; as categorias ficam; auditoria `delete` com `name` e `categories` (`["Folhas", "Frutas"]`) e `entity_id` igual ao id apagado |
| 35 | `DELETE` de grupo com 1 insumo inativo; com 3 insumos | `409 GROUP_IN_USE` com "1 insumo" e "Mova o insumo"; com "3 insumos" e "Mova os insumos"; o grupo fica |
| 36 | `POST /groups/{id}/categories` `{"name": " Folhas "}` | `201` com o detalhe e "Folhas" (`is_active = true`, `item_count = 0`); "Folhas" aparece em `GET /categories`; auditoria: `create` da categoria e `update` do grupo com `{"category": {"from": null, "to": "Folhas"}}` |
| 37 | `POST` `{"category_id": <Molhos>}` em G1 e depois em G2 | `201` nos dois (N:N); só a auditoria `update` de cada grupo |
| 38 | Corpo com os dois campos, com nenhum, com campo extra, `name` de 81 caracteres, `category_id` que não é UUID | `422` em cada um |
| 39 | `category_id` de B; inexistente | `404 CATEGORY_NOT_FOUND`, `field = "category_id"` |
| 40 | Corrida da exclusão: `monkeypatch` em `count_items_by_group` devolvendo `{}` com um insumo no grupo | `409 GROUP_IN_USE` com "1 insumo", vindo da FK; o grupo fica; nenhuma auditoria nova |
| 41 | `category_id` de categoria inativa (Revisão 1) | `201`; o detalhe traz a categoria com `is_active = false`; uma auditoria de vínculo |
| 42 | `category_id` já vinculada ao grupo | `409 CATEGORY_ALREADY_IN_GROUP`, `field = "category_id"` |
| 43 | `name` "MOLHOS" com "Molhos" ativa; "Caldos" com "caldos" inativa | `409 CATEGORY_ALREADY_EXISTS`, `field = "name"`, mensagem de ativa; de inativa; nada vinculado |
| 44 | Grupo com 15 categorias: vincular por `category_id` e por `name` | `409 GROUP_CATEGORY_LIMIT_REACHED` nos dois; no modo `name`, a categoria **não** é criada |
| 45 | Modo `name` com a empresa em 200 categorias | `409 CATEGORY_LIMIT_REACHED`; nada criado nem vinculado |
| 46 | Vincular (os dois modos) e desvincular no grupo de sistema | `409 GROUP_SYSTEM_LOCKED`; nada muda |
| 47 | Vincular e desvincular em grupo de B e com id inexistente | `404 GROUP_NOT_FOUND` |
| 48 | `DELETE /groups/{id}/categories/{Folhas}` sem insumos | `204`; o vínculo some; "Folhas" continua em `GET /categories`; auditoria `update` com `{"category": {"from": "Folhas", "to": null}}` |
| 49 | Desvincular "Molhos" de G1 com 1 insumo em G1/Molhos | `409 CATEGORY_IN_USE_IN_GROUP`; o vínculo continua; nenhuma auditoria |
| 50 | Desvincular "Molhos" de G1 com insumo só em G2/Molhos | `204` |
| 51 | Desvincular categoria não vinculada ao grupo, de B, inexistente | `404 CATEGORY_NOT_FOUND` nos três |
| 52 | `DELETE /categories/{id}` de categoria sem insumos vinculada a G1 | `204`; `category_count` de G1 cai em 1; nenhuma auditoria de grupo |
| 53 | Corrida do desvincular: insumo gravado em G1/Molhos por outra conexão com `commit` entre o `DELETE` do vínculo e a contagem (`committed_company`; `monkeypatch` em `delete_group_category` grava o insumo pela outra sessão antes de devolver) | `409 CATEGORY_IN_USE_IN_GROUP`; o vínculo continua |
| 54 | Rotas de categoria depois das mudanças: criar, renomear, inativar e excluir categoria | Mesmas respostas da Inventory 01 e 02 (os casos 27 a 48 de lá continuam verdes) |
| 55 | `GET /groups/{id}` depois de renomear uma categoria vinculada pelo `PATCH /categories/{id}` | O nome novo aparece no detalhe de todos os grupos onde ela está |
| 56 | Headers de um `200`, de um `403` e de um `404` em `/api/v1/inventory/groups` | `Cache-Control: no-store` |

### 10.3. `test_item_groups_concurrency.py` (commits reais)

| # | Cenário | Esperado |
|---|---------|----------|
| 57 | 9 grupos na empresa; dois `POST /groups` com nomes diferentes ao mesmo tempo (`asyncio.gather`, `timeout=30`) | Um `201` e um `409 GROUP_LIMIT_REACHED`; 10 grupos no banco |
| 58 | Grupo com 14 categorias; dois vínculos de categorias diferentes ao mesmo tempo | Um `201` e um `409 GROUP_CATEGORY_LIMIT_REACHED`; 15 vínculos |
| 59 | Dois `POST /groups` com o mesmo nome ao mesmo tempo | Um `201` e um `409 GROUP_NAME_ALREADY_EXISTS`; um grupo só |

### 10.4. `test_item_groups_migration.py` (só com `TEST_DB=local`)

Padrão do `stock_count/test_closings_migration.py`: banco próprio `ristoapp_migration_groups_test` (D12), criado por `_ensure_local_database`, levado a `PREVIOUS = "a5ec30c7b330"`; `MIGRATION = "<rev>"`; cada execução semeia empresas próprias por `psycopg` (linhas completas, com as colunas `NOT NULL` de `inventory_items`, `recipe_categories` e `recipes` naquela revisão) e o teste deixa o banco em `PREVIOUS` no `finally`.

Semente (a do §6.2.2): empresa 1 com "Laticínios" (2 comprados), "Carnes" inativa (1 comprado), "Vazia" (sem insumos), "Produção" (1 comprado), "Produção (comprados)" (1 comprado), "Molhos" (1 comprado), "Semi-preparados" com 2 produzidos com ficha (categorias de ficha "Molhos" e "Bases") e 1 produzido sem ficha; empresa 2 com "Semi-preparados" e 1 produzido com ficha ("Bases"); empresa 3 com "PRODUÇÃO" e 1 comprado.

| # | Cenário | Esperado |
|---|---------|----------|
| 60 | `upgrade` até `MIGRATION` | Empresa 1: grupos "Carnes", "Laticínios", "Molhos", "Produção" (`is_system`) e um só "Produção (comprados)"; nenhum grupo "Vazia"; comprados no grupo da sua categoria, com a categoria de antes; produzidos com ficha em "Produção" com "Molhos" e "Bases" ("Bases" criada no estoque); o órfão em "Produção" com "Semi-preparados", que continua; vínculos exatamente os pares usados. Empresa 2: "Produção" com "Bases"; "Semi-preparados" excluída. Empresa 3: grupo "PRODUÇÃO (comprados)" com "PRODUÇÃO", sem grupo de sistema. Nenhum insumo sem grupo; nenhum registro de auditoria novo; `updated_at` dos insumos igual |
| 61 | `upgrade` e depois `downgrade` até `PREVIOUS` | Tabelas `inventory_groups` e `inventory_group_categories`, coluna, índice e FK de `group_id` ausentes; `CHECK` da auditoria com os 4 tipos; os produzidos das empresas 1 e 2 em "Semi-preparados" (recriada na empresa 2); "Bases" continua; comprados com a categoria de antes; contagem de insumos igual |
| 62 | `upgrade`, um registro de auditoria `entity_type = 'group'` inserido, `downgrade` | O `downgrade` falha com "inventory groups have audit history; refusing to downgrade" e o banco continua em `MIGRATION`; o teste apaga o registro com os triggers desligados (como a `purge_company`) e desce até `PREVIOUS` no `finally` |
