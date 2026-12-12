# Inventory 05 — Tela da Visão Geral do Estoque

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-08) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 03 (lista e resumo), Inventory 01 (opções de categoria), Inventory 04 (status do insumo), UI-05, UI-01 a UI-04, NAV-01, Spec 12 (guarda) |
| Bloqueia     | Inventory 06, Inventory 07, Inventory 08 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 11, 16, 21, 22, 25, 26; Figma "Visão Geral de Estoque (Light)" (`259-2`, [`LINKS.md`](../../../docs/inventory/figma/LINKS.md)); padrão da [Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md) (decisão 26) |

> **Revisão (2026-12-12) — Inventory 49:** o filtro de grupos (múltipla escolha, `?grupo=` repetido), a coluna "Grupo", "Sem categoria" para o insumo sem categoria e os cards com o selo "Filtrado" quando há grupo entram na Visão Geral; a categoria do filtro passa a depender dos grupos escolhidos. O cozinheiro vê Nome, Unidade, Grupo e Categoria. Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-10-08) — implementação:** (1) **Cards por *container query*** (`@xl` 2 colunas, `@5xl` 4, ou `@3xl` 3 para o cozinheiro) em vez de "4 colunas a partir de `lg`": a 1280 px com a sidebar aberta, a área útil tem 960 px, e "R$ 72.480,50" quebrava em quatro colunas. (2) **Tabela sem rolagem a 960 px:** código em `text-2xs`, nome com `max-w-36` e categoria com `max-w-32` (os dois truncam com `title`), e a linha do custo pode quebrar entre o rótulo e o valor ("Custo médio:" / "R$ 0,0198 / g"). (3) O aviso tem tom: o erro da reativação, que não tem diálogo, aparece no aviso em `danger` (§10 diz "no aviso"). (4) O cabeçalho deixa um `div` de ações vazio, sem `slot` (a view é rota e não recebe slots). (5) `Paginated` e `PaginationMeta` repetidos em `types.ts` (uma feature não importa outra). (6) Verificação ponta a ponta com o frontend no compose (opção B da skill `verify`): o Vite do host não tem `VITE_API_BASE_URL` nesta máquina (aprendizado de 2026-10-08).

> **Revisão 2 (2026-10-08) — Inventory 08 §12:** `setItemStatus` devolve o `Item` (a lista continua só invalidando). A prop `showActions` da `InventoryItemsTable` virou `canEdit`: a coluna de ações aparece para todos, e o menu da linha tem "Ver detalhes" primeiro (para o cozinheiro, só ele). O nome do insumo é link para o detalhe. Os casos 29 e 31 mudaram com isso.

> **Revisão 3 (2026-10-08) — cards, filtros e insumos inativos (decisão do usuário; revisa as decisões 21 e 26 do acordo):** (1) O card "Abaixo do mínimo" deixa de ser botão: os quatro cards são indicadores (o `BaseStatCard` perde o modo botão, UI-05 Revisão 8). O filtro e a ordem por gravidade continuam pela opção "Abaixo do mínimo" do seletor de nível; `toggleBelowMinimum` sai. (2) O status começa em "Todos os status" (opções "Todos os status", "Ativos", "Inativos"), como Equipe e Categorias: `status=all` é o padrão da URL e fica fora dela, `status=active` passa a aparecer; o serviço envia `status=all`, porque sem o parâmetro a API lista só os ativos. Os cards continuam contando os ativos. O foco no título da tabela depois de inativar só acontece com o filtro "Ativos" (caso 44). (3) Sem o selo "Filtro ativo": os seletores em uso ficam destacados (`BaseSelect` `highlighted`, UI-04 Revisão 6: borda e texto vermelhos, fundo branco); a busca não é destacada. (4) A busca tem o X do design (`BaseInput` `clearable`, UI-01 Revisão 8) no lugar do X azul do navegador; limpar aplica na hora. (5) Insumo inativo sem cor, como o funcionário inativo: linha atenuada, nome, saldo e valor em `text-text-body` (o saldo não fica vermelho) e o selo de nível em cinza com o texto (`StockLevelBadge` `muted`). Testes em `components.test.ts`, `useInventoryFilters.test.ts`, `schemas.test.ts` e `InventoryView.test.ts`.

> **Revisão 4 (2026-10-13) — ADR-001 (Inventory 10):** a legenda do custo na tabela é sempre 'Custo médio' (`AVERAGE_COST_LABEL`, `row.average_cost`).

