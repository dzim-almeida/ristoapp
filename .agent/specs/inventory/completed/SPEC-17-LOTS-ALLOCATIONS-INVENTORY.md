# Inventory 17 — Lotes, porções e alocações

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 16 |
| Bloqueia     | Inventory 18, Production 07, Inventory 19, Inventory 20 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 43 a 51, 54, 58, 66, 69, 70, 71, 81; anexo A (medição); [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 3; frames `533-2` e `535-2` ([`figma/LINKS.md`](../../../docs/production/figma/LINKS.md)) |

> **Revisão 6 (2026-12-07) — [Production 22](../../production/completed/SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md):** a validade do lote é só pelo modo de conservação (`produced_at + shelf_life_hours`; decisão 156): `create_lot` perde o parâmetro `consumed` e nenhum lote novo é limitado por outro nem nasce com "origem não informada". As colunas `limited_by_lot_id`, `origin_unlotted` e `origin_corrected` ficam para os lotes antigos.

> **Revisão 5 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 33](./SPEC-33-COOK-READS-MOVEMENTS-INVENTORY.md) dá ao cozinheiro um schema de lote sem saldo.

> **Revisão 4 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 31](./SPEC-31-PRODUCTION-OUTPUT-INVENTORY.md) cria `post_production_output`, que substitui `post_production_completion` na Production 20; `origin_unlotted` passa a querer dizer "origem não informada".

---

> **Revisão 1 (2026-11-05) — implementação:** (1) **Contrato para a produção (decisão 93 C):** o `public.py` exporta também `LotInfo`, `LotRef`, `ReferenceAllocation`, `get_lots(lot_ids)` e `get_reference_allocations(reference_ids)`, e os schemas `LotStatus`, `LotModeOut` e `LotRefOut`, para a Production 07 montar o lote e os lotes consumidos sem mexer no `inventory`. (2) **Soma dos lotes ≤ saldo do insumo (decisão 93 B):** conferida no serviço a cada alocação (`InventoryContractError`) e por `assert_lot_invariants`, sem gatilho. (3) `stock_movements.lot_id` e `stock_lot_portions.parent_id` ficam com a FK padrão (`NO ACTION`, conferida no fim do comando) em vez de `RESTRICT`: a exclusão do insumo remove lançamentos, lotes e porções no mesmo comando; com `RESTRICT` a cascata falha conforme a ordem. (4) A Saída da OP de semi-preparado conta como disponível o saldo sem o vencido (`InsufficientStockError` com esse disponível). (5) `InventoryContractError` passou para `services/contract.py` (reexportado por `semi_prepared.py` e pelo `public.py`), para `lots.py` não formar ciclo de import. (6) As alocações de um lançamento empatam em `created_at` dentro da transação: a ordem de leitura não é a de gravação, e os testes comparam as alocações ordenadas. (7) "Sobra" de outra porção: "Sobra da Porção 2", "Sobra do Restante", "Sobra do Lote inteiro". **Testes que mudaram (o §3 dizia nenhum):** `test_item_models.py` (`TRUNCATE stock_movements CASCADE`: a FK das alocações barraria o `TRUNCATE` antes do gatilho) e `test_items_create.py` (o `ItemOut` comparado inteiro ganha `unlotted_quantity` e `expired_quantity`). Fora da lista: fixtures `make_lot` e `add_unlotted` e `assert_lot_invariants` no `conftest.py`. **Anexo A:** os índices criados são os da decisão 50 e as consultas (`lots_with_balance`, `lot_figures_by_item`, `list_lots`, `allocations_of_movements`) usam as colunas e filtros deles; o plano com volume real não foi medido de novo nesta sessão.

