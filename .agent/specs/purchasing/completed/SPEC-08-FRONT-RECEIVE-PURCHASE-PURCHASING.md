# Purchasing 08 — Receber compra: Pedidos, entrega e "Confirmar entrega" (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 06 de frontend](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (`PurchaseView`, `purchaseSchema`, `useNotice`); [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (backend, Rev. 1: `POST /purchases/{id}/deliveries`, campos de recebimento); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) Rev. 1 (`orders[]` com vendedor principal) |
| Bloqueia     | Purchasing 09 de frontend (ajustes e encerramento entram nesta tela); Transactions 22 (`specs/transactions/SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md`) deve entrar antes ou junto (a entrega grava Entradas com origem `purchasing`) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 5, 12, 15 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) E-01, E-02, Q-03; Figma **Pedidos 02 · Receber pedido** (`2132:1726`), **03 · Confirmar entrega** (`2132:1965`), **04 · muitos insumos** (`2124:1725`), **05 · Entrega confirmada · itens abertos** (`2126:1740`) ([LINKS](../../../docs/purchasing/figma/LINKS.md)); [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md); desenhos sem frame aprovados em 2026-12-18 (proposta §3.2 e §3.3) |

> **Gate:** verificação contra a pilha real **não verificada** até a Purchasing 04 (backend) existir; até lá, API simulada.
>
> **Revisão 1 (2026-12-19) — implementada.** Desvios: (1) `useReceiveDelivery.submit` recebe também os itens pendentes (`items`) para montar `unit`/`package_id`; (2) "Receber entrega" dos outros Pedidos fica desabilitado em registro (D4); a pergunta de trocar de Pedido (§10) só aparece se o evento `receive` chegar a um cartão bloqueado; (3) data e hora do modal validadas no modal (`deliveryWhenSchema`) e só então enviadas; (4) Concluída e Cancelada passam por `PurchaseReceive`, sem ações até a 09. **Não verificado:** navegador e pilha real.
>
> **Revisão 2 (2026-12-19):** a Purchasing 09 preencheu o ponto de encaixe (barra, aviso e diálogos em `PurchaseReceive`) e `deliveryLines` virou `deliveryLinesWithTrail` (inclui recebimentos estornados).
>
> **Revisão 3 (2026-12-19):** a verificação no navegador com o backend real achou um erro de render na segunda entrega de uma compra (Pedido com pendentes depois da resposta): o editor lia os pendentes novos com as linhas antigas do registro. `SupplierOrderCard` ganhou `recordItems` (fotografia do registro, `draft.items`) e o editor tolera linha sem item; teste de regressão em `PurchaseView.test.ts`; aprendizado em `docs/purchasing/learn/`.

## 1. Objetivo

A compra **Feita** em `/compras/:purchaseId`: resumo do recebimento e um cartão por **Pedido** (cada fornecedor e "Sem fornecedor", decisão 22). "Receber entrega" abre o cartão em modo de registro: por pendente, **quantidade recebida**, **valor total pago** ou **"Não veio"** (fica pendente). "Registrar entrega" abre o modal **"Confirmar entrega"** (resumo, data e hora, quem recebe); confirmar grava a entrega (E-01) e cada recebido entra no estoque. A compra conclui sozinha quando nada fica pendente (E-02). Entregas confirmadas viram faixas com "Ver itens".

## 2. Escopo

**Dentro:** o ramo "não rascunho" da `PurchaseView` (troca o provisório da 06 §9.1); cabeçalho, resumo com progresso, cartões de Pedido, linhas pendentes, faixas de entrega e "Ver itens"; modo de registro (sem frame, aprovado), modal "Confirmar entrega" (frames 03 e 04), erros da entrega; fornecedor inativo (preventivo) e desvinculado (reativo) com "Ir para Fornecedores" e "Receber sem fornecedor" (proposta §3.3, opção C); schemas dos campos de recebimento e `purchaseService.receiveDelivery`.

**Fora:** menu ⋯ da linha recebida (Corrigir valor, Cancelar recebimento), Concluir compra, Cancelar compra, barra de ações no fim e compra Concluída ou Cancelada em leitura (Purchasing 09; a linha recebida aparece sem o ⋯); receber em outra unidade ou fardo (proposta §3.2, B); receber item a item fora de uma entrega (Purchasing 04 D11, D12); `notes` da entrega (D10); origem "Compras" em Movimentações (Transactions 22).

