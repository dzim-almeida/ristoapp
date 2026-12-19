# Purchasing 06 — Nova compra e rascunho (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 05 de frontend](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (rotas, schemas, `purchaseService`, chaves, selo); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (backend: criar, editar, confirmar, descartar, detalhe, `item-options`), **com a Revisão 2** (§6.1); [Inventory 53](../../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (`GET /inventory/items/{item_id}/suppliers`, já implementada) |
| Bloqueia     | Purchasing 07 (Sugestão de Compras entra nesta tela); Purchasing 08 (a mesma rota `:purchaseId` mostra a compra Feita) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 10, 11, 13 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-01, P-03 a P-05, T-01 a T-03, §12; Figma **Pedidos 01 · Novo pedido** (`2112:1725`, [LINKS](../../../docs/purchasing/figma/LINKS.md)); [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md); desenhos sem frame aprovados pelo usuário em 2026-12-18 |

> **Revisão 1 (2026-12-18) — Revisão 2 da Purchasing 02 aprovada (coordenadora e usuário):** o `PurchaseItemOut` do rascunho traz `category`, `stock`, `last_purchase` e `packages` exatamente como o §7.1 desta spec (Purchasing 02 §5 e casos 67 a 75). Saem o aviso de "pendente" e o plano B das embalagens por `GET /inventory/items/{item_id}`: as linhas do rascunho já trazem `packages`. Essa leitura continua só para a linha incluída pela sugestão e ainda não salva ([Purchasing 07](./SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md) §8.4).

> **Gate:** a verificação contra a pilha real fica **não verificada** até a Purchasing 02 (com a Revisão 2) estar implementada. Até lá, API simulada.

---

## 1. Objetivo

Montar uma compra: **Nova compra** em `/compras/nova` e o **rascunho** em `/compras/:purchaseId` (P-01, P-03, P-04). A tela tem "Dados da compra" (nome e descrição) e "Insumos da compra": busca de insumo, uma linha por insumo com estoque, quantidade, fornecedor e estimativa, a linha aberta para editar quantidade, unidade ou embalagem e fornecedor (com o preço de referência e o subtotal), e o total estimado. A barra no fim tem **Descartar rascunho**, **Salvar rascunho** e **Fazer compra** (P-05, status Feita). O rascunho não tem prazo (decisão 13).

## 2. Escopo

**Dentro do escopo**
- Rotas `compras-nova` (`/compras/nova`) e `compras-compra` (`/compras/:purchaseId`); a `PurchaseView` decide pela situação: rascunho → editor desta spec; as outras → a tela da Purchasing 08.
- Nova compra local até o primeiro salvamento (`POST`); rascunho gravado com `PATCH` (lista completa e `expected_updated_at`).
- Busca de insumo (`item-options`), inclusão com o fornecedor sugerido, linha resumida e aberta, troca de fornecedor (`GET /inventory/items/{item_id}/suppliers`), unidade ou embalagem, remover, total estimado e "N sem preço, fora do total".
- Fazer compra (`confirm`), Descartar rascunho (`DELETE`), sair sem salvar, conflito `PURCHASE_CHANGED`, erros por campo e por linha.
- Ponto de encaixe do cartão "Sugestão de Compras" (Purchasing 07), entre os dois cartões.

**Fora do escopo**
- Sugestão de Compras: Purchasing 07.
- Compra Feita, recebimento e encerramento: Purchasing 08 e 09.
- Reordenar linhas (o `PATCH` aceita a ordem, mas a tela não oferece arrastar): fora; a ordem é a de inclusão.
- Telefone do vendedor no rascunho: só o nome (decisão do usuário, P3; `ItemSupplierOut` não traz o telefone).
- Fornecedor de outro insumo, vínculo novo ou preço novo daqui: é em Fornecedores.

---

## 3. Inventário do Figma

Frame **Pedidos 01 · Novo pedido** (`2112:1725`), lido pelo Figma MCP em 2026-12-18 (só leitura), 1280 px.

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Voltar | "Voltar para Pedidos" (secundário, `ArrowLeft`) | "Voltar para Compras" |
| Título | "Novo pedido" + selo "Rascunho" | "Nova compra" + `PurchaseStatusBadge` "Rascunho" |
| Subtítulo | "PD-0043 · Criado por Marina Lopes em 18/12/2026 · Salvo às 14:32" | "CP-0043 · Criada por {nome} em {data} · Salva às {hora}"; antes de gravar: "Ainda não salva" |
| Cartão de dados | "Dados do pedido" (`BaseIconTile` com prancheta); "NOME DO PEDIDO *"; "DESCRIÇÃO (opcional)" | "Dados da compra" (`ClipboardList`); "Nome da compra" obrigatório; "Descrição" opcional, contador `N/500` |
| Cartão "Sugestão de Compras" | Entre os dois cartões | Purchasing 07 (aqui só o lugar) |
| Cartão de insumos | "Insumos do pedido" (`ShoppingCart`) + chip "6 insumos"; busca "Buscar insumo por nome para adicionar ao pedido" | "Insumos da compra" + "N insumos"; busca "Buscar insumo por nome para adicionar à compra" |
| Cabeçalho da tabela | INSUMO · ESTOQUE · QUANTIDADE · FORNECEDOR · ESTIMATIVA · ações | Igual |
| Grupo "No pedido" + chip | Faixa cinza antes das linhas | **Sai**: há um grupo só (sobra de design das alternativas com grupos) |
| Linha | Nome; "SKU · categoria"; estoque; quantidade ("8 kg", "1 cx 6 L" e "= 6 L" embaixo); fornecedor ("Sem fornecedor" em cinza); estimativa ("—" e selo "Sem preço"); abrir (`ChevronDown`) e lixeira | Igual (§9.4) |
| Linha aberta | Borda esquerda vermelha; faixa "ESTOQUE · USO POR DIA · PREVISÃO DE ACABAR · ÚLTIMA COMPRA" ("~2 dias · 20/12" em vermelho; "R$ 5,20/kg · 09/12"); campos "QUANTIDADE *" (com a unidade dentro), "UNIDADE OU EMBALAGEM *", "FORNECEDOR" ("Hortifrúti São José — R$ 5,20/kg"); "Vendedor principal: José Santos" + telefone; rodapé "PREÇO DE REFERÊNCIA R$ 5,20/kg · do fornecedor" e "SUBTOTAL R$ 46,80" | Igual, **sem o telefone** (P3) e com a borda pelo token `primary-soft-border` |
| Rodapé da tabela | "6 insumos · (i) 1 sem preço, fora do total" e "Total estimado R$ 506,00" | Igual |
| Barra de ações | "Descartar rascunho" (texto vermelho, lixeira) · "Alterações não salvas" · "Salvar rascunho" (secundário) · "Fazer pedido" (primário, `CircleCheck`) | Igual, com "Fazer compra" (decisão do usuário) e os estados do §9.7 |

