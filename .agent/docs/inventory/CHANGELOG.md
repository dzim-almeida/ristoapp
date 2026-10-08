# Inventory — Histórico de alterações

## 2026-10-08 — Inventory 07 Tela de cadastro de insumo
**Módulos afetados:** inventory (frontend)
### Adicionado
- `AddItemView` em `/estoque/insumos/novo` (rota `estoque-insumo-novo`, admin e estoquista); componentes `ItemDetailsSection`, `CategoryField`, `SimilarItemsNotice`, `ItemStockSection`, `ItemPackagesSection`, `PackageRow`; composables `useItemForm`, `useSimilarItems`, `useCreateItem`; schemas do formulário e do insumo; `createItem` e `findSimilarItems` no `service.ts`; story `Inventory/AddItemView` (vazia, com erros, preenchida, diálogo).
- Botão "Novo Insumo" no cabeçalho e no estado vazio da Visão Geral, e o aviso "{nome} foi cadastrado." na volta.
- 45 testes (45 casos).
### Verificado
- Axe sem violações nos quatro estados da story (no estado com o diálogo, só o diálogo: o resto fica atrás do modal).
- Ponta a ponta com a API local como estoquista: nome idêntico bloqueia o salvar, "Lata" de 1,2 kg mostra "= 1.200 g", 10 latas por R$ 129,00 viram 12 kg a R$ 10,75/kg, diálogo e aviso na lista.
### Decisões
- `useItemForm.ts` como arquivo novo, select do estoque inicial com valores codificados, `showValuation` para a Inventory 08 e rótulo "Remover embalagem {número}" (Revisão 1 da spec).

## 2026-10-08 — Inventory 06 Tela de categorias
**Módulos afetados:** inventory (frontend)
### Adicionado
- `CategoriesView`, `CategoriesTable`, `CategoryFilters`, `CategoryActionsMenu`, `CategoryFormDialog`; composables `useCategories`, `useCategoryFilters`, `useSaveCategory`, `useSuggestedCategories`, `useCategoryActions`; seis funções de categoria no `service.ts`; story `Inventory/CategoriesView`.
- Rota filha `estoque-categorias` (`roles: ['admin']`) e o botão "Categorias" na Visão Geral.
- 37 testes (34 casos).
### Verificado
- Axe sem violações (cheia, vazia, diálogo aberto).
- Ponta a ponta com a API local: sugeridas numa empresa nova, nome repetido no campo, exclusão sem insumos (aviso e foco), com insumos (explicação com "Inativar categoria"), estoquista sem botão e com acesso negado, empresa B sem ver nada da A.

## 2026-10-08 — Inventory 05 Tela da Visão Geral do Estoque
**Módulos afetados:** inventory (frontend)
### Adicionado
- `features/inventory/`: schemas, tipos, constantes, utilitários, `service.ts`, cinco composables, cinco componentes, `InventoryView` e a story `Inventory/InventoryView` (admin e cozinheiro).
- 48 testes (44 casos): schemas, utilitários, rota, filtros, ações, componentes e tela.
### Alterado
- `route.ts`: `estoque` vira rota-mãe com `redirect` para `estoque-visao-geral`; a `InventoryView` provisória sai.
### Verificado
- Axe sem violações na story (também com o menu e a confirmação abertos); tabela sem rolagem a 960 px.
- Ponta a ponta com a API local (frontend no compose): admin (cards, filtro pelo card, inativar e reativar), estoquista (valores e ações) e cozinheiro (sem R$ e sem ações).
### Decisões
- Cards por *container query* e ajustes de largura da tabela; aviso com tom de erro na reativação (Revisão 1 da spec).

## 2026-10-08 — Inventory 04 Ciclo de vida do insumo, embalagens e histórico
**Módulos afetados:** inventory
### Adicionado
- Rotas de edição, regra de valoração (admin), status, troca de unidade base, exclusão e histórico do insumo; `routers/packages.py` com as quatro rotas de embalagem.
- `services/packages.py`, `services/history.py`, `schemas/packages.py`, `schemas/history.py`; `is_newly_created` no `ItemOut`.
- 82 testes (casos 01 a 62): `test_items_update.py`, `test_items_base_unit.py`, `test_items_delete.py`, `test_packages.py`, `test_items_history.py`, `test_items_concurrency.py`; fixtures `created_item`, `committed_company` e `purge_company`.
### Corrigido
- `null` explícito em `sku` e `description` respondia `500` (Inventory 02): restrições só no ramo `str` da união.
### Decisões
- `PackageOut` fica em `schemas/items.py` para evitar import circular (aprovado pelo usuário); demais ajustes na Revisão 1 da spec.
- Prova do caso 63: sem o `FOR UPDATE`, os três testes de concorrência falham; com ele, 5 rodadas estáveis.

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
