# Tech-spec 06 — Painel de Fichas Técnicas

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-23) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 04, Tech-spec 05 |
| Bloqueia     | Tech-spec 07 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 16, 18, 26, 27, 31 e 32; Figma `Visão Geral Fichas Técnicas (Light)` (`398-1472`, frame atual com os botões `420:2`); tabelas da [Inventory 05](../../inventory/completed/SPEC-05-FRONT-OVERVIEW-INVENTORY.md) (revisão 3) |

> **Revisão 1 (2026-10-23), conferência com o Figma (frame `398-1472`, 1280 px); divergências justificadas:** (1) cabeçalho e cards no padrão da Visão Geral de Estoque (título `text-2xl` negrito, `BaseStatCard` com ícone à direita; o Figma tem 30 px e ícone à esquerda). (2) Busca na linha inteira e os quatro selos em grade abaixo (não cabem em 960 px numa linha). (3) Selos `BaseBadge` `sm` em pílula e caixa alta; verdes no tom `success` (texto `#065F46`; o Figma usa `#047857`), Alerta no `danger`; CMV % verde com `text-success-text` (o `#059669` do Figma não tem token e fica abaixo de AA em 12 px). (4) Código em mono 12 px. (5) Rodapé "EXIBINDO 1–7 DE 38 RECEITAS" e `BasePagination` (com o próprio "Página 1 de 2"). (6) Erro de carga: alerta com "Tentar de novo" acima do cartão, tabela vazia. (7) O cozinheiro nunca envia `health`, nem de link antigo com `saude`. (8) Links do nome, do menu e dos botões "Ficha técnica" usam as rotas `ficha-tecnica` e `ficha-tecnica-nova` (Tech-spec 07). (9) `setRecipeStatus` não valida a resposta até o schema da ficha existir (Tech-spec 07). (10) Story conferida com o axe (admin e cozinheiro), sem violações. Fora da lista: `utils.ts` (`formatPercent`, `shownRecipesLabel`), `route.ts` (nomes das rotas da Tech-spec 07), testes dos composables e da view.

> **Revisão 2 (2026-10-26), teste manual:** (1) A tabela segue o padrão do estoque: o cartão abre com a barra de busca e filtros (o título "Fichas Técnicas Cadastradas" fica só para leitores de tela; sem o selo "N RECEITAS EXIBIDAS") e a contagem "Exibindo N receitas" (total dos filtros) à direita. Com os quatro filtros do admin, a busca fica na primeira linha e filtros e contagem na segunda; com os três do cozinheiro tudo cabe numa linha a 1440 px; em telas menores a barra quebra linha. `shownRecipesLabel` deu lugar a `recipesNoun`. (2) O menu da linha mostra "Ver detalhes" (olho) para todos os papéis, no lugar de "Ver/Editar"; "Inativar" e "Reativar" seguem para admin e estoquista.

> **Revisão 3 (2026-12-30), [Tech-spec 36](./SPEC-36-FRONT-LIST-TECH-SPEC.md):** a tabela perde a coluna "Código" (vai embaixo do nome) e separa **Saúde** e **Situação**; Equilibrado fica cinza; prato com custo incompleto mostra "Custo incompleto"; o rodapé é o `BaseTableFooter`, o erro aparece dentro da tabela e, abaixo de 640 px, as linhas viram cartões. O botão diz "Nova ficha técnica".

---

## 1. Objetivo

Trocar a tela provisória de `/fichas-tecnicas` pelo **Painel de Fichas Técnicas**: cabeçalho com os botões "Categorias" e "Ficha técnica", três cards, busca e filtros simples, tabela com o selo de saúde financeira, menu da linha e paginação.

## 2. Escopo

**Dentro:** view, cards, barra de filtros, tabela, menu da linha (ver/editar, inativar, reativar), confirmação de inativação de sub-receita com as fichas afetadas, estados vazio, carregando e erro.

**Fora:** cadastro e edição (Tech-specs 07 e 08), "Filtros Avançados", calendário e exportação (decisão 27).

## 3. Inventário do Figma

