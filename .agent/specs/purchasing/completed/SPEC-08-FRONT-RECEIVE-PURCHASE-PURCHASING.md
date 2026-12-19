# Purchasing 08 — Receber compra: Pedidos, entrega e "Confirmar entrega" (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 06 de frontend](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (`PurchaseView`, `purchaseSchema`, `useNotice`); [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (backend, Revisão 1: `POST /purchases/{id}/deliveries`, campos de recebimento); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) Revisão 1 (`orders[]` com o vendedor principal) |
| Bloqueia     | Purchasing 09 (`SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md`, a escrever) (ajustes e encerramento entram nesta tela); Transactions 22 (`specs/transactions/SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md`, a escrever) deve entrar antes ou junto (a entrega grava Entradas com origem `purchasing`) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 5, 12, 15 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) E-01, E-02, Q-03; Figma **Pedidos 02 · Receber pedido** (`2132:1726`), **03 · Confirmar entrega** (`2132:1965`), **04 · Confirmar entrega · muitos insumos** (`2124:1725`), **05 · Entrega confirmada · itens abertos** (`2126:1740`) ([LINKS](../../../docs/purchasing/figma/LINKS.md)); [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md); desenhos sem frame aprovados em 2026-12-18 (proposta §3.2 e §3.3) |

> **Gate:** a verificação contra a pilha real fica **não verificada** até a Purchasing 04 (backend) estar implementada. Até lá, API simulada.

---

## 1. Objetivo

A compra **Feita** em `/compras/:purchaseId`: o resumo do recebimento e um cartão por **Pedido** (cada fornecedor e o "Sem fornecedor", decisão 22). "Receber entrega" abre o cartão em modo de registro: por insumo pendente, a **quantidade recebida**, o **valor total pago** ou **"Não veio"** (fica pendente para outra entrega). "Registrar entrega" abre o modal **"Confirmar entrega"** com o resumo, a data e a hora (padrão agora) e quem recebe; confirmar grava a entrega (E-01) e cada insumo recebido entra no estoque. A compra conclui sozinha quando nada fica pendente (E-02). Entregas confirmadas viram faixas com "Ver itens".

## 2. Escopo

**Dentro do escopo**
- O ramo "não rascunho" da `PurchaseView` (troca o estado provisório da Purchasing 06 §9.1).
- Cabeçalho, resumo com progresso, cartões de Pedido na ordem do §9.3, linhas pendentes, faixas de entrega e "Ver itens".
- Modo de registro (sem frame, desenho aprovado), modal "Confirmar entrega" (frames 03 e 04), erros da entrega.
- Fornecedor inativo (preventivo) e desvinculado (reativo), com "Ir para Fornecedores" e "Receber sem fornecedor" (proposta §3.3, opção C).
- Schemas dos campos de recebimento (`orders`, `receipt`, `receipts`, entregas) e `purchaseService.receiveDelivery`.

**Fora do escopo**
- Menu ⋯ da linha recebida (Corrigir valor, Cancelar recebimento), Concluir compra, Cancelar compra, a barra de ações no fim e a compra Concluída ou Cancelada em leitura: Purchasing 09. Nesta spec a linha recebida aparece sem o ⋯.
- Receber em outra unidade ou embalagem: fora da Onda 2 (proposta §3.2, recomendação B).
- Receber item a item fora de uma entrega: não existe (Purchasing 04 D11, D12).
- Observação (`notes`) da entrega: o desenho não tem o campo; a tela não manda.
- Origem "Compras" em Movimentações: Transactions 22.

---

## 3. Inventário do Figma

Frames lidos pelo Figma MCP em 2026-12-18 (só leitura), 1280 px; o modal com 512 px.

