# Purchasing 02 — Compra e rascunho: criar, editar, confirmar, descartar, cancelar e listar

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 01](./SPEC-01-FOUNDATION-PURCHASING.md); [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (vínculos, última compra) |
| Bloqueia     | [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md) (usa o fornecedor sugerido e o router), [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (recebe uma compra Feita); specs de frontend da Onda 2 (fase 4) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 10, 11, 12, 13, 18 e 20 (parcial: lista básica); [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-01, P-03 a P-06, T-01 a T-03, §10, §12 e Q-04, Q-06. Sem frame (o design vem depois desta fase) |

> **Revisão 5 (2026-12-23) — Troca de unidade ([Purchasing 20](./SPEC-20-ITEM-REPLACEMENT-PURCHASING.md)):** a primeira instrução das escritas é a trava de vínculos (`hold_item_references`, [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2), antes de qualquer outra trava.

> **Revisão 4 (2026-12-19):** (pedido do usuário) `PurchaseItemOptionOut` (a busca de insumos) ganha `projected_balance`, `daily_consumption` e `coverage_days` (nulos sem base de consumo), calculados como `LineStockOut` pela função compartilhada `read_line_stocks`, e `last_purchase` (`quantity_display`, `unit_price`, `date`; nulo se nunca comprado), para a linha mostrar a última compra antes de salvar.

> **Q3′ A (usuário, 2026-12-18): rascunho sem prazo.** O rascunho fica salvo até alguém dar "Feito" ou **descartar** (`DELETE /purchases/{purchase_id}`, apaga o rascunho). Saem a expiração, `PURCHASE_EXPIRED`, `expires_at` e o status de exibição `expired` da Onda 2. Rascunho não se cancela: descarta-se. Decisão 13 do acordo **(corrigido)**.

> **Revisão 1 (2026-12-18) — Compra e Pedido (design da Onda 2, usuário):**
> 1. **Vocabulário.** O que esta spec chamava de "pedido" (`PD-NNNN`) passa a se chamar **compra** (`CP-NNNN`; usuário: "mudar novamente o nome de Pedidos para Compras"). Rota `/purchases`, tabelas `purchases`, `purchase_items`, `purchase_receipts` e `purchase_counters`, schemas `Purchase*`, erros `PURCHASE_*` (a Purchasing 01 define as tabelas). Código e identificadores em inglês; textos de tela em PT-BR ("Nova compra", "Compras").
> 2. **Pedido é o grupo de um fornecedor dentro da compra.** Uma compra com itens de fornecedores diferentes tem um **Pedido** por fornecedor, mais o Pedido "Sem fornecedor" para as linhas sem fornecedor. **Decisão do usuário (2026-12-18): o Pedido é derivado, sem tabela própria e sem código próprio**: agrupa as linhas pelo `supplier_id` (o fornecedor continua por linha, decisão 10). O detalhe da compra devolve `orders[]` (§5, §6.7a); o status do Pedido é calculado, nunca gravado.
> 3. **Fornecedor do Pedido com vendedor principal.** `orders[].supplier` traz o vendedor principal (nome e telefone) que o design mostra sob o nome (leitura nova da [Inventory 55 Revisão 1](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md)). `SupplierRefOut` das linhas não muda.
> 4. **Nada muda** nas rotas de rascunho (criar, editar, confirmar, descartar, cancelar e listar) além do nome e do prefixo. "Cancelar compra" vale para a compra inteira (usuário); "Concluir compra" é da [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md).
> 5. **Textos de tela:** o status "Feito" aparece como "Feita", "Concluída" e "Cancelada" (concordância com "compra"); os valores do enum continuam `draft`, `placed`, `completed` e `cancelled`.

> **Revisão 2 (2026-12-18) — dados de estoque na linha do rascunho (design da Onda 2, usuário):** o frame da linha do rascunho mostra categoria, Estoque, Uso por dia, Previsão de acabar e Última compra, e o `PurchaseItemOut` não trazia nada disso (achado ao escrever a [Purchasing 06](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md)). O usuário aprovou (P2 A) incluir:
> 1. **`PurchaseItemOut` ganha quatro campos, só no detalhe do RASCUNHO** (`null` nas compras Feita, Concluída e Cancelada, que mostram a cópia congelada, decisão 10): `category`, `stock` (`balance`, `projected_balance`, `daily_consumption`, `coverage_days`), `last_purchase` (`unit_price`, `date`) e `packages` (fardos ativas do insumo, para trocar unidade ou fardo de uma linha reaberta). Nada disso é gravado: é lido no momento da leitura (D13).
> 2. **Mesmas leituras em lote do §6.2** (`get_stock_items`, `get_item_packages`, `get_last_purchases`) **mais** `stock_count.public.get_item_consumption` ([Stock-Count 39](../../stock-count/completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md)), com `item_ids`. Número fixo de consultas para 1 ou 100 linhas (§6.7b).
> 3. **As fórmulas são as da [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md) §6.2**, extraídas para `services/stock_projection.py` (funções puras) e usadas pelas duas specs; a 03 passa a importar de lá (nota de revisão nela).
> 4. **`stock` sem base de consumo** (insumo sem ciclo de contagem): `balance` vem, os outros três são `null`. Sem rota nova, sem erro novo, sem mudança nas requisições.

> **Revisão 3 (2026-12-19) — origem da compra e quantidade zerada (design da Onda 3, usuário):** (1) a **Lista de compra** ([Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) e [11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md)) abre a Nova compra já montada. `CreatePurchaseRequest` ganha **`source_list_id`** (opcional, só na criação) e `PurchaseOut` e `PurchaseListOut` ganham **`source_list`** (`id` ou `null`, `name`), para "CP-0047 · da lista {nome}". Campos acrescentados: a tela da Onda 2 não quebra; sem rota, status nem erro novos. (2) **Pergunta do design respondida: a quantidade zerada fica só na tela.** A Nova compra a partir da lista vem com a linha em branco ("0"), e a [Purchasing 06](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (D8, caso 17) já bloqueia salvar e "Fazer compra" até preencher. **O `ck_purchase_items_quantity_positive` não muda** e não há migração no modelo da compra da Onda 2 (a opção "o rascunho aceita 0" foi descartada). Recomendação aceita até o usuário dizer o contrário ([`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4, item 1).

---

## 1. Objetivo

A compra nasce **rascunho** (P-04), com nome, descrição e "Insumos da compra" (P-01, P-03): insumo, quantidade em unidade ou fardo e **fornecedor por item** (decisão 10), com o fornecedor **sugerido** e o **preço de referência** da decisão 11. O rascunho **não tem prazo**: fica salvo até virar compra ou ser **descartado** (decisão 13, corrigida pela Q3′ A). **Confirmar** vira compra **Feita** com total estimado e congela os itens (P-05, T-02). **Cancelar** uma compra Feita exige motivo (P-06, decisão 18). Uma lista básica permite achar rascunhos e compras (parte da decisão 20; a Visão Geral completa é da Onda 3).

## 2. Escopo

**Dentro do escopo**
- `POST /purchases`, `GET /purchases`, `GET /purchases/{purchase_id}`, `PATCH /purchases/{purchase_id}`, `POST /purchases/{purchase_id}/confirm`, `DELETE /purchases/{purchase_id}` (descartar rascunho), `POST /purchases/{purchase_id}/cancel`, `GET /purchases/item-options`.
- Regra do fornecedor sugerido e do preço de referência (`services/pricing.py`, decisão 11), usada também pela Purchasing 03.
- `orders[]` no detalhe: os **Pedidos** (um por fornecedor) derivados das linhas, com o fornecedor e o vendedor principal (Revisão 1, §6.7a).
- Status de exibição (`draft`, `placed`, `completed`, `cancelled`) e `receiving` (decisão 12). "Expirado" só na Onda 3 (recorrência, R-04).
- Token de concorrência no rascunho (`expected_updated_at`).

**Fora do escopo**
- "Insumos importantes" (`GET /purchases/recommendations`): [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md).
- Recebimento, cancelamento de recebimento, correção e os campos de recebimento no `PurchaseOut`: [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md). A regra "cancelar só sem Entrada ativa" nasce aqui e passa a ter efeito quando houver recebimento.
- Visão Geral (filtros por período e fornecedor, cards, atalhos), recorrência e análise de preços: Onda 3.
- Lista dos fornecedores de um insumo para o seletor: a tela usa `GET /inventory/items/{item_id}/suppliers` (Inventory 53; [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) D5).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/routers/purchases.py` | criar | Rotas do §4, estáticas antes de `/{purchase_id}` |
| `backend/src/modules/purchasing/schemas/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/schemas/purchases.py` | criar | §5 |
| `backend/src/modules/purchasing/services/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/services/pricing.py` | criar | Fornecedor sugerido e preço de referência (§6.3) |
| `backend/src/modules/purchasing/services/purchase_lines.py` | criar | Validação e cópia das linhas (§6.2) |
| `backend/src/modules/purchasing/services/purchases.py` | criar | Criar, editar, confirmar, cancelar (§6.4 a §6.6) |
| `backend/src/modules/purchasing/services/purchase_reads.py` | criar | Lista, detalhe, opções de insumo, status de exibição (§6.1, §6.7); contexto das linhas do rascunho (§6.7b) |
| `backend/src/modules/purchasing/services/stock_projection.py` | criar | Consumo diário, saldo projetado e cobertura, funções puras (§6.7b; reaproveitadas pela Purchasing 03) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Leitura com trava, itens, lista agregada (§6.8) |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.8 |
| `backend/src/modules/purchasing/README.md` | alterar | `routers/`, `schemas/`, `services/` |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_purchases_router)` |
| `backend/tests/modules/purchasing/test_purchases_drafts.py` | criar | Casos 01 a 30 |
| `backend/tests/modules/purchasing/test_purchases_lifecycle.py` | criar | Casos 31 a 46 (descarte e ciclo de vida) |
| `backend/tests/modules/purchasing/test_purchases_reads.py` | criar | Casos 47 a 58, 63 a 66 e 67 a 75 |
| `backend/tests/modules/purchasing/test_purchases_concurrency.py` | criar | Casos 59 a 62 (`committed_company`) |

Conferido no código (2026-12-18):
- `inventory.public` já expõe `get_stock_items` (tipo, situação, unidades, saldo, nome, SKU, categoria), `get_item_packages` (fardos com fator e situação), `search_item_ids` (busca por nome normalizado, qualquer tipo, limite 500), `is_compatible`, `to_base`, `to_display`, `factor_to_base` e `normalize_name`. A Inventory 55 acrescenta `get_item_supplier_links`, `get_last_purchases` e `max_stock`.
- Os textos e códigos de `ITEM_NOT_FOUND`, `ITEM_INACTIVE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE` (`inventory/errors.py`) e `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` (Inventory 54 §4.1) são repetidos no `errors.py` do `purchasing`: mesmo significado, mesmo código (`api-contract.md` §5.2), sem importar o `errors.py` do outro módulo.
- `TimestampMixin.updated_at` tem `onupdate=func.now()` (hora da transação). O token do rascunho grava `updated_at = datetime.now(UTC)` explícito, inclusive quando só os itens mudam (a linha da compra não mudaria sozinha).
- Aprendizados aplicados: `FOR UPDATE` depois de leitura devolve objeto velho (`populate_existing`, `_shared/2026-11-05`); trava de linha-mãe com `FOR NO KEY UPDATE` para não brigar com o `INSERT` das filhas (`_shared/2026-12-12`); comparar instantes, não strings (`_shared/2026-12-16`).

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. Todas as rotas: `PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`). Compra de outra empresa: `404 PURCHASE_NOT_FOUND`.

### 4.1. `POST /purchases` — criar rascunho

Corpo `CreatePurchaseRequest` (§5). `201 SuccessResponse[PurchaseOut]`, `status="draft"`. Itens opcionais (rascunho vazio é válido; confirmar exige item). Erros dos itens: §4.8, com `field = items.{i}.{campo}`.

### 4.2. `GET /purchases` — lista

`ListPurchasesQuery` (§5): `page`, `page_size`, `status` (`draft`, `placed`, `completed`, `cancelled`), `search` (nome sem acento, ou o código: `CP-0042`, `0042` ou `42`). **Sem `status`: Feito, Concluído e Cancelado** (rascunhos só pelo filtro, Q-04; com `status=draft`, a ordem é `updated_at` desc, para os parados irem para o fim). Ordem: `created_at` desc, `id` desc. `200 PaginatedResponse[PurchaseListOut]`.

### 4.3. `GET /purchases/{purchase_id}` — detalhe

`200 SuccessResponse[PurchaseOut]`.

### 4.4. `PATCH /purchases/{purchase_id}` — editar rascunho

Corpo `UpdatePurchaseRequest`: `expected_updated_at` obrigatório; `name`, `description` e `items` opcionais. `items` é a **lista completa** (substitui as linhas, como o `items` da ficha técnica). `200 SuccessResponse[PurchaseOut]`.

| Código | Status | Quando |
|--------|--------|--------|
| `PURCHASE_NOT_DRAFT` | `409` | Compra Feita, Concluída ou Cancelada |
| `PURCHASE_CHANGED` | `409` | `expected_updated_at` diferente do `updated_at` atual |
| Erros dos itens | §4.8 | `field = items.{i}.{campo}` |

Corpo sem mudança efetiva → `200`, nada gravado, `updated_at` igual.

### 4.5. `POST /purchases/{purchase_id}/confirm` — "Feito"

Corpo `ConfirmPurchaseRequest` (`expected_updated_at`). `200 SuccessResponse[PurchaseOut]` com `status="placed"`, `estimated_total` congelado e os itens copiados de novo e congelados. Erros: os do §4.4 e `PURCHASE_EMPTY` (`409`, sem itens).

### 4.6. `POST /purchases/{purchase_id}/cancel`

Corpo `CancelPurchaseRequest` (`reason`, 10 a 500 caracteres depois do `strip`). `200 SuccessResponse[PurchaseOut]` com `status="cancelled"`. Vale para Feito e Concluído.

| Código | Status | Quando |
|--------|--------|--------|
| `PURCHASE_IS_DRAFT` | `409` | Rascunho: descarta-se (§4.9), não se cancela |
| `PURCHASE_HAS_RECEIPTS` | `409` | Compra com recebimento ativo (decisão 18; efetivo com a Purchasing 04) |
| `PURCHASE_ALREADY_CANCELLED` | `409` | Já cancelado |

### 4.7. `GET /purchases/item-options` — busca de insumo para a compra (P-03)

`PurchaseItemOptionsQuery` (`search`, 1 a 120 caracteres depois do `strip`). Até **20** resultados (lista com limite fixo, `api-contract.md` §4.7): insumos **brutos e ativos** da empresa cujo nome normalizado contém a busca, por nome. `200 SuccessResponse[list[PurchaseItemOptionOut]]`. Declarada antes de `/{purchase_id}`.

### 4.8. Erros das linhas (criar, editar, confirmar)

Param no **primeiro** erro, na ordem das linhas e, em cada linha, na ordem da tabela. Textos iguais aos do `inventory`.

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `ITEM_NOT_FOUND` | `404` | `items.{i}.item_id` | Insumo inexistente ou de outra empresa |
| `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | `409` | `items.{i}.item_id` | Insumo produzido |
| `ITEM_INACTIVE` | `409` | `items.{i}.item_id` | Insumo inativo |
| `UNIT_NOT_ALLOWED` | `422` | `items.{i}.unit` | Unidade incompatível com a base do insumo |
| `PACKAGE_NOT_FOUND` | `404` | `items.{i}.package_id` | Fardo de outro insumo ou inexistente |
| `PACKAGE_INACTIVE` | `409` | `items.{i}.package_id` | Fardo inativo |
| `SUPPLIER_NOT_LINKED` | `422` | `items.{i}.supplier_id` | Fornecedor não vinculado ao insumo (inclui o de outra empresa: nunca é vinculado) |
| `SUPPLIER_INACTIVE` | `409` | `items.{i}.supplier_id` | Fornecedor vinculado, mas inativo |
| `VALIDATION_ERROR` | `422` | caminho do campo | Formato (§5): nome, mais de 100 itens, insumo repetido, unidade e fardo juntas, casas decimais |

Mensagens novas (texto de tela, aguardam o design):
- `PURCHASE_NOT_FOUND`: "Compra não encontrada."
- `PURCHASE_NOT_DRAFT`: "Só rascunhos podem ser editados ou confirmados."
- `PURCHASE_IS_DRAFT`: "Rascunhos não são cancelados. Descarte o rascunho."
- `PURCHASE_CHANGED`: "Esta compra foi alterada por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças."
- `PURCHASE_EMPTY`: "Inclua ao menos um insumo antes de confirmar a compra."
- `PURCHASE_HAS_RECEIPTS`: "Esta compra tem insumos recebidos. Estorne os recebimentos antes de cancelar."
- `PURCHASE_ALREADY_CANCELLED`: "Esta compra já foi cancelada."
- `SUPPLIER_NOT_LINKED` e `SUPPLIER_INACTIVE`: os textos da Inventory 54 e 52.

### 4.9. `DELETE /purchases/{purchase_id}` — descartar rascunho

Sem corpo. `204`. Apaga o rascunho e as linhas (cascata); o número `CP-NNNN` não volta (o contador não desce). Compra que não é rascunho: `409 PURCHASE_NOT_DRAFT`. Sem token: descartar é a vontade de quem descarta, e o rascunho não tem Entrada nem histórico.

## 5. Schemas (`schemas/purchases.py`)

```python
# Local helpers (strip, blank to None, field_error), as each module has its own (recipes and inventory
# repeat them): a schema never imports another module's schemas. Units and DecimalText come from
# inventory.public and core.validators.


class PurchaseDisplayStatus(StrEnum):  # decision 12; no "expired" in Onda 2 (decision 13 corrected, Q3′ A)
    DRAFT = "draft"
    PLACED = "placed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


PurchaseName = Annotated[str, BeforeValidator(strip_text), StringConstraints(min_length=2, max_length=120)]
# Constraints outside the union with None (_shared/2026-10-08-pydantic-optional-string-constraints.md);
# a blank description becomes None in a mode="before" validator of the request
PurchaseDescription = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
PurchaseQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]  # as MovementQuantity
CancelReason = Annotated[str, BeforeValidator(strip_text), StringConstraints(min_length=10, max_length=500)]


class PurchaseItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: PurchaseQuantity
    unit: Unit | None = None
    package_id: uuid.UUID | None = None  # exactly one of unit and package_id (as PurchaseRequest)
    supplier_id: uuid.UUID | None = None  # optional (V2 §12); linked and active (decision 10)
    # validator: unit xor package; whole quantity in g/ml and in packages (the inventory rules)


class CreatePurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PurchaseName
    description: PurchaseDescription | None = None
    items: list[PurchaseItemRequest] = []  # <= 100, each item_id once


class UpdatePurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime
    name: PurchaseName | None = None  # explicit null -> 422
    description: PurchaseDescription | None = None  # explicit null clears; absent keeps (model_fields_set)
    items: list[PurchaseItemRequest] | None = None  # full list; explicit null -> 422


class ConfirmPurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime


class CancelPurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: CancelReason


class ListPurchasesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    status: PurchaseDisplayStatus | None = None
    search: SearchText | None = None  # <= 120; blank -> None


class PurchaseItemOptionsQuery(BaseModel):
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


class VendorRefOut(BaseModel):
    name: str
    phone: str  # digits only, as VendorOut of the Inventory 52; the screen formats it


class OrderSupplierOut(SupplierRefOut):  # the supplier of a Pedido, with what the screen shows under the name
    is_active: bool  # now, not the copy: the receiving offers "receive without supplier" when it is not usable
    primary_vendor: VendorRefOut | None  # null without vendors


class SupplierOrderStatus(StrEnum):  # derived, never stored (Revisão 1, §6.7a)
    AWAITING = "awaiting"  # "Aguardando": nothing received yet
    PARTIAL = "partial"  # something received and something still pending
    DELIVERED = "delivered"  # "Entregue": nothing pending, something received
    CANCELLED = "cancelled"  # every line cancelled


class SupplierOrderOut(BaseModel):
    """A Pedido: the lines of one supplier inside the Compra (supplier null = "Sem fornecedor")."""

    supplier: OrderSupplierOut | None
    status: SupplierOrderStatus
    item_ids: list[uuid.UUID]  # ids of PurchaseItemOut, by position
    items_count: int
    pending_count: int
    estimated_total: Decimal  # sum of the lines' estimated_total, 2 places; lines without a price are out
    # Purchasing 04 adds received_total and deliveries


class LineStockOut(BaseModel):  # Revisão 2: what the draft line shows about the stock; display unit of the item
    balance: Decimal  # 3 places; the raw balance (old between counts, ADR-002)
    projected_balance: Decimal | None  # 3 places; None without a consumption base (Purchasing 03 §6.2)
    daily_consumption: Decimal | None  # display unit per day, 3 places; None without a consumption base
    coverage_days: Decimal | None  # 1 place; None without a consumption base or with no consumption (d <= 0)


class LineLastPurchaseOut(BaseModel):  # Revisão 2
    unit_price: Decimal  # R$ per display unit, 4 places (as reference_price)
    date: datetime  # received_at of the latest Entrada not reversed (Inventory 55 §4)


class PurchaseItemOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ItemRefOut  # copy of the purchase (T-02)
    quantity: Decimal  # as typed, 3 places
    unit: Unit | None
    package: PackageRefOut | None
    quantity_display: Decimal  # in the display unit of the item, 3 places
    supplier: SupplierRefOut | None
    reference_price: Decimal | None  # R$ per display unit, 4 places (decision 11)
    reference_source: ReferenceSource | None  # "supplier" | "last_purchase"
    estimated_total: Decimal | None  # R$, 2 places
    status: PurchaseItemStatus  # "pending" | "received" | "cancelled"
    cancelled_at: datetime | None
    cancelled_by_name: str | None
    cancel_reason: str | None
    # Revisão 2: only on a DRAFT line; None on Feita, Concluída and Cancelada (frozen copy, decision 10)
    category: str | None  # the group name without a category, as StockItemInfo.category
    stock: LineStockOut | None
    last_purchase: LineLastPurchaseOut | None  # None for an item never bought, even on a draft
    packages: list[PackageRefOut] | None  # active ones, by name


class PurchaseOut(BaseModel):
    id: uuid.UUID
    code: str  # "CP-0042"
    name: str
    description: str | None
    status: PurchaseDisplayStatus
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
    items: list[PurchaseItemOut]  # by position
    orders: list[SupplierOrderOut]  # the Pedidos (Revisão 1); [] on a draft


class PurchaseListOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    status: PurchaseDisplayStatus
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


class PurchaseItemOptionOut(BaseModel):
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

### 6.1. Status de exibição (`purchase_reads.display_status`)

O status gravado (sem cálculo por prazo). `receiving = status == placed and any(item.status == received)`. `now = datetime.now(UTC)` lido uma vez por requisição. Nada é gravado na leitura (decisão 13).

### 6.2. Linhas da compra (`purchase_lines.build_lines`)

Para criar, editar e confirmar, numa passada, com **leituras em lote** (número fixo de consultas, para 1 ou 100 linhas): `get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases`.

1. Confere cada linha pela ordem da tabela §4.8.
2. `quantity_base`: unidade → `to_base(quantity, unit)`; fardo → `quantity × factor` (4 casas).
3. Copia `item_name`, `item_sku`, `unit`, `base_unit`; do fardo, `package_name` e `package_factor`; do fornecedor, `supplier_name`.
4. Preço de referência pelo §6.3; `estimated_total = round(quantity_base × reference_price, 2, HALF_UP)`.

Sem trava no `inventory`: o rascunho e a compra são intenção; a Entrada do recebimento confere tudo com trava (Inventory 54). A FK composta garante que insumo e fornecedor existem e são da empresa.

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

### 6.4. Criar e editar (`purchases.create_purchase`, `purchases.update_purchase`)

- Criar: `build_lines` → `next_code_number` → compra `draft`, `created_by_name = ctx.name`, `normalized_name` → linhas com `position` = índice → `commit`.
- Editar: lê a compra **com trava** (`FOR NO KEY UPDATE` + `populate_existing`) → `PURCHASE_NOT_DRAFT` → `PURCHASE_CHANGED` → aplica `name`/`description` → se `items` veio, `build_lines` e **troca as linhas** (apaga, `flush`, insere; o rascunho não tem recebimento) → se algo mudou: `updated_at = now` → `commit`.
- "Algo mudou" compara os campos gravados (nome, descrição) e a lista final de linhas (insumo, quantidade, unidade ou fardo, fornecedor, posição). Mudança só de preço de referência (o fornecedor mudou o preço) não conta como edição.

### 6.5. Confirmar (`purchases.confirm_purchase`)

Trava como no editar → mesmas recusas → `PURCHASE_EMPTY` → `build_lines` com as linhas atuais (o insumo pode ter sido inativado, o fornecedor desvinculado ou o preço mudado desde a última edição) → regrava as cópias → `estimated_total` = soma dos `estimated_total` não nulos → `status = placed`, `placed_at = now`, `placed_by = ctx.user_id`, `placed_by_name = ctx.name`, `updated_at = now` → `commit`. Depois daqui as linhas nunca mudam (T-02; decisão 10).

### 6.6. Cancelar (`purchases.cancel_purchase`)

Trava a compra → `cancelled` → `PURCHASE_ALREADY_CANCELLED`; rascunho → `PURCHASE_IS_DRAFT`; Feito ou Concluído com recebimento `active` → `PURCHASE_HAS_RECEIPTS` → grava `cancelled_*` (`cancel_reason` sem espaços nas pontas) e `updated_at` → `commit`. As linhas ficam como estão (o status da compra manda na exibição). Sem token: cancelar não perde edição de ninguém.

### 6.6a. Descartar (`purchases.discard_purchase`)

Trava a compra → não é rascunho → `PURCHASE_NOT_DRAFT` → `repository.delete_purchase` (as linhas vão pela cascata da FK) → `commit`. Log `purchase_discarded` com `purchase_id` e `code`.

### 6.7. Leituras (`purchase_reads`)

- Detalhe: compra + linhas, **duas** consultas, mais a dos fornecedores do §6.7a (**três**; a Purchasing 04 soma a dos recebimentos). **Rascunho** (Revisão 2): soma as leituras do §6.7b, em número fixo para 1 ou 100 linhas (caso 71). Vale para toda resposta que devolve o rascunho (criar, editar e detalhe).
- Lista: uma consulta paginada com agregados por subconsulta (contagem de linhas, fornecedores distintos, soma dos `estimated_total` para o rascunho), mais o `count`. Filtro de status pelo gravado, usando `ix_purchases_company_status_created`. Busca: `normalized_name ILIKE %normalize_name(search)%` **ou** `code_number = <dígitos>` quando a busca, sem o prefixo `CP-`, só tem dígitos.
- `item-options`: `search_item_ids` → `get_stock_items` → brutos e ativos → por `name` → os 20 primeiros → fardos, vínculos e última compra em lote → `pricing`. Número fixo de consultas.

### 6.7b. Contexto das linhas do rascunho (`purchase_reads.build_draft_context`, Revisão 2)

Só quando a compra é rascunho. Com os `item_id` das linhas (não se conta o insumo duas vezes: um insumo por compra, 01 D8), em lote:

1. `get_stock_items` → `category`, `balance` e as unidades de exibição.
2. `get_item_packages` → `packages`: só as **ativas**, por `name`.
3. `get_last_purchases` → `last_purchase`: `unit_price = unit_cost × fator da unidade de exibição`, 4 casas `HALF_UP`; `date = received_at`. Insumo nunca comprado: `null`.
4. `get_item_consumption(min_window_days=14, item_ids=...)` ([Stock-Count 39](../../stock-count/completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md)) → `daily_consumption`, `projected_balance` e `coverage_days` por `stock_projection` (fórmulas do §6.2 da [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md): `d = consumed / days`, `e = now - window_end` em dias, `p = max(0, balance - d × e)`, `k = p / d`). Insumo sem ciclo: os três valores `null`. Consumo `d <= 0` (zero ou sobra líquida): `daily_consumption` e `projected_balance` vêm, `coverage_days = null`; **`stock_projection` devolve `None` para a cobertura quando `d <= 0` e nunca divide por zero** (a Purchasing 03 já tira esses insumos antes de calcular `k`, §6.2 regra 1, e não muda). Insumo ausente do dicionário de `get_item_consumption` = sem ciclo.

Quantidades em 3 casas e `coverage_days` em 1 casa, `ROUND_HALF_UP`, na unidade de exibição (`to_display` do `inventory`). Insumo que ficou inativo ou semi-preparado depois de entrar no rascunho continua com as linhas (a confirmação recusa, §4.8). Nada é gravado nem travado. As quatro leituras são públicas e só de leitura: o `purchasing` não toca tabela de outro módulo.

### 6.7a. Pedidos da compra (`purchase_reads.build_orders`, Revisão 1)

Derivados na leitura do detalhe, sem tabela. Rascunho: `orders = []` (a tela do rascunho é a tabela plana de linhas). Compra Feita, Concluída ou Cancelada:

1. **Chave:** `supplier_id` da linha (`null` = "Sem fornecedor"). Cada chave vira um Pedido, com as linhas em `item_ids` por `position`.
2. **Status do Pedido** (só linhas do grupo): todas `cancelled` → `cancelled`; alguma `pending` e nenhuma `received` → `awaiting`; alguma `pending` e alguma `received` → `partial`; nenhuma `pending` e alguma `received` → `delivered`.
3. **Totais:** `items_count` (todas as linhas), `pending_count`, `estimated_total` (soma dos `estimated_total` não nulos).
4. **Ordem:** por nome normalizado do fornecedor; "Sem fornecedor" por último. A tela reordena (o que ainda falta primeiro, o entregue no fim).
5. **Fornecedor:** o nome é o da cópia da linha (T-02); `is_active` e `primary_vendor` vêm de **uma** leitura em lote, `inventory.public.get_supplier_summaries` (Inventory 55 Revisão 1), sem trava. O detalhe passa a ter **três** consultas (compra, linhas e fornecedores), mais as da Purchasing 04.

### 6.8. Repository

`get_purchase(session, *, company_id, purchase_id, lock=False)`, `get_purchase_items(...)`, `replace_purchase_items(...)`, `delete_purchase(...)`, `has_active_receipts(...)`, `list_purchases(...)`, todos com `company_id` no `where`. Sem `commit`.

### 6.9. Logs

`purchase_created`, `..._updated`, `..._placed`, `..._discarded`, `..._cancelled`: `purchase_id`, `code`, número de linhas. Nunca valores em R$, nome da compra ou motivo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `items` do `PATCH` é a lista completa | O rascunho tem poucas linhas e nenhum recebimento; um formulário só, como a ficha técnica (Tech-spec 03) e o Salvar do fornecedor (Inventory 52 rev. 1) |
| D2 | `expected_updated_at` obrigatório no editar e no confirmar (`409 PURCHASE_CHANGED`) | Lista completa: salvar um formulário velho apaga o que a outra pessoa incluiu (mesmo motivo da Q1 do design de Fornecedores) |
| D3 | Rascunho sem prazo: fica até "Feito" ou descarte (`DELETE`, apaga); não se cancela | **Q3′ A (usuário, 2026-12-18)**; decisão 13 do acordo **(corrigido)**. Rascunho não tem Entrada nem histórico a guardar |
| D4 | As cópias do item são refeitas a cada gravação do rascunho e congeladas ao confirmar | Decisão 10 ("como estavam na compra, e não muda depois"); no rascunho a tela mostra o preço de hoje |
| D5 | Fornecedor opcional por linha; sugerido só preenche a tela | Decisões 10 e 11; V2 §12 ("fornecedor não é obrigatório") |
| D6 | Fornecedor sem preço cai para a última compra | Decisão 11 ("sem fornecedor, a última compra") estendida ao fornecedor sem preço, para o total não perder a linha |
| D7 | Sugestão "único vínculo" quando nenhum vínculo tem preço | Sem histórico nem preço, o único fornecedor possível é a escolha óbvia; com dois ou mais sem preço, nenhuma sugestão |
| D8 | Lista sem `status` = Feito, Concluído e Cancelado; rascunho só pelo filtro, por `updated_at` desc | Q-04; os esquecidos vão para o fim |
| D9 | Busca de insumo só por nome normalizado, brutos e ativos, até 20 | P-03; `search_item_ids` é o contrato que já existe; semi-preparado não é comprado |
| D10 | Cancelar e descartar sem token e sem senha; estornar é que pede senha (Purchasing 04) | Decisão 3 (estoquista pede e cancela; só o admin estorna) |
| D11 | Linhas da compra cancelada ficam como estão | O status da compra decide a exibição; o `CHECK` do item cancelado exige motivo próprio (decisão 16) |
| D12 | Trava da compra com `FOR NO KEY UPDATE` | Serializa as escritas na compra sem bloquear o `INSERT` das linhas e dos recebimentos (FK) de outra transação (`_shared/2026-12-12`) |
| D13 | `category`, `stock`, `last_purchase` e `packages` só no rascunho, lidos na hora e nunca gravados (Revisão 2) | A compra Feita congela a cópia (decisão 10); o rascunho "mostra o preço de hoje" (D4), e o mesmo vale para o estoque. Sem coluna nova nem migração |

> **Revisão 3 (2026-12-18) — implementação:** (1) Fora do §3, arquivos de apoio: `backend/src/main.py` também acrescenta `/api/v1/purchasing` a `NO_STORE_PREFIXES` (as respostas trazem custos); `tests/modules/purchasing/purchase_helpers.py` e `tests/modules/stock_count/count_world.py` (o construtor de contagens validadas, extraído do teste da Stock-Count 39 e reaproveitado nos casos 67 a 69). (2) `repository.add_purchase` não recebe as linhas: o id da compra é um padrão do servidor e só existe depois do `flush`; `add_purchase_items` grava as linhas. (3) O confirmar monta as requisições das linhas com `model_construct` (a quantidade já é `Decimal`, que o `DecimalText` recusa; aprendizado `_shared/2026-12-02`). (4) Caso 26: o exemplo da spec (0,333 kg a R$ 10,0001/kg) não cai num meio-centavo; o teste usa 0,1 kg a R$ 10,05/kg (R$ 1,005 → 1,01), que separa `ROUND_HALF_UP` do arredondamento do banqueiro. (5) `get_item_consumption` recebe o `ctx` do contrato (`TenantContext`) nas leituras do rascunho. (6) Casos de concorrência provados: sem o `FOR NO KEY UPDATE` no repository, os casos 59, 60 e 61 falham.

## 8. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/README.md`, `SUMMARY.md`, `CHANGELOG.md`.
- [Índice da série](../README.md): endpoints com a seção desta spec.

## 9. Critérios de aceite

- [x] Criar, editar, confirmar e cancelar com as regras e recusas do §4 (casos 01 a 46).
- [x] Rascunho sem prazo: descartar apaga, cancelar recusa (casos 31 a 36).
- [x] Fornecedor sugerido e preço de referência pela decisão 11 (casos 21 a 28, 54 a 57).
- [x] Lista, detalhe e busca com número fixo de consultas e isolamento (casos 47 a 58).
- [x] Cozinheiro `403`; outra empresa `404` em toda rota.
- [x] Linha do rascunho com `category`, `stock`, `last_purchase` e `packages`, nulos na compra Feita (casos 67 a 75).
- [x] Concorrência sem `500` nem perda de edição (casos 59 a 62).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

### `test_purchases_drafts.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | `POST /purchases` só com nome | `201`; `code="CP-0001"`, `status="draft"`, `items=[]`, `estimated_total="0.00"` |
| 02 | Segunda compra da empresa; primeira da empresa B | `CP-0002`; `CP-0001` na B |
| 03 | Nome com 1 caractere, 121, só espaços; descrição com 501 | `422 VALIDATION_ERROR` com o campo |
| 04 | 101 itens; mesmo insumo duas vezes | `422`, `field=items` |
| 05 | Linha com unidade e fardo; sem nenhuma; 1,5 g; 1,5 fardo | `422` com `items.{i}.{campo}` |
| 06 | Linha com insumo da empresa B | `404 ITEM_NOT_FOUND`, `field=items.0.item_id` |
| 07 | Insumo produzido; insumo inativo | `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`; `409 ITEM_INACTIVE` |
| 08 | `ml` num insumo em `g` | `422 UNIT_NOT_ALLOWED`, `field=items.0.unit` |
| 09 | Fardo de outro insumo; fardo inativa | `404 PACKAGE_NOT_FOUND`; `409 PACKAGE_INACTIVE` |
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
| 28 | `PATCH` numa compra Feita | `409 PURCHASE_NOT_DRAFT` |
| 29 | Cozinheiro em cada rota | `403 FORBIDDEN_ROLE` |
| 30 | Compra da empresa B em `GET`, `PATCH`, `confirm`, `cancel`, `DELETE` | `404 PURCHASE_NOT_FOUND` |

### `test_purchases_lifecycle.py`

| # | Caso | Esperado |
|---|------|----------|
| 31 | Rascunho parado há 30 dias | Continua `status="draft"` (sem prazo); `PATCH` e `confirm` funcionam |
| 32 | `DELETE /purchases/{purchase_id}` de um rascunho com 3 linhas | `204`; compra e linhas apagados; `GET` → `404 PURCHASE_NOT_FOUND` |
| 33 | `DELETE` de Feito, Concluído ou Cancelado | `409 PURCHASE_NOT_DRAFT`; nada apagado |
| 34 | Rascunho `CP-0003` descartado; nova compra | Novo recebe `CP-0004` (o número não volta) |
| 35 | `cancel` de rascunho | `409 PURCHASE_IS_DRAFT` |
| 36 | `DELETE` por cozinheiro; rascunho da empresa B | `403 FORBIDDEN_ROLE`; `404 PURCHASE_NOT_FOUND` |
| 37 | `confirm` com 2 linhas com preço e 1 sem | `200`; `status="placed"`, `estimated_total` = soma das duas, `placed_by_name` |
| 38 | `confirm` sem linhas | `409 PURCHASE_EMPTY` |
| 39 | `confirm` depois de o fornecedor ser desvinculado | `422 SUPPLIER_NOT_LINKED`, `field=items.{i}.supplier_id`; continua rascunho |
| 40 | `confirm` regrava preço que mudou depois da última edição | Linhas e total com o preço de agora |
| 41 | Depois do `confirm`, o fornecedor muda o preço e o insumo é renomeado | Compra igual (T-02) |
| 42 | `confirm` duas vezes | Segunda: `409 PURCHASE_NOT_DRAFT` |
| 43 | `cancel` de Feito e de Concluído sem recebimento ativo, com motivo de 10 caracteres | `200`, `status="cancelled"`, motivo sem espaços nas pontas |
| 44 | Motivo com 9 caracteres depois do `strip` | `422` |
| 45 | `cancel` de cancelado | `409 PURCHASE_ALREADY_CANCELLED` |
| 46 | `cancel` de Feito com recebimento ativo (montado direto no banco até a Purchasing 04) | `409 PURCHASE_HAS_RECEIPTS` |

### `test_purchases_reads.py`

| # | Caso | Esperado |
|---|------|----------|
| 47 | Lista sem `status` com rascunho, Feito, Concluído e Cancelado | Só Feito, Concluído e Cancelado, por `created_at` desc |
| 48 | `status=draft` | Só rascunhos, por `updated_at` desc; `updated_at` em cada linha |
| 49 | `search="cp-0042"`, `"42"`, `"0042"`; `search="pao"` com compra "Pão francês" | Acha pelo código; acha pelo nome sem acento |
| 50 | Paginação | `meta` certo; `page_size` 101 → `422` |
| 51 | Compras da empresa B | Fora da lista |
| 52 | `supplier_names` com 4 fornecedores | 3 nomes por ordem alfabética, `suppliers_count=4` |
| 53 | Lista com 3 e 30 compras; detalhe com 1 e 100 linhas | Mesmo número de consultas |
| 54 | `item-options` com "farinha" | Só brutos ativos com "farinha" no nome, por nome, no máximo 20 |
| 55 | Opção com última compra do fornecedor F (vinculado e ativo) | `suggested_supplier=F`, `last_purchase`, preço do F |
| 56 | Última compra de F, agora inativo; dois vínculos ativos com preço | O de menor preço, `lowest_price` |
| 57 | Sem compra, um vínculo sem preço; dois vínculos sem preço | `only_link`; nenhuma sugestão |
| 58 | `item-options` com 3 e 20 resultados | Mesmo número de consultas |

### `test_purchases_reads.py`, casos da Revisão 1

| # | Caso | Esperado |
|---|------|----------|
| 63 | Compra Feita com 2 linhas do fornecedor F, 1 do G e 1 sem fornecedor | `orders` com 3 Pedidos: F, G e "Sem fornecedor" por último; `item_ids` e `items_count` certos; `estimated_total` por Pedido |
| 64 | Status derivado: nada recebido; um de dois recebidos; todos recebidos; todos cancelados | `awaiting`; `partial`; `delivered`; `cancelled` |
| 65 | Fornecedor com vendedor principal; fornecedor sem vendedor; fornecedor depois inativado | `primary_vendor` com nome e telefone; `null`; `is_active=false` com o nome da cópia da linha |
| 66 | Rascunho | `orders=[]`; detalhe com 1 e 100 linhas, mesmo número de consultas |

### `test_purchases_reads.py`, casos da Revisão 2

| # | Caso | Esperado |
|---|------|----------|
| 67 | Rascunho com 1 linha: insumo com saldo 6 kg, consumo 14 kg em 14 dias, corte há 2 dias, fardo ativa, última compra a R$ 30,00/kg | `stock = {balance "6.000", daily_consumption "1.000", projected_balance "4.000", coverage_days "4.0"}`, `category` do insumo, `packages` com o fardo, `last_purchase.unit_price "30.0000"` e `date` |
| 68 | Rascunho com insumo sem ciclo de contagem | `stock.balance` vem; `projected_balance`, `daily_consumption` e `coverage_days` `null` |
| 69 | Insumo com sobra líquida (`consumed <= 0`) | `daily_consumption` e `projected_balance` vêm; `coverage_days` `null` |
| 70 | Insumo nunca comprado; fardo inativa | `last_purchase` `null`; o fardo inativa fora de `packages` |
| 71 | Detalhe do rascunho com 1 e 100 linhas | Mesmo número de consultas |
| 72 | Compra Feita, Concluída e Cancelada | `category`, `stock`, `last_purchase` e `packages` `null` em toda linha |
| 73 | Exibição em g e em `un` | Quantidades em 3 casas na unidade de exibição; `unit_price` por unidade de exibição |
| 74 | Linhas de um rascunho da empresa B | `404`; nenhum dado de estoque da empresa A vaza (leituras filtradas por `ctx`) |
| 75 | `stock_projection` (função pura) com `d = 0` e com `d < 0` | Cobertura `None`, sem `ZeroDivisionError`; saldo projetado `max(0, balance - d × e)` calculado normalmente |

### `test_purchases_concurrency.py` (`committed_company`, provado com as travas desligadas)

| # | Caso | Esperado |
|---|------|----------|
| 59 | Dois `PATCH` com o mesmo `expected_updated_at` | Um `200`, outro `409 PURCHASE_CHANGED` |
| 60 | `PATCH` e `confirm` juntos | Um vence; o outro `409 PURCHASE_CHANGED` ou `409 PURCHASE_NOT_DRAFT`; nunca `500` |
| 61 | `confirm` e `DELETE` juntos | Serializados: `confirm` → `DELETE` (`409 PURCHASE_NOT_DRAFT`, termina Feito) ou `DELETE` → `confirm` (`404 PURCHASE_NOT_FOUND`); nunca `500` |
| 62 | Dois `POST /purchases` juntos | Códigos distintos e seguidos |
