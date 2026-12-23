# Inventory 55 — Leituras de fornecedor, preço e última compra para Compras

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (vínculo e preço), [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (`stock_movements.supplier_id`) |
| Bloqueia     | [Purchasing 02](../../purchasing/completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (fornecedor sugerido e preço de referência), [Purchasing 03](../../purchasing/completed/SPEC-03-RECOMMENDATIONS-PURCHASING.md) (máximo do insumo) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 4, 7, 10 e 11; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-03 e §8; [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) §6.7 ("leituras de fornecedor para o `purchasing` entram nas specs da Onda 2"); [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) §2 e D1. Sem tela |

> **Por que esta spec existe (divergência registrada):** o pedido precisa ler fornecedor, preço e a última compra de cada insumo, e essas tabelas são do `inventory` (decisão 7). A Inventory 52 §6.7 e a 54 §2 já previam leituras novas no `public.py` "na Onda 2, sob demanda". Mudança no contrato de outro módulo é spec desse módulo (skill `spec` §2.4). **Q5 A (usuário, 2026-12-18):** spec própria do `inventory`.

> **Revisão 1 (2026-12-18) — Compra e Pedido; resumo do fornecedor (design da Onda 2, usuário):**
> 1. **Vocabulário.** O que esta spec chama de "pedido" é a **compra** (`CP-NNNN`); **Pedido** é o grupo de um fornecedor dentro da compra (Purchasing 02 Revisão 1). Só texto: nenhum nome do contrato muda.
> 2. **Leitura nova `get_supplier_summaries`** (e `SupplierSummary`): para cada `supplier_id` pedido, o nome, a situação (`is_active`) e o **vendedor principal** (nome e telefone). Motivo: o desenho mostra o vendedor principal e o telefone sob o nome de cada Pedido ("José Santos · (11) 98432-1120"), e o `purchasing` não lê as tabelas de fornecedor (decisão 7). Uma consulta, em lote, só leitura, sem trava, pela fachada `supplier_bridge` (52 §6.7); id de outra empresa fica ausente. Entra no `INVENTORY_PUBLIC_API` e no caso de teste 15.
> 3. **Não muda:** `lock_stock_items` (travar vários insumos por `id`, que a entrega da Purchasing 04 usa) **já é público**; nada a acrescentar.

---

## 1. Objetivo

Expor ao `purchasing`, só para leitura, o que ele precisa para montar um item de pedido (decisões 10 e 11) e o "Insumos importantes" (decisão 19): os **fornecedores vinculados** a cada insumo, com situação e preço; a **última compra** de cada insumo (custo unitário e fornecedor); e o **estoque máximo** do insumo. As regras (qual fornecedor sugerir, qual preço usar) ficam no `purchasing`; o `inventory` só lê.

## 2. Escopo

**Dentro do escopo**
- `get_item_supplier_links` e `ItemSupplierLink` (vínculos por insumo, com o fornecedor).
- `get_last_purchases` e `LastPurchase` (última Entrada não estornada por insumo, e a última com fornecedor).
- `StockItemInfo.max_stock`.
- `get_supplier_summaries` e `SupplierSummary` (Revisão 1: nome, situação e vendedor principal por fornecedor).
- Bloco "Reads for the purchasing module (Inventory 55)" no `public.py` e `INVENTORY_PUBLIC_API`.

**Fora do escopo**
- Regra do fornecedor sugerido e do preço de referência: [Purchasing 02](../../purchasing/completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) §6.3.
- Rotas HTTP: nenhuma. A tela do pedido lista os fornecedores do insumo pela rota que já existe, `GET /inventory/items/{item_id}/suppliers` (Inventory 53), com schema próprio na feature (precedente `useSalesStatus`, acordo §1.2).
- Migração e índice: nenhum (§6.4).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/purchase_reads.py` | criar | `ItemSupplierLink`, `LastPurchase`, `get_item_supplier_links`, `get_last_purchases` (§6.1, §6.2) |
| `backend/src/modules/inventory/services/supplier_bridge.py` | alterar | `item_supplier_links(session, ctx, item_ids)` (a leitura das tabelas de fornecedor passa pela fachada, 52 §6.7) |
| `backend/src/modules/inventory/database/supplier_repository.py` | alterar | `links_of_items(...)` (§6.1) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `last_purchases(...)` (§6.2) |
| `backend/src/modules/inventory/services/stock_items.py` | alterar | `StockItemInfo.max_stock` (§6.3) |
| `backend/src/modules/inventory/public.py` | alterar | Bloco "Reads for the purchasing module (Inventory 55)"; docstring cita o `purchasing` |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os 6 nomes novos (os 4 originais mais `get_supplier_summaries` e `SupplierSummary`, Revisão 1) |
| `backend/src/modules/inventory/README.md` | alterar | `services/purchase_reads.py`; `purchasing` entre quem usa o `public.py` |
| `backend/tests/modules/inventory/test_purchase_reads_public.py` | criar | Casos 01 a 15 |

Conferido no código (2026-12-18):
- `StockItemInfo` só é construído em `services/stock_items.py:55`; nenhum teste o constrói. O campo novo (com o `max_stock` de `inventory_items`, unidade-base) não quebra os leitores de hoje (`recipes`, `production`, `sales`, `stock_count`), que leem por nome.
- `ix_stock_movements_item_entry (item_id, entry_number)` e `uq_stock_movements_reversal_of_id` existem (`database/model.py`): a última Entrada não estornada por insumo sai por eles.
- A Inventory 52 §6.7 proíbe arquivo fora do conjunto de fornecedor de importar arquivo de fornecedor que não seja `supplier_bridge.py`: por isso `purchase_reads.py` (fora do conjunto, como o `purchase_ledger.py` da 54) lê vínculos pela fachada.

## 4. Contrato público (sem rota HTTP)

```python
@dataclass(frozen=True, slots=True)
class ItemSupplierLink:
    """A supplier linked to an item (Inventory 53), as the purchase order reads it."""

    item_id: uuid.UUID
    supplier_id: uuid.UUID
    supplier_name: str
    supplier_is_active: bool
    price: Decimal | None  # R$ per base unit, 8 places; None without a price
    price_updated_at: datetime | None


@dataclass(frozen=True, slots=True)
class LastPurchase:
    """The latest Entrada of an item that was not reversed, by ledger order (Inventory 54 D3)."""

    item_id: uuid.UUID
    unit_cost: Decimal  # R$ per base unit, 8 places, of the latest Entrada
    received_at: datetime  # its date of the fact
    supplier_id: uuid.UUID | None  # supplier of the latest Entrada that had one (may be an older line)


async def get_item_supplier_links(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[ItemSupplierLink]]:
    """Links of each item (at most 20, Inventory 53 D10), by supplier name. Items of the company without
    links map to []; ids of other companies are absent. One query. Reads only."""


async def get_last_purchases(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, LastPurchase]:
    """For each item with an Entrada not reversed: the latest one and the supplier of the latest one
    with a supplier. Items never bought, and other companies' ids, are absent. At most two queries."""
```

`StockItemInfo` ganha `max_stock: Decimal | None  # base unit (Inventory 55)`.

```python
@dataclass(frozen=True, slots=True)
class SupplierSummary:  # Revisão 1: what a Pedido shows under the supplier name
    supplier_id: uuid.UUID
    name: str
    is_active: bool
    primary_vendor_name: str | None  # None without vendors
    primary_vendor_phone: str | None  # digits only, as VendorOut (Inventory 52)


async def get_supplier_summaries(
    session: AsyncSession, ctx: TenantContext, supplier_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, SupplierSummary]:
    """Name, situation and primary vendor of each supplier. Ids of other companies are absent. One query
    (suppliers joined to the primary vendor by the partial unique index of Inventory 52). Reads only."""
```

## 5. Schemas

Nenhum schema Pydantic: DTOs em dataclass (`backend-architecture.md` §4.2).

## 6. Especificação técnica

### 6.1. Vínculos (`get_item_supplier_links`)

- `purchase_reads.get_item_supplier_links` → `supplier_bridge.item_supplier_links` → `supplier_repository.links_of_items(session, company_id, item_ids)`: `supplier_items` junto de `suppliers` (FK composta, Inventory 53 D1), filtrado por `company_id`, ordenado por `normalized_name` do fornecedor e `id`.
- Fornecedor **inativo** vem com `supplier_is_active=false` (quem lê decide: o pedido não o aceita, o histórico mostra).
- Sem trava: o pedido é só intenção; a Entrada do recebimento (Inventory 54) é quem confere vínculo e situação com trava.

### 6.2. Última compra (`get_last_purchases`)

- Linha que conta: `movement_type = 'purchase'`, da empresa, **sem estorno** (`NOT EXISTS` em `reversal_of_id`). Qualquer origem: Entrada manual e recebimento de pedido (origem `purchasing`).
- "Última" pela **ordem do livro** (`entry_number DESC`), não pela data do recebimento: o mesmo critério do preço do fornecedor (Inventory 54 D3, "o último gravado vence").
- `unit_cost` e `received_at` (`effective_at`) da última; `supplier_id` da última que **tem** fornecedor (pode ser uma linha mais antiga que a última).
- Duas consultas no máximo (`DISTINCT ON (item_id)` sobre `ix_stock_movements_item_entry`, uma sem filtro de fornecedor e outra com `supplier_id IS NOT NULL`), para qualquer número de insumos.

### 6.3. `StockItemInfo.max_stock`

`max_stock=item.max_stock` (unidade-base, como `min_stock`). Sem outra mudança em `get_stock_items`.

### 6.4. Desempenho e índices

Sem índice novo: as duas leituras do livro usam `ix_stock_movements_item_entry` (insumo e ordem) e a unicidade de `reversal_of_id`; a dos vínculos usa `uq_supplier_items_supplier_item` e o índice por insumo da Inventory 53. A 54 D1 previa um índice em `supplier_id` **se** a leitura filtrasse por fornecedor; ela filtra por insumo, então não precisa.

### 6.5. `public.py`

```python
# Reads for the purchasing module (Inventory 55): suppliers of each item and the last purchase. Reads only
from src.modules.inventory.services.purchase_reads import (
    ItemSupplierLink,
    LastPurchase,
    get_item_supplier_links,
    get_last_purchases,
)
```

`__all__` e `INVENTORY_PUBLIC_API` ganham os 4 nomes.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O `inventory` só lê; as regras da decisão 11 ficam no `purchasing` | `public.py` sem regra de negócio própria (`backend-architecture.md` §2); o pedido é dono da sugestão |
| D2 | "Última compra" pela ordem do livro, só Entrada não estornada, de qualquer origem | Inventory 54 D3; um recebimento corrigido (estorno + nova Entrada, decisão 17) passa a ser a última pela nova |
| D3 | `supplier_id` da última Entrada **com** fornecedor | Decisão 11 ("o da última compra"): a última compra sem fornecedor não apaga quem forneceu antes |
| D4 | Sem índice novo | Leitura por insumo; ver §6.4 |
| D5 | Tela do pedido lista fornecedores pela rota que já existe (`GET /inventory/items/{item_id}/suppliers`) | Evita uma segunda rota para a mesma leitura; precedente de feature que lê API de outro módulo com schema próprio |

> **Revisão 2 (2026-12-18) — implementação:** (1) os parâmetros `ctx` das leituras novas são `TenantContext`, como em `get_stock_items`; a fachada `supplier_bridge` ganhou `item_supplier_links` e `supplier_summaries` (e o `supplier_repository` `links_of_items` e `summaries_of_suppliers`). (2) `get_item_supplier_links` lê numa só consulta, com `outerjoin` do insumo da empresa, para distinguir "sem vínculo" (`[]`) de "outra empresa" (ausente). (3) Caso 05: provado pelo texto das consultas (nenhuma tem `FOR UPDATE/SHARE` nem escreve), não por uma segunda sessão.

> **Revisão 3 (2026-12-19) — quantidade da última compra (design da Onda 3, usuário):** o desenho das **Listas de compra** mostra, por insumo, a "última compra" com **quantidade e data** ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md), decisão 2; [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md)), e `LastPurchase` só traz custo, data e fornecedor. O usuário escolheu **estender o `inventory`** (2026-12-19), em vez de ler a quantidade dos recebimentos de Compras (que ignoraria a Entrada avulsa e poderia divergir do fornecedor sugerido) ou de tirar a quantidade do desenho. Mudança **só aditiva**, sem migração nem índice:
> 1. `LastPurchase` ganha **`quantity_base: Decimal`** (a quantidade da Entrada mais recente não estornada, **na unidade-base**, como `stock_movements.quantity`, que numa Entrada é sempre positiva). É a mesma Entrada de `unit_cost` e `received_at`; o `supplier_id` continua o da última Entrada **com** fornecedor (D3), pode ser de uma linha mais antiga.
> 2. Arquivos: `inventory/database/repository.py` (`LastPurchaseRow` e `last_purchases` passam a selecionar `StockMovement.quantity`), `inventory/services/purchase_reads.py` (`LastPurchase` e `get_last_purchases`), `inventory/public.py` (sem nome novo) e `tests/modules/inventory/test_purchase_reads_public.py` (casos 16 a 18). Continuam **duas consultas**, qualquer que seja o número de insumos (caso 14).
> 3. Quem já lê `LastPurchase` (Purchasing 02, `pricing` e `purchase_reads`) **ignora o campo novo**: nada quebra. Quem passa a usá-lo é a [Purchasing 10](../../purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) (`PurchaseListLastPurchaseOut.quantity_display = to_display(quantity_base, unit)`).
> 4. **Ordem de implementação:** esta revisão entra **antes** da Purchasing 10 (que a lê); é pequena e independente.
>
> | # | Caso (Revisão 3) | Esperado |
> |---|------------------|----------|
> | 16 | Última Entrada de 5 kg (insumo em g) | `quantity_base=5000` |
> | 17 | A última Entrada foi estornada; a anterior tinha 2 kg | `quantity_base=2000`, `unit_cost` e `received_at` da anterior |
> | 18 | Última Entrada de 3 kg sem fornecedor; a anterior de 1 kg com fornecedor F | `quantity_base=3000` (da última), `supplier_id=F` |

