# Tech-spec 15 — Leitura de fichas pelo contrato de tenant

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI; código em `modules/recipes`) |
| Dependências | CORE-02 |
| Bloqueia     | Operational 03 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 9, 29, 35; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 2 (2026-12-01) — série da contagem e da etiqueta:** `get_recipe_out` devolve `RecipeCookOut`, sem nível de estoque, ao cozinheiro e ao aparelho (Tech-spec 18).

> **Revisão 1 (2026-11-13):** implementação.
> - Leituras com `TenantContext`: `list_recipes` (`listing.py`), `get_recipe_out` (`recipes.py`) e `list_category_options` (`categories.py`), com os auxiliares que elas chamam (`compute_costs` e `_load_graph` em `costing.py`, `shelf_lives_out` em `shelf_lives.py`). Também `get_production_recipes`, `get_recipe_ids_in_category` e `get_theoretical_costs` (`production_recipes.py`), que a leitura e a prévia de OP chamam. Nenhuma usa `user_id` ou `name`.
> - `public.py` exporta as três leituras (a de categorias como `list_recipe_category_options`) e os schemas `ListRecipesQuery`, `RecipeListOut`, `RecipeOut` e `RecipeCategoryOptionOut`.
> - `shelf_lives_out` chama `inventory_public.get_conservation_modes`, ainda anotado com `SecurityContext` no `inventory`; ele só lê `company_id`, então aceita o contexto do aparelho. A anotação ficou como está para não alterar outro módulo nesta spec.
> - Fora da lista: `services/costing.py`, `services/shelf_lives.py`, `services/production_recipes.py` (tipagem) e `tests/test_architecture.py` (contrato do `recipes`). O arquivo de teste é `tests/modules/recipes/test_recipes_tenant_reads.py`.

## 1. Objetivo

Permitir que o aparelho leia fichas técnicas e as categorias de ficha sem usuário. As leituras usadas pelo aparelho passam a tipar `TenantContext` e são exportadas no `recipes/public.py`.

## 2. Escopo

**Dentro do escopo**
- Tipagem `TenantContext` na lista de fichas, no detalhe da ficha e nas opções de categoria.
- Exportação no `public.py`.

**Fora do escopo**
- Escrita de fichas: o aparelho só lê (decisão 35).
- Rotas do aparelho: Operational 03.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/services/listing.py`, `recipes.py`, `categories.py` | alterar | Leituras com `TenantContext` |
| `backend/src/modules/recipes/public.py` | alterar | Exportar as leituras |
| `backend/tests/modules/recipes/test_recipes_tenant_reads.py` | criar | Testes desta spec |

## 6. Especificação técnica

- Os valores em R$ que o `cook` não vê continuam filtrados pelo `role` do contexto, como hoje.
- Leitura que use `user_id` fica fora; a divergência é registrada.

## 9. Critérios de aceite

- [x] Lista, detalhe e opções de categoria aceitam um contexto só com `company_id` e `role`.
- [x] Com `role = cook`, os valores escondidos do cozinheiro continuam escondidos.
- [x] A suíte atual de `recipes` passa sem mudança de teste.

## 10. Casos de teste

1. Lista de fichas com contexto mínimo de cozinheiro igual à de um `SecurityContext` de cozinheiro.
2. Detalhe da ficha idem, sem os valores escondidos.
3. Opções de categoria com contexto mínimo.
4. Ficha de outra empresa não aparece.
