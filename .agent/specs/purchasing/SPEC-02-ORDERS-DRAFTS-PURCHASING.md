# Purchasing 02 — Pedido e rascunho: criar, editar, confirmar, descartar, cancelar e listar

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (aprovada em 2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 01](./SPEC-01-FOUNDATION-PURCHASING.md); [Inventory 55](../inventory/SPEC-55-PURCHASING-READS-INVENTORY.md) (vínculos, última compra) |
| Bloqueia     | [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md) (usa o fornecedor sugerido e o router), [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (recebe um pedido Feito); specs de frontend da Onda 2 (fase 4) |
| Referência   | [Acordo](../../docs/purchasing/ACORDO.md) decisões 2, 3, 10, 11, 12, 13, 18 e 20 (parcial: lista básica); [V2](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-01, P-03 a P-06, T-01 a T-03, §10, §12 e Q-04, Q-06. Sem frame (o design vem depois desta fase) |

> **Q3′ A (usuário, 2026-12-18): rascunho sem prazo.** O rascunho fica salvo até alguém dar "Feito" ou **descartar** (`DELETE /orders/{order_id}`, apaga o rascunho). Saem a expiração, `ORDER_EXPIRED`, `expires_at` e o status de exibição `expired` da Onda 2. Rascunho não se cancela: descarta-se. Decisão 13 do acordo **(corrigido)**.

---

## 1. Objetivo

O pedido nasce **rascunho** (P-04), com nome, descrição e "Insumos do pedido" (P-01, P-03): insumo, quantidade em unidade ou embalagem e **fornecedor por item** (decisão 10), com o fornecedor **sugerido** e o **preço de referência** da decisão 11. O rascunho **não tem prazo**: fica salvo até virar pedido ou ser **descartado** (decisão 13, corrigida pela Q3′ A). **Confirmar** vira pedido **Feito** com total estimado e congela os itens (P-05, T-02). **Cancelar** um pedido Feito exige motivo (P-06, decisão 18). Uma lista básica permite achar rascunhos e pedidos (parte da decisão 20; a Visão Geral completa é da Onda 3).

## 2. Escopo

**Dentro do escopo**
- `POST /orders`, `GET /orders`, `GET /orders/{order_id}`, `PATCH /orders/{order_id}`, `POST /orders/{order_id}/confirm`, `DELETE /orders/{order_id}` (descartar rascunho), `POST /orders/{order_id}/cancel`, `GET /orders/item-options`.
- Regra do fornecedor sugerido e do preço de referência (`services/pricing.py`, decisão 11), usada também pela Purchasing 03.
- Status de exibição (`draft`, `placed`, `completed`, `cancelled`) e `receiving` (decisão 12). "Expirado" só na Onda 3 (recorrência, R-04).
- Token de concorrência no rascunho (`expected_updated_at`).

**Fora do escopo**
- "Insumos importantes" (`GET /orders/recommendations`): [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md).
- Recebimento, cancelamento de recebimento, correção e os campos de recebimento no `OrderOut`: [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md). A regra "cancelar só sem Entrada ativa" nasce aqui e passa a ter efeito quando houver recebimento.
- Visão Geral (filtros por período e fornecedor, cards, atalhos), recorrência e análise de preços: Onda 3.
- Lista dos fornecedores de um insumo para o seletor: a tela usa `GET /inventory/items/{item_id}/suppliers` (Inventory 53; [Inventory 55](../inventory/SPEC-55-PURCHASING-READS-INVENTORY.md) D5).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/routers/orders.py` | criar | Rotas do §4, estáticas antes de `/{order_id}` |
| `backend/src/modules/purchasing/schemas/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/schemas/orders.py` | criar | §5 |
| `backend/src/modules/purchasing/services/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/services/pricing.py` | criar | Fornecedor sugerido e preço de referência (§6.3) |
| `backend/src/modules/purchasing/services/order_lines.py` | criar | Validação e cópia das linhas (§6.2) |
| `backend/src/modules/purchasing/services/orders.py` | criar | Criar, editar, confirmar, cancelar (§6.4 a §6.6) |
| `backend/src/modules/purchasing/services/order_reads.py` | criar | Lista, detalhe, opções de insumo, status de exibição (§6.1, §6.7) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Leitura com trava, itens, lista agregada (§6.8) |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.8 |
| `backend/src/modules/purchasing/README.md` | alterar | `routers/`, `schemas/`, `services/` |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_orders_router)` |
| `backend/tests/modules/purchasing/test_orders_drafts.py` | criar | Casos 01 a 30 |
| `backend/tests/modules/purchasing/test_orders_lifecycle.py` | criar | Casos 31 a 46 (descarte e ciclo de vida) |
| `backend/tests/modules/purchasing/test_orders_reads.py` | criar | Casos 47 a 58 |
| `backend/tests/modules/purchasing/test_orders_concurrency.py` | criar | Casos 59 a 62 (`committed_company`) |

Conferido no código (2026-12-18):
- `inventory.public` já expõe `get_stock_items` (tipo, situação, unidades, saldo, nome, SKU, categoria), `get_item_packages` (embalagens com fator e situação), `search_item_ids` (busca por nome normalizado, qualquer tipo, limite 500), `is_compatible`, `to_base`, `to_display`, `factor_to_base` e `normalize_name`. A Inventory 55 acrescenta `get_item_supplier_links`, `get_last_purchases` e `max_stock`.
- Os textos e códigos de `ITEM_NOT_FOUND`, `ITEM_INACTIVE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE` (`inventory/errors.py`) e `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` (Inventory 54 §4.1) são repetidos no `errors.py` do `purchasing`: mesmo significado, mesmo código (`api-contract.md` §5.2), sem importar o `errors.py` do outro módulo.
- `TimestampMixin.updated_at` tem `onupdate=func.now()` (hora da transação). O token do rascunho grava `updated_at = datetime.now(UTC)` explícito, inclusive quando só os itens mudam (a linha do pedido não mudaria sozinha).
- Aprendizados aplicados: `FOR UPDATE` depois de leitura devolve objeto velho (`populate_existing`, `_shared/2026-11-05`); trava de linha-mãe com `FOR NO KEY UPDATE` para não brigar com o `INSERT` das filhas (`_shared/2026-12-12`); comparar instantes, não strings (`_shared/2026-12-16`).

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. Todas as rotas: `PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`). Pedido de outra empresa: `404 ORDER_NOT_FOUND`.

### 4.1. `POST /orders` — criar rascunho

Corpo `CreateOrderRequest` (§5). `201 SuccessResponse[OrderOut]`, `status="draft"`. Itens opcionais (rascunho vazio é válido; confirmar exige item). Erros dos itens: §4.8, com `field = items.{i}.{campo}`.

### 4.2. `GET /orders` — lista

`ListOrdersQuery` (§5): `page`, `page_size`, `status` (`draft`, `placed`, `completed`, `cancelled`), `search` (nome sem acento, ou o código: `PD-0042`, `0042` ou `42`). **Sem `status`: Feito, Concluído e Cancelado** (rascunhos só pelo filtro, Q-04; com `status=draft`, a ordem é `updated_at` desc, para os parados irem para o fim). Ordem: `created_at` desc, `id` desc. `200 PaginatedResponse[OrderListOut]`.

### 4.3. `GET /orders/{order_id}` — detalhe

`200 SuccessResponse[OrderOut]`.

### 4.4. `PATCH /orders/{order_id}` — editar rascunho

Corpo `UpdateOrderRequest`: `expected_updated_at` obrigatório; `name`, `description` e `items` opcionais. `items` é a **lista completa** (substitui as linhas, como o `items` da ficha técnica). `200 SuccessResponse[OrderOut]`.

| Código | Status | Quando |
|--------|--------|--------|
| `ORDER_NOT_DRAFT` | `409` | Pedido Feito, Concluído ou Cancelado |
| `ORDER_CHANGED` | `409` | `expected_updated_at` diferente do `updated_at` atual |
| Erros dos itens | §4.8 | `field = items.{i}.{campo}` |

Corpo sem mudança efetiva → `200`, nada gravado, `updated_at` igual.

### 4.5. `POST /orders/{order_id}/confirm` — "Feito"

Corpo `ConfirmOrderRequest` (`expected_updated_at`). `200 SuccessResponse[OrderOut]` com `status="placed"`, `estimated_total` congelado e os itens copiados de novo e congelados. Erros: os do §4.4 e `ORDER_EMPTY` (`409`, sem itens).

### 4.6. `POST /orders/{order_id}/cancel`

Corpo `CancelOrderRequest` (`reason`, 10 a 500 caracteres depois do `strip`). `200 SuccessResponse[OrderOut]` com `status="cancelled"`. Vale para Feito e Concluído.

| Código | Status | Quando |
|--------|--------|--------|
| `ORDER_IS_DRAFT` | `409` | Rascunho: descarta-se (§4.9), não se cancela |
| `ORDER_HAS_RECEIPTS` | `409` | Pedido com recebimento ativo (decisão 18; efetivo com a Purchasing 04) |
| `ORDER_ALREADY_CANCELLED` | `409` | Já cancelado |

### 4.7. `GET /orders/item-options` — busca de insumo para o pedido (P-03)

`OrderItemOptionsQuery` (`search`, 1 a 120 caracteres depois do `strip`). Até **20** resultados (lista com limite fixo, `api-contract.md` §4.7): insumos **brutos e ativos** da empresa cujo nome normalizado contém a busca, por nome. `200 SuccessResponse[list[OrderItemOptionOut]]`. Declarada antes de `/{order_id}`.

### 4.8. Erros das linhas (criar, editar, confirmar)

Param no **primeiro** erro, na ordem das linhas e, em cada linha, na ordem da tabela. Textos iguais aos do `inventory`.

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `ITEM_NOT_FOUND` | `404` | `items.{i}.item_id` | Insumo inexistente ou de outra empresa |
| `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | `409` | `items.{i}.item_id` | Insumo produzido |
| `ITEM_INACTIVE` | `409` | `items.{i}.item_id` | Insumo inativo |
| `UNIT_NOT_ALLOWED` | `422` | `items.{i}.unit` | Unidade incompatível com a base do insumo |
| `PACKAGE_NOT_FOUND` | `404` | `items.{i}.package_id` | Embalagem de outro insumo ou inexistente |
| `PACKAGE_INACTIVE` | `409` | `items.{i}.package_id` | Embalagem inativa |
| `SUPPLIER_NOT_LINKED` | `422` | `items.{i}.supplier_id` | Fornecedor não vinculado ao insumo (inclui o de outra empresa: nunca é vinculado) |
| `SUPPLIER_INACTIVE` | `409` | `items.{i}.supplier_id` | Fornecedor vinculado, mas inativo |
| `VALIDATION_ERROR` | `422` | caminho do campo | Formato (§5): nome, mais de 100 itens, insumo repetido, unidade e embalagem juntas, casas decimais |

Mensagens novas (texto de tela, aguardam o design):
- `ORDER_NOT_FOUND`: "Pedido não encontrado."
- `ORDER_NOT_DRAFT`: "Só rascunhos podem ser editados ou confirmados."
- `ORDER_IS_DRAFT`: "Rascunhos não são cancelados. Descarte o rascunho."
- `ORDER_CHANGED`: "Este pedido foi alterado por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças."
- `ORDER_EMPTY`: "Inclua ao menos um insumo antes de confirmar o pedido."
- `ORDER_HAS_RECEIPTS`: "Este pedido tem insumos recebidos. Estorne os recebimentos antes de cancelar."
- `ORDER_ALREADY_CANCELLED`: "Este pedido já foi cancelado."
- `SUPPLIER_NOT_LINKED` e `SUPPLIER_INACTIVE`: os textos da Inventory 54 e 52.

### 4.9. `DELETE /orders/{order_id}` — descartar rascunho

Sem corpo. `204`. Apaga o rascunho e as linhas (cascata); o número `PD-NNNN` não volta (o contador não desce). Pedido que não é rascunho: `409 ORDER_NOT_DRAFT`. Sem token: descartar é a vontade de quem descarta, e o rascunho não tem Entrada nem histórico.

## 5. Schemas (`schemas/orders.py`)

```python
# Local helpers (strip, blank to None, field_error), as each module has its own (recipes and inventory
# repeat them): a schema never imports another module's schemas. Units and DecimalText come from
# inventory.public and core.validators.


class OrderDisplayStatus(StrEnum):  # decision 12; no "expired" in Onda 2 (decision 13 corrected, Q3′ A)
    DRAFT = "draft"
    PLACED = "placed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


OrderName = Annotated[str, BeforeValidator(strip_text), StringConstraints(min_length=2, max_length=120)]
# Constraints outside the union with None (_shared/2026-10-08-pydantic-optional-string-constraints.md);
# a blank description becomes None in a mode="before" validator of the request
OrderDescription = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
OrderQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]  # as MovementQuantity
CancelReason = Annotated[str, BeforeValidator(strip_text), StringConstraints(min_length=10, max_length=500)]


class OrderItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: OrderQuantity
    unit: Unit | None = None
    package_id: uuid.UUID | None = None  # exactly one of unit and package_id (as PurchaseRequest)
    supplier_id: uuid.UUID | None = None  # optional (V2 §12); linked and active (decision 10)
    # validator: unit xor package; whole quantity in g/ml and in packages (the inventory rules)


class CreateOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: OrderName
    description: OrderDescription | None = None
    items: list[OrderItemRequest] = []  # <= 100, each item_id once


class UpdateOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime
    name: OrderName | None = None  # explicit null -> 422
    description: OrderDescription | None = None  # explicit null clears; absent keeps (model_fields_set)
    items: list[OrderItemRequest] | None = None  # full list; explicit null -> 422


class ConfirmOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime


class CancelOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: CancelReason


class ListOrdersQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    status: OrderDisplayStatus | None = None
    search: SearchText | None = None  # <= 120; blank -> None


class OrderItemOptionsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


# --- out ---------------------------------------------------------------------------------------

class ItemRefOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    unit: Unit  # display unit
    base_unit: BaseUnit


class PackageRefOut(BaseModel):
    id: uuid.UUID
    name: str
    factor: Decimal  # base units per package, 4 places


class SupplierRefOut(BaseModel):
    id: uuid.UUID
    name: str


class OrderItemOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ItemRefOut  # copy of the order (T-02)
    quantity: Decimal  # as typed, 3 places
    unit: Unit | None
    package: PackageRefOut | None
    quantity_display: Decimal  # in the display unit of the item, 3 places
    supplier: SupplierRefOut | None
    reference_price: Decimal | None  # R$ per display unit, 4 places (decision 11)
    reference_source: ReferenceSource | None  # "supplier" | "last_purchase"
    estimated_total: Decimal | None  # R$, 2 places
    status: OrderItemStatus  # "pending" | "received" | "cancelled"
    cancelled_at: datetime | None
    cancelled_by_name: str | None
    cancel_reason: str | None


class OrderOut(BaseModel):
    id: uuid.UUID
    code: str  # "PD-0042"
    name: str
    description: str | None
    status: OrderDisplayStatus
    receiving: bool  # "Recebendo": placed with an item received (decision 12)
    created_at: datetime
    created_by_name: str
    updated_at: datetime  # the token of PATCH and confirm
    placed_at: datetime | None
    placed_by_name: str | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    cancelled_by_name: str | None
    cancel_reason: str | None
    estimated_total: Decimal  # 2 places; draft: sum of the lines now; placed on: frozen (P-05)
    items_without_price: int  # lines without a reference price (not in the total)
    items: list[OrderItemOut]  # by position


class OrderListOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    status: OrderDisplayStatus
    receiving: bool
    created_at: datetime
    created_by_name: str
    updated_at: datetime  # drafts: "atualizado em", to find the forgotten ones
    placed_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    estimated_total: Decimal
    items_count: int
    supplier_names: list[str]  # distinct, by name, at most 3
    suppliers_count: int  # distinct suppliers of the lines


class OrderItemOptionOut(BaseModel):
    item: ItemRefOut
    category: str  # the group name without a category, as StockItemInfo.category
    balance: Decimal  # display unit, 3 places (the raw balance: old between counts, ADR-002)
    packages: list[PackageRefOut]  # active ones, by name
    suggested_supplier: SupplierRefOut | None  # decision 11
    suggested_supplier_source: SuggestionSource | None  # "last_purchase" | "lowest_price" | "only_link"
    reference_price: Decimal | None  # of the suggested supplier (or the last purchase), per display unit
    reference_source: ReferenceSource | None
    last_purchase_price: Decimal | None  # per display unit: the fallback when the line has no supplier price
```

## 6. Especificação técnica

### 6.1. Status de exibição (`order_reads.display_status`)

O status gravado (sem cálculo por prazo). `receiving = status == placed and any(item.status == received)`. `now = datetime.now(UTC)` lido uma vez por requisição. Nada é gravado na leitura (decisão 13).

### 6.2. Linhas do pedido (`order_lines.build_lines`)

Para criar, editar e confirmar, numa passada, com **leituras em lote** (número fixo de consultas, para 1 ou 100 linhas): `get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases`.

1. Confere cada linha pela ordem da tabela §4.8.
2. `quantity_base`: unidade → `to_base(quantity, unit)`; embalagem → `quantity × factor` (4 casas).
3. Copia `item_name`, `item_sku`, `unit`, `base_unit`; da embalagem, `package_name` e `package_factor`; do fornecedor, `supplier_name`.
4. Preço de referência pelo §6.3; `estimated_total = round(quantity_base × reference_price, 2, HALF_UP)`.

Sem trava no `inventory`: o rascunho e o pedido são intenção; a Entrada do recebimento confere tudo com trava (Inventory 54). A FK composta garante que insumo e fornecedor existem e são da empresa.

### 6.3. Fornecedor sugerido e preço de referência (`pricing.py`, decisão 11)

```python
class SuggestionSource(StrEnum):
    LAST_PURCHASE = "last_purchase"  # supplier of the last purchase, still linked and active
    LOWEST_PRICE = "lowest_price"  # no usable history: the active link with the lowest price
    ONLY_LINK = "only_link"  # a single active link, without a price