**Pedidos 02 · Receber pedido** (`2132:1726`)

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Voltar | "Voltar para Pedidos" | "Voltar para Compras" |
| Título | Nome da compra + selo "Recebendo" (azul) | Igual (`PurchaseStatusBadge`: "Feita" ou "Recebendo") |
| Subtítulo | "PD-0042 · Feito em 16/12/2026 às 17:40 por Marina Lopes" | "CP-0042 · Feita em {data} às {hora} por {nome}" |
| Botões do topo | "Cancelar pedido" (desabilitado) e "Concluir pedido" (primário, bandeira) | **Saem do topo**: barra no fim da tela, Purchasing 09 (decisão do usuário) |
| Resumo | "3 de 8 insumos recebidos · 5 pendentes · 3 entregas a receber", barra verde; "ESTIMADO NO PEDIDO R$ 992,30"; "RECEBIDO ATÉ AGORA R$ 261,30" | Igual, com "Estimado na compra"; barra `BaseProgress` tom de sucesso |
| Cartão de Pedido | `BaseIconTile` `Truck`; nome do fornecedor; `User` + vendedor principal e `Phone` + telefone; "Receber entrega" (primário, `Package`) | Igual |
| Faixa de entrega | `CircleCheck` verde; "Entrega de 18/12/2026 às 14:40"; "por Marina Lopes · 2 insumos"; total; "Ver itens" (`ChevronDown`) | Igual |
| Linha pendente | Nome; "H-012 · não veio na entrega de 18/12" (âmbar) ou só o SKU; quantidade; valor estimado; selo "Pendente" (âmbar) ou "Aguardando" (neutro); ⋯ | Igual; **sem o ⋯** (a linha pendente não tem ação: o desenho previa, a Purchasing 04 tirou o cancelamento de pendente, D3) |
| Cartão "Sem fornecedor" | `BaseIconTile` neutro `Box`; "Insumos do pedido sem fornecedor definido"; "Receber entrega" **secundário** | "Insumos da compra sem fornecedor definido"; botão secundário |
| Pedido entregue | Cartão compacto no fim: `CircleCheck`, fornecedor, "Entregue em 17/12/2026 às 09:10 · por Marina Lopes", total, "1 insumo", "Ver itens" | Igual |

**Pedidos 03 e 04 · Confirmar entrega** (`2132:1965`, `2124:1725`): `BaseDialog` com `BaseIconTile` `Package`, título "Confirmar entrega", fechar; "Confira a entrega de {fornecedor} antes de lançar no estoque."; no 04, "12 insumos · 2 ficam pendentes"; tabela INSUMO · QUANTIDADE · VALOR com cabeçalho e linha "Total do recebimento" fixos e a lista rolando (cerca de 6 linhas); a linha que não veio em cinza, "Pendente" (âmbar) e "—", no fim; "DATA DO RECEBIMENTO *" (`CalendarDays`) e "HORA *" (`Clock`); `User` + "Recebido por {nome}"; rodapé cinza com "Voltar" e "Confirmar entrega" (`Check`). Esta spec: igual, com o aviso dos pendentes do §9.6.

**Pedidos 05 · Entrega confirmada · itens abertos** (`2126:1740`): "Ocultar itens" (`ChevronUp`); tabela INSUMO · RECEBIDO · VALOR, com "1 saco 25 kg" e o ⋯ (Corrigir valor, Cancelar recebimento). Esta spec: a tabela, sem o ⋯ (Purchasing 09).

**Sobras e diferenças do desenho** (a spec e a UI-01 vencem):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Vocabulário | "pedido" no topo | "compra" (REVISOES-ONDA-2 §1); o cartão do fornecedor é o Pedido e não traz a palavra "Pedido" |
| Botões Cancelar e Concluir no topo | No cabeçalho | No fim da tela (Purchasing 09) |
| ⋯ na linha pendente | Botão sem itens | Sem botão (nenhuma ação no pendente) |
| Hex e verdes soltos (`#10b981`, `#eff6ff`) | Valores do arquivo | Tokens (`success`, `info`) |
| Modo de registro | **Sem frame** (só textos aprovados) | §9.5 (desenho mínimo aprovado) |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── constants.ts                                # ALTERAR — textos e avisos (§8.1)
├── types.ts                                    # ALTERAR — SupplierOrder, Delivery, Receipt, DeliveryDraft...
├── utils.ts                                    # ALTERAR — ordem dos Pedidos, progresso, entrega, erros (§8.3)
├── utils.test.ts                               # ALTERAR — casos 1 a 9
├── service.ts                                  # ALTERAR — receiveDelivery (§8.2)
├── service.test.ts                             # ALTERAR — casos 10 a 12
├── schemas/
│   ├── purchase.schema.ts                      # ALTERAR — campos de recebimento (§7.1)
│   ├── delivery-form.schema.ts                 # CRIAR — o registro e a data e hora (§7.2)
│   └── delivery-form.schema.test.ts            # CRIAR — casos 13 a 17
├── composables/
│   ├── useDeliveryDraft.ts                     # CRIAR — o cartão em registro (§8.4)
│   ├── useReceiveDelivery.ts                   # CRIAR — envio e erros (§8.5)
│   └── useReceiveDelivery.test.ts              # CRIAR — casos 18 a 25
├── components/
│   ├── PurchaseReceive.vue                     # CRIAR — a tela da compra Feita (§9.1)
│   ├── PurchaseReceive.test.ts                 # CRIAR — casos 26 a 31
│   ├── ReceiveSummaryCard.vue                  # CRIAR — progresso e totais (§9.2)
│   ├── SupplierOrderCard.vue                   # CRIAR — o Pedido (§9.4)
│   ├── SupplierOrderCard.test.ts               # CRIAR — casos 32 a 38
│   ├── DeliveryStrip.vue                       # CRIAR — faixa de entrega e "Ver itens" (§9.4)
│   ├── DeliveryLinesEditor.vue                 # CRIAR — o modo de registro (§9.5)
│   ├── DeliveryLinesEditor.test.ts             # CRIAR — casos 39 a 43
│   ├── ConfirmDeliveryDialog.vue               # CRIAR — o modal (§9.6)
│   └── ConfirmDeliveryDialog.test.ts           # CRIAR — casos 44 a 49
└── views/
    ├── PurchaseView.vue                        # ALTERAR — o ramo "não rascunho" monta `PurchaseReceive`
    └── PurchaseView.test.ts                    # ALTERAR — caso 50
