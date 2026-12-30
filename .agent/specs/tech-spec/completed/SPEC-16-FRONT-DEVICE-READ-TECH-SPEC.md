# Tech-spec 16 — Fichas técnicas em leitura no aparelho

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (Vue 3 + TypeScript; código em `features/recipes`) |
| Dependências | Operational 03, Operational 08, NAV-02 |
| Bloqueia     | — |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 9 e 35; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 1 (2026-12-30), [Tech-spec 38](../SPEC-38-FRONT-DETAIL-TECH-SPEC.md):** `dispositivo-ficha` abre a página de detalhe, a mesma do app, no lugar do formulário travado. O preparo da composição abre na área do aparelho.

## 1. Objetivo

Mostrar no aparelho a lista e o detalhe das fichas técnicas, só para leitura, reaproveitando as views do app.

## 2. Escopo

**Dentro do escopo**
- `recipesDeviceRoutes`: lista e detalhe, com `meta.device`, `public` e `meta.nav` (Fichas Técnicas).
- Serviço das fichas no modo dispositivo (`/api/v1/operational/recipes/...`) escolhido pela rota.
- No modo dispositivo, nenhum botão de criar, editar, duplicar ou apagar.

**Fora do escopo**
- Categorias e modos de conservação (telas de admin).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/recipes/route.ts` | alterar | `recipesDeviceRoutes` |
| `frontend/src/features/recipes/device/service.ts` | criar | Leituras pelo cliente do aparelho |
| `frontend/src/features/recipes/composables/useRecipesApi.ts` | criar | Escolhe o serviço pela rota |
| `frontend/src/features/recipes/views/*.vue` | alterar | Esconder ações de escrita no modo dispositivo |
| Testes dos arquivos acima | criar ou alterar | |

## 9. Critérios de aceite

- [x] Lista e detalhe de fichas abrem no aparelho, sem valores que o `cook` não vê.
- [x] Nenhuma ação de escrita aparece no aparelho.
- [x] O app continua igual, com a suíte atual passando.
- [x] Verificação visual nos quatro tamanhos de referência.

## 10. Casos de teste

1. `useRecipesApi` escolhe o serviço do aparelho com `meta.device`.
2. A lista no aparelho não mostra "Nova Ficha".
3. O detalhe no aparelho não mostra editar nem apagar.
4. No app, as ações continuam visíveis para quem podia vê-las.

> **Revisão 1 (2026-11-13):** implementação.
> - `useRecipesApi` decide pela rota (`meta.device` em algum registro casado) o serviço de leitura, o escopo das chaves de cache (`['device', ...]`, nunca compartilhado com o app), as permissões (`canEdit`, `isAdmin` e `canViewCosts` sempre `false` no aparelho, sem ler a sessão) e as rotas de lista e detalhe. Lê a rota com `inject(routeLocationKey, null)`, não `useRoute()`, para que partes montadas sem router nos testes continuem lendo o app.
> - Rotas `dispositivo-fichas` (lista) e `dispositivo-ficha` (detalhe), filhas de `/dispositivo/fichas`, com `meta.nav` "Fichas Técnicas" na ordem 30 (depois de Produções e Lotes).
> - O resumo (cards de custo e CMV) não existe no aparelho: `useRecipesSummary(enabled)` fica desligado lá e os cards somem.
> - Arquivos de apoio fora da lista: `useRecipes`, `useRecipe`, `useRecipeCategoryOptions` e `useRecipesSummary` (serviço e chaves pela rota); `RecipesTable` e `RecipeActionsMenu` (prop `detailRouteName`); `service.ts` exporta `toListParams`. O caso 2 verifica "Ficha técnica", o rótulo real do botão de criar.
> - Verificação visual na stack local com o aparelho pareado: lista e detalhe em 390, 768, 1280 e 1440 px, sem rolagem horizontal, sem custos e só com chamadas a `/api/v1/operational/recipes/...`.