| Elemento (`node-id`) | Nesta spec |
|----------------------|------------|
| Breadcrumb "Início › Fichas Técnicas" | Sai da rota (Tech-spec 05) |
| Sobretítulo "MÓDULO CULINÁRIO" com ícone (`398:1551`) | Mantido |
| Título "Visão Geral de Fichas Técnicas" (`398:1560`) | `h1` |
| Subtítulo "Padronização de receitas, controle de custos (CMV), rendimento e engenharia de cardápio da cozinha." | Mantido |
| Botões "Categorias" e "+ Ficha técnica" (`420:2`) | "Categorias" (só admin) → `/fichas-tecnicas/categorias`; "Ficha técnica" (admin e estoquista) → `/fichas-tecnicas/nova` (Tech-spec 07) |
| Cards "TOTAL DE RECEITAS", "CMV MÉDIO DO CARDÁPIO", "LUCRO MÉDIO OPERACIONAL" com "/ porção" (`398:1569`) | `BaseStatCard` × 3 do `GET /recipes/summary`; o cozinheiro vê só o primeiro (decisão 31) |
| Busca "Pesquisar receita, categoria ou ingrediente..." (`398:1614`) | Mantida, com X para limpar (Inventory 05 R3) |
| "Filtros Avançados" e calendário (`398:1618`, `398:1623`) | Trocados pelos selects da decisão 27: Categoria, Tipo, Status e Saúde financeira |
| Cabeçalho do cartão "Fichas Técnicas Cadastradas" com o selo "5 RECEITAS EXIBIDAS" (`398:1630`) | Mantido (ver Revisão 2) |
| Colunas "CÓDIGO / ID", "PRATO / RECEITA", "CATEGORIA", "CUSTO PORÇÃO (CMV)", "PREÇO DE VENDA", "CMV %", "STATUS", `⋯` | Mantidas (§9.4) |
| Ícones diferentes por categoria | Sobra de design: o mesmo ícone `Tag` para todas |
| Selos "LUCRATIVO", "EQUILIBRADO" (verdes) e "ALERTA CMV" (vermelho) | Mantidos; "SUB-RECEITA" e "INATIVA" acrescentados (decisão 26) |
| CMV % verde no Lucrativo, cinza no Equilibrado, vermelho no Alerta; custo por porção vermelho no Alerta | Mantido |
| Rodapé "EXIBINDO 1-5 DE 38 RECEITAS ATIVAS" e paginação | "EXIBINDO 1–5 DE 38 RECEITAS" (a lista mostra ativas e inativas, decisão 26) com `BasePagination` |
| Rodapé "RISTOAPP INDUSTRIAL CORE V2.4.1 · SERVIDOR SINCRONIZADO" | Sobra de design |

Medidas finas pelo Figma MCP na implementação (skill `design` §1.2); cartão da tabela e paginação seguem a Visão Geral de Estoque.

## 4. Estrutura de arquivos

Em `frontend/src/features/recipes/`: `service.ts` (alterar: `listRecipes`, `getSummary`, `getUsages`, `setRecipeStatus`); `schemas/recipe-list.schema.ts` (criar: item da lista, resumo, usos, §7.1) e `schemas/filters.schema.ts` (criar: filtros na URL, §7.2); `composables/` `useRecipesFilters.ts`, `useRecipes.ts`, `useRecipesSummary.ts`, `useRecipeStatusActions.ts` (criar; inativar com usos, reativar, §10); `components/` `health-presentation.ts` (rótulo e tom de cada selo), `RecipesSummaryCards.vue`, `RecipesFilters.vue`, `RecipesTable.vue`, `RecipeStatusBadge.vue`, `RecipeActionsMenu.vue`, `RecipeDeactivateDialog.vue` (criar); `views/RecipesView.vue` (alterar: troca a tela provisória). Testes ao lado; story `RecipesView.stories.ts` com admin, estoquista e cozinheiro.

## 5. Rota e navegação

