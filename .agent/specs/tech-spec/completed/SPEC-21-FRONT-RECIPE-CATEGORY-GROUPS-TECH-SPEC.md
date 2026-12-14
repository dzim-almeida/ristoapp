# Tech-spec 21 — Abas Pratos e Produção nas Fichas Técnicas e categorias por grupo (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12; aprovada pelo usuário no mesmo dia, com as recomendações das três perguntas: Revisão 1 da Tech-spec 20, telas sem frame pela proposta e aparelho sem abas) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Tech-spec 20](./SPEC-20-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) (categorias por grupo, `group` nas rotas, `CATEGORY_NOT_IN_RECIPE_GROUP`) **e a Revisão 1 (aprovada, §12)** (cards e contagens por aba), Tech-spec 05 (tela de categorias), 06 (painel), 07 e 08 (formulário), 11 (selo "Sem validade"), 16 e 19 (aparelho e cozinheiro), 17 (importação), UI-01 a UI-15 |
| Bloqueia     | Nada |
| Referência   | [acordo dos grupos](../../../docs/inventory/ACORDO-GRUPOS.md) decisões 9, 20, 21 e 23 e §6; [ADR-003](../../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md); Figma, página "Grupos de insumos • Design (12-12-2026)" (arquivo `uQ1EIUdvEy6pG1Uu570cXb`), frames `2042:*` do §3 |

---

> **Revisão 1 (2026-12-12) — implementação:**
> - **Tipo da aba:** `RecipesFilters.type` continua `RecipeType | null`; `null` só no aparelho (D7). No aplicativo `readRecipesQuery(query, { device })` devolve `final_dish` quando `tipo` falta, e `toRecipesQuery` não escreve o padrão.
> - **`RecipeGroupSwitch`:** trabalha com `RecipeGroup` (a Visão Geral converte com `groupOf`/`typeOf`), recebe `counts` já formatados (`"38"`, `"3 de 15"`, `"—"`) e tem a prop `legend`; as duas telas o usam. Depois de trocar a aba o foco fica no seletor (mover o foco para a tabela quebraria a navegação por setas).
> - **Categoria no formulário:** o aviso de remoção nasce do `RecipeCategoryField` (observa as opções do novo grupo); uma categoria já salva na ficha nunca é limpa, vira "(fora do grupo)". `CATEGORY_NOT_IN_RECIPE_GROUP` recarrega as opções do formulário.
> - **Limite e vínculo:** a contagem "N de 15" conta categorias ativas e inativas do grupo (sem busca nem status); com a contagem ainda desconhecida o limite não é aplicado no cliente, a API decide. O diálogo "Vincular existente" lê até 100 categorias ativas e filtra as que já têm o grupo; a busca não tem pausa (uma leitura por tecla, `keepPreviousData`).
> - **Importação:** a linha com erro de categoria é reconhecida pelo texto do erro (contém "categoria"); a API não manda um código por linha.
> - **Testes:** os casos de `useRecipeCategoryGroupActions` e `RecipeLinkCategoryDialog` (§14, 22 e 23) ficam em `RecipeCategoriesView.test.ts`, que exercita o fluxo completo; não há arquivo de teste separado para eles. Caso 7 (categoria fora do grupo sai da URL) usa o efeito que já existia na `RecipesView`.
> - **Verificação:** testes (2758 passando), `vue-tsc`, lint e `check_harness.py` limpos. Navegador (Chromium, API simulada) com admin, estoquista e cozinheiro: abas, cards, colunas, vazios, categorias por aba, limite, vincular, tirar do grupo (sucesso e `409`), formulário (troca de tipo) e importação. Backend e ponta a ponta reais **não verificados** (sem Python 3.14 no ambiente). Os frames `2042:*` foram usados na Visão Geral; as outras telas seguem o §8 a §10 (sem frame).

## 1. Objetivo

Levar os dois grupos fixos de categorias de ficha (`dish`, `production`; Tech-spec 20) para as telas, como as **abas "Pratos" e "Produção"**:

1. **Visão Geral de Fichas Técnicas:** abas entre o cabeçalho e os cards, com contagem; cada aba mostra só as fichas do tipo, **cards próprios**, filtros próprios (a saúde financeira só em Pratos) e o filtro de categoria só com as categorias do grupo da aba (decisão 20).
2. **Formulário da ficha:** o campo "Categoria" lista só as categorias do grupo do **tipo** da ficha (`final_dish` → Pratos, `sub_recipe` → Produção).
3. **Categorias de Ficha:** as mesmas abas, cada uma com o limite de **15**, "Nova Categoria" já no grupo da aba, **vincular existente** e **tirar do grupo** (decisão 20).
4. **Importação de fichas:** só categoria de Pratos; sem criar nem reativar categoria (decisão 21).

