# Purchasing 01 — Base de Fornecedores e Lista (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 52](../../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (`GET /suppliers`, Rev. 1); Inventory 05 e 48 (rota-mãe `estoque`, botão "Grupos"); Spec 12 (guarda por papel); UI-01 a UI-17 |
| Bloqueia     | [Purchasing 02](./SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md), [03](./SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md), [04](./SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) (usam rota, service e constantes daqui) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 7, 8; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-05; [revisões do design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §5 (Q3); Figma Fornecedores 01 · Lista (`2083:1190`, [links](../../../docs/purchasing/figma/LINKS.md)); [aprendizado](../../../docs/purchasing/learn/2026-12-18-suppliers-design-stops-at-main-screens.md) |

> **Série de frontend de Fornecedores (Onda 1):** Purchasing 01 (esta), 02 (cadastrar), 03 (editar), 04 (insumos e preços). Uma branch, um commit por spec, um PR no fim.
>
> **Revisão 1 (2026-12-18) — Fornecedores no menu Estoque (usuário):** por ora os fornecedores vivem **no módulo Estoque**: `/estoque/fornecedores`, breadcrumb "Início › Estoque › Fornecedores" e botão "Fornecedores" na Visão Geral de Estoque; `/compras` segue placeholder. Na Onda 3 passam para Compras. O código segue na feature `purchasing`. Altera §1 a §5, §9.6, D1, D2, critérios e casos 17 e 23 a 27.
>
> **Revisão 2 (2026-12-18) — implementação:** (1) verificação no navegador com API simulada (`page.route`): pilha real "não verificada"; (2) apoio fora da lista: `features/inventory/README.md` e `docs/nav/SUMMARY.md`; (3) `route.ts` do `purchasing` importa `SUPPLIERS_ROUTE_NAME` de `shared/layout/MainLayout/navigation.ts`; (4) o selo de situação leva o ponto (`dot`) e as células de linha inativa herdam a cor esmaecida (`rowMuted`). **Fidelidade** (frame `2083:1190`, 1280/768/390 px): bate com o frame; diferenças aceitas: rodapé `BaseTableFooter` (D7), sem paginação com uma página só, breadcrumb "Estoque" (Rev. 1), menu lateral do sistema; 768 px mantém a tabela; 390 px vira cartões sem rolagem horizontal; placeholder da busca cortado em 390 px.
>
> **Revisão 3 (2026-12-19) — Fornecedores passa para Compras ([Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md), D1 cumprida):** rotas filhas de `compras` (`/compras/fornecedores…`; nomes `compras-fornecedores`, `compras-fornecedor-novo`, `compras-fornecedor`), breadcrumb "Início › Compras › Fornecedores", `/estoque/fornecedores…` redirecionam com a `query`, o botão saiu da Visão Geral de Estoque (volta no cabeçalho de Compras, Purchasing 18). `SUPPLIERS_ROUTE_NAME` voltou para `features/purchasing/route.ts`.

## 1. Objetivo

Primeira tela real do módulo: a **lista de fornecedores** em `/estoque/fornecedores` (F-05), aberta por botão "Fornecedores" da Visão Geral de Estoque. Cria também a **base da feature `purchasing`** das três specs seguintes: rotas, constantes, tipos, schemas zod, `service.ts` e chaves de consulta.

## 2. Escopo

**Dentro:** rota `fornecedores` **filha de `estoque`** (lista) e nomes de `novo` e `:supplierId` (rotas nas 02 e 03); botão "Fornecedores" ao lado de "Grupos", só admin e estoquista; acesso só admin e estoquista (cozinheiro sem botão e `forbidden` pela URL; decisão 3); lista paginada com busca por fornecedor ou vendedor, filtro de situação, vendedor principal, nº de vendedores e de insumos, menu ⋮ só com "Editar fornecedor" (Q3 A), linha também abre o Editar pelo nome; estados sem frame (carregando, erro com "Tentar novamente", vazia, sem resultado, erro de permissão da API) e cartões no celular; `service.ts` (`listSuppliers`), schemas zod `SupplierListOut`, `SupplierOut`, `VendorOut`; README da feature e docs.

**Fora:** cadastrar (02), editar/situação/vendedores (03), insumos e preços (04); inativar/reativar pelo menu ⋮ (Q3 A); os três cards e a tabela "Compras por Fornecedor" do frame antigo (removidos pelo design); fornecedor no detalhe do insumo e na Nova movimentação; qualquer mudança no backend; Visão Geral, pedido e recorrência (Ondas 2 e 3); item "Fornecedores" no menu lateral (D2).

## 3. Figma (resumo)

Arquivo `uQ1EIUdvEy6pG1Uu570cXb`, frame "Fornecedores 01 · Lista" (`2083:1190`, 1280 px, lido em 2026-12-18). Textos: título "Fornecedores"; subtítulo "Cadastre fornecedores e vendedores e mantenha o preço dos insumos que cada um vende."; botão primário "Cadastrar fornecedor" (`Plus`) → `estoque-fornecedor-novo`; busca "Buscar por fornecedor ou vendedor" (`aria-label` "Buscar fornecedor"); select "Todas as situações" (Ativos, Inativos; rótulo "Filtrar por situação"); colunas FORNECEDOR · VENDEDOR PRINCIPAL · INSUMOS (à direita, `tabular-nums`, `0` em cinza) · SITUAÇÃO · menu ⋮ (rótulo só para leitores de tela); fornecedor com nome em negrito e "2 vendedores", "1 vendedor" ou "Sem vendedores"; vendedor principal com nome e telefone `(11) 98765-4321` (`formatPhone`) ou "Sem vendedor" em cinza; selo verde "Ativo" / cinza "Inativo" (`BaseBadge`) e linha inativa esmaecida (`rowMuted`). **Diferenças do frame (a spec vence):** rodapé = `BaseTableFooter` ("Exibindo 1 a 7 de 7 fornecedores", UI-04); menu ⋮ com "Editar fornecedor"; breadcrumb "Início › Estoque › Fornecedores" (Rev. 1); botão "Fornecedores" na Visão Geral de Estoque (secundário, `Truck`, §9.6, a aprovar) e cartões no celular (§9.2) não desenhados; nomes e telefones do frame só como dados fictícios de teste.

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: `README.md` (alterar, tabela do primeiro nível); `route.ts` (alterar: `supplierRoutes`, nomes de rota; o placeholder `compras` não muda); `constants.ts` (§8.1); `types.ts` (§7.3); `utils.ts` (§8.3); `service.ts` + `service.test.ts`; `schemas/supplier.schema.ts` (§7.1), `schemas/supplier-filters.schema.ts` (§7.2) + `.test.ts`; `composables/useSupplierFilters.ts`, `composables/useSuppliers.ts`; `components/SupplierFilters.vue`, `SuppliersTable.vue` + `.test.ts`, `SupplierActionsMenu.vue`; `views/SuppliersView.vue` + `.test.ts` (todos criar; `views/PurchasingView.vue` fica).

Fora de `features/purchasing/` (código de outros módulos, **incluído pela Revisão 1**):

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/layout/MainLayout/navigation.ts` | alterar | `SUPPLIERS_ROUTE_NAME = 'estoque-fornecedores'` ao lado de `LOGOUT_ROUTE_NAME` (`shared/` não importa de `features/`; o `inventory` não importa o `purchasing`) |
| `frontend/src/features/inventory/route.ts` | alterar | `createInventoryRoutes(extraChildren = [])` (como `createSettingsRoutes`); `inventoryRoutes` segue exportado como `createInventoryRoutes()` |
| `frontend/src/router.ts` | alterar | `...createInventoryRoutes(supplierRoutes)` no lugar de `...inventoryRoutes` |
| `frontend/src/features/inventory/views/InventoryView.vue` | alterar | Botão "Fornecedores" (§9.6) |
| `frontend/src/features/inventory/views/InventoryView.test.ts`, `route.test.ts`, `frontend/src/router.test.ts` | alterar | Casos 26 e 27; 23; 24 |
| `frontend/src/features/inventory/README.md` | alterar, se citar a Visão Geral | Linha sobre o botão e as rotas penduradas por `router.ts` |

## 5. Rota e navegação

`route.ts` exporta `SUPPLIER_NEW_ROUTE_NAME = 'estoque-fornecedor-novo'` (rota na 02), `SUPPLIER_EDIT_ROUTE_NAME = 'estoque-fornecedor'` (rota na 03) e `supplierRoutes`: filho de `estoque` com `path: 'fornecedores'`, pai **sem nome**, `meta: { title: 'Fornecedores', roles: ['admin', 'stockist'] }` e filho `path: ''` nome `SUPPLIERS_ROUTE_NAME` com `SuppliersView.vue` carregada sob demanda. A 02 acrescenta `novo` **antes** de `:supplierId`; a 03 acrescenta `:supplierId` (o breadcrumb lê `route.matched`; `_shared/2026-12-12-breadcrumb-needs-nested-routes.md`).
- "Estoque" fica ativo no menu em toda página abaixo. A rota-filha declara `roles` e o guarda exige que **toda** rota casada aceite o papel (`hasRequiredRoles`): o cozinheiro cai em `forbidden`. "Compras" e `/compras` não mudam. Título da aba "Fornecedores · RistoApp"; `<h1>` "Fornecedores".

## 6. Contrato consumido

`GET /inventory/suppliers` (`baseURL` já tem `/api/v1`): `page`, `page_size` (`SUPPLIERS_PAGE_SIZE = 20`), `search?`, `status?` (`active` | `inactive`) → `PaginatedResponse[SupplierListOut]`. Erros tratados: `FORBIDDEN_ROLE` (403), rede, 5xx. Ordem fixa pelo backend (a tela não ordena). `search` só quando preenchido, ≤ 120 caracteres, nunca telefone (`api-contract.md` §1.5 e §4.5); `status` só com Ativos ou Inativos. `Cache-Control: no-store` já vem do backend.

## 7. Schemas

- **7.1 `schemas/supplier.schema.ts`** (espelha a Inventory 52 §5; constantes de limite aqui): `SUPPLIER_NAME_MAX = 120`, `SUPPLIER_DESCRIPTION_MAX = 500`, `VENDOR_NAME_MAX = 150`, `VENDORS_PER_SUPPLIER_MAX = 10`. `vendorSchema`: `id` (uuid), `name`, `phone` (só dígitos; a tela formata), `is_primary`. `supplierListEntrySchema`: `id`, `name`, `is_active`, `primary_vendor` (vendor | null), `vendor_count`, `item_count` (inteiros ≥ 0), `updated_at` (ISO com offset). `supplierSchema`: `id`, `name`, `description | null`, `is_active`, `vendors` (principal primeiro, depois por nome), `item_count`, `created_at`, `updated_at`.
- **7.2 `schemas/supplier-filters.schema.ts`** (como `group-filters.schema.ts`): `supplierQuerySchema` com `busca` (trim, ≤ 120, padrão `''`), `situacao` (`ativos` | `inativos`; outro valor = todos), `pagina` (inteiro ≥ 1, padrão 1; `0`/`x` → 1); `readSupplierQuery(query)` e `toSupplierQuery(filters)` (omite o vazio). `SupplierFilters = { search; status: 'all'|'active'|'inactive'; page }`. Parâmetro repetido vale o primeiro.
- **7.3 `types.ts`:** `Vendor`, `SupplierListEntry`, `Supplier`, `SupplierFilters`, `SupplierStatusFilter`, `Paginated<T>` (`{ data; meta: { page, page_size, total_items, total_pages } }`).

## 8. Dados

- **8.1 `constants.ts`:** `SUPPLIERS_PAGE_SIZE = 20`, `SEARCH_DEBOUNCE_MS = 300`, `purchasingKeys` (`all`, `suppliers(filters)`, `supplier(id)`, `supplierItems(id, page)`, `itemOptions(id, search)`; toda escrita invalida `purchasingKeys.all`).
- **8.2 `service.ts`:** `supplierService.listSuppliers(filters)` → `http.get('/inventory/suppliers', { params: toSupplierParams(filters) })` → `paginatedEnvelope(supplierListEntrySchema).parse` → `{ data, meta }`; sem tratar erro nem navegar. As 02 a 04 acrescentam funções ao mesmo objeto.
- **8.3 `utils.ts`:** `suppliersNoun(count)`, `vendorCountText(count)` ("Sem vendedores" | "1 vendedor" | "N vendedores"), `formatDate(iso)` (pt-BR; cópia da do `inventory`). Telefone: `formatPhone` de `@/shared/utils/phone`.
- **8.4 Composables:** `useSupplierFilters()` (como `useGroupFilters`: `filters` de `route.query`, `searchText` com `refDebounced` 300 ms, `hasActiveFilters`, `applySearch`, `setStatus` (volta à página 1), `setPage`, `clear()`; `router.replace`; voltar/avançar atualizam o campo); `useSuppliers(filters)` (`useQuery` com `purchasingKeys.suppliers`, `keepPreviousData`).

## 9. Componentes

- **9.1 `SupplierFilters.vue`:** `BaseFilterBar` com `BaseInput type="search"` (`Search`, `maxlength` 120, placeholder e `aria-label` do §3, `clearable`, `clear-label` "Limpar busca"; Enter e limpar aplicam) e `BaseSelect` (`label` "Filtrar por situação", `md:w-52`, `highlighted` se ≠ "Todas as situações"; opções `all`, `active`, `inactive`). Emite `applySearch` e `update:status`.
- **9.2 `SuppliersTable.vue`:** props `suppliers`, `loading`, `busy`, `error`, `hasFilters`, `phone`; emite `clear-filters`, `retry`, `create`. `BaseTable` (`row-muted` = `!is_active`, `caption` "Fornecedores"); nome = `RouterLink` para `SUPPLIER_EDIT_ROUTE_NAME` (`params.supplierId`, `truncate`, `title`); tabela dentro do cartão da tela (sem borda, como `GroupsTable`). **Celular** (`useMediaQuery('(max-width: 639px)')`, `BaseTable :stacked`, slot `card`): em coluna, nome (link) com selo; "N vendedores"; principal (nome e telefone) ou "Sem vendedor"; "N insumos"; ⋮ no canto; sem rolagem horizontal em 390 px.
- **9.3 Estados sem frame:** carregando = linhas esqueleto (filtros já aparecem); trocando página/filtro = linhas esmaecidas e `aria-busy`; erro = `BaseAlert danger` com `toApiError(...).message` e "Tentar novamente" (`refetch`), sem rodapé (inclui `FORBIDDEN_ROLE` com a tela aberta); vazia sem filtro = `BaseEmptyState` (`Truck`, "Nenhum fornecedor cadastrado", "Cadastre o primeiro fornecedor para vincular insumos e preços.", botão "Cadastrar fornecedor"); sem resultado = "Nenhum fornecedor encontrado", "Ajuste a busca ou o filtro de situação." e botão secundário "Limpar filtros"; cozinheiro = guarda manda para `forbidden`; página além do fim volta à última existente (como `GroupsView`).
- **9.4 `SupplierActionsMenu.vue`:** `BaseDropdownMenu` (`align="end"`, `width="md"`), gatilho `BaseIconButton` (`EllipsisVertical`, rótulo "Ações para {nome}"); item "Editar fornecedor" (`Pencil`) emite `edit(supplier)`; a view navega.
- **9.5 `SuppliersView.vue`:** `<section aria-labelledby="suppliers-page-title">`; cabeçalho com `h1`, subtítulo e botão "Cadastrar fornecedor" (`Plus`, `w-full sm:w-auto`); cartão com `h2 sr-only` "Lista de fornecedores", `SupplierFilters`, `SuppliersTable`, `BaseTableFooter` (`page-size` 20, `noun` `suppliersNoun`; só com dados e sem erro). Sem regra de negócio.
- **9.6 Botão "Fornecedores" na Visão Geral de Estoque (sem frame, a aprovar):** em `InventoryView.vue`, em `data-part="header-actions"`, depois de "Grupos" e antes de "Importar insumos": `RouterLink custom` + `BaseButton` secundário (`Truck`, `w-full sm:w-auto`) para `{ name: SUPPLIERS_ROUTE_NAME }`; `v-if="canEdit"` (cozinheiro não vê); sem contador.

## 10. Ações e erros

Lista vazia → estados do §9.3; `FORBIDDEN_ROLE` (403) → guarda de rota (ou mensagem do servidor no estado de erro); `NETWORK_ERROR`, `INTERNAL_ERROR` → erro com "Tentar novamente"; `INVALID_RESPONSE` → erro com a mensagem do `ApiError`. Decisão sempre pelo `code` (`api-contract.md` §5.4). Nenhuma escrita.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Fornecedores vive no módulo **Estoque** até a Onda 3 (usuário, Rev. 1); `/compras` segue placeholder; na Onda 3 só muda onde `router.ts` pendura as rotas |
| D2 | Acesso por botão da Visão Geral de Estoque, sem item novo no menu; só admin e estoquista (`roles` na rota-filha e `v-if="canEdit"`); decisão 3 |
| D3 | Menu ⋮ só com "Editar fornecedor"; a linha abre o Editar pelo nome (Q3 A: inativar fica no Editar) |
| D4 | Filtros na URL (`busca`, `situacao`, `pagina`), como grupos e insumos |
| D5 | `page_size` 20 |
| D6 | `supplierSchema`, `vendorSchema` e constantes de limite nascem aqui (02 e 03 os usam) |
| D7 | Rodapé `BaseTableFooter`, não o texto do frame (UI-04) |
| D8 | Cartões no celular com `useMediaQuery` da VueUse (`useScreen` é do `stock-count`; feature não importa feature) |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/SUMMARY.md` (novo) e `CHANGELOG.md`; `docs/purchasing/README.md`; `docs/nav/SUMMARY.md`, `docs/inventory/SUMMARY.md` e `CHANGELOG.md` (botão "Fornecedores"); `docs/purchasing/ACORDO.md` §3 e §5 e `figma/LINKS.md` (Fornecedores no menu Estoque até a Onda 3, **(corrigido)**); `.agent/AGENT.md` §1 e `CODEMAP.md`; `specs/purchasing/README.md`; README da feature.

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
