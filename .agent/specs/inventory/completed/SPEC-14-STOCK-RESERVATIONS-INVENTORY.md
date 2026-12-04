# Inventory 14 — Reservas de saldo e saldo livre

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 12, Transactions 02 |
| Bloqueia     | Transactions 11, Production 01, Inventory 15 |
| Referência   | [Acordo do `production`](../../../docs/production/ACORDO.md) decisões 4, 5, 9, 17, 19, 20 e 35; documento de visão §2.1 e §3.2; `rules/backend-architecture.md` §4 |

> **Revisão 5 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 29](./SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md) tira a Saída manual, e com ela a recusa por saldo livre.

> **Revisão 1 (2026-10-29) — implementação:** (1) `reserve_stock` também recusa, como `InventoryContractError`, o mesmo `reference.id` em dois pedidos da mesma chamada (o `UniqueConstraint` por insumo não cobriria um documento repetido com insumos diferentes); a checagem de "reserva prévia" usa a função nova `repository.reference_has_reservations`. (2) O §3 dizia que nenhum teste comparava o `ItemOut` inteiro, mas `test_items_create.py::test_create_returns_the_item_with_the_initial_balance` compara o dicionário completo: ganhou os três campos novos. (3) Fora da lista: `tests/modules/inventory/conftest.py` — `purge_company` apaga as reservas antes dos insumos (FK `RESTRICT`) e `make_reservation` aceita campos extras (`created_at`), porque `now()` empata na transação única do teste (caso 12). (4) `StockOrigin` e `ReservationStatus` ficam no `model.py` (§6.1); o `schemas/items.py` importa `StockOrigin` dele, como o `schemas/movements.py` já faz com `MovementType`.

> **Revisão 2 (2026-10-29) — Production 01:** `format_quantity` entra no contrato público (Production 01 §6.9), para as mensagens da produção falarem quantidades como o estoque.

> **Revisão 3 (2026-11-05) — Inventory 17:** no insumo semi-preparado, o saldo livre desconta o vencido (decisão 70 do acordo da produção): `FreeStock` ganha `expired` e `free = saldo − reservado − vencido` em `get_free_stock`, `reserve_stock`, na Saída manual e no `ItemOut`. Insumo bruto não muda.

> **Revisão 4 (2026-11-05) — Inventory 18:** o livre da Saída manual de semi-preparado (e o `ItemOut.free_quantity`) passa a ser o da decisão 62: guardado válido − max(reservas − separado válido, 0). `get_free_stock` (abertura da OP) não desconta o separado.

> **Revisão 6 (2026-12-04) — Stock-Count 22:** a reserva foi removida (decisão 88 do acordo da contagem): saem `stock_reservations`, o contrato `reserve_stock`/`release_reservations`, o `ItemOut.reserved_quantity`, `free_quantity` e `reservations`. `StockReference` e `StockShortage` ficam, em `services/contract.py`.

---

## 1. Objetivo

Dar ao estoque o conceito de **reserva**: uma quantidade de um insumo prometida a uma ordem de produção pendente, sem lançamento no livro-razão. Com ela:

1. o `inventory/public.py` passa a reservar (tudo ou nada, várias OPs de uma vez), liberar e ler o saldo livre, sem conhecer o módulo de produção;
2. o detalhe do insumo mostra **Reservado**, **Livre** e as OPs que reservam;
3. a **Saída** manual acima do saldo livre é recusada; Perda e Ajuste continuam livres da reserva (decisão 5).

## 2. Escopo

**Dentro do escopo**
- Tabela `stock_reservations`, model, migração e consultas no repositório.
- Contrato público: `StockOrigin`, `StockReference`, `ReservationLine`, `ReservationRequest`, `FreeStock`, `StockShortage`, `InsufficientFreeStockError`, `reserve_stock`, `release_reservations`, `get_free_stock`.
- `ItemOut` com `reserved_quantity`, `free_quantity` e `reservations`.
- `POST /movements` Saída (`production_use`) acima do livre → `409 INSUFFICIENT_FREE_STOCK`.
- Insumo com qualquer reserva deixa de ser "recém-criado" (não troca unidade base nem é excluído).

