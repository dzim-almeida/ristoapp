# Inventory 54 — Fornecedor na Entrada, origem `purchasing` e contrato de compras

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md), [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) |
| Bloqueia     | Specs da Onda 2 do `purchasing` (recebimento e estorno do pedido, E-01 a E-04); spec de frontend da Nova movimentação com fornecedor (fase 4) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 3, 5, 7, 9, 15 e 17; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) I-03, I-04 e base de E-01 e E-03; [Transactions 02](../../transactions/completed/SPEC-02-CREATE-MOVEMENT-TRANSACTIONS.md) (Entrada) e [Transactions 04](../../transactions/completed/SPEC-04-REVERSAL-TRANSACTIONS.md) (estorno). Sem frame |

> **Aprovada (2026-12-18):** o usuário aprovou a spec com as recomendações A das perguntas Q1 (FK composta), Q2 (preço volta no estorno), Q3 (fachada interna `supplier_bridge`) e Q4 (admin e estoquista mudam a situação) e as decisões leves.

> **Revisão 1 (2026-12-18) — Entrada com o mesmo custo passa a ser a dona do preço (specs da Onda 2 de Compras; Q6 A, aprovada pelo usuário em 2026-12-18):** ([Purchasing 04](../../purchasing/completed/SPEC-04-RECEIPTS-PURCHASING.md) §6.3)
> - **Motivo:** a correção de valor do recebimento grava a Entrada nova **antes** de estornar a antiga (o estorno exige saldo, caso 28). Se o custo unitário for o mesmo (correção só da quantidade), `apply_price` não grava nada, o `price_movement_id` continua o da Entrada antiga e o estorno dela devolve o preço anterior ao recebimento (§6.6). O mesmo acontece hoje com duas Entradas manuais de mesmo custo e o estorno da primeira.
> - **Mudança:** `record_entry_price` (§6.6) com o **mesmo valor** não grava histórico nem muda `price_updated_at`, mas passa `price_source = entry` e `price_movement_id` para a Entrada nova. Um preço igual confirmado por uma Entrada mais nova pertence a ela; o estorno da antiga deixa de mexer no preço. Correção manual com o mesmo valor (`source = manual`) continua sem mudar nada.
> - **Onde:** `services/supplier_bridge.py` (`record_entry_price`) e `services/supplier_items.py` (`apply_price` ganha `take_ownership: bool = False`, usado só pela Entrada; [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md), Revisão 2).
> - **Casos:** o caso 10 passa a esperar `price_movement_id` da segunda Entrada (sem histórico novo, `price_updated_at` igual). Caso novo 37 (`test_movements_supplier.py`): duas Entradas manuais de mesmo custo, estorno da primeira → preço igual, sem histórico `reversal`. Caso novo 38 (`test_purchase_ledger_public.py`): `post_purchase_entry` com o mesmo custo e depois `reverse_purchase_entry` da anterior → preço igual.


> **Revisão 3 (2026-12-19) — Revisão 1 implementada:** o código da Revisão 1 (`take_ownership` em `apply_price` e em `record_entry_price`) só entrou na sessão da [Purchasing 04](../../purchasing/completed/SPEC-04-RECEIPTS-PURCHASING.md), que depende dele (caso 31 dela); caso 38 em `test_purchase_ledger_public.py`. A Entrada só toma o dono do preço quando o vínculo já tem `price_updated_at` (um preço de dados antigos sem origem não é tocado).

> **Revisão 2 (2026-12-18) — vocabulário (Compra e Pedido, usuário):** o texto do erro `PURCHASE_MOVEMENT_NOT_REVERSIBLE` passa a ser "Entradas de compras só podem ser estornadas pela compra, em Compras." (antes "pedidos de compra… pelo pedido"). Só texto; código, status e regra não mudam. Aplicado em `inventory/errors.py`.
---

## 1. Objetivo

A Entrada ganha o **fornecedor opcional** (I-03): só um fornecedor **ativo e vinculado** ao insumo é aceito, e a Entrada com fornecedor **atualiza o preço desse fornecedor** pelo custo unitário dela, **na mesma transação**, com o insumo travado (I-04, decisões 7 e 9). Vale para a Entrada manual de Movimentações e, pelo contrato, para o recebimento de pedido da Onda 2.