> **Revisão 2 (2026-11-05) — Inventory 18:** a alocação das movimentações manuais tira só do guardado de cada lote e do "Sem lote" guardado; as linhas da OP com `use_separated` tiram do separado (Saída) ou do separado primeiro (perda). O descarte lança guardado e separado juntos, fecha as separações como `lost` e marca as porções restantes como Usadas. `LotListOut.separated_quantity`, `LotOut.stored_quantity` e `ItemOut.separated_quantity`; `LotAllocationInfo.portions_label` (entradas do separado).

> **Revisão 3 (2026-11-05) — concorrência provada:** o caso 41 falha com as travas desligadas (o mesmo saldo do lote sai duas vezes) e passa com elas; a trava do insumo é a proteção, a dos lotes sozinha não basta. Testes de corrida novos em `test_lots_races.py` (dois descartes; separação × Saída com lote; duas devoluções; duas perdas por validade), cada um provado sem as travas. Eles acharam um bug: `get_lot`, `lots_with_balance`, `active_separations`, `portions_for_update` e `get_conservation_mode` com trava devolviam o objeto já carregado na sessão, com valores de antes da espera; passaram a usar `populate_existing` (aprendizado `_shared/learn/2026-11-05-for-update-returns-stale-identity-map.md`).

## 1. Objetivo

Dar ao insumo semi-preparado **lotes com saldo próprio e validade**, e ao livro-razão o registro de **quais lotes cada lançamento tocou**:

1. a Entrada de produção cria um lote com o código da OP, a validade calculada e as porções (decisões 43, 46 e 54);
2. toda saída do semi-preparado tira dos lotes numa ordem fixa (decisão 66), sem pedir o lote;
3. o "Sem lote" é sempre o saldo do insumo menos a soma dos lotes (decisão 45);
4. o vencido não sai por Saída, não conta no saldo livre e pode ser descartado (decisões 69 e 70);
5. o estorno devolve aos mesmos lotes (decisão 71);
6. lista, cards, detalhe e busca por código dos lotes, para as telas.

## 2. Escopo

**Dentro do escopo**
- Tabelas `stock_lots`, `stock_lot_portions` e `stock_lot_allocations`; FK de `stock_movements.lot_id`.
- Alocação em todo lançamento de insumo semi-preparado: Saída, Perda, Ajuste (manual e da OP), Entrada de produção, saldo inicial, estorno.
- Ordem automática da decisão 66; recusa `EXPIRED_STOCK_ONLY`.
- Saldo livre sem o vencido (decisão 70) em `get_free_stock`, na Saída manual e no `ItemOut`.
- `post_production_completion` cria o lote (com validade pelo menor prazo e marca "Origem sem lote") e devolve os dados dele.
- Rotas `GET /lots`, `GET /lots/summary`, `GET /lots/by-code`, `GET /lots/{lot_id}`, `POST /lots/{lot_id}/discard`.

