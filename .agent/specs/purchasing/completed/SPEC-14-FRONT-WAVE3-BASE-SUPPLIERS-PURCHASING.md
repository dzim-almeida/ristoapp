# Purchasing 14 — Base da Onda 3 e Fornecedores no menu Compras (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 05 a 09 de frontend](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (feature, rotas `compras`, `purchaseService`, chaves); [Purchasing 01 a 04 de frontend](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) (telas de Fornecedores); backend [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) **com a Revisão 2** (`/purchase-lists`) e [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (`source_list`), só para a parte das listas (gate) |
| Bloqueia     | Purchasing 15 a 19 de frontend (usam schemas, `purchaseService`, chaves e nomes de rota daqui) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisão 3 e §3 ("Fornecedores no menu Compras"); [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) V-03; decisões 3 e 8 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §1; [Purchasing 01 de frontend](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) Rev. 1 e D1. Frames: breadcrumbs de "Listas de compra 01 a 03" (`2149:2372`, `2149:2485`, `2149:2600`) e botão "Fornecedores" do "Visão Geral 01" (`2149:2261`) |

> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), com os desenhos mínimos "proposta, a aprovar" que traz; o que o usuário pedir diferente na verificação visual entra como Revisão.
>
> **Revisão 1 (2026-12-19) — implementação:** (1) o contrato real do backend (`purchase_lists.py`, `purchases.py`) foi lido antes dos schemas e confere com o §7; (2) Purchasing 10 e 11 já estavam em `completed/`, a pilha real das listas pôde ser exercitada (as telas só chegam nas 15 a 17); (3) apoio fora da lista: `PurchasesTable.test.ts`, `PurchasesView.test.ts`, `utils.test.ts`, `service.test.ts` (fixtures com `source_list: null`) e `features/inventory/README.md`; (4) verificação no navegador (Chromium, 1280 e 390 px, backend e Vite locais, Postgres 16, conta de admin fictícia): `/estoque/fornecedores?busca=alvorada&pagina=2` abre `/compras/fornecedores` com a mesma `query`, `/estoque/fornecedores/novo` abre `/compras/fornecedores/novo`, breadcrumb "Início › Compras › Fornecedores (› Cadastrar fornecedor)", item "Compras" ativo, Visão Geral de Estoque com "Grupos", "Importar insumos" e "Novo Insumo" sem "Fornecedores", sem erro de console. **Não verificado no navegador:** o cozinheiro em `/compras/fornecedores` e no endereço antigo (coberto pelo caso 14 do `route.test.ts`).
>
> **Série de frontend da Onda 3:** 14 (esta), 15 (Listas: lista e detalhe), 16 (Nova lista e Editar lista), 17 (Nova compra a partir da lista), 18 (Visão Geral), 19 (Análise de preços). Uma branch (`feat/purchasing`), um commit por spec, um PR no fim. Roteiro: [`ROTEIRO-IMPLEMENTACAO-ONDA-3.md`](../ROTEIRO-IMPLEMENTACAO-ONDA-3.md).
>
> **Gate (original):** a parte de **Fornecedores** (§5.2) não depende de backend novo; a das **listas** (§7 e §8) ficava **não verificada contra a pilha real** até as Purchasing 10 e 11 estarem na branch (até lá, `axios-mock-adapter` e `page.route`; ver Rev. 1 item 2).

## 1. Objetivo

Preparar a Onda 3 no frontend e cumprir a decisão 8 do design: **Fornecedores passa do Estoque para Compras**. Rotas `/compras/fornecedores…` (as antigas `/estoque/fornecedores…` redirecionam), breadcrumb "Início › Compras › Fornecedores", botão "Fornecedores" fora da Visão Geral de Estoque (volta no cabeçalho de Compras, Purchasing 18). Cria a **base das listas de compra**: schemas zod da Purchasing 10, `source_list` na compra (Purchasing 11), funções do `purchaseService`, chaves e nomes de rota.

## 2. Escopo