O livro-razão passa a aceitar a origem **`purchasing`**, e o `public.py` ganha **as duas funções da decisão 5**: gravar a Entrada de um pedido e estornar uma linha de origem `purchasing`. O estorno direto em Movimentações de uma linha dessa origem continua recusado.

## 2. Escopo

**Dentro do escopo**
- `stock_movements.supplier_id` (opcional, só em `purchase`), com migração.
- `StockOrigin.PURCHASING` e os `CHECK` que amarram a origem aos tipos `purchase` e `reversal`.
- `supplier_id` no corpo da Entrada (`POST /movements`) e `supplier` no `MovementOut`.
- Validação do vínculo e atualização do preço do fornecedor na mesma transação, pela fachada `supplier_bridge`.
- Volta do preço quando a Entrada que o definiu é estornada (Q2, recomendação A), no estorno manual e no do contrato.
- `post_purchase_entry` e `reverse_purchase_entry` no `public.py` (decisão 5), com os DTOs.
- Estorno em Movimentações recusa a origem `purchasing` com código próprio.
- Cards de Movimentações: estorno de origem `purchasing` conta por linha (D8).
- Testes de arquitetura (`INVENTORY_PUBLIC_API` e a lista da data do fato).

**Fora do escopo**
- Pedido, recebimento, correção e estorno pelo pedido (E-01 a E-04): specs da Onda 2 do `purchasing`, que chamam este contrato.
- Senha do admin no estorno do pedido: quem confere é o `purchasing` (`auth.public.verify_user_password`, decisão 17), antes de chamar `reverse_purchase_entry` (D5).
- Leituras de fornecedor e preço para o pedido (fornecedor sugerido, preço de referência, decisão 11): Onda 2, quando o `purchasing` precisar (`public.py` cresce sob demanda).
- Fornecedor na importação de movimentações por planilha: continua sem fornecedor (D9).
- Filtro de Movimentações por fornecedor: nenhuma tela da V2 pede.
- Telas: spec de frontend, depois do design.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `StockOrigin.PURCHASING`; `StockMovement.supplier_id`; FK composta e `CHECK`s (§6.1) |
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `PurchaseRequest.supplier_id`; `MovementSupplierOut`; `MovementOut.supplier` (§5) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `stage_movement` com fornecedor e `reference`; `stage_reversal` extraído de `reverse_movement`; recusa da origem `purchasing`; fornecedor em `build_movement_outs` (§6.2 a §6.4) |
| `backend/src/modules/inventory/services/purchase_ledger.py` | criar | `post_purchase_entry`, `reverse_purchase_entry`, `PostedPurchase`, `ReversedPurchase` (§6.5) |
| `backend/src/modules/inventory/services/supplier_bridge.py` | alterar | `check_entry_supplier`, `record_entry_price`, `revert_entry_price`, `supplier_names` (§6.6) |
| `backend/src/modules/inventory/database/supplier_repository.py` | alterar | `get_supplier_for_entry` (`FOR SHARE`), `price_before(...)`, `supplier_names` (§6.6) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `summary_totals`: estorno `purchasing` conta por linha (§6.7) |
| `backend/src/modules/inventory/errors.py` | alterar | `supplier_not_found_for_entry`, `supplier_inactive(field)`, `supplier_not_linked`, `purchase_movement_not_reversible` (§4) |
| `backend/src/modules/inventory/public.py` | alterar | Bloco "Purchases, for the purchasing module (Inventory 54)" (§6.5) |
| `backend/alembic/versions/<rev>_inventory_add_supplier_to_movements.py` | criar | §6.8 |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os 5 nomes; `LEDGER_DATE_OF_THE_FACT` troca `("movements.py", "reverse_movement")` por `("movements.py", "stage_reversal")` (§6.3) |
| `backend/src/modules/inventory/README.md` | alterar | `services/purchase_ledger.py` na linha de `services/`; `purchasing` entre quem usa o `public.py` (Onda 2) |
| `backend/tests/modules/inventory/test_movements_supplier.py` | criar | Casos 01 a 16 |
| `backend/tests/modules/inventory/test_purchase_ledger_public.py` | criar | Casos 17 a 30 |
| `backend/tests/modules/inventory/test_movements_supplier_concurrency.py` | criar | Casos 31 a 34 (`committed_company`) |
| `backend/tests/modules/inventory/test_movements_supplier_migration.py` | criar | Casos 35 e 36 (Postgres local) |