def suggest_supplier(links: list[ItemSupplierLink], last: LastPurchase | None) -> tuple[ItemSupplierLink, SuggestionSource] | None: ...
def reference_price(link: ItemSupplierLink | None, last: LastPurchase | None) -> tuple[Decimal, ReferenceSource] | None: ...
```

- **Sugerido:** o fornecedor da última compra (`LastPurchase.supplier_id`) se ainda vinculado e ativo; senão o vínculo ativo com o **menor preço** (empate: nome, depois `id`); senão, se houver um único vínculo ativo, ele (sem preço); senão nenhum.
- **Referência:** o preço do fornecedor da linha; fornecedor sem preço, ou linha sem fornecedor → custo unitário da **última compra** do insumo; sem nenhum → `null` (a linha fica fora do total e conta em `items_without_price`).
- A sugestão só preenche a tela (`item-options` e Purchasing 03); a linha grava o fornecedor que veio no corpo (`null` = sem fornecedor).
- Saída por unidade de exibição: `price × factor_to_base(unit)`, 4 casas (`ROUND_HALF_UP`), como o `display_cost` do `inventory`.

### 6.4. Criar e editar (`orders.create_order`, `orders.update_order`)

- Criar: `build_lines` → `next_code_number` → pedido `draft`, `created_by_name = ctx.name`, `normalized_name` → linhas com `position` = índice → `commit`.
- Editar: lê o pedido **com trava** (`FOR NO KEY UPDATE` + `populate_existing`) → `ORDER_NOT_DRAFT` → `ORDER_CHANGED` → aplica `name`/`description` → se `items` veio, `build_lines` e **troca as linhas** (apaga, `flush`, insere; o rascunho não tem recebimento) → se algo mudou: `updated_at = now` → `commit`.
- "Algo mudou" compara os campos gravados (nome, descrição) e a lista final de linhas (insumo, quantidade, unidade ou embalagem, fornecedor, posição). Mudança só de preço de referência (o fornecedor mudou o preço) não conta como edição.

### 6.5. Confirmar (`orders.confirm_order`)

Trava como no editar → mesmas recusas → `ORDER_EMPTY` → `build_lines` com as linhas atuais (o insumo pode ter sido inativado, o fornecedor desvinculado ou o preço mudado desde a última edição) → regrava as cópias → `estimated_total` = soma dos `estimated_total` não nulos → `status = placed`, `placed_at = now`, `placed_by = ctx.user_id`, `placed_by_name = ctx.name`, `updated_at = now` → `commit`. Depois daqui as linhas nunca mudam (T-02; decisão 10).

### 6.6. Cancelar (`orders.cancel_order`)

Trava o pedido → `cancelled` → `ORDER_ALREADY_CANCELLED`; rascunho → `ORDER_IS_DRAFT`; Feito ou Concluído com recebimento `active` → `ORDER_HAS_RECEIPTS` → grava `cancelled_*` (`cancel_reason` sem espaços nas pontas) e `updated_at` → `commit`. As linhas ficam como estão (o status do pedido manda na exibição). Sem token: cancelar não perde edição de ninguém.

### 6.6a. Descartar (`orders.discard_order`)

Trava o pedido → não é rascunho → `ORDER_NOT_DRAFT` → `repository.delete_order` (as linhas vão pela cascata da FK) → `commit`. Log `purchase_order_discarded` com `order_id` e `code`.

### 6.7. Leituras (`order_reads`)

- Detalhe: pedido + linhas, **duas** consultas.
- Lista: uma consulta paginada com agregados por subconsulta (contagem de linhas, fornecedores distintos, soma dos `estimated_total` para o rascunho), mais o `count`. Filtro de status pelo gravado, usando `ix_purchase_orders_company_status_created`. Busca: `normalized_name ILIKE %normalize_name(search)%` **ou** `code_number = <dígitos>` quando a busca, sem o prefixo `PD-`, só tem dígitos.
- `item-options`: `search_item_ids` → `get_stock_items` → brutos e ativos → por `name` → os 20 primeiros → embalagens, vínculos e última compra em lote → `pricing`. Número fixo de consultas.

### 6.8. Repository

`get_order(session, *, company_id, order_id, lock=False)`, `get_order_items(...)`, `replace_order_items(...)`, `delete_order(...)`, `has_active_receipts(...)`, `list_orders(...)`, todos com `company_id` no `where`. Sem `commit`.

### 6.9. Logs

`purchase_order_created`, `..._updated`, `..._placed`, `..._discarded`, `..._cancelled`: `order_id`, `code`, número de linhas. Nunca valores em R$, nome do pedido ou motivo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `items` do `PATCH` é a lista completa | O rascunho tem poucas linhas e nenhum recebimento; um formulário só, como a ficha técnica (Tech-spec 03) e o Salvar do fornecedor (Inventory 52 rev. 1) |
| D2 | `expected_updated_at` obrigatório no editar e no confirmar (`409 ORDER_CHANGED`) | Lista completa: salvar um formulário velho apaga o que a outra pessoa incluiu (mesmo motivo da Q1 do design de Fornecedores) |
| D3 | Rascunho sem prazo: fica até "Feito" ou descarte (`DELETE`, apaga); não se cancela | **Q3′ A (usuário, 2026-12-18)**; decisão 13 do acordo **(corrigido)**. Rascunho não tem Entrada nem histórico a guardar |
| D4 | As cópias do item são refeitas a cada gravação do rascunho e congeladas ao confirmar | Decisão 10 ("como estavam no pedido, e não muda depois"); no rascunho a tela mostra o preço de hoje |
| D5 | Fornecedor opcional por linha; sugerido só preenche a tela | Decisões 10 e 11; V2 §12 ("fornecedor não é obrigatório") |
| D6 | Fornecedor sem preço cai para a última compra | Decisão 11 ("sem fornecedor, a última compra") estendida ao fornecedor sem preço, para o total não perder a linha |
| D7 | Sugestão "único vínculo" quando nenhum vínculo tem preço | Sem histórico nem preço, o único fornecedor possível é a escolha óbvia; com dois ou mais sem preço, nenhuma sugestão |
| D8 | Lista sem `status` = Feito, Concluído e Cancelado; rascunho só pelo filtro, por `updated_at` desc | Q-04; os esquecidos vão para o fim |
| D9 | Busca de insumo só por nome normalizado, brutos e ativos, até 20 | P-03; `search_item_ids` é o contrato que já existe; semi-preparado não é comprado |
| D10 | Cancelar e descartar sem token e sem senha; estornar é que pede senha (Purchasing 04) | Decisão 3 (estoquista pede e cancela; só o admin estorna) |
| D11 | Linhas do pedido cancelado ficam como estão | O status do pedido decide a exibição; o `CHECK` do item cancelado exige motivo próprio (decisão 16) |
| D12 | Trava do pedido com `FOR NO KEY UPDATE` | Serializa as escritas no pedido sem bloquear o `INSERT` das linhas e dos recebimentos (FK) de outra transação (`_shared/2026-12-12`) |

## 8. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/README.md`, `SUMMARY.md`, `CHANGELOG.md`.
- [Índice da série](./README.md): endpoints com a seção desta spec.

