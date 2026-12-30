# Tech-spec 03 — Cadastro, edição e status da ficha; sub-receita como insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Tech-spec 02 |
| Bloqueia     | Tech-spec 04, Tech-spec 07, Tech-spec 08 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 5 a 9, 11 a 16, 21, 22, 24, 31 e 33; pendências P1 e P2 (fechadas aqui, §7); PDF de contexto, "Cadastro de ficha" e "Sub-receitas e estoque de sub-produção" |

> **Revisão 1 (2026-10-22):** tempo de preparo (decisão 39) e nomes dos tipos de insumo (decisão 41: **Insumo bruto**, **Insumo semi-preparado**; `kind` `raw` · `semi_prepared`). `prep_time_minutes` no cadastro, na edição (aceita `null`) e no `RecipeOut`; casos 52 e 53.

> **Revisão 2 (2026-10-22), desvios aprovados em 2026-10-23:** (1) **Caso 14:** 0,001 g com FC 2,00 dá líquida 0,0005, que o meio para cima leva a 0,001 (não zera); o teste usa FC 3,00 (0,000333 → 0,000). `NET_QUANTITY_ZERO` não muda. (2) **Caso 03:** o custo da linha usa a quantidade bruta (decisão 12): mussarela de 160 g bruto custa R$ 6,40; a Pizza fecha em insumos R$ 8,87, consolidado R$ 15,37, sugerido R$ 43,04, lucro R$ 26,63, margem 63,4% e CMV 21,1%. (3) `field_error` e `blank_to_none` têm cópia em `schemas/recipes.py` (os do estoque não são contrato público). (4) `services/composition.to_rows` monta as linhas gravadas das `ValidLine`; as leituras do repositório (`load_recipes`, `load_lines`, `get_recipe`) usam `populate_existing` para a resposta sair com a escala das colunas (`"0.450"`, não `"0.45"`). (5) Fixtures no `conftest.py`: `ingredients`, `recipe_category`, `created_sauce`, `created_pizza`, `sauce_body`, `pizza_body`, `purge_recipes`, `committed_recipes_company`. (6) Caso 51 conferido também ao contrário: sem `lock_company_recipes` (plugin descartável), as duas edições passam e o ciclo é gravado.