Conferido no código (2026-12-18):
- `stage_movement` (`services/movements.py:160`) trava o insumo (`lock_item`), recusa inativo e produzido na Entrada e grava por `ledger.append(..., effective_at=received_at)`; é chamada por `create_movement` e pela importação (`movement_imports.py:202` e `:221`, sempre sem fornecedor: `supplier_id` padrão `None` não muda a importação).
- `reverse_movement` (`:347`) recusa toda linha com origem; a última recusa (`origin is not None`) responde `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` com texto de ordem de produção. Os testes que esperam esse código (`test_label_use_reversal.py:224`, `test_sale_origin_api.py:124`, `test_losses_ledger.py:205`, `production/test_cancel_loss_ledger.py:147`) usam origem `production` ou de vendas e **não mudam**: a recusa nova vem antes, só para `purchasing`.
- `is_reversible` do `MovementOut` já é `false` com origem: a linha `purchasing` não oferece estorno na tela.
- `StockOrigin` alimenta o `CHECK origin_valid` (`_values(StockOrigin)`): a migração recria esse `CHECK`. O filtro `origin` de `GET /movements` aceita o valor novo sem mudança de código.
- `tests/test_architecture.py` confere `INVENTORY_PUBLIC_API` exata e a lista `LEDGER_DATE_OF_THE_FACT` de quem chama `ledger.append(..., effective_at=)`; mover a chamada do estorno para `stage_reversal` muda só o nome da função na lista (arquivo de apoio).
- `summary_totals` (`database/repository.py:860` a `:874`) conta estornos de documento por `origin:reference_id`: os de vendas e contagem são do documento inteiro. O de compras é por linha (decisão 17), daí o D8.
- `PurchaseRequest` usa `MovementQuantity` e `InitialCostRequest` com `DecimalText`: quem monta o request com `Decimal` já validado usa `model_construct` (aprendizado `_shared/2026-12-02-decimal-text-rejects-validated-decimal.md`).
- O `MovementOut` do frontend (`features/movements/schemas`) é `z.object` sem `.strict()`: o campo novo não quebra a tela de hoje (`api-contract.md` §7.2). A spec de frontend da fase 4 passa a lê-lo.

## 4. Contrato da API

### 4.1. `POST /api/v1/inventory/movements` (Entrada)

Papéis de hoje (admin e estoquista). Corpo da Entrada (`movement_type: "purchase"`) ganha:

```json
{ "supplier_id": "6f1c…" }   // opcional; null ou ausente = sem fornecedor (como hoje)
```

Ordem das recusas: as de hoje até a unidade e a embalagem; depois o fornecedor; depois o livro.

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `SUPPLIER_NOT_FOUND` | `404` | `supplier_id` | Fornecedor inexistente ou de outra empresa |
| `SUPPLIER_INACTIVE` | `409` | `supplier_id` | Fornecedor inativo |
| `SUPPLIER_NOT_LINKED` | `422` | `supplier_id` | Fornecedor ativo, mas sem vínculo com o insumo |

Mensagens: `SUPPLIER_NOT_LINKED` → "Este fornecedor não está vinculado ao insumo. Vincule-o no detalhe do insumo ou no fornecedor." (`SUPPLIER_NOT_FOUND` e `SUPPLIER_INACTIVE` com os textos da Inventory 52 e 53).

`MovementOut` ganha `supplier` (`{ "id", "name" }` ou `null`) em toda rota que o devolve (`GET /movements`, `POST /movements`, `POST /movements/{id}/reversal`). A linha de estorno traz `supplier: null` (o fornecedor fica na Entrada, D2).

### 4.2. `POST /api/v1/inventory/movements/{movement_id}/reversal`

Linha com origem `purchasing`:

| Código | Status | Mensagem |
|--------|--------|----------|
| `PURCHASE_MOVEMENT_NOT_REVERSIBLE` | `409` | "Entradas de compras só podem ser estornadas pela compra, em Compras." |

O estorno de uma Entrada manual com fornecedor segue as regras de hoje e, se o preço do fornecedor veio dela, devolve o preço anterior (§6.6).

### 4.3. Contrato público (sem rota HTTP)

