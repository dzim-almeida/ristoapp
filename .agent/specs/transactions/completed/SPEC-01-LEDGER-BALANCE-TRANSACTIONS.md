# Transactions 01 — Livro-razão: colunas novas, saldo corrente e índices

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 09 |
| Bloqueia     | Transactions 02 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 5, 6, 7, 7.1 e 29; [documento do módulo](../../../docs/transactions/README.md) §6 e §7; [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 3 e 20 |

> **Revisão 1 (2026-10-13):** sai o índice de busca por código `ix_stock_movements_company_code` (o Postgres nunca o leria no `OR` da busca da Transactions 03; acordo, decisão 29 revisada). D4 reescrita; D6 nova.
> **Revisão 2 (2026-10-13):** o `downgrade` apaga o `CHECK` por `op.f("ck_stock_movements_balance_after_not_negative")` (nome completo sem `op.f` duplica o prefixo); `get_stock_snapshots` e `list_items` usam o mesmo helper `_latest_of_each_item` (o `LATERAL` da §6.5); o caso 06 monta o `level_scenario` mais 23 insumos com três linhas cada.

---

## 1. Objetivo

Preparar o livro-razão (`stock_movements`) para o motor de movimentações, sem rotas: colunas `reason`, `notes`, `actor_name` e `balance_after`; saldo atual lido do `balance_after` da última linha (decisão 7); índices do estorno único e do histórico por período; preenchimento das linhas existentes na própria migração (decisão 7.1); ponto único de gravação (`ledger.append`).

## 2. Escopo

**Dentro:** migração, model e `ledger.append`; escritas existentes (saldo inicial no cadastro, troca de unidade base e seu estorno) passam por `ledger.append`; `get_stock_snapshots`, `list_items` e `get_summary` leem o saldo da última linha; teste de consistência e teste que proíbe `DISABLE TRIGGER` no código da aplicação.

**Fora:** `POST /movements` (Transactions 02), leitura do histórico (03), estorno (04).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev>_transactions_extend_stock_movements.py` | criar | §6.1; `down_revision` = revisão da Inventory 09 |
| `backend/src/modules/inventory/database/model.py` | alterar | Colunas e índices novos em `StockMovement` (§6.2) |
| `backend/src/modules/inventory/constants.py` | alterar | `MOVEMENT_REASON_MAX_LENGTH = 500`, `MOVEMENT_NOTES_MAX_LENGTH = 1000`, `ACTOR_NAME_MAX_LENGTH = 150` |
| `backend/src/modules/inventory/services/ledger.py` | criar | `append` (§6.3) |
| `backend/src/modules/inventory/services/items.py` | alterar | `add_initial_balance` e `change_base_unit` gravam por `ledger.append` (§6.4) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `latest_line`, `get_stock_snapshots` e `list_items` pelo `balance_after` (§6.5) |
| `backend/tests/modules/inventory/conftest.py` | alterar | `add_movement` preenche `balance_after` e `actor_name` (§6.6) |
| `backend/tests/modules/inventory/test_ledger.py` | criar | Casos 01 a 08 |
| `backend/tests/modules/inventory/test_ledger_guards.py` | criar | Caso 09 |

Conferido: as gravações em `stock_movements` estão só em `services/items.py`; `created_by` é `NOT NULL` com FK `RESTRICT` (`AuditMixin`), então toda linha tem usuário para o `actor_name`. Testes que usam `add_movement`/`add_balance` passam a depender do `balance_after` calculado pelo fixture; nenhum resultado esperado muda.

## 4. Contrato da API

Sem rota nova e sem mudança de contrato: lista, detalhe e resumo devolvem os mesmos valores, agora calculados pela última linha.

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. Migração

Ler antes o aprendizado [`2026-10-08-host-alembic-uses-neon.md`](../../../docs/_shared/learn/2026-10-08-host-alembic-uses-neon.md).

- Colunas: `reason String(500)` null, `notes String(1000)` null, `actor_name String(150)`, `balance_after Numeric(20,4)`. Estas duas entram nulas, são preenchidas e viram `NOT NULL`.
- Preenchimento (`BACKFILL`), na própria transação: `ALTER TABLE stock_movements DISABLE TRIGGER stock_movements_no_update` (nome exato, migração `405ad29d39af`; `DELETE` e `TRUNCATE` seguem barrados), `actor_name` = `users.name` por `created_by`, `balance_after` = `SUM(quantity) OVER (PARTITION BY item_id ORDER BY entry_number)`, e `ENABLE TRIGGER`.
- Conferência (`CHECK_BACKFILL`): bloco `DO $$` que levanta `RAISE EXCEPTION 'balance_after backfill does not match the ledger sums'` se o `balance_after` da última linha de algum insumo diferir da soma. Qualquer falha desfaz tudo, gatilho incluído.
- Depois: `CHECK balance_after >= 0` (`balance_after_not_negative`); índice único parcial `uq_stock_movements_reversal_of_id` em `reversal_of_id WHERE reversal_of_id IS NOT NULL` (um estorno por linha, mesmo sob concorrência; decisões 6 e 11); índice `ix_stock_movements_company_created` em `(company_id, created_at)` (decisões 26 e 27).
- `downgrade`: apaga os dois índices, o `CHECK` (por `op.f(...)`) e as quatro colunas. Conferir o nome real do `CHECK` pela convenção (skill `migration` §2, regra 6).
- **Teste descartável antes de implementar** (acordo §5): no banco local, rodar o `BACKFILL` numa transação com duas empresas e confirmar que o `UPDATE` passa e que, depois do `ENABLE`, um `UPDATE` volta a falhar.

### 6.2. Model (`StockMovement`)

Colunas `reason` (justificativa do lançamento ou do estorno), `notes`, `actor_name` (nome na hora do lançamento, `nullable=False`) e `balance_after` (unidade base, `nullable=False`) com os limites das constantes. `__table_args__` ganha o `CheckConstraint("balance_after >= 0", name="balance_after_not_negative")` e os dois índices da §6.1.

### 6.3. `services/ledger.py`

`append(session, ctx, movement) -> StockMovement` é a única entrada de linhas no livro. O chamador já travou o insumo (`lock_item`, decisão 20) ou acabou de inseri-lo na transação. Busca `latest_line`, preenche `company_id`, `created_by`, `actor_name` (`ctx.name`) e `balance_after` (saldo anterior ou 0, mais `quantity`) e insere por `repository.add_movement`.

- O `CHECK balance_after >= 0` é a última defesa; a regra com mensagem (`409 INSUFFICIENT_STOCK`) é do caso de uso (Transactions 02 e 04).
- `append` não calcula custo: `unit_cost`, `total_value` e `average_cost_after` vêm de quem chama (`valuation.py`).

### 6.4. `services/items.py`

- `add_initial_balance` monta o `StockMovement` sem `company_id`/`created_by` e chama `ledger.append`; `average_cost_after` usa `moving_average_after(latest_balance, latest_average, quantity, total_value)` (mesmo resultado de hoje).
- `change_base_unit`: o estorno do saldo inicial (`_reversal_of`) passa por `ledger.append`; `balance_after` resulta em zero.

### 6.5. `repository.py`

- `LedgerLine(balance_after, average_cost_after)` (dataclass frozen) e `latest_line(session, *, company_id, item_id)`: última linha por `entry_number` desc, ou `None`.
- `get_stock_snapshots`: saldo e custo médio numa consulta, com `LATERAL` (última linha por insumo) e `outerjoin(latest, true())` filtrado por empresa e `item_ids`; a última compra segue na consulta atual. Insumo sem linha: saldo `0` e custo `None`.
- `list_items`: o subselect `balances` (`SUM` agrupado da empresa) dá lugar ao mesmo `LATERAL`, com `coalesce(latest.c.balance_after, 0)` como `balance`. Filtro de nível, ordenação por gravidade e paginação iguais.
- `get_summary`: sem mudança de código (usa `get_stock_snapshots`).

### 6.6. `conftest.py` — `add_movement`

Continua inserindo direto no banco, agora com `balance_after` = saldo da última linha do insumo (pelo `entry_number`) + `quantity`, salvo se o teste passar o valor, e `actor_name` `"Admin A"` por padrão, salvo se o teste passar outro.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `CHECK balance_after >= 0` no banco | Defesa contra bug (decisão 3 do `inventory`); a mensagem amigável é do caso de uso |
| D2 | `notes` como `VARCHAR(1000)`, não `TEXT` | O limite da decisão 17 fica também no banco |
| D3 | `LATERAL` em vez de `DISTINCT ON` | Lê uma linha por insumo pelo índice existente, sem ordenar todas |
| D4 | Os índices da série numa migração só (esta) | A Transactions 03 não cria índice (§8) |
| D5 | `ledger.append` como único ponto de gravação | `balance_after` e `actor_name` nunca ficam esquecidos |
| D6 | Sem índice para a busca por código (revisão 1) | O código entra num `OR` com `ILIKE '%…%'` em outra tabela e no `actor_name`; o Postgres não leria um índice de prefixo. Melhoria futura, se lenta: `pg_trgm` (acordo §7) |

## 8. Ajustes em outras specs

- [Roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3, passo 6: a Transactions 03 não cria índice (D4 e D6); skills só `tdd`. Aplicado em 2026-10-13.
- Inventory 02: revisão — linhas do livro-razão ganham `reason`, `notes`, `actor_name` e `balance_after`; gravação por `ledger.append`; saldo lido da última linha.
- Inventory 03: revisão — `list_items` lê o saldo pelo `balance_after` (`LATERAL`), não mais por `SUM`.

## 9. Critérios de aceite

- [x] Teste descartável da §6.1 feito antes de implementar, com o resultado anotado no `CHANGELOG`.
- [x] Migração: `upgrade` → `downgrade -1` (com confirmação) → `upgrade` no banco local com dados; a conferência da §6.1 passa; `alembic check` sem diferença.
- [x] Depois do `upgrade`, um `UPDATE stock_movements` volta a falhar (gatilho religado).
- [x] Lista, detalhe e resumo devolvem os mesmos valores de antes (suíte do `inventory` verde sem mudar resultados esperados).
- [x] `grep -rn "DISABLE TRIGGER" backend/src` vazio (caso 09).
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

**`test_ledger.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Cadastro com saldo inicial de 12.000 g pela rota | Linha com `balance_after` `12000.0000` e `actor_name` igual ao nome do admin |
| 02 | Cadastro sem estoque inicial | Nenhuma linha; detalhe com saldo `0.000` |
| 03 | Troca de unidade base de recém-criado (`TO_UNITS`) | Estorno com `balance_after` `0`, novo saldo inicial com `balance_after` `24` |
| 04 | `ledger.append` de uma linha que deixaria o saldo negativo (teste direto, sem rota) | `IntegrityError` pelo `CHECK` (`begin_nested`) |
| 05 | Consistência: insumo com várias linhas pelo `add_movement` | `SUM(quantity)` = `balance_after` da última linha por `entry_number` |
| 06 | Lista com 30 insumos e várias linhas cada | Mesmos saldos e níveis que a soma daria; filtro `below_minimum` e ordem por gravidade iguais (cenário `level_scenario`) |
| 07 | Segundo estorno apontando para a mesma linha (insert direto) | `IntegrityError` em `uq_stock_movements_reversal_of_id` |
| 08 | Insumo da empresa B com saldo; `get_stock_snapshots` chamado com a empresa A e o id desse insumo | O snapshot desse id vem com saldo `0` e custos `None` (como insumo sem linha): nada da B aparece |

**`test_ledger_guards.py`**

| # | Caso | Esperado |
|---|------|----------|
| 09 | Varre `backend/src/**/*.py` | Nenhum arquivo contém `DISABLE TRIGGER` (sem diferenciar maiúsculas) |
