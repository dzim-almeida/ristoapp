# Purchasing 14 — Base da Onda 3 e Fornecedores no menu Compras (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 05 a 09 de frontend](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (feature, rotas `compras`, `purchaseService`, chaves); [Purchasing 01 a 04 de frontend](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) (telas de Fornecedores); backend [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) **com a Revisão 2** (rotas `/purchase-lists`) e [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (`source_list`), só para a parte das listas (§3, gate) |
| Bloqueia     | Purchasing 15 a 19 de frontend: usam os schemas, o `purchaseService`, as chaves e os nomes de rota que esta spec cria |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisão 3 e §3 ("Fornecedores no menu Compras"); [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) V-03; decisões 3 e 8 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md), "Onda 3"); [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §1 (vocabulário); [Purchasing 01 de frontend](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) Revisão 1 e D1 (Fornecedores no Estoque **até a Onda 3**). Frames: breadcrumbs de "Listas de compra 01 a 03" (`2149:2372`, `2149:2485`, `2149:2600`) e o botão "Fornecedores" do "Visão Geral 01" (`2149:2261`) |


> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), junto com os desenhos mínimos marcados "proposta, a aprovar" que ela traz: valem como especificados. O que o usuário pedir diferente na verificação visual entra como Revisão.

> **Revisão 1 (2026-12-19) — implementação:** (1) o contrato real do backend (`purchase_lists.py`, `purchases.py`) foi lido antes dos schemas e confere com o §7 (enums, `last_purchase`, `source_list`); (2) a Purchasing 10 e a 11 já estavam em `completed/`, então a pilha real das listas pôde ser exercitada, mas as telas só chegam nas 15 a 17; (3) arquivos de apoio fora da lista: `PurchasesTable.test.ts`, `PurchasesView.test.ts`, `utils.test.ts` e `service.test.ts` (fixtures de linha da compra ganharam `source_list: null`, previsto no §7.2) e `features/inventory/README.md` (linha do `route.ts`); (4) a verificação no navegador (Chromium, 1280 e 390 px, backend e Vite locais com Postgres 16 do sistema, conta de admin fictícia) conferiu: `/estoque/fornecedores?busca=alvorada&pagina=2` abre `/compras/fornecedores` com a mesma `query`, `/estoque/fornecedores/novo` abre `/compras/fornecedores/novo`, breadcrumb "Início › Compras › Fornecedores (› Cadastrar fornecedor)", item "Compras" ativo (a barra lateral fica recolhida no celular), e a Visão Geral de Estoque com "Grupos", "Importar insumos" e "Novo Insumo" e sem "Fornecedores", sem erro de console. **Não verificado no navegador:** o cozinheiro em `/compras/fornecedores` e no endereço antigo (coberto pelo caso 14 do `route.test.ts`).

> **Série de frontend da Onda 3:** Purchasing 14 (esta), 15 (Listas: lista e detalhe), 16 (Nova lista e Editar lista), 17 (Nova compra a partir da lista), 18 (Visão Geral) e 19 (Análise de preços). Uma branch para a série (`feat/purchasing`), um commit por spec, um PR no fim (`AGENT.md` §7). Roteiro: [`ROTEIRO-IMPLEMENTACAO-ONDA-3.md`](../ROTEIRO-IMPLEMENTACAO-ONDA-3.md) (proposto).

> **Gate:** a parte de **Fornecedores** (§5.2) não depende de backend novo e se verifica contra a pilha real já. A parte das **listas** (schemas e `purchaseService`, §7 e §8) fica **não verificada contra a pilha real** até as Purchasing 10 e 11 (backend) estarem implementadas na branch; até lá, `axios-mock-adapter` e, no navegador, API simulada (`page.route`).

---

## 1. Objetivo

