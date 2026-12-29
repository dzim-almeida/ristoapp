# Purchasing 15 — Listas de compra: lista e detalhe (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 14 de frontend](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (schemas, `purchaseService`, chaves, nomes de rota); backend [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) (`GET /purchase-lists`, `GET /purchase-lists/{id}`) **com a Revisão 2** e [Inventory 55 Rev. 3](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (quantidade da última compra) |
| Bloqueia     | Purchasing 16 (reaproveita a tabela de insumos e os textos do calendário); Purchasing 17 ("Fazer compra" sai do detalhe) |
| Referência   | Decisões 1 a 5 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §1, §3, §4 (decisões leves 5, 6, 8); [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-01, R-06; frames **Listas de compra 01 · Listas** (`2149:2372`) e **02 · Detalhe da lista** (`2149:2485`) |

> **Revisão 1 (2026-12-21):** no critério de aceite da verificação no navegador, a referência "roteiro §6" passou a "roteiro §5", a seção de verificação final do [roteiro da Onda 3](../ROTEIRO-IMPLEMENTACAO-ONDA-3.md). Mudança autorizada pelo usuário; o resto do critério não mudou.

> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), com os desenhos mínimos "proposta, a aprovar"; o que o usuário pedir diferente na verificação visual entra como Revisão.
>
> **Gate:** não verificada contra a pilha real até a Purchasing 10 (com a Revisão 2 e a Inventory 55 Rev. 3) estar implementada; até lá, `axios-mock-adapter` e API simulada.
>
> **Q-F1 respondida (usuário, 2026-12-19): B.** A linha mostra a última compra feita com a lista e os fornecedores; o detalhe, a última compra no resumo (campos na [Purchasing 10 Rev. 2](./SPEC-10-PURCHASE-LISTS-PURCHASING.md); frame e decisão leve 8 se contradiziam, então o usuário decidiu; alternativas A "tirar da tela" e C "só a última compra, sem Fornecedores" não escolhidas).

## 1. Objetivo

Mostrar as **listas de compra** (R-01): tabela com nome, calendário, próxima compra ("Para hoje"), última compra, fornecedores e nº de insumos, e o **detalhe** de cada lista (descrição, quem atualizou e, por insumo, o fornecedor que a compra usará, a última compra e o preço de referência, com avisos do que "Fazer compra" fará: "Fornecedor inativo: entra sem fornecedor", "Insumo inativo: não entra na compra"). Do detalhe saem "Editar lista" (16) e "Fazer compra" (17).

## 2. Escopo

**Dentro:** rotas `/compras/listas` e `/compras/listas/:listId` (filhas de `compras`); lista: busca por nome, situação (Ativas, Inativas), paginação e filtros na URL, colunas Lista, Próxima compra, Última compra, Fornecedores, Insumos, linha **sem botões** (o nome abre a lista, decisão 5 do design), cartões no celular, estados; detalhe: cabeçalho com situação, calendário e próxima compra, "Editar lista", "Fazer compra", cartão de resumo, tabela "Insumos da lista" com avisos por insumo, estados; textos do calendário (puras, usadas também pela 16).

**Fora:** Nova lista, Editar, excluir, inativar (16); Nova compra montada pela lista (17); histórico de compras por lista (decisão 4); ordenação (a API ordena por nome); "Fazer compra" na linha ou menu ⋯ (decisão 5).

## 3. Figma (resumo)

Lidos pelo Figma MCP (`get_metadata`) em 2026-12-19; imagem não baixada (proxy): **comparação visual não verificada contra o frame**. Padrão: sistema implementado (`BaseCard`, `BaseTable` linha de 64 px, `BaseBadge`, `BaseSectionHeader`, `BaseFilterBar`, `BaseTableFooter`; [aprendizado](../../../docs/purchasing/learn/2026-12-19-wave3-design-follows-implemented-system.md)).

