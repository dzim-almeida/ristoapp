# Tech-spec 11 — Modos de conservação e validade na ficha (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-06) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 10, Inventory 16 |
| Bloqueia     | — |
| Referência   | [Acordo da parte 3](../../../docs/production/batch/ACORDO.md) decisões 52, 53, 56, 83, 90, V8; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 10; previews `Modos de Conservação (Light).svg`, `Novo Modo de Conservação (Light).svg`, `Ficha Técnica - Validade (Light).svg` |

> **Revisão 1 (2026-11-06):** implementação.
> - **`ApiError.details`** (aprovado pelo usuário): o `toApiError` guardava só a primeira mensagem de cada campo; o `ApiError` ganhou `details` (lista inteira, em ordem), sem mudar o resto, para o diálogo listar as fichas de `SHELF_LIFE_CEILING_BELOW_RECIPES`. Arquivos `shared/api/errors.ts` e o teste.
> - **Padrão do sistema sobre o preview:** ações da linha no menu "⋮" (Editar, Inativar/Reativar, Excluir), como as Categorias, em vez do botão "Editar" por linha; status com o selo "Ativo"/"Inativo". No diálogo, um prazo por linha (as duas colunas quebravam o rótulo com a dica).
> - **Filtros locais** (busca, status, página) em vez da URL: no máximo 10 modos ativos. O contador "N de 10 modos ativos" vem de `/conservation-modes/options` (só ativos).
> - **"Gerenciar modos"** abre a página em outra aba (`BaseLink external`): sair do formulário perderia o que foi digitado. As opções recarregam ao voltar para a aba (`refetchOnWindowFocus`).
> - **Bloco "Validade":** sub-receita nova abre com uma linha para escolher o modo; trocar o tipo para sub-receita acrescenta a linha; ficha antiga sem validade abre com uma linha vazia (caso 13). O teto fica na linha (`maxHours`, não enviado) para o erro local; o modo inativado depois aparece como "· inativo" só na própria linha.
> - **Selo "Sem validade"** ao lado do nome, na `RecipesTable` (§9.4 e preview), não no `RecipeStatusBadge` da coluna Status, que fica como estava.
> - **Arquivos fora da lista:** `components/ConservationModeFilters.vue` (busca, status e contador), `views/ConservationModesView.stories.ts`, `constants.ts` (chaves e textos), `types.ts`, `schemas/recipe-list.schema.ts` (`has_shelf_life`), `views/RecipesView.vue` (botão), testes e stories que ganharam `shelf_lives`/`has_shelf_life` nas fixtures, e a fixture da sub-receita do `recipe-form.schema.test.ts` com um modo (a regra nova exige).

---

## 1. Objetivo

1. Página **Modos de conservação** em Fichas Técnicas, só para o admin (decisão 83): lista, novo, editar, inativar, excluir e "Usar modos sugeridos".
2. Bloco **Validade** no formulário da sub-receita (decisão 53), com o erro do teto ao vivo.
3. Selo **"Sem validade"** na lista de fichas (decisão 56).

Sem ícones nos modos e sem citação da RDC na tela (V8).

## 2. Escopo

**Dentro do escopo**
- Rota, view, tabela, diálogo e ações dos modos; seção de validade no `RecipeFormView`; selo na `RecipesTable`.

**Fora do escopo**
- Bloqueio na Nova Produção: Production 10.

## 3. Inventário dos previews

| Preview | O que vira | Sobra |
|---------|------------|-------|
| Tabela: Modo, Faixa na etiqueta, Prazo padrão, Teto do prazo, Fichas, Status, Ações | `ConservationModesTable` | Ícones e a linha "RDC 216, item…" já saíram (V8) |
| "4 de 10 modos ativos" | Contador acima da tabela | — |
| "Inativar um modo não muda… Confirme os tetos com o responsável técnico" | Nota no rodapé da tabela | — |
| Diálogo "Novo modo de conservação" | `ConservationModeFormDialog` (também "Editar") | — |
| Bloco "Validade": linhas Modo · Prazo (número + horas/dias) · Teto do modo · ✕; "Padrão na conclusão"; "+ Adicionar modo"; "Gerenciar modos ↗" | `RecipeShelfLifeSection` | — |

## 4. Estrutura de arquivos

```
features/recipes/views/ConservationModesView.vue
features/recipes/components/ConservationModesTable.vue
features/recipes/components/ConservationModeFormDialog.vue
features/recipes/components/ConservationModeActionsMenu.vue
features/recipes/components/RecipeShelfLifeSection.vue
features/recipes/components/RecipeStatusBadge.vue            # alterar: variante "Sem validade"
features/recipes/composables/useConservationModes.ts         # list, options, save, status, delete, suggested
features/recipes/schemas/conservation-mode.schema.ts         # zod of the API and of the form
features/recipes/schemas/recipe-form.schema.ts               # alterar: shelf_lives
features/recipes/schemas/recipe.schema.ts                    # alterar: shelf_lives, has_shelf_life
features/recipes/service.ts                                  # alterar: endpoints da §6
features/recipes/route.ts                                    # alterar: rota da §5
```

`RecipeStatusBadge` e os demais arquivos alterados existem (conferido em `features/recipes/`).

## 5. Rota e navegação

