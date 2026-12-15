# Production 01 — Módulo `production` e abertura de ordens

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 14, Tech-spec 09 |
| Bloqueia     | Production 02, Production 03 |
| Referência   | [Acordo](../../../docs/production/ACORDO.md) decisões 1, 2, 3, 6, 9, 10, 11, 12, 13, 17, 19, 20, 33 e 38; documento de visão §1.1, §2.1 e §3.2; [Inventory 14](../../inventory/completed/SPEC-14-STOCK-RESERVATIONS-INVENTORY.md); [Tech-spec 09](../../tech-spec/completed/SPEC-09-PUBLIC-CONTRACT-PRODUCTION-TECH-SPEC.md) |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Production 20](./SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md) tira a reserva e a recusa por saldo livre da abertura, e o saldo da prévia.

> **Revisão 1 (2026-10-29) — implementação:** (1) O contador e a reserva rodam num savepoint (`begin_nested`): a reserva recusada desfaz o número sem desfazer a transação inteira, com o mesmo efeito do "rollback da requisição" do §6.7 e sem apagar dados anteriores da mesma sessão (o `session.rollback()` apagava as fixtures na sessão de teste). (2) A ordem dos erros da seleção é por tipo, em toda a seleção: primeiro qualquer repetida, depois qualquer não encontrada, depois não sub-receita, depois inativa; dentro de cada tipo, a primeira linha. (3) `constants.py` ganhou `RECIPE_CODE_MAX_LENGTH`, `RECIPE_NAME_MAX_LENGTH` e `CATEGORY_NAME_MAX_LENGTH` (tamanhos do §6.4, iguais aos do `recipes`). (4) Fora da lista: `tests/modules/production/conftest.py` também tem `invalid_selections` (casos 12 e 21), `purge_production` e `committed_production_company` (caso 24); `tests/modules/production/__init__.py` não foi criado, porque as pastas de teste do projeto não têm `__init__.py` ([aprendizado](../../../docs/_shared/learn/2026-10-07-pytest-unique-test-basenames.md)). (5) `AGENT.md` §1: `production` passou a "Em implementação".

> **Revisão 2 (2026-11-05) — Production 07:** a prévia e a abertura recusam ficha sem validade (`422 RECIPE_WITHOUT_SHELF_LIFE` em `lines.{i}.recipe_id`, depois das recusas de hoje); a abertura copia os prazos por modo (`production_order_shelf_lives`); `PreviewItemOut.separated_quantity` no semi-preparado.

---

## 1. Objetivo

Criar o módulo `production` e a abertura de Ordens de Produção (OP):

1. as tabelas da OP inteira (abertura, conclusão e cancelamento), o contador de código `OP-AAAA-NNN` e o registro do módulo;
2. a **prévia** de uma seleção de sub-receitas: quanto cada uma pede de cada insumo e se o saldo livre cobre o consolidado (decisão 10);
3. a **abertura**: uma OP por sub-receita da seleção, com cópia das quantidades e reserva dos insumos, tudo ou nada (decisão 2).

## 2. Escopo

**Dentro do escopo**
- Estrutura do módulo (`src/modules/production/`), registro no `main.py` e no `alembic/env.py`.
- Models e migração de `production_orders`, `production_order_items` e `production_order_counters` (todas as colunas, inclusive as que a Production 02 preenche).
- `POST /orders/preview` e `POST /orders`.
- Arredondamento das quantidades (decisão 38).

