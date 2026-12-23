# Purchasing 04 — Entrega por fornecedor, cancelamento de recebimento, correção de valor e Concluir compra

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (compra Feita e `orders[]`); [Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (`post_purchase_entry`, `reverse_purchase_entry`); [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) Revisão 1 (`get_supplier_summaries`) |
| Bloqueia     | Spec de frontend de "Receber compra" (fase 4); Análise de preços (Onda 3) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 5, 12, 15, 16, 17, 18 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) E-01 a E-04, P-06, T-01 a T-03, §10, Q-03 e Q-07; [Transactions 04](../../transactions/completed/SPEC-04-REVERSAL-TRANSACTIONS.md) (estorno com senha). Frames "Pedidos 02 a 06" do Figma ([LINKS](../../../docs/purchasing/figma/LINKS.md)); as telas usam os nomes "Compra" e "Pedido" da Revisão 1 |

> **Revisão 3 (2026-12-23) — Troca de unidade ([Purchasing 20](./SPEC-20-ITEM-REPLACEMENT-PURCHASING.md)):** a primeira instrução das escritas é a trava de vínculos (`hold_item_references`, [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2), antes de qualquer outra trava. Nas que pedem senha, vem logo depois dela. Cancelar ou corrigir o recebimento de um insumo que trocou de unidade responde `409 ITEM_REPLACED`.

> **Respostas do usuário (2026-12-18):** Q4 **B** (receber sem o fornecedor da compra) e Q6 **A** (Entrada nova antes do estorno, com a Revisão 1 da Inventory 54). Aplicadas no §6.1, §6.3 e nas decisões D2 e D5.

> **Revisão 1 (2026-12-18) — Compra e Pedido; entrega por fornecedor; "Não veio"; Concluir compra (design da Onda 2, usuário):**
> 1. **Vocabulário.** O que esta spec chamava de "pedido" é a **compra** (`CP-NNNN`, `/purchases`, `PURCHASE_*`; Purchasing 01 e 02 Revisão 1). **Pedido** é o grupo de um fornecedor dentro da compra (derivado, sem tabela).
> 2. **Recebimento por entrega de fornecedor** (frames 02 a 05, "Receber entrega"). Uma ação recebe **todos os insumos pendentes de um Pedido**, tudo ou nada, com data e hora (padrão agora), quem recebeu (o usuário logado) e uma confirmação. **Substitui** a rota por item `POST .../items/{id}/receive`, que **sai** (D12). Itens do mesmo Pedido só são recebidos juntos.
> 3. **"Não veio"** (caixa por item na entrega): o insumo **continua pendente** para uma próxima entrega, sem motivo. A linha lembra em qual entrega não veio (`missed_delivery_id`). O Pedido pode ter **várias entregas** (id de entrega, Purchasing 01 `purchase_deliveries`).
> 4. **Concluir compra** (frame 06): ação nova, `POST /purchases/{purchase_id}/close`, com motivo obrigatório. Cancela os insumos ainda pendentes (de **todos** os Pedidos, com esse motivo) e fecha a compra como Concluída, numa transação. "Cancelar compra" e "Concluir compra" valem para a **compra inteira** (usuário); os botões ficam no padrão do sistema e no fim da tela (spec de frontend).
> 5. **Cancelar recebimento** passa a ser só do item **recebido** (estorno, só admin, com senha). O item pendente não tem mais cancelamento próprio: sai pelo "Não veio" (volta numa próxima entrega) ou pelo "Concluir compra".
> 6. **Valor pago só em `total_value`** por insumo (o desenho não pede preço por unidade). A Entrada do `inventory` continua aceitando os dois; o `purchasing` manda o total.
> 7. **A tela precisa de:** data e hora da entrega e quem recebeu (`DeliveryOut`), o vendedor principal do fornecedor (Purchasing 02 Revisão 1) e, por linha pendente, "não veio na entrega de {data}" (`missed_delivery`).

---

## 1. Objetivo

Receber a compra **por entrega de fornecedor** (E-01): numa ação, o Pedido de um fornecedor (ou "Sem fornecedor") registra, para cada insumo pendente, a quantidade, a unidade ou fardo e o **valor total pago**, ou marca "Não veio"; cada insumo recebido grava **uma Entrada** no estoque pelo contrato do `inventory`, com origem `purchasing` e o código da compra (decisões 5 e 15). Quantidade menor que a pedida conta como **Recebido**, com a diferença visível (Q-03); o que não veio fica pendente para uma próxima entrega. **Cancelar o recebimento** de um insumo recebido o estorna (só admin, com senha; E-04, decisão 16). **Corrigir o valor** é estorno mais Entrada nova, com motivo, só admin, e o vínculo entre os dois fica na tabela de recebimento (E-03, decisão 17). A compra **conclui** quando nenhum insumo está pendente (E-02) ou pelo **Concluir compra**, que cancela os pendentes com um motivo.

## 2. Escopo

**Dentro do escopo**
- `POST /purchases/{purchase_id}/deliveries`, `POST .../items/{purchase_item_id}/cancel-receipt`, `POST .../items/{purchase_item_id}/correct` e `POST /purchases/{purchase_id}/close`.
- Conclusão automática da compra; "Recebendo" na exibição (Purchasing 02 §6.1).
- `orders[]` com entregas e totais, e os campos de recebimento no `PurchaseOut` (§5).
- Transação única por ação, ordem de travas e idempotência (§6.4).

**Fora do escopo**
- Análise de preços da compra concluída (decisão 21) e o valor comprado da Visão Geral (decisão 20): Onda 3, que lê `purchase_receipts` (os recebimentos `reversed` e os itens cancelados ficam de fora, Q-07).
- Estorno direto em Movimentações de uma linha `purchasing`: continua recusado (Inventory 54 §4.2).
- Receber com **outro** fornecedor: não existe (Q4 B; a entrega só aceita o fornecedor do Pedido ou nenhum).
- Receber insumo de **outro Pedido** na mesma entrega, e receber só parte dos pendentes de um Pedido sem marcar "Não veio": não existem (D11).
- Cancelar um insumo pendente isolado: não existe mais (Revisão 1, item 5).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/receipts.py` | criar | As quatro rotas (§4) |
| `backend/src/modules/purchasing/schemas/receipts.py` | criar | Corpos, `ReceiptOut` e `DeliveryOut` (§5) |
| `backend/src/modules/purchasing/schemas/purchases.py` | alterar | `PurchaseItemOut`, `SupplierOrderOut` e `PurchaseOut` ganham os campos de recebimento (§5) |
| `backend/src/modules/purchasing/services/receipts.py` | criar | Entrega, cancelar recebimento, corrigir, concluir compra (§6) |
| `backend/src/modules/purchasing/services/purchase_reads.py` | alterar | Recebimentos e entregas no detalhe (duas consultas a mais, fixas) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Recebimentos e entregas da compra, recebimento ativo do item |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.5 |
| `backend/src/modules/purchasing/README.md` | alterar | `routers/receipts.py`, `services/receipts.py` |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_receipts_router)` |
| `backend/tests/modules/purchasing/test_deliveries.py` | criar | Casos 01 a 21 |
| `backend/tests/modules/purchasing/test_receipt_corrections.py` | criar | Casos 22 a 41 (inclui Concluir compra) |
| `backend/tests/modules/purchasing/test_receipts_concurrency.py` | criar | Casos 42 a 51 (`committed_company`) |
| `backend/tests/modules/purchasing/test_purchases_lifecycle.py` | alterar | Caso 46 da Purchasing 02 passa a montar o recebimento pela rota de entrega |

Conferido no código e nas specs (2026-12-18; Revisão 1 reconferida):
- `post_purchase_entry(session, ctx, payload: PurchaseRequest, *, reference)` e `reverse_purchase_entry(session, ctx, movement_id, *, reference, reason)` (Inventory 54 §6.5): sem `commit`; travam o insumo, depois o fornecedor (`FOR SHARE`) e o vínculo; recusas de negócio sobem como `AppError` do `inventory` (mesmos códigos e `field` da rota de movimentações); o contrato **não** confere papel nem senha (54 D5).
- `PurchaseRequest` está no `public.py` (54). Os decimais usam `DecimalText`: o `purchasing` monta o request com `model_validate` e os números em texto (`format(value, "f")`), já validados pelas mesmas regras no próprio schema (`_shared/2026-12-02-decimal-text-rejects-validated-decimal.md`).
- `auth.public.verify_user_password` é a conferência de senha do estorno (Auth 16; `inventory/services/movements.py:349`), com `422 INVALID_PASSWORD` e `field=password`, e o `commit` leva o rehash transparente.
- `reverse_purchase_entry` devolve o preço do fornecedor só se o preço atual veio da Entrada estornada (`price_movement_id`, 54 §6.6). Ver §6.3 (Q6 A).
- A entrega chama `post_purchase_entry` uma vez por insumo recebido, na mesma transação, e **antes** trava todos os insumos de uma vez e por `id` com `inventory.public.lock_stock_items` (já público; trava um a um, em ordem de `id`, como todo escritor): sem isso, uma entrega de vários insumos e o Salvar do fornecedor (que trava os insumos por `id`, Inventory 52 rev. 1) poderiam travar em ciclo (§6.4).

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. Compra ou item de outra empresa, ou item de outra compra: `404`. Sucesso: `PurchaseOut` inteiro, já alterado (a tela redesenha a compra).

### 4.1. `POST /purchases/{purchase_id}/deliveries` — receber a entrega de um Pedido

`PurchasingContext` (admin e estoquista). Corpo `ReceiveDeliveryRequest`. `201 SuccessResponse[PurchaseOut]` (cria a entrega e um recebimento por insumo recebido).

### 4.2. `POST /purchases/{purchase_id}/items/{purchase_item_id}/cancel-receipt` — estornar um recebimento

`AdminContext` e senha. Corpo `CancelReceiptRequest` (`reason` e `password`). `200 SuccessResponse[PurchaseOut]`. Só item **recebido**: estorna a Entrada e o item fica Cancelado. Item pendente → `409 ITEM_NOT_RECEIVED`. O estoquista recebe `403 FORBIDDEN_ROLE`.

### 4.3. `POST /purchases/{purchase_id}/items/{purchase_item_id}/correct` — corrigir o valor

`AdminContext` (estoquista e cozinheiro `403 FORBIDDEN_ROLE`). Corpo `CorrectReceiptRequest`. `201 SuccessResponse[PurchaseOut]` (cria o recebimento novo, na mesma entrega do antigo).

### 4.4. `POST /purchases/{purchase_id}/close` — Concluir compra

`PurchasingContext` (admin e estoquista), sem senha. Corpo `ClosePurchaseRequest` (`reason`, 10 a 500 caracteres depois do `strip`). `200 SuccessResponse[PurchaseOut]` com `status="completed"`. Os insumos ainda pendentes, de todos os Pedidos, ficam `cancelled` com esse motivo; o que foi recebido não muda.

### 4.5. Erros

| Código | Status | `field` | Quando | Ações |
|--------|--------|---------|--------|-------|
| `PURCHASE_NOT_FOUND` | `404` | — | Compra inexistente ou de outra empresa | todas |
| `PURCHASE_ITEM_NOT_FOUND` | `404` | — | Item inexistente, de outra compra ou empresa | cancelar recebimento, corrigir |
| `PURCHASE_NOT_PLACED` | `409` | — | Rascunho ou cancelada; para a entrega e o Concluir, também a já Concluída | entrega, concluir, cancelar recebimento (cancelada), corrigir (rascunho e cancelada) |
| `DELIVERY_ITEMS_MISMATCH` (novo) | `409` | — | Os insumos `received` e `missed` não são exatamente os pendentes do Pedido (alguém recebeu antes, o Pedido mudou, insumo de outro Pedido) | entrega |
| `DELIVERY_EMPTY` (novo) | `422` | `received` | Todos marcados "Não veio": não há o que registrar | entrega |
| `PURCHASE_ITEM_CANCELLED` | `409` | — | Item com recebimento cancelado | cancelar recebimento, corrigir |
| `ITEM_NOT_RECEIVED` | `409` | — | Item pendente (não há Entrada a estornar ou corrigir) | cancelar recebimento, corrigir |
| `INVALID_PASSWORD` | `422` | `password` | Senha errada (texto do `inventory`) | cancelar recebimento, corrigir |
| `FORBIDDEN_ROLE` | `403` | — | Estoquista ou cozinheiro estornando ou corrigindo | cancelar recebimento, corrigir |
| Do `inventory`, sem tradução do código | `404`/`409`/`422` | ver abaixo | `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `PACKAGE_QUANTITY_NOT_EXACT`, `ITEM_INACTIVE`, `RECEIVED_AT_IN_FUTURE`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE`, `INSUFFICIENT_STOCK` (estorno com o saldo já baixado), `MOVEMENT_ALREADY_REVERSED` | entrega, cancelar recebimento, corrigir |
| `VALIDATION_ERROR` | `422` | caminho | Formato (§5) | todas |

`ITEM_ALREADY_RECEIVED` **sai** (não há mais receber item a item; a segunda entrega do mesmo Pedido volta `DELIVERY_ITEMS_MISMATCH`). `PASSWORD_REQUIRED` **sai**: a senha é obrigatória no corpo (`422 VALIDATION_ERROR`, `field=password`).

**`field` dos erros do `inventory` na entrega:** o `purchasing` troca o caminho do corpo da Entrada pelo desta rota, pelo índice `i` do insumo em `received`: `quantity`, `unit` e `package_id` → `received.{i}.quantity|unit|package_id`; `ITEM_INACTIVE` e `SUPPLIER_NOT_LINKED` → `received.{i}.purchase_item_id`; `RECEIVED_AT_IN_FUTURE` → `received_at`; `SUPPLIER_INACTIVE` → `supplier_id`. Para na primeira recusa, na ordem de `received`.

Mensagens novas (texto de tela, aguardam o design):
- `PURCHASE_ITEM_NOT_FOUND`: "Insumo da compra não encontrado."
- `PURCHASE_NOT_PLACED`: "Esta compra não está aguardando recebimento."
- `DELIVERY_ITEMS_MISMATCH`: "Os insumos pendentes deste fornecedor mudaram. Recarregue a compra e confira a entrega."
- `DELIVERY_EMPTY`: "Marque ao menos um insumo como recebido. Se nada chegou, não registre a entrega."
- `PURCHASE_ITEM_CANCELLED`: "O recebimento deste insumo foi cancelado."
- `ITEM_NOT_RECEIVED`: "Este insumo ainda não foi recebido."

## 5. Schemas

### 5.1. Entrada (`schemas/receipts.py`)

```python
class DeliveredItem(BaseModel):
    """A line that arrived. The rules of the inventory Entrada (PurchaseRequest), repeated so that the error
    comes out with this route's field names; the inventory checks again with the item locked."""

    model_config = ConfigDict(extra="forbid")

    purchase_item_id: uuid.UUID
    quantity: ReceiptQuantity  # > 0, 3 places; whole in g/ml and in packages; may differ from the ordered one
    unit: Unit | None = None
    package_id: uuid.UUID | None = None  # exactly one of unit and package_id; may differ from the purchase line
    total_value: Money  # R$ paid for the line, > 0, 2 places (the only form of price the screen asks, decision 15)


class ReceiveDeliveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier_id: uuid.UUID | None = None  # the Pedido that arrived; null = "Sem fornecedor"
    received: list[DeliveredItem]  # the lines that came
    missed: list[uuid.UUID] = []  # purchase_item_id of the lines marked "Não veio": stay pending
    received_at: AwareDatetime | None = None  # when it arrived; default now; never in the future
    notes: Notes = None  # <= 500, goes to every Entrada of the delivery
    # Q4 B: receive without the supplier of the Pedido (unlinked or inactivated after the purchase, or the goods
    # came from elsewhere). Every Entrada of the delivery has no supplier and no price changes
    without_supplier: bool = False
    # validator: a purchase_item_id appears once across received and missed; at most PURCHASE_ITEMS_MAX in total


class CancelReceiptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason  # 10 to 500 after strip (decision 16)
    # As typed, never stripped; repr=False keeps it out of logs
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] = Field(repr=False)


class CorrectReceiptRequest(BaseModel):
    """Same fields as DeliveredItem (without purchase_item_id, which is in the path), plus the reason and the password."""

    model_config = ConfigDict(extra="forbid")

    quantity: ReceiptQuantity
    unit: Unit | None = None
    package_id: uuid.UUID | None = None
    total_value: Money
    received_at: AwareDatetime | None = None  # default: the received_at of the receipt being corrected (the delivery stays coherent)
    notes: Notes = None
    without_supplier: bool = False
    reason: Reason  # decision 17
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] = Field(repr=False)


class ClosePurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason  # 10 to 500 after strip: copied to every cancelled line
```

`PASSWORD_MAX_LENGTH` vem de `core.validators.password`.

### 5.2. Saída

```python
class MovementRefOut(BaseModel):
    id: uuid.UUID
    code: str  # "MV-..."


class ReceiptOut(BaseModel):
    id: uuid.UUID
    delivery_id: uuid.UUID  # the delivery it belongs to (Revisão 1)
    status: ReceiptStatus  # "active" | "reversed"
    movement: MovementRefOut  # the Entrada
    quantity: Decimal  # as typed, 3 places
    unit: Unit | None
    package: PackageRefOut | None
    quantity_display: Decimal  # display unit of the item, 3 places
    total_value: Decimal  # R$ paid, 2 places
    unit_price: Decimal  # R$ per display unit, 4 places
    supplier: SupplierRefOut | None  # null when received without supplier
    received_at: datetime
    received_by_name: str
    created_at: datetime
    reversed_at: datetime | None
    reversed_by_name: str | None
    reversal_reason: str | None
    reversal_movement: MovementRefOut | None
    replaces_receipt_id: uuid.UUID | None  # a correction points to the receipt it replaced (decision 17)


class DeliveryOut(BaseModel):
    """One delivery of a Pedido: "Entrega de 18/12/2026 às 14:40 por Marina Lopes · 2 insumos" (Revisão 1)."""

    id: uuid.UUID
    received_at: datetime
    received_by_name: str
    created_at: datetime
    received_count: int  # lines with an active receipt in this delivery
    received_total: Decimal  # R$, 2 places: sum of the active receipts


class MissedDeliveryOut(BaseModel):
    id: uuid.UUID
    received_at: datetime  # "não veio na entrega de 18/12"
```

`PurchaseItemOut` (Purchasing 02) ganha:

```python
    receipt: ReceiptOut | None  # the active one
    receipts: list[ReceiptOut]  # every receipt of the line, oldest first: the correction trail
    received_quantity_display: Decimal | None  # of the active receipt, display unit
    difference_display: Decimal | None  # ordered - received, display unit; > 0 = less than ordered (Q-03)
    missed_delivery: MissedDeliveryOut | None  # pending line that did not come in a delivery
```

`SupplierOrderOut` (Purchasing 02 §5) ganha `received_total: Decimal` (soma dos recebimentos ativos do Pedido, 2 casas; item cancelado fora, Q-07) e `deliveries: list[DeliveryOut]` (as entregas do Pedido, da mais antiga para a mais nova; a entrega cujos recebimentos foram todos estornados aparece com `received_count=0`).

`PurchaseOut` ganha `received_total: Decimal` (soma dos recebimentos ativos, 2 casas; item cancelado fora, Q-07) e `active_receipts: int` (a tela habilita "Cancelar compra" só com zero).

## 6. Especificação técnica

### 6.1. Receber a entrega (`receipts.receive_delivery`)

1. Compra com trava (`FOR NO KEY UPDATE` + `populate_existing`) → `404`; `PURCHASE_NOT_PLACED` (status diferente de `placed`).
2. O Pedido: as linhas `pending` com `supplier_id` igual ao do corpo (`null` = sem fornecedor). `received` e `missed` têm de cobrir **exatamente** esse conjunto → senão `409 DELIVERY_ITEMS_MISMATCH` (inclui insumo de outro Pedido, já recebido ou desconhecido). `received` vazio → `422 DELIVERY_EMPTY`.
3. Cria a entrega: `supplier_id` e `supplier_name` (cópia da linha), `received_at` efetivo (agora, se não veio), `received_by_name = ctx.name`.
4. `inventory.public.lock_stock_items(session, ctx, item_ids)` dos insumos de `received`, **por `id`** (§6.4). Depois, dentro de `session.begin_nested()` e **na mesma ordem por `item_id`**, para cada insumo de `received`: `post_purchase_entry` com `PurchaseRequest` montado do corpo (`item_id` da linha; `supplier_id` da linha, ou `None` com `without_supplier=true`; custo `total_value`) e `StockReference(origin=PURCHASING, id=purchase.id, code=purchase.code)`. Recusa do `inventory` sobe com o `field` trocado (§4.5) e o savepoint desfaz tudo o que foi preparado, inclusive a entrega (`_shared/2026-10-29`).
5. Grava um recebimento `active` por insumo, com a cópia da Entrada (`PostedPurchase`: `movement_id`, `code`, `quantity`, `total_value`, `unit_cost`, `supplier_id`), do corpo (como digitado, fardo com nome e fator, `received_at` efetivo), `delivery_id` e `received_by_name = ctx.name`. Linha → `received`, `missed_delivery_id = null`.
6. Para cada insumo de `missed`: `missed_delivery_id = delivery.id` (continua `pending`; um "Não veio" anterior é substituído pelo desta entrega).
7. Se nenhuma linha da compra está `pending`: compra → `completed`, `completed_at = now` (E-02).
8. `updated_at = now` da compra → `commit`.

Quantidade maior que a pedida também é aceita (a diferença fica negativa).

Sem fornecedor (Q4 B): `without_supplier=true` vale para a entrega inteira, sempre, não só depois de uma recusa. As linhas do Pedido continuam com o fornecedor original (T-02), a entrega guarda o fornecedor do Pedido, cada recebimento grava `supplier_id = null` e a tela mostra "Recebido sem fornecedor". Pedido "Sem fornecedor" ignora o campo. Uso típico: a entrega volta `SUPPLIER_NOT_LINKED` ou `SUPPLIER_INACTIVE` e a tela oferece duas saídas, ir a Fornecedores ou "Receber sem fornecedor".

### 6.2. Cancelar recebimento (`receipts.cancel_receipt`)

Papel (`AdminContext`; estoquista `403 FORBIDDEN_ROLE`) → senha (`verify_user_password`, **antes** de travar: não segura trava durante o hash; `422 INVALID_PASSWORD`) → trava a compra e a linha → `PURCHASE_NOT_PLACED` (aceita `placed` e `completed`) → `PURCHASE_ITEM_CANCELLED` → `ITEM_NOT_RECEIVED` (item pendente) → em `begin_nested()`: `reverse_purchase_entry(movement_id do recebimento ativo, reference=..., reason=motivo)` → recebimento `reversed` com `reversed_*` e `reversal_movement_*` → linha `cancelled` com `cancelled_*` e o motivo → conclusão (§6.1, 7) → `commit` (com o rehash da senha). O item cancelado sai do valor comprado e da análise (decisão 16, Q-07): `received_total` só soma ativos.

### 6.3. Corrigir (`receipts.correct_receipt`, decisão 17)

1. Senha (antes de travar) → trava → `PURCHASE_NOT_PLACED` (aceita `placed` e `completed`) → `PURCHASE_ITEM_CANCELLED` → `ITEM_NOT_RECEIVED`.
2. Em `begin_nested()`, **nesta ordem**: `post_purchase_entry` da Entrada nova (corpo da correção; fornecedor da linha, ou nenhum com `without_supplier=true`; insumo travado por `lock_stock_items`, §6.4) **e depois** `reverse_purchase_entry` da Entrada antiga, com o motivo.
3. Recebimento antigo → `reversed` (com a linha de estorno); recebimento novo `active` com `replaces_receipt_id = antigo.id` e o **mesmo** `delivery_id` do antigo (`received_at` padrão: o do antigo). A linha continua `received`; a compra não muda de status.
4. `commit`.

Por que a Entrada nova vem antes: o estorno exige saldo (`INSUFFICIENT_STOCK`, 54 caso 28). Uma correção de valor costuma chegar dias depois, quando a contagem já baixou parte do que entrou; estornando primeiro, a correção seria recusada. Com a Entrada nova antes, o saldo cobre o estorno sempre que a quantidade nova for pelo menos a parte já consumida.

Efeito no preço do fornecedor: a Entrada nova grava o preço novo; o estorno da antiga não o devolve, porque o preço atual já veio da nova (54 §6.6). **Exceção** resolvida pela Q6 A: se o custo unitário novo for **igual** ao antigo (correção só da quantidade), a 54 não grava nada (`apply_price`, "mesmo valor não muda nada"), o `price_movement_id` continua sendo o da Entrada antiga, e o estorno devolve o preço **anterior** ao recebimento. A [Revisão 1 da Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) resolve: Entrada com o mesmo custo passa a ser a dona do preço (`price_movement_id`), sem histórico novo, e o estorno da antiga não mexe no preço.

### 6.3a. Concluir compra (`receipts.close_purchase`)

1. Trava a compra → `PURCHASE_NOT_PLACED` (só `placed`; uma Concluída já não tem pendente).
2. Toda linha `pending`, de qualquer Pedido, → `cancelled` com `cancelled_at = now`, `cancelled_by`, `cancelled_by_name` e `cancel_reason = reason` (sem espaços nas pontas); `missed_delivery_id` volta a `null` (o `CHECK` só aceita em `pending`). Sem Entrada, sem estorno, sem senha.
3. Compra → `completed`, `completed_at = now`, `updated_at = now` → `commit`.

Os recebimentos ativos não mudam. Uma compra concluída sem nada recebido (todos cancelados) fecha com `received_total="0.00"`; quem quer desfazer a compra usa "Cancelar compra" (Purchasing 02 §4.6).

### 6.4. Concorrência, travas e idempotência

- **Ordem das travas:** compra (`FOR NO KEY UPDATE`) → insumos (**todos de uma vez, por `id`**, `inventory.public.lock_stock_items`) → fornecedor (`FOR SHARE`) → vínculo (`FOR NO KEY UPDATE`), sendo as três últimas as da Entrada da Onda 1 (Inventory 53 §6.2.5 e 54 D4), na mesma ordem. Só os casos de uso do `purchasing` travam a compra, e nenhum fluxo trava insumo e depois a compra: não há ciclo com a Entrada manual, o Salvar do fornecedor nem a validação da contagem (que trava insumos e nunca a compra). Travar a compra primeiro também evita ler a linha sem trava para descobrir o insumo e conferir de novo depois.
- **Por que travar os insumos em lote (Revisão 1):** a entrega grava várias Entradas na mesma transação. Sem a trava em lote por `id`, ela seguraria o insumo A e o fornecedor (`FOR SHARE`) e só depois pediria o B, enquanto o Salvar do fornecedor, que travou o B e pede o fornecedor (`FOR NO KEY UPDATE`), esperaria o A: ciclo. Com todos os insumos travados por `id` antes de qualquer outra trava, as duas transações seguem a mesma ordem. As Entradas são gravadas na mesma ordem por `item_id`.
- `FOR NO KEY UPDATE` na compra não bloqueia o `FOR KEY SHARE` que o `INSERT` do recebimento e da entrega pedem na linha-mãe (`_shared/2026-12-12`).
- **Idempotência:** a segunda entrega do mesmo Pedido espera a trava da compra e já não encontra os mesmos pendentes → `409 DELIVERY_ITEMS_MISMATCH`, sem segunda Entrada. Rede de segurança: `uq_purchase_receipts_active_item` (Purchasing 01); `IntegrityError` nele → `409 DELIVERY_ITEMS_MISMATCH`.
- **Atomicidade:** entrega, Entradas, estorno, recebimentos, linhas e compra no mesmo `commit`; qualquer recusa desfaz tudo (casos 20 e 37).
- Senha conferida fora da trava; a decisão de papel e estado é refeita depois de travar.

### 6.5. Leituras

O detalhe (`GET /purchases/{purchase_id}`) lê os recebimentos e as entregas da compra em duas consultas (`(company_id, purchase_id)`), sempre cinco consultas no total (compra, linhas, fornecedores do Purchasing 02 §6.7a, recebimentos e entregas). `unit_price` por unidade de exibição = `unit_cost × factor_to_base(unit)`, 4 casas. As entregas entram em `orders[].deliveries` pelo `supplier_id` da entrega; `missed_delivery` da linha pelo `missed_delivery_id`.

### 6.6. Logs

`purchase_delivery_created` (`delivery_id`, `received_count`, `missed_count`), `purchase_receipt_cancelled`, `purchase_receipt_corrected`, `purchase_closed` (`cancelled_items`), `purchase_receipt_password_rejected`: `purchase_id`, `purchase_item_id`, `receipt_id`, `movement_id` quando houver. Nunca valores, motivo ou senha.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um recebimento ativo por item; quantidade menor ou maior aceita | Decisão 15 e Q-03 ("Recebido, com a diferença visível") |
| D2 | O fornecedor da Entrada é o do Pedido, ou nenhum (`without_supplier`, na entrega inteira) | **Q4 B (usuário, 2026-12-18):** fornecedor desvinculado ou inativado depois da compra não trava o recebimento. Sem trocar por outro fornecedor: a linha guarda o da compra (T-02) e a Entrada continua validando o vínculo quando há fornecedor (decisão 7) |
| D3 | "Cancelar recebimento" é só do item recebido (estorna); o pendente sai por "Não veio" ou por Concluir compra | **Revisão 1 (design):** "Não veio" deixa o item pendente para a próxima entrega, e a decisão 16 (item cancelado sai do valor comprado) fica com o estorno e com o Concluir compra |
| D4 | Estornar é só do admin, com senha; entrega e Concluir compra são de admin e estoquista | Decisão 3 e T-01 |
| D5 | Correção grava a Entrada nova antes do estorno | Saldo (§6.3); **Q6 A (usuário, 2026-12-18)**, com a Revisão 1 da Inventory 54 |
| D6 | Vínculo da correção em `replaces_receipt_id`, a trilha inteira em `receipts`; a correção fica na entrega do recebimento antigo | Decisão 17 (o livro não muda); a entrega continua mostrando a data em que chegou |
| D7 | Concluída aceita correção e cancelamento de recebido; não volta a Feita | E-03 vale depois de concluir (a análise de preços lê o valor corrigido); a compra segue sem pendente |
| D8 | Erros do `inventory` sobem sem tradução do código, com o `field` do caminho desta rota | Mesma mensagem da Entrada manual (54 D6); a tela marca a linha certa |
| D9 | Ação devolve o `PurchaseOut` inteiro | O status da compra pode mudar (conclusão); evita uma leitura a mais na tela |
| D10 | Ordem de travas compra → insumos (em lote, por `id`) → fornecedor → vínculo | §6.4; diverge da sugestão "insumos → ... → compra" do prompt da série com o motivo registrado |
| D11 | Entrega por Pedido, tudo ou nada, cobrindo todos os pendentes do fornecedor (recebidos ou "Não veio") | **Revisão 1 (design, usuário):** "itens de um mesmo fornecedor só são recebidos juntos", com uma confirmação; cobrir o conjunto exato evita entrega parcial por tela velha |
| D12 | A rota por item `.../receive` e o cancelamento do pendente saem | Revisão 1: a tela não recebe item a item; sem tela, sem rota (YAGNI) |
| D13 | O valor pago entra só como `total_value` | Revisão 1: o desenho pede o valor total pago por insumo |
| D14 | Pedido derivado: sem tabela de Pedido; a entrega é a única tabela nova | Decisão do usuário (2026-12-18); ver Purchasing 01 D9 |
| D15 | Concluir compra cancela os pendentes de todos os Pedidos com um motivo, sem senha | Revisão 1 (design, frame 06) e usuário: vale para a compra inteira; cancelar pendente não mexe no estoque |

> **Revisão 2 (2026-12-19) — implementação:** (1) **Divergência registrada e resolvida sem parar:** a Revisão 1 da Inventory 54 (a Entrada com o mesmo custo toma o preço, caso 31 desta spec) constava como aplicada, mas o código não a tinha. Foi implementada aqui (`apply_price(take_ownership)` e `record_entry_price`, em `inventory`, fora do §3), com o caso 38 da 54; é a mudança prevista e aprovada (Q6 A). (2) Os tipos de saída (`ReceiptOut`, `DeliveryOut`, `MissedDeliveryOut`, `MovementRefOut`) ficam em `schemas/purchases.py`, junto de `PurchaseItemOut`, para não criar import circular; `schemas/receipts.py` tem só os pedidos. (3) A trilha de correção ordena por `created_at` e, no empate (mesma transação), pelo recebimento que substitui vir depois. (4) Caso 49: no lugar da validação da contagem, que exigiria montar uma contagem inteira, o outro escritor do insumo é uma Perda manual (também trava o insumo). (5) Caso 28: um estorno nunca tira a compra de Concluída e uma compra Feita sempre tem pendente, então o teste confere que ela continua Concluída. (6) Prova de concorrência: sem o `FOR NO KEY UPDATE` os casos 44 e 50 falham; o 42 passa mesmo assim, pela rede do índice único (`DELIVERY_ITEMS_MISMATCH`). (7) Fora do §3, apoio: `purchase_helpers.py`, fixture `order_world`, caso 46 da Purchasing 02 reescrito pela rota de entrega.

## 8. Ajustes em outras specs e docs (ao concluir)

- [Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md): Revisão 1 (aplicada em 2026-12-18, Q6 A) — Entrada com o mesmo custo passa a ser a dona do preço. Implementada na própria Inventory 54, antes desta.
- [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) Revisão 1: `get_supplier_summaries` no `public.py` (a trava em lote `lock_stock_items` já é pública).
- [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md): `PurchaseOut` e `PurchaseItemOut` com os campos de recebimento; o caso 46 passa a usar a rota de entrega.
- `docs/purchasing/SUMMARY.md`, `CHANGELOG.md`; [índice](../README.md) com as rotas.

## 9. Critérios de aceite

- [x] Entrega grava uma Entrada por insumo, com origem `purchasing`, `reference_code = CP-NNNN`, fornecedor e preço atualizado; "Não veio" deixa o item pendente (casos 01 a 09).
- [x] Conclusão automática, "Recebendo" e Pedido derivado (casos 04, 10 e 11).
- [x] Recusas de estado, de conjunto, papel e do `inventory`, com o `field` desta rota (casos 12 a 21).
- [x] Cancelar recebimento e corrigir com estorno vinculado, senha e papéis (casos 22 a 37).
- [x] Concluir compra cancela só os pendentes, com o motivo (casos 38 a 41).
- [x] Tudo ou nada (casos 20 e 37); cancelar a compra depois de estornar tudo (caso 36).
- [x] Concorrência sem `500`, sem `DeadlockDetected` e sem Entrada dobrada (casos 42 a 51).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

### `test_deliveries.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Entrega do Pedido do fornecedor F com 2 insumos (2 kg por R$ 70,00; 1 cx por R$ 50,00) | `201`; linhas `received`; uma entrega com `received_by_name` e `received_at`; dois recebimentos `active` com o mesmo `delivery_id`; no livro, duas Entradas `purchase` com `origin=purchasing`, `reference_code="CP-0001"`, `supplier_id=F`, a mesma data do fato |
| 02 | Preço do F depois do 01 | `35.0000` / kg e o da caixa, origem `entry` (Inventory 54) |
| 03 | Entrega com um insumo "Não veio" | O recebido `received`; o outro `pending` com `missed_delivery` da entrega; `orders[F].status="partial"`; compra `placed`, `receiving=true`; só uma Entrada |
| 04 | Segunda entrega com o insumo que faltava | `received`, `missed_delivery=null`; compra `completed` se era o último; o Pedido com duas entregas em `deliveries`, `status="delivered"` |
| 05 | Segunda entrega marcando o mesmo insumo "Não veio" de novo | `missed_delivery` é a segunda entrega |
| 06 | Pedido "Sem fornecedor" (`supplier_id=null`) | Entradas sem fornecedor; nenhum preço muda; `delivery.supplier_id` nulo |
| 07 | Receber por fardo diferente da da compra (pedida em kg, recebida em caixa) | `201`; `quantity_display` pela fardo |
| 08 | Receber 1,5 kg de 2 kg; 2,5 kg de 2 kg | `received`; `difference_display="0.500"`; `"-0.500"` |
| 09 | `received_at` ontem às 23h em `-03:00`; sem `received_at` | Entradas com essa data do fato e `ReceiptOut.received_at` no mesmo instante; sem o campo, agora |
| 10 | Último pendente da compra recebido; um de dois Pedidos entregue | Compra `completed`, `completed_at`; `status="placed"`, `receiving=true` |
| 11 | `orders[]` depois de entregas | `received_total` do Pedido e da compra; `DeliveryOut.received_count` e `received_total` certos |
| 12 | `received` + `missed` sem cobrir um pendente do Pedido; com insumo de outro Pedido; com insumo já recebido | `409 DELIVERY_ITEMS_MISMATCH`; nada gravado |
| 13 | Todos marcados "Não veio" | `422 DELIVERY_EMPTY`, `field=received`; nada gravado |
| 14 | `total_value` ausente, 0 ou negativo; quantidade 0; `unit_price` no corpo; mesmo insumo em `received` e `missed` | `422 VALIDATION_ERROR` com o caminho (`received.0.total_value`) |
| 15 | Entrega de compra em rascunho, cancelada ou concluída | `409 PURCHASE_NOT_PLACED` |
| 16 | Segunda entrega do mesmo Pedido já entregue | `409 DELIVERY_ITEMS_MISMATCH`; uma Entrada só por insumo |
| 17 | Fornecedor do Pedido inativado depois da compra | `409 SUPPLIER_INACTIVE`, `field=supplier_id`; nada gravado (nem a entrega). De novo com `without_supplier=true`: `201`, Entradas sem fornecedor, preço do fornecedor igual, linhas com o fornecedor original, `receipt.supplier=null`, `delivery.supplier_id=F` |
| 18 | Fornecedor desvinculado de **um** insumo | `422 SUPPLIER_NOT_LINKED`, `field=received.{i}.purchase_item_id`; nada gravado de nenhum insumo; com `without_supplier=true`, `201` |
| 19 | Insumo inativado depois da compra; `received_at` no futuro; unidade incompatível; fardo inativa | `409 ITEM_INACTIVE` (`received.{i}.purchase_item_id`); `422 RECEIVED_AT_IN_FUTURE` (`received_at`); `422 UNIT_NOT_ALLOWED` (`received.{i}.unit`); `409 PACKAGE_INACTIVE` (`received.{i}.package_id`) |
| 20 | Entrega de 3 insumos com erro no terceiro | Nada gravado: nem as duas primeiras Entradas, nem a entrega, nem os recebimentos, nem `missed_delivery_id` |
| 21 | Cozinheiro; compra da empresa B | `403 FORBIDDEN_ROLE`; `404 PURCHASE_NOT_FOUND` |

### `test_receipt_corrections.py`

| # | Caso | Esperado |
|---|------|----------|
| 22 | Admin estorna item recebido com senha | `200`; Estorno no livro com origem e referência da compra; recebimento `reversed` com `reversal_movement`; linha `cancelled`; `received_total` sem ele |
| 23 | Estoquista estorna | `403 FORBIDDEN_ROLE` |
| 24 | Sem senha; senha errada; motivo curto | `422 VALIDATION_ERROR` (`password`); `422 INVALID_PASSWORD` (`password`); `422` (`reason`); nada gravado |
| 25 | Preço do fornecedor depois do 22 (o preço veio dessa Entrada) | Volta ao anterior (54 D10) |
| 26 | Estorno com o saldo já baixado pela contagem | `409 INSUFFICIENT_STOCK`; nada gravado |
| 27 | Estornar item pendente; item já cancelado | `409 ITEM_NOT_RECEIVED`; `409 PURCHASE_ITEM_CANCELLED` |
| 28 | Estornar o último recebido de uma compra sem outro pendente | Compra `completed` (E-02) |
| 29 | Admin corrige R$ 70,00 → R$ 64,00 (mesma quantidade) | `201`; dois recebimentos: o antigo `reversed`, o novo `active` com `replaces_receipt_id` e o **mesmo** `delivery_id`; no livro, Entrada nova e depois o estorno da antiga |
| 30 | Preço do fornecedor depois do 29 | R$ 32,00/kg (o novo) |
| 31 | Corrigir só a quantidade com o mesmo custo unitário | O preço do fornecedor continua o do recebimento (Revisão 1 da 54); sem histórico novo |
| 32 | Corrigir com a contagem já tendo baixado 1,5 kg de 2 kg | `201` (a Entrada nova cobre o estorno) |
| 33 | Corrigir item pendente; item cancelado | `409 ITEM_NOT_RECEIVED`; `409 PURCHASE_ITEM_CANCELLED` |
| 34 | Estoquista corrige | `403 FORBIDDEN_ROLE` |
| 35 | Corrigir numa compra Concluída | `201`; compra continua `completed` |
| 36 | Compra com um recebido: cancelar a compra; estornar o recebido; cancelar a compra | `409 PURCHASE_HAS_RECEIPTS`; `200`; `200` (decisão 18) |
| 37 | Correção com `received_at` no futuro (falha na Entrada nova); estorno com falha no estorno | Nada gravado: recebimento, linha, compra e livro como antes |
| 38 | Concluir compra com 2 pendentes de dois fornecedores e um Pedido já entregue | `200`; os pendentes `cancelled` com o motivo e o nome; recebimentos intactos; `status="completed"`, `completed_at`; `orders[].status`: `cancelled` ou `delivered` conforme o caso |
| 39 | Concluir com `missed_delivery` num pendente | O pendente fica `cancelled` e `missed_delivery=null` |
| 40 | Concluir sem nada recebido | `200`, `received_total="0.00"` |
| 41 | Concluir: motivo de 9 caracteres; compra em rascunho, cancelada ou já concluída; cozinheiro | `422`; `409 PURCHASE_NOT_PLACED`; `403 FORBIDDEN_ROLE` |

### `test_receipts_concurrency.py` (`committed_company`, provado com as travas desligadas)

| # | Caso | Esperado |
|---|------|----------|
| 42 | Duas entregas do mesmo Pedido ao mesmo tempo | Uma `201`, outra `409 DELIVERY_ITEMS_MISMATCH`; uma Entrada por insumo |
| 43 | Entregas de dois Pedidos diferentes ao mesmo tempo, os últimos pendentes | As duas `201`; compra `completed` uma vez |
| 44 | Entrega × cancelar a compra | Ou recebe e o cancelamento recebe `409 PURCHASE_HAS_RECEIPTS`, ou cancela e a entrega recebe `409 PURCHASE_NOT_PLACED` |
| 45 | Entrega × Entrada manual do mesmo insumo com o mesmo fornecedor | Sem `DeadlockDetected`; duas Entradas; o preço final é o da última |
| 46 | Entrega × Salvar do fornecedor que inativa o fornecedor do Pedido | Ou recebe e a inativação vem depois, ou `409 SUPPLIER_INACTIVE`; nunca `500` |
| 47 | Entrega com os insumos A e B × Salvar do fornecedor com `items` só no B | Sem `DeadlockDetected` (travas em lote por `id`, §6.4); as duas terminam |
| 48 | Duas correções do mesmo item ao mesmo tempo | Serializadas pela trava da compra: as duas `201`, a segunda corrige a primeira (cadeia `replaces_receipt_id`); um recebimento ativo só, nenhuma Entrada sem estorno sobrando |
| 49 | Correção × validação da contagem que baixa o mesmo insumo | Sem `DeadlockDetected`; saldo final coerente com as duas |
| 50 | Concluir compra × entrega do mesmo Pedido | Ou conclui primeiro (a entrega recebe `409 PURCHASE_NOT_PLACED`) ou recebe primeiro (o Concluir cancela só o que sobrou); nunca `500` |
| 51 | Concluir compra × estorno de um recebido | Serializados pela trava da compra; compra `completed` uma vez |
