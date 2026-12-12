# Tech-spec 20 — Categorias de ficha por grupo e categoria do produzido (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 47 (grupo Produção sob demanda, `ensure_system_link`) |
| Bloqueia     | Tech-spec 21 (abas Pratos e Produção) |
| Referência   | [acordo dos grupos](../../../docs/inventory/ACORDO-GRUPOS.md) decisões 2, 3, 9, 10, 14, 20 e 21, §4 e §5 (linha 3); [ADR-003](../../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md) §2; [Inventory 46](../../inventory/completed/SPEC-46-ITEM-GROUPS-INVENTORY.md) D3 e §6.6; [Inventory 47](../../inventory/completed/SPEC-47-ITEM-GROUP-REQUIRED-INVENTORY.md) §6.6; padrão: [Tech-spec 01](./SPEC-01-MODULE-CATEGORIES-TECH-SPEC.md) e [Tech-spec 03](./SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md) |

---

> **Revisão 1 (2026-12-12) — resumo do painel por tipo (aprovada pelo usuário; pedida pela [Tech-spec 21](../SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) D3):** `GET /recipes/summary` passa a aceitar `recipe_type` e a devolver `without_shelf_life` e `counts` (§4.9, §6.8, casos 54 a 60). Resolve o ponto "cards do painel por aba" do escopo. O restante da spec não muda.

> **Revisão 2 (2026-12-12) — implementação:**
> - **Migrações:** `ea03d8e7e882` (vínculos) e `ca51f522588d` (revisão de dados do `inventory`).
> - **Desvincular sem trava na categoria:** o desvincular lê a categoria sem `FOR UPDATE`. Com a trava, ele entraria em deadlock com o cadastro de ficha, que segura o vínculo `FOR SHARE` e pede `FOR KEY SHARE` na categoria pela FK. É o mesmo padrão da Inventory 47, Revisão 1. O caso 30 prova o fechamento: sem o `FOR SHARE`, ele falha.
> - **`list_recipe_category_options`** recebe a consulta (`RecipeCategoryOptionsQuery`), opcional, em vez de `group`. Sem ela, devolve todas as ativas, como antes.
> - **Arquivos de teste:** os casos 01 a 21, 25 a 29, 31 a 36, 43 e 54 a 60 ficam em `test_recipe_category_groups.py`; os casos 22 a 24, 30 e 42 em `test_recipe_category_groups_concurrency.py`; os casos 37 a 41 no `test_recipe_import.py`; os casos 45 a 50 em `tests/modules/inventory/test_produced_item_category.py`. O caso 44 (rota do aparelho) já está coberto por `operational/test_operational_device_read.py`.
> - **Ajustes previstos na §10.0:** a categoria do `make_recipe_category` nasce nos dois grupos, e o produzido do `make_recipe` na empresa B usa a categoria da ficha. **Fora da lista:** `test_recipes_concurrency.py` (vínculo da categoria), `tests/test_architecture.py` (a função nova no contrato público), `test_item_resale_api.py` e `test_lots_allocation.py` (`category_name`) e os testes da Inventory 47 que montam `SemiPreparedRequest` (`category_name`).
> - **Layout:** a tabela do §4.8, cortada pela inserção do §4.9 na Revisão 1, foi recomposta, sem mudança de conteúdo.

## 1. Objetivo

- Ligar as categorias de ficha aos dois **grupos fixos**, `dish` (Pratos) e `production` (Produção), pela tabela `recipe_category_groups` (decisão 9), até **15 categorias por grupo** (decisão 2).
- A ficha só aceita categoria vinculada ao grupo do seu tipo: `final_dish` → `dish`, `sub_recipe` → `production` (decisões 3 e 9; `422 CATEGORY_NOT_IN_RECIPE_GROUP`). A importação de fichas só aceita as de Pratos (decisão 21).
- O insumo produzido passa a ter a **categoria da sua sub-receita** e a acompanhá-la quando ela muda (decisão 10). A categoria de sistema "Semi-preparados" sai do código.

## 2. Escopo

**Dentro do escopo**
- Model, migração com os vínculos dos dados atuais (decisão 9) e `downgrade`.
- Rotas de categoria com `group`: filtro na lista e nas opções, criar já vinculando, sugeridas por grupo, vincular e desvincular (§4).
- Validação da categoria no cadastro, na edição e na importação de fichas.
- Contrato do `inventory` para a categoria do produzido (`SemiPreparedRequest.category_name`, `set_semi_prepared_category`) e uma revisão de dados do `inventory` que acerta os produzidos criados depois da Inventory 46 (§6.2.2).

