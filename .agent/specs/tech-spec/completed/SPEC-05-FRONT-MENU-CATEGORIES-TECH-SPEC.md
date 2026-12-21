# Tech-spec 05 — Menu "Fichas Técnicas" e tela de Categorias de Ficha

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-23) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Tech-spec 01 e 02 (rotas de categoria com `recipe_count`) |
| Bloqueia     | Tech-spec 06 |
| Referência   | [Acordo](../../../docs/tech-spec/ACORDO.md) decisões 1, 25, 30 (revisada, §7 D1) e 31; padrão da [Inventory 06](../../inventory/completed/SPEC-06-FRONT-CATEGORIES-INVENTORY.md); Figma `Visão Geral Fichas Técnicas` (`398-1472`): item "Ficha Técnica" do menu e botão "Categorias" (`420:3`) |

> **Revisão 1 (2026-10-23), implementação:** (1) Sobretítulo com o ícone `NotebookText` do `lucide` (equivalente ao `398:1552`). (2) Selo da categoria inativa "Inativa", como na Inventory 06. (3) Botão "Voltar para Fichas Técnicas" quando se chega vindo do módulo, como na Inventory 06. (4) A story registra as rotas `fichas-tecnicas-visao-geral` e `fichas-tecnicas-categorias` (sem elas, "No match"); axe nas três variações sem violações. (5) Os testes do NAV-01 no `router.test.ts` passam a contar sete módulos. (6) A pendência de unificar as telas de categoria entra no `SUMMARY.md` do módulo. Fora da lista: `router.test.ts`, `components/components.test.ts`, `components/RecipeCategoryFormDialog.test.ts`, `composables/useRecipeCategoryActions.test.ts`, `route.test.ts`, `views/RecipeCategoriesView.test.ts`.

---

## 1. Objetivo

1. Criar a feature `features/recipes/` e o item **"Fichas Técnicas"** no menu lateral, entre Estoque e Movimentações, para todos os papéis.
2. Entregar a tela **Categorias de Ficha** em `/fichas-tecnicas/categorias`, só para o admin, no desenho e comportamento da tela Categorias de Insumo (Inventory 06): lista com busca e status, nova, renomear, inativar, reativar, excluir e categorias sugeridas.

## 2. Escopo

**Dentro:** rota-mãe com o menu, rota filha da Visão Geral com tela provisória até a Tech-spec 06, rota e tela de categorias, `service.ts`, schemas, composables e componentes das categorias.

**Fora:** painel (Tech-spec 06), cadastro de ficha (Tech-specs 07 e 08), "+ Nova categoria" no select do cadastro (Tech-spec 07, que reaproveita o diálogo desta spec).

## 3. Layout (sem frame próprio; desenho da Inventory 06 §3)

Breadcrumb "Início › Fichas Técnicas › Categorias"; sobretítulo, título e subtítulo; botão "Nova Categoria" no topo; barra com busca, filtro de status e "Exibindo N categorias"; tabela com colunas CATEGORIA (com selo de inativa), FICHAS, CRIADA EM e menu de ações.

| Texto | Valor |
|-------|-------|
| Sobretítulo | "MÓDULO CULINÁRIO", com o ícone do sobretítulo do painel (Figma `398:1552`) |
| Título (`h1`) | "Categorias de Ficha" |
| Subtítulo | "Organize as fichas técnicas do cardápio. Categorias com fichas vinculadas podem ser inativadas, mas não excluídas." |
| Botão | "Nova Categoria" |
| Busca | "Buscar categoria..." |
| Coluna de contagem | "FICHAS" |
| Estado vazio | "Nenhuma categoria cadastrada." com o botão "Usar categorias sugeridas" |
| Diálogo | "Nova categoria" / "Renomear categoria", campo "Nome da categoria", botões "Salvar" e "Cancelar" |
| Exclusão com fichas | "Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a." com o botão "Inativar" |

Os demais textos (confirmações de inativar e excluir, avisos de sucesso) seguem a Inventory 06 trocando "insumo(s)" por "ficha(s)".

## 4. Estrutura de arquivos

