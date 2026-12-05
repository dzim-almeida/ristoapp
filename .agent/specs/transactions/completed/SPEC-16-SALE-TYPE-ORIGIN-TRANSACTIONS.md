# Transactions 16 — Tipo `sale_consumption` e origem `sales` no livro-razão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | [Transactions 11](./SPEC-11-PRODUCTION-LEDGER-TRANSACTIONS.md); [ADR-001 do `sales`](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) aprovada |
| Bloqueia     | Transactions 17, Inventory 23, Transactions 18 |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisões 5 e 8 e fatos F1, F3 e F17; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md); [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO.md) §3.1 |

> **Revisão 2 (2026-12-01) — série da contagem e da etiqueta:** o card "Saídas" soma também contagem e etiquetas, líquidas do que volta (Inventory 28 D7).

> **Revisão 1 (2026-11-19) — implementação:** (1) o `CHECK sale_consumption_has_sales_origin` virou `movement_type <> 'sale_consumption' OR (origin IS NOT NULL AND origin = 'sales')`: com `origin = 'sales'` sozinho a origem nula dava `NULL` e o banco aceitava a linha sem origem (pego pelo caso 08). (2) A migração é a `3c7a91d4e5b2`. (3) `upgrade` e `alembic check` validados no banco local; o `downgrade -1` **não foi rodado** (pede confirmação, `AGENT.md` §6.2). (4) Fora da lista: `schemas/movements.py` só nos comentários (já previsto).

> **Revisão 3 (2026-12-04) — F18 da verificação ponta a ponta, aprovada pelo usuário:** o estorno de documento passa a contar uma vez em `reversals_count` (Transactions 03, Revisão 4). O caso 05 espera 2: o documento e o estorno à mão.

---

## 1. Objetivo

Preparar o livro-razão para receber o consumo por vendas, sem escrever nenhuma linha de venda ainda (quem escreve é a Inventory 23):

1. tipo novo `sale_consumption` (rótulo "Consumo por venda") e origem nova `sales`, aceitos pelos `CHECK` do livro;
2. reservas e lotes **continuam só com `production`**: o enum compartilhado não pode afrouxar as duas tabelas (decisão 5);
3. a linha de estorno de um lançamento de vendas (tipo `reversal`, Transactions 18) poderá levar a origem `sales` e a referência do lançamento (decisão 8);
4. estorno de uma linha solta de venda recusado com mensagem própria, `409 SALE_MOVEMENT_NOT_REVERSIBLE` (decisão 8, fato F3);
5. o histórico, o filtro de origem, a busca pelo código e os cards passam a conhecer o tipo novo.

## 2. Escopo

**Dentro do escopo**
- `MovementType.SALE_CONSUMPTION` e `StockOrigin.SALES`; lista própria de origens para reservas e lotes; dois `CHECK` novos no livro; migração.
- `reserve_stock` recusa uma referência que não seja de produção (o `CHECK` de reservas continua só com `production`).
- Rótulo do tipo; `_CARD_TYPES` e o card "Saídas" com a venda; `reversals_count` sem os estornos de documento.
- `reverse_movement` com `SALE_MOVEMENT_NOT_REVERSIBLE`.

**Fora do escopo**
- Gravar linhas de venda e prévia: Inventory 23. Estorno do lançamento inteiro: Transactions 18.
- Telas de Movimentações: Transactions 17. Até lá nenhuma linha de venda existe (a série vai num PR só, roteiro §5).
- `ledger.append`, `public.py` e `test_architecture`: não mudam (`StockOrigin` já está exportado, `INVENTORY_PUBLIC_API` fica igual).
- Estorno de linha solta de venda em Movimentações: fora do escopo do módulo (acordo §7).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `StockOrigin.SALES`, `MovementType.SALE_CONSUMPTION`, `_members`, `CHECK`s novos; reservas e lotes com lista própria (§6.1) |
| `backend/alembic/versions/<rev>_inventory_add_sale_ledger_lines.py` | criar | Tipo e origem novos nos `CHECK`, dois `CHECK` novos, `downgrade` que recusa quando há venda (§6.2) |
| `backend/src/modules/inventory/services/labels.py` | alterar | Rótulo "Consumo por venda" em `_LABELS` (§6.3) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `_CARD_TYPES` com o tipo novo; `reversals` sem estorno de documento (§6.4) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `get_summary` soma venda em "Saídas"; `reverse_movement` escolhe a mensagem pela origem (§6.5) |
| `backend/src/modules/inventory/services/reservations.py` | alterar | `_check_requests` recusa origem diferente de produção (§6.6) |
| `backend/src/modules/inventory/errors.py` | alterar | `sale_movement_not_reversible` (§6.7) |
| `backend/src/modules/inventory/schemas/movements.py` | alterar | Só os comentários de `origin` (o tipo `StockOrigin` já cobre o valor novo) |
| `backend/tests/modules/inventory/test_production_ledger_api.py` | alterar | Caso 17 deixa de usar `"sales"` como origem inválida (§8) |
| `backend/tests/modules/inventory/test_sale_origin_api.py` | criar | Casos 01 a 07 |
| `backend/tests/modules/inventory/test_sale_origin_checks.py` | criar | Casos 08 a 12 |

