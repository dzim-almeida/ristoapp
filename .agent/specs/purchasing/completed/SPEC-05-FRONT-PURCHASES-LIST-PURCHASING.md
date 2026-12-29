# Purchasing 05 — Base da Onda 2 e lista de Compras (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (`GET /purchases`, `PurchaseListOut`; backend); [Purchasing 01 de frontend](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) (base da feature); NAV-01 (item "Compras"); UI-01 a UI-17 |
| Bloqueia     | Purchasing 06, 07, 08, 09 de frontend (usam rotas, schemas, `purchaseService` e chaves daqui) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 12, 13, 20 (parcial) e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) T-03, Q-04; [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md) §1 e §5; [aprendizado do vocabulário](../../../docs/purchasing/learn/2026-12-18-purchase-and-order-vocabulary.md). **Sem frame** para a lista (desenho mínimo aprovado em 2026-12-18); casca e breadcrumb dos frames "Pedidos 01 e 02" (`2112:1725`, `2132:1726`, [LINKS](../../../docs/purchasing/figma/LINKS.md)) |

> **Série de frontend da Onda 2:** Purchasing 05 (esta), 06 (Nova compra e rascunho), 07 (Sugestão de Compras), 08 (Receber compra), 09 (ajustes e encerramento) + Transactions 22 (origem "Compras" em Movimentações). Uma branch (`feat/purchasing`), um commit por spec, um PR no fim. Divisão, rotas e desenhos sem frame aprovados em 2026-12-18.
>
> **Gate:** a verificação contra a pilha real fica **não verificada** até a Purchasing 02 (backend) existir; até lá, `axios-mock-adapter` e `page.route`.
>
> **Revisão 1 (2026-12-19) — Visão Geral e menu ⋯ por linha (design da Onda 3):** a Visão Geral é desenhada **sobre esta lista** (frame "Visão Geral 01 · Compras", decisão 6 do [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)): quatro cartões (`BaseStatCard`) acima da tabela e abaixo das abas, filtros de período e fornecedor, botões "Listas de compra" e "Fornecedores" e, **na linha, menu ⋯** (Abrir compra, Receber entrega, Cancelar compra; Rascunho: Abrir, Descartar; Concluída: Abrir, Análise de preços; Cancelada: Abrir). Substitui o "Sem menu ⋮ na linha" (D6) **na spec da Onda 3**; **esta spec não muda**. Contrato: nenhum campo novo além de `source_list` ([Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md)).
>
> **Revisão 1 (2026-12-19) — implementação:** (1) `toPurchaseParams(filters, pageSize = PURCHASES_PAGE_SIZE)`; (2) o `router.test.ts` monta a lista real: ganhou `VueQueryPlugin`, `listPurchases` simulado, rota `compras-nova` provisória (D9) e papel técnico `admin` no caso do item ativo (o item tem `roles`); (3) gate do backend rodado: a Purchasing 02 está em `completed/` e o `PurchaseListOut` real bate com o schema; (4) **Não verificado:** a verificação visual no navegador (1280/768/390 px, API simulada) e contra a pilha real não foi feita nesta rodada; cobertura = 3008 testes Vitest, `vue-tsc` e lint.
>
> **Revisão 2 (2026-12-19, [Purchasing 18](./SPEC-18-FRONT-OVERVIEW-PURCHASING.md)):** a Revisão 1 (design) foi cumprida: abas saíram do `PurchaseFilters` para a tela, acima dos quatro cartões; aba Compras ganhou período e fornecedor na URL (`de`, `ate`, `fornecedor`); a linha mostra a origem ("CP-NNNN · da lista …") e ganhou coluna e menu ⋯ (`PurchaseRowMenu`) no lugar do "Sem menu ⋮" (D6); cabeçalho ganhou "Listas de compra" e "Fornecedores".

## 1. Objetivo

Trocar o placeholder `/compras` pela **lista de Compras** (decisão 20, parte básica): Feitas, Concluídas e Canceladas, e **rascunhos** em aba própria (Q-04), com busca por nome ou código e paginação. Cria a **base da Onda 2**: rotas `/compras`, `/compras/nova`, `/compras/:purchaseId` (nomes; telas nas 06 e 08), schemas zod da compra, `purchaseService` e chaves de consulta.