**Fora do escopo**
- Consumir a reserva na conclusão e na perda, junto dos lançamentos: Transactions 11.
- Tabelas e rotas do `production`: Production 01 a 03.
- Telas: Inventory 15 (detalhe do insumo) e Transactions 12 (modal de movimentação).
- Reserva na lista e no resumo do estoque (`GET /items`, `GET /items/summary`): a Visão Geral de Estoque não muda (decisão 35).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `StockOrigin`, `ReservationStatus`, `StockReservation` (§6.1) |
| `backend/alembic/versions/<rev>_inventory_create_stock_reservations.py` | criar | Tabela, constraints e índices (§6.2) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `reserved_by_item`, `active_reservations`, `add_reservations`, `settle_reservations`, `has_reservations` (§6.3) |
| `backend/src/modules/inventory/services/reservations.py` | criar | DTOs, exceção e casos de uso do contrato (§6.4) |
| `backend/src/modules/inventory/public.py` | alterar | Reexporta o §6.4 (§6.5) |
| `backend/src/modules/inventory/schemas/items.py` | alterar | `ReservationOut`; `ItemOut` ganha três campos (§5) |
| `backend/src/modules/inventory/services/items.py` | alterar | `build_item_out` e `get_item_out` com as reservas; `is_newly_created` confere reservas (§6.6) |
| `backend/src/modules/inventory/services/movements.py` | alterar | Saída conferida contra o livre (§6.7) |
| `backend/src/modules/inventory/errors.py` | alterar | `insufficient_free_stock` (§6.8) |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os nomes novos (caso 20) |
| `backend/tests/modules/inventory/conftest.py` | alterar | Fábrica `make_reservation` (§6.9) |
| `backend/tests/modules/inventory/test_reservations_public.py` | criar | Casos 01 a 11 |
| `backend/tests/modules/inventory/test_reservations_api.py` | criar | Casos 12 a 18 |
| `backend/tests/modules/inventory/test_reservations_concurrency.py` | criar | Caso 19 |
| `rules/backend-architecture.md` | alterar | §4: contrato do `inventory` com as reservas (§8) |

Conferido no código:
- `build_item_out` só é chamado por `get_item_out` (`services/items.py:346`); todas as escritas do insumo e das embalagens devolvem `get_item_out`, então ganham os campos novos sem outra mudança.
- `is_newly_created` (`services/items.py`) é usado por `get_item_out`, `change_base_unit` e `delete_item`.
- `INSUFFICIENT_STOCK` (`errors.insufficient_stock`) continua para o saldo físico; o código novo só aparece quando o físico basta e o livre não.
- Nenhum teste compara o conjunto exato de chaves do `ItemOut` (`grep "set(item) ==" tests/modules/inventory`: só categorias, embalagens e parecidos). Nenhum teste existente muda.
- Nomes dos arquivos de teste novos não repetem nenhum de `tests/` ([aprendizado](../../../docs/_shared/learn/2026-10-07-pytest-unique-test-basenames.md)).

## 4. Contrato da API

Prefixo `/api/v1/inventory`.

| Rota | Mudança |
|------|---------|
| `GET /items/{item_id}` e toda escrita que devolve `ItemOut` | Três campos novos (§5), para todos os papéis (só quantidades, sem R$) |
| `POST /movements` com `movement_type = "production_use"` | Quantidade > saldo físico → `409 INSUFFICIENT_STOCK` (como hoje). Quantidade ≤ físico e > livre → `409 INSUFFICIENT_FREE_STOCK`, campo `quantity` |
| `POST /movements` Perda, Ajuste e Entrada | Sem mudança: a reserva não as barra (decisão 5) |
| `POST /items/{item_id}/base-unit-change`, `DELETE /items/{item_id}` | Insumo com reserva (ativa ou não) → `409 ITEM_NOT_NEWLY_CREATED`, como um insumo que já teve movimentação |