Sem rota nova (Tech-spec 05). O nome da ficha na tabela é link para a ficha (`ficha-tecnica`, Tech-spec 07).

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /recipes/recipes?page&page_size&search&category_id&recipe_type&status&health` | Tabela | Tech-spec 04 §4.1 |
| `GET /recipes/recipes/summary` | Cards | Tech-spec 04 §4.2 |
| `GET /recipes/categories/options` | Select de categoria | Tech-spec 01 |
| `GET /recipes/recipes/{recipe_id}/usages` | Confirmação de inativação | Tech-spec 03 §4.8 |
| `PATCH /recipes/recipes/{recipe_id}/status` | Inativar, reativar | Tech-spec 03 §4.7 |

Erros: `404 RECIPE_NOT_FOUND` (lista atualizada), `403 FORBIDDEN_ROLE` (papel mudou), `422` (mensagem no aviso).

## 7. Schemas

- **7.1. Respostas:** `recipeListItemSchema` (campos da Tech-spec 04 §4.1), `recipesSummarySchema`, `recipeUsagesSchema`, com `decimalTextSchema` nos valores e `healthSchema = z.enum(['profitable', 'balanced', 'alert'])`.
- **7.2. Filtros na URL:**

| Filtro | Parâmetro | Valores | Inválido |
|--------|-----------|---------|----------|
| Busca | `busca` | texto até 120 | Cortado |
| Categoria | `categoria` | UUID | Ignorado |
| Tipo | `tipo` | `prato` · `sub-receita` | Ignorado |
| Status | `status` | `ativas` · `inativas`; ausente = todas | Ignorado |
| Saúde | `saude` | `lucrativo` · `equilibrado` · `alerta` | Ignorado; para o cozinheiro, sempre ignorado |
| Página | `pagina` | inteiro ≥ 1 | 1 |

## 8. Dados

- `recipeKeys.list(filters)`, `recipeKeys.summary`, `recipeKeys.usages(id)`; `keepPreviousData` na lista; página além do fim volta para a última (Inventory 05 §8.2).
- `useRecipesFilters`: como o `useInventoryFilters` (300 ms na busca, selects na hora, `replace`, página 1); `clear()` limpa tudo.
- Papel: `canEdit = hasRole('admin', 'stockist')`, `isAdmin = hasRole('admin')`, `canViewCosts = !hasRole('cook')`.
- Formatação: `formatMoney` e `formatDecimal` de `shared/utils/decimal.ts`; percentual "30,1%"; código como vem ("REC-001").

## 9. Componentes

- **9.1. `RecipesView.vue`:** cabeçalho (sobretítulo, título, subtítulo, botões), cards, barra de filtros e cartão da tabela. Botões só para quem pode: "Categorias" (admin), "Ficha técnica" (admin e estoquista).
- **9.2. `RecipesSummaryCards.vue`:** "TOTAL DE RECEITAS" = `total_recipes` (vazio "0"); "CMV MÉDIO DO CARDÁPIO" = `average_cmv_percent` com "%" (vazio "—"); "LUCRO MÉDIO OPERACIONAL" = `average_profit` em R$ com "/ porção" (vazio "—"). Cozinheiro: só o primeiro (grade de 1 coluna, *container query* da Inventory 05 R1).
- **9.3. `RecipesFilters.vue`:** busca + `BaseSelect` "Todas as categorias", "Todos os tipos" (Prato Final, Sub-receita), "Todos os status" (Ativas, Inativas) e "Toda saúde financeira" (Lucrativo, Equilibrado, Alerta CMV; escondido para o cozinheiro). Selects em uso ficam `highlighted`.
- **9.4. `RecipesTable.vue`:**

| Coluna | Conteúdo |
|--------|----------|
| CÓDIGO / ID | `code` em mono |
| PRATO / RECEITA | Nome em negrito, link para a ficha; ícone de aviso "Algum ingrediente está sem custo." quando `missing_cost` |
| CATEGORIA | Ícone `Tag` + nome |
| CUSTO PORÇÃO (CMV) | `cost_per_portion` em R$; vermelho no Alerta CMV |
| PREÇO DE VENDA | `menu_price` em R$; "—" na sub-receita |
| CMV % | `cmv_percent` com o tom do selo; "—" na sub-receita |
| STATUS | `RecipeStatusBadge`: "INATIVA" (cinza) se inativa; senão "SUB-RECEITA" (cinza) para sub-receita; senão o selo de saúde |
| ⋯ | `RecipeActionsMenu` |

  - Inativas: linha atenuada (`rowMuted`), sem cor no CMV e no custo (Inventory 05 R3).
  - Cozinheiro: sem as colunas de custo, preço e CMV %; status só "INATIVA" e "SUB-RECEITA".
  - Cabeçalho do cartão: "Fichas Técnicas Cadastradas" e o selo "{n} RECEITAS EXIBIDAS" (1 → "1 RECEITA EXIBIDA") (ver Revisão 2). Rodapé: "EXIBINDO {de}–{até} DE {total} RECEITAS" e `BasePagination`.
- **9.5. `RecipeActionsMenu.vue`:** "Ver ficha" (cozinheiro) ou "Ver/Editar" (admin e estoquista); "Inativar" na ativa e "Reativar" na inativa (admin e estoquista). Ver a Revisão 2.
- **9.6. Estados:** carregando = `BaseTable` com `loading` e cards com `loading`; nenhuma ficha = "Nenhuma ficha técnica cadastrada." (e o botão "Ficha técnica" para quem escreve); filtros sem resultado = "Nenhuma ficha encontrada com os filtros atuais." e "Limpar filtros"; erro de carga = `BaseAlert` "Não foi possível carregar as fichas técnicas." com "Tentar de novo".

## 10. Ações — `useRecipeStatusActions`

| Ação | Fluxo |
|------|-------|
| Inativar Prato Final | `BaseConfirmDialog` "Inativar ficha?" / "{nome} sai dos indicadores do painel. Você pode reativá-la depois." / "Inativar" |
| Inativar Sub-receita | `GET /usages` e `RecipeDeactivateDialog`: sem usos, a mesma confirmação acrescentando "O insumo semi-preparado também será inativado."; com usos, "Esta sub-receita é usada por {total} ficha(s) ativa(s):" com a lista (até 20, depois "e mais {n}") e "As fichas continuam válidas, com um aviso no ingrediente." |
| Reativar | Direto, sem confirmação; na sub-receita reativa o insumo junto (backend) |

Depois de cada ação: invalida `['recipes']` e `['inventory']` e mostra "Ficha inativada." ou "Ficha reativada."; erro: mensagem da API em `danger`.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Contagem no selo do cabeçalho do cartão, não na barra de filtros (onde o Figma a coloca; ver Revisão 2) |
| D2 | Mesmo ícone `Tag` para toda categoria (categorias são do usuário) |
| D3 | "Saúde financeira" escondida para o cozinheiro (a API recusa o filtro, Tech-spec 04 §4.4) |
| D4 | Invalidar também `['inventory']` ao mudar o status (a sub-receita inativa o insumo dela) |


## 12. Critérios de aceite

- [x] Painel conforme o inventário da §3, conferido lado a lado com o frame `398-1472` a 1280 px (skill `design` §3), com as divergências da §3 justificadas.
- [x] Filtros na URL, combináveis, com o padrão da Visão Geral de Estoque.
- [x] Cozinheiro: um card, sem colunas de R$ e CMV, sem filtro de saúde, sem ações.
- [x] Inativar sub-receita lista as fichas afetadas.
- [x] Casos da §13, `vue-tsc`, `lint`, suíte do frontend e story sem violações do axe.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `schemas` | Item de sub-receita com `menu_price` `null` | Aceito |
| 02 | `schemas` | `readRecipesQuery({ saude: 'alerta', tipo: 'x' })` | `health: 'alert'`, `type: null` |
| 03 | `useRecipesFilters.test.ts` | `setType('sub_recipe')` com `pagina=3` | URL `tipo=sub-receita`, sem `pagina` |
| 04 | `service` | `toListParams` com status "todas" | Não envia `status` |
| 05 | `components.test.ts` | Linha Lucrativo, Equilibrado e Alerta | Selos e tons da §3; custo vermelho só no Alerta |
| 06 | idem | Linha de sub-receita | "—" em preço e CMV, selo "SUB-RECEITA" |
| 07 | idem | Linha inativa | Atenuada, selo "INATIVA" |
| 08 | idem | Tabela do cozinheiro | Sem as três colunas de valores |
| 09 | idem | Cards do cozinheiro | Só "TOTAL DE RECEITAS" |
| 10 | idem | Selo do cabeçalho com 1 e 5 linhas | "1 RECEITA EXIBIDA", "5 RECEITAS EXIBIDAS" |
| 11 | `useRecipeStatusActions.test.ts` | Inativar sub-receita com 2 usos | Diálogo com os dois nomes; confirmar chama o `PATCH` |
| 12 | idem | Reativar | `PATCH` direto e aviso "Ficha reativada." |
| 13 | `RecipesView.test.ts` | Estoquista | "Ficha técnica" visível, "Categorias" não |
| 14 | idem | Empresa sem fichas | Estado vazio com o botão para quem escreve |
| 15 | idem | Filtro sem resultado | Mensagem e "Limpar filtros" |
| 16 | idem | Erro de carga | Alerta com "Tentar de novo" |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

> **Revisão (2026-12-12) — [Tech-spec 21](./SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md):** a Visão Geral passa a ter as abas Pratos e Produção (`?tipo=`, Pratos por padrão): o select "Todos os tipos" sai do aplicativo (fica no aparelho), os cards e o rodapé são por aba ("Total de preparos" e "Sem validade" na Produção), a saúde financeira só existe em Pratos, e o filtro de categoria lista só as categorias do grupo da aba. O resumo (`GET /recipes/recipes/summary?recipe_type=`) é por tipo.
