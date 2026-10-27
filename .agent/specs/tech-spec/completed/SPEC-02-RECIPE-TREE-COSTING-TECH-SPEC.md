# Tech-spec 02 — Ficha, composição, regras da árvore e custeio na leitura

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 12, Tech-spec 01 |
| Bloqueia     | Tech-spec 03, Tech-spec 04 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 2, 3, 4, 11, 12, 14, 15, 17 a 22; PDF de contexto, "Composição e fator de correção", "Custeio e dados financeiros" e "Modelagem BOM" |

> **Revisão 1 (2026-10-22) — tempo de preparo (acordo, decisão 39) e nomes dos tipos de insumo (acordo, decisão 41, decisão do usuário): "Matéria-prima" virou **Insumo bruto** e "Sub-produção"/"sub-produto" virou **Insumo semi-preparado**, nos textos e no código (`kind` `raw` · `semi_prepared`; `semi_prepared`/`SemiPrepared`/`SEMI_PREPARED` nos nomes; categoria padrão "Semi-preparados"). A ficha ganha `prep_time_minutes` (inteiro de 0 a 5999, opcional), sem efeito no custo; caso 36.

> **Revisão 2 (2026-10-22) — implementação (desvios aprovados pelo usuário em 2026-10-23):** (1) **Níveis acima pela cadeia mais longa:** o `where_used` devolve a menor distância (busca, onde é usado), mas um atalho (S0 usa S1 e também S4) faria a menor distância subestimar os níveis acima de S4 e deixar passar uma árvore com 6 níveis. A CTE passa a devolver menor e maior distância (o `UNION` guarda uma linha por par ficha × profundidade), e o repositório ganha `where_used_longest`, usada só pelo `check_depth`; teste extra em `test_recipe_tree.py`. (2) `DraftLine` (`item_id`, `gross_base`) é uma `dataclass` de `services/costing.py`; `RecipeRef` e `DraftLineRef`, de `services/tree.py`. (3) `services/costing.financials_of(recipe, ingredients)` monta o financeiro pelo tipo e é o ponto contado no caso 20. (4) Fixtures de apoio no `conftest.py`: `security_ctx`, `ctx` (admin A), `reference` (exemplos da §10) e `item_ref` (linha que aponta para o insumo de uma sub-receita). (5) Migração `10a128b0c920`; validada com `upgrade` → `downgrade -1` → `upgrade` e `alembic check` limpo. Caso 32: o teste inteiro (montagem das 300 fichas e custeio) roda em cerca de 1 s.

---

## 1. Objetivo

Criar o modelo de dados da ficha técnica e as duas peças que as rotas das Tech-specs 03 e 04 usam:

1. **as regras da árvore**: referência circular (com o caminho na mensagem) e limite de 5 níveis de sub-receitas;
2. **o motor de custeio na leitura** (decisão 2): custo de cada linha, custo dos insumos, custo teórico das sub-receitas e todos os dados financeiros, calculados a partir do custo médio dos insumos, sem gravar nenhum custo.

Esta spec não tem rota de ficha: a entrega é testada nos serviços. Ela também completa as categorias de ficha com a contagem de fichas e a trava de exclusão (Tech-spec 01 §8).

## 2. Escopo

**Dentro do escopo**
- Tabelas `recipes`, `recipe_items`, `recipe_steps` e `recipe_code_counters`, com a migração.
- Leituras recursivas: descida da árvore (fecho das sub-receitas) e "onde é usado" (subida).
- `costing.py` (contas puras) e `services/costing.py` (custo de fichas e de linhas avulsas).
- `services/tree.py` (ciclo e profundidade).
- Categorias: `recipe_count` e `409 CATEGORY_IN_USE`.
- Teste de volume do custeio.

