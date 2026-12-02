# Transactions 01 — Livro-razão: colunas novas, saldo corrente e índices

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 09 |
| Bloqueia     | Transactions 02 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 5, 6, 7, 7.1 e 29; [documento do módulo](../../../docs/transactions/README.md) §6 e §7; [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 3 e 20 |

> **Revisão 1 (2026-10-13) — sem índice de busca por código (análise pré-aprovação, decisão do usuário):** sai o índice de expressão `ix_stock_movements_company_code`. A busca da Transactions 03 põe o código num `OR` com buscas "contém" em outra tabela, e o Postgres nunca leria esse índice (acordo, decisão 29 revisada). D4 reescrita; D6 nova.

> **Revisão 2 (2026-10-13) — implementação:** (1) O `downgrade` apaga o `CHECK` por `op.f("ck_stock_movements_balance_after_not_negative")`: com o nome completo sem `op.f`, a convenção duplica o prefixo (achado da Inventory 09). (2) `get_stock_snapshots` e `list_items` usam o mesmo helper `_latest_of_each_item` (o `LATERAL` da §6.5). (3) O caso 06 monta o `level_scenario` mais 23 insumos com três linhas cada e compara saldo, nível, ordem por gravidade e o filtro `below_minimum` com a soma em Python.

> **Revisão 3 (2026-12-02):** [Inventory 28](../../inventory/completed/SPEC-28-NOTIFICATIONS-INVENTORY.md): o `append` também emite as notificações de estoque quando uma saída faz o saldo cruzar para baixo o mínimo ou o nível crítico, na mesma transação (`settings.public.notify`, sem `commit`).

---

## 1. Objetivo

Preparar o livro-razão (`stock_movements`) para o motor de movimentações, sem ainda criar rotas:

- colunas `reason`, `notes`, `actor_name` e `balance_after`;
- **saldo atual lido do `balance_after` da última linha** de cada insumo, em vez de somar o livro inteiro (decisão 7);
- índices do estorno único e do histórico por período (a busca por código fica sem índice, D6);
- preenchimento das linhas que já existem, na própria migração (decisão 7.1);
- um ponto único de gravação de lançamentos (`ledger.append`), usado pelas escritas atuais e pelo motor.

## 2. Escopo

**Dentro do escopo**
- Migração, model e `ledger.append`.
- Escritas existentes (saldo inicial no cadastro e na troca de unidade base, estorno da troca) passam por `ledger.append`.
- `get_stock_snapshots`, `list_items` e `get_summary` leem o saldo da última linha.
- Teste de consistência e teste que proíbe `DISABLE TRIGGER` no código da aplicação.

**Fora do escopo**
- `POST /movements`: Transactions 02. Leitura do histórico: Transactions 03. Estorno: Transactions 04.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev>_transactions_extend_stock_movements.py` | criar | §6.1. `down_revision` = revisão da Inventory 09 |
| `backend/src/modules/inventory/database/model.py` | alterar | Colunas e índices novos em `StockMovement` (§6.2) |
| `backend/src/modules/inventory/constants.py` | alterar | `MOVEMENT_REASON_MAX_LENGTH = 500`, `MOVEMENT_NOTES_MAX_LENGTH = 1000`, `ACTOR_NAME_MAX_LENGTH = 150` |
| `backend/src/modules/inventory/services/ledger.py` | criar | `append` (§6.3) |
| `backend/src/modules/inventory/services/items.py` | alterar | `add_initial_balance` e `change_base_unit` gravam por `ledger.append` (§6.4) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `latest_line`, `get_stock_snapshots` e `list_items` pelo `balance_after` (§6.5) |
| `backend/tests/modules/inventory/conftest.py` | alterar | `add_movement` preenche `balance_after` e `actor_name` (§6.6) |
| `backend/tests/modules/inventory/test_ledger.py` | criar | Casos 01 a 08 |
| `backend/tests/modules/inventory/test_ledger_guards.py` | criar | Caso 09 |

Conferido no código: as gravações em `stock_movements` estão só em `services/items.py` (`add_initial_balance`, `_reversal_of`); os testes inserem linhas só pelo `add_movement` do `conftest.py` (`grep "StockMovement("`). `created_by` é `NOT NULL` com FK `RESTRICT` para `users` (`AuditMixin`): toda linha tem um usuário para o `actor_name`. O Alembic roda cada `upgrade` numa transação (`alembic/env.py`, `context.begin_transaction()`).

**Testes existentes que a mudança afeta:** todos os que usam `add_movement`/`add_balance` passam a depender do `balance_after` calculado pelo fixture (§6.6); nenhum resultado esperado muda.

## 4. Contrato da API

Sem rota nova e sem mudança de contrato: lista, detalhe e resumo devolvem os mesmos valores, agora calculados pela última linha.

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. Migração

Ler antes o aprendizado [`2026-10-08-host-alembic-uses-neon.md`](../../../docs/_shared/learn/2026-10-08-host-alembic-uses-neon.md).

```python
"""transactions: extend stock_movements (reason, notes, actor_name, balance_after)

Existing lines get actor_name and balance_after here, with only the UPDATE guard switched off
inside this migration's transaction (Transactions decision 7.1). The application never
switches triggers off.
"""

BACKFILL = """
ALTER TABLE stock_movements DISABLE TRIGGER stock_movements_no_update;

UPDATE stock_movements AS m SET actor_name = u.name
FROM users AS u WHERE u.id = m.created_by;

UPDATE stock_movements AS m SET balance_after = running.balance
FROM (
  SELECT id, SUM(quantity) OVER (PARTITION BY item_id ORDER BY entry_number) AS balance
  FROM stock_movements
) AS running
WHERE running.id = m.id;

ALTER TABLE stock_movements ENABLE TRIGGER stock_movements_no_update;
"""

CHECK_BACKFILL = """
DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM (
      SELECT DISTINCT ON (item_id) item_id, balance_after
      FROM stock_movements ORDER BY item_id, entry_number DESC
    ) AS last
    JOIN (SELECT item_id, SUM(quantity) AS total FROM stock_movements GROUP BY item_id) AS sums
      USING (item_id)
    WHERE last.balance_after <> sums.total
  ) THEN
    RAISE EXCEPTION 'balance_after backfill does not match the ledger sums';
  END IF;
END
$$;
"""


def upgrade() -> None:
    op.add_column("stock_movements", sa.Column("reason", sa.String(500), nullable=True))
    op.add_column("stock_movements", sa.Column("notes", sa.String(1000), nullable=True))
    op.add_column("stock_movements", sa.Column("actor_name", sa.String(150), nullable=True))
    op.add_column("stock_movements", sa.Column("balance_after", sa.Numeric(20, 4), nullable=True))
    op.execute(BACKFILL)
    op.execute(CHECK_BACKFILL)
    op.alter_column("stock_movements", "actor_name", nullable=False)
    op.alter_column("stock_movements", "balance_after", nullable=False)
    op.create_check_constraint("balance_after_not_negative", "stock_movements", "balance_after >= 0")
    # One reversal per line, even under concurrency (decisions 6 and 11)
    op.create_index(
        "uq_stock_movements_reversal_of_id", "stock_movements", ["reversal_of_id"],
        unique=True, postgresql_where=sa.text("reversal_of_id IS NOT NULL"),
    )
    # History and cards by period (decisions 26 and 27)
    op.create_index("ix_stock_movements_company_created", "stock_movements", ["company_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_stock_movements_company_created", table_name="stock_movements")
    op.drop_index("uq_stock_movements_reversal_of_id", table_name="stock_movements")
    op.drop_constraint("ck_stock_movements_balance_after_not_negative", "stock_movements", type_="check")
    for column in ("balance_after", "actor_name", "notes", "reason"):
        op.drop_column("stock_movements", column)
```

- O `DISABLE TRIGGER` pega o nome exato `stock_movements_no_update` (migração `405ad29d39af`); `DELETE` e `TRUNCATE` seguem barrados. O `ALTER TABLE` trava a tabela até o fim da transação: nenhuma outra conexão a vê sem proteção.
- Qualquer falha (inclusive o `RAISE` da conferência) desfaz tudo, gatilho incluído.
- Conferir o nome real do `CHECK` gerado pela convenção antes de escrever o `downgrade` (skill `migration` §2, regra 6).
- **Teste descartável antes de implementar** (acordo §5): no banco local, num scratchpad, rodar o `BACKFILL` numa transação com duas empresas e confirmar que o `UPDATE` passa e que, depois do `ENABLE`, um `UPDATE` volta a falhar.

### 6.2. Model (`StockMovement`)

```python
    reason: Mapped[str | None] = mapped_column(String(MOVEMENT_REASON_MAX_LENGTH))  # reason or reversal justification
    notes: Mapped[str | None] = mapped_column(String(MOVEMENT_NOTES_MAX_LENGTH))
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)  # name at the time
    balance_after: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit (decision 7)
```

`__table_args__` ganha:

```python
        CheckConstraint("balance_after >= 0", name="balance_after_not_negative"),
        Index(
            "uq_stock_movements_reversal_of_id", "reversal_of_id",
            unique=True, postgresql_where=text("reversal_of_id IS NOT NULL"),
        ),
        Index("ix_stock_movements_company_created", "company_id", "created_at"),
```

### 6.3. `services/ledger.py`

```python
"""The only way a line enters the stock ledger (Transactions 01). The caller has locked the
item (lock_item, decision 20) or has just inserted it in this transaction."""

from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement


async def append(session: AsyncSession, ctx: SecurityContext, movement: StockMovement) -> StockMovement:
    """Fills company, author, author name and balance after, then inserts the line."""
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=movement.item_id)
    balance = latest.balance_after if latest else Decimal(0)
    movement.company_id = ctx.company_id
    movement.created_by = ctx.user_id
    movement.actor_name = ctx.name
    movement.balance_after = balance + movement.quantity
    return await repository.add_movement(session, movement)