**Fora do escopo**
- Concluir, cancelar e registrar perda: Production 02.
- Lista, cards e detalhe: Production 03.
- Busca de sub-receitas para a tela: rota existente do `recipes` (acordo §4.2).
- Telas: Production 04 a 06.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/__init__.py` | criar | Vazio |
| `backend/src/modules/production/public.py` | criar | Contrato vazio: nenhum módulo usa o `production` (§6.1) |
| `backend/src/modules/production/constants.py` | criar | Limites e formato do código (§6.2) |
| `backend/src/modules/production/quantities.py` | criar | Proporção e arredondamento (§6.3) |
| `backend/src/modules/production/errors.py` | criar | Erros da abertura (§6.8) |
| `backend/src/modules/production/database/__init__.py`, `database/model.py` | criar | Models (§6.4) |
| `backend/src/modules/production/database/repository.py` | criar | Contador e inserção (§6.6) |
| `backend/src/modules/production/schemas/__init__.py`, `schemas/orders.py` | criar | §5 |
| `backend/src/modules/production/services/__init__.py`, `services/opening.py` | criar | Prévia e abertura (§6.7) |
| `backend/src/modules/production/routers/__init__.py`, `routers/orders.py` | criar | Rotas (§4) |
| `backend/alembic/versions/<rev>_production_create_orders.py` | criar | §6.5 |
| `backend/alembic/env.py` | alterar | `import src.modules.production.database.model  # noqa: F401` |
| `backend/src/main.py` | alterar | `include_router` e `"/api/v1/production"` em `NO_STORE_PREFIXES` |
| `backend/src/modules/inventory/public.py` | alterar | Reexporta `format_quantity` (§6.9) |
| `backend/tests/test_architecture.py` | alterar | `format_quantity` em `INVENTORY_PUBLIC_API`; contrato vazio do `production` (caso 25) |
| `backend/tests/modules/production/__init__.py`, `conftest.py` | criar | Fixtures (§6.10) |
| `backend/tests/modules/production/test_production_quantities.py` | criar | Casos 01 a 04 |
| `backend/tests/modules/production/test_production_models.py` | criar | Casos 05 a 07 |
| `backend/tests/modules/production/test_orders_preview.py` | criar | Casos 08 a 13 |
| `backend/tests/modules/production/test_orders_create.py` | criar | Casos 14 a 23 |
| `backend/tests/modules/production/test_orders_concurrency.py` | criar | Caso 24 |

Conferido no código:
- `alembic/env.py` importa o model de cada módulo; `main.py` registra os routers um a um e tem `NO_STORE_PREFIXES` (`src/main.py:25`); o teste de arquitetura descobre os módulos sozinho (Tech-spec 01 §3).
- O contador segue o padrão de `recipes.repository.next_code_number` (upsert com `RETURNING`).
- `format_quantity` existe em `inventory/units.py` e não está no contrato; é a única função nova pedida a outro módulo (§6.9, pergunta da entrega).
- Fixtures do estoque e das fichas são reaproveitadas por import, como `tests/modules/recipes/conftest.py`. Nomes dos arquivos de teste novos não existem em `tests/`.

## 4. Contrato da API

Prefixo `/api/v1/production`, `Cache-Control: no-store`, **todos os papéis** (decisão 17), filtrado pela empresa do token.

| Método e rota | Sucesso | Erros |
|---------------|---------|-------|
| `POST /orders/preview` | `200` `SuccessResponse[OrderPreviewOut]` | `404 RECIPE_NOT_FOUND`, `422 RECIPE_NOT_SUB_RECIPE`, `422 RECIPE_INACTIVE`, `422 DUPLICATE_RECIPE`, `422` |
| `POST /orders` | `201` `SuccessResponse[list[CreatedOrderOut]]` | Os mesmos, mais `409 INSUFFICIENT_FREE_STOCK` |

A prévia nunca recusa por falta de saldo: ela mostra a falta. A abertura confere de novo, com os insumos travados (Inventory 14 §6.4).

Erros da seleção apontam a linha: `field = "lines.{i}.recipe_id"` (índice na ordem enviada); vale o primeiro erro encontrado, na ordem duplicada → não encontrada → não é sub-receita → inativa.

| Código | Status | Mensagem (texto de tela) |
|--------|--------|--------------------------|
| `DUPLICATE_RECIPE` | 422 | "Esta ficha já está na seleção. Ajuste a quantidade dela." |
| `RECIPE_NOT_FOUND` | 404 | "Ficha técnica não encontrada." |
| `RECIPE_NOT_SUB_RECIPE` | 422 | "Só sub-receitas abrem ordem de produção." |
| `RECIPE_INACTIVE` | 422 | "Esta ficha técnica está inativa." |
| `INSUFFICIENT_FREE_STOCK` | 409 | "Saldo livre insuficiente para abrir a produção." Em `details`, um item por insumo em falta, ordenados por nome: `field` = id do insumo, `message` = "Tomate Italiano: necessário 45 kg, livre 40 kg." |

## 5. Schemas

