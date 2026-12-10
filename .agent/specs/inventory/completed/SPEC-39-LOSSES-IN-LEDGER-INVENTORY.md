# Inventory 39 — Perda no livro: insumo, lote e vencido; o app do cozinheiro só consulta

> **Revisão 1 (2026-12-06) — implementação:** (1) `Justification` e `PortionNumber` passaram para `schemas/lots.py`, e `label_uses.py` os importa de lá: o `lots.py` importaria do `label_uses.py`, que já importa dele (ciclo). (2) `waste_line` e `CAUSE_LABELS` ficam em `services/ledger.py`, não em `declared_losses.py`: o `lots.py` precisa deles e o `declared_losses.py` chega nele pelo `items.py` (ciclo). (3) `post_order_loss` também grava a perda declarada de cada linha (com a referência da OP e `movement_id`), para a aba de perdas e o relatório seguirem lendo a causa; `declare_losses` fica até a Production 22 trocá-lo. (4) `DeclaredLossRow.can_edit` fica no contrato (a Stock-Count lê o campo) e vale sempre `False`; a Stock-Count 30 decide o destino. (5) Fora do §3, no `inventory`: `repository.py` perde `list_declared_losses`, `get_declared_loss`, `kitchen_lines`, `kitchen_losses` (sem chamador) e ganha `portions_touched_after`; `services/lots.py` ganha `loss_labels_to_restore` e `restore_loss_labels`. (6) A perda do lote inteiro grava a etiqueta única na alocação (`portion_id`), e o estorno repõe as etiquetas que as alocações da linha nomeiam; uma etiqueta que não está `used` ou que teve outra linha depois recusa com `LOSS_REVERSAL_NOT_ALLOWED`. (7) O estorno do descarte é recusado pelo `reason` (`EXPIRED_LOSS_REASON`), como a spec manda; a Inventory 40 precisa lembrar que uma Perda manual com esse mesmo texto digitado também ficaria sem estorno. (8) Testes de outros módulos ajustados: `stock_count/test_declared_losses_view_api.py` e `test_report_api.py` escrevem as linhas de explicação direto no banco (o app não declara mais perda com data passada). (9) `downgrade -1` **não verificado**: recusado pelo classificador da sessão (uma tentativa, com a autorização do usuário no pedido); `upgrade head` e `alembic check` limpos. (10) `DeviceMovementsQuery` e `DEVICE_MOVEMENTS_WINDOW`, do `operational`, ficaram sem uso.

> **Revisão 2 (2026-12-07):** o `downgrade -1` da migração `d9eac3448fcc`, que a Revisão 1 (item 9) deixou não verificado, foi verificado no banco local `ristoapp_dev` (Postgres 16 do sistema, com o `downgrade` autorizado pelo usuário nesta sessão): `upgrade head` → `downgrade -1` (`d9eac3448fcc` → `9e0dff833a45`) → `upgrade head` (de volta a `d9eac3448fcc (head)`), e `alembic check` sem operações novas. O item 9 e a caixa de verificação do fim da spec ficam como estavam, por registro histórico.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-06) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | Inventory 37 (data do estorno) |
| Bloqueia     | Stock-Count 30, Production 22, Inventory 40, Operational 12, Production 23, Operational 13 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 105, 149, 158 a 163 (Revisão 7; revisam a 106 e a 122); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.6 e §5.3; [planejamento do CMV](../../../docs/stock-count/archive/PLANEJAMENTO-CMV.md) §8.1, §15.1 e §15.6; respostas do usuário de 2026-12-06: Q10A (aplicada; alterações no `operational` aprovadas), Q9A (aplicada) |

## 1. Objetivo

A perda passa a **gravar no livro** como `waste` (160). Três caminhos:

1. **Perda pelo insumo** (bruto): causa, justificativa e quantidade, com a data de agora (149). No aparelho, com PIN (Operational 12).
2. **Perda pelo lote** (semi-preparado, 162): na linha do lote, as etiquetas perdidas ou o pote inteiro.
3. **Descarte de vencido** (163): pede justificativa.

