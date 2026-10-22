# Tech-spec — Histórico de alterações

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