Preparar a Onda 3 no frontend e cumprir a decisão 8 do design: **Fornecedores passa do Estoque para Compras**. As rotas viram `/compras/fornecedores…` (as antigas `/estoque/fornecedores…` redirecionam), o breadcrumb diz "Início › Compras › Fornecedores" e o botão "Fornecedores" sai da Visão Geral de Estoque (ele volta no cabeçalho de Compras, na Purchasing 18). A spec também cria a **base das listas de compra**: schemas zod das respostas da Purchasing 10, `source_list` na compra (Purchasing 11), funções do `purchaseService`, chaves de consulta e os nomes das rotas das listas.

## 2. Escopo

**Dentro do escopo**
- Rotas de Fornecedores filhas de `compras` (`fornecedores`, `fornecedores/novo`, `fornecedores/:supplierId`), com os nomes novos e o redirecionamento das três antigas, preservando `query`.
- `SUPPLIERS_ROUTE_NAME` sai de `shared/layout/MainLayout/navigation.ts` e vai para `features/purchasing/route.ts` (nenhuma outra feature precisa mais do nome).
- Botão "Fornecedores" removido do cabeçalho de `InventoryView`.
- Schemas `purchase-list.schema.ts` (linha, detalhe, insumo, calendário) e `source_list` em `purchaseListEntrySchema` e `purchaseSchema`.
- `purchaseService`: `listPurchaseLists`, `getPurchaseList`, `createPurchaseList`, `updatePurchaseList`, `deletePurchaseList`; `createPurchase` aceita `source_list_id`.
- Chaves `purchasingKeys.purchaseLists(filters)` e `purchaseList(listId)`; nomes de rota das listas (as rotas entram nas 15 e 16, como a Onda 2 fez, Purchasing 05 D9).
- README da feature, `docs/nav/SUMMARY.md`.

**Fora do escopo**
- Telas das listas: Purchasing 15 e 16. Nova compra a partir da lista: 17. Visão Geral (cartões, filtros, botões "Listas de compra" e "Fornecedores", menu ⋯): 18. Análise de preços: 19.
- Um **subitem** "Fornecedores" na barra lateral: o menu é plano (`useNavigation` lê só `meta.nav` de rotas com nome; não há subitens). "No menu Compras" quer dizer: dentro do módulo Compras, com o item "Compras" ativo e o caminho "Início › Compras › Fornecedores" (D2).
- Mudar as telas de Fornecedores: só o lugar das rotas e os nomes.

---

## 3. Inventário do Figma

Lido pelo Figma MCP (`get_metadata`, estrutura e textos) em 2026-12-19; a imagem não foi baixada (proxy, `_shared/2026-10-13-figma-screenshot-blocked-render-svg.md`). **Comparação visual: não verificada contra o frame.**

| Frame | `node-id` | O que esta spec usa |
|-------|-----------|---------------------|
| Visão Geral 01 · Compras | `2149:2261` | Botão "Fornecedores" (`Building`) no cabeçalho de Compras: a Purchasing 18 o coloca; aqui só a rota que ele abre |
| Listas de compra 01 · Listas | `2149:2372` | Breadcrumb "Início › Compras › Listas de compra" (nome da rota-pai das listas) |
| Listas de compra 02 · Detalhe | `2149:2485` | Breadcrumb "… › Listas de compra › Hortifrúti da semana" |
| Listas de compra 03 · Editar | `2149:2600` | Breadcrumb "… › Listas de compra › Hortifrúti da semana › Editar" |

**Sem frame** ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md), "Sem frame"): "Fornecedores no menu Compras: só rota, menu e redirecionamento". As telas de Fornecedores ficam como estão (frames da Onda 1, `2083:1190`, `2085:1297`, `2085:1535`), só com o breadcrumb novo.

**Sobras e diferenças do desenho** (a spec vence):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Nome da lista no breadcrumb ("Hortifrúti da semana") | Título dinâmico | Título estático "Lista de compra": o contrato da navegação não lê título dinâmico (Inventory 48 D5); o nome fica no `h1` |
| Fornecedores nas telas da Onda 1 | "Início › Estoque › Fornecedores" | "Início › Compras › Fornecedores" (decisão 8 do design) |