## 2. Escopo

**Dentro do escopo**
- Abas, cards, tabela e filtros da Visão Geral (§5 a §7), com o estado na URL.
- Campo "Categoria" do formulário por tipo (§8).
- Tela "Categorias de Ficha" por aba, com o limite, o vínculo e o desvínculo (§9).
- Importação de fichas (§10).
- Zod, tipos, serviço e chaves de cache dos pontos acima.

**Fora do escopo**
- Backend: a Tech-spec 20 e a **Revisão 1** do §12. Nenhuma rota além delas.
- O **aparelho compartilhado** da cozinha: continua com a lista de hoje (D7).
- Novo componente de abas em `shared/`: as abas usam o `BaseSegmentedControl` existente (`RecipeGroupSwitch.vue`, D8).
- Telas de outros módulos (produção, vendas): `category_name` das fichas lido como texto não muda.

---

## 3. Inventário do Figma

Página "Grupos de insumos • Design (12-12-2026)", arquivo `uQ1EIUdvEy6pG1Uu570cXb`. Links em [`figma/LINKS.md`](../../../docs/tech-spec/figma/LINKS.md).

| Frame | `node-id` | Tela e estado |
|-------|-----------|---------------|
| Fichas Técnicas • Aba Pratos | `2042:1190` | Abas "Pratos 38" (ativa) e "Produção 12" (no sistema: `BaseSegmentedControl`, §7.1); cards **Total de pratos**, **CMV do cardápio**, **Lucro líquido unitário**; filtros Categoria, Status, Saúde financeira; colunas Código, Receita, Categoria, Custo porção (CMV), Preço de venda, CMV %, Status; rodapé "Exibindo 1 a 6 de 38 pratos" |
| Fichas Técnicas • Aba Produção | `2042:1606` | Cards **Total de preparos** e **Sem validade** ("Não podem ser produzidos"); filtros Categoria e Status (sem saúde); colunas Código, Receita (com o selo "Sem validade"), Categoria, **Custo por dose**, Status (Ativa/Inativa); rodapé "Exibindo 1 a 6 de 12 preparos" |
| Filtro de categoria (Pratos, aplicado) | `2042:1984` | Categoria escolhida destacada; só linhas dela |
| Filtro de categoria (Produção, lista aberta) | `2042:2354` | "Todas as categorias" (marcada) e só as do grupo Produção (Bases, Caldos e Fundos, Massas e Preparos, Molhos e Bases, Recheios e Cremes) |
| Aba Pratos vazia | `2042:2747` | "Pratos 0", cards "0", "—", "—"; tabela vazia: "Nenhum prato cadastrado" / "Os pratos cadastrados aparecem aqui com custo, preço de venda e CMV." / botão "Ficha técnica" |
| Aba Produção vazia | `2042:3008` | "Produção 0", cards "0" e "0"; "Nenhum preparo cadastrado" / "Os preparos de produção aparecem aqui com custo por dose e validade." / botão "Ficha técnica" |

**Sem frame:** formulário da ficha, tela "Categorias de Ficha" (abas, limite, vincular, desvincular), importação de fichas. O desenho cobre só a Visão Geral. A spec propõe o §8 a §10 com os componentes da tela atual (**Pergunta 2**).

**Sobras e diferenças do desenho** (a spec e o contrato vencem, `AGENT.md` §3):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Cards por aba, com "Sem validade" | `2042:1606` | O resumo de hoje (`GET /recipes/recipes/summary`) não aceita tipo e não conta "sem validade". Vale com a **Revisão 1** do §12 (**Pergunta 1**) |
| Contagem nas abas | "38" e "12" | Vem do mesmo resumo (`counts`); soma ativas e inativas, o total da lista; o card "Total de …" continua só das ativas (`total_recipes`) |
| Seletor das abas | Abas sublinhadas com selo de contagem | `BaseSegmentedControl`, o padrão do sistema; o desenho de referência não muda (§7.1) |
| Select "Todos os tipos" | Some | O tipo é a aba (D1) |
| Aparelho | Não desenhado | Sem abas, com o select de tipo de hoje (D7) |
| "Sem validade" em Produção | Selo ao lado do nome | Já existe (`data-part="no-shelf-life"`); não muda |

---

## 4. Estrutura de arquivos

Tudo em `frontend/src/features/recipes/`.