```python
OrderQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]


class OrderLineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipe_id: uuid.UUID
    quantity: OrderQuantity  # desired volume in the recipe's unit of control (decision 12)


class OrderSelectionRequest(BaseModel):
    """Body of the preview and of the opening: several sub-recipes at once (decision 2)."""

    model_config = ConfigDict(extra="forbid")

    lines: list[OrderLineRequest] = Field(min_length=1, max_length=SELECTION_MAX)


class StockStatus(StrEnum):
    AVAILABLE = "available"  # free (or balance) covers the requirement
    PARTIAL = "partial"  # covers at least half of it
    MISSING = "missing"  # covers less than half


class OrderItemRefOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit  # the item's display unit
    kind: ItemKind
    is_active: bool


class RecipeRefOut(BaseModel):
    id: uuid.UUID
    code: str  # "REC-001"
    name: str
    category_name: str


class PreviewItemOut(BaseModel):
    item: OrderItemRefOut
    required_quantity: Decimal  # display unit, 3 places
    free_quantity: Decimal  # display unit, 3 places; below zero when a loss cut into a reservation
    status: StockStatus  # of the consolidated requirement of the item


class PreviewOrderOut(BaseModel):
    recipe: RecipeRefOut
    unit: Unit  # unit of control: kg, l or un
    quantity: Decimal  # as sent, 3 places
    recipe_yield_quantity: Decimal  # yield of the recipe card, 3 places ("Rendimento da Ficha")
    items: list[PreviewItemOut]  # this order's own requirements, by recipe position
    status: StockStatus  # worst status among its items: the card's badge (decision 33)


class OrderPreviewOut(BaseModel):
    orders: list[PreviewOrderOut]  # in the order sent
    items: list[PreviewItemOut]  # consolidated over the selection, by item name (decision 10)
    can_open: bool  # every consolidated item is available


class CreatedOrderOut(BaseModel):
    id: uuid.UUID
    code: str  # "OP-2026-085"
    recipe: RecipeRefOut
```

No `PreviewOrderOut.items`, `required_quantity` é o da OP e `status`/`free_quantity` são do insumo consolidado (o mesmo insumo em duas fichas mostra o mesmo status nas duas).

## 6. Especificação técnica

### 6.1. `public.py`

Docstring do padrão (Inventory 12 §6.1) e `__all__: list[str] = []`. Nenhum módulo importa o `production` (decisão 1).

### 6.2. `constants.py`

```python
CODE_PREFIX = "OP-"
CODE_MIN_DIGITS = 3  # OP-2026-001 ... OP-2026-999, OP-2026-1000 (decision 13)
SELECTION_MAX = 20  # recipes per opening
PARTIAL_RATIO = Decimal("0.5")  # same ratio as the inventory's critical level (inventory decision 11)
QUANTITY_PLACES = Decimal("0.001")
BASE_PLACES = Decimal("0.0001")
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
```

`format_code(year: int, number: int) -> str` → `f"{CODE_PREFIX}{year}-{number:0{CODE_MIN_DIGITS}d}"`.

### 6.3. `quantities.py`

```python
def required_base(gross_base: Decimal, planned_base: Decimal, yield_base: Decimal, base_unit: BaseUnit) -> Decimal:
    """Gross quantity of one recipe yield scaled to the order (decision 38): whole g and ml,
    3 places in un, half up, never below the smallest step."""
    raw = gross_base * planned_base / yield_base
    step = Decimal(1) if base_unit is not BaseUnit.UN else QUANTITY_PLACES
    rounded = raw.quantize(step, rounding=ROUND_HALF_UP)
    return max(rounded, step)


def stock_status(available: Decimal, required: Decimal) -> StockStatus:
    if available >= required:
        return StockStatus.AVAILABLE
    if available >= required * PARTIAL_RATIO:
        return StockStatus.PARTIAL
    return StockStatus.MISSING
```

`planned_base = to_base(quantity, factor_to_base(unit))` (`inventory/public.py`). Com até 3 casas em kg ou L, a base sai inteira; em un, com até 3 casas: sempre exata.

### 6.4. Models