Em `frontend/src/features/recipes/` (todos criar): `route.ts` (§5); `service.ts` (categorias, §8.1; fichas nas Tech-specs 06 a 08); `types.ts`, `constants.ts`, `utils.ts`; `schemas/common.schema.ts` (decimal, unidade, tipo da ficha, saúde), `schemas/category.schema.ts` (categoria, opção, sugeridas, formulário), `schemas/category-filters.schema.ts` (filtros na URL); `composables/` `useRecipeCategoryFilters.ts`, `useRecipeCategories.ts`, `useRecipeCategoryOptions.ts`, `useSaveRecipeCategory.ts`, `useSuggestedRecipeCategories.ts`, `useRecipeCategoryActions.ts`; `components/` `RecipeCategoryFormDialog.vue`, `RecipeCategoryFilters.vue`, `RecipeCategoriesTable.vue`, `RecipeCategoryActionsMenu.vue`; `views/RecipesView.vue` (provisória, `ModuleUnderConstruction`, até a Tech-spec 06) e `views/RecipeCategoriesView.vue`. `frontend/src/router.ts` (alterar): espalha as rotas do `recipes` na rota-mãe.

- Testes ao lado dos arquivos e story `RecipeCategoriesView.stories.ts`, como na Inventory 06.
- **Duplicação aceita:** componentes e composables são cópias adaptadas dos de categoria do `inventory` (regra de frontend §3: feature não importa feature; promover para `shared/` exigiria mexer no estoque, D2). Registrado em `docs/tech-spec/SUMMARY.md` "Pendências": unificar quando houver a terceira tela de categorias.
- `RecipeCategoryFormDialog` é autônomo (salva e emite `saved`/`gone`), como o `CategoryFormDialog`, para a Tech-spec 07 abrir pelo select.

## 5. Rota e navegação — `features/recipes/route.ts`

- Nomes: `RECIPES_ROUTE_NAME = 'fichas-tecnicas'`, `RECIPES_OVERVIEW_ROUTE_NAME = 'fichas-tecnicas-visao-geral'`, `RECIPE_CATEGORIES_ROUTE_NAME = 'fichas-tecnicas-categorias'`.
- Rota-mãe `path: 'fichas-tecnicas'`, `redirect` para a Visão Geral, `meta: { title: 'Fichas Técnicas', nav: { icon: FileText, order: 25 } }` (entre Estoque 20 e Movimentações 30, como no Figma, decisão 30). Filhas: `''` (Visão Geral, `views/RecipesView.vue`) e `'categorias'` (`views/RecipeCategoriesView.vue`, `meta: { title: 'Categorias', roles: ['admin'] }`, decisão 31); views com `import()` dinâmico.
- Ícone `FileText` (`@lucide/vue`): equivalente ao `majesticons:paper-fold-text-line` do Figma (skill `design` §2.4). Sem `roles` na mãe: todos os papéis veem o item e abrem o painel.

## 6. Contrato consumido

Rotas da Tech-spec 01 (com `recipe_count` da Tech-spec 02), prefixo `/recipes/categories`. Erros tratados: `409 CATEGORY_ALREADY_EXISTS` (no campo), `409 CATEGORY_LIMIT_REACHED`, `409 CATEGORY_IN_USE` (diálogo de exclusão), `404 CATEGORY_NOT_FOUND` (lista atualizada), `403 FORBIDDEN_ROLE`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | **Item do menu "Fichas Técnicas"**, igual ao breadcrumb, em vez do "Ficha Técnica" do Figma: o app usa um só `meta.title` para menu, breadcrumb e aba (`useNavigation`); dois textos exigiriam campo novo no `meta.nav` do `shared/layout`. Revisa a decisão 30 do acordo |
| D2 | Copiar os componentes de categoria do `inventory` em vez de levá-los para `shared/` (mexeria no estoque e poria texto de domínio no `shared`) |
| D3 | Chaves de consulta começam com `'recipes'`: invalidar `['recipes']` depois de qualquer escrita recarrega painel, ficha e categorias |

## 8. Dados