```

Conferido (2026-12-18): o nome de quem está logado vem de `useAuthStore().user.name` (`features/auth/store.ts:31`; ler a sessão pela store do `auth` é a exceção permitida, `frontend-architecture.md` §3.3). A data e a hora usam o mesmo desenho da Nova movimentação (`BaseInput` com máscara `##/##/####` e `##:##`, `CalendarDays` e `Clock`; `movements/components/MovementDrawer.vue:334`), e a função `toInstant` (`movements/schemas/movement-form.schema.ts:55`) é **copiada** para `utils.ts` (uma feature não importa outra). `BaseDialog` tem `size` `md` = 512 px; `BaseCheckbox` e `BaseProgress` existem. A rota do Editar fornecedor (`SUPPLIER_EDIT_ROUTE_NAME`) é desta mesma feature.

---

## 5. Rota e navegação

Sem rota nova: `/compras/:purchaseId` (Purchasing 06 §5). Quando a compra muda de situação na tela (Fazer compra, conclusão automática), a URL fica.

- Breadcrumb: "Início › Compras › Compra".
- `<h1>`: o nome da compra.
- O modo de registro é estado da tela: sair dela com um registro começado pede "Sair sem registrar a entrega?" (`useLeaveGuard`).

---

## 6. Contrato consumido

### 6.1. Rotas

| Chamada | Corpo | Resposta | Spec |
|---------|-------|----------|------|
| `GET /purchasing/purchases/{purchase_id}` | — | `PurchaseOut` com `orders[]`, `received_total`, `active_receipts` e, por linha, `receipt`, `receipts`, `received_quantity_display`, `difference_display`, `missed_delivery` | Purchasing 02 §4.3 e §6.7a; 04 §5.2, §6.5 |
| `POST /purchasing/purchases/{purchase_id}/deliveries` | `ReceiveDeliveryRequest` (§6.2) | `201 SuccessResponse[PurchaseOut]` | Purchasing 04 §4.1 |

### 6.2. Corpo da entrega

```json
{
  "supplier_id": "6f1c…",
  "received": [
    { "purchase_item_id": "a1…", "quantity": "8", "unit": "kg", "total_value": "302.40" },
    { "purchase_item_id": "b2…", "quantity": "1", "package_id": "c3…", "total_value": "290.00" }
  ],
  "missed": ["d4…"],
  "received_at": "2026-12-18T14:40:00-03:00",
  "without_supplier": false
}
```

- `supplier_id`: o do Pedido; `null` no "Sem fornecedor".
- `received` e `missed` cobrem **exatamente** os pendentes do Pedido (Purchasing 04 D11). A tela manda todos: cada pendente vai num dos dois.
- `quantity` e `unit`/`package_id`: os da **linha da compra** (a tela não troca a unidade, §2); a quantidade é a digitada, em texto.
- `total_value`: o valor total pago, 2 casas, maior que zero.
- `received_at`: a data e a hora do modal, com o fuso do navegador (`toISOString` de `toInstant`); nunca no futuro.
- `without_supplier`: `true` só pelo caminho "Receber sem fornecedor" (§9.7).
- Sem `notes`.