```
service.ts                                 # ALTERAR — group nas categorias; vincular e desvincular; resumo por tipo
import-service.ts                          # ALTERAR — sai category_action e can_manage_category
types.ts · constants.ts · utils.ts         # ALTERAR — RecipeGroup, RecipesSummary novo, chaves, textos
schemas/
├── category.schema.ts                     # ALTERAR — `groups` na categoria; GroupCounts
├── filters.schema.ts                      # ALTERAR — `tipo` sempre presente (aba)
├── category-filters.schema.ts             # ALTERAR — `grupo` (aba)
├── recipe-list.schema.ts                  # ALTERAR — resumo com without_shelf_life e counts
└── recipe-form.schema.ts                  # sem mudança de regra (ver §8)
composables/
├── useRecipesFilters.ts                   # ALTERAR — a aba é o tipo; trocar de aba limpa categoria e saúde
├── useRecipesSummary.ts                   # ALTERAR — chave com o tipo
├── useRecipeCategoryOptions.ts            # ALTERAR — aceita o grupo
├── useRecipeCategoryFilters.ts            # ALTERAR — aba (`grupo`)
├── useRecipeCategories.ts                 # ALTERAR — passa `group`
├── useRecipeGroupCounts.ts                # CRIAR — total de categorias por grupo (limite "N de 15")
├── useRecipeCategoryGroupActions.ts       # CRIAR — vincular e desvincular (confirmação e erros)
├── useLinkableRecipeCategories.ts         # CRIAR — categorias ativas fora do grupo, para vincular
├── useSaveRecipeCategory.ts               # ALTERAR — criar com `group`
├── useRecipeCategoryActions.ts            # sem mudança de regra (status, excluir)
├── useSuggestedRecipeCategories.ts        # sem mudança
└── useRecipeImport.ts                     # ALTERAR — sem category_action
components/
├── RecipeGroupSwitch.vue                  # CRIAR — Pratos/Produção com contagem, sobre o BaseSegmentedControl (as duas telas)
├── RecipesFilters.vue                     # ALTERAR — sem "tipo"; saúde só em Pratos; categorias do grupo
├── RecipesSummaryCards.vue                # ALTERAR — cards por aba
├── RecipesTable.vue                       # ALTERAR — colunas e vazio por aba
├── RecipeCategoryField.vue                # ALTERAR — categorias do grupo do tipo; "Nova categoria" inline no grupo do tipo (D5)
├── RecipeDataSection.vue                  # ALTERAR — passa o tipo ao campo
├── RecipeCategoriesTable.vue              # ALTERAR — menu com "Tirar do grupo"; vazio por aba
├── RecipeCategoryActionsMenu.vue          # ALTERAR — item "Tirar do grupo"
├── RecipeCategoryFormDialog.vue           # ALTERAR — criar já no grupo da aba
└── RecipeLinkCategoryDialog.vue           # CRIAR — "Vincular existente"
views/
├── RecipesView.vue                        # ALTERAR — abas, cards, filtros; aparelho como hoje
├── RecipeCategoriesView.vue               # ALTERAR — abas, limite, vincular
├── RecipeFormView.vue                     # ALTERAR — troca de tipo limpa a categoria incompatível
└── ImportRecipesView.vue                  # ALTERAR — sem botões de categoria
```

README da feature (`frontend/src/features/recipes/README.md`): acrescentar os arquivos novos (`AGENT.md` §5).

---

## 5. Contrato consumido e schemas

Rotas da Tech-spec 20 (§4) e do resumo revisto (§12).

### 5.1. Categorias — `schemas/category.schema.ts`

```ts
export const RECIPE_GROUPS = ['dish', 'production'] as const // order of the API: dish first
export const recipeGroupSchema = z.enum(RECIPE_GROUPS)
export const RECIPE_GROUP_CATEGORY_LIMIT = 15 // mirror of the API (Tech-spec 20 decision 2)
// recipeCategorySchema ganha:
groups: z.array(recipeGroupSchema),
```

`recipeCategoryOptionSchema` não muda. `GroupOf(type)`: `final_dish → 'dish'`, `sub_recipe → 'production'` (`utils.ts`).

### 5.2. Resumo — `schemas/recipe-list.schema.ts` (Revisão 1, §12)

```ts
export const recipesSummarySchema = z.object({
  total_recipes: z.number().int(),
  average_cmv_percent: z.string().nullable(),
  average_profit: z.string().nullable(),
  without_shelf_life: z.number().int().nullable(), // only on the production tab
  counts: z.object({ final_dish: z.number().int(), sub_recipe: z.number().int() }), // always both: the tabs
})
```

### 5.3. Filtros na URL