Conferido no código (2026-11-18):
- `StockOrigin` tem só `PRODUCTION` (`model.py:171`). `_values(StockOrigin)` gera o `CHECK origin_valid` do livro (`model.py:212`), das reservas (`:276`) e dos lotes (`:363`): trocar o enum sem trocar as duas últimas mudaria o texto do `CHECK` no banco só no model, e o `alembic check` não acusaria (ele não compara `CHECK`). Por isso o model passa a gerar as duas com `_members(StockOrigin.PRODUCTION)`, que devolve o mesmo texto de hoje (`'production'`), e **nenhuma migração toca reservas e lotes**.
- O `CHECK` do tipo se chama `ck_stock_movements_movement_type_valid`; o de origem, `ck_stock_movements_origin_valid` (convenção `ck_%(table_name)s_%(constraint_name)s`, `core/database/base.py:14`). A migração `b5841d7828da` é o padrão: `drop_constraint(op.f(...))` e `create_check_constraint`; o `downgrade` recusa com `RAISE EXCEPTION`.
- Cabeça atual do Alembic: `20954fe6c0e1` (`operational_add_operator_selections`), conferida lendo `down_revision` dos arquivos de `alembic/versions/`.
- `services/labels.py:159` faz `MovementType(movement_type)` em `_LABELS` sem valor padrão: tipo novo sem rótulo derrubaria o histórico do lote (`KeyError`). Por isso o rótulo entra aqui.
- `build_movement_outs` (`services/movements.py:335-342`) já converte `StockOrigin(movement.origin)` e deixa `is_reversible` falso com origem; nada muda.
- `POST /movements` valida o corpo por união discriminada (`routers/movements.py:29`, `_MOVEMENT_TAGS`): `sale_consumption` fica fora, como `production_output`, e responde `422`.
- `REVERSIBLE_TYPES` (`constants.py:44`) e `_COST_ENTRIES` (`repository.py:297`) não ganham o tipo novo: venda não é "última compra" nem se estorna linha a linha.
- `valuation.replay_average` ignora só `reversal` e linhas estornadas; uma `sale_consumption` é saída e entra no recálculo como as outras (a Transactions 18 acerta o conjunto).
- Referências a `"sales"`/`StockOrigin` nos testes: só o caso 17 (`test_production_ledger_api.py:179`); os demais usam `StockOrigin.PRODUCTION`.

## 4. Contrato da API

Prefixo `/api/v1/inventory`; papéis como hoje.

| Rota | Mudança |
|------|---------|
| `GET /movements`, `POST /movements`, `POST /movements/{id}/reversal` | `MovementOut.origin` pode ser `"sales"`; `movement_type` pode ser `"sale_consumption"`; `is_reversible` é falso com origem (já é) |
| `GET /movements` | Filtros `origin=sales` e `movement_type=sale_consumption` aceitos; a busca acha pelo código do lançamento ("VD-2026-001", "2026-001"; o código `VD` vem da Sales 01) |
| `GET /movements/summary` | A venda entra em `production_use_value` (card "Saídas"), líquida de estorno. `reversals_count` não conta estorno com origem |
| `POST /movements/{movement_id}/reversal` | Linha com origem `sales` → `409 SALE_MOVEMENT_NOT_REVERSIBLE`, depois da senha e antes das outras regras. Linha com origem `production` continua com o código atual |
| `POST /movements` | `movement_type = "sale_consumption"` → `422` (só o contrato grava) |