## 3. Figma (resumo)

Frames lidos em 2026-12-18 (1280 px; modal 512 px). **02 · Receber pedido** (`2132:1726`): "Voltar para Compras"; título (nome) + `PurchaseStatusBadge` ("Feita" ou "Recebendo" azul); "CP-0042 · Feita em {data} às {hora} por {nome}"; **botões "Cancelar pedido"/"Concluir pedido" saem do topo** para a barra no fim (Purchasing 09); resumo "3 de 8 insumos recebidos · 5 pendentes · 3 entregas a receber" com barra verde (`BaseProgress` tom de sucesso), "ESTIMADO NA COMPRA", "RECEBIDO ATÉ AGORA"; cartão de Pedido: `BaseIconTile` `Truck`, fornecedor, `User` + vendedor principal e `Phone` + telefone, "Receber entrega" (primário, `Package`); faixa de entrega: `CircleCheck` verde, "Entrega de 18/12/2026 às 14:40", "por Marina Lopes · 2 insumos", total, "Ver itens" (`ChevronDown`); linha pendente: nome, "H-012 · não veio na entrega de 18/12" (âmbar) ou só SKU, quantidade, valor estimado, selo "Pendente" (âmbar) ou "Aguardando" (neutro), **sem o ⋯** (D7); cartão "Sem fornecedor": `Box` neutro, "Insumos da compra sem fornecedor definido", botão **secundário**; Pedido entregue compacto no fim: `CircleCheck`, fornecedor, "Entregue em 17/12/2026 às 09:10 · por Marina Lopes", total, "1 insumo", "Ver itens". **03 e 04 · Confirmar entrega** (`2132:1965`, `2124:1725`): `BaseDialog` com `BaseIconTile` `Package`, "Confirmar entrega", fechar; "Confira a entrega de {fornecedor} antes de lançar no estoque."; "12 insumos · 2 ficam pendentes"; tabela INSUMO · QUANTIDADE · VALOR (cabeçalho e "Total do recebimento" fixos, lista rola ~6 linhas; o que não veio em cinza, "Pendente" âmbar e "—", no fim); "DATA DO RECEBIMENTO *" (`CalendarDays`) e "HORA *" (`Clock`); `User` + "Recebido por {nome}"; "Voltar" e "Confirmar entrega" (`Check`). **05 · Entrega confirmada** (`2126:1740`): "Ocultar itens" (`ChevronUp`); tabela INSUMO · RECEBIDO · VALOR ("1 saco 25 kg"), sem o ⋯ (09). **Diferenças:** "compra" no lugar de "pedido" (o cartão do fornecedor é o Pedido e não traz a palavra); botões no fim da tela; hex → tokens `success`/`info`; modo de registro sem frame (§9.5).

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `constants.ts` (§8.1), `types.ts` (`SupplierOrder`, `Delivery`, `Receipt`, `DeliveryDraft`…), `utils.ts` + `utils.test.ts` (casos 1 a 9), `service.ts` + `service.test.ts` (10 a 12), `schemas/purchase.schema.ts` (§7.1), `views/PurchaseView.vue` (o ramo "não rascunho" monta `PurchaseReceive`) + `.test.ts` (50); **criar** `schemas/delivery-form.schema.ts` + `.test.ts` (13 a 17), `composables/useDeliveryDraft.ts`, `useReceiveDelivery.ts` + `.test.ts` (18 a 25), `components/PurchaseReceive.vue` + `.test.ts` (26 a 31), `ReceiveSummaryCard.vue`, `SupplierOrderCard.vue` + `.test.ts` (32 a 38), `DeliveryStrip.vue`, `DeliveryLinesEditor.vue` + `.test.ts` (39 a 43), `ConfirmDeliveryDialog.vue` + `.test.ts` (44 a 49).