- **Visão Geral** (`filters.schema.ts`): o parâmetro `tipo` (`prato` | `sub-receita`) **é a aba**; ausente = Pratos. `RecipesFilters.type` passa a `RecipeType` (nunca `null`). Links antigos `?tipo=prato` e `?tipo=sub-receita` continuam valendo. `toRecipesQuery` **não escreve** `tipo=prato` (o padrão), só `tipo=sub-receita`. Na visão do aparelho, `tipo` continua opcional (D7).
- **Categorias de Ficha** (`category-filters.schema.ts`): parâmetro novo `grupo` (`pratos` | `producao`; ausente = Pratos). `RecipeCategoryFilters` ganha `group: RecipeGroup`.

---

## 6. Dados

### 6.1. Serviço — `service.ts`

```ts
listCategories(filters)                 // + params.group (a aba); GET /recipes/categories?group=
listCategoryOptions(group?)             // + params.group (GET /recipes/categories/options?group=)
createCategory(name, group)             // POST /recipes/categories { name, group }
linkCategoryGroup(categoryId, group)    // POST /recipes/categories/{id}/groups { group } → RecipeCategory
unlinkCategoryGroup(categoryId, group)  // DELETE /recipes/categories/{id}/groups/{group}
getSummary(type)                        // GET /recipes/recipes/summary?recipe_type=
```

O aparelho (`device/service.ts`) não muda: `listCategoryOptions()` sem grupo e sem resumo (Tech-spec 20 §3, decisão 23).

### 6.2. Consultas e invalidação

| Composable | Chave | Observação |
|------------|-------|------------|
| `useRecipesSummary(type, enabled)` | `recipeKeys.summary(type)` | Cards e contagens da aba; desligado no aparelho. A contagem das duas abas vem de `counts` (um pedido só) |
| `useRecipeCategoryOptions(group?)` | `[...scope, ...recipeKeys.categoryOptions, group ?? 'all']` | Overview: o grupo da aba; formulário: o grupo do tipo; aparelho: sem grupo |
| `useRecipeCategories(filters)` | já inclui `group` | `keepPreviousData` como hoje |
| `useRecipeGroupCounts()` | `recipeKeys.groupCounts` | Dois pedidos `GET /categories?group=…&page_size=1` (`meta.total_items`); alimenta "N de 15" das duas abas, sem busca nem status |
| `useLinkableRecipeCategories(group, search)` | `recipeKeys.linkable(group, search)` | `GET /categories?page_size=100&search=`; ativas **que não têm o grupo** (`!categories.groups.includes(group)`); só com o diálogo aberto |

Toda escrita de categoria invalida `recipeKeys.all`, como hoje.

### 6.3. Constantes

`recipeKeys.summary(type)`, `groupCounts`, `linkable`; `RECIPE_GROUP_LABELS = { dish: 'Pratos', production: 'Produção' }`; `RECIPE_TYPE_LABELS` por aba: `{ final_dish: { total: 'Total de pratos', noun: 'pratos' }, sub_recipe: { total: 'Total de preparos', noun: 'preparos' } }`.

---

## 7. Visão Geral — `RecipesView.vue`

### 7.1. Abas — `RecipeGroupSwitch.vue`

- **Componente do padrão do sistema:** `BaseSegmentedControl` (`shared/components`), o mesmo que a Visão Geral do estoque usa para o tipo do insumo (`InventoryKindSelector`), com `tone="brand"` e `legend="Tipo de ficha"`. O `RecipeGroupSwitch.vue` só monta as duas opções, "Pratos" e "Produção", com a contagem no rótulo ("Pratos 38", `counts.final_dish`; "Produção 12", `counts.sub_recipe`; sem número enquanto carrega e `—` se o resumo falhou). **O frame mostra abas sublinhadas (`2042:1190`); o desenho não muda, e a implementação segue o componente padrão** (instrução do usuário). Nada de `shared/` muda.
- Props: `modelValue: RecipeType`, `counts`. Emite `update:modelValue`. Teclado, foco e `role="radiogroup"` vêm do `BaseSegmentedControl` (setas movem e ativam).
- Trocar de aba: `router.replace` com `tipo`, **limpa** `categoria` e `saude`, mantém `busca` e `status`, volta à página 1 (D2).
- Fica entre o cabeçalho e os cards, nos dois papéis que veem a tela (admin, estoquista, cozinheiro no aplicativo).

### 7.2. Cards — `RecipesSummaryCards.vue`

- **Pratos:** "Total de pratos", "CMV do cardápio", "Lucro líquido unitário" (como hoje, os dois últimos escondidos do cozinheiro).
- **Produção:** "Total de preparos" (`BaseStatCard` com `NotebookText`) e "Sem validade" (`without_shelf_life`, ícone `TriangleAlert` âmbar, apoio "Não podem ser produzidos"). Nenhum dos dois é custo: o cozinheiro vê os dois.
- Vazio: total 0 e "—" nos que dependem de média (`2042:2747`, `2042:3008`).
- Erro do resumo: cards com "—", como hoje; a mensagem aparece uma vez, na tabela.
- O resumo é **da empresa por tipo**, não muda com busca, categoria, status nem saúde (decisão 32 do módulo, mantida).

