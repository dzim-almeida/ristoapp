# Tech-spec 36 — Lista de fichas: custo, rendimento, validade e padrão visual (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Tech-spec 31](./SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md), [Tech-spec 35](../SPEC-35-FRONT-NAMING-TECH-SPEC.md) |
| Bloqueia     | Tech-spec 38 (menu da linha) |
| Referência   | [Acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) R1, R2, R4, R5, R16 e R17 |

> **Revisão 1 (2026-12-30), implementação:** (1) **Validade:** a tela diz "Refrigerado · 3 dias", e não "72 h": é o texto dos prazos no formulário, nas Produções e nas etiquetas (`formatShelfLife`). (2) **Larguras:** para a coluna de ações caber em 1280 px, o nome vai de 160 a 288 px e a categoria de 80 a 160 px, truncados com `title`; "Custo do prato (CMV)", "Preço de venda" e "Custo por unidade" quebram em duas linhas, e a validade também quando falta espaço. (3) **Fora da lista:** `RecipeListValue.vue` (um valor da ficha, igual na célula e no cartão do celular), `composables/useRecipesFilters.ts` (só o tipo `HealthFilter`), `constants.ts` (nomes por tipo) e `utils.test.ts`. (4) O vazio do aparelho diz "rendimento e validade", que são as colunas dele. (5) O critério "o custo por kg da lista é o mesmo do detalhe" foi conferido no formulário, que é o detalhe até a Tech-spec 38.

---

## 1. Objetivo

A lista mostrar o valor da ficha (e não de uma porção), avisar o custo incompleto e seguir o padrão das tabelas de Compras e Fornecedores, no computador e no celular.

## 2. Escopo

**Dentro do escopo:** `RecipesView`, tabela, filtros, cards, schemas e stories. **Fora do escopo:** ordenação por coluna; Excluir e Duplicar no menu (Tech-spec 38); a lista de categorias.

## 3. Inventário do Figma

Frames `2042:1190` (Pratos) e `2042:1606` (Preparos), da Tech-spec 21. Valem a barra de filtros, os cards e a ordem geral. **Diferem** desta spec, que vence: as colunas, o selo único de status e a coluna "Custo por dose". Cartões do celular: sem frame, no padrão do `SuppliersTable.vue`.

## 4. Estrutura de arquivos

Em `frontend/src/features/recipes/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/recipe-list.schema.ts` | alterar | Campos da Tech-spec 31 §5 |
| `schemas/filters.schema.ts` | alterar | `saude=custo-incompleto` → `incomplete` |
| `types.ts` | alterar | `HealthFilter`; tipos da lista e do resumo |
| `components/RecipesTable.vue` | alterar | §6.1 a §6.3 |
| `components/RecipeHealthBadge.vue` | criar | Selo de saúde ou "Custo incompleto" (também na Tech-spec 38) |
| `components/RecipeStatusBadge.vue` | alterar | Só "Ativa" ou "Inativa" |
| `components/health-presentation.ts` | alterar | Tons e opção nova do filtro |
| `components/RecipesSummaryCards.vue` | alterar | §6.4 |
| `components/RecipesFilters.vue` | alterar | Tipo do filtro de saúde |
| `utils.ts` | alterar | `recipesNoun(type, total)`, `shelfLifeText`, `perUnitText` |
| `views/RecipesView.vue` | alterar | §6.5 |
| `views/RecipesView.stories.ts` | alterar | §6.6 |
| Testes ao lado e `views/recipes-device.test.ts` | alterar | §10 |
| `README.md` da feature | alterar | `components/` |

## 5. Contrato consumido

`GET /recipes/recipes` e `/summary` (Tech-spec 31), e as leituras do aparelho com o mesmo schema. Os campos novos entram no zod como obrigatórios: backend e tela saem no mesmo PR, e o backend vai antes.

## 6. Especificação técnica

### 6.1. Colunas

| Pratos | Preparos | Aparelho (todos os tipos) |
|--------|----------|---------------------------|
| Ficha técnica | Ficha técnica | Ficha técnica |
| Categoria | Categoria | Categoria |
| Custo do prato (CMV) | Custo total | Tipo ("Prato", "Preparo") |
| Preço de venda | Rendimento | Rendimento |
| CMV % | Custo por unidade | Validade |
| Saúde | Validade | Situação |
| Situação | Situação | Ações |
| Ações | Ações | |

- **Ficha técnica:** nome em 14 px, uma linha, truncado com `title`; embaixo, o código em `font-mono text-xs`. Largura máxima `max-w-72`. O nome fica fixo na rolagem lateral, como hoje.
- **Categoria:** 14 px, uma linha, truncada, `title` com o nome (inativa: "{nome} (categoria inativa)").
- **Custo total:** `consolidated_cost`. **Rendimento:** "2,5 kg". **Custo por unidade:** `cost_per_unit` como "R$ 14,20 / kg". Números em `tabular-nums`, à direita, 14 px.
- **Validade:** o modo padrão, "Refrigerado · 72 h"; com mais modos, "+ 1" com os outros no `title` e em texto para leitor de tela. Sem prazo, o selo "Sem validade", que sai do lado do nome.
- **Quem não vê valores:** saem Custo, Preço, CMV %, Saúde e Custo por unidade; em Pratos ficam Ficha técnica, Categoria, Situação e Ações.

