# Inventory — Resumo da implementação

_Última atualização: 2026-10-07 (Inventory 03)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Módulo `src/modules/inventory/` (`routers/`, `schemas/`, `services/`, `database/`, `errors.py`, `constants.py`, `normalization.py`, `units.py`, `valuation.py`, `dependencies.py`), rotas em `/api/v1/inventory` com `Cache-Control: no-store` | 01, 02 |
| Backend | `inventory_categories` e `inventory_audit_logs` (somente-inserção: `inventory_block_mutation()` barra `UPDATE`, `DELETE` e `TRUNCATE`) | 01 |
| Backend | Categorias: lista (busca sem acento, `status`, ativas primeiro), `/options`, cadastro, sugeridas (idempotente), renomear, status, excluir; escrita só admin; `item_count` e `409 CATEGORY_IN_USE` | 01, 02 |
| Backend | `inventory_items` (nome e SKU únicos por empresa, unidade base + exibição, mínimo/máximo na base), `inventory_item_packages` (fator na base) e `stock_movements` (livro-razão: `entry_number` identity, `UPDATE`/`TRUNCATE` barrados, `DELETE` só pelo cascade do insumo) | 02 |
| Backend | `POST /items` (admin e estoquista): insumo, embalagens, saldo inicial e auditoria numa transação; quantidades em kg/g/L/ml/un ou embalagem; custo por valor total ou preço unitário | 02 |
| Backend | `GET /items/{item_id}` (todos): saldo, faixa, custo atual e valor do estoque na unidade de exibição; `null` em R$ para o cozinheiro; embalagens com `in_use` | 02 |
| Backend | `GET /items/similar`: até 5 nomes parecidos por `pg_trgm` (`similarity ≥ 0,4` ou `word_similarity ≥ 0,8`), idêntico primeiro, inativos incluídos | 02 |
| Backend | `GET /items` (todos): lista paginada com saldo, mínimo, nível, custo e valor; busca por nome (sem acento) e SKU; filtros `category_id`, `status` (`active` padrão, `inactive`, `all`) e `stock_level` (com `below_minimum`); `sort=name` ou `sort=stock_level` (gravidade, depois saldo ÷ mínimo); filtro e ordem de nível no SQL | 03 |
| Backend | `GET /items/summary` (todos): `total_stock_value` (ativos e inativos com saldo; `null` para o cozinheiro), `active_items`, `below_minimum` (ativos), `active_categories` | 03 |
| Core | `DecimalText` (`core/validators`): decimais como string em ponto fixo, número JSON recusado | 02 |

## Arquivos principais
- `backend/src/modules/inventory/services/items.py` — `create_item`, `get_item_out`, `build_item_out`, `find_similar`, `list_items`, `get_summary`, `can_view_costs`, helpers de auditoria de insumo e embalagem
- `backend/src/modules/inventory/services/categories.py` — casos de uso das categorias
- `backend/src/modules/inventory/services/audit.py` — `diff` e `record`
- `backend/src/modules/inventory/units.py` — `base_unit_of`, `is_compatible`, `factor_to_base`, `to_base` (4 casas), `to_display` (3 casas)
- `backend/src/modules/inventory/valuation.py` — `entry_total`, `unit_cost` (8 casas), `moving_average_after`, `current_cost`, `stock_value`, `stock_level`
- `backend/src/modules/inventory/database/repository.py` — consultas por `company_id`; `get_stock_snapshots` em lote, `list_items` (nível em SQL), `list_item_states`, `count_active_categories`, `packages_in_use`, `find_similar_items`, `count_items_by_category`
- `backend/src/modules/inventory/schemas/items.py` — `CreateItemRequest`, `ItemOut`, enums `Unit`, `BaseUnit`, `ValuationMethod`, `StockLevel`
- `backend/alembic/versions/1a52fb0fd55f_...` (categorias e auditoria) e `405ad29d39af_...` (`pg_trgm`, insumos, embalagens, livro-razão)
- `backend/tests/modules/inventory/conftest.py` — empresas A e B, papéis, `headers_of`, `make_category`, `make_item`, `make_package`, `add_movement`, `add_balance`, `level_scenario`, `item_payload`, `audit_rows`

## Como usar / integrar
- Nenhum outro módulo importa o `inventory`. Ele usa do `auth` só `CurrentContext`, `AdminContext`, `SecurityContext`, `CompanyRole` e `require_roles`.
- Escrita de insumo e embalagem: `InventoryWriterContext` (`dependencies.py`).
- Saldo e custo vêm de `repository.get_stock_snapshots` (lote); a resposta se monta com `build_item_out(..., show_costs=can_view_costs(ctx))`.
- Toda escrita auditada chama `audit.record` antes do `commit`, com `item_id` e `entity_name`. Valores do `changes` em string (decimais e UUIDs).
- Ordem do livro-razão: `entry_number`, nunca `created_at` (empata na mesma transação).
- O nível tem duas implementações que precisam concordar: `valuation.stock_level` (Python) e a `severity` do `repository.list_items` (SQL). Mudou uma, mude a outra; o caso 22 de `test_items_list.py` acusa a diferença.
- Testes que esperam erro do banco usam `begin_nested()`. Os triggers levantam `ProgrammingError`.

## Pendências conhecidas
- Edição, regra, status, troca de unidade, exclusão, embalagens e histórico: Inventory 04.
- Sem índice GIN para a similaridade (volume por empresa pequeno, Inventory 02 §6.7.4) e sem saldo consolidado por trigger (o `SUM` basta no volume de um restaurante, Inventory 03 §2).