## 2. Escopo

**Dentro:** `/compras` vira rota-mãe (só admin e estoquista, decisão 3) com a lista filha; "Compras" some do menu para o cozinheiro; nomes `compras-nova` e `compras-compra` (rotas nas 06 e 08); lista com abas "Compras · Rascunhos", select de situação na aba Compras, busca, paginação, filtros na URL, cartões no celular e estados (carregando, erro, vazio, sem resultado); `purchaseService.listPurchases`, schemas `purchase.schema.ts` e `purchase-filters.schema.ts`, chaves `purchasingKeys.purchases*`, rótulos de situação; remover `PurchasingView.vue`.

**Fora:** Nova compra, rascunho, salvar, Fazer compra, descartar (06); Sugestão (07); Receber (08); corrigir, estornar, concluir, cancelar, compra fechada (09); Visão Geral com cards, período e fornecedor, recorrência, análise de preços (Onda 3); menu ⋮ na linha (só abrir, §9.2); mover Fornecedores para Compras (Onda 3); origem "Compras" em Movimentações (Transactions 22).

## 3. Figma (resumo)

Sem frame da lista (decisão do usuário). Dos frames da seção `2131:1511` vêm só casca e caminho: "Pedidos 01 · Novo pedido" (`2112:1725`: breadcrumb "Início › Compras › Pedidos › Novo pedido", "Voltar para Pedidos") e "Pedidos 02 · Receber pedido" (`2132:1726`: "… › PD-0042", selo "Recebendo" azul). **A spec vence** ([REVISOES-ONDA-2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md) §1): sem nível "Pedidos" no breadcrumb ("Início › Compras › …"; a lista **é** `/compras`; Pedido é o grupo do fornecedor, decisão 22); "Voltar para Compras"; código `CP-0042`. Desenho mínimo sem frame aprovado: §9.

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `README.md` (primeiro nível e propósito), `route.ts` (§5), `constants.ts` (§8.1), `types.ts` (§7.3), `utils.ts` + `utils.test.ts` (casos 9 a 12), `service.ts` + `service.test.ts` (casos 6 a 8); **criar** `schemas/purchase.schema.ts`, `schemas/purchase-filters.schema.ts` + `.test.ts` (casos 1 a 5), `composables/usePurchaseFilters.ts`, `usePurchases.ts`, `components/PurchaseFilters.vue`, `PurchasesTable.vue` + `.test.ts` (casos 13 a 19), `PurchaseStatusBadge.vue` (usado também nas 06, 08 e 09), `views/PurchasesView.vue` + `.test.ts` (casos 20 a 25); **remover** `views/PurchasingView.vue`.

