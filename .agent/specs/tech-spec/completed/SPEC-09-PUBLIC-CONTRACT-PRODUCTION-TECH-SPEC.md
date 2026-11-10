# Tech-spec 09 — Contrato público das fichas para a produção

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Backend (FastAPI) |
| Dependências | Tech-spec 04 |
| Bloqueia     | Production 01, Production 02 |
| Referência   | [Acordo do `production`](../../../docs/production/process/ACORDO.md) decisões 1, 3, 6, 12, 19, 21 e 22; [acordo do `tech-spec`](../../../docs/tech-spec/ACORDO.md) decisões 2, 3, 10 (revisada), 18 e 21; `rules/backend-architecture.md` §4 |

> **Revisão 1 (2026-10-29) — implementação:** (1) `get_theoretical_costs` lê o `yield_base` das fichas com mais uma consulta (`load_recipes`), porque o `RecipeCost` do `compute_costs` não o carrega; continua em número fixo de consultas e sem mudar o custeio. (2) `docs/tech-spec/SUMMARY.md` ganhou a linha do contrato em "Como usar" (pedido do §8), antes do fim da série.

> **Revisão 2 (2026-10-30) — filtro de categoria das OPs:** `recipes/public.py` ganhou `get_recipe_ids_in_category(session, ctx, category_id)` (fichas de qualquer tipo e status que estão na categoria agora; vazio para categoria desconhecida ou de outra empresa; não commita) e o repositório, `recipe_ids_in_category`.

> **Revisão 3 (2026-11-05) — Tech-spec 10:** `ProductionRecipe` ganhou `shelf_lives: list[ProductionShelfLife]` (modo, nome, faixa e prazo em horas, na ordem da ficha; lista vazia = ficha sem validade) e o `public.py` exporta `ProductionShelfLife` e `conservation_mode_usage` (registrada no `inventory` pelo `main.py`).

---

## 1. Objetivo

Abrir o `recipes` para o módulo `production` sem que as fichas passem a depender dele. O `recipes/public.py`, hoje vazio, passa a expor:

1. a **ficha para a OP**: tipo, status, código, nome, categoria, insumo semi-preparado, rendimento e composição (quantidade bruta na base), em lote;
2. o **custo teórico dos insumos** de cada ficha, para a OP gravar ao lado do custo real (decisão 21).

## 2. Escopo

**Dentro do escopo**
- `src/modules/recipes/public.py` e a implementação em `services/production_recipes.py`.
- Uma consulta nova no repositório (ficha com o nome da categoria).
- Teste de arquitetura do contrato.

**Fora do escopo**
- Busca de sub-receitas na Nova Produção: a tela usa a rota existente `GET /api/v1/recipes/recipes?recipe_type=sub_recipe&status=active` (acordo do `production` §4.2), aberta a todos os papéis.
- Regras da OP (aceitar só sub-receita ativa, proporção volume ÷ rendimento, arredondamento): Production 01.
- Mudança no custeio na leitura: o contrato reaproveita `compute_costs` (Tech-spec 02) sem alterar nada.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/public.py` | alterar | Contrato público (§6.1) |
| `backend/src/modules/recipes/services/production_recipes.py` | criar | DTOs e as duas funções (§6.2) |
| `backend/src/modules/recipes/database/repository.py` | alterar | `load_recipes_with_category` (§6.3) |
| `backend/tests/test_architecture.py` | alterar | `RECIPES_PUBLIC_API` (caso 09) |
| `backend/tests/modules/recipes/test_recipes_public_contract.py` | criar | Casos 01 a 08 |
| `rules/backend-architecture.md` | alterar | §4: contrato do `recipes` (§8) |

Conferido no código:
- `recipes/public.py` exporta `__all__ = []`; nenhum módulo o importa.
- `compute_costs(session, ctx, recipe_ids)` (`services/costing.py`) devolve `RecipeCost` com `ingredients_cost` (2 casas) e `missing_cost`, em número fixo de consultas, e deixa de fora ids de outra empresa.
- `format_code` (`costing.py`) monta `REC-001`; `UNIT_COST_PLACES` (8 casas) está em `recipes/constants.py`.
- `load_recipes` e `load_lines` (`database/repository.py`) leem em lote, por empresa; as linhas vêm por `position`.
- Nenhum teste existente muda.

## 4. Contrato da API

Sem rota nova nem mudança de resposta.

## 5. Schemas

DTOs do contrato (`dataclass`, nunca models do ORM):

```python
class ProductionRecipeType(StrEnum):
    FINAL_DISH = "final_dish"
    SUB_RECIPE = "sub_recipe"