### 3.1. Campo do frame × campo da API (só o que esta spec lê)

| Frame | Campo | Onde |
|-------|-------|------|
| "CP-0047 · da lista Hortifrúti da semana" (Visão Geral) | `PurchaseListOut.source_list.name` | Purchasing 11 §5 |
| "Criada a partir da lista {nome}" (Nova compra) | `source_list` do `PurchaseOut` depois de salvar; antes, o nome do detalhe da lista | Purchasing 11 §5, Purchasing 10 §5 |
| Todos os campos das listas | `PurchaseListRowOut`, `PurchaseListDetailOut`, `PurchaseListItemOut` | Purchasing 10 §5 (espelhados no §7.1; as telas e as divergências estão nas 15 e 16) |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── README.md                              # ALTERAR — propósito (Onda 3, Fornecedores em Compras) e tabela
├── route.ts                               # ALTERAR — supplierRoutes viram filhas de 'compras'; redirects; nomes das listas (§5)
├── constants.ts                           # ALTERAR — chaves purchaseLists e purchaseList; limites das listas (§8.1)
├── types.ts                               # ALTERAR — PurchaseList*, PurchaseListFilters, bodies (§7.3)
├── service.ts                             # ALTERAR — funções das listas; createPurchase com source_list_id (§8.2)
├── service.test.ts                        # ALTERAR — casos 1 a 7
├── purchase.fixtures.ts                   # ALTERAR — listas e source_list fictícios (só testes)
├── schemas/
│   ├── purchase.schema.ts                 # ALTERAR — sourceListSchema; source_list na linha e no detalhe (§7.2)
│   ├── purchase-list.schema.ts            # CRIAR — respostas da Purchasing 10 (§7.1)
│   └── purchase-list.schema.test.ts       # CRIAR — casos 8 a 11
├── views/
│   ├── SupplierCreateView.vue             # ALTERAR — SUPPLIERS_ROUTE_NAME vem de ../route
│   └── SupplierEditView.vue               # ALTERAR — idem
```

Fora de `features/purchasing/` (a aprovação desta spec cobre a alteração):

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/router.ts` | alterar | `createInventoryRoutes(supplierRedirectRoutes)` no lugar de `supplierRoutes`; `purchasingRoutes` já inclui Fornecedores |
| `frontend/src/shared/layout/MainLayout/navigation.ts` | alterar | Remove `SUPPLIERS_ROUTE_NAME` (só o Estoque o usava fora da feature) |
| `frontend/src/features/inventory/views/InventoryView.vue` | alterar | Remove o botão "Fornecedores", o import do nome e o ícone `Truck` se ficar sem uso |
| `frontend/src/features/inventory/views/InventoryView.test.ts` | alterar | Caso 16: sem botão "Fornecedores"; a rota simulada `estoque-fornecedores` sai (linha 84) |
| `frontend/src/features/inventory/route.test.ts` | alterar | Casos 12 a 15 (linhas 10 a 12 e 211 a 300): os testes de `/estoque/fornecedores…` viram testes de redirecionamento; os de abertura, breadcrumb e papel vão para `/compras/fornecedores…` |
| `frontend/src/router.test.ts` | alterar | Caso 17: o estoquista abre `/compras/fornecedores`, o item ativo é "Compras" |
| `features/purchasing/**/*.test.ts` com caminho `/estoque/fornecedores` | alterar | Rotas simuladas com os caminhos e nomes novos: `SuppliersTable.test.ts:23`, `DeliveryLinesEditor.test.ts:37`, `PurchaseReceive.test.ts:52`, `SupplierCreateView.test.ts:31-36`, `SupplierEditView.test.ts:40-44, 178, 188`, `SuppliersView.test.ts:38-44, 103, 117`, `useCreateSupplier.test.ts:35`. Só troca de caminho e nome; nenhuma asserção de comportamento muda |
| `.agent/docs/nav/SUMMARY.md` | alterar | Fornecedores em `/compras/fornecedores`; redirecionamento das antigas |
| `.agent/CODEMAP.md` | alterar | Se citar `/estoque/fornecedores` |