> **Revisão 5 (2026-10-23) — Inventory 13:** seletor de tipo (`InventoryKindSelector`, "Todos" · "Insumo bruto" · "Insumo semi-preparado") acima dos cards, no parâmetro `tipo` da URL (`bruto` · `semi-preparado`), fora do "Limpar filtros"; cards e tabela pedem `kind`; selo "Semi-preparado" na linha; o menu da linha do insumo semi-preparado só tem "Ver detalhes"; estado vazio próprio com o tipo semi-preparado.

> **Revisão 6 (2026-11-20) — Inventory 26:** aviso de saldo desatualizado na Visão Geral e no detalhe (Inventory 26): o marcador ao lado de "Saldo" no cabeçalho da tabela (admin e estoquista) e o lembrete de atraso com "Lançar vendas" acima do seletor de tipo (só admin).

> **Revisão 7 (2026-12-03) — Inventory 34:** a rota-mãe `/estoque` passa a ter `roles: ['admin', 'stockist']`: o cozinheiro não vê o Estoque no menu e recebe "Acesso negado" pela URL (decisão 122 da contagem). Os casos do cozinheiro nesta tela montam a view direto e continuam valendo como defesa em profundidade. Ver [Inventory 34](./SPEC-34-FRONT-COOK-MY-MOVEMENTS-INVENTORY.md).

> **Revisão 8 (2026-12-12) — Inventory 48:** o botão "Categorias" do cabeçalho virou "Grupos" para os três papéis (`GROUPS_ROUTE_NAME`). Ver [Inventory 48](./SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md).

---

## 1. Objetivo

Trocar a tela provisória de `/estoque` pela **Visão Geral de Estoque**:

1. **Cards:**
   - valor total em estoque (escondido para o cozinheiro);
   - insumos ativos;
   - **abaixo do mínimo**, clicável: filtra a lista do mais crítico para o menos (decisão 21);
   - categorias ativas.
2. **Barra de filtros:** busca por nome ou SKU, categoria, status, nível e contador "Exibindo N insumos".
3. **Tabela** no padrão da tela de Equipe (decisão 26): código, insumo, categoria, saldo, mínimo, valor em estoque com o custo na segunda linha, nível e ações. Paginação.
4. **Ação da linha:** inativar ou reativar (admin e estoquista).

Todos os papéis abrem a tela. O cozinheiro não vê valores em R$ nem ações (decisão 16).

## 2. Escopo

**Dentro do escopo**
- Rota `/estoque` como rota-mãe do módulo, com a Visão geral como filha (§5).
- Feature `features/inventory/`: schemas, service, composables, componentes e a view.
- Filtros na URL, como na Equipe.
- Inativar e reativar pela lista, com confirmação ao inativar.

**Fora do escopo (pontos de encaixe deixados prontos)**
- Botão "Categorias" no cabeçalho: Inventory 06, que cria a rota.
- Botão "Novo Insumo": Inventory 07.
- Nome do insumo como link e "Ver detalhes" no menu: Inventory 08.
- Fora do escopo de vez (decisão 25): "Exportar Relatório", busca de lotes, impressora, calendário e tendências dos cards.
- Lista em cartões no celular: a tabela rola na horizontal (UI-04 R5).

---

## 3. Inventário: o que o Figma mostra

| Elemento | Nesta spec |
|----------|------------|
| Breadcrumb "Início › Gerenciamento de Estoque" | Sai das rotas: "Início › Estoque" (decisão 25) |
| Sobretítulo "MÓDULO DE SUPRIMENTOS" com ícone de caixa | Mantido (decisão 25), `text-xs font-semibold uppercase tracking-wider text-primary` com `Box` |
| Título "Visão Geral de Estoque" | `h1` |
| Subtítulo sobre "ativos circulantes" e "validade" | Trocado por "Saldo, valor e nível de estoque dos insumos do restaurante." (decisão 25) |
| "Exportar Relatório" | Removido (decisão 25) |
| "+ Novo Insumo" | Inventory 07 |
| Três cards com tendência ("+5,2%", "ESTÁVEL") | Quatro cards, sem tendência (decisão 21) |
| Busca "Pesquisar por nome, SKU ou categoria..." | "Buscar por nome ou SKU...": a categoria tem filtro próprio |
| "Filtros Avançados" e calendário | Trocados por três selects visíveis (decisão 25) |
| Cartão "Inventário Disponível" com "5 ITENS EM LISTA" | Cartão da tabela no padrão da Equipe: barra de filtros em cima, contador "Exibindo N insumos" (decisão 26) |
| Colunas ID/Código, Insumo (+ preço médio), Categoria, Saldo, Mínimo, Status, `⋮` | Colunas da §9.4: o custo vai para baixo do **valor** (decisão 21, ajuste do usuário) |
| Selos IDEAL, BAIXO, CRÍTICO | Cinco níveis (§9.5) |
| Saldo em vermelho no crítico | Mantido para Sem estoque e Crítico |
| "EXIBINDO 1-5 DE 124 RESULTADOS FILTRADOS" e paginação | `BasePagination` da Equipe e o contador da barra |