**Fora do escopo**
- Rotas de cadastro, edição, status, prévia e onde é usado: Tech-spec 03.
- Lista, filtros, cards e custo por insumo: Tech-spec 04.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev>_recipes_create_recipes_and_composition.py` | criar | §6.2. `down_revision` = revisão da Tech-spec 01 |
| `backend/src/modules/recipes/constants.py` | alterar | Limites, faixas e markup padrão (§6.1) |
| `backend/src/modules/recipes/database/model.py` | alterar | `RecipeType`, `Recipe`, `RecipeItem`, `RecipeStep`, `RecipeCodeCounter` (§6.2) |
| `backend/src/modules/recipes/database/repository.py` | alterar | §6.3 |
| `backend/src/modules/recipes/costing.py` | criar | Contas puras (§6.4) |
| `backend/src/modules/recipes/services/costing.py` | criar | `compute_costs`, `cost_lines` (§6.5) |
| `backend/src/modules/recipes/services/tree.py` | criar | `check_cycles`, `check_depth` (§6.6) |
| `backend/src/modules/recipes/errors.py` | alterar | `category_in_use`, `category_inactive`, `circular_reference`, `max_depth_exceeded` (§6.7) |
| `backend/src/modules/recipes/schemas/categories.py`, `services/categories.py` | alterar | `recipe_count` e trava da exclusão (§6.8) |
| `backend/tests/modules/recipes/conftest.py` | alterar | `make_recipe` (§6.9) |
| `backend/tests/modules/recipes/test_recipe_models.py` | criar | Casos 01 a 06 |
| `backend/tests/modules/recipes/test_recipe_costing_math.py` | criar | Casos 07 a 14 |
| `backend/tests/modules/recipes/test_recipe_costing.py` | criar | Casos 15 a 23 |
| `backend/tests/modules/recipes/test_recipe_tree.py` | criar | Casos 24 a 31 |
| `backend/tests/modules/recipes/test_recipe_costing_volume.py` | criar | Caso 32 |
| `backend/tests/modules/recipes/test_recipe_categories.py` | alterar | Casos 33 a 35 |

Conferido: `inventory/public.py` (Inventory 12) expõe `get_stock_items`, `to_base`, `factor_to_base`, `is_compatible`, `base_unit_of` e as enums de unidade; `round_half_up` é do estoque e não está no contrato, então o `recipes` tem o seu em `costing.py` (§6.4). Nenhum teste existente do estoque muda. A exclusão de insumo usado numa ficha passa a ser barrada pelas FKs desta spec (`ITEM_IN_USE` da Inventory 12, sem código novo).

## 4. Contrato da API

Só muda a resposta das categorias de ficha (Tech-spec 01 §4):

| Rota | Mudança |
|------|---------|
| Toda rota que devolve `RecipeCategoryOut` | Campo novo `recipe_count` (fichas ativas e inativas da categoria) |
| `DELETE /categories/{category_id}` | Categoria com fichas → `409 CATEGORY_IN_USE`: "Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a." |

## 5. Schemas

`RecipeCategoryOut` ganha `recipe_count: int`. Os DTOs do custeio são `dataclass` internas (§6.4, §6.5); o formato da API sai deles nas Tech-specs 03 e 04.

## 6. Especificação técnica

### 6.1. `constants.py`

```python
RECIPE_NAME_MAX_LENGTH = 120  # = item name: a sub-recipe gives its name to an item
DESCRIPTION_MAX_LENGTH = 1000
SERVING_CONTAINER_MAX_LENGTH = 80
ITEMS_PER_RECIPE_MAX = 50
STEPS_PER_RECIPE_MAX = 50
STEP_TEXT_MAX_LENGTH = 2000
RECIPE_SEARCH_MAX_LENGTH = 120
CODE_PREFIX = "REC-"
CODE_MIN_DIGITS = 3  # REC-001 ... REC-999, REC-1000 (decision 14)

# Fixed in this phase (decision 4); the API returns the computed band, never the limits
MAX_SUB_RECIPE_LEVELS = 5
DEFAULT_MARKUP = Decimal("2.80")
HEALTH_PROFITABLE_BELOW = Decimal("28.0")  # CMV% < 28 -> profitable
HEALTH_ALERT_ABOVE = Decimal("35.0")  # CMV% > 35 -> alert; 28..35 balanced
MARGIN_CRITICAL_BELOW = Decimal("20.0")  # margin% < 20 -> critical
MARGIN_TARGET_ABOVE = Decimal("40.0")  # margin% > 40 -> target; 20..40 regular

MONEY_PLACES = Decimal("0.01")
UNIT_COST_PLACES = Decimal("0.00000001")  # per base unit, as the inventory
DISPLAY_COST_PLACES = Decimal("0.0001")
PERCENT_PLACES = Decimal("0.1")
QUANTITY_PLACES = Decimal("0.001")
FACTOR_PLACES = Decimal("0.0001")
```

### 6.2. Modelo e migração

```python
class RecipeType(StrEnum):
    FINAL_DISH = "final_dish"
    SUB_RECIPE = "sub_recipe"


RECIPE_UNIQUE_NAME_CONSTRAINT = "uq_recipes_company_normalized_name"
RECIPE_ITEM_UNIQUE_CONSTRAINT = "uq_recipe_items_recipe_item"
RECIPE_CATEGORY_FK_CONSTRAINT = "fk_recipes_category_id_recipe_categories"


