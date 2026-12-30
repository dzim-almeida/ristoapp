# Tech-spec 35 — Nomes de cozinha em todas as telas (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Frontend (Vue 3 + TypeScript), features `recipes`, `inventory`, `production`, `stock-count`, `purchasing`, `team` e `operational` |
| Dependências | [Inventory 70](../../inventory/completed/SPEC-70-PREPARO-NAMING-INVENTORY.md) e [Tech-spec 34](./SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md), no mesmo PR |
| Bloqueia     | Tech-spec 36, 37 e 38 |
| Referência   | [ADR-005](../../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) §2.1 e §2.2; [acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) P1 e P2 |

> **Revisão 1 (2026-12-30), ordem do usuário:** a §6.3 (importação) fica para a integração com `feat/recipes-import-remodel` ([roteiro](../ROTEIRO-REVISAO-FICHAS.md) §1, revisão 1). Até lá, `ImportRecipesView.vue` ainda diz "ingredientes" e "Bruto".

> **Revisão 2 (2026-12-30), implementação:** (1) As buscas da §9 acharam textos fora das tabelas da §6, trocados pela ADR-005 §2.1: a etiqueta "Semi" de `ReportConsumptionTable.vue` e `CycleItemsTable.vue` (Contagem) diz "Produzido"; `RecipeFormFooter.vue` acompanha os botões "Salvar prato" e "Salvar preparo". (2) **Mantidos:** "Vendido no cardápio: tem preço, lucro e margem." (cartão "Prato") e "…para o cardápio e ficha técnica" (exemplo da descrição) falam do cardápio, não do preço; "Insumos consolidados da produção" é o ato; "processo de credenciamento" (`auth`) não é ficha; "Bruto ÷ líquido" (Estoque) é a conta do fator de correção. (3) Fora da lista: testes, stories e fixtures ao lado, e `stock-count/utils/report.test.ts` (caso 5).

> **Revisão 3 (2026-12-30), [integração](../../../docs/tech-spec/RELATORIO-INTEGRACAO.md) com a importação:** a §6.3 veio pronta da série da importação. As buscas da §9 repetidas no código junto acharam só "Cada venda conta a receita inteira", trocado por "a ficha inteira". O filtro de tipo de Vendas ainda diz "Bruto" (`sales/constants.ts`): fora das buscas desta spec, registrado como sugestão.

---

## 1. Objetivo

Aplicar a tabela de trocas da ADR-005 em toda tela, no Estoque e nas Fichas ao mesmo tempo. Só texto: nenhum comportamento muda.

## 2. Escopo

**Dentro do escopo:** textos visíveis, rótulos de leitor de tela, títulos de rota, stories e testes que os conferem.

**Fora do escopo:** o que a ADR-005 §2.2 mantém; identificadores e URLs; mudança de coluna ou de valor (Tech-spec 36 e 37).

## 3. Arquivos afetados

As tabelas da §6, mais os testes e stories ao lado de cada arquivo. O inventário veio de busca em `frontend/src` na `develop` (`45f0734e`) e em `feat/recipes-import-remodel` (`3ef0f7a6`). Repetir as buscas da §9 no começo, para pegar o que entrou depois (o painel, por exemplo).

## 6. Especificação técnica

### 6.1. Fichas (`features/recipes/`)

