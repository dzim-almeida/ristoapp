# Stock-Count 22 — Fim da reserva e da separação (código, tabelas e docs)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Backend (FastAPI) + migração Alembic; ajuste pequeno no frontend (`movements`, `inventory`) |
| Dependências | Inventory 31 (contrato novo da OP, `post_production_output`), Production 20 (OP sem reserva), Operational 09 (separação fora do aparelho e desativada no app), Inventory 32 e Transactions 20 (telas sem reservado nem separado), Operational 10 (última spec de tela da série) |
| Bloqueia     | — (fecha a série da contagem e da etiqueta) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 88 e 101, §5 linha 21; [planejamento](../../../docs/stock-count/PLANEJAMENTO-CONTAGEM-E-ETIQUETA.md) §10; [Operational 09](../../operational/completed/SPEC-09-DEVICE-LABELS-LOSSES-OPERATIONAL.md) revisão 2 e D4; [Inventory 32](../../inventory/completed/SPEC-32-FRONT-STOCK-LABEL-READING-INVENTORY.md) D10 |

> **Revisão 1 (2026-12-04) — escrita e implementação na mesma sessão:** o usuário escolheu "Escrever e implementar" para esta spec, sabendo que a migração apaga tabelas.


> **Revisão 2 (2026-12-04) — implementação:** (1) **`test_lot_history.py`** (D7): as Saídas antigas da OP são gravadas pela fixture `legacy_use`, e as partes de lote só para o semi-preparado, porque o contrato antigo não gravava alocação de matéria-prima (a origem do lote lê "Tomate" sem lotes); o lote feito vem do `make_lot`, cujo `reference_id` liga as Saídas. (2) **`test_effective_at.py` caso 02:** os itens do cenário são montados no próprio teste, sem a fixture `production_scenario` removida. (3) **`test_inventory_device_contract.py` caso 8:** fica só o descarte sem aparelho, porque a perda do separado vencido saiu. (4) **`test_architecture.py`:** saem também `post_production_loss`, `ProductionPosting`, `PostedLine` e `InsufficientStockError`, que eram do `production_ledger.py`. (5) **Comentários e textos internos** citando reserva e separação foram atualizados em `main.py`, `stock_count/services/movement_check.py`, `production/schemas/orders.py` e `operational/database/model.py`, sem mudar comportamento. (6) **Migração:** o autogenerate não vê a troca do `CHECK`, então a migração foi escrita à mão. `upgrade head` e `alembic check` sem operações no Postgres local; o **`downgrade -1` não foi verificado**, porque pede a confirmação do usuário (AGENT.md §6.2). (7) **Verificação:** backend `TEST_DB=local uv run pytest` com 2602 testes passando; frontend `npm run test` com 2516, `vue-tsc` e lint limpos.

> **Revisão 3 (2026-12-04) — `downgrade` verificado:** com a autorização do usuário, no Postgres 16 local da sessão na nuvem (banco `ristoapp_dev`, só para o Alembic): `upgrade head` até `76c98ea50f7d`, `downgrade -1` até `b3d81f0c6a27`, `upgrade head` de novo e `alembic check` sem operações. **Schema:** o `pg_dump --schema-only` depois do `downgrade` é igual, linha por linha (1.725 linhas, fora o token aleatório do `\restrict`), ao de um banco novo que subiu só até `b3d81f0c6a27`: as duas tabelas voltam com as mesmas colunas, na mesma ordem, `CHECK`s, chaves e índices. **Dados:** nesse banco de referência, três porções (`separated`, `used`, `stored`) gravadas com as chaves estrangeiras desligadas na sessão; depois do `upgrade`, a `separated` virou `stored`, as outras não mudaram, e o `CHECK` novo recusa uma porção `separated`.
---

> **Revisão 4 (2026-12-05) — `downgrade -1` verificado de novo, com a confirmação do usuário:** verificado em 2026-12-05 no banco do Docker: desceu para `b3d81f0c6a27` recriando as duas tabelas vazias, subiu de novo ao head `76c98ea50f7d`, o `alembic check` saiu sem operações e as porções (2 substituídas, 16 guardadas, 42 usadas) e as 382 linhas do livro ficaram iguais.

## 1. Objetivo