**Medidas finas** pelo Figma MCP na implementação (skill `design` §1.1); onde a tela da Equipe já resolveu, vale a Equipe (decisão 26).

---

## 4. Estrutura de arquivos

```
frontend/src/
└── features/inventory/
    ├── route.ts                                  # ALTERAR — rota-mãe e filha (§5)
    ├── service.ts                                # CRIAR (§8.1)
    ├── types.ts                                  # CRIAR
    ├── constants.ts                              # CRIAR — chaves, página, rótulos, textos
    ├── utils.ts                                  # CRIAR — formatQuantity, formatUnitCost (§8.5)
    ├── schemas/
    │   ├── common.schema.ts                      # CRIAR — decimalTextSchema, enums (§7.1)
    │   ├── item.schema.ts                        # CRIAR — lista, resumo (§7.1)
    │   ├── category.schema.ts                    # CRIAR — opção de categoria (§7.1)
    │   └── filters.schema.ts                     # CRIAR — filtros na URL (§7.2)
    ├── composables/
    │   ├── useInventoryFilters.ts                # CRIAR (§8.3)
    │   ├── useInventoryItems.ts                  # CRIAR (§8.2)
    │   ├── useInventorySummary.ts                # CRIAR (§8.2)
    │   ├── useCategoryOptions.ts                 # CRIAR (§8.2)
    │   └── useItemStatusActions.ts               # CRIAR (§10)
    ├── components/
    │   ├── stock-level-presentation.ts           # CRIAR — rótulo e tom de cada nível
    │   ├── InventorySummaryCards.vue             # CRIAR (§9.2)
    │   ├── InventoryFilters.vue                  # CRIAR (§9.3)
    │   ├── InventoryItemsTable.vue               # CRIAR (§9.4)
    │   ├── StockLevelBadge.vue                   # CRIAR (§9.5)
    │   └── ItemActionsMenu.vue                   # CRIAR (§9.6)
    └── views/
        └── InventoryView.vue                     # ALTERAR — troca o ModuleUnderConstruction (§9.1)
```

- Testes ao lado dos arquivos, como na Equipe: `schemas/schemas.test.ts`, `utils.test.ts`, `route.test.ts`, `composables/*.test.ts`, `components/components.test.ts`, `views/InventoryView.test.ts` e a story `views/InventoryView.stories.ts`.
- O `inventory` lê o papel só pela `features/auth/store.ts` e pelo tipo `Role` de `features/auth/types.ts`, a exceção da regra de frontend §3 (como a Equipe).
- `stock-level-presentation.ts` fica em `components/` porque importa ícones (Team 04 §4).
- **Testes existentes:** nenhum quebra. O `router.test.ts` navega por caminho (`/estoque`), e os testes do `MainLayout` usam rotas fictícias.

---

## 5. Rota e navegação — `features/inventory/route.ts`

```ts
export const INVENTORY_OVERVIEW_ROUTE_NAME = 'estoque-visao-geral'

export const inventoryRoutes: RouteRecordRaw[] = [
  {
    path: 'estoque',
    // Named parent with the sidebar item: it stays active in every page below it
    // (/estoque/categorias, /estoque/insumos/...), like Configurações (Team 04 §5.1)
    name: 'estoque',
    redirect: { name: INVENTORY_OVERVIEW_ROUTE_NAME },
    meta: { title: 'Estoque', nav: { icon: Box, order: 20 } },
    children: [
      { path: '', name: INVENTORY_OVERVIEW_ROUTE_NAME, component: () => import('./views/InventoryView.vue') },
    ],
  },
]
```

- **Sidebar:** o `useNavigation` lê o item da rota-mãe (nome `estoque`, `meta.nav`), e ele continua ativo em qualquer filha.
- **Breadcrumb e título da aba:** a filha não tem `title`, então ficam "Início › Estoque" e "Estoque · RistoApp". As Inventory 06 a 08 acrescentam filhas com título ("Categorias", "Novo Insumo", nome do insumo).
- **Links existentes** para `{ name: 'estoque' }` continuam funcionando, pelo `redirect`.
- **Sem `roles`:** todos os papéis abrem a Visão geral.