## 9. Critérios de aceite

- [ ] Criar, editar, confirmar e cancelar com as regras e recusas do §4 (casos 01 a 46).
- [ ] Rascunho sem prazo: descartar apaga, cancelar recusa (casos 31 a 36).
- [ ] Fornecedor sugerido e preço de referência pela decisão 11 (casos 21 a 28, 54 a 57).
- [ ] Lista, detalhe e busca com número fixo de consultas e isolamento (casos 47 a 58).
- [ ] Cozinheiro `403`; outra empresa `404` em toda rota.
- [ ] Concorrência sem `500` nem perda de edição (casos 59 a 62).
- [ ] Suíte completa do backend verde.

## 10. Casos de teste

### `test_orders_drafts.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | `POST /orders` só com nome | `201`; `code="PD-0001"`, `status="draft"`, `items=[]`, `estimated_total="0.00"` |
| 02 | Segundo pedido da empresa; primeiro da empresa B | `PD-0002`; `PD-0001` na B |
| 03 | Nome com 1 caractere, 121, só espaços; descrição com 501 | `422 VALIDATION_ERROR` com o campo |
| 04 | 101 itens; mesmo insumo duas vezes | `422`, `field=items` |
| 05 | Linha com unidade e embalagem; sem nenhuma; 1,5 g; 1,5 embalagem | `422` com `items.{i}.{campo}` |
| 06 | Linha com insumo da empresa B | `404 ITEM_NOT_FOUND`, `field=items.0.item_id` |
| 07 | Insumo produzido; insumo inativo | `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`; `409 ITEM_INACTIVE` |
| 08 | `ml` num insumo em `g` | `422 UNIT_NOT_ALLOWED`, `field=items.0.unit` |
| 09 | Embalagem de outro insumo; embalagem inativa | `404 PACKAGE_NOT_FOUND`; `409 PACKAGE_INACTIVE` |
| 10 | Fornecedor não vinculado; fornecedor da empresa B | `422 SUPPLIER_NOT_LINKED`, `field=items.0.supplier_id` |
| 11 | Fornecedor vinculado e inativo | `409 SUPPLIER_INACTIVE` |
| 12 | Erro na terceira linha | `field=items.2....`; nada gravado (nem contador consumido) |
| 13 | 2 kg de insumo em g | `quantity="2.000"`, `unit="kg"`, `quantity_display` em kg, `quantity_base` 2000 no banco |
| 14 | 3 caixas de 12 un | `package` com nome e fator; `quantity_display="36.000"` |
| 15 | Cópias: insumo renomeado depois de criar o rascunho, sem editar | `GET` mostra o nome antigo |
| 16 | `PATCH` com o nome novo | `200`; `updated_at` muda |
| 17 | `PATCH` com `items` (troca, inclui, remove, reordena) | Linhas iguais à lista enviada, `position` 0..n |
| 18 | `PATCH` igual ao gravado | `200`; `updated_at` igual |
| 19 | `PATCH` com `description: null`; sem `description` | Limpa; mantém |
| 20 | `PATCH` com `name: null` ou `items: null`; sem `expected_updated_at` | `422` |
| 21 | Linha com fornecedor com preço R$ 32,90/kg | `reference_price="32.9000"`, `reference_source="supplier"`, subtotal de 2 kg `"65.80"` |
| 22 | Fornecedor sem preço; insumo com última compra a R$ 30,00/kg | `reference_price="30.0000"`, `last_purchase` |
| 23 | Linha sem fornecedor, insumo com última compra | `last_purchase` |
| 24 | Sem fornecedor e sem compra | `reference_price=null`; `items_without_price=1`; fora do total |
| 25 | Rascunho com preço do fornecedor que muda depois | `GET` mostra o preço gravado; o próximo `PATCH` que muda algo regrava o novo |
| 26 | Arredondamento: 0,333 kg a R$ 10,0001/kg | `estimated_total` com `ROUND_HALF_UP` em 2 casas |
| 27 | Insumo com `unit="g"` e preço por g | `reference_price` por g (unidade de exibição), 4 casas |
| 28 | `PATCH` num pedido Feito | `409 ORDER_NOT_DRAFT` |
| 29 | Cozinheiro em cada rota | `403 FORBIDDEN_ROLE` |
| 30 | Pedido da empresa B em `GET`, `PATCH`, `confirm`, `cancel`, `DELETE` | `404 ORDER_NOT_FOUND` |

