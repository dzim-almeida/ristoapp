# `frontend/src/features/inventory/` — Estoque: insumos, categorias e detalhe

> Visão geral do estoque, cadastro e detalhe do insumo, categorias e troca de unidade base.

## Propósito

Exibe saldo, faixa de estoque, custo médio, embalagens, lotes, reservas e histórico do insumo. A API não envia valores em R$ ao cozinheiro. As movimentações do estoque vivem na feature `movements`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `inventoryRoutes` e os nomes das rotas (visão geral, categorias, novo insumo, importação, detalhe, troca de unidade base) |
| `views/` | `InventoryView`, `CategoriesView`, `AddItemView`, `ImportItemsView`, `ItemDetailView` e `BaseUnitChangeView` |
| `components/` | Tabelas e filtros de insumos e categorias, cartões de resumo, seções do detalhe (estoque, embalagens, lotes, reservas, histórico), selos de nível e de lote e diálogos de categoria e embalagem |
| `composables/` | Leitura e filtros (`useInventoryItems`, `useItem`, `useItemHistory`, `useItemLots`...) e ações (`useCreateItem`, `useUpdateItem`, `useItemLifecycle`, `usePackageActions`, `useBaseUnitChange`...) |
| `service.ts` | `inventoryService`: chamadas de `/inventory`, montagem dos parâmetros de listagem e `GET /sales/status` (aviso de saldo, Inventory 26) |
| `import-service.ts` | Upload CSV/XLSX, prévia e confirmação de insumos |
| `IMPORTACAO.md` | Guia rápido de uso, colunas aceitas e fluxo da importação |
| `schemas/` | Schemas zod de insumo, categoria, embalagem, lote, filtros e troca de unidade base |
| `types.ts` | `Unit`, `BaseUnit`, `StockLevel`, `ItemKind`, `ItemListEntry`... |
| `constants.ts` | Tamanho de página, limites, chaves de cache e nomes de rota |
| `history.ts` | Textos do histórico do insumo: funções puras (`describeHistoryEntry`) |
| `utils.ts` | Formatação de quantidade e custo, substantivos no plural e `normalizeName` |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/inventory`.

## Docs e specs

- [`inventory/SUMMARY.md`](../../../../.agent/docs/inventory/SUMMARY.md): estado atual
- [`specs/inventory/`](../../../../.agent/specs/inventory/README.md): índice e ordem das specs