```

- O `CHECK balance_after >= 0` é a última defesa: a regra com mensagem (`409 INSUFFICIENT_STOCK`) é do caso de uso (Transactions 02 e 04).
- `ledger.append` não calcula custo: `unit_cost`, `total_value` e `average_cost_after` continuam vindo de quem chama (`valuation.py`).

### 6.4. `services/items.py`

- `add_initial_balance` monta o `StockMovement` sem `company_id`/`created_by` e chama `ledger.append`. O `average_cost_after` usa o saldo anterior real: `moving_average_after(latest_balance, latest_average, quantity, total_value)`, que dá o mesmo resultado de hoje (saldo zero no cadastro e depois do estorno da troca de unidade).
- `change_base_unit`: o estorno do saldo inicial (`_reversal_of`) passa por `ledger.append`; `balance_after` resulta em zero, como a soma de hoje.

### 6.5. `repository.py`

```python
@dataclass(frozen=True, slots=True)
class LedgerLine:
    balance_after: Decimal
    average_cost_after: Decimal | None


async def latest_line(session, *, company_id, item_id) -> LedgerLine | None:
    """The last line of the item in ledger order (entry_number), or None."""
    stmt = (
        select(StockMovement.balance_after, StockMovement.average_cost_after)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == item_id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
    )
    row = (await session.execute(stmt)).first()
    return LedgerLine(*row) if row else None