Tirar do sistema o que a série deixou parado: a **reserva** de estoque da OP (decisão 88: a OP não reserva, não bloqueia e não exige saldo) e a **separação** (decisão 101), hoje desativada no app e fora do aparelho. Saem o código, os campos da API que só existiam para elas, o contrato antigo da OP que baixava pela reserva, as tabelas `stock_reservations` e `stock_separations` e o estado `separated` das etiquetas. A série fecha com os docs atualizados.

## 2. Escopo

**Dentro do escopo**

- Backend `inventory`: apagar `services/reservations.py`, `services/separations.py`, `services/production_ledger.py`, `routers/separations.py` e `schemas/separations.py`; levar `StockReference` e `StockShortage` para `services/contract.py` e `PortionNumber` para `schemas/label_uses.py`; tirar das outras peças (`lots`, `items`, `label_uses`, `labels`, `repository`, `errors`, `constants`, `public.py`, `model.py`) o que lia ou escrevia reserva e separação.
- API: saem os campos `reserved_quantity`, `free_quantity`, `reservations`, `unlotted_stored_quantity` e `separated_quantity` do insumo; `separated_quantity` da lista de lotes; `stored_quantity` do lote. O estado `separated` sai do `status` da etiqueta.
- Migração: apaga as duas tabelas, passa as etiquetas `separated` para `stored` e refaz o `CHECK` do `status` sem `separated`.
- Frontend: `movements` deixa de ler os campos de reserva (o diálogo só faz Entrada desde a Transactions 20); `inventory` tira `separated` do enum da etiqueta.
- Testes: apagar os da reserva, da separação e do contrato antigo da OP; reescrever os que só usavam o contrato antigo como preparação; tirar as fixtures `make_reservation`, `make_separation`, `production_scenario`, `separation_routes` e `separate_for`.
- Docs: `SUMMARY` e `CHANGELOG` do `inventory`, `operational`, `production` e `stock-count`; o `PROGRESSO-CONTAGEM-E-ETIQUETA.md`; o `CODEMAP.md` e o `README.md` do módulo, se citarem os arquivos apagados.

**Fora do escopo**

