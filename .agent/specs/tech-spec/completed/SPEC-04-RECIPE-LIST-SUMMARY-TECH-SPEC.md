# Tech-spec 04 — Lista de fichas, filtros, cards do painel e custo teórico por insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Tech-spec 03 |
| Bloqueia     | Inventory 13, Tech-spec 06 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 2, 10, 18, 26, 27 (corrigida), 31 e 32; pendência P5 (§7 D3); PDF de contexto, "Painel de fichas técnicas"; Figma `Visão Geral Fichas Técnicas` (`398-1472`) |

> **Revisão 1 (2026-10-22):** nomes dos tipos de insumo (decisão 41): **Insumo bruto** e **Insumo semi-preparado** (`kind` `raw` · `semi_prepared`).

> **Revisão 2 (2026-10-22), implementação:** (1) Cenário base da §10: Carpaccio com 185 g de insumo a R$ 0,10/g e preço R$ 52,00 (18,50 ÷ 52,00 = 35,6%, lucro R$ 33,50); Lasanha inativa com 250 g de mussarela e preço R$ 32,00 (31,3%), sem o molho, para a busca por ingrediente achar só Molho e Pizza (casos 04 e 05). Média do lucro no caso 19: (27,03 + 33,50) ÷ 2 = 30,265 → R$ 30,27. (2) `health` com `recipe_type=sub_recipe` responde lista vazia sem consultar. (3) O resumo declara um `RecipesSummaryQuery` vazio com `extra="forbid"` (caso 22). (4) O caso 27 reaproveita a montagem do caso 32 da Tech-spec 02 (fixture `volume_scenario`); as duas rotas juntas levaram 0,45 s no banco local. Fixture `panel` (cenário base) no `conftest.py`.

> **Revisão 3 (2026-12-30), [Tech-spec 31](./SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md):** a linha ganha `consolidated_cost`, `yield_quantity`, `yield_unit`, `cost_per_unit` (preparo) e `shelf_lives` (preparo); o filtro `health` aceita `incomplete`; as médias do resumo deixam de fora os pratos com custo incompleto e o resumo ganha `incomplete_cost`.

---

## 1. Objetivo

Entregar os dados do painel de fichas técnicas e o custo teórico do detalhe do estoque: (1) **lista** paginada com busca única (nome, categoria ou ingrediente em qualquer nível) e filtros da decisão 27 (categoria, tipo, status, saúde financeira); (2) **cards**: Total de receitas, CMV médio do cardápio e Lucro médio operacional (decisão 32); (3) **custo teórico por insumo** semi-preparado ("Custo teórico da ficha" e link "Ver ficha técnica", decisão 10).

## 2. Escopo

**Dentro:** `GET /recipes`, `GET /recipes/summary`, `GET /recipes/by-item/{item_id}`; teste de volume da lista com o filtro de saúde (P5).