```

**`get_stock_snapshots`**: saldo e custo médio numa consulta só, com `LATERAL` sobre o índice `(item_id, entry_number)`; a última compra continua na consulta atual.

```python
    latest = (
        select(StockMovement.balance_after, StockMovement.average_cost_after)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == InventoryItem.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .lateral("latest")
    )
    stmt = (
        select(InventoryItem.id, latest.c.balance_after, latest.c.average_cost_after)
        .outerjoin(latest, true())
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
    )
```

Insumo sem linha: saldo `0` e custo `None`, como hoje.

**`list_items`**: o subselect `balances` (`SUM` agrupado de toda a empresa) dá lugar ao mesmo `LATERAL`, com `func.coalesce(latest.c.balance_after, 0)` como `balance`. Filtro de nível, ordenação por gravidade e paginação seguem iguais.

**`get_summary`** não muda de código: já usa `get_stock_snapshots`.

### 6.6. `conftest.py` — `add_movement`

O fixture continua inserindo direto no banco, agora com:
- `balance_after`: saldo da última linha do insumo (consulta pelo `entry_number`) + `quantity`, salvo se o teste passar o valor;
- `actor_name`: `"Admin A"` por padrão, salvo se o teste passar outro.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `CHECK balance_after >= 0` no banco | Defesa contra bug, como os gatilhos (decisão 3 do `inventory`); a mensagem amigável é do caso de uso |
| D2 | `notes` como `VARCHAR(1000)`, não `TEXT` | O limite da decisão 17 fica também no banco |
| D3 | `LATERAL` em vez de `DISTINCT ON` | `DISTINCT ON` ordena todas as linhas dos insumos; o `LATERAL` lê uma linha por insumo pelo índice existente |
| D4 | Os índices da série numa migração só (esta) | Uma migração para a série; a Transactions 03 não cria índice (§8) |
| D5 | `ledger.append` como único ponto de gravação | `balance_after` e `actor_name` nunca ficam esquecidos num caminho novo |
| D6 | Sem índice para a busca por código (revisão 1) | O código entra num `OR` com `ILIKE '%…%'` no nome e SKU do insumo (outra tabela) e no `actor_name`; o Postgres só usa índice num `OR` se todos os ramos usarem, então um índice de prefixo do id nunca seria lido e só pesaria nas gravações. A busca filtra pela empresa e lê as linhas dela, rápido no volume de um restaurante. Melhoria futura, se ficar lenta: `pg_trgm` (acordo §7) |

## 8. Ajustes em outras specs

- [Roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3, passo 6: a Transactions 03 não cria índice (D4 e D6); skills só `tdd`. Aplicado no roteiro em 2026-10-13.
- Inventory 02: "Revisão N (data) — Transactions 01: linhas do livro-razão ganham `reason`, `notes`, `actor_name` e `balance_after`; gravação por `ledger.append`; saldo lido da última linha."
- Inventory 03: "Revisão N — Transactions 01: `list_items` lê o saldo pelo `balance_after` (`LATERAL`), não mais por `SUM`."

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