**Sobras e diferenças do desenho** (a spec e a UI-01 vencem):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Vocabulário | "pedido" em todo texto | "compra" (REVISOES-ONDA-2 §1) |
| Hex soltos (`#fffaf5`, `#fecaca`, `#b91c1c`...) | Valores do arquivo | Tokens do `style.css` (skill `design` §2.1) |
| "Descartar rascunho" em texto vermelho | Botão de texto vermelho | `BaseButton` `ghost` com `Trash2`: o `BaseButton` não tem tom de perigo (UI-01); o perigo fica no diálogo de confirmação |
| Telefone do vendedor | "(11) 98432-1120" | Fora (P3) |
| Grupo "No pedido" | Faixa com chip | Fora |
| Rodapé "RISTOAPP MANAGEMENT SYSTEM" | Texto do frame | Não existe no `MainLayout` |
| Dados da linha (`Pedido 01` e textos) | Exemplos | Só nos testes, fictícios |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── route.ts                                   # ALTERAR — rotas 'nova' e ':purchaseId' (§5)
├── constants.ts                               # ALTERAR — textos, ordem dos campos, unidades (§8.1)
├── types.ts                                   # ALTERAR — Purchase, PurchaseLine, DraftLine, ItemSupplier... (§7.4)
├── utils.ts                                   # ALTERAR — conversões, estimativa, textos da linha, corpo do PATCH (§8.3)
├── utils.test.ts                              # ALTERAR — casos 1 a 9
├── service.ts                                 # ALTERAR — get, create, update, confirm, discard, item-options, item-suppliers (§8.2)
├── service.test.ts                            # ALTERAR — casos 10 a 14
├── schemas/
│   ├── purchase.schema.ts                     # ALTERAR — purchaseSchema (detalhe), linha, opção de insumo (§7.1)
│   ├── item-supplier.schema.ts                # CRIAR — leitura de GET /inventory/items/{id}/suppliers (§7.2)
│   ├── purchase-draft-form.schema.ts          # CRIAR — o formulário do rascunho (§7.3)
│   └── purchase-draft-form.schema.test.ts     # CRIAR — casos 15 a 19
├── composables/
│   ├── usePurchase.ts                         # CRIAR — a compra (detalhe)
│   ├── usePurchaseDraftForm.ts                # CRIAR — valores, linhas, sujo, baseline (§8.4)
│   ├── usePurchaseDraftForm.test.ts           # CRIAR — casos 20 a 24
│   ├── useSavePurchaseDraft.ts                # CRIAR — salvar, fazer compra, descartar e erros (§8.5)
│   ├── useSavePurchaseDraft.test.ts           # CRIAR — casos 25 a 31
│   ├── usePurchaseItemOptions.ts              # CRIAR — busca de insumo
│   └── useItemSuppliers.ts                    # CRIAR — fornecedores do insumo (linha aberta)
├── components/
│   ├── PurchaseDraftEditor.vue                # CRIAR — a tela do rascunho (§9.2)
│   ├── PurchaseDraftEditor.test.ts            # CRIAR — casos 32 a 40
│   ├── PurchaseDataCard.vue                   # CRIAR — nome e descrição (§9.3)
│   ├── PurchaseItemsCard.vue                  # CRIAR — busca, tabela e total (§9.4)
│   ├── PurchaseItemSearchField.vue            # CRIAR — a busca de insumo (§9.5)
│   ├── PurchaseItemSearchField.test.ts        # CRIAR — casos 41 a 43
│   ├── PurchaseLineRow.vue                    # CRIAR — linha resumida e aberta (§9.6)
│   ├── PurchaseLineRow.test.ts                # CRIAR — casos 44 a 49
│   └── PurchaseDraftBar.vue                   # CRIAR — barra de ações (§9.7)
└── views/
    ├── PurchaseView.vue                       # CRIAR — carrega a compra e escolhe a tela (§9.1)
    └── PurchaseView.test.ts                   # CRIAR — casos 50 a 54
