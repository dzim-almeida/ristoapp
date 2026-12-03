# Transactions 05 — Página de Movimentações (`/movimentacoes`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Transactions 03, UI-06 |
| Bloqueia     | Transactions 06, Transactions 07 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 1, 26, 27, 29, 30 a 33; Figma `Movimentações (Light)` (`317-1186`, [`LINKS.md`](../../../docs/transactions/figma/LINKS.md)); padrão da Visão Geral do estoque (Inventory 05) e da Equipe (Team 04) |

> **Revisão 1 (2026-10-13) — implementação:** (1) O selo "Ajuste" usa o tom `info`, como a §9.4 pede (na primeira versão saiu `violet` por uma leitura errada do `BaseBadge`; corrigido no mesmo dia). (2) Card negativo sai "-R$ 1.500,00" (`formatSignedMoney`); o `formatMoney` daria "R$ -1.500,00". (3) Fora da lista: `fixtures.ts` (lançamentos de exemplo para testes e story), `route.test.ts`; `shared/components/BaseDateRangePicker` ganhou a prop `label` (revisão 2 da UI-06), usada pelo filtro de período. (4) "Personalizado" sem as duas datas mostra o calendário e não escreve a URL até o período ser escolhido (a URL sem datas cai em "Hoje", §7.2). (5) A conferência no navegador fica para a verificação final da série (decisão do usuário).

> **Revisão 2 (2026-10-13) — Transactions 07:** 'Estornar' no menu da linha e no rodapé do painel de detalhes, só para admin e em lançamento estornável; o aviso da página passou a ter tom (sucesso ou neutro).

> **Revisão 3 (2026-10-14) — Transactions 10:** saem o `BaseSectionHeader` do histórico (o cartão vira `<section aria-label="Histórico de movimentações">`) e o `ReversalHelpCard` (arquivo removido); cards com os tons do Figma (`success`, `neutral`, `brand`, `neutral`) e grade `@4xl:grid-cols-4`.

> **Revisão (2026-12-03) — Transactions 20:** a página passa a ter as abas "Movimentações | Perdas declaradas" (`?aba=perdas`), o subtítulo novo, os botões "Declarar perda" e "Nova Entrada", os cartões do J01 ("Entradas no mês", "Saídas no mês", "Descartes no mês", "Estornos") e o período padrão "Este mês". Os selos e o filtro de tipo seguem o §6.2 dela (tipos da contagem e da etiqueta; Saída, Perda e Ajuste só no histórico, em tom neutro), e a data da linha é o `effective_at`. Ver [Transactions 20](./SPEC-20-FRONT-RECEIPT-DECLARED-LOSSES-TRANSACTIONS.md).

---

## 1. Objetivo

Trocar a tela provisória de `/movimentacoes` pela página do motor: cards do período, filtros, histórico de movimentações paginado e o painel "Detalhes do lançamento". Só admin e estoquista entram.

## 2. Escopo

**Dentro do escopo**
- Feature `movements` (hoje só `route.ts` e a view provisória): service, schemas, tipos, constantes, composables, componentes e a view.
- `meta.roles` na rota (decisão 32).
- Painel de detalhes (decisão 30) e card "Como realizar um estorno?" (decisão 33).

**Fora do escopo**
- Botão "Nova Movimentação" e o modal: Transactions 06.
- "Estornar" no menu da linha e no painel: Transactions 07.

## 3. Inventário do Figma

| No frame | Na tela | Decisão |
|----------|---------|---------|
| Breadcrumb "Início › Movimentações" | Igual, pelo `meta.title` | — |
| H1 "Movimentações", subtítulo "...em tempo real." | H1 igual; subtítulo **"Acompanhe as entradas, saídas, perdas e ajustes do estoque."** | 33 |
| Botão "Nova Movimentação" | Entra na Transactions 06 | 34 |
| 4 cards com "+12% vs. ontem" | 4 cards sem comparação: "Total de entradas", "Saídas", "Perdas / Desperdício", "Estornos realizados" | 1, 27, 33 |
| Busca "Pesquisar por item, código ou usuário...", "Todos os tipos", "Filtros Avançados" | Busca com o mesmo texto, selects Tipo, Categoria e Período, sem "Filtros Avançados" | 31, 33 |
| Cartão "Histórico de Auditoria" com selo "5 Movimentações Encontradas" | **"Histórico de movimentações"**, contagem "Exibindo N movimentações" na barra de filtros (padrão da Visão Geral) | 33 |
| Colunas ID/Data, Item/Categoria, Tipo, Quantidade, Usuário, Motivo | Mais a coluna Valor e o menu ⋮ | 30 |
| Paginação "Exibindo 1-5 de 124 resultados" | `BasePagination` | — |
| Cards "Como realizar um estorno?" e "Motivos de perda" | Só o primeiro, com texto novo | 33 |
| Sino, rodapé "Servidor Online" | Do layout geral; fora desta tela | 33 |

