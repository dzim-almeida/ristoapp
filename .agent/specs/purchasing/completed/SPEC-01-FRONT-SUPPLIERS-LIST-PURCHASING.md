# Purchasing 01 — Base de Fornecedores e Lista (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 52](../../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (`GET /suppliers`, Revisão 1); Inventory 05 e 48 (rota-mãe `estoque`, padrão do botão "Grupos"); Spec 12 (guarda por papel); UI-01 a UI-17 (`Base*`) |
| Bloqueia     | [Purchasing 02](./SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md), [Purchasing 03](./SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) e [Purchasing 04](./SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) (usam a rota, o service e as constantes que esta spec cria) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 7 e 8; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-05; [revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §5 (Q3); Figma Fornecedores 01 · Lista (`2083:1190`) ([links](../../../docs/purchasing/figma/LINKS.md)); [aprendizado do design](../../../docs/purchasing/learn/2026-12-18-suppliers-design-stops-at-main-screens.md) |

> **Série de frontend de Fornecedores (Onda 1):** Purchasing 01 (esta), 02 (cadastrar), 03 (editar: dados, situação e vendedores) e 04 (insumos e preços no editar). Uma branch para a série, um commit por spec, um PR só no fim (`AGENT.md` §7). Entre a 01 e a 03 a branch não é integrada: os links "Cadastrar fornecedor" e "Editar fornecedor" desta spec só abrem tela quando a 02 e a 03 entram.

> **Revisão 1 (2026-12-18) — Fornecedores no menu Estoque (decisão do usuário):** por ora os fornecedores são cadastrados **no módulo Estoque**: rotas `/estoque/fornecedores`, breadcrumb "Início › Estoque › Fornecedores" e um botão "Fornecedores" na Visão Geral de Estoque. `/compras` **continua o placeholder** "em desenvolvimento" (nada muda nele). Na Onda 3, quando existir a Visão Geral de Compras, o botão e as rotas passam para o módulo Compras (V-03 já prevê o atalho). O código segue na feature `purchasing`; muda só onde as rotas se penduram. Esta revisão altera o §1 a §5, o §9.6 (novo), as decisões D1 e D2, os critérios e os casos 17 e 23 a 27.

> **Revisão 2 (2026-12-18) — implementação:** (1) a verificação no navegador usou a API simulada (`page.route`), por isso a pilha real fica "não verificada"; (2) arquivos de apoio fora da lista: `features/inventory/README.md` (linha do `route.ts`) e `docs/nav/SUMMARY.md`; (3) `route.ts` do `purchasing` importa `SUPPLIERS_ROUTE_NAME` de `shared/layout/MainLayout/navigation.ts`, como a §5 prevê; (4) o selo de situação leva o ponto (`dot`) do frame e as células de linha inativa herdam a cor esmaecida do `rowMuted`.
>
> **Fidelidade — Lista de fornecedores** (Figma `2083:1190`, 1280 / 768 / 390 px): cabeçalho, busca, select, colunas, nome com "N vendedores", vendedor principal com telefone, insumos à direita, selo com ponto e linha inativa esmaecida batem com o frame. Diferenças aceitas: rodapé do `BaseTableFooter` (D7) e sem paginação visível com uma página só; breadcrumb "Estoque" no lugar de "Compras" (Revisão 1); menu lateral é o do sistema. 768 px mantém a tabela; 390 px vira cartões, sem rolagem horizontal; o placeholder da busca é cortado em 390 px (texto da spec).
>
> **Revisão 3 (2026-12-19) — Fornecedores passa para Compras ([Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md), D1 desta spec cumprida):** as rotas são filhas de `compras` (`/compras/fornecedores…`, nomes `compras-fornecedores`, `compras-fornecedor-novo` e `compras-fornecedor`), o breadcrumb diz "Início › Compras › Fornecedores", os endereços `/estoque/fornecedores…` redirecionam com a `query` e o botão "Fornecedores" saiu da Visão Geral de Estoque (ele volta no cabeçalho de Compras, Purchasing 18). `SUPPLIERS_ROUTE_NAME` voltou para `features/purchasing/route.ts`.

---

## 1. Objetivo

A primeira tela real do módulo: a **lista de fornecedores** em `/estoque/fornecedores` (F-05), aberta por um botão "Fornecedores" da Visão Geral de Estoque (Revisão 1). O placeholder `/compras` não muda. Esta spec também cria a **base da feature `purchasing`** que as três specs seguintes usam: rotas, constantes, tipos, schemas zod, `service.ts` e as chaves de consulta.

## 2. Escopo

**Dentro do escopo**
- Rota `fornecedores` **filha de `estoque`** (lista), e os nomes de rota de `novo` e `:supplierId` (as rotas em si entram nas 02 e 03).
- Botão "Fornecedores" na Visão Geral de Estoque, ao lado de "Grupos", só para admin e estoquista.
- Acesso só para admin e estoquista; o cozinheiro não vê o botão e cai em `forbidden` pela URL (acordo, decisão 3).
- Lista paginada com busca por fornecedor ou vendedor, filtro de situação, vendedor principal, nº de vendedores e nº de insumos; o menu ⋮ da linha com **só** "Editar fornecedor" (Q3, recomendação A); a linha também abre o Editar pelo nome.
- Estados sem frame: carregando, erro com "Tentar novamente", lista vazia, busca sem resultado, erro de permissão da API; celular em cartões.
- `service.ts` com `listSuppliers`, schemas zod das respostas `SupplierListOut` e `SupplierOut`, `VendorOut`.
- README da feature e docs do módulo.

**Fora do escopo**
- Cadastrar (Purchasing 02); editar, situação, vendedores (03); insumos e preços (04).
- Inativar ou reativar pelo menu ⋮: a Q3 do design ficou na recomendação A, a situação só muda no Editar.
- Os três cards de totais e a tabela "Compras por Fornecedor" do frame antigo: removidos pelo design ([LINKS](../../../docs/purchasing/figma/LINKS.md), Rodada 0).
- Fornecedor no detalhe do insumo e na Nova movimentação (sem frame; spec própria depois).
- Qualquer mudança no backend: as rotas são as da Inventory 52 e 53.
- Visão Geral, pedido e recorrência do módulo Compras (Ondas 2 e 3). O placeholder `/compras` fica como está; mover Fornecedores para o menu Compras é da Onda 3 (D1).
- Item próprio "Fornecedores" no menu lateral: só o botão da Visão Geral (D2).

---

## 3. Inventário do Figma

Arquivo `uQ1EIUdvEy6pG1Uu570cXb`, seção "Fornecedores — Rodada 1" (`2092:1190`). Frame lido pelo Figma MCP em 2026-12-18 (só leitura), 1280 px de largura.

| Frame | `node-id` | O que mostra |
|-------|-----------|--------------|
| Fornecedores 01 · Lista de fornecedores | `2083:1190` | Breadcrumb "Início › Compras › Fornecedores" (nesta spec: "Início › Estoque › Fornecedores"); título, subtítulo e botão; barra com busca e select; tabela com 7 linhas; rodapé com paginação |

Conteúdo do frame (os textos são os da spec):

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Título e subtítulo | "Fornecedores" · "Cadastre fornecedores e vendedores e mantenha o preço dos insumos que cada um vende." | Igual |
| Botão do cabeçalho | "Cadastrar fornecedor", primário, ícone `+` | Igual (`Plus`); leva à rota `estoque-fornecedor-novo` |
| Busca | Placeholder "Buscar por fornecedor ou vendedor" | Igual; `aria-label` "Buscar fornecedor" |
| Filtro | Select "Todas as situações" (opções Ativos e Inativos, [LINKS](../../../docs/purchasing/figma/LINKS.md) ajuste 2) | Igual; rótulo acessível "Filtrar por situação" |
| Colunas | FORNECEDOR · VENDEDOR PRINCIPAL · INSUMOS (à direita) · SITUAÇÃO · menu ⋮ | Igual; a coluna do menu tem o rótulo só para leitores de tela (padrão das tabelas) |
| Fornecedor | Nome em negrito e, embaixo, "2 vendedores", "1 vendedor" ou "Sem vendedores" | Igual |
| Vendedor principal | Nome e telefone `(11) 98765-4321`; sem vendedor: "Sem vendedor" em cinza | Igual; telefone com `formatPhone` |
| Insumos | Número em negrito à direita; `0` em cinza | Igual (`item_count`, com `tabular-nums`) |
| Situação | Selo verde "Ativo"; cinza "Inativo"; a linha inativa esmaecida | Igual (`BaseBadge`; `rowMuted`) |
| Rodapé | "Mostrando 1–7 de 7 fornecedores" e paginação | **Diverge:** `BaseTableFooter` ("Exibindo 1 a 7 de 7 fornecedores"), o padrão de todas as listas (UI-04) |

**Sobras e diferenças do desenho** (a spec e a UI-01 vencem, `AGENT.md` §3):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Texto do rodapé | "Mostrando 1–7 de 7" | O de `BaseTableFooter` (acima) |
| Menu ⋮ da linha | Só o botão, sem itens | "Editar fornecedor" (Q3, recomendação A) |
| Exemplos de nome e telefone do frame | Dados de exemplo | Só no teste, fictícios |
| Breadcrumb | "Início › Compras › Fornecedores" | "Início › Estoque › Fornecedores" (Revisão 1, decisão do usuário) |
| Botão "Fornecedores" na Visão Geral de Estoque | Não desenhado | Secundário, ícone `Truck`, como o "Grupos" (§9.6, a aprovar) |
| Cartões no celular | Não desenhado | §9.2 |

**Sem frame (desenho mínimo desta spec, a aprovar):** §9.3.

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── README.md                                  # ALTERAR — tabela do primeiro nível (AGENT.md §5)
├── route.ts                                   # ALTERAR — `supplierRoutes`, nomes de rota (§5); o placeholder `compras` não muda
├── constants.ts                               # CRIAR — limites, chaves de consulta, textos (§8.1)
├── types.ts                                   # CRIAR — tipos derivados dos schemas (§7.3)
├── utils.ts                                   # CRIAR — substantivos, contagem de vendedores, datas (§8.3)
├── service.ts                                 # CRIAR — supplierService.listSuppliers (§8.2)
├── service.test.ts                            # CRIAR
├── schemas/
│   ├── supplier.schema.ts                     # CRIAR — respostas (§7.1)
│   ├── supplier-filters.schema.ts             # CRIAR — busca, situação e página na URL (§7.2)
│   └── supplier-filters.schema.test.ts        # CRIAR
├── composables/
│   ├── useSupplierFilters.ts                  # CRIAR — filtros na URL
│   └── useSuppliers.ts                        # CRIAR — página da lista
├── components/
│   ├── SupplierFilters.vue                    # CRIAR — busca e select (§9.1)
│   ├── SuppliersTable.vue                     # CRIAR — tabela e cartões (§9.2)
│   ├── SuppliersTable.test.ts                 # CRIAR
│   └── SupplierActionsMenu.vue                # CRIAR — menu ⋮ (§9.4)
└── views/
    ├── SuppliersView.vue                      # CRIAR — a página (§9.5)
    └── SuppliersView.test.ts                  # CRIAR
```

(`views/PurchasingView.vue`, o placeholder de `/compras`, **fica**.)

Fora de `features/purchasing/` (código de produção de outros módulos, **incluído nesta spec pela Revisão 1**; a aprovação desta spec cobre a alteração):

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/layout/MainLayout/navigation.ts` | alterar | `SUPPLIERS_ROUTE_NAME = 'estoque-fornecedores'`, ao lado de `LOGOUT_ROUTE_NAME`: o nome mora aqui porque `shared/` não importa de `features/` e o `inventory` não importa o `purchasing` (regra de dependência §3.3) |
| `frontend/src/features/inventory/route.ts` | alterar | `createInventoryRoutes(extraChildren: RouteRecordRaw[] = [])`: as rotas de hoje mais os filhos extras de `estoque`, como `createSettingsRoutes` (Team 04). `inventoryRoutes` continua exportado como `createInventoryRoutes()`, então nada que o usa muda |
| `frontend/src/router.ts` | alterar | `...createInventoryRoutes(supplierRoutes)` no lugar de `...inventoryRoutes` (composição; `supplierRoutes` vem do `purchasing`) |
| `frontend/src/features/inventory/views/InventoryView.vue` | alterar | Botão "Fornecedores" (§9.6) |
| `frontend/src/features/inventory/views/InventoryView.test.ts` | alterar | Casos 26 e 27 |
| `frontend/src/features/inventory/route.test.ts` | alterar | Caso 23 |
| `frontend/src/router.test.ts` | alterar | Caso 24 |
| `frontend/src/features/inventory/README.md` | alterar, se citar a Visão Geral | Uma linha sobre o botão e as rotas penduradas por `router.ts` |

Conferido no código (2026-12-18): `features/purchasing/` tem só `README.md`, `route.ts` e `views/PurchasingView.vue`; nenhuma outra feature o importa; `router.test.ts` não cita `compras`; os testes do `MainLayout` usam uma rota `compras` própria (`MainLayout.test.ts:30`), não a da feature. `createSettingsRoutes([...teamRoutes, ...operationalSettingsRoutes])` (`router.ts`) é o precedente de uma feature recebendo filhos de outras; `inventory` importa só `features/auth` hoje; o botão "Grupos" da `InventoryView` usa `RouterLink custom` + `BaseButton` e o `canEdit` (admin e estoquista) já existe na view.

---

## 5. Rota e navegação

```ts
// features/purchasing/route.ts
export const SUPPLIER_NEW_ROUTE_NAME = 'estoque-fornecedor-novo' // the route is added by Purchasing 02
export const SUPPLIER_EDIT_ROUTE_NAME = 'estoque-fornecedor' // the route is added by Purchasing 03
// SUPPLIERS_ROUTE_NAME ('estoque-fornecedores') lives in shared/layout/MainLayout/navigation.ts

/** Children of 'estoque' (router.ts hands them to createInventoryRoutes). Until Wave 3 they live under Estoque. */
export const supplierRoutes: RouteRecordRaw[] = [
  {
    // Unnamed parent: the breadcrumb links its path ("Início › Estoque › Fornecedores › Cadastrar fornecedor").
    // Narrower than 'estoque' (which the cook also sees): admin and stockist only (decision 3)
    path: 'fornecedores',
    meta: { title: 'Fornecedores', roles: ['admin', 'stockist'] },
    children: [{ path: '', name: SUPPLIERS_ROUTE_NAME, component: () => import('./views/SuppliersView.vue') }],
  },
]

// purchasingRoutes (the 'compras' placeholder) stays as it is
```

- A 02 acrescenta `novo` **antes** de `:supplierId`; a 03 acrescenta `:supplierId` (aprendizado `_shared/2026-12-12-breadcrumb-needs-nested-routes.md`: o breadcrumb lê `route.matched`, daí o pai sem nome).
- O item "Estoque" do menu fica ativo em toda página abaixo dele. A rota-filha declara `roles: ['admin', 'stockist']`: o guarda exige que **toda** rota casada aceite o papel (`hasRequiredRoles`, `features/auth/route.ts`), então o cozinheiro, que entra em `estoque`, cai em `forbidden` em `/estoque/fornecedores`.
- O item "Compras" e o placeholder `/compras` não mudam.
- Título da aba: "Fornecedores · RistoApp".
- Cada página tem um `<h1>`: o da lista é "Fornecedores".

---

## 6. Contrato consumido

Prefixo `/api/v1/inventory`; o `baseURL` do cliente já tem `/api/v1`.

| Chamada | Query | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `GET /inventory/suppliers` | `page`, `page_size`, `search?`, `status?` (`active` \| `inactive`) | `PaginatedResponse[SupplierListOut]` | `FORBIDDEN_ROLE` (403), rede, 5xx |

- Ordem fixa pelo backend (nome normalizado, depois id); a tela não ordena.
- `search` vai só quando preenchido, no máximo 120 caracteres, nunca telefone (`api-contract.md` §1.5 e §4.5). `status` vai só com Ativos ou Inativos.
- `page_size` da lista: `SUPPLIERS_PAGE_SIZE = 20`.
- Cabeçalho `Cache-Control: no-store` já vem do backend (`NO_STORE_PREFIXES`); nada a fazer.

---

## 7. Schemas

### 7.1. `schemas/supplier.schema.ts` — respostas (espelham a Inventory 52 §5)

```ts
import { z } from 'zod'

export const SUPPLIER_NAME_MAX = 120 // mirror of the API
export const SUPPLIER_DESCRIPTION_MAX = 500
export const VENDOR_NAME_MAX = 150
export const VENDORS_PER_SUPPLIER_MAX = 10

export const vendorSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  phone: z.string(), // digits only; the screen formats it
  is_primary: z.boolean(),
})

export const supplierListEntrySchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  primary_vendor: vendorSchema.nullable(),
  vendor_count: z.number().int().nonnegative(),
  item_count: z.number().int().nonnegative(),
  updated_at: z.iso.datetime({ offset: true }),
})

export const supplierSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  description: z.string().nullable(),
  is_active: z.boolean(),
  vendors: z.array(vendorSchema), // primary first, then by name
  item_count: z.number().int().nonnegative(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})
```

`supplierSchema` entra aqui porque as 02 e 03 o usam e a Inventory 52 o define junto da lista. As constantes de limite ficam neste arquivo (como `GROUP_NAME_MAX` em `group.schema.ts`).

### 7.2. `schemas/supplier-filters.schema.ts` — filtros na URL

Mesmo desenho de `group-filters.schema.ts` (Inventory 48 §6.3):

```ts
export const supplierQuerySchema = z.object({
  busca: z.string().trim().max(SUPPLIER_NAME_MAX).catch(...).default(''),
  situacao: z.enum(['ativos', 'inativos']).optional().catch(undefined), // anything else = all
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})
export function readSupplierQuery(query: Record<string, unknown>): SupplierFilters // route.query → filters
export function toSupplierQuery(filters: SupplierFilters): Record<string, string> // without the empty ones
```

`SupplierFilters = { search: string; status: 'all' | 'active' | 'inactive'; page: number }`. De um parâmetro repetido vale o primeiro.

### 7.3. `types.ts`

`Vendor`, `SupplierListEntry`, `Supplier`, `SupplierFilters`, `SupplierStatusFilter = 'all' | 'active' | 'inactive'` e `Paginated<T>` (`{ data: T[]; meta: { page; page_size; total_items; total_pages } }`), todos `z.infer` ou interfaces simples.

---

## 8. Dados

### 8.1. `constants.ts`

```ts
export const SUPPLIERS_PAGE_SIZE = 20
export const SEARCH_DEBOUNCE_MS = 300

export const purchasingKeys = {
  all: ['purchasing'] as const,
  suppliers: (filters: SupplierFilters) => ['purchasing', 'suppliers', filters] as const,
  supplier: (supplierId: string) => ['purchasing', 'supplier', supplierId] as const,
  supplierItems: (supplierId: string, page: number) => ['purchasing', 'supplier', supplierId, 'items', page] as const,
  itemOptions: (supplierId: string, search: string) => ['purchasing', 'supplier', supplierId, 'item-options', search] as const,
}
```

As chaves das 02 a 04 já nascem aqui: toda escrita invalida `purchasingKeys.all`. Os textos de aviso entram na spec que os usa.

### 8.2. `service.ts`

```ts
export const supplierService = {
  async listSuppliers(filters: SupplierFilters): Promise<Paginated<SupplierListEntry>> {
    const { data } = await http.get<unknown>('/inventory/suppliers', { params: toSupplierParams(filters) })
    const parsed = supplierListEnvelope.parse(data) // paginatedEnvelope(supplierListEntrySchema)
    return { data: parsed.data, meta: parsed.meta }
  },
}
```

`toSupplierParams` envia `page`, `page_size`, e só `search` e `status` quando preenchidos (`status: 'active' | 'inactive'`). O service não trata erro nem navega (regra §2). As 02 a 04 acrescentam funções ao mesmo objeto.

### 8.3. `utils.ts`

```ts
suppliersNoun(count): 'fornecedor' | 'fornecedores'
vendorCountText(count): 'Sem vendedores' | '1 vendedor' | 'N vendedores'
formatDate(iso): string   // "15/12/2026", pt-BR, fuso do navegador (a mesma função do inventory, copiada: uma feature não importa outra)
```

O telefone usa `formatPhone` de `@/shared/utils/phone`.

### 8.4. Composables

- `useSupplierFilters()`: como `useGroupFilters`. `filters` calculado de `route.query`; `searchText` com `refDebounced` (300 ms); `hasActiveFilters` (busca ou situação diferente de `all`); `applySearch`, `setStatus(status)` (volta à página 1), `setPage`, `clear()` (zera busca e situação). A URL muda com `router.replace`. Voltar e avançar do navegador atualizam o campo.
- `useSuppliers(filters)`: `useQuery` com `purchasingKeys.suppliers(filters)`, `placeholderData: keepPreviousData`.

---

## 9. Componentes

### 9.1. `SupplierFilters.vue`

`BaseFilterBar` com `BaseInput type="search"` (`Search`, `maxlength` 120, placeholder "Buscar por fornecedor ou vendedor", `aria-label` "Buscar fornecedor", `clearable`, `clear-label` "Limpar busca", Enter e limpar aplicam) e `BaseSelect` (`label` "Filtrar por situação", `class="md:w-52"`, `highlighted` quando diferente de "Todas as situações"). Opções: `all` "Todas as situações", `active` "Ativos", `inactive` "Inativos". Emite `applySearch` e `update:status`.

### 9.2. `SuppliersTable.vue`

Props: `suppliers`, `loading`, `busy`, `error`, `hasFilters`, `phone` (cartões). Emite `clear-filters`, `retry`, `create`. Colunas e células como no inventário do §3 (`BaseTable`, `row-muted` = `!is_active`, `caption` "Fornecedores"). O nome é um `RouterLink` para `SUPPLIER_EDIT_ROUTE_NAME` (`params: { supplierId }`), com `truncate` e `title`. A tabela mora dentro do cartão da tela (a borda e o raio da tabela somem, como `GroupsTable`).

**Celular** (`phone`, `useMediaQuery('(max-width: 639px)')`, `BaseTable :stacked="phone"` com o slot `card`): cada cartão mostra, em coluna: nome (link) com o selo de situação ao lado; "N vendedores"; o vendedor principal (nome e telefone) ou "Sem vendedor"; "N insumos"; o menu ⋮ no canto. Sem rolagem horizontal em 390 px.

### 9.3. Estados sem frame (desenho mínimo)

| Estado | Mostra |
|--------|--------|
| Carregando (primeira carga) | `BaseTable loading`: linhas esqueleto; a barra de filtros já aparece |
| Trocando de página ou filtro | Linhas atuais esmaecidas e `aria-busy` (`placeholderData`) |
| Erro | No lugar das linhas: `BaseAlert` `danger` com a mensagem do servidor (`toApiError(...).message`) e o botão "Tentar novamente" (`refetch`). Sem rodapé. O `FORBIDDEN_ROLE` (papel mudou com a tela aberta) cai aqui, com a mensagem da API |
| Lista vazia (empresa sem fornecedor, sem filtro) | `BaseEmptyState` com ícone `Truck`, título "Nenhum fornecedor cadastrado", texto "Cadastre o primeiro fornecedor para vincular insumos e preços.", botão "Cadastrar fornecedor" |
| Busca ou filtro sem resultado | `BaseEmptyState` título "Nenhum fornecedor encontrado", texto "Ajuste a busca ou o filtro de situação.", botão secundário "Limpar filtros" |
| Sem permissão (cozinheiro) | Não existe tela própria: o guarda manda para `forbidden` (§5) |
| Página além do fim (ex.: filtro mudou o total) | A tela volta à última página existente (como `GroupsView`) |

### 9.4. `SupplierActionsMenu.vue`

`BaseDropdownMenu` (`align="end"`, `width="md"`), gatilho `BaseIconButton` (`EllipsisVertical`, rótulo "Ações para {nome}"). Um item: "Editar fornecedor" (`Pencil`), que emite `edit(supplier)`; a view navega. O menu pede, a view decide (padrão de `GroupActionsMenu`).

### 9.5. `SuppliersView.vue`

`<section aria-labelledby="suppliers-page-title">`. Cabeçalho: `h1` "Fornecedores", subtítulo, botão "Cadastrar fornecedor" (`Plus`, `w-full sm:w-auto`). Cartão com `h2 sr-only` "Lista de fornecedores", `SupplierFilters`, `SuppliersTable` e `BaseTableFooter` (`page-size` 20, `noun` `suppliersNoun`; só com dados e sem erro). A view lê os filtros, monta a consulta e navega; nenhuma regra de negócio.

### 9.6. Botão "Fornecedores" na Visão Geral de Estoque (sem frame, a aprovar)

Em `InventoryView.vue`, na `data-part="header-actions"`, **depois** de "Grupos" e antes de "Importar insumos": `RouterLink custom` com `BaseButton` secundário, `leading-icon` `Truck`, texto "Fornecedores", `class="w-full sm:w-auto"`, levando a `{ name: SUPPLIERS_ROUTE_NAME }` (de `shared/layout/MainLayout/navigation.ts`). `v-if="canEdit"` (admin e estoquista): o cozinheiro não vê o botão (o modo de consulta do cozinheiro não muda). Sem contador nem selo.

---

## 10. Ações e erros

| Situação | Código | Tela |
|----------|--------|------|
| Lista carregada, vazia | — | Estado "lista vazia" ou "sem resultado" (§9.3) |
| Cozinheiro | `FORBIDDEN_ROLE` (403) | Guarda de rota; se vier da API com a tela aberta, a mensagem do servidor no estado de erro |
| Falha de rede ou 5xx | `NETWORK_ERROR`, `INTERNAL_ERROR` | Estado de erro com "Tentar novamente" |
| Resposta fora do contrato | `INVALID_RESPONSE` | Estado de erro com a mensagem do `ApiError` |

A decisão é sempre pelo `code` (`api-contract.md` §5.4). Nenhuma escrita nesta spec.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Fornecedores vive no módulo **Estoque** até a Onda 3; `/compras` segue como placeholder | Decisão do usuário (Revisão 1): Compras só ganha telas com o pedido. Na Onda 3 as rotas e o botão passam para Compras (V-03 já prevê o atalho); como o código mora em `purchasing`, muda só o ponto onde `router.ts` pendura as rotas, o nome e o caminho |
| D2 | Acesso acionado por um botão da Visão Geral de Estoque, sem item novo no menu lateral; só admin e estoquista (`roles` na rota-filha e `v-if="canEdit"` no botão) | Mesmo padrão do "Grupos" (Inventory 48); acordo, decisão 3. O guarda manda o cozinheiro a `forbidden` pela URL |
| D3 | Menu ⋮ só com "Editar fornecedor"; a linha também abre o Editar pelo nome | Q3 do design, recomendação A (aprovada): inativar fica no Editar, com a confirmação, e o `PATCH /status` saiu da Inventory 52 |
| D4 | Filtros na URL (`busca`, `situacao`, `pagina`) | Mesmo padrão das listas de grupos e insumos: recarregar e o botão voltar mantêm a lista |
| D5 | `page_size` 20 (padrão do `PaginationParams`) | O frame mostra 7 linhas de exemplo; sem pedido de outro tamanho |
| D6 | `supplierSchema`, `vendorSchema` e as constantes de limite nascem aqui | A 02 e a 03 os usam; um lugar só |
| D7 | Rodapé com `BaseTableFooter`, não com o texto do frame | Padrão de todas as listas (UI-04); a spec vence o desenho |
| D8 | Cartões no celular com `useMediaQuery('(max-width: 639px)')` da VueUse | O `useScreen` é do `stock-count` e uma feature não importa outra |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/SUMMARY.md` (novo, com a primeira entrega do frontend) e `CHANGELOG.md`; `docs/purchasing/README.md` (o placeholder deixa de existir).
- `docs/nav/SUMMARY.md` e `docs/inventory/SUMMARY.md` e `CHANGELOG.md`: botão "Fornecedores" na Visão Geral de Estoque; `/compras` segue em desenvolvimento.
- `docs/purchasing/ACORDO.md` §3 e §5 e `figma/LINKS.md`: Fornecedores no menu Estoque até a Onda 3 (nota **(corrigido)**).
- `.agent/AGENT.md` §1 e `CODEMAP.md`: linha do `purchasing` cita o frontend de Fornecedores.
- `specs/purchasing/README.md`: situação das specs.
- `frontend/src/features/purchasing/README.md`: tabela do primeiro nível.

---

## 13. Critérios de aceite

- [x] A Visão Geral de Estoque tem o botão "Fornecedores" (admin e estoquista), que abre `/estoque/fornecedores`; o item "Estoque" fica ativo em toda página abaixo.
- [x] O cozinheiro não vê o botão; `/estoque/fornecedores` pela URL cai na tela "sem permissão" (`forbidden`).
- [x] `/compras` continua mostrando "em desenvolvimento", sem alteração.
- [x] A lista traz fornecedor, "N vendedores", vendedor principal com telefone formatado, insumos e situação, como o frame 01.
- [x] Busca por fornecedor ou vendedor e filtro de situação mudam a URL e a lista; recarregar mantém.
- [x] Os estados do §9.3 aparecem (carregando, erro com "Tentar novamente", vazio, sem resultado com "Limpar filtros").
- [x] Em 390 px a lista vira cartões, sem rolagem horizontal.
- [x] Nenhum telefone vai na query string.
- [x] README da feature (e o do `inventory`, se citar a Visão Geral) atualizado; `python3 .agent/tools/check_harness.py` sem achados.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [x] Verificação visual no navegador contra o frame `2083:1190` em 1280, 768 e 390 px (skill `verify`, com a API simulada se o backend da Inventory 52 ainda não existir; registrar "não verificado" para a pilha real).

## 14. Casos de teste

**`schemas/supplier-filters.schema.test.ts`**
1. Query vazia → busca `''`, situação `all`, página 1.
2. `situacao=ativos` → `active`; `inativos` → `inactive`; valor desconhecido → `all`.
3. `pagina=0`, `pagina=x` → 1; `pagina=3` → 3.
4. Busca acima de 120 caracteres é cortada; parâmetro repetido vale o primeiro.
5. `toSupplierQuery` omite o vazio (`all`, página 1, busca em branco).

**`service.test.ts`**
6. `listSuppliers` chama `/inventory/suppliers` com `page` e `page_size`, sem `search` nem `status` quando vazios.
7. Com busca e situação, envia `search` e `status=inactive`.
8. Resposta com `primary_vendor: null` e `vendor_count: 0` é aceita.
9. Resposta fora do contrato (campo faltando) lança erro de validação.

**`components/SuppliersTable.test.ts`**
10. Mostra nome, "2 vendedores", principal com `(11) 98765-4321` e o selo "Ativo".
11. "1 vendedor" no singular; "Sem vendedores" e "Sem vendedor" sem vendedor.
12. Fornecedor inativo: selo "Inativo" e linha esmaecida.
13. Nome é link para a rota de edição com o `supplierId`.
14. Carregando mostra o esqueleto; erro mostra a mensagem e "Tentar novamente" emite `retry`.
15. Vazio sem filtro mostra "Nenhum fornecedor cadastrado" e o botão emite `create`; com filtro mostra "Nenhum fornecedor encontrado" e "Limpar filtros" emite `clear-filters`.
16. `phone` renderiza cartões com os mesmos dados.

**`views/SuppliersView.test.ts`**
17. Título, subtítulo e botão "Cadastrar fornecedor" levam à rota `estoque-fornecedor-novo`.
18. Digitar na busca (com o relógio simulado) muda `?busca=` e refaz a consulta; "Limpar busca" remove o parâmetro.
19. Escolher "Inativos" grava `?situacao=inativos` e volta à página 1.
20. Página além do fim volta à última existente.
21. Menu ⋮ → "Editar fornecedor" navega para o Editar.
22. Erro `FORBIDDEN_ROLE` da API mostra a mensagem do servidor.

**`features/inventory/route.test.ts` e `router.test.ts` (acrescentar aos testes de rotas existentes)**
23. `createInventoryRoutes(supplierRoutes)` pendura `fornecedores` sob `estoque`; `inventoryRoutes` (sem filhos extras) continua com as rotas de antes.
24. Cozinheiro é mandado para `forbidden` em `/estoque/fornecedores`; admin e estoquista entram; `/estoque` e `/estoque/grupos` seguem abertos ao cozinheiro.
25. O breadcrumb de `/estoque/fornecedores` é "Início › Estoque › Fornecedores"; `/compras` segue sem redirecionamento.

**`features/inventory/views/InventoryView.test.ts` (acrescentar)**
26. Admin e estoquista veem o botão "Fornecedores" depois de "Grupos", e ele leva a `estoque-fornecedores`.
27. O cozinheiro não vê o botão "Fornecedores".