> **Revisão 4 (2026-12-23) — última compra herdada ([Inventory 62](./SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.7):** insumo que nasceu de uma troca de unidade e ainda não teve Entrada mostra a última compra do anterior, com custo e quantidade na unidade nova e o mesmo fornecedor e data.

## 8. Ajustes em outras specs e docs (ao concluir)

- [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) §6.7: revisão — as leituras do `purchasing` estão aqui.
- `rules/backend-architecture.md` §4, contrato do `inventory`: item "Leituras para o `purchasing` (Inventory 55)".
- `docs/inventory/SUMMARY.md` e `CHANGELOG.md`.

## 9. Critérios de aceite

- [x] `get_item_supplier_links` devolve os vínculos com situação e preço, isolados por empresa (casos 01 a 05).
- [x] `get_last_purchases` segue a ordem do livro, ignora estornadas e acha o último fornecedor (casos 06 a 12).
- [x] `LastPurchase.quantity_base` traz a quantidade da última Entrada não estornada, na unidade-base (casos 16 a 18, Revisão 3; implementada em 2026-12-19).
- [x] `StockItemInfo.max_stock` preenchido (caso 13); número fixo de consultas (caso 14).
- [x] `tests/test_architecture.py` verde com a lista nova; suíte completa do backend verde.

## 10. Casos de teste

### `test_purchase_reads_public.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Insumo com dois fornecedores (um com preço, um sem) | Dois `ItemSupplierLink`, por nome; `price` por unidade-base, 8 casas; `None` no sem preço |
| 02 | Fornecedor inativo vinculado | Vem com `supplier_is_active=false` |
| 03 | Insumo da empresa sem vínculo | `[]` |
| 04 | Insumo de outra empresa | Ausente |
| 05 | Nada é gravado nem travado (leitura dentro de transação aberta de outra sessão que trava o vínculo) | A leitura não espera |
| 06 | Insumo nunca comprado | Ausente em `get_last_purchases` |
| 07 | Duas Entradas (R$ 30/kg e depois R$ 35/kg) | `unit_cost` da segunda (por g), `received_at` dela |
| 08 | Segunda Entrada com `received_at` anterior à primeira | Vale a segunda (ordem do livro) |
| 09 | A última Entrada foi estornada | Vale a anterior |
| 10 | Última Entrada sem fornecedor, a anterior com fornecedor F | `unit_cost` da última; `supplier_id=F` |
| 11 | Entrada de origem `purchasing` (via `post_purchase_entry`) | Conta como compra |
| 12 | Insumo da empresa B, com Entradas, pedido pela empresa A | Ausente |
| 13 | `get_stock_items` de insumo com máximo 5 kg | `max_stock=5000` (g); sem máximo → `None` |
| 14 | 3 e 40 insumos | Mesmo número de consultas em cada leitura (1 e 2) |
| 15 | `get_supplier_summaries` com fornecedor com vendedor principal, sem vendedor, inativo e de outra empresa; com 2 e 30 fornecedores | Principal com nome e telefone; `None`; `is_active=False`; ausente; uma consulta nos dois tamanhos |