**Fora do escopo**
- Telas (abas "Pratos" e "Produção", formulário, "Categorias de Ficha" com abas): **Tech-spec 21**.
- Cards do painel por aba: entraram pela **Revisão 1** (§4.9).
- Renomear a categoria de ficha não renomeia a categoria do estoque (D4, aprovada).
- Auditoria de categoria de ficha: continua sem (Tech-spec decisão 33).

---

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev1>_recipes_create_category_groups.py` | criar | Tabela, vínculos dos dados atuais, `downgrade` (§6.2.1). `down_revision` = revisão da Inventory 47 |
| `backend/alembic/versions/<rev2>_inventory_resync_produced_categories.py` | criar | Revisão só de dados do `inventory` (§6.2.2). `down_revision = <rev1>` |
| `backend/src/modules/recipes/constants.py` | alterar | `CATEGORIES_PER_RECIPE_GROUP_MAX = 15`; `SUGGESTED_CATEGORIES` com o grupo de cada uma |
| `backend/src/modules/recipes/database/model.py` | alterar | `RecipeGroup`, `RecipeCategoryGroup`, `GROUP_OF_TYPE` (§6.3) |
| `backend/src/modules/recipes/database/repository.py` | alterar | Vínculos, contagens, trava por grupo, filtro por grupo (§6.4) |
| `backend/src/modules/recipes/schemas/categories.py` | alterar | `group` nas entradas, filtros e saída (§5) |
| `backend/src/modules/recipes/schemas/recipes.py`, `services/listing.py`, `database/repository.py`, `routers/recipes.py` | alterar | Resumo por tipo: `RecipesSummaryQuery.recipe_type`, `without_shelf_life` e `counts` (Revisão 1, §4.9 e §6.8) |
| `backend/src/modules/recipes/services/categories.py` | alterar | Criar com grupo, sugeridas, vincular, desvincular, opções por grupo (§6.5) |
| `backend/src/modules/recipes/routers/categories.py` | alterar | Duas rotas novas (§4.5, §4.6) |
| `backend/src/modules/recipes/services/recipes.py` | alterar | `_check_category` com o grupo do tipo; sincronismo da categoria do produzido (§6.6) |
| `backend/src/modules/recipes/services/imports.py` | alterar | Só categorias de Pratos; sem `category_action` (§6.7) |
| `backend/src/modules/recipes/errors.py` | alterar | Fábricas novas (§4.8) |
| `backend/src/modules/inventory/services/semi_prepared.py` | alterar | **Outro módulo** (D1, aprovada): `category_name` no pedido, `set_semi_prepared_category`, sai `_semi_prepared_category` |
| `backend/src/modules/inventory/public.py` | alterar | Exporta `set_semi_prepared_category` |
| `backend/src/modules/inventory/constants.py` | alterar | Sai `SEMI_PREPARED_CATEGORY_NAME` (os literais ficam nas migrações) |
| `.agent/rules/backend-architecture.md` | alterar | Contrato do `inventory` (insumo da sub-receita) cita `set_semi_prepared_category` |
| `backend/tests/modules/recipes/conftest.py` | alterar | `make_recipe_category(..., groups=(...))`, por padrão nos dois grupos; a categoria "Semi-preparados" da linha 110 sai |
| `backend/tests/modules/recipes/test_recipe_categories.py`, `test_recipes_create.py`, `test_recipes_update.py`, `test_recipe_import.py`, `test_recipe_category_models.py` | alterar | Casos 01 a 44 e os ajustes da §10.0 |
| `backend/tests/modules/inventory/test_inventory_public.py`, `test_semi_prepared_rules.py` | alterar | Casos 45 a 50 |
| `backend/tests/modules/recipes/test_recipe_category_groups_migration.py` | criar | Casos 51 a 53 |
| `backend/tests/modules/recipes/test_recipes_summary.py` | alterar | Casos 54 a 60 (Revisão 1) |
| `backend/src/modules/recipes/README.md` | alterar | Linha de `database/` cita os vínculos de grupo |

Conferido no código:
- `operational/routers/reading.py:166` chama `recipes.public.list_recipe_category_options(session, ctx)` sem grupo: a função ganha `group: RecipeGroup | None = None`, e sem ele devolve o mesmo de hoje (todas as ativas).
- `SemiPreparedRequest` só é montado em `recipes/services/recipes.py:250`; `_semi_prepared_category` e `SEMI_PREPARED_CATEGORY_NAME` só são usados em `inventory/services/semi_prepared.py` e `constants.py`.
- Testes que esperam "Semi-preparados" no produzido novo (`test_inventory_public.py:59` e `:139`, `recipes/test_recipes_create.py:57`, `recipes/conftest.py:110`) passam a esperar a categoria da sub-receita (§10.0).
- A coluna chama `recipe_group` no banco: `group` é palavra reservada do SQL e obrigaria aspas em todo SQL escrito à mão (D6). Na API, o campo é `group`.

---

## 4. Contrato da API

Prefixo `/api/v1/recipes`. Escrita de categoria só pelo admin (como hoje e decisão 15); leitura por todos.

`RecipeGroup`: `"dish"` (tela "Pratos") e `"production"` (tela "Produção"). `RecipeCategoryOut` ganha `groups: list[RecipeGroup]` em ordem fixa (`dish` antes de `production`); `recipe_count` continua o total.

### 4.1. `GET /categories`

Ganha `group` (opcional): só as vinculadas a ele. Sem `group`, todas (inclusive as sem grupo, para o "vincular existente" da tela). Valor fora do enum: `422`.

### 4.2. `GET /categories/options`

Ganha `group` (opcional): só as **ativas vinculadas** ao grupo. Sem `group`, todas as ativas, como hoje (o aparelho da cozinha não muda, decisão 23).

### 4.3. `POST /categories`

`{ "name": "Saladas", "group": "dish" }`. `group` **obrigatório**: cria e vincula. Além dos erros de hoje (`CATEGORY_ALREADY_EXISTS`, `CATEGORY_LIMIT_REACHED`), o grupo com 15 categorias → `409 RECIPE_GROUP_CATEGORY_LIMIT_REACHED`, nada criado. Nome já existente → `409 CATEGORY_ALREADY_EXISTS` (o vínculo de uma existente é a rota do §4.5).

### 4.4. `POST /categories/suggested`

Cria as que faltam, já vinculadas: "Entradas", "Pratos Principais", "Massas", "Sobremesas" e "Bebidas" em `dish`; "Bases, Molhos & Caldos" em `production` (D5). As que já existem ficam como estão (`skipped`), sem vínculo novo. Tudo ou nada: se faltar lugar no limite de 200 ou em algum dos grupos (15) → `409` com o código do limite que estourou, nada criado.

### 4.5. `POST /categories/{category_id}/groups` — admin

`{ "group": "production" }`. Resposta `201`: `SuccessResponse[RecipeCategoryOut]` com o grupo novo.

| Situação (na ordem) | Resposta |
|---------------------|----------|
| Corpo sem `group`, valor fora do enum, campo extra | `422 VALIDATION_ERROR` |
| Categoria inexistente ou de outra empresa | `404 CATEGORY_NOT_FOUND` |
| Categoria inativa | `422 CATEGORY_INACTIVE` |
| Já vinculada a esse grupo | `409 CATEGORY_ALREADY_IN_RECIPE_GROUP` |
| Grupo com 15 categorias | `409 RECIPE_GROUP_CATEGORY_LIMIT_REACHED` |

### 4.6. `DELETE /categories/{category_id}/groups/{group}` — admin

`204`. `404 CATEGORY_NOT_FOUND` para categoria inexistente, de outra empresa ou não vinculada ao grupo; `group` fora do enum → `422`; ficha (ativa ou inativa) do tipo do grupo com essa categoria → `409 CATEGORY_IN_USE_IN_RECIPE_GROUP`.

### 4.7. Fichas — `POST /recipes`, `PATCH /recipes/{recipe_id}` e importação

- Categoria ativa e **vinculada ao grupo do tipo da ficha**; fora disso, `422 CATEGORY_NOT_IN_RECIPE_GROUP`, `field: "category_id"`, depois dos erros de hoje (`CATEGORY_NOT_FOUND`, `CATEGORY_INACTIVE`).
- No `PATCH`, só quando a categoria muda (a atual pode ficar, mesmo inativa ou desvinculada, como hoje).
- Sub-receita: a categoria do insumo produzido acompanha a da ficha no cadastro e na troca (§6.6).

### 4.8. Códigos de erro — `recipes/errors.py`

| Código | Status | Mensagem (tela) | `field` |
|--------|--------|-----------------|---------|
| `RECIPE_GROUP_CATEGORY_LIMIT_REACHED` | `409` | "Limite de 15 categorias neste grupo atingido. Desvincule uma categoria antes de adicionar outra." | — |
| `CATEGORY_ALREADY_IN_RECIPE_GROUP` | `409` | "Esta categoria já está neste grupo." | — |
| `CATEGORY_IN_USE_IN_RECIPE_GROUP` | `409` | "Esta categoria tem fichas deste grupo e não pode ser desvinculada. Troque a categoria dessas fichas antes." | — |
| `CATEGORY_NOT_IN_RECIPE_GROUP` | `422` | Prato: "Esta categoria não está no grupo Pratos. Escolha outra ou vincule-a em Categorias de Ficha." · Produção: "Esta categoria não está no grupo Produção. Escolha outra ou vincule-a em Categorias de Ficha." | `category_id` |


### 4.9. `GET /recipes/summary` por tipo (Revisão 1)

Ganha `recipe_type` (opcional, `final_dish` ou `sub_recipe`; fora do enum: `422`). Sem ele, o corpo de hoje, com os campos novos abaixo. A saída `RecipesSummaryOut` ganha:

| Campo | Regra |
|-------|-------|
| `total_recipes` | Fichas **ativas** do tipo pedido (sem tipo, todas as ativas, como hoje) |
| `average_cmv_percent`, `average_profit` | Média dos pratos ativos, como hoje. Com `recipe_type=sub_recipe`: `null`. Cozinheiro: `null`, como hoje |
| `without_shelf_life` | `int`: sub-receitas **ativas** sem nenhuma validade (sem linha em `recipe_shelf_lives`, o `has_shelf_life = false` da lista). `null` quando o tipo pedido é `final_dish`; sem tipo, a contagem das sub-receitas. Não é valor de custo: o cozinheiro também recebe |
| `counts` | `{ "final_dish": int, "sub_recipe": int }`: total de fichas, **ativas e inativas**, de cada tipo, **sempre os dois**, mesmo com `recipe_type` (é o número das abas e do rodapé da lista) |

Sem parâmetro de grupo: o grupo é o tipo (`final_dish` → `dish`, `sub_recipe` → `production`). O resumo continua da empresa inteira, sem os filtros da lista (decisão 32 do módulo).

---

## 5. Schemas — `recipes/schemas/categories.py`

```python
class ListRecipeCategoriesQuery(PaginationParams):
    ...
    group: RecipeGroup | None = None


class RecipeCategoryOptionsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    group: RecipeGroup | None = None


class CreateRecipeCategoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RecipeCategoryName
    group: RecipeGroup  # created already linked (groups decision 9)


class LinkRecipeCategoryGroupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    group: RecipeGroup


class RecipeCategoryOut(BaseModel):
    ...
    groups: list[RecipeGroup]  # dish first, then production
```

`RecipeCategoryOptionOut` não muda.

---

## 6. Especificação técnica

### 6.1. Regras

- **Limite de 15 por grupo** contado com a trava `pg_advisory_xact_lock(hashtextextended(f"recipe_category_groups:{company_id}:{group}", 0))` (como a Inventory 46 D10), em criar, sugeridas e vincular.
- **Desvincular × gravar ficha:** a ficha lê o vínculo com `FOR SHARE`; o desvincular apaga o vínculo e **só depois** conta as fichas, num savepoint (o mesmo fechamento da Inventory 46 §6.6).
- A categoria pode estar nos dois grupos (decisão 9).

### 6.2. Migrações

#### 6.2.1. `<rev1>_recipes_create_category_groups.py` — `recipes: create category groups`

- `create_table('recipe_category_groups')`: `id`, `company_id`, `created_by` (FKs `RESTRICT`), `category_id` (FK `recipe_categories.id` `CASCADE`), `recipe_group` `String(20)` com `ck_recipe_category_groups_group_valid` (`recipe_group IN ('dish', 'production')`), `created_at`; `uq_recipe_category_groups_category_group` (`category_id`, `recipe_group`); índice `ix_recipe_category_groups_company_group` (`company_id`, `recipe_group`).
- Dados (decisão 9): um vínculo por categoria e tipo em uso, sem duplicar; `created_by` da categoria; sem limite (decisão 2). Categoria sem ficha fica sem grupo (como a Inventory 46 D3):

```sql
INSERT INTO recipe_category_groups (company_id, created_by, category_id, recipe_group)
SELECT DISTINCT rc.company_id, rc.created_by, rc.id,
       CASE r.recipe_type WHEN 'final_dish' THEN 'dish' ELSE 'production' END