| Código | Status | Mensagem |
|--------|--------|----------|
| `SALE_MOVEMENT_NOT_REVERSIBLE` | 409 | "Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas." |

## 5. Schemas

Sem schema novo. `MovementOut.origin: StockOrigin | None` e `ListMovementsQuery.origin: StockOrigin | None` passam a aceitar `"sales"` pelo próprio enum. Atualizar os comentários de `schemas/movements.py:199` e `:232` para "`production` ou `sales`; null para linha manual".

## 6. Especificação técnica

### 6.1. Model (`database/model.py`)

```python
def _members(*members: StrEnum) -> str:
    """The same text as _values for a subset of an enum."""
    return ", ".join(f"'{member.value}'" for member in members)


class StockOrigin(StrEnum):
    """Who owns a ledger line written through the contract."""

    PRODUCTION = "production"
    SALES = "sales"  # sale postings (sales decision 5)


# Reservations and lots are written only by production orders (sales decision 5)
_RESERVATION_ORIGINS = _members(StockOrigin.PRODUCTION)


class MovementType(StrEnum):
    ...  # unchanged
    SALE_CONSUMPTION = "sale_consumption"  # consumption of a sale posting (sales decision 5)
```

- `StockReservation` e `StockLot`: `CheckConstraint(f"origin IN ({_RESERVATION_ORIGINS})", name="origin_valid")`. O texto continua `origin IN ('production')`.
- `StockMovement.__table_args__` mantém `origin_valid` com `_values(StockOrigin)` (agora `'production', 'sales'`) e ganha:

```python
        # Only the contract writes this type, always for a sale posting (sales decision 5)
        CheckConstraint("movement_type <> 'sale_consumption' OR origin = 'sales'", name="sale_consumption_has_sales_origin"),
        # A sales line is a consumption or the reversal of one (sales decision 8)
        CheckConstraint("origin IS DISTINCT FROM 'sales' OR movement_type IN ('sale_consumption', 'reversal')", name="sales_origin_types"),
```

(`origin IS DISTINCT FROM 'sales'` trata a origem nula sem depender de `NULL`.) O nome mais longo, `ck_stock_movements_sale_consumption_has_sales_origin`, tem 52 caracteres (limite do Postgres: 63).

### 6.2. Migração

Skill `migration`. Arquivo `<rev>_inventory_add_sale_ledger_lines.py`, `down_revision = "20954fe6c0e1"`, na forma da `b5841d7828da`.

`upgrade`:
1. `drop_constraint(op.f("ck_stock_movements_movement_type_valid"))` e `create_check_constraint("movement_type_valid", ...)` com os sete tipos de hoje mais `'sale_consumption'`.
2. `drop_constraint(op.f("ck_stock_movements_origin_valid"))` e `create_check_constraint("origin_valid", "stock_movements", "origin IS NULL OR origin IN ('production', 'sales')")`.
3. Os dois `CHECK` do §6.1, com os mesmos nomes e textos.

`downgrade`: antes de tudo, `DO $$ ... RAISE EXCEPTION 'stock_movements has sale lines: the downgrade would erase ledger history' ...` quando existir `origin = 'sales' OR movement_type = 'sale_consumption'`; depois remove os dois `CHECK` novos e recria `origin_valid` e `movement_type_valid` com as listas antigas (`op.f(...)` em cada `drop_constraint`, aprendizado [`2026-10-13-alembic-chain-hides-failed-upgrade`](../../../docs/_shared/learn/2026-10-13-alembic-chain-hides-failed-upgrade.md)).

Validação: `upgrade` → `downgrade -1` → `upgrade` no banco **local ou de testes** (o `downgrade` pede confirmação do usuário, `AGENT.md` §6.2, e apaga só o que a migração criou) e `uv run alembic check` limpo. Os aprendizados [`2026-10-08-host-alembic-uses-neon`](../../../docs/_shared/learn/2026-10-08-host-alembic-uses-neon.md) e [`2026-10-22-cloud-session-local-postgres-without-docker`](../../../docs/_shared/learn/2026-10-22-cloud-session-local-postgres-without-docker.md) dizem como não cair no Neon.

### 6.3. `services/labels.py`

`_LABELS` ganha `MovementType.SALE_CONSUMPTION: "Consumo por venda"`. `movement_label` não muda: o rótulo "Consumo por venda" é do tipo, ao contrário do "Consumo em OP", que é só texto sobre `production_use`. O estorno de um lançamento de vendas continua "Estorno".