Base: o nome de quem está logado vem de `useAuthStore().user.name` (exceção permitida, `frontend-architecture.md` §3.3); data e hora seguem a Nova movimentação (`BaseInput` com máscara `##/##/####` e `##:##`, `CalendarDays`, `Clock`; `MovementDrawer.vue`) e `toInstant` (`movements/schemas/movement-form.schema.ts`) é **copiada** para `utils.ts`; `BaseDialog size="md"` = 512 px; `BaseCheckbox` e `BaseProgress` existem; `SUPPLIER_EDIT_ROUTE_NAME` é da mesma feature.

## 5. Rota e navegação

Sem rota nova: `/compras/:purchaseId` (06 §5); a URL fica quando a compra muda de situação. Breadcrumb "Início › Compras › Compra"; `<h1>` = nome da compra. Sair com registro começado pede "Sair sem registrar a entrega?" (`useLeaveGuard`).

## 6. Contrato consumido

- **6.1 Rotas:** `GET /purchasing/purchases/{purchase_id}` → `PurchaseOut` com `orders[]`, `received_total`, `active_receipts` e, por linha, `receipt`, `receipts`, `received_quantity_display`, `difference_display`, `missed_delivery` (Purchasing 02 §4.3, §6.7a; 04 §5.2, §6.5).
- **6.2 Corpo da entrega:** `POST /purchasing/purchases/{purchase_id}/deliveries` → `201 SuccessResponse[PurchaseOut]` (Purchasing 04 §4.1). **Corpo:** `{ supplier_id (o do Pedido; null no "Sem fornecedor"), received: [{ purchase_item_id, quantity (texto), unit | package_id, total_value (2 casas, > 0) }], missed: [purchase_item_id…], received_at (ISO com fuso do navegador, `toInstant`; nunca no futuro), without_supplier (true só por "Receber sem fornecedor", §9.7) }`. `received` e `missed` cobrem **exatamente** os pendentes do Pedido (04 D11; a tela manda todos); `quantity` e `unit`/`package_id` são os da **linha da compra** (sem trocar unidade); sem `notes`.

