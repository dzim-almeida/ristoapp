# Tech-spec 16 — Fichas técnicas em leitura no aparelho

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript; código em `features/recipes`) |
| Dependências | Operational 03, Operational 08, NAV-02 |
| Bloqueia     | — |
| Referência   | [acordo do `operational`](../../docs/operational/ACORDO.md) decisões 9 e 35; série do `operational` ([roteiro](../operational/ROTEIRO-IMPLEMENTACAO.md)) |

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

- [ ] Lista e detalhe de fichas abrem no aparelho, sem valores que o `cook` não vê.
- [ ] Nenhuma ação de escrita aparece no aparelho.
- [ ] O app continua igual, com a suíte atual passando.
- [ ] Verificação visual nos quatro tamanhos de referência.

## 10. Casos de teste

1. `useRecipesApi` escolhe o serviço do aparelho com `meta.device`.
2. A lista no aparelho não mostra "Nova Ficha".
3. O detalhe no aparelho não mostra editar nem apagar.
4. No app, as ações continuam visíveis para quem podia vê-las.
