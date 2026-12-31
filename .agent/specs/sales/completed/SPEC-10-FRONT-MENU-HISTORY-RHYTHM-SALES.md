# Sales 10 — Menu, rotas, histórico e ritmo (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 08, Sales 09, Transactions 17 |
| Bloqueia     | Sales 11, Sales 13 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 2, 30, 33 e 34; Figma "Histórico de Vendas (Light)" (`640:2`) e "Ritmo de Lançamento - Diálogo (Light)" (`663:558`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`, em [`figma/LINKS.md`](../../../docs/sales/figma/LINKS.md); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.9; skill `design` |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** o histórico é refeito ([Sales 41](../SPEC-41-FRONT-HISTORY-SALES.md)): dias faltantes, cartões num recorte só, cartões no celular, "Frequência" no lugar de "Ritmo" e cores neutras no diálogo (revê a Revisão 4).

> **Revisão 1 (2026-11-19) — implementação e decisões do usuário:** (1) **Rodapé:** o frame `640:2` tem dois **cartões** de orientação com o texto visível, não links; o usuário mandou ignorar os diálogos: `components/SalesGuidanceCards.vue` reproduz os cartões e o `HelpDialog` (§9.6, D5) **não existe** (a Sales 15 decide o "Como funciona" dela). (2) **`shared` aprovado:** `BaseStatCard` ganhou `caption` e `BaseOptionCard` o espaço `badge` ("Avisa depois de N dias"), com testes e stories (revisões na UI-07 e na UI-04). (3) O lembrete usa o `BaseAlert` `warning` com o botão no corpo (o espaço `actions` chega na UI-14); `PostingReminder` emite `post` e a página navega. (4) A linha não é clicável inteira (o `BaseTable` não tem clique de linha): o código é link e o menu da linha tem "Ver lançamento", só com a rota registrada (D4); "Novo Lançamento" também só aparece com a rota da Sales 11. (5) O ritmo vem do `GET /status`; `useSalesSettings` só grava e invalida `status` e `settings`; o cartão de consumo segue o período do filtro (`GET /postings/summary?confirmed_from=`). (6) Diferenças de aparência pelo padrão do sistema, a aprovar nas capturas: botão "Ritmo" `secondary`, ícone do lembrete sem quadro, avatar de 32 px, rádio à direita, campos de 16 px; busca de 240 px. (7) Fora da lista: `shared/components/BaseStatCard/*`, `BaseOptionCardGroup/BaseOptionCard.vue` (e testes e stories, aprovados), `src/router.test.ts` (o menu ganha "Vendas": nove módulos). (8) Verificado: axe sem violações nas stories Padrão, Vazio e Atrasado; capturas em 1280, 1440 e 390 px sem rolagem horizontal. (9) Revisão `code-review`: aprovado com ressalvas.
>
> **Revisão 2 (2026-11-20) — pedido do usuário:** o cabeçalho ganha a linha de módulo das outras telas ("Módulo de vendas", ícone `Receipt`, `text-primary`); o código do lançamento passa a mono em `text-primary` (o frame o desenhava em preto); busca de 256 px.
>
> **Revisão 3 (2026-11-20) — sugestões da revisão:** se `GET /sales/status` falhar, o botão "Ritmo" e o diálogo leem o ritmo de `GET /sales/settings` (`useSavedRhythm`), em vez do padrão "Semanal".
>
> **Revisão 4 (2026-11-21) — cores de risco (relatório "Correções para Vendas", item 1):** no diálogo, Diário verde (`success`), Semanal âmbar (`amber`), Mensal vermelho (`brand` no cartão, `danger` no selo); o selo mostra a cor em todas as opções (antes só na escolhida). `RHYTHM_OPTIONS` ganhou `cardTone` e `badgeTone`; teste novo em `RhythmDialog.test.ts`.
>
> **Revisão 5 (2026-11-23) — divergências à vista (pedido do usuário):** com divergência aberta, a página mostra acima dos cartões o aviso `ShortfallsNotice` ("N insumos com divergência em M lançamentos", a consequência e o botão "Resolver divergências"), e o cartão ganha "Resolver →" e borda âmbar. Sem divergência, nada muda.
>
> **Revisão 6 (2026-12-04) — Sales 21:** o histórico perde o cartão e o aviso de divergências e a contagem por linha; os cartões passam a três (Lançamentos no mês, Consumo esperado, Cobertura da receita), o subtítulo diz que as vendas não baixam o estoque, `reversed` aparece como "Cancelado" (`?situacao=cancelado`, `estornado` aceito) e o menu da linha ganha "Cancelar lançamento". Ver a [Sales 21](./SPEC-21-FRONT-ANALYTIC-SALES-SALES.md).
>
> **Revisão (2026-11-20) — UI 15:** busca e filtros passam ao `BaseFilterBar` e o contador "Exibindo N ..." sai da barra: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

## 1. Objetivo

Criar a feature `features/sales` e a primeira tela, **Vendas** (`/vendas`): (1) item **"Vendas"** no menu (ordem 35, entre Movimentações e Contagem), **só admin** (decisão 33); (2) o **histórico** de lançamentos, os quatro cartões, filtros e paginação; (3) o **lembrete** de atraso e o diálogo do **ritmo** (diário, semanal, mensal); (4) a **base** das telas seguintes: nomes de rota, `service.ts`, schemas, tipos e chaves de cache.

## 2. Escopo

**Dentro:** a feature (`route.ts`, `types.ts`, `constants.ts`, `service.ts`, `schemas/`, `composables/`, `components/`, `views/SalesView.vue`, README) e a ligação no `router.ts`.

**Fora:** envio, pareamento, registro manual, conferência, resultado, divergências e estorno (Sales 11 a 15): **cada uma acrescenta a própria rota** ao `route.ts` (registrar antes quebraria o build); os nomes ficam todos em `constants.ts` desde já. Aviso de saldo no estoque: UI-14 e Inventory 26.

## 3. Inventário do Figma

Frame `640:2` (1280 px, padrão de tabela do estoque, `figma/LINKS.md` "Padrão das tabelas").

| Elemento | Texto exato |
|----------|-------------|
| Título e subtítulo | "Vendas" · "Lance as vendas do caixa e acompanhe a baixa de estoque dos insumos." |
| Botões do cabeçalho | Secundário "Ritmo: Semanal" (segue o ritmo salvo); primário "Novo Lançamento" |
| Lembrete (âmbar) | Título "Última venda lançada há 9 dias"; texto "As vendas estão lançadas até 09/11/2026. Até lá, o saldo do estoque pode estar desatualizado."; botão "Lançar vendas". Sem nenhuma venda (frame `663:417`): título "Nenhuma venda lançada ainda"; texto "O saldo do estoque não considera as vendas. Lance o primeiro período para começar." |
| Cartões | "LANÇAMENTOS NO MÊS" `6` · "Último: 03/11 a 09/11"; "CONSUMO NO PERÍODO" `R$ 18.432,50` · "Custo médio do momento"; "COBERTURA DA RECEITA" `92%` · "Último lançamento"; "DIVERGÊNCIAS ABERTAS" `7 insumos` · "Em 3 lançamentos" |
| Filtros | Busca "Buscar lançamento..."; selects "Todas as situações", "Todas as origens", "Todo o período"; contador "Exibindo **24** lançamentos" |
| Tabela | Colunas Lançamento · Período · Cobertura · Insumos · Situação · Responsável. Linha: código mono ("VD-2026-007") e "10/11/2026 · 09:12"; período "03/11 a 09/11/2026" e origem "Excel · 169 produtos" / "CSV · 171 produtos" / "Manual · 12 itens"; cobertura "92%" e "88% unidades"; insumos "48" e "3 com divergência" ou "sem divergência"; selo "CONFIRMADO" ou "ESTORNADO"; avatar com iniciais e nome |
| Rodapé | "Página 1 de 5" e a paginação; links "Como estornar um lançamento?" e "O que é uma divergência?" |
| Diálogo do ritmo | Título "Ritmo de lançamento"; "Com que frequência você lança as vendas? O sistema só avisa quando passar do ritmo. Você pode lançar quando quiser."; opções "Diário · Lanço as vendas todo dia · Avisa depois de 2 dias", "Semanal · Lanço as vendas toda semana · Avisa depois de 9 dias", "Mensal · Lanço as vendas todo mês · Avisa depois de 35 dias"; botões "Cancelar" e "Salvar ritmo" |

**Divergências registradas:** (a) os links do rodapé não têm destino no frame: esta spec define uma explicação curta em diálogo (§9.6, "a aprovar"; ver revisão 1, que a substituiu por cartões); (b) "há 9 dias" do lembrete convive com "Avisa depois de 9 dias" do semanal: o frame é exemplo de texto, o atraso vale o do backend (`overdue`, estrito, Sales 09 D2); (c) as opções dos selects "Todas as origens" e "Todo o período" não estão desenhadas (§9.3).

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/route.ts` | criar | `salesRoutes` (só `/vendas` por ora) e nomes de rota |
| `frontend/src/features/sales/constants.ts` | criar | Nomes de rota, chaves de cache, tamanhos, rótulos (§9.1) |
| `frontend/src/features/sales/types.ts` | criar | Tipos (§7) |
| `frontend/src/features/sales/service.ts` | criar | `salesService` (§8) |
| `frontend/src/features/sales/schemas/posting.schema.ts` | criar | Zod das respostas (§7) |
| `frontend/src/features/sales/schemas/filters.schema.ts` | criar | Filtros na URL (§8) |
| `frontend/src/features/sales/utils.ts` | criar | Datas, percentuais e textos (§9.2) |
| `frontend/src/features/sales/fixtures.ts` | criar | Respostas de exemplo, nomes fictícios |
| `frontend/src/features/sales/composables/usePostings.ts`, `usePostingsSummary.ts`, `useSalesStatus.ts`, `useSalesSettings.ts`, `usePostingsFilters.ts` | criar | Lista, cartões, estado e lembrete, ritmo, filtros ↔ URL |
| `frontend/src/features/sales/components/PostingsSummaryCards.vue`, `PostingsFilters.vue`, `PostingsTable.vue`, `PostingStatusBadge.vue`, `PostingReminder.vue`, `RhythmDialog.vue`, `HelpDialog.vue` | criar | Cartões, faixa de filtros, tabela e paginação, selo, lembrete, diálogo do ritmo, explicações do rodapé |
| `frontend/src/features/sales/views/SalesView.vue` | criar | A tela |
| `frontend/src/features/sales/views/SalesView.stories.ts`, `SalesView.test.ts` | criar | Stories (caso 13); casos 11 e 12 |
| `frontend/src/features/sales/README.md` | criar | README de código (`AGENT.md` §5) |
| `frontend/src/router.ts` | alterar | `...salesRoutes` no `appShellRoute` |
| `frontend/src/features/sales/schemas/posting.schema.test.ts`, `schemas/filters.schema.test.ts`, `utils.test.ts`, `route.test.ts`, `service.test.ts` | criar | Casos 01 a 05 |
| `frontend/src/features/sales/components/PostingsTable.test.ts`, `PostingsSummaryCards.test.ts`, `PostingReminder.test.ts`, `RhythmDialog.test.ts` | criar | Casos 06 a 10 |
| `.agent/CODEMAP.md` | alterar | Caminho do frontend do `sales` |

Fatos conferidos: menu e breadcrumb leem `meta.nav: { icon, order }` e `meta.title`; `meta.roles` restringe papéis e vale para as filhas (Movimentações `order: 30`, Compras `50`: **35** cabe). Padrão de rota-mãe com filhas: `features/production/route.ts`. Cliente HTTP `shared/api/client.ts` e envelopes `shared/api/envelope.ts` (`successEnvelope`, `paginatedEnvelope`). Base disponível: `BaseStatCard`, `BaseTable`, `BasePagination`, `BaseSelect`, `BaseInput`, `BaseBadge`, `BaseAvatar`, `BaseAlert`, `BaseDialog`, `BaseOptionCardGroup`, `BaseEmptyState`, `BaseSkeleton`, `BaseButton`. Filtros de Movimentações vivem na URL (`useMovementsFilters`): mesma forma aqui.

## 5. Rota e navegação

Nomes (`constants.ts`): `SALES_ROUTE_NAME = 'vendas'` (`/vendas`); `NEW_POSTING_ROUTE_NAME = 'vendas-novo'` (`/vendas/novo`, Sales 11 e 13); `PAIRING_ROUTE_NAME = 'vendas-pareamento'` (`/vendas/novo/pareamento`, Sales 12); `REVIEW_ROUTE_NAME = 'vendas-conferencia'` (`/vendas/novo/conferencia`, Sales 14); `POSTING_ROUTE_NAME = 'vendas-lancamento'` (`/vendas/:postingId`, Sales 14; Movimentações o usa como texto); `SHORTFALLS_ROUTE_NAME = 'vendas-divergencias'` (`/vendas/divergencias`, Sales 15).

`salesRoutes` (filhas do `MainLayout`): `{ path: 'vendas', name: SALES_ROUTE_NAME, component: () => import('./views/SalesView.vue'), meta: { title: 'Vendas', nav: { icon: Receipt, order: 35 }, roles: ['admin'] } }`. As seguintes entram como **filhas de `vendas`** pelas specs delas (a mãe ganha `children`; `''` é o histórico). Estoquista e cozinheiro não veem o item e são barrados por URL.

## 6. Contrato consumido

`GET /sales/postings`, `GET /sales/postings/summary`, `GET /sales/status`, `GET /sales/settings`, `PATCH /sales/settings` (Sales 08 e 09).

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `FORBIDDEN_ROLE` (403) | qualquer chamada | A rota já barra; se chegar, a tela de "sem permissão" do app |
| `VALIDATION_ERROR` (422) em `rhythm` | salvar o ritmo | "Escolha um ritmo." |
| Falha de rede / 5xx | lista, cartões, estado | "Não foi possível carregar os lançamentos." com "Tentar novamente"; o cartão falho mostra "—" |

## 7. Schemas e tipos

`posting.schema.ts`: `postingListSchema`, `postingsSummarySchema`, `salesStatusSchema`, `settingsSchema` nos campos de `PostingListOut`, `PostingsSummaryOut`, `SalesStatusOut`, `SettingsOut` (Sales 08 §5, Sales 09 §5). Decimais como texto (`decimalTextSchema`), datas `YYYY-MM-DD` como texto, instantes ISO com `offset`. `types.ts`: `PostingListEntry`, `PostingsSummary`, `SalesStatus`, `Rhythm = 'daily' | 'weekly' | 'monthly'`, `PostingStatus`, `PostingSource`, `PostingsFilters`.

## 8. Dados

`service.ts`: `listPostings(query)`, `getPostingsSummary(period)`, `getStatus()`, `getSettings()`, `updateSettings(rhythm)`; parâmetros da lista `status`, `source`, `search`, `confirmed_from`, `confirmed_to`, `page`, `page_size` (20). Filtros na URL, em português: `?busca=&situacao=confirmado|estornado&origem=arquivo|manual&periodo=mes|30-dias|90-dias&pagina=`; valor desconhecido cai no padrão (`.catch`). `periodo` vira `confirmed_from` (início do mês UTC; hoje − 30 ou 90 dias em UTC), sem `confirmed_to`. Chaves de cache `['sales', ...]`: `salesKeys.list(query)`, `.summary(period)`, `.status`, `.settings`; salvar o ritmo invalida `['sales', 'status']` e `['sales', 'settings']`.

## 9. Componentes

1. **`constants.ts`:** rotas do §5; `POSTINGS_PAGE_SIZE = 20`; `STATUS_OPTIONS` (`null` "Todas as situações", `confirmed` "Confirmado", `reversed` "Estornado"); `RHYTHM_OPTIONS` (valor, nome, frase, "Avisa depois de N dias" com 2, 9 e 35: dias do ritmo + tolerância do backend).
2. **`utils.ts`:** `formatPeriod` ("03/11 a 09/11/2026"), `formatDateTime` ("10/11/2026 · 09:12"), `formatPercent("92.0")` → "92%" (0 casa), `originLabel(entry)`, `shortfallLabel(n)`.
3. **Filtros:** origem "Todas as origens", "Arquivo (CSV ou Excel)", "Registro manual"; período "Todo o período", "Este mês", "Últimos 30 dias", "Últimos 90 dias" (proposta, a aprovar).
4. **`PostingsSummaryCards.vue`:** quatro `BaseStatCard` do §3; "Divergências abertas" é botão para `SHORTFALLS_ROUTE_NAME` (só se a rota existir, como o `MovementReference`, Transactions 17 §9.4). Esqueleto ao carregar.
5. **`PostingsTable.vue`:** `BaseTable` no padrão do estoque; a linha abre `POSTING_ROUTE_NAME` (se existir) com `postingId`; `PostingStatusBadge` (CONFIRMADO `success`; ESTORNADO `amber`, o do "Estorno" de Movimentações); `BaseAvatar` com iniciais; vazio: "Nenhum lançamento ainda." / "Envie o relatório do caixa para começar." com "Novo Lançamento"; filtrado sem resultado: "Nenhum lançamento encontrado com esses filtros." e "Limpar filtros".
6. **`HelpDialog.vue`** (a aprovar; substituído pela revisão 1): "Como estornar um lançamento?" → "Abra o lançamento e use Estornar lançamento. Você informa a justificativa e confirma com a sua senha. O estoque volta ao que era e o custo médio é refeito."; "O que é uma divergência?" → "É a parte da venda que o estoque não tinha saldo para cobrir. O sistema baixa o que havia e guarda a diferença. Quando a compra entrar, resolva em Divergências."; botão "Entendi".
7. **`PostingReminder.vue`:** `BaseAlert` âmbar com os textos do §3, quando `status.overdue` ou `status.posted_until === null`; "Lançar vendas" leva a `NEW_POSTING_ROUTE_NAME`. "há N dias" de `days_behind` ("há 1 dia", "há N dias"); a data, de `posted_until` (dd/mm/aaaa).
8. **`RhythmDialog.vue`:** `BaseDialog` md com `BaseOptionCardGroup` (3 opções, uma coluna); "Salvar ritmo" desabilitado sem mudança; sucesso fecha e mostra "Ritmo atualizado."; o botão do cabeçalho passa a "Ritmo: Diário/Semanal/Mensal".
9. **`SalesView.vue`:** cabeçalho, lembrete, cartões, filtros, tabela e rodapé; teclado e foco como os outros diálogos.

## 10. Ações e erros

Trocar filtros volta à página 1; erro da lista mostra o estado vazio de erro com "Tentar novamente"; erro ao salvar o ritmo mostra o aviso vermelho "Não foi possível salvar o ritmo." e mantém o diálogo aberto.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | As rotas seguintes entram como filhas pelas specs delas (rota sem view quebra o build); os nomes ficam fixos aqui |
| D2 | Filtros na URL, em português (padrão de Movimentações; histórico compartilhável) |
| D3 | O lembrete aparece também sem lançamento nenhum (frame `663:417`); o backend devolve `overdue` falso nesse caso (Sales 09 D4) e a tela decide |
| D4 | Linha e cartão só viram link se a rota existir (`RouterLink` com nome inexistente lança erro, Transactions 17 D2) |
| D5 | Diálogos de ajuda com texto proposto, a aprovar (os links do frame não têm destino) |
| D6 | Percentuais com 0 casa, como o frame (o backend manda 1 casa) |

## 12. Ajustes em outras specs e regras

**Transactions 17:** a constante `POSTING_ROUTE_NAME = 'vendas-lancamento'` é a mesma do §5. `AGENT.md` §1, `CODEMAP.md` e README de código: linha do `sales` no frontend (ao concluir a série). **Testes existentes:** testes de `router`/`navigation` que listam o menu passam a incluir "Vendas" para admin (`grep -rn "nav" shared/layout/MainLayout/*.test.ts`).

## 13. Critérios de aceite

- [ ] "Vendas" aparece no menu só para o admin, entre Movimentações e Contagem; estoquista e cozinheiro não o veem nem abrem `/vendas`.
- [ ] O histórico mostra cartões, filtros (na URL), tabela e paginação com os textos do §3; sem lançamento, o estado vazio convida a lançar.
- [ ] O lembrete segue `overdue`/ausência de lançamento; o ritmo muda pelo diálogo e atualiza o botão.
- [ ] `vue-tsc`, lint, `npm run test` inteiros verdes; `axe` sem violações nas stories; verificação visual (skill `design`) em 1440 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `schemas/posting.schema.test.ts` | Respostas das fixtures; campo faltando | Passam; a faltando é rejeitada |
| 02 | `schemas/filters.schema.test.ts` | `?situacao=estornado&origem=manual&periodo=mes&pagina=2`; valores inválidos | Lidos; inválidos caem no padrão; ida e volta |
| 03 | `utils.test.ts` | `formatPeriod`, `formatDateTime`, `formatPercent("92.0")`, `originLabel`, `shortfallLabel` | "03/11 a 09/11/2026"; "10/11/2026 · 09:12"; "92%"; "Excel · 169 produtos"; "3 com divergência" / "sem divergência" |
| 04 | `route.test.ts` | Meta da rota | `roles ['admin']`, `nav.order` 35, `title` "Vendas" |
| 05 | `service.test.ts` | `listPostings` com filtros | Parâmetros `status`, `source`, `search`, `confirmed_from`, `page`, `page_size=20` |
| 06 | `components/PostingsTable.test.ts` | Linhas das fixtures | Código, período, origem, cobertura, insumos, selo e responsável; ESTORNADO com tom âmbar |
| 07 | `components/PostingsTable.test.ts` | Vazio, vazio filtrado e erro | Os três textos e botões do §9.5 |
| 08 | `components/PostingsSummaryCards.test.ts` | Dados e falha | Quatro cartões; "—" no cartão que falhou |
| 09 | `components/PostingReminder.test.ts` | `overdue`; sem lançamento; em dia | Alerta com "há 9 dias" e a data; alerta "Nenhuma venda lançada ainda"; nenhum alerta |
| 10 | `components/RhythmDialog.test.ts` | Abrir, escolher "Mensal", salvar | `PATCH` com `monthly`; sucesso fecha e atualiza; erro mantém aberto |
| 11 | `views/SalesView.test.ts` | Montagem; trocar situação; limpar filtros | Chamadas com os parâmetros; URL atualizada; página 1 |
| 12 | `views/SalesView.test.ts` | Linha e cartão de divergências **sem** as rotas filhas registradas | Renderizam sem link e sem erro |
| 13 | `views/SalesView.stories.ts` | Stories "Padrão", "Vazio", "Atrasado" | `axe` sem violações |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).