Conferido no código (2026-12-19): `SUPPLIERS_ROUTE_NAME = 'estoque-fornecedores'` em `shared/layout/MainLayout/navigation.ts:40`, usado fora da feature só por `inventory/views/InventoryView.vue:9,126` (o botão) e `inventory/route.test.ts:12`; dentro, por `SupplierCreateView.vue:11` e `SupplierEditView.vue:8`. `SUPPLIER_EDIT_ROUTE_NAME` (`estoque-fornecedor`) é usado por `DeliveryLinesEditor.vue:105` (link do fornecedor no recebimento), `SuppliersTable.vue:65,100`, `SuppliersView.vue:35` e `useCreateSupplier.ts:47`: todos importam a constante, então a troca do valor basta. `createInventoryRoutes(extraChildren)` (`inventory/route.ts:101`) pendura filhas extras em `estoque`. O menu é plano e marca ativo o registro mais específico com `meta.nav` (`useNavigation.ts:69`): sob `compras`, o item "Compras" fica ativo. O detalhe do insumo (Inventory 56) e a Nova movimentação (Transactions 23) não ligam para as rotas de Fornecedores (`grep` sem resultado).

---

## 5. Rota e navegação

### 5.1. Nomes (constantes em `route.ts`)

```ts
export const SUPPLIERS_ROUTE_NAME = 'compras-fornecedores' // moved from shared/layout (Purchasing 14 D3)
export const SUPPLIER_NEW_ROUTE_NAME = 'compras-fornecedor-novo'
export const SUPPLIER_EDIT_ROUTE_NAME = 'compras-fornecedor'

// Purchase lists: the routes are added by Purchasing 15 (list, detail) and 16 (new, edit)
export const PURCHASE_LISTS_ROUTE_NAME = 'compras-listas'
export const PURCHASE_LIST_NEW_ROUTE_NAME = 'compras-listas-nova'
export const PURCHASE_LIST_ROUTE_NAME = 'compras-listas-lista' // the detail
export const PURCHASE_LIST_EDIT_ROUTE_NAME = 'compras-listas-editar'
```

`compras-lista` já é o nome da lista de **compras** (Purchasing 05): os nomes das listas de compra levam o prefixo `compras-listas-` para não colidir.

### 5.2. Fornecedores dentro de `compras`

```ts
/** Suppliers (Wave 1 screens), children of 'compras' since Wave 3 (design decision 8). */
const supplierChildren: RouteRecordRaw = {
  // Unnamed parent: "Início › Compras › Fornecedores › Cadastrar fornecedor"
  path: 'fornecedores',
  meta: { title: 'Fornecedores' },
  children: [
    { path: '', name: SUPPLIERS_ROUTE_NAME, component: () => import('./views/SuppliersView.vue') },
    { path: 'novo', name: SUPPLIER_NEW_ROUTE_NAME, component: () => import('./views/SupplierCreateView.vue'), meta: { title: 'Cadastrar fornecedor' } },
    { path: ':supplierId', name: SUPPLIER_EDIT_ROUTE_NAME, component: () => import('./views/SupplierEditView.vue'), props: true, meta: { title: 'Fornecedor' } },
  ],
}

export const purchasingRoutes: RouteRecordRaw[] = [
  {
    path: 'compras',
    name: PURCHASES_ROUTE_NAME,
    redirect: { name: PURCHASES_LIST_ROUTE_NAME },
    meta: { title: 'Compras', nav: { icon: ShoppingCart, order: 50 }, roles: ['admin', 'stockist'] },
    children: [
      { path: '', name: PURCHASES_LIST_ROUTE_NAME, component: () => import('./views/PurchasesView.vue') },
      supplierChildren, // static segments before ':purchaseId'
      // Purchasing 15 and 16 add 'listas' here
      { path: 'nova', /* … as today */ },
      { path: ':purchaseId', /* … as today */ },
    ],
  },
]

/** The old addresses (Wave 1 bookmarks), children of 'estoque': they keep the query. */
export const supplierRedirectRoutes: RouteRecordRaw[] = [
  { path: 'fornecedores', redirect: (to) => ({ name: SUPPLIERS_ROUTE_NAME, query: to.query }) },
  { path: 'fornecedores/novo', redirect: (to) => ({ name: SUPPLIER_NEW_ROUTE_NAME, query: to.query }) },
  { path: 'fornecedores/:supplierId', redirect: (to) => ({ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId: to.params.supplierId }, query: to.query }) },
]
```