### 7.3. Filtros — `RecipesFilters.vue`

- Sai o select "Todos os tipos" (o tipo é a aba) **exceto no aparelho** (D7).
- **Categoria:** `useRecipeCategoryOptions(grupoDaAba)`; "Todas as categorias" e só as categorias **ativas vinculadas ao grupo** (`2042:2354`).
- Trocar de aba troca as opções; `categoria` da URL que não está nas opções é removida (efeito que já existe em `RecipesView`).
- **Saúde financeira:** só na aba Pratos e só para quem vê custos; na aba Produção o select não existe e `saude` da URL é descartado (sub-receita não tem saúde financeira; manter o parâmetro daria lista vazia sem explicação).
- Status, busca e paginação como hoje.

### 7.4. Tabela — `RecipesTable.vue`

- **Pratos:** colunas de hoje (Código, Receita, Categoria, Custo porção (CMV), Preço de venda, CMV %, Status, Ações). O cozinheiro vê sem os três de custo.
- **Produção:** Código, Receita (com "Sem validade" e o aviso de custo faltando), Categoria, **Custo por dose** (`cost_per_portion`; rótulo novo), Status, Ações. Sem "Preço de venda" e "CMV %". O cozinheiro vê sem "Custo por dose".
- Rodapé: "Exibindo 1–6 de 38 **pratos**" / "…de 12 **preparos**" (`RECIPE_TYPE_LABELS[type].noun`).
- **Vazio sem filtro** (por aba, `2042:2747`, `2042:3008`): "Nenhum prato cadastrado" / "Os pratos cadastrados aparecem aqui com custo, preço de venda e CMV." e "Nenhum preparo cadastrado" / "Os preparos de produção aparecem aqui com custo por dose e validade.", com o botão "Ficha técnica" para quem edita. **Vazio com filtro:** "Nenhuma ficha encontrada com os filtros atuais." como hoje.
- O botão "Ficha técnica" do cabeçalho e do vazio abre o formulário **já no tipo da aba**: `?tipo=` na rota `nova` (ver §8).

### 7.5. Cabeçalho

"Categorias" (admin) continua levando à tela de categorias; ela abre na aba que estava ativa (`?grupo=pratos|producao`, §9). "Modos de conservação", "Importar fichas" e "Ficha técnica" não mudam. O subtítulo não muda.

---

## 8. Formulário da ficha — `RecipeFormView.vue`, `RecipeDataSection.vue`, `RecipeCategoryField.vue`

- O campo "Categoria" lê `useRecipeCategoryOptions(GroupOf(tipo))`: só as categorias ativas do grupo do tipo. Com o tipo escolhido no cadastro (`showType`), **trocar o tipo** limpa a categoria se ela não estiver no novo grupo, com o aviso "A categoria foi removida: não pertence ao grupo de <Pratos|Produção>.". Na edição o tipo não muda (como hoje).
- A rota `nova` aceita `?tipo=prato|sub-receita` e abre o formulário nesse tipo (vem da aba); sem o parâmetro, o tipo de hoje.
- A categoria atual **inativa ou desvinculada** do grupo continua como opção enquanto escolhida ("(inativa)" ou "(fora do grupo)"), porque a API só revalida quando ela muda (Tech-spec 20 §4.7).
- **Criar categoria no formulário (admin):** o `RecipeCategoryField` já cria categoria pelo select ("Nova categoria"). Passa a criar **no grupo do tipo** (`createCategory(name, group)`); o limite de 15 do grupo aparece como o erro da API. Mantido (D5), porque o fluxo da ficha já existe e a categoria de ficha, ao contrário da de insumo, não tem tela de detalhe de grupo. "Usar categorias sugeridas" também continua (a API as cria nos grupos certos).
- Erros: `CATEGORY_NOT_IN_RECIPE_GROUP` (`422`, campo `categoryId`) mostra a mensagem da API no campo e recarrega as opções do grupo; `RECIPE_GROUP_CATEGORY_LIMIT_REACHED` ao criar inline vai ao diálogo de nova categoria.

---

## 9. Categorias de Ficha — `RecipeCategoriesView.vue`

Sem frame (§3). Mesmo desenho da tela de hoje, com abas.