---

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /inventory/items?page&page_size&search&category_id&status&stock_level&sort` | Tabela | Inventory 03 §4.1 |
| `GET /inventory/items/summary` | Cards | Inventory 03 §4.2 |
| `GET /inventory/categories/options` | Select de categoria | Inventory 01 §4.2 |
| `PATCH /inventory/items/{item_id}/status` | Inativar e reativar | Inventory 04 §4.4 |

Erros que a tela trata:
- `404 ITEM_NOT_FOUND`: o insumo sumiu, a lista é atualizada;
- `403 FORBIDDEN_ROLE`: o papel mudou;
- `422 VALIDATION_ERROR`: não deve ocorrer, e a tela mostra a mensagem.

O `PATCH /status` devolve o `ItemOut` inteiro, mas a tela não usa o corpo: invalida as consultas (§10).

---

## 7. Schemas

### 7.1. Respostas

```ts
// schemas/common.schema.ts
/** Fixed-point decimal text, as the API sends it (api-contract, decimals). Never parsed into Number. */
export const decimalTextSchema = z.string().regex(/^-?\d+(\.\d+)?$/)

export const unitSchema = z.enum(['kg', 'g', 'l', 'ml', 'un'])
export const valuationMethodSchema = z.enum(['moving_average', 'last_purchase'])
export const stockLevelSchema = z.enum(['out_of_stock', 'critical', 'low', 'ideal', 'excess'])

// schemas/category.schema.ts
export const categoryRefSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() })
export const categoryOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1) })

// schemas/item.schema.ts
export const itemListSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  category: categoryRefSchema,
  unit: unitSchema,
  valuation_method: valuationMethodSchema,
  stock: decimalTextSchema,
  min_stock: decimalTextSchema,
  stock_level: stockLevelSchema,
  current_cost: decimalTextSchema.nullable(),
  stock_value: decimalTextSchema.nullable(),
  is_active: z.boolean(),
})

export const itemsSummarySchema = z.object({
  total_stock_value: decimalTextSchema.nullable(),
  active_items: z.number().int().nonnegative(),
  below_minimum: z.number().int().nonnegative(),
  active_categories: z.number().int().nonnegative(),
})
```

Os tipos (`ItemListEntry`, `ItemsSummary`, `CategoryOption`, `Unit`, `StockLevel`) vêm de `z.infer` em `types.ts`.

### 7.2. Filtros na URL — `schemas/filters.schema.ts`

| Filtro | Parâmetro na URL | Valor inválido |
|--------|------------------|----------------|
| Busca | `busca` | Cortado em 120 caracteres |
| Categoria | `categoria` (UUID) | Ignorado (todas) |
| Status | `status` (`inactive`, `all`; ausente = ativos) | Ignorado (ativos) |
| Nível | `nivel` (`below_minimum`, `out_of_stock`, `critical`, `low`, `ideal`, `excess`) | Ignorado (todos) |
| Página | `pagina` (inteiro ≥ 1) | `1` |

```ts
export interface InventoryFilters {
  search: string                   // '' = sem busca
  categoryId: string | null
  status: 'active' | 'inactive' | 'all'
  level: StockLevelFilter | null   // StockLevel | 'below_minimum'
  page: number
}
```

- **Leitura e escrita:** `readInventoryQuery(query)` e `toInventoryQuery(filters)` seguem o padrão do `filters.schema.ts` da Equipe. Cada campo cai no padrão sozinho (`.catch`), de um parâmetro repetido vale o primeiro, e filtros vazios (ou `status = active`) não vão para a URL.
- **Ordenação:** sem parâmetro de URL. Com nível escolhido, a lista é pedida com `sort=stock_level` (do mais crítico para o menos); sem nível, por nome (D1).

---

## 8. Dados

### 8.1. Serviço — `service.ts`

```ts
export const inventoryService = {
  async listItems(filters: InventoryFilters): Promise<Paginated<ItemListEntry>> { /* GET /inventory/items */ },
  async getSummary(): Promise<ItemsSummary> { /* GET /inventory/items/summary */ },
  async listCategoryOptions(): Promise<CategoryOption[]> { /* GET /inventory/categories/options */ },
  async setItemStatus(itemId: string, isActive: boolean): Promise<void> {
    // PATCH /inventory/items/{id}/status; the body (ItemOut) is not used here: the queries are invalidated
  },
}
```

- `toListParams` manda `page`, `page_size = INVENTORY_PAGE_SIZE` (20) e só os filtros preenchidos.
  - `search` vai com `trim`; `category_id`, `stock_level` e `status` só quando diferentes do padrão.
  - `sort = 'stock_level'` quando há nível escolhido.
- **Validação:** as respostas são validadas com `paginatedEnvelope`/`successEnvelope` (`api-contract` §6). O `setItemStatus` não valida o corpo, que é descartado.
- **URL:** id com `encodeURIComponent`.

### 8.2. Consultas

```ts
// constants.ts
export const INVENTORY_PAGE_SIZE = 20
export const inventoryKeys = {
  all: ['inventory'] as const,
  items: (filters: InventoryFilters) => ['inventory', 'items', filters] as const,
  summary: ['inventory', 'summary'] as const,
  categoryOptions: ['inventory', 'category-options'] as const,
}
```

| Composable | Regra |
|------------|-------|
| `useInventoryItems(filters)` | `useQuery` com `placeholderData: keepPreviousData`, como a Equipe |
| `useInventorySummary()` | `useQuery` do resumo |
| `useCategoryOptions()` | `useQuery` das opções, `staleTime` de 60 s: muda pouco e é usado também pelo cadastro (Inventory 07) |

**Página além do fim:** troca para a última página com `replace`, como na Equipe (Team 04 §8.2).

### 8.3. Filtros — `useInventoryFilters`

Mesmo comportamento do `useTeamFilters` (Team 04 §8.3):
- busca com espera de 300 ms (`refDebounced`) e aplicação imediata no Enter;
- selects aplicam na hora;
- qualquer filtro volta a `pagina` para 1;
- sempre `router.replace`.

Acréscimos:

| Função | Efeito |
|--------|--------|
| `setCategory(id \| null)`, `setStatus(status)`, `setLevel(level \| null)` | Atualizam o filtro e voltam à página 1 |
| `toggleBelowMinimum()` | Se `level === 'below_minimum'`, limpa o nível; senão, `level = 'below_minimum'` e `status = 'active'`. O card "Abaixo do mínimo" chama esta função (decisão 21) |
| `clear()` | Remove busca, categoria, status, nível e página |
| `hasActiveFilters` | Busca, categoria, nível ou status diferente de ativos |

**Categoria que não existe mais:** quando as opções chegam e o `categoryId` da URL não está entre elas, o filtro é removido com `replace`. Pode ser um link antigo ou uma categoria inativada, que não aparece em `/categories/options`.

### 8.4. Papel do usuário

```ts
const auth = useAuthStore()
const canEdit = computed(() => auth.hasRole('admin', 'stockist'))   // actions and future buttons
const canViewCosts = computed(() => !auth.hasRole('cook'))          // value column and card
```

A guarda de papéis é conveniência: a API também devolve `null` nos valores e `403` nas ações (decisão 16).

### 8.5. Formatação — `utils.ts`

Sobre as funções da UI-05 (`shared/utils/decimal.ts`):

```ts
export const UNIT_LABELS: Record<Unit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