**6.3 Erros** (`i` = índice em `received`; a tela guarda o `purchase_item_id` de cada posição; decisão pelo `code`): `VALIDATION_ERROR` 422 (`received.{i}.quantity|total_value`, `received_at`…) no campo (linha do registro ou data do modal); `DELIVERY_EMPTY` 422 (`received`) alerta no cartão (a validação local já impede); `DELIVERY_ITEMS_MISMATCH` 409 → fecha o modal, alerta no cartão com a mensagem e "Recarregar compra" (sai do registro e relê); `PURCHASE_NOT_PLACED` 409 → fecha, relê e avisa "Esta compra não está mais aguardando recebimento."; `PURCHASE_NOT_FOUND` 404 → "Compra não encontrada" (06 §9.1); `ITEM_INACTIVE` e `SUPPLIER_NOT_LINKED` (`received.{i}.purchase_item_id`) → na linha (e `SUPPLIER_NOT_LINKED` também o alerta do §9.7); `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `PACKAGE_QUANTITY_NOT_EXACT` (`received.{i}.unit|package_id|quantity`) → na linha; `SUPPLIER_INACTIVE` (`supplier_id`) → alerta do §9.7; `RECEIVED_AT_IN_FUTURE` 422 (`received_at`) → no campo Data (modal aberto); `FORBIDDEN_ROLE` 403 → alerta no modal; rede, 5xx, `INVALID_RESPONSE` → alerta no modal, o digitado fica. Erros de linha fecham o modal e voltam ao registro com a linha marcada.

## 7. Schemas

- **7.1 `purchase.schema.ts` (acréscimos; Purchasing 04 §5.2 e 02 §5):** `movementRefSchema` (`id`, `code`); `receiptSchema`: `id`, `delivery_id`, `status` (`active|reversed`), `movement`, `quantity`, `unit | null`, `package | null`, `quantity_display`, `total_value`, `unit_price`, `supplier | null` (null = recebido sem fornecedor), `received_at`, `received_by_name`, `created_at`, `reversed_at | null`, `reversed_by_name | null`, `reversal_reason | null`, `reversal_movement | null`, `replaces_receipt_id | null`; `deliverySchema`: `id`, `received_at`, `received_by_name`, `created_at`, `received_count`, `received_total`; `supplierOrderSchema`: `supplier` (`{ id, name, is_active, primary_vendor: { name, phone } | null }` ou `null` = "Sem fornecedor"), `status` (`awaiting|partial|delivered|cancelled`), `item_ids`, `items_count`, `pending_count`, `estimated_total`, `received_total`, `deliveries` (da mais antiga). `purchaseItemSchema` ganha `receipt | null`, `receipts`, `received_quantity_display | null`, `difference_display | null`, `missed_delivery | null` (`{ id, received_at }`); `purchaseSchema` ganha `received_total`, `active_receipts` e `orders` vira `supplierOrderSchema[]`.
- **7.2 `delivery-form.schema.ts`:** `deliveryLineSchema`: `purchaseItemId`, `missed` ("Não veio"), `quantity` (texto; pré-preenchida com a pedida), `totalValue` (R$, `''` em branco); `deliveryLinesSchema` com `superRefine`: por linha que veio, quantidade > 0 ("Informe a quantidade recebida."), inteira em g/ml/un e fardo ("Use um número inteiro de {unidade}."), valor > 0 ("Informe o valor total pago."); ao menos uma veio ("Marque ao menos um insumo como recebido. Se nada chegou, não registre a entrega."); `deliveryWhenSchema` (`date`, `time`): `toInstant` válido ("Informe a data e a hora do recebimento.") e não no futuro ("A data do recebimento não pode ser no futuro.").

## 8. Dados

- **8.1 `constants.ts`:** `DELIVERY_MODAL_SCROLL_ROWS = 6`; `DELIVERY_SAVED_NOTICE = 'Entrega registrada. Os insumos recebidos entraram no estoque.'`; `PURCHASE_COMPLETED_NOTICE = 'Entrega registrada. Todos os insumos foram recebidos e a compra foi concluída.'`; `PURCHASE_NOT_PLACED_NOTICE = 'Esta compra não está mais aguardando recebimento.'`; `NO_SUPPLIER_ORDER_HINT = 'Insumos da compra sem fornecedor definido'`.
- **8.2 `service.ts`:** `receiveDelivery(purchaseId, body)` (`POST .../deliveries`, 201).
- **8.3 `utils.ts` (puras):** `sortOrders(orders)` (com pendente primeiro: parcial, depois aguardando, ordem da API com "Sem fornecedor" por último; depois entregues; depois cancelados); `receiveProgress(purchase)` → `{ received, total, pending, ordersToReceive }` (total ignora canceladas; `ordersToReceive` = Pedidos com `pending_count > 0`); `orderLines(purchase, order)` (`pending` primeiro, por posição; `received`); `deliveryLines(purchase, delivery)` (linhas com recebimento ativo da entrega; virou `deliveryLinesWithTrail`, Rev. 2); `pendingNote(item)` ("H-012 · não veio na entrega de 18/12" | "H-012"); `pendingBadge(item)` ("Pendente" âmbar após "não veio" | "Aguardando" neutro); `deliveryTitle(delivery)` ("Entrega de 18/12/2026 às 14:40"); `deliveredText(order)` ("Entregue em 17/12/2026 às 09:10 · por Marina Lopes", última entrega); `toDeliveryBody(order, lines, when, withoutSupplier)`; `deliveryTotal(lines)` (soma dos `total_value` das que vieram); `toDeliveryErrors(apiError, sentIds)` → `{ lines: Record<itemId, Record<field, string>>, when, alert }`; `toInstant(date, time)` (cópia da de movements); `nowParts()` (`DD/MM/AAAA`, `HH:MM`).
- **8.4 `useDeliveryDraft()`:** um registro por vez: `openFor(order)` cria linhas dos pendentes (quantidade pedida, valor em branco, "Não veio" desmarcado), `close()`, `activeKey` (`supplier_id` ou `'none'`), `lines`, `withoutSupplier`, `isDirty`; abrir outro Pedido com registro sujo pergunta (§10).
- **8.5 `useReceiveDelivery(purchaseId)`:** `submit(order, lines, when, withoutSupplier)` → `receiveDelivery`; cache `purchasingKeys.purchase(id)` com a resposta, `invalidate(purchasingKeys.all)`, fecha modal e registro, aviso `DELIVERY_SAVED_NOTICE` (ou `PURCHASE_COMPLETED_NOTICE` se a resposta veio `completed`); erros do §6 em `feedback` (`modal`, `card`, `lines`, `supplierProblem: 'inactive'|'not_linked'|null`); `submitting` desabilita os botões do modal.

## 9. Componentes

- **9.1 `PurchaseReceive.vue`** (prop `purchase`; `<section aria-labelledby="purchase-title" class="mx-auto flex max-w-5xl flex-col gap-6 pb-4">`): "Voltar para Compras" (passa pelo guarda); cabeçalho (`h1` nome, `PurchaseStatusBadge`, "CP-0042 · Feita em {data} às {hora} por {placed_by_name}"); `ReceiveSummaryCard`; Pedidos em `sortOrders` (com pendente em `SupplierOrderCard` cheio, entregues compactos); ponto de encaixe da 09 (barra no fim); `ConfirmDeliveryDialog`, `useLeaveGuard(draft.isDirty)` e aviso flutuante. Concluída e Cancelada passam por esta tela (o que muda é da 09; até lá, sem "Receber entrega").
- **9.2 `ReceiveSummaryCard.vue`:** uma linha (empilhada no celular): "{received} de {total} insumos recebidos" (negrito) e "· {pending} pendentes · {ordersToReceive} entregas a receber" (cinza; partes com zero saem), `BaseProgress` (`label` "Progresso do recebimento: {received} de {total} insumos"); "ESTIMADO NA COMPRA" (`estimated_total`); "RECEBIDO ATÉ AGORA" (`received_total`, `formatMoney`).
- **9.3 Ordem dos Pedidos (`sortOrders`, §8.3) e 9.4 `SupplierOrderCard.vue` e `DeliveryStrip.vue`:** **cheio:** `BaseIconTile` (`Truck` marca; "Sem fornecedor": `Box` neutro), nome (`h2`) ou "Sem fornecedor", `User` + vendedor principal e `Phone` + `formatPhone` (sem vendedor: nada; "Sem fornecedor": `NO_SUPPLIER_ORDER_HINT`); fornecedor inativo: `BaseBadge neutral` "Fornecedor inativo"; à direita "Receber entrega" (`Package`; primário, secundário no "Sem fornecedor"), desabilitado enquanto outro cartão está em registro (D4). `DeliveryStrip` por entrega (da mais antiga): `CircleCheck` (`text-success`), `deliveryTitle` (negrito), "por {nome} · N insumos" (zero: "recebimentos cancelados"), `formatMoney(received_total)`, "Ver itens"/"Ocultar itens" (`aria-expanded`); aberta: tabela INSUMO · RECEBIDO · VALOR (nome e SKU; quantidade como digitada, "1 saco 25 kg"; `total_value`); recebido sem fornecedor: "Recebido sem fornecedor" sob o nome. Linhas pendentes: nome e `pendingNote` (âmbar se "não veio"); quantidade pedida (`quantityText`); valor estimado (`formatMoney` ou "sem preço"); `pendingBadge`. Em registro: "Receber entrega" vira "Registrando entrega" e entra o `DeliveryLinesEditor` no lugar das pendentes. **Entregue (compacto):** `CircleCheck`, fornecedor, `deliveredText` (várias entregas: "{N} entregas · última em …"), `received_total`, "N insumos", "Ver itens"; aberto: uma `DeliveryStrip` por entrega com os itens. As linhas recebidas aparecem só no "Ver itens". Celular: cabeçalho empilhado ("Receber entrega" em largura total); pendentes em duas linhas (nome e nota; quantidade, valor e selo). Rev. 3: `SupplierOrderCard` recebe `recordItems` (= `draft.items`).
- **9.5 `DeliveryLinesEditor.vue` (sem frame; aprovado):** por pendente: Insumo (nome e SKU); **Quantidade recebida** (`BaseDecimalInput`, `places` 3, 0 em g, ml, un e fardo; `suffix` unidade ou fardo da linha; já com a pedida; "Pedido: {quantidade}" em cinza se diferente); **Valor total pago** (`BaseDecimalInput`, `places` 2, `fixed`, `suffix` "R$", em branco); **Não veio** (`BaseCheckbox`, rótulo acessível "Não veio: {insumo}"; marcado: campos desabilitados, linha esmaecida, "Fica pendente para outra entrega."). Rodapé: "Total da entrega" (`formatMoney(deliveryTotal)`); "Cancelar" (secundário; com algo digitado pergunta, §10) e "Registrar entrega" (primário, `Check`: valida `deliveryLinesSchema` e abre o modal). Erros no campo, foco no primeiro; com fornecedor inativo, o alerta do §9.7 acima das linhas. Celular: bloco por linha (nome; os dois campos lado a lado; "Não veio"), botões em largura total. Tolera linha sem item (Rev. 3).
- **9.6 `ConfirmDeliveryDialog.vue`** (`BaseDialog size="md"`, `BaseIconTile` `Package`, "Confirmar entrega"): (1) "Confira a entrega de {fornecedor} antes de lançar no estoque." ("Sem fornecedor": "Confira a entrega dos insumos sem fornecedor antes de lançar no estoque."); (2) com mais de 6 linhas: "{N} insumos · {M} ficam pendentes" (parte com zero sai); (3) tabela INSUMO · QUANTIDADE · VALOR (os que vieram, depois os que não vieram em cinza com "Pendente" âmbar e "—"; cabeçalho e "Total do recebimento" fixos, lista rola com mais de 6); (4) com pendentes, `BaseAlert info` compacto: um: "{insumo} continua pendente e pode vir numa próxima entrega."; vários: "{M} insumos continuam pendentes e podem vir numa próxima entrega."; (5) "Data do recebimento" e "Hora" (obrigatórios, máscara, `CalendarDays`, `Clock`; agora ao abrir); (6) `User` + "Recebido por {useAuthStore().user.name}"; (7) com `withoutSupplier`: "Recebido sem fornecedor: o estoque entra e o preço do fornecedor não muda."; (8) "Voltar" (fecha, mantém o registro) e "Confirmar entrega" (`Check`, `loading`). Erros: data no campo; de linha fecham o modal; gerais em `BaseAlert danger` no topo. Celular: largura total, tabela rola por dentro.
- **9.7 Fornecedor inativo ou desvinculado (proposta §3.3, opção C):** **inativo** (`supplier.is_active = false`, preventivo): selo no cabeçalho; ao abrir o registro, `BaseAlert warning`: "Este fornecedor está inativo. Reative em Fornecedores ou receba sem fornecedor: o estoque entra e o preço do fornecedor não muda." com "Ir para Fornecedores" (link para `SUPPLIER_EDIT_ROUTE_NAME`, passa pelo guarda) e a caixa "Receber sem fornecedor" **já marcada**. **Desvinculado** (reativo): a entrega volta `SUPPLIER_NOT_LINKED` (ou `SUPPLIER_INACTIVE` se inativaram depois); o modal fecha; mesmo alerta no registro com "Este fornecedor não está mais vinculado a {insumo}. Vincule em Fornecedores ou receba sem fornecedor: …" e a caixa desmarcada; marcar e registrar manda `without_supplier: true`. O Pedido "Sem fornecedor" nunca mostra o alerta.

## 10. Ações e erros

| Ação | Confirmação (`BaseConfirmDialog neutral`) |
|------|-------------------------------------------|
| Cancelar o registro com algo digitado; abrir outro Pedido com registro sujo | "Descartar o registro desta entrega?" · "O que foi digitado nesta entrega será perdido." · "Descartar registro" / "Continuar registrando" |
| Sair da tela com registro sujo | "Sair sem registrar a entrega?" · "A entrega deste fornecedor ainda não foi registrada. Se sair agora, o que foi digitado será perdido." · "Sair sem registrar" / "Continuar registrando" |
| Registrar entrega | O modal do §9 é a confirmação |

Erros: §6.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A entrega manda todos os pendentes do Pedido, cada um em `received` ou `missed` (Purchasing 04 D11; evita `DELIVERY_ITEMS_MISMATCH`) |
| D2 | Quantidade na unidade ou fardo da compra, sem troca (o `PurchaseOut` não traz fardos ativos; proposta §3.2 B) |
| D3 | Só `total_value` (Purchasing 04 D13) |
| D4 | Um registro por vez; os outros "Receber entrega" desabilitados |
| D5 | "Recebido por" é o usuário logado; a API grava o mesmo nome (Purchasing 04 §6.1) |
| D6 | Inativo: aviso antes, "Receber sem fornecedor" já marcado; desvinculado: alerta depois da recusa (proposta §3.3, opção C) |
| D7 | Linha pendente sem ⋯ (Purchasing 04 D3, D12: o pendente sai por "Não veio" ou Concluir compra) |
| D8 | Pedidos com pendente primeiro (parcial, aguardando, "Sem fornecedor"), entregues no fim e compactos (decisão do usuário) |
| D9 | Data e hora com `BaseInput` mascarado como a Nova movimentação; `toInstant` copiado |
| D10 | Sem `notes` (o desenho não tem o campo; YAGNI) |
| D11 | Barra de ações e menu ⋯ do recebido ficam para a Purchasing 09 |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `specs/purchasing/README.md`; `features/purchasing/README.md`; Purchasing 06 de frontend (nota: o ramo "não rascunho" da `PurchaseView` monta `PurchaseReceive`).

## 13. Critérios de aceite

- [x] A compra Feita mostra cabeçalho, resumo com progresso e totais, e um cartão por Pedido na ordem do §9.3, como o frame 02.
- [x] "Receber entrega" abre o registro com os pendentes (quantidade pedida, valor em branco, "Não veio"); os outros "Receber entrega" ficam desabilitados.
- [x] "Registrar entrega" valida e abre o modal com o resumo, o aviso dos pendentes, data e hora de agora e "Recebido por {nome}", como os frames 03 e 04.
- [x] Confirmar grava a entrega com todos os pendentes em `received` ou `missed`; a faixa da entrega aparece com "Ver itens", e o que não veio fica "Pendente · não veio na entrega de {data}".
- [x] Último pendente recebido: a compra fica "Concluída" na mesma tela, com o aviso.
- [x] Fornecedor inativo: selo, aviso e "Receber sem fornecedor" marcado; desvinculado: alerta depois da recusa, e reenviar com `without_supplier`.
- [x] Erros do §6.3 no lugar certo; data no futuro no campo do modal.
- [x] Sair ou trocar de Pedido com registro começado pergunta.
- [x] Em 390 px os cartões e o registro empilham; o modal ocupa a largura e rola por dentro.
- [x] `npm run test`, `vue-tsc -p tsconfig.app.json` e `lint` passam; `check_harness` sem achados.
- [x] Verificação no navegador contra os frames `2132:1726`, `2132:1965`, `2124:1725` e `2126:1740` em 1280, 768 e 390 px com a API simulada; pilha real **não verificada** até a Purchasing 04 (backend). Movimentações com uma Entrada de compra: depende da Transactions 22.

## 14. Casos de teste

**`utils.test.ts`**
1. `sortOrders`: parcial, aguardando, "Sem fornecedor" com pendente, entregue, cancelado, nessa ordem.
2. `receiveProgress`: 3 recebidos, 5 pendentes, 1 cancelado → "3 de 8"; `ordersToReceive` conta os Pedidos com pendente.
3. `orderLines` e `deliveryLines` separam por entrega pelo `receipt.delivery_id`.
4. `pendingNote` e `pendingBadge`: com `missed_delivery` → "não veio na entrega de 18/12" e "Pendente"; sem → SKU e "Aguardando".
5. `deliveryTitle` e `deliveredText` (uma e duas entregas).
6. `toDeliveryBody`: recebido por unidade e por fardo, "Não veio" em `missed`, `supplier_id: null` no "Sem fornecedor", `received_at` com o fuso.
7. `deliveryTotal` soma só os que vieram.
8. `toDeliveryErrors`: `received.1.total_value` cai na segunda linha **enviada** (não na segunda pendente); `received_at` vai para a data.
9. `toInstant`: 31/02 e 24:00 inválidos; `nowParts` no formato da máscara.

**`service.test.ts`**
10. `getPurchase` lê uma compra Feita com `orders`, entregas, `receipt`, `receipts` e `missed_delivery`.
11. `receiveDelivery` manda o corpo do §6.2 e lê o `201`.
12. Pedido com status desconhecido → erro de validação.

**`schemas/delivery-form.schema.test.ts`**
13. Linha que veio sem valor → "Informe o valor total pago."; com valor 0 → o mesmo.
14. Quantidade 0 → "Informe a quantidade recebida."; 1,5 em `un` → inteiro.
15. Linha "Não veio" sem valor passa.
16. Todas "Não veio" → a mensagem do ao menos um.
17. Data inválida e data no futuro (relógio simulado) com as mensagens do §7.2.

**`composables/useReceiveDelivery.test.ts`**
18. Sucesso: cache atualizado, registro fechado, aviso `DELIVERY_SAVED_NOTICE`.
19. Resposta `completed`: aviso `PURCHASE_COMPLETED_NOTICE`.
20. `DELIVERY_ITEMS_MISMATCH`: modal fechado, alerta no cartão com "Recarregar compra".
21. `SUPPLIER_NOT_LINKED` (`received.0.purchase_item_id`): `supplierProblem='not_linked'` e erro na linha.
22. `SUPPLIER_INACTIVE` (`supplier_id`): `supplierProblem='inactive'`.
23. `RECEIVED_AT_IN_FUTURE`: erro na data, modal aberto.
24. `PURCHASE_NOT_PLACED`: relê a compra e avisa.
25. Reenvio com "Receber sem fornecedor" manda `without_supplier: true`.

**`components/PurchaseReceive.test.ts`**
26. Cabeçalho com nome, selo "Recebendo" e "CP-0042 · Feita em … por …"; "Voltar para Compras".
27. Resumo "3 de 8 insumos recebidos · 5 pendentes · 3 entregas a receber" e os dois totais.
28. Os cartões na ordem do §9.3; o entregue compacto no fim.
29. Abrir o registro de um Pedido desabilita os outros "Receber entrega".
30. Trocar de Pedido com registro sujo pergunta.
31. Sair da tela com registro sujo abre "Sair sem registrar a entrega?".

**`components/SupplierOrderCard.test.ts`**
32. Cabeçalho com fornecedor, vendedor e telefone formatado; sem vendedor, só o nome.
33. "Sem fornecedor": ícone neutro, texto de ajuda e botão secundário.
34. Faixa de entrega com título, "por {nome} · N insumos", total e "Ver itens" que mostra a tabela.
35. Linha pendente com "não veio na entrega de …" e "Pendente"; sem entrega, "Aguardando".
36. Pedido entregue compacto com "Entregue em … · por …" e "N insumos"; com duas entregas, "2 entregas · última em …".
37. Fornecedor inativo: selo "Fornecedor inativo".
38. Linha recebida sem fornecedor mostra "Recebido sem fornecedor" no "Ver itens".

**`components/DeliveryLinesEditor.test.ts`**
39. Linhas com a quantidade pedida e o sufixo da unidade ou fardo; valor em branco.
40. "Não veio" desabilita os campos e mostra "Fica pendente para outra entrega."
41. "Total da entrega" soma os valores digitados dos que vieram.
42. "Registrar entrega" com erro marca a linha e foca o primeiro campo; sem erro emite `register`.
43. Fornecedor inativo: alerta com "Ir para Fornecedores" e "Receber sem fornecedor" marcado.

**`components/ConfirmDeliveryDialog.test.ts`**
44. Texto com o fornecedor; tabela com os que vieram e, no fim, o pendente com "Pendente" e "—"; "Total do recebimento".
45. Mais de 6 linhas: contador "12 insumos · 2 ficam pendentes" e a lista com rolagem.
46. Aviso de um e de vários pendentes.
47. Data e hora de agora (relógio simulado) e "Recebido por {nome da sessão}".
48. Data no futuro mostra o erro no campo e não envia.
49. "Voltar" fecha e mantém o registro; "Confirmar entrega" envia.

**`views/PurchaseView.test.ts` (alterar)**
50. Compra Feita monta `PurchaseReceive` (sai o estado provisório da Purchasing 06).