```

`useLeaveGuard` e `useNotice` (Onda 1) são reaproveitados sem mudança. O README da feature ganha as linhas novas.

Conferido no código (2026-12-18): `useLeaveGuard(isDirty)` libera a saída por uma marca interna depois de confirmar (`composables/useLeaveGuard.ts:9`); a troca de URL depois do primeiro `POST` usa a mesma liberação. `BaseDecimalInput` tem `places`, `suffix` e `alignEnd`; `BaseCombobox` precisa de `search-only` para listar sem termo (`_shared/2026-12-12-combobox-needs-search-only-to-list-without-term.md`; aqui há termo mínimo de 2, então não se aplica). Unidades por base e rótulos ("Quilograma (kg)") estão em `movements/constants.ts:164` (`UNITS_BY_BASE`), que **não** pode ser importado (uma feature não importa outra): copiado para `constants.ts` desta feature. `GET /inventory/items/{item_id}/suppliers` devolve `ItemSupplierOut` com `supplier` (`id`, `name`, `is_active`), `primary_vendor_name`, `price` por unidade de exibição e `unit` (Inventory 53 §5), ativos primeiro.

---

## 5. Rota e navegação

Filhas de `compras` (Purchasing 05 §5), `nova` antes de `:purchaseId`:

```ts
{
  path: 'nova',
  name: PURCHASE_NEW_ROUTE_NAME,
  component: () => import('./views/PurchaseView.vue'),
  meta: { title: 'Nova compra' },
},
{
  path: ':purchaseId',
  name: PURCHASE_ROUTE_NAME,
  component: () => import('./views/PurchaseView.vue'),
  props: true,
  meta: { title: 'Compra' }, // static: the navigation contract reads no dynamic title (Inventory 48 D5)
},
```

- Breadcrumb: "Início › Compras › Nova compra" e "Início › Compras › Compra".
- Depois do primeiro `POST`, `router.replace({ name: PURCHASE_ROUTE_NAME, params: { purchaseId } })` sem perguntar (o guarda de saída é liberado nessa troca) e sem recarregar a compra (o `PurchaseOut` da resposta vai para o cache).
- `<h1>`: "Nova compra" no rascunho (gravado ou não); o nome fica no campo.
- Título da aba: "Nova compra · RistoApp" e "Compra · RistoApp".

---

## 6. Contrato consumido

### 6.1. Rotas

| Chamada | Corpo / query | Resposta | Spec |
|---------|---------------|----------|------|
| `GET /purchasing/purchases/{purchase_id}` | — | `SuccessResponse[PurchaseOut]` | Purchasing 02 §4.3 (+ Revisão 2) |
| `POST /purchasing/purchases` | `{ name, description?, items }` | `201 SuccessResponse[PurchaseOut]`, `status="draft"` | 02 §4.1 |
| `PATCH /purchasing/purchases/{purchase_id}` | `{ expected_updated_at, name?, description?, items? }` (lista completa) | `SuccessResponse[PurchaseOut]` | 02 §4.4 |
| `POST /purchasing/purchases/{purchase_id}/confirm` | `{ expected_updated_at }` | `SuccessResponse[PurchaseOut]`, `status="placed"` | 02 §4.5 |
| `DELETE /purchasing/purchases/{purchase_id}` | — | `204` | 02 §4.9 |
| `GET /purchasing/purchases/item-options` | `search` (1 a 120; a tela manda a partir de 2) | `SuccessResponse[list[PurchaseItemOptionOut]]`, até 20 | 02 §4.7 |
| `GET /inventory/items/{item_id}/suppliers` | — | `SuccessResponse[list[ItemSupplierOut]]`, até 20 | Inventory 53 §4 |

Linha do corpo (`PurchaseItemRequest`): `{ item_id, quantity, unit | package_id, supplier_id | null }`; `quantity` em texto (`"9"`, `"2.500"`), exatamente um de `unit` e `package_id`.

### 6.2. Erros tratados

| Código | Status | `field` | Tela |
|--------|--------|---------|------|
| `VALIDATION_ERROR` | 422 | `name`, `description`, `items`, `items.{i}.{campo}` | No campo ou na linha (§10) |
| `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE` | 404/409 | `items.{i}.item_id` | Linha aberta, mensagem sob o nome do insumo |
| `UNIT_NOT_ALLOWED` | 422 | `items.{i}.unit` | Sob "Unidade ou embalagem" |
| `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE` | 404/409 | `items.{i}.package_id` | Sob "Unidade ou embalagem" |
| `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` | 422/409 | `items.{i}.supplier_id` | Sob "Fornecedor" |
| `PURCHASE_CHANGED` | 409 | — | Alerta com "Recarregar e descartar minhas alterações" |
| `PURCHASE_EMPTY` | 409 | — | Alerta "Inclua ao menos um insumo antes de confirmar a compra." (mensagem da API) |
| `PURCHASE_NOT_DRAFT` | 409 | — | Recarrega a compra (a tela troca para a da Purchasing 08) e avisa "Esta compra já foi feita. Os insumos não podem mais ser alterados." |
| `PURCHASE_NOT_FOUND` | 404 | — | Estado "Compra não encontrada" (§9.1) |
| `FORBIDDEN_ROLE` | 403 | — | Alerta com a mensagem do servidor |
| Rede, 5xx, `INVALID_RESPONSE` | — | — | Alerta geral; o digitado fica |

Decisão sempre pelo `code` (`api-contract.md` §5.4; aprendizado `_shared/2026-10-23-mock-adapter-error-not-axios-error.md`: ler o código com `toApiError`).

---

## 7. Schemas

### 7.1. `schemas/purchase.schema.ts` (acréscimos; espelham a Purchasing 02 §5 e a Revisão 2)

```ts
export const referenceSourceSchema = z.enum(['supplier', 'last_purchase'])
export const suggestionSourceSchema = z.enum(['last_purchase', 'lowest_price', 'only_link'])
export const purchaseItemStatusSchema = z.enum(['pending', 'received', 'cancelled'])

// Revisão 2 of Purchasing 02: only on a draft line (null on the others)
export const lineStockSchema = z.object({
  balance: decimalText, // display unit
  projected_balance: decimalText.nullable(), // null without a consumption base
  daily_consumption: decimalText.nullable(),
  coverage_days: decimalText.nullable(),
})
export const lastPurchaseSchema = z.object({ unit_price: decimalText, date: isoDateTime }) // per display unit

export const purchaseItemSchema = z.object({
  id: z.uuid(),
  position: z.number().int().nonnegative(),
  item: itemRefSchema,
  quantity: decimalText,
  unit: unitSchema.nullable(),
  package: packageRefSchema.nullable(),
  quantity_display: decimalText,
  supplier: supplierRefSchema.nullable(),
  reference_price: decimalText.nullable(),
  reference_source: referenceSourceSchema.nullable(),
  estimated_total: decimalText.nullable(),
  status: purchaseItemStatusSchema,
  cancelled_at: isoDateTime.nullable(),
  cancelled_by_name: z.string().nullable(),
  cancel_reason: z.string().nullable(),
  // Revisão 2 (draft only)
  category: z.string().nullable(),
  stock: lineStockSchema.nullable(),
  last_purchase: lastPurchaseSchema.nullable(),
  packages: z.array(packageRefSchema).nullable(), // active packages of the item, by name
})

export const purchaseSchema = z.object({
  id: z.uuid(),
  code: z.string().regex(/^CP-\d{4,}$/),
  name: z.string().min(1),
  description: z.string().nullable(),
  status: purchaseStatusSchema,
  receiving: z.boolean(),
  created_at: isoDateTime,
  created_by_name: z.string(),
  updated_at: isoDateTime, // the token of PATCH and confirm
  placed_at: isoDateTime.nullable(),
  placed_by_name: z.string().nullable(),
  completed_at: isoDateTime.nullable(),
  cancelled_at: isoDateTime.nullable(),
  cancelled_by_name: z.string().nullable(),
  cancel_reason: z.string().nullable(),
  estimated_total: decimalText,
  items_without_price: z.number().int().nonnegative(),
  items: z.array(purchaseItemSchema),
  orders: z.array(z.unknown()), // the Pedidos: typed by Purchasing 08; [] on a draft
})