class Recipe(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A recipe card. No cost is stored: every cost is computed on read (decision 2)."""

    __tablename__ = "recipes"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=RECIPE_UNIQUE_NAME_CONSTRAINT),
        UniqueConstraint("company_id", "code_number", name="uq_recipes_company_code_number"),
        CheckConstraint("recipe_type IN ('final_dish', 'sub_recipe')", name="recipe_type_valid"),
        CheckConstraint("name <> ''", name="name_not_blank"),
        CheckConstraint("code_number > 0", name="code_number_positive"),
        CheckConstraint("yield_unit IN ('kg', 'g', 'l', 'ml', 'un')", name="yield_unit_valid"),
        CheckConstraint("yield_quantity > 0 AND yield_base > 0", name="yield_positive"),
        CheckConstraint("portions > 0", name="portions_positive"),
        CheckConstraint("prep_time_minutes IS NULL OR prep_time_minutes BETWEEN 0 AND 5999", name="prep_time_valid"),
        CheckConstraint("labor_cost >= 0", name="labor_cost_not_negative"),
        CheckConstraint(
            "COALESCE(additional_costs, 0) >= 0 AND COALESCE(other_fees, 0) >= 0"
            " AND COALESCE(losses_cost, 0) >= 0",
            name="extra_costs_not_negative",
        ),
        CheckConstraint("markup IS NULL OR markup > 0", name="markup_positive"),
        CheckConstraint("menu_price IS NULL OR menu_price > 0", name="menu_price_positive"),
        # Each type has its own fields (decisions 3, 7 and 22)
        CheckConstraint(
            "(recipe_type = 'final_dish' AND inventory_item_id IS NULL AND losses_cost IS NULL"
            " AND additional_costs IS NOT NULL AND other_fees IS NOT NULL"
            " AND markup IS NOT NULL AND menu_price IS NOT NULL)"
            " OR (recipe_type = 'sub_recipe' AND inventory_item_id IS NOT NULL AND losses_cost IS NOT NULL"
            " AND serving_container IS NULL AND additional_costs IS NULL AND other_fees IS NULL"
            " AND markup IS NULL AND menu_price IS NULL)",
            name="type_fields_consistent",
        ),
    )

    code_number: Mapped[int] = mapped_column(Integer, nullable=False)  # shown as REC-001
    recipe_type: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(RECIPE_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(RECIPE_NAME_MAX_LENGTH), nullable=False)
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipe_categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # The item of a sub-recipe (1:1). RESTRICT: the inventory answers 409 ITEM_IN_USE
    inventory_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), unique=True
    )
    serving_container: Mapped[str | None] = mapped_column(String(SERVING_CONTAINER_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    yield_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed
    yield_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    yield_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # g, ml or un
    portions: Mapped[int] = mapped_column(Integer, nullable=False)  # portions or doses
    prep_time_minutes: Mapped[int | None] = mapped_column(Integer)  # decision 39; no effect on cost
    labor_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, server_default=text("0"))
    additional_costs: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # final dish only
    other_fees: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # final dish only
    losses_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # sub-recipe only
    markup: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))  # final dish only
    menu_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # final dish only
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class RecipeItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """A composition line: the parent recipe uses an item (always an item, decision 3)."""

    __tablename__ = "recipe_items"
    __table_args__ = (
        UniqueConstraint("recipe_id", "inventory_item_id", name=RECIPE_ITEM_UNIQUE_CONSTRAINT),
        CheckConstraint("input_unit IN ('kg', 'g', 'l', 'ml', 'un')", name="input_unit_valid"),
        CheckConstraint("gross_quantity > 0 AND net_quantity > 0", name="quantities_positive"),
        CheckConstraint("net_quantity <= gross_quantity", name="net_not_above_gross"),
        CheckConstraint("correction_factor >= 1", name="correction_factor_min"),
        CheckConstraint("gross_base > 0", name="gross_base_positive"),
        # Where-used reads go from the item up (PDF, "Modelagem BOM")
        Index("ix_recipe_items_company_item", "company_id", "inventory_item_id"),
    )

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # screen order, from 0
    input_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    gross_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed
    net_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed or derived
    correction_factor: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)  # gross / net
    gross_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # cost and future write-off


class RecipeStep(UUIDPrimaryKeyMixin, TenantMixin, Base):
    __tablename__ = "recipe_steps"
    __table_args__ = (
        UniqueConstraint("recipe_id", "position", name="uq_recipe_steps_recipe_position"),
        CheckConstraint("text <> ''", name="text_not_blank"),
    )

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # Passo 1 = 0
    text: Mapped[str] = mapped_column(Text, nullable=False)


class RecipeCodeCounter(Base):
    """Last code number of a company (decision 14). Upserted inside the creating transaction."""

    __tablename__ = "recipe_code_counters"

    company_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("companies.id", ondelete="RESTRICT"), primary_key=True
    )
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)
```

- A migração cria as quatro tabelas com as constraints acima; gerar com `autogenerate` e conferir nomes e `CHECK` contra o model (skill `migration`). `downgrade` apaga na ordem inversa.
- Ninguém apaga ficha (decisão 6): o `CASCADE` de linhas e passos só serve à substituição da composição na edição (Tech-spec 03) e à limpeza dos testes.
- `recipes.inventory_item_id` e `recipe_items.inventory_item_id` são as FKs `RESTRICT` que fazem o estoque responder `409 ITEM_IN_USE` (Inventory 12 §6.6).

### 6.3. `database/repository.py`

Toda função filtra por `company_id` e nenhuma faz `commit`.

```python
async def lock_company_recipes(session, *, company_id) -> None:
    """Serializes every recipe write of a company until the commit (Tech-spec 03 D2): two
    edits can't build a cycle or pass the depth limit together."""
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(f"recipes:{company_id}", 0))))