/** "45.500" + kg -> "45,5 kg" */
export function formatQuantity(value: string, unit: Unit): string

/** "45.8333" + kg -> "R$ 45,8333 / kg"; up to 4 places, at least 2: "10.7500" -> "R$ 10,75 / kg". null -> null */
export function formatUnitCost(value: string | null, unit: Unit): string | null
```

O custo usa até 4 casas porque o custo por grama tem centavos fracionados ("R$ 0,0108 / g").

---

## 9. Componentes

### 9.1. Página — `views/InventoryView.vue`

Mesma estrutura da `TeamView` (decisão 26):

```
<section aria-labelledby="inventory-title">
  <header>  sobretítulo · h1 "Visão Geral de Estoque" · subtítulo · [ações: Inventory 06 e 07] </header>
  <BaseAlert success live> aviso pós-ação </BaseAlert>
  <InventorySummaryCards />
  <div cartão>
    <h2 sr-only tabindex=-1>Insumos</h2>
    <InventoryFilters />
    <InventoryItemsTable />
    <BasePagination />
  </div>
  <BaseConfirmDialog> inativar </BaseConfirmDialog>
</section>
```

- O cabeçalho deixa um `div` de ações à direita, vazio nesta spec, onde entram "Categorias" (admin, Inventory 06) e "Novo Insumo" (admin e estoquista, Inventory 07).
- Erro ao carregar: a mensagem aparece uma vez, no lugar da tabela, com "Tentar novamente" (refaz lista e resumo). Os cards mostram "—", como na Equipe.

### 9.2. Cards — `InventorySummaryCards.vue`

| Card | Valor | Ícone e tom | Para o cozinheiro |
|------|-------|-------------|-------------------|
| Valor total em estoque | `formatMoney(total_stock_value)` | `Wallet`, `brand` | Não aparece |
| Insumos ativos | `active_items` | `Package`, `neutral` | Aparece |
| Abaixo do mínimo | `below_minimum`, **clicável** (`interactive`, `pressed` quando o filtro de nível é `below_minimum`) | `TriangleAlert`, `amber` | Aparece e é clicável (filtrar não é editar) |
| Categorias ativas | `active_categories` | `Layers`, `neutral` | Aparece |

- **Layout:** `grid` com 4 colunas a partir de `lg`, ou 3 sem o card de valor; 2 colunas a partir de `sm`; 1 abaixo disso. Lista `<ul>` como na Equipe.
- **Nome acessível do card clicável:** "Abaixo do mínimo 12". Depois do clique, o leitor de tela ouve o novo contador da barra (`aria-live` já existente).

### 9.3. Filtros — `InventoryFilters.vue`

Mesma composição do `TeamFilters`:
- busca com selo "Filtro ativo" (`trailingSpace="wide"`);
- três `BaseSelect`;
- contador à direita com `aria-live="polite"`.

| Campo | Rótulo acessível | Opções |
|-------|------------------|--------|
| Busca | "Buscar insumo", placeholder "Buscar por nome ou SKU..." | — (até 120 caracteres) |
| Categoria | "Filtrar por categoria" | "Todas as categorias" + opções ativas por nome |
| Status | "Filtrar por status" | "Ativos" (padrão), "Inativos", "Todos" |
| Nível | "Filtrar por nível" | "Todos os níveis", "Abaixo do mínimo", "Sem estoque", "Crítico", "Baixo", "Ideal", "Excesso" |

Contador: "Exibindo **N** insumo" ou "insumos" (`meta.total_items`).

### 9.4. Tabela — `InventoryItemsTable.vue`

`BaseTable` dentro do cartão, sem borda própria (Team 04 revisão 1, item 4), `rowMuted` para inativos.

| Coluna | Conteúdo |
|--------|----------|
| Código | `sku` em `font-mono text-xs text-text-muted`, ou "—" |
| Insumo | Nome em `font-semibold` (truncado com `title`), mais o selo "Inativo" (`neutral`) quando inativo. Inventory 08 transforma o nome em link |
| Categoria | Ícone `Tag` + nome; categoria inativa em `text-text-muted` com `title="Categoria inativa"` |
| Saldo | `formatQuantity(stock, unit)` em `font-semibold tabular-nums`; `text-danger` para Sem estoque e Crítico |
| Mínimo | `formatQuantity(min_stock, unit)` em `text-text-muted tabular-nums` |
| Valor em estoque | `formatMoney(stock_value)` em `font-semibold`; abaixo, em `text-2xs uppercase text-text-muted`, "Custo médio: R$ 45,83 / kg" ou "Última compra: R$ 50,00 / kg" (pelo `valuation_method`); sem custo conhecido, só o valor. **Coluna inteira escondida para o cozinheiro** |
| Nível | `StockLevelBadge` |
| Ações | `ItemActionsMenu` para admin e estoquista; **coluna escondida para o cozinheiro** até a Inventory 08 (que acrescenta "Ver detalhes" para todos) |

**Estados vazios** (`BaseEmptyState`, `as="h3"`):

| Situação | Título | Descrição | Ação |
|----------|--------|-----------|------|
| Erro | "Não foi possível carregar os insumos" | Mensagem da API | "Tentar novamente" |
| Com filtro | "Nenhum insumo encontrado" | "Ajuste a busca ou os filtros." | "Limpar filtros" |
| Sem filtro, nenhum insumo | "Nenhum insumo cadastrado" | "Os insumos cadastrados aparecem aqui com saldo, valor e nível de estoque." | — (Inventory 07 acrescenta "Novo Insumo") |

### 9.5. Nível — `StockLevelBadge.vue`

`BaseBadge` `shape="pill"` `uppercase` `size="sm"` com `dot`:

| Nível | Texto | Tom |
|-------|-------|-----|
| `out_of_stock` | Sem estoque | `danger` |
| `critical` | Crítico | `danger` |
| `low` | Baixo | `amber` |
| `ideal` | Ideal | `success` |
| `excess` | Excesso | `info` |

Sem estoque e Crítico dividem o tom. O texto diferencia os dois e a ordem por gravidade os separa; o Figma só desenha o vermelho.

### 9.6. Menu da linha — `ItemActionsMenu.vue`

`BaseDropdownMenu` com o gatilho `BaseIconButton` (`EllipsisVertical`, "Ações para {nome}"):
- ativo: "Inativar" (`PackageX`);
- inativo: "Reativar" (`PackageCheck`).

O menu só pede; a tela confirma e chama a API (regra de frontend §2, como a Equipe).

---

## 10. Ações — `composables/useItemStatusActions.ts`

Mesmo desenho do `useMemberActions` (Team 04 §10), só com status:

| Ação | Confirmação | Sucesso |
|------|-------------|---------|
| Inativar | `BaseConfirmDialog` tom `danger`: título "Inativar {nome}?", corpo "O insumo sai da lista padrão e não recebe novos lançamentos. O saldo e o histórico são mantidos.", botão "Inativar" | Aviso "{nome} foi inativado." |
| Reativar | Sem confirmação: não perde nada | Aviso "{nome} foi reativado." |

- **Depois do sucesso:** `invalidateQueries({ queryKey: inventoryKeys.all })` atualiza lista, cards e opções. Se o item sumir da página (inativado com o filtro de ativos), o foco vai para o título `h2` da tabela, como na exclusão da Equipe (Team 04 revisão 1, item 5).
- **Erros:**
  - `404 ITEM_NOT_FOUND`: fecha o diálogo, mostra o aviso "Este insumo não existe mais. A lista foi atualizada." e invalida as consultas;
  - qualquer outro código: mostra a `message` da API dentro do diálogo (inativar) ou no aviso (reativar).
- **Aviso:** o aviso de sucesso some depois de `NOTICE_MS` (6 s), como na Equipe.
- **Uma ação por vez:** enquanto uma ação roda, os menus ficam desabilitados.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Ordenação por gravidade sempre que há filtro de nível; por nome sem ele; sem parâmetro de ordenação na URL | Decisão 21 pede o mais crítico primeiro no "Abaixo do mínimo"; num nível só, a ordem por razão também ajuda; um controle a menos |
| D2 | Rota-mãe `estoque` com `redirect` para a filha `estoque-visao-geral` | Mantém o item da sidebar ativo nas subpáginas, como Configurações |
| D3 | Card "Abaixo do mínimo" clicável também para o cozinheiro | Filtrar é leitura (decisão 16) |
| D4 | Clicar no card força `status = ativos` | O número do card conta só ativos (Inventory 03 §4.2); a lista precisa bater com ele |
| D5 | Categoria da URL fora das opções é removida | Link antigo ou categoria inativada não deixa a lista vazia sem explicação |
| D6 | Reativar sem confirmação | Ação sem perda, desfeita com um clique (Team 04 trata igual a reativação) |
| D7 | Coluna de ações escondida para o cozinheiro nesta spec | Sem nenhuma ação que ele possa fazer, até a Inventory 08 trazer "Ver detalhes" |
| D8 | Custo com até 4 casas na segunda linha | Custo por grama ou mililitro tem centavos fracionados |

---

## 12. Ajustes em outras specs

- **UI-05, revisão 1:** deixar explícito no §6.5 que o `formatDecimal` remove zeros à direita **além do `minPlaces`**, como já faz sem opções ("45.8300" com `minPlaces: 2, maxPlaces: 4` → "45,83"). O caso 27 da UI-05 ganha esse exemplo. É o comportamento que esta tela usa no custo.
- **Inventory 06, 07 e 08:** acrescentam os botões do cabeçalho, o link do nome e o "Ver detalhes" nos pontos deixados aqui (§9.1, §9.4, §9.6).

---

## 13. Critérios de aceite

- [x] `/estoque` abre a Visão geral para os três papéis; a sidebar marca "Estoque"; o breadcrumb é "Início › Estoque".
- [x] Os cards mostram o resumo; o de valor some para o cozinheiro; "Abaixo do mínimo" alterna o filtro e fica pressionado enquanto ele vale.
- [x] Busca, categoria, status, nível e página ficam na URL e sobrevivem ao F5; filtros vazios não aparecem na URL.
- [x] A tabela segue a §9.4, com o custo abaixo do valor, e esconde valor e ações do cozinheiro.
- [x] Com nível escolhido, a lista vem do mais crítico para o menos.
- [x] Inativar pede confirmação, reativar não; os dois avisam, atualizam lista e cards e tratam o `404`.
- [x] Todo decimal é formatado a partir da string da API, sem `Number`.
- [x] Story da tela (dados prontos no `QueryClient`, sem API) em admin e cozinheiro; axe sem violações com o menu e a confirmação abertos.
- [x] Verificação no navegador (skill `verify`): os três papéis, filtro pelo card e inativar/reativar com a API local.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` verdes.