- `RecipeGroupSwitch` no topo da tabela, sem contagem de fichas; cada aba mostra "N de 15 categorias" (`useRecipeGroupCounts`, a contagem do grupo inteiro, sem busca): chip amarelo com 15 de 15, "Nova Categoria" e "Vincular existente" desabilitados e o aviso "Limite de 15 categorias neste grupo atingido. Tire uma categoria do grupo antes de adicionar outra." Aba na URL: `?grupo=pratos|producao` (ausente = Pratos).
- Lista: `GET /categories?group=<aba>`; colunas Categoria, Fichas, Criada em, Ações. Linha de categoria que está **nos dois grupos** ganha o texto "Também em Produção" (ou "Também em Pratos") sob o nome: o vínculo é a informação desta tela.
- Botões do cabeçalho: **"Nova Categoria"** (cria e vincula ao grupo da aba, `createCategory(name, group)`) e **"Vincular existente"** (`RecipeLinkCategoryDialog`: lista de categorias **ativas** que ainda não têm o grupo da aba, com busca; escolher vincula; `409 CATEGORY_ALREADY_IN_RECIPE_GROUP` e `RECIPE_GROUP_CATEGORY_LIMIT_REACHED` aparecem no diálogo). Só o admin (a tela já é só do admin).
- Menu da linha: "Renomear", "Inativar"/"Reativar", **"Tirar do grupo"** (novo) e "Excluir", como hoje:
  - **Tirar do grupo** pede confirmação ("Tirar «X» do grupo Pratos? As fichas de Pratos não podem usar esta categoria depois."); `409 CATEGORY_IN_USE_IN_RECIPE_GROUP` abre a explicação com a mensagem da API; sucesso: aviso "«X» saiu do grupo Pratos."
  - Renomear e inativar valem para os dois grupos (a categoria é uma só); o aviso do diálogo diz isso quando a categoria está nos dois.
  - Excluir como hoje (só sem fichas; a regra de status continua).
- Vazio por aba: "Nenhuma categoria em Pratos" / "Crie uma categoria ou vincule uma existente." com "Nova Categoria"; o botão "Usar categorias sugeridas" aparece **só** quando a empresa não tem nenhuma categoria de ficha em nenhum grupo (as sugeridas se distribuem pelos dois grupos).
- A busca e o status continuam como hoje e valem dentro da aba.

---

## 10. Importação de fichas — `ImportRecipesView.vue`, `import-service.ts`, `useRecipeImport.ts`

Segue a Tech-spec 20 §6.7.

- Saem `category_action`, `can_manage_category`, `needsCategoryReview` e o link "Reativar categoria (nova aba)"; o `rowSchema` perde os dois campos.
- Os textos de erro da linha vêm da API (por exemplo "Cadastre a categoria «Saladas» no grupo Pratos em Categorias de Ficha para importar esta ficha."). A linha com erro de categoria mostra o link **"Abrir Categorias de Ficha"** (nova aba, `RECIPE_CATEGORIES_ROUTE_NAME`, `?grupo=pratos`) para o admin; o estoquista vê só o texto (a API já prefixa "Peça a um administrador.").
- O texto de apoio "As categorias e os insumos precisam estar ativos no sistema" passa a "A categoria precisa estar ativa e no grupo Pratos; os insumos, ativos."
- "Reanalisar" só quando o mapeamento muda ou faltam colunas.
- A `IMPORTACAO` do módulo de fichas (se o manual cita categoria criada na importação) é atualizada junto.

---

## 11. Decisões, ações e acessibilidade

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O tipo é a aba; sem "Todos os tipos" | Decisão 20: cada aba mostra só as fichas do tipo; o par tipo↔grupo é fixo (decisão 9). Links `?tipo=` antigos seguem valendo |
| D2 | Trocar de aba mantém busca e status e limpa categoria e saúde | A categoria é do grupo e a saúde só existe em Pratos; busca e status fazem sentido nas duas |
| D3 | Os cards e a contagem das abas vêm de um resumo por tipo (Revisão 1) | Os cards mudam por aba no desenho (`2042:1190`, `2042:1606`); o resumo de hoje é da empresa inteira e não conta "sem validade". **Pergunta 1** |
| D4 | Cozinheiro: cards de contagem e de "Sem validade", sem os de custo; sem custo nas colunas | Tech-spec 06 decisão 31 (custo escondido) e Tech-spec 19 |
| D5 | O formulário da ficha continua criando categoria inline, agora no grupo do tipo | Já existe (Tech-spec 05 §4) e a ficha não tem uma tela de detalhe de grupo como o estoque; tirar seria perder função sem pedido |
| D6 | "Tirar do grupo" é item do menu da categoria, com a confirmação e o `409` explicado | A Tech-spec 20 trouxe o desvínculo (§4.6) e o acordo pede 15 por grupo: sem desvincular, o limite não teria saída |
| D7 | O aparelho da cozinha continua sem abas, com o select "Tipo" e as categorias sem grupo | A Tech-spec 20 mantém o aparelho como está (decisão 23); ele não tem resumo para contagens |
| D8 | As abas usam o `BaseSegmentedControl` existente, por um wrapper local (`RecipeGroupSwitch`) | É o seletor que o sistema já usa para trocar a visão da mesma lista (tipo do insumo). O usuário pediu o padrão do sistema, sem mudar o desenho; criar `BaseTabs` seria spec de UI à parte |
| D9 | O botão "Ficha técnica" abre o formulário no tipo da aba (`?tipo=`) | O usuário já escolheu o tipo ao trocar de aba |
| D10 | "Usar categorias sugeridas" fica na tela de categorias de ficha, só com a empresa sem categorias | A decisão 17 é do estoque; a API de fichas mantém a rota (Tech-spec 20 §4.4) |