> **Revisão 4 (2026-12-23) — Troca de unidade ([Tech-spec 23](./SPEC-23-ITEM-REPLACEMENT-TECH-SPEC.md)):** a primeira instrução das escritas é a trava de vínculos (`hold_item_references`, [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2), antes de qualquer outra trava, inclusive a das fichas.

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** o detalhe da ficha não envia `stock_level` ao cozinheiro (Tech-spec 18).

> **Revisão de 2026-12-30, [Tech-spec 32](../SPEC-32-RECIPE-HISTORY-TECH-SPEC.md):** cadastrar, editar e mudar a situação de uma ficha gravam uma entrada no histórico (`recipe_audit_logs`) na mesma transação; edição sem diferença não grava.

> **Revisão de 2026-12-30, [Tech-spec 33](./SPEC-33-DELETE-RECIPE-TECH-SPEC.md):** a decisão 6 ("a ficha nunca é apagada") muda: o admin exclui a ficha nunca usada (`DELETE /recipes/{recipe_id}`), com o insumo produzido do preparo.

---

## 1. Objetivo

Expor a ficha técnica pela API: cadastrar Prato Final e Sub-receita, ler, editar, inativar e reativar; a prévia de custos chamada enquanto o operador digita; a lista de fichas que usam uma sub-receita (confirmação de inativação); as sugestões de embalagem. Salvar uma Sub-receita cria o insumo semi-preparado dela, com saldo inicial valorado pelo custo teórico, e mantém nome e status sincronizados (decisões 7, 8 e 16).

## 2. Escopo

**Dentro:** `POST /recipes`, `GET /recipes/{recipe_id}`, `PATCH /recipes/{recipe_id}`, `PATCH /recipes/{recipe_id}/status`; `POST /recipes/costing` (prévia, P1), `GET /recipes/{recipe_id}/usages`, `GET /recipes/serving-containers`; validação da composição (insumo da empresa e ativo, unidade da grandeza, sem repetição, FC, ciclo e profundidade); código `REC-NNN`; trava por empresa nas escritas.

**Fora:** `GET /recipes` (lista), `GET /recipes/summary` e `GET /recipes/by-item/{item_id}` (Tech-spec 04); telas (Tech-specs 07 e 08).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/dependencies.py` | criar | `RecipeWriterContext` (admin, estoquista) |
| `src/modules/recipes/schemas/recipes.py` | criar | §5 |
| `src/modules/recipes/services/recipes.py` | criar | Casos de uso (§6.2 a §6.6) |
| `src/modules/recipes/services/composition.py` | criar | Validação e conversão das linhas (§6.1) |
| `src/modules/recipes/routers/recipes.py` | criar | Rotas e validação do corpo discriminado (§6.7) |
| `src/modules/recipes/errors.py` | alterar | Erros da §4.9 |
| `src/modules/recipes/database/repository.py` | alterar | `get_recipe(…, for_update)`, `find_recipe_by_normalized_name`, `replace_lines`, `replace_steps`, `serving_containers` |
| `src/main.py` | alterar | `include_router` do router novo |
| `tests/modules/recipes/test_recipes_create.py` | criar | Casos 01 a 22 |
| `tests/modules/recipes/test_recipes_update.py` | criar | Casos 23 a 36 |
| `tests/modules/recipes/test_recipes_status.py` | criar | Casos 37 a 43 |
| `tests/modules/recipes/test_recipes_costing_preview.py` | criar | Casos 44 a 49 |
| `tests/modules/recipes/test_recipes_concurrency.py` | criar | Casos 50 e 51 |

O corpo discriminado segue `inventory/routers/movements.py` (`create_movement_body`). `committed_company` e `purge_company` vivem no `conftest.py` do estoque; o `purge_company` apaga insumos, que agora têm FK `RESTRICT` das fichas (§6.8).

## 4. Contrato da API

Prefixo `/api/v1/recipes`, `Cache-Control: no-store`. O recurso se chama `recipes`, então o caminho completo é `/api/v1/recipes/recipes` (`rules/api-contract.md` §1). Rotas fixas antes das de `{recipe_id}`.

| Método e rota | Papéis | Sucesso |
|---------------|--------|---------|
| `POST /recipes` | admin, estoquista | `201` `SuccessResponse[RecipeOut]` |
| `POST /recipes/costing` | admin, estoquista | `200` `SuccessResponse[RecipeCostingOut]` |
| `GET /recipes/serving-containers` | admin, estoquista | `200` `SuccessResponse[list[str]]` (até 20) |
| `GET /recipes/{recipe_id}` | todos | `200` `SuccessResponse[RecipeOut]` |
| `PATCH /recipes/{recipe_id}` | admin, estoquista | `200` `SuccessResponse[RecipeOut]` |
| `PATCH /recipes/{recipe_id}/status` | admin, estoquista | `200` `SuccessResponse[RecipeOut]` |
| `GET /recipes/{recipe_id}/usages` | admin, estoquista | `200` `SuccessResponse[RecipeUsagesOut]` |

Cozinheiro nas escritas, na prévia e nas sugestões: `403 FORBIDDEN_ROLE`. Ficha de outra empresa ou inexistente: `404 RECIPE_NOT_FOUND`.

### 4.1. `POST /recipes` — Prato Final

Corpo discriminado por `recipe_type = "final_dish"`: `name`, `category_id`, `serving_container`, `yield_quantity`, `yield_unit`, `portions`, `prep_time_minutes`, `description`, `items`, `steps`, `labor_cost`, `additional_costs`, `other_fees`, `markup`, `menu_price`. Exemplo de linha: `{"inventory_item_id", "unit": "g", "gross_quantity": "160", "net_quantity": "150"}` ou com `"correction_factor": "1.00"`.

### 4.2. `POST /recipes` — Sub-receita

Corpo com `recipe_type = "sub_recipe"`: `name`, `category_id`, `control_unit` (`kg`, `l`, `un`), `yield_quantity`, `portions`, `prep_time_minutes`, `description`, `items`, `steps`, `labor_cost`, `losses_cost`, `min_stock`, `max_stock`, `initial_stock`. Rendimento, mínimo, máximo e estoque inicial são digitados na unidade de controle.

### 4.3. Regras dos campos

| Campo | Regra |
|-------|-------|
| `name` | 2 a 120 caracteres depois de limpar os espaços (`clean_name`) |
| `category_id` | Categoria de ficha da empresa (`404 CATEGORY_NOT_FOUND`, campo `category_id`) e ativa (`422 CATEGORY_INACTIVE`) |
| `serving_container` | Só Prato Final; opcional; até 80; em branco = `null` |
| `yield_quantity` | > 0, até 3 casas, ≤ 999999,999 |
| `yield_unit` | Só Prato Final: `kg`, `g`, `l`, `ml`, `un` |
| `portions` | Inteiro de 1 a 9999 |
| `prep_time_minutes` | Opcional; inteiro de 0 a 5999 (até 99 h 59 min); `null` = não informado (decisão 39) |
| `description` | Opcional, até 1000; em branco = `null` |
| `items` | 1 a 50 linhas. Cada uma: `inventory_item_id`, `unit` (`kg`, `g`, `l`, `ml`, `un`), `gross_quantity` (> 0, 3 casas) e **exatamente um** de `net_quantity` (> 0, 3 casas, ≤ bruta) ou `correction_factor` (≥ 1,00, ≤ 99,99, 2 casas) |
| `steps` | 0 a 50 textos de 1 a 2000 caracteres (sem os espaços das pontas) |
| `labor_cost`, `additional_costs`, `other_fees`, `losses_cost` | ≥ 0, 2 casas, padrão `"0.00"`. `additional_costs` e `other_fees` só no Prato Final; `losses_cost` só na Sub-receita |
| `markup` | Só Prato Final; obrigatório; > 0, ≤ 999,99, 2 casas (a tela preenche com `2.80`, decisão 4) |
| `menu_price` | Só Prato Final; obrigatório; > 0, ≤ 99999999,99, 2 casas (decisão 22) |
| `min_stock`, `max_stock`, `initial_stock` | Só Sub-receita e só no cadastro; ≥ 0, 3 casas; `max_stock > min_stock`; `initial_stock` padrão `"0"` |

Decimais como texto, número JSON recusado (`DecimalText`, `rules/api-contract.md` §3).

### 4.4. Composição

Para cada linha, na ordem, o primeiro erro encontrado:

| Situação | Erro (campo) |
|----------|--------------|
| Insumo de outra empresa ou inexistente | `422 COMPOSITION_ITEM_NOT_FOUND` (`items.{i}.inventory_item_id`) |
| Insumo inativo, numa linha nova | `422 COMPOSITION_ITEM_INACTIVE` (`items.{i}.inventory_item_id`). Na edição, linha cujo insumo **já estava** na ficha continua aceita (decisão 15) |
| Insumo repetido | `422 DUPLICATE_ITEM` (`items.{i}.inventory_item_id`, na segunda ocorrência) |
| Unidade de outra grandeza | `422 UNIT_NOT_ALLOWED` (`items.{i}.unit`) |
| `correction_factor` que zera a líquida (ex.: 0,001 g com FC 2) | `422 NET_QUANTITY_ZERO` (`items.{i}.correction_factor`) |
| Ciclo (só na edição de sub-receita) | `422 CIRCULAR_REFERENCE` (Tech-spec 02) |
| Mais de 5 níveis | `422 MAX_DEPTH_EXCEEDED` (Tech-spec 02) |

Gravado por linha: unidade e quantidades como digitadas; líquida calculada (`net_from_factor`) quando veio o FC; FC derivado (`correction_factor_of`, 4 casas); `gross_base = to_base(gross_quantity, factor_to_base(unit))` (decisão 12).

### 4.5. `RecipeOut`

- Raiz: `id`, `code` ("REC-004"), `recipe_type`, `name`, `category` (`id`, `name`, `is_active`), `is_active`, `serving_container`, `description`, `yield_quantity`, `yield_unit`, `portions`, `prep_time_minutes`, `inventory_item`, `items`, `steps`, `missing_cost`, `financials`, `created_at`, `updated_at`.
- `items[]` (por `position`): `id`, `position`, `inventory_item` (`id`, `name`, `kind`, `unit`, `is_active`, `stock_level`, `sub_recipe_id`), `unit`, `gross_quantity`, `net_quantity`, `correction_factor` (4 casas), `cost`, `missing_cost`. `steps[]` (por `position`): `position`, `text`.
- Prato Final: `inventory_item` = `null`; `financials` com os campos do `FinalDishFinancials` (Tech-spec 02 §6.4).
- Sub-receita: `yield_unit` é a unidade de controle; `inventory_item` = `{id, unit, is_active}` do insumo dela; `financials` com os campos do `SubRecipeFinancials` menos `unit_cost_base` (interno), com `cost_per_unit` e `ingredients_cost_per_unit` em 4 casas.
- **Cozinheiro:** `financials` e o `cost` de cada linha `null` (decisão 31); o resto é igual (e sem `stock_level`, Revisão 3).

### 4.6. `PATCH /recipes/{recipe_id}`

Parcial: só as chaves enviadas mudam. Aceita os campos do cadastro do tipo da ficha, **menos** `recipe_type` (decisão 6), `control_unit`, `min_stock`, `max_stock` e `initial_stock` (estoque gerido na tela de estoque, decisão 8): esses dão `422` (`extra="forbid"`). Campo do outro tipo → `422 FIELD_NOT_APPLICABLE` no campo. `null` em campo obrigatório → `422` "Este campo não pode ficar vazio."; `serving_container`, `description` e `prep_time_minutes` aceitam `null`.

- `items` enviado substitui a composição inteira (regras da §4.4, com a exceção do insumo inativo que já estava na ficha); `steps` enviado substitui o modo de preparo inteiro.
- Novo `name` numa Sub-receita renomeia o insumo dela (`409 ITEM_ALREADY_EXISTS` se outro insumo tiver o nome).
- Ficha inativa pode ser editada.

### 4.7. `PATCH /recipes/{recipe_id}/status`

`{"is_active": false}`. Mesmo status → `200` sem escrita. Sub-receita: inativa ou reativa o insumo dela na mesma transação (decisão 16). A rota não recusa inativar sub-receita em uso: a tela consulta `/usages` e pede confirmação antes.

### 4.8. Rotas de apoio

- **`POST /recipes/costing`** (P1, §7 D1): corpo com `recipe_type` e os campos do cadastro, todos opcionais; linhas só com `inventory_item_id`, `unit` e `gross_quantity`. Nada é gravado nem recusado por regra de negócio: linha com insumo desconhecido ou unidade de outra grandeza volta com `cost: null` e fica fora da soma. Resposta: `items[]` (`inventory_item_id`, `cost`, `missing_cost`, `sub_recipe_id`), `ingredients_cost`, `financials` (campos do `RecipeOut`, `null` onde a entrada faltou). Regra dos `null`: sem `portions` → todo valor por porção ou dose `null`; sem `menu_price` → `profit`, `margin_percent`, `margin_band`, `cmv_percent`, `health` `null`; sem `markup` → `suggested_price` `null`; sem `yield_quantity` (sub-receita) → `ingredients_cost_per_unit` e `cost_per_unit` `null`.
- **`GET /recipes/{recipe_id}/usages`:** fichas **ativas** que usam a sub-receita, direta ou indiretamente (`where_used` do insumo dela): `{"total": 3, "recipes": [{"id", "code", "name", "recipe_type"}]}`, até 20 por nome. Prato Final → `{"total": 0, "recipes": []}`.
- **`GET /recipes/serving-containers`:** até 20 valores distintos de `serving_container` da empresa, os mais usados primeiro, depois por nome (decisão 24).

### 4.9. Erros

| Código | Status | Campo | Mensagem |
|--------|--------|-------|----------|
| `RECIPE_NOT_FOUND` | 404 | — | "Ficha técnica não encontrada." |
| `RECIPE_ALREADY_EXISTS` | 409 | `name` | "Já existe uma ficha com este nome." · inativa: "Já existe uma ficha inativa com este nome. Reative-a em vez de cadastrar outra." |
| `ITEM_ALREADY_EXISTS` | 409 | `name` | "Já existe um insumo com este nome." · inativo: "Já existe um insumo inativo com este nome." (só Sub-receita) |
| `CATEGORY_NOT_FOUND` | 404 | `category_id` | "Categoria não encontrada." |
| `CATEGORY_INACTIVE` | 422 | `category_id` | Tech-spec 02 §6.7 |
| `COMPOSITION_ITEM_NOT_FOUND` | 422 | `items.{i}.inventory_item_id` | "Insumo não encontrado." |
| `COMPOSITION_ITEM_INACTIVE` | 422 | `items.{i}.inventory_item_id` | "Este insumo está inativo. Escolha outro ou reative-o no estoque." |
| `DUPLICATE_ITEM` | 422 | `items.{i}.inventory_item_id` | "Este insumo já está na composição. Ajuste a quantidade da linha existente." |
| `UNIT_NOT_ALLOWED` | 422 | `items.{i}.unit` | "Esta unidade não combina com a unidade do insumo." |
| `NET_QUANTITY_ZERO` | 422 | `items.{i}.correction_factor` | "Com este fator, a quantidade líquida fica zerada." |
| `THEORETICAL_COST_REQUIRED` | 422 | `initial_stock` | "Os ingredientes ainda não têm custo. Salve sem estoque inicial e lance um ajuste no estoque depois." (P2, §7 D2) |
| `FIELD_NOT_APPLICABLE` | 422 | o campo | "Este campo não se aplica a este tipo de ficha." |
| `CIRCULAR_REFERENCE`, `MAX_DEPTH_EXCEEDED` | 422 | Tech-spec 02 §6.7 | |

Regras de schema com texto de tela (`field_error`, como `inventory/schemas/items.py`): "Informe a quantidade líquida ou o fator de correção." (as duas ou nenhuma), "A quantidade líquida não pode ser maior que a bruta." (`net_quantity`), "Inclua ao menos um insumo na composição." (`items` vazio), "O estoque máximo deve ser maior que o mínimo." (`max_stock`), "O passo não pode ficar vazio." (`steps.{i}`).

## 5. Schemas

`schemas/recipes.py` (`RecipeType` é o enum de `database/model.py`, Tech-spec 02 §6.2):

- **Tipos:** `Quantity3` (gt 0, ≤ 999999.999, 3 casas), `StockQuantity` (ge 0, ≤ 999999.999, 3 casas), `LineFactor` (1 a 99.99, 2 casas), `Money` (0 a 99999999.99, 2 casas), `Price` (gt 0, ≤ 99999999.99), `Markup` (gt 0, ≤ 999.99), `Portions` (1 a 9999), `PrepTime` (0 a 5999 ou `None`); todos `DecimalText`, exceto os inteiros.
- `LineRequest` (`extra="forbid"`): `inventory_item_id`, `unit`, `gross_quantity`, `net_quantity | None`, `correction_factor | None`; validator: exatamente um de líquida/FC; líquida ≤ bruta.
- `CreateFinalDishRequest` e `CreateSubRecipeRequest` (`extra="forbid"`, `recipe_type: Literal[...]`): campos da §4.1 (`items` 1 a 50 com mensagem PT-BR se vazio; `steps` até 50; custos com padrão `0.00`; `control_unit: Literal[KG, L, UN]`; `initial_stock` padrão 0; validator `max_stock > min_stock`). `CreateRecipeRequest` = união com `discriminator="recipe_type"`.
- `UpdateRecipeRequest` (`extra="forbid"`, tudo opcional): `name`, `category_id`, `serving_container`, `yield_quantity`, `yield_unit`, `portions`, `prep_time_minutes`, `description`, `items`, `steps`, `labor_cost`, `additional_costs`, `other_fees`, `losses_cost`, `markup`, `menu_price`. `UpdateRecipeStatusRequest`: `is_active: StrictBool`.
- `CostingLineRequest` (`extra="forbid"`): `inventory_item_id`, `unit`, `gross_quantity`. `RecipeCostingRequest` (`extra="forbid"`; só o tipo é obrigatório): `recipe_type`, `items` (até 50), `portions`, `yield_quantity`, `control_unit`, `labor_cost`, `additional_costs`, `other_fees`, `losses_cost`, `markup`, `menu_price`.
- **Saídas** (formato da §4): `RecipeOut`, `RecipeLineOut`, `RecipeLineItemOut`, `RecipeStepOut`, `RecipeItemRefOut`, `FinalDishFinancialsOut`, `SubRecipeFinancialsOut`, `RecipeCostingOut`, `RecipeUsagesOut`, `RecipeUsageOut`.
- `RecipeName`, `DescriptionText` e `ServingContainerText` seguem `inventory/schemas/items.py` (`clean_name`/`blank_to_none` antes do tamanho; restrição só no ramo `str` da união com `None`, [aprendizado](../../../docs/_shared/learn/2026-10-08-pydantic-optional-string-constraints.md)).

## 6. Especificação técnica

### 6.1. `services/composition.py`

`ValidLine` (dataclass `frozen`, `slots`): `index`, `item` (`StockItemInfo`), `unit`, `gross_quantity`, `net_quantity`, `correction_factor` (4 casas), `gross_base`. `validate_lines(session, ctx, lines, *, previous_item_ids=frozenset()) -> list[ValidLine]`: as checagens da §4.4 em ordem, uma chamada `get_stock_items` para todas as linhas.

### 6.2. Cadastro (`create_recipe`)

1. `lock_company_recipes` (D3).
2. Categoria (`404`/`422`); nome único entre as fichas (`409 RECIPE_ALREADY_EXISTS`, com o texto de inativa).
3. `validate_lines`; `check_depth(recipe=None, …)` (ciclo impossível numa ficha nova, Tech-spec 02 §6.6).
4. Rendimento na base: `to_base(yield_quantity, factor_to_base(unidade))` (`yield_unit` ou `control_unit`).
5. **Sub-receita:**
   1. Custo teórico da ficha que ainda não existe: `cost_lines` das linhas + mão de obra + perdas = consolidado; `unit_cost = round(consolidado / yield_base, 8)`.
   2. `initial_stock > 0` e consolidado `= 0` → `422 THEORETICAL_COST_REQUIRED` (D2).
   3. `inventory_public.create_semi_prepared(SemiPreparedRequest(name, unit=control_unit, min_stock, max_stock, initial_quantity=initial_stock, unit_cost=unit_cost se initial_stock > 0 senão None))`; `SemiPreparedNameTakenError(inactive)` → `409 ITEM_ALREADY_EXISTS`.
6. `next_code_number`; `Recipe`, linhas (`position` = índice) e passos; `flush` em `begin_nested` (corrida no nome → `409 RECIPE_ALREADY_EXISTS`).
7. `commit`; log `recipes_recipe_created` (ids, tipo e número de linhas; sem valores em R$); devolve `get_recipe_out`.

### 6.3. Leitura (`get_recipe_out`)

`load_recipes`/`load_lines`/passos + `compute_costs([id])` + `get_stock_items` dos insumos das linhas (nome, tipo, unidade, nível, ativo) + `recipes_by_item` (o `sub_recipe_id` de cada linha). Valores em R$ só se `ctx.role != cook`.

### 6.4. Edição (`update_recipe`)

1. `lock_company_recipes`; `get_recipe(…, for_update=True)` → `404`.
2. Campos do outro tipo (`FIELD_NOT_APPLICABLE`) e `null` em obrigatório.
3. Categoria nova → mesmas checagens do cadastro (a atual, mesmo inativa, pode ficar).
4. Nome novo → único entre as fichas; Sub-receita → `rename_semi_prepared` (`409 ITEM_ALREADY_EXISTS`).
5. `items` → `validate_lines(previous_item_ids=insumos atuais)`; Sub-receita → `check_cycles(recipe=ref)`; `check_depth(recipe=ref)`; `replace_lines` (apaga e insere).
6. `steps` → `replace_steps`.
7. Demais campos; rendimento muda → `yield_base` recalculado.
8. `commit`; `session.refresh(recipe, ["updated_at"])`; devolve `get_recipe_out`.

### 6.5. Status (`set_recipe_status`)

`lock_company_recipes`; `get_recipe(for_update)`; mesmo status → devolve sem escrita; senão grava e, na Sub-receita, `set_semi_prepared_status(item_id, is_active=…)`; `commit`.

### 6.6. Prévia, usos e sugestões

- `costing_preview`: linhas com insumo da empresa e unidade compatível → `cost_lines`; as outras → `cost: null`. Financeiro pelas funções puras da Tech-spec 02 com a regra dos `null` da §4.8. Sem trava e sem escrita.
- `recipe_usages`: Prato Final → vazio; Sub-receita → `where_used([inventory_item_id])`, só ativas, total + até 20 por `normalized_name`.
- `serving_containers`: `serving_container, count(*)` agrupado, ordem `count DESC, serving_container`, `LIMIT 20`.

### 6.7. `routers/recipes.py`

`APIRouter(prefix="/api/v1/recipes", tags=["recipes"])`, rotas fixas (`/recipes/costing`, `/recipes/serving-containers`) antes de `/recipes/{recipe_id}`. Corpo do `POST /recipes` validado à mão (`create_recipe_body`, no padrão de `create_movement_body`): `TypeAdapter` da união e tag (`final_dish`, `sub_recipe`) retirada do caminho do erro, para o campo chegar à tela como `name`, não `final_dish.name`.

### 6.8. Testes com `commit` real

`committed_company` do estoque apaga os insumos no fim, e a FK `RESTRICT` recusaria com fichas apontando para eles. O `conftest.py` do `recipes` ganha `purge_recipes(session, company_id)` (apaga `recipes`, que leva linhas e passos, `recipe_code_counters` e `recipe_categories` da empresa), chamado antes do `purge_company` do estoque na fixture `committed_recipes_company`, que embrulha a do estoque.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | **P1: prévia no backend** (`POST /recipes/costing`), chamada pela tela com espera de 300 ms depois da última tecla: fórmulas e arredondamentos num lugar só (Tech-spec 02 §6.4); o PDF diz "calculados no backend e exibidos em tempo real". Descartado: repetir as fórmulas em TypeScript |
| D2 | **P2: estoque inicial recusado quando o custo teórico do lote é zero:** um saldo inicial a R$ 0 deixaria o custo médio do semi-preparado em zero. O operador salva sem estoque inicial e lança um Ajuste com preço depois. Custo parcial (alguns ingredientes sem custo) é aceito, com o aviso de `missing_cost` |
| D3 | Toda escrita de ficha trava as fichas da empresa (`pg_advisory_xact_lock`) até o `commit`: duas edições simultâneas poderiam fechar um ciclo ou passar da profundidade; a trava não vale para leituras |
| D4 | `PATCH` sem mudança efetiva grava mesmo assim (sem auditoria, decisão 33) |
| D5 | `items` e `steps` são substituídos inteiros (a tela envia o formulário inteiro; ninguém referencia uma linha pelo id) |
| D6 | `/usages`, `/costing` e `/serving-containers` só para quem escreve (o cozinheiro não usa) |

## 8. Ajustes em outras specs

- `docs/tech-spec/ACORDO.md`: P1 e P2 fechadas por D1 e D2; §4.2 com os caminhos definitivos; §4.3 com os códigos da §4.9.
- **Inventory 12:** nenhum; o contrato já cobre criar, renomear e mudar o status.

## 9. Critérios de aceite

- [x] As sete rotas respondem o contrato da §4, com `Cache-Control: no-store`.
- [x] Sub-receita cadastrada cria o insumo semi-preparado (categoria "Semi-preparados", unidade de controle, mínimo e máximo) e o saldo inicial pelo custo teórico, numa transação.
- [x] Renomear, inativar e reativar a sub-receita sincroniza o insumo.
- [x] Ciclo e profundidade recusados também com duas edições simultâneas (caso 51).
- [x] O cozinheiro lê a ficha sem valores em R$ e não escreve.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Insumos e custos: os exemplos de referência da Tech-spec 02 §10.

**`test_recipes_create.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Cadastro do Molho Pomodoro (kg, 2,5 kg, 10 doses, MO 5,00, mín 2, máx 10, estoque inicial 5) pelo estoquista | `201`; `code` `REC-001`; `financials` do exemplo; `inventory_item` com unidade kg |
| 02 | O insumo criado pelo caso 01, lido por `GET /api/v1/inventory/items/{id}` | `kind` `semi_prepared`, nome igual, categoria "Semi-preparados", `stock` 5.000, `average_cost` 12.3600 (por kg), mínimo 2 e máximo 10 |
| 03 | Cadastro da Pizza usando o molho (0,200 kg com FC 1,00) e mussarela (160 g bruto, 150 g líquido) | `201`; `REC-002`; linha da mussarela com FC 1.0667 e `gross_base` 160; financeiro coerente com as linhas |
| 04 | Sub-receita sem estoque inicial | `201`; nenhuma linha no livro do insumo |
| 05 | Sub-receita com estoque inicial e todos os ingredientes sem custo, sem MO e sem perdas | `422 THEORETICAL_COST_REQUIRED` campo `initial_stock`; nada gravado (nem insumo) |
| 06 | Nome de ficha existente ("pizza margherita" contra "Pizza Margherita"); de uma ficha inativa | `409 RECIPE_ALREADY_EXISTS` campo `name`, com a mensagem de inativa no segundo |
| 07 | Sub-receita com o nome de um insumo ativo; de um inativo | `409 ITEM_ALREADY_EXISTS` campo `name`, mensagens da §4.9; nada gravado |
| 08 | Prato Final com o nome de um insumo | `201` (o prato não cria insumo) |
| 09 | Categoria de outra empresa; categoria inativa | `404 CATEGORY_NOT_FOUND` e `422 CATEGORY_INACTIVE`, campo `category_id` |
| 10 | Linha com insumo da empresa B; com insumo inativo | `422 COMPOSITION_ITEM_NOT_FOUND` e `COMPOSITION_ITEM_INACTIVE` em `items.0.inventory_item_id` |
| 11 | O mesmo insumo em duas linhas | `422 DUPLICATE_ITEM` em `items.1.inventory_item_id` |
| 12 | Linha em `ml` de um insumo em gramas | `422 UNIT_NOT_ALLOWED` em `items.0.unit` |
| 13 | Linha com `net_quantity` e `correction_factor`; sem os dois; líquida maior que a bruta; FC 0,99 | `422` com as mensagens da §4.9 nos campos certos |
| 14 | Linha 0,001 g com FC 2,00 | `422 NET_QUANTITY_ZERO` |
| 15 | `items` vazio; 51 linhas; 51 passos; passo "   " | `422` |
| 16 | Prato Final com `losses_cost`; Sub-receita com `menu_price`; Sub-receita com `control_unit` `g` | `422` (campo extra / valor fora do enum) |
| 17 | Prato Final sem `menu_price`; com `menu_price` `"0.00"`; com número JSON `42` | `422` |
| 18 | Prato Final usando uma cadeia de 6 sub-receitas | `422 MAX_DEPTH_EXCEEDED` |
| 19 | Cozinheiro faz `POST` | `403 FORBIDDEN_ROLE` |
| 20 | Cozinheiro lê a Pizza (`GET`) | `200`; `financials` `null` e `cost` `null` em cada linha; quantidades e passos presentes |
| 21 | `GET` de ficha da empresa B; id inexistente | `404 RECIPE_NOT_FOUND` |
| 22 | Erro de validação no corpo de uma Sub-receita (nome vazio) | `details[0].field` = `name` (sem `sub_recipe.` no caminho) |

**`test_recipes_update.py`**

| # | Caso | Esperado |
|---|------|----------|
| 23 | `PATCH` do preço da Pizza para 45,00 | `200`; lucro, margem e CMV recalculados |
| 24 | `PATCH` do nome do Molho | Ficha e insumo renomeados; auditoria `update` do insumo no estoque |
| 25 | `PATCH` do nome do Molho para o de um insumo existente | `409 ITEM_ALREADY_EXISTS`; nada muda |
| 26 | `PATCH` com `recipe_type`, `initial_stock` ou `control_unit` | `422` |
| 27 | `PATCH` de Prato Final com `losses_cost`; de Sub-receita com `markup` | `422 FIELD_NOT_APPLICABLE` no campo |
| 28 | `PATCH` com `name: null`; com `description: null` | `422`; `200` com `description` `null` |
| 29 | `PATCH items` mantendo uma linha cujo insumo foi inativado depois | `200`; a linha continua, com `inventory_item.is_active` `false` |
| 30 | `PATCH items` acrescentando outro insumo inativo | `422 COMPOSITION_ITEM_INACTIVE` |
| 31 | `PATCH items` da Base para usar o Molho, que já usa a Base | `422 CIRCULAR_REFERENCE` com o caminho |
| 32 | `PATCH items` que passa de 5 níveis | `422 MAX_DEPTH_EXCEEDED` |
| 33 | `PATCH steps` com dois passos novos | Passos substituídos, na ordem enviada |
| 34 | `PATCH yield_quantity` do Molho para 2,000 kg | Custo por kg 15,45 e a linha do molho na Pizza recalculada na leitura |
| 35 | `PATCH` de ficha inativa | `200` |
| 36 | `PATCH` pelo cozinheiro; de ficha da empresa B | `403`; `404` |

**`test_recipes_status.py`**

| # | Caso | Esperado |
|---|------|----------|
| 37 | Inativar a Pizza | `200`; `is_active` `false` |
| 38 | Inativar o Molho | Ficha e insumo inativos; auditoria `deactivate` no estoque |
| 39 | Reativar o Molho | Ficha e insumo ativos |
| 40 | Inativar com o status atual | `200` sem escrita (`updated_at` igual) |
| 41 | `GET /usages` do Molho usado pela Pizza (ativa) e por uma ficha inativa; de um prato | `{"total": 1, …}` só com a Pizza; prato → total 0 |
| 42 | `GET /usages` com a Base usada pelo Molho, usado pela Pizza | Molho e Pizza |
| 43 | `PATCH .../status` e `/usages` pelo cozinheiro | `403` |

**`test_recipes_costing_preview.py`**

| # | Caso | Esperado |
|---|------|----------|
| 44 | Prévia da Pizza completa | Mesmos valores do caso 03; nada gravado |
| 45 | Prévia sem `menu_price` e sem `markup` | `profit`, `margin_percent`, `cmv_percent`, `health`, `suggested_price` `null`; custos presentes |
| 46 | Prévia com uma linha de insumo de outra empresa e uma de unidade incompatível | As duas com `cost` `null`, fora da soma |
| 47 | Prévia de Sub-receita sem `yield_quantity` | `cost_per_unit` e `ingredients_cost_per_unit` `null` |
| 48 | Prévia pelo cozinheiro | `403` |
| 49 | `GET /serving-containers` com "Bowl 500 ml" em duas fichas e "Prato raso" em uma | `["Bowl 500 ml", "Prato raso"]` |

**`test_recipes_concurrency.py`** (com `committed_recipes_company`, skill `tdd` §5.1)

| # | Caso | Esperado |
|---|------|----------|
| 50 | Dois cadastros simultâneos na mesma empresa | Códigos `REC-001` e `REC-002`, sem repetição |
| 51 | Duas edições simultâneas: A passa a usar B e B passa a usar A | Uma `200`, a outra `422 CIRCULAR_REFERENCE`; nenhum ciclo gravado |

**`test_recipes_create.py` e `test_recipes_update.py`** (Revisão 1)

| # | Caso | Esperado |
|---|------|----------|
| 52 | Cadastro com `prep_time_minutes` 35; com 6000; com -1 | `201` com 35 no `RecipeOut`; `422`; `422` |
| 53 | `PATCH` com `prep_time_minutes: null` numa ficha com 35 | `200`; `prep_time_minutes` `null` |

> **Revisão (2026-12-30) — [Tech-spec 27](./SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md):** `stage_recipe` faz as conferências e termina em `write_recipe`, que só grava. A importação usa a mesma `write_recipe`, com as conferências feitas em lote. O cadastro não mudou de comportamento; o custo teórico da produção só é calculado quando há estoque inicial, que é quando ele é usado.
