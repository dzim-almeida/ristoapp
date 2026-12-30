# Tech-spec 02 — Ficha, composição, regras da árvore e custeio na leitura

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 12, Tech-spec 01 |
| Bloqueia     | Tech-spec 03, Tech-spec 04 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 2, 3, 4, 11, 12, 14, 15, 17 a 22; PDF de contexto, "Composição e fator de correção", "Custeio e dados financeiros" e "Modelagem BOM" |

> **Revisão 1 (2026-10-22):** tempo de preparo (decisão 39) e nomes dos tipos de insumo (decisão 41): "Matéria-prima" → **Insumo bruto** e "Sub-produção" → **Insumo semi-preparado** (`kind` `raw` · `semi_prepared`; categoria padrão "Semi-preparados"). A ficha ganha `prep_time_minutes` (inteiro de 0 a 5999, opcional), sem efeito no custo; caso 36.

> **Revisão 2 (2026-10-22), desvios aprovados em 2026-10-23:** (1) **Níveis acima pela cadeia mais longa:** `where_used` devolve a menor distância, mas um atalho (S0 usa S1 e S4) subestimaria os níveis acima de S4; a CTE devolve menor e maior distância (uma linha por par ficha × profundidade) e o repositório ganha `where_used_longest`, usada só por `check_depth`; teste extra em `test_recipe_tree.py`. (2) `DraftLine` (`item_id`, `gross_base`) é `dataclass` de `services/costing.py`; `RecipeRef` e `DraftLineRef`, de `services/tree.py`. (3) `services/costing.financials_of(recipe, ingredients)` monta o financeiro pelo tipo (ponto contado no caso 20). (4) Fixtures no `conftest.py`: `security_ctx`, `ctx` (admin A), `reference` (exemplos da §10), `item_ref`. (5) Migração `10a128b0c920`, validada (`upgrade` → `downgrade -1` → `upgrade`, `alembic check` limpo). Caso 32 roda em cerca de 1 s.

> **Revisão 3 (2026-12-30), [Tech-spec 31](./SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md):** a decisão 21 (insumo sem custo conta como zero) vale para a **soma**, não para a **avaliação**: prato com `missing_cost` devolve `null` em preço sugerido, lucro, margem, faixa, CMV % e saúde, no detalhe, na prévia e na lista. Custo médio R$ 0,00 gravado continua sendo custo conhecido.

---

## 1. Objetivo

Criar o modelo de dados da ficha técnica e as duas peças que as Tech-specs 03 e 04 usam: **(1) as regras da árvore** (referência circular com o caminho na mensagem; limite de 5 níveis de sub-receitas) e **(2) o motor de custeio na leitura** (decisão 2): custo de cada linha, dos insumos, custo teórico das sub-receitas e dados financeiros, calculados do custo médio dos insumos, sem gravar custo. Sem rota de ficha: a entrega é testada nos serviços. Completa as categorias de ficha com a contagem de fichas e a trava de exclusão (Tech-spec 01 §8).

## 2. Escopo

**Dentro:** tabelas `recipes`, `recipe_items`, `recipe_steps` e `recipe_code_counters` com a migração; leituras recursivas (descida da árvore e "onde é usado"); `costing.py` (contas puras) e `services/costing.py`; `services/tree.py`; categorias com `recipe_count` e `409 CATEGORY_IN_USE`; teste de volume do custeio.

**Fora:** rotas de cadastro, edição, status, prévia e onde é usado (Tech-spec 03); lista, filtros, cards e custo por insumo (Tech-spec 04).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `alembic/versions/<rev>_recipes_create_recipes_and_composition.py` | criar | §6.2; `down_revision` = revisão da Tech-spec 01 |
| `src/modules/recipes/constants.py` | alterar | Limites, faixas e markup padrão (§6.1) |
| `src/modules/recipes/database/model.py` | alterar | `RecipeType`, `Recipe`, `RecipeItem`, `RecipeStep`, `RecipeCodeCounter` (§6.2) |
| `src/modules/recipes/database/repository.py` | alterar | §6.3 |
| `src/modules/recipes/costing.py` | criar | Contas puras (§6.4) |
| `src/modules/recipes/services/costing.py` | criar | `compute_costs`, `cost_lines` (§6.5) |
| `src/modules/recipes/services/tree.py` | criar | `check_cycles`, `check_depth` (§6.6) |
| `src/modules/recipes/errors.py` | alterar | `category_in_use`, `category_inactive`, `circular_reference`, `max_depth_exceeded` (§6.7) |
| `src/modules/recipes/schemas/categories.py`, `services/categories.py` | alterar | `recipe_count` e trava da exclusão (§6.8) |
| `tests/modules/recipes/conftest.py` | alterar | `make_recipe` (§6.9) |
| `tests/modules/recipes/test_recipe_models.py` | criar | Casos 01 a 06 |
| `tests/modules/recipes/test_recipe_costing_math.py` | criar | Casos 07 a 14 |
| `tests/modules/recipes/test_recipe_costing.py` | criar | Casos 15 a 23 |
| `tests/modules/recipes/test_recipe_tree.py` | criar | Casos 24 a 31 |
| `tests/modules/recipes/test_recipe_costing_volume.py` | criar | Caso 32 |
| `tests/modules/recipes/test_recipe_categories.py` | alterar | Casos 33 a 35 |