async def next_code_number(session, *, company_id) -> int:
    """INSERT ... ON CONFLICT (company_id) DO UPDATE SET last_number = last_number + 1
    RETURNING last_number: never reused, even when the transaction of a lower number fails
    after the upsert (a gap is accepted, decision 14)."""


async def closure_down(session, *, company_id, recipe_ids: Collection[UUID]) -> set[UUID]:
    """The given recipes and every sub-recipe they use, at any level (explosion)."""


async def where_used(session, *, company_id, item_ids: Collection[UUID]) -> dict[UUID, int]:
    """Recipes that use the items directly or through sub-recipes, with the shortest
    distance (1 = uses an item directly). Used for the ingredient search, the usages of a
    sub-recipe and the depth above a sub-recipe."""


async def load_recipes(session, *, company_id, recipe_ids) -> dict[UUID, Recipe]
async def load_lines(session, *, company_id, recipe_ids) -> dict[UUID, list[RecipeItem]]  # by position
async def recipes_by_item(session, *, company_id, item_ids) -> dict[UUID, UUID]  # item -> its sub-recipe
async def count_recipes_by_category(session, *, company_id, category_ids) -> dict[UUID, int]
```

As duas leituras recursivas, em SQL (CTE recursiva, decisão 9 do PDF), sempre filtradas pela empresa e limitadas pela profundidade:

```sql
-- closure_down: the depth guard stops even a cycle that a bug let in
WITH RECURSIVE down(recipe_id, depth) AS (
    SELECT r.id, 0 FROM recipes r WHERE r.company_id = :company_id AND r.id = ANY(:roots)
    UNION
    SELECT child.id, down.depth + 1
    FROM down
    JOIN recipe_items ri ON ri.recipe_id = down.recipe_id
    JOIN recipes child ON child.inventory_item_id = ri.inventory_item_id AND child.company_id = :company_id
    WHERE down.depth <= :max_levels
)
SELECT DISTINCT recipe_id FROM down;

-- where_used
WITH RECURSIVE up(recipe_id, depth) AS (
    SELECT ri.recipe_id, 1 FROM recipe_items ri
    WHERE ri.company_id = :company_id AND ri.inventory_item_id = ANY(:items)
    UNION
    SELECT ri.recipe_id, up.depth + 1
    FROM up
    JOIN recipes r ON r.id = up.recipe_id AND r.inventory_item_id IS NOT NULL
    JOIN recipe_items ri ON ri.inventory_item_id = r.inventory_item_id AND ri.company_id = :company_id
    WHERE up.depth <= :max_levels
)
SELECT recipe_id, min(depth) FROM up GROUP BY recipe_id;
```

`:max_levels` = `MAX_SUB_RECIPE_LEVELS`. Escritas com `text()` ou com `select(...).cte(recursive=True)` do SQLAlchemy; a forma fica com quem implementa, o SQL resultante não.

### 6.4. `costing.py` — contas puras

Sem banco, sem `Decimal` vindo de `float`. Arredondamento sempre meio para cima (`round_half_up(value, places)`, função local).

```python
class Health(StrEnum):
    PROFITABLE = "profitable"  # Lucrativo
    BALANCED = "balanced"  # Equilibrado
    ALERT = "alert"  # Alerta CMV


class MarginBand(StrEnum):
    CRITICAL = "critical"
    REGULAR = "regular"
    TARGET = "target"


