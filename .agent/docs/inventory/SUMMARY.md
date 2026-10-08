# Inventory — Resumo da implementação

_Última atualização: 2026-10-07 (Inventory 01)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Módulo `src/modules/inventory/` (`router.py`, `schema.py`, `errors.py`, `constants.py`, `normalization.py`, `services/`, `database/`), router em `/api/v1/inventory` com `Cache-Control: no-store` | Inventory 01 |
| Backend | Tabelas `inventory_categories` (nome único por empresa pelo `normalized_name`) e `inventory_audit_logs` (somente-inserção: trigger `inventory_block_mutation()` barra `UPDATE`, `DELETE` e `TRUNCATE`) | Inventory 01 |
| Backend | Categorias: `GET /categories` (busca sem acento, `status`, paginação, ativas primeiro), `GET /categories/options` (ativas, sem paginação), `POST /categories`, `POST /categories/suggested` (as 6 do plano, idempotente), `PATCH /categories/{id}`, `PATCH /categories/{id}/status`, `DELETE /categories/{id}`; escrita só admin | Inventory 01 |
| Backend | Auditoria de toda escrita efetiva de categoria (`create`, `update`, `deactivate`, `reactivate`, `delete`) com de/para, `actor_name`, `entity_name` e `item_id` | Inventory 01 |

## Arquivos principais
- `backend/src/modules/inventory/services/categories.py` — casos de uso das categorias
- `backend/src/modules/inventory/services/audit.py` — `diff` e `record` (o registro entra na transação da alteração)
- `backend/src/modules/inventory/database/model.py` — `InventoryCategory`, `InventoryAuditLog`, enums `AuditEntityType` e `AuditAction`
- `backend/src/modules/inventory/database/repository.py` — consultas, todas filtradas por `company_id`; `escape_like`
- `backend/src/modules/inventory/normalization.py` — `clean_name` (nome exibido) e `normalize_name` (chave de unicidade e busca)
- `backend/alembic/versions/1a52fb0fd55f_inventory_create_categories_and_audit_logs.py` — tabelas, função e triggers
- `backend/tests/modules/inventory/conftest.py` — empresas A e B, admin/estoquista/cozinheiro, `headers_of`, `make_category`, `audit_rows`

## Como usar / integrar
- Nenhum outro módulo importa o `inventory` (não há `public.py`). Ele importa do `auth` só `CurrentContext`, `AdminContext` e `SecurityContext`.
- Escrita auditada: chame `audit.record(...)` antes do `commit` do caso de uso, com `item_id` (insumo dono ou `None`) e `entity_name` (nome no momento da ação).
- Duplicidade de nome: checagem prévia para a mensagem certa e captura da constraint (`uq_inventory_categories_company_normalized_name`) num savepoint para a corrida.
- Testes que esperam erro do banco usam `async with db_session.begin_nested():`. O trigger levanta `ProgrammingError` (SQLSTATE `P0001`).

## Pendências conhecidas
- `CATEGORY_IN_USE` e `item_count` na categoria: Inventory 02.
- Leitura do histórico: Inventory 04.
- Decimais como string na regra `api-contract`: Inventory 02.