`inventory/public.py` (Inventory 12) expõe `get_stock_items`, `to_base`, `factor_to_base`, `is_compatible`, `base_unit_of` e as enums de unidade; `round_half_up` não está no contrato, então o `recipes` tem o seu em `costing.py`. Nenhum teste do estoque muda. A exclusão de insumo usado numa ficha passa a ser barrada pelas FKs (`ITEM_IN_USE` da Inventory 12, sem código novo).

## 4. Contrato da API

Só muda a resposta das categorias de ficha (Tech-spec 01 §4): toda rota que devolve `RecipeCategoryOut` ganha `recipe_count` (fichas ativas e inativas da categoria); `DELETE /categories/{category_id}` com fichas → `409 CATEGORY_IN_USE` ("Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a.").

## 5. Schemas

`RecipeCategoryOut` ganha `recipe_count: int`. Os DTOs do custeio são `dataclass` internas (§6.4, §6.5); o formato da API sai deles nas Tech-specs 03 e 04.

## 6. Especificação técnica

### 6.1. `constants.py`

- Limites: `RECIPE_NAME_MAX_LENGTH = 120` (= nome do insumo: a sub-receita dá o nome a um insumo), `DESCRIPTION_MAX_LENGTH = 1000`, `SERVING_CONTAINER_MAX_LENGTH = 80`, `ITEMS_PER_RECIPE_MAX = 50`, `STEPS_PER_RECIPE_MAX = 50`, `STEP_TEXT_MAX_LENGTH = 2000`, `RECIPE_SEARCH_MAX_LENGTH = 120`.
- Código: `CODE_PREFIX = "REC-"`, `CODE_MIN_DIGITS = 3` (REC-001 … REC-999, REC-1000; decisão 14).
- Fixos nesta fase (decisão 4; a API devolve a faixa calculada, nunca os limites): `MAX_SUB_RECIPE_LEVELS = 5`; `DEFAULT_MARKUP = Decimal("2.80")`; `HEALTH_PROFITABLE_BELOW = 28.0` (CMV% < 28 lucrativo); `HEALTH_ALERT_ABOVE = 35.0` (CMV% > 35 alerta; 28..35 equilibrado); `MARGIN_CRITICAL_BELOW = 20.0` (margem% < 20 crítica); `MARGIN_TARGET_ABOVE = 40.0` (margem% > 40 meta; 20..40 regular).
- Casas: `MONEY_PLACES = 0.01`, `UNIT_COST_PLACES = 0.00000001` (por unidade base, como o estoque), `DISPLAY_COST_PLACES = 0.0001`, `PERCENT_PLACES = 0.1`, `QUANTITY_PLACES = 0.001`, `FACTOR_PLACES = 0.0001`.

### 6.2. Modelo e migração

`RecipeType(StrEnum)`: `final_dish`, `sub_recipe`. Constraints nomeadas: `uq_recipes_company_normalized_name`, `uq_recipe_items_recipe_item`, `fk_recipes_category_id_recipe_categories` (`RECIPE_CATEGORY_FK_CONSTRAINT`).

**`Recipe`** (`UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base`; `recipes`; nenhum custo é gravado, decisão 2):

