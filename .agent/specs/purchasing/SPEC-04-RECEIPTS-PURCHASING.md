# Purchasing 04 — Recebimento por item, cancelamento de recebimento e correção de valor

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (aprovada em 2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 02](./SPEC-02-ORDERS-DRAFTS-PURCHASING.md) (pedido Feito); [Inventory 54](../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (`post_purchase_entry`, `reverse_purchase_entry`) |
| Bloqueia     | Spec de frontend do Recebimento (fase 4); Análise de preços (Onda 3) |
| Referência   | [Acordo](../../docs/purchasing/ACORDO.md) decisões 3, 5, 12, 15, 16, 17 e 18; [V2](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) E-01 a E-04, P-06, T-01 a T-03, §10, Q-03 e Q-07; [Transactions 04](../transactions/completed/SPEC-04-REVERSAL-TRANSACTIONS.md) (estorno com senha). Sem frame |

> **Respostas do usuário (2026-12-18):** Q4 **B** (receber sem o fornecedor do pedido) e Q6 **A** (Entrada nova antes do estorno, com a Revisão 1 da Inventory 54). Aplicadas no §5.1, §6.1, §6.3 e nas decisões D2 e D5.

---

## 1. Objetivo

Receber o pedido **item a item** (E-01): quantidade, unidade ou embalagem e preço pago; cada aceite grava **uma Entrada** no estoque pelo contrato do `inventory`, com origem `purchasing` e o código do pedido (decisões 5 e 15). Quantidade menor que a pedida conta como **Recebido**, com a diferença visível (Q-03). **Cancelar o recebimento** de um item exige motivo (E-04, decisão 16): do item pendente, porque não veio; do item recebido, estornando a Entrada (só admin, com senha). **Corrigir o valor** é estorno mais Entrada nova, com motivo, só admin, e o vínculo entre os dois fica na tabela de recebimento (E-03, decisão 17). O pedido **conclui** quando nenhum item está pendente (E-02).

## 2. Escopo

**Dentro do escopo**
- `POST /orders/{order_id}/items/{order_item_id}/receive`, `/cancel-receipt` e `/correct`.
- Conclusão automática do pedido; "Recebendo" na exibição (Purchasing 02 §6.1).
- Campos de recebimento no `OrderOut` (§5).
- Transação única por ação, ordem de travas e idempotência (§6.4).

**Fora do escopo**
- Análise de preços do pedido concluído (decisão 21) e o valor comprado da Visão Geral (decisão 20): Onda 3, que lê `purchase_order_receipts` (os recebimentos `reversed` e os itens cancelados ficam de fora, Q-07).
- Estorno direto em Movimentações de uma linha `purchasing`: continua recusado (Inventory 54 §4.2).
- Receber com **outro** fornecedor: não existe (Q4 B; o recebimento só aceita o fornecedor da linha ou nenhum).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/receipts.py` | criar | As três rotas (§4) |
| `backend/src/modules/purchasing/schemas/receipts.py` | criar | Corpos e `ReceiptOut` (§5) |
| `backend/src/modules/purchasing/schemas/orders.py` | alterar | `OrderItemOut` e `OrderOut` ganham os campos de recebimento (§5) |
| `backend/src/modules/purchasing/services/receipts.py` | criar | Receber, cancelar recebimento, corrigir, concluir (§6) |
| `backend/src/modules/purchasing/services/order_reads.py` | alterar | Recebimentos no detalhe (uma consulta a mais, fixa) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Recebimentos do pedido, recebimento ativo do item |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.4 |
| `backend/src/modules/purchasing/README.md` | alterar | `routers/receipts.py`, `services/receipts.py` |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_receipts_router)` |
| `backend/tests/modules/purchasing/test_receipts.py` | criar | Casos 01 a 22 |
| `backend/tests/modules/purchasing/test_receipt_corrections.py` | criar | Casos 23 a 38 |
| `backend/tests/modules/purchasing/test_receipts_concurrency.py` | criar | Casos 39 a 45 (`committed_company`) |
| `backend/tests/modules/purchasing/test_orders_lifecycle.py` | alterar | Caso 46 da Purchasing 02 passa a montar o recebimento pela rota |

Conferido no código e nas specs (2026-12-18):
- `post_purchase_entry(session, ctx, payload: PurchaseRequest, *, reference)` e `reverse_purchase_entry(session, ctx, movement_id, *, reference, reason)` (Inventory 54 §6.5): sem `commit`; travam o insumo, depois o fornecedor (`FOR SHARE`) e o vínculo; recusas de negócio sobem como `AppError` do `inventory` (mesmos códigos e `field` da rota de movimentações); o contrato **não** confere papel nem senha (54 D5).
- `PurchaseRequest` está no `public.py` (54). Os decimais usam `DecimalText`: o `purchasing` monta o request com `model_validate` e os números em texto (`format(value, "f")`), já validados pelas mesmas regras no próprio schema (`_shared/2026-12-02-decimal-text-rejects-validated-decimal.md`).
- `auth.public.verify_user_password` é a conferência de senha do estorno (Auth 16; `inventory/services/movements.py:349`), com `422 INVALID_PASSWORD` e `field=password`, e o `commit` leva o rehash transparente.
- `reverse_purchase_entry` devolve o preço do fornecedor só se o preço atual veio da Entrada estornada (`price_movement_id`, 54 §6.6). Ver §6.3 (Q6 A).

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. Pedido ou item de outra empresa, ou item de outro pedido: `404`. Sucesso: `OrderOut` inteiro, já alterado (a tela redesenha o pedido).

### 4.1. `POST /orders/{order_id}/items/{order_item_id}/receive`

`PurchasingContext` (admin e estoquista). Corpo `ReceiveItemRequest`. `201 SuccessResponse[OrderOut]` (cria o recebimento).

### 4.2. `POST /orders/{order_id}/items/{order_item_id}/cancel-receipt`

`PurchasingContext`. Corpo `CancelReceiptRequest` (`reason`; `password` só para item recebido). `200 SuccessResponse[OrderOut]`.

- Item **pendente** → Cancelado (não veio). Admin e estoquista; `password` ignorada.
- Item **recebido** → estorna a Entrada e o item fica Cancelado. **Só admin** (`403 FORBIDDEN_ROLE` para o estoquista) e **com senha**.

### 4.3. `POST /orders/{order_id}/items/{order_item_id}/correct`

`AdminContext` (estoquista e cozinheiro `403 FORBIDDEN_ROLE`). Corpo `CorrectReceiptRequest` (o do recebimento mais `reason` e `password`). `201 SuccessResponse[OrderOut]` (cria o recebimento novo).

### 4.4. Erros

| Código | Status | `field` | Quando | Ações |
|--------|--------|---------|--------|-------|
| `ORDER_NOT_FOUND` | `404` | — | Pedido inexistente ou de outra empresa | todas |
| `ORDER_ITEM_NOT_FOUND` | `404` | — | Item inexistente, de outro pedido ou empresa | todas |
| `ORDER_NOT_PLACED` | `409` | — | Rascunho ou cancelado | todas |
| `ITEM_ALREADY_RECEIVED` | `409` | — | Item já recebido | receber |
| `ORDER_ITEM_CANCELLED` | `409` | — | Item com recebimento cancelado | todas |
| `ITEM_NOT_RECEIVED` | `409` | — | Item pendente (não há Entrada a corrigir) | corrigir |
| `PASSWORD_REQUIRED` | `422` | `password` | Item recebido sem `password` | cancelar recebimento |
| `INVALID_PASSWORD` | `422` | `password` | Senha errada (texto do `inventory`) | cancelar recebido, corrigir |
| `FORBIDDEN_ROLE` | `403` | — | Estoquista cancelando recebido; estoquista ou cozinheiro corrigindo | cancelar recebido, corrigir |
| Do `inventory`, sem tradução | `404`/`409`/`422` | o do `inventory` | `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `PACKAGE_QUANTITY_NOT_EXACT`, `ITEM_INACTIVE`, `RECEIVED_AT_IN_FUTURE`, `SUPPLIER_NOT_LINKED` e `SUPPLIER_INACTIVE` (`field=supplier_id`, o fornecedor do item), `INSUFFICIENT_STOCK` (estorno com o saldo já baixado), `MOVEMENT_ALREADY_REVERSED` | receber, cancelar recebido, corrigir |
| `VALIDATION_ERROR` | `422` | caminho | Formato (§5) | todas |

Mensagens novas (texto de tela, aguardam o design):
- `ORDER_ITEM_NOT_FOUND`: "Insumo do pedido não encontrado."
- `ORDER_NOT_PLACED`: "Este pedido não está aguardando recebimento."
- `ITEM_ALREADY_RECEIVED`: "Este insumo já foi recebido. Para mudar o valor, use Corrigir."
- `ORDER_ITEM_CANCELLED`: "O recebimento deste insumo foi cancelado."
- `ITEM_NOT_RECEIVED`: "Este insumo ainda não foi recebido."
- `PASSWORD_REQUIRED`: "Informe sua senha para estornar o recebimento."

## 5. Schemas

### 5.1. Entrada (`schemas/receipts.py`)

```python
class ReceiptCost(BaseModel):  # as the inventory's InitialCostRequest (not public): exactly one
    model_config = ConfigDict(extra="forbid")

    total_value: Money | None = None  # > 0, 2 places
    unit_price: UnitPrice | None = None  # > 0, 4 places, per typed unit or per package


class ReceiveItemRequest(BaseModel):
    """E-01. The rules of the inventory Entrada (PurchaseRequest), repeated so that the error comes out
    with this route's field names; the inventory checks again with the item locked."""

    model_config = ConfigDict(extra="forbid")

    quantity: ReceiptQuantity  # > 0, 3 places; whole in g/ml and in packages
    unit: Unit | None = None
    package_id: uuid.UUID | None = None  # exactly one of unit and package_id; may differ from the order line
    cost: ReceiptCost  # the price paid (decision 15)
    received_at: AwareDatetime | None = None  # when it arrived; default now; never in the future
    notes: Notes = None  # <= 500, goes to the Entrada
    # Q4 B: receive without the supplier of the order line (it was unlinked or inactivated after the
    # order, or the goods came from elsewhere). The Entrada has no supplier and no price changes
    without_supplier: bool = False


class CancelReceiptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason  # 10 to 500 after strip (decision 16)
    # As typed, never stripped; repr=False keeps it out of logs. Required only for a received item
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] | None = Field(None, repr=False)


