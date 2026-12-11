# Production 04 — Menu, rotas e Visão Geral de Produção

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 03 |
| Bloqueia     | Inventory 15, Transactions 12, Production 05, Production 06 |
| Referência   | [Acordo](../../../docs/production/ACORDO.md) decisões 8, 14, 16, 17, 18, 29, 30, 31, 32 e 33; Figma `Visão Geral de Produção` (`480-538`), em [`figma/LINKS.md`](../../../docs/production/figma/LINKS.md); padrão das tabelas da [Tech-spec 06](../../tech-spec/completed/SPEC-06-FRONT-DASHBOARD-TECH-SPEC.md) (revisão 2) e da Visão Geral de Estoque |

> **Revisão 1 (2026-10-29) — implementação e conferência visual:** (1) **Fonte visual:** plano B da skill `design` (o Figma MCP estava sem autenticação): `Visão Geral de Produção - RistoApp.svg` renderizado a 1280 × 1327 e comparado com a tela real a 1280 px, com dados criados pela API local. Ajustes pelo SVG: reticências horizontais no menu da linha, ícone de check no "Concluída", nome da ficha em peso médio e os números do rodapé em negrito ("Exibindo **1** a **4** de **4** ordens"). (2) **Divergência justificada:** o ponto da OP pendente usa o token `amber` (`#B45309`, o mesmo do selo), e não o `#F59E0B` do Figma, que só existe como token do medidor de senha (`--rs-strength-fair`); criar um token novo pede combinação (skill `design` §1.5). (3) A 768 px a página rola na horizontal, mas isso vem do layout e já acontece na Visão Geral de Fichas Técnicas (175 px); nenhum elemento desta tela passa da largura, e a 375 px só a tabela rola dentro do contêiner. (4) axe-core (WCAG A/AA e boas práticas) rodado na tela real: nenhuma violação. (5) Fora da lista: `features/recipes/route.test.ts` — o caso 03 de lá esperava "Movimentações" logo depois de "Fichas Técnicas" e agora espera "Produções" no meio (decisão 29); `fixtures.ts` tem `PRODUCTION_TEST_ROUTES`; `utils.ts` ganhou `readProductionNotice` e `percentBelow`; os testes dos schemas ficaram em `order.schema.test.ts` e `filters.schema.test.ts`, e os cards em `OrdersTable.test.ts`; `.claude/launch.json` ganhou a configuração `frontend-api` (o Vite do host com `VITE_API_BASE_URL=http://localhost:8000`, sem editar o `.env`). (6) `formatDateTime` é a terceira cópia (estoque, movimentações, produção): fica a unificação em `shared/` sugerida na Transactions 05 D5.

> **Revisão 2 (2026-10-30) — filtros de período e categoria (pedido do usuário; revoga em parte a decisão 32):** a barra da Visão Geral segue a das Movimentações: "Filtrar por categoria" (categorias de fichas, `GET /recipes/categories/options`) e "Filtrar por período" com Todo o período (padrão, para não esconder OPs pendentes de dias anteriores), Hoje, Últimos 7 dias, Este mês e Personalizado (calendário de intervalo). URL: `categoria`, `periodo`, `de`, `ate`; Personalizado sem os dois dias, ou invertido, volta a Todo o período. O período é o da abertura, no fuso do navegador (`periodRange`, cópia do das Movimentações). Os cards continuam sendo os de hoje. Vazio filtrado: "Ajuste a busca ou os filtros.".

---

## 1. Objetivo

Criar a feature `production` no frontend: item "Produções" no menu, as três rotas do módulo e a **Visão Geral de Produção** em `/producao`, com cards, busca, filtro de status, tabela das OPs (previsto, rendido, selos, autor), menu da linha e paginação.

## 2. Escopo

**Dentro do escopo:** `route.ts` com as três rotas, registro no `router.ts`, service e schemas da lista e dos cards, view, cards, filtros, tabela, menu da linha, aviso trazido da Nova Produção. As telas Nova Produção e detalhe entram como a tela provisória `ModuleUnderConstruction` até as Production 05 e 06.

**Fora do escopo:** Nova Produção (Production 05); detalhe e diálogos (Production 06); filtros de período, usuário e ficha (decisão 32).

## 3. Inventário: o que o Figma mostra