| Coluna | Tipo | Notas |
|--------|------|-------|
| `code_number` | Integer, não nulo | Exibido como REC-001 |
| `recipe_type` | String(20), não nulo | `final_dish` · `sub_recipe` |
| `name`, `normalized_name` | String(120), não nulos | |
| `category_id` | FK `recipe_categories.id` `RESTRICT`, não nulo, índice | |
| `inventory_item_id` | FK `inventory_items.id` `RESTRICT`, único, anulável | Insumo da sub-receita (1:1); o estoque responde `409 ITEM_IN_USE` |
| `serving_container` | String(80), anulável | |
| `description` | Text, anulável | |
| `yield_quantity` | Numeric(14,3), não nulo | Como digitado |
| `yield_unit` | String(2), não nulo | `kg`, `g`, `l`, `ml`, `un` |
| `yield_base` | Numeric(20,4), não nulo | g, ml ou un |
| `portions` | Integer, não nulo | Porções ou doses |
| `prep_time_minutes` | Integer, anulável | Decisão 39; sem efeito no custo |
| `labor_cost` | Numeric(12,2), não nulo, default 0 | |
| `additional_costs`, `other_fees` | Numeric(12,2), anuláveis | Só prato final |
| `losses_cost` | Numeric(12,2), anulável | Só sub-receita |
| `markup` | Numeric(5,2), anulável | Só prato final |
| `menu_price` | Numeric(12,2), anulável | Só prato final |
| `is_active` | Boolean, não nulo, default true | |

Constraints de `recipes`: únicas `uq_recipes_company_normalized_name` e `uq_recipes_company_code_number` (`company_id`, `code_number`); checks `recipe_type_valid` (`final_dish`/`sub_recipe`), `name_not_blank`, `code_number_positive` (> 0), `yield_unit_valid`, `yield_positive` (`yield_quantity > 0 AND yield_base > 0`), `portions_positive`, `prep_time_valid` (nulo ou 0 a 5999), `labor_cost_not_negative`, `extra_costs_not_negative` (`additional_costs`, `other_fees` e `losses_cost` ≥ 0 quando presentes), `markup_positive` (nulo ou > 0), `menu_price_positive` (nulo ou > 0) e `type_fields_consistent` (cada tipo com os seus campos, decisões 3, 7 e 22): **prato final** = `inventory_item_id` e `losses_cost` nulos, `additional_costs`, `other_fees`, `markup` e `menu_price` não nulos; **sub-receita** = `inventory_item_id` e `losses_cost` não nulos, `serving_container`, `additional_costs`, `other_fees`, `markup` e `menu_price` nulos.

**`RecipeItem`** (`UUIDPrimaryKeyMixin, TenantMixin, Base`; `recipe_items`; linha de composição, sempre um insumo, decisão 3): `recipe_id` (FK `recipes.id` `CASCADE`, índice), `inventory_item_id` (FK `inventory_items.id` `RESTRICT`), `position` (Integer, ordem de tela, de 0), `input_unit` (String(2)), `gross_quantity` e `net_quantity` (Numeric(14,3), como digitado ou derivado), `correction_factor` (Numeric(8,4), bruto / líquido), `gross_base` (Numeric(20,4); base do custo e da baixa futura). Constraints: única `uq_recipe_items_recipe_item` (`recipe_id`, `inventory_item_id`); checks `input_unit_valid`, `quantities_positive`, `net_not_above_gross`, `correction_factor_min` (≥ 1), `gross_base_positive`; índice `ix_recipe_items_company_item` (`company_id`, `inventory_item_id`) para o "onde é usado".

**`RecipeStep`** (`UUIDPrimaryKeyMixin, TenantMixin, Base`; `recipe_steps`): `recipe_id` (FK `CASCADE`, índice), `position` (Passo 1 = 0), `text` (Text). Únicas `uq_recipe_steps_recipe_position`; check `text_not_blank`.

**`RecipeCodeCounter`** (`recipe_code_counters`): `company_id` (FK `companies.id` `RESTRICT`, PK), `last_number` (Integer). Upsert dentro da transação que cria (decisão 14).

- A migração cria as quatro tabelas com essas constraints (`autogenerate` conferido contra o model, skill `migration`); `downgrade` apaga na ordem inversa.
- Ninguém apaga ficha (decisão 6): o `CASCADE` de linhas e passos serve só à substituição da composição na edição (Tech-spec 03) e à limpeza dos testes.
- As FKs `RESTRICT` de `recipes.inventory_item_id` e `recipe_items.inventory_item_id` fazem o estoque responder `409 ITEM_IN_USE` (Inventory 12 §6.6).

### 6.3. `database/repository.py`

Toda função filtra por `company_id` e nenhuma faz `commit`.