@dataclass(frozen=True, slots=True)
class ProductionRecipeLine:
    item_id: uuid.UUID  # raw or semi-prepared item (production decision 6: no tree descent)
    gross_base: Decimal  # gross quantity for one recipe yield, base unit, 4 places


@dataclass(frozen=True, slots=True)
class ProductionRecipe:
    """What a production order copies from a recipe when it is opened (production decision 12)."""

    id: uuid.UUID
    code: str  # "REC-001"
    name: str
    recipe_type: ProductionRecipeType
    category_name: str
    is_active: bool
    output_item_id: uuid.UUID | None  # the semi-prepared item of a sub-recipe; None for a final dish
    yield_quantity: Decimal  # in yield_unit, 3 places
    yield_unit: Unit  # unit of control of a sub-recipe: kg, l or un (inventory Unit)
    yield_base: Decimal  # g, ml or un, 4 places
    lines: list[ProductionRecipeLine]  # by position


@dataclass(frozen=True, slots=True)
class TheoreticalCost:
    """Theoretical cost of the ingredients of one recipe yield, on read (tech-spec decision 2).
    Labor and losses of the recipe itself are out, as in the real cost (production decision 22)."""

    ingredients_cost: Decimal  # one recipe yield, 2 places
    ingredients_unit_cost_base: Decimal  # ingredients_cost ÷ yield_base, 8 places
    missing_cost: bool  # some leaf without average cost counted as zero (tech-spec decision 21)
```

`ProductionRecipeType` espelha o `RecipeType` do model sem exportar o model (regra do `public.py`). `Unit` é o enum do estoque, que o `recipes` já recebe pelo `inventory/public.py`.

## 6. Especificação técnica

### 6.1. `public.py`

```python
"""Public contract of the recipes module.

Other modules import from here and nowhere else in `recipes`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the recipes module never imports the production module (production decision 1).
"""

from src.modules.recipes.services.production_recipes import (
    ProductionRecipe,
    ProductionRecipeLine,
    ProductionRecipeType,
    TheoreticalCost,
    get_production_recipes,
    get_theoretical_costs,
)

__all__ = [...]  # every name above
```

### 6.2. `services/production_recipes.py`

**`get_production_recipes(session, ctx, recipe_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, ProductionRecipe]`**

- `load_recipes_with_category` (§6.3) + `load_lines` (lote): duas consultas, nunca uma por ficha.
- Devolve fichas de **qualquer tipo e status**; ids de outra empresa ou inexistentes ficam de fora. Recusar Prato Final, ficha inativa ou id ausente é regra do `production` (decisões 3 e 19), que responde com os códigos dele.
- `code = format_code(recipe.code_number)`; `output_item_id = recipe.inventory_item_id`; `yield_unit = Unit(recipe.yield_unit)`; `lines` na ordem de `position`, com `gross_base` da linha (já na base, Tech-spec 02).
- Vazio → `{}` sem consulta.

**`get_theoretical_costs(session, ctx, recipe_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, TheoreticalCost]`**

- `compute_costs(session, ctx, recipe_ids)` (sem mudança) e, para cada ficha: `ingredients_cost = cost.ingredients_cost`, `ingredients_unit_cost_base = round_half_up(ingredients_cost / recipe.yield_base, UNIT_COST_PLACES)`, `missing_cost = cost.missing_cost`.
- Uma sub-receita dentro da composição entra pelo custo teórico **dela**, consolidado com a mão de obra e as perdas do lote dela (decisão 18 do `tech-spec`): é o mesmo número que a ficha mostra hoje na coluna de insumos. Só a mão de obra e as perdas **da própria ficha** ficam fora (D2).
- Ids de outra empresa ou inexistentes ficam de fora; vazio → `{}` sem consulta.
- O contrato devolve R$ sem olhar o papel: esconder do cozinheiro é papel de quem exibe (decisão 26 do `production`; mesmo padrão do `StockItemInfo`, Inventory 12 D1).

### 6.3. Repositório

```python
async def load_recipes_with_category(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_ids: Collection[uuid.UUID]
) -> list[tuple[Recipe, str]]:
    """Recipes of the company with their category name, in one query."""