- `roles` saem do pai `fornecedores`: o pai `compras` já restringe a admin e estoquista (o guarda soma os `roles` de toda rota casada).
- O cozinheiro que abre `/estoque/fornecedores` é redirecionado para `/compras/fornecedores` e cai em `forbidden`, como antes.
- `supplierRoutes` (o export antigo) sai; `router.ts` passa `supplierRedirectRoutes` ao `createInventoryRoutes`.
- Breadcrumb: "Início › Compras › Fornecedores", "… › Fornecedores › Cadastrar fornecedor", "… › Fornecedores › Fornecedor". Títulos da aba: "Fornecedores · RistoApp", etc. (sem mudança).
- Os botões "Voltar para Fornecedores" das telas (já existentes) continuam iguais: apontam pelo nome.

---

## 6. Contrato consumido

Prefixo `/api/v1/purchasing` (o `baseURL` do cliente já tem `/api/v1`).

| Chamada | Corpo ou query | Resposta | Spec de backend |
|---------|----------------|----------|-----------------|
| `GET /purchasing/purchase-lists` | `page`, `page_size`, `status?` (`active` \| `inactive`), `search?` | `PaginatedResponse[PurchaseListRowOut]` | Purchasing 10 §4.1 |
| `POST /purchasing/purchase-lists` | `CreatePurchaseListRequest` | `201 SuccessResponse[PurchaseListDetailOut]` | 10 §4.2 |
| `GET /purchasing/purchase-lists/{list_id}` | — | `SuccessResponse[PurchaseListDetailOut]` | 10 §4.3 |
| `PATCH /purchasing/purchase-lists/{list_id}` | `UpdatePurchaseListRequest` (`expected_updated_at`, `item_ids` completo) | `SuccessResponse[PurchaseListDetailOut]` | 10 §4.4 |
| `DELETE /purchasing/purchase-lists/{list_id}` | — | `204` | 10 §4.5 |
| `POST /purchasing/purchases` | + `source_list_id?` | `PurchaseOut` com `source_list` | 11 §4 |
| `GET /purchasing/purchases`, `GET /purchasing/purchases/{id}` | — | + `source_list: { id: uuid \| null, name } \| null` | 11 §5 |

Os erros de cada chamada são tratados pelas telas (15 a 17). O service não trata erro (Purchasing 05 §8.2).

---

## 7. Schemas

### 7.1. `schemas/purchase-list.schema.ts` (espelha a Purchasing 10 §5)