### 6.4. `database/repository.py`

- `_CARD_TYPES = (PURCHASE, PRODUCTION_USE, SALE_CONSUMPTION, WASTE)`. A soma já usa o tipo efetivo (o do original, para estornos), então a venda sai **líquida de estorno**.
- Consulta `reversals`: acrescentar `StockMovement.origin.is_(None)` ao `where`. Um estorno de lançamento gera dezenas de linhas; o card "Estornos" conta estornos que o usuário fez, uma linha por vez.

### 6.5. `services/movements.py`

- `get_summary`: `production_use_value = −(totals[PRODUCTION_USE] + totals[SALE_CONSUMPTION])` (mesmo `card`, somando os dois totais antes do sinal). Os rótulos dos cards não mudam.
- `reverse_movement`, no lugar do `if original.origin is not None` de hoje:

```python
    if original.origin == StockOrigin.SALES:
        raise errors.sale_movement_not_reversible()  # only the posting is reversed (sales decision 8)
    if original.origin is not None:
        raise errors.production_movement_not_reversible()
```

A ordem é a de hoje: `404`, senha, trava do insumo, origem, tipo. Vale também para a linha `reversal` com origem `sales`.

### 6.6. `services/reservations.py`

Em `_check_requests`, dentro do laço: `if request.reference.origin is not StockOrigin.PRODUCTION: raise InventoryContractError("only production orders reserve stock")`. Sem isso, `StockOrigin.SALES` chegaria ao `CHECK` do banco e viraria `IntegrityError`/`500`.

### 6.7. `errors.py`