`post_purchase_entry` e `reverse_purchase_entry` (§6.5). Erros de negócio sobem como os `AppError` do `inventory` (os mesmos códigos da rota, como fazem as gravações do aparelho, Inventory 22); uso errado do contrato sobe `InventoryContractError` (um bug de quem chama, `500`).

## 5. Schemas (`schemas/movements.py`)

```python
class PurchaseRequest(BaseModel):
    ...  # fields of today
    supplier_id: uuid.UUID | None = None  # active and linked to the item (I-03); updates its price (I-04)


class MovementSupplierOut(BaseModel):
    id: uuid.UUID
    name: str  # name of today (the supplier may be renamed; the ledger keeps the id)


class MovementOut(BaseModel):
    ...  # fields of today
    origin: StockOrigin | None  # "production", "sales", "stock_count" or "purchasing"; null for manual lines
    supplier: MovementSupplierOut | None  # the supplier of an Entrada; null otherwise
```

## 6. Especificação técnica

### 6.1. Model (`database/model.py`)

```python
class StockOrigin(StrEnum):
    PRODUCTION = "production"
    SALES = "sales"
    STOCK_COUNT = "stock_count"
    PURCHASING = "purchasing"  # receipts of purchase orders (purchasing decision 5)
```

Em `StockMovement`:

```python
# The supplier of an Entrada (Inventory 54); the supplier tables are kept apart (purchasing decision 7)
ForeignKeyConstraint(
    ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
    name="fk_stock_movements_supplier_suppliers", ondelete="RESTRICT",
),
CheckConstraint("supplier_id IS NULL OR movement_type = 'purchase'", name="supplier_only_on_purchase"),
# A purchasing line is the Entrada of a receipt or its reversal (purchasing decisions 5 and 17)
CheckConstraint(
    "origin IS DISTINCT FROM 'purchasing' OR movement_type IN ('purchase', 'reversal')",
    name="purchasing_origin_types",
),
...
supplier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
```

- `RESTRICT`: fornecedor nunca é excluído (decisão 8); a FK composta (Q1) impede fornecedor de outra empresa no livro.
- Sem índice novo em `supplier_id`: nenhuma leitura da Onda 1 filtra por ele. A Onda 2 cria o índice se o "fornecedor da última compra" (decisão 11) ler o livro.
- Como as FKs compostas exigem a tabela `suppliers` no `metadata`, o `model.py` não importa o `supplier_model.py` (a fachada não deixa): quem carrega é o `alembic/env.py` (Inventory 52) e a própria cadeia de imports do app (`services/movements.py` → `supplier_bridge` → `supplier_repository` → `supplier_model`).

### 6.2. `stage_movement` com fornecedor e referência

```python
async def stage_movement(
    session: AsyncSession, ctx: SecurityContext, payload: CreateMovementRequest, *,
    movement_id: uuid.UUID | None = None,
    reference: StockReference | None = None,  # Inventory 54: the receipt of a purchase order
) -> StockMovement:
    item = await lock_item(session, ctx, payload.item_id)
    ...  # checks of today: inactive, semi-prepared Entrada, received_at, unit or package
    link = None
    if isinstance(payload, PurchaseRequest) and payload.supplier_id is not None:
        # After the item lock: item → supplier → link, the order of every price write (Inventory 53 §6.2.5)
        link = await supplier_bridge.check_entry_supplier(session, ctx, item.id, payload.supplier_id)
    ...  # balance, costs and the StockMovement of today
    movement.supplier_id = payload.supplier_id if link is not None else None
    if reference is not None:
        movement.origin, movement.reference_id, movement.reference_code = reference.origin, reference.id, reference.code
    await ledger.append(session, ctx, movement, effective_at=received_at)
    if link is not None:
        await supplier_bridge.record_entry_price(session, ctx, link, movement)  # same transaction (decision 7)
    ...
```

- `reference` só é aceito numa Entrada (`InventoryContractError` em outro tipo): é a origem `purchasing` que o `CHECK` exige.
- O preço gravado é o `unit_cost` da linha (R$ por unidade-base, 8 casas), o mesmo que alimenta o custo médio. Entrada por embalagem grava o custo por base da embalagem (total ÷ quantidade na base).
- "O último valor vence" pela ordem de gravação, não pela data do recebimento: uma Entrada com `received_at` no passado também passa a ser o preço atual (D3).

### 6.3. Estorno: `stage_reversal` e a recusa da origem `purchasing`

