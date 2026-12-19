# Purchasing 05 — Base da Onda 2 e lista de Compras (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (`GET /purchases`, `PurchaseListOut`; backend); [Purchasing 01 de frontend](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) (base da feature: `service`, chaves, `utils`); NAV-01 (item "Compras" do menu); UI-01 a UI-17 (`Base*`) |
| Bloqueia     | Purchasing 06 (rascunho), 07 (sugestões), 08 (receber) e 09 (ajustes e encerramento) de frontend: usam as rotas, os schemas, o `purchaseService` e as chaves que esta spec cria |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 12, 13, 20 (parcial) e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) T-03, Q-04; [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md) §1 e §5; [aprendizado do vocabulário](../../../docs/purchasing/learn/2026-12-18-purchase-and-order-vocabulary.md). **Sem frame** para a lista (desenho mínimo aprovado pelo usuário em 2026-12-18, §3); casca e breadcrumb dos frames "Pedidos 01 e 02" (`2112:1725`, `2132:1726`, [LINKS](../../../docs/purchasing/figma/LINKS.md)) |

> **Série de frontend da Onda 2:** Purchasing 05 (esta), 06 (Nova compra e rascunho), 07 (Sugestão de Compras), 08 (Receber compra) e 09 (ajustes e encerramento), mais a Transactions 22 (origem "Compras" em Movimentações). Uma branch para a série (`feat/purchasing`), um commit por spec, um PR no fim (`AGENT.md` §7). Divisão, rotas e desenhos sem frame aprovados pelo usuário em 2026-12-18 ("aprovo as recomendações").

> **Gate:** a verificação contra a pilha real fica **não verificada** até a Purchasing 02 (backend) estar implementada. Até lá, testes com `axios-mock-adapter` e verificação no navegador com a API simulada (`page.route`).

> **Revisão 1 (2026-12-19) — Visão Geral e menu ⋯ por linha (design da Onda 3, usuário):** o design aprovou a Visão Geral **sobre esta lista** (frame "Visão Geral 01 · Compras", [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md), decisão 6): quatro cartões (`BaseStatCard`) acima da tabela e abaixo das abas, filtros de período e fornecedor, botões "Listas de compra" e "Fornecedores" no cabeçalho e, **na linha, um menu ⋯** com "Abrir compra", "Receber entrega" e "Cancelar compra" (o frame mostra o de uma compra Feita). Isso **substitui** o "Sem menu ⋮ na linha" (D6, §3 e o §2) **na spec de frontend da Onda 3**, que desenha o menu por situação (Rascunho: Abrir, Descartar; Concluída: Abrir, Análise de preços; Cancelada: Abrir). **Esta spec, já concluída, não muda** (a implementação da Onda 2 fica como está até a spec da Onda 3). Contrato: nenhum campo novo na lista além de `source_list` ([Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md)).

---

## 1. Objetivo

Trocar o placeholder `/compras` pela **lista de Compras** (decisão 20, parte básica): as compras Feitas, Concluídas e Canceladas, e os **rascunhos** numa aba própria (Q-04), com busca por nome ou código e paginação. Esta spec também cria a **base da Onda 2** na feature `purchasing`: as rotas `/compras`, `/compras/nova` e `/compras/:purchaseId` (nomes; as telas entram nas 06 e 08), os schemas zod da compra, o `purchaseService` e as chaves de consulta.

## 2. Escopo

**Dentro do escopo**
- `/compras` vira rota-mãe (só admin e estoquista, decisão 3), com a lista como filha; o item "Compras" do menu some para o cozinheiro.
- Nomes das rotas `compras-nova` e `compras-compra` (as rotas entram nas Purchasing 06 e 08, como na Onda 1).
- Lista: abas "Compras · Rascunhos", select de situação na aba Compras, busca, paginação, filtros na URL, cartões no celular e os estados de carregando, erro, vazio e sem resultado.
- `purchaseService.listPurchases`, schemas `purchase.schema.ts` (lista e referências compartilhadas) e `purchase-filters.schema.ts`, chaves `purchasingKeys.purchases*`, rótulos de situação.
- Remover o placeholder `PurchasingView.vue`.