- `lock_company_recipes(session, *, company_id)`: `pg_advisory_xact_lock(hashtextextended("recipes:{company_id}", 0))`; serializa toda escrita de fichas da empresa até o commit (Tech-spec 03 D2): duas edições não formam ciclo nem passam o limite de profundidade juntas.
- `next_code_number(session, *, company_id) -> int`: `INSERT … ON CONFLICT (company_id) DO UPDATE SET last_number = last_number + 1 RETURNING last_number`; nunca reaproveita número, mesmo se a transação falhar depois do upsert (lacuna aceita, decisão 14).
- `closure_down(session, *, company_id, recipe_ids) -> set[UUID]`: as fichas dadas e toda sub-receita que usam, em qualquer nível.
- `where_used(session, *, company_id, item_ids) -> dict[UUID, int]`: fichas que usam os insumos direta ou por sub-receitas, com a menor distância (1 = usa o insumo direto). Serve à busca de insumo, aos usos de uma sub-receita e à profundidade acima (e `where_used_longest`, Revisão 2).
- `load_recipes`, `load_lines` (por `position`), `recipes_by_item` (insumo → sua sub-receita), `count_recipes_by_category`.
- As duas leituras recursivas são CTE recursiva (decisão 9 do PDF), filtradas pela empresa e limitadas por `MAX_SUB_RECIPE_LEVELS` (a guarda de profundidade para até um ciclo gravado por erro). `closure_down` desce de `recipe_items` à ficha cujo `inventory_item_id` é o insumo da linha; `where_used` sobe das linhas com o insumo, passando só por fichas com `inventory_item_id` (sub-receitas), e devolve `min(depth)` por ficha. A forma (`text()` ou `select(...).cte(recursive=True)`) fica com quem implementa; o SQL resultante, não.

### 6.4. `costing.py` — contas puras

Sem banco, sem `Decimal` vindo de `float`; arredondamento sempre meio para cima (`round_half_up(value, places)`, local).

- `Health`: `profitable` (Lucrativo), `balanced` (Equilibrado), `alert` (Alerta CMV). `MarginBand`: `critical`, `regular`, `target`.
- **`FinalDishFinancials`** (dataclass `frozen`, `slots`): `ingredients_cost` (2 casas, soma das linhas arredondadas); `cost_per_portion` (insumos / porções); `labor_cost`; `additional_costs`; `other_fees`; `consolidated_cost` (insumos + mão de obra + adicionais + taxas); `consolidated_cost_per_portion`; `markup`; `suggested_price` (consolidado por porção × markup, decisão 17, sem regra de arredondamento, 19); `menu_price`; `profit` (preço do cardápio − consolidado por porção); `margin_percent` (lucro / preço × 100, 1 casa); `margin_band`; `cmv_percent` (custo por porção dos insumos / preço × 100, 1 casa, decisão 18); `health`.
- **`SubRecipeFinancials`**: `ingredients_cost`; `cost_per_portion` (insumos / porções ou doses); `ingredients_cost_per_unit` (insumos / rendimento, por unidade de controle, 4 casas, "R$ 10,36 / KG"); `labor_cost`; `losses_cost`; `consolidated_cost` (insumos + mão de obra + perdas, decisão 20); `cost_per_unit` (consolidado / rendimento, 4 casas, "Custo total por kg"); `cost_per_dose` (consolidado / doses); `unit_cost_base` (consolidado / `yield_base`, 8 casas: o que repassa, decisão 21).

| Função | Regra |
|--------|-------|
| `line_cost(gross_base, unit_cost_base)` | `round(gross_base × unit_cost_base, 2)`; `unit_cost_base` ausente → `0.00` |
| `final_dish_financials(ingredients, *, portions, labor, additional, fees, markup, menu_price)` | Fórmulas do `FinalDishFinancials`; valores por porção arredondados a 2 casas antes das contas seguintes (o que a tela mostra é o que a conta usa) |
| `sub_recipe_financials(ingredients, *, portions, yield_quantity, yield_base, labor, losses)` | Fórmulas do `SubRecipeFinancials`; `yield_quantity` na unidade de controle |
| `health_of(cmv_percent)` | `< 28.0` → `profitable`; `28.0` a `35.0` → `balanced`; `> 35.0` → `alert` (sobre o valor de 1 casa) |
| `margin_band_of(margin_percent)` | `< 20.0` → `critical`; `20.0` a `40.0` → `regular`; `> 40.0` → `target` |
| `format_code(number)` | `REC-` + número com no mínimo 3 dígitos |
| `correction_factor_of(gross, net)` | `round(gross / net, 4)` |
| `net_from_factor(gross, factor)` | `round(gross / factor, 3)` |

### 6.5. `services/costing.py` — custo de fichas e de linhas