**01 · Listas (`2149:2372`):** "Voltar para Compras"; título "Listas de compra", subtítulo "Guarde os insumos que você compra sempre e monte a compra a partir da lista."; "Nova lista" (primário, `Plus`); busca "Buscar lista por nome"; select "Todas as situações" ("Ativas", "Inativas"); colunas LISTA · PRÓXIMA COMPRA · ÚLTIMA COMPRA · FORNECEDORES · INSUMOS; célula Lista: nome e `Repeat` + `frequencyText`; Próxima compra: selo "Para hoje" (com ponto), data "seg, 21/12" ou selo "Inativa"; Última compra: "CP-0041" + "Concluída · 16/12" ou "—"; Fornecedores: "Hortifrúti São José, Ceasa Central" (`supplier_names`, "+N" acima de 3); rodapé `BaseTableFooter` "Exibindo 1 a 6 de 6 listas". **02 · Detalhe (`2149:2485`):** "Voltar para Listas de compra"; nome + selo "Ativa"/"Inativa" (neutro); linha do calendário "Semanal · Seg, Qua e Sáb · Próxima compra: hoje, sáb 19/12 · depois seg 21/12" (texto aprovado do `LINKS.md`, não a forma curta do frame); "Editar lista" (secundário, `Pencil`) e "Fazer compra" (primário, `ShoppingCart`); cartão de resumo com Descrição, Última compra ("CP-0041", "Concluída · 16/12/2026") e Atualizada ("15/12/2026" "por Marina Lopes"); `BaseSectionHeader` "Insumos da lista" + selo "9 insumos"; colunas INSUMO · FORNECEDOR · ÚLTIMA COMPRA · PREÇO DE REFERÊNCIA; insumo: nome, "H-008 · Hortifrúti", selo de aviso (`AlertTriangle`); fornecedor: nome + "da última compra" ou "menor preço vinculado", ou "Sem fornecedor" + "Verde Vivo está inativo"; última compra "9 kg · 16/12" ou "Sem compras ainda"; preço "R$ 5,20/kg", selo "Sem preço" ou "—" no insumo inativo; rodapé "9 insumos" + `Info` "A quantidade de cada insumo é informada na hora da compra."

**3.1 Campo do frame × API:** nome, calendário, "Para hoje", datas, "Inativa", nº de insumos = `name`, `frequency`, `weekdays`, `month_day`, `due_today`, `next_dates`, `status`, `items_count`; última compra da linha e do resumo = `last_purchase` (`code`, `status`, `receiving`, `date`; Rev. 2 da Purchasing 10); fornecedores da linha = `supplier_names`, `suppliers_count`; descrição, "Atualizada … por …" = `description`, `updated_at`, `updated_by_name`; por insumo: `item.name`, `item.sku`, `category`, `supplier.name`, `supplier_source`, `supplier.is_active` com `problem=supplier_unavailable` (inativo × desvinculado), `last_purchase.quantity_display`/`date`, `reference_price`, `item.unit`, `problem`. O código da compra é link para `compras-compra`; situação pelo `PURCHASE_STATUS_BADGES` ("Recebendo" se `receiving`); fornecedores por `supplierNamesText` (Purchasing 05).

**Diferenças (a spec vence):** unidades de exemplo ("maço", "cx 4 kg") não existem: o sistema tem `kg`, `g`, `L`, `ml`, `un` e a última compra vem na unidade de exibição, nunca em fardo ("8 kg · 16/12"); breadcrumb com nome dinâmico → "Lista de compra" estático (Inventory 48 D5); `AppHeader` existente no lugar do topbar do frame; dados de exemplo só em testes.

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `route.ts` (`listas`, §5), `constants.ts` (§8.1), `utils.ts` + `utils.test.ts` (casos 1 a 7); **criar** `schemas/purchase-list-filters.schema.ts` + `.test.ts` (8 a 10), `composables/usePurchaseListFilters.ts`, `usePurchaseLists.ts`, `usePurchaseList.ts`, `components/PurchaseListsFilters.vue`, `PurchaseListsTable.vue` + `.test.ts` (11 a 16), `PurchaseListHeader.vue`, `PurchaseListSummaryCard.vue`, `PurchaseListItemsTable.vue` + `.test.ts` (17 a 22; usada também pela 16), `views/PurchaseListsView.vue` + `.test.ts` (23 a 27), `views/PurchaseListView.vue` + `.test.ts` (28 a 33). README da feature ganha as linhas; fora da feature, `features/inventory/route.test.ts` (ou `route.test.ts` da feature) ganha o caso 34.