`reverse_movement` é dividido sem mudar comportamento:

```python
async def stage_reversal(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, original: StockMovement, *, reason: str,
) -> StockMovement:
    """The reversal line of `original`, with the item locked and the rules of the caller already checked:
    balance, lots, the date of the fact (count decision 148), the unique index race (D4 of Transactions 04)
    and the supplier price back (Inventory 54, Q2). The reversal keeps the origin and the reference of the
    original. No commit."""
```

- O corpo é o trecho de hoje a partir de `labels = await lots.loss_labels_to_restore(...)` até o `except IntegrityError`, mais `origin`/`reference_id`/`reference_code` copiados da linha original e `await supplier_bridge.revert_entry_price(session, ctx, original, reversal)` dentro do mesmo savepoint.
- `reverse_movement` mantém: `404`, senha, `lock_item`, recusas por origem, tipo, já estornado e insumo inativo; chama `stage_reversal`; `commit`; log. A recusa nova entra **antes** da genérica:

```python
if original.origin == StockOrigin.PURCHASING:
    raise errors.purchase_movement_not_reversible()  # only the order reverses it (purchasing decision 5)
```

- Na lista `LEDGER_DATE_OF_THE_FACT` do teste de arquitetura, `("movements.py", "reverse_movement")` vira `("movements.py", "stage_reversal")`: é a mesma chamada, movida.

### 6.4. `build_movement_outs`

Uma consulta a mais por página: `supplier_bridge.supplier_names(session, ctx, ids)` com os `supplier_id` das linhas; `supplier=MovementSupplierOut(...)` quando a linha tem fornecedor.

### 6.5. Contrato público (`services/purchase_ledger.py` e `public.py`)

```python
@dataclass(frozen=True, slots=True)
class PostedPurchase:
    movement_id: uuid.UUID
    code: str  # "MV-..." of the Entrada
    item_id: uuid.UUID
    quantity: Decimal  # base unit
    total_value: Decimal  # 2 places
    unit_cost: Decimal  # per base unit, 8 places: the price the supplier got, if any
    supplier_id: uuid.UUID | None


@dataclass(frozen=True, slots=True)
class ReversedPurchase:
    reversal_id: uuid.UUID
    code: str  # "MV-..." of the reversal line
    movement_id: uuid.UUID  # the Entrada it reverses


async def post_purchase_entry(
    session: AsyncSession, ctx: SecurityContext, payload: PurchaseRequest, *, reference: StockReference
) -> PostedPurchase:
    """The Entrada of one received order item (purchasing decisions 5 and 15), with origin purchasing and
    the order code as reference, by the same rules as POST /movements: item locked, supplier active and
    linked, price updated in the same transaction. Business refusals raise the inventory AppErrors.
    reference.origin must be PURCHASING. No commit: the receipt of the caller owns the transaction."""


async def reverse_purchase_entry(
    session: AsyncSession, ctx: SecurityContext, movement_id: uuid.UUID, *, reference: StockReference, reason: str
) -> ReversedPurchase:
    """Reverses one Entrada written by post_purchase_entry for this reference (purchasing decision 17).
    The caller checked the role (admin) and the password (auth.public.verify_user_password): the inventory
    does not. Refusals: MOVEMENT_NOT_FOUND, MOVEMENT_ALREADY_REVERSED, ITEM_INACTIVE, INSUFFICIENT_STOCK.
    A line of another origin, of another reference or not an Entrada: InventoryContractError. No commit."""
```

- `reverse_purchase_entry`: `repository.get_movement` (empresa) → confere origem, referência e tipo → `lock_item` → já estornado → insumo inativo → `reason` com `REVERSAL_REASON_MIN_LENGTH` a `MOVEMENT_REASON_MAX_LENGTH` caracteres depois de `strip` (`InventoryContractError` fora disso: o `purchasing` valida no schema dele) → `stage_reversal`.
- Log dos dois com ids e `reference_id`; nunca valores em R$.

`public.py`, bloco novo:

```python
# Purchases, for the purchasing module (Inventory 54, purchasing decision 5): the Entrada of a received
# order item and its reversal. Nothing commits.
from src.modules.inventory.schemas.movements import PurchaseRequest
from src.modules.inventory.services.purchase_ledger import (
    PostedPurchase,
    ReversedPurchase,
    post_purchase_entry,
    reverse_purchase_entry,
)
```