### `test_orders_lifecycle.py`

| # | Caso | Esperado |
|---|------|----------|
| 31 | Rascunho parado há 30 dias | Continua `status="draft"` (sem prazo); `PATCH` e `confirm` funcionam |
| 32 | `DELETE /orders/{order_id}` de um rascunho com 3 linhas | `204`; pedido e linhas apagados; `GET` → `404 ORDER_NOT_FOUND` |
| 33 | `DELETE` de Feito, Concluído ou Cancelado | `409 ORDER_NOT_DRAFT`; nada apagado |
| 34 | Rascunho `PD-0003` descartado; novo pedido | Novo recebe `PD-0004` (o número não volta) |
| 35 | `cancel` de rascunho | `409 ORDER_IS_DRAFT` |
| 36 | `DELETE` por cozinheiro; rascunho da empresa B | `403 FORBIDDEN_ROLE`; `404 ORDER_NOT_FOUND` |
| 37 | `confirm` com 2 linhas com preço e 1 sem | `200`; `status="placed"`, `estimated_total` = soma das duas, `placed_by_name` |
| 38 | `confirm` sem linhas | `409 ORDER_EMPTY` |
| 39 | `confirm` depois de o fornecedor ser desvinculado | `422 SUPPLIER_NOT_LINKED`, `field=items.{i}.supplier_id`; continua rascunho |
| 40 | `confirm` regrava preço que mudou depois da última edição | Linhas e total com o preço de agora |
| 41 | Depois do `confirm`, o fornecedor muda o preço e o insumo é renomeado | Pedido igual (T-02) |
| 42 | `confirm` duas vezes | Segunda: `409 ORDER_NOT_DRAFT` |
| 43 | `cancel` de Feito e de Concluído sem recebimento ativo, com motivo de 10 caracteres | `200`, `status="cancelled"`, motivo sem espaços nas pontas |
| 44 | Motivo com 9 caracteres depois do `strip` | `422` |
| 45 | `cancel` de cancelado | `409 ORDER_ALREADY_CANCELLED` |
| 46 | `cancel` de Feito com recebimento ativo (montado direto no banco até a Purchasing 04) | `409 ORDER_HAS_RECEIPTS` |