Base: `BaseTable :stacked` com slot `card` e `BaseTableFooter` com `noun`; `usePurchaseFilters` é o modelo de filtros na URL (`refDebounced` 300 ms); `usePurchase` expõe `notFound` por `code`; `formatMoney`/`formatDecimal`; `UNIT_LABELS` e `itemMeta` em `utils.ts`; os dias da semana da Contagem **não** podem ser importados (copiados, §8.1).

## 5. Rota e navegação

Filhas de `compras` (Purchasing 14 §5.2), antes de `:purchaseId`: pai sem nome `path: 'listas'`, `meta.title: 'Listas de compra'`, filhos `''` → `PURCHASE_LISTS_ROUTE_NAME` (`PurchaseListsView`) e (16 acrescenta `nova` antes de `:listId`) pai sem nome `path: ':listId'` com `meta.title: 'Lista de compra'` (estático) e filho `''` → `PURCHASE_LIST_ROUTE_NAME` (`PurchaseListView`, `props: true`); a 16 pendura `editar`. Breadcrumb "Início › Compras › Listas de compra" e "… › Listas de compra › Lista de compra" (`_shared/2026-12-12-breadcrumb-needs-nested-routes.md`); títulos da aba "Listas de compra · RistoApp" e "Lista de compra · RistoApp"; `h1` "Listas de compra" e o nome da lista. `roles` do pai `compras` (cozinheiro → `forbidden`). Links para as rotas da 16 (Nova lista, Editar) e da 17 (Nova compra com `?lista=`) usam os nomes da 14; os testes usam rotas simuladas (a branch só se integra no fim, Purchasing 05 D9).

## 6. Contrato consumido

`GET /purchasing/purchase-lists` (`page`, `page_size=20`, `status?`, `search?` ≤ 120) → `PaginatedResponse[PurchaseListRowOut]`; `GET /purchasing/purchase-lists/{list_id}` → `PurchaseListDetailOut`. Erros: `PURCHASE_LIST_NOT_FOUND` (404, detalhe), `FORBIDDEN_ROLE` (403), rede, 5xx, `INVALID_RESPONSE`. A API ordena por nome sem acento e calcula `next_dates` e `due_today` no fuso da lista; a tela **não recalcula** o calendário. Lista Inativa: `next_dates = []`, `due_today = false`.

## 7. Schemas

**7.1 `purchase-list-filters.schema.ts`** (como `purchase-filters.schema.ts`, Purchasing 05 §7.2): `purchaseListQuerySchema`: `situacao` (`ativas|inativas`; outro = todas), `busca` (trim, ≤ 120, padrão `''`), `pagina` (≥ 1, padrão 1); `readPurchaseListQuery`, `toPurchaseListQuery` (omite vazio), `toPurchaseListParams(filters, pageSize = PURCHASE_LISTS_PAGE_SIZE)`. `PurchaseListFilters` vem da 14 (`status: 'all'|'active'|'inactive'`). Parâmetro repetido: vale o primeiro.

## 8. Dados

