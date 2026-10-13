# Transactions — Histórico de alterações

## 2026-10-13 — Transactions 03 Histórico de movimentações e cards
**Módulos afetados:** inventory (backend: router, schemas, serviço, repositório)
### Adicionado
- `GET /api/v1/inventory/movements` (admin e estoquista): paginado, mais recente primeiro (`entry_number`), filtros `movement_type` (os seis tipos), `category_id`, `item_id`, `created_from` (inclusive) e `created_to` (exclusivo) com fuso, e `search` por `OR` no nome do insumo (sem acento), SKU, `actor_name` e prefixo do código (4 a 8 hexadecimais, com ou sem `MV-`).
- `GET /api/v1/inventory/movements/summary` (admin e estoquista): `purchases_value`, `production_use_value`, `waste_value` líquidos de estorno (o estorno conta na data dele, no tipo do original) e `reversals_count` sem os estornos da troca de unidade base; ajustes fora.
- `repository.list_ledger`, `repository.summary_totals`, `CODE_TERM`; schemas `MovementPeriod`, `ListMovementsQuery`, `MovementsSummaryQuery`, `MovementsSummaryOut`.
### Testes
- `test_movements_list.py` (casos 01 a 16 e o número fixo de consultas por página) e `test_movements_summary.py` (casos 17 a 23). Suíte do backend (`TEST_DB=local`): 828 testes verdes.
### Limitações registradas
- Busca no `actor_name` sem tirar acento (D6) e sem índice (D7; melhoria futura: `pg_trgm`).

## 2026-10-13 — Transactions 02 Lançar movimentação (`POST /movements`)
**Módulos afetados:** inventory (backend: router, schemas, serviço, repositório, erros, unidades), `main.py`
### Adicionado
- `POST /api/v1/inventory/movements` (admin e estoquista): Entrada (`purchase`, custo por valor total ou preço), Saída (`production_use`), Perda (`waste`) e Ajuste (`stock_adjustment`, `increase` com preço ou `decrease`), com o insumo travado até o `commit`. Baixas gravam o custo médio do momento e não mudam a média; Entrada e Ajuste para acrescentar atualizam a média.
- `schemas/movements.py` (requests discriminados por `movement_type`, quantidade inteira em g e ml, `MovementOut`), `services/movements.py` (`create_movement`, `build_movement_outs` em lote, `get_movement_out`, `movement_code`), `routers/movements.py`.
- Erro `409 INSUFFICIENT_STOCK` com `field: "quantity"` e o saldo disponível na mensagem ("Saldo insuficiente. Disponível: 45,5 kg."); `units.format_quantity` e `units.unit_label`.
- Constantes `MOVEMENT_REASON_MIN_LENGTH`, `MOVEMENT_REASON_TYPED_MAX_LENGTH`, `MOVEMENT_CODE_LENGTH`, `REVERSIBLE_TYPES`.
### Decisões
- O corpo é validado numa dependência do router com `TypeAdapter`, que tira a tag do tipo do caminho do erro (`unit_price`, não `stock_adjustment.unit_price`), como pedem os casos e o mapa de campos da tela (revisão 2 da spec).
### Testes
- `test_movements_create.py` (casos 01 a 24) e `test_movements_concurrency.py` (caso 25, sessões reais e pausa de 0,2 s depois da leitura do saldo). Provado uma vez que o caso 25 falha sem a trava (`[201, 201]`). Suíte do backend (`TEST_DB=local`): 797 testes verdes.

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
