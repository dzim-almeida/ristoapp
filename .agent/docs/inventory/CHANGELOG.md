# Inventory — Histórico de alterações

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