export const purchaseItemOptionSchema = z.object({
  item: itemRefSchema,
  category: z.string(),
  balance: decimalText,
  packages: z.array(packageRefSchema),
  suggested_supplier: supplierRefSchema.nullable(),
  suggested_supplier_source: suggestionSourceSchema.nullable(),
  reference_price: decimalText.nullable(),
  reference_source: referenceSourceSchema.nullable(),
  last_purchase_price: decimalText.nullable(),
})
```

Os campos de recebimento (`receipt`, `receipts`, `orders` tipados, totais recebidos) entram na Purchasing 08; o `z.object` ignora chaves a mais, então o mesmo schema lê a compra Feita até lá.

### 7.2. `schemas/item-supplier.schema.ts` (espelha `ItemSupplierOut`, Inventory 53 §5)

```ts
export const itemSupplierSchema = z.object({
  supplier: z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() }),
  primary_vendor_name: z.string().nullable(),
  unit: unitSchema, // the unit of `price`
  price: decimalText.nullable(),
  price_updated_at: isoDateTime.nullable(),
  price_source: z.enum(['manual', 'entry', 'reversal', 'base_unit_change']).nullable(),
  linked_at: isoDateTime,
})
```

Schema próprio da feature para ler a API do `inventory` (acordo §3; precedente da Onda 1). As embalagens de uma linha sem `packages` (só a incluída pela sugestão) são da Purchasing 07 §7.

### 7.3. `schemas/purchase-draft-form.schema.ts` — formulário

```ts
export const draftLineSchema = z.object({
  key: z.string(), // the item id: one item per purchase
  item: itemRefSchema,
  category: z.string().nullable(),
  quantity: z.string(), // as typed in BaseDecimalInput, '' when blank
  measure: z.string(), // 'unit:kg' | 'package:<uuid>'
  supplierId: z.string().nullable(),
  // what the screen shows and estimates with; refreshed by the API on save
  referencePrice: z.string().nullable(), // per display unit
  referenceSource: referenceSourceSchema.nullable(),
  packages: z.array(packageRefSchema),
  stock: lineStockSchema.nullable(),
  lastPurchase: lastPurchaseSchema.nullable(),
  lastPurchasePrice: z.string().nullable(), // fallback when the supplier has no price
})

export const purchaseDraftFormSchema = z
  .object({
    name: z.string().trim().min(PURCHASE_NAME_MIN, 'Informe o nome da compra, com 2 a 120 caracteres.').max(PURCHASE_NAME_MAX, 'Informe o nome da compra, com 2 a 120 caracteres.'),
    description: z.string().max(PURCHASE_DESCRIPTION_MAX, 'Use no máximo 500 caracteres.'),
    lines: z.array(draftLineSchema).max(PURCHASE_ITEMS_MAX),
  })
  .superRefine(/* per line: quantity > 0 ("Informe a quantidade."), at most 3 places,
                  whole in g, ml and packages ("Use um número inteiro de {unidade}.") */)
```

Os erros por linha vão em `lines.{i}.quantity` e `lines.{i}.measure`. Valores tipados com `z.input` (regra de frontend §4, `refine`).

### 7.4. `types.ts` (acréscimos)

`Purchase`, `PurchaseItem`, `PurchaseItemOption`, `ItemSupplier`, `LineStock`, `DraftLine`, `PurchaseDraftValues` (`z.input`), `DraftSubmission`, `PurchaseFeedback` (`{ alert: string | null; stale: boolean; fields: Record<string, string> }`, como o `SupplierFeedback`).

---

> **Revisão 1 (2026-12-19):** implementada. Desvios: (1) `DraftLine` ganhou `supplierName` para o resumo da linha sem esperar a lista de fornecedores; (2) `PurchaseLineRow` usa lista em grade (`li`) em vez de `BaseTable` com linha expandida, para abrir a linha sem quebrar a tabela; (3) o ramo de compra já feita do `PurchaseView` é provisório até a Purchasing 08; (4) o aviso de descarte é lido pela `PurchasesView` (`history.state.notice`). Não verificado: navegador e pilha real. Testes de integração com `fixtures` em `purchase.fixtures.ts`.

> **Revisão 2 (2026-12-19):** `DraftLine.packages` aceita `null` (linha vinda da Sugestão de Compras, Purchasing 07): as embalagens são lidas ao abrir a linha (`useItemPackages`).

> **Revisão 3 (2026-12-19):** o ramo "compra já foi feita" do `PurchaseView` passou a montar `PurchaseReceive` (Purchasing 08); o texto provisório saiu.

> **Revisão 4 (2026-12-19, Purchasing 17):** a linha com a quantidade em branco passou a mostrar "0 {unidade}" em cinza (antes, "Informe" em âmbar) e o campo aberto continua vazio, com o placeholder "0"; o rodapé do cartão "Insumos da compra" diz "N com quantidade zerada" (em âmbar, antes de "N sem preço, fora do total"), em todo rascunho; o `PurchaseDraftEditor` aceita uma semente e a lista de origem (`seed`, `sourceList`) e `usePurchaseDraftForm` e `useSavePurchaseDraft` ganharam a semente e `sourceListId` (primeiro `POST`).

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const PURCHASE_ITEM_SEARCH_MIN_LENGTH = 2
export const PURCHASE_ITEM_OPTIONS_LIMIT = 20 // mirror of the API
export const PURCHASE_FORM_FIELD_ORDER = ['name', 'description', 'lines'] as const // to focus the first error
export const UNITS_BY_BASE = { /* copy of movements/constants.ts:164: kg/g, l/ml, un */ } as const
export const UNIT_RATIO_TO_BASE = { kg: '1000', g: '1', l: '1000', ml: '1', un: '1' } as const
export const PURCHASE_NOT_DRAFT_NOTICE = 'Esta compra já foi feita. Os insumos não podem mais ser alterados.'
export const PURCHASE_PLACED_NOTICE = 'Compra feita. Agora é só receber as entregas de cada fornecedor.'
export const PURCHASE_DISCARDED_NOTICE = 'Rascunho descartado.'
export const DRAFT_SAVED_NOTICE = 'Rascunho salvo.'
```