| Arquivo | Hoje → passa a |
|---------|----------------|
| `constants.ts` | `RECIPE_GROUP_LABELS.production`: Produção → **Preparos** |
| `components/RecipeDataSection.vue` | "Tipo de receita" → "Tipo de ficha"; cartão "Produção" → "Preparo", com "Molho, massa ou base: vira um insumo produzido no estoque."; "Nome da receita" → "Nome do prato"; "Nome do insumo produzido" → "Nome do preparo"; "Identificação básica e classificação da receita no cardápio." → "Identificação e categoria do prato."; "Identificação básica, lote padrão de preparo e classificação técnica." → "Identificação, categoria e rendimento do lote."; "Nº estimado de porções / doses" → "Nº de porções do lote"; "Descrição do item (opcional)" e "Descrição do insumo produzido / observações (opcional)" → "Descrição (opcional)"; "…características do insumo produzido…" → "…características do preparo…"; "Renomear a produção também renomeia o insumo produzido." → "Renomear o preparo também renomeia o insumo no Estoque."; "Tipo de embalagem" (rótulo, dica e vazio) → "Recipiente de serviço (opcional)" e "Digite o recipiente." |
| `components/SubRecipeFinancials.vue` | "Dados Financeiros do Insumo Produzido" → "Dados Financeiros do Preparo"; descrição → "Custo do lote, por unidade e por porção."; "Custo total consolidado" → "Custo total"; "custo por dose final" → "por porção" |
| `components/FinalDishFinancials.vue` | Descrição → "Custos, markup, preço de venda e margem de lucro do prato."; "Custo total consolidado" → "Custo total"; "Preço no cardápio" → "Preço de venda"; "de Margem Real" → "de margem de lucro" |
| `components/MarginBar.vue`, `margin-presentation.ts` | "Composição do Preço no Cardápio" → "Composição do Preço de Venda"; "Preço no cardápio" → "Preço de venda"; "Margem de lucro real" → "Margem de lucro"; "o preço no cardápio" → "o preço de venda" nas quatro mensagens |
| `components/RecipeCompositionSection.vue` | "Ingredientes & Composição" → "Composição"; "Insumo / Produção" → "Insumo / Preparo"; descrição padrão → "Insumos e preparos usados nesta ficha." (serve aos dois tipos; hoje diz "este prato" também no preparo) |
| `components/RecipeCompositionRow.vue`, `RecipeItemPicker.vue`, `RecipeStatusBadge.vue`, `RecipesFilters.vue` | "Produção" → "Preparo"; "Insumo ou produção" → "Insumo ou preparo"; "Buscar insumo ou produção..." → "Buscar insumo ou preparo..."; "Pesquisar receita, categoria ou ingrediente" → "Pesquisar ficha, categoria ou insumo" |
| `components/RecipesTable.vue` | "Receita" → "Ficha técnica"; "Custo porção (CMV)" → "Custo do prato (CMV)"; "Custo por dose" → "Custo por porção" (até a Tech-spec 36); "Algum ingrediente está sem custo." → "Algum insumo está sem custo."; "Os preparos de produção aparecem aqui com custo por dose e validade." → "Os preparos cadastrados aparecem aqui com custo, rendimento e validade." |
| `components/RecipeStepsSection.vue` | "…execução padronizada da receita." → "Passo a passo para a equipe repetir igual." |
| `components/RecipeShelfLifeSection.vue` | "Produção só salva com pelo menos um modo." → "O preparo só salva com pelo menos um modo." ("conclusão da produção" fica) |
| `components/SemiPreparedStockSection.vue`, `SemiPreparedLinkNotice.vue` | "Os ingredientes ainda não têm custo…" → "Os insumos ainda não têm custo…"; "Esta produção é o insumo…" → "Este preparo é o insumo…" |
| `components/RecipeCategoryFormDialog.vue` | "…está em Pratos e em Produção…" → "…está em Pratos e em Preparos…" |
| `components/RecipeDeactivateDialog.vue` | "Esta produção é usada por…" → "Este preparo é usado por…"; "aviso no ingrediente" → "aviso no insumo"; "indicadores do painel" → "indicadores de Fichas Técnicas" |
| `components/RecipeFormHeader.vue` | "indicadores do painel" → "indicadores de Fichas Técnicas" |
| `components/RecipeSavedDialog.vue`, `views/RecipeFormView.vue` | "Voltar ao painel" → "Voltar para Fichas Técnicas" |
| `views/RecipeFormView.vue` | "Produção" → "Preparo"; "Salvar Prato", "Salvar Produção" → "Salvar prato", "Salvar preparo"; "…informações técnicas da receita." → "Preencha os dados da ficha técnica."; "{nome} foi salva com o código…" → "A ficha {nome} foi salva com o código…" |
| `views/RecipesView.vue` | Subtítulo → "Custo (CMV), rendimento e modo de preparo de pratos e preparos."; cozinheiro → "Rendimento e modo de preparo de pratos e preparos."; substantivo sem tipo "receitas" → "fichas" |
| `views/RecipeCategoriesView.vue` | "Organize as fichas técnicas do cardápio." → "Organize as fichas técnicas." |
| `schemas/recipe-form.schema.ts` | "Informe o nome da receita." → "Informe o nome do prato."; "…do insumo produzido." → "Informe o nome do preparo."; "O tipo de embalagem…" → "O recipiente de serviço…"; "Informe o preço no cardápio." → "Informe o preço de venda." |
| `route.ts` | "Nova Ficha" → "Nova ficha técnica" |

### 6.2. Estoque e demais módulos

