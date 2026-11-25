# Stock-Count — Histórico de alterações

## 2026-11-25 — Stock-Count 02 Grupos
**Módulos afetados:** stock-count (backend)
### Adicionado
- `/api/v1/stock-count/groups`: `GET` (lista paginada com busca por nome, descrição ou insumo, filtro de categoria pelos insumos ativos, `status` padrão `all` com ativos primeiro, rotinas ligadas até 3 e `routine_count`, `last_changed_by_name`), `GET /options` (ativos, até 200), `GET /{id}` (insumos na ordem com SKU, categoria, tipo, unidade e situação; `active_item_count`; rotinas completas), `POST`, `PATCH /{id}` (troca o conjunto na ordem recebida) e `PATCH /{id}/status` (idempotente). Leitura para admin e estoquista; escrita só do admin.
- Erros `GROUP_NOT_FOUND`, `GROUP_NAME_TAKEN`, `GROUP_LIMIT_REACHED`, `GROUP_ITEM_DUPLICATED`, `GROUP_ITEM_NOT_FOUND` e `GROUP_ITEM_INACTIVE` (insumo inativo, novo ou já ligado, bloqueia salvar a lista).
### Decisões
- Revisão 2 da spec: os casos 25 e 26 sem código de grupo; `null` em `name` e `item_ids` é `422`; insumo apagado durante a gravação vira `GROUP_ITEM_NOT_FOUND`.

## 2026-11-25 — Stock-Count 01 Fundação do módulo
**Módulos afetados:** stock-count (backend)
### Adicionado
- Módulo `backend/src/modules/stock_count/` sem rotas: constantes (fuso `America/Sao_Paulo`, limites, `format_code` do `CT-NNNN`), `member_dependency` (admin e estoquista), ajudante de erros, `public.py` vazio, pastas `routers/`, `schemas/` e `services/` e README de código.
- Doze tabelas (`stock_count_groups`, `_group_items`, `_routines`, `_routine_groups`, `_executions`, `_execution_groups`, `_items`, `_execution_group_items`, `_rounds`, `_measurements`, `_events`, `_counters`) com os `CHECK`s e os índices únicos parciais (rotina e data, uma aberta por rotina, uma correção ativa, uma rodada viva por item). Migração `5a09cf00f85f`, cujo `downgrade` recusa apagar histórico de contagem.
- Contador `CT` por empresa (`next_code_number`, upsert com `RETURNING`).
- `/api/v1/stock-count` em `NO_STORE_PREFIXES`; models registrados no `alembic/env.py`.
### Decisões
- Revisão 2 da spec: `CHECK`s de posição e índices nas chaves estrangeiras além da lista; `created_at` nas medições; sem `uq_stock_count_routines_company_code` (o código da rotina saiu na Revisão 1). O `downgrade -1` da migração ficou sem validar nesta sessão (comando bloqueado pela permissão do ambiente).