@dataclass(frozen=True, slots=True)
class FinalDishFinancials:
    ingredients_cost: Decimal  # 2 places, sum of the rounded line costs
    cost_per_portion: Decimal  # ingredients / portions
    labor_cost: Decimal
    additional_costs: Decimal
    other_fees: Decimal
    consolidated_cost: Decimal  # ingredients + labor + additional + fees
    consolidated_cost_per_portion: Decimal
    markup: Decimal
    suggested_price: Decimal  # consolidated per portion × markup (decision 17), no rounding rule (19)
    menu_price: Decimal
    profit: Decimal  # menu price − consolidated per portion
    margin_percent: Decimal  # profit / menu price × 100, 1 place
    margin_band: MarginBand
    cmv_percent: Decimal  # cost per portion (ingredients) / menu price × 100, 1 place (decision 18)
    health: Health


@dataclass(frozen=True, slots=True)
class SubRecipeFinancials:
    ingredients_cost: Decimal
    cost_per_portion: Decimal  # ingredients / portions (doses)
    ingredients_cost_per_unit: Decimal  # ingredients / yield, per control unit, 4 places ("R$ 10,36 / KG")
    labor_cost: Decimal
    losses_cost: Decimal
    consolidated_cost: Decimal  # ingredients + labor + losses (decision 20)
    cost_per_unit: Decimal  # consolidated / yield, per control unit, 4 places ("Custo total por kg")
    cost_per_dose: Decimal  # consolidated / doses
    unit_cost_base: Decimal  # consolidated / yield_base, 8 places: what it passes on (decision 21)
```

| Função | Regra |
|--------|-------|
| `line_cost(gross_base, unit_cost_base)` | `round(gross_base × unit_cost_base, 2)`; `unit_cost_base` ausente → `0.00` |
| `final_dish_financials(ingredients, *, portions, labor, additional, fees, markup, menu_price)` | Fórmulas do `FinalDishFinancials`. Valores por porção arredondados a 2 casas antes de entrar nas contas seguintes (o que a tela mostra é o que a conta usa) |
| `sub_recipe_financials(ingredients, *, portions, yield_quantity, yield_base, labor, losses)` | Fórmulas do `SubRecipeFinancials`; `yield_quantity` na unidade de controle |
| `health_of(cmv_percent)` | `< 28.0` → `profitable`; `28.0` a `35.0` → `balanced`; `> 35.0` → `alert` (sobre o valor de 1 casa, o que a tela mostra) |
| `margin_band_of(margin_percent)` | `< 20.0` → `critical`; `20.0` a `40.0` → `regular`; `> 40.0` → `target` |
| `format_code(number)` | `REC-` + número com no mínimo 3 dígitos |
| `correction_factor_of(gross, net)` | `round(gross / net, 4)` |
| `net_from_factor(gross, factor)` | `round(gross / factor, 3)` |

### 6.5. `services/costing.py` — custo de fichas e de linhas

```python
@dataclass(frozen=True, slots=True)
class LineCost:
    item_id: uuid.UUID
    sub_recipe_id: uuid.UUID | None  # the item is a semi-prepared item with this recipe
    cost: Decimal  # 2 places
    missing_cost: bool  # a leaf without average cost below this line counted as zero (decision 21)


@dataclass(frozen=True, slots=True)
class RecipeCost:
    lines: list[LineCost]  # by position
    ingredients_cost: Decimal
    missing_cost: bool
    financials: FinalDishFinancials | SubRecipeFinancials


async def compute_costs(session, ctx, recipe_ids) -> dict[uuid.UUID, RecipeCost]:
    """Costs of the given recipes on read (decision 2), in a fixed number of queries."""


async def cost_lines(session, ctx, lines: Sequence[DraftLine]) -> list[LineCost]:
    """Costs of lines that are not saved yet (preview and the initial balance of a new
    sub-recipe, Tech-spec 03): each line costs as in a saved recipe."""