### 6.3. Erros da entrega

| Código | Status | `field` | Tela |
|--------|--------|---------|------|
| `VALIDATION_ERROR` | 422 | `received.{i}.quantity`, `.total_value`, `received_at`... | No campo (linha do registro ou data do modal) |
| `DELIVERY_EMPTY` | 422 | `received` | Alerta no cartão (a validação local já impede) |
| `DELIVERY_ITEMS_MISMATCH` | 409 | — | Fecha o modal; alerta no cartão com a mensagem e "Recarregar compra" (sai do registro e relê) |
| `PURCHASE_NOT_PLACED` | 409 | — | Fecha, relê a compra e avisa "Esta compra não está mais aguardando recebimento." |
| `PURCHASE_NOT_FOUND` | 404 | — | Estado "Compra não encontrada" (Purchasing 06 §9.1) |
| `ITEM_INACTIVE`, `SUPPLIER_NOT_LINKED` | 409/422 | `received.{i}.purchase_item_id` | `ITEM_INACTIVE`: na linha do registro. `SUPPLIER_NOT_LINKED`: na linha **e** o alerta do §9.7 |
| `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `PACKAGE_QUANTITY_NOT_EXACT` | 404/409/422 | `received.{i}.unit` / `.package_id` / `.quantity` | Na linha do registro |
| `SUPPLIER_INACTIVE` | 409 | `supplier_id` | Alerta do §9.7 |
| `RECEIVED_AT_IN_FUTURE` | 422 | `received_at` | No campo Data do modal (o modal fica aberto) |
| `FORBIDDEN_ROLE` | 403 | — | Alerta no modal com a mensagem do servidor |
| Rede, 5xx, `INVALID_RESPONSE` | — | — | Alerta no modal; o digitado fica |

`i` é o índice em `received`; a tela guarda o `purchase_item_id` de cada posição para achar a linha. Erros de linha fecham o modal e voltam ao registro com a linha marcada. Decisão pelo `code`.

---

## 7. Schemas

### 7.1. `schemas/purchase.schema.ts` (acréscimos; espelham a Purchasing 04 §5.2 e a 02 §5)

```ts
export const movementRefSchema = z.object({ id: z.uuid(), code: z.string() })

export const receiptSchema = z.object({
  id: z.uuid(),
  delivery_id: z.uuid(),
  status: z.enum(['active', 'reversed']),
  movement: movementRefSchema,
  quantity: decimalText,
  unit: unitSchema.nullable(),
  package: packageRefSchema.nullable(),
  quantity_display: decimalText,
  total_value: decimalText,
  unit_price: decimalText,
  supplier: supplierRefSchema.nullable(), // null = received without supplier
  received_at: isoDateTime,
  received_by_name: z.string(),
  created_at: isoDateTime,
  reversed_at: isoDateTime.nullable(),
  reversed_by_name: z.string().nullable(),
  reversal_reason: z.string().nullable(),
  reversal_movement: movementRefSchema.nullable(),
  replaces_receipt_id: z.uuid().nullable(),
})

export const deliverySchema = z.object({
  id: z.uuid(),
  received_at: isoDateTime,
  received_by_name: z.string(),
  created_at: isoDateTime,
  received_count: z.number().int().nonnegative(),
  received_total: decimalText,
})

export const supplierOrderSchema = z.object({
  supplier: z
    .object({
      id: z.uuid(),
      name: z.string().min(1),
      is_active: z.boolean(),
      primary_vendor: z.object({ name: z.string(), phone: z.string() }).nullable(),
    })
    .nullable(), // null = "Sem fornecedor"
  status: z.enum(['awaiting', 'partial', 'delivered', 'cancelled']),
  item_ids: z.array(z.uuid()),
  items_count: z.number().int().nonnegative(),
  pending_count: z.number().int().nonnegative(),
  estimated_total: decimalText,
  received_total: decimalText,
  deliveries: z.array(deliverySchema), // oldest first
})