```ts
import { z } from 'zod'

import { decimalText, isoDateTime, itemRefSchema, packageRefSchema, referenceSourceSchema, suggestionSourceSchema } from './purchase.schema'

export const PURCHASE_LIST_NAME_MIN = 2 // mirror of the API (PurchaseName)
export const PURCHASE_LIST_NAME_MAX = 120
export const PURCHASE_LIST_DESCRIPTION_MAX = 500
export const PURCHASE_LIST_ITEMS_MAX = 100
export const PURCHASE_LISTS_MAX = 50

const isoDate = z.iso.date() // "YYYY-MM-DD"

export const purchaseListFrequencySchema = z.enum(['daily', 'weekly', 'biweekly', 'monthly'])
export const purchaseListStatusSchema = z.enum(['active', 'inactive'])
export const purchaseListProblemSchema = z.enum(['item_inactive', 'supplier_unavailable'])

const calendarFields = {
  frequency: purchaseListFrequencySchema,
  weekdays: z.array(z.number().int().min(1).max(7)).nullable(), // ISO: 1 = Monday … 7 = Sunday
  month_day: z.number().int().min(1).max(31).nullable(),
}

export const purchaseListRowSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  ...calendarFields,
  status: purchaseListStatusSchema,
  next_dates: z.array(isoDate).max(2), // [] when inactive
  due_today: z.boolean(),
  items_count: z.number().int().nonnegative(),
  updated_at: isoDateTime,
})

export const listSupplierSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  primary_vendor: z.object({ name: z.string(), phone: z.string() }).nullable(),
}) // OrderSupplierOut (Purchasing 02 §5)

export const purchaseListItemSchema = z.object({
  id: z.uuid(),
  position: z.number().int().nonnegative(),
  item: itemRefSchema,
  category: z.string(),
  balance: decimalText,
  packages: z.array(packageRefSchema),
  supplier: listSupplierSchema.nullable(),
  supplier_source: suggestionSourceSchema.nullable(),
  reference_price: decimalText.nullable(), // per display unit
  reference_source: referenceSourceSchema.nullable(),
  last_purchase: z.object({ quantity_display: decimalText, unit_price: decimalText, date: isoDateTime }).nullable(),
  problem: purchaseListProblemSchema.nullable(),
})

export const purchaseListDetailSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  description: z.string().nullable(),
  ...calendarFields,
  starts_on: isoDate,
  timezone: z.string(),
  status: purchaseListStatusSchema,
  next_dates: z.array(isoDate).max(2),
  due_today: z.boolean(),
  items_count: z.number().int().nonnegative(),
  items_with_problem: z.number().int().nonnegative(),
  created_at: isoDateTime,
  created_by_name: z.string(),
  updated_at: isoDateTime, // the PATCH token
  updated_by_name: z.string(),
  items: z.array(purchaseListItemSchema),
})
```

Os enums são fechados de propósito: um valor novo do backend é mudança de contrato e quebra o parse (aprendizado `frame-fields-missing-from-api`); por isso a série não usa `.catch`.

**Q-F1 respondida (usuário, 2026-12-19: B):** a [Purchasing 10 Revisão 2](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) acrescenta a última compra feita a partir da lista (linha e detalhe) e os fornecedores da linha. O schema acima ganha:

```ts
export const listLastPurchaseSchema = z.object({
  id: z.uuid(),
  code: z.string().regex(/^CP-\d{4,}$/),
  status: z.enum(['placed', 'completed', 'cancelled']), // never a draft
  receiving: z.boolean(),
  date: isoDateTime, // placed_at
})
// purchaseListRowSchema gains:
last_purchase: listLastPurchaseSchema.nullable(),
supplier_names: z.array(z.string()).max(3),
suppliers_count: z.number().int().nonnegative(),
// purchaseListDetailSchema gains:
last_purchase: listLastPurchaseSchema.nullable(),
```

### 7.2. `schemas/purchase.schema.ts` (acréscimo)

```ts
export const sourceListSchema = z.object({ id: z.uuid().nullable(), name: z.string().min(1) }) // Purchasing 11; id null once the list was deleted
// purchaseListEntrySchema and purchaseSchema gain:
source_list: sourceListSchema.nullable(),
```

O campo é **obrigatório** (pode ser `null`): a API da Purchasing 11 sempre o manda. As fixtures da Onda 2 ganham `source_list: null`.

### 7.3. `types.ts` (acréscimos)

