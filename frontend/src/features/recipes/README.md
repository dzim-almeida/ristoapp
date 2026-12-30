# `frontend/src/features/recipes/` — Fichas técnicas

> Lista, cadastro e edição de fichas, categorias de ficha (em dois grupos, Pratos e Produção) e modos de conservação.

## Propósito

O formulário monta a composição (bruto, líquido e fator de correção: dois dos três), mostra custo e margem vindos da API (prévia em `POST /recipes/costing`) e, na sub-receita, a validade por modo de conservação.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `recipesRoutes` e as rotas do aparelho compartilhado (`DEVICE_RECIPE*`) |
| `views/` | `RecipesView` (abas Pratos e Produção), `RecipeFormView`, `RecipeCategoriesView` (abas por grupo, vincular e tirar do grupo), `ConservationModesView` e `ImportRecipesView` |
| `components/` | `RecipeGroupSwitch` (as abas, nas duas telas), `RecipeLinkCategoryDialog`, tabelas e filtros, formulário da ficha (dados, composição, passos, validade), cartões financeiros e barra de margem, diálogos e menus, `RecipeImport*` (guia, envio, insumos que faltam, linhas sem ficha, conferência, detalhe e resultado da importação), `NewTabLink`, `SingleDish*` (o prato com mais de 1 porção: aviso e diálogo), e `health-presentation.ts` e `margin-presentation.ts` com os textos e tons |
| `composables/` | Leitura (`useRecipes`, `useRecipe`, `useRecipeCosting`, `useRecipeGroupCounts`, `useLinkableRecipeCategories`...) e ações (`useSaveRecipe`, `useRecipeStatusActions`, `useSaveRecipeCategory`, `useRecipeCategoryGroupActions`, `useRecipeImport`, `useSingleDish`...) |
| `import-service.ts` | Modelo Excel, prévia e confirmação da importação de pratos e produções |
| `import-selection.ts` | Quais fichas do arquivo estão marcadas, com as dependências entre elas: funções puras |
| `service.ts` | `recipesService`: chamadas de `/recipes` |
| `device/` | `service.ts`: o serviço das mesmas leituras pelo cliente do aparelho compartilhado |
| `schemas/` | Schemas zod de ficha, lista, categoria, modo de conservação, importação, prato com mais de 1 porção e filtros |
| `types.ts` | `Unit`, `RecipeType`, `Health`, `RecipeCategory`, `Paginated`... |
| `constants.ts` | Tamanhos de página, limites e chaves de cache |
| `composition.ts` | Bruto, líquido e fator de uma linha da composição: funções puras sobre decimais em texto |
| `utils.ts` | Funções pequenas: data, percentual, substantivos no plural e o foco depois de "Ver todos" |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/recipes`.

## Docs e specs

- [`tech-spec/SUMMARY.md`](../../../../.agent/docs/tech-spec/SUMMARY.md): estado atual
- [`specs/tech-spec/`](../../../../.agent/specs/tech-spec/README.md): índice e ordem das specs