`__all__` e `INVENTORY_PUBLIC_API` ganham `PurchaseRequest`, `PostedPurchase`, `ReversedPurchase`, `post_purchase_entry`, `reverse_purchase_entry`. `StockOrigin` e `StockReference` já estão no contrato.

### 6.6. Fachada (`services/supplier_bridge.py`)

```python
async def check_entry_supplier(session, ctx, item_id: uuid.UUID, supplier_id: uuid.UUID) -> SupplierItem:
    """The supplier of an Entrada (I-03): of the company (404 SUPPLIER_NOT_FOUND, field supplier_id), active
    (409 SUPPLIER_INACTIVE) and linked to the item (422 SUPPLIER_NOT_LINKED). Locks the supplier FOR SHARE
    (an inactivation waits for the Entrada) and the link FOR NO KEY UPDATE with populate_existing. The
    caller locked the item."""


async def record_entry_price(session, ctx, link: SupplierItem, movement: StockMovement) -> None:
    """I-04: the price of the link becomes movement.unit_cost (source entry, movement id), with history.
    The same value writes nothing (supplier_items.apply_price)."""


async def revert_entry_price(session, ctx, original: StockMovement, reversal: StockMovement) -> None:
    """Q2, recommendation A: when the current price of the link came from `original` (price_movement_id),
    it goes back to the price before it in the history of the pair (None if there was none), source
    reversal, movement id of the reversal. Unlinked pair, or a price set later: nothing changes. The caller
    locked the item."""


async def supplier_names(session, ctx, supplier_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, str]: ...
```

- "O preço antes dela" é a linha de histórico do par imediatamente anterior (por `created_at`, depois `id`) à linha com `movement_id = original.id` (`supplier_repository.price_before`).
- O estorno manual de uma Entrada manual com fornecedor (Movimentações) e o do contrato passam pelo mesmo `stage_reversal`, então os dois devolvem o preço.

### 6.7. Cards de Movimentações (`summary_totals`)

O `reversal_key` passa a ser o `id` da linha também para a origem `purchasing`:

```python
reversal_key = case(
    (or_(reversal_lines.c.origin.is_(None), reversal_lines.c.origin == StockOrigin.PURCHASING), cast(reversal_lines.c.id, Text)),
    else_=reversal_lines.c.origin + ":" + cast(reversal_lines.c.reference_id, Text),
)
```

Dois itens corrigidos no mesmo pedido são dois estornos (decisão 17: estorno por item).

### 6.8. Migração (`inventory: add supplier to movements`)