FROM recipes r JOIN recipe_categories rc ON rc.id = r.category_id;
```

- `downgrade`: `drop_index` e `drop_table` (sem auditoria a proteger).

#### 6.2.2. `<rev2>_inventory_resync_produced_categories.py` — `inventory: resync produced item categories`

Só dados, idempotente: repete os passos 4, 5, 7 e 8 da Inventory 46 §6.2.2 para os produzidos (`kind = 'semi_prepared'`), com o vínculo no grupo de sistema (`ON CONFLICT DO NOTHING`). Acerta os produzidos criados entre a Inventory 46 e esta spec (ainda em "Semi-preparados", Inventory 47 §6.6). `downgrade`: nenhuma operação (o dado já valia antes; documentado na docstring). Uma revisão por módulo (skill `migration` §2, regra 2).

### 6.3. `recipes/database/model.py`

```python
class RecipeGroup(StrEnum):
    DISH = "dish"  # "Pratos"
    PRODUCTION = "production"  # "Produção"


GROUP_OF_TYPE = {RecipeType.FINAL_DISH: RecipeGroup.DISH, RecipeType.SUB_RECIPE: RecipeGroup.PRODUCTION}
RECIPE_CATEGORY_GROUP_UNIQUE_CONSTRAINT = "uq_recipe_category_groups_category_group"