// purchaseItemSchema gains:
//   receipt: receiptSchema.nullable(), receipts: z.array(receiptSchema),
//   received_quantity_display: decimalText.nullable(), difference_display: decimalText.nullable(),
//   missed_delivery: z.object({ id: z.uuid(), received_at: isoDateTime }).nullable()
// purchaseSchema gains: received_total: decimalText, active_receipts: z.number().int().nonnegative(),
//   and `orders` becomes z.array(supplierOrderSchema)
```

### 7.2. `schemas/delivery-form.schema.ts`

```ts
export const deliveryLineSchema = z.object({
  purchaseItemId: z.uuid(),
  missed: z.boolean(), // "Não veio"
  quantity: z.string(), // BaseDecimalInput text; prefilled with the ordered quantity
  totalValue: z.string(), // R$, '' when blank
})

export const deliveryLinesSchema = z
  .array(deliveryLineSchema)
  .superRefine(/* per line that came: quantity > 0 ("Informe a quantidade recebida."), whole in g/ml/un and
                  packages ("Use um número inteiro de {unidade}."); totalValue > 0 ("Informe o valor total pago.");
                  at least one line came ("Marque ao menos um insumo como recebido. Se nada chegou, não registre a entrega.") */)

export const deliveryWhenSchema = z
  .object({ date: z.string(), time: z.string() })
  .superRefine(/* toInstant valid ("Informe a data e a hora do recebimento."); not in the future
                  ("A data do recebimento não pode ser no futuro.") */)
```

---

> **Revisão 1 (2026-12-19):** implementada. Desvios: (1) `useReceiveDelivery.submit` recebe também os itens pendentes (`items`), para montar `unit`/`package_id` da linha; (2) "Receber entrega" dos outros Pedidos fica desabilitado em registro (D4); a pergunta de trocar de Pedido (§10) só aparece se o evento `receive` chegar a um cartão bloqueado, pois o botão não clica; (3) a data e a hora do modal são validadas no modal (`deliveryWhenSchema`) e só então enviadas; (4) Concluída e Cancelada passam por `PurchaseReceive`, sem ações até a Purchasing 09. Não verificado: navegador e pilha real.

> **Revisão 2 (2026-12-19):** a Purchasing 09 preencheu o ponto de encaixe (barra, aviso e diálogos em `PurchaseReceive`) e `deliveryLines` virou `deliveryLinesWithTrail` (inclui os recebimentos estornados).

> **Revisão 3 (2026-12-19):** a verificação no navegador com o backend real achou um erro de render na segunda entrega de uma compra (Pedido que continua com pendentes depois da resposta): o editor lia os pendentes novos da compra com as linhas antigas do registro. `SupplierOrderCard` ganhou `recordItems` (a fotografia do registro, `draft.items`) e o editor tolera linha sem item; teste de regressão em `PurchaseView.test.ts`. Aprendizado em `docs/purchasing/learn/`.

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const DELIVERY_MODAL_SCROLL_ROWS = 6 // frame 04: about 6 rows, header and total fixed
export const DELIVERY_SAVED_NOTICE = 'Entrega registrada. Os insumos recebidos entraram no estoque.'
export const PURCHASE_COMPLETED_NOTICE = 'Entrega registrada. Todos os insumos foram recebidos e a compra foi concluída.'
export const PURCHASE_NOT_PLACED_NOTICE = 'Esta compra não está mais aguardando recebimento.'
export const NO_SUPPLIER_ORDER_HINT = 'Insumos da compra sem fornecedor definido'
```

### 8.2. `service.ts`

```ts
receiveDelivery(purchaseId, body: ReceiveDeliveryBody): Promise<Purchase> // POST .../deliveries, 201
```

### 8.3. `utils.ts` (acréscimos, funções puras)

```ts
sortOrders(orders): SupplierOrder[]
// pending first (partial, then awaiting; within each, API order with "Sem fornecedor" last), then delivered, then cancelled
receiveProgress(purchase): { received: number; total: number; pending: number; ordersToReceive: number }
// total ignores cancelled lines; ordersToReceive = Pedidos with pending_count > 0
orderLines(purchase, order): { pending: PurchaseItem[]; received: PurchaseItem[] } // pending first, by position
deliveryLines(purchase, delivery): PurchaseItem[] // lines whose active receipt belongs to the delivery
pendingNote(item): string // "H-012 · não veio na entrega de 18/12" | "H-012"
pendingBadge(item): { label: 'Pendente' | 'Aguardando'; tone: 'amber' | 'neutral' } // Pendente after a missed delivery
deliveryTitle(delivery): string // "Entrega de 18/12/2026 às 14:40"
deliveredText(order): string // "Entregue em 17/12/2026 às 09:10 · por Marina Lopes" (last delivery)
toDeliveryBody(order, lines, when, withoutSupplier): ReceiveDeliveryBody
deliveryTotal(lines): string // sum of total_value of the lines that came
toDeliveryErrors(apiError, sentIds): { lines: Record<itemId, Record<field, string>>; when: string | null; alert: … }
toInstant(date, time): Date | null // copy of the movements one
nowParts(): { date: 'DD/MM/AAAA'; time: 'HH:MM' }
```

