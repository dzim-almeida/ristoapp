# Purchasing 04 — Entrega por fornecedor, cancelamento de recebimento, correção de valor e Concluir compra

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (compra Feita e `orders[]`); [Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (`post_purchase_entry`, `reverse_purchase_entry`); [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) Revisão 1 (`get_supplier_summaries`) |
| Bloqueia     | Frontend de "Receber compra"; Análise de preços (Onda 3) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 5, 12, 15, 16, 17, 18 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) E-01 a E-04, P-06, T-01 a T-03, §10, Q-03, Q-07; [Transactions 04](../../transactions/completed/SPEC-04-REVERSAL-TRANSACTIONS.md) (estorno com senha); frames "Pedidos 02 a 06" ([LINKS](../../../docs/purchasing/figma/LINKS.md)) |

> **Revisão 3 (2026-12-23) — Troca de unidade ([Purchasing 20](./SPEC-20-ITEM-REPLACEMENT-PURCHASING.md)):** a primeira instrução das escritas é a trava de vínculos (`hold_item_references`, [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2), antes de qualquer outra trava. Nas que pedem senha, vem logo depois dela. Cancelar ou corrigir o recebimento de um insumo que trocou de unidade responde `409 ITEM_REPLACED`.

> **Respostas do usuário (2026-12-18):** Q4 **B** (receber sem o fornecedor da compra) e Q6 **A** (Entrada nova antes do estorno, com a Revisão 1 da Inventory 54). Aplicadas em §6.1, §6.3, D2 e D5.
>
> **Revisão 1 (2026-12-18) — Compra e Pedido; entrega por fornecedor; "Não veio"; Concluir compra:** (1) "pedido" é a **compra** (`CP-NNNN`, `/purchases`, `PURCHASE_*`); **Pedido** é o grupo de um fornecedor (derivado). (2) **Recebimento por entrega de fornecedor:** uma ação recebe **todos os pendentes de um Pedido**, tudo ou nada, com data e hora (padrão agora), quem recebeu e uma confirmação; **substitui** a rota por item `POST .../items/{id}/receive` (D12). (3) **"Não veio"** (por item): continua pendente para uma próxima entrega, sem motivo; a linha guarda a entrega (`missed_delivery_id`); o Pedido pode ter **várias entregas**. (4) **Concluir compra** (`POST .../close`, motivo obrigatório): cancela os pendentes de **todos** os Pedidos e fecha como Concluída, numa transação; "Cancelar compra" e "Concluir compra" valem para a compra inteira. (5) **Cancelar recebimento** é só do item **recebido** (estorno, admin, senha); o pendente sai pelo "Não veio" ou pelo Concluir. (6) **Valor pago só em `total_value`**. (7) A tela precisa de `DeliveryOut` (data, hora, quem recebeu), vendedor principal (Purchasing 02 Rev. 1) e `missed_delivery` por linha pendente.

## 1. Objetivo

Receber a compra **por entrega de fornecedor** (E-01): numa ação, o Pedido de um fornecedor (ou "Sem fornecedor") registra, por insumo pendente, quantidade, unidade ou fardo e **valor total pago**, ou marca "Não veio"; cada recebido grava **uma Entrada** pelo contrato do `inventory`, origem `purchasing` e código da compra (decisões 5 e 15). Quantidade menor que a pedida conta como **Recebido**, com a diferença visível (Q-03). **Cancelar o recebimento** estorna (só admin, com senha; E-04, decisão 16). **Corrigir o valor** é estorno mais Entrada nova, com motivo, só admin, com vínculo na tabela de recebimento (E-03, decisão 17). A compra **conclui** quando nenhum insumo está pendente (E-02) ou pelo **Concluir compra**.

## 2. Escopo

**Dentro:** `POST /purchases/{purchase_id}/deliveries`, `POST .../items/{purchase_item_id}/cancel-receipt`, `POST .../items/{purchase_item_id}/correct`, `POST /purchases/{purchase_id}/close`; conclusão automática; "Recebendo" (Purchasing 02 §6.1); `orders[]` com entregas e totais e campos de recebimento no `PurchaseOut`; transação única por ação, ordem de travas e idempotência (§6.4).

**Fora:** Análise de preços (decisão 21) e valor comprado da Visão Geral (decisão 20): Onda 3, que lê `purchase_receipts` (recebimentos `reversed` e itens cancelados ficam de fora, Q-07); estorno direto em Movimentações de linha `purchasing` (recusado, Inventory 54 §4.2); receber com **outro** fornecedor (Q4 B: só o do Pedido ou nenhum); receber insumo de **outro Pedido** na mesma entrega ou só parte dos pendentes sem "Não veio" (D11); cancelar insumo pendente isolado (Revisão 1, item 5).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/receipts.py` | criar | As quatro rotas (§4) |
| `backend/src/modules/purchasing/schemas/receipts.py` | criar | Corpos (§5) |
| `backend/src/modules/purchasing/schemas/purchases.py` | alterar | `PurchaseItemOut`, `SupplierOrderOut`, `PurchaseOut` ganham campos de recebimento (§5.2) |
| `backend/src/modules/purchasing/services/receipts.py` | criar | Entrega, cancelar recebimento, corrigir, concluir (§6) |
| `backend/src/modules/purchasing/services/purchase_reads.py` | alterar | Recebimentos e entregas no detalhe (duas consultas fixas a mais) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Recebimentos e entregas da compra, recebimento ativo do item |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.5 |
| `backend/src/modules/purchasing/README.md` | alterar | `routers/receipts.py`, `services/receipts.py` |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_receipts_router)` |
| `backend/tests/modules/purchasing/test_deliveries.py` | criar | Casos 01 a 21 |
| `backend/tests/modules/purchasing/test_receipt_corrections.py` | criar | Casos 22 a 41 (inclui Concluir compra) |
| `backend/tests/modules/purchasing/test_receipts_concurrency.py` | criar | Casos 42 a 51 (`committed_company`) |
| `backend/tests/modules/purchasing/test_purchases_lifecycle.py` | alterar | Caso 46 da Purchasing 02 monta o recebimento pela rota de entrega |

Base existente: `post_purchase_entry(session, ctx, payload: PurchaseRequest, *, reference)` e `reverse_purchase_entry(session, ctx, movement_id, *, reference, reason)` (Inventory 54 §6.5): sem `commit`; travam insumo, fornecedor (`FOR SHARE`) e vínculo; recusas sobem como `AppError` do `inventory`; **não** conferem papel nem senha (54 D5). `PurchaseRequest` está no `public.py`; os decimais usam `DecimalText`: o `purchasing` monta o request com `model_validate` e números em texto (`format(value, "f")`, `_shared/2026-12-02`). `auth.public.verify_user_password` confere a senha (`422 INVALID_PASSWORD`, `field=password`; o `commit` leva o rehash). `reverse_purchase_entry` devolve o preço do fornecedor só se o preço atual veio da Entrada estornada (`price_movement_id`, 54 §6.6; ver §6.3).

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. Compra ou item de outra empresa, ou item de outra compra: `404`. Sucesso: `PurchaseOut` inteiro, já alterado.

- **4.1 `POST /purchases/{purchase_id}/deliveries`** — `PurchasingContext`; `ReceiveDeliveryRequest`; `201 SuccessResponse[PurchaseOut]` (cria a entrega e um recebimento por recebido).
- **4.2 `POST .../items/{purchase_item_id}/cancel-receipt`** — `AdminContext` e senha; `CancelReceiptRequest` (`reason`, `password`); `200`. Só item **recebido**: estorna a Entrada e o item fica Cancelado. Pendente → `409 ITEM_NOT_RECEIVED`; estoquista `403 FORBIDDEN_ROLE`.
- **4.3 `POST .../items/{purchase_item_id}/correct`** — `AdminContext` (estoquista e cozinheiro `403`); `CorrectReceiptRequest`; `201` (cria o recebimento novo, na mesma entrega do antigo).
- **4.4 `POST /purchases/{purchase_id}/close`** — `PurchasingContext`, sem senha; `ClosePurchaseRequest` (`reason`, 10 a 500 após `strip`); `200` com `status="completed"`. Pendentes de todos os Pedidos ficam `cancelled` com esse motivo; o recebido não muda.

### 4.5. Erros

| Código | Status | `field` | Quando | Ações |
|--------|--------|---------|--------|-------|
| `PURCHASE_NOT_FOUND` | `404` | — | Compra inexistente ou de outra empresa | todas |
| `PURCHASE_ITEM_NOT_FOUND` | `404` | — | Item inexistente, de outra compra ou empresa | cancelar recebimento, corrigir |
| `PURCHASE_NOT_PLACED` | `409` | — | Rascunho ou cancelada; na entrega e no Concluir, também a já Concluída | entrega, concluir, cancelar recebimento (cancelada), corrigir (rascunho e cancelada) |
| `DELIVERY_ITEMS_MISMATCH` (novo) | `409` | — | `received` e `missed` não são exatamente os pendentes do Pedido (recebido antes, Pedido mudou, insumo de outro Pedido) | entrega |
| `DELIVERY_EMPTY` (novo) | `422` | `received` | Todos "Não veio" | entrega |
| `PURCHASE_ITEM_CANCELLED` | `409` | — | Item com recebimento cancelado | cancelar recebimento, corrigir |
| `ITEM_NOT_RECEIVED` | `409` | — | Item pendente (sem Entrada) | cancelar recebimento, corrigir |
| `INVALID_PASSWORD` | `422` | `password` | Senha errada | cancelar recebimento, corrigir |
| `FORBIDDEN_ROLE` | `403` | — | Estoquista ou cozinheiro estornando ou corrigindo | cancelar recebimento, corrigir |
| Do `inventory`, código intacto | `404`/`409`/`422` | ver abaixo | `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `PACKAGE_QUANTITY_NOT_EXACT`, `ITEM_INACTIVE`, `RECEIVED_AT_IN_FUTURE`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE`, `INSUFFICIENT_STOCK` (estorno com saldo já baixado), `MOVEMENT_ALREADY_REVERSED` | entrega, cancelar recebimento, corrigir |
| `VALIDATION_ERROR` | `422` | caminho | Formato (§5) | todas |

`ITEM_ALREADY_RECEIVED` **sai** (a segunda entrega do mesmo Pedido volta `DELIVERY_ITEMS_MISMATCH`). `PASSWORD_REQUIRED` **sai** (senha ausente: `422 VALIDATION_ERROR`, `field=password`).

**`field` dos erros do `inventory` na entrega** (índice `i` do insumo em `received`): `quantity`, `unit`, `package_id` → `received.{i}.quantity|unit|package_id`; `ITEM_INACTIVE` e `SUPPLIER_NOT_LINKED` → `received.{i}.purchase_item_id`; `RECEIVED_AT_IN_FUTURE` → `received_at`; `SUPPLIER_INACTIVE` → `supplier_id`. Para na primeira recusa, na ordem de `received`.

Mensagens novas: `PURCHASE_ITEM_NOT_FOUND` "Insumo da compra não encontrado."; `PURCHASE_NOT_PLACED` "Esta compra não está aguardando recebimento."; `DELIVERY_ITEMS_MISMATCH` "Os insumos pendentes deste fornecedor mudaram. Recarregue a compra e confira a entrega."; `DELIVERY_EMPTY` "Marque ao menos um insumo como recebido. Se nada chegou, não registre a entrega."; `PURCHASE_ITEM_CANCELLED` "O recebimento deste insumo foi cancelado."; `ITEM_NOT_RECEIVED` "Este insumo ainda não foi recebido."

## 5. Schemas

### 5.1. Entrada (`schemas/receipts.py`; `extra="forbid"`)

- `DeliveredItem` (regras da Entrada do `inventory`, repetidas para o erro sair com os nomes de campo desta rota): `purchase_item_id`; `quantity: ReceiptQuantity` (> 0, 3 casas; inteira em g/ml e em fardo; pode diferir da pedida); `unit | None`, `package_id | None` (exatamente um; pode diferir da linha); `total_value: Money` (R$ pago, > 0, 2 casas; única forma de preço, decisão 15).
- `ReceiveDeliveryRequest`: `supplier_id | None` (o Pedido que chegou; `null` = "Sem fornecedor"); `received: list[DeliveredItem]`; `missed: list[uuid] = []` (linhas "Não veio": ficam pendentes); `received_at: AwareDatetime | None` (padrão agora; nunca no futuro); `notes` (≤ 500, vai para toda Entrada da entrega); `without_supplier: bool = False` (Q4 B: toda Entrada sem fornecedor e sem mudar preço). Validação: cada `purchase_item_id` uma vez entre `received` e `missed`; no máximo `PURCHASE_ITEMS_MAX` no total.
- `CancelReceiptRequest`: `reason` (10 a 500 após strip, decisão 16); `password` (como digitada, nunca com strip; `repr=False`; `PASSWORD_MAX_LENGTH` de `core.validators.password`).
- `CorrectReceiptRequest`: os campos de `DeliveredItem` sem `purchase_item_id` (vem no caminho) + `received_at` (padrão: o do recebimento corrigido), `notes`, `without_supplier`, `reason` (decisão 17), `password`.
- `ClosePurchaseRequest`: `reason` (10 a 500 após strip; copiado para toda linha cancelada).

### 5.2. Saída (em `schemas/purchases.py`, ver Revisão 2)

- `MovementRefOut`: `id`, `code` ("MV-...").
- `ReceiptOut`: `id`, `delivery_id`, `status` (`active` | `reversed`), `movement: MovementRefOut` (a Entrada), `quantity` (3 casas), `unit | None`, `package: PackageRefOut | None`, `quantity_display` (3), `total_value` (R$, 2), `unit_price` (R$/unidade de exibição, 4), `supplier: SupplierRefOut | None` (null se recebido sem fornecedor), `received_at`, `received_by_name`, `created_at`, `reversed_at`, `reversed_by_name`, `reversal_reason`, `reversal_movement: MovementRefOut | None`, `replaces_receipt_id | None` (decisão 17).
- `DeliveryOut` ("Entrega de 18/12/2026 às 14:40 por Marina Lopes · 2 insumos"): `id`, `received_at`, `received_by_name`, `created_at`, `received_count` (linhas com recebimento ativo na entrega), `received_total` (R$, 2 casas; soma dos ativos).
- `MissedDeliveryOut`: `id`, `received_at` ("não veio na entrega de 18/12").
- `PurchaseItemOut` ganha: `receipt: ReceiptOut | None` (o ativo), `receipts: list[ReceiptOut]` (todos, do mais antigo: trilha de correção), `received_quantity_display | None` (do ativo), `difference_display | None` (pedido − recebido; > 0 = menos que o pedido, Q-03), `missed_delivery: MissedDeliveryOut | None`.
- `SupplierOrderOut` ganha `received_total` (soma dos ativos do Pedido, 2 casas; cancelado fora, Q-07) e `deliveries: list[DeliveryOut]` (da mais antiga; entrega toda estornada aparece com `received_count=0`).
- `PurchaseOut` ganha `received_total` (soma dos ativos, 2 casas) e `active_receipts: int` (a tela habilita "Cancelar compra" só com zero).

## 6. Especificação técnica

### 6.1. Receber a entrega (`receipts.receive_delivery`)

1. Compra com trava (`FOR NO KEY UPDATE` + `populate_existing`) → `404`; `PURCHASE_NOT_PLACED` (status ≠ `placed`).
2. O Pedido = linhas `pending` com `supplier_id` igual ao do corpo (`null` = sem fornecedor). `received` e `missed` têm de cobrir **exatamente** esse conjunto → senão `409 DELIVERY_ITEMS_MISMATCH`. `received` vazio → `422 DELIVERY_EMPTY`.
3. Cria a entrega: `supplier_id`/`supplier_name` (cópia da linha), `received_at` efetivo (agora, se ausente), `received_by_name = ctx.name`.
4. `inventory.public.lock_stock_items(session, ctx, item_ids)` dos insumos de `received`, **por `id`** (§6.4). Depois, em `session.begin_nested()` e **na mesma ordem por `item_id`**, para cada recebido: `post_purchase_entry` com `PurchaseRequest` do corpo (`item_id` da linha; `supplier_id` da linha, ou `None` com `without_supplier=true`; custo `total_value`) e `StockReference(origin=PURCHASING, id=purchase.id, code=purchase.code)`. Recusa do `inventory` sobe com o `field` trocado (§4.5) e o savepoint desfaz tudo, inclusive a entrega.
5. Um recebimento `active` por insumo, com a cópia da Entrada (`PostedPurchase`: `movement_id`, `code`, `quantity`, `total_value`, `unit_cost`, `supplier_id`), do corpo (como digitado, fardo com nome e fator, `received_at`), `delivery_id` e `received_by_name`. Linha → `received`, `missed_delivery_id = null`.
6. Cada insumo de `missed`: `missed_delivery_id = delivery.id` (continua `pending`; um "Não veio" anterior é substituído).
7. Sem linha `pending`: compra → `completed`, `completed_at = now` (E-02).
8. `updated_at = now` → `commit`.

Quantidade maior que a pedida também é aceita. **Sem fornecedor (Q4 B):** `without_supplier=true` vale para a entrega inteira, sempre; as linhas continuam com o fornecedor original (T-02), a entrega guarda o fornecedor do Pedido, cada recebimento grava `supplier_id = null` ("Recebido sem fornecedor"); Pedido "Sem fornecedor" ignora o campo. Uso típico: a entrega volta `SUPPLIER_NOT_LINKED`/`SUPPLIER_INACTIVE` e a tela oferece Fornecedores ou "Receber sem fornecedor".

### 6.2. Cancelar recebimento (`receipts.cancel_receipt`)

Papel (`AdminContext`; estoquista `403`) → senha (`verify_user_password` **antes** de travar; `422 INVALID_PASSWORD`) → trava compra e linha → `PURCHASE_NOT_PLACED` (aceita `placed` e `completed`) → `PURCHASE_ITEM_CANCELLED` → `ITEM_NOT_RECEIVED` → em `begin_nested()`: `reverse_purchase_entry(movement_id do ativo, reference, reason)` → recebimento `reversed` com `reversed_*` e `reversal_movement_*` → linha `cancelled` com `cancelled_*` e o motivo → conclusão (§6.1, 7) → `commit` (com o rehash). O item cancelado sai do valor comprado e da análise (decisão 16, Q-07).

### 6.3. Corrigir (`receipts.correct_receipt`, decisão 17)

1. Senha (antes de travar) → trava → `PURCHASE_NOT_PLACED` (aceita `placed` e `completed`) → `PURCHASE_ITEM_CANCELLED` → `ITEM_NOT_RECEIVED`.
2. Em `begin_nested()`, **nesta ordem**: `post_purchase_entry` da Entrada nova (fornecedor da linha, ou nenhum com `without_supplier=true`; insumo travado por `lock_stock_items`) **e depois** `reverse_purchase_entry` da antiga, com o motivo.
3. Recebimento antigo → `reversed`; novo `active` com `replaces_receipt_id = antigo.id` e o **mesmo** `delivery_id` (`received_at` padrão: o do antigo). A linha continua `received`; a compra não muda de status. 4. `commit`.

Por que a Entrada nova vem antes: o estorno exige saldo (`INSUFFICIENT_STOCK`); a correção costuma chegar dias depois, quando a contagem já baixou parte do que entrou. **Preço do fornecedor:** a Entrada nova grava o preço novo e o estorno da antiga não o devolve (o preço atual veio da nova, 54 §6.6). **Exceção (Q6 A):** se o custo unitário novo é **igual** ao antigo, a 54 não grava nada e o estorno devolveria o preço anterior ao recebimento; a [Revisão 1 da Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) resolve: Entrada com o mesmo custo passa a ser a dona do preço (`price_movement_id`), sem histórico novo, e o estorno da antiga não mexe no preço.

### 6.3a. Concluir compra (`receipts.close_purchase`)

Trava → `PURCHASE_NOT_PLACED` (só `placed`) → toda linha `pending` de qualquer Pedido → `cancelled` (`cancelled_at = now`, `cancelled_by`, `cancelled_by_name`, `cancel_reason = reason` sem espaços nas pontas); `missed_delivery_id` volta a `null` (o `CHECK` só aceita em `pending`); sem Entrada, estorno nem senha → compra `completed`, `completed_at`, `updated_at` → `commit`. Recebimentos ativos não mudam; compra concluída sem nada recebido fecha com `received_total="0.00"` (para desfazer, "Cancelar compra").

### 6.4. Concorrência, travas e idempotência

- **Ordem das travas:** compra (`FOR NO KEY UPDATE`) → insumos (**todos de uma vez, por `id`**, `lock_stock_items`) → fornecedor (`FOR SHARE`) → vínculo (`FOR NO KEY UPDATE`; as três últimas são as da Entrada, Inventory 53 §6.2.5 e 54 D4). Só os casos de uso do `purchasing` travam a compra e nenhum fluxo trava insumo e depois a compra: sem ciclo com Entrada manual, Salvar do fornecedor e validação da contagem.
- **Trava dos insumos em lote:** sem ela, a entrega seguraria o insumo A e o fornecedor (`FOR SHARE`) e pediria o B, enquanto o Salvar do fornecedor (travou o B, pede o fornecedor `FOR NO KEY UPDATE`) esperaria o A: ciclo. As Entradas são gravadas na mesma ordem por `item_id`.
- `FOR NO KEY UPDATE` na compra não bloqueia o `FOR KEY SHARE` do `INSERT` de recebimento e entrega (`_shared/2026-12-12`).
- **Idempotência:** a segunda entrega do mesmo Pedido espera a trava e não acha os mesmos pendentes → `409 DELIVERY_ITEMS_MISMATCH`, sem segunda Entrada; rede: `uq_purchase_receipts_active_item` (`IntegrityError` → `409 DELIVERY_ITEMS_MISMATCH`).
- **Atomicidade:** entrega, Entradas, estorno, recebimentos, linhas e compra no mesmo `commit`; recusa desfaz tudo (casos 20 e 37). Senha conferida fora da trava; papel e estado refeitos depois de travar.

### 6.5. Leituras e 6.6. Logs

**6.5 Leituras:** o detalhe lê recebimentos e entregas em duas consultas `(company_id, purchase_id)`, **cinco** no total (compra, linhas, fornecedores §6.7a da Purchasing 02, recebimentos, entregas). `unit_price = unit_cost × factor_to_base(unit)`, 4 casas. Entregas entram em `orders[].deliveries` pelo `supplier_id` da entrega; `missed_delivery` da linha pelo `missed_delivery_id`. **6.6 Logs:** `purchase_delivery_created` (`delivery_id`, `received_count`, `missed_count`), `purchase_receipt_cancelled`, `purchase_receipt_corrected`, `purchase_closed` (`cancelled_items`), `purchase_receipt_password_rejected`, com `purchase_id`, `purchase_item_id`, `receipt_id`, `movement_id`; nunca valores, motivo ou senha.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Um recebimento ativo por item; quantidade menor ou maior aceita (decisão 15, Q-03) |
| D2 | O fornecedor da Entrada é o do Pedido, ou nenhum (`without_supplier`, entrega inteira): fornecedor desvinculado ou inativado não trava o recebimento (Q4 B); a linha guarda o da compra (T-02) e a Entrada valida o vínculo quando há fornecedor |
| D3 | "Cancelar recebimento" é só do recebido (estorna); o pendente sai por "Não veio" ou Concluir compra |
| D4 | Estornar é só do admin, com senha; entrega e Concluir são de admin e estoquista (decisão 3, T-01) |
| D5 | Correção grava a Entrada nova antes do estorno (saldo, §6.3; Q6 A) |
| D6 | Vínculo da correção em `replaces_receipt_id`, trilha inteira em `receipts`; a correção fica na entrega do recebimento antigo (decisão 17) |
| D7 | Concluída aceita correção e cancelamento de recebido; não volta a Feita (E-03) |
| D8 | Erros do `inventory` sobem com código intacto e `field` do caminho desta rota (54 D6) |
| D9 | A ação devolve o `PurchaseOut` inteiro (o status pode mudar) |
| D10 | Ordem de travas compra → insumos (em lote, por `id`) → fornecedor → vínculo (§6.4; diverge da sugestão "insumos → ... → compra" do prompt da série, com o motivo registrado) |
| D11 | Entrega por Pedido, tudo ou nada, cobrindo todos os pendentes do fornecedor (recebidos ou "Não veio"); evita entrega parcial por tela velha |
| D12 | A rota por item `.../receive` e o cancelamento do pendente saem (YAGNI) |
| D13 | O valor pago entra só como `total_value` |
| D14 | Pedido derivado, sem tabela; a entrega é a única tabela nova (Purchasing 01 D9) |
| D15 | Concluir compra cancela os pendentes de todos os Pedidos com um motivo, sem senha (cancelar pendente não mexe no estoque) |

> **Revisão 2 (2026-12-19) — implementação:** (1) **Divergência resolvida sem parar:** a Revisão 1 da Inventory 54 (Entrada com o mesmo custo toma o preço, caso 31) constava como aplicada mas o código não a tinha; foi implementada aqui (`apply_price(take_ownership)` e `record_entry_price` em `inventory`, fora do §3), com o caso 38 da 54 (Q6 A). (2) Os tipos de saída (`ReceiptOut`, `DeliveryOut`, `MissedDeliveryOut`, `MovementRefOut`) ficam em `schemas/purchases.py` (evita import circular); `schemas/receipts.py` tem só os pedidos. (3) A trilha de correção ordena por `created_at` e, no empate, o recebimento que substitui vem depois. (4) Caso 49: o outro escritor do insumo é uma Perda manual (no lugar da validação da contagem). (5) Caso 28: um estorno nunca tira a compra de Concluída e uma Feita sempre tem pendente; o teste confere que continua Concluída. (6) Sem o `FOR NO KEY UPDATE`, os casos 44 e 50 falham; o 42 passa pela rede do índice único. (7) Apoio fora do §3: `purchase_helpers.py`, fixture `order_world`, caso 46 da Purchasing 02 reescrito.

## 8. Ajustes em outras specs e docs (ao concluir)

[Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) Revisão 1 (Entrada com mesmo custo é dona do preço; implementada na própria 54); [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) Revisão 1 (`get_supplier_summaries`); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (campos de recebimento; caso 46); `SUMMARY.md`, `CHANGELOG.md`; [índice](../README.md).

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