**Dentro:** rotas de Fornecedores filhas de `compras` (`fornecedores`, `fornecedores/novo`, `fornecedores/:supplierId`) com nomes novos e redirecionamento das três antigas preservando `query`; `SUPPLIERS_ROUTE_NAME` sai de `shared/layout/MainLayout/navigation.ts` para `features/purchasing/route.ts`; botão "Fornecedores" removido de `InventoryView`; schemas `purchase-list.schema.ts` e `source_list` em `purchaseListEntrySchema` e `purchaseSchema`; `purchaseService`: `listPurchaseLists`, `getPurchaseList`, `createPurchaseList`, `updatePurchaseList`, `deletePurchaseList` (`createPurchase` aceita `source_list_id`); chaves `purchaseLists(filters)` e `purchaseList(listId)`; nomes de rota das listas (rotas nas 15 e 16, como Purchasing 05 D9); README da feature e `docs/nav/SUMMARY.md`.

**Fora:** telas das listas (15, 16), Nova compra a partir da lista (17), Visão Geral (cartões, filtros, botões, menu ⋯: 18), Análise de preços (19); **subitem** "Fornecedores" na barra lateral (o menu é plano, `useNavigation` lê só `meta.nav` de rotas com nome; "no menu Compras" = dentro do módulo, item "Compras" ativo e caminho "Início › Compras › Fornecedores", D2); mudar as telas de Fornecedores (só o lugar das rotas e os nomes).

## 3. Figma (resumo)