### 8.2. `service.ts` (acréscimos ao `purchaseService`)

```ts
getPurchase(purchaseId): Promise<Purchase>                       // GET, successEnvelope(purchaseSchema)
createPurchase(body: CreatePurchaseBody): Promise<Purchase>       // POST
updatePurchase(purchaseId, body: UpdatePurchaseBody): Promise<Purchase> // PATCH
confirmPurchase(purchaseId, expectedUpdatedAt): Promise<Purchase> // POST .../confirm
discardPurchase(purchaseId): Promise<void>                       // DELETE, 204
listPurchaseItemOptions(search): Promise<PurchaseItemOption[]>    // GET .../item-options
listItemSuppliers(itemId): Promise<ItemSupplier[]>                // GET /inventory/items/{id}/suppliers
```

### 8.3. `utils.ts` (acréscimos, funções puras)

```ts
measureOf(line): { unit: Unit } | { package_id: string }         // 'unit:kg' → { unit: 'kg' }
quantityDisplay(quantity, measure, item, packages): string | null // in the display unit, 3 places
estimateLine(quantityDisplay, referencePrice): string | null      // 2 places, HALF_UP; null without price or quantity
draftTotals(lines): { total: string; withoutPrice: number }       // the footer
quantityText(line): { main: string; detail: string | null }      // "8 kg" | "1 cx 6 L" + "= 6 L"
forecastText(stock, now): { text: string; urgent: boolean } | null // "~2 dias · 20/12"; urgent when coverage < 7
lastPurchaseText(lastPurchase, unit): string                     // "R$ 5,20/kg · 09/12" | "Sem compra"
supplierOptionLabel(option): string                              // "Hortifrúti São José — R$ 5,20/kg" | "… — sem preço"
referenceText(price, source, unit): string                       // "R$ 5,20/kg · do fornecedor" | "· da última compra"
lineFromOption(option): DraftLine                                // search result → line: blank quantity (''), display unit, suggested supplier
lineFromItem(item: PurchaseItem): DraftLine                      // saved line → form line
toItemsBody(lines): PurchaseItemRequest[]                        // full list, by screen order
toCreateBody(values) / toUpdateBody(values, baseline, updatedAt) // only what changed besides the token; items always full when lines changed
countDraftChanges(values, baseline): number                      // name, description, each added, removed or changed line
toLineErrors(apiError): Record<string, string>                   // 'items.3.supplier_id' → 'lines.3.supplierId'
```

- A estimativa da tela segue a regra da API (Purchasing 02 §6.2: quantidade × preço de referência, 2 casas, `HALF_UP`) só para mostrar enquanto não salva; depois de salvar, valem os valores do `PurchaseOut` (D5).
- Quando o fornecedor muda na tela, o preço de referência vem do `ItemSupplier.price` (do fornecedor) e, sem preço ou sem fornecedor, de `lastPurchasePrice`/`last_purchase.unit_price` (decisão 11, Purchasing 02 D6); sem nenhum, `null` e "Sem preço".
- "Previsão de acabar": `hoje + coverage_days` (texto de tela, como a Sugestão; REVISOES-ONDA-2 §3); sem base de consumo, "—".

### 8.4. `usePurchaseDraftForm(purchase: Ref<Purchase | null>)`

- Dono dos valores (`name`, `description`, `lines`) e de uma cópia (`baseline`, copiada por função própria: `_purchasing/learn/2026-12-18-vue-reactive-proxies-break-structuredclone.md`).
- `addLine(line)` (no fim; ignora insumo já na compra), `removeLine(key)`, `updateLine(key, patch)`, `openKey` (uma linha aberta por vez; a nova linha já abre), `isDirty`, `changeCount`, `reseed(purchase)` (depois de salvar ou recarregar), `discard()` (volta à `baseline`).
- Expõe `addLine` à Purchasing 07 (Incluir da sugestão).

### 8.5. `useSavePurchaseDraft()`

- `save(values)`: sem `purchase` → `createPurchase` e `router.replace` para a compra (liberando o guarda); com `purchase` → `updatePurchase` com `toUpdateBody` (nada mudou → não chama a API). Sucesso: cache `purchasingKeys.purchase(id)` com a resposta, `invalidate(purchasingKeys.all)`, `reseed`, aviso `DRAFT_SAVED_NOTICE`.
- `place(values)`: confirma antes (§10); se sujo, `save` e depois `confirmPurchase` com o `updated_at` novo; se limpo, só `confirmPurchase`. Sucesso: cache com a compra Feita (a `PurchaseView` troca de tela) e aviso `PURCHASE_PLACED_NOTICE`.
- `discard()`: com `purchase`, `discardPurchase` e volta para `compras-lista` com o aviso `PURCHASE_DISCARDED_NOTICE` (`history.state`); sem `purchase`, só volta.
- Erros pelo `code` em `feedback` (§6.2): `fields` com `name`, `description` e `lines.{i}.{campo}` (a linha com erro abre); `stale` com `PURCHASE_CHANGED`; `PURCHASE_NOT_DRAFT` → `refetch` e aviso; `PURCHASE_NOT_FOUND` → estado de não encontrada.
- `saving` desabilita os três botões.

---

## 9. Componentes

### 9.1. `PurchaseView.vue`

`props: { purchaseId?: string }`. Sem `purchaseId` (rota `nova`): `PurchaseDraftEditor` com `purchase = null`. Com `purchaseId`: `usePurchase` e

| Estado | Mostra |
|--------|--------|
| Carregando | "Voltar para Compras" e `BaseSkeleton` no título e nos cartões |
| Erro de carga | `BaseAlert danger` com a mensagem e "Tentar novamente" |
| `PURCHASE_NOT_FOUND` ou id inválido | `BaseEmptyState` "Compra não encontrada" · "Ela pode ter sido descartada ou não pertencer a esta empresa." · "Voltar para Compras" |
| `status = draft` | `PurchaseDraftEditor` |
| Outra situação | A tela da Purchasing 08 (`PurchaseReceiveView`). **Até a 08 entrar na branch**, o mesmo `BaseEmptyState` com "Esta compra já foi feita." e "Voltar para Compras"; a 08 troca esse ramo (a série só vira PR no fim) |