- Dados de demonstração novos: o `scripts/seed_verification.py` já usa só rotas que continuam (conferido) e cobre a verificação no navegador; um seed da contagem fica como sugestão (§7, D8).
- Os componentes de frontend da produção que ficaram sem uso (`PortionChips`, `LeftoverLabelDialog`): a pergunta ao usuário segue em aberto, fora desta spec.
- Linhas do livro-razão gravadas pelo contrato antigo ("Consumo em OP"): ficam, são histórico e continuam lidas pelo histórico e pela origem do lote.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/reservations.py` | remover | Reserva (Inventory 14) |
| `backend/src/modules/inventory/services/separations.py` | remover | Separação (Inventory 18) |
| `backend/src/modules/inventory/services/production_ledger.py` | remover | Contrato antigo da OP (`post_production_completion`, `post_production_loss`), que baixava pela reserva; sem chamador desde a Production 20 |
| `backend/src/modules/inventory/routers/separations.py` | remover | Rotas já desmontadas desde a Operational 09 |
| `backend/src/modules/inventory/schemas/separations.py` | remover | `PortionNumber` vai para `schemas/label_uses.py` |
| `backend/src/modules/inventory/services/contract.py` | alterar | Recebe `StockReference` e `StockShortage` |
| `backend/src/modules/inventory/services/{count_ledger,declared_losses,label_uses,production_output}.py` | alterar | Importam `StockReference` e `StockShortage` de `contract.py` |
| `backend/src/modules/inventory/services/lots.py` | alterar | Alocação sem parte separada: saem `use_separated`, `consume_separated`, `close_separation`, `mark_separated_portions` e o desconto do separado em `plan_reversal`; `check_portioned_lot` sem `SEPARATED`; descarte sem fechar separação; lista de lotes sem `separated_quantity`; lote sem `stored_quantity` |
| `backend/src/modules/inventory/services/items.py` | alterar | `is_newly_created` sem reserva; `build_item_out` sem reservado, livre, separado e "Sem lote guardado" |
| `backend/src/modules/inventory/services/label_uses.py` | alterar | Sem o caso `SEPARATED` e sem descontar o separado na leitura do lote inteiro |
| `backend/src/modules/inventory/services/labels.py` | alterar | Comentário da ordem de travas |
| `backend/src/modules/inventory/database/model.py` | alterar | Saem `ReservationStatus`, `StockReservation`, `SeparationStatus`, `StockSeparation` e `PortionStatus.SEPARATED` |
| `backend/src/modules/inventory/database/repository.py` | alterar | Saem as consultas de reserva e separação |
| `backend/src/modules/inventory/schemas/items.py` | alterar | Sai `ReservationOut` e os campos do §4 |
| `backend/src/modules/inventory/schemas/lots.py` | alterar | Saem `separated_quantity` e `stored_quantity` |
| `backend/src/modules/inventory/schemas/label_uses.py` | alterar | Recebe `PortionNumber` |
| `backend/src/modules/inventory/errors.py`, `constants.py` | alterar | Saem os erros e constantes só da reserva e da separação |
| `backend/src/modules/inventory/public.py` | alterar | Saem as exportações da reserva, da separação e do contrato antigo |
| `backend/src/modules/inventory/README.md` | alterar | Tabela do primeiro nível |
| `backend/src/modules/operational/schemas.py` | alterar | `PortionNumber` continua vindo do `public.py` (sem mudança de import, conferir) |
| `backend/src/main.py` | alterar | Sai o comentário do router desmontado |
| `backend/src/modules/stock_count/services/movement_check.py`, `production/schemas/orders.py`, `production/services/opening.py`, `operational/database/model.py` | alterar | Só comentários que citam reserva ou separação, quando ficarem errados |
| `backend/alembic/versions/<rev>_inventory_drop_reservations_and_separations.py` | criar | §6.6 |
| `backend/tests/...` | remover e alterar | §6.7 |
| `frontend/src/features/movements/schemas/movement.schema.ts` | alterar | Saem `reserved_quantity`, `free_quantity`, `reservations` e `separated_quantity` do insumo |
| `frontend/src/features/movements/components/MovementItemSummary.vue` | alterar | Sai a linha "Reservado para produção · Livre" |
| `frontend/src/features/movements/components/MovementQuantityField.vue` | alterar | Saem o aviso "abaixo do reservado" e o ramo `production_use` do "Tudo" |
| `frontend/src/features/movements/fixtures.ts` e testes | alterar | Sem os campos |
| `frontend/src/features/inventory/schemas/label.schema.ts` (+ teste) | alterar | `portionStatusSchema` sem `separated` |

## 4. Contrato da API

Nenhuma rota nova. As cinco rotas da separação já respondem `404` (Operational 09) e continuam assim, agora sem código.

| Resposta | Sai | Motivo |
|----------|-----|--------|
| Insumo (`GET /inventory/items/{id}` e o que usa `ItemOut`) | `reserved_quantity`, `free_quantity`, `reservations`, `unlotted_stored_quantity`, `separated_quantity` | Decisões 88 e 101; o frontend já não os mostra (Inventory 32 D10), salvo o §6.8 |
| Lista de lotes (`LotListOut`) | `separated_quantity` | Decisão 101 |
| Lote (`LotOut`) | `stored_quantity` | Era saldo − separado; agora é o próprio `balance` |
| Etiqueta (`LotPortionOut.status`, leituras) | o valor `separated` | Nenhuma etiqueta fica nesse estado |

Os demais campos ficam como estão (`expired_quantity`, `unlotted_quantity`, `balance`).

## 5. Schemas

`ItemOut` sem os cinco campos e sem `ReservationOut`. `LotListOut` sem `separated_quantity`; `LotOut` sem `stored_quantity`. `PortionStatus`: `stored`, `used`, `replaced`, `label_pending`.

## 6. Especificação técnica

### 6.1. `services/contract.py`

Recebe, sem mudar, `StockReference` (origem, id e código do documento) e `StockShortage` (item, exigido, disponível), com as docstrings em inglês. `count_ledger.py` (`InsufficientBalanceError` da contagem) continua usando `StockShortage`.

### 6.2. `services/lots.py`

- `_outgoing_parts(..., need, balance_before, order, now)`: as fontes são os lotes em ordem (vencidos primeiro na perda, depois "Sem lote", depois válidos), cada um com o saldo inteiro. Sai o `bool` do trio: devolve `list[Part]`.
- `allocate(...)` sem `use_separated`.
- `plan_reversal`: o disponível de um lote é `lot.balance`; do "Sem lote", `unlotted`.
- `check_portioned_lot`: em estoque = `STORED` e `LABEL_PENDING`.
- `discard_lot`: sem o laço das separações; as etiquetas fora de `USED` e `REPLACED` viram `USED`, como hoje.
- `_list_out(row, portions, now)` sem `separated`; `_cook_list_fields` deixa de tirar `separated_quantity`; o detalhe do lote deixa de montar `stored_quantity`.

### 6.3. `services/items.py`

- `is_newly_created`: só os tipos de linha (`INITIAL_BALANCE`, `REVERSAL`).
- `build_item_out(item, snapshot, in_use, *, show_costs, newly_created, lot_figures=None)`: `unlotted` e `expired` como hoje; saem reservado, livre, separado, "Sem lote guardado" e a lista de reservas.

### 6.4. `services/label_uses.py`

Sai o `case PortionStatus.SEPARATED`. Na leitura do lote inteiro, o limite é `lot.balance` (sem `_separated`).

### 6.5. `database/model.py` e `repository.py`

Saem as quatro classes e o valor do enum. No `repository`, saem: `reserved_by_item`, `active_reservations`, `reservations_of`, `add_reservations`, `settle_reservations`, `has_reservations`, `reference_has_reservations`, `active_reservations_by_item`, `SeparatedFigures`, `separated_figures`, `separated_by_lot`, `active_separations`, `separations_of_portions`, `add_separations` e as consultas de grupos da separação (os nomes exatos conferidos no arquivo).

### 6.6. Migração

`inventory: drop reservations and separations`, depois de `b3d81f0c6a27`:

```python
def upgrade() -> None:
    # The separation never touched the ledger: a separated label is still in the lot balance
    op.execute("UPDATE stock_lot_portions SET status = 'stored' WHERE status = 'separated'")
    op.drop_constraint(op.f("ck_stock_lot_portions_status_valid"), "stock_lot_portions", type_="check")
    op.create_check_constraint(
        op.f("ck_stock_lot_portions_status_valid"), "stock_lot_portions",
        "status IN ('stored', 'used', 'replaced', 'label_pending')",
    )
    op.drop_table("stock_separations")  # its indexes go with it
    op.drop_table("stock_reservations")