- **8.1 `constants.ts`:** `WEEKDAY_SHORT = ['Dom','Seg','Ter','Qua','Qui','Sex','Sáb']` (cópia da Contagem; índice 0 = domingo); `FREQUENCY_LABELS` (`Diária`, `Semanal`, `Quinzenal`, `Mensal`); `PURCHASE_LIST_STATUS_BADGES` (`active` "Ativa" success, `inactive` "Inativa" neutral); `DUE_TODAY_BADGE = { label: 'Para hoje', tone: 'brand' }`; `PURCHASE_LIST_STATUS_FILTER_OPTIONS` (`all` "Todas as situações", `active` "Ativas", `inactive` "Inativas"); `LIST_PROBLEM_LABELS`: `item_inactive` "Insumo inativo: não entra na compra", `supplier_unavailable` "Fornecedor inativo: entra sem fornecedor", `supplier_unlinked` "Fornecedor desvinculado: entra sem fornecedor" (proposta: mesmo problema, fornecedor ainda ativo); `SUPPLIER_SOURCE_LABELS`: `last_purchase` "da última compra", `lowest_price` "menor preço vinculado", `only_link` "único fornecedor vinculado" (proposta); `LIST_QUANTITY_HINT = 'A quantidade de cada insumo é informada na hora da compra.'`.
- **8.2 Composables:** `usePurchaseListFilters()` (como `usePurchaseFilters` sem abas: `filters`, `searchText` com `refDebounced`, `hasActiveFilters`, `applySearch`, `setStatus`, `setPage`, `clear()`, `router.replace`); `usePurchaseLists(filters)` (`purchasingKeys.purchaseLists`, `keepPreviousData`); `usePurchaseList(listId)` (`purchasingKeys.purchaseList`; `notFound` quando `toApiError(...).code === 'PURCHASE_LIST_NOT_FOUND'`, nunca `instanceof`; sem nova tentativa).
- **8.3 `utils.ts` (puras):** `frequencyText(list)` ("Diária" | "Semanal · Seg, Qua e Sáb" (ISO 1..7 ascendente, "A, B e C") | "Quinzenal" | "Mensal · dia 5"); `nextDateShort(date)` ("seg, 21/12", dia da semana minúsculo); `nextDatesText(list)` ("hoje, sáb 19/12 · depois seg 21/12" | "seg 21/12 · depois qua 23/12" | "seg 21/12" | `null` sem datas; "hoje" só para `next_dates[0]` com `due_today`, pelo dia do servidor, nunca pelo relógio do navegador); `listLastPurchaseText(last, unit)` ("9 kg · 16/12" | "Sem compras ainda"); `listSupplierText(item)` (fornecedor ok: `{ name, detail: SUPPLIER_SOURCE_LABELS[source] }`; `supplier_unavailable` com inativo: `{ 'Sem fornecedor', '{name} está inativo' }`; com ativo (desvinculado): `{ 'Sem fornecedor', '{name} não está mais vinculado' }`; sem fornecedor: `{ 'Sem fornecedor', null }`); `listProblemLabel(item)` (`LIST_PROBLEM_LABELS` por `problem` e `supplier.is_active`); `listsNoun(count)`; `canMakePurchase(list)` (ao menos um insumo sem `problem = item_inactive`). Datas `YYYY-MM-DD` lidas como dia local (meio-dia UTC), sem deslocar pelo fuso do navegador.

## 9. Componentes