### `test_orders_reads.py`

| # | Caso | Esperado |
|---|------|----------|
| 47 | Lista sem `status` com rascunho, Feito, Concluído e Cancelado | Só Feito, Concluído e Cancelado, por `created_at` desc |
| 48 | `status=draft` | Só rascunhos, por `updated_at` desc; `updated_at` em cada linha |
| 49 | `search="pd-0042"`, `"42"`, `"0042"`; `search="pao"` com pedido "Pão francês" | Acha pelo código; acha pelo nome sem acento |
| 50 | Paginação | `meta` certo; `page_size` 101 → `422` |
| 51 | Pedidos da empresa B | Fora da lista |
| 52 | `supplier_names` com 4 fornecedores | 3 nomes por ordem alfabética, `suppliers_count=4` |
| 53 | Lista com 3 e 30 pedidos; detalhe com 1 e 100 linhas | Mesmo número de consultas |
| 54 | `item-options` com "farinha" | Só brutos ativos com "farinha" no nome, por nome, no máximo 20 |
| 55 | Opção com última compra do fornecedor F (vinculado e ativo) | `suggested_supplier=F`, `last_purchase`, preço do F |
| 56 | Última compra de F, agora inativo; dois vínculos ativos com preço | O de menor preço, `lowest_price` |
| 57 | Sem compra, um vínculo sem preço; dois vínculos sem preço | `only_link`; nenhuma sugestão |
| 58 | `item-options` com 3 e 20 resultados | Mesmo número de consultas |

### `test_orders_concurrency.py` (`committed_company`, provado com as travas desligadas)

| # | Caso | Esperado |
|---|------|----------|
| 59 | Dois `PATCH` com o mesmo `expected_updated_at` | Um `200`, outro `409 ORDER_CHANGED` |
| 60 | `PATCH` e `confirm` juntos | Um vence; o outro `409 ORDER_CHANGED` ou `409 ORDER_NOT_DRAFT`; nunca `500` |
| 61 | `confirm` e `DELETE` juntos | Serializados: `confirm` → `DELETE` (`409 ORDER_NOT_DRAFT`, termina Feito) ou `DELETE` → `confirm` (`404 ORDER_NOT_FOUND`); nunca `500` |
| 62 | Dois `POST /orders` juntos | Códigos distintos e seguidos |