```

O `downgrade` recria as duas tabelas vazias, com as colunas, `CHECK`s, chaves e índices das migrações `ac82920afc5f` e `67bb664ff881`, e o `CHECK` da etiqueta com `separated`. Os dados apagados não voltam (dito no docstring). Validação: `upgrade head`, `downgrade -1` com confirmação do usuário, `upgrade head` e `alembic check`, no banco local.

### 6.7. Testes

**Apagar** (o assunto deixa de existir): `test_reservations_api.py`, `test_reservations_public.py`, `test_reservations_concurrency.py`, `test_separations_api.py`, `test_separations_public.py`, `test_separations_concurrency.py`, `test_separations_movements.py`, `test_separations_deactivated.py`, `test_production_ledger_api.py`, `test_production_ledger_public.py` e `test_lots_production_public.py` (lote criado pelo contrato antigo; o novo tem `test_production_output_public.py`).

**Alterar:**

- `test_lot_history.py`: o cenário grava as linhas do contrato antigo direto no banco (Saídas com `reference_*` e alocações por `lots.write_parts`, mais o lote feito por `make_lot` com o `reference_id` da OP), porque o histórico e a origem continuam lendo essas linhas antigas.
- `test_effective_at.py` caso 02: com `post_production_output`.
- `test_lots_allocation.py`, `test_count_ledger_checks.py`, `test_sale_origin_checks.py`: saem os casos da reserva.
- `test_inventory_device_contract.py`, `test_lots_races.py`, `test_lot_labels.py`: saem os casos da separação.
- `test_items_create.py`, `test_cook_reads_api.py`: o formato do insumo e as chaves de estoque sem os campos do §4.
- `tests/modules/operational/test_operational_device_read.py`: sai a separação do cenário e a contagem de reservas; o caso que confere o `404` das rotas da separação no aparelho fica.
- `tests/modules/production/test_orders_create.py`, `test_orders_completion.py`, `test_operational_protected_actions.py`: saem as contagens de `StockReservation` (a tabela não existe).
- `conftest.py` do `inventory`, `production` e `sales`: saem as fixtures do §2; `seed_committed_lot` perde `separated`; `purge_company` deixa de apagar reservas.
- `tests/test_architecture.py`: a lista de exportações do `public.py`.
- Novo `tests/modules/inventory/test_reservation_separation_gone.py` (casos do §10).

### 6.8. Frontend

- `movement.schema.ts`: o insumo do diálogo sem os quatro campos.
- `MovementItemSummary.vue`: sai `hasReservations` e o parágrafo `data-part="reserved"`.
- `MovementQuantityField.vue`: sai `belowReserved` (e onde é mostrado); `takeAll` usa `item.stock`.
- `label.schema.ts`: `z.enum(['label_pending', 'stored', 'used', 'replaced'])`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As etiquetas `separated` voltam para `stored` | A separação nunca mexeu no livro: o separado continua no saldo do lote, e a soma das etiquetas em estoque fecha com ele (decisão 121) |
| D2 | O contrato antigo da OP sai junto | Baixa pela reserva; sem chamador desde a Production 20 |
| D3 | `StockReference` e `StockShortage` vão para `contract.py` | São do contrato, não da reserva; outros módulos usam `StockReference` pelo `public.py`, sem mudança |
| D4 | Os campos saem da API, não ficam zerados | O acordo tira reservado, livre e separado (88, 101); o frontend já os ignora, menos o `movements`, ajustado aqui |
| D5 | A spec mexe no frontend, embora seja de backend | O zod do `movements` exige os campos: tirar da API sem ajustar a tela quebraria o diálogo de Entrada no mesmo commit |
| D6 | O `downgrade` recria as tabelas vazias | Desfaz o schema; os dados apagados não voltam (não há dado real, Sales 20 D1) |
| D7 | Os testes que usavam o contrato antigo só como preparação gravam as linhas antigas direto no banco | O histórico do lote ainda lê essas linhas; o comportamento testado continua o mesmo |
| D8 | Sem seed novo | O seed de verificação já cobre as telas; um seed da contagem seria escopo novo |

## 8. Ajustes em outras specs

- Operational 09 (concluída): nota; a Revisão 2 se cumpre aqui (código e tabelas apagados).
- Inventory 14 e Inventory 18 (concluídas): nota; reserva e separação removidas pela Stock-Count 22.
- Inventory 32 (concluída): nota; a D10 se cumpre, os campos saíram do backend.
- Production 20 (concluída): nota; o contrato antigo da OP foi apagado.

## 9. Critérios de aceite

- [x] Nenhuma referência a `StockReservation`, `StockSeparation`, `ReservationStatus`, `SeparationStatus`, `PortionStatus.SEPARATED`, `reserve_stock`, `post_production_completion` ou `separations` no `backend/src` (busca vazia).
- [x] A migração sobe no banco local e o `alembic check` sai sem operações. O `downgrade -1` foi verificado com a autorização do usuário em 2026-12-04, com schema e dados (Revisão 3), e em 2026-12-05 no banco do Docker (Revisão 4).
- [x] O insumo e o lote saem sem os campos do §4; uma etiqueta `separated` antiga vira `stored` (pelo `UPDATE` da migração; o banco local não tinha nenhuma para exercitar).
- [x] As rotas da separação seguem `404` no app e no aparelho.
- [x] O diálogo de Entrada do `movements` abre com o insumo sem os campos de reserva.
- [x] Suíte completa do backend (`TEST_DB=local uv run pytest`) e do frontend, `vue-tsc`, lint e `check_harness.py` verdes.

## 10. Casos de teste

`tests/modules/inventory/test_reservation_separation_gone.py`:

1. As tabelas `stock_reservations` e `stock_separations` não existem no banco migrado.
2. O `CHECK` da etiqueta recusa `separated` (`IntegrityError` com `ck_stock_lot_portions_status_valid`).
3. O insumo semi-preparado não traz `reserved_quantity`, `free_quantity`, `reservations`, `unlotted_stored_quantity` nem `separated_quantity`; traz `unlotted_quantity` e `expired_quantity`.
4. A lista de lotes não traz `separated_quantity`; o lote não traz `stored_quantity`.
5. `POST /inventory/separations` e `GET /inventory/separations` respondem `404` (app).

Frontend:

6. `movement.schema.test.ts`: o insumo sem os campos de reserva passa no schema.
7. `MovementItemSummary.test.ts`: não há linha de reservado.
8. `label.schema.test.ts`: `separated` é recusado.
