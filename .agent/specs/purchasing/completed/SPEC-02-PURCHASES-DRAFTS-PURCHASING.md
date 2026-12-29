# Purchasing 02 — Compra e rascunho: criar, editar, confirmar, descartar, cancelar e listar

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 01](./SPEC-01-FOUNDATION-PURCHASING.md); [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (vínculos, última compra) |
| Bloqueia     | [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md), [04](./SPEC-04-RECEIPTS-PURCHASING.md); frontend da Onda 2 |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 10, 11, 12, 13, 18 e 20 (parcial); [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-01, P-03 a P-06, T-01 a T-03, §10, §12, Q-04, Q-06 |

> **Revisão 5 (2026-12-23) — Troca de unidade ([Purchasing 20](./SPEC-20-ITEM-REPLACEMENT-PURCHASING.md)):** a primeira instrução das escritas é a trava de vínculos (`hold_item_references`, [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2), antes de qualquer outra trava.

> **Q3′ A (2026-12-18):** rascunho **sem prazo**: fica até "Feito" ou **descarte** (`DELETE`, apaga). Saem expiração, `PURCHASE_EXPIRED`, `expires_at` e o status `expired` da Onda 2. Rascunho não se cancela. Decisão 13 do acordo **(corrigido)**.
>
> **Revisão 1 (2026-12-18) — Compra e Pedido:** "pedido" (`PD-NNNN`) vira **compra** (`CP-NNNN`; rota `/purchases`, schemas `Purchase*`, erros `PURCHASE_*`). **Pedido é o grupo de um fornecedor dentro da compra**, **derivado** das linhas (sem tabela nem código); o detalhe devolve `orders[]` (§6.7a), status calculado. `orders[].supplier` traz o vendedor principal (leitura da Inventory 55 Revisão 1); `SupplierRefOut` das linhas não muda. "Cancelar compra" vale para a compra inteira; "Concluir compra" é da [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md). Textos de tela: "Feita", "Concluída", "Cancelada"; enum segue `draft`, `placed`, `completed`, `cancelled`.
>
> **Revisão 2 (2026-12-18) — dados de estoque na linha do rascunho (P2 A):** `PurchaseItemOut` ganha, **só no detalhe do RASCUNHO** (`null` nas demais, cópia congelada), `category`, `stock` (`balance`, `projected_balance`, `daily_consumption`, `coverage_days`), `last_purchase` (`unit_price`, `date`) e `packages` (fardos ativos). Nada é gravado (D13). Mesmas leituras em lote do §6.2 **mais** `stock_count.public.get_item_consumption` ([Stock-Count 39](../../stock-count/completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md)); consultas em número fixo (§6.7b). Fórmulas da [Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md) §6.2, extraídas para `services/stock_projection.py` (funções puras). `stock` sem base de consumo: só `balance` vem.
>
> **Revisão 3 (2026-12-19) — origem da compra e quantidade zerada:** `CreatePurchaseRequest` ganha `source_list_id` (opcional, só na criação) e `PurchaseOut`/`PurchaseListOut` ganham `source_list` (`id` ou `null`, `name`) ([Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) e [11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md)); sem rota, status nem erro novos. A quantidade zerada fica **só na tela** (a [Purchasing 06](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) D8, caso 17, bloqueia salvar até preencher); `ck_purchase_items_quantity_positive` não muda ([`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4 item 1).
>
> **Revisão 4 (2026-12-19):** `PurchaseItemOptionOut` (busca de insumos) ganha `projected_balance`, `daily_consumption`, `coverage_days` (nulos sem base de consumo; `read_line_stocks`) e `last_purchase` (`quantity_display`, `unit_price`, `date`; nulo se nunca comprado).

## 1. Objetivo

A compra nasce **rascunho** (P-04) com nome, descrição e insumos (P-01, P-03): quantidade em unidade ou fardo e **fornecedor por item** (decisão 10), com fornecedor **sugerido** e **preço de referência** (decisão 11). O rascunho **não tem prazo**. **Confirmar** vira compra **Feita** com total estimado e itens congelados (P-05, T-02). **Cancelar** uma compra Feita exige motivo (P-06, decisão 18). Lista básica de rascunhos e compras (decisão 20 parcial).

## 2. Escopo

**Dentro:** `POST /purchases`, `GET /purchases`, `GET /purchases/{purchase_id}`, `PATCH /purchases/{purchase_id}`, `POST .../confirm`, `DELETE /purchases/{purchase_id}` (descartar), `POST .../cancel`, `GET /purchases/item-options`; fornecedor sugerido e preço de referência (`services/pricing.py`, também usado pela Purchasing 03); `orders[]` no detalhe; status de exibição e `receiving` (decisão 12); token de concorrência (`expected_updated_at`).

**Fora:** "Insumos importantes" ([Purchasing 03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md)); recebimento, cancelar recebimento, correção e campos de recebimento no `PurchaseOut` ([Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md); a regra "cancelar só sem Entrada ativa" nasce aqui); Visão Geral, recorrência e análise de preços (Onda 3); lista de fornecedores de um insumo (`GET /inventory/items/{item_id}/suppliers`, Inventory 53).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/{__init__,purchases}.py` | criar | Rotas do §4 (estáticas antes de `/{purchase_id}`) |
| `backend/src/modules/purchasing/schemas/{__init__,purchases}.py` | criar | §5 |
| `backend/src/modules/purchasing/services/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/services/pricing.py` | criar | Fornecedor sugerido e preço de referência (§6.3) |
| `backend/src/modules/purchasing/services/purchase_lines.py` | criar | Validação e cópia das linhas (§6.2) |
| `backend/src/modules/purchasing/services/purchases.py` | criar | Criar, editar, confirmar, cancelar (§6.4 a §6.6) |
| `backend/src/modules/purchasing/services/purchase_reads.py` | criar | Lista, detalhe, opções, status de exibição (§6.1, §6.7); contexto do rascunho (§6.7b) |
| `backend/src/modules/purchasing/services/stock_projection.py` | criar | Consumo diário, saldo projetado e cobertura (funções puras; reaproveitadas pela Purchasing 03) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Leitura com trava, itens, lista agregada (§6.8) |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.8 |
| `backend/src/modules/purchasing/README.md` | alterar | `routers/`, `schemas/`, `services/` |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_purchases_router)` |
| `backend/tests/modules/purchasing/test_purchases_drafts.py` | criar | Casos 01 a 30 |
| `backend/tests/modules/purchasing/test_purchases_lifecycle.py` | criar | Casos 31 a 46 |
| `backend/tests/modules/purchasing/test_purchases_reads.py` | criar | Casos 47 a 58 e 63 a 75 |
| `backend/tests/modules/purchasing/test_purchases_concurrency.py` | criar | Casos 59 a 62 (`committed_company`) |

Base existente: `inventory.public` expõe `get_stock_items`, `get_item_packages`, `search_item_ids` (limite 500), `is_compatible`, `to_base`, `to_display`, `factor_to_base`, `normalize_name` (+ Inventory 55: `get_item_supplier_links`, `get_last_purchases`, `max_stock`). Os textos e códigos de `ITEM_NOT_FOUND`, `ITEM_INACTIVE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` são repetidos no `errors.py` do `purchasing` (sem importar o do outro módulo). O token do rascunho grava `updated_at = datetime.now(UTC)` explícito, inclusive quando só os itens mudam. Aprendizados: `populate_existing` após `FOR UPDATE` (`_shared/2026-11-05`); `FOR NO KEY UPDATE` na linha-mãe (`_shared/2026-12-12`); comparar instantes, não strings (`_shared/2026-12-16`).

## 4. Contrato da API

Prefixo `/api/v1/purchasing`; `PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`). Compra de outra empresa: `404 PURCHASE_NOT_FOUND`.

- **4.1 `POST /purchases`** — `CreatePurchaseRequest`; `201 SuccessResponse[PurchaseOut]` com `status="draft"`. Itens opcionais (rascunho vazio vale; confirmar exige item). Erros dos itens: §4.8 (`field = items.{i}.{campo}`).
- **4.2 `GET /purchases`** — `ListPurchasesQuery`: `page`, `page_size`, `status` (`draft`, `placed`, `completed`, `cancelled`), `search` (nome sem acento ou código `CP-0042`, `0042`, `42`). **Sem `status`: Feito, Concluído e Cancelado** (rascunhos só pelo filtro, Q-04; com `status=draft`, ordem `updated_at` desc). Ordem padrão `created_at` desc, `id` desc. `200 PaginatedResponse[PurchaseListOut]`.
- **4.3 `GET /purchases/{purchase_id}`** — `200 SuccessResponse[PurchaseOut]`.
- **4.4 `PATCH /purchases/{purchase_id}`** — `UpdatePurchaseRequest`: `expected_updated_at` obrigatório; `name`, `description`, `items` opcionais (`items` é a **lista completa**, substitui as linhas). `200 SuccessResponse[PurchaseOut]`. Erros: `PURCHASE_NOT_DRAFT` `409` (Feita, Concluída ou Cancelada); `PURCHASE_CHANGED` `409` (`expected_updated_at` ≠ `updated_at`); erros dos itens (§4.8). Sem mudança efetiva → `200`, nada gravado, `updated_at` igual.
- **4.5 `POST /purchases/{purchase_id}/confirm`** — `ConfirmPurchaseRequest` (`expected_updated_at`). `200` com `status="placed"`, `estimated_total` congelado e itens recopiados e congelados. Erros do §4.4 e `PURCHASE_EMPTY` `409` (sem itens).
- **4.6 `POST /purchases/{purchase_id}/cancel`** — `CancelPurchaseRequest` (`reason`, 10 a 500 caracteres após `strip`). `200` com `status="cancelled"`; vale para Feito e Concluído. Erros `409`: `PURCHASE_IS_DRAFT` (descarta-se, §4.9); `PURCHASE_HAS_RECEIPTS` (recebimento ativo, decisão 18; efetivo com a Purchasing 04); `PURCHASE_ALREADY_CANCELLED`.
- **4.7 `GET /purchases/item-options`** — `PurchaseItemOptionsQuery` (`search`, 1 a 120 após `strip`). Até **20** insumos **brutos e ativos** da empresa cujo nome normalizado contém a busca, por nome. `200 SuccessResponse[list[PurchaseItemOptionOut]]`. Declarada antes de `/{purchase_id}`.
- **4.9 `DELETE /purchases/{purchase_id}`** — sem corpo, `204`. Apaga rascunho e linhas (cascata); `CP-NNNN` não volta. Não rascunho: `409 PURCHASE_NOT_DRAFT`. Sem token.

### 4.8. Erros das linhas (criar, editar, confirmar)

Param no **primeiro** erro, na ordem das linhas e, em cada linha, na ordem da tabela. Textos iguais aos do `inventory`.

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `ITEM_NOT_FOUND` | `404` | `items.{i}.item_id` | Insumo inexistente ou de outra empresa |
| `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | `409` | `items.{i}.item_id` | Insumo produzido |
| `ITEM_INACTIVE` | `409` | `items.{i}.item_id` | Insumo inativo |
| `UNIT_NOT_ALLOWED` | `422` | `items.{i}.unit` | Unidade incompatível com a base |
| `PACKAGE_NOT_FOUND` | `404` | `items.{i}.package_id` | Fardo de outro insumo ou inexistente |
| `PACKAGE_INACTIVE` | `409` | `items.{i}.package_id` | Fardo inativo |
| `SUPPLIER_NOT_LINKED` | `422` | `items.{i}.supplier_id` | Fornecedor não vinculado (inclui outra empresa) |
| `SUPPLIER_INACTIVE` | `409` | `items.{i}.supplier_id` | Vinculado, mas inativo |
| `VALIDATION_ERROR` | `422` | caminho do campo | Formato (§5): nome, mais de 100 itens, insumo repetido, unidade e fardo juntas, casas decimais |

Mensagens novas (texto de tela): `PURCHASE_NOT_FOUND` "Compra não encontrada."; `PURCHASE_NOT_DRAFT` "Só rascunhos podem ser editados ou confirmados."; `PURCHASE_IS_DRAFT` "Rascunhos não são cancelados. Descarte o rascunho."; `PURCHASE_CHANGED` "Esta compra foi alterada por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças."; `PURCHASE_EMPTY` "Inclua ao menos um insumo antes de confirmar a compra."; `PURCHASE_HAS_RECEIPTS` "Esta compra tem insumos recebidos. Estorne os recebimentos antes de cancelar."; `PURCHASE_ALREADY_CANCELLED` "Esta compra já foi cancelada."; `SUPPLIER_NOT_LINKED`/`SUPPLIER_INACTIVE`: textos da Inventory 54 e 52.

## 5. Schemas (`schemas/purchases.py`)

Helpers locais (strip, blank→None, field_error); `Unit` e `DecimalText` vêm de `inventory.public`/`core.validators`. Restrições fora da união com `None` (`_shared/2026-10-08-pydantic-optional-string-constraints.md`). Todas as requisições com `extra="forbid"`.

**Tipos:** `PurchaseDisplayStatus` (`draft`, `placed`, `completed`, `cancelled`); `PurchaseName` (strip, 2 a 120); `PurchaseDescription` (strip, ≤ 500; vazio → `None`); `PurchaseQuantity` (`Decimal`, `gt=0`, `le=999999.999`, 3 casas); `CancelReason` (strip, 10 a 500).

**Requisições**
- `PurchaseItemRequest`: `item_id`, `quantity: PurchaseQuantity`, `unit: Unit | None`, `package_id: uuid | None` (exatamente um de `unit` e `package_id`), `supplier_id: uuid | None` (opcional, V2 §12; vinculado e ativo); inteiro em g/ml e em fardo (regras do `inventory`).
- `CreatePurchaseRequest`: `name`, `description | None`, `items: list[PurchaseItemRequest] = []` (≤ 100, cada `item_id` uma vez) e, pela Revisão 3, `source_list_id | None`.
- `UpdatePurchaseRequest`: `expected_updated_at: AwareDatetime`; `name` (null explícito → 422); `description` (null explícito limpa; ausente mantém, `model_fields_set`); `items` (lista completa; null explícito → 422).
- `ConfirmPurchaseRequest`: `expected_updated_at`. `CancelPurchaseRequest`: `reason`.
- `ListPurchasesQuery(PaginationParams)`: `status | None`, `search: SearchText | None` (≤ 120; vazio → `None`). `PurchaseItemOptionsQuery`: `search` (strip, 1 a 120).

**Saídas**
- `ItemRefOut`: `id`, `name`, `sku | None`, `unit` (exibição), `base_unit`. `PackageRefOut`: `id`, `name`, `factor` (4 casas). `SupplierRefOut`: `id`, `name`. `VendorRefOut`: `name`, `phone` (só dígitos).
- `OrderSupplierOut(SupplierRefOut)`: `is_active` (agora, não a cópia), `primary_vendor: VendorRefOut | None`.
- `SupplierOrderStatus` (derivado, nunca gravado): `awaiting` ("Aguardando": nada recebido), `partial`, `delivered` ("Entregue"), `cancelled`.
- `SupplierOrderOut` (um Pedido; `supplier` null = "Sem fornecedor"): `supplier: OrderSupplierOut | None`, `status`, `item_ids` (ids de `PurchaseItemOut`, por posição), `items_count`, `pending_count`, `estimated_total` (2 casas; linhas sem preço ficam fora). A Purchasing 04 soma `received_total` e `deliveries`.
- `LineStockOut` (Revisão 2; unidade de exibição): `balance` (3 casas; saldo bruto, ADR-002), `projected_balance | None` (3), `daily_consumption | None` (3), `coverage_days | None` (1; `None` sem base ou com `d <= 0`).
- `LineLastPurchaseOut`: `unit_price` (R$ por unidade de exibição, 4 casas), `date` (`received_at` da última Entrada não estornada, Inventory 55 §4).
- `PurchaseItemOut`: `id`, `position`, `item: ItemRefOut` (cópia, T-02), `quantity` (3 casas), `unit | None`, `package: PackageRefOut | None`, `quantity_display` (3), `supplier: SupplierRefOut | None`, `reference_price | None` (R$/unidade de exibição, 4), `reference_source | None` (`supplier` | `last_purchase`), `estimated_total | None` (2), `status` (`pending` | `received` | `cancelled`), `cancelled_at`, `cancelled_by_name`, `cancel_reason`; **só no rascunho** (`None` nas demais): `category | None`, `stock: LineStockOut | None`, `last_purchase: LineLastPurchaseOut | None` (`None` se nunca comprado), `packages: list[PackageRefOut] | None` (ativos, por nome).
- `PurchaseOut`: `id`, `code` ("CP-0042"), `name`, `description | None`, `status`, `receiving` ("Recebendo": placed com item recebido), `created_at`, `created_by_name`, `updated_at` (token do PATCH e do confirm), `placed_at`, `placed_by_name`, `completed_at`, `cancelled_at`, `cancelled_by_name`, `cancel_reason`, `estimated_total` (2 casas; rascunho: soma das linhas agora; depois: congelado, P-05), `items_without_price`, `items` (por posição), `orders: list[SupplierOrderOut]` (`[]` no rascunho), `source_list` (Revisão 3).
- `PurchaseListOut`: `id`, `code`, `name`, `status`, `receiving`, `created_at`, `created_by_name`, `updated_at`, `placed_at`, `completed_at`, `cancelled_at`, `estimated_total`, `items_count`, `supplier_names` (distintos, por nome, ≤ 3), `suppliers_count`, `source_list` (Revisão 3).
- `PurchaseItemOptionOut`: `item: ItemRefOut`, `category` (nome do grupo), `balance` (3 casas), `packages` (ativos), `suggested_supplier | None`, `suggested_supplier_source | None` (`last_purchase` | `lowest_price` | `only_link`), `reference_price | None` (do sugerido ou da última compra, por unidade de exibição), `reference_source | None`, `last_purchase_price | None`; e, pela Revisão 4, `projected_balance`, `daily_consumption`, `coverage_days`, `last_purchase`.

## 6. Especificação técnica

### 6.1. Status de exibição (`purchase_reads.display_status`)

O status gravado (sem cálculo por prazo). `receiving = status == placed and any(item.status == received)`. Nada é gravado na leitura.

### 6.2. Linhas da compra (`purchase_lines.build_lines`)

Para criar, editar e confirmar, com **leituras em lote** (número fixo de consultas): `get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases`. (1) Confere cada linha pela ordem do §4.8. (2) `quantity_base`: unidade → `to_base`; fardo → `quantity × factor` (4 casas). (3) Copia `item_name`, `item_sku`, `unit`, `base_unit`, `package_name`, `package_factor`, `supplier_name`. (4) Preço de referência pelo §6.3; `estimated_total = round(quantity_base × reference_price, 2, HALF_UP)`. Sem trava no `inventory` (rascunho e compra são intenção; a Entrada confere tudo com trava, Inventory 54); a FK composta garante insumo e fornecedor da empresa.

### 6.3. Fornecedor sugerido e preço de referência (`pricing.py`, decisão 11)

`SuggestionSource`: `last_purchase`, `lowest_price`, `only_link`. `suggest_supplier(links, last)` e `reference_price(link, last)`.
- **Sugerido:** fornecedor da última compra se ainda vinculado e ativo; senão o vínculo ativo de **menor preço** (empate: nome, depois `id`); senão, um único vínculo ativo (sem preço); senão nenhum.
- **Referência:** preço do fornecedor da linha; fornecedor sem preço ou linha sem fornecedor → custo unitário da **última compra**; sem nenhum → `null` (linha fora do total, conta em `items_without_price`).
- A sugestão só preenche a tela (`item-options`, Purchasing 03); a linha grava o fornecedor do corpo (`null` = sem fornecedor). Saída por unidade de exibição: `price × factor_to_base(unit)`, 4 casas `ROUND_HALF_UP`.

### 6.4. Criar e editar

- Criar: `build_lines` → `next_code_number` → compra `draft` (`created_by_name = ctx.name`, `normalized_name`) → linhas com `position` = índice → `commit`.
- Editar: lê a compra com trava (`FOR NO KEY UPDATE` + `populate_existing`) → `PURCHASE_NOT_DRAFT` → `PURCHASE_CHANGED` → aplica `name`/`description` → se `items` veio, `build_lines` e **troca as linhas** (apaga, `flush`, insere) → se algo mudou, `updated_at = now` → `commit`. "Algo mudou" compara nome, descrição e a lista final de linhas (insumo, quantidade, unidade ou fardo, fornecedor, posição); mudança só de preço de referência não conta.

### 6.5. Confirmar

Trava e recusas como no editar → `PURCHASE_EMPTY` → `build_lines` com as linhas atuais (insumo inativado, fornecedor desvinculado ou preço mudado desde a última edição) → regrava as cópias → `estimated_total` = soma dos não nulos → `status = placed`, `placed_at`, `placed_by`, `placed_by_name`, `updated_at = now` → `commit`. Depois daqui as linhas nunca mudam (T-02).

### 6.6. Cancelar e 6.6a. Descartar

- **6.6 Cancelar:** trava → `cancelled` → `PURCHASE_ALREADY_CANCELLED`; rascunho → `PURCHASE_IS_DRAFT`; recebimento `active` → `PURCHASE_HAS_RECEIPTS` → grava `cancelled_*` (`reason` sem espaços nas pontas) e `updated_at` → `commit`. Linhas ficam como estão. Sem token.
- **6.6a Descartar** (`discard_purchase`): trava → não rascunho → `PURCHASE_NOT_DRAFT` → `repository.delete_purchase` (cascata) → `commit`. Log `purchase_discarded` (`purchase_id`, `code`).

### 6.7. Leituras (`purchase_reads`)

- Detalhe: compra + linhas (**duas** consultas) + fornecedores do §6.7a (**três**; a Purchasing 04 soma a dos recebimentos). **Rascunho:** soma as leituras do §6.7b em número fixo para 1 ou 100 linhas (caso 71); vale para toda resposta que devolve o rascunho.
- Lista: uma consulta paginada com agregados por subconsulta (linhas, fornecedores distintos, soma dos `estimated_total` do rascunho) + `count`. Filtro de status pelo gravado (`ix_purchases_company_status_created`). Busca: `normalized_name ILIKE %normalize_name(search)%` **ou** `code_number = <dígitos>` quando a busca, sem `CP-`, só tem dígitos.
- `item-options`: `search_item_ids` → `get_stock_items` → brutos e ativos → por nome → 20 primeiros → fardos, vínculos e última compra em lote → `pricing`.

### 6.7a. Pedidos da compra (`build_orders`, Revisão 1)

Derivados na leitura, sem tabela. Rascunho: `orders = []`. Feita, Concluída ou Cancelada: (1) chave = `supplier_id` da linha (`null` = "Sem fornecedor"), `item_ids` por `position`; (2) status do Pedido (só linhas do grupo): todas `cancelled` → `cancelled`; alguma `pending` e nenhuma `received` → `awaiting`; alguma `pending` e alguma `received` → `partial`; nenhuma `pending` e alguma `received` → `delivered`; (3) totais: `items_count`, `pending_count`, `estimated_total` (soma dos não nulos); (4) ordem por nome normalizado do fornecedor, "Sem fornecedor" por último (a tela reordena); (5) nome do fornecedor = cópia da linha (T-02); `is_active` e `primary_vendor` vêm de **uma** leitura em lote, `inventory.public.get_supplier_summaries` (Inventory 55 Revisão 1), sem trava.

### 6.7b. Contexto das linhas do rascunho (`build_draft_context`, Revisão 2)

Só no rascunho, em lote com os `item_id`: (1) `get_stock_items` → `category`, `balance`, unidades; (2) `get_item_packages` → `packages` (**ativas**, por nome); (3) `get_last_purchases` → `last_purchase` (`unit_price = unit_cost × fator`, 4 casas `HALF_UP`; `date = received_at`; nunca comprado → `null`); (4) `get_item_consumption(min_window_days=14, item_ids=...)` → `daily_consumption`, `projected_balance`, `coverage_days` por `stock_projection` (Purchasing 03 §6.2: `d = consumed / days`, `e = now - window_end` em dias, `p = max(0, balance - d × e)`, `k = p / d`). Insumo sem ciclo (ausente do dicionário): os três `null`. `d <= 0`: `daily_consumption` e `projected_balance` vêm, `coverage_days = null`; **`stock_projection` devolve `None` para a cobertura quando `d <= 0` e nunca divide por zero** (a Purchasing 03 já tira esses insumos antes, §6.2 regra 1). Quantidades em 3 casas e cobertura em 1, `ROUND_HALF_UP`, na unidade de exibição. Insumo que ficou inativo ou semi-preparado depois de entrar mantém as linhas (a confirmação recusa, §4.8). Nada é gravado nem travado.

### 6.8. Repository e 6.9. Logs

**6.8 Repository:** `get_purchase(..., lock=False)`, `get_purchase_items`, `replace_purchase_items`, `delete_purchase`, `has_active_receipts`, `list_purchases`; todos com `company_id` no `where`; sem `commit`. **6.9 Logs** `purchase_created`, `..._updated`, `..._placed`, `..._discarded`, `..._cancelled`: `purchase_id`, `code`, número de linhas; nunca valores em R$, nome da compra ou motivo.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | `items` do `PATCH` é a lista completa (rascunho pequeno e sem recebimento; um formulário só, como a ficha técnica) |
| D2 | `expected_updated_at` obrigatório no editar e no confirmar (`409 PURCHASE_CHANGED`): lista completa apagaria o que outra pessoa incluiu |
| D3 | Rascunho sem prazo: fica até "Feito" ou descarte (`DELETE`); não se cancela (Q3′ A; decisão 13 corrigida) |
| D4 | Cópias do item refeitas a cada gravação do rascunho e congeladas ao confirmar (decisão 10); o rascunho mostra o preço de hoje |
| D5 | Fornecedor opcional por linha; o sugerido só preenche a tela (decisões 10 e 11; V2 §12) |
| D6 | Fornecedor sem preço cai para a última compra (decisão 11 estendida, para o total não perder a linha) |
| D7 | Sugestão "único vínculo" quando nenhum vínculo tem preço; com dois ou mais sem preço, nenhuma |
| D8 | Lista sem `status` = Feito, Concluído e Cancelado; rascunho só pelo filtro, por `updated_at` desc (Q-04) |
| D9 | Busca de insumo só por nome normalizado, brutos e ativos, até 20 (P-03; semi-preparado não é comprado) |
| D10 | Cancelar e descartar sem token e sem senha; estornar é que pede senha (Purchasing 04; decisão 3) |
| D11 | Linhas da compra cancelada ficam como estão; o status da compra decide a exibição |
| D12 | Trava da compra com `FOR NO KEY UPDATE` (não bloqueia o `INSERT` de linhas e recebimentos, `_shared/2026-12-12`) |
| D13 | `category`, `stock`, `last_purchase` e `packages` só no rascunho, lidos na hora e nunca gravados (Revisão 2) |

> **Revisão 3 (2026-12-18) — implementação:** (1) Apoio fora do §3: `backend/src/main.py` acrescenta `/api/v1/purchasing` a `NO_STORE_PREFIXES`; `tests/modules/purchasing/purchase_helpers.py` e `tests/modules/stock_count/count_world.py` (construtor de contagens validadas, extraído do teste da Stock-Count 39, reaproveitado nos casos 67 a 69). (2) `repository.add_purchase` não recebe as linhas (o id só existe após o `flush`); `add_purchase_items` as grava. (3) O confirmar monta as requisições das linhas com `model_construct` (`_shared/2026-12-02`). (4) Caso 26: o exemplo da spec não cai num meio-centavo; o teste usa 0,1 kg a R$ 10,05/kg (R$ 1,005 → 1,01), que separa `ROUND_HALF_UP` do arredondamento do banqueiro. (5) `get_item_consumption` recebe o `ctx` do contrato (`TenantContext`). (6) Sem o `FOR NO KEY UPDATE`, os casos 59, 60 e 61 falham.

## 8. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/README.md`, `SUMMARY.md`, `CHANGELOG.md`; [índice da série](../README.md) (endpoints com a seção desta spec).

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