```python
class OrderStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CancelKind(StrEnum):
    UNUSED = "unused"  # "Insumos não usados" (decision 15)
    LOSS = "loss"  # "Houve perda" (decision 16)


class LossCategory(StrEnum):
    BURN = "burn"  # Queima
    CONTAMINATION = "contamination"  # Contaminação
    WEIGHING_ERROR = "weighing_error"  # Erro de Pesagem
    OTHER = "other"  # Outro


class ProductionOrder(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A production order of one sub-recipe (decision 2). Never edited after opening: only
    completion or cancellation fill the closing columns (Production 02)."""

    __tablename__ = "production_orders"
    __table_args__ = (
        UniqueConstraint("company_id", "code_year", "code_number", name="uq_production_orders_company_code"),
        CheckConstraint(f"status IN ({_values(OrderStatus)})", name="status_valid"),
        CheckConstraint("unit IN ('kg', 'l', 'un')", name="unit_valid"),
        CheckConstraint("planned_quantity > 0 AND planned_base > 0", name="planned_positive"),
        CheckConstraint("recipe_yield_quantity > 0 AND recipe_yield_base > 0", name="recipe_yield_positive"),
        CheckConstraint(
            "cancel_kind IS NULL OR cancel_kind IN ('unused', 'loss')", name="cancel_kind_valid"
        ),
        CheckConstraint(
            "loss_category IS NULL OR loss_category IN ('burn', 'contamination', 'weighing_error', 'other')",
            name="loss_category_valid",
        ),
        # Each status has its own columns (decisions 14 to 16)
        CheckConstraint(
            "(status = 'pending' AND closed_at IS NULL AND actual_base IS NULL AND cancel_kind IS NULL)"
            " OR (status = 'completed' AND closed_at IS NOT NULL AND actual_base > 0"
            " AND real_cost IS NOT NULL AND cancel_kind IS NULL)"
            " OR (status = 'cancelled' AND closed_at IS NOT NULL AND actual_base IS NULL"
            " AND cancel_kind IS NOT NULL AND justification IS NOT NULL)",
            name="status_columns_consistent",
        ),
        CheckConstraint(
            "(cancel_kind = 'loss' AND loss_category IS NOT NULL AND loss_cost IS NOT NULL)"
            " OR (cancel_kind IS DISTINCT FROM 'loss' AND loss_category IS NULL AND loss_cost IS NULL)",
            name="loss_columns_consistent",
        ),
        Index("ix_production_orders_company_status_created", "company_id", "status", "created_at"),
        Index("ix_production_orders_company_closed", "company_id", "closed_at"),
    )

    code_year: Mapped[int] = mapped_column(Integer, nullable=False)
    code_number: Mapped[int] = mapped_column(Integer, nullable=False)  # shown as OP-2026-084
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)  # decision 17
    # Copied from the recipe at opening: the order never changes (decision 12, D2)
    recipe_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("recipes.id", ondelete="RESTRICT"), nullable=False)
    recipe_code: Mapped[str] = mapped_column(String(20), nullable=False)
    recipe_name: Mapped[str] = mapped_column(String(120), nullable=False)
    recipe_normalized_name: Mapped[str] = mapped_column(String(120), nullable=False)  # search (Production 03)
    category_name: Mapped[str] = mapped_column(String(80), nullable=False)
    output_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False
    )
    unit: Mapped[str] = mapped_column(String(2), nullable=False)  # unit of control of the recipe
    recipe_yield_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    recipe_yield_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    planned_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed
    planned_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'pending'"))
    # Completion (Production 02)
    actual_quantity: Mapped[Decimal | None] = mapped_column(Numeric(14, 3))
    actual_base: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    yield_variance_percent: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))
    real_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    real_unit_cost_base: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    theoretical_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    theoretical_unit_cost_base: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    theoretical_missing_cost: Mapped[bool | None] = mapped_column(Boolean)
    # Cancellation (Production 02)
    cancel_kind: Mapped[str | None] = mapped_column(String(10))
    loss_category: Mapped[str | None] = mapped_column(String(20))
    justification: Mapped[str | None] = mapped_column(String(JUSTIFICATION_MAX_LENGTH))
    loss_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    # Both closings
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    closed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))


class ProductionOrderItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Requirement of one item, copied at opening (decision 12); posted values at closing."""

    __tablename__ = "production_order_items"
    __table_args__ = (
        UniqueConstraint("order_id", "item_id", name="uq_production_order_items_order_item"),
        CheckConstraint("required_base > 0", name="required_positive"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # recipe line order
    required_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # decision 38
    posted_total_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))  # Production 02
    posted_unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # per base unit


class ProductionOrderCounter(Base):
    """Last code number of a company in a year (decision 13). Upserted inside the opening."""

    __tablename__ = "production_order_counters"

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("companies.id", ondelete="RESTRICT"), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)
```