```

Passos de `compute_costs`, sempre com o mesmo número de consultas, seja qual for o tamanho da árvore:

1. `closure_down(recipe_ids)` → todas as fichas envolvidas.
2. `load_recipes` e `load_lines` dessas fichas.
3. `inventory_public.get_stock_items(ids de todos os insumos das linhas)` → custo médio por unidade base de cada folha.
4. Em Python, com memória por ficha: o custo de uma linha é `line_cost(gross_base, custo)`, onde o custo é o `unit_cost_base` da sub-receita ligada ao insumo (`recipes.inventory_item_id`), se houver, ou o custo médio do insumo. Custo dos insumos = soma das linhas arredondadas. Financeiro pelo tipo (§6.4).
5. Ficha que aparece de novo na própria descida durante o cálculo (ciclo gravado por um erro) → `RuntimeError("recipe cycle")`: nunca deveria acontecer com a trava da Tech-spec 03.

`cost_lines` usa os passos 1 a 4 a partir das sub-receitas ligadas aos insumos das linhas, sem a ficha sendo editada (que ainda não existe ou está mudando). `DraftLine` = `(item_id, gross_base)`.

Insumo que sumiu do estoque (não deveria: FK `RESTRICT`) → `RuntimeError`.

### 6.6. `services/tree.py` — ciclo e profundidade

Definições (decisão 15):
- **Altura** de uma ficha = número de sub-receitas na cadeia mais longa abaixo dela (só insumo bruto → 0). Pizza → Molho → Base: altura 2.
- **Níveis acima** de uma sub-receita = maior distância do `where_used` do insumo dela entre as fichas que são sub-receitas (o Prato Final no topo não conta como nível de sub-receita).

```python
async def check_cycles(session, ctx, *, recipe: RecipeRef | None, lines: Sequence[DraftLineRef]) -> None:
    """For a sub-recipe being saved: refuses a line whose item leads back to the recipe
    itself, directly or through other sub-recipes. A new recipe or a final dish can't be in
    a cycle (nothing uses them yet), so recipe=None or a final dish returns at once."""


async def check_depth(session, ctx, *, recipe: RecipeRef | None, recipe_type, lines) -> None:
    """Prato Final: altura nova <= 5. Sub-receita: níveis acima + 1 + altura nova <= 5."""
```

- **Ciclo:** para cada linha cujo insumo tem uma sub-receita `T`, se `T` é a própria ficha ou se a ficha está no `closure_down(T)`, recusa com `circular_reference(path, index)`. O caminho vai da ficha editada até ela mesma, pelos nomes: `"Molho A → Base B → Molho A"`, achado por busca em profundidade no grafo carregado. Primeira linha com ciclo, pela posição.
- **Profundidade:** altura nova = maior `1 + altura(T)` entre as sub-receitas `T` das linhas (alturas lidas do grafo salvo). Passou do limite → `max_depth_exceeded()`.
- `RecipeRef` = id, tipo e `inventory_item_id` da ficha salva; `DraftLineRef` = índice na lista enviada e `item_id`.

### 6.7. `errors.py`

| Função | Código | Status | Campo | Mensagem |
|--------|--------|--------|-------|----------|
| `category_in_use()` | `CATEGORY_IN_USE` | 409 | — | "Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a." |
| `category_inactive()` | `CATEGORY_INACTIVE` | 422 | `category_id` | "Esta categoria está inativa. Escolha outra ou reative-a." |
| `circular_reference(path, index)` | `CIRCULAR_REFERENCE` | 422 | `items.{index}.inventory_item_id` | "Referência circular: {path}." |
| `max_depth_exceeded()` | `MAX_DEPTH_EXCEEDED` | 422 | `items` | "A composição passa do limite de 5 níveis de sub-receitas." |

### 6.8. Categorias

- `RecipeCategoryOut.recipe_count`: `count_recipes_by_category` numa consulta por resposta (nunca uma por linha), como o `item_count` do estoque.
- `delete_category`: contagem > 0 → `category_in_use()`; dentro de `begin_nested`, uma ficha criada no meio do caminho bate na FK `RESTRICT` (`RECIPE_CATEGORY_FK_CONSTRAINT`) → mesmo `409`.

### 6.9. `conftest.py` — `make_recipe`

```python
@pytest.fixture
def make_recipe(db_session, company_a, admin_a, make_recipe_category, make_item):
    """Insert a recipe with its lines straight into the database. A sub-recipe gets a
    semi_prepared item (make_item, kind="semi_prepared") unless one is passed.
    lines: [(item, gross_base)] with unit g and FC 1."""