**Fora:** telas (Tech-spec 06 e Inventory 13); faixa de CMV%, período, filtros rápidos, ordenação configurável e exportação (decisão 27).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/schemas/recipes.py` | alterar | `ListRecipesQuery`, `RecipeListOut`, `RecipesSummaryOut`, `RecipeByItemOut` (§5) |
| `src/modules/recipes/services/listing.py` | criar | `list_recipes`, `get_summary`, `get_by_item` (§6) |
| `src/modules/recipes/database/repository.py` | alterar | `list_recipes` (filtros em SQL), `active_final_dish_ids`, `count_active_recipes`, `get_recipe_by_item` |
| `src/modules/recipes/routers/recipes.py` | alterar | As três rotas, antes de `/recipes/{recipe_id}` |
| `src/modules/recipes/errors.py` | alterar | `health_filter_forbidden` (§4.4) |
| `tests/modules/recipes/test_recipes_list.py` | criar | Casos 01 a 17 |
| `tests/modules/recipes/test_recipes_summary.py` | criar | Casos 18 a 22 |
| `tests/modules/recipes/test_recipes_by_item.py` | criar | Casos 23 a 26 |
| `tests/modules/recipes/test_recipe_costing_volume.py` | alterar | Caso 27 |

A busca por ingrediente usa `inventory_public.search_item_ids` (Inventory 12, revisão 1) e `where_used` (Tech-spec 02 §6.3), sem ler tabelas do estoque.

## 4. Contrato da API

Prefixo `/api/v1/recipes`, `Cache-Control: no-store`, rotas fixas antes de `/recipes/{recipe_id}`. Todas para todos os papéis.

| Método e rota | Sucesso |
|---------------|---------|
| `GET /recipes` | `200` `PaginatedResponse[RecipeListOut]` |
| `GET /recipes/summary` | `200` `SuccessResponse[RecipesSummaryOut]` |
| `GET /recipes/by-item/{item_id}` | `200` `SuccessResponse[RecipeByItemOut]` |

### 4.1. `GET /recipes`

| Parâmetro | Regra |
|-----------|-------|
| `page`, `page_size` | `PaginationParams` (padrão 1 e 20, até 100) |
| `search` | Até 120; em branco = ausente. Acha a ficha pelo **nome**, pelo nome da **categoria** ou por um **ingrediente** (insumo cujo nome contém o texto, em qualquer nível da árvore). Sem acento, sem diferenciar maiúsculas, curingas literais |
| `category_id` | Categoria de ficha |
| `recipe_type` | `final_dish` · `sub_recipe` |
| `status` | `active` · `inactive`; ausente = as duas (a tela começa em "Todos os status", decisão 26) |
| `health` | `profitable` · `balanced` · `alert`. Só Pratos Finais entram (sub-receita não tem selo). Cozinheiro → `403 FORBIDDEN_ROLE` (§4.4) |

Parâmetro desconhecido ou valor fora do enum → `422`. Ordem fixa: ativas primeiro, nome normalizado, `id`.

**`RecipeListOut`:** `id`, `code` ("REC-012"), `name`, `recipe_type`, `category` (`id`, `name`, `is_active`), `is_active`, `cost_per_portion`, `menu_price`, `cmv_percent` (1 casa), `health`, `missing_cost`.

- `cost_per_portion` = custo dos insumos por porção (decisão 18; coluna "Custo porção (CMV)"), nos dois tipos (na sub-receita, por dose).
- Sub-receita: `menu_price`, `cmv_percent` e `health` `null` (a tela mostra "—" e o selo "SUB-RECEITA", decisão 26).
- Cozinheiro: `cost_per_portion`, `menu_price`, `cmv_percent` e `health` `null` (decisão 31).
- `missing_cost`: algum ingrediente entrou com custo zero (aviso na linha).

### 4.2. `GET /recipes/summary`

`{"total_recipes": 38, "average_cmv_percent": "28.4", "average_profit": "41.20"}`.

- `total_recipes`: fichas **ativas**, Pratos Finais e Sub-receitas.
- `average_cmv_percent`: média simples do `cmv_percent` dos Pratos Finais ativos, 1 casa. `average_profit`: média simples do lucro líquido unitário dos Pratos Finais ativos, 2 casas ("R$ 41,20 / porção").
- Sem Prato Final ativo → as duas médias `null`. Cozinheiro → as duas médias `null`.
- Cards da empresa inteira: não aceitam parâmetros (`422` para qualquer um) e não seguem a busca nem os filtros (decisão 32).

### 4.3. `GET /recipes/by-item/{item_id}`

A ficha de um insumo semi-preparado, para o detalhe do estoque: `{"recipe": {"id", "code", "name", "is_active"}, "unit": "kg", "cost_per_unit": "12.3600"}`. `unit` é a unidade de controle da sub-receita; `cost_per_unit`, o custo teórico por essa unidade (o do `SubRecipeFinancials`), 4 casas; cozinheiro → `null`. Insumo sem ficha (insumo bruto), de outra empresa ou inexistente → `404 RECIPE_NOT_FOUND`.

### 4.4. Erros

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `FORBIDDEN_ROLE` | 403 | Cozinheiro com `health` | "Operação não autorizada para o seu perfil de acesso." (mesmo código e texto do `auth`) |
| `RECIPE_NOT_FOUND` | 404 | `by-item` sem ficha | Tech-spec 03 §4.9 |

## 5. Schemas

- `RecipeStatusFilter(StrEnum)`: `active`, `inactive`.
- `ListRecipesQuery(PaginationParams)`, `extra="forbid"`: `search` (strip, máx. `RECIPE_SEARCH_MAX_LENGTH`; em branco → `None`), `category_id`, `recipe_type`, `status`, `health` (`Health`).
- `RecipeListOut`: `id`, `code`, `name`, `recipe_type`, `category` (`RecipeCategoryRefOut`), `is_active`, `cost_per_portion`, `menu_price`, `cmv_percent`, `health` (os quatro `| None`), `missing_cost`.
- `RecipesSummaryOut`: `total_recipes: int`, `average_cmv_percent | None`, `average_profit | None`.
- `RecipeRefOut`: `id`, `code`, `name`, `is_active`. `RecipeByItemOut`: `recipe`, `unit` (`Unit`), `cost_per_unit | None`.
- O resumo não declara parâmetros; para responder `422` a parâmetro desconhecido (`rules/api-contract.md` §3) usa um `RecipesSummaryQuery(BaseModel)` vazio com `extra="forbid"` (como Inventory 11 D4).

## 6. Especificação técnica

- **6.1. `list_recipes`:**
  1. Cozinheiro com `health` → `403`.
  2. `search` → `ingredient_recipe_ids = where_used(search_item_ids(search))` (as duas chamadas só com `search`).
  3. `repository.list_recipes` com filtros em SQL: `company_id`; `search` como `OR` de `recipes.normalized_name ILIKE`, `recipe_categories.normalized_name ILIKE` e `recipes.id = ANY(:ingredient_recipe_ids)`; `category_id`; `recipe_type` (com `health`, força `final_dish`); `status`.
  4. **Sem `health`:** contagem e página no SQL; `compute_costs` só dos ids da página.
  5. **Com `health`:** todos os ids filtrados, sem página, na ordem fixa; `compute_costs` de todos; filtra pelo selo; `total` = quantos sobraram; página cortada em Python (D2).
  6. Linha montada do `Recipe`, da categoria e do `RecipeCost` (Tech-spec 02 §6.5); valores em R$ só para quem os vê.
- **6.2. `get_summary`:** `count_active_recipes`; ids dos Pratos Finais ativos → `compute_costs` → médias dos valores já arredondados (o que a lista mostra), arredondadas no fim (1 e 2 casas).
- **6.3. `get_by_item`:** `get_recipe_by_item(company_id, item_id)` → `404`; `compute_costs([id])`; devolve o `cost_per_unit` da sub-receita.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Busca por ingrediente pela lista de insumos do estoque (`search_item_ids`, até 500) + `where_used`: o nome do insumo só chega pelo contrato (decisão 5) |
| D2 | Filtro de saúde calculado em Python, depois do SQL: o selo vem do custo calculado na leitura (decisão 2); não há coluna |
| D3 | **P5:** custo de todas as fichas filtradas só quando `health` vem; sem ele, só da página; o teste de volume (caso 27) mede o caso caro |
| D4 | Médias dos cards sobre os valores arredondados (o card concorda com a lista) |
| D5 | `by-item` aceito para todos os papéis, com `null` para o cozinheiro (o link "Ver ficha técnica" aparece para todos; valor segue a decisão 31) |

## 8. Ajustes em outras specs

- `docs/tech-spec/ACORDO.md`: P5 fechada por D3; §4.2 com os caminhos definitivos.

## 9. Critérios de aceite

- [x] As três rotas respondem o contrato da §4, com `Cache-Control: no-store`.
- [x] A busca encontra a ficha pelo nome, pela categoria e por um ingrediente de uma sub-receita usada por ela.
- [x] Cada filtro sozinho e combinados; paginação e total corretos também com `health`.
- [x] Cards conforme a decisão 32; o cozinheiro sem valores em R$.
- [x] Teste de volume dentro do limite (caso 27).
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Cenário base (exemplos da Tech-spec 02 §10): categorias "Massas", "Entradas" e "Bases, Molhos & Caldos"; Molho Pomodoro (sub-receita ativa, em "Bases, Molhos & Caldos"); Pizza (prato em "Massas", usa o molho, CMV 20,2% → `profitable`); Carpaccio (prato em "Entradas", preço ajustado para CMV 35,6% → `alert`); Lasanha (prato inativo em "Massas", CMV 31,3% → `balanced`).

**`test_recipes_list.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `GET /recipes` sem filtros, como admin | As quatro, ativas primeiro e por nome (Carpaccio, Molho, Pizza, Lasanha); campos exatamente os do `RecipeListOut` |
| 02 | Linha do Molho | `menu_price`, `cmv_percent`, `health` `null`; `cost_per_portion` 2.59 |
| 03 | Linha da Pizza | `cost_per_portion` 8.47, `menu_price` 42.00, `cmv_percent` 20.2, `health` `profitable` |
| 04 | `search=pomodoro` | Molho (nome) e Pizza (ingrediente: o insumo do molho) |
| 05 | `search=tomate` | Molho e Pizza (tomate dentro do molho, segundo nível) |
| 06 | `search=massas` | Lasanha e Pizza (categoria "Massas"), ativas primeiro: Pizza, Lasanha |
| 07 | `search=PIZZA` e `search=pízza`; `search=%` | Pizza nos dois; nada no terceiro |
| 08 | `category_id`, `recipe_type=sub_recipe`, `status=inactive` | Só as da categoria; só o Molho; só a Lasanha |
| 09 | `health=alert`; `health=balanced` | Só o Carpaccio; só a Lasanha (o status não é filtrado sem `status`) |
| 10 | `health=profitable&status=active&search=pizza` | Só a Pizza |
| 11 | `health` com 25 pratos `alert`, `page_size=10`, `page=3` | 5 itens; `total_items` 25; ordem fixa preservada |
| 12 | Paginação sem `health` com 25 fichas | Mesmo resultado de página e total |
| 13 | Cozinheiro sem filtros | Valores em R$, CMV e saúde `null` |
| 14 | Cozinheiro com `health=alert` | `403 FORBIDDEN_ROLE` |
| 15 | `status=other`; `recipe_type=x`; parâmetro desconhecido | `422` |
| 16 | Fichas da empresa B com nomes iguais | Nunca aparecem |
| 17 | Linha com ingrediente sem custo | `missing_cost` `true` |

