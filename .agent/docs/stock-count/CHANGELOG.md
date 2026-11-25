# Stock-Count — Histórico de alterações

## 2026-11-25 — Stock-Count 01 Fundação do módulo
**Módulos afetados:** stock-count (backend)
### Adicionado
- Módulo `backend/src/modules/stock_count/` sem rotas: constantes (fuso `America/Sao_Paulo`, limites, `format_code` do `CT-NNNN`), `member_dependency` (admin e estoquista), ajudante de erros, `public.py` vazio, pastas `routers/`, `schemas/` e `services/` e README de código.
- Doze tabelas (`stock_count_groups`, `_group_items`, `_routines`, `_routine_groups`, `_executions`, `_execution_groups`, `_items`, `_execution_group_items`, `_rounds`, `_measurements`, `_events`, `_counters`) com os `CHECK`s e os índices únicos parciais (rotina e data, uma aberta por rotina, uma correção ativa, uma rodada viva por item). Migração `5a09cf00f85f`, cujo `downgrade` recusa apagar histórico de contagem.
- Contador `CT` por empresa (`next_code_number`, upsert com `RETURNING`).
- `/api/v1/stock-count` em `NO_STORE_PREFIXES`; models registrados no `alembic/env.py`.
### Decisões
- Revisão 2 da spec: `CHECK`s de posição e índices nas chaves estrangeiras além da lista; `created_at` nas medições; sem `uq_stock_count_routines_company_code` (o código da rotina saiu na Revisão 1). O `downgrade -1` da migração ficou sem validar nesta sessão (comando bloqueado pela permissão do ambiente).