Só o admin corrige ou cancela uma perda, **por estorno** (160). No app, o cozinheiro **só consulta** (159): as rotas que gravam recusam o papel dele, e as "Minhas movimentações" saem.

## 2. Escopo

**Dentro do escopo**
- `register_declared_loss` grava a linha `waste` e a perda declarada ligada a ela (`movement_id`); sem `occurred_at`; justificativa obrigatória; recusa sem revelar o saldo.
- `POST /inventory/lots/{lot_id}/losses` (admin e estoquista) e o serviço público para o aparelho.
- Descarte com justificativa; só admin e estoquista no app.
- `waste` estornável pelo admin, com as etiquetas da perda pelo lote de volta (§6.5).
- `post_order_loss` para a Production 22 (158).
- Saem: rotas do app de perda declarada (`POST`, `GET`, `PATCH`, `DELETE /inventory/declared-losses`), a atualização e o cancelamento da perda, e as "Minhas movimentações" (`GET /inventory/my-movements` e a leitura do aparelho).
- Cozinheiro recusado no app em `POST /lots/{id}/discard`, `POST /lots/{id}/losses` e `POST /lots/{id}/label-prints`.

**Fora do escopo**
- Rota do aparelho para a perda pelo lote: Operational 12. A rota do aparelho que já existe para a perda pelo insumo continua e passa a gravar no livro sozinha (mesma função); a do descarte troca o corpo aqui (D6).
- Perda manual do admin em Movimentações: Inventory 40.
- "Ler como perda": caminho futuro (162).
- Cancelamento da OP com perda: Production 22 usa `post_order_loss`; `declare_losses` sai lá.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `StockDeclaredLoss.movement_id` e `lot_id` (§6.1); docstring |
| `backend/alembic/versions/<rev>_inventory_losses_in_ledger.py` | criar | Migração nova (§6.1) |
| `backend/src/modules/inventory/services/declared_losses.py` | alterar | §6.2, §6.6; saem `update_declared_loss`, `cancel_declared_loss`, `list_losses`, `_can_edit` e `_refuse_closed` |
| `backend/src/modules/inventory/services/lots.py` | alterar | `register_lot_loss` (§6.3); `discard_lot` com justificativa (§6.4) |
| `backend/src/modules/inventory/services/movements.py` | alterar | Estorno de `waste` e etiquetas da perda pelo lote (§6.5) |
| `backend/src/modules/inventory/constants.py` | alterar | `REVERSIBLE_TYPES` com `waste`; sai `MY_MOVEMENTS_DAYS` |
| `backend/src/modules/inventory/schemas/declared_losses.py` | alterar | §5; sai `UpdateLossRequest`, `ListLossesQuery`, `DeclaredLossAdminOut` |
| `backend/src/modules/inventory/schemas/lots.py` | alterar | `LotLossRequest`, `DiscardRequest` (§5) |
| `backend/src/modules/inventory/routers/declared_losses.py` | remover | Rotas do app (§2) |
| `backend/src/modules/inventory/routers/lots.py` | alterar | `POST /lots/{id}/losses`; descarte com corpo; `InventoryWriterContext` em descarte, perda e reimpressão |
| `backend/src/modules/inventory/routers/kitchen_movements.py`, `services/kitchen_movements.py`, `schemas/kitchen_movements.py` | remover | "Minhas movimentações" (159) |
| `backend/src/modules/inventory/errors.py` | alterar | Erros de §4 |
| `backend/src/modules/inventory/public.py` | alterar | Entram `register_lot_loss`, `post_order_loss`, `OrderLoss`, `LotLossRequest`, `DiscardRequest`; saem `update_declared_loss`, `cancel_declared_loss`, `UpdateLossRequest`, `list_kitchen_movements`, `KitchenMovementOut` |
| `backend/src/modules/inventory/README.md` | alterar | Linhas de `routers/`, `services/` e `schemas/` |
| `backend/src/main.py` | alterar | Saem os routers de perda declarada e de "Minhas movimentações" do `inventory` |
| `backend/src/modules/operational/routers/protected.py` | alterar (chamador) | Saem `PATCH /inventory/declared-losses/{id}` e `POST .../cancellation` do aparelho, que chamavam as funções removidas |
| `backend/src/modules/operational/routers/reading.py` | alterar (chamador) | Sai `GET /operational/inventory/kitchen-movements` |
| `backend/src/modules/operational/routers/protected.py` (`discard_lot`) | alterar (chamador) | Corpo `_protected_body(inventory.DiscardRequest)`: a justificativa vai junto do operador e do PIN; sai `_NoFields`, sem uso |
| `backend/tests/modules/inventory/test_losses_ledger.py` | criar | §10, casos 01 a 12 |
| `backend/tests/modules/inventory/test_lot_losses.py` | criar | §10, casos 13 a 22 |
| `backend/tests/modules/inventory/test_discard_justification.py` | criar | §10, casos 23 a 26 |
| `backend/tests/modules/inventory/test_cook_app_read_only.py` | criar | §10, casos 27 a 29 |
| `backend/tests/modules/inventory/test_declared_losses_api.py` | alterar | Os casos das rotas do app e da edição pelo autor saem; os de registro viram os de §10 |
| `backend/tests/modules/inventory/test_cook_reads_api.py` | alterar | Saem os casos de "Minhas movimentações" e do cozinheiro descartando no app |
| `backend/tests/modules/inventory/test_lots_api.py`, `test_lots_races.py` | alterar | Descarte com `justification`; cozinheiro com `403` |
| `backend/tests/modules/operational/test_operational_losses_movements.py`, `test_operational_protected_actions.py` | alterar | Saem a correção, o cancelamento da perda e as movimentações do aparelho; o descarte do aparelho manda a justificativa |
| `backend/tests/test_architecture.py` | alterar | Contrato do `inventory` |