**`test_recipes_summary.py`**

| # | Caso | Esperado |
|---|------|----------|
| 18 | Empresa sem fichas | `total_recipes` 0, médias `null` |
| 19 | Cenário base | `total_recipes` 3 (Lasanha inativa fora); `average_cmv_percent` = média de 20,2 e 35,6 = 27,9; `average_profit` = média dos lucros da Pizza e do Carpaccio |
| 20 | Só sub-receitas ativas | `total_recipes` = quantas; médias `null` |
| 21 | Cozinheiro | `total_recipes` presente; médias `null` |
| 22 | `?search=pizza` no resumo | `422` |

**`test_recipes_by_item.py`**

| # | Caso | Esperado |
|---|------|----------|
| 23 | Insumo do Molho | `recipe` do Molho, `unit` `kg`, `cost_per_unit` 12.3600 |
| 24 | Depois de uma compra de tomate a R$ 10,00/kg | `cost_per_unit` 13.6400 (custo na leitura) |
| 25 | Insumo bruto; insumo da empresa B; id inexistente | `404 RECIPE_NOT_FOUND` |
| 26 | Cozinheiro | `cost_per_unit` `null`, `recipe` presente |

**`test_recipe_costing_volume.py`**

| # | Caso | Esperado |
|---|------|----------|
| 27 | Cenário do caso 32 da Tech-spec 02; `GET /recipes?health=alert` e `GET /recipes/summary` | Cada um em menos de 2 s no banco de testes local; tempo registrado no log do teste |