**Fora do escopo**
- Nova compra, rascunho, salvar, Fazer compra, descartar: Purchasing 06. Sugestão de Compras: 07. Receber compra: 08. Corrigir, estornar, concluir, cancelar e leitura da compra fechada: 09.
- Visão Geral com cards, filtros por período e por fornecedor, recorrência e análise de preços: Onda 3.
- Menu ⋮ na linha: a única ação é abrir a compra (desenho aprovado, §3).
- Mover Fornecedores para Compras: Onda 3 (Purchasing 01 de frontend, D1).
- Origem "Compras" em Movimentações: Transactions 22.

---

## 3. Inventário do Figma

Não há frame da lista (decisão do usuário no design: só Nova compra e Receber compra, [LINKS](../../../docs/purchasing/figma/LINKS.md) "Sem frame"). Dos frames da seção `2131:1511` vêm só a casca e o caminho:

| Frame | `node-id` | O que esta spec usa |
|-------|-----------|---------------------|
| Pedidos 01 · Novo pedido | `2112:1725` | Breadcrumb "Início › Compras › Pedidos › Novo pedido" e o botão "Voltar para Pedidos" |
| Pedidos 02 · Receber pedido | `2132:1726` | Breadcrumb "Início › Compras › Pedidos › PD-0042"; selo "Recebendo" (azul) |

**Sobras e diferenças do desenho** (a spec vence, `AGENT.md` §3; [REVISOES-ONDA-2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md) §1):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Nível "Pedidos" no breadcrumb | "Início › Compras › Pedidos › …" | "Início › Compras › …": a lista **é** `/compras`; não existe nível "Pedidos" (Pedido é o grupo do fornecedor, decisão 22) |
| "Voltar para Pedidos" | Botão nas telas | "Voltar para Compras" (Purchasing 06 e 08) |
| Código `PD-0042` | Exemplo | `CP-0042` (decisão 2 corrigida) |

**Desenho mínimo sem frame, aprovado (2026-12-18):** §9.

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── README.md                                 # ALTERAR — tabela do primeiro nível e propósito (Onda 2)
├── route.ts                                  # ALTERAR — purchasingRoutes vira rota-mãe; nomes de rota (§5)
├── constants.ts                              # ALTERAR — tamanho de página, rótulos de situação e de aba, chaves (§8.1)
├── types.ts                                  # ALTERAR — PurchaseListEntry, PurchaseFilters, PurchaseStatus (§7.3)
├── utils.ts                                  # ALTERAR — purchasesNoun, formatDateTime, purchaseDateText, supplierNamesText (§8.3)
├── utils.test.ts                             # ALTERAR — casos 9 a 12
├── service.ts                                # ALTERAR — purchaseService.listPurchases (§8.2)
├── service.test.ts                           # ALTERAR — casos 6 a 8
├── schemas/
│   ├── purchase.schema.ts                    # CRIAR — referências e a linha da lista (§7.1)
│   ├── purchase-filters.schema.ts            # CRIAR — aba, situação, busca e página na URL (§7.2)
│   └── purchase-filters.schema.test.ts       # CRIAR — casos 1 a 5
├── composables/
│   ├── usePurchaseFilters.ts                 # CRIAR — filtros na URL
│   └── usePurchases.ts                       # CRIAR — página da lista
├── components/
│   ├── PurchaseFilters.vue                   # CRIAR — abas, busca e select (§9.1)
│   ├── PurchasesTable.vue                    # CRIAR — tabela e cartões (§9.2)
│   ├── PurchasesTable.test.ts                # CRIAR — casos 13 a 19
│   └── PurchaseStatusBadge.vue               # CRIAR — selo da situação (§9.3), usado também nas 06, 08 e 09
└── views/
    ├── PurchasesView.vue                     # CRIAR — a página (§9.5)
    ├── PurchasesView.test.ts                 # CRIAR — casos 20 a 25
    └── PurchasingView.vue                    # REMOVER — o placeholder
```

Fora de `features/purchasing/` (testes e docs de outros módulos que citam o placeholder; a aprovação desta spec cobre a alteração):

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/router.test.ts` | alterar | Caso 26: o menu do cozinheiro perde "Compras" (linha 101); `/compras` mostra o h1 "Compras", não "Compras em desenvolvimento" (linha 381); o título da aba continua "Compras · RistoApp" (linha 211) |
| `frontend/src/features/inventory/route.test.ts` | alterar | Caso 27: "leaves /compras as the placeholder" (linha 243) passa a esperar `compras-lista` em `/compras` |
| `frontend/src/router.ts` | sem mudança | Continua com `...purchasingRoutes` |