- `fichas-tecnicas/modos-conservacao`, nome `fichas-tecnicas-modos-conservacao`, `meta: { title: 'Modos de conservação', roles: ['admin'] }`, filha de `fichas-tecnicas` como `categorias`.
- Botão "Modos de conservação" ao lado de "Categorias" na Visão Geral das fichas, só para o admin.
- "Gerenciar modos ↗" no bloco Validade abre a página (só admin; para o estoquista o link não aparece).

## 6. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /inventory/conservation-modes` | Tabela (busca, status, página) |
| `GET /inventory/conservation-modes/options` | Seletor do bloco Validade |
| `POST /inventory/conservation-modes`, `PATCH .../{mode_id}`, `PATCH .../status`, `DELETE .../{mode_id}`, `POST .../suggested` | Ações |
| `POST /recipes/recipes`, `PATCH /recipes/recipes/{recipe_id}` | `shelf_lives` |
| `GET /recipes/recipes`, `GET /recipes/recipes/{recipe_id}` | `has_shelf_life`, `shelf_lives` |

## 7. Schemas

`shelfLifeSchema = { value: number int ≥ 1, unit: 'hours' | 'days', hours }`; `conservationModeSchema` espelha `ConservationModeOut`; o formulário da ficha ganha `shelf_lives: { conservation_mode_id, value, unit }[]` com no mínimo 1 linha em sub-receita e validação local do teto (a API confirma).

## 8. Dados

Chaves de consulta começam com `'recipes'` (`['recipes', 'conservation-modes', filtros]`): depois de salvar um modo, invalidar `['recipes']`, como as categorias (Tech-spec 05).

## 9. Componentes

### 9.1. `ConservationModesView`

Cabeçalho "Modos de conservação" com "← Voltar para Fichas Técnicas" e "+ Novo modo"; contador "N de 10 modos ativos"; busca e status; tabela; estado vazio com "Usar modos sugeridos" (como "Usar categorias sugeridas").

### 9.2. `ConservationModeFormDialog`

Campos: Nome; Faixa de temperatura ("Sai impressa na etiqueta"); Prazo padrão (número + horas/dias); Teto do prazo (opcional). Aviso informativo: "Com teto, nenhuma ficha aceita prazo maior neste modo."

### 9.3. `RecipeShelfLifeSection`

- Só em sub-receita. Uma linha por modo: seletor de modo (ativos e os já presentes), número, horas/dias, teto do modo ao lado, remover. A primeira linha leva o selo "Padrão na conclusão". Arrastar para reordenar não: botões "subir" e "descer" acessíveis (D1).
- Ao escolher um modo, o prazo vem do padrão dele.
- Prazo acima do teto: erro no campo, "Acima do teto do modo (6 horas)."
- Nota: "Sub-receita só salva com pelo menos um modo. Editar a validade não muda as ordens já abertas."

### 9.4. Selo na lista

Sub-receita com `has_shelf_life = false` ganha o selo âmbar "Sem validade" ao lado do nome.

## 10. Ações e erros

| Código | Tela |
|--------|------|
| `CONSERVATION_MODE_ALREADY_EXISTS` | Erro no campo Nome |
| `CONSERVATION_MODE_LIMIT_REACHED` | Alerta no diálogo ou na ação, com a mensagem do servidor |
| `CONSERVATION_MODE_IN_USE` | Diálogo explica e oferece "Inativar" (como as categorias) |
| `DEFAULT_SHELF_LIFE_ABOVE_MAX` | Erro no campo Prazo padrão |
| `SHELF_LIFE_CEILING_BELOW_RECIPES` | Alerta no diálogo com a lista de `details` |
| `SHELF_LIFE_REQUIRED`, `SHELF_LIFE_ABOVE_MAX`, `CONSERVATION_MODE_INACTIVE`, `DUPLICATE_CONSERVATION_MODE` | Erro na linha do bloco Validade (pelo `field` `shelf_lives.{i}.…`) |

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Ordem das linhas por botões, não por arrastar: acessível pelo teclado e simples no tablet. |
| D2 | O serviço das fichas chama as rotas de modos do `inventory` por HTTP; nenhuma importação de outra feature (regra `frontend-architecture` §3). |

## 12. Critérios de aceite

- [x] Página só para o admin, com as ações e os erros da §10.
- [x] Bloco Validade em sub-receita nova e na edição; erro do teto ao vivo.
- [x] Selo "Sem validade" na lista.
- [x] `vue-tsc` e `lint` limpos; stories sem violações do axe.

## 13. Casos de teste

1. Admin vê o botão "Modos de conservação"; estoquista e cozinheiro não; rota barrada para eles.
2. Lista com busca, status e contador de ativos.
3. Estado vazio oferece "Usar modos sugeridos" e mostra os três depois.
4. Novo modo salva e fecha; nome repetido mostra o erro no campo.
5. Editar tirando o teto.
6. Inativar e reativar; limite de ativos mostra o alerta.
7. Excluir modo em uso oferece inativar.
8. Teto abaixo das fichas mostra a lista de fichas.
9. Bloco Validade: adicionar modo preenche o prazo padrão.
10. Prazo acima do teto mostra o erro local.
11. Primeira linha com "Padrão na conclusão"; subir e descer trocam o padrão.
12. Sub-receita sem modo não salva (validação local e `SHELF_LIFE_REQUIRED`).
13. Edição de ficha antiga sem validade exige o bloco.
14. Prato final não mostra o bloco.
15. Lista de fichas: selo "Sem validade" só em sub-receita sem validade.