```

Valores padrão do Prato Final: rendimento 1 un, 1 porção, mão de obra/gastos/taxas 0, markup 2.80, preço 42.00. Da Sub-receita: rendimento 2,5 kg (2500 g), 10 doses, mão de obra e perdas 0.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Linhas arredondadas a 2 casas antes de somar | A soma das linhas na tela fecha com o "Custo dos insumos" (exemplo do design: 1,48 + 4,20 + 0,90 + 1,15 = 7,73) |
| D2 | Selo e faixa da margem calculados sobre o percentual de 1 casa | O operador vê "35,0%" e o selo concorda com o número da tela |
| D3 | Contas em Python sobre o fecho carregado, não numa CTE que soma custos | O custo médio está no estoque e só chega pelo `public.py` (decisão 5); com o fecho carregado, cada ficha é calculada uma vez (memória), em número fixo de consultas |
| D4 | Rendimento guardado como digitado e na base | A sub-receita repassa custo por unidade base (decisão 21); o prato mostra o rendimento como foi digitado |
| D5 | Contador em tabela própria com `upsert` | Sequência por empresa sem `MAX()+1` (corrida) e sem uma sequência do banco por empresa |
| D6 | Sem `created_by` nas linhas e passos | Elas são substituídas inteiras na edição; a ficha guarda o autor (decisão 33, sem auditoria) |

## 8. Ajustes em outras specs

- **Tech-spec 01:** nota de revisão "`recipe_count` e `409 CATEGORY_IN_USE` (Tech-spec 02)", cumprindo o §8 dela.
- `docs/tech-spec/ACORDO.md` §4.3: códigos `CIRCULAR_REFERENCE` e `MAX_DEPTH_EXCEEDED`.

## 9. Critérios de aceite

- [x] Migração: `upgrade` → `downgrade -1` (com confirmação) → `upgrade` no banco local; `alembic check` sem diferença.
- [x] `compute_costs` reproduz os exemplos da §10 (Molho Pomodoro, Pizza, Risoto do PDF) e acompanha uma mudança de custo médio sem nada gravado.
- [x] `check_cycles` devolve o caminho; `check_depth` aceita 5 níveis e recusa o 6º.
- [x] Teste de volume dentro do limite (caso 32).
- [x] Categorias com `recipe_count` e `CATEGORY_IN_USE`.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

**Exemplos de referência** (insumos inseridos com `make_item` e custo médio por `add_balance`, em reais por grama ou mililitro):

| Insumo | Custo médio | Uso |
|--------|-------------|-----|
| Tomate Pelati | R$ 8,40/kg (0,0084/g) | Molho: 2,000 kg bruto → R$ 16,80 |
| Cebola Roxa | R$ 6,00/kg | Molho: 0,350 kg → R$ 2,10 |
| Azeite | R$ 58,00/L (0,058/ml) | Molho: 0,100 L → R$ 5,80 |
| Alho | R$ 30,00/kg | Molho: 0,040 kg → R$ 1,20 |
| Mussarela | R$ 40,00/kg | Pizza: 0,150 kg → R$ 6,00 |

Molho Pomodoro (sub-receita, rendimento 2,5 kg, 10 doses, mão de obra R$ 5,00, perdas 0): insumos R$ 25,90; consolidado R$ 30,90; R$ 12,36/kg; dose R$ 3,09; custo porção R$ 2,59; insumos R$ 10,36/kg.
Pizza (prato, 1 porção, molho 0,200 kg + mussarela, mão de obra 3,50, gastos 1,80, taxas 1,20, markup 2,80, preço 42,00): molho 200 g × 0,01236 = R$ 2,47; insumos R$ 8,47; consolidado R$ 14,97; sugerido R$ 41,92; lucro R$ 27,03; margem 64,4%; CMV 20,2% (Lucrativo).

**`test_recipe_models.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Prato Final com `losses_cost`; Sub-receita sem `inventory_item_id`; Sub-receita com `menu_price` | `IntegrityError` em `ck_recipes_type_fields_consistent` |
| 02 | Duas fichas com o mesmo `normalized_name` na empresa; e em empresas diferentes | `uq_recipes_company_normalized_name`; a segunda passa |
| 03 | Linha com `net_quantity > gross_quantity`; com `correction_factor` 0,99; o mesmo insumo duas vezes na ficha | `ck_recipe_items_net_not_above_gross`, `ck_recipe_items_correction_factor_min`, `uq_recipe_items_recipe_item` |
| 04 | Duas sub-receitas com o mesmo `inventory_item_id` | `IntegrityError` (único) |
| 05 | `DELETE` direto de um insumo usado numa linha e de um insumo de sub-receita | `IntegrityError` (FK `RESTRICT`) |
| 06 | `next_code_number` três vezes na empresa A e uma na B | 1, 2, 3 e 1 |
| 36 | Ficha com `prep_time_minutes` 6000; com `null` e com 35 (Revisão 1) | `IntegrityError` em `ck_recipes_prep_time_valid`; os outros dois passam |

**`test_recipe_costing_math.py`** (puro)