`JUSTIFICATION_MAX_LENGTH = 400` vem para o `constants.py` aqui (Production 02 D3). `_values` como no model do estoque.

### 6.5. Migração

Skill `migration`. Cria as três tabelas com as constraints e os índices do §6.4; `down_revision` = cabeça do momento (a da Transactions 11, se aplicada). Validar `upgrade` → `downgrade -1` (com confirmação) → `upgrade` no banco local e `alembic check` limpo.

### 6.6. Repositório

- `next_code_number(session, *, company_id, year) -> int`: upsert em `production_order_counters` com `RETURNING last_number`, como no `recipes`.
- `add_orders(session, orders: list[ProductionOrder], items: list[ProductionOrderItem]) -> None`: `add_all` + `flush`.

### 6.7. `services/opening.py`

**Seleção (comum à prévia e à abertura)** — `_resolve(session, ctx, payload) -> list[_PlannedOrder]`:

1. Ficha repetida → `DUPLICATE_RECIPE` na segunda ocorrência.
2. `recipes_public.get_production_recipes(ids)`; ausente → `RECIPE_NOT_FOUND`; `recipe_type` ≠ `SUB_RECIPE` → `RECIPE_NOT_SUB_RECIPE`; inativa → `RECIPE_INACTIVE` (decisões 3 e 19: a inativa só some de novas OPs).
3. Insumos de todas as fichas: `inventory_public.get_stock_items` (nome, unidade, base, tipo, status). Insumo inativo **entra** (decisão 20; o card mostra o insumo como está). A composição pode ter insumo semi-preparado: entra como qualquer insumo, sem descer a árvore (decisão 6).
4. Para cada ficha: `planned_base` (§6.3) e, por linha da composição, `required_base(...)` com a base do insumo.

**`preview_orders(session, ctx, payload) -> OrderPreviewOut`**: `_resolve`, `get_free_stock` (lote) dos insumos, consolidado por insumo (soma das OPs), `stock_status(free, required_consolidado)`, saída do §5 com quantidades por `to_display` na unidade de exibição. `can_open` = todos `available`. Leitura sem trava e sem escrita.

**`open_orders(session, ctx, payload) -> list[CreatedOrderOut]`**:

1. `_resolve`.
2. Ano do código: `datetime.now(UTC).year` (D4). Para cada ficha, na ordem enviada: `uuid.uuid4()` como id da OP e `next_code_number(company, year)`.
3. `inventory_public.reserve_stock(...)` com um `ReservationRequest` por OP (`StockReference(PRODUCTION, id, code)`, linhas `required_base`). `InsufficientFreeStockError` → `errors.insufficient_free_stock(shortages, items)` (§6.8); o rollback da requisição desfaz também o contador (nenhum número perdido).
4. `ProductionOrder` (cópia de código, nome, nome normalizado, categoria, insumo de saída, unidade, rendimento da ficha, volume e base; `created_by`, `created_by_name = ctx.name`) e `ProductionOrderItem` por linha (`position` da ficha); `add_orders`.
5. `commit`; log `production_orders_opened` com `company_id`, `actor_id` e os ids (sem nomes nem quantidades).

### 6.8. `errors.py`

Fábricas para os códigos do §4. `insufficient_free_stock(shortages, items)` monta `details` com `ErrorDetail(field=str(item_id), message=f"{name}: necessário {format_quantity(required)}, livre {format_quantity(max(available, 0))}.")`, quantidades convertidas pela `to_display` na unidade de exibição, ordenados por nome. Os erros de seleção recebem o índice da linha e montam `field=f"lines.{index}.recipe_id"`.

### 6.9. `inventory/public.py`

Uma linha: reexporta `format_quantity` de `inventory/units.py`, para as mensagens da produção falarem quantidades como o estoque ("45 kg", "0,75 kg"). Sem mudança de comportamento no estoque.