class CorrectReceiptRequest(ReceiveItemRequest):
    reason: Reason  # decision 17
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] = Field(repr=False)
```

`PASSWORD_MAX_LENGTH` vem de `core.validators.password`.

### 5.2. Saída

```python
class MovementRefOut(BaseModel):
    id: uuid.UUID
    code: str  # "MV-..."


class ReceiptOut(BaseModel):
    id: uuid.UUID
    status: ReceiptStatus  # "active" | "reversed"
    movement: MovementRefOut  # the Entrada
    quantity: Decimal  # as typed, 3 places
    unit: Unit | None
    package: PackageRefOut | None
    quantity_display: Decimal  # display unit of the item, 3 places
    total_value: Decimal  # R$ paid, 2 places
    unit_price: Decimal  # R$ per display unit, 4 places
    supplier: SupplierRefOut | None
    received_at: datetime
    received_by_name: str
    created_at: datetime
    reversed_at: datetime | None
    reversed_by_name: str | None
    reversal_reason: str | None
    reversal_movement: MovementRefOut | None
    replaces_receipt_id: uuid.UUID | None  # a correction points to the receipt it replaced (decision 17)
```

`OrderItemOut` (Purchasing 02) ganha:

```python
    receipt: ReceiptOut | None  # the active one
    receipts: list[ReceiptOut]  # every receipt of the line, oldest first: the correction trail
    received_quantity_display: Decimal | None  # of the active receipt, display unit
    difference_display: Decimal | None  # ordered - received, display unit; > 0 = less than ordered (Q-03)
