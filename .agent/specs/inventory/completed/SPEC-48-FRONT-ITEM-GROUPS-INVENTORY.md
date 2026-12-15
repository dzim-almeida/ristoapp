# Inventory 48 — Telas de grupos de insumos (frontend)

> **Revisão 2 (2026-12-14) — opção "conta no CMV" ([Inventory 51](./SPEC-51-FRONT-GROUP-CMV-FLAG-INVENTORY.md)):** a lista ganha a coluna e o filtro "CMV" e o detalhe, o selo e o botão "Tirar do CMV" / "Incluir no CMV"; o botão "Limpar busca" do estado vazio virou "Limpar filtros".

> **Revisão 1 (2026-12-13):** (a) "Voltar para Estoque" (D6, §347) vai sempre à Visão Geral, mesmo quando a tela foi aberta pelo detalhe de um grupo. (b) O menu de ações do grupo ganha "Visualizar" (abre o detalhe, como o clique no nome). (c) D14 e o caso 40: "Ver insumos" (antes "Ver insumos do grupo") leva à Visão Geral sem `?grupo=`, porque a Visão Geral não tem mais filtro de grupos (Inventory 49, Revisão 2). O `?categoria=` das explicações de categoria segue.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12). Aprovada pelo usuário em 2026-12-12, com as recomendações das três perguntas: vincular categoria inativa (Revisão 1 da Inventory 46), breadcrumb estático e botão "Grupos" para os três papéis |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 46](./SPEC-46-ITEM-GROUPS-INVENTORY.md) (rotas de grupos e vínculos), Inventory 05 (feature, rota-mãe), Inventory 06 (diálogo e ações de categoria que esta spec reaproveita e substitui), UI-01 a UI-15, Spec 12 (guarda por papel) |
| Bloqueia     | [Inventory 49](../../../docs/inventory/ACORDO-GRUPOS.md#5-mapeamento-das-specs) (Visão Geral, cadastro e importação com grupo) |
| Referência   | [acordo dos grupos](../../../docs/inventory/ACORDO-GRUPOS.md) decisões 7, 10, 11, 15, 16, 17, 24 e §3; [ADR-003](../../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md); Figma, página "Grupos de insumos • Design (12-12-2026)" (arquivo `uQ1EIUdvEy6pG1Uu570cXb`), frames do §3 |


> **Revisão 1 (2026-12-12) — implementação:** três ajustes ao texto da spec, todos dentro de "Arquivos afetados":
> 1. **Rotas aninhadas (§5):** o breadcrumb lê `meta.title` de `route.matched`; as duas rotas irmãs do trecho do §5 dariam "Início › Estoque › Grupo", sem o nível "Grupos". As rotas são um **pai sem nome** `grupos` (`meta.title: 'Grupos'`) com os filhos `''` (`GroupsView`) e `:groupId` (`GroupDetailView`, `props: true`), o mesmo padrão dos `lotes` da produção. Os nomes `estoque-grupos` e `estoque-grupo` ficam nos filhos.
> 2. **`LinkCategoryDialog` (§9):** o `BaseCombobox` fora do modo `search-only` só mostra a dica sem termo e nunca lista as opções; a spec pede a lista aberta sem digitar. O diálogo usa `search-only` e guarda a opção escolhida em estado local, copiando o rótulo para o campo de busca. `shared/` não foi alterado.
> 3. **`useNotice.ts`:** composable extra (fora da lista do §4) para o aviso flutuante, dividido entre `useGroupActions` e `useGroupCategoryActions`.
>
> Verificação visual (2026-12-12): lista e detalhe comparados com os frames `2028:1190` e `2031:1190`, e o diálogo com `2032:1190`. Ajuste feito: a coluna do título é flexível, com a descrição limitada a 560 px, para os botões ficarem na linha do título (como no frame). Diferença aceita: a coluna "Ações" tem o rótulo só para leitores de tela (padrão das demais tabelas do projeto). Conferido no Chromium com a API simulada (`page.route`), em 1280, 768 e 390 px, para admin, estoquista e cozinheiro, sem erro de console nem rolagem horizontal. **Não verificado:** a pilha real (backend): o ambiente da nuvem não tem o Python 3.14 que o backend exige.

---

## 1. Objetivo

Trocar a tela **Categorias** (`/estoque/categorias`) pelas telas de **grupos** (decisão 16):

1. **Lista de Grupos** em `/estoque/grupos`: busca, contagem de categorias e de insumos, criar, renomear e excluir grupo (admin); leitura para estoquista e cozinheiro (decisão 15).
2. **Detalhe do Grupo** em `/estoque/grupos/:groupId`: as categorias vinculadas, onde o admin **adiciona** (cria e vincula, ou vincula uma existente), **renomeia**, **inativa**, **reativa** e **desvincula** categorias, respeitando o limite de 15 e o grupo de sistema **Produção** (somente leitura, decisão 10).
3. O botão **"Categorias"** da Visão Geral vira **"Grupos"** (decisão 16), e a rota `/estoque/categorias` sai.
4. Sem "Usar categorias sugeridas" nestas telas (decisão 17).

## 2. Escopo

**Dentro do escopo**
- Rotas `grupos` e `grupos/:groupId`, view da lista, view do detalhe, diálogos, ações e filtros (§5 a §11).
- Remoção da tela, da tabela, do menu e dos composables de categoria que só ela usava (§4).
- Botão "Grupos" na Visão Geral e o ajuste do link "Reativar categoria" da importação, que apontava para a tela que sai (§11.6 e §11.7).
- `GET /groups/options` como fonte do contador "N de 10 grupos" (D3) e para a Inventory 49.

**Fora do escopo**
- Filtro de grupos, coluna "Grupo", cards recalculados, cadastro, edição e importação do insumo com grupo e categoria opcional: **Inventory 49**. O `CategoryField` e o `useSuggestedCategories` do cadastro **não mudam aqui** (a 49 decide o destino deles).
- Qualquer mudança no backend. As rotas são as da Inventory 46.
- Nome do grupo no breadcrumb (D5) e qualquer componente de `shared/`.
- Ordenação por coluna e exclusão de categoria: a exclusão de categoria deixa a interface (o desenho não a tem; a rota `DELETE /categories/{id}` continua no backend, sem tela).
- Fichas técnicas (abas e categorias por grupo): Tech-spec 21.

---

## 3. Inventário do Figma

Página "Grupos de insumos • Design (12-12-2026)", arquivo `uQ1EIUdvEy6pG1Uu570cXb`. Os links com `node-id` entram em [`figma/LINKS.md`](../../../docs/inventory/figma/LINKS.md) junto com esta spec.

| Frame | `node-id` | Tela e estado |
|-------|-----------|---------------|
| Lista de Grupos • Padrão (Admin) | `2028:1190` | Lista com 6 de 10 grupos, "Produção" marcado como sistema |
| Lista de Grupos • Busca | `2028:1685` | Busca "carnes": uma linha, rodapé "Exibindo 1 a 1 de 1 grupo" |
| Lista de Grupos • Busca sem resultado | `2028:1874` | "Nenhum grupo encontrado", "Ajuste a busca.", "Limpar busca" |
| Lista de Grupos • Vazia (empresa nova) | `2028:2051` | "0 de 10 grupos", "Nenhum grupo cadastrado" |
| Lista de Grupos • Limite 10 de 10 | `2028:2403` | Chip amarelo, "Novo Grupo" desabilitado, aviso "Limite de grupos atingido" |
| Lista de Grupos • Somente leitura | `2028:2754` | Sem contador, sem "Novo Grupo", sem coluna "Ações" |
| Diálogo • Novo Grupo (em contexto) | `2029:1190` | O diálogo sobre a lista |
| Diálogos de Grupo • Criar e renomear (estados) | `2029:1659` | A nome obrigatório, B nome duplicado, C limite atingido, D renomear |
| Diálogos de Grupo • Excluir (estados) | `2029:1704` | E sem insumos (confirma), F com insumos (`409`) |
| Detalhe do Grupo • Padrão (Admin) | `2031:1190` | "6 de 15 categorias", "Renomear Grupo", "Adicionar Categoria", categoria inativa |
| Detalhe do Grupo • Sem categorias | `2031:1450` | "0 de 15 categorias", "Nenhuma categoria neste grupo" |
| Detalhe do Grupo • Limite 15 de 15 | `2031:1632` | Chip amarelo, "Adicionar Categoria" desabilitado, aviso |
| Detalhe do Grupo • Produção (sistema) | `2031:2024` | Selo "Sistema", aviso informativo, sem botões nem menus |
| Detalhe do Grupo • Somente leitura | `2031:2236` | Sem contador, sem botões e sem coluna "Ações" |
| Diálogo • Adicionar Categoria (em contexto) | `2032:1190` | O diálogo sobre o detalhe |
| Diálogos de Categoria • Estados | `2032:1697` | A criar nova, B vincular existente, C nome duplicado, D renomear, E desvincular, F desvincular bloqueado (`409`), G inativar, H menu da linha |
| Visão Geral de Estoque • Todos os grupos (base) | `2034:1190` | Só o botão "Grupos" (`Layers`, secundário) interessa aqui; o resto é da Inventory 49 |

Os frames `Modelo • Sidebar` (`2023:1191`, `2023:1281`) e `Modelo • TopHeader` (`2023:1371`) são moldes do desenho; o layout existente (`MainLayout`) já os cobre.

**Sobras e diferenças do desenho** (a spec e a UI-01 vencem, `AGENT.md` §3; decisões em §10):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Último item do breadcrumb | Nome do grupo ("Carnes e Aves") | `Grupo`, texto fixo do `meta.title`: o contrato de navegação só lê título estático (D5). O nome vai no `h1` |
| "Voltar para Estoque" | Sempre presente | Só quando o usuário veio do Estoque, como na Inventory 06 revisão 2 (D6). Em "Voltar para Grupos" o destino existe sempre: ele vai à lista (D6) |
| Menu de ações do grupo | Não desenhado (só o da categoria, `H`) | "Renomear" e "Excluir" (D7) |
| Textos de erro da API | `GROUP_NAME_ALREADY_EXISTS`: "Já existe um grupo com esse nome."; `GROUP_LIMIT_REACHED`: "O limite de 10 grupos foi atingido. Exclua um grupo sem insumos para criar outro." | A tela mostra a mensagem da API (Inventory 46 §4.9), que cobre também o nome reservado "Produção". Diferença só de redação (D4) |
| Tabela de categorias do grupo | Sem paginação | Sem paginação: o detalhe traz todas as categorias (≤ 15, Inventory 46 §4.3); busca e status filtram na tela (D8) |
| Estado vazio para estoquista e cozinheiro | Não desenhado | Textos propostos nos §8.3 e §9.3 |
| "Vincular existente" com categoria inativa | Não desenhado | Lista com selo "Inativa" (D10) |

---

## 4. Estrutura de arquivos

```
frontend/src/features/inventory/
├── route.ts                                  # ALTERAR — 'grupos' e 'grupos/:groupId' no lugar de 'categorias' (§5)
├── service.ts                                # ALTERAR — funções de grupo; sai deleteCategory/listCategories (§7.1)
├── types.ts                                  # ALTERAR — tipos de grupo; sai CategoryFilters/CategoryAction (§6.4)
├── constants.ts                              # ALTERAR — limites, chaves, textos (§7.3)
├── utils.ts                                  # ALTERAR — groupsNoun, catálogo dos avisos (§9.5)
├── schemas/
│   ├── group.schema.ts                       # CRIAR — respostas e formulário (§6.1, §6.2)
│   ├── group-filters.schema.ts               # CRIAR — busca e página na URL (§6.3)
│   └── category-filters.schema.ts            # REMOVER
├── composables/
│   ├── useGroups.ts                          # CRIAR — página da lista
│   ├── useGroupFilters.ts                    # CRIAR — busca e página na URL
│   ├── useGroupOptions.ts                    # CRIAR — contagem e limite (D3)
│   ├── useGroup.ts                           # CRIAR — detalhe do grupo
│   ├── useSaveGroup.ts                       # CRIAR — criar e renomear
│   ├── useGroupActions.ts                    # CRIAR — excluir grupo (§11.1)
│   ├── useLinkGroupCategory.ts               # CRIAR — criar e vincular, ou vincular
│   ├── useLinkableCategories.ts              # CRIAR — categorias para "Vincular existente"
│   ├── useGroupCategoryActions.ts            # CRIAR — inativar, reativar e desvincular (§11.2)
│   ├── useCategories.ts                      # REMOVER
│   ├── useCategoryFilters.ts                 # REMOVER
│   └── useCategoryActions.ts                 # REMOVER (e o teste dele)
├── components/
│   ├── GroupsTable.vue                       # CRIAR (§8.2)
│   ├── GroupActionsMenu.vue                  # CRIAR
│   ├── GroupFilters.vue                      # CRIAR — só a busca
│   ├── GroupFormDialog.vue                   # CRIAR (§8.4)
│   ├── GroupCategoriesTable.vue              # CRIAR (§9.2)
│   ├── GroupCategoryActionsMenu.vue          # CRIAR
│   ├── LinkCategoryDialog.vue                # CRIAR (§9.4)
│   ├── CategoryFilters.vue                   # ALTERAR — tipo do status vem de `CategoryStatusFilter`
│   ├── CategoryFormDialog.vue                # ALTERAR — a prop `category` aceita `{ id, name }` (§9.6)
│   ├── CategoriesTable.vue                   # REMOVER
│   └── CategoryActionsMenu.vue               # REMOVER
└── views/
    ├── GroupsView.vue                        # CRIAR (§8.1)
    ├── GroupDetailView.vue                   # CRIAR (§9.1)
    ├── InventoryView.vue                     # ALTERAR — botão "Grupos" (§11.6)
    ├── ImportItemsView.vue                   # ALTERAR — o link "Reativar categoria" aponta para Grupos (§11.7)
    └── CategoriesView.vue                    # REMOVER
```

Fora de `features/inventory/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/README.md` | alterar | Linhas de `views/`, `components/`, `composables/` e `route.ts` (`AGENT.md` §5) |
| `.agent/docs/inventory/figma/LINKS.md` | alterar | Frames da §3 |
| `.agent/specs/inventory/README.md` | alterar | Linha da Inventory 48 e a tabela de rotas do frontend (`/estoque/categorias` → grupos) |

**Testes e stories** (ao lado do código): `schemas/group-schemas.test.ts`, `components/groups.test.ts`, `components/GroupFormDialog.test.ts`, `components/LinkCategoryDialog.test.ts`, `composables/useGroupActions.test.ts`, `composables/useGroupCategoryActions.test.ts`, `views/GroupsView.test.ts`, `views/GroupDetailView.test.ts`, `views/GroupsView.stories.ts`, `views/GroupDetailView.stories.ts`.

**Testes existentes que mudam** (conferido por `grep` em `src/`):

| Arquivo | O que fazer |
|---------|-------------|
| `views/CategoriesView.test.ts`, `views/CategoriesView.stories.ts`, `composables/useCategoryActions.test.ts` | Removidos com o código que testam. Os casos que ainda valem renascem nos testes novos (§12) |
| `components/categories.test.ts` | Os casos da `CategoriesTable` saem; os do `CategoryFilters` ficam (o `CategoryFormDialog` tem teste próprio, `CategoryFormDialog.test.ts`, que só ganha o caso 73) |
| `schemas/category-schemas.test.ts` | Sai o caso dos filtros da URL de categoria; ficam `categorySchema`, `suggestedCategoriesSchema` e `categoryFormSchema` |
| `route.test.ts` | Os casos de `/estoque/categorias` viram os de `/estoque/grupos` (casos 06 a 08) |
| `views/InventoryView.test.ts`, `views/InventoryView.stories.ts` | O botão "Categorias" vira "Grupos" para os três papéis (caso 71); a rota de exemplo `/estoque/categorias` vira `/estoque/grupos` |
| `views/ImportItemsView.test.ts` | O link "Reativar categoria" aponta para `/estoque/grupos` (caso 72); a rota de exemplo muda igual |
| `features/auth/route.test.ts` | Não muda: usa rotas de exemplo (`items-categories`), não as reais |

**Remoções** (`AGENT.md` §6.2, "apagar arquivos que o agente não criou"): a aprovação desta spec vale como a confirmação das remoções listadas acima. Nenhuma outra remoção.

---

## 5. Rota e navegação — `route.ts`

```ts
export const GROUPS_ROUTE_NAME = 'estoque-grupos'
export const GROUP_DETAIL_ROUTE_NAME = 'estoque-grupo'
// CATEGORIES_ROUTE_NAME ('estoque-categorias') is removed

// children of 'estoque' (Inventory 05 §5), before insumos/novo
{
  path: 'grupos',
  name: GROUPS_ROUTE_NAME,
  component: () => import('./views/GroupsView.vue'),
  // Everyone who sees Estoque reads the groups; only the admin writes (decision 15)
  meta: { title: 'Grupos', roles: ['admin', 'stockist', 'cook'] },
},
{
  path: 'grupos/:groupId',
  name: GROUP_DETAIL_ROUTE_NAME,
  component: () => import('./views/GroupDetailView.vue'),
  props: true,
  // Static title: the navigation contract reads no dynamic title (D5)
  meta: { title: 'Grupo', roles: ['admin', 'stockist', 'cook'] },
},
```

- O comentário do `route.ts` que cita `/estoque/categorias` passa a citar `/estoque/grupos`.
- **Breadcrumb:** lista "Início › Estoque › Grupos"; detalhe "Início › Estoque › Grupos › Grupo". A sidebar continua em "Estoque". Abas: "Grupos · RistoApp" e "Grupo · RistoApp".
- `/estoque/categorias` deixa de existir: cai na página "não encontrada" do layout. Não há redirecionamento (D9: ninguém guarda esse endereço fora do app; o botão e o link da importação mudam aqui).
- **Cozinheiro:** abre as duas telas (decisão 15, "estoquista e cozinheiro leem"). A rota-mãe `estoque` já permite os três papéis (Inventory 41); as filhas repetem a lista, como `insumos/:itemId` (sem `roles`, herda) e `categorias` (que restringia ao admin) mostram.

---

## 6. Contrato consumido e schemas

Prefixo `/api/v1/inventory`. Todas as respostas seguem o envelope de `@/rules/api-contract.md`. Contrato completo: [Inventory 46 §4](./SPEC-46-ITEM-GROUPS-INVENTORY.md).

| Rota | Uso nesta spec | Papéis |
|------|----------------|--------|
| `GET /groups` (`page`, `page_size`, `search`) | Lista de Grupos | todos |
| `GET /groups/options` | Contador "N de 10 grupos", limite (D3) | todos |
| `GET /groups/{group_id}` | Detalhe, com as categorias | todos |
| `POST /groups` · `PATCH /groups/{id}` · `DELETE /groups/{id}` | Criar, renomear, excluir | admin |
| `POST /groups/{id}/categories` (`{name}` ou `{category_id}`) | Criar e vincular, ou vincular | admin |
| `DELETE /groups/{id}/categories/{category_id}` | Desvincular | admin |
| `GET /categories` (`page_size=100`, `search`) | Categorias para "Vincular existente" | todos |
| `POST /categories` · `PATCH /categories/{id}` · `PATCH /categories/{id}/status` | Já existem; aqui só o renomear e o status (a criação é pelo vínculo) | admin |

### 6.1. Respostas — `schemas/group.schema.ts`

```ts
import { z } from 'zod'

export const GROUP_NAME_MAX = 80
export const GROUP_LIMIT = 10 // mirror of the API: companies are capped at 10 groups, the system one included
export const GROUP_CATEGORY_LIMIT = 15 // mirror of the API: categories per group

export const groupSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_system: z.boolean(),
  category_count: z.number().int().nonnegative(),
  item_count: z.number().int().nonnegative(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const groupOptionSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_system: z.boolean() })

export const groupCategorySchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  item_count: z.number().int().nonnegative(), // items of THIS group with the category
})

export const groupDetailSchema = groupSchema.extend({ categories: z.array(groupCategorySchema) })
```

### 6.2. Formulário — `schemas/group.schema.ts`

```ts
// Only trim here: the API also collapses inner spaces, and its name is the one shown
export const groupFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Informe o nome do grupo.')
    .max(GROUP_NAME_MAX, 'O nome pode ter no máximo 80 caracteres.'),
})
```

O formulário de "Criar nova" categoria usa o `categoryFormSchema` que já existe ("Informe o nome da categoria.").

### 6.3. Filtros na URL — `schemas/group-filters.schema.ts`

Mesmo padrão do `category-filters.schema.ts` que sai, sem `status`: `busca` (até 80 caracteres, `.catch` apara) e `pagina` (inteiro ≥ 1). `readGroupQuery` (repetido: vale o primeiro) e `toGroupQuery` (sem os vazios). Filtros do detalhe do grupo **não** vão para a URL (D8).

### 6.4. Tipos — `types.ts`

```ts
export type Group = z.infer<typeof groupSchema>
export type GroupOption = z.infer<typeof groupOptionSchema>
export type GroupCategory = z.infer<typeof groupCategorySchema>
export type GroupDetail = z.infer<typeof groupDetailSchema>
export type GroupFormValues = z.input<typeof groupFormSchema>

export interface GroupFilters { search: string; page: number } // '' = no search
export type CategoryStatusFilter = 'active' | 'inactive' | null // null = every category

/** Actions of a row of the group table (§8.3). */
export type GroupAction = { kind: 'rename' } | { kind: 'delete' }
/** Actions of a row of the category table of a group (§9.3). */
export type GroupCategoryAction =
  | { kind: 'rename' }
  | { kind: 'deactivate' }
  | { kind: 'reactivate' }
  | { kind: 'unlink' }
```

Saem `CategoryFilters` e `CategoryAction` (só a tela que sai os usava). `Category`, `SuggestedCategories` e `CategoryFormValues` ficam (o cadastro de insumo os usa).

---

## 7. Dados

### 7.1. Serviço — `service.ts`

```ts
listGroups(filters: GroupFilters): Promise<Paginated<Group>>      // GET /groups
listGroupOptions(): Promise<GroupOption[]>                        // GET /groups/options
getGroup(groupId: string): Promise<GroupDetail>                   // GET /groups/{id}
createGroup(name: string): Promise<Group>                         // POST /groups
renameGroup(groupId: string, name: string): Promise<Group>        // PATCH /groups/{id}
deleteGroup(groupId: string): Promise<void>                       // DELETE /groups/{id}
createAndLinkCategory(groupId: string, name: string): Promise<GroupDetail>      // POST /groups/{id}/categories { name }
linkCategory(groupId: string, categoryId: string): Promise<GroupDetail>         // POST /groups/{id}/categories { category_id }
unlinkCategory(groupId: string, categoryId: string): Promise<void>              // DELETE /groups/{id}/categories/{category_id}
listLinkableCategories(search: string): Promise<Paginated<Category>>            // GET /categories?page_size=100&search=
```

Todas passam o corpo por `schema.parse` (zod) como as de categoria. `encodeURIComponent` nos ids do caminho. Saem `listCategories`, `deleteCategory` e `toCategoryParams` (sem uso). Ficam `listCategoryOptions`, `createCategory`, `createSuggestedCategories`, `renameCategory` e `setCategoryStatus`.

### 7.2. Consultas e invalidação

| Composable | Chave | Observação |
|------------|-------|------------|
| `useGroups(filters)` | `inventoryKeys.groups(filters)` | `keepPreviousData`, como `useCategories` |
| `useGroupOptions()` | `inventoryKeys.groupOptions` | `staleTime` de `CATEGORY_OPTIONS_STALE_MS`; sem `enabled` (os três papéis leem) |
| `useGroup(groupId)` | `inventoryKeys.group(groupId)` | `groupId` é `Ref<string>`; `retry: false` em `404` |
| `useLinkableCategories(search)` | `inventoryKeys.linkableCategories(search)` | Só enquanto o diálogo está aberto na aba "Vincular existente"; `search` vem com pausa de `SEARCH_DEBOUNCE_MS` |

Toda escrita (grupo, vínculo, renomear, status de categoria) invalida `inventoryKeys.all`, como as de categoria hoje: lista, detalhe, opções de grupo e de categoria, "Categorias ativas" da Visão Geral e os nomes da lista de insumos recarregam juntos.

### 7.3. Constantes e utilitários

- `constants.ts`: `GROUPS_PAGE_SIZE = 20`, `LINKABLE_CATEGORIES_PAGE_SIZE = 100`, `inventoryKeys.groups/groupOptions/group/linkableCategories` (sai `categories(filters)`) e `GROUP_GONE_NOTICE = 'Este grupo não existe mais. A lista foi atualizada.'`. `CATEGORY_GONE_NOTICE` continua. Sai `CATEGORIES_PAGE_SIZE` (só a lista que sai a usava).
- `utils.ts`: `groupsNoun(count)` ("grupo"/"grupos", como `categoriesNoun`).

---

## 8. Lista de Grupos

### 8.1. Página — `views/GroupsView.vue`

Estrutura da `CategoriesView` que sai: cabeçalho, aviso flutuante pós-ação (`BaseAlert` por `NOTICE_MS`, `live`), cartão com busca, tabela e rodapé; `GroupFormDialog`; `BaseConfirmDialog` (excluir); `BaseDialog` de explicação.

```
Início › Estoque › Grupos

[← Voltar para Estoque]                     [6 de 10 grupos] [ + Novo Grupo ]
MÓDULO DE SUPRIMENTOS
Grupos de Insumo
Organize os insumos do restaurante em até 10 grupos. Cada grupo tem as suas categorias.

┌─────────────────────────────────────────────────────────────┐
│ [🔍 Buscar grupo...                                      ✕] │
├─────────────────────────────────────────────────────────────┤
│ GRUPO                       CATEGORIAS  INSUMOS  CRIADO EM  AÇÕES │
│ Bebidas                              3       19  22/05/2026   ⋮   │
│ Produção 🔒 Sistema                  4       12  08/06/2026   🔒  │
│ Insumos produzidos pelas fichas de produção                       │
├─────────────────────────────────────────────────────────────┤
│ Exibindo 1 a 6 de 6 grupos                                        │
└─────────────────────────────────────────────────────────────┘
```

| Elemento | Detalhe |
|----------|---------|
| "Voltar para Estoque" | `BaseButton` secundário com `ArrowLeft`, só quando `history.state.back` aponta para uma página do Estoque que não é a lista de grupos (a lógica da `CategoriesView`, com `GROUPS_ROUTE_NAME`; D6) |
| Sobretítulo, `h1`, subtítulo | "MÓDULO DE SUPRIMENTOS" (`Box`), `h1#groups-page-title` "Grupos de Insumo", subtítulo do quadro acima (o "10" vem de `GROUP_LIMIT`) |
| Contador | `BaseBadge` com "{N} de 10 grupos" (N = `useGroupOptions().length`, a empresa inteira: a busca não o muda, D3). Neutro; `warning` quando N ≥ 10. **Só para o admin** e só com as opções carregadas |
| "+ Novo Grupo" | `BaseButton` primário com `Plus`, **só para o admin**; `disabled` com N ≥ 10 (D3). Abre o `GroupFormDialog` vazio |
| Aviso de limite | Com N ≥ 10 e admin: `BaseAlert` `warning` sob o cabeçalho, título "Limite de grupos atingido" e "Exclua um grupo sem insumos para poder criar outro." |
| Cartão | Busca (`GroupFilters`), `GroupsTable`, `BaseTableFooter` (`noun = groupsNoun`), igual ao da categoria |
| Busca | Na URL (`busca`, `pagina`), com pausa de `SEARCH_DEBOUNCE_MS`; `Enter` e o X aplicam na hora; sem acento nem maiúsculas (é a API que normaliza) |
| Página além do fim | `replace` para a última página, como a `CategoriesView` |
| Depois de excluir | O foco vai ao título da tabela (`h2#groups-title`, `sr-only`) |

### 8.2. Tabela — `GroupsTable.vue`

| Coluna | Conteúdo |
|--------|----------|
| Grupo | Nome em `RouterLink` para o detalhe (`font-semibold`, truncado com `title`). `is_system`: selo "Sistema" (`BaseBadge`, ícone `Lock`) e, abaixo, o texto "Insumos produzidos pelas fichas de produção" em `text-xs text-text-muted` |
| Categorias | `category_count`, `tabular-nums`, alinhado à direita |
| Insumos | `item_count`, idem |
| Criado em | `created_at` em dd/mm/aaaa (`formatDate`), `text-xs text-text-muted`; escondida abaixo de `md` |
| Ações | **Só o admin**: `GroupActionsMenu`; no grupo de sistema, o ícone `Lock` no lugar do menu, com `aria-label="Grupo mantido pelo sistema"`. Estoquista e cozinheiro: a coluna não existe |

**Estados vazios** (`BaseEmptyState` no `#empty`, `as="h3"`):

| Situação | Título | Descrição | Ação |
|----------|--------|-----------|------|
| Erro | "Não foi possível carregar os grupos" | Mensagem da API | "Tentar novamente" |
| Busca sem resultado | "Nenhum grupo encontrado" | "Ajuste a busca." | "Limpar busca" |
| Empresa sem nenhum (admin) | "Nenhum grupo cadastrado" | "Crie o primeiro grupo para organizar os insumos, como Carnes e Aves, Hortifruti ou Bebidas." | "Novo Grupo" (primário) |
| Empresa sem nenhum (estoquista, cozinheiro) | "Nenhum grupo cadastrado" | "Peça ao administrador para cadastrar os grupos." | — (texto proposto, sem frame; D12) |

O "sem nenhum" vale com a lista vazia **sem busca** na primeira página.

### 8.3. Menu da linha — `GroupActionsMenu.vue`

"Ações para {nome}": "Renomear" (`Pencil`), separador, "Excluir" (`Trash2`). O menu só pede; a tela decide (§11.1). Sem "Inativar": o grupo não tem status (decisão 11).

### 8.4. Diálogo — `GroupFormDialog.vue` e `useSaveGroup`

```ts
const { group = null } = defineProps<{
  /** null = new group; otherwise rename this one. */
  group?: Pick<Group, 'id' | 'name'> | null
}>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{
  saved: [group: Group, created: boolean]
  /** The group being renamed no longer exists. */
  gone: []
}>()
```

Autônomo como o `CategoryFormDialog` (D1 da Inventory 06): chama a mutação e só avisa o resultado; a lista e o detalhe usam o mesmo diálogo.

| Elemento | Detalhe |
|----------|---------|
| Título, ícone, botão | Novo: "Novo Grupo" (`Layers`), "Criar Grupo". Renomear: "Renomear Grupo" (`Pencil`), "Salvar". `size="sm"`, "Cancelar" secundário |
| Campo | `BaseField` "Nome do grupo" (obrigatório), `BaseInput` `maxlength=80`, `autocomplete="off"`, placeholder "Ex.: Carnes e Aves"; renomear abre com o nome atual |
| Validação | TanStack Form com `groupFormSchema` em `onChange` e `onSubmit`; erro depois do blur ou do envio (frame A) |
| `409 GROUP_NAME_ALREADY_EXISTS` e `422` com `fields.name` | Erro no campo com a mensagem da API; foco no campo (frame B; cobre o nome reservado "Produção") |
| `409 GROUP_LIMIT_REACHED` | `BaseAlert` de erro no topo do diálogo, com a mensagem da API (frame C) |
| `404 GROUP_NOT_FOUND` (renomear) | Fecha e emite `gone` |
| `409 GROUP_SYSTEM_LOCKED`, `403`, rede, `5xx` | `BaseAlert` de erro no topo |
| Sucesso | Emite `saved(group, created)` e fecha; invalida `inventoryKeys.all` |
| Cada abertura | Recomeça do zero (nome atual ou vazio), sem erros nem `pending` antigos |
| Nome igual ao atual | Envia mesmo assim: a API responde `200` sem auditoria (Inventory 46 §4.5) |
| `id` do formulário | `useId()`, como o `CategoryFormDialog` |

Textos de aviso da página (§9.5): "{nome} foi criado." e "{nome} foi renomeado.". Depois de criar o grupo a tela **fica na lista** (D11).

---

## 9. Detalhe do Grupo

### 9.1. Página — `views/GroupDetailView.vue`

```
Início › Estoque › Grupos › Grupo

[← Voltar para Grupos]          [6 de 15 categorias] [✎ Renomear Grupo] [ + Adicionar Categoria ]
MÓDULO DE SUPRIMENTOS
Carnes e Aves
Categorias vinculadas a este grupo. Ao cadastrar um insumo do grupo, a categoria é opcional e só pode ser uma destas.

┌─────────────────────────────────────────────────────────────┐
│ [🔍 Buscar categoria...            ✕] [Todos os status ▾]   │
├─────────────────────────────────────────────────────────────┤
│ CATEGORIA                           INSUMOS NO GRUPO  AÇÕES │
│ Aves                                              14     ⋮  │
│ Miúdos  Inativa                                    0     ⋮  │
├─────────────────────────────────────────────────────────────┤
│ Exibindo 1 a 6 de 6 categorias                              │
└─────────────────────────────────────────────────────────────┘
```

| Elemento | Detalhe |
|----------|---------|
| "Voltar para Grupos" | Sempre presente (D6). Se `history.state.back` é a lista de grupos, volta a ela com a busca e a página; senão, a `GROUPS_ROUTE_NAME` limpa |
| `h1` | Nome do grupo (`h1#group-page-title`). Grupo de sistema: selo "Sistema" ao lado do nome |
| Contador | `BaseBadge` "{N} de 15 categorias" com `category_count` do detalhe. **Só para o admin**. `warning` com N ≥ 15 |
| "Renomear Grupo" | `BaseButton` secundário com `Pencil`, **só para o admin e fora do grupo de sistema**. Abre o `GroupFormDialog` em modo renomear |
| "Adicionar Categoria" | `BaseButton` primário com `Plus`, mesmo critério do anterior; `disabled` com N ≥ 15. Abre o `LinkCategoryDialog` |
| Aviso de limite | Admin, grupo comum, N ≥ 15: `BaseAlert` `warning`, título "Limite de categorias atingido" e "Desvincule uma categoria sem insumos deste grupo para poder adicionar outra." |
| Aviso do grupo de sistema | Para todos os papéis: `BaseAlert` `info`, título "Categorias gerenciadas pelas fichas" e "As categorias deste grupo vêm das fichas técnicas de produção e são vinculadas automaticamente. Para mudar a categoria de um insumo produzido, edite a ficha técnica." |
| Cartão | `CategoryFilters` (busca e status, já existente), `GroupCategoriesTable`, `BaseTableFooter` com `noun = categoriesNoun` |
| Carregando | Esqueleto da tabela; título e botões só depois de o grupo carregar |
| `404 GROUP_NOT_FOUND` | No lugar do conteúdo: `BaseEmptyState` "Grupo não encontrado", "Este grupo não existe mais ou foi excluído.", ação "Voltar para Grupos" (secundária). Erro de rede ou `5xx`: "Não foi possível carregar o grupo" com "Tentar novamente" |
| Aviso pós-ação | O mesmo aviso flutuante da lista |

### 9.2. Tabela — `GroupCategoriesTable.vue`

| Coluna | Conteúdo |
|--------|----------|
| Categoria | Nome em `font-semibold` (truncado com `title`) e selo "Inativa" (`neutral`); linha atenuada (`rowMuted`) quando inativa |
| Insumos no grupo | `item_count`, `tabular-nums`, à direita |
| Ações | `GroupCategoryActionsMenu`, **só para o admin e fora do grupo de sistema**; senão a coluna não existe |

A ordem é a da API (ativas primeiro, depois por nome). **Filtro local** (D8): a busca ignora acento e maiúsculas (`normalizeName` do `utils.ts`) e o status filtra por `is_active`; o rodapé mostra "Exibindo 1 a N de N categorias" do resultado filtrado, sem paginação (`pageSize = max(N, 1)`).

**Estados vazios:**

| Situação | Título | Descrição | Ação |
|----------|--------|-----------|------|
| Com busca ou status e sem resultado | "Nenhuma categoria encontrada" | "Ajuste a busca ou o filtro." | "Limpar filtros" |
| Grupo comum, sem categorias (admin) | "Nenhuma categoria neste grupo" | "Adicione categorias para classificar os insumos do grupo. No cadastro do insumo, a categoria é opcional." | "Adicionar Categoria" (primário) |
| Grupo comum, sem categorias (estoquista, cozinheiro) | "Nenhuma categoria neste grupo" | "O administrador ainda não adicionou categorias a este grupo." | — (texto proposto, D12) |
| Grupo de sistema, sem categorias | "Nenhuma categoria neste grupo" | "As categorias deste grupo vêm das fichas técnicas de produção." | — (texto proposto, D12) |

### 9.3. Menu da linha — `GroupCategoryActionsMenu.vue`

"Ações para {nome}" (frame `H`): "Renomear" (`Pencil`), "Inativar" (`EyeOff`) ou "Reativar" (`Eye`), separador, "Desvincular" (`Unlink`). O menu só pede; a tela decide (§11.2). "Renomear" e "Inativar/Reativar" valem para a categoria em **todos** os grupos (a confirmação de inativar diz isso).

### 9.4. Diálogo — `LinkCategoryDialog.vue`, `useLinkGroupCategory` e `useLinkableCategories`

```ts
const { groupId, groupName, linkedIds } = defineProps<{
  groupId: string
  groupName: string
  /** Categories already in the group: they do not appear in "Vincular existente". */
  linkedIds: string[]
}>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{
  saved: [name: string, mode: 'created' | 'linked']
  /** The group no longer exists. */
  groupGone: []
}>()
```

Autônomo (D1 da Inventory 06). Título "Adicionar Categoria" (`Tag`), `size="sm"`, `BaseSegmentedControl` "Criar nova" / "Vincular existente" (`block`, `legend="Como adicionar"`).

| Aba | Campos | Botão | Chamada |
|-----|--------|-------|---------|
| Criar nova (frame `A`) | `BaseField` "Nome da categoria" (obrigatório), `BaseInput` `maxlength=80`, placeholder "Ex.: Frios e Embutidos"; `categoryFormSchema` | "Adicionar" | `createAndLinkCategory(groupId, name)` |
| Vincular existente (frame `B`) | `BaseField` "Categoria" (obrigatório) com `BaseCombobox` ("Buscar categoria..."); cada opção mostra o nome e, à direita, "{n} insumo(s)" (`item_count` da categoria, em todos os grupos) e, se inativa, o selo "Inativa" (D10) | "Vincular", `disabled` até escolher | `linkCategory(groupId, categoryId)` |

- A lista de opções vem de `useLinkableCategories(search)` (`GET /categories?page_size=100&search=`), sem as de `linkedIds`. São no máximo 100: quem tem mais digita para refinar (limite da API é 200 categorias por empresa). Vazio: "Nenhuma categoria disponível para vincular." sem busca; "Nenhuma categoria encontrada." com busca.
- Trocar de aba mantém o diálogo aberto e **limpa** erros e o texto da outra aba.
- Cada abertura recomeça do zero (aba "Criar nova", campos vazios, sem erros).

**Erros do diálogo** (códigos da Inventory 46 §4.7):

| Código | Onde aparece |
|--------|--------------|
| `409 CATEGORY_ALREADY_EXISTS` (criar) | Erro no campo, texto fixo da tela: `Já existe uma categoria com esse nome. Use "Vincular existente".` (frame `C`; D4 e D10: a mensagem da API da categoria inativa cita a tela que sai); foco no campo |
| `422` com `fields.name` (criar) | Erro no campo, mensagem da API |
| `409 CATEGORY_ALREADY_IN_GROUP` (vincular) | Erro no campo "Categoria", mensagem da API; a lista de opções é relida |
| `404 CATEGORY_NOT_FOUND` (vincular) | `BaseAlert` no topo: `CATEGORY_GONE_NOTICE`; a lista de opções é relida |
| `422 CATEGORY_INACTIVE`, `409 GROUP_CATEGORY_LIMIT_REACHED`, `409 CATEGORY_LIMIT_REACHED`, `409 GROUP_SYSTEM_LOCKED`, `403`, rede, `5xx` | `BaseAlert` no topo, mensagem da API |
| `404 GROUP_NOT_FOUND` | Fecha e emite `groupGone` (a página mostra o estado "Grupo não encontrado") |
| Sucesso | Emite `saved(name, mode)` e fecha; invalida `inventoryKeys.all` |

Avisos da página: "{nome} foi criada e adicionada ao grupo." (criar) e "{nome} foi vinculada ao grupo." (vincular). O `name` do evento é o que a API devolveu (o `GroupDetailOut` não diz qual categoria entrou; no "criar" é o nome enviado já aparado, no "vincular" o `label` da opção escolhida).

### 9.5. Avisos e textos

Catálogo único em `utils.ts` (funções puras com teste): `groupNotice(kind, name)` para "foi criado/renomeado/excluído" e `categoryNotice(kind, name)` para "foi criada e adicionada ao grupo/vinculada ao grupo/renomeada/inativada/reativada/desvinculada do grupo". As telas só chamam `announce(...)`.

### 9.6. Renomear categoria — `CategoryFormDialog.vue` (existente)

O diálogo de renomear do desenho (frame `D`, "Renomear Categoria") é o `CategoryFormDialog` que já existe, sem mudança de comportamento. Muda só a prop: `category?: Pick<Category, 'id' | 'name'> | null`, porque a linha do detalhe é um `GroupCategory` (sem `created_at`). Emite `saved` (aviso "{nome} foi renomeada.") e `gone` (aviso `CATEGORY_GONE_NOTICE` e a página é relida). O modo "nova categoria" e o `suggestedName` seguem para o cadastro e a importação (Inventory 49).

---

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A lista e o detalhe são duas views; os diálogos são autônomos (mutação própria, só avisam o resultado) | Mesmo padrão da Inventory 06 D1: a Inventory 49 abre o `GroupFormDialog` e o `LinkCategoryDialog` sem repetir regra |
| D2 | O vínculo e o grupo gravam por `POST`/`PATCH` próprios, e a tela invalida `inventoryKeys.all` em vez de remendar o cache | Contagens (`category_count`, `item_count`, "Categorias ativas") mudam em várias consultas; é o que a Inventory 06 já faz |
| D3 | O contador "N de 10 grupos" e o limite vêm de `GET /groups/options`, não da lista | A lista é filtrada pela busca e paginada; o limite é da empresa inteira. O servidor continua sendo a trava (`409 GROUP_LIMIT_REACHED` cobre a corrida) |
| D4 | Textos de erro da API aparecem como vêm, salvo o `CATEGORY_ALREADY_EXISTS` do diálogo de vínculo | Uma fonte só para as mensagens (Inventory 46 §4.9) e o nome reservado "Produção" tem texto próprio que só a API sabe. As diferenças de redação para o frame (§3) são pequenas. Em "criar nova", o texto do frame diz "Use Vincular existente", que só esta tela sabe |
| D5 | Breadcrumb do detalhe estático ("Grupo"), nome só no `h1` | O contrato de navegação (UI-03 §10.7) lê `meta.title` estático e o detalhe do insumo faz o mesmo ("Insumo"). Nome no breadcrumb pede mudar `shared/layout` (fora do escopo e de `AGENT.md` §7: precisaria de spec própria). Aprovado pelo usuário |
| D6 | "Voltar para Estoque" só quando veio do Estoque; "Voltar para Grupos" sempre | A primeira é a decisão do usuário na Inventory 06 revisão 2; no detalhe o destino sempre existe e a volta à lista preserva a busca |
| D7 | Menu da linha do grupo: "Renomear" e "Excluir" | O desenho só tem o menu da categoria; a decisão 16 lista renomear e excluir. Abrir o detalhe é o nome da linha |
| D8 | Busca e status do detalhe filtram na tela e ficam fora da URL | O detalhe traz todas as categorias (≤ 15); um round-trip por tecla não faz sentido, e a URL do detalhe é só o grupo |
| D9 | `/estoque/categorias` não ganha redirecionamento | Rota interna do app autenticado, sem link externo; os dois pontos de entrada (botão e importação) mudam nesta spec |
| D10 | "Vincular existente" lista categorias ativas **e inativas** (selo "Inativa"), sem as já vinculadas ao grupo | Sem isso, uma categoria inativa fora de qualquer grupo não teria onde ser reativada (a tela de categorias sai) e seu nome ficaria preso (`CATEGORY_ALREADY_EXISTS`). Depende da Revisão 1 da Inventory 46 (D11), **aprovada pelo usuário** |
| D11 | Depois de criar um grupo, a tela fica na lista | O frame não pede o contrário; o admin abre o grupo quando quiser (a linha é um link) |
| D12 | Os estados vazios de estoquista e cozinheiro têm texto proposto aqui | Sem frame (a decisão 15 só pede leitura); texto curto e sem ação |
| D13 | O cozinheiro abre as duas telas | Decisão 15; o dado exposto são nomes e contagens, sem saldo nem custo |
| D14 | "Ver insumos do grupo" e "Ver insumos" levam à Visão Geral com `?grupo=<id>` (e `&categoria=<id>`) | Os frames F (grupo) e F (categoria) pedem o atalho. O parâmetro `grupo` (repetível) é lido pela **Inventory 49**; enquanto ela não sai, a Visão Geral ignora o parâmetro. `categoria` já existe |

---

## 11. Ações e erros

Uma ação por vez, com os menus desabilitados enquanto ela roda (`busy`). Os dois composables seguem o `useCategoryActions` que sai: uma confirmação, uma explicação e um aviso; recarregam com `invalidateQueries({ queryKey: inventoryKeys.all })`.

### 11.1. Excluir grupo — `useGroupActions`

| Passo | Comportamento |
|-------|---------------|
| "Excluir" com `item_count = 0` | `BaseConfirmDialog` "Excluir {nome}?" (frame `E`): "O grupo será excluído e as {n} categorias vinculadas deixam de pertencer a ele. As categorias continuam cadastradas. Esta ação não pode ser desfeita." Com 1: "a 1 categoria vinculada deixa de pertencer a ele"; com 0: "O grupo será excluído. Esta ação não pode ser desfeita." Botão "Excluir" |
| "Excluir" com `item_count > 0` | Sem chamada. `BaseDialog` de explicação (frame `F`): título "Não é possível excluir {nome}", corpo "Este grupo tem {n} insumo(s). Mova os insumos para outro grupo e tente novamente." ("tem 1 insumo. Mova o insumo para outro grupo…"), botões "Ver insumos do grupo" (secundário, leva a `{ name: INVENTORY_OVERVIEW_ROUTE_NAME, query: { grupo: group.id } }`, D14) e "Entendi" |
| Confirmar | `DELETE`; fecha; aviso "{nome} foi excluído."; foco no título da tabela |
| `409 GROUP_IN_USE` (um insumo entrou depois da lista) | Troca para a explicação, com o texto da API no corpo; a lista é relida |
| `404 GROUP_NOT_FOUND` | Fecha; aviso `GROUP_GONE_NOTICE`; a lista é relida |
| `409 GROUP_SYSTEM_LOCKED` | Fecha; aviso em tom `danger` com a mensagem da API; a lista é relida |
| `403 FORBIDDEN_ROLE`, rede, `5xx` | Erro dentro do diálogo de confirmação |

O grupo de sistema não oferece "Excluir" (a linha tem o cadeado, não o menu).

### 11.2. Categoria no grupo — `useGroupCategoryActions(group)`

| Ação | Comportamento |
|------|---------------|
| Inativar | Confirmação (frame `G`): "Inativar {nome}?", "A categoria deixa de aparecer para novos insumos em todos os grupos. Os insumos que já a usam continuam com ela.", botão "Inativar". `PATCH /categories/{id}/status` com `false`; aviso "{nome} foi inativada." |
| Reativar | Sem confirmação (desfaz com um clique): `PATCH` com `true`; aviso "{nome} foi reativada." |
| Desvincular com `item_count = 0` | Confirmação (frame `E`): "Desvincular {nome}?", "A categoria deixa de pertencer ao grupo {grupo}. Ela continua cadastrada e vinculada aos outros grupos, se houver.", botão "Desvincular". `DELETE`; aviso "{nome} foi desvinculada do grupo." |
| Desvincular com `item_count > 0` | Sem chamada. Explicação (frame `F`): título "Não é possível desvincular {nome}", corpo "{n} insumos do grupo {grupo} usam esta categoria. Mude a categoria desses insumos e tente novamente." (singular: "1 insumo do grupo {grupo} usa esta categoria. Mude a categoria desse insumo e tente novamente."), botões "Ver insumos" (leva a `{ name: INVENTORY_OVERVIEW_ROUTE_NAME, query: { grupo: group.id, categoria: category.id } }`, D14) e "Entendi" |
| `409 CATEGORY_IN_USE_IN_GROUP` | Troca para a explicação com o texto da API; relê |
| `404 CATEGORY_NOT_FOUND` | Fecha; aviso `CATEGORY_GONE_NOTICE`; relê |
| `404 GROUP_NOT_FOUND` | O composable expõe `groupGone`; a página mostra o estado "Grupo não encontrado" |
| `409 GROUP_SYSTEM_LOCKED` | Aviso `danger` com a mensagem da API; relê |
| `403`, rede, `5xx` | Erro dentro do diálogo (confirmação) ou aviso `danger` (reativar) |

### 11.3. Escritas e papéis

Estoquista e cozinheiro não veem nenhum controle de escrita; se chamarem a API, ela responde `403 FORBIDDEN_ROLE` (Inventory 46 §4). Nenhuma tela esconde dado por papel além dos controles.

### 11.4. Acessibilidade

- Cada tabela tem `caption` ("Grupos de insumo", "Categorias do grupo"), e o ícone `Lock` tem nome acessível.
- Foco nos diálogos como os da UI (armadilha e retorno ao botão que abriu); o foco vai ao título da tabela depois de excluir (grupo).
- Avisos com `live`; contadores e selos têm texto, nunca só cor (o amarelo do limite vem com o texto "10 de 10 grupos").

### 11.5. Stories

`GroupsView.stories.ts` (admin com 6 grupos; 10 de 10; vazia; somente leitura; diálogo "Novo Grupo" aberto) e `GroupDetailView.stories.ts` (admin; sem categorias; 15 de 15; Produção; somente leitura; diálogo "Adicionar Categoria" nas duas abas), com o QueryClient preenchido como as stories de hoje. axe sem violações.

### 11.6. Botão "Grupos" — `InventoryView.vue`

No `div` de ações do cabeçalho, no lugar do botão "Categorias" (`Tags`):
- `BaseButton` secundário "Grupos" com `Layers` (frame `2034:1190`), por `RouterLink custom` para `GROUPS_ROUTE_NAME`;
- **visível para os três papéis** (a tela é de leitura para estoquista e cozinheiro, D13); sai o `v-if="isAdmin"`; a ordem continua: "Ver lotes", "Grupos", "Importar insumos", "Novo Insumo". Se `isAdmin` deixar de ser usado, o `computed` sai; o import `Tags` sai.

### 11.7. Importação — `ImportItemsView.vue`

O link "Reativar categoria (nova aba)" (`CATEGORIES_ROUTE_NAME`) passa a apontar para `GROUPS_ROUTE_NAME`, sem mudar o texto nem o comportamento. É transitório: a Inventory 49 reescreve o bloco inteiro (decisão 12: a importação não cria nem reativa categoria). O botão "Criar categoria" (`CategoryFormDialog` em modo sugestão) fica como está.

---

## 12. Ajustes em outras specs

- **Inventory 46:** duas notas (a coordenadora as aplica junto com a aprovação desta spec):
  - **Revisão 1 (D11), já aplicada na 46 (2026-12-12):** vincular categoria **inativa** passa a ser permitido (sai o `422 CATEGORY_INACTIVE` de `POST /groups/{id}/categories`; ela entra no grupo e aparece "Inativa" no detalhe, onde existe "Reativar").
  - **§8 (texto de `CATEGORY_ALREADY_EXISTS` inativa):** resolvido na tela por texto fixo (D4); a mensagem da API fica como está até a Inventory 49 decidir o cadastro.
- **Inventory 06 (concluída):** nota de revisão: "a tela de categorias foi substituída pelas telas de grupos (Inventory 48); `CategoryFormDialog` e `useSaveCategory` seguem em uso, e o status da categoria passa a ser alterado no detalhe do grupo".
- **Inventory 05 (concluída):** o botão "Categorias" do cabeçalho virou "Grupos" (§11.6); a nota da 05 já cita o encaixe.
- **Inventory 43 (concluída):** o link "Reativar categoria" da importação aponta para Grupos (§11.7); a 49 o substitui.
- **Inventory 49:** lê `?grupo=` (repetível) na Visão Geral (D14), usa `useGroupOptions` e `GroupFormDialog`/`LinkCategoryDialog` se precisar, e decide o destino de `CategoryField` e `useSuggestedCategories`.

---

## 13. Critérios de aceite

- [ ] `/estoque/grupos` e `/estoque/grupos/:groupId` abrem para admin, estoquista e cozinheiro; breadcrumb "Início › Estoque › Grupos" e "… › Grupo", sidebar em "Estoque"; `/estoque/categorias` cai em "não encontrada".
- [ ] A Visão Geral mostra o botão "Grupos" (com `Layers`) aos três papéis e nenhum "Categorias".
- [ ] A lista mostra nome, categorias, insumos e data; busca sem acento na URL; "Produção" com o selo "Sistema", o texto e o cadeado, sem menu.
- [ ] O admin cria, renomeia e exclui grupo: nome repetido e reservado no campo, limite no alerta, exclusão com insumos explica e oferece "Ver insumos do grupo".
- [ ] Com 10 grupos: chip amarelo, "Novo Grupo" desabilitado e aviso; a busca não muda o contador.
- [ ] Estoquista e cozinheiro veem as duas telas sem contador, sem botões e sem coluna "Ações".
- [ ] O detalhe mostra as categorias do grupo (inativas atenuadas), com busca e status locais; o admin adiciona (criar nova e vincular existente), renomeia, inativa, reativa e desvincula; desvincular categoria em uso explica e oferece "Ver insumos".
- [ ] Com 15 categorias: chip amarelo, "Adicionar Categoria" desabilitado e aviso. Grupo Produção: aviso informativo, sem botões nem menus.
- [ ] Toda escrita atualiza a lista, o detalhe, o contador e as opções (um único `invalidateQueries`).
- [ ] Nenhum código da tela antiga sobra (`CategoriesView`, `CategoriesTable`, `useCategoryActions`...), e `grep` não acha `CATEGORIES_ROUTE_NAME` em `src/`.
- [ ] Stories das duas telas, axe sem violações.
- [ ] Verificação no navegador (skill `verify`) com admin, estoquista e cozinheiro: criar, renomear, excluir (com e sem insumos), adicionar categoria nas duas abas, desvincular com e sem insumos, grupo Produção. Compara cada tela com o frame (skill `design`). A Visão Geral com `?grupo=` só vale na Inventory 49.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` verdes, uma vez, depois da última mudança; `python3 .agent/tools/check_harness.py` sem achados (README da feature).

---

## 14. Casos de teste

### `group-schemas.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `groupSchema` completo; sem `is_system` | Aceita; recusa |
| 02 | `groupDetailSchema` com `categories` vazia e com itens | Aceita |
| 03 | `groupFormSchema`: `"  Carnes  "`, `""`, `"   "`, 81 caracteres | Aceita como "Carnes"; recusa os três últimos com as mensagens da §6.2 |
| 04 | Filtros da URL: padrão, válidos, inválidos, repetidos; ida e volta | Como na §6.3 |
| 05 | `groupsNoun`, `groupNotice`, `categoryNotice` | Singular e plural; textos da §9.5 |

### Rota (`route.test.ts`)

| # | Cenário | Esperado |
|---|---------|----------|
| 06 | Admin, estoquista e cozinheiro em `/estoque/grupos` | Abrem; breadcrumb e sidebar da §5 |
| 07 | Os três em `/estoque/grupos/:groupId` | Abrem; `meta.title` "Grupo" |
| 08 | `/estoque/categorias` | Não existe (página não encontrada) |

### `groups.test.ts` (componentes)

| # | Cenário | Esperado |
|---|---------|----------|
| 09 | `GroupsTable` com linha comum (admin) | Nome em link, categorias, insumos, data dd/mm/aaaa, menu com "Renomear" e "Excluir" |
| 10 | Grupo de sistema | Selo "Sistema", texto "Insumos produzidos pelas fichas de produção", cadeado com nome acessível, sem menu |
| 11 | Somente leitura | Nenhuma coluna "Ações" |
| 12 | Estados vazios: erro, busca, nenhum (admin e leitura) | Títulos, textos e ações da §8.2 |
| 13 | `GroupCategoriesTable` com categoria ativa de 14 insumos | Nome, "14", menu com "Renomear", "Inativar", "Desvincular" |
| 14 | Categoria inativa | Atenuada, selo "Inativa", menu com "Reativar" |
| 15 | Leitura e grupo de sistema | Sem coluna "Ações" |
| 16 | Estados vazios: filtro, sem categorias (admin, leitura, sistema) | Textos e ações da §9.2 |
| 17 | `GroupActionsMenu` e `GroupCategoryActionsMenu` | Emitem a ação pedida e o item; não executam |

### `GroupFormDialog.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 18 | Novo, digitar "Congelados" e criar | `POST` com `{ name }`; `saved(grupo, true)`; fecha; `['inventory']` invalidada |
| 19 | Renomear abre com o nome atual; salvar "Carnes e Ovos" | `PATCH`; `saved(grupo, false)` |
| 20 | Criar vazio | "Informe o nome do grupo." e nenhum envio |
| 21 | `409 GROUP_NAME_ALREADY_EXISTS` | Mensagem da API no campo, foco nele; aberto |
| 22 | `409 GROUP_LIMIT_REACHED` | `BaseAlert` no topo com a mensagem; aberto |
| 23 | `404` ao renomear | Emite `gone`; fecha |
| 24 | `409 GROUP_SYSTEM_LOCKED` | `BaseAlert` no topo |
| 25 | Fechar e abrir de novo | Campo, erros e `pending` do zero |
| 26 | Enviando | Botão com `loading`; Enter não envia de novo |

### `LinkCategoryDialog.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 27 | Abre na aba "Criar nova"; digitar "Folhas" e "Adicionar" | `POST` com `{ name: "Folhas" }`; `saved("Folhas", 'created')`; fecha |
| 28 | Criar com nome vazio | "Informe o nome da categoria." e nenhum envio |
| 29 | `409 CATEGORY_ALREADY_EXISTS` | O texto fixo da §9.4 no campo; foco nele |
| 30 | `409 GROUP_CATEGORY_LIMIT_REACHED` e `409 GROUP_SYSTEM_LOCKED` | `BaseAlert` com a mensagem da API |
| 31 | Aba "Vincular existente": digitar "fri" | `GET /categories?search=fri&page_size=100` depois da pausa; opções sem as de `linkedIds`; cada uma com "{n} insumos" |
| 32 | "Vincular" sem escolha; escolher e vincular | Desabilitado; depois `POST` com `{ category_id }`; `saved(nome, 'linked')`; fecha |
| 33 | Categoria inativa na lista | Selo "Inativa" |
| 34 | `409 CATEGORY_ALREADY_IN_GROUP` | Mensagem da API no campo "Categoria"; lista relida |
| 35 | `404 CATEGORY_NOT_FOUND` | `BaseAlert` com `CATEGORY_GONE_NOTICE`; lista relida |
| 36 | `404 GROUP_NOT_FOUND` | Fecha e emite `groupGone` |
| 37 | Trocar de aba; fechar e abrir | Limpa erros e texto da outra aba; abertura recomeça na aba "Criar nova" |

### `useGroupActions.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 38 | Excluir com `item_count = 0` e 2 categorias | Confirmação "Excluir {nome}?" com "as 2 categorias vinculadas"; confirmar: `DELETE`, aviso "{nome} foi excluído.", invalidação |
| 39 | Excluir sem categorias; com 1 | Os dois textos da §11.1 |
| 40 | Excluir com `item_count = 42` | Explicação "Não é possível excluir…" com "42 insumos"; nenhuma chamada; "Ver insumos do grupo" navega com `?grupo=` |
| 41 | `409 GROUP_IN_USE` no `DELETE` | Troca para a explicação com o texto da API; lista invalidada |
| 42 | `404` e `409 GROUP_SYSTEM_LOCKED` | Aviso de inexistente / aviso `danger`; lista invalidada |
| 43 | Ação em andamento | Menus desabilitados |

### `useGroupCategoryActions.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 44 | Inativar e confirmar | Texto "em todos os grupos"; `PATCH /status` com `false`; aviso; invalidação |
| 45 | Reativar | `PATCH /status` com `true`, sem confirmação; aviso |
| 46 | Desvincular com `item_count = 0` e confirmar | `DELETE`; aviso "…desvinculada do grupo."; invalidação |
| 47 | Desvincular com `item_count = 12` | Explicação "12 insumos do grupo {grupo} usam esta categoria…"; nenhuma chamada; "Ver insumos" navega com `?grupo=&categoria=`; singular com 1 |
| 48 | `409 CATEGORY_IN_USE_IN_GROUP` | Troca para a explicação com o texto da API |
| 49 | `404 CATEGORY_NOT_FOUND`; `404 GROUP_NOT_FOUND`; `409 GROUP_SYSTEM_LOCKED` | Aviso de inexistente; `groupGone`; aviso `danger` |

### `GroupsView.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 50 | Montada com dados (admin) | `h1` "Grupos de Insumo", subtítulo, "Novo Grupo", tabela, rodapé "Exibindo 1 a 6 de 6 grupos" |
| 51 | Contador | "6 de 10 grupos" (de `GET /groups/options`) |
| 52 | 10 grupos | Chip `warning`, "Novo Grupo" desabilitado, aviso da §8.1 |
| 53 | Buscar "carnes" | URL `?busca=carnes` depois da pausa; `GET /groups` com `search`; o contador não muda |
| 54 | Estoquista e cozinheiro | Sem contador, sem "Novo Grupo", sem coluna "Ações" |
| 55 | Criar pelo diálogo; renomear | Avisos "{nome} foi criado." e "{nome} foi renomeado." |
| 56 | Erro na lista | Mensagem no lugar da tabela e "Tentar novamente" |
| 57 | "Voltar para Estoque" | Só quando veio do Estoque (história); leva à página de origem com os filtros |
| 58 | Página além do fim | `replace` para a última página |
| 59 | Empresa sem grupos (admin e estoquista) | Estado vazio da §8.2 com e sem o botão |

### `GroupDetailView.test.ts`

| # | Cenário | Esperado |
|---|---------|----------|
| 60 | Admin, grupo comum, 6 categorias | `h1` com o nome, "6 de 15 categorias", "Renomear Grupo", "Adicionar Categoria", tabela com a inativa atenuada |
| 61 | Grupo de sistema | Selo "Sistema", aviso informativo, contador para o admin, **sem** botões nem coluna "Ações" |
| 62 | 15 categorias | Chip `warning`, "Adicionar Categoria" desabilitado, aviso da §9.1 |
| 63 | Sem categorias (admin, leitura, sistema) | Estado vazio da §9.2 |
| 64 | Busca "mi" e status "Inativas" | Filtra na tela, sem acento; rodapé conta o filtrado; URL intacta; "Limpar filtros" |
| 65 | Estoquista e cozinheiro | Sem contador, botões nem coluna "Ações" |
| 66 | Renomear o grupo | `h1` e breadcrumb de aba atualizam; aviso "{nome} foi renomeado." |
| 67 | Renomear categoria pelo menu | `CategoryFormDialog` com o nome atual; aviso "{nome} foi renomeada." |
| 68 | Adicionar categoria (as duas abas) | Avisos "…foi criada e adicionada ao grupo." e "…foi vinculada ao grupo."; a tabela recarrega |
| 69 | `404 GROUP_NOT_FOUND` na carga e em uma ação | Estado "Grupo não encontrado" com "Voltar para Grupos" |
| 70 | "Voltar para Grupos" | Vindo da lista com busca: volta com a busca; aberta pelo endereço: lista limpa |

### Visão Geral e importação

| # | Cenário | Esperado |
|---|---------|----------|
| 71 | Visão Geral com os três papéis | Botão "Grupos" (não "Categorias") para todos; leva a `/estoque/grupos` |
| 72 | Importação com categoria inativa | O link "Reativar categoria" aponta para `/estoque/grupos` |
| 73 | `CategoryFormDialog` com `{ id, name }` de um `GroupCategory` | Renomeia normalmente (sem exigir `created_at`) |