Conferido no código (2026-12-18): o placeholder é `views/PurchasingView.vue` com `ModuleUnderConstruction` e a rota-folha `compras` com `meta.nav` (`route.ts`); o menu monta os itens a partir de rotas **com nome** e `meta.nav`, e esconde as que têm `roles` sem o papel (`useNavigation.ts:47` e `:56`); a Contagem é o precedente de rota-mãe nomeada com `redirect` e `roles` (`stock-count/route.ts:38`); os testes do `MainLayout` usam rota `compras` própria e não mudam; `paginatedEnvelope` em `shared/api/envelope.ts`; `formatMoney` e `formatDecimal` em `shared/utils/decimal.ts`; selos de situação com `BaseBadge` e tons como `EXECUTION_STATUS_BADGES` (`stock-count/constants.ts:154`); abas com `BaseSegmentedControl` (`StockCountView.vue:211`).

---

## 5. Rota e navegação

```ts
// features/purchasing/route.ts
export const PURCHASES_ROUTE_NAME = 'compras' // the parent: menu item and breadcrumb level
export const PURCHASES_LIST_ROUTE_NAME = 'compras-lista'
export const PURCHASE_NEW_ROUTE_NAME = 'compras-nova' // the route is added by Purchasing 06
export const PURCHASE_ROUTE_NAME = 'compras-compra' // the route is added by Purchasing 06 (draft) and 08 (the others)

/** Compras (Wave 2): admin and stockist only (decision 3); the cook has no menu item and is stopped by URL. */
export const purchasingRoutes: RouteRecordRaw[] = [
  {
    path: 'compras', // relative: child of the MainLayout
    name: PURCHASES_ROUTE_NAME,
    redirect: { name: PURCHASES_LIST_ROUTE_NAME },
    meta: { title: 'Compras', nav: { icon: ShoppingCart, order: 50 }, roles: ['admin', 'stockist'] },
    children: [
      { path: '', name: PURCHASES_LIST_ROUTE_NAME, component: () => import('./views/PurchasesView.vue') },
      // Purchasing 06 adds 'nova' before ':purchaseId' (the static segment wins)
    ],
  },
]
```

- Mesmo desenho da Contagem: o item do menu aponta para o pai nomeado, que redireciona para a lista. O cozinheiro deixa de ver "Compras" no menu e cai em `forbidden` em `/compras` (o guarda soma os `roles` de toda rota casada).
- Breadcrumb: "Início › Compras" na lista; as filhas acrescentam "Nova compra" e "Compra" (títulos estáticos, Inventory 48 D5).
- Título da aba: "Compras · RistoApp". `<h1>` da lista: "Compras".
- `supplierRoutes` (Fornecedores em `/estoque/fornecedores`) não muda.

---

## 6. Contrato consumido

Prefixo `/api/v1/purchasing`; o `baseURL` do cliente já tem `/api/v1`.

| Chamada | Query | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `GET /purchasing/purchases` | `page`, `page_size`, `status?` (`draft` \| `placed` \| `completed` \| `cancelled`), `search?` | `PaginatedResponse[PurchaseListOut]` (Purchasing 02 §4.2, §5) | `FORBIDDEN_ROLE` (403), rede, 5xx, resposta fora do contrato |

- **Sem `status`**, a API devolve Feitas, Concluídas e Canceladas, por `created_at` desc. **Com `status=draft`**, só rascunhos, por `updated_at` desc. A tela não ordena.
- `search` vai só preenchida, no máximo 120 caracteres: nome sem acento ou o código (`CP-0042`, `0042`, `42`), quem interpreta é a API.
- `page_size` da lista: `PURCHASES_PAGE_SIZE = 20`.
- "Recebendo" não é filtro: é `status=placed` com `receiving=true` (decisão 12). O filtro "Feitas" mostra as duas.

---

## 7. Schemas

### 7.1. `schemas/purchase.schema.ts` (espelha a Purchasing 02 §5)

Decimais chegam como texto (`DecimalText`) e ficam texto na tela (`shared/utils/decimal.ts`, UI-05 §6.5).