Fora da feature (testes e docs que citam o placeholder):

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/router.test.ts` | alterar | Caso 26: menu do cozinheiro sem "Compras"; `/compras` mostra h1 "Compras"; título da aba segue "Compras · RistoApp" |
| `frontend/src/features/inventory/route.test.ts` | alterar | Caso 27: "leaves /compras as the placeholder" passa a esperar `compras-lista` em `/compras` |
| `frontend/src/router.ts` | sem mudança | Segue com `...purchasingRoutes` |

Base: o menu monta itens de rotas **com nome** e `meta.nav` e esconde as com `roles` sem o papel (`useNavigation.ts`); a Contagem é o precedente de rota-mãe nomeada com `redirect` e `roles` (`stock-count/route.ts`); `paginatedEnvelope` em `shared/api/envelope.ts`; `formatMoney`, `formatDecimal` em `shared/utils/decimal.ts`; selos com `BaseBadge` como `EXECUTION_STATUS_BADGES`; abas com `BaseSegmentedControl` (`StockCountView`).

## 5. Rota e navegação

`route.ts` exporta `PURCHASES_ROUTE_NAME = 'compras'` (pai: item do menu e nível do breadcrumb), `PURCHASES_LIST_ROUTE_NAME = 'compras-lista'`, `PURCHASE_NEW_ROUTE_NAME = 'compras-nova'` (rota na 06) e `PURCHASE_ROUTE_NAME = 'compras-compra'` (rota na 06 para o rascunho e na 08 para as demais). `purchasingRoutes`: `path: 'compras'`, `name: PURCHASES_ROUTE_NAME`, `redirect` para a lista, `meta: { title: 'Compras', nav: { icon: ShoppingCart, order: 50 }, roles: ['admin','stockist'] }`, filho `path: ''` nome `PURCHASES_LIST_ROUTE_NAME` com `PurchasesView.vue` sob demanda; a 06 acrescenta `nova` antes de `:purchaseId`.
- Como a Contagem: o item do menu aponta para o pai nomeado, que redireciona para a lista; o cozinheiro perde o item e cai em `forbidden` em `/compras` (o guarda soma os `roles` de toda rota casada). Breadcrumb "Início › Compras" na lista; filhas acrescentam "Nova compra" e "Compra" (títulos estáticos, Inventory 48 D5). Título da aba "Compras · RistoApp"; `<h1>` "Compras". `supplierRoutes` não muda.

## 6. Contrato consumido

`GET /purchasing/purchases` (`baseURL` já tem `/api/v1`): `page`, `page_size` (`PURCHASES_PAGE_SIZE = 20`), `status?` (`draft` | `placed` | `completed` | `cancelled`), `search?` (≤ 120; nome sem acento ou código `CP-0042`, `0042`, `42`; a API interpreta) → `PaginatedResponse[PurchaseListOut]` (Purchasing 02 §4.2, §5). Erros: `FORBIDDEN_ROLE` (403), rede, 5xx, resposta fora do contrato. **Sem `status`:** Feitas, Concluídas e Canceladas por `created_at` desc; **com `status=draft`:** só rascunhos por `updated_at` desc; a tela não ordena. "Recebendo" não é filtro: é `status=placed` com `receiving=true` (decisão 12); "Feitas" mostra as duas.

## 7. Schemas

- **7.1 `purchase.schema.ts`** (espelha Purchasing 02 §5; decimais como texto, `shared/utils/decimal.ts`): constantes `PURCHASE_NAME_MIN = 2`, `PURCHASE_NAME_MAX = 120`, `PURCHASE_DESCRIPTION_MAX = 500`, `PURCHASE_ITEMS_MAX = 100`, `REASON_MIN = 10`, `REASON_MAX = 500`, `PURCHASE_SEARCH_MAX = 120`; `decimalText` (`/^-?\d+(\.\d+)?$/`), `isoDateTime` (com offset), `purchaseStatusSchema` (`draft|placed|completed|cancelled`), `unitSchema`, `baseUnitSchema`; referências compartilhadas com o detalhe: `itemRefSchema` (`id`, `name`, `sku | null`, `unit`, `base_unit`), `packageRefSchema` (`id`, `name`, `factor`), `supplierRefSchema` (`id`, `name`); `purchaseListEntrySchema`: `id`, `code` (`/^CP-\d{4,}$/`), `name`, `status`, `receiving`, `created_at`, `created_by_name`, `updated_at`, `placed_at | null`, `completed_at | null`, `cancelled_at | null`, `estimated_total`, `items_count`, `supplier_names` (≤ 3), `suppliers_count`. Exportados para 06 a 09; `purchaseSchema` (detalhe) nasce na 06 e cresce na 08.
- **7.2 `purchase-filters.schema.ts`** (como `supplier-filters.schema.ts`): `purchaseQuerySchema`: `aba` (`rascunhos`; outro = aba Compras), `situacao` (`feitas|concluidas|canceladas`; só na aba Compras), `busca` (trim, ≤ 120), `pagina` (≥ 1, padrão 1); `readPurchaseQuery`, `toPurchaseQuery` (omite vazio), `toPurchaseParams(filters)`. `PurchaseFilters = { tab: 'purchases'|'drafts'; status: 'all'|'placed'|'completed'|'cancelled'; search; page }`; na aba Rascunhos `status` fica `all` e `toPurchaseParams` manda `status=draft`; na aba Compras manda `status` só se ≠ `all`. Parâmetro repetido: vale o primeiro.
- **7.3 `types.ts`:** `PurchaseStatus`, `PurchaseListEntry`, `PurchaseFilters`, `PurchaseTab`, `PurchaseStatusFilter`; `Paginated<T>` já existe.

## 8. Dados

- **8.1 `constants.ts`:** `PURCHASES_PAGE_SIZE = 20`; `PURCHASE_STATUS_BADGES`: `draft` "Rascunho" neutral, `placed` "Feita" neutral, `receiving` "Recebendo" info (placed com algo recebido), `completed` "Concluída" success, `cancelled` "Cancelada" danger; `PURCHASE_TAB_OPTIONS` (`purchases` "Compras", `drafts` "Rascunhos"); `PURCHASE_STATUS_FILTER_OPTIONS` (`all` "Todas as situações", `placed` "Feitas", `completed` "Concluídas", `cancelled` "Canceladas"). `purchasingKeys` ganha `purchases(filters)`, `purchase(id)`, `purchaseItemOptions(search)` (06; a chave `itemOptions` da busca do Editar fornecedor segue como está), `itemSuppliers(itemId)` (06), `recommendations()` (07); toda escrita das 06 a 09 invalida `purchasingKeys.all`.
- **8.2 `service.ts`:** `purchaseService.listPurchases(filters)` → `http.get('/purchasing/purchases', { params: toPurchaseParams(filters) })` → `paginatedEnvelope(purchaseListEntrySchema).parse` → `{ data, meta }`. Objeto separado do `supplierService` (D8); sem tratar erro nem navegar; 06 a 09 acrescentam funções.
- **8.3 `utils.ts` (puras):** `purchasesNoun(count)` e `draftsNoun`; `formatDateTime(iso)` ("16/12/2026 às 17:40", pt-BR, fuso do navegador); `purchaseStatusKey(entry)` (`receiving` quando placed e `receiving`); `purchaseDateText(entry)` ("Feita em 16/12/2026" | "Concluída em …" | "Cancelada em …", data do fato); `supplierNamesText(names, count)` ("Hortifrúti São José, Ceasa Central +2"; "Sem fornecedor" com count 0; "+N" quando `count` > nomes).
- **8.4 Composables:** `usePurchaseFilters()` (como `useSupplierFilters`: `filters` de `route.query`, `searchText` com `refDebounced` 300 ms, `hasActiveFilters` (busca, ou situação ≠ `all` na aba Compras), `setTab(tab)` (zera situação, volta à página 1, **mantém** a busca), `applySearch`, `setStatus`, `setPage`, `clear()` (zera busca e situação, mantém a aba), `router.replace`); `usePurchases(filters)` (`useQuery` com `purchasingKeys.purchases`, `keepPreviousData`).

## 9. Componentes

- **9.1 `PurchaseFilters.vue`:** `BaseSegmentedControl` (`legend` "Tipo de lista", `tone="brand"`, `PURCHASE_TAB_OPTIONS`) acima da barra; `BaseFilterBar` com `BaseInput type="search"` (`Search`, `maxlength` 120, placeholder "Buscar por nome ou código (CP-0042)", `aria-label` "Buscar compra", `clearable`, `clear-label` "Limpar busca") e, **só na aba Compras**, `BaseSelect` (`label` "Filtrar por situação", `md:w-52`, `highlighted` fora de "Todas as situações"). Emite `update:tab`, `applySearch`, `update:status`.
- **9.2 `PurchasesTable.vue`:** props `purchases`, `tab`, `loading`, `busy`, `error`, `hasFilters`, `phone`; emite `clear-filters`, `retry`, `create`; `BaseTable` no cartão (sem borda própria), `caption` "Compras" ou "Rascunhos". **Aba Compras:** COMPRA (nome em negrito, link para `PURCHASE_ROUTE_NAME` com `params.purchaseId`, `truncate`, `title`; código `CP-0042` em cinza abaixo) · FORNECEDORES (`supplierNamesText`; "Sem fornecedor" cinza) · INSUMOS (à direita, `tabular-nums`) · TOTAL ESTIMADO (`formatMoney`, à direita) · DATA (`purchaseDateText`) · SITUAÇÃO (`PurchaseStatusBadge`). **Aba Rascunhos:** COMPRA (nome e código, link) · INSUMOS · TOTAL ESTIMADO · ATUALIZADO EM (`formatDateTime(updated_at)`). Sem menu ⋮ nem ação na linha além do link (D6). Total do rascunho é o de agora; o da Feita é o congelado (P-05), como a API manda. **Celular** (`useMediaQuery('(max-width: 639px)')`, `BaseTable :stacked`, slot `card`): nome (link) e selo na mesma linha; código; fornecedores; "N insumos · R$ total"; data (ou "Atualizado em …"); sem rolagem horizontal em 390 px.
- **9.3 `PurchaseStatusBadge.vue`:** `BaseBadge` com `dot`, rótulo e tom de `PURCHASE_STATUS_BADGES[purchaseStatusKey(purchase)]`; prop `purchase: { status; receiving }`.
- **9.4 Estados sem frame (aprovados):** carregando = `BaseTable loading` (abas e filtros aparecem); trocando página/aba/filtro = linhas esmaecidas e `aria-busy`; erro = `BaseAlert danger` com `toApiError(...).message` e "Tentar novamente" (`refetch`), sem rodapé (inclui `FORBIDDEN_ROLE`); vazio Compras sem filtro = `BaseEmptyState` `ShoppingCart`, "Nenhuma compra feita ainda", "Monte a primeira compra com os insumos e os fornecedores de cada um.", botão "Nova compra"; vazio Rascunhos = `FileText`, "Nenhum rascunho salvo", "Os rascunhos ficam aqui até virarem compra ou serem descartados.", botão "Nova compra"; sem resultado = "Nenhuma compra encontrada", "Ajuste a busca ou o filtro de situação.", botão secundário "Limpar filtros"; cozinheiro = guarda manda para `forbidden`; página além do fim volta à última existente (como `SuppliersView`).
- **9.5 `PurchasesView.vue`:** `<section aria-labelledby="purchases-page-title">`; cabeçalho `h1` "Compras", subtítulo "Monte compras, acompanhe as entregas de cada fornecedor e receba no estoque.", botão primário "Nova compra" (`Plus`, `w-full sm:w-auto`) para `PURCHASE_NEW_ROUTE_NAME`; cartão com `h2 sr-only` ("Lista de compras" | "Lista de rascunhos"), `PurchaseFilters`, `PurchasesTable`, `BaseTableFooter` (`page-size` 20, `noun` `purchasesNoun`/`draftsNoun` pela aba; só com dados e sem erro). Sem regra de negócio.

## 10. Ações e erros

Lista vazia → §9; cozinheiro `FORBIDDEN_ROLE` (403) → guarda (ou mensagem do servidor no erro); `NETWORK_ERROR`, `INTERNAL_ERROR` → erro com "Tentar novamente"; `INVALID_RESPONSE` → erro com a mensagem do `ApiError`. Decisão pelo `code` (`api-contract.md` §5.4). Nenhuma escrita.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | `/compras` é a lista; sem nível "Pedidos" no caminho (decisão 22; REVISOES-ONDA-2 §1) |
| D2 | Rota-mãe nomeada `compras` com `redirect` e `roles: ['admin','stockist']`; lista é `compras-lista` (precedente da Contagem; decisão 3) |
| D3 | Abas "Compras · Rascunhos" (`BaseSegmentedControl`) e select de situação só na aba Compras; a API separa rascunho por `status=draft` (Q-04, Purchasing 02 D8) |
| D4 | "Recebendo" não é filtro; "Feitas" mostra Feita e Recebendo (a API não filtra por `receiving`; decisão 12) |
| D5 | Filtros na URL (`aba`, `situacao`, `busca`, `pagina`), como a Purchasing 01 D4 |
| D6 | Sem menu ⋮ na linha (a única ação é abrir; descartar, concluir e cancelar moram na compra, 06 e 09) — superada na Onda 3 (Revisão 2) |
| D7 | Tons do selo: Rascunho e Feita neutros, Recebendo `info`, Concluída `success`, Cancelada `danger` (como `EXECUTION_STATUS_BADGES`) |
| D8 | `purchaseService` separado do `supplierService` (`/purchasing` × `/inventory`) |
| D9 | Nomes `compras-nova` e `compras-compra` nascem aqui; as rotas entram nas 06 e 08 (mesmo arranjo da Onda 1) |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/SUMMARY.md`, `CHANGELOG.md`, `README.md` (o placeholder deixa de existir); `docs/nav/SUMMARY.md` (`/compras` deixa de ser placeholder; cozinheiro sem "Compras"); `specs/purchasing/README.md`; `features/purchasing/README.md`; `.agent/CODEMAP.md` e `AGENT.md` §1 se citarem o placeholder.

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