```

`OrderOut` ganha `received_total: Decimal` (soma dos recebimentos ativos, 2 casas; item cancelado fora, Q-07) e `active_receipts: int` (a tela habilita "Cancelar pedido" só com zero).

## 6. Especificação técnica

### 6.1. Receber (`receipts.receive_item`)

1. Pedido com trava (`FOR NO KEY UPDATE` + `populate_existing`) → `404`; linha do pedido (`404`).
2. `ORDER_NOT_PLACED` (status diferente de `placed`; um Concluído não tem item pendente) → `ORDER_ITEM_CANCELLED` → `ITEM_ALREADY_RECEIVED`.
3. Dentro de `session.begin_nested()`: `post_purchase_entry` com `PurchaseRequest` montado do corpo (`item_id` da linha; `supplier_id` da linha, ou `None` com `without_supplier=true`) e `StockReference(origin=PURCHASING, id=order.id, code=order.code)`. Recusa do `inventory` sobe como está e o savepoint desfaz o que foi preparado (`_shared/2026-10-29`).
4. Grava o recebimento `active` com a cópia da Entrada (`PostedPurchase`: `movement_id`, `code`, `quantity`, `total_value`, `unit_cost`, `supplier_id`) e do corpo (como digitado, embalagem com nome e fator, `received_at` efetivo), `received_by_name = ctx.name`.
5. Linha → `received`. Se nenhuma linha está `pending`: pedido → `completed`, `completed_at = now` (E-02).
6. `updated_at = now` do pedido → `commit`.

Quantidade maior que a pedida também é aceita (a diferença fica negativa).

Sem fornecedor (Q4 B): `without_supplier=true` vale sempre, não só depois de uma recusa. A linha do pedido continua com o fornecedor original (T-02); o recebimento grava `supplier_id = null` e a tela mostra "Recebido sem fornecedor". Linha que já não tem fornecedor ignora o campo. Uso típico: o "Receber" volta `SUPPLIER_NOT_LINKED` ou `SUPPLIER_INACTIVE` e a tela oferece duas saídas, ir a Fornecedores ou "Receber sem fornecedor".

### 6.2. Cancelar recebimento (`receipts.cancel_receipt`)

- **Pendente:** trava → recusas de estado → linha `cancelled` com `cancelled_*` e o motivo → conclusão (§6.1, 5) → `commit`.
- **Recebido:** papel (`ctx.role` admin, senão `403 FORBIDDEN_ROLE`) → `PASSWORD_REQUIRED` → senha (`verify_user_password`, **antes** de travar: não segura trava durante o hash) → trava e recusas de estado → em `begin_nested()`: `reverse_purchase_entry(movement_id do recebimento ativo, reference=..., reason=motivo)` → recebimento `reversed` com `reversed_*` e `reversal_movement_*` → linha `cancelled` → `commit` (com o rehash da senha).
- O item cancelado sai do valor comprado e da análise (decisão 16, Q-07): `received_total` só soma ativos.

### 6.3. Corrigir (`receipts.correct_receipt`, decisão 17)

1. Senha (antes de travar) → trava → `ORDER_NOT_PLACED` (aceita `placed` e `completed`) → `ORDER_ITEM_CANCELLED` → `ITEM_NOT_RECEIVED`.
2. Em `begin_nested()`, **nesta ordem**: `post_purchase_entry` da Entrada nova (corpo do pedido de correção; fornecedor da linha, ou nenhum com `without_supplier=true`) **e depois** `reverse_purchase_entry` da Entrada antiga, com o motivo.
3. Recebimento antigo → `reversed` (com a linha de estorno); recebimento novo `active` com `replaces_receipt_id = antigo.id`. A linha continua `received`; o pedido não muda de status.
4. `commit`.

Por que a Entrada nova vem antes: o estorno exige saldo (`INSUFFICIENT_STOCK`, 54 caso 28). Uma correção de valor costuma chegar dias depois, quando a contagem já baixou parte do que entrou; estornando primeiro, a correção seria recusada. Com a Entrada nova antes, o saldo cobre o estorno sempre que a quantidade nova for pelo menos a parte já consumida.

Efeito no preço do fornecedor: a Entrada nova grava o preço novo; o estorno da antiga não o devolve, porque o preço atual já veio da nova (54 §6.6). **Exceção** resolvida pela Q6 A: se o custo unitário novo for **igual** ao antigo (correção só da quantidade), a 54 não grava nada (`apply_price`, "mesmo valor não muda nada"), o `price_movement_id` continua sendo o da Entrada antiga, e o estorno devolve o preço **anterior** ao recebimento. A [Revisão 1 da Inventory 54](../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) resolve: Entrada com o mesmo custo passa a ser a dona do preço (`price_movement_id`), sem histórico novo, e o estorno da antiga não mexe no preço.

### 6.4. Concorrência, travas e idempotência

- **Ordem das travas:** pedido (`FOR NO KEY UPDATE`) → insumo → fornecedor (`FOR SHARE`) → vínculo (`FOR NO KEY UPDATE`), sendo as três últimas as da Entrada da Onda 1 (Inventory 53 §6.2.5 e 54 D4), na mesma ordem. Só os casos de uso do `purchasing` travam o pedido, e nenhum fluxo trava insumo e depois pedido: não há ciclo com a Entrada manual, o Salvar do fornecedor nem a validação da contagem (que trava insumos e nunca pedido). Travar o pedido primeiro também evita ler a linha sem trava para descobrir o insumo e conferir de novo depois.
- `FOR NO KEY UPDATE` no pedido não bloqueia o `FOR KEY SHARE` que o `INSERT` do recebimento pede na linha-mãe (`_shared/2026-12-12`).
- **Idempotência:** o segundo "Receber" do mesmo item espera a trava do pedido e encontra a linha `received` → `409 ITEM_ALREADY_RECEIVED`, sem segunda Entrada. Rede de segurança: `uq_purchase_order_receipts_active_item` (Purchasing 01); `IntegrityError` nele → `409 ITEM_ALREADY_RECEIVED`.
- **Atomicidade:** Entrada, estorno, recebimento, linha e pedido no mesmo `commit`; qualquer recusa desfaz tudo (caso 37).
- Senha conferida fora da trava; a decisão de papel e estado é refeita depois de travar.

### 6.5. Leituras

O detalhe (`GET /orders/{order_id}`) lê os recebimentos do pedido numa consulta (`(company_id, order_id)`), sempre três consultas no total. `unit_price` por unidade de exibição = `unit_cost × factor_to_base(unit)`, 4 casas.

### 6.6. Logs

`purchase_receipt_created`, `purchase_receipt_cancelled` (com `reversed: bool`), `purchase_receipt_corrected`, `purchase_receipt_password_rejected`: `order_id`, `order_item_id`, `receipt_id`, `movement_id`. Nunca valores, motivo ou senha.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um recebimento ativo por item; quantidade menor ou maior aceita | Decisão 15 e Q-03 ("Recebido, com a diferença visível") |
| D2 | O fornecedor da Entrada é o da linha do pedido, ou nenhum (`without_supplier`) | **Q4 B (usuário, 2026-12-18):** fornecedor desvinculado ou inativado depois do pedido não trava o recebimento. Sem trocar por outro fornecedor: a linha guarda o do pedido (T-02) e a Entrada continua validando o vínculo quando há fornecedor (decisão 7) |
| D3 | "Cancelar recebimento" serve ao item pendente (não veio) e ao recebido (estorna) | E-04 e V2 §12 ("como fechar o item que nunca chega"); decisão 18 pede um jeito de estornar sem Entrada nova para cancelar o pedido |
| D4 | Estornar é só do admin, com senha; cancelar item pendente é de admin e estoquista | Decisão 3 e T-01 |
| D5 | Correção grava a Entrada nova antes do estorno | Saldo (§6.3); **Q6 A (usuário, 2026-12-18)**, com a Revisão 1 da Inventory 54 |
| D6 | Vínculo da correção em `replaces_receipt_id`, a trilha inteira em `receipts` | Decisão 17 (o livro não muda) |
| D7 | Concluído aceita correção e cancelamento de recebido; não volta a Feito | E-03 vale depois de concluir (a análise de preços lê o valor corrigido); o pedido segue sem pendente |
| D8 | Erros do `inventory` sobem sem tradução | Mesma mensagem da Entrada manual (54 D6); o `field` aponta para o corpo desta rota, com os mesmos nomes |
| D9 | Ação devolve o `OrderOut` inteiro | O status do pedido pode mudar (conclusão); evita uma leitura a mais na tela |
| D10 | Ordem de travas pedido → insumo → fornecedor → vínculo | §6.4; diverge da sugestão "insumos → ... → pedido" do prompt da série com o motivo registrado |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Inventory 54](../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md): Revisão 1 (aplicada em 2026-12-18, Q6 A) — Entrada com o mesmo custo passa a ser a dona do preço. Implementada na própria Inventory 54, antes desta.
- [Purchasing 02](./SPEC-02-ORDERS-DRAFTS-PURCHASING.md): revisão — `OrderOut` e `OrderItemOut` com os campos de recebimento; o caso 46 passa a usar a rota.
- `docs/purchasing/SUMMARY.md`, `CHANGELOG.md`; [índice](./README.md) com as rotas.

## 9. Critérios de aceite

- [ ] Receber grava uma Entrada com origem `purchasing`, `reference_code = PD-NNNN`, fornecedor e preço atualizado (casos 01 a 08).
- [ ] Conclusão automática e "Recebendo" (casos 09 a 12).
- [ ] Recusas de estado, papel e do `inventory` (casos 13 a 22).
- [ ] Cancelar recebimento (pendente e recebido) e corrigir com estorno vinculado, senha e papéis (casos 23 a 36).
- [ ] Tudo ou nada (caso 37); cancelar pedido depois de estornar tudo (caso 38).
- [ ] Concorrência sem `500`, sem `DeadlockDetected` e sem Entrada dobrada (casos 39 a 45).
- [ ] Suíte completa do backend verde.

## 10. Casos de teste

### `test_receipts.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Receber 2 kg a R$ 70,00 (total) do item com fornecedor F | `201`; linha `received`; `receipt.movement.code` `MV-...`; no livro: `purchase`, `origin=purchasing`, `reference_code="PD-0001"`, `supplier_id=F` |
| 02 | Preço do F depois do 01 | `35.0000` / kg, origem `entry` (Inventory 54) |
| 03 | Receber por embalagem diferente da do pedido (pedido em kg, recebido em caixa) | `201`; `quantity_display` pela embalagem |
| 04 | Receber 1,5 kg de 2 kg pedidos | `received`; `difference_display="0.500"` |
| 05 | Receber 2,5 kg de 2 kg | `difference_display="-0.500"` |
| 06 | `received_at` ontem às 23h em `-03:00` | Entrada com essa data do fato; `ReceiptOut.received_at` no mesmo instante |
| 07 | Linha sem fornecedor | Entrada sem fornecedor; nenhum preço muda |
| 08 | `unit_price` em vez de `total_value` | `total_value` calculado pelo `inventory`; `unit_price` de saída por unidade de exibição |
| 09 | Receber o último item pendente | Pedido `completed`, `completed_at` |
| 10 | Receber um de dois itens | `status="placed"`, `receiving=true` |
| 11 | Cancelar o pendente que sobrou | Pedido `completed` (E-02) |
| 12 | Todos os itens cancelados sem receber | Pedido `completed`, `received_total="0.00"` |
| 13 | Receber em rascunho ou cancelado | `409 ORDER_NOT_PLACED` |
| 14 | Receber item já recebido | `409 ITEM_ALREADY_RECEIVED` |
| 15 | Receber item cancelado | `409 ORDER_ITEM_CANCELLED` |
| 16 | Item de outro pedido; pedido da empresa B | `404 ORDER_ITEM_NOT_FOUND`; `404 ORDER_NOT_FOUND` |
| 17 | Fornecedor do item inativado depois do pedido | `409 SUPPLIER_INACTIVE`, `field=supplier_id`; nada gravado. De novo com `without_supplier=true`: `201`, Entrada sem fornecedor, preço do fornecedor igual, linha ainda com o fornecedor original, `receipt.supplier=null` |
| 18 | Fornecedor desvinculado depois do pedido | `422 SUPPLIER_NOT_LINKED`; nada gravado; com `without_supplier=true`, `201` como no 17 |
| 19 | Insumo inativado depois do pedido | `409 ITEM_INACTIVE` |
| 20 | `received_at` no futuro; unidade incompatível; embalagem inativa | `422 RECEIVED_AT_IN_FUTURE`; `422 UNIT_NOT_ALLOWED`; `409 PACKAGE_INACTIVE` |
| 21 | Corpo com `total_value` e `unit_price`; quantidade 0 | `422 VALIDATION_ERROR` |
| 22 | Cozinheiro | `403 FORBIDDEN_ROLE` |