## 4. Estrutura de arquivos

```
frontend/src/features/movements/
├── route.ts                          # ALTERAR — meta.roles (§8)
├── views/MovementsView.vue           # ALTERAR — substitui o ModuleUnderConstruction (§9.1)
├── components/
│   ├── MovementsSummaryCards.vue     # CRIAR (§9.2)
│   ├── MovementsFilters.vue          # CRIAR (§9.3)
│   ├── MovementsTable.vue            # CRIAR (§9.4)
│   ├── MovementTypeBadge.vue         # CRIAR (§9.4)
│   ├── MovementActionsMenu.vue       # CRIAR (§9.4)
│   ├── MovementDetailsDrawer.vue     # CRIAR (§9.5)
│   └── ReversalHelpCard.vue          # CRIAR (§9.6)
├── composables/
│   ├── useMovementsFilters.ts        # CRIAR — filtros na URL (§7.2)
│   ├── useMovements.ts               # CRIAR — lista (§7.1)
│   ├── useMovementsSummary.ts        # CRIAR — cards (§7.1)
│   └── useCategoryOptions.ts         # CRIAR — opções do filtro de categoria (§7.1)
├── schemas/
│   ├── movement.schema.ts            # CRIAR (§6)
│   └── filters.schema.ts             # CRIAR — leitura e escrita da query da URL (§7.2)
├── service.ts                        # CRIAR (§7.1)
├── types.ts                          # CRIAR
├── constants.ts                      # CRIAR — chaves, rótulos e textos (§9)
└── utils.ts                          # CRIAR — período, formatação (§7.3)
frontend/src/router.test.ts           # ALTERAR — caso 17 do NAV-01 (§12)
```

Testes ao lado dos arquivos (`*.test.ts`) e stories da view (`MovementsView.stories.ts`, admin e estoquista).

**Regra de dependência** (`frontend-architecture` §3.3): a feature `movements` **não importa** nada de `features/inventory`. O que ela precisa do estoque (opções de categoria) vem da API pelo próprio `service.ts`, com schema próprio. Formatação de dinheiro e decimais vem de `@/shared/utils/decimal`. O `formatDateTime` é copiado para `movements/utils.ts` (segunda cópia; o `inventory/SUMMARY.md` já registra a regra de unificar na terceira).

## 5. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /inventory/movements` | Lista (Transactions 03 §4.1) |
| `GET /inventory/movements/summary` | Cards (Transactions 03 §4.2) |
| `GET /inventory/categories/options` | Opções do filtro de categoria (Inventory 01 §4.2) |

Erros tratados: `403 FORBIDDEN_ROLE` (papel mudou durante a sessão: o guard da rota resolve na próxima navegação; a tela mostra o erro genérico); falha de rede ou `5xx` → estado de erro com "Tentar novamente".

## 6. Schemas

```ts
// movement.schema.ts
export const movementTypeSchema = z.enum([
  'initial_balance', 'reversal', 'purchase', 'production_use', 'waste', 'stock_adjustment',
])

const movementRefSchema = z.object({ id: z.string().uuid(), code: z.string() })

export const movementSchema = z.object({
  id: z.string().uuid(),
  code: z.string(),
  created_at: z.string().datetime({ offset: true }),
  movement_type: movementTypeSchema,
  item: z.object({
    id: z.string().uuid(),
    name: z.string(),
    sku: z.string().nullable(),
    category_name: z.string(),
    unit: z.enum(['kg', 'g', 'l', 'ml', 'un']),
  }),
  quantity: decimalTextSchema,
  quantity_unit: z.string(),
  unit_cost: decimalTextSchema.nullable(),
  total_value: decimalTextSchema.nullable(),
  balance_after: decimalTextSchema.nullable(),
  actor_name: z.string(),
  reason: z.string().nullable(),
  notes: z.string().nullable(),
  reversal_of: movementRefSchema.nullable(),
  reversed_by: movementRefSchema.nullable(),
  is_reversible: z.boolean(),
})

export const movementsSummarySchema = z.object({
  purchases_value: decimalTextSchema,
  production_use_value: decimalTextSchema,
  waste_value: decimalTextSchema,
  reversals_count: z.number().int(),
})
```

`decimalTextSchema` é declarado na própria feature (mesma regra do `inventory`: string decimal em ponto fixo, com sinal opcional), sem importar do `inventory`.