Mensagem (texto de tela, PT-BR):

| Código | Mensagem |
|--------|----------|
| `INSUFFICIENT_FREE_STOCK` | Uma OP: "Saldo livre insuficiente. Livre: 5 kg (45 kg reservados por OP-2026-084)." Mais de uma: "Saldo livre insuficiente. Livre: 5 kg (45 kg reservados por 2 ordens de produção)." |

As quantidades da mensagem usam `format_quantity` na unidade de exibição, como o `INSUFFICIENT_STOCK`.

## 5. Schemas

```python
class ReservationOut(BaseModel):
    """An active reservation of the item (production decision 35)."""

    origin: StockOrigin  # "production"
    reference_id: uuid.UUID  # the production order: the screen links to it
    reference_code: str  # "OP-2026-084"
    quantity: Decimal  # display unit, 3 places
    created_at: datetime


class ItemOut(BaseModel):
    ...  # unchanged fields
    reserved_quantity: Decimal  # display unit, 3 places; sum of the active reservations
    free_quantity: Decimal  # max(stock − reserved, 0), display unit, 3 places
    reservations: list[ReservationOut]  # active ones, oldest first
```

DTOs do contrato (`dataclass`, nunca models do ORM):

```python
class StockOrigin(StrEnum):
    """Who owns a reservation or a ledger line written through the contract."""

    PRODUCTION = "production"


@dataclass(frozen=True, slots=True)
class StockReference:
    """An opaque reference to the caller's document: the inventory stores it, never reads it."""

    origin: StockOrigin
    id: uuid.UUID
    code: str  # shown to the user, up to 30 characters


@dataclass(frozen=True, slots=True)
class ReservationLine:
    item_id: uuid.UUID
    quantity: Decimal  # base unit, > 0, exact in the base (whole g and ml; up to 3 places in un)


@dataclass(frozen=True, slots=True)
class ReservationRequest:
    reference: StockReference
    lines: Sequence[ReservationLine]  # one line per item


@dataclass(frozen=True, slots=True)
class FreeStock:
    """Base unit. `free` may be below zero when a loss or an adjustment cut into a reservation."""

    item_id: uuid.UUID
    balance: Decimal
    reserved: Decimal
    free: Decimal  # balance − reserved


@dataclass(frozen=True, slots=True)
class StockShortage:
    item_id: uuid.UUID
    required: Decimal  # base unit, summed over the whole request
    available: Decimal  # base unit: free stock for a reservation (may be below zero), balance for a posting


class InsufficientFreeStockError(InventoryContractError):
    def __init__(self, shortages: list[StockShortage]) -> None:
        super().__init__("free stock is not enough for the reservation")
        self.shortages = shortages
```

`InsufficientFreeStockError` herda de `InventoryContractError` (Inventory 12) para quem quiser tratar todas as recusas do contrato juntas; o `production` a traduz para `409 INSUFFICIENT_FREE_STOCK` com a lista (Production 01).

## 6. Especificação técnica

### 6.1. Model