`PurchaseListRow`, `PurchaseListDetail`, `PurchaseListItem`, `PurchaseListFrequency`, `PurchaseListStatus`, `PurchaseListProblem`, `SourceList` (`z.infer`); `PurchaseListFilters = { status: 'all' | 'active' | 'inactive'; search: string; page: number }` (usado pela 15); `CreatePurchaseListBody` e `UpdatePurchaseListBody` (espelho dos requests da Purchasing 10 §5); `CreatePurchaseBody` ganha `source_list_id?: string`.

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const PURCHASE_LISTS_PAGE_SIZE = 20
// purchasingKeys gains (every list write invalidates purchasingKeys.all, as the purchases)
purchaseLists: (filters: PurchaseListFilters) => ['purchasing', 'purchase-lists', filters] as const,
purchaseList: (listId: string) => ['purchasing', 'purchase-list', listId] as const,
```

### 8.2. `service.ts` (acréscimos ao `purchaseService`)

```ts
async listPurchaseLists(filters: PurchaseListFilters, pageSize = PURCHASE_LISTS_PAGE_SIZE): Promise<Paginated<PurchaseListRow>>
  // GET /purchasing/purchase-lists; status only when not 'all'; search only when filled
async getPurchaseList(listId: string): Promise<PurchaseListDetail>
async createPurchaseList(body: CreatePurchaseListBody): Promise<PurchaseListDetail>
async updatePurchaseList(listId: string, body: UpdatePurchaseListBody): Promise<PurchaseListDetail>
async deletePurchaseList(listId: string): Promise<void>
```

Cada leitura valida a resposta com o schema (`envelope` ou `paginatedEnvelope`), como as da Onda 2. `createPurchase(body)` não muda de assinatura: `source_list_id` vai no corpo quando existir (Purchasing 17).

---

## 9. Componentes

Nenhum componente novo. Muda só o cabeçalho de `InventoryView.vue`: sai o `RouterLink` do botão "Fornecedores" (e o comentário "Suppliers live under Estoque until Wave 3"); ficam "Grupos", "Importar insumos" e "Novo Insumo".

---

## 10. Ações e erros

Sem escrita nesta spec. Redirecionamento e permissão:

| Situação | Tela |
|----------|------|
| Favorito antigo `/estoque/fornecedores?busca=x&pagina=2` | Abre `/compras/fornecedores?busca=x&pagina=2` (a query passa) |
| `/estoque/fornecedores/{id}` | Abre `/compras/fornecedores/{id}` |
| Cozinheiro em `/compras/fornecedores` ou no endereço antigo | `forbidden` (guarda de rota) |

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Fornecedores vira filho de `compras`, com redirecionamento das três rotas antigas preservando a `query` | Decisão 8 do design e a recomendação aprovada no índice ("mover, com redirecionamento"); favoritos e links salvos da Onda 1 continuam funcionando |
| D2 | Sem subitem na barra lateral; o item "Compras" fica ativo nas telas de Fornecedores | O menu é plano (`useNavigation`); criar subitens é mudança de `shared/layout` (spec da série UI). O caminho já diz "Compras › Fornecedores" e o botão volta na Visão Geral (Purchasing 18) |
| D3 | `SUPPLIERS_ROUTE_NAME` volta para `features/purchasing/route.ts` | Morava em `shared/` só porque o Estoque ligava para ele (Purchasing 01 Revisão 1); sem o botão, nenhuma outra feature o usa |
| D4 | Nomes `compras-fornecedores`, `compras-fornecedor-novo`, `compras-fornecedor` | Padrão `<módulo>-<tela>` das rotas; o prefixo do módulo novo |
| D5 | Os nomes das rotas das listas nascem aqui; as rotas, nas 15 e 16 | Mesmo arranjo da Onda 2 (Purchasing 05 D9): sem tela provisória numa rota |
| D6 | Schemas das listas com enums fechados e `source_list` obrigatório (nullable) | Espelho fiel da API; campo ausente é erro de contrato, não estado vazio (`_shared/2026-11-06-list-fixture-copied-from-detail.md`) |
| D7 | Funções das listas no mesmo `purchaseService` | Mesma API (`/purchasing`); a Onda 2 separou só por API (Purchasing 05 D8) |

## 12. Ajustes em outras specs e docs (ao concluir)

- [Purchasing 01 de frontend](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md): nota "Revisão N" — Fornecedores em `/compras/fornecedores` desde a Purchasing 14; o botão da Visão Geral de Estoque saiu (D1 dela cumprida).
- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `docs/nav/SUMMARY.md`; `docs/inventory/CHANGELOG.md` (o botão saiu da Visão Geral de Estoque).
- `frontend/src/features/purchasing/README.md`: propósito e a tabela (Fornecedores em Compras; schemas das listas).
- [Índice](../README.md): situação desta spec.

---

## 13. Critérios de aceite

- [ ] `/compras/fornecedores`, `/compras/fornecedores/novo` e `/compras/fornecedores/:supplierId` abrem as telas da Onda 1 para admin e estoquista, com o breadcrumb "Início › Compras › Fornecedores…" e o item "Compras" ativo.
- [ ] Os três endereços `/estoque/fornecedores…` redirecionam para os novos, com a `query`; o cozinheiro cai em `forbidden`.
- [ ] A Visão Geral de Estoque não mostra mais o botão "Fornecedores".
- [ ] `purchaseService` lê e escreve listas com os schemas do §7; `source_list` aceito em compra e na lista de compras.
- [ ] `python3 .agent/tools/check_harness.py` sem achados (README da feature).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [ ] Navegador (skill `verify`, 1280 e 390 px): Fornecedores pelo endereço novo e pelo antigo. Pilha real das listas: **não verificada** até as Purchasing 10 e 11 (backend).

## 14. Casos de teste

**`service.test.ts`**
1. `listPurchaseLists` chama `/purchasing/purchase-lists` com `page` e `page_size=20`, sem `status` nem `search` quando vazios; com "Inativas" e busca, `status=inactive` e `search`.
2. `getPurchaseList` valida o detalhe; campo faltando (`items_with_problem`) → erro de validação.
3. `createPurchaseList` faz `POST` com o corpo e devolve o detalhe validado.
4. `updatePurchaseList` faz `PATCH` em `/purchase-lists/{id}` com `expected_updated_at` e `item_ids`.
5. `deletePurchaseList` faz `DELETE` e não lê corpo (`204`).
6. `createPurchase` com `source_list_id` envia o campo; sem ele, o corpo não tem a chave.
7. `listPurchases` e `getPurchase` aceitam `source_list` `null`, com `id` e com `id: null` (lista excluída).

**`schemas/purchase-list.schema.test.ts`**
8. Linha com `next_dates: []`, `status: 'inactive'`, `last_purchase: null` e `supplier_names: []` é aceita; `next_dates` com 3 datas e `last_purchase.status: 'draft'` são recusados.
9. Insumo com `supplier: null`, `last_purchase: null`, `problem: null` é aceito; `problem: 'package_unavailable'` é recusado (saiu na Revisão 1 da Purchasing 10).
10. `frequency: 'custom'` e `weekdays: [0]` são recusados.
11. Detalhe com `timezone` e `starts_on` (`YYYY-MM-DD`) aceito; `starts_on` com hora é recusado.

**`features/inventory/route.test.ts` (alterar)**
12. `/estoque/fornecedores?busca=x` redireciona para `compras-fornecedores` com `busca=x`.
13. `/estoque/fornecedores/novo` e `/estoque/fornecedores/{id}` redirecionam para `compras-fornecedor-novo` e `compras-fornecedor` com o mesmo `supplierId`.
14. Admin em `/compras/fornecedores/novo`: breadcrumb "Início › Compras › Fornecedores › Cadastrar fornecedor"; cozinheiro: `forbidden`.
15. `createInventoryRoutes(supplierRedirectRoutes)` continua com as rotas de `estoque` e mais as três de redirecionamento.

**`features/inventory/views/InventoryView.test.ts` (alterar)**
16. O cabeçalho mostra "Grupos", "Importar insumos" e "Novo Insumo" ao admin, e não mostra "Fornecedores".

**`router.test.ts` (alterar)**
17. Estoquista em `/compras/fornecedores`: h1 "Fornecedores", item ativo "Compras", título da aba "Fornecedores · RistoApp".