**Fora do escopo**
- Separado e guardado, devolução, perda por validade do separado: Inventory 18 (aqui todo o saldo do lote é "guardado").
- Lote informado na Saída e no Ajuste positivo: Transactions 13.
- Regras da OP (prazos copiados, separado obrigatório, porcionamento validado): Production 07.
- Etiquetas, impressões e histórico do lote: Inventory 19.
- Telas: Production 08 e Inventory 20.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `LotPortionKind`, `PortionStatus`, `StockLot`, `StockLotPortion`, `StockLotAllocation`; FK em `StockMovement.lot_id` (§6.1) |
| `backend/alembic/versions/<rev>_inventory_create_lots_and_allocations.py` | criar | Tabelas, índices da decisão 50, gatilhos e FK (§6.2) |
| `backend/src/modules/inventory/constants.py` | alterar | `EXPIRING_SOON_HOURS = 24`, `LOT_SEARCH_MAX_LENGTH = 120` |
| `backend/src/modules/inventory/database/repository.py` | alterar | Consultas da §6.3 |
| `backend/src/modules/inventory/services/lots.py` | criar | Situação, alocação, criação do lote, leitura e descarte (§6.4 a §6.8) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `create_movement` e `reverse_movement` alocam; Saída confere o livre sem vencido (§6.5, §6.7) |
| `backend/src/modules/inventory/services/items.py` | alterar | `add_initial_balance` aloca no "Sem lote"; `build_item_out` com os campos novos (§5) |
| `backend/src/modules/inventory/services/reservations.py` | alterar | `get_free_stock` e `reserve_stock` descontam o vencido (decisão 70) |
| `backend/src/modules/inventory/services/production_ledger.py` | alterar | Linhas da OP alocam; `post_production_completion` recebe `LotRequest` e cria o lote (§6.6) |
| `backend/src/modules/inventory/schemas/lots.py` | criar | Schemas da §5 |
| `backend/src/modules/inventory/schemas/items.py` | alterar | `ItemOut` com `unlotted_quantity` e `expired_quantity` |
| `backend/src/modules/inventory/routers/lots.py` | criar | Rotas da §4 |
| `backend/src/modules/inventory/errors.py` | alterar | Fábricas da §4.3 |
| `backend/src/modules/inventory/public.py` | alterar | `LotRequest`, `PortioningKind`, `CreatedLot`, `LotAllocationInfo`; `ProductionPosting.lot` (§6.6) |
| `backend/src/modules/inventory/services/conservation_modes.py` | alterar | Excluir modo usado por lote → `CONSERVATION_MODE_IN_USE` (Inventory 16 §6.5) |
| `backend/src/main.py` | alterar | `include_router` do router de lotes |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` |
| `backend/tests/modules/inventory/conftest.py` | alterar | `make_lot` (lote com porções e Entrada alocada) e `assert_lot_invariants` |
| `backend/tests/modules/inventory/test_lots_allocation.py` | criar | Casos 01 a 18 |
| `backend/tests/modules/inventory/test_lots_api.py` | criar | Casos 19 a 32 |
| `backend/tests/modules/inventory/test_lots_production_public.py` | criar | Casos 33 a 40 |
| `backend/tests/modules/inventory/test_lots_concurrency.py` | criar | Caso 41 |
| `.agent/rules/backend-architecture.md` | alterar | §4: contrato do `inventory` com lotes |

Conferido no código:
- Toda linha entra por `ledger.append` com o insumo travado (`services/ledger.py`); a alocação acontece logo depois do `append`, na mesma transação e com a mesma trava (§6.5).
- `create_movement` (`services/movements.py`) confere `INSUFFICIENT_STOCK` contra o físico e, na Saída, `INSUFFICIENT_FREE_STOCK` contra o livre; a conta do livre ganha o vencido.
- `reverse_movement` recusa lançamento com `origin` (`PRODUCTION_MOVEMENT_NOT_REVERSIBLE`); os estornos manuais passam a devolver pelas alocações.
- `post_production_completion` e `post_production_loss` (`services/production_ledger.py`) escrevem Saídas, Perdas e a Entrada de produção; ganham a alocação. A assinatura de `post_production_completion` muda (§6.6): o único chamador é `production/services/closing.py`, que passa `lot=None` até a Production 07.
- `stock_movements` tem os gatilhos `stock_movements_no_update`, `stock_movements_no_truncate` e `stock_movements_delete_only_by_item_cascade` (migração `405ad29d39af`); as alocações repetem o desenho.
- `stock_movements.lot_id` existe sem FK e está vazio em todas as linhas: a FK entra sem preenchimento.
- **Testes que mudam:** nenhum de expectativa. Insumo bruto não ganha alocação; o semi-preparado de `production_scenario` e do `kitchen` ganha alocações no "Sem lote". `test_production_ledger_public.py` chama `post_production_completion` sem `lot` (continua válido). Os que comparam o conjunto de chaves do `ItemOut`: nenhum (conferido na Inventory 14).

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Leitura para todos os papéis; lote não mostra valores em R$ (PDF §8).

### 4.1. Rotas

| Método e rota | Papéis | Sucesso | Corpo |
|---------------|--------|---------|-------|
| `GET /lots` | todos | `200` | `PaginatedResponse[LotListOut]`; `ListLotsQuery` |
| `GET /lots/summary` | todos | `200` | `SuccessResponse[LotsSummaryOut]` |
| `GET /lots/by-code` | todos | `200` | `SuccessResponse[LotOut]`; query `code` (`OP-2026-084`) |
| `GET /lots/{lot_id}` | todos | `200` | `SuccessResponse[LotOut]` |
| `POST /lots/{lot_id}/discard` | todos | `200` | `SuccessResponse[LotOut]`; corpo vazio (decisão 69) |

`/lots/summary` e `/lots/by-code` antes de `/lots/{lot_id}`.

### 4.2. Mudanças em rotas existentes

| Rota | Mudança |
|------|---------|
| `GET /items/{item_id}` e escritas que devolvem `ItemOut` | `unlotted_quantity` e `expired_quantity` (semi-preparado; `null` no bruto); `free_quantity` desconta o vencido |
| `POST /movements` (semi-preparado) | Aloca pela ordem da decisão 66. Saída com saldo válido insuficiente e o vencido cobrindo a falta → `409 EXPIRED_STOCK_ONLY`. Saída acima do livre (sem vencido) → `409 INSUFFICIENT_FREE_STOCK` |
| `POST /movements/{movement_id}/reversal` | Devolve aos mesmos lotes |

### 4.3. Erros

| Código | Status | Campo | Mensagem |
|--------|--------|-------|----------|
| `LOT_NOT_FOUND` | 404 | — | "Lote não encontrado." |
| `LOT_NOT_EXPIRED` | 409 | — | "Só lote vencido pode ser descartado por aqui. Para outra perda, use Movimentações." |
| `LOT_DEPLETED` | 409 | — | "Este lote não tem saldo." |
| `EXPIRED_STOCK_ONLY` | 409 | `quantity` | "Só 1 kg válido. 2 kg estão vencidos: descarte antes de usar." |

## 5. Schemas

```python
class LotStatus(StrEnum):  # computed on read (decision 58)
    VALID = "valid"
    EXPIRING = "expiring"  # less than 24 h
    EXPIRED = "expired"
    DEPLETED = "depleted"  # balance zero; wins over the others