- `LineCost`: `item_id`, `sub_recipe_id` (o insumo é semi-preparado com essa ficha, ou `None`), `cost` (2 casas), `missing_cost` (folha sem custo médio abaixo da linha contou zero, decisão 21).
- `RecipeCost`: `lines` (por posição), `ingredients_cost`, `missing_cost`, `financials` (`FinalDishFinancials` ou `SubRecipeFinancials`).
- `compute_costs(session, ctx, recipe_ids) -> dict[UUID, RecipeCost]`: custos na leitura (decisão 2), em número fixo de consultas, seja qual for o tamanho da árvore:
  1. `closure_down(recipe_ids)` → todas as fichas envolvidas.
  2. `load_recipes` e `load_lines` dessas fichas.
  3. `inventory_public.get_stock_items(ids de todos os insumos das linhas)` → custo médio por unidade base de cada folha.
  4. Em Python, com memória por ficha: custo da linha = `line_cost(gross_base, custo)`, onde o custo é o `unit_cost_base` da sub-receita ligada ao insumo (`recipes.inventory_item_id`), se houver, ou o custo médio do insumo; custo dos insumos = soma das linhas arredondadas; financeiro pelo tipo (§6.4).
  5. Ficha que reaparece na própria descida (ciclo gravado por erro) → `RuntimeError("recipe cycle")`; nunca deveria ocorrer com a trava da Tech-spec 03.
- `cost_lines(session, ctx, lines: Sequence[DraftLine]) -> list[LineCost]`: custo de linhas ainda não salvas (prévia e saldo inicial de sub-receita nova, Tech-spec 03); usa os passos 1 a 4 a partir das sub-receitas ligadas aos insumos das linhas, sem a ficha sendo editada. `DraftLine` = `(item_id, gross_base)`.
- Insumo que sumiu do estoque (não deveria: FK `RESTRICT`) → `RuntimeError`.

### 6.6. `services/tree.py` — ciclo e profundidade

- **Altura** de uma ficha = número de sub-receitas na cadeia mais longa abaixo dela (só insumo bruto → 0; Pizza → Molho → Base: altura 2). **Níveis acima** de uma sub-receita = maior distância do `where_used` do insumo dela entre as fichas que são sub-receitas (o prato final no topo não conta, decisão 15).
- `check_cycles(session, ctx, *, recipe: RecipeRef | None, lines: Sequence[DraftLineRef])`: para sub-receita sendo salva, recusa linha cujo insumo leva de volta à própria ficha, direta ou por outras sub-receitas. Ficha nova ou prato final não entra em ciclo (ninguém os usa): retorna de imediato. Para cada linha cujo insumo tem uma sub-receita `T`: se `T` é a ficha ou a ficha está em `closure_down(T)`, recusa com `circular_reference(path, index)`; o caminho vai da ficha editada até ela mesma, pelos nomes (`"Molho A → Base B → Molho A"`), por busca em profundidade no grafo carregado; primeira linha com ciclo, pela posição.
- `check_depth(session, ctx, *, recipe, recipe_type, lines)`: prato final: altura nova ≤ 5; sub-receita: níveis acima + 1 + altura nova ≤ 5. Altura nova = maior `1 + altura(T)` entre as sub-receitas `T` das linhas (alturas lidas do grafo salvo). Passou do limite → `max_depth_exceeded()`.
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

`make_recipe(db_session, company_a, admin_a, make_recipe_category, make_item)`: insere ficha e linhas direto no banco; sub-receita ganha insumo `semi_prepared` (`make_item`, `kind="semi_prepared"`) salvo se passado; `lines: [(item, gross_base)]` em g, FC 1. Padrões do **prato final**: rendimento 1 un, 1 porção, mão de obra/gastos/taxas 0, markup 2.80, preço 42.00. Da **sub-receita**: rendimento 2,5 kg (2500 g), 10 doses, mão de obra e perdas 0.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Linhas arredondadas a 2 casas antes de somar: a soma na tela fecha com o "Custo dos insumos" (1,48 + 4,20 + 0,90 + 1,15 = 7,73) |
| D2 | Selo e faixa da margem sobre o percentual de 1 casa (o selo concorda com "35,0%") |
| D3 | Contas em Python sobre o fecho carregado, não numa CTE que soma custos: o custo médio só chega pelo `public.py` (decisão 5); cada ficha é calculada uma vez, em número fixo de consultas |
| D4 | Rendimento guardado como digitado e na base (a sub-receita repassa custo por unidade base, decisão 21) |
| D5 | Contador em tabela própria com `upsert`: sequência por empresa sem `MAX()+1` (corrida) |
| D6 | Sem `created_by` nas linhas e passos (substituídos inteiros na edição; a ficha guarda o autor, decisão 33) |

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