### 8.4. `useDeliveryDraft()`

Um registro por vez: `openFor(order)` cria as linhas dos pendentes (quantidade pedida, valor em branco, "Não veio" desmarcado), `close()`, `activeKey` (o `supplier_id` ou `'none'`), `lines`, `withoutSupplier`, `isDirty` (algo digitado ou marcado). Abrir outro Pedido com um registro sujo pergunta "Descartar o registro desta entrega?" (§10).

### 8.5. `useReceiveDelivery(purchaseId)`

`submit(order, lines, when, withoutSupplier)`: `receiveDelivery` → cache `purchasingKeys.purchase(id)` com a resposta, `invalidate(purchasingKeys.all)`, fecha o modal e o registro, aviso `DELIVERY_SAVED_NOTICE` (ou `PURCHASE_COMPLETED_NOTICE` se a resposta veio `completed`). Erros pelo §6.3, em `feedback` (`modal`, `card`, `lines`, `supplierProblem: 'inactive' | 'not_linked' | null`). `submitting` desabilita os botões do modal.

---

## 9. Componentes

### 9.1. `PurchaseReceive.vue`

Props: `purchase: Purchase`. `<section aria-labelledby="purchase-title" class="mx-auto flex max-w-5xl flex-col gap-6 pb-4">`:

1. "Voltar para Compras" (passa pelo guarda).
2. Cabeçalho: `h1` com o nome, `PurchaseStatusBadge`, e "CP-0042 · Feita em {data} às {hora} por {placed_by_name}".
3. `ReceiveSummaryCard`.
4. Os Pedidos em `sortOrders`: os com pendente em `SupplierOrderCard` cheio; os entregues em cartão compacto (§9.4).
5. Ponto de encaixe da Purchasing 09: a barra de ações no fim (esta spec não desenha nada ali).
6. `ConfirmDeliveryDialog`, `useLeaveGuard(draft.isDirty)` e o aviso flutuante.

Concluída e Cancelada passam por esta mesma tela; o que muda nelas é da Purchasing 09 (até lá, mostram os Pedidos sem "Receber entrega", porque não há pendentes ou a compra não aceita entrega).

### 9.2. `ReceiveSummaryCard.vue`

Cartão em uma linha (no celular, empilhado): à esquerda "{received} de {total} insumos recebidos" (negrito) e "· {pending} pendentes · {ordersToReceive} entregas a receber" (cinza; partes com zero saem), e `BaseProgress` (`value` received, `max` total, tom de sucesso, `label` "Progresso do recebimento: {received} de {total} insumos"); separador; "ESTIMADO NA COMPRA" e `estimated_total`; separador; "RECEBIDO ATÉ AGORA" e `received_total` (`formatMoney`).

### 9.3. Ordem e textos dos Pedidos

`sortOrders` (§8.3). Dentro do cartão: as faixas de entrega (da mais antiga para a mais nova), depois as linhas pendentes. As linhas recebidas aparecem só no "Ver itens" de cada entrega.

### 9.4. `SupplierOrderCard.vue` e `DeliveryStrip.vue`

**Pedido com pendente (cheio):**
- Cabeçalho: `BaseIconTile` (`Truck` tom de marca; "Sem fornecedor": `Box` neutro), nome do fornecedor (`h2`) ou "Sem fornecedor", e embaixo `User` + vendedor principal e `Phone` + `formatPhone(phone)` (sem vendedor: nada; "Sem fornecedor": `NO_SUPPLIER_ORDER_HINT`). Fornecedor inativo: `BaseBadge neutral` "Fornecedor inativo" ao lado do nome. À direita, "Receber entrega" (`Package`; primário; secundário no "Sem fornecedor"), desabilitado enquanto outro cartão está em registro.
- `DeliveryStrip` por entrega: `CircleCheck` (`text-success`), `deliveryTitle` (negrito), "por {nome} · N insumos" (com `received_count`; zero: "recebimentos cancelados"), `formatMoney(received_total)`, "Ver itens"/"Ocultar itens" (`aria-expanded`). Aberta: tabela INSUMO · RECEBIDO · VALOR com as linhas da entrega (nome e SKU; quantidade como digitada, "1 saco 25 kg"; `total_value`). Recebido sem fornecedor: embaixo do nome, "Recebido sem fornecedor".
- Linhas pendentes: nome e `pendingNote` (âmbar quando "não veio"); quantidade pedida (`quantityText` da 06); valor estimado (`formatMoney` ou "sem preço"); `pendingBadge`.
- Em registro: o cabeçalho troca "Receber entrega" pelo texto "Registrando entrega", e no lugar das linhas pendentes entra o `DeliveryLinesEditor`.