```python
class StockOrigin(StrEnum):
    PRODUCTION = "production"


class ReservationStatus(StrEnum):
    ACTIVE = "active"
    RELEASED = "released"  # cancelled without use
    CONSUMED = "consumed"  # turned into ledger lines (Transactions 11)


class StockReservation(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """Stock promised to a document of another module (production decision 4). Not a ledger
    line: the balance only changes when the reservation is consumed."""

    __tablename__ = "stock_reservations"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint(f"status IN ({_values(ReservationStatus)})", name="status_valid"),
        CheckConstraint(f"origin IN ({_values(StockOrigin)})", name="origin_valid"),
        CheckConstraint("(status = 'active') = (settled_at IS NULL)", name="settled_when_not_active"),
        UniqueConstraint("company_id", "reference_id", "item_id", name="uq_stock_reservations_reference_item"),
        # Free stock reads only the active ones
        Index(
            "ix_stock_reservations_active_item",
            "company_id",
            "item_id",
            postgresql_where=text("status = 'active'"),
        ),
    )

    # RESTRICT: an item with reservations is never "newly created" and cannot be deleted (§6.6)
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'active'"))
    origin: Mapped[str] = mapped_column(String(20), nullable=False)
    reference_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)  # no FK (decision 1)
    reference_code: Mapped[str] = mapped_column(String(REFERENCE_CODE_MAX_LENGTH), nullable=False)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

- `REFERENCE_CODE_MAX_LENGTH = 30` em `constants.py`.
- `reference_id` sem FK: a tabela do outro módulo é desconhecida do estoque (decisão 1). O `UniqueConstraint` garante uma reserva por insumo por documento.
- Quem reservou fica no `created_by` (`AuditMixin`). Quem liberou ou consumiu fica no documento do outro módulo (decisão 17); aqui só `settled_at`.

### 6.2. Migração

Skill `migration`. `upgrade` cria a tabela com as constraints e os índices do §6.1, mais o índice comum `ix_stock_reservations_company_reference (company_id, reference_id)` para liberar e consumir por documento. `downgrade` apaga a tabela. Validar `upgrade` → `downgrade -1` (com confirmação) → `upgrade` no banco local e `alembic check` limpo ([aprendizados do `alembic`](../../../docs/_shared/learn/README.md)).

### 6.3. Repositório

Todas filtram por `company_id`.

| Função | O que faz |
|--------|-----------|
| `reserved_by_item(session, *, company_id, item_ids) -> dict[uuid.UUID, Decimal]` | Soma das reservas `active` por insumo (uma consulta, `GROUP BY`); insumo sem reserva fica de fora |
| `active_reservations(session, *, company_id, item_id) -> list[StockReservation]` | Reservas `active` do insumo, por `created_at`, `id` |
| `add_reservations(session, reservations: list[StockReservation]) -> None` | `add_all` + `flush` |
| `settle_reservations(session, *, company_id, reference_id, status) -> int` | `UPDATE ... SET status, settled_at = now() WHERE reference_id = ... AND status = 'active'`; devolve as linhas afetadas |
| `has_reservations(session, *, company_id, item_id) -> bool` | Existe reserva do insumo, em qualquer status |

### 6.4. `services/reservations.py`

Nenhuma função faz `commit` (`rules/backend-architecture.md` §4). Os erros são do contrato (§5), nunca da API.

**`reserve_stock(session, ctx, requests: Sequence[ReservationRequest]) -> None`**

1. Validação (violação → `InventoryContractError`): `requests` não vazio; cada `lines` não vazio, sem insumo repetido no mesmo pedido; `quantity > 0`; `reference.code` com 1 a 30 caracteres; `reference.id` sem reserva prévia (qualquer status).
2. Insumos: o conjunto de todos os `item_id`, travado **em ordem de id** (`repository.get_item(..., for_update=True)` um a um, ordenados), para dois pedidos concorrentes nunca travarem em ordem inversa. Insumo de outra empresa ou inexistente → `InventoryContractError`. Exatidão na base: `is_exact_in_base(quantity, item.base_unit)`, senão `InventoryContractError`.
3. Saldo livre de cada insumo, com os insumos já travados: `latest_line(...).balance_after` (zero sem linhas) − `reserved_by_item`.
4. Necessário de cada insumo = soma das linhas de **todos** os pedidos (várias OPs da mesma seleção disputam o mesmo livre, decisão 2). Algum necessário > livre → `InsufficientFreeStockError` com todos os insumos em falta, ordenados por id; nada é gravado.
5. Grava uma `StockReservation` por linha (`status = active`, `origin`, `reference_id`, `reference_code` do pedido) e faz `flush`.
6. Log `inventory_stock_reserved` com `company_id`, `actor_id`, a quantidade de pedidos e de linhas (sem códigos, nomes ou quantidades).

O estoque não confere se o insumo está ativo: insumo inativado com reserva segue (decisão 20), e quem abre o documento decide se aceita insumo inativo (Production 01).

**`release_reservations(session, ctx, reference_id: uuid.UUID) -> int`**

`settle_reservations(..., status=RELEASED)`; devolve quantas liberou (zero se não havia ativa: chamar duas vezes não é erro). Log `inventory_reservations_released`.

**`get_free_stock(session, ctx, item_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, FreeStock]`**

`get_stock_snapshots` (lote) + `reserved_by_item` (lote): duas consultas, nunca uma por insumo. Ids de outra empresa ou inexistentes ficam de fora; vazio → `{}` sem consulta. Sem trava: é leitura para a prévia (Production 01), e a abertura confere de novo com os insumos travados.

### 6.5. `public.py`

Entram no `__all__`: `StockOrigin`, `StockReference`, `ReservationLine`, `ReservationRequest`, `FreeStock`, `StockShortage`, `InsufficientFreeStockError`, `reserve_stock`, `release_reservations`, `get_free_stock`. A docstring do arquivo passa a citar o `production` ao lado do `recipes`.

### 6.6. `services/items.py`

- `get_item_out` chama `repository.reserved_by_item` e `repository.active_reservations` para o insumo e passa a `build_item_out(..., reservations=...)`.
- `build_item_out`: `reserved_quantity = to_display(reserved, unit)`, `free_quantity = to_display(max(balance − reserved, 0), unit)`, `reservations = [ReservationOut(..., quantity=to_display(r.quantity, unit))]`.
- `is_newly_created`: `types <= _NEWLY_CREATED_TYPES and not has_reservations(...)`. Uma reserva gravada em unidade base deixaria de fazer sentido com a troca de unidade base, e a FK `RESTRICT` já impediria a exclusão (D3).

### 6.7. `services/movements.py` — Saída contra o livre

Em `create_movement`, logo depois da checagem de `INSUFFICIENT_STOCK` (o insumo já está travado):

```python
if isinstance(payload, ProductionUseRequest):
    reservations = await repository.active_reservations(session, company_id=ctx.company_id, item_id=item.id)
    reserved = sum((reservation.quantity for reservation in reservations), Decimal(0))
    if base_qty > balance - reserved:
        unit = Unit(item.unit)
        raise errors.insufficient_free_stock(
            free=to_display(max(balance - reserved, Decimal(0)), unit),
            reserved=to_display(reserved, unit),
            codes=[reservation.reference_code for reservation in reservations],
            unit=unit,
        )