## 14. Casos de teste

### Schemas e utilitários (`schemas/schemas.test.ts`, `utils.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `itemListSchema` com o exemplo da Inventory 03 §4.1; com `current_cost` e `stock_value` nulos | Aceita os dois |
| 02 | `stock: 1.5` (número) e `stock: "1,5"` | Recusa |
| 03 | `stock_level: "warning"`; `unit: "kg2"` | Recusa |
| 04 | `itemsSummarySchema` com `total_stock_value: null` | Aceita |
| 05 | `readInventoryQuery({})` | `{ search: '', categoryId: null, status: 'active', level: null, page: 1 }` |
| 06 | `readInventoryQuery({ busca: ' tomate ', categoria: '<uuid>', status: 'all', nivel: 'below_minimum', pagina: '3' })` | Tudo lido, busca sem espaços |
| 07 | `categoria: 'abc'`, `status: 'deleted'`, `nivel: 'warning'`, `pagina: '0'`, `busca` com 130 caracteres | Cada campo no padrão; busca cortada em 120 |
| 08 | `?nivel=low&nivel=ideal` | `low` |
| 09 | `toInventoryQuery` do padrão; com `status: 'active'` e página 1 | `{}` nos dois |
| 10 | `formatQuantity("45.500", "kg")`, `("12000.000", "g")`, `("24.000", "un")`, `("1.500", "l")` | "45,5 kg", "12.000 g", "24 un", "1,5 L" |
| 11 | `formatUnitCost("10.7500", "kg")`, `("0.0108", "g")`, `(null, "kg")` | "R$ 10,75 / kg", "R$ 0,0108 / g", `null` |