**Escritas e papéis:** inalterados. Categorias: admin. Ficha: admin e estoquista (o cozinheiro lê). **Acessibilidade:** seletor com `role="radiogroup"` do `BaseSegmentedControl` e teclado; contagem lida ("Pratos, 38"); chip de limite com texto; foco na tabela depois de trocar a aba. **Stories:** `RecipesView` (Pratos, Produção, vazias, filtro de categoria), `RecipeCategoriesView` (abas, limite, vincular), `RecipeGroupSwitch`.

**Perguntas ao usuário (respondidas em 2026-12-12: aprovadas as recomendações):**

1. **Os cards por aba (com "Sem validade") e a contagem das abas exigem uma Revisão na Tech-spec 20** (backend: `GET /recipes/summary` com `recipe_type`, mais `without_shelf_life` e `counts`; texto no §12). *Recomendo aprovar*: o desenho já pede os números, e a alternativa (cards da empresa inteira, abas sem contagem) trocaria o que o design escolheu. A Tech-spec 20 já prevê isso ("entra por Revisão N depois da volta do design").
2. **Formulário, "Categorias de Ficha" com abas e importação não têm frame.** Posso seguir o §8 a §10 e confirmar na verificação no navegador? *Recomendo seguir* (reaproveita as telas de hoje, só com a aba e o vínculo); se preferir, peço o desenho antes.
3. **Aparelho sem abas (D7)**, como a Tech-spec 20 deixa? *Recomendo manter assim*: o aparelho é leitura simples e não tem resumo.

---

## 12. Ajustes em outras specs

- **Tech-spec 20 — Revisão 1 (aprovada pelo usuário e aplicada na Tech-spec 20 em 2026-12-12; texto completo no §4.9 e §6.8 dela):** `GET /recipes/recipes/summary` (hoje sem parâmetros, `RecipesSummaryQuery` com `extra="forbid"`) passa a aceitar `recipe_type` (opcional; sem ele, como hoje). A saída `RecipesSummaryOut` ganha:
  - `without_shelf_life: int | None`: sub-receitas **ativas** sem validade (`has_shelf_life = false`); `null` quando `recipe_type` não é `sub_recipe`;
  - `counts: { final_dish: int, sub_recipe: int }`: total de fichas (ativas e inativas) de cada tipo, **independente** de `recipe_type`;
  - `total_recipes`, `average_cmv_percent` e `average_profit` passam a valer para o tipo pedido (hoje, para a empresa; a média de CMV e de lucro só tem sentido em pratos; para `sub_recipe`, `null`).
  Testes de backend: resumo sem tipo igual ao de hoje; com cada tipo; `without_shelf_life` ativa x inativa; `counts` com os dois tipos; isolamento por empresa. A mudança cai em `recipes/schemas/recipes.py`, `services/` e `repository.py` do `recipes` (mesmo módulo da Tech-spec 20).
- **Tech-spec 05, 06, 07, 08 e 17 (concluídas):** nota de revisão em cada uma ("tela por aba/grupo, Tech-spec 21"; a 17: sem criar nem reativar categoria na importação).
- **`docs/tech-spec` CHANGELOG e SUMMARY:** na implementação.

---

## 13. Critérios de aceite