class PortioningKind(StrEnum):
    WHOLE = "whole"  # "Lote inteiro": one label
    PORTIONS = "portions"


class LotPortionKind(StrEnum):
    WHOLE = "whole"
    PORTION = "portion"
    REMAINDER = "remainder"  # "Restante"
    LEFTOVER = "leftover"  # "Sobra da Porção 2" (Inventory 18)


class PortionStatus(StrEnum):
    STORED = "stored"  # "Guardada"; the others come with Inventory 18
    SEPARATED = "separated"
    USED = "used"
    REPLACED = "replaced"
    LABEL_PENDING = "label_pending"


class ListLotsQuery(PaginationParams):
    search: LotSearch = None  # item name (without accents) or lot code
    status: LotStatus | None = None
    category_id: uuid.UUID | None = None
    item_id: uuid.UUID | None = None
    # Order: expires_at ascending, then produced_at, then code (PVPS, "Ordenado por validade")


class LotItemOut(BaseModel):
    id: uuid.UUID
    name: str
    category_name: str
    unit: Unit  # display unit of the item


class LotModeOut(BaseModel):
    name: str  # copied at completion (decision 52)
    temperature_range: str
    shelf_life: ShelfLifeOut  # the period of the mode chosen


class LotListOut(BaseModel):
    id: uuid.UUID
    code: str  # "OP-2026-084" (decision 43)
    item: LotItemOut
    produced_at: datetime
    expires_at: datetime
    status: LotStatus
    conservation_mode: LotModeOut
    initial_quantity: Decimal  # display unit, 3 places ("de 10 kg")
    balance: Decimal  # display unit, 3 places
    label_count: int  # "5 potes"
    limited_by_shorter_expiry: bool  # "Menor prazo" (decision 54)
    created_by_name: str  # "Responsável": who completed the order