Aviso flutuante (`useNotice`) no rodapé, como `SupplierEditView`.

### 9.2. `PurchaseDraftEditor.vue`

`<section aria-labelledby="purchase-title" class="mx-auto flex max-w-5xl flex-col gap-6 pb-4">`:

1. "Voltar para Compras" (secundário, `ArrowLeft`; passa pelo guarda de saída).
2. Cabeçalho: `h1` "Nova compra", `PurchaseStatusBadge` (rascunho) e a linha do subtítulo (§3).
3. `BaseAlert danger live` com `feedback.alert`; com `feedback.stale`, o botão "Recarregar e descartar minhas alterações" (refaz o `GET`, `reseed`, limpa o feedback).
4. `PurchaseDataCard`.
5. Slot `recommendations` (Purchasing 07).
6. `PurchaseItemsCard`.
7. `PurchaseDraftBar`.
8. `useLeaveGuard(isDirty)` e os diálogos do §10.

### 9.3. `PurchaseDataCard.vue`

`BaseCard` com `BaseSectionHeader` (`BaseIconTile` `ClipboardList`, título "Dados da compra"). `BaseField` "Nome da compra" (`required`, `BaseInput`, `maxlength` 120, `name="purchase-name"`) e "Descrição" (opcional, `BaseTextarea`, 4 linhas, contador `N/500`). Erros do formulário e do servidor no campo.

### 9.4. `PurchaseItemsCard.vue`

`BaseCard` sem preenchimento lateral nas linhas:

- Topo: `BaseSectionHeader` (`ShoppingCart`, "Insumos da compra", `BaseBadge` "N insumos") e `PurchaseItemSearchField`.
- `BaseTable` com as colunas INSUMO · ESTOQUE · QUANTIDADE · FORNECEDOR · ESTIMATIVA (à direita) · ações (rótulo só para leitor de tela). A linha aberta usa a faixa de linha expandida da UI-16 (`row-expanded` e o slot `expanded`). As células e a faixa vêm do `PurchaseLineRow`.
- Vazio: `BaseEmptyState` compacto "Nenhum insumo na compra" · "Busque um insumo acima ou inclua uma sugestão."
- Rodapé (faixa `bg-surface-subtle`): "N insumos" e, quando há, `Info` + "N sem preço, fora do total" (tom `amber`); à direita "Total estimado" e o valor (`formatMoney`, título 22 px do frame → `text-xl font-bold`).
- Limite: com 100 linhas, a busca fica desabilitada com a dica "Limite de 100 insumos por compra."

### 9.5. `PurchaseItemSearchField.vue`

`BaseCombobox` (ícone `Search`, placeholder "Buscar insumo por nome para adicionar à compra", `aria-label` "Buscar insumo", mínimo 2 caracteres, atraso de 300 ms). Cada opção: nome, "SKU · categoria · estoque {saldo} {unidade}". Insumo já na compra: desabilitado com " · Já na compra". Sem resultado: "Nenhum insumo encontrado. Semi-preparados não entram em compras." Escolher emite `select(option)`; o editor chama `addLine(lineFromOption(option))` com a quantidade em branco, a unidade de exibição do insumo, o fornecedor sugerido e a linha já aberta, com foco em "Quantidade". Busca e inclusão em até 2 toques (V2 §12).

### 9.6. `PurchaseLineRow.vue`

Props: `line`, `open`, `errors` (da linha), `phone`. Emite `toggle`, `remove`, `update`.

**Resumida:** nome (negrito) e "SKU · categoria"; ESTOQUE (`stock.projected_balance` com a unidade; sem base, `stock.balance`; sem `stock`, "—"); QUANTIDADE (`quantityText`; em branco: "Informe" em `amber`); FORNECEDOR (nome ou "Sem fornecedor" em cinza); ESTIMATIVA (`formatMoney` ou "—" com `BaseBadge amber` "Sem preço"); `BaseIconButton` abrir/fechar (`ChevronDown`/`ChevronUp`, "Abrir {insumo}"/"Fechar {insumo}") e remover (`Trash2`, "Remover {insumo}"; sem confirmação, o Descartar e o não-salvar cobrem o arrependimento). Linha com erro: borda esquerda `danger` e abre sozinha.

**Aberta** (borda esquerda `primary-soft-border`):
1. Faixa `bg-surface-subtle` com quatro células: ESTOQUE · USO POR DIA ("1,7 kg/dia") · PREVISÃO DE ACABAR (`forecastText`, `text-danger-text` quando urgente) · ÚLTIMA COMPRA (`lastPurchaseText`). Sem `stock` (Revisão 2 ausente), a faixa não aparece.
2. Campos: **Quantidade** (`BaseDecimalInput`, `places` 3 — 0 em `g`, `ml`, `un` e embalagem —, `suffix` com a unidade ou o nome da embalagem, `required`); **Unidade ou embalagem** (`BaseSelect`: as unidades de `UNITS_BY_BASE[item.base_unit]` e as embalagens ativas "1 cx 6 L"; `required`); **Fornecedor** (`BaseSelect` com "Sem fornecedor" e os vínculos **ativos** de `useItemSuppliers(item.id)`, carregados ao abrir, rótulo `supplierOptionLabel`; inativos fora; carregando: o select mostra o fornecedor atual e fica desabilitado; erro: o atual e a dica "Não foi possível carregar os fornecedores." com "Tentar novamente"). Abaixo do fornecedor, `User` + "Vendedor principal: {nome}" quando há.
3. Rodapé: "PREÇO DE REFERÊNCIA" (`referenceText` ou "Sem preço") e "SUBTOTAL" (`formatMoney` ou "—").

Celular: a linha resumida vira cartão (nome, quantidade e fornecedor, estimativa, botões); aberta, os campos empilham em largura total.

### 9.7. `PurchaseDraftBar.vue`