- **`service.ts` (`recipesService`):** `listCategories(filters)` (`GET /recipes/categories`), `listCategoryOptions()` (`GET .../options`), `createCategory(name)` (`POST`), `createSuggestedCategories()` (`POST .../suggested`), `renameCategory(id, name)` (`PATCH`), `setCategoryStatus(id, isActive)` (`PATCH .../status`), `deleteCategory(id)` (`DELETE`). Respostas validadas com zod (`successEnvelope`/`paginatedEnvelope`), como no `inventory`.
- **Consultas e filtros:** `recipeKeys = { all: ['recipes'], categories: (f) => ['recipes', 'categories', f], categoryOptions: ['recipes', 'category-options'] }`. Filtros na URL `busca`, `status`, `pagina`, como o `useCategoryFilters` (espera de 300 ms, `replace`, página 1 ao filtrar).

## 9. Componentes

Os quatro componentes e a view seguem a Inventory 06 §9, com os textos da §3. O botão "Categorias" do painel, que leva a esta tela, é da Tech-spec 06.

## 10. Ações

`useRecipeCategoryActions`: inativar (com confirmação), reativar, excluir (com confirmação; `CATEGORY_IN_USE` troca o diálogo pela explicação com "Inativar"). Depois de cada ação, invalida `['recipes']`.

## 11. Ajustes em outras specs

- **Acordo**, decisão 30: texto do item do menu "Fichas Técnicas" (D1), marcado **(revisado)**.
- **NAV-01** `SUMMARY.md` do `nav`: nenhum ajuste.

## 12. Critérios de aceite

- [x] Menu com "Fichas Técnicas" entre Estoque e Movimentações para os três papéis; item ativo nas páginas filhas.
- [x] `/fichas-tecnicas/categorias` só para o admin; os outros veem o "acesso negado" do guarda.
- [x] A tela cumpre os fluxos da Inventory 06 com os textos da §3.
- [x] Casos da §13, `vue-tsc`, `lint` e a suíte do frontend verdes; story sem violações do axe.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `route.test.ts` | Rotas do `recipes` | Mãe `fichas-tecnicas` com `nav.order` 25 e título "Fichas Técnicas"; filha `categorias` com `roles: ['admin']` |
| 02 | `router.test.ts` | `/fichas-tecnicas` | Abre a Visão Geral (provisória nesta spec) |
| 03 | `MainLayout` (story ou teste da navegação) | Menu do estoquista | "Fichas Técnicas" entre "Estoque" e "Movimentações" |
| 04 | `schemas/category-schemas.test.ts` | Categoria com `recipe_count` | Aceita; sem o campo, recusa |
| 05 | idem | Filtros da URL (`busca`, `status`, `pagina` inválidos) | Caem no padrão |
| 06 | `components.test.ts` | Tabela com uma inativa | Selo "INATIVA", linha atenuada, contagem na coluna "FICHAS" |
| 07 | idem | Menu da linha de ativa e de inativa | "Renomear", "Inativar", "Excluir"; "Renomear", "Reativar", "Excluir" |
| 08 | `RecipeCategoryFormDialog.test.ts` | Nome repetido (`409`) | Erro no campo, diálogo aberto |
| 09 | `useRecipeCategoryActions.test.ts` | Excluir com `CATEGORY_IN_USE` | Explicação com "Inativar" |
| 10 | `RecipeCategoriesView.test.ts` | Lista vazia | "Nenhuma categoria cadastrada." e "Usar categorias sugeridas" |
| 11 | idem | "Usar categorias sugeridas" | Chama a rota e mostra as seis |
| 12 | idem | Busca "massa" | URL com `busca=massa` depois da espera |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

> **Revisão (2026-12-12) — [Tech-spec 21](./SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md):** a tela de Categorias de Ficha passa a ter as abas Pratos e Produção (`?grupo=pratos|producao`), "N de 15" por grupo, "Vincular existente", "Tirar do grupo" e "Também em …" para a categoria nos dois grupos. "Nova Categoria" cria já no grupo da aba. "Usar categorias sugeridas" só aparece à empresa sem categoria em nenhum grupo. Renomear e inativar valem para os dois grupos e o diálogo avisa quando a categoria está nos dois.