- **9.1 `PurchaseListsFilters.vue`:** `BaseFilterBar` com `BaseInput type="search"` (`Search`, `maxlength` 120, placeholder "Buscar lista por nome", `aria-label` "Buscar lista", `clearable`, `clear-label` "Limpar busca") e `BaseSelect` (`label` "Filtrar por situação", `md:w-52`, `highlighted` fora de "Todas as situações"); emite `applySearch`, `update:status`.
- **9.2 `PurchaseListsTable.vue`** (props `lists`, `loading`, `busy`, `error`, `hasFilters`, `phone`; emite `clear-filters`, `retry`, `create`; `BaseTable` no cartão, `caption` "Listas de compra"): LISTA (nome em negrito, link para `PURCHASE_LIST_ROUTE_NAME`, `truncate`, `title`; `Repeat` 12 px + `frequencyText` em cinza); PRÓXIMA COMPRA (`due_today` → `BaseBadge dot` "Para hoje" `brand`; Inativa → `BaseBadge dot` "Inativa" `neutral`; senão `nextDateShort(next_dates[0])`; sem data "—"); ÚLTIMA COMPRA (código como link e "{situação} · dd/mm" em cinza; "—"); FORNECEDORES (`supplierNamesText`; "Sem fornecedor" cinza com 0); INSUMOS (`items_count`, à direita, `tabular-nums`). Sem botões nem menu na linha. Celular (`stacked`, slot `card`): nome (link) e selo da próxima compra na mesma linha; frequência; "Próxima compra: …" (quando não é selo); última compra; fornecedores; "N insumos"; sem rolagem horizontal em 390 px.
- **9.3 `PurchaseListHeader.vue`** (prop `list` do detalhe; `RouterLink custom`): "Voltar para Listas de compra" (secundário `sm`, `ArrowLeft`); `h1` com o nome + `BaseBadge dot` da situação; linha em cinza `Repeat` + `frequencyText` e, com datas, " · Próxima compra: " + `nextDatesText` (Inativa: só a frequência); ações `w-full sm:w-auto`: "Editar lista" (secundário, `Pencil`) → `PURCHASE_LIST_EDIT_ROUTE_NAME`; "Fazer compra" (primário, `ShoppingCart`) → `PURCHASE_NEW_ROUTE_NAME` com `query: { lista: list.id }`. **Proposta, a aprovar:** "Fazer compra" vale também na lista **Inativa** (a API aceita, decisão leve 5); fica desabilitado, com a dica visível "Todos os insumos desta lista estão inativos." abaixo, quando `canMakePurchase` é falso.
- **9.4 `PurchaseListSummaryCard.vue`:** `BaseCard` com três blocos e divisória vertical (empilhados no celular): **Descrição** (texto ou "Sem descrição" cinza), **Última compra** (código como link, "{situação} · dd/mm/aaaa"; sem compra "Nenhuma compra feita com esta lista" — proposta), **Atualizada** (`formatDate(updated_at)` e "por {updated_by_name}").
- **9.5 `PurchaseListItemsTable.vue`** (props `items`, `removable = false` (a 16 liga), `pendingItemIds = []` (16: incluídos e não salvos); emite `remove(itemId)` só com `removable`): `BaseSectionHeader` com `BaseIconTile` `List`, "Insumos da lista" e `BaseBadge` "N insumos"; colunas INSUMO (nome; `itemMeta`; com `problem`, `BaseBadge amber` com `AlertTriangle` e `listProblemLabel`); FORNECEDOR (`listSupplierText`: nome e detalhe em cinza); ÚLTIMA COMPRA (`listLastPurchaseText`); PREÇO DE REFERÊNCIA (à direita: `formatMoney(reference_price)/unidade`; sem preço `BaseBadge amber` "Sem preço" com `AlertTriangle`; `problem=item_inactive` "—"); ação só com `removable`: `BaseIconButton Trash2` `label` "Remover {insumo} da lista". Rodapé "N insumos" e `Info` + `LIST_QUANTITY_HINT`. Celular: cartões (nome, aviso, fornecedor, "Última compra: …", "Referência: …", lixeira). Ordem: `position`.
- **9.6 `PurchaseListsView.vue`:** `<section aria-labelledby="purchase-lists-title">`; "Voltar para Compras" (→ `PURCHASES_LIST_ROUTE_NAME`), `h1` "Listas de compra", subtítulo aprovado, "Nova lista" (`Plus`) → `PURCHASE_LIST_NEW_ROUTE_NAME`; cartão com `h2 sr-only` "Lista de listas de compra", filtros, tabela e `BaseTableFooter` (`page-size` 20, `noun` `listsNoun`; só com dados e sem erro).
- **9.7 `PurchaseListView.vue`** (prop `listId`; `usePurchaseList`): `PurchaseListHeader`, `PurchaseListSummaryCard` e `BaseCard` com `PurchaseListItemsTable`; avisos por `history.state.notice` (gravação e exclusão da 16) via `useNotice`, como `PurchaseView`.
- **9.8 Estados sem frame (proposta, a aprovar):** lista carregando = `BaseTable loading` (filtros aparecem); trocando página/filtro = linhas esmaecidas e `aria-busy`; erro = `BaseAlert danger` com a mensagem e "Tentar novamente" (sem rodapé); vazia sem filtro = `BaseEmptyState` `ListChecks`, "Nenhuma lista de compra ainda", "Guarde os insumos que você compra sempre e monte a compra a partir da lista.", botão "Nova lista"; sem resultado = "Nenhuma lista encontrada", "Ajuste a busca ou o filtro de situação.", "Limpar filtros"; página além do fim volta à última; detalhe carregando = `BaseSkeleton` (cabeçalho, resumo, 5 linhas); `PURCHASE_LIST_NOT_FOUND` = `BaseEmptyState` `SearchX`, "Lista de compra não encontrada", "Ela pode ter sido excluída ou não pertencer a esta empresa.", "Voltar para Listas de compra"; erro do detalhe = `BaseAlert danger` com "Tentar novamente"; cozinheiro = `forbidden`; celular = cabeçalho empilhado, botões em largura total, tabelas viram cartões.