| Elemento | Nesta spec |
|----------|------------|
| Menu "Produções" com ícone de panela entre "Ficha Técnica" e "Movimentações" | Item "Produções" (`CookingPot` do lucide), `order: 27`, todos os papéis (decisões 29 e 30) |
| Breadcrumb "Início › Produção" | "Início › Produções" (decisão 29: o app usa um só `meta.title`) |
| Título "Visão Geral de Produção" | `h1` |
| Subtítulo "Gerencie suas preparações, acompanhe os lotes e mantenha a rastreabilidade da cozinha." | "Gerencie suas preparações, acompanhe as ordens de produção e mantenha a rastreabilidade da cozinha." (lote fora, acordo §7) |
| Botão "+ Nova Produção" | Mantido, todos os papéis → `/producao/nova` |
| Cards "ORDENS PENDENTES" (relógio âmbar), "CONCLUÍDAS HOJE" (check verde), "ORDENS CANCELADAS" (X vermelho) | `BaseStatCard` × 3: "Ordens pendentes", "Concluídas hoje", "Canceladas hoje" (decisão 31), tons `amber`, `success`, `brand` |
| Busca "Pesquisar preparo, código ou lote..." | "Pesquisar preparo ou código..." (lote fora), com o X |
| "Status: Todos" e botão de funil | Select "Todos os status" · Pendentes · Concluídas · Canceladas; o funil sai (decisão 32) |
| Colunas "CÓDIGO OP", "FICHA TÉCNICA" (ponto colorido), "QTD PREVISTA", "STATUS", "AÇÕES" | "Código / Data", "Ficha técnica", "Previsto", "Rendido", "Status", "Usuário", ações (decisão 32; §9.4) |
| Código "#OP-2026-084" em vermelho, repetido em duas linhas | Código como a API manda ("OP-2026-084", sem `#`, D2), um por linha (decisão 2) |
| Quantidade em fonte mono com ponto ("15.0 L") | Vírgula e sem zeros à direita ("15 L", "0,75 kg"), como o resto do app (V8) |
| Selos "Pendente" (âmbar, relógio) e "Concluído" (verde, check) | "Pendente", "Concluída", "Cancelada" (decisão 30) + "Com perda" e "Rendimento baixo" |
| Rodapé "Exibindo 1 a 6 de 18 ordens cadastradas (Pendentes priorizadas)" e paginação | Mantido, com o `BasePagination` |
| Rodapé "RISTOAPP MANAGEMENT SYSTEM © 2026 — INDUSTRIAL PERFORMANCE CORE · SERVIDOR ONLINE" | Sobra de design (não existe no `MainLayout`) |

Medidas finas pelo Figma MCP na implementação (skill `design` §1.2); o cartão da tabela segue a Visão Geral de Fichas Técnicas (Tech-spec 06 revisão 2), já conferida.

## 4. Estrutura de arquivos

```
frontend/src/features/production/
├── route.ts                          # CRIAR — três rotas (§5)
├── constants.ts                      # CRIAR — productionKeys, tamanhos, rótulos e tons
├── types.ts                          # CRIAR — z.infer dos schemas
├── utils.ts                          # CRIAR — formatQuantity, openedFor, dayPeriod
├── service.ts                        # CRIAR — listOrders, getSummary
├── schemas/order.schema.ts           # CRIAR — item da lista e cards (§7.1)
├── schemas/filters.schema.ts         # CRIAR — filtros na URL (§7.2)
├── composables/
│   ├── useOrdersFilters.ts · useOrders.ts · useOrdersSummary.ts
├── components/
│   ├── order-status-presentation.ts  # CRIAR — rótulo, tom e ícone de cada status e selo
│   ├── OrdersSummaryCards.vue · OrdersFilters.vue · OrdersTable.vue
│   ├── OrderStatusBadge.vue · OrderActionsMenu.vue
└── views/
    ├── ProductionView.vue            # CRIAR
    └── NewProductionView.vue, OrderDetailView.vue  # CRIAR — só o ModuleUnderConstruction, como a DashboardView (trocadas nas Production 05 e 06)
frontend/src/router.ts                # ALTERAR — ...productionRoutes depois de ...recipesRoutes
```

Testes ao lado; story `ProductionView.stories.ts` com admin e cozinheiro (fixtures em `fixtures.ts`). A feature não importa outras features (lê da sessão só nome e papel, como `movements`).

## 5. Rota e navegação

```ts
export const PRODUCTION_ROUTE_NAME = 'producao'
export const PRODUCTION_OVERVIEW_ROUTE_NAME = 'producao-visao-geral'
export const NEW_PRODUCTION_ROUTE_NAME = 'producao-nova'
export const ORDER_ROUTE_NAME = 'producao-ordem'

export const productionRoutes: RouteRecordRaw[] = [
  {
    path: 'producao',
    name: PRODUCTION_ROUTE_NAME,
    redirect: { name: PRODUCTION_OVERVIEW_ROUTE_NAME },
    // Between Fichas Técnicas (25) and Movimentações (30), as the Figma sidebar (decision 29)
    meta: { title: 'Produções', nav: { icon: CookingPot, order: 27 } },
    children: [
      { path: '', name: PRODUCTION_OVERVIEW_ROUTE_NAME, component: () => import('./views/ProductionView.vue') },
      // Before ':orderId'. Placeholder views until Production 05 and 06
      { path: 'nova', name: NEW_PRODUCTION_ROUTE_NAME, component: () => import('./views/NewProductionView.vue'), meta: { title: 'Nova Produção' } },
      { path: ':orderId', name: ORDER_ROUTE_NAME, component: () => import('./views/OrderDetailView.vue'), props: true, meta: { title: 'Ordem de Produção' } },
    ],
  },
]
```

