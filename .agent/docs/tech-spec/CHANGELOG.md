# Tech-spec — Histórico de alterações

## 2026-10-22 — Tech-spec 02 Ficha, composição, regras da árvore e custeio na leitura
**Módulos afetados:** recipes (backend), alembic
### Adicionado
- Tabelas `recipes`, `recipe_items`, `recipe_steps` e `recipe_code_counters` (migração `10a128b0c920`), com os `CHECK` de cada tipo de ficha (`ck_recipes_type_fields_consistent`), tempo de preparo (`prep_time_minutes`, 0 a 5999) e FKs `RESTRICT` para `inventory_items` (o estoque responde `409 ITEM_IN_USE`).
- Repositório: `lock_company_recipes` (advisory lock por empresa), `next_code_number` (upsert do contador), `closure_down` e `where_used` (CTEs recursivas limitadas a 5 níveis), `where_used_longest`, `load_recipes`, `load_lines`, `recipes_by_item`, `count_recipes_by_category`.
- `costing.py` (contas puras: financeiro do Prato Final e da Sub-receita, selo de saúde, faixa da margem, código `REC-001`, FC e líquida) e `services/costing.py` (`compute_costs` e `cost_lines`, custo calculado na leitura em número fixo de consultas, sem gravar custo).
- `services/tree.py`: `check_cycles` (caminho na mensagem, "Referência circular: Base de Tomate → Molho Pomodoro → Base de Tomate.") e `check_depth` (limite de 5 níveis de sub-receitas).
- Erros `CATEGORY_IN_USE`, `CATEGORY_INACTIVE`, `CIRCULAR_REFERENCE` e `MAX_DEPTH_EXCEEDED`.
### Alterado
- `RecipeCategoryOut` com `recipe_count`; `DELETE /categories/{id}` de categoria com fichas responde `409 CATEGORY_IN_USE`.
### Decisões
- Níveis acima de uma sub-receita pela cadeia mais longa, não pela menor distância do `where_used` (revisão 2 da spec): um atalho na árvore não deixa passar um sexto nível.
### Testes
- Casos 01 a 36 em `test_recipe_models.py`, `test_recipe_costing_math.py`, `test_recipe_costing.py`, `test_recipe_tree.py`, `test_recipe_costing_volume.py` e `test_recipe_categories.py`, mais o teste da cadeia mais longa.
- Suíte do backend (`TEST_DB=local`): 1022 testes verdes.
### Verificado
- Migração no banco local: `upgrade` → `downgrade -1` → `upgrade`; `alembic check` sem diferença.

## 2026-10-22 — Tech-spec 01 Módulo `recipes` e categorias de ficha
**Módulos afetados:** recipes (backend, módulo novo), main.py, alembic
### Adicionado
- Módulo `src/modules/recipes/` (`public.py` vazio, `constants.py`, `errors.py`, `database/`, `schemas/`, `services/`, `routers/`), que importa o `auth` e o `inventory` só pelos `public.py`.
- Tabela `recipe_categories` (migração `16af38b96385`), com `uq_recipe_categories_company_normalized_name` e `ck_recipe_categories_name_not_blank`.
- Rotas `/api/v1/recipes/categories`: lista paginada (busca e status), `options`, cadastro, sugeridas (Entradas, Pratos Principais, Massas, Sobremesas, Bebidas, "Bases, Molhos & Caldos"), renomear, ativar/inativar e excluir. Leitura para todos os papéis; escrita só para o admin. Mesmos códigos de erro das categorias de insumo; sem auditoria (decisão 33).
- `/api/v1/recipes` em `NO_STORE_PREFIXES` (`Cache-Control: no-store`).
### Testes
- Casos 01 a 24 em `tests/modules/recipes/test_recipe_categories.py` e `test_recipe_category_models.py`; `tests/modules/recipes/conftest.py` reaproveita as fixtures do estoque.
- Suíte do backend (`TEST_DB=local`): 972 testes verdes.
### Verificado
- Migração no banco local: `upgrade` → `downgrade -1` → `upgrade`; `alembic check` sem diferença.