## 7. Dados

### 7.1. Service e consultas

```ts
export const movementsKeys = {
  all: ['inventory', 'movements'] as const,
  list: (query: MovementsQuery) => ['inventory', 'movements', 'list', query] as const,
  summary: (period: Period) => ['inventory', 'movements', 'summary', period] as const,
  categoryOptions: ['inventory', 'movements', 'category-options'] as const,
}
```

- As chaves começam com `'inventory'`: uma invalidação de `['inventory']` (Transactions 06, depois de lançar) alcança também as consultas do estoque, e o estoque não precisa conhecer esta feature.
- `service.listMovements(query)`, `service.getSummary(period)`, `service.listCategoryOptions()`: uma função por endpoint, resposta validada com `paginatedEnvelope`/`successEnvelope` (`shared/api/envelope.ts`).
- `useMovements(filters)` e `useMovementsSummary(period)` com `useQuery` e `placeholderData: keepPreviousData` na lista (a tabela não pisca ao paginar), como `useInventoryItems`.

### 7.2. Filtros na URL (`useMovementsFilters`)

| Parâmetro | Valores | Padrão |
|-----------|---------|--------|
| `busca` | texto até 120 | vazio |
| `tipo` | `entrada`, `saida`, `perda`, `ajuste`, `estorno`, `saldo-inicial` | todos |
| `categoria` | UUID | todas |
| `periodo` | `hoje`, `7-dias`, `mes`, `personalizado` | `hoje` |
| `de`, `ate` | `YYYY-MM-DD` (só com `personalizado`; sem os dois, cai em `hoje`) | — |
| `pagina` | inteiro ≥ 1 | 1 |

Mesmo funcionamento do `useInventoryFilters`: `router.replace`, busca com debounce de 300 ms, voltar e avançar do navegador seguem a URL, valor inválido na URL cai no padrão, mudar qualquer filtro volta à página 1. "Limpar filtros" volta tudo ao padrão (inclusive o período para "Hoje").

### 7.3. Período em instantes (`utils.periodRange`)

`periodRange(period, now)` devolve `{ createdFrom, createdTo }` em ISO 8601 (`toISOString()`, UTC), no **fuso do navegador** (decisão 26), com fim exclusivo (Transactions 03 D1):

| Período | `createdFrom` | `createdTo` |
|---------|---------------|-------------|
| Hoje | 00:00 de hoje | 00:00 de amanhã |
| Últimos 7 dias | 00:00 de 6 dias atrás | 00:00 de amanhã |
| Este mês | 00:00 do dia 1 | 00:00 de amanhã |
| Personalizado | 00:00 de `de` | 00:00 do dia seguinte a `ate` |

A lista e os cards usam o mesmo período.

## 8. Rota e navegação

```ts
meta: { title: 'Movimentações', nav: { icon: ArrowLeftRight, order: 30 }, roles: ['admin', 'stockist'] },
```

O menu lateral já esconde rotas com `roles` de quem não tem o papel (`useNavigation`, Team 04 §5.3); o guard de rota leva o cozinheiro que digitar a URL para a página de acesso negado já existente (Spec 12).

## 9. Componentes

### 9.1. `MovementsView`

Ordem: cabeçalho (sobretítulo, H1, subtítulo) → `MovementsSummaryCards` → `MovementsFilters` → cartão com `BaseSectionHeader` (ícone `History`, "Histórico de movimentações", "Registro em ordem cronológica de todos os lançamentos do estoque."), `MovementsTable` e `BasePagination` → `ReversalHelpCard` → `MovementDetailsDrawer` (aberto pela linha). Sobretítulo: **"Módulo de suprimentos"**, como a Visão Geral.

### 9.2. `MovementsSummaryCards`

Quatro `BaseStatCard` numa linha (`@xl:grid-cols-4`, uma coluna no celular):

| Rótulo | Valor | Ícone (`@lucide/vue`) | `tone` |
|--------|-------|-----------------------|--------|
| Total de entradas | `formatMoney(purchases_value)` | `ArrowDownLeft` | `neutral` |
| Saídas | `formatMoney(production_use_value)` | `ArrowUpRight` | `neutral` |
| Perdas / Desperdício | `formatMoney(waste_value)` | `TrendingDown` | `brand` |
| Estornos realizados | "1 estorno" / "N estornos" | `RefreshCcw` | `amber` |

Valor negativo sai com o sinal ("-R$ 1.500,00"), sem tratamento especial (Transactions 03 D5). Carregando: `loading` dos cards.

### 9.3. `MovementsFilters`