### Rota (`route.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 12 | Navegar para `/estoque` e para `{ name: 'estoque' }` | Os dois chegam em `estoque-visao-geral` |
| 13 | Item da sidebar e breadcrumb em `/estoque` | "Estoque" ativo; "Início › Estoque"; aba "Estoque · RistoApp" |
| 14 | Cozinheiro logado | Abre a tela (sem `roles`) |

### Filtros e consultas (`composables/*.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 15 | Digitar na busca | URL muda 300 ms depois, com `replace` e página 1; Enter aplica na hora |
| 16 | `setCategory`, `setStatus('all')`, `setLevel('critical')` | URL com `categoria`, `status=all`, `nivel=critical`; página 1 |
| 17 | `toggleBelowMinimum()` duas vezes, com `status=inactive` antes | 1ª: `nivel=below_minimum`, sem `status` (ativos); 2ª: sem `nivel` |
| 18 | `clear()` | URL sem parâmetros |
| 19 | `listItems` com nível escolhido; sem nível | `sort=stock_level` e `stock_level`; sem `sort` nem `stock_level` |
| 20 | `listItems` padrão | Só `page` e `page_size`; `status` não vai |
| 21 | Página além do fim na resposta | `replace` para a última página |
| 22 | Opções chegam sem o `categoria` da URL | Filtro removido com `replace` |

