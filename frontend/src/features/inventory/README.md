# `frontend/src/features/inventory/` — Estoque: insumos, grupos e detalhe

> Visão geral do estoque, cadastro e detalhe do insumo, grupos de insumo (com as categorias) e troca de unidade de medida.

## Propósito

Exibe saldo (com "contado há X dias"), faixa de estoque, custo médio, fardos, lotes e histórico do insumo, e o aviso da última contagem completa. Hospeda o diálogo "Ler etiqueta" do app e o do aparelho compartilhado (Operational 10: lista sem gravar, PIN no fim, tudo ou nada), que outras features abrem pela ponte `shared/composables/useLabelReading`. As telas do Estoque são do admin e do estoquista: o cozinheiro não as vê no menu e recebe "Acesso negado" pela URL (Inventory 34). As movimentações do estoque vivem na feature `movements`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `createInventoryRoutes(extraChildren)` (o `router.ts` pendura sob `estoque` os redirecionamentos dos endereços antigos de fornecedores, `supplierRedirectRoutes`, da feature `purchasing`; as telas moraram em `/compras/fornecedores` desde a Purchasing 14), `inventoryRoutes` e os nomes das rotas (visão geral, grupos e detalhe do grupo, novo insumo, importação, detalhe, troca de unidade de medida, só do admin); `inventoryDeviceRoutes` ("Ler etiqueta" e "Insumos" do menu do aparelho) |
| `device/` | A leitura da etiqueta no aparelho (Operational 10): `service.ts` (`deviceInventoryService`), `label-batch.ts` (lista → operações do lote, resumo, recusa), `useDeviceLabelReading`, `DeviceLabelReadingHost`, `DeviceLabelReadingDialog`, `DeviceReadList`, `DeviceLabelResult` e `DeviceLabelReadingView`; `DeviceItemsView` (Insumos, Operational 13), `DeviceLossDialog` (perda do bruto: sem corrigir nem cancelar, PIN no fim) e `constants.ts` (rota dos lotes, causas, página) |
| `views/` | `InventoryView`, `GroupsView` e `GroupDetailView` (grupos e as categorias vinculadas), `AddItemView`, `ImportItemsView`, `ItemDetailView` e `UnitChangeView` (troca de unidade: campos e conferência, Inventory 64) |
| `components/` | Troca de unidade (Inventory 64): `UnitChangeForm`, `UnitChangeReview`, `UnitChangeRecipesTable` e `UnitChangeQuantityField` (`unit-change.fixtures.ts` só para testes e stories). Ajuste do custo médio (Inventory 61): `CostAdjustmentDialog`. Fornecedores no cadastro do insumo (Inventory 59): `NewItemSuppliersSection`. Fornecedores do insumo (Inventory 56): `ItemSuppliersCard` (o cartão do detalhe), `ItemSupplierRow`, `LinkSupplierDialog` e `SupplierPriceDialog` (`item-suppliers.fixtures.ts` só para testes e stories). Tabelas e filtros de insumos, de grupos (`GroupsTable`, `GroupFilters`, `GroupActionsMenu`, `CmvBadge`: o selo "Conta no CMV" / "Fora do CMV") e das categorias do grupo (`GroupCategoriesTable`, `GroupCategoryActionsMenu`), cartões de resumo, seções do detalhe (estoque, fardos, lotes, histórico), selos de nível e de lote, `CountedAgo`, `LastCountBanner`, diálogos de grupo (`GroupFormDialog`), `GroupFilterSelect` (filtro de grupos com contagens, na barra da Visão Geral) e `ItemGroupFields` (campos Grupo e Categoria do cadastro e da edição), de vínculo de categoria (`LinkCategoryDialog`), de categoria (`CategoryFormDialog`) e de fardo, e o diálogo "Ler etiqueta" do app (`LabelReadingHost`, `LabelReadingDialog`: baixa total, sem quantidade, devolução nem sobra; `LabelDiscardPanel` com a justificativa) |
| `composables/` | `useCostAdjustment` (ajuste do custo médio, com os erros por `code`, Inventory 61). Fornecedores do insumo: `useNewItemSuppliers` (a lista escolhida no cadastro), `useItemSuppliers`, `useSupplierSearch` e `useItemSupplierActions` (vincular, editar preço e desvincular, com a confirmação e os erros por `code`). Leitura e filtros (`useInventoryItems`, `useItem`, `useCookItem` (o detalhe do cozinheiro), `useItemHistory`, `useItemLots`, `useCountOverview`...), grupos (`useGroups`, `useGroup`, `useGroupOptions`, `useGroupFilterOptions`, `useGroupedCategoryOptions`, `useGroupCategoryChoices`, `useGroupFilters`, `useSaveGroup`, `useGroupCmv` (marcar e tirar o grupo do CMV, Inventory 51), `useLinkGroupCategory`, `useLinkableCategories`, `useGroupActions`, `useGroupCategoryActions`, e `useNotice`, o aviso flutuante), ações (`useCreateItem`, `useUpdateItem`, `useItemLifecycle`, `usePackageActions`, `useUnitChange` (prévia com espera de digitação e confirmação)...) e o estado do diálogo de leitura (`useLabelReading`) |
| `service.ts` | `inventoryService`: chamadas de `/inventory` (inclusive a leitura da etiqueta, os fornecedores do insumo, Inventory 56, e o ajuste do custo médio, Inventory 61), montagem dos parâmetros de listagem e `GET /stock-count/overview` (aviso da última contagem completa, Inventory 32) |
| `import-service.ts` | Upload CSV/XLSX, prévia e confirmação de insumos |
| `IMPORTACAO.md` | Guia rápido de uso, colunas aceitas e fluxo da importação |
| `schemas/` | `cost-adjustment.schema.ts` (formulário e corpo do ajuste do custo médio); `item-supplier.schema.ts` e `item-supplier-form.schema.ts` (fornecedores do insumo); `item-cook.schema.ts` (o insumo como o cozinheiro vê, sem saldo) e `device-loss.schema.ts` (formulário e corpo da perda do aparelho); Schemas zod de insumo, grupo (`group.schema.ts`, `group-filters.schema.ts`), categoria, fardo, lote, etiqueta (`label.schema.ts`), lote de leituras do aparelho (`label-batch.schema.ts`), resumo da contagem, filtros e troca de unidade (`unit-change.schema.ts`) |
| `types.ts` | `Unit`, `BaseUnit`, `StockLevel`, `ItemKind`, `ItemListEntry`... |
| `constants.ts` | Tamanho de página, limites, chaves de cache e nomes de rota |
| `history.ts` | Textos do histórico do insumo: funções puras (`describeHistoryEntry`) |
| `label-reading.ts` | Textos das recusas da leitura da etiqueta e funções puras do diálogo (`refusalText`, `toLabelError`, `useMoment`, `portionShort`) |
| `label-reading.fixtures.ts` | Corpos de exemplo da leitura da etiqueta, para os testes e as stories |
| `utils.ts` | Formatação de quantidade e custo, "contado há X dias" (`countedAgo`), substantivos no plural e `normalizeName` |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta: o diálogo de leitura é aberto pela ponte de `shared/composables` e o `App.vue` monta o `LabelReadingHost` (app) ou o `DeviceLabelReadingHost` (aparelho).
- Não abre o diálogo de perda da feature `movements`: a perda do aparelho é a `DeviceLossDialog`, aberta pela tela Insumos, sem ponte (Operational 13).

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/inventory`.

## Docs e specs

- [`inventory/SUMMARY.md`](../../../../.agent/docs/inventory/SUMMARY.md): estado atual
- [`specs/inventory/`](../../../../.agent/specs/inventory/README.md): índice e ordem das specs