```ts
import { z } from 'zod'

export const PURCHASE_NAME_MIN = 2 // mirror of the API
export const PURCHASE_NAME_MAX = 120
export const PURCHASE_DESCRIPTION_MAX = 500
export const PURCHASE_ITEMS_MAX = 100
export const REASON_MIN = 10
export const REASON_MAX = 500
export const PURCHASE_SEARCH_MAX = 120

const decimalText = z.string().regex(/^-?\d+(\.\d+)?$/)
const isoDateTime = z.iso.datetime({ offset: true })

export const purchaseStatusSchema = z.enum(['draft', 'placed', 'completed', 'cancelled'])
export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const baseUnitSchema = z.enum(['g', 'ml', 'un'])

/** Shared by the detail (Purchasing 06 and 08). */
export const itemRefSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  unit: unitSchema,
  base_unit: baseUnitSchema,
})
export const packageRefSchema = z.object({ id: z.uuid(), name: z.string().min(1), factor: decimalText })
export const supplierRefSchema = z.object({ id: z.uuid(), name: z.string().min(1) })

export const purchaseListEntrySchema = z.object({
  id: z.uuid(),
  code: z.string().regex(/^CP-\d{4,}$/),
  name: z.string().min(1),
  status: purchaseStatusSchema,
  receiving: z.boolean(),
  created_at: isoDateTime,
  created_by_name: z.string(),
  updated_at: isoDateTime,
  placed_at: isoDateTime.nullable(),
  completed_at: isoDateTime.nullable(),
  cancelled_at: isoDateTime.nullable(),
  estimated_total: decimalText,
  items_count: z.number().int().nonnegative(),
  supplier_names: z.array(z.string()).max(3),
  suppliers_count: z.number().int().nonnegative(),
})
```

`decimalText`, `isoDateTime` e as enums são exportados para as 06 a 09. O schema do detalhe (`purchaseSchema`) nasce na Purchasing 06 e cresce na 08.

### 7.2. `schemas/purchase-filters.schema.ts` — filtros na URL

Mesmo desenho de `supplier-filters.schema.ts` (Purchasing 01 §7.2):

```ts
export const purchaseQuerySchema = z.object({
  aba: z.enum(['rascunhos']).optional().catch(undefined), // anything else = the "Compras" tab
  situacao: z.enum(['feitas', 'concluidas', 'canceladas']).optional().catch(undefined), // only in the Compras tab
  busca: z.string().trim().max(PURCHASE_SEARCH_MAX).catch(/* trimmed and cut */).default(''),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})
export function readPurchaseQuery(query: Record<string, unknown>): PurchaseFilters // route.query → filters
export function toPurchaseQuery(filters: PurchaseFilters): Record<string, string> // without the empty ones
export function toPurchaseParams(filters: PurchaseFilters): Record<string, string | number> // filters → API query
```

`PurchaseFilters = { tab: 'purchases' | 'drafts'; status: 'all' | 'placed' | 'completed' | 'cancelled'; search: string; page: number }`. Na aba Rascunhos o `status` é ignorado (fica `all`) e `toPurchaseParams` manda `status=draft`; na aba Compras manda o `status` só quando diferente de `all`. De um parâmetro repetido vale o primeiro.

### 7.3. `types.ts` (acréscimos)

`PurchaseStatus`, `PurchaseListEntry`, `PurchaseFilters`, `PurchaseTab = 'purchases' | 'drafts'`, `PurchaseStatusFilter`, todos `z.infer` ou tipos simples. `Paginated<T>` já existe.

---

> **Revisão 1 (2026-12-19) — implementação:** (1) `toPurchaseParams(filters, pageSize = PURCHASES_PAGE_SIZE)`. (2) O `router.test.ts` monta a lista real: ganhou `VueQueryPlugin`, o `listPurchases` simulado, uma rota `compras-nova` provisória (a rota é da Purchasing 06; D9) e o papel técnico `admin` no caso do item ativo, porque o item agora tem `roles`. (3) O gate do backend foi rodado: a Purchasing 02 está em `completed/` na mesma branch e o `PurchaseListOut` real bate com o schema. (4) **Não verificado:** a verificação visual no navegador (1280, 768 e 390 px, com a API simulada) e contra a pilha real não foi feita nesta rodada; a cobertura é a dos 3008 testes do Vitest, `vue-tsc` e lint.