### Componentes (`components/components.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 23 | Cards com admin | Quatro, valor "R$ 72.480,50"; o de abaixo do mínimo é botão com `aria-pressed` |
| 24 | Cards com cozinheiro | Três, sem o de valor |
| 25 | Clique no card | Chama `toggleBelowMinimum`; `pressed` com `nivel=below_minimum` |
| 26 | Linha completa (admin) | Código, nome, categoria, "45,5 kg", "20 kg", "R$ 910,00" com "Custo médio: R$ 20,00 / kg", selo do nível, menu |
| 27 | `valuation_method: 'last_purchase'` | Segunda linha "Última compra: ..." |
| 28 | `current_cost: null` | Só o valor, sem segunda linha |
| 29 | Cozinheiro | Sem as colunas de valor e de ações |
| 30 | Saldo crítico e sem estoque; baixo | `text-danger` nos dois primeiros; não no baixo |
| 31 | Insumo inativo | Linha atenuada e selo "Inativo"; menu com "Reativar" |
| 32 | Categoria inativa | Nome em `text-text-muted` com `title` |
| 33 | `StockLevelBadge` dos cinco níveis | Textos e tons da §9.5 |
| 34 | Estados vazios: erro, com filtro, sem insumos | Títulos, descrições e ações da §9.4 |
| 35 | Filtros: opções dos selects e contador "Exibindo 1 insumo" / "Exibindo 12 insumos" | Como na §9.3 |

### Ações (`composables/useItemStatusActions.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 36 | Pedir "Inativar" | Abre a confirmação com os textos da §10; nada chamado ainda |
| 37 | Confirmar | `PATCH` com `{ is_active: false }`; aviso; consultas `['inventory']` invalidadas |
| 38 | "Reativar" | `PATCH` com `{ is_active: true }` sem confirmação; aviso |
| 39 | `404 ITEM_NOT_FOUND` | Diálogo fechado, aviso de insumo inexistente, consultas invalidadas |
| 40 | `403 FORBIDDEN_ROLE` | Mensagem da API no diálogo |
| 41 | Ação em andamento | `busy`; menus desabilitados |

### Tela (`views/InventoryView.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 42 | Montada com dados (admin) | `h1` "Visão Geral de Estoque", sobretítulo, subtítulo da §3, cards, tabela e paginação |
| 43 | Erro na lista | Mensagem uma vez no lugar da tabela; cards com "—"; "Tentar novamente" refaz lista e resumo |
| 44 | Inativar o último item visível com o filtro de ativos | Foco no título da tabela |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).