### 6.2. Custo incompleto

- Prato: CMV % "—" e selo **"Custo incompleto"** (`amber`) na coluna Saúde. O custo aparece com o ícone de alerta e a dica "Algum insumo está sem custo: o valor real é maior."
- Preparo: o mesmo ícone em Custo total e Custo por unidade.

### 6.3. Saúde, situação e celular

- Saúde: Lucrativo `success`, Equilibrado `neutral`, Alerta CMV `danger`. Ficha inativa mostra a saúde, com a linha esmaecida.
- Situação: "Ativa" `success` com ponto; "Inativa" `neutral`, no formato do `SuppliersTable`.
- Abaixo de 640 px, `stacked` com o `card`: nome e menu na primeira linha; código e categoria; os selos; e os pares rótulo e valor da aba, em duas colunas.
- Falha de carga: dentro da tabela, "Não foi possível carregar as fichas técnicas", a mensagem da API e "Tentar novamente". Sai o alerta de cima.

### 6.4. Cards

| Aba | Cards |
|-----|-------|
| Pratos | "Total de pratos"; "CMV médio dos pratos"; "Lucro médio por prato" (sem o sufixo "/ porção, em média") |
| Preparos | "Total de preparos"; "Sem validade" |

Com `incomplete_cost` maior que zero, para quem vê valores: legenda "3 fichas com custo incompleto ficaram fora" nos dois cards de média, e "3 com custo incompleto" no total de preparos.

### 6.5. Página

- Botão "Ficha técnica" → **"Nova ficha técnica"**, também na lista vazia.
- "Importar fichas" ganha `w-full sm:w-auto`, como os outros.
- Rodapé: `BaseTableFooter` com `recipesNoun` ("prato", "pratos", "preparo", "preparos", "ficha", "fichas"). Some o rodapé próprio e o texto em maiúsculas.

### 6.6. Stories

O decorator ganha as rotas `fichas-tecnicas-modos-conservacao` e `fichas-tecnicas-importar`. Stories novas: custo incompleto, celular (cartões) e erro de carga.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Código embaixo do nome, em vez de coluna. Revisa a coluna "Código" da ADR-002 §2.2 | Com Saúde e Situação separadas seriam nove colunas, e a de ações sairia da tela em 1280 px ([aprendizado](../../../docs/sales/learn/2026-11-21-wide-table-hides-actions-column.md)) |
| D2 | "Custo por unidade" no título e a unidade na célula | Cada preparo tem a sua: kg, L ou un |
| D3 | Só o modo padrão visível | É o que a conclusão da ordem marca; os outros ficam a um toque, no detalhe |

## 8. Ajustes em outras specs

Notas de revisão nas [Tech-spec 06](./SPEC-06-FRONT-DASHBOARD-TECH-SPEC.md), [12](./SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md) e [21](./SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md).

## 9. Critérios de aceite

- [x] Em 1280 px com o menu aberto, a coluna de ações aparece sem rolar, nas duas abas.
- [x] Em 390 px não há rolagem lateral, e tudo o que a tabela mostra está no cartão.
- [x] Nenhuma ficha com custo incompleto aparece como Lucrativo.
- [x] O custo por kg da lista é o mesmo do detalhe.
- [x] `RecipesView` abre no Storybook sem aviso de rota.
- [x] Vitest, `vue-tsc` e lint limpos; navegador pela skill `verify`.

## 10. Casos de teste

**`components.test.ts` e `RecipesView.test.ts`**

1. Colunas de Pratos, na ordem; de Preparos, na ordem; do cozinheiro, sem valores.
2. Preparo de R$ 35,50 que rende 2,5 kg: "R$ 35,50", "2,5 kg" e "R$ 14,20 / kg".
3. Prato incompleto: "—" no CMV, selo "Custo incompleto", dica no custo.
4. Tons de Lucrativo e Equilibrado diferentes.
5. Prato inativo: "Inativa" na situação e a saúde na coluna dela.
6. Validade: um modo; dois modos com "+ 1"; nenhum, "Sem validade".
7. Nome longo: truncado, com `title`.
8. Rodapé "Exibindo 1 a 20 de 38 pratos"; com 1, "prato"; no aparelho, "fichas".
9. Erro: mensagem na tabela e "Tentar novamente" refaz lista e resumo.
10. Celular: cartões com o menu; o nome leva ao detalhe.
11. Cards: rótulos novos; legenda de incompletos com 1 e com 3; sem legenda com 0 e para o cozinheiro.
12. `?saude=custo-incompleto` manda `health=incomplete`; valor inválido cai no padrão.
13. Aparelho: colunas próprias, sem R$, com o tipo.