- [x] A Visão Geral tem as abas Pratos e Produção com contagem, estado em `?tipo=` (Pratos por padrão), links antigos válidos, teclado e leitor de tela.
- [x] Cada aba mostra só as fichas do seu tipo, os cards da aba (Pratos: total, CMV, lucro; Produção: total e "Sem validade"), as colunas da aba, o rodapé "pratos"/"preparos" e o vazio da aba.
- [x] O filtro de categoria lista só as categorias ativas do grupo da aba; a saúde financeira só existe em Pratos e para quem vê custos.
- [x] Trocar de aba mantém busca e status e limpa categoria e saúde; categoria de outra aba na URL sai.
- [x] O formulário lista só as categorias do grupo do tipo; trocar o tipo limpa a categoria incompatível; "Ficha técnica" na aba abre o formulário no tipo da aba.
- [x] "Categorias de Ficha" tem as abas, "N de 15", limite com aviso, "Nova Categoria" e "Vincular existente" no grupo da aba, "Tirar do grupo" com a explicação do `409`, e "Também em …" para a categoria nos dois grupos.
- [x] A importação não cria nem reativa categoria e mostra os textos da API com o link para Categorias de Ficha para o admin.
- [x] O aparelho e o cozinheiro: aparelho sem mudança; cozinheiro sem custos nos cards e nas colunas.
- [x] Stories escritas (`RecipesView`, `RecipeCategoriesView`, `RecipeGroupSwitch`). Axe: **não verificado** (Storybook não roda neste ambiente).
- [x] Verificação no navegador (skill `verify`) com admin, estoquista e cozinheiro: abas, filtros, formulário, categorias por aba, importação, aparelho. Compara os frames `2042:*` (skill `design`).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` verdes, uma vez, depois da última mudança; `python3 .agent/tools/check_harness.py` sem achados.

---

## 14. Casos de teste

### Schemas e filtros (`filters.test`, `category-schemas.test.ts`, `recipe-schemas.test.ts`)
1. `?tipo=` ausente → Pratos; `prato` e `sub-receita` lidos; valor inválido → Pratos; `toRecipesQuery` não escreve o padrão e escreve `tipo=sub-receita`.
2. No aparelho `tipo` ausente continua "todos os tipos".
3. `?grupo=pratos|producao|lixo` nas categorias → grupo ou Pratos.
4. `recipeCategorySchema` aceita `groups`; resumo aceita `without_shelf_life: null` e `counts`.

### `useRecipesFilters.test.ts`
5. `setType` mantém busca e status, limpa categoria e saúde, volta à página 1.
6. `clear` mantém a aba.
7. Categoria que não é opção do grupo é removida da URL.

### `RecipeGroupSwitch.test.ts`
8. Duas opções do `BaseSegmentedControl` com contagem no rótulo; a escolhida marcada; clique troca; setas movem e ativam; contagem `—` quando o resumo falha.

### `RecipesSummaryCards`, `RecipesTable`, `RecipesFilters`, `RecipesView.test.ts`
9. Pratos: três cards; cozinheiro só o total. Produção: "Total de preparos" e "Sem validade" ("Não podem ser produzidos"); cozinheiro vê os dois.
10. Vazios: 0 e "—".
11. Colunas: Produção com "Custo por dose" e sem preço e CMV; Pratos com todas; cozinheiro sem custo.
12. Rodapé "pratos"/"preparos"; vazio sem filtro por aba (textos do frame); vazio com filtro.
13. Filtro de categoria com as opções do grupo da aba; saúde só em Pratos e só com custos.
14. Aparelho: select de tipo, sem abas e sem cards.
15. "Ficha técnica" abre `nova?tipo=…` da aba.

### Formulário (`RecipeFormView.test.ts`, `RecipeDataSection`, `RecipeCategoryField`)
16. Categorias do grupo do tipo; trocar o tipo limpa a incompatível e mostra o aviso; categoria atual inativa/desvinculada continua opção.
17. `?tipo=` da rota abre no tipo; `CATEGORY_NOT_IN_RECIPE_GROUP` no campo.
18. "Nova categoria" inline cria no grupo do tipo (`createCategory(name, group)`).

### Categorias de Ficha (`RecipeCategoriesView.test.ts`, `useRecipeCategoryGroupActions.test.ts`, `RecipeLinkCategoryDialog.test.ts`)
19. Abas com "N de 15"; 15 de 15 desabilita os dois botões e mostra o aviso.
20. Lista com `group` da aba; "Também em …" quando está nos dois.
21. Nova categoria já no grupo da aba; nome repetido e limite como erros.
22. Vincular existente: só ativas sem o grupo; busca; os dois `409` no diálogo.
23. Tirar do grupo: confirmação, sucesso com aviso, `409 CATEGORY_IN_USE_IN_RECIPE_GROUP` com explicação.
24. Vazio por aba; "Usar categorias sugeridas" só sem nenhuma categoria.
25. Renomear e inativar avisam quando a categoria está nos dois grupos.

### Importação (`ImportRecipesView.test.ts`)
26. A prévia sem `category_action`/`can_manage_category` lê; sem "Reativar categoria"; link "Abrir Categorias de Ficha" só para o admin; textos da API.

### Serviço (`service.test.ts`)
27. `group` e `recipe_type` nos parâmetros; `createCategory` com `group`; `linkCategoryGroup` e `unlinkCategoryGroup` nas URLs certas.