- `upgrade()`: `add_column("stock_movements", supplier_id UUID NULL)`; cria `fk_stock_movements_supplier_suppliers` (composta), `ck_stock_movements_supplier_only_on_purchase` e `ck_stock_movements_purchasing_origin_types`; troca `ck_stock_movements_origin_valid` pela lista com `'purchasing'`. O livro tem trigger que barra `UPDATE`: a migração não atualiza linha nenhuma (coluna nova nula).
- `downgrade()`: refaz `origin_valid` sem `'purchasing'` (falha se já houver linha de compras: correto, não há como descer sem perder o vínculo com o pedido), apaga os dois `CHECK`, a FK e a coluna. **Apaga o fornecedor das Entradas** (confirmação do usuário antes de validar).
- Encadeada na migração da Inventory 53.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Fornecedor da Entrada em `stock_movements.supplier_id`, só em `purchase`, com FK composta | Acordo §3 ("fornecedor opcional na Entrada, migração"); o histórico de preço não basta, porque a Entrada com o mesmo preço não gera histórico. A Onda 2 lê o "fornecedor da última compra" (decisão 11) daqui |
| D2 | A linha de estorno não leva fornecedor | O fornecedor é fato da Entrada; o estorno aponta para ela (`reversal_of`) |
| D3 | O preço do fornecedor é o `unit_cost` da Entrada; o último gravado vence, mesmo com data de recebimento no passado | Decisão 9 ("o último valor vence"); a data do fato não muda a ordem do livro (`backend-architecture.md` §5.1) |
| D4 | Validação e preço pela fachada `supplier_bridge`, com a ordem de trava insumo → fornecedor → vínculo | Decisão 7 (sem gancho, mesma transação) e Inventory 53 §6.2.5 |
| D5 | O contrato não confere papel nem senha; o `purchasing` confere antes de estornar | Como os outros contratos (`post_stock_count`, `post_production_output`): o caso de uso de quem chama é dono da autorização. A senha é do `auth`, que o `purchasing` já usa |
| D6 | Erros de negócio do contrato sobem como `AppError` do `inventory` | O recebimento mostra a mesma mensagem da Entrada manual; precedente das gravações do aparelho (Inventory 22) |
| D7 | Estorno do contrato mantém origem e referência da linha original | O pedido acha a Entrada e o estorno pela mesma referência; os `CHECK` de origem valem para o estorno |
| D8 | No card de estornos, o de compras conta por linha | Decisão 17: estorno por item, não do pedido inteiro |
| D9 | Importação por planilha segue sem fornecedor | Não está na V2; `supplier_id` padrão `None` não muda a importação |
| D10 | Estorno que desfaz a Entrada que definiu o preço devolve o preço anterior | Pergunta **Q2**, recomendação A (aprovada): preço de uma Entrada estornada é, quase sempre, um erro |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Transactions 02](../../transactions/completed/SPEC-02-CREATE-MOVEMENT-TRANSACTIONS.md): revisão — `supplier_id` na Entrada.
- [Transactions 04](../../transactions/completed/SPEC-04-REVERSAL-TRANSACTIONS.md): revisão — `PURCHASE_MOVEMENT_NOT_REVERSIBLE` e a volta do preço.
- `rules/backend-architecture.md` §4, contrato do `inventory`: item "Compras, para o `purchasing` (Inventory 54)" com os 5 nomes e a regra de quem confere a senha.
- `docs/inventory/SUMMARY.md`, `docs/inventory/CHANGELOG.md`, `docs/transactions/SUMMARY.md` e `docs/transactions/CHANGELOG.md`.
- `docs/purchasing/README.md`: a Onda 1 pronta no backend.

## 9. Critérios de aceite

- [x] Entrada aceita fornecedor ativo e vinculado e recusa os outros casos com os códigos do §4.1 (casos 01 a 07).
- [x] Entrada com fornecedor atualiza o preço na mesma transação, com histórico; o mesmo valor não grava nada; Entrada recusada não muda preço (casos 08 a 11).
- [x] `MovementOut.supplier` em lista, criação e estorno (casos 12 e 13).
- [x] Estorno em Movimentações recusa a origem `purchasing`; estorno de Entrada manual com fornecedor devolve o preço anterior só se ele veio dela (casos 14 a 16).
- [x] `post_purchase_entry` grava com origem `purchasing` e referência, sem `commit`, com as mesmas recusas da rota (casos 17 a 23).
- [x] `reverse_purchase_entry` estorna só linha de compra da mesma referência, sem `commit`, com as recusas e a volta do preço (casos 24 a 30).
- [x] Concorrência sem impasse nem preço errado (casos 31 a 34).
- [x] Migração sobe e desce; `alembic check` limpo (casos 35 e 36).
- [x] `tests/test_architecture.py` verde com as listas novas; suíte completa do backend verde.

## 10. Casos de teste

