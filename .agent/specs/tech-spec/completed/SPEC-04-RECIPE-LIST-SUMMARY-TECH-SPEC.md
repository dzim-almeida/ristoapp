# Tech-spec 04 — Lista de fichas, filtros, cards do painel e custo teórico por insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Tech-spec 03 |
| Bloqueia     | Inventory 13, Tech-spec 06 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 2, 10, 18, 26, 27 (corrigida), 31 e 32; pendência P5 (§7 D3); PDF de contexto, "Painel de fichas técnicas"; Figma `Visão Geral Fichas Técnicas` (`398-1472`) |

> **Revisão 1 (2026-10-22) — nomes dos tipos de insumo (acordo, decisão 41, decisão do usuário): "Matéria-prima" virou **Insumo bruto** e "Sub-produção"/"sub-produto" virou **Insumo semi-preparado**, nos textos e no código (`kind` `raw` · `semi_prepared`; `semi_prepared`/`SemiPrepared`/`SEMI_PREPARED` nos nomes; categoria padrão "Semi-preparados"). Texto da spec atualizado.

> **Revisão 2 (2026-10-22) — implementação:** (1) Cenário base da §10 com números fechados: Carpaccio com 185 g de um insumo a R$ 0,10/g e preço R$ 52,00 (18,50 ÷ 52,00 = 35,6%, lucro R$ 33,50); Lasanha inativa com 250 g de mussarela e preço R$ 32,00 (10,00 ÷ 32,00 = 31,3%), sem o molho, para a busca por ingrediente achar só Molho e Pizza (casos 04 e 05). Média do lucro no caso 19: (27,03 + 33,50) ÷ 2 = 30,265 → R$ 30,27. (2) `health` com `recipe_type=sub_recipe` responde lista vazia sem consultar (sub-receita não tem selo). (3) O resumo declara um `RecipesSummaryQuery` vazio com `extra="forbid"`, que basta para o FastAPI responder `422` a qualquer parâmetro (caso 22). (4) O caso 27 reaproveita a montagem do caso 32 da Tech-spec 02 (fixture `volume_scenario`); as duas rotas juntas levaram 0,45 s no banco local. Fixture de apoio `panel` (cenário base) no `conftest.py`.

> **Revisão 3 (2026-12-02):** [Tech-spec 17](./SPEC-17-SETTINGS-PARAMETERS-TECH-SPEC.md): as faixas de saúde do CMV e da margem vêm dos parâmetros vigentes da empresa (`settings.public.get_parameters`), com uma leitura por chamada de custeio. Os limites continuam exclusivos, e sem parâmetros confirmados os valores são os de antes (28/35 e 20/40).

---

## 1. Objetivo

Entregar os dados do painel de fichas técnicas e o custo teórico que o detalhe do estoque mostra:

1. **lista** paginada de fichas, com a busca única (nome, categoria ou ingrediente em qualquer nível) e os filtros simples da decisão 27: categoria, tipo, status e saúde financeira;
2. **cards** do painel: Total de receitas, CMV médio do cardápio e Lucro médio operacional (decisão 32);
3. **custo teórico por insumo**: para o detalhe de um insumo semi-preparado no estoque mostrar o "Custo teórico da ficha" e o link "Ver ficha técnica" (decisão 10).

## 2. Escopo

**Dentro do escopo**
- `GET /recipes`, `GET /recipes/summary`, `GET /recipes/by-item/{item_id}`.
- Teste de volume da lista com o filtro de saúde (P5).