## 10. Ações e erros

`PURCHASE_LIST_NOT_FOUND` (404) → "não encontrada" (§9); `FORBIDDEN_ROLE` (403) com a tela aberta → mensagem do servidor no erro; `NETWORK_ERROR`, `INTERNAL_ERROR`, `INVALID_RESPONSE` → erro com "Tentar novamente". Decisão pelo `code` (`api-contract.md` §5.4). Nenhuma escrita.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Rotas aninhadas `listas` › `:listId` › `''` (breadcrumb com os dois níveis; a 16 pendura `editar` sem mexer aqui) |
| D2 | A tela não recalcula o calendário: usa `next_dates` e `due_today` do servidor (Purchasing 10 §6.4; o relógio do navegador não decide "hoje") |
| D3 | "Para hoje" no tom `brand`; Ativa `success`; Inativa `neutral` |
| D4 | Avisos por insumo no tom `amber` com `AlertTriangle` (é aviso, não erro: a compra continua possível) |
| D5 | Fornecedor desvinculado com texto próprio ("não está mais vinculado"): o `problem` junta inativo e desvinculado e o `is_active` separa |
| D6 | Colunas "Última compra" e "Fornecedores" na linha e "Última compra" no resumo (Q-F1 B; Purchasing 10 Rev. 2) |
| D7 | Dias da semana copiados da Contagem (uma feature não importa outra; Purchasing 06 D10) |

## 12. Ajustes em outras specs e docs (ao concluir)

A **Revisão 2 da [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md)** precisa estar implementada antes da verificação contra a pilha real; `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

## 13. Critérios de aceite

- [x] `/compras/listas` mostra as listas (nome, frequência, próxima compra ou "Para hoje" ou "Inativa", última compra, fornecedores e insumos) a admin e estoquista; o nome abre o detalhe; sem botões na linha.
- [x] Busca e situação mudam a URL e a lista; recarregar mantém os filtros.
- [x] O detalhe mostra o calendário com "Próxima compra: hoje, sáb 19/12 · depois seg 21/12" (lista Ativa), a descrição, "Atualizada … por …" e, por insumo, fornecedor com a origem, última compra, referência e os avisos.
- [x] "Editar lista" e "Fazer compra" levam às rotas certas (`?lista={id}`); "Fazer compra" desabilitado só quando todos os insumos estão inativos.
- [x] Estados do §9.8; em 390 px, cartões sem rolagem horizontal.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam; `check_harness.py` sem achados.
- [ ] Navegador (skill `verify`, 1280 e 390 px) com a API simulada; pilha real **não verificada** até a Purchasing 10 (backend). **Adiado (2026-12-19):** a tela real quebra até a Purchasing 16 criar as rotas `compras-listas-nova` e `compras-listas-editar` (a branch só se integra no fim da série); a verificação no navegador, já com a pilha real do backend, entra na verificação final da série (roteiro §5).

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