**Testes existentes que quebram:** os da perda declarada pelo app (rotas removidas), de edição e cancelamento pelo autor (decisão 106 revista), de "Minhas movimentações" (app e aparelho), do descarte sem corpo e do cozinheiro descartando no app. Conferir com `grep -rn "declared-losses\|my-movements\|kitchen-movements\|/discard" backend/tests`.

## 4. Contrato da API

Prefixo `/api/v1/inventory`, sem cache.

> **Contrato aprovado (Q9A, 2026-12-06):** as mudanças de contrato desta seção estão aprovadas pelo usuário, como listadas na tabela "Endpoints da série" do índice do `stock-count`.

| Rota | Papéis | Corpo | Resposta | Erros |
|------|--------|-------|----------|-------|
| `POST /lots/{lot_id}/losses` | admin, estoquista | `LotLossRequest` | `200` `AnyLotOut` | `404 LOT_NOT_FOUND`; `409 LOT_DEPLETED`; `409 LOT_EXPIRED_USE_DISCARD` ("Lote vencido: use Descartar vencido."); `422 LOT_LOSS_PORTIONS_INVALID` (porção que não existe, repetida, fora de estoque, ou porções num lote inteiro); `422 VALIDATION_ERROR` |
| `POST /lots/{lot_id}/discard` | admin, estoquista | `DiscardRequest` | `200` `AnyLotOut` | Os de hoje; `422` sem justificativa |
| `POST /lots/{lot_id}/label-prints` | admin, estoquista | Como hoje | Como hoje | Cozinheiro: `403 FORBIDDEN_ROLE` |
| `POST /movements/{id}/reversal` | admin | Como hoje | Como hoje | `waste` passa a ser estornável (§6.5); descarte de vencido não (`409 MOVEMENT_NOT_REVERSIBLE`) |
| `POST`, `GET`, `PATCH`, `DELETE /declared-losses` | — | — | **Removidas** | — |
| `GET /my-movements` | — | — | **Removida** (159) | — |

Pelo aparelho (Operational 12 e a rota que já existe), a perda pelo insumo responde também:

| Código | Status | Mensagem (tela) |
|--------|--------|-----------------|
| `LOSS_EXCEEDS_STOCK` | 409 | "A quantidade é maior que o estoque registrado. Confira a quantidade ou avise o responsável." (sem o saldo, 122) |
| `LOSS_SEMI_BY_LOT` | 422 | "Perda de semi-preparado é registrada na tela de lotes." |

## 5. Schemas

`Justification` e `PortionNumber` são os tipos que já existem em `schemas/label_uses.py` (10 a `MOVEMENT_REASON_MAX_LENGTH` caracteres, sem espaços nas pontas; porção de 1 a 1000), importados de lá.

```python
class DeclareLossRequest(BaseModel):
    """A loss of a raw item, written to the ledger now (count decisions 149 and 160)."""

    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: MovementQuantity
    unit: Unit
    cause: LossCause
    justification: Justification


class LotLossRequest(BaseModel):
    """Count decision 162: the labels lost, or the whole pot of a whole lot (no portion numbers)."""

    model_config = ConfigDict(extra="forbid")

    cause: LossCause
    justification: Justification
    portion_numbers: Annotated[list[PortionNumber], Field(max_length=1000)] = []


class DiscardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    justification: Justification  # count decision 163


class DeclaredLossOut(BaseModel):
    id: uuid.UUID
    item: LossItemOut
    lot: LotRefOut | None  # the lot of a lot loss
    quantity: Decimal  # as typed, 3 places
    unit: Unit
    cause: LossCause
    justification: str
    actor_name: str
    movement_id: uuid.UUID
    created_at: datetime
```

## 6. Especificação técnica

### 6.1. Model e migração

`stock_declared_losses` ganha `movement_id` (FK `stock_movements`, `RESTRICT`, único, nulo) e `lot_id` (FK `stock_lots`, `RESTRICT`, nulo). As linhas antigas ficam com os dois nulos: eram só explicação, sem linha no livro. A coluna `notes` guarda a justificativa. `occurred_at` passa a ser sempre o momento da gravação. `downgrade`: tira as duas colunas.

### 6.2. Perda pelo insumo

```python
async def register_declared_loss(
    session: AsyncSession, ctx: SecurityContext, payload: DeclareLossRequest, *, device_id: uuid.UUID | None = None
) -> DeclaredLossOut:
    """Count decisions 159 and 160: a waste line now, at the average cost of the moment, and the
    declared loss linked to it. Refuses without telling the balance (122). Commits, as today."""
```

- Trava o item. Semi-preparado: `LOSS_SEMI_BY_LOT`. Inativo é aceito (pode ter saldo, 150).
- Quantidade na base maior que o saldo: `LOSS_EXCEEDS_STOCK`, sem o número.
- Linha `waste` com `reason` = rótulo da causa ("Estragou", "Queda ou quebra", "Contaminação", "Erro de preparo", "Outro"), `notes` = justificativa, custo médio do momento, `effective_at` = agora, `device_id` do aparelho.

### 6.3. Perda pelo lote (162)

`register_lot_loss(session, ctx, lot_id, payload, *, device_id=None)`: trava item e lote (ordem da decisão 20).
- Lote esgotado: `LOT_DEPLETED`. Vencido: `LOT_EXPIRED_USE_DISCARD` (o vencido tem o descarte, 163).
- Lote porcionado: `portion_numbers` obrigatório; cada porção em estoque (guardada ou sem impressão confirmada, 121). Sai a soma das porções, cada uma com a sua parte (`write_parts(..., portion_id=...)`), e elas ficam `USED`.
- Lote inteiro: `portion_numbers` vazio; sai o saldo inteiro do lote (o pote acabou, 153) e a etiqueta fica `USED`.
- Uma linha `waste` e uma perda declarada com `lot_id`. `check_portioned_lot` no fim. Faz o commit, como `discard_lot`, e devolve `LotOut` ou `LotCookOut` conforme o papel (`AnyLotOut`).

### 6.4. Descarte com justificativa (163)

`discard_lot(session, ctx, lot_id, payload: DiscardRequest, *, device_id=None)`: como hoje, com `notes` = justificativa na linha. A confirmação é da tela.

### 6.5. Estorno de perda (160)