```

Perda (`WasteRequest`), Ajuste e Entrada não passam por aqui (decisão 5). O estorno de uma Entrada também não: corrige um fato, como o Ajuste (D2).

### 6.8. `errors.py`

```python
def insufficient_free_stock(*, free: Decimal, reserved: Decimal, codes: list[str], unit: Unit) -> AppError:
    """A manual outgoing movement may not take stock promised to production orders (production decision 5)."""
    holders = codes[0] if len(codes) == 1 else f"{len(codes)} ordens de produção"
    return ConflictError(
        code="INSUFFICIENT_FREE_STOCK",
        message=(
            f"Saldo livre insuficiente. Livre: {format_quantity(free, unit)} "
            f"({format_quantity(reserved, unit)} reservados por {holders})."
        ),
        field="quantity",
    )
```

### 6.9. Fixture de teste

`make_reservation(item, *, quantity="1000", code="OP-2026-001", reference_id=None, status="active")` em `tests/modules/inventory/conftest.py`: insere a linha direto no banco (quantidade na base), como `add_movement`; `reference_id` novo quando não informado; `settled_at = now()` quando o status não é `active`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A reserva guarda `origin`, `reference_id` e `reference_code`, não só o código (refina a decisão 24 do acordo, que fala do código) | O detalhe do insumo liga para a OP (decisão 35) e o estoque libera e consome por documento; o id é opaco, sem FK, e o estoque continua sem conhecer o `production` |
| D2 | Estorno de Entrada não confere o livre | É correção de um fato, como Perda e Ajuste (decisão 5); barrar deixaria o livro errado até alguém cancelar uma OP |
| D3 | Insumo com qualquer reserva deixa de ser "recém-criado" | A troca de unidade base invalidaria quantidades gravadas na base antiga; a exclusão já seria barrada pela FK |
| D4 | `FreeStock.free` e `StockShortage.available` da reserva podem ser negativos; o `free_quantity` da API para em zero | O `production` precisa do valor real para mostrar quanto falta; a tela do estoque mostra "Livre: 0" e o reservado acima do saldo explica a diferença |
| D5 | Reserva sem conferir insumo ativo | Decisão 20; a regra de aceitar insumo inativo na abertura é do `production` |
| D6 | Quantidade da reserva exata na base (g e ml inteiros, un com até 3 casas) | Mesma regra das movimentações (Transactions, decisão 22); o arredondamento das quantidades da OP é a decisão 38 do acordo, aplicada na Production 01 |
| D7 | Travas em ordem de id dentro de `reserve_stock` | Duas seleções concorrentes com os mesmos insumos em ordens diferentes não entram em deadlock |

## 8. Ajustes em outras specs e regras

Notas de revisão a acrescentar ao concluir:
- **Transactions 02:** "Revisão N (data) — Saída acima do saldo livre recusada com `409 INSUFFICIENT_FREE_STOCK`; Perda, Ajuste e Entrada não conferem a reserva (Inventory 14; acordo do `production`, decisão 5)."
- **Inventory 04:** "Revisão N — Insumo com reserva de produção deixa de ser recém-criado: troca de unidade base e exclusão recusadas com `ITEM_NOT_NEWLY_CREATED` (Inventory 14 D3)."
- `rules/backend-architecture.md` §4, contrato do `inventory`: acrescentar "**Reservas, para o `production` (Inventory 14):** enum `StockOrigin`; DTOs `StockReference`, `ReservationLine`, `ReservationRequest`, `FreeStock`, `StockShortage`; exceção `InsufficientFreeStockError`; funções `reserve_stock`, `release_reservations`, `get_free_stock`."

## 9. Critérios de aceite

- [ ] Tabela `stock_reservations` criada pela migração; `alembic check` limpo; `downgrade -1` e `upgrade` validados no banco local.
- [ ] `reserve_stock` grava tudo ou nada, soma o necessário de vários pedidos e recusa com a lista de faltas; nunca faz `commit`.
- [ ] `release_reservations` libera só as ativas do documento; `get_free_stock` lê em lote.
- [ ] `ItemOut` traz reservado, livre e as reservas ativas para todos os papéis.
- [ ] Saída acima do livre → `409 INSUFFICIENT_FREE_STOCK` com a mensagem do §4; Perda e Ajuste passam.
- [ ] Insumo com reserva não troca unidade base nem é excluído.
- [ ] Isolamento: reservas de outra empresa nunca entram em soma, lista ou trava.
- [ ] Casos da §10, teste de arquitetura e suíte completa do backend verdes.

## 10. Casos de teste

`ctx` e `no_commit` como em `test_inventory_public.py`. Quantidades na base.

**`test_reservations_public.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `reserve_stock` de um pedido (OP-2026-001) com Tomate 45000 g (saldo 50000) e Cebola 3000 g (saldo 8000) | Duas reservas `active` com `origin`, `reference_id`, `reference_code` e `created_by`; nenhuma linha nova no livro; sem `commit` |
| 02 | Tomate com saldo 50000 e reserva ativa de 45000 (outra OP); novo pedido de 6000 | `InsufficientFreeStockError` com `StockShortage(tomate, required=6000, available=5000)`; nenhuma reserva nova |
| 03 | Dois pedidos na mesma chamada, cada um com Tomate 30000 (saldo 50000) | Recusado com `required=60000`, `available=50000`; nenhum dos dois gravado |
| 04 | Dois pedidos na mesma chamada com Tomate 20000 cada e Cebola em só um deles (saldos suficientes) | Três reservas gravadas, duas referências |
| 05 | Pedido com Tomate e Cebola, só a Cebola em falta; outro pedido com Alho em falta | Uma exceção com as faltas de Cebola e Alho, ordenadas por id |
| 06 | Reserva já liberada e reserva já consumida do Tomate não contam no livre | Pedido de 50000 aceito com saldo 50000 |
| 07 | Violações: `requests` vazio; `lines` vazio; insumo repetido no pedido; quantidade 0; 1,5 g; código vazio; código com 31 caracteres; `reference.id` já usado; insumo da empresa B; id inexistente | `InventoryContractError` em todos; nada gravado |
| 08 | Insumo inativo com saldo | Reserva aceita (D5) |
| 09 | `release_reservations` do documento com duas reservas ativas; chamada repetida | Devolve 2, status `released` e `settled_at` preenchido; a segunda devolve 0 |
| 10 | `release_reservations` com o `reference_id` de um documento da empresa B | Devolve 0; as reservas da B continuam ativas |
| 11 | `get_free_stock` com Tomate (saldo 50000, reservas ativas 45000 + liberada 3000), Sal sem linhas, um insumo da empresa B e uma lista vazia | Tomate `balance=50000`, `reserved=45000`, `free=5000`; Sal tudo zero; B ausente; `{}` sem consulta |