Sem `roles`: todos os papéis (decisão 17). Os nomes `producao-ordem` e `producao-nova` são os que o estoque e as movimentações usam como texto (Inventory 15, Transactions 12).

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /production/orders?page&page_size&search&status` | Tabela | Production 03 §4 |
| `GET /production/orders/summary?day_from&day_to` | Cards | Production 03 §4 |

Erros: `422` (mensagem no alerta de carga). Nenhum `403`: todos os papéis leem.

## 7. Schemas

### 7.1. Respostas

`orderListItemSchema` com os campos de `OrderListOut` (Production 03 §5): `status: z.enum(['pending', 'completed', 'cancelled'])`, `cancel_kind: z.enum(['unused', 'loss']).nullable()`, `unit: z.enum(['kg', 'l', 'un'])`, decimais por `decimalTextSchema`, `recipe: { id, code, name, category_name }`. `ordersSummarySchema` com os três inteiros.

### 7.2. Filtros na URL

| Filtro | Parâmetro | Valores | Inválido |
|--------|-----------|---------|----------|
| Busca | `busca` | texto até 120 | Cortado |
| Status | `status` | `pendentes` · `concluidas` · `canceladas`; ausente = todos | Ignorado |
| Página | `pagina` | inteiro ≥ 1 | 1 |

## 8. Dados

- `productionKeys`: `all: ['production']`, `list(filters)`, `summary(day)`, `order(id)`, `preview(selection)`. Depois de abrir, concluir ou cancelar: invalidar `['production']` e `['inventory']` (reservas e saldos mudam; o `movements` também começa com `'inventory'`).
- `useOrdersFilters`: mesmo comportamento do `useRecipesFilters` (300 ms na busca, select na hora, `replace`, página 1).
- `useOrders`: `keepPreviousData`; página além do fim volta para a última.
- `useOrdersSummary`: dia local de hoje (`dayPeriod(new Date())` → início do dia e início do dia seguinte com o fuso do navegador, F13), recalculado ao montar.
- `formatQuantity(value, unit)` com `formatDecimal` de `shared/utils/decimal.ts` e o rótulo ("L" para litros).
- `openedFor(createdAt, now)`: "aberta agora" (< 1 h), "aberta há 1 h", "aberta há 5 h" (< 24 h), "aberta há 1 dia", "aberta há 3 dias".

## 9. Componentes

### 9.1. Página — `ProductionView.vue`

Cabeçalho (título, subtítulo, botão "Nova Produção"), aviso trazido da Nova Produção, cards e o cartão da tabela (barra de filtros, tabela, rodapé com a contagem e a paginação). O aviso vem em `history.state.productionNotice` (lido uma vez e removido, padrão do `inventoryNotice`) e some em 6 s (`NOTICE_MS` igual ao do estoque).

### 9.2. Cards — `OrdersSummaryCards.vue`

| Card | Valor | Ícone · tom |
|------|-------|-------------|
| "Ordens pendentes" | `pending_count` | `Clock` · `amber` |
| "Concluídas hoje" | `completed_count` | `CircleCheck` · `success` |
| "Canceladas hoje" | `cancelled_count` | `CircleX` · `brand` |

Erro de carga: "—" nos três.

### 9.3. Filtros — `OrdersFilters.vue`

Busca e `BaseSelect` de status (`highlighted` em uso), contagem "Exibindo N ordens" à direita, como a barra das fichas.

### 9.4. Tabela — `OrdersTable.vue`

| Coluna | Conteúdo |
|--------|----------|
| Código / Data | `code` em fonte mono, cor primária, link para a OP; data e hora abaixo (`formatDateTime`) |
| Ficha técnica | Ponto colorido pelo status (âmbar, verde, cinza) + nome; categoria abaixo, em cinza |
| Previsto | `planned_quantity` com a unidade |
| Rendido | `actual_quantity` com a unidade; "—" quando nulo |
| Status | `OrderStatusBadge`; na pendente, `openedFor` abaixo; selos "Com perda" (`danger`) e "Rendimento baixo" (`amber`, com a dica "Rendeu {Δ}% abaixo do previsto") ao lado |
| Usuário | `BaseAvatar` + `author_name`, como Movimentações |
| ⋯ | `OrderActionsMenu` |

Cancelada: linha atenuada (`rowMuted`), como o insumo inativo.

### 9.5. Menu da linha — `OrderActionsMenu.vue`

"Ver detalhes" (todas). Na pendente, também "Concluir produção" e "Cancelar produção": levam ao detalhe com `query.acao=concluir|cancelar`, que abre o diálogo (Production 06, D3).

### 9.6. Estados

| Estado | Tela |
|--------|------|
| Carregando | Esqueleto na tabela e nos cards |
| Nenhuma OP na empresa | "Nenhuma ordem de produção ainda." e o botão "Nova Produção" |
| Filtros sem resultado | "Nenhuma ordem encontrada com esses filtros." e "Limpar filtros" |
| Erro de carga | `BaseAlert` "Não foi possível carregar as ordens de produção." com "Tentar de novo" |

## 10. Ações e erros

Nenhuma escrita nesta spec.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As três rotas nascem aqui, duas com a tela provisória | O estoque e as movimentações ligam para `producao-ordem` (Inventory 15, Transactions 12), e um `RouterLink` para nome inexistente quebra a tela |
| D2 | Código sem `#` | É o código da API, o que a busca e as movimentações usam; o `MV-` também aparece sem `#` |
| D3 | "Concluir" e "Cancelar" do menu abrem o detalhe com o diálogo | Um lugar só para os diálogos (Production 06); o cozinheiro confere os insumos antes de concluir |
| D4 | Ponto colorido da ficha pelo status | É o que o Figma faz (âmbar na pendente, verde na concluída); a cancelada fica cinza |