Cartão `sticky bottom-4 z-10` com sombra, no fim do conteúdo (padrão `SupplierSaveBar`; decisão do usuário: botões no fim da tela). Props: `changeCount`, `saving`, `saved` (há `purchase`), `hasLines`. Emite `discard`, `save`, `place`.

| Estado | Esquerda | Centro | Direita |
|--------|----------|--------|---------|
| Rascunho gravado, sem alterações | "Descartar rascunho" (`BaseButton` `ghost`, `Trash2`) | "Nenhuma alteração para salvar" | "Salvar rascunho" (secundário, **desabilitado**) · "Fazer compra" (primário, `CircleCheck`; desabilitado sem linhas) |
| Com alterações | Igual | "Alterações não salvas" (`aria-live="polite"`) | Ativos |
| Nova compra, nunca salva | "Descartar" | "Ainda não salva" | "Salvar rascunho" · "Fazer compra" |
| Salvando | Igual | Mantém | O botão clicado com `loading`; os três desabilitados |

Celular: botões em largura total, empilhados, primário primeiro.

---

## 10. Ações e erros

| Ação | Confirmação | Texto |
|------|-------------|-------|
| Fazer compra | `BaseConfirmDialog` `tone="neutral"` | "Fazer a compra?" · "Depois de feita, os insumos, as quantidades e os fornecedores não mudam mais. A compra passa a aguardar as entregas." · "Fazer compra" / "Continuar editando" |
| Descartar rascunho (gravado) | `BaseConfirmDialog` `tone="danger"` | "Descartar o rascunho?" · "O rascunho {CP-0043} é apagado e não pode ser recuperado." · "Descartar rascunho" / "Continuar editando" |
| Descartar (nunca salva) | Sem diálogo próprio | Volta para a lista; o guarda de saída pergunta se houver algo digitado |
| Sair com alterações | `BaseConfirmDialog` `tone="neutral"` | "Sair sem salvar?" · "Há alterações desta compra que ainda não foram salvas. Se sair agora, elas serão perdidas." · "Sair sem salvar" / "Continuar editando" |

Validação local antes de chamar a API (`purchaseDraftFormSchema`): nome, descrição e, por linha, quantidade e medida. O erro abre a linha e leva o foco ao primeiro campo com erro, na ordem `PURCHASE_FORM_FIELD_ORDER` e das linhas. O erro do servidor some quando o usuário edita aquele campo. Erros da API: §6.2.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `/compras/nova` é local; o rascunho nasce no primeiro "Salvar rascunho" ou "Fazer compra" | Desenho aprovado (proposta §4.1): sem rascunho órfão ao abrir a tela; o `POST` exige nome (Purchasing 02 §5) |
| D2 | Salvar explícito, com guarda de saída; sem salvamento automático | Frame ("Salvar rascunho", "Alterações não salvas"); `PATCH` com lista completa e token (Purchasing 02 D1, D2) |
| D3 | "Fazer compra" pergunta antes | O "Feito" congela as linhas (T-02) e não tem volta; o frame não desenha o diálogo (proposta aprovada: confirmações no padrão do sistema) |
| D4 | Uma `PurchaseView` para `nova` e `:purchaseId`, que escolhe a tela pela situação | A compra muda de situação na mesma URL (Fazer compra); a URL não muda quando a tela muda |
| D5 | A tela estima o subtotal e o total enquanto edita; depois de salvar valem os valores da API | O frame mostra a estimativa antes de salvar; a regra é a da Purchasing 02 §6.2 e a API é a fonte |
| D6 | Fornecedores da linha pela rota da Inventory 53, ativos, carregados ao abrir a linha | Purchasing 02 §2 e Inventory 55 D5; carregar por linha aberta evita N leituras ao abrir o rascunho |
| D7 | Sem telefone do vendedor no rascunho | Decisão do usuário (P3); `ItemSupplierOut` traz só o nome |
| D8 | Linha incluída entra com quantidade em branco e aberta; em branco bloqueia salvar | A API exige `quantity > 0`; o desenho aprovado inclui a sugestão sem quantidade (Purchasing 03 Revisão 1) |
| D9 | Remover linha sem confirmação | Nada é gravado até salvar; descartar alterações e o guarda de saída cobrem o erro |
| D10 | Unidades copiadas de `movements/constants.ts` para esta feature | Uma feature não importa outra (`frontend-architecture.md` §3) |
| D11 | O ramo "não rascunho" da `PurchaseView` mostra um estado provisório até a Purchasing 08 | Mesmo arranjo da Onda 1: a série só vira PR no fim; a 08 troca o ramo |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `specs/purchasing/README.md` (situação).
- `frontend/src/features/purchasing/README.md`: arquivos novos.

---

## 13. Critérios de aceite

- [x] "Nova compra" abre `/compras/nova` sem gravar nada; o primeiro "Salvar rascunho" grava e troca a URL para `/compras/:id`.
- [x] O rascunho reabre com nome, descrição, linhas, estimativas, total e "N sem preço, fora do total", como o frame 01.
- [x] Buscar e incluir um insumo em até 2 toques; insumo já na compra aparece "Já na compra"; semi-preparado não aparece.
- [x] A linha aberta mostra estoque, uso por dia, previsão e última compra (Revisão 2), e edita quantidade, unidade ou embalagem e fornecedor, com preço de referência e subtotal.
- [x] Salvar manda a lista completa com `expected_updated_at`; sem mudança, não chama a API.
- [x] "Fazer compra" pergunta, salva o que estiver sujo e confirma; a mesma URL passa a mostrar a compra Feita.
- [x] "Descartar rascunho" pergunta e apaga; volta à lista com o aviso.
- [x] Erros por campo e por linha (§6.2), `PURCHASE_CHANGED` com recarregar, `PURCHASE_EMPTY`, `PURCHASE_NOT_DRAFT`, `PURCHASE_NOT_FOUND`.
- [x] Sair com alterações pergunta (rota e fechamento da aba).
- [x] Em 390 px as linhas viram cartões e a barra empilha, sem rolagem horizontal.
- [x] README da feature atualizado; `check_harness` sem achados; `npm run test`, `vue-tsc -p tsconfig.app.json` e `lint` passam.
- [x] Verificação no navegador contra o frame `2112:1725` em 1280, 768 e 390 px com a API simulada; pilha real **não verificada** até a Purchasing 02 com a Revisão 2.