Busca (`BaseInput` tipo `search`, placeholder "Pesquisar por item, código ou usuário...", botão X, selo "Filtro ativo" como na Visão Geral); `BaseSelect` "Tipo" ("Todos os tipos", "Entrada", "Saída", "Perda", "Ajuste", "Estorno", "Saldo inicial"); `BaseSelect` "Categoria" ("Todas as categorias" + opções); `BaseSelect` "Período" ("Hoje", "Últimos 7 dias", "Este mês", "Personalizado"); com "Personalizado", `BaseDateRangePicker` ao lado (`max` = hoje). Contagem "Exibindo **N** movimentações" (`aria-live="polite"`; "movimentação" no singular). Filtros em uso ficam destacados (`highlighted` do `BaseSelect`).

### 9.4. `MovementsTable`, `MovementTypeBadge` e `MovementActionsMenu`

`BaseTable` sem borda própria, dentro do cartão:

| Coluna | Conteúdo |
|--------|----------|
| Código / Data | `MV-3F2A9C1B` (`text-primary font-semibold`) e, embaixo, "24/05/2024 14:32" (`text-xs text-text-muted`) |
| Insumo / Categoria | Nome (`font-semibold`) e categoria embaixo |
| Tipo | `MovementTypeBadge`; o original estornado ganha um segundo selo "Estornado" (`neutral`) |
| Quantidade | "+15 kg" (`text-success-text`) ou "-2,45 kg" (`text-danger-text`), com `quantity` e `quantity_unit`, alinhada à direita |
| Valor | `formatMoney` do valor absoluto de `total_value` e, embaixo, "R$ 100,00 / kg" (`unit_cost` e `quantity_unit`); "—" sem valor |
| Usuário | `BaseAvatar` com iniciais e o `actor_name` |
| Motivo | Cortado em uma linha; completo no `title`; "—" sem motivo |
| ⋮ | `MovementActionsMenu` (`BaseDropdownMenu`) com "Ver detalhes" |

`MovementTypeBadge`:

| Tipo | Texto | `tone` |
|------|-------|--------|
| `purchase` | Entrada | `success` |
| `production_use` | Saída | `neutral` |
| `waste` | Perda | `danger` |
| `stock_adjustment` | Ajuste | `info` |
| `reversal` | Estorno | `amber` |
| `initial_balance` | Saldo inicial | `brand` |

Estados: carregando → `BaseSkeleton` nas linhas; vazio sem filtros → `BaseEmptyState` "Nenhuma movimentação neste período."; vazio com filtros → "Nenhuma movimentação encontrada com esses filtros." e botão "Limpar filtros"; erro → "Não foi possível carregar as movimentações." e "Tentar novamente".

### 9.5. `MovementDetailsDrawer`

`BaseDrawer` `variant="panel"` (UI-06), `title` "Detalhes do lançamento", `description` "MV-3F2A9C1B · 24/05/2024 14:32". Corpo: lista de definição com Tipo (selo), Insumo ("Filé mignon · PROD-0012"), Categoria, Quantidade, Custo unitário, Valor total, Saldo depois ("—" quando `null`), Lançado por, Motivo, Observações ("—" quando vazio), e, quando houver, "Estorno de: MV-…" ou "Estornado por: MV-…". Rodapé: botão "Fechar" (`secondary`). O painel usa os dados da própria linha (não há rota de detalhe).

### 9.6. `ReversalHelpCard`

`BaseCard` com `BaseIconTile` (`RefreshCcw`, `amber`), título **"Como realizar um estorno?"** e o texto: **"Lançou algo errado? Um administrador pode estornar o lançamento pelo menu da linha. O original continua no histórico e um lançamento contrário corrige o saldo."**

## 10. Ações e erros

| Situação | Na tela |
|----------|---------|
| Falha da lista | Estado de erro da tabela com "Tentar novamente" (refaz a consulta) |
| Falha dos cards | Cards com "—" e a lista continua funcionando |
| Falha das opções de categoria | Select de categoria só com "Todas as categorias" |

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Chaves de consulta começando com `'inventory'` | Uma invalidação alcança estoque e movimentações sem uma feature importar a outra |
| D2 | Contagem na barra de filtros, não selo no cartão | Mesmo padrão da Visão Geral e da Equipe (decisão 26 do `inventory`) |
| D3 | Valor absoluto na coluna Valor | O sinal e a cor já estão na quantidade; dois sinais por linha poluem |
| D4 | Painel de detalhes com os dados da linha | Não há `GET /movements/{id}`; a linha já traz tudo (Transactions 02 §5.2) |
| D5 | Cópia do `formatDateTime` na feature | Regra de dependência entre features; unificação na terceira cópia (`inventory/SUMMARY.md`) |