### 6.10. Fixtures de teste

`tests/modules/production/conftest.py` importa por nome as fixtures do estoque e das fichas (como `tests/modules/recipes/conftest.py`) e cria `kitchen`:

| Insumo | Base / exibição | Saldo | Custo médio |
|--------|-----------------|-------|-------------|
| Tomate Italiano | g / kg | 50000 | 0,008 |
| Cebola Branca | g / kg | 8000 | 0,005 |
| Alho Descascado | g / kg | 2000 | 0,03 |
| Sal Refinado | g / kg | 12000 | 0,002 |
| Ovo | un / un | 30 | 0,9 |

Fichas: **Molho de Tomate Rústico** (sub-receita REC-001, categoria "Bases, Molhos & Caldos", rendimento 3 L = 3000 ml; Tomate 9000, Cebola 600, Alho 150, Sal 7), **Massa Fresca** (sub-receita, rendimento 1 kg; Ovo 5, Sal 3), **Lasanha** (Prato Final) e **Caldo Antigo** (sub-receita inativa). Helper `selection(*lines)` monta o corpo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma tabela de OP com as colunas das três situações e `CHECK` por status | Uma migração só; o banco garante que nenhuma OP fica "meio fechada" |
| D2 | Código, nome, categoria e rendimento da ficha copiados na OP | A OP não muda depois de aberta (decisão 12); a busca por nome da ficha (Production 03) não pode ler as tabelas do `recipes` |
| D3 | Abertura devolve só id, código e ficha das OPs criadas | A tela volta para a Visão Geral com o aviso dos códigos (decisão 33); o detalhe é da Production 03 |
| D4 | Ano do código pelo relógio do servidor em UTC | Não há fuso por empresa (F13); uma OP aberta entre 21h e meia-noite de 31/12 (Brasília) leva o ano seguinte, sem efeito além do número |
| D5 | Status da linha: disponível ≥ 100%, parcial ≥ 50%, em falta < 50% | Reproduz o Figma ("Massa 12 kg com 4 kg" parcial; "Queijo 4 kg com 0,5 kg" em falta) com a mesma razão do nível crítico do estoque. Ver pergunta da entrega |
| D6 | Até 20 fichas por abertura | Limita a requisição e a tela; uma cozinha não abre mais que isso de uma vez |
| D7 | Prévia e abertura com o mesmo corpo e a mesma resolução | A prévia mostra exatamente o que a abertura vai reservar |

## 8. Ajustes em outras specs e regras

- **Inventory 14:** "Revisão N (data) — `format_quantity` entra no contrato público (Production 01 §6.9)."
- `rules/backend-architecture.md` §4: `format_quantity` no contrato do `inventory`; contrato do `production` vazio.
- `AGENT.md` §1: módulo `production` passa de "Planejado" para "Em implementação" ao concluir esta spec.

## 9. Critérios de aceite

- [ ] Módulo registrado; migração das três tabelas com `alembic check` limpo, `downgrade -1` e `upgrade` validados no banco local.
- [ ] Prévia com quantidades por OP e consolidado, status por insumo e `can_open`.
- [ ] Abertura cria uma OP por ficha com códigos seguidos `OP-AAAA-NNN`, cópia das quantidades e reservas; tudo ou nada.
- [ ] Erros da seleção apontam a linha; falta de saldo livre lista os insumos.
- [ ] Todos os papéis abrem; cada empresa só vê e reserva o que é seu.
- [ ] Casos da §10, teste de arquitetura e suíte completa do backend verdes.

## 10. Casos de teste