```

`select(Recipe, RecipeCategory.name).join(RecipeCategory, RecipeCategory.id == Recipe.category_id).where(Recipe.company_id == company_id, Recipe.id.in_(...))`, com `populate_existing` como `load_recipes`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Contrato devolve qualquer tipo e status; o `production` recusa | Os códigos de erro e as mensagens são da tela da produção (`RECIPE_NOT_SUB_RECIPE`, `RECIPE_INACTIVE`); o `recipes` não precisa conhecer as regras da OP |
| D2 | Teórico só de insumos, sem a mão de obra e as perdas da própria ficha | Compara com o custo real da OP, que também não tem (decisão 22); misturar daria um desvio de custo falso em toda OP de ficha com mão de obra |
| D3 | Teórico por unidade base com 8 casas, além do total do lote | A OP escala pela proporção volume ÷ rendimento sem arredondar duas vezes; mesma precisão do custo médio do estoque |
| D4 | Composição devolvida como está, sem descer a árvore | Decisão 6: o insumo semi-preparado da composição sai do próprio saldo |

## 8. Ajustes em outras specs e regras

- `rules/backend-architecture.md` §4: acrescentar "Contrato atual do `recipes` (`src/modules/recipes/public.py`, Tech-spec 09), usado pelo `production`: enum `ProductionRecipeType`; DTOs `ProductionRecipe`, `ProductionRecipeLine`, `TheoreticalCost`; funções `get_production_recipes` e `get_theoretical_costs`. O `recipes` nunca importa o `production`."
- `docs/tech-spec/SUMMARY.md` "Como usar": outros módulos leem as fichas só pelo `recipes/public.py`.

## 9. Critérios de aceite

- [ ] `recipes/public.py` expõe exatamente a lista do §6.1, sem model do ORM; o teste de arquitetura confere.
- [ ] `get_production_recipes` lê fichas e composição em duas consultas, de qualquer tipo e status, só da empresa.
- [ ] `get_theoretical_costs` devolve o custo dos insumos por lote e por unidade base, sem a mão de obra da própria ficha.
- [ ] Nenhuma função faz `commit`.
- [ ] Casos da §10, teste de arquitetura e suíte completa do backend verdes.

## 10. Casos de teste

Fichas pelas fixtures do `tests/modules/recipes/conftest.py` (`make_recipe` e afins). `ctx` de admin da empresa A.

**`test_recipes_public_contract.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `get_production_recipes` de uma sub-receita "Molho de Tomate Rústico" (REC-001, categoria "Bases, Molhos & Caldos", rendimento 3 L, Tomate 9000 g e Cebola 600 g) | `code` "REC-001", `recipe_type` `SUB_RECIPE`, `category_name`, `is_active` true, `output_item_id` = insumo da sub-receita, `yield_quantity` 3.000, `yield_unit` `L`, `yield_base` 3000, linhas na ordem de posição com `gross_base` 9000 e 600 |
| 02 | Com um Prato Final, uma sub-receita inativa, um id da empresa B e um inexistente | Prato com `output_item_id` None e `FINAL_DISH`; inativa com `is_active` false; B e inexistente ausentes |
| 03 | Sub-receita com um insumo semi-preparado na composição (Caldo Base) | A linha aponta para o insumo do Caldo; a composição do Caldo não aparece (D4) |
| 04 | Lista vazia nas duas funções | `{}` sem consulta |
| 05 | `get_theoretical_costs` da sub-receita do caso 01 com Tomate a 0,008/g e Cebola a 0,005/g, mão de obra do lote R$ 20,00 e perdas R$ 5,00 | `ingredients_cost` 75.00; `ingredients_unit_cost_base` 0.02500000; `missing_cost` false (mão de obra e perdas fora, D2) |
| 06 | Sub-receita com o Caldo Base (teórico com mão de obra do Caldo) na composição | O custo da linha do Caldo usa o consolidado dele; o total bate com o `ingredients_cost` do `compute_costs` |
| 07 | Sub-receita com um insumo sem custo médio | `missing_cost` true; a linha conta como zero |
| 08 | Nenhuma das duas funções faz `commit` (`monkeypatch` do `commit`, como em `test_inventory_public.py`) | Passa |

**`tests/test_architecture.py`**

| # | Caso | Esperado |
|---|------|----------|
| 09 | `src.modules.recipes.public.__all__` | Igual ao conjunto do §6.1; nenhum objeto exportado é subclasse de `Base` |
