# Purchasing 15 — Listas de compra: lista e detalhe (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 14 de frontend](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (schemas, `purchaseService`, chaves, nomes de rota); backend [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) (`GET /purchase-lists`, `GET /purchase-lists/{id}`) **com a Revisão 2** (última compra da lista e fornecedores na linha) e [Inventory 55 Revisão 3](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (quantidade da última compra) |
| Bloqueia     | Purchasing 16 (o formulário reaproveita a tabela de insumos e os textos do calendário); Purchasing 17 ("Fazer compra" sai do detalhe) |
| Referência   | Decisões 1 a 5 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md), "Onda 3"); [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §1, §3 e §4 (decisões leves 5, 6 e 8); [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-01, R-06. Frames **Listas de compra 01 · Listas** (`2149:2372`) e **Listas de compra 02 · Detalhe da lista** (`2149:2485`) |


> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), junto com os desenhos mínimos marcados "proposta, a aprovar" que ela traz: valem como especificados. O que o usuário pedir diferente na verificação visual entra como Revisão.

> **Gate:** não verificada contra a pilha real até a Purchasing 10 (backend, com a Revisão 2 e a Inventory 55 Revisão 3) estar implementada. Até lá, `axios-mock-adapter` e API simulada no navegador.

> **Q-F1 respondida pelo usuário (2026-12-19): B.** A linha mostra a última compra feita com a lista e os fornecedores; o detalhe, a última compra no resumo. Campos na [Purchasing 10 Revisão 2](./SPEC-10-PURCHASE-LISTS-PURCHASING.md).

---

## 1. Objetivo

Mostrar as **listas de compra** da empresa (R-01): uma tabela com o nome, o calendário, a próxima compra ("Para hoje") e o número de insumos, e o **detalhe** de cada lista, com a descrição, quem atualizou e, por insumo, o fornecedor que a compra vai usar, a última compra e o preço de referência, além dos avisos do que "Fazer compra" fará ("Fornecedor inativo: entra sem fornecedor", "Insumo inativo: não entra na compra"). Do detalhe saem "Editar lista" (Purchasing 16) e "Fazer compra" (Purchasing 17).

## 2. Escopo

**Dentro do escopo**
- Rotas `/compras/listas` (lista) e `/compras/listas/:listId` (detalhe), filhas de `compras`.
- Lista: busca por nome, situação (Ativas, Inativas), paginação e filtros na URL; colunas Lista, Próxima compra, Última compra, Fornecedores e Insumos; a linha **sem botões**, o nome abre a lista (decisão 5 do design); cartões no celular; estados.
- Detalhe: cabeçalho com situação, calendário e próxima compra, "Editar lista" e "Fazer compra"; cartão de resumo; tabela "Insumos da lista" com os avisos por insumo; estados.
- Textos do calendário (funções puras, usadas também pela 16).

**Fora do escopo**
- Nova lista, Editar lista, excluir, inativar: Purchasing 16. A Nova compra montada pela lista: Purchasing 17.
- Histórico de compras por lista: fora (decisão 4 do design).
- Ordenação da tabela: a API ordena por nome.
- "Fazer compra" na linha da lista ou menu ⋯ na linha: fora (decisão 5 do design).

---

## 3. Inventário do Figma

Lidos pelo Figma MCP (`get_metadata`: estrutura e textos de cada camada) em 2026-12-19. A imagem não foi baixada (proxy); **comparação visual: não verificada contra o frame**. Padrão visual: os frames seguem o sistema implementado (`BaseCard`, `BaseTable` com linha de 64 px, `BaseBadge`, `BaseSectionHeader`, `BaseFilterBar`, `BaseTableFooter`), [aprendizado](../../../docs/purchasing/learn/2026-12-19-wave3-design-follows-implemented-system.md).

**Listas de compra 01 · Listas (`2149:2372`)**

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Voltar | "Voltar para Compras" (secundário, `ArrowLeft`) | Igual |
| Título | "Listas de compra"; subtítulo "Guarde os insumos que você compra sempre e monte a compra a partir da lista." | Igual (texto aprovado) |
| Ação | "Nova lista" (primário, `Plus`) | Igual, para a rota da Purchasing 16 |
| Filtros | Busca "Buscar lista por nome"; select "Todas as situações" | Igual; opções "Todas as situações", "Ativas", "Inativas" |
| Colunas | LISTA · PRÓXIMA COMPRA · ÚLTIMA COMPRA · FORNECEDORES · INSUMOS | Igual (Q-F1 B) |
| Célula Lista | Nome; ícone `Repeat` + "Semanal · Seg, Qua e Sáb", "Quinzenal", "Mensal · dia 5" | Igual (`frequencyText`) |
| Célula Próxima compra | Selo "Para hoje" (com ponto); data "seg, 21/12"; selo "Inativa" | Igual |
| Célula Última compra | "CP-0041" + "Concluída · 16/12"; "—" | Igual (`last_purchase`, Revisão 2 da Purchasing 10) |
| Célula Fornecedores | "Hortifrúti São José, Ceasa Central" | Igual (`supplier_names`, `suppliers_count`; "+N" acima de 3) |
| Rodapé | "Exibindo 1 a 6 de 6 listas" | `BaseTableFooter` com o substantivo "lista(s)" |

**Listas de compra 02 · Detalhe da lista (`2149:2485`)**

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Voltar | "Voltar para Listas de compra" | Igual |
| Título | Nome + selo "Ativa" | Igual; "Inativa" no tom neutro |
| Linha do calendário | `Repeat` "Semanal · Seg, Qua e Sáb · Próxima compra: hoje, 19/12" | "Semanal · Seg, Qua e Sáb · Próxima compra: hoje, sáb 19/12 · depois seg 21/12" (o texto aprovado da lista de textos do `LINKS.md`) |
| Ações | "Editar lista" (secundário, `Pencil`); "Fazer compra" (primário, `ShoppingCart`) | Igual |
| Cartão de resumo | "Descrição" + texto; "Última compra" "CP-0041" "Concluída · 16/12/2026"; "Atualizada" "15/12/2026" "por Marina Lopes" | Igual |
| Cartão de insumos | `BaseSectionHeader` "Insumos da lista" (ícone de lista) + selo "9 insumos" | Igual |
| Colunas | INSUMO · FORNECEDOR · ÚLTIMA COMPRA · PREÇO DE REFERÊNCIA | Igual |
| Insumo | Nome; "H-008 · Hortifrúti"; selo de aviso (`AlertTriangle`) "Fornecedor inativo: entra sem fornecedor" ou "Insumo inativo: não entra na compra" | Igual (`problem`) |
| Fornecedor | Nome + "da última compra" ou "menor preço vinculado"; "Sem fornecedor" + "Verde Vivo está inativo" | Igual, com os textos do §9.5 |
| Última compra | "9 kg · 16/12"; "Sem compras ainda" | Igual (`last_purchase`) |
| Preço de referência | "R$ 5,20/kg"; selo "Sem preço"; "—" no insumo inativo | Igual |
| Rodapé | "9 insumos" + `Info` "A quantidade de cada insumo é informada na hora da compra." | Igual |

### 3.1. Campo do frame × campo da API

| Texto do frame | Campo | Situação |
|----------------|-------|----------|
| Nome, calendário, "Para hoje", "seg, 21/12", "Inativa", nº de insumos (lista) | `name`, `frequency`, `weekdays`, `month_day`, `due_today`, `next_dates`, `status`, `items_count` (`PurchaseListRowOut`) | Existe |
| "Última compra" na linha: "CP-0041 · Concluída · 16/12" | `PurchaseListRowOut.last_purchase` (`code`, `status`, `receiving`, `date`) | Existe com a Revisão 2 da Purchasing 10 (Q-F1 B) |
| "Fornecedores" na linha: nomes | `supplier_names`, `suppliers_count` | Existe com a Revisão 2 |
| "Última compra" no resumo do detalhe | `PurchaseListDetailOut.last_purchase` | Existe com a Revisão 2 |
| Descrição, "Atualizada {data} por {nome}" | `description`, `updated_at`, `updated_by_name` | Existe |
| Por insumo: nome, SKU, categoria | `item.name`, `item.sku`, `category` | Existe |
| Fornecedor e "da última compra" / "menor preço vinculado" | `supplier.name`, `supplier_source` | Existe |
| "Verde Vivo está inativo" | `supplier.name` + `supplier.is_active=false` com `problem=supplier_unavailable` | Existe (inativo × desvinculado pelo `is_active`) |
| "9 kg · 16/12", "Sem compras ainda" | `last_purchase.quantity_display`, `item.unit`, `last_purchase.date`; `null` | Existe (Inventory 55 Revisão 3) |
| "R$ 5,20/kg", "Sem preço" | `reference_price`, `item.unit`; `null` | Existe |
| Avisos | `problem` | Existe |

**Q-F1 — respondida: B (usuário, 2026-12-19).** Registro da pergunta, para a história: O frame aprovado mostra, na linha da lista, a última compra **feita a partir da lista** (código, situação e data) e os nomes dos fornecedores; no detalhe, a mesma última compra no resumo. A decisão leve 8 (aceita pelo usuário) tirou a "última compra da lista" da Purchasing 10, e nenhum dos dois campos está no contrato. Frame e decisão aprovados se contradizem; esta spec não escolhe sozinha.
- **A — Tirar da tela.** A linha fica com Lista, Próxima compra e Insumos; o resumo, com Descrição e Atualizada. Ganha: nenhuma mudança de backend. Custa: perde a informação do frame (quando foi a última compra feita com a lista).
- **B — Revisão da Purchasing 10 com os dois campos.** `last_purchase` (`id`, `code`, `status`, `receiving`, `date`) na linha e no detalhe, pela origem `source_list_id` (Purchasing 11), e `supplier_names` + `suppliers_count` na linha. Ganha: o frame inteiro. Custa: os fornecedores da linha exigem calcular o fornecedor sugerido de **todos** os insumos de **todas** as listas da página (até 20 × 100 insumos, leituras do `inventory` por página), e o nome de cada um muda com a última compra.
- **C (recomendada) — Revisão da Purchasing 10 só com a última compra.** `last_purchase` (`id`, `code`, `status`, `receiving`, `date`: `placed_at`, ou `created_at` do rascunho) na linha e no detalhe, lida de `purchases` pelo índice `ix_purchases_company_source_list` (já na migração da Purchasing 10): uma consulta agregada a mais, fixa. A coluna "Fornecedores" sai (o detalhe já mostra o fornecedor de cada insumo). Ganha: o dado mais útil do frame, barato e sem regra nova; mantém a decisão 4 (sem **histórico** por lista: só a última). Custa: uma revisão de backend antes da implementação e reabre a decisão leve 8.

Com B, a linha mostra "CP-0041" e "{situação} · {dd/mm}" (situação pelo `PURCHASE_STATUS_BADGES`, "Recebendo" quando `receiving`), "—" sem compra, e os fornecedores por `supplierNamesText` (Purchasing 05: até 3 nomes e "+N"; "Sem fornecedor" com 0). O resumo do detalhe mostra a mesma última compra. O código da compra é link para `compras-compra`. Campos na Purchasing 10 Revisão 2; schema na Purchasing 14 §7.1.

**Sobras e diferenças do desenho** (a spec vence):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Unidades "maço", "cx 4 kg" ("10 maços", "2 cx 4 kg · 16/12", "R$ 2,50/maço") | Exemplos | O sistema só tem `kg`, `g`, `L`, `ml`, `un`; a última compra vem na unidade de exibição (`quantity_display`), nunca em embalagem: "8 kg · 16/12" |
| Breadcrumb com o nome da lista | Título dinâmico | "Lista de compra" (estático, Inventory 48 D5); o nome fica no `h1` |
| "Próxima compra: hoje, 19/12" no detalhe | Forma curta | O texto aprovado completo, com a segunda data |
| Topbar desenhado no frame (sino, usuário) | Casca do frame | O `AppHeader` existente |
| Dados de exemplo (nomes, valores) | Exemplos | Só nos testes, fictícios |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── route.ts                                  # ALTERAR — 'listas' com a lista e o detalhe (§5)
├── constants.ts                              # ALTERAR — textos, selos e opções da situação (§8.1)
├── utils.ts                                  # ALTERAR — textos do calendário e da linha (§8.3)
├── utils.test.ts                             # ALTERAR — casos 1 a 7
├── schemas/
│   ├── purchase-list-filters.schema.ts       # CRIAR — busca, situação e página na URL (§7.1)
│   └── purchase-list-filters.schema.test.ts  # CRIAR — casos 8 a 10
├── composables/
│   ├── usePurchaseListFilters.ts             # CRIAR — filtros na URL
│   ├── usePurchaseLists.ts                   # CRIAR — página da lista
│   └── usePurchaseList.ts                    # CRIAR — o detalhe (e `notFound`)
├── components/
│   ├── PurchaseListsFilters.vue              # CRIAR — busca e situação (§9.1)
│   ├── PurchaseListsTable.vue                # CRIAR — tabela e cartões (§9.2)
│   ├── PurchaseListsTable.test.ts            # CRIAR — casos 11 a 16
│   ├── PurchaseListHeader.vue                # CRIAR — título, selo, calendário e ações do detalhe (§9.3)
│   ├── PurchaseListSummaryCard.vue           # CRIAR — descrição e atualização (§9.4)
│   ├── PurchaseListItemsTable.vue            # CRIAR — insumos da lista, também usada pela 16 (§9.5)
│   └── PurchaseListItemsTable.test.ts        # CRIAR — casos 17 a 22
└── views/
    ├── PurchaseListsView.vue                 # CRIAR — a lista (§9.6)
    ├── PurchaseListsView.test.ts             # CRIAR — casos 23 a 27
    ├── PurchaseListView.vue                  # CRIAR — o detalhe (§9.7)
    └── PurchaseListView.test.ts              # CRIAR — casos 28 a 33
```

README da feature ganha as linhas novas. Fora da feature: `features/inventory/route.test.ts` (ou um `route.test.ts` da feature, se existir) ganha o caso 34.

Conferido no código (2026-12-19): `BaseTable :stacked` com o slot `card` no celular e `BaseTableFooter` com `noun` (`PurchasesTable.vue`, `PurchasesView.vue`); `useSupplierFilters`/`usePurchaseFilters` são o modelo de filtros na URL com `refDebounced` (300 ms); `usePurchase` expõe `notFound` pelo `code` `PURCHASE_NOT_FOUND`; `BaseSectionHeader` com selo à direita no `SupplierItemsSection.vue`; `formatMoney`/`formatDecimal` em `shared/utils/decimal.ts`; `UNIT_LABELS` e `itemMeta(item)` ("SKU · categoria") em `utils.ts` da feature; os dias da semana curtos da Contagem (`stock-count/constants.ts:145`) **não** podem ser importados (uma feature não importa outra): copiados (§8.1).

---

## 5. Rota e navegação

Filhas de `compras` (Purchasing 14 §5.2), antes de `:purchaseId`:

```ts
{
  // Unnamed parent: "Início › Compras › Listas de compra"
  path: 'listas',
  meta: { title: 'Listas de compra' },
  children: [
    { path: '', name: PURCHASE_LISTS_ROUTE_NAME, component: () => import('./views/PurchaseListsView.vue') },
    // Purchasing 16 adds 'nova' here, before ':listId'
    {
      // Unnamed parent: the edit route of Purchasing 16 is its child ("… › Lista de compra › Editar")
      path: ':listId',
      meta: { title: 'Lista de compra' }, // static (Inventory 48 D5)
      children: [
        { path: '', name: PURCHASE_LIST_ROUTE_NAME, component: () => import('./views/PurchaseListView.vue'), props: true },
        // Purchasing 16 adds 'editar'
      ],
    },
  ],
},
```

- Breadcrumb: "Início › Compras › Listas de compra" e "… › Listas de compra › Lista de compra" (rotas-pai com filhos, `_shared/2026-12-12-breadcrumb-needs-nested-routes.md`).
- Títulos da aba: "Listas de compra · RistoApp" e "Lista de compra · RistoApp". `h1`: "Listas de compra" e o nome da lista.
- Quem entra: os `roles` do pai `compras` (admin e estoquista). O cozinheiro cai em `forbidden`.
- Os links para as rotas da Purchasing 16 (Nova lista, Editar lista) e da 17 (Nova compra com `?lista=`) usam os nomes da Purchasing 14; nos testes desta spec, rotas simuladas com esses nomes (a branch só se integra no fim da série, Purchasing 05 D9).

---

## 6. Contrato consumido

| Chamada | Query | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `GET /purchasing/purchase-lists` | `page`, `page_size=20`, `status?`, `search?` (até 120) | `PaginatedResponse[PurchaseListRowOut]` | `FORBIDDEN_ROLE` (403), rede, 5xx, `INVALID_RESPONSE` |
| `GET /purchasing/purchase-lists/{list_id}` | — | `SuccessResponse[PurchaseListDetailOut]` | `PURCHASE_LIST_NOT_FOUND` (404), `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE` |

- A API ordena por nome (sem acento) e devolve `next_dates` e `due_today` calculados no fuso da lista; a tela **não recalcula** nada do calendário aqui.
- Lista Inativa: `next_dates = []` e `due_today = false`.

---

## 7. Schemas

### 7.1. `schemas/purchase-list-filters.schema.ts`

Mesmo desenho de `purchase-filters.schema.ts` (Purchasing 05 §7.2):

```ts
export const purchaseListQuerySchema = z.object({
  situacao: z.enum(['ativas', 'inativas']).optional().catch(undefined),
  busca: z.string().trim().max(PURCHASE_SEARCH_MAX).catch(/* trimmed and cut */).default(''),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})
export function readPurchaseListQuery(query: Record<string, unknown>): PurchaseListFilters
export function toPurchaseListQuery(filters: PurchaseListFilters): Record<string, string> // without the empty ones
export function toPurchaseListParams(filters: PurchaseListFilters, pageSize = PURCHASE_LISTS_PAGE_SIZE): Record<string, string | number>
```

`PurchaseListFilters` vem da Purchasing 14 (`status: 'all' | 'active' | 'inactive'`). De um parâmetro repetido vale o primeiro.

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
/** Copy of stock-count WEEKDAY_SHORT: a feature does not import another. Index 0 = Sunday (Date.getDay()). */
export const WEEKDAY_SHORT = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'] as const
export const FREQUENCY_LABELS = { daily: 'Diária', weekly: 'Semanal', biweekly: 'Quinzenal', monthly: 'Mensal' } as const
export const PURCHASE_LIST_STATUS_BADGES = {
  active: { label: 'Ativa', tone: 'success' },
  inactive: { label: 'Inativa', tone: 'neutral' },
} as const satisfies Record<string, { label: string; tone: BadgeTone }>
export const DUE_TODAY_BADGE = { label: 'Para hoje', tone: 'brand' } as const
export const PURCHASE_LIST_STATUS_FILTER_OPTIONS = [
  { value: 'all', label: 'Todas as situações' },
  { value: 'active', label: 'Ativas' },
  { value: 'inactive', label: 'Inativas' },
] as const
export const LIST_PROBLEM_LABELS = {
  item_inactive: 'Insumo inativo: não entra na compra',
  supplier_unavailable: 'Fornecedor inativo: entra sem fornecedor', // inactive supplier (frame text)
  supplier_unlinked: 'Fornecedor desvinculado: entra sem fornecedor', // proposal: same problem, supplier still active
} as const
export const SUPPLIER_SOURCE_LABELS = {
  last_purchase: 'da última compra',
  lowest_price: 'menor preço vinculado',
  only_link: 'único fornecedor vinculado', // proposal (the frame shows only the first two)
} as const
export const LIST_QUANTITY_HINT = 'A quantidade de cada insumo é informada na hora da compra.'
```

### 8.2. Composables

- `usePurchaseListFilters()`: como `usePurchaseFilters` (sem abas): `filters` de `route.query`, `searchText` com `refDebounced`, `hasActiveFilters`, `applySearch`, `setStatus`, `setPage`, `clear()`. `router.replace`.
- `usePurchaseLists(filters)`: `useQuery` com `purchasingKeys.purchaseLists(filters)`, `placeholderData: keepPreviousData`.
- `usePurchaseList(listId)`: `useQuery` com `purchasingKeys.purchaseList(listId)`; `notFound` quando o erro tem `code === 'PURCHASE_LIST_NOT_FOUND'` (`toApiError`, nunca `instanceof`); sem nova tentativa nesse caso.

### 8.3. `utils.ts` (acréscimos, funções puras)

```ts
frequencyText(list): string
  // "Diária" | "Semanal · Seg, Qua e Sáb" (ISO 1..7 ascending, joined "A, B e C") | "Quinzenal" | "Mensal · dia 5"
nextDateShort(date: string): string // "seg, 21/12" (list column), weekday lower case
nextDatesText(list: { next_dates: string[]; due_today: boolean }): string | null
  // "hoje, sáb 19/12 · depois seg 21/12" | "seg 21/12 · depois qua 23/12" | "seg 21/12" | null without dates
  // "hoje" only for next_dates[0] when due_today (the server's day, never the browser's clock)
listLastPurchaseText(last, unit): string // "9 kg · 16/12" | "Sem compras ainda"
listSupplierText(item): { name: string; detail: string | null }
  // supplier ok: { name, detail: SUPPLIER_SOURCE_LABELS[source] }
  // supplier_unavailable + inactive: { name: 'Sem fornecedor', detail: '{name} está inativo' }
  // supplier_unavailable + active (unlinked): { name: 'Sem fornecedor', detail: '{name} não está mais vinculado' }
  // no supplier: { name: 'Sem fornecedor', detail: null }
listProblemLabel(item): string | null // LIST_PROBLEM_LABELS by problem and supplier.is_active
listsNoun(count): 'lista' | 'listas'
canMakePurchase(list): boolean // at least one item without problem 'item_inactive' (§9.3)
```

As datas `YYYY-MM-DD` são lidas como dia local (meio-dia UTC), sem deslocar pelo fuso do navegador.

---

## 9. Componentes

### 9.1. `PurchaseListsFilters.vue`

`BaseFilterBar` com `BaseInput type="search"` (`Search`, `maxlength` 120, placeholder "Buscar lista por nome", `aria-label` "Buscar lista", `clearable`, `clear-label` "Limpar busca") e `BaseSelect` (`label` "Filtrar por situação", `class="md:w-52"`, `highlighted` fora de "Todas as situações", opções do `PURCHASE_LIST_STATUS_FILTER_OPTIONS`). Emite `applySearch` e `update:status`.

### 9.2. `PurchaseListsTable.vue`

Props: `lists`, `loading`, `busy`, `error`, `hasFilters`, `phone`. Emite `clear-filters`, `retry`, `create`. `BaseTable` dentro do cartão da tela, `caption` "Listas de compra".

| Coluna | Conteúdo |
|--------|----------|
| LISTA | Nome em negrito, link para `PURCHASE_LIST_ROUTE_NAME` (`truncate`, `title`); abaixo, `Repeat` (12 px) + `frequencyText` em cinza |
| PRÓXIMA COMPRA | `due_today` → `BaseBadge` `dot` "Para hoje" (`brand`); Inativa → `BaseBadge` `dot` "Inativa" (`neutral`); senão `nextDateShort(next_dates[0])`; sem data → "—" |
| ÚLTIMA COMPRA | Código (link para a compra) e "{situação} · dd/mm" em cinza; "—" sem compra |
| FORNECEDORES | `supplierNamesText(supplier_names, suppliers_count)`; "Sem fornecedor" em cinza com 0 |
| INSUMOS | `items_count`, à direita, `tabular-nums` |

Sem botões nem menu na linha (decisão 5 do design). **Celular** (`stacked`, slot `card`): nome (link) e o selo da próxima compra na mesma linha; frequência; "Próxima compra: …" (quando não é selo); última compra; fornecedores; "N insumos". Sem rolagem horizontal em 390 px.

### 9.3. `PurchaseListHeader.vue`

Props: `list` (detalhe). Emite nada; navega por `RouterLink custom`.
1. "Voltar para Listas de compra" (secundário, `size="sm"`, `ArrowLeft`) para `PURCHASE_LISTS_ROUTE_NAME`.
2. `h1` com o nome + `BaseBadge` `dot` da situação (`PURCHASE_LIST_STATUS_BADGES`).
3. Linha em cinza: `Repeat` + `frequencyText` e, se houver datas, " · Próxima compra: " + `nextDatesText`. Inativa: só a frequência (o selo já diz a situação).
4. Ações (`w-full sm:w-auto`): "Editar lista" (secundário, `Pencil`) para `PURCHASE_LIST_EDIT_ROUTE_NAME`; "Fazer compra" (primário, `ShoppingCart`) para `PURCHASE_NEW_ROUTE_NAME` com `query: { lista: list.id }`. **Proposta, a aprovar:** "Fazer compra" vale também na lista **Inativa** (a API aceita, decisão leve 5; inativa só sai do calendário); fica desabilitado, com a dica visível "Todos os insumos desta lista estão inativos." abaixo do botão, quando `canMakePurchase` é falso.

### 9.4. `PurchaseListSummaryCard.vue`

`BaseCard` com três blocos separados por divisória vertical (empilhados no celular): **Descrição** (o texto, ou "Sem descrição" em cinza), **Última compra** (código como link, "{situação} · dd/mm/aaaa"; "Nenhuma compra feita com esta lista" sem compra — proposta) e **Atualizada** (`formatDate(updated_at)` e "por {updated_by_name}").

### 9.5. `PurchaseListItemsTable.vue`

Props: `items` (`PurchaseListItem[]`), `removable = false` (a 16 liga), `pendingItemIds = []` (16: insumos incluídos e ainda não salvos). Emite `remove(itemId)` (só com `removable`).

Cabeçalho do cartão: `BaseSectionHeader` com `BaseIconTile` (`List`), título "Insumos da lista" e `BaseBadge` "N insumos". Tabela:

| Coluna | Conteúdo |
|--------|----------|
| INSUMO | Nome; "SKU · categoria" (`itemMeta`); com `problem`, `BaseBadge` `amber` com `AlertTriangle` e `listProblemLabel` |
| FORNECEDOR | `listSupplierText`: nome e, embaixo em cinza, o detalhe |
| ÚLTIMA COMPRA | `listLastPurchaseText` |
| PREÇO DE REFERÊNCIA | À direita: `formatMoney(reference_price)/unidade`; sem preço, `BaseBadge` `amber` "Sem preço" com `AlertTriangle`; com `problem=item_inactive`, "—" |
| (ação) | Só com `removable`: `BaseIconButton` `Trash2`, `label` "Remover {insumo} da lista" |

Rodapé: "N insumos" e `Info` + `LIST_QUANTITY_HINT`. Celular: cartões (nome, aviso, fornecedor, "Última compra: …", "Referência: …", lixeira). Ordem: `position`.

### 9.6. `PurchaseListsView.vue`

`<section aria-labelledby="purchase-lists-title">`. Cabeçalho: "Voltar para Compras" (para `PURCHASES_LIST_ROUTE_NAME`), `h1` "Listas de compra", subtítulo aprovado, botão "Nova lista" (`Plus`) para `PURCHASE_LIST_NEW_ROUTE_NAME`. Cartão com `h2 sr-only` "Lista de listas de compra", `PurchaseListsFilters`, `PurchaseListsTable` e `BaseTableFooter` (`page-size` 20, `noun` `listsNoun`; só com dados e sem erro).

### 9.7. `PurchaseListView.vue`

Props `listId`. Carrega com `usePurchaseList`. Mostra `PurchaseListHeader`, `PurchaseListSummaryCard` e um `BaseCard` com `PurchaseListItemsTable`. Avisos que chegam por `history.state.notice` (gravação e exclusão da 16) aparecem no `useNotice`, como em `PurchaseView`.

### 9.8. Estados sem frame (**proposta, a aprovar pelo usuário**)

| Estado | Mostra |
|--------|--------|
| Lista: carregando (primeira carga) | `BaseTable loading`; filtros já aparecem |
| Lista: trocando de página ou filtro | Linhas esmaecidas e `aria-busy` |
| Lista: erro | `BaseAlert` `danger` com a mensagem do servidor e "Tentar novamente" no lugar das linhas; sem rodapé |
| Lista: vazia, sem filtro | `BaseEmptyState` ícone `ListChecks`, título "Nenhuma lista de compra ainda", texto "Guarde os insumos que você compra sempre e monte a compra a partir da lista." (o subtítulo aprovado), botão "Nova lista" |
| Lista: busca ou situação sem resultado | `BaseEmptyState` título "Nenhuma lista encontrada", texto "Ajuste a busca ou o filtro de situação.", botão secundário "Limpar filtros" |
| Lista: página além do fim | Volta à última página existente |
| Detalhe: carregando | Esqueletos (`BaseSkeleton`) do cabeçalho, do resumo e de 5 linhas |
| Detalhe: `PURCHASE_LIST_NOT_FOUND` | `BaseEmptyState` `SearchX`, título "Lista de compra não encontrada", texto "Ela pode ter sido excluída ou não pertencer a esta empresa.", botão "Voltar para Listas de compra" |
| Detalhe: erro | `BaseAlert` `danger` com a mensagem e "Tentar novamente" |
| Sem permissão (cozinheiro) | Guarda de rota → `forbidden` |
| Celular | Cabeçalho empilhado, botões na largura total; tabelas viram cartões (§9.2, §9.5) |

---

## 10. Ações e erros

| Situação | Código | Tela |
|----------|--------|------|
| Lista inexistente ou de outra empresa | `PURCHASE_LIST_NOT_FOUND` (404) | Estado "não encontrada" (§9.8) |
| Cozinheiro com a tela aberta | `FORBIDDEN_ROLE` (403) | Mensagem do servidor no estado de erro |
| Rede, 5xx, resposta fora do contrato | `NETWORK_ERROR`, `INTERNAL_ERROR`, `INVALID_RESPONSE` | Estado de erro com "Tentar novamente" |

Decisão sempre pelo `code` (`api-contract.md` §5.4). Nenhuma escrita nesta spec.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rotas aninhadas `listas` › `:listId` › `''` | O breadcrumb mostra os níveis "Listas de compra" e "Lista de compra" (rota-pai com filhos) e a 16 pendura `editar` sem mexer aqui |
| D2 | A tela não recalcula o calendário: usa `next_dates` e `due_today` do servidor | Uma regra só (Purchasing 10 §6.4), no fuso da lista; o relógio do navegador não decide "hoje" |
| D3 | "Para hoje" no tom `brand`; Ativa `success`; Inativa `neutral` | Destaque do que fazer hoje com a cor da marca; situação com os tons das outras listas (Contagem, Fornecedores) |
| D4 | Avisos por insumo no tom `amber` com `AlertTriangle` | É aviso, não erro: a compra continua possível (o insumo só fica de fora ou entra sem fornecedor) |
| D5 | Fornecedor desvinculado com texto próprio ("não está mais vinculado") | O `problem` junta inativo e desvinculado; o `is_active` separa os dois, e "está inativo" seria falso para o desvinculado |
| D6 | Colunas "Última compra" e "Fornecedores" na linha e "Última compra" no resumo | Q-F1 B (usuário, 2026-12-19); campos da Purchasing 10 Revisão 2 |
| D7 | Dias da semana copiados da Contagem | Uma feature não importa outra (`frontend-architecture.md`); mesmo precedente da Purchasing 06 D10 |

## 12. Ajustes em outras specs e docs (ao concluir)

- A **Revisão 2 da [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md)** (Q-F1 B, já escrita) precisa estar implementada antes da verificação contra a pilha real.
- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

---

## 13. Critérios de aceite

- [x] `/compras/listas` mostra as listas (nome, frequência, próxima compra ou "Para hoje" ou "Inativa", última compra, fornecedores e insumos) a admin e estoquista; o nome abre o detalhe; sem botões na linha.
- [x] Busca e situação mudam a URL e a lista; recarregar mantém os filtros.
- [x] O detalhe mostra o calendário com "Próxima compra: hoje, sáb 19/12 · depois seg 21/12" (lista Ativa), a descrição, "Atualizada … por …" e, por insumo, fornecedor com a origem, última compra, referência e os avisos.
- [x] "Editar lista" e "Fazer compra" levam às rotas certas (`?lista={id}`); "Fazer compra" desabilitado só quando todos os insumos estão inativos.
- [x] Estados do §9.8; em 390 px, cartões sem rolagem horizontal.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam; `check_harness.py` sem achados.
- [ ] Navegador (skill `verify`, 1280 e 390 px) com a API simulada; pilha real **não verificada** até a Purchasing 10 (backend). **Adiado (2026-12-19):** a tela real quebra até a Purchasing 16 criar as rotas `compras-listas-nova` e `compras-listas-editar` (a branch só se integra no fim da série); a verificação no navegador, já com a pilha real do backend, entra na verificação final da série (roteiro §6).

## 14. Casos de teste

**`utils.test.ts`**
1. `frequencyText`: diária; semanal com `[6, 1, 3]` → "Semanal · Seg, Qua e Sáb"; semanal com um dia; quinzenal; mensal dia 5.
2. `nextDatesText`: `due_today` com duas datas → "hoje, sáb 19/12 · depois seg 21/12"; sem `due_today` → "seg 21/12 · depois qua 23/12"; uma data; `[]` → `null`.
3. `nextDateShort("2026-12-21")` → "seg, 21/12" em qualquer fuso do navegador (teste com `TZ` simulado).
4. `listLastPurchaseText`: "9 kg · 16/12" (`quantity_display` "9.000", unidade `kg`); `null` → "Sem compras ainda".
5. `listSupplierText`: da última compra; menor preço; único vinculado; inativo ("Verde Vivo está inativo"); desvinculado ("… não está mais vinculado"); sem fornecedor.
6. `listProblemLabel`: insumo inativo; fornecedor inativo; fornecedor desvinculado; sem problema → `null`.
7. `canMakePurchase`: um insumo ativo basta; todos inativos → falso.

**`schemas/purchase-list-filters.schema.test.ts`**
8. Query vazia → `all`, busca `''`, página 1; `situacao=inativas` → `inactive`; valor desconhecido → `all`.
9. `pagina=0` → 1; busca acima de 120 caracteres é cortada; repetido vale o primeiro.
10. `toPurchaseListParams`: `all` sem `status`; `active` → `status=active`; `search` só preenchida.

**`components/PurchaseListsTable.test.ts`**
11. Nome como link para `compras-listas-lista` com o `listId`; frequência embaixo.
12. Próxima compra: "Para hoje" (`due_today`), "seg, 21/12", "Inativa"; sem botão nem menu na linha.
13. Insumos à direita.
14. Última compra: código como link e "Concluída · 16/12"; "Recebendo · 18/12"; "—". Fornecedores: "Hortifrúti São José, Ceasa Central"; "A, B, C +2"; "Sem fornecedor".
15. Carregando, erro ("Tentar novamente" emite `retry`), vazio ("Nova lista" emite `create`), sem resultado ("Limpar filtros" emite `clear-filters`).
16. `phone` renderiza cartões com os mesmos dados.

**`components/PurchaseListItemsTable.test.ts`**
17. Linha completa: nome, "SKU · categoria", fornecedor com "da última compra", "9 kg · 16/12", "R$ 5,20/kg".
18. Sem compra: "Sem compras ainda"; fornecedor "menor preço vinculado"; referência nula: selo "Sem preço".
19. `supplier_unavailable` com fornecedor inativo: selo "Fornecedor inativo: entra sem fornecedor", "Sem fornecedor" e "{nome} está inativo"; desvinculado: os textos do desvinculado.
20. `item_inactive`: selo "Insumo inativo: não entra na compra" e referência "—".
21. Rodapé "9 insumos" e a dica da quantidade; selo do cabeçalho "9 insumos".
22. Com `removable`, a lixeira emite `remove` com o id do insumo; sem, não há lixeira.

**`views/PurchaseListsView.test.ts`**
23. Título, subtítulo, "Voltar para Compras" e "Nova lista" levando a `compras-listas-nova`.
24. Digitar na busca (relógio simulado) grava `?busca=` e refaz a consulta; "Limpar busca" remove.
25. Escolher "Inativas" grava `?situacao=inativas`, volta à página 1 e a consulta vai com `status=inactive`.
26. Página além do fim volta à última existente.
27. Erro `FORBIDDEN_ROLE` mostra a mensagem do servidor.

**`views/PurchaseListView.test.ts`**
28. Cabeçalho: nome, selo "Ativa", "Semanal · Seg, Qua e Sáb · Próxima compra: hoje, sáb 19/12 · depois seg 21/12".
29. Lista Inativa: selo "Inativa", só a frequência; "Fazer compra" habilitado.
30. "Editar lista" leva a `compras-listas-editar`; "Fazer compra" leva a `compras-nova` com `?lista={id}`.
31. Todos os insumos inativos: "Fazer compra" desabilitado com a dica visível.
32. Resumo: descrição (ou "Sem descrição"), última compra ("CP-0041", "Concluída · 16/12/2026", ou "Nenhuma compra feita com esta lista") e "Atualizada 15/12/2026 por {nome}".
33. `PURCHASE_LIST_NOT_FOUND` mostra "Lista de compra não encontrada" e o botão de voltar; outro erro mostra "Tentar novamente".

**Rotas (`features/inventory/route.test.ts` ou o teste de rotas da feature)**
34. `/compras/listas` e `/compras/listas/{id}` resolvem para `compras-listas` e `compras-listas-lista`, com os breadcrumbs do §5; o cozinheiro cai em `forbidden`; `/compras/listas` não cai em `:purchaseId`.