class RecipeCategoryGroup(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """A recipe category in one of the two fixed groups (groups decision 9)."""

    __tablename__ = "recipe_category_groups"
    __table_args__ = (
        UniqueConstraint("category_id", "recipe_group", name=RECIPE_CATEGORY_GROUP_UNIQUE_CONSTRAINT),
        CheckConstraint("recipe_group IN ('dish', 'production')", name="group_valid"),
        Index("ix_recipe_category_groups_company_group", "company_id", "recipe_group"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipe_categories.id", ondelete="CASCADE"), nullable=False
    )
    recipe_group: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
```

### 6.4. `recipes/database/repository.py`

`lock_recipe_group`, `count_group_links(company_id, group)`, `groups_of_categories(company_id, category_ids) -> dict[uuid.UUID, list[RecipeGroup]]` (uma consulta por resposta), `is_linked_for_share(company_id, category_id, group) -> bool`, `add_group_link`, `delete_group_link(...) -> bool` (`RETURNING`), `count_recipes_of_type_in_category(company_id, category_id, recipe_type)`; `list_categories` e `list_active_categories` ganham `group` (`EXISTS` no vínculo).

### 6.5. `recipes/services/categories.py`

- `create_category`: checagens de hoje → `lock_recipe_group` → limite de 15 → insere categoria e vínculo → `commit`.
- `create_suggested_categories`: agrupa as que faltam por grupo; trava os dois grupos em ordem fixa (`dish`, depois `production`) para não haver impasse; confere 200 e 15 de cada grupo antes de inserir.
- `link_category` e `unlink_category`: ordem dos §4.5 e §4.6; o desvincular conforme §6.1.
- `_to_out` recebe os `groups`.

### 6.6. Fichas e o insumo produzido — `recipes/services/recipes.py` e `inventory/services/semi_prepared.py`

**Recipes:**
- `_check_category(session, ctx, category_id, recipe_type)`: hoje + `is_linked_for_share(category_id, GROUP_OF_TYPE[recipe_type])`; sem vínculo → `category_not_in_recipe_group(recipe_type)`.
- `_create_semi_prepared` passa `category_name=<nome da categoria da ficha>` no `SemiPreparedRequest`.
- `update_recipe` de sub-receita com a categoria trocada chama `inventory_public.set_semi_prepared_category(session, ctx, recipe.inventory_item_id, category.name)` na mesma transação.

**Inventory (contrato, D1):**

```python
@dataclass(frozen=True, slots=True)
class SemiPreparedRequest:
    ...
    category_name: str  # the sub-recipe's category; the item takes the stock category of the same name


async def set_semi_prepared_category(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, category_name: str
) -> None:
    """Follows the category of the sub-recipe (groups decision 10). Nothing here commits."""
```

- `_produced_category(session, ctx, name)`: categoria de estoque pelo nome normalizado; criada se faltar (fora do limite de 200, como era a "Semi-preparados", Tech-spec decisão 36) e reativada se inativa, as duas com auditoria de categoria; depois `ensure_system_link(production_group, category)` (Inventory 47 §6.6).
- `create_semi_prepared` usa `_produced_category(request.category_name)`; sai `_semi_prepared_category`.
- `set_semi_prepared_category`: trava o insumo (`_lock_semi_prepared`); mesma categoria → nada; senão troca, grava auditoria `update` do insumo (`category_id` de/para) e, se nenhum insumo do grupo de sistema usar mais a categoria antiga, desvincula-a do grupo com auditoria `update` do grupo (D3).

### 6.7. Importação de fichas — `recipes/services/imports.py`

A importação só cria prato final. A categoria da planilha precisa ser ativa e vinculada a `dish` (decisão 21). Textos (`status = "invalid"`; para estoquista, prefixo "Peça a um administrador. "):

| Caso | Texto |
|------|-------|
| Categoria vazia | "Informe a categoria da ficha na planilha." (como hoje) |
| Inexistente | "Cadastre a categoria «Saladas» no grupo Pratos em Categorias de Ficha para importar esta ficha." |
| Inativa | "Reative a categoria «Saladas» em Categorias de Ficha para importar esta ficha." |
| Fora de Pratos | "Vincule a categoria «Saladas» ao grupo Pratos em Categorias de Ficha para importar esta ficha." |

`category_action` e `can_manage_category` saem da prévia (como a Inventory 47 D12); o `import-service.ts` do `recipes` os tinha como opcionais.

### 6.8. Resumo por tipo — `recipes/services/listing.py` (Revisão 1)

- `RecipesSummaryQuery` ganha `recipe_type: RecipeType | None = None`; o router passa a consulta ao `get_summary(session, ctx, query)`.
- `repository.count_active_recipes(..., recipe_type=None)` filtra por tipo quando dado; `count_recipes_by_type(session, *, company_id) -> dict[RecipeType, int]` (um `GROUP BY recipe_type`, ativas e inativas) e `count_active_sub_recipes_without_shelf_life(session, *, company_id) -> int` (`NOT EXISTS` em `recipe_shelf_lives`).
- `get_summary`: com `recipe_type=sub_recipe` não calcula custo (média `null`); com `final_dish` ou sem tipo, a média dos pratos ativos como hoje (D4 da Tech-spec 04). `without_shelf_life` pela regra do §4.9; `counts` sempre.
- Sem migração e sem mudança de contrato para o aparelho (o aparelho não tem resumo).

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O lado `inventory` do sincronismo (`SemiPreparedRequest.category_name`, `set_semi_prepared_category`) fica nesta spec | O acordo §5 (linha 3) põe o sincronismo na Tech-spec 20. Aprovado pelo usuário em 2026-12-12, apesar da skill `spec` §2.4 (mudança no contrato de outro módulo é spec desse módulo) |
| D2 | `group` obrigatório no `POST /categories` | Categoria sem grupo não serve a nenhuma ficha; a tela cria sempre dentro de uma aba (decisão 20) |
| D3 | Na troca de categoria da sub-receita, a categoria antiga sai do grupo Produção quando nenhum produzido a usa mais | O grupo de sistema não aceita desvincular pela API (Inventory 46 D7), então o sistema faz a limpeza que o admin não pode fazer |
| D4 | Renomear a categoria de ficha não renomeia a categoria do estoque | São registros diferentes, e a categoria do estoque pode ser usada por insumos comprados. Aprovado pelo usuário em 2026-12-12 |
| D5 | Sugeridas: cinco em Pratos e "Bases, Molhos & Caldos" em Produção | É o uso de cada uma na lista atual (Tech-spec decisão 25) |
| D6 | Coluna `recipe_group` no banco, campo `group` na API | `group` é palavra reservada do SQL |
| D7 | Categoria de ficha sem uso fica sem grupo na migração | Mesmo critério aprovado para o estoque (Inventory 46 D3); a lista sem `group` a mostra para vincular |
| D8 | Revisão de dados separada para o `inventory` | Uma revisão por módulo (skill `migration` §2) |

---

## 8. Ajustes em outras specs

- **Tech-spec 21:** abas por `recipe_type` na lista e `group` na tela "Categorias de Ficha" (filtro, criar no grupo da aba, vincular existente pela lista sem `group`, desvincular com o `409`); opções do formulário por `GET /categories/options?group=`; importação sem os botões de categoria.
- **Inventory 46 e 47:** nenhuma mudança; esta spec usa `production_group` e `ensure_system_link` da 47.

---

## 9. Critérios de aceite

- [x] As duas migrações sobem num banco com fichas e insumos produzidos; `downgrade -1` duas vezes (com confirmação) e `upgrade head`; `alembic check` limpo.
- [x] A ficha só aceita categoria do grupo do seu tipo, no cadastro, na edição e na importação.
- [x] Limite de 15 por grupo, também sob concorrência.
- [x] O insumo produzido novo nasce com a categoria da sub-receita, no grupo Produção; trocar a categoria da ficha troca a do insumo.
- [x] O aparelho da cozinha lê as opções de categoria como antes.
- [x] Isolamento: categoria de outra empresa → `404`.
- [x] Suíte completa do backend verde com `TEST_DB=local`: rodada uma vez sobre as três specs do backend (instrução do usuário), 2995 passed. As 3 falhas de teste (consumidores do contrato) foram corrigidas e os arquivos rerodados (32 passed).

## 10. Casos de teste

### 10.0. Testes existentes que a mudança quebra

| Teste | O que muda |
|-------|-----------|
| Fichas criadas nos testes com categoria (`recipes/conftest.py` e corpos de `POST /recipes`) | A categoria do fixture nasce nos dois grupos (`groups=("dish", "production")` por padrão) |
| `POST /categories` nos testes (`test_recipe_categories.py`) | Corpo com `group` |
| Produzido em "Semi-preparados" (`test_inventory_public.py:59` e `:139`, `test_recipes_create.py:57`, `recipes/conftest.py:110`) | Categoria da sub-receita |
| `test_recipe_import.py` com `category_action` | Sai; textos novos |

### 10.1. Categorias — `test_recipe_categories.py`, `test_recipe_category_models.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | Mesmo vínculo (categoria, grupo) duas vezes | `IntegrityError` com `uq_recipe_category_groups_category_group` |
| 02 | `recipe_group = 'drinks'` | `IntegrityError` com `ck_recipe_category_groups_group_valid` |
| 03 | Excluir categoria vinculada | Os vínculos somem (`CASCADE`) |
| 04 | `GET /categories?group=dish` | Só as vinculadas a Pratos; cada uma com `groups` |
| 05 | `GET /categories` sem `group` | Todas, inclusive as sem grupo (`groups = []`) |
| 06 | `GET /categories?group=drinks` | `422` |
| 07 | `GET /categories/options?group=production` com ativas e inativas | Só as ativas vinculadas |
| 08 | `GET /categories/options` sem `group` | Todas as ativas (como hoje) |
| 09 | `POST /categories` com `group` | `201`, `groups = ["dish"]` |
| 10 | `POST` sem `group` | `422` |
| 11 | `POST` com o grupo em 15 | `409 RECIPE_GROUP_CATEGORY_LIMIT_REACHED`; nada criado |
| 12 | `POST /categories/suggested` vazio | 6 criadas, 5 em `dish` e 1 em `production` |
| 13 | Sugeridas com Pratos em 12 | `409 RECIPE_GROUP_CATEGORY_LIMIT_REACHED`; nada criado |
| 14 | Sugeridas com "Massas" existente sem grupo | `skipped` com "Massas", sem vínculo novo |
| 15 | `POST /categories/{id}/groups` `{"group": "production"}` numa categoria de Pratos | `201`, `groups = ["dish", "production"]` |
| 16 | Vincular categoria inativa; já vinculada; com o grupo em 15 | `422 CATEGORY_INACTIVE`; `409 CATEGORY_ALREADY_IN_RECIPE_GROUP`; `409 RECIPE_GROUP_CATEGORY_LIMIT_REACHED` |
| 17 | Vincular categoria de B; inexistente | `404 CATEGORY_NOT_FOUND` |
| 18 | Desvincular sem fichas do tipo | `204` |
| 19 | Desvincular de `dish` com um prato inativo nela; de `production` com só pratos nela | `409 CATEGORY_IN_USE_IN_RECIPE_GROUP`; `204` |
| 20 | Desvincular não vinculada; de B | `404 CATEGORY_NOT_FOUND` |
| 21 | Estoquista e cozinheiro em vincular e desvincular | `403 FORBIDDEN_ROLE` |
| 22 | Concorrência: dois `POST /categories` em Pratos com 14 (commits reais) | Um `201`, um `409`; 15 vínculos |
| 23 | Concorrência: duas vinculações em Produção com 14 | Um `201`, um `409` |
| 24 | Concorrência: sugeridas em paralelo com um `POST /categories` | Nenhum grupo passa de 15; sem impasse (`timeout=30`) |

### 10.2. Fichas — `test_recipes_create.py`, `test_recipes_update.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 25 | Prato com categoria só de Produção | `422 CATEGORY_NOT_IN_RECIPE_GROUP`, `field = "category_id"`, mensagem de Pratos |
| 26 | Sub-receita com categoria só de Pratos | `422` com a mensagem de Produção |
| 27 | Prato e sub-receita com categoria dos dois grupos | `201` nos dois |
| 28 | `PATCH` trocando para categoria fora do grupo | `422`; nada muda |
| 29 | `PATCH` sem trocar a categoria, já desvinculada do grupo | `200` (a atual pode ficar) |
| 30 | Corrida: desvincular enquanto o cadastro de ficha segura o vínculo `FOR SHARE` (commits reais) | O desvincular responde `409 CATEGORY_IN_USE_IN_RECIPE_GROUP` |
| 31 | Sub-receita nova com categoria de ficha "Molhos" e sem categoria "Molhos" no estoque | Insumo em "Molhos" (criada no estoque), no grupo Produção, com o vínculo |
| 32 | Sub-receita nova com "Molhos" já no estoque (inativa) | Reativa e usa; auditoria `reactivate` |
| 33 | `PATCH` da sub-receita trocando "Molhos" → "Caldos" | Insumo em "Caldos"; auditoria do insumo com `category_id`; "Molhos" sai do grupo Produção se não há outro produzido nela |
| 34 | O mesmo com outro produzido ainda em "Molhos" | "Molhos" continua vinculada |
| 35 | Renomear a categoria de ficha "Molhos" | A categoria do estoque não muda (D4) |
| 36 | Prato final não chama o sincronismo | Nenhum insumo criado nem alterado |

### 10.3. Importação — `test_recipe_import.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 37 | Categoria de Pratos ativa | `valid` |
| 38 | Categoria só de Produção | `invalid`, "Vincule a categoria «…» ao grupo Pratos…" |
| 39 | Inexistente; inativa | Os textos da §6.7 |
| 40 | Estoquista | Prefixo "Peça a um administrador. " |
| 41 | Nenhuma linha com `category_action` ou `can_manage_category` | Ausentes |
| 42 | Confirmação depois de desvincular a categoria de Pratos | `422 CATEGORY_NOT_IN_RECIPE_GROUP`, nada criado |

### 10.4. Aparelho e contrato — `test_recipes_public_contract.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 43 | `list_recipe_category_options(session, ctx)` sem grupo | Todas as ativas, como antes |
| 44 | Rota do aparelho que lê as opções | Mesma resposta de antes da spec |

### 10.5. Inventory — `test_inventory_public.py`, `test_semi_prepared_rules.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 45 | `create_semi_prepared` com `category_name = "Bases"` | Insumo em "Bases" no grupo Produção |
| 46 | `set_semi_prepared_category` com a mesma categoria | Nenhuma escrita, nenhuma auditoria |
| 47 | `set_semi_prepared_category` de insumo comprado | `InventoryContractError` |
| 48 | `set_semi_prepared_category` de insumo de outra empresa | `InventoryContractError` ("unknown item") |
| 49 | Categoria criada pelo produzido com a empresa em 200 | Criada (fora do limite) |
| 50 | Produzido novo não cria "Semi-preparados" | Nenhuma categoria com esse nome criada |

### 10.6. Migrações — `test_recipe_category_groups_migration.py` (só `TEST_DB=local`)

Banco próprio `ristoapp_migration_recipe_groups_test`; `PREVIOUS` = revisão da Inventory 47.

| # | Cenário | Esperado |
|---|---------|----------|
| 51 | Categoria com pratos e sub-receitas, outra só com pratos, outra sem fichas; `upgrade` até `<rev1>` | Vínculos `dish` e `production` na primeira, `dish` na segunda, nenhum na terceira; sem duplicata |
| 52 | Produzido em "Semi-preparados" com ficha de categoria "Bases"; `upgrade` até `<rev2>` | Insumo em "Bases" vinculada ao grupo Produção; "Semi-preparados" excluída se vazia; rodar o SQL de novo não muda nada |
| 53 | `downgrade` até `PREVIOUS` | Tabela ausente; insumos como ficaram (a revisão de dados não desfaz) |

### 10.7. Resumo por tipo — `test_recipes_summary.py` (Revisão 1)

| # | Cenário | Esperado |
|---|---------|----------|
| 54 | Resumo sem `recipe_type` com pratos e sub-receitas | `total_recipes` e médias como hoje; `counts` com os dois tipos (ativas e inativas); `without_shelf_life` das sub-receitas |
| 55 | `recipe_type=final_dish` | `total_recipes` só de pratos ativos; `without_shelf_life = null`; médias de pratos |
| 56 | `recipe_type=sub_recipe` | `total_recipes` só de sub-receitas ativas; médias `null`; `without_shelf_life` com a contagem |
| 57 | Sub-receita ativa com validade, ativa sem, inativa sem | `without_shelf_life = 1` |
| 58 | `counts` com `recipe_type` dado | Sempre os dois totais, inclusive inativas |
| 59 | Cozinheiro com `recipe_type=sub_recipe` | `average_*` nulos; `without_shelf_life` e `counts` presentes |
| 60 | `recipe_type` inválido; empresa B | `422`; contagens só da empresa do usuário |