class LotPortionOut(BaseModel):
    id: uuid.UUID
    number: int
    kind: LotPortionKind
    label: str  # "Porção 2 de 4", "Restante", "Lote inteiro", "Sobra da Porção 3"
    quantity: Decimal  # display unit
    status: PortionStatus


class LotOut(LotListOut):
    reference_id: uuid.UUID  # the production order (link)
    portioning: PortioningKind
    portion_quantity: Decimal | None  # display unit
    portion_count: int | None
    remainder_quantity: Decimal | None
    origin_unlotted: bool  # "Origem sem lote" (decision 54)
    limited_by: LotRefOut | None  # the consumed lot that set the expiry
    portions: list[LotPortionOut]  # by number


class LotRefOut(BaseModel):
    id: uuid.UUID
    code: str
    item_name: str
    expires_at: datetime


class LotsSummaryOut(BaseModel):
    valid_count: int  # with balance, not expired
    expiring_count: int  # with balance, expires in less than 24 h
    expired_with_balance_count: int
    unlotted_items_count: int  # semi-prepared items with "Sem lote" > 0 (decision 49)


class ItemOut(BaseModel):
    ...  # unchanged fields
    unlotted_quantity: Decimal | None  # semi-prepared only; display unit
    expired_quantity: Decimal | None  # semi-prepared only; display unit
```

`label_count` conta porções, restante e sobras (não substituídas); "Lote inteiro" conta 1.

## 6. Especificação técnica

### 6.1. Models

```python
class StockLot(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """One per completed production order (decision 43). Balance kept in the row (decision 44)."""

    __tablename__ = "stock_lots"
    __table_args__ = (
        UniqueConstraint("company_id", "code", name="uq_stock_lots_company_code"),
        UniqueConstraint("company_id", "reference_id", name="uq_stock_lots_company_reference"),
        CheckConstraint("balance >= 0", name="balance_not_negative"),
        CheckConstraint("initial_quantity > 0", name="initial_positive"),
        CheckConstraint("expires_at > produced_at", name="expiry_after_production"),
        CheckConstraint("portioning IN ('whole', 'portions')", name="portioning_valid"),
        Index("ix_stock_lots_pvps", "company_id", "item_id", "expires_at", postgresql_where=text("balance > 0")),
        Index("ix_stock_lots_company_expires", "company_id", "expires_at"),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(REFERENCE_CODE_MAX_LENGTH), nullable=False)
    origin: Mapped[str] = mapped_column(String(20), nullable=False)  # StockOrigin
    reference_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    conservation_mode_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conservation_modes.id", ondelete="RESTRICT"), nullable=False)
    conservation_mode_name: Mapped[str] = mapped_column(String(CONSERVATION_MODE_NAME_MAX_LENGTH), nullable=False)
    temperature_range: Mapped[str] = mapped_column(String(TEMPERATURE_RANGE_MAX_LENGTH), nullable=False)
    shelf_life_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    produced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    limited_by_lot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lots.id", ondelete="SET NULL"))
    origin_unlotted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    initial_quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit
    balance: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit
    portioning: Mapped[str] = mapped_column(String(10), nullable=False)
    portion_quantity: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))  # base unit
    portion_count: Mapped[int | None] = mapped_column(Integer)
    remainder_quantity: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)