Lido pelo Figma MCP (`get_metadata`) em 2026-12-19; imagem não baixada (proxy, `_shared/2026-10-13-figma-screenshot-blocked-render-svg.md): **comparação visual não verificada contra o frame.** Frames: Visão Geral 01 (`2149:2261`: botão "Fornecedores" `Building` no cabeçalho de Compras; a 18 o coloca, aqui só a rota); Listas de compra 01 (`2149:2372`: "Início › Compras › Listas de compra"), 02 (`2149:2485`: "… › Hortifrúti da semana"), 03 (`2149:2600`: "… › Editar"). Sem frame ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)): "Fornecedores no menu Compras: só rota, menu e redirecionamento" (telas da Onda 1 intactas: `2083:1190`, `2085:1297`, `2085:1535`, só com o breadcrumb novo). **Diferenças:** nome da lista no breadcrumb = título estático "Lista de compra" (a navegação não lê título dinâmico, Inventory 48 D5; o nome vai no `h1`); breadcrumb de Fornecedores "Início › Compras › Fornecedores". **3.1 Campo do frame × API:** "CP-0047 · da lista …" = `PurchaseListOut.source_list.name` (Purchasing 11 §5); "Criada a partir da lista {nome}" = `source_list` do `PurchaseOut` depois de salvar (antes, o nome do detalhe da lista); campos das listas = `PurchaseListRowOut`/`DetailOut`/`ItemOut` (Purchasing 10 §5, §7.1).

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `README.md` (propósito Onda 3 e tabela), `route.ts` (§5), `constants.ts` (§8.1), `types.ts` (§7.3), `service.ts` + `service.test.ts` (casos 1 a 7), `purchase.fixtures.ts` (listas e `source_list` fictícios), `schemas/purchase.schema.ts` (`sourceListSchema`), `views/SupplierCreateView.vue` e `SupplierEditView.vue` (`SUPPLIERS_ROUTE_NAME` de `../route`); **criar** `schemas/purchase-list.schema.ts` + `.test.ts` (casos 8 a 11).

Fora da feature (a aprovação cobre):

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/router.ts` | alterar | `createInventoryRoutes(supplierRedirectRoutes)` no lugar de `supplierRoutes`; `purchasingRoutes` já inclui Fornecedores |
| `frontend/src/shared/layout/MainLayout/navigation.ts` | alterar | Remove `SUPPLIERS_ROUTE_NAME` |
| `frontend/src/features/inventory/views/InventoryView.vue` | alterar | Remove o botão "Fornecedores", o import do nome e o `Truck` se sem uso |
| `frontend/src/features/inventory/views/InventoryView.test.ts` | alterar | Caso 16: sem botão "Fornecedores"; a rota simulada `estoque-fornecedores` sai |
| `frontend/src/features/inventory/route.test.ts` | alterar | Casos 12 a 15: testes de `/estoque/fornecedores…` viram redirecionamento; abertura, breadcrumb e papel vão para `/compras/fornecedores…` |
| `frontend/src/router.test.ts` | alterar | Caso 17: o estoquista abre `/compras/fornecedores`, item ativo "Compras" |
| `features/purchasing/**/*.test.ts` com `/estoque/fornecedores` | alterar | Só troca de caminho e nome nas rotas simuladas (`SuppliersTable`, `DeliveryLinesEditor`, `PurchaseReceive`, `SupplierCreateView`, `SupplierEditView`, `SuppliersView`, `useCreateSupplier`); nenhuma asserção muda |
| `.agent/docs/nav/SUMMARY.md`, `.agent/CODEMAP.md` | alterar | Fornecedores em `/compras/fornecedores`; redirecionamento das antigas; `CODEMAP` se citar |

Base: `SUPPLIERS_ROUTE_NAME` estava em `navigation.ts`, usado fora da feature só por `InventoryView.vue` (o botão) e `inventory/route.test.ts`; `SUPPLIER_EDIT_ROUTE_NAME` é importado por `DeliveryLinesEditor`, `SuppliersTable`, `SuppliersView`, `useCreateSupplier` (a troca do valor basta); `createInventoryRoutes(extraChildren)` pendura filhas em `estoque`; o menu é plano e marca ativo o registro mais específico com `meta.nav` (sob `compras`, "Compras" fica ativo); o detalhe do insumo (Inventory 56) e a Nova movimentação (Transactions 23) não ligam para as rotas de Fornecedores.

## 5. Rota e navegação

- **5.1 Nomes (`route.ts`):** `SUPPLIERS_ROUTE_NAME = 'compras-fornecedores'` (movido de `shared/layout`, D3), `SUPPLIER_NEW_ROUTE_NAME = 'compras-fornecedor-novo'`, `SUPPLIER_EDIT_ROUTE_NAME = 'compras-fornecedor'`; listas (rotas nas 15 e 16): `PURCHASE_LISTS_ROUTE_NAME = 'compras-listas'`, `PURCHASE_LIST_NEW_ROUTE_NAME = 'compras-listas-nova'`, `PURCHASE_LIST_ROUTE_NAME = 'compras-listas-lista'` (detalhe), `PURCHASE_LIST_EDIT_ROUTE_NAME = 'compras-listas-editar'` (`compras-lista` já é a lista de **compras**, 05: prefixo `compras-listas-` evita colisão).
- **5.2 Fornecedores dentro de `compras`:** `purchasingRoutes[0].children` = `''` (lista de compras), `supplierChildren` (`path: 'fornecedores'`, pai sem nome, `meta.title: 'Fornecedores'`, filhos `''` → `SUPPLIERS_ROUTE_NAME` (`SuppliersView`), `'novo'` → `SUPPLIER_NEW_ROUTE_NAME` (`meta.title: 'Cadastrar fornecedor'`), `':supplierId'` → `SUPPLIER_EDIT_ROUTE_NAME` (`props: true`, `meta.title: 'Fornecedor'`), todos com `import()` sob demanda), (as 15 e 16 acrescentam `listas`), `nova` e `:purchaseId` como hoje; segmentos estáticos antes de `:purchaseId`. **Redirecionamentos** (`supplierRedirectRoutes`, filhas de `estoque`, mantêm a `query`): `fornecedores` → `SUPPLIERS_ROUTE_NAME`; `fornecedores/novo` → `SUPPLIER_NEW_ROUTE_NAME`; `fornecedores/:supplierId` → `SUPPLIER_EDIT_ROUTE_NAME` com `params.supplierId` e `query`.
- `roles` saem do pai `fornecedores` (o pai `compras` já restringe a admin e estoquista); o cozinheiro em `/estoque/fornecedores` é redirecionado e cai em `forbidden`. O export `supplierRoutes` sai. Breadcrumb "Início › Compras › Fornecedores", "… › Cadastrar fornecedor", "… › Fornecedor"; títulos da aba e "Voltar para Fornecedores" sem mudança (por nome).

## 6. Contrato consumido

Prefixo `/api/v1/purchasing`: `GET /purchase-lists` (`page`, `page_size`, `status?` `active|inactive`, `search?`) → `PaginatedResponse[PurchaseListRowOut]` (Purchasing 10 §4.1); `POST /purchase-lists` (`CreatePurchaseListRequest`) → `201 PurchaseListDetailOut` (10 §4.2); `GET /purchase-lists/{list_id}` → `PurchaseListDetailOut` (10 §4.3); `PATCH /purchase-lists/{list_id}` (`UpdatePurchaseListRequest`: `expected_updated_at`, `item_ids` completo) → `PurchaseListDetailOut` (10 §4.4); `DELETE /purchase-lists/{list_id}` → `204` (10 §4.5); `POST /purchases` aceita `source_list_id?` → `PurchaseOut` com `source_list` (Purchasing 11 §4); `GET /purchases` e `GET /purchases/{id}` ganham `source_list: { id: uuid | null, name } | null` (11 §5). Os erros são tratados pelas telas (15 a 17); o service não trata erro.

## 7. Schemas

- **7.1 `purchase-list.schema.ts`** (espelha Purchasing 10 §5; enums fechados de propósito, sem `.catch`: valor novo do backend é mudança de contrato): constantes `PURCHASE_LIST_NAME_MIN = 2`, `PURCHASE_LIST_NAME_MAX = 120`, `PURCHASE_LIST_DESCRIPTION_MAX = 500`, `PURCHASE_LIST_ITEMS_MAX = 100`, `PURCHASE_LISTS_MAX = 50`; `purchaseListFrequencySchema` (`daily|weekly|biweekly|monthly`), `purchaseListStatusSchema` (`active|inactive`), `purchaseListProblemSchema` (`item_inactive|supplier_unavailable`); calendário: `frequency`, `weekdays` (inteiros 1 a 7, ISO, ou `null`), `month_day` (1 a 31 ou `null`); `purchaseListRowSchema`: `id`, `name`, calendário, `status`, `next_dates` (≤ 2 datas `YYYY-MM-DD`; `[]` se inativa), `due_today`, `items_count`, `updated_at`; `listSupplierSchema` (= `OrderSupplierOut`): `id`, `name`, `is_active`, `primary_vendor { name, phone } | null`; `purchaseListItemSchema`: `id`, `position`, `item`, `category`, `balance`, `packages`, `supplier | null`, `supplier_source | null`, `reference_price | null` (por unidade de exibição), `reference_source | null`, `last_purchase { quantity_display, unit_price, date } | null`, `problem | null`; `purchaseListDetailSchema`: `id`, `name`, `description | null`, calendário, `starts_on`, `timezone`, `status`, `next_dates`, `due_today`, `items_count`, `items_with_problem`, `created_at`, `created_by_name`, `updated_at` (token do PATCH), `updated_by_name`, `items`. **Q-F1 respondida (usuário, 2026-12-19: B):** a [Purchasing 10 Rev. 2](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) acrescenta `listLastPurchaseSchema` (`id`, `code` `/^CP-\d{4,}$/`, `status` `placed|completed|cancelled` (nunca rascunho), `receiving`, `date` = `placed_at`); `purchaseListRowSchema` ganha `last_purchase | null`, `supplier_names` (≤ 3) e `suppliers_count`; `purchaseListDetailSchema` ganha `last_purchase | null`.
- **7.2 `purchase.schema.ts`:** `sourceListSchema` = `{ id: uuid | null (null após a lista ser excluída), name }`; `purchaseListEntrySchema` e `purchaseSchema` ganham `source_list: sourceListSchema.nullable()`, campo **obrigatório** (a API sempre o manda); fixtures da Onda 2 ganham `source_list: null`.
- **7.3 `types.ts`:** `PurchaseListRow`, `PurchaseListDetail`, `PurchaseListItem`, `PurchaseListFrequency`, `PurchaseListStatus`, `PurchaseListProblem`, `SourceList` (`z.infer`); `PurchaseListFilters = { status: 'all'|'active'|'inactive'; search; page }` (usado pela 15); `CreatePurchaseListBody`, `UpdatePurchaseListBody` (espelho da Purchasing 10 §5); `CreatePurchaseBody` ganha `source_list_id?`.

## 8. Dados

- **8.1 `constants.ts`:** `PURCHASE_LISTS_PAGE_SIZE = 20`; `purchasingKeys` ganha `purchaseLists(filters)` (`['purchasing','purchase-lists',filters]`) e `purchaseList(listId)` (`['purchasing','purchase-list',listId]`); toda escrita de lista invalida `purchasingKeys.all`.
- **8.2 `service.ts` (no mesmo `purchaseService`, D7):** `listPurchaseLists(filters, pageSize = PURCHASE_LISTS_PAGE_SIZE)` (`status` só se ≠ `all`; `search` só se preenchido), `getPurchaseList(listId)`, `createPurchaseList(body)`, `updatePurchaseList(listId, body)`, `deletePurchaseList(listId)`; cada leitura valida com o schema (`envelope`/`paginatedEnvelope`). `createPurchase(body)` não muda de assinatura (`source_list_id` no corpo quando existir, Purchasing 17).

## 9. Componentes

Nenhum novo. Em `InventoryView.vue` sai o `RouterLink` do botão "Fornecedores" (e o comentário "Suppliers live under Estoque until Wave 3"); ficam "Grupos", "Importar insumos" e "Novo Insumo".

## 10. Ações e erros

Sem escrita. Favorito antigo `/estoque/fornecedores?busca=x&pagina=2` abre `/compras/fornecedores?busca=x&pagina=2` (a `query` passa); `/estoque/fornecedores/{id}` abre `/compras/fornecedores/{id}`; cozinheiro em `/compras/fornecedores` ou no endereço antigo → `forbidden`.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Fornecedores vira filho de `compras`, com redirecionamento das três rotas antigas preservando a `query` (decisão 8 do design; favoritos da Onda 1 seguem funcionando) |
| D2 | Sem subitem na barra lateral; o item "Compras" fica ativo nas telas de Fornecedores (menu plano; subitens seriam mudança de `shared/layout`, spec da série UI) |
| D3 | `SUPPLIERS_ROUTE_NAME` volta para `features/purchasing/route.ts` (morava em `shared/` só porque o Estoque ligava para ele) |
| D4 | Nomes `compras-fornecedores`, `compras-fornecedor-novo`, `compras-fornecedor` (padrão `<módulo>-<tela>`) |
| D5 | Os nomes das rotas das listas nascem aqui; as rotas, nas 15 e 16 (como a Onda 2; sem tela provisória) |
| D6 | Schemas das listas com enums fechados e `source_list` obrigatório (nullable): campo ausente é erro de contrato (`_shared/2026-11-06-list-fixture-copied-from-detail.md`) |
| D7 | Funções das listas no mesmo `purchaseService` (mesma API `/purchasing`) |

## 12. Ajustes em outras specs e docs (ao concluir)

[Purchasing 01 de frontend](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) (nota: Fornecedores em `/compras/fornecedores`; botão saiu; D1 cumprida); `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `docs/nav/SUMMARY.md`; `docs/inventory/CHANGELOG.md`; `features/purchasing/README.md`; [índice](../README.md).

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