> **Revisão 2 (2026-12-19, Purchasing 18):** a Revisão 1 (design da Onda 3) foi cumprida pela [Purchasing 18](./SPEC-18-FRONT-OVERVIEW-PURCHASING.md): as abas saíram do `PurchaseFilters` para a tela e ficam acima dos quatro cartões do mês; a aba Compras ganhou os filtros de período e fornecedor na URL (`de`, `ate`, `fornecedor`); a linha mostra a origem ("CP-NNNN · da lista …") e ganhou a coluna e o menu ⋯ (`PurchaseRowMenu`), no lugar do "Sem menu ⋮" (D6); o cabeçalho ganhou "Listas de compra" e "Fornecedores".

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const PURCHASES_PAGE_SIZE = 20

export const PURCHASE_STATUS_BADGES = {
  draft: { label: 'Rascunho', tone: 'neutral' },
  placed: { label: 'Feita', tone: 'neutral' },
  receiving: { label: 'Recebendo', tone: 'info' }, // placed with something received (decision 12)
  completed: { label: 'Concluída', tone: 'success' },
  cancelled: { label: 'Cancelada', tone: 'danger' },
} as const satisfies Record<string, { label: string; tone: BadgeTone }>

export const PURCHASE_TAB_OPTIONS = [
  { value: 'purchases', label: 'Compras' },
  { value: 'drafts', label: 'Rascunhos' },
] as const

