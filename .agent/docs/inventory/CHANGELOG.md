# Inventory — Histórico de alterações

## 2026-10-07 — Inventory 03 Lista de insumos e resumo
**Módulos afetados:** inventory
### Adicionado
- `GET /items` (busca, filtros, nível e ordem por gravidade no SQL, paginação) e `GET /items/summary`.
- `ListItemsQuery`, `ItemListOut`, `ItemsSummaryOut`, `STOCK_LEVEL_SEVERITY` e `BELOW_MINIMUM_LEVELS`.
- 37 testes (28 casos): `test_items_list.py` e `test_items_summary.py`; fixtures `add_balance` e `level_scenario`.
### Decisões
- Valor do resumo com ativos e inativos com saldo; contagens só com ativos (D4 da spec, escolha do usuário no planejamento).

## 2026-10-07 — Inventory 02 Insumos, embalagens e livro-razão
**Módulos afetados:** inventory, core (`DecimalText`, `main.py`), regras (`api-contract`)
### Adicionado
- Migração `405ad29d39af`: extensão `pg_trgm`, `inventory_items`, `inventory_item_packages`, `stock_movements`, função `stock_movements_guard_delete()` e três triggers do livro-razão.
- `POST /items`, `GET /items/{item_id}` e `GET /items/similar`; `InventoryWriterContext`; `units.py` e `valuation.py`.
- `DecimalText` e `parse_decimal_text` em `core/validators`.
- 101 testes novos (65 casos): `test_decimal.py`, `test_units.py`, `test_valuation.py`, `test_item_models.py`, `test_items_create.py`, `test_items_read.py` e casos 63–65 em `test_categories.py`.
### Alterado
- `schema.py` → `schemas/categories.py` e `router.py` → `routers/categories.py` (`git mv`); `main.py` registra os dois routers.
- Categorias: `item_count` em toda resposta e `409 CATEGORY_IN_USE` na exclusão com insumos (também na corrida, pela FK).
- `api-contract.md`: decimais como string na §3, lista com limite fixo na §4.7, §9 sem pendências.
### Decisões
- Caso 55 com "Muzzarela" em vez de "Mussarela Búfala": os limites calibrados ficam (Revisão 2, aprovada pelo usuário).
- Embalagens por nome na resposta (Caixa antes de Lata no caso 28); erros entre campos com o `field` certo; 422 de negócio via `AppError` (Revisão 2).

## 2026-10-07 — Inventory 01 Estrutura do módulo, categorias e log de auditoria
**Módulos afetados:** inventory, core (`main.py`: router e `no-store`), regras (`api-contract`)
### Adicionado
- Módulo `backend/src/modules/inventory/` com as sete rotas de categorias, normalização de nomes e log de auditoria.
- Migração `1a52fb0fd55f`: `inventory_categories`, `inventory_audit_logs`, função `inventory_block_mutation()` e triggers de somente-inserção.
- 60 testes (49 casos da spec): `test_normalization.py`, `test_category_models.py`, `test_categories.py`.
### Alterado
- `api-contract.md` §4: itens 6 (ordenação `sort`) e 7 (lista sem paginação em `/options`); §9 fica só com os decimais.
- `main.py`: `/api/v1/inventory` em `NO_STORE_PREFIXES`.
### Decisões
- `test_models.py` virou `test_category_models.py`: o nome colidia com `tests/modules/auth/test_models.py` no pytest (Revisão 3, aprovada pelo usuário).
- `repository.list_categories` recebe `is_active` em vez do enum `status` do schema (Revisão 3).