| Feature | Arquivo | Hoje → passa a |
|---------|---------|----------------|
| `inventory` | `components/GroupsTable.vue` | "Insumos produzidos pelas fichas de produção" → "Insumos produzidos pelos preparos" |
| | `components/GroupCategoriesTable.vue` | "…vêm das fichas técnicas de produção." → "…vêm das fichas de preparo." |
| | `views/GroupDetailView.vue` | "…vêm das fichas técnicas de produção e são vinculadas automaticamente." → "…vêm das fichas de preparo e são vinculadas automaticamente." |
| | Demais telas | O nome do grupo vem da API (Inventory 70). Nenhum texto fixo diz "Produção" como grupo; conferir as fixtures dos testes e stories |
| `production` | `views/NewProductionView.vue` | "processo(s)" → "preparo(s)", com concordância; "Limite de N processos por produção." → "Limite de N preparos por vez."; "Buscar processo por nome, categoria ou ingrediente..." → "Buscar preparo por nome, categoria ou insumo..."; "Preparos selecionados para entrar em linha de produção" → "Preparos que vão virar ordens de produção" |
| | `components/SelectedRecipeCard.vue` | "Processo • {categoria}" → "Preparo • {categoria}" |
| | `views/ProductionView.vue` | "Gerencie suas preparações, acompanhe…" → "Gerencie seus preparos, acompanhe…" |
| | `components/OrderItemsTable.vue`, `LotInputsTable.vue` | "Insumos da receita" → "Insumos da ficha"; "Quantidade da receita" → "Quantidade da ficha" |
| `stock-count` | `utils/report.ts` | "Só em sub-receita" → "Só em preparos" |
| | `components/MeasureItemCard.vue` | "semi-preparado" → "produzido" |
| | `utils/review.ts` | "O semi produzido é da semana…" → "O insumo produzido é da semana…" |
| | `constants.ts` | `ITEM_TYPE_LABELS.raw`: "Bruto" → "Comprado" |
| `purchasing` | `components/PurchaseItemSearchField.vue` | "Semi-preparados não entram em compras." → "Insumos produzidos não entram em compras." |
| `movements`, `sales` | — | Nada muda (ADR-005 §2.2) |

### 6.3. Importação (P2)

Em `ImportRecipesView.vue` e `components/RecipeImport*.vue`, a mesma tabela: Produções → Preparos (aba, contagem "4 preparos e 8 pratos", colunas, "Esta produção tem…" → "Este preparo tem…"), Ingredientes → Insumos (nome da aba), Preço no cardápio → Preço de venda, "A receita rende {n} pratos" → "A ficha rende {n} pratos". O nome da aba num erro vem da API. A fixture `import-recipes.fixture.ts` é refeita a partir de uma resposta real.

### 6.4. "Status" → "Situação" (P1)

Trocam o título de coluna, "Todos os status" → "Todas as situações" e "Filtrar por status" → "Filtrar por situação" em:

- `recipes`: `RecipesTable`, `RecipesFilters`, `RecipeCategoryFilters`, `ConservationModesTable`, `ConservationModeFilters`;
- `inventory`: `CategoryFilters`, `InventoryFilters`, `stock-level-presentation.ts`;
- `production`: `OrdersTable`, `OrdersFilters`, `order-status-presentation.ts`;
- `team`: `TeamMembersTable`, `TeamFilters`; `operational`: `DeviceTable`.

Os parâmetros de URL (`?status=`) não mudam. As telas de Compras, Vendas, Lotes, Contagem e importações já dizem "Situação".

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma spec para todas as features | O usuário pediu que os dois lados mudem juntos |
| D2 | Antes das telas novas | Lista, formulário e detalhe já nascem com os nomes certos |
| D3 | "Bruto" da Contagem entra | É o último resto da ADR-002 no mesmo filtro que diz "Produzido" |

## 9. Critérios de aceite

- [x] Nas buscas abaixo, em `frontend/src` sem testes nem stories, só sobram comentário, URL e o que a ADR-005 §2.2 mantém:
  - `[Dd]oses?\b`, `[Pp]rocessos?\b`, `[Ss]ub-receita`, `[Ss]emi-preparad`, `[Pp]reparaç`
  - `[Ii]ngrediente`, `no cardápio`, `[Cc]onsolidado`, `[Mm]argem.*[Rr]eal`, `ao painel`
  - `[Rr]eceita`: só `features/sales` e URL
  - `Status` e `status` em rótulo de tela: nenhum
  - `Produção|produção`: cada linha é ato, ordem ou origem
- [x] A mesma tela nunca mostra "Produção" e "Preparo" para a mesma coisa; o Estoque mostra o grupo "Preparos" e as Fichas a aba "Preparos".
- [x] Vitest completo, `vue-tsc` e lint limpos.
- [x] No navegador (skill `verify`): Grupos, detalhe do grupo, Fichas, Nova Produção e relatório da contagem (este pela story).
- [x] No navegador: importação.

## 10. Casos de teste

Atualizar os textos esperados dos testes ao lado de cada arquivo. Casos novos:

1. `RECIPE_GROUP_LABELS` e os rótulos das duas telas que usam `RecipeGroupSwitch`: "Pratos" e "Preparos".
2. `?tipo=sub-receita` e `?grupo=producao` continuam abrindo a aba "Preparos".
3. Composição de um preparo: a descrição não diz "prato".
4. Nova Produção: "1 preparo selecionado" e "2 preparos selecionados".
5. Relatório da contagem: "Só em preparos"; filtro com "Comprado" e "Produzido".
6. Movimentações: origem "Produção" e tipo "Entrada de produção" iguais.
7. CMV da contagem: a parte "Produção" igual.