**`test_reservations_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 12 | `GET /items/{id}` do Tomate (exibição kg) com reservas de OP-2026-001 (45000) e OP-2026-002 (3000), uma liberada de 1000, saldo 50000; como admin e como cozinheiro | `reserved_quantity` "48.000", `free_quantity` "2.000", `reservations` com as duas ativas, mais antiga primeiro, código, id, `origin` e quantidade "45.000"/"3.000"; igual para o cozinheiro |
| 13 | Tomate com saldo 40000 (após uma Perda) e reserva de 45000 | `free_quantity` "0.000"; `reserved_quantity` "45.000" |
| 14 | Saída de 6 kg com livre de 5 kg (uma reserva, OP-2026-001); depois de 5 kg | `409 INSUFFICIENT_FREE_STOCK`, campo `quantity`, mensagem "Saldo livre insuficiente. Livre: 5 kg (45 kg reservados por OP-2026-001)."; a de 5 kg → `201` |
| 15 | Saída acima do livre com duas OPs reservando | Mensagem termina com "reservados por 2 ordens de produção)." |
| 16 | Com o mesmo livre de 5 kg: Perda de 10 kg; Ajuste de retirada de 10 kg; Saída de 60 kg (acima do físico) | `201`; `201`; `409 INSUFFICIENT_STOCK` (o físico vem antes) |
| 17 | Insumo recém-criado (só saldo inicial) com uma reserva liberada: `GET`, `POST .../base-unit-change`, `DELETE` | `is_newly_created` false; `409 ITEM_NOT_NEWLY_CREATED` nos dois |
| 18 | Isolamento: reserva ativa da empresa B num insumo da B com o mesmo nome; `GET` do insumo da A; Saída do insumo da A | A sem reservas; Saída limitada só pelo físico da A |

**`test_reservations_concurrency.py`**

| # | Caso | Esperado |
|---|------|----------|
| 19 | `committed_company`; Tomate com 50000; duas sessões chamam `reserve_stock` ao mesmo tempo com 30000 cada (cada uma no seu documento) e fazem `commit` | Uma grava, a outra recebe `InsufficientFreeStockError`; total reservado 30000 |

**`tests/test_architecture.py`**

| # | Caso | Esperado |
|---|------|----------|
| 20 | `src.modules.inventory.public.__all__` | `INVENTORY_PUBLIC_API` com os dez nomes do §6.5; nenhum objeto exportado é subclasse de `Base` |