### `test_movements_supplier.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Entrada sem `supplier_id` (e com `null`) | `201` como hoje; `supplier=null` |
| 02 | Entrada com fornecedor ativo e vinculado | `201`; `supplier={id, name}`; linha com `supplier_id` no banco |
| 03 | Fornecedor de outra empresa ou inexistente | `404 SUPPLIER_NOT_FOUND`, `field=supplier_id` |
| 04 | Fornecedor inativo (vinculado) | `409 SUPPLIER_INACTIVE`, `field=supplier_id` |
| 05 | Fornecedor ativo sem vínculo com o insumo | `422 SUPPLIER_NOT_LINKED`, `field=supplier_id` |
| 06 | `supplier_id` numa Saída, Perda ou Ajuste | `422 VALIDATION_ERROR` (campo extra) |
| 07 | Insumo inativo com fornecedor | `409 ITEM_INACTIVE` (a recusa de hoje vem antes) |
| 08 | Entrada de 2 kg a R$ 70,00 total com fornecedor sem preço | Preço do vínculo `0.03500000` por g; `GET /items/{id}/suppliers` devolve `"35.0000"` / kg, `price_source=entry`; histórico com `movement_id` da linha |
| 09 | Entrada por embalagem (caixa de 12 un a R$ 30,00) | Preço `2.50000000` por un |
| 10 | Segunda Entrada com o mesmo custo unitário | Sem histórico novo; `price_updated_at` igual |
| 11 | Entrada recusada por `UNIT_NOT_ALLOWED` depois de validar o fornecedor | Preço e histórico iguais aos de antes (a transação inteira volta) |
| 12 | `GET /movements` com Entradas com e sem fornecedor; fornecedor renomeado | `supplier` em cada linha, com o nome de hoje; número fixo de consultas por página |
| 13 | Estorno de Entrada com fornecedor | `201`; a linha de estorno tem `supplier=null` |
| 14 | Estorno pela rota de uma linha de origem `purchasing` (gravada por `post_purchase_entry`) | `409 PURCHASE_MOVEMENT_NOT_REVERSIBLE`; `is_reversible=false` na lista |
| 15 | Estorno manual da Entrada que definiu o preço (havia preço manual antes) | Preço volta ao manual; histórico `reversal` com o `movement_id` do estorno |
| 16 | Estorno manual de uma Entrada cujo preço foi trocado depois (manual ou outra Entrada) | Preço não muda; sem histórico novo |

### `test_purchase_ledger_public.py`

| # | Caso | Esperado |
|---|------|----------|
| 17 | `post_purchase_entry` com referência `purchasing` "PD-0001" | Linha `purchase` com `origin=purchasing`, `reference_id`, `reference_code`; `PostedPurchase` certo; nada commitado (rollback da sessão apaga) |
| 18 | Referência com outra origem | `InventoryContractError` |
| 19 | Com fornecedor vinculado | Preço atualizado na mesma transação |
| 20 | Insumo produzido; insumo inativo; fornecedor não vinculado; `received_at` no futuro | `AppError` com `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE`, `SUPPLIER_NOT_LINKED`, `RECEIVED_AT_IN_FUTURE` |
| 21 | `PurchaseRequest` montado com `model_construct` a partir de `Decimal` já validado | Grava normalmente |
| 22 | `GET /movements?origin=purchasing` | Só as linhas de compras |
| 23 | `reference` numa Saída por `stage_movement` | `InventoryContractError` |
| 24 | `reverse_purchase_entry` da Entrada | Linha `reversal` com a mesma origem e referência; `ReversedPurchase` certo; custo médio refeito como no estorno de hoje; nada commitado |
| 25 | Estornar de novo | `MOVEMENT_ALREADY_REVERSED` |
| 26 | Linha manual, linha de outra referência, linha que não é Entrada | `InventoryContractError` |
| 27 | Linha de outra empresa | `MOVEMENT_NOT_FOUND` |
| 28 | Saldo já consumido abaixo da quantidade da Entrada | `INSUFFICIENT_STOCK` |
| 29 | `reason` com menos do mínimo depois do `strip` | `InventoryContractError` |
| 30 | Estorno da Entrada que definiu o preço | Preço volta ao anterior (`None` se não havia), histórico `reversal` |

### `test_movements_supplier_concurrency.py` (`committed_company`, provado com as travas desligadas)

| # | Caso | Esperado |
|---|------|----------|
| 31 | Entrada com fornecedor × correção manual do preço do mesmo vínculo, nas duas ordens | Sem `DeadlockDetected`; o preço final é o do último a gravar; dois históricos |
| 32 | Entrada com fornecedor × desvincular o par | Ou a Entrada grava com preço e o desvínculo vem depois, ou a Entrada recebe `422 SUPPLIER_NOT_LINKED`; nunca `500` |
| 33 | Entrada com fornecedor × inativar o fornecedor | Ou grava e a inativação espera, ou recebe `409 SUPPLIER_INACTIVE` |
| 34 | Dois `reverse_purchase_entry` da mesma linha | Um estorno; o outro `MOVEMENT_ALREADY_REVERSED` |

### `test_movements_supplier_migration.py` (Postgres local)

| # | Caso | Esperado |
|---|------|----------|
| 35 | `upgrade` com linhas no livro | Coluna nula em todas; `CHECK`s e FK com os nomes do §6.1; `origin_valid` aceita `purchasing` |
| 36 | `downgrade` sem linhas de compras | Coluna e constraints removidas; schema igual ao da Inventory 53 (diff) |