### `test_receipt_corrections.py`

| # | Caso | Esperado |
|---|------|----------|
| 23 | Estoquista cancela item pendente com motivo | `200`; linha `cancelled` com motivo e nome; sem linha no livro |
| 24 | Motivo curto | `422` |
| 25 | Estoquista cancela item recebido | `403 FORBIDDEN_ROLE` |
| 26 | Admin cancela recebido sem senha; com senha errada | `422 PASSWORD_REQUIRED`; `422 INVALID_PASSWORD` (`field=password`), nada gravado |
| 27 | Admin cancela recebido com senha | Estorno no livro com origem e referência do pedido; recebimento `reversed` com `reversal_movement`; linha `cancelled`; `received_total` sem ele |
| 28 | Preço do fornecedor depois do 27 (o preço veio dessa Entrada) | Volta ao anterior (54 D10) |
| 29 | Cancelar recebido com o saldo já baixado pela contagem | `409 INSUFFICIENT_STOCK`; nada gravado |
| 30 | Admin corrige R$ 70,00 → R$ 64,00 (mesma quantidade) | `201`; dois recebimentos: o antigo `reversed`, o novo `active` com `replaces_receipt_id`; no livro, Entrada nova e depois o estorno da antiga |
| 31 | Preço do fornecedor depois do 30 | R$ 32,00/kg (o novo) |
| 32 | Corrigir só a quantidade com o mesmo custo unitário | O preço do fornecedor continua o do recebimento (Revisão 1 da 54); sem histórico novo |
| 33 | Corrigir com a contagem já tendo baixado 1,5 kg de 2 kg | `201` (a Entrada nova cobre o estorno) |
| 34 | Corrigir item pendente; item cancelado | `409 ITEM_NOT_RECEIVED`; `409 ORDER_ITEM_CANCELLED` |
| 35 | Estoquista corrige | `403 FORBIDDEN_ROLE` |
| 36 | Corrigir num pedido Concluído | `201`; pedido continua `completed` |
| 37 | Correção com `received_at` no futuro (falha na Entrada nova); cancelar com falha no estorno | Nada gravado: recebimento, linha, pedido e livro como antes |
| 38 | Pedido com um recebido: cancelar pedido; estornar o recebido; cancelar pedido | `409 ORDER_HAS_RECEIPTS`; `200`; `200` (decisão 18) |