**Pedido entregue (compacto, frame 02):** `CircleCheck`, fornecedor, `deliveredText` (com mais de uma entrega: "{N} entregas · última em …"), `received_total` e "N insumos", "Ver itens". Aberto: uma `DeliveryStrip` por entrega, já com os itens.

Celular: cabeçalho empilhado ("Receber entrega" em largura total); linhas pendentes em duas linhas (nome e nota; quantidade, valor e selo).

### 9.5. `DeliveryLinesEditor.vue` (sem frame; desenho aprovado)

Uma linha por pendente do Pedido:

| Coluna | Conteúdo |
|--------|----------|
| Insumo | Nome e SKU |
| Quantidade recebida | `BaseDecimalInput` (`places` 3; 0 em `g`, `ml`, `un` e embalagem), `suffix` com a unidade ou o nome da embalagem da linha, já com a quantidade pedida; abaixo, "Pedido: {quantidade}" em cinza quando diferente |
| Valor total pago | `BaseDecimalInput` (`places` 2, `fixed`, `suffix` "R$"), em branco |
| Não veio | `BaseCheckbox` "Não veio" (rótulo acessível "Não veio: {insumo}"). Marcado: os dois campos ficam desabilitados e a linha esmaece, com "Fica pendente para outra entrega." |

Rodapé: "Total da entrega" e `formatMoney(deliveryTotal)`; "Cancelar" (secundário; com algo digitado pergunta, §10) e "Registrar entrega" (primário, `Check`), que valida (`deliveryLinesSchema`) e abre o modal. Erros no campo da linha; o foco vai ao primeiro. Com o fornecedor inativo, o alerta do §9.7 aparece acima das linhas.

Celular: cada linha vira um bloco com o nome em cima, os dois campos lado a lado e "Não veio" embaixo; rodapé com os botões em largura total.

### 9.6. `ConfirmDeliveryDialog.vue` (frames 03 e 04)

`BaseDialog` `size="md"`, `BaseIconTile` `Package`, título "Confirmar entrega".

1. Texto: "Confira a entrega de {fornecedor} antes de lançar no estoque." ("Sem fornecedor": "Confira a entrega dos insumos sem fornecedor antes de lançar no estoque.").
2. Com mais de `DELIVERY_MODAL_SCROLL_ROWS` linhas: "{N} insumos · {M} ficam pendentes" (parte com zero sai).
3. Tabela INSUMO · QUANTIDADE · VALOR: os que vieram (quantidade com a unidade, valor em negrito) e, no fim, os que não vieram (nome em cinza, "Pendente" em âmbar, "—"); cabeçalho e "Total do recebimento" fixos, a lista rola por dentro com mais de 6 linhas.
4. Com pendentes: `BaseAlert` `info` compacto — um: "{insumo} continua pendente e pode vir numa próxima entrega."; vários: "{M} insumos continuam pendentes e podem vir numa próxima entrega."
5. `BaseField` "Data do recebimento" e "Hora" (obrigatórios, máscara, `CalendarDays` e `Clock`), com agora ao abrir.
6. `User` + "Recebido por {useAuthStore().user.name}".
7. "Recebido sem fornecedor: o estoque entra e o preço do fornecedor não muda." quando `withoutSupplier`.
8. Rodapé: "Voltar" (secundário; fecha e mantém o registro) e "Confirmar entrega" (primário, `Check`, `loading` ao enviar).

Erros: data no campo; os de linha fecham o modal (§6.3); os gerais em `BaseAlert danger` no topo do modal. Celular: largura total, a tabela rola por dentro.

### 9.7. Fornecedor inativo ou desvinculado (proposta §3.3, opção C, aprovada)