- `REVERSIBLE_TYPES = {"purchase", "waste"}` (a Inventory 40 acrescenta os demais).
- Linha `waste` sem origem: estornável pelo admin, com a data da Inventory 37 (148).
- Perda pelo lote: as partes da linha que têm `portion_id` voltam a `STORED`; porção que não está mais `USED` por esta linha recusa com `409 LOSS_REVERSAL_NOT_ALLOWED` ("Uma etiqueta desta perda já foi usada de novo."). Lote inteiro: a etiqueta volta a `STORED` com o saldo.
- Descarte de vencido (`reason` = `EXPIRED_LOSS_REASON`): não estornável (D3).
- Linha com origem (`production`, da OP cancelada com perda): continua recusada (decisão 25 da produção).

### 6.6. Perda da OP cancelada (158)

```python
@dataclass(frozen=True, slots=True)
class OrderLoss:
    written: list[LossLine]  # what left, item by item, up to its balance
    short: list[LossLine]  # what the ledger did not have: the screen warns the cook
    value: Decimal  # R$ of the written lines, positive


async def post_order_loss(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    lines: Sequence[LossLine],
    *,
    cause: LossCause,
    justification: str,
    device_id: uuid.UUID | None = None,
) -> OrderLoss:
    """Count decision 158: each raw item leaves as a loss up to the balance it has, with the
    reference of the order. Never commits."""
```

### 6.7. O app do cozinheiro só consulta (159)

Descarte, perda pelo lote e reimpressão de etiquetas passam a `InventoryWriterContext`. A leitura de etiqueta é da Inventory 38. A busca de insumos (`GET /items`) continua devolvendo `ItemCookOut` (nome e unidade) ao cozinheiro.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A perda declarada fica como registro da causa e da justificativa, ligada à linha `waste` | A causa é lista fechada (105) e não cabe no `reason` livre do livro; o relatório e o histórico leem a causa |
| D2 | Perda pelo insumo só de bruto; semi pela tela de lotes; semi "Sem lote" só pelo ajuste do admin (Inventory 40) | 159 (linha do insumo) e 162 (linha do lote); o cozinheiro não vê saldo |
| D3 | Descarte de vencido não é estornável | O lote venceu: devolver o saldo só levaria a outro descarte. Erro de descarte é raro e o admin tem o ajuste |
| D4 | Lote vencido recusa a perda pelo lote e aponta o descarte | 163 deu ao vencido um botão próprio |
| D5 | Sem mostrar o saldo ao recusar a perda do cozinheiro | 122 e 159: o cozinheiro não vê quantidade em estoque |
| D6 | O descarte do aparelho troca o corpo nesta spec | A função do `inventory` muda de assinatura; o chamador acompanha no mesmo commit, e a suíte fica verde |

## 8. Ajustes em outras specs

- **Inventory 29** (concluída): nota de revisão "a perda declarada grava no livro e só o admin corrige, por estorno (Inventory 39; decisões 160 e 106 revista)".
- **Inventory 33** (concluída): nota de revisão "'Minhas movimentações' e as movimentações do aparelho saem (159)".
- **Operational 09** (concluída): nota de revisão "saem a correção e o cancelamento da perda e as movimentações do aparelho (Inventory 39)".

## 9. Critérios de aceite

- [x] A perda pelo insumo grava `waste` agora, com causa e justificativa, e a perda declarada ligada a ela.
- [x] A recusa do cozinheiro não mostra o saldo; semi-preparado é recusado na perda pelo insumo.
- [x] A perda pelo lote baixa as porções escolhidas ou o pote inteiro; lote vencido aponta o descarte.
- [x] O descarte pede justificativa.
- [x] O admin estorna perda pelo insumo e pelo lote (etiquetas de volta), com a data da Inventory 37; o descarte não se estorna.
- [x] `post_order_loss` grava até o saldo e devolve o que faltou.
- [x] Cozinheiro recebe `403` no app em descarte, perda pelo lote e reimpressão; as rotas removidas respondem `404`.
- [x] Migração sobe (`upgrade head` e `alembic check` limpos); suíte completa e `check_harness.py` verdes.
- [ ] `downgrade -1` **não verificado** (recusado pelo classificador da sessão; Revisão 1, item 9).