```python
def sale_movement_not_reversible() -> AppError:
    """Lines of a sale posting are reversed only with the posting (sales decision 8)."""
    return ConflictError(
        code="SALE_MOVEMENT_NOT_REVERSIBLE",
        message="Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas.",
    )
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `sale_consumption` soma no card "Saídas" (`production_use_value`), líquido de estorno | O usuário lê o card como "o que saiu do estoque"; um card novo exigiria mudar o contrato e as duas telas (acordo, decisão 35 só pede o rótulo, o filtro e a nota) |
| D2 | `reversals_count` não conta linha de estorno com origem | Um estorno de lançamento grava uma linha por insumo; contá-las distorce o card |
| D3 | Dois `CHECK` novos (`sale_consumption_has_sales_origin`, `sales_origin_types`) | O banco recusa `sales` em tipo que o contrato não escreve, como o `output_has_origin` da produção. `reversal` entra porque a Transactions 18 grava o estorno do conjunto com a origem |
| D4 | Reservas e lotes com lista própria (`_RESERVATION_ORIGINS`), sem migração | Decisão 5 do acordo; o texto do `CHECK` não muda |
| D5 | `reserve_stock` recusa origem diferente de produção | `StockOrigin` agora tem um valor que reservas não aceitam; o erro tem de ser do contrato, não do banco |
| D6 | Código próprio `SALE_MOVEMENT_NOT_REVERSIBLE` | A mensagem precisa dizer o caminho (a tela de Vendas), diferente da de OP (Ajuste) |
| D7 | `downgrade` recusa apagar história de venda | `AGENT.md` §6.3: o livro nunca perde linhas |

## 8. Ajustes em outras specs e regras

- **Teste existente que quebra:** `test_production_ledger_api.py`, caso 17 (`test_the_database_checks_the_origin`, linha 179): a origem `"sales"` agora é válida para `stock_adjustment` pelo `origin_valid`, mas o `sales_origin_types` ainda a recusa (tipo `stock_adjustment`). O caso **continuaria passando por outro motivo**; troque o valor por `"kitchen"` para que ele continue testando o `origin_valid`.
- **Transactions 03:** "Revisão N (data) — `sale_consumption` soma em `production_use_value`; `reversals_count` ignora estorno com origem (Transactions 16)."
- **Transactions 04:** "Revisão N — linha com origem `sales` → `409 SALE_MOVEMENT_NOT_REVERSIBLE` (Transactions 16)."
- **Transactions 11:** nota de que `StockOrigin` ganhou `sales` e que reservas e lotes seguem só com `production`.
- `docs/transactions/README.md`: o tipo `sale_consumption` e a origem `sales` na lista do livro-razão.
- `rules/backend-architecture.md` §4: nenhuma mudança nesta spec (os contratos de venda entram nas Inventory 23 e Transactions 18).
- `.agent/docs/inventory/learn/`: nenhum aprendizado novo previsto.

## 9. Critérios de aceite

- [ ] Migração com tipo e origem novos e os dois `CHECK`; `alembic check` limpo; `upgrade`, `downgrade -1` (com confirmação) e `upgrade` validados no banco local.
- [ ] Reservas e lotes continuam recusando `origin = 'sales'` no banco; `reserve_stock` recusa com `InventoryContractError`.
- [ ] `GET /movements` devolve linha de venda com `origin`, `reference`, rótulo de tipo `sale_consumption` e `is_reversible = false`; filtros e busca funcionam.
- [ ] Estorno de linha com origem `sales` → `409 SALE_MOVEMENT_NOT_REVERSIBLE`; o de produção não muda.
- [ ] Cards: a venda soma em "Saídas", líquida de estorno; `reversals_count` não conta estorno com origem.
- [ ] O histórico do lote não quebra com linha de venda (`movement_label`).
- [ ] Casos da §10, `test_architecture` e a suíte completa do backend (`TEST_DB=local uv run pytest`) verdes.

## 10. Casos de teste

Cenário base (empresa A): Tomate (base g) com 50000 g a 0,008/g. Linhas de venda inseridas por `add_movement` com `movement_type="sale_consumption"`, `origin="sales"`, `reference_id` fixo e `reference_code="VD-2026-001"` (o contrato real só chega na Inventory 23).

**`test_sale_origin_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `GET /movements` com uma linha de venda (−1000 g, −8.00) e uma Entrada manual | A venda: `movement_type` "sale_consumption", `origin` "sales", `reference` `{id, code: "VD-2026-001"}`, `is_reversible` false; a manual com `origin` e `reference` nulos e `is_reversible` true |
| 02 | Filtros: `origin=sales`; `movement_type=sale_consumption`; busca "VD-2026-001", "2026-001" e "vd-2026" | Só a linha de venda nos quatro casos; `origin=production` não a traz |
| 03 | Estorno (admin, senha certa) da linha de venda; da linha `reversal` com origem `sales`; de uma Saída de OP (`production`) | `409 SALE_MOVEMENT_NOT_REVERSIBLE` nos dois primeiros; `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` no terceiro. Senha errada antes: `422 INVALID_PASSWORD` nos três |
| 04 | `GET /movements/summary` do dia: venda −100.00, Saída manual −50.00 | `production_use_value` 150.00 |
| 05 | Mesmo dia, com a linha `reversal` da venda (`reversal_of_id`, origem `sales`, +100.00) e um estorno manual de outra Saída | `production_use_value` líquido (50.00 depois dos dois estornos); `reversals_count` 1 (só o manual) |
| 06 | `POST /movements` com `movement_type = "sale_consumption"` | `422` |
| 07 | Empresa B: lista, busca pelo código e estorno da linha da empresa A | Fora da lista e da busca; estorno `404 MOVEMENT_NOT_FOUND` |

**`test_sale_origin_checks.py`**

| # | Caso | Esperado |
|---|------|----------|
| 08 | Inserção direta (`begin_nested`): `sale_consumption` sem origem; `sale_consumption` com origem `production`; `stock_adjustment` com origem `sales`; `purchase` com origem `sales` | `IntegrityError` nos quatro |
| 09 | Inserção direta: `sale_consumption` com origem `sales`; `reversal` com origem `sales` (apontando para uma linha existente) | As duas entram |
| 10 | Inserção direta de `StockReservation` e de `StockLot` com `origin = "sales"` | `IntegrityError` nas duas (`ck_stock_reservations_origin_valid`, `ck_stock_lots_origin_valid`) |
| 11 | `reserve_stock` com `StockReference(origin=StockOrigin.SALES, ...)` | `InventoryContractError`; nenhuma reserva gravada |
| 12 | `movement_label("sale_consumption", "sales")`, `movement_label("reversal", "sales")` e `movement_label("production_use", "production")` | "Consumo por venda", "Estorno", "Consumo em OP" |

**`tests/test_architecture.py`:** nenhum caso novo; o existente (`INVENTORY_PUBLIC_API`) continua verde, porque `public.py` não muda.