## 12. Ajustes em outras specs e testes existentes

- **`router.test.ts`, caso 17 do NAV-01** ("marks the open module in the sidebar and in the breadcrumb"): abre `/movimentacoes` e espera o H1 provisório "Movimentações em desenvolvimento". Passa a abrir `/compras` (ainda provisória) e esperar "Compras" no menu, "Início › Compras" no breadcrumb e "Compras em desenvolvimento" no H1.
- `MainLayout.test.ts` declara a rota `movimentacoes` num router próprio de teste: não muda.
- NAV-01: "Revisão N (data) — Transactions 05: `/movimentacoes` deixou de ser provisória e ganhou `roles` admin e estoquista; o caso 17 passou a usar `/compras`."

## 13. Critérios de aceite

- [x] Cozinheiro não vê "Movimentações" no menu e, pela URL, cai na página de acesso negado.
- [x] Cards, filtros (na URL), lista paginada e painel de detalhes conforme as §7 e §9; período padrão "Hoje".
- [x] Nada importado de `features/inventory` (`grep "@/features/inventory" features/movements` vazio).
- [x] `vue-tsc --noEmit`, `npm run lint` e a suíte do frontend verdes. Axe da story: **na verificação final.**
- [x] Conferido no navegador (skill `verify`) com admin, estoquista e cozinheiro. **Feito na verificação final (V8 a V10, 2026-10-13).**

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `route.test.ts` | Rota `movimentacoes` | `meta.roles` = `['admin', 'stockist']` |
| 02 | `utils.test.ts` | `periodRange('hoje', 13/10/2026 15:00 local)` | De 13/10 00:00 a 14/10 00:00 locais, em ISO UTC |
| 03 | `utils.test.ts` | "Últimos 7 dias", "Este mês" e "Personalizado" 01/10–13/10 | Limites da §7.3; fim exclusivo |
| 04 | `schemas/filters.schema.test.ts` | Query `?tipo=perda&periodo=personalizado&de=2026-10-01&ate=2026-10-13&pagina=2` | Filtros lidos; `tipo=xpto` e `pagina=0` caem no padrão; `personalizado` sem datas cai em `hoje` |
| 05 | `schemas/movement.schema.test.ts` | Lançamento da Transactions 02 §4.2 | Aceito; com `balance_after` `null` e `reversal_of` preenchido, aceito |
| 06 | `composables/useMovementsFilters.test.ts` | Digitar na busca | URL muda depois de 300 ms com `router.replace`, página volta a 1 |
| 07 | `composables/useMovementsFilters.test.ts` | "Limpar filtros" | Query vazia (período "Hoje") |
| 08 | `components/MovementsSummaryCards.test.ts` | Resumo `1500.00`, `899.00`, `50.00`, `12` | "R$ 1.500,00", "R$ 899,00", "R$ 50,00", "12 estornos"; com `1`, "1 estorno"; negativo com sinal |
| 09 | `components/MovementsTable.test.ts` | Linha de Entrada e de Saída | Código, data, selo, "+15 kg" verde, "-10 kg" vermelho, valor absoluto e custo por unidade |
| 10 | `components/MovementsTable.test.ts` | Linha estornada | Selo do tipo e selo "Estornado" |
| 11 | `components/MovementsTable.test.ts` | Motivo `null` e longo | "—"; texto completo no `title` |
| 12 | `components/MovementTypeBadge.test.ts` | Os seis tipos | Textos e tons da §9.4 |
| 13 | `components/MovementDetailsDrawer.test.ts` | Abrir com um estorno | Título, descrição com código e data, "Estorno de: MV-…", "Saldo depois"; com `balance_after` `null`, "—" |
| 14 | `views/MovementsView.test.ts` | Montagem com service mockado | Cards, contagem "Exibindo 2 movimentações", duas linhas, card "Como realizar um estorno?" |
| 15 | `views/MovementsView.test.ts` | Lista vazia sem filtros; com filtros | "Nenhuma movimentação neste período."; "Nenhuma movimentação encontrada com esses filtros." com "Limpar filtros" |
| 16 | `views/MovementsView.test.ts` | Erro da lista e "Tentar novamente" | Estado de erro; nova chamada ao service |
| 17 | `views/MovementsView.test.ts` | Período "Personalizado" | `BaseDateRangePicker` aparece; escolher o período grava `de` e `ate` na URL |
| 18 | `router.test.ts` | Caso 17 do NAV-01 atualizado (§12) | Passa com `/compras` |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).