### `test_receipts_concurrency.py` (`committed_company`, provado com as travas desligadas)

| # | Caso | Esperado |
|---|------|----------|
| 39 | Dois "Receber" do mesmo item | Um `201`, outro `409 ITEM_ALREADY_RECEIVED`; uma Entrada só |
| 40 | "Receber" de dois itens diferentes, os últimos pendentes | Os dois `201`; pedido `completed` uma vez |
| 41 | "Receber" × cancelar o pedido | Ou recebe e o cancelamento recebe `409 ORDER_HAS_RECEIPTS`, ou cancela e o recebimento recebe `409 ORDER_NOT_PLACED` |
| 42 | "Receber" × Entrada manual do mesmo insumo com o mesmo fornecedor | Sem `DeadlockDetected`; duas Entradas; o preço final é o da última |
| 43 | "Receber" × Salvar do fornecedor que inativa o fornecedor do item | Ou recebe e a inativação vem depois, ou `409 SUPPLIER_INACTIVE`; nunca `500` |
| 44 | Duas correções do mesmo item ao mesmo tempo | Serializadas pela trava do pedido: as duas `201`, a segunda corrige a primeira (cadeia `replaces_receipt_id`); um recebimento ativo só, nenhuma Entrada sem estorno sobrando |
| 45 | Correção × validação da contagem que baixa o mesmo insumo | Sem `DeadlockDetected`; saldo final coerente com as duas |