## 12. Critérios de aceite

- [ ] "Produções" no menu entre Fichas Técnicas e Movimentações, para os três papéis.
- [ ] Visão Geral conforme a §3, conferida lado a lado com o frame `480-538` a 1280 px (skill `design` §3), divergências justificadas.
- [ ] Filtros na URL; pendentes primeiro; previsto, rendido, selos e autor na tabela.
- [ ] Cards do dia local.
- [ ] Casos da §13, `vue-tsc`, `lint`, suíte do frontend e story sem violações do axe.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `order.schema.test.ts` | Item concluído, pendente e cancelado com perda | Aceitos |
| 02 | `filters.schema.test.ts` | `readOrdersQuery({ status: 'x', pagina: '0' })` | `status: null`, `page: 1` |
| 03 | `useOrdersFilters.test.ts` | `setStatus('completed')` com `pagina=3` | URL `status=concluidas`, sem `pagina` |
| 04 | `utils.test.ts` | `openedFor` com 10 min, 2 h, 26 h e 3 dias | "aberta agora", "aberta há 2 h", "aberta há 1 dia", "aberta há 3 dias" |
| 05 | idem | `dayPeriod(29/10/2026 15h, −03:00)` | `day_from` 2026-10-29T00:00−03:00, `day_to` 2026-10-30T00:00−03:00 |
| 06 | idem | `formatQuantity('0.750', 'kg')`, `('15.000', 'l')` | "0,75 kg", "15 L" |
| 07 | `OrdersTable.test.ts` | Pendente | Selo "Pendente", "aberta há…", "—" em Rendido, menu com três ações |
| 08 | idem | Concluída com `low_yield` | "Concluída" + "Rendimento baixo"; Rendido preenchido |
| 09 | idem | Cancelada com perda | "Cancelada" + "Com perda"; linha atenuada; menu só "Ver detalhes" |
| 10 | `OrdersSummaryCards.test.ts` | Resumo 4/14/2 e erro | Valores; "—" nos três |
| 11 | `ProductionView.test.ts` | Cozinheiro | Botão "Nova Produção" visível; mesma tabela |
| 12 | idem | `history.state.productionNotice` | Aviso exibido e removido do `state` |
| 13 | idem | Empresa sem OPs; filtro sem resultado; erro | Os estados da §9.6 |
| 14 | `router.test.ts` | Itens do menu | "Produções" entre "Fichas Técnicas" e "Movimentações" |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

> **Revisão 3 (2026-12-04) — Production 21:** a Visão Geral passa a ter quatro cartões (Ordens pendentes, Concluídas hoje, Vencem em 24 h, Vencidos com saldo; os dois de validade levam aos lotes filtrados), a faixa "Validade a revisar" do admin com a gaveta, o botão "Ler etiqueta" (app com o host da ponte) e a tabela sem o selo de separação. Os alertas de lotes (`ProductionAlerts`) viraram `ExpiryReviewBanner`.
