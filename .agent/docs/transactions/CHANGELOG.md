# Transactions — Histórico de alterações

## 2026-10-13 — Transactions 01 Livro-razão: colunas novas, saldo corrente e índices
**Módulos afetados:** inventory (backend: model, repositório, serviço de insumos)
### Adicionado
- Migração `04a352bde6ae`: `reason` (500), `notes` (1.000), `actor_name` (150) e `balance_after` em `stock_movements`; preenchimento das linhas existentes com só o gatilho `stock_movements_no_update` desligado na transação, conferência soma = último `balance_after` por insumo (aborta se divergir), `CHECK balance_after >= 0`, índice único parcial `uq_stock_movements_reversal_of_id` e índice `ix_stock_movements_company_created`.
- `services/ledger.py`: `append` é o único ponto de gravação no livro-razão (empresa, autor, nome da época e `balance_after`).
- `repository.latest_line` e `LedgerLine`; constantes `MOVEMENT_REASON_MAX_LENGTH`, `MOVEMENT_NOTES_MAX_LENGTH`, `ACTOR_NAME_MAX_LENGTH`.
### Alterado
- `get_stock_snapshots` e `list_items` leem saldo e custo médio da última linha por `LATERAL` sobre `(item_id, entry_number)`, sem somar o livro da empresa.
- Saldo inicial (cadastro e troca de unidade base) e o estorno da troca gravam por `ledger.append`; o custo médio do saldo inicial usa o saldo anterior real.
- Fixture `add_movement` calcula `balance_after` e preenche `actor_name`.
### Testes
- `test_ledger.py` (casos 01 a 08) e `test_ledger_guards.py` (caso 09: nenhum `DISABLE TRIGGER` em `backend/src/`). Suíte do backend (`TEST_DB=local`): 764 testes verdes, sem mudar resultados esperados do `inventory`.
### Verificado
- Teste descartável antes da spec (§6.1), no banco do compose, numa transação desfeita: com linhas de duas empresas, o `BACKFILL` passa com o gatilho de `UPDATE` desligado, a soma corrida fica certa por insumo e, depois do `ENABLE`, um `UPDATE` falha com "append-only table".
- Migração no banco do compose com três linhas em dois insumos: `upgrade` preencheu `balance_after` (45.500; 10.000 e 12.000) e `actor_name`; `UPDATE` recusado depois; `downgrade -1` e `upgrade` limpos; `alembic check` sem diferença.