class StockLotPortion(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, Base):
    """A label of the lot; no balance of its own (decision 46)."""

    __tablename__ = "stock_lot_portions"
    __table_args__ = (
        UniqueConstraint("lot_id", "number", name="uq_stock_lot_portions_number"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint(f"kind IN ({_values(LotPortionKind)})", name="kind_valid"),
        CheckConstraint(f"status IN ({_values(PortionStatus)})", name="status_valid"),
    )

    lot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"), nullable=False, index=True)
    number: Mapped[int] = mapped_column(Integer, nullable=False)  # 1..N; remainder N+1; leftovers after
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, as on the label
    status: Mapped[str] = mapped_column(String(15), nullable=False, server_default=text("'stored'"))
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lot_portions.id", ondelete="RESTRICT"))


class StockLotAllocation(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """How much one ledger line took from or put into one lot; lot_id null = "Sem lote" (decisions 50 and 51)."""

    __tablename__ = "stock_lot_allocations"
    __table_args__ = (
        CheckConstraint("quantity <> 0", name="quantity_not_zero"),
        Index("ix_stock_lot_allocations_lot", "lot_id", "created_at", postgresql_where=text("lot_id IS NOT NULL")),
        Index("ix_stock_lot_allocations_movement", "movement_id"),
    )

    movement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_movements.id", ondelete="CASCADE"), nullable=False)
    lot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"))
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, signed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
```

### 6.2. Migração

- Cria as três tabelas e os índices; FK `stock_movements.lot_id → stock_lots.id` com `ON DELETE RESTRICT`. Insumo com lote já tem Entrada de produção, então nunca é "recém-criado" e nunca é excluído (`ITEM_NOT_NEWLY_CREATED`).
- Gatilhos em `stock_lot_allocations`: sem `UPDATE`, sem `TRUNCATE`, `DELETE` só pelo cascade do insumo (mesmas funções do livro-razão, `405ad29d39af`).
- Nenhum dado é criado: todo saldo existente vira "Sem lote" (decisão 48).
- `downgrade` recusa se houver lote (histórico de produção), como a Transactions 11 D7.

### 6.3. Repositório

Consultas por `company_id`: `get_lot` (`for_update` opcional), `get_lot_by_code`, `lots_with_balance` (ordem da decisão 66, travados `FOR UPDATE`, usa `ix_stock_lots_pvps`), `lot_balances_by_item` (soma dos lotes e do vencido por insumo, para `ItemOut` e `get_free_stock`), `list_lots`, `count_lots_summary`, `add_lot`, `add_portions`, `add_allocations`, `allocations_of_movement`, `unlotted_items_count`.

### 6.4. Situação

`lot_status(lot, now)`: `DEPLETED` se `balance = 0`; senão `EXPIRED` se `now >= expires_at`; senão `EXPIRING` se `expires_at - now < 24 h`; senão `VALID`. `now` é o relógio do servidor da requisição. Nenhuma rotina agendada (decisão 58). Na lista, o filtro por situação é traduzido para SQL com o mesmo `now`.

### 6.5. Alocação

`allocate(session, ctx, item, movement, *, order)` roda logo depois do `ledger.append`, com o insumo travado, só para `kind = semi_prepared`:

| Lançamento | Ordem (decisão 66) |
|------------|--------------------|
| Saída manual (`production_use` sem origem) e Saída da OP | "Sem lote" → lotes válidos por validade, produção e código. Vencido nunca |
| Perda, Ajuste negativo (manuais), perda culposa da OP | Vencidos por validade → "Sem lote" → válidos na mesma ordem |
| Ajuste positivo, saldo inicial | "Sem lote" (o lote informado entra na Transactions 13) |
| Entrada de produção | O lote criado (§6.6) |
| Estorno | Linhas opostas às alocações do original, nos mesmos lotes (§6.7) |

"Sem lote" disponível = saldo do insumo antes do lançamento − soma dos saldos dos lotes. Cada parte vira uma linha de alocação; o saldo do lote muda na mesma transação. As duas invariantes (saldo do lote = soma das alocações dele; soma das alocações do lançamento = `quantity` do lançamento) são conferidas por `assert_lot_invariants` em todo teste que escreve.

Saída com o vencido no caminho: se `quantidade > sem lote + válidos` e `quantidade ≤ saldo físico`, recusa com `EXPIRED_STOCK_ONLY` antes do `append`.

### 6.6. Lote na conclusão da OP

```python
@dataclass(frozen=True, slots=True)
class LotRequest:
    conservation_mode_id: uuid.UUID
    conservation_mode_name: str  # as copied by the order (decision 55)
    temperature_range: str
    shelf_life_hours: int
    portioning: PortioningKind
    portion_quantity: Decimal | None  # base unit
    portion_count: int | None
    produced_at: datetime  # the order's closed_at: one instant for both


@dataclass(frozen=True, slots=True)
class CreatedLot:
    id: uuid.UUID
    code: str
    expires_at: datetime
    limited_by: LotAllocationInfo | None
    origin_unlotted: bool


async def post_production_completion(..., lot: LotRequest | None) -> ProductionPosting:
    """...; with `lot`, the Entrada de produção creates it (decisions 43 and 54)."""
```

Passos com `lot`: postar as Saídas alocando (§6.5) → calcular `expires_at = min(produced_at + shelf_life_hours, menor expires_at entre os lotes de semi-preparado tocados pelas Saídas)` e `origin_unlotted` (alguma Saída de semi-preparado tirou do "Sem lote") → inserir o lote com saldo 0 e as porções (`portions`: N porções de `portion_quantity` e o restante, se houver; `whole`: uma) → `append` da Entrada com `lot_id` → alocação positiva. Validações de porcionamento (soma ≤ rendimento, até 50 etiquetas) são da Production 07; aqui só a coerência dos números (`InventoryContractError`).

`ProductionPosting` ganha `lot: CreatedLot | None` e `lines[i].allocations: list[LotAllocationInfo]`.

### 6.7. Estorno

`reverse_movement` lê as alocações do original e grava as opostas no mesmo lote (ou no "Sem lote"). Lote esgotado volta a ter saldo; vencido continua vencido. Se um lote ficaria negativo (estorno de Ajuste positivo cujo saldo já saiu), recusa com `INSUFFICIENT_STOCK` (mensagem atual).

### 6.8. Descarte

`discard_lot(session, ctx, lot_id)`: trava o insumo, confere `EXPIRED` (senão `LOT_NOT_EXPIRED`; esgotado `LOT_DEPLETED`), lança uma **Perda** de todo o saldo do lote com motivo "Validade vencida", alocada só naquele lote, pelo custo médio do momento (como toda Perda). Todos os papéis (decisão 69); a Inventory 18 inclui o separado.

### 6.9. Saldo livre

`free = balance − reserved − expired` para semi-preparado (decisão 70); bruto continua `balance − reserved`. `FreeStock` ganha `expired: Decimal`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | O lote nasce com saldo 0 e recebe a Entrada pela alocação, para a invariante valer desde o início. |
| D2 | `produced_at` vem da OP (`closed_at`): um instante para OP, lote e etiqueta. |
| D3 | O cálculo do menor prazo fica no `inventory`, porque os lotes consumidos só são conhecidos na alocação; a regra é da decisão 54. |
| D4 | Insumo bruto nunca ganha alocação (decisão 43: lote só no semi-preparado). |
| D5 | `label_count` e `label` das porções saem do servidor, para a etiqueta e a tela falarem igual. |

## 8. Ajustes em outras specs

- Inventory 14: nota de revisão — o saldo livre do semi-preparado desconta o vencido.
- Transactions 11: nota de revisão — as linhas da OP alocam nos lotes; `post_production_completion` aceita `lot`.

## 9. Critérios de aceite

- [x] Migração aplica e reverte; `alembic check` limpo; gatilhos barram `UPDATE` e `TRUNCATE` nas alocações.
- [x] Toda escrita de semi-preparado aloca pela ordem da §6.5, com as invariantes conferidas.
- [x] Conclusão com `lot` cria lote, porções e Entrada alocada; validade pelo menor prazo; "Origem sem lote".
- [x] Vencido fora da Saída e do livre; `EXPIRED_STOCK_ONLY`; descarte só de vencido.
- [x] Estorno pelas alocações.
- [x] Rotas de lote com isolamento por empresa; consultas usam os índices do anexo A.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_lots_allocation.py`**
1. Saída de semi-preparado sem lotes: uma alocação "Sem lote".
2. Exemplo do PDF §5: 2 kg sem lote + OP-079 (5 kg) + OP-084 (10 kg); Saída de 8 kg → −2 sem lote, −5 OP-079 (esgota), −1 OP-084.
3. Empate de validade: o produzido antes sai antes.
4. Saída com só vencido no caminho → `409 EXPIRED_STOCK_ONLY`; nada gravado.
5. Saída acima do livre com vencido e reserva → `409 INSUFFICIENT_FREE_STOCK` com o livre sem o vencido.
6. Perda: vencido primeiro, depois "Sem lote", depois válidos.
7. Ajuste negativo: mesma ordem da Perda.
8. Ajuste positivo: "Sem lote".
9. Saldo inicial da sub-receita: "Sem lote".
10. Insumo bruto: nenhuma alocação.
11. Invariantes depois de cada escrita (`assert_lot_invariants`).
12. Estorno de Saída que tocou dois lotes: volta aos dois.
13. Estorno de Perda devolve a lote vencido; ele continua vencido.
14. Estorno devolve a lote esgotado; ele volta a ter saldo.
15. Estorno de Ajuste positivo cujo saldo já saiu do "Sem lote" → `409 INSUFFICIENT_STOCK`.
16. `get_free_stock` desconta o vencido do semi-preparado; o bruto não muda.
17. `reserve_stock` não reserva saldo vencido.
18. `ItemOut`: `unlotted_quantity` e `expired_quantity`; `null` no bruto.

**`test_lots_api.py`**
19. Lista ordenada por validade; esgotado incluído.
20. Filtro por situação (cada valor), por categoria e por insumo.
21. Busca por nome sem acento e por parte do código.
22. Situação: válido, vence em breve (menos de 24 h), vencido, esgotado (esgotado vence o vencido).
23. Cards: válidos, vencem em 24 h, vencidos com saldo, insumos com "Sem lote".
24. `by-code` acha o lote; código de outra empresa → `404 LOT_NOT_FOUND`.
25. Detalhe com porções, rótulos e `label_count`.
26. Detalhe de lote de outra empresa → `404`.
27. Descartar lote vencido: Perda "Validade vencida" de todo o saldo, alocada só nele; lote esgotado.
28. Descartar lote válido → `409 LOT_NOT_EXPIRED`.
29. Descartar lote esgotado → `409 LOT_DEPLETED`.
30. Cozinheiro descarta (decisão 69).
31. Lote sem valores em R$ em nenhuma resposta.
32. Excluir modo de conservação usado por lote → `409 CONSERVATION_MODE_IN_USE`.

**`test_lots_production_public.py`**
33. Conclusão com `lot` "Lote inteiro": uma porção, Entrada alocada, saldo = rendimento.
34. Conclusão com porções: N porções + restante; números e rótulos.
35. Validade = conclusão + prazo quando nenhum semi-preparado foi consumido.
36. Menor prazo: consumir um lote que vence antes limita a validade; `limited_by` aponta para ele.
37. Consumo do "Sem lote" marca `origin_unlotted`.
38. `lot=None` mantém o comportamento da Transactions 11.
39. Perda culposa da OP aloca pela ordem de perda.
40. Porcionamento incoerente (soma acima da quantidade) → `InventoryContractError`.

**`test_lots_concurrency.py`**
41. Duas Saídas simultâneas do mesmo insumo (`committed_company`): nenhuma tira do mesmo saldo duas vezes; invariantes valem.