**`test_production_quantities.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `required_base(9000, 15000, 3000, g)`; `(600, 4000, 3000, g)`; `(7, 1000, 3000, g)` | 45000; 800; 2 (2,333 arredonda para baixo) |
| 02 | `required_base(7, 100, 3000, g)` (0,233 g) | 1 (mínimo) |
| 03 | `required_base(5, 1000, 3000, un)`; `(5, 1, 3000, un)` | 1.667; 0.002 |
| 04 | `stock_status` com disponível 12/12, 6/12, 5.999/12, 0/12, −1/12 | `available`, `partial`, `missing`, `missing`, `missing` |

**`test_production_models.py`** (`begin_nested` + `IntegrityError`)

| # | Caso | Esperado |
|---|------|----------|
| 05 | OP `pending` com `closed_at`; `completed` sem `real_cost`; `cancelled` sem `justification` | Recusadas |
| 06 | `cancel_kind = loss` sem `loss_category`; `loss_category` com `cancel_kind = unused` | Recusadas |
| 07 | Mesmo `(company_id, code_year, code_number)` duas vezes; mesmo insumo duas vezes na OP | Recusados |

**`test_orders_preview.py`**

| # | Caso | Esperado |
|---|------|----------|
| 08 | Molho 15 L, como cozinheiro | `200`; OP com `unit` "l", `quantity` "15.000", `recipe_yield_quantity` "3.000", itens Tomate 45, Cebola 3, Alho 0.75, Sal 0.035 kg, todos `available`; consolidado igual; `can_open` true |
| 09 | Molho 15 L e Massa 2 kg | Consolidado com o Sal somado (35 g + 6 g = 0.041 kg); itens de cada OP separados |
| 10 | Molho 20 L (Tomate 60 kg com 50 livres; Alho 1 kg com 2 livres) | Tomate `partial`, OP `partial`, `can_open` false; nada gravado (nenhuma reserva, nenhum contador) |
| 11 | Reserva ativa de 45 kg de Tomate de outra OP; Molho 15 L | Tomate `free_quantity` "5.000", `missing` |
| 12 | Erros: Molho duas vezes; id inexistente; id da empresa B; Lasanha; Caldo Antigo; `lines` vazio; 21 linhas; quantidade 0, "1.2345" e número JSON | `422 DUPLICATE_RECIPE` (`lines.1.recipe_id`); `404 RECIPE_NOT_FOUND` (dois); `422 RECIPE_NOT_SUB_RECIPE`; `422 RECIPE_INACTIVE`; `422` de validação nos demais |
| 13 | Insumo da composição inativado | Entra na prévia com `is_active` false (decisão 20) |

**`test_orders_create.py`**

| # | Caso | Esperado |
|---|------|----------|
| 14 | Molho 15 L como cozinheiro | `201`; uma OP `OP-<ano>-001` `pending`, `created_by` e `created_by_name` do cozinheiro, cópia da ficha (código, nome, categoria, rendimento), `planned_base` 15000, quatro linhas com `required_base` 45000/3000/750/35 em ordem de posição; quatro reservas ativas com o código da OP |
| 15 | Molho e Massa na mesma abertura, depois mais um Molho | Códigos 001 e 002 na ordem enviada; depois 003 |
| 16 | Admin e estoquista | `201` |
| 17 | Molho 20 L (Tomate em falta) | `409 INSUFFICIENT_FREE_STOCK`, `details` com "Tomate Italiano: necessário 60 kg, livre 50 kg."; nenhuma OP, linha, reserva ou número de contador gravado (a próxima abertura recebe 001) |
| 18 | Molho 15 L e Molho Verde (outra sub-receita com Tomate 10 kg) juntos | `409` com Tomate "necessário 55 kg, livre 50 kg."; nenhuma das duas criada |
| 19 | Sub-receita com insumo semi-preparado (Caldo Base) na composição | Reserva do insumo do Caldo, não dos insumos dele (decisão 6) |
| 20 | Ficha renomeada depois da abertura | A OP continua com o nome copiado |
| 21 | Erros de seleção do caso 12 | Mesmas respostas; nada gravado |
| 22 | Isolamento: empresa B abre o Molho dela com o mesmo nome | Código `OP-<ano>-001` na B também; reservas e livre de cada empresa separados |
| 23 | Resposta | Lista com `id`, `code` e `recipe` de cada OP, na ordem enviada |

**`test_orders_concurrency.py`**

| # | Caso | Esperado |
|---|------|----------|
| 24 | `committed_company`; Tomate 50 kg; duas aberturas simultâneas de Molho 15 L e Molho 12 L (45 + 36 kg) | Uma `201`, outra `409 INSUFFICIENT_FREE_STOCK`; códigos sem repetição |

**`tests/test_architecture.py`**

| # | Caso | Esperado |
|---|------|----------|
| 25 | `INVENTORY_PUBLIC_API` com `format_quantity`; `src.modules.production.public.__all__` | Conjuntos iguais; o do `production` vazio |