export const PURCHASE_STATUS_FILTER_OPTIONS = [
  { value: 'all', label: 'Todas as situações' },
  { value: 'placed', label: 'Feitas' },
  { value: 'completed', label: 'Concluídas' },
  { value: 'cancelled', label: 'Canceladas' },
] as const
```

`purchasingKeys` ganha (toda escrita das 06 a 09 invalida `purchasingKeys.all`, como na Onda 1):

```ts
purchases: (filters: PurchaseFilters) => ['purchasing', 'purchases', filters] as const,
purchase: (purchaseId: string) => ['purchasing', 'purchase', purchaseId] as const,
purchaseItemOptions: (search: string) => ['purchasing', 'purchase-item-options', search] as const, // Purchasing 06
itemSuppliers: (itemId: string) => ['purchasing', 'item-suppliers', itemId] as const, // Purchasing 06
recommendations: () => ['purchasing', 'recommendations'] as const, // Purchasing 07
```

A chave `itemOptions` (busca de insumo do Editar fornecedor) continua com o nome que tem; a da compra é `purchaseItemOptions`.

### 8.2. `service.ts`

```ts
export const purchaseService = {
  async listPurchases(filters: PurchaseFilters): Promise<Paginated<PurchaseListEntry>> {
    const { data } = await http.get<unknown>('/purchasing/purchases', { params: toPurchaseParams(filters) })
    const parsed = purchaseListEnvelope.parse(data) // paginatedEnvelope(purchaseListEntrySchema)
    return { data: parsed.data, meta: parsed.meta }
  },
}
```

Objeto separado do `supplierService` (outra API). O service não trata erro nem navega. As 06 a 09 acrescentam funções ao mesmo objeto.

### 8.3. `utils.ts` (acréscimos, funções puras)

```ts
purchasesNoun(count): 'compra' | 'compras' // and 'rascunho' | 'rascunhos' via draftsNoun
formatDateTime(iso): string // "16/12/2026 às 17:40", pt-BR, browser time zone
purchaseStatusKey(entry): 'draft' | 'placed' | 'receiving' | 'completed' | 'cancelled' // receiving when placed and receiving
purchaseDateText(entry): string // "Feita em 16/12/2026" | "Concluída em …" | "Cancelada em …" (by status; date of the fact)
supplierNamesText(names, count): string // "Hortifrúti São José, Ceasa Central +2" | "Sem fornecedor" with count 0
```

`supplierNamesText` mostra os nomes que vieram (até 3) e "+N" quando `count` > nomes. `formatDate` já existe.

### 8.4. Composables

- `usePurchaseFilters()`: como `useSupplierFilters`. `filters` de `route.query`; `searchText` com `refDebounced` (300 ms); `hasActiveFilters` (busca, ou situação diferente de `all` na aba Compras); `setTab(tab)` (zera situação e volta à página 1, **mantém** a busca), `applySearch`, `setStatus`, `setPage`, `clear()` (zera busca e situação, mantém a aba). `router.replace`.
- `usePurchases(filters)`: `useQuery` com `purchasingKeys.purchases(filters)`, `placeholderData: keepPreviousData`.

---

## 9. Componentes

### 9.1. `PurchaseFilters.vue`

1. `BaseSegmentedControl` (`legend` "Tipo de lista", `tone="brand"`, opções do `PURCHASE_TAB_OPTIONS`), acima da barra.
2. `BaseFilterBar` com `BaseInput type="search"` (`Search`, `maxlength` 120, placeholder "Buscar por nome ou código (CP-0042)", `aria-label` "Buscar compra", `clearable`, `clear-label` "Limpar busca") e, **só na aba Compras**, `BaseSelect` (`label` "Filtrar por situação", `class="md:w-52"`, `highlighted` fora de "Todas as situações", opções do `PURCHASE_STATUS_FILTER_OPTIONS`).

Emite `update:tab`, `applySearch`, `update:status`.

### 9.2. `PurchasesTable.vue`

Props: `purchases`, `tab`, `loading`, `busy`, `error`, `hasFilters`, `phone`. Emite `clear-filters`, `retry`, `create`. `BaseTable` dentro do cartão da tela (sem borda própria, como `SuppliersTable`), `caption` "Compras" ou "Rascunhos".

| Aba | Colunas |
|-----|---------|
| Compras | COMPRA (nome em negrito, link para `PURCHASE_ROUTE_NAME` com `params: { purchaseId }`, `truncate` e `title`; abaixo o código `CP-0042` em cinza) · FORNECEDORES (`supplierNamesText`; "Sem fornecedor" em cinza) · INSUMOS (à direita, `tabular-nums`) · TOTAL ESTIMADO (`formatMoney`, à direita) · DATA (`purchaseDateText`) · SITUAÇÃO (`PurchaseStatusBadge`) |
| Rascunhos | COMPRA (nome e código, link) · INSUMOS · TOTAL ESTIMADO · ATUALIZADO EM (`formatDateTime(updated_at)`) |

Sem menu ⋮ e sem ação na linha além do link (abrir a compra). O total estimado do rascunho é o de agora; o da compra Feita é o congelado (P-05), como a API manda.

**Celular** (`phone`, `useMediaQuery('(max-width: 639px)')`, `BaseTable :stacked="phone"`, slot `card`): nome (link) e o selo na mesma linha; código; fornecedores; "N insumos · R$ total"; data (ou "Atualizado em …"). Sem rolagem horizontal em 390 px.

### 9.3. `PurchaseStatusBadge.vue`

`BaseBadge` com `dot`, rótulo e tom de `PURCHASE_STATUS_BADGES[purchaseStatusKey(purchase)]`. Prop `purchase: { status; receiving }`. Usado também no cabeçalho do rascunho (06) e do Receber compra (08, 09).

### 9.4. Estados sem frame (desenho mínimo aprovado)

| Estado | Mostra |
|--------|--------|
| Carregando (primeira carga) | `BaseTable loading` (esqueleto); abas e filtros já aparecem |
| Trocando de página, aba ou filtro | Linhas atuais esmaecidas e `aria-busy` (`placeholderData`) |
| Erro | No lugar das linhas: `BaseAlert` `danger` com a mensagem do servidor (`toApiError(...).message`) e "Tentar novamente" (`refetch`). Sem rodapé. `FORBIDDEN_ROLE` com a tela aberta cai aqui |
| Vazio, aba Compras, sem filtro | `BaseEmptyState` ícone `ShoppingCart`, título "Nenhuma compra feita ainda", texto "Monte a primeira compra com os insumos e os fornecedores de cada um.", botão "Nova compra" |
| Vazio, aba Rascunhos, sem filtro | `BaseEmptyState` ícone `FileText`, título "Nenhum rascunho salvo", texto "Os rascunhos ficam aqui até virarem compra ou serem descartados.", botão "Nova compra" |
| Busca ou situação sem resultado | `BaseEmptyState` título "Nenhuma compra encontrada", texto "Ajuste a busca ou o filtro de situação.", botão secundário "Limpar filtros" |
| Sem permissão (cozinheiro) | Sem tela própria: o guarda manda para `forbidden` (§5) |
| Página além do fim | Volta à última página existente (como `SuppliersView`) |

### 9.5. `PurchasesView.vue`

`<section aria-labelledby="purchases-page-title">`. Cabeçalho: `h1` "Compras", subtítulo "Monte compras, acompanhe as entregas de cada fornecedor e receba no estoque.", botão primário "Nova compra" (`Plus`, `w-full sm:w-auto`) para `PURCHASE_NEW_ROUTE_NAME`. Cartão com `h2 sr-only` ("Lista de compras" ou "Lista de rascunhos"), `PurchaseFilters`, `PurchasesTable` e `BaseTableFooter` (`page-size` 20, `noun` `purchasesNoun` ou `draftsNoun` pela aba; só com dados e sem erro). A view lê os filtros, monta a consulta e navega; nenhuma regra de negócio.

---

## 10. Ações e erros

| Situação | Código | Tela |
|----------|--------|------|
| Lista vazia | — | §9.4 |
| Cozinheiro | `FORBIDDEN_ROLE` (403) | Guarda de rota; vindo da API com a tela aberta, a mensagem do servidor no estado de erro |
| Rede ou 5xx | `NETWORK_ERROR`, `INTERNAL_ERROR` | Estado de erro com "Tentar novamente" |
| Resposta fora do contrato | `INVALID_RESPONSE` | Estado de erro com a mensagem do `ApiError` |

Decisão sempre pelo `code` (`api-contract.md` §5.4). Nenhuma escrita nesta spec.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `/compras` é a lista; sem nível "Pedidos" no caminho | Decisão 22: Pedido é o grupo do fornecedor dentro da compra, não uma lista. O frame usa o nome antigo (REVISOES-ONDA-2 §1) |
| D2 | Rota-mãe nomeada `compras` com `redirect` e `roles: ['admin', 'stockist']`; a lista é `compras-lista` | Precedente da Contagem; o menu precisa do pai nomeado com `meta.nav`; decisão 3 tira o cozinheiro do menu e da URL |
| D3 | Abas "Compras · Rascunhos" (`BaseSegmentedControl`) e select de situação só na aba Compras | Desenho aprovado (proposta §3.1, recomendação A); a API separa rascunho por `status=draft` (Q-04, Purchasing 02 D8); precedente: `StockCountView` |
| D4 | "Recebendo" não é filtro; o filtro "Feitas" mostra Feita e Recebendo | A API não filtra por `receiving`; "Recebendo" é só exibição de um Feito (decisão 12) |
| D5 | Filtros na URL (`aba`, `situacao`, `busca`, `pagina`) | Padrão das listas (Purchasing 01 D4) |
| D6 | Sem menu ⋮ na linha | A única ação da lista é abrir; descartar, concluir e cancelar moram na compra (06, 09) |
| D7 | Tons do selo: Rascunho e Feita neutros, Recebendo `info` (azul do frame 02), Concluída `success`, Cancelada `danger` | Mesmos tons das execuções da Contagem (`EXECUTION_STATUS_BADGES`) e o azul do "Recebendo" no frame |
| D8 | `purchaseService` separado do `supplierService` | APIs diferentes (`/purchasing` × `/inventory`); a feature é a mesma |
| D9 | Nomes de rota `compras-nova` e `compras-compra` já nascem aqui; as rotas entram nas 06 e 08 | Mesmo arranjo da Onda 1 (Purchasing 01 de frontend): entre as specs a branch não é integrada; o PR sai no fim da série |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `docs/purchasing/README.md` (o placeholder deixa de existir).
- `docs/nav/SUMMARY.md`: `/compras` deixa de ser placeholder; o cozinheiro não vê "Compras".
- `specs/purchasing/README.md`: situação desta spec.
- `frontend/src/features/purchasing/README.md`: propósito (Onda 2) e tabela do primeiro nível.
- `.agent/CODEMAP.md` e `AGENT.md` §1, se citarem `/compras` como placeholder.

---

## 13. Critérios de aceite

- [x] `/compras` mostra a lista (h1 "Compras") a admin e estoquista; o placeholder sumiu.
- [x] O cozinheiro não vê "Compras" no menu e cai em `forbidden` em `/compras`.
- [x] Aba Compras: Feitas (inclusive Recebendo), Concluídas e Canceladas, com nome, código, fornecedores (até 3 e "+N"), insumos, total, data do fato e selo; o select de situação filtra.
- [x] Aba Rascunhos: só rascunhos, com "Atualizado em", sem selo nem select.
- [x] Busca por nome ou código muda a URL e a lista; recarregar mantém aba, situação, busca e página.
- [x] Estados do §9.4 (carregando, erro com "Tentar novamente", os dois vazios, sem resultado com "Limpar filtros").
- [x] Em 390 px a lista vira cartões, sem rolagem horizontal.
- [x] README da feature atualizado; `python3 .agent/tools/check_harness.py` sem achados.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [x] Verificação no navegador em 1280, 768 e 390 px com a API simulada (skill `verify`); pilha real **não verificada** até a Purchasing 02 (backend) existir.

## 14. Casos de teste

**`schemas/purchase-filters.schema.test.ts`**
1. Query vazia → aba Compras, situação `all`, busca `''`, página 1.
2. `aba=rascunhos` → `drafts`; outro valor → `purchases`. `situacao=concluidas` → `completed`; valor desconhecido → `all`.
3. `pagina=0` e `pagina=x` → 1; busca acima de 120 caracteres é cortada; parâmetro repetido vale o primeiro.
4. `toPurchaseQuery` omite o vazio (aba Compras, `all`, página 1, busca em branco).
5. `toPurchaseParams`: aba Rascunhos → `status=draft` (mesmo com `situacao` na URL); aba Compras com `all` → sem `status`; com Feitas → `status=placed`; `search` só preenchida.

**`service.test.ts`**
6. `listPurchases` chama `/purchasing/purchases` com `page` e `page_size=20`, sem `status` nem `search` quando vazios.
7. Rascunhos com busca "42" → `status=draft` e `search=42`.
8. Resposta com `supplier_names: []`, `placed_at: null` é aceita; código fora do padrão `CP-` ou campo faltando → erro de validação.

**`utils.test.ts`**
9. `purchaseStatusKey`: `placed` com `receiving` → `receiving`; sem → `placed`.
10. `purchaseDateText`: Feita, Concluída e Cancelada com a data do fato de cada uma.
11. `supplierNamesText`: 0 → "Sem fornecedor"; 2 nomes e 2 → os dois; 3 nomes e 5 → "A, B, C +2".
12. `formatDateTime` e `purchasesNoun`/`draftsNoun` no singular e no plural.

**`components/PurchasesTable.test.ts`**
13. Aba Compras: nome como link para `compras-compra` com o `purchaseId`, código, fornecedores, insumos, total em R$, data e selo.
14. Selos: "Feita", "Recebendo", "Concluída", "Cancelada" com os tons da D7.
15. Aba Rascunhos: coluna "Atualizado em", sem situação.
16. Carregando mostra o esqueleto; erro mostra a mensagem e "Tentar novamente" emite `retry`.
17. Vazio da aba Compras ("Nenhuma compra feita ainda") e da aba Rascunhos ("Nenhum rascunho salvo"): o botão emite `create`.
18. Com filtro e sem resultado: "Nenhuma compra encontrada" e "Limpar filtros" emite `clear-filters`.
19. `phone` renderiza cartões com os mesmos dados.

**`views/PurchasesView.test.ts`**
20. Título, subtítulo e "Nova compra" levando a `compras-nova`.
21. Trocar para "Rascunhos" grava `?aba=rascunhos`, volta à página 1, some o select e a consulta vai com `status=draft`.
22. Digitar na busca (relógio simulado) grava `?busca=` e refaz a consulta; "Limpar busca" remove.
23. Escolher "Concluídas" grava `?situacao=concluidas` e volta à página 1.
24. Página além do fim volta à última existente.
25. Erro `FORBIDDEN_ROLE` da API mostra a mensagem do servidor.

**`router.test.ts` e `features/inventory/route.test.ts` (alterar)**
26. Menu do cozinheiro sem "Compras"; admin e estoquista com "Compras"; `/compras` como cozinheiro → `forbidden`; como admin, h1 "Compras", item ativo "Compras", breadcrumb "Início › Compras", título da aba "Compras · RistoApp".
27. `/compras` resolve para `compras-lista`, sem redirecionar para outro caminho.