| # | Caso | Esperado |
|---|------|----------|
| 07 | `final_dish_financials` com o exemplo do PDF (insumos 7,73; 1 porção; 3,50 + 1,80 + 1,20; markup 2,80; preço 42,00) | Consolidado 14,23; sugerido 39,84; lucro 27,77; margem 66,1 (`target`); CMV 18,4 (`profitable`) |
| 08 | Mesmos valores com 4 porções e insumos 30,92 | Custo por porção 7,73; consolidado 37,42 (por porção 9,36, meio para cima de 9,355); sugerido 26,21; lucro 32,64; CMV 18,4 |
| 09 | `health_of` em 27,9 · 28,0 · 35,0 · 35,1 | `profitable`, `balanced`, `balanced`, `alert` |
| 10 | `margin_band_of` em 19,9 · 20,0 · 40,0 · 40,1 | `critical`, `regular`, `regular`, `target` |
| 11 | `sub_recipe_financials` do Molho Pomodoro | Os valores dos exemplos de referência; `unit_cost_base` 0,01236000 |
| 12 | `line_cost` com custo ausente; com 200 g × 0,01236 | 0,00; 2,47 |
| 13 | `format_code` 1, 42, 999, 1000 | `REC-001`, `REC-042`, `REC-999`, `REC-1000` |
| 14 | `correction_factor_of(0.080, 0.070)`; `net_from_factor(2.000, 1.05)` | 1,1429; 1,905 |

**`test_recipe_costing.py`**

| # | Caso | Esperado |
|---|------|----------|
| 15 | `compute_costs` do Molho Pomodoro | Linhas 16,80 · 2,10 · 5,80 · 1,20; financeiro do exemplo |
| 16 | `compute_costs` da Pizza | Linha do molho 2,47 com `sub_recipe_id` do molho; financeiro do exemplo |
| 17 | Compra de tomate a R$ 10,00/kg (`add_movement` com `average_cost_after` 0,01) e `compute_costs` da Pizza de novo | Molho R$ 34,10 → R$ 13,64/kg; linha do molho na Pizza 2,73 (decisão 2: nada gravado, o valor muda na leitura) |
| 18 | Insumo sem nenhuma linha no livro numa linha do molho | Linha 0,00 com `missing_cost`; o molho e a linha dele na Pizza também com `missing_cost` |
| 19 | Três níveis (Pizza → Molho → Base de Tomate) | Custo da Base repassado ao Molho e do Molho à Pizza, linha a linha |
| 20 | `compute_costs` de 2 pratos que usam o mesmo molho | O molho é calculado uma vez (mesmo `RecipeCost` nas duas linhas) |
| 21 | `compute_costs` com id de ficha da empresa B | Ausente do resultado |
| 22 | `cost_lines` com o molho a 0,200 kg e a mussarela, sem ficha salva | Os mesmos 2,47 e 6,00 do caso 16 |
| 23 | Número de consultas de `compute_costs` para 1 ficha e para 20 fichas em árvore | O mesmo número (contado por evento do SQLAlchemy no teste) |

**`test_recipe_tree.py`**

| # | Caso | Esperado |
|---|------|----------|
| 24 | `closure_down` da Pizza | Pizza, Molho e Base |
| 25 | `where_used` do Tomate | Molho (distância 1), Pizza (2) |
| 26 | Editar a Base para usar o insumo do Molho (Molho → Base já existe) | `CIRCULAR_REFERENCE`, mensagem "Referência circular: Base de Tomate → Molho Pomodoro → Base de Tomate.", campo `items.{i}.inventory_item_id` da linha |
| 27 | Sub-receita usando o próprio insumo | `CIRCULAR_REFERENCE` "Molho Pomodoro → Molho Pomodoro" |
| 28 | Prato Final novo e sub-receita nova (`recipe=None`) | `check_cycles` não consulta o banco |
| 29 | Prato sobre uma cadeia de 5 sub-receitas | Aceito |
| 30 | Editar a 5ª sub-receita da cadeia para usar mais uma | `MAX_DEPTH_EXCEEDED` |
| 31 | Prato novo usando a 1ª sub-receita de uma cadeia de 5 | Aceito; com uma cadeia de 6 (gravada direto), recusado |

**`test_recipe_costing_volume.py`**

| # | Caso | Esperado |
|---|------|----------|
| 32 | 300 fichas (60 sub-receitas em cadeias de até 5 níveis e 240 pratos), 10 linhas cada, `compute_costs` de todas | Termina em menos de 2 s no banco de testes local e registra o tempo no log do teste; mesmo número de consultas do caso 23 |

**`test_recipe_categories.py`**

| # | Caso | Esperado |
|---|------|----------|
| 33 | Lista com uma categoria usada por duas fichas (uma inativa) | `recipe_count` 2; as outras 0 |
| 34 | `DELETE` de categoria com ficha | `409 CATEGORY_IN_USE`; continua na lista |
| 35 | Ficha inserida entre a contagem e o `DELETE` (FK) | Mesmo `409` |