## 10. Casos de teste

**`tests/modules/inventory/test_losses_ledger.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Perda de 2 kg de tomate (média R$ 8,00/kg), causa "Estragou" | Linha `waste` −2 kg, −R$ 16,00, `reason` "Estragou", `notes` = justificativa, `effective_at` ≈ agora; perda declarada com `movement_id` |
| 02 | Justificativa com 9 caracteres; sem justificativa | `422` |
| 03 | `occurred_at` no corpo | `422` (`extra="forbid"`) |
| 04 | Quantidade maior que o saldo | `409 LOSS_EXCEEDS_STOCK`, mensagem sem número; nada gravado |
| 05 | Insumo semi-preparado | `422 LOSS_SEMI_BY_LOT` |
| 06 | Insumo inativo com saldo | Gravada |
| 07 | Admin estorna a perda do caso 01 | Linha `reversal` +2 kg; saldo de volta |
| 08 | Estorno da perda depois de contagem validada que mediu o insumo | `effective_at` do estorno = agora (148) |
| 09 | `post_order_loss` com 5 kg de tomate e 2 kg de saldo | `written` 2 kg, `short` 3 kg; uma linha `waste` de −2 kg com a referência da OP |
| 10 | `post_order_loss` com saldo zero | `written` vazio, `short` com tudo, nenhuma linha |
| 11 | Estorno de linha `waste` com origem `production` | `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` |
| 12 | Outra empresa (item) | `404 ITEM_NOT_FOUND` |

**`tests/modules/inventory/test_lot_losses.py`**

| # | Caso | Esperado |
|---|------|----------|
| 13 | Lote de 10 porções de 0,5 kg; perda das porções 3 e 7 | `waste` −1 kg com partes por porção; porções `USED`; saldo do lote 4 kg = soma das guardadas |
| 14 | Lote inteiro de 5 kg; perda sem porções | `waste` −5 kg; etiqueta `USED`; lote esgotado |
| 15 | Porções num lote inteiro; sem porções num porcionado | `422 LOT_LOSS_PORTIONS_INVALID` |
| 16 | Porção já usada, repetida ou que não existe | `422 LOT_LOSS_PORTIONS_INVALID` |
| 17 | Porção sem impressão confirmada | Aceita (121) |
| 18 | Lote vencido | `409 LOT_EXPIRED_USE_DISCARD` |
| 19 | Lote esgotado | `409 LOT_DEPLETED` |
| 20 | Admin estorna a perda do caso 13 | Porções 3 e 7 `STORED`; saldo 5 kg |
| 21 | Estorno do caso 13 depois de a porção 3 ser lida de novo (estornada a leitura e lida outra vez) | `409 LOSS_REVERSAL_NOT_ALLOWED` |
| 22 | Duas perdas do mesmo lote em paralelo pedindo a mesma porção | Uma grava, a outra `422 LOT_LOSS_PORTIONS_INVALID` (item e lote travados) |

**`tests/modules/inventory/test_discard_justification.py`**

| # | Caso | Esperado |
|---|------|----------|
| 23 | Descarte de vencido com justificativa | `waste` com `notes` = justificativa |
| 24 | Descarte sem corpo ou com justificativa curta | `422` |
| 25 | Estorno do descarte | `409 MOVEMENT_NOT_REVERSIBLE` |
| 26 | Estoquista descarta | `200` |

**`tests/modules/inventory/test_cook_app_read_only.py`**

| # | Caso | Esperado |
|---|------|----------|
| 27 | Cozinheiro no app: descarte, perda pelo lote, reimpressão | `403 FORBIDDEN_ROLE`, nada gravado |
| 28 | Cozinheiro: `GET /items` e `GET /items/{id}` | `200` com `ItemCookOut` (nome e unidade, sem saldo) |
| 29 | `POST`, `GET`, `PATCH`, `DELETE /declared-losses` e `GET /my-movements` | `404` (rotas removidas) |