**Fora do escopo**
- Telas: Tech-spec 06 (painel) e Inventory 13 (detalhe do estoque).
- Faixa de CMV%, período, filtros rápidos, ordenação configurável e exportação (decisão 27).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/schemas/recipes.py` | alterar | `ListRecipesQuery`, `RecipeListOut`, `RecipesSummaryOut`, `RecipeByItemOut` (§5) |
| `backend/src/modules/recipes/services/listing.py` | criar | `list_recipes`, `get_summary`, `get_by_item` (§6) |
| `backend/src/modules/recipes/database/repository.py` | alterar | `list_recipes` (filtros em SQL), `active_final_dish_ids`, `count_active_recipes`, `get_recipe_by_item` |
| `backend/src/modules/recipes/routers/recipes.py` | alterar | As três rotas, antes de `/recipes/{recipe_id}` |
| `backend/src/modules/recipes/errors.py` | alterar | `health_filter_forbidden` (§4.4) |
| `backend/tests/modules/recipes/test_recipes_list.py` | criar | Casos 01 a 17 |
| `backend/tests/modules/recipes/test_recipes_summary.py` | criar | Casos 18 a 22 |
| `backend/tests/modules/recipes/test_recipes_by_item.py` | criar | Casos 23 a 26 |
| `backend/tests/modules/recipes/test_recipe_costing_volume.py` | alterar | Caso 27 |

Conferido: a busca por ingrediente usa `inventory_public.search_item_ids` (Inventory 12, revisão 1) e `where_used` (Tech-spec 02 §6.3), sem ler tabelas do estoque.

## 4. Contrato da API

Prefixo `/api/v1/recipes`, `Cache-Control: no-store`. Rotas fixas antes de `/recipes/{recipe_id}`.

| Método e rota | Papéis | Sucesso |
|---------------|--------|---------|
| `GET /recipes` | todos | `200` `PaginatedResponse[RecipeListOut]` |
| `GET /recipes/summary` | todos | `200` `SuccessResponse[RecipesSummaryOut]` |
| `GET /recipes/by-item/{item_id}` | todos | `200` `SuccessResponse[RecipeByItemOut]` |

### 4.1. `GET /recipes`

| Parâmetro | Regra |
|-----------|-------|
| `page`, `page_size` | `PaginationParams` (padrão 1 e 20, até 100) |
| `search` | Até 120; em branco = ausente. Acha a ficha pelo **nome**, pelo nome da **categoria** ou por um **ingrediente** (insumo cujo nome contém o texto, em qualquer nível da árvore). Sem acento, sem diferenciar maiúsculas, curingas literais |
| `category_id` | Categoria de ficha |
| `recipe_type` | `final_dish` · `sub_recipe` |
| `status` | `active` · `inactive`; ausente = as duas (a tela começa em "Todos os status", decisão 26) |
| `health` | `profitable` · `balanced` · `alert`. Só Pratos Finais entram no resultado (sub-receita não tem selo). Cozinheiro → `403 FORBIDDEN_ROLE` (§4.4) |

Parâmetro desconhecido ou valor fora do enum → `422`. Ordem fixa: ativas primeiro, depois nome normalizado, depois `id`.

**`RecipeListOut`** (colunas do Figma):

```json
{
  "id": "…",
  "code": "REC-012",
  "name": "Carpaccio Trufado Clássico",
  "recipe_type": "final_dish",
  "category": { "id": "…", "name": "Entradas", "is_active": true },
  "is_active": true,
  "cost_per_portion": "18.50",
  "menu_price": "52.00",
  "cmv_percent": "35.6",
  "health": "alert",
  "missing_cost": false
}
```

- `cost_per_portion` = custo dos insumos por porção (decisão 18; coluna "Custo porção (CMV)"), para os dois tipos (na sub-receita, por dose).
- Sub-receita: `menu_price`, `cmv_percent` e `health` `null` (a tela mostra "—" e o selo "SUB-RECEITA", decisão 26).
- Cozinheiro: `cost_per_portion`, `menu_price`, `cmv_percent` e `health` `null` (decisão 31).
- `missing_cost`: algum ingrediente entrou com custo zero (aviso na linha).

### 4.2. `GET /recipes/summary`

```json
{ "total_recipes": 38, "average_cmv_percent": "28.4", "average_profit": "41.20" }
```

- `total_recipes`: fichas **ativas**, Pratos Finais e Sub-receitas.
- `average_cmv_percent`: média simples do `cmv_percent` dos Pratos Finais ativos, 1 casa.
- `average_profit`: média simples do lucro líquido unitário dos Pratos Finais ativos, 2 casas ("R$ 41,20 / porção").
- Sem Prato Final ativo → as duas médias `null`. Cozinheiro → as duas médias `null`.
- Os cards são da empresa inteira: não aceitam parâmetros (`422` para qualquer um) e não seguem a busca nem os filtros (decisão 32).

### 4.3. `GET /recipes/by-item/{item_id}`

A ficha de um insumo semi-preparado, para o detalhe do estoque:

```json
{
  "recipe": { "id": "…", "code": "REC-007", "name": "Molho Pomodoro Rústico Base", "is_active": true },
  "unit": "kg",
  "cost_per_unit": "12.3600"
}
```

- `unit`: a unidade de controle da sub-receita; `cost_per_unit`: custo teórico por essa unidade (o `cost_per_unit` do `SubRecipeFinancials`), 4 casas. Cozinheiro → `cost_per_unit` `null`.
- Insumo sem ficha (insumo bruto), de outra empresa ou inexistente → `404 RECIPE_NOT_FOUND`.

### 4.4. Erros

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `FORBIDDEN_ROLE` | 403 | Cozinheiro com `health` | "Operação não autorizada para o seu perfil de acesso." (mesmo código e texto do `auth`) |
| `RECIPE_NOT_FOUND` | 404 | `by-item` sem ficha | Tech-spec 03 §4.9 |

## 5. Schemas

```python
class RecipeStatusFilter(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ListRecipesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=RECIPE_SEARCH_MAX_LENGTH)
    ] = None
    category_id: uuid.UUID | None = None
    recipe_type: RecipeType | None = None
    status: RecipeStatusFilter | None = None
    health: Health | None = None
    # field_validator: blank search -> None


class RecipeListOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    recipe_type: RecipeType
    category: RecipeCategoryRefOut
    is_active: bool
    cost_per_portion: Decimal | None
    menu_price: Decimal | None
    cmv_percent: Decimal | None
    health: Health | None
    missing_cost: bool


class RecipesSummaryOut(BaseModel):
    total_recipes: int
    average_cmv_percent: Decimal | None
    average_profit: Decimal | None


class RecipeRefOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    is_active: bool


class RecipeByItemOut(BaseModel):
    recipe: RecipeRefOut
    unit: Unit
    cost_per_unit: Decimal | None
```

O resumo não tem schema de query: a rota não declara parâmetros. Para responder `422` a um parâmetro desconhecido (como os outros schemas de query, `rules/api-contract.md` §3), usa um `RecipesSummaryQuery(BaseModel)` vazio com `extra="forbid"` (mesmo caminho da Inventory 11 D4).

## 6. Especificação técnica

### 6.1. `list_recipes`

1. Cozinheiro com `health` → `403`.
2. `search` → `ingredient_recipe_ids = where_used(search_item_ids(search))` (as duas chamadas só com `search`).
3. `repository.list_recipes` monta a consulta com os filtros em SQL: `company_id`; `search` como `OR` de `recipes.normalized_name ILIKE`, `recipe_categories.normalized_name ILIKE` e `recipes.id = ANY(:ingredient_recipe_ids)`; `category_id`; `recipe_type` (com `health`, força `final_dish`); `status`.
4. **Sem `health`:** contagem e página no SQL; `compute_costs` só dos ids da página.
5. **Com `health`:** todos os ids filtrados, sem página, na ordem fixa; `compute_costs` de todos; filtra pelo selo; `total` = quantos sobraram; a página é cortada em Python (D2).
6. Linha montada do `Recipe`, da categoria e do `RecipeCost` (Tech-spec 02 §6.5); valores em R$ só para quem os vê.

### 6.2. `get_summary`

`count_active_recipes`; ids dos Pratos Finais ativos → `compute_costs` → médias. Média com os valores já arredondados (o que a lista mostra) e arredondada no fim (1 casa e 2 casas).

### 6.3. `get_by_item`

`get_recipe_by_item(company_id, item_id)` → `404`; `compute_costs([id])`; devolve o `cost_per_unit` da sub-receita.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Busca por ingrediente pela lista de insumos do estoque (`search_item_ids`, até 500) + `where_used` | O nome do insumo está no estoque e só chega pelo contrato (decisão 5); 500 insumos com o mesmo trecho no nome já é mais do que uma empresa tem |
| D2 | Filtro de saúde calculado em Python, depois do SQL | O selo vem do custo, que é calculado na leitura (decisão 2); não há coluna para filtrar no banco |
| D3 | **P5:** custo de todas as fichas filtradas só quando `health` vem; sem ele, só da página | O caso comum (sem filtro de saúde) paga só pela página; o teste de volume (caso 27) mede o caso caro |
| D4 | Médias dos cards sobre os valores arredondados | O card concorda com a média do que a lista mostra |
| D5 | `by-item` aceito para todos os papéis, com o valor `null` para o cozinheiro | O link "Ver ficha técnica" aparece para todos no detalhe do estoque; o valor segue a decisão 31 |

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