## 14. Casos de teste

**`utils.test.ts`**
1. `quantityDisplay`: 2 kg em insumo `g`; 3 caixas de 12 un; 1 cx de 6000 ml em insumo exibido em L → "6.000".
2. `estimateLine`: 0,333 kg × R$ 10,0001 arredonda `HALF_UP` em 2 casas; sem preço → `null`; sem quantidade → `null`.
3. `draftTotals`: soma só as linhas com preço e conta as sem preço.
4. `quantityText`: "8 kg"; "1 cx 6 L" com "= 6 L"; "2 bandejas" com "= 60 un".
5. `forecastText`: cobertura 2,0 → "~2 dias · {hoje+2}", urgente; 9,5 → não urgente; sem base → `null`.
6. `supplierOptionLabel` e `referenceText` com e sem preço, de fornecedor e de última compra.
7. `toItemsBody`: medida por unidade e por embalagem; "Sem fornecedor" → `supplier_id: null`; quantidade em texto.
8. `toUpdateBody`: só o token quando nada mudou; `items` completo quando uma linha mudou; `description: null` quando apagada.
9. `toLineErrors`: `items.2.supplier_id` → `lines.2.supplierId`; `items.0.package_id` → `lines.0.measure`.

**`service.test.ts`**
10. `getPurchase` lê um rascunho com `stock`, `last_purchase`, `packages` e `category`, e uma compra Feita com esses campos nulos.
11. `createPurchase` e `updatePurchase` mandam o corpo do §6.1.
12. `confirmPurchase` manda `expected_updated_at`; `discardPurchase` aceita `204`.
13. `listPurchaseItemOptions` manda `search`; `listItemSuppliers` lê `/inventory/items/{id}/suppliers`.
14. Resposta fora do contrato (código `PD-0001`, campo faltando) → erro de validação.

**`schemas/purchase-draft-form.schema.test.ts`**
15. Nome com 1 e 121 caracteres, só espaços → erro no `name`.
16. Descrição com 501 → erro.
17. Linha com quantidade em branco ou 0 → "Informe a quantidade." em `lines.{i}.quantity`.
18. 1,5 em `g` e 1,5 caixa → "Use um número inteiro de …"; 1,5 kg passa.
19. 101 linhas → erro em `lines`.

**`composables/usePurchaseDraftForm.test.ts`**
20. `addLine` inclui no fim e abre a linha; o mesmo insumo de novo é ignorado.
21. `removeLine`, `updateLine` e `changeCount` (nome, uma linha nova, uma alterada, uma removida = 4).
22. `discard` volta à `baseline`; `reseed` troca a `baseline` e zera as alterações.
23. Trocar o fornecedor atualiza o preço de referência pelo do fornecedor; "Sem fornecedor" usa o da última compra; sem nenhum, `null`.
24. `baseline` com valores reativos não quebra a cópia.

**`composables/useSavePurchaseDraft.test.ts`**
25. Primeira gravação: `POST` e `router.replace` para `compras-compra` sem abrir o "Sair sem salvar?".
26. Rascunho limpo: "Salvar" não chama a API; sujo: `PATCH` com token e lista completa.
27. Fazer compra sujo: `PATCH` e depois `confirm` com o `updated_at` novo; limpo: só `confirm`.
28. `VALIDATION_ERROR` com `field=items.1.quantity` e `SUPPLIER_NOT_LINKED` com `items.0.supplier_id` viram erros nas linhas.
29. `PURCHASE_CHANGED` → `stale`; recarregar refaz o `GET` e zera o feedback.
30. `PURCHASE_NOT_DRAFT` → `refetch` e aviso; `PURCHASE_EMPTY` → alerta com a mensagem da API.
31. Descartar: `DELETE` e volta à lista com o aviso; nunca salva: volta sem chamar a API.

**`components/PurchaseDraftEditor.test.ts`**
32. Nova compra: h1 "Nova compra", selo "Rascunho", "Ainda não salva", cartões vazios e barra com "Descartar".
33. Rascunho gravado: subtítulo "CP-0043 · Criada por … · Salva às …", linhas e total como o frame.
34. Editar o nome mostra "Alterações não salvas" e habilita "Salvar rascunho".
35. Nome em branco ao salvar: erro no campo e foco nele, sem chamar a API.
36. Linha com quantidade em branco ao salvar: a linha abre com o erro.
37. "Fazer compra" abre a confirmação; confirmar chama o `confirm`; cancelar não chama nada.
38. "Descartar rascunho" abre a confirmação com o código.
39. `PURCHASE_CHANGED` mostra o alerta com "Recarregar e descartar minhas alterações".
40. Sair com alterações abre "Sair sem salvar?".

**`components/PurchaseItemSearchField.test.ts`**
41. Com 1 caractere não busca; com 2 busca (relógio simulado).
42. Opção já na compra aparece desabilitada com "Já na compra".
43. Sem resultado mostra "Nenhum insumo encontrado. Semi-preparados não entram em compras."

**`components/PurchaseLineRow.test.ts`**
44. Resumida: nome, "SKU · categoria", estoque, quantidade, fornecedor e estimativa; sem preço, "—" e "Sem preço".
45. Aberta: faixa de estoque com "Previsão de acabar" urgente em vermelho; sem `stock`, sem a faixa.
46. Select de unidade: kg e g para insumo `g`, mais as embalagens ativas.
47. Select de fornecedor: "Sem fornecedor" e só os ativos, com o preço no rótulo; "Vendedor principal: {nome}".
48. Erro de linha: borda de erro e a mensagem sob o campo certo.
49. Remover emite `remove`; abrir/fechar com os rótulos acessíveis.

**`views/PurchaseView.test.ts`**
50. `nova` monta o editor sem chamar `GET`.
51. `:purchaseId` de rascunho monta o editor; carregando mostra o esqueleto.
52. `PURCHASE_NOT_FOUND` mostra "Compra não encontrada" e "Voltar para Compras".
53. Erro de rede mostra "Tentar novamente", que refaz o `GET`.
54. Compra Feita mostra o ramo da Purchasing 08 (até ela: "Esta compra já foi feita.").
