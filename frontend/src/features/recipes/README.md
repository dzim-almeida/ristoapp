# `frontend/src/features/recipes/` — Fichas técnicas

> Lista, detalhe, cadastro e edição de fichas, categorias de ficha (em dois grupos, Pratos e Preparos) e modos de conservação.

## Propósito

O formulário monta a composição (bruto, líquido e fator de correção: dois dos três), mostra custo e margem vindos da API (prévia em `POST /recipes/costing`) e, no preparo, a validade por modo de conservação.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `recipesRoutes` e as rotas do aparelho compartilhado (`DEVICE_RECIPE*`) |
| `views/` | `RecipesView` (abas Pratos e Preparos), `RecipeDetailView` (leitura, para todos os papéis e para o aparelho), `RecipeFormView` (cadastro e edição), `RecipeCategoriesView` (abas por grupo, vincular e tirar do grupo), `ConservationModesView` e `ImportRecipesView` |
| `components/` | `RecipeGroupSwitch` (as abas, nas duas telas), `RecipeLinkCategoryDialog`, tabelas e filtros, formulário da ficha (dados, composição, passos, validade), cartões financeiros e barra de margem, seções do detalhe (`RecipeDetail*`, `RecipeHistoryList`), diálogos e menus, `RecipeImport*` (guia, envio, insumos que faltam, linhas sem ficha, conferência, detalhe e resultado da importação), `NewTabLink`, `SingleDish*` (o prato com mais de 1 porção: `SingleDishPortions` junta o aviso e o diálogo, no detalhe e no formulário), selos de saúde e situação, `RecipeListValue` (um valor da lista, na tabela e no cartão do celular), e `health-presentation.ts` e `margin-presentation.ts` com os textos e tons |
| `composables/` | Leitura (`useRecipes`, `useRecipe`, `useRecipeCosting`, `useRecipeHistory`, `useRecipeGroupCounts`, `useLinkableRecipeCategories`...) e ações (`useSaveRecipe`, `useRecipeActions` (ativar, inativar e excluir), `useSaveRecipeCategory`, `useRecipeCategoryGroupActions`, `useRecipeImport`, `useSingleDish`...); `useLeaveGuard` (pergunta antes de sair com alterações), `useScrollFocus` (foco na tabela que rola para o lado), `useRecipeCopy` (`?copiar={id}`) e `useRecipeNavigation` (voltar e o aviso entre telas) |
| `import-service.ts` | Modelo Excel, prévia e confirmação da importação de pratos e preparos |
| `import-selection.ts` | Quais fichas do arquivo estão marcadas, com as dependências entre elas: funções puras |
| `service.ts` | `recipesService`: chamadas de `/recipes` |
| `device/` | `service.ts`: o serviço das mesmas leituras pelo cliente do aparelho compartilhado |
| `schemas/` | Schemas zod de ficha, lista, histórico, categoria, modo de conservação, importação, prato com mais de 1 porção e filtros |
| `types.ts` | `Unit`, `RecipeType`, `Health`, `RecipeCategory`, `Paginated`... |
| `constants.ts` | Tamanhos de página, limites e chaves de cache |
| `composition.ts` | Bruto, líquido e fator de uma linha da composição: funções puras sobre decimais em texto |
| `history.ts` | Textos do histórico de alterações: cada entrada da API vira título e detalhes |
| `utils.ts` | Funções pequenas: data, percentual, valor por unidade, validade, substantivos no plural e o foco depois de "Ver todos" |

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