- **Inativo** (`order.supplier.is_active = false`, preventivo): selo "Fornecedor inativo" no cabeçalho; ao abrir o registro, `BaseAlert warning`: "Este fornecedor está inativo. Reative em Fornecedores ou receba sem fornecedor: o estoque entra e o preço do fornecedor não muda." com "Ir para Fornecedores" (link para `SUPPLIER_EDIT_ROUTE_NAME` com o `supplierId`, nova navegação que passa pelo guarda) e a caixa "Receber sem fornecedor", **já marcada**.
- **Desvinculado** (reativo; só a API sabe): a entrega volta `SUPPLIER_NOT_LINKED` (ou `SUPPLIER_INACTIVE`, se inativaram depois de abrir a tela). O modal fecha; o mesmo alerta aparece no registro com o texto "Este fornecedor não está mais vinculado a {insumo}. Vincule em Fornecedores ou receba sem fornecedor: …", e a caixa "Receber sem fornecedor" desmarcada. Marcar e registrar de novo manda `without_supplier: true`.
- O Pedido "Sem fornecedor" nunca mostra o alerta.

---

## 10. Ações e erros

| Ação | Confirmação | Texto |
|------|-------------|-------|
| Cancelar o registro com algo digitado | `BaseConfirmDialog` `tone="neutral"` | "Descartar o registro desta entrega?" · "O que foi digitado nesta entrega será perdido." · "Descartar registro" / "Continuar registrando" |
| Abrir outro Pedido com registro sujo | O mesmo diálogo | Igual |
| Sair da tela com registro sujo | `BaseConfirmDialog` `tone="neutral"` | "Sair sem registrar a entrega?" · "A entrega deste fornecedor ainda não foi registrada. Se sair agora, o que foi digitado será perdido." · "Sair sem registrar" / "Continuar registrando" |
| Registrar entrega | O modal do §9.6 é a confirmação | — |

Erros: §6.3.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A entrega manda todos os pendentes do Pedido, cada um em `received` ou `missed` | Purchasing 04 D11 (tudo ou nada); evita `DELIVERY_ITEMS_MISMATCH` por tela incompleta |
| D2 | Quantidade na unidade ou embalagem da compra; sem troca de unidade | Desenho aprovado (proposta §3.2 B): o `PurchaseOut` não traz as embalagens ativas e o desenho só pede quantidade e valor |
| D3 | Só `total_value` | Purchasing 04 D13 e o desenho ("Valor total pago") |
| D4 | Um registro por vez; os outros "Receber entrega" desabilitados | Desenho aprovado; uma entrega é uma ação de um fornecedor |
| D5 | "Recebido por" é o usuário logado; a API grava o mesmo nome | Purchasing 04 §6.1 (`received_by_name = ctx.name`); o desenho tirou a escolha do responsável |
| D6 | Inativo: aviso antes, "Receber sem fornecedor" já marcado; desvinculado: alerta depois da recusa | Proposta §3.3, opção C (aprovada): a tela só sabe do inativo pelo `is_active` |
| D7 | Linha pendente sem ⋯ | A Purchasing 04 tirou o cancelamento do pendente (D3, D12); o pendente sai por "Não veio" ou por Concluir compra |
| D8 | Pedidos com pendente primeiro (parcial, aguardando, "Sem fornecedor"), entregues no fim e compactos | Decisão do usuário no design ("fornecedores e insumos já recebidos vão para o fim") |
| D9 | Data e hora com `BaseInput` mascarado, como a Nova movimentação; `toInstant` copiado | Não há componente de data simples no sistema; uma feature não importa outra |
| D10 | Sem `notes` | O desenho não tem o campo (YAGNI) |
| D11 | Barra de ações e menu ⋯ do recebido ficam para a Purchasing 09 | Divisão aprovada: esta spec é o recebimento; a 09, os ajustes e o encerramento |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `specs/purchasing/README.md` (situação).
- `frontend/src/features/purchasing/README.md`: arquivos novos.
- Purchasing 06 de frontend: nota de revisão (o ramo "não rascunho" da `PurchaseView` passou a montar `PurchaseReceive`).

---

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
6. `toDeliveryBody`: recebido por unidade e por embalagem, "Não veio" em `missed`, `supplier_id: null` no "Sem fornecedor", `received_at` com o fuso.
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
39. Linhas com a quantidade pedida e o sufixo da unidade ou embalagem; valor em branco.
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
