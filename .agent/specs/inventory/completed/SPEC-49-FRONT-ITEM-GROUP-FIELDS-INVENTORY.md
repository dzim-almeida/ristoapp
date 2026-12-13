# Inventory 49 — Grupo no insumo: filtro, coluna, cadastro, edição e importação (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12). Aprovada pelo usuário em 2026-12-12, com as recomendações das perguntas 1 e 2: cards só pelo grupo; cadastro, edição e importação pela proposta, sem frame) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 47](./SPEC-47-ITEM-GROUP-REQUIRED-INVENTORY.md) (contrato do insumo com `group` e `category` opcional, filtro `group_id`, importação com "Grupo"), [Inventory 48](./SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md) (`useGroupOptions`, `useGroup`, `GROUPS_ROUTE_NAME`, atalhos `?grupo=`), Inventory 05, 07, 08, 13, 25, 26, 41 e 43 (telas que esta spec altera), UI-01 a UI-15 |
| Bloqueia     | Nada. A [Tech-spec 21](../../tech-spec/completed/SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) é independente (fichas) |
| Referência   | [acordo dos grupos](../../../docs/inventory/ACORDO-GRUPOS.md) decisões 12, 13, 17, 18, 19, 23 e 25; [ADR-003](../../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md); Figma, página "Grupos de insumos • Design (12-12-2026)" (arquivo `uQ1EIUdvEy6pG1Uu570cXb`), frames `2034:*` e `2039:*` do §3 |


> **Revisão 1 (2026-12-12) — implementação:** ajustes ao texto da spec, dentro de "Arquivos afetados":
> 1. **`GroupFilterSelect` (§7.1, §11):** não há primitivo de múltipla escolha em `shared/` (que não se altera); o filtro usa `BaseDropdownMenu` com itens `menuitemcheckbox` e `aria-checked` (o menu fica aberto ao marcar), em vez de `listbox` com `aria-multiselectable`. Contagem lida junto do nome por texto só para leitor de tela.
> 2. **Categoria dependente (§7.2):** o `BaseSelect` não tem grupos de opções; os nomes dos grupos entram como opções desabilitadas em maiúsculas (`value: heading|<groupId>`) e cada categoria tem o valor `groupId|categoryId`; o `onCategory` entrega só o id da categoria. O visual do título difere do Figma (texto menor e em negrito): ajuste possível só no `BaseSelect`.
> 3. **Campo "Categoria" (§8.1, §11):** o `BaseSelect` não tem `aria-describedby`; sem grupo o campo fica desabilitado com a opção "Escolha o grupo primeiro" (texto visível), no lugar do `aria-describedby`.
> 4. **Importação (§9):** o botão segue "Atualizar prévia" (o existente), não "Reanalisar"; o link "Abrir Grupos" aparece quando o admin vê um erro com "em Grupos" (texto da API).
> 5. **Código morto removido:** `suggestedNotice`, `formatCategoryName`, `createSuggestedCategories`, `suggestedCategoriesSchema`, `SuggestedCategories`, `CategoryField` e `useSuggestedCategories`, além do modo sugestão do `CategoryFormDialog`.
> 6. **Cards filtrados (§7.3):** a borda usa o token `primary-soft-border`, que casa com o rosa do Figma.
> 7. **Não verificado:** o `axe` do Storybook (as stories do §11 estão escritas e passam em `vue-tsc` e lint, mas o Storybook não rodou neste ambiente) e a API real (sem Python 3.14 nesta sessão): o navegador usou a API simulada.

---

## 1. Objetivo

Levar o grupo para o resto das telas do estoque, depois que a Inventory 47 tornou o grupo obrigatório no insumo:

1. **Visão Geral:** filtro de **grupos** (seleção múltipla), filtro de **categoria dependente dos grupos**, coluna **"Grupo"** e cards que acompanham o recorte de grupo (decisões 13 e 19).
2. **Cadastro e edição do insumo:** campo **"Grupo"** obrigatório e **"Categoria"** opcional, só com as categorias do grupo escolhido (decisão 18). Some o "Usar categorias sugeridas" (decisão 17).
3. **Importação de insumos:** coluna **"Grupo"** obrigatória, "Categoria" opcional; a importação não cria nem reativa categoria (decisão 12).
4. **Telas que leem o insumo:** detalhe (com grupo, categoria opcional e insumo produzido travado), histórico (`group_id`), tela do cozinheiro e aparelho compartilhado aceitam `category` nulo e mostram `group` (Inventory 47 §8).
5. A Visão Geral lê `?grupo=` (repetível) e `?categoria=` dos atalhos "Ver insumos" da Inventory 48 (D14 da 48).

## 2. Escopo

**Dentro do escopo**
- Os §5 a §11: filtros, cards, tabela, formulário (cadastro e edição), detalhe, histórico, cozinheiro, aparelho, importação.
- Zod e tipos do insumo (`category` nulo, `group`), o filtro `group_id` repetido no `service.ts` e a remoção do que a decisão 17 e a Inventory 47 deixam sem uso (§4).
- Atualização da `IMPORTACAO.md` e do README da feature.

**Fora do escopo**
- Qualquer mudança no backend; o contrato é o da Inventory 47 (e da 46 para as rotas de grupo). Divergências com o desenho estão no §3 e viram pergunta (§10).
- Cards que recalculam com busca, nível, categoria e revenda (frames `2039:1954`, `2039:2321`, `2039:2780`): o contrato aprovado só conhece `kind` e `group_id` (Inventory 47 §4.4, decisão 13). **Não entram aqui** (D2; pergunta 1).
- Criar categoria dentro do formulário do insumo: o admin cria e vincula categorias no detalhe do grupo (Inventory 48). O formulário só escolhe (D8).
- Telas de outros módulos: `movements`, `production`, `sales` e `stock-count` leem `category_name` como texto, que a API mantém (Inventory 47 D5, decisão 23).
- Fichas técnicas: Tech-spec 21.

---

## 3. Inventário do Figma

Página "Grupos de insumos • Design (12-12-2026)", arquivo `uQ1EIUdvEy6pG1Uu570cXb`. Links em [`figma/LINKS.md`](../../../docs/inventory/figma/LINKS.md).

| Frame | `node-id` | Tela e estado |
|-------|-----------|---------------|
| Visão Geral • Todos os grupos (base) | `2034:1190` | Botões "Grupos", "Importar insumos", "Novo Insumo"; colunas Código, Insumo, **Grupo**, **Categoria** (ícone de etiqueta), Saldo, Mínimo, Valor em estoque, Nível; filtros "Todos os grupos", "Todas as categorias", "Todos os níveis", "Revenda e demais", "Todos os status" |
| Filtro de grupos • Lista aberta | `2034:1643` | **Alternativa A (escolhida):** seleção múltipla com caixas; "Todos os grupos" no topo; cada grupo com a contagem de insumos à direita |
| Filtro de grupos • Aplicado | `2034:2145` | Gatilho "2 grupos" com borda destacada |
| Alternativa B (seleção única) | `2034:2615`, `2034:3105` | Não escolhida |
| Cards • Tratamentos do recorte | `2034:5299` | **C escolhida:** selo "Filtrado" (ícone `Layers`) em cada card e borda destacada nos cards quando há grupo no filtro; A e B não escolhidas |
| Filtro de grupos • Categoria dependente | `2039:1190` | Lista de categorias com "Todas as categorias" e as opções agrupadas sob o nome do grupo em caixa alta |
| Filtros • Vazio com filtro | `2039:1678` | "Nenhum insumo encontrado", "Ajuste a busca ou os filtros.", "Limpar filtros"; cards zerados com "Filtrado" |
| Filtros • Busca / Nível / Grupo, categoria e revenda recalculam os cards | `2039:1954`, `2039:2321`, `2039:2780` | **Divergem do contrato** (D2) |

**Sem frame:** cadastro e edição do insumo, importação, detalhe, tela do cozinheiro e aparelho. O desenho do cadastro e da importação não foi refeito para os grupos; esta spec usa os componentes e a ordem da tela atual, com o campo "Grupo" antes de "Categoria" (D6). **Pergunta 2.**

**Sobras e diferenças do desenho** (a spec e o contrato vencem, `AGENT.md` §3):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Cards recalculando com busca, nível, categoria e revenda | `2039:1954`, `2039:2321`, `2039:2780` | Cards seguem só `kind` e grupos (D2) |
| Contagem por grupo no filtro | Mostrada | Vem de `GET /groups?page_size=100` (`item_count`), pois `GET /groups/options` não traz contagem (D3) |
| Insumo sem categoria na coluna "Categoria" | Não desenhado | "Sem categoria" em texto atenuado (D5) |
| Cozinheiro | Não desenhado | Ganha a coluna "Grupo" (D7) |

---

## 4. Estrutura de arquivos

Tudo em `frontend/src/features/inventory/`, salvo indicação.

```
service.ts                                 # ALTERAR — `group_id` repetido na lista e no resumo; corpo do insumo com group_id e category_id nulo
import-service.ts                          # ALTERAR — prévia com original_group; sai category_action e can_manage_category
types.ts                                   # ALTERAR — ItemGroupRef; category nulo; filtros com groupIds
constants.ts                               # ALTERAR — chaves de resumo/lista com grupos; sai SEMI_PREPARED_CATEGORY_NAME (D4)
history.ts                                 # ALTERAR — group_id no histórico
utils.ts                                   # ALTERAR — categoryLabel / groupsLabel
schemas/
├── filters.schema.ts                      # ALTERAR — parâmetro `grupo` repetível
├── item.schema.ts                         # ALTERAR — category nulável, group
├── item-cook.schema.ts                    # ALTERAR — idem (e o do aparelho)
├── item-form.schema.ts                    # ALTERAR — groupId obrigatório, categoryId opcional
└── item-edit.schema.ts                    # ALTERAR — groupId/categoryId no valor inicial e no payload
composables/
├── useInventoryFilters.ts                 # ALTERAR — groupIds, setGroups, limpeza da categoria
├── useInventoryItems.ts                   # ALTERAR — group_id no pedido
├── useInventorySummary.ts                 # ALTERAR — chave e pedido com kind + grupos
├── useGroupFilterOptions.ts               # CRIAR — grupos com item_count para o filtro (D3)
├── useGroupedCategoryOptions.ts           # CRIAR — categorias dos grupos escolhidos, agrupadas por grupo (D4)
├── useGroupCategoryChoices.ts             # CRIAR — categorias ativas do grupo escolhido no formulário (§8.2)
├── useCreateItem.ts                       # ALTERAR — erros CATEGORY_NOT_IN_GROUP e GROUP_NOT_FOUND
├── useUpdateItem.ts                       # ALTERAR — idem
└── useItemImport.ts                       # ALTERAR — sem category_action
components/
├── InventoryFilters.vue                   # ALTERAR — filtro de grupos e categoria dependente
├── GroupFilterSelect.vue                  # CRIAR — seleção múltipla com contagens
├── InventorySummaryCards.vue              # ALTERAR — selo "Filtrado" e borda
├── InventoryItemsTable.vue                # ALTERAR — coluna "Grupo"; categoria nula
├── ItemDetailsSection.vue                 # ALTERAR — Grupo e Categoria
├── ItemGroupFields.vue                    # CRIAR — par Grupo + Categoria do formulário (substitui CategoryField)
├── CategoryField.vue                      # REMOVER
└── CategoryFormDialog.vue                 # ALTERAR — sai o modo sugestão (`suggestedName`)
composables/useSuggestedCategories.ts      # REMOVER (decisão 17)
views/
├── InventoryView.vue                      # ALTERAR — filtros, cards, limpeza
├── AddItemView.vue                        # ALTERAR — sem noCategories; bloqueio sem grupo
├── ItemDetailView.vue                     # ALTERAR — grupo/categoria no cabeçalho e no histórico; cozinheiro
└── ImportItemsView.vue                    # ALTERAR — coluna Grupo; sem botões de categoria
device/
├── DeviceItemsView.vue                    # ALTERAR — categoria nula, grupo
└── service.ts                             # ALTERAR — schema com category nulável e group
```

Testes alterados ou novos: ver §13. `README.md` da feature: acrescentar os arquivos novos, tirar os removidos (`AGENT.md` §5). Fora de `inventory/`: `.agent/docs/inventory/IMPORTACAO.md` (§9).

`CategoryFormDialog` ainda é usado pelo detalhe do grupo (renomear, Inventory 48); só o modo sugestão sai.

---

## 5. Contrato consumido e schemas

Rotas da Inventory 47 (§4) e 46 (§4.1 a §4.3). Nada novo no backend.

### 5.1. Insumo — `schemas/item.schema.ts`, `item-cook.schema.ts`, `device/service.ts`

```ts
export const itemGroupRefSchema = z.object({ id: z.uuid(), name: z.string().min(1), is_system: z.boolean() })
// no itemListSchema, itemSchema, itemCookSchema e no do aparelho:
category: categoryRefSchema.nullable(),
group: itemGroupRefSchema,
```

`CategoryRef` continua `{ id, name, is_active }` (o do aparelho, `{ id, name }`). O tipo `Item['category']` passa a `CategoryRef | null`: o `vue-tsc` aponta os usos a ajustar (`ItemDetailView`, `InventoryItemsTable`, `item-edit.schema`, `CategoryField`). `itemsSummarySchema` não muda (Inventory 47 §4.4: mesmos cinco campos).

### 5.2. Filtros na URL — `schemas/filters.schema.ts`

Parâmetro novo `grupo`, **repetível**: `?grupo=<id>&grupo=<id>`. Cada valor é UUID; valores inválidos são descartados um a um; duplicados caem; no máximo `GROUP_FILTER_MAX = 10` (a API aceita 100, a empresa tem no máximo 11 grupos). `InventoryFilters` ganha `groupIds: string[]` (vazio = todos). `readInventoryQuery` lê o array inteiro (hoje pega só o primeiro valor de cada parâmetro: `grupo` é a exceção). `toInventoryQuery` (hoje `Record<string, string>`; passa a aceitar `string[]` em `grupo`) escreve `grupo` repetido, em ordem estável (a da lista de opções).

### 5.3. Formulário — `schemas/item-form.schema.ts`

```ts
groupId: string | null      // obrigatório
categoryId: string | null   // opcional
```

`checkDetails`: troca `'Escolha a categoria.'` (`categoryId`) por `'Escolha o grupo.'` (`groupId`). Nada exige categoria. Padrão: `groupId: null`, `categoryId: null`.

### 5.4. Edição — `schemas/item-edit.schema.ts`

`itemEditValues`: `groupId: item.group.id`, `categoryId: item.category?.id ?? null`. `toUpdateItemPayload`:

- `group_id` quando mudou;
- `category_id` quando mudou, **inclusive para `null`** (limpar a categoria, Inventory 47 §4.2); hoje só vai se preenchida (`values.categoryId && ...`);
- insumo produzido: nenhum dos dois entra no payload (D9).

---

## 6. Dados

### 6.1. Serviço — `service.ts`

```ts
listItems(filters)   // + params.group_id = filters.groupIds (repetido: `paramsSerializer` do axios com `indexes: null`)
getSummary(kind, groupIds)   // + group_id repetido (mesmo serializador)
```

`createItem` e `updateItem` já serializam o corpo do `ItemFormValues`: `group_id` entra, `category_id` pode ser `null`.
Serialização repetida: o `http` é o `axios` sem serializador próprio, que escreveria `group_id[]=a`. As duas leituras passam `paramsSerializer: { indexes: null }` (axios 1.x), que escreve `?group_id=a&group_id=b`, o formato da Inventory 47 §4.3. O teste do serviço (§14) trava o formato.

### 6.2. Consultas

| Composable | Chave | Observação |
|------------|-------|------------|
| `useInventoryItems(filters)` | já inclui os filtros inteiros | `groupIds` entra na chave |
| `useInventorySummary(kind, groupIds)` | `inventoryKeys.summary(kind, groupIds)` | `groupIds` ordenados para a chave estável; desligado para o cozinheiro como hoje |
| `useGroupFilterOptions()` | `inventoryKeys.groupFilterOptions` | `GET /groups?page_size=100`; só `id`, `name`, `is_system`, `item_count`; `staleTime` de `CATEGORY_OPTIONS_STALE_MS`; invalidada com `inventoryKeys.all` |
| `useGroupedCategoryOptions(groupIds)` | `inventoryKeys.group(id)` por grupo (`useQueries`) | Reaproveita o detalhe do grupo da Inventory 48; sem grupo no filtro, usa `useCategoryOptions()` (plana, `GET /categories/options`) |
| `useGroupCategoryChoices(groupId)` | `inventoryKeys.group(groupId)` | O formulário; só com `groupId` não nulo |

`useGroupCategoryChoices` e `useGroupedCategoryOptions` leem `categories` do detalhe (`≤ 15` por grupo). O detalhe é aberto aos três papéis (Inventory 46 §4.3).

### 6.3. Constantes e utilitários

- `constants.ts`: `GROUP_FILTER_MAX = 10`; `inventoryKeys.groupFilterOptions`; `inventoryKeys.summary` ganha os grupos. Sai `SEMI_PREPARED_CATEGORY_NAME` (D4); `grep` não pode achá-lo em `src/`.
- `utils.ts`: `categoryLabel(ref)` → nome, `"nome (inativa)"` se inativa, `"Sem categoria"` se nula; `groupsLabel(ids, options)` → "Todos os grupos", o nome do grupo ou "N grupos".

---

## 7. Visão Geral — `InventoryView.vue`

> **Revisão 2 (2026-12-13):** o seletor de grupos sai da Visão Geral, a pedido do usuário. Com ele saem o `?grupo=` que filtra, o recorte de grupo da lista e do resumo (`group_id`), o selo "Filtrado" dos cards e a categoria agrupada por grupo no filtro (a lista volta a ser plana; "Produzidos" segue o grupo Sistema). O `GroupFilterSelect` fica no código sem uso, a decidir. Os itens D2, D3, D4 e §7.1 a §7.3 deixam de valer na tela.
> **Revisão 3 (2026-12-13):** a Revisão 2 é desfeita a pedido do usuário: o filtro de grupos volta à barra da Visão Geral, com `?grupo=`, o `group_id` da lista e dos cards, o selo "Filtrado" e a categoria agrupada por grupo (§7.1 a §7.3 valem de novo). Sai só o seletor de tipo, da Inventory 13 (Revisão 5 dela).

### 7.1. Filtro de grupos — `GroupFilterSelect.vue`

Alternativa A (`2034:1643`): lista com caixas.

- Props `options: { id, name, itemCount }[]`, `modelValue: string[]`. Primeira linha **"Todos os grupos"** (marcada quando `modelValue` está vazio; escolhê-la limpa a seleção). Cada grupo com o `itemCount` à direita.
- Gatilho: "Todos os grupos", o nome (um grupo) ou "N grupos" (`groupsLabel`); com seleção, borda e texto destacados (`2034:2145`).
- Marcar todos os grupos um a um volta a "todos" (`modelValue = []`): "todos marcados" e "nenhum filtro" são o mesmo recorte e o cartão "Filtrado" não faz sentido sem recorte.
- **Padrão do sistema, sem mudar o desenho:** o controle segue o `BaseSelect` e o `BaseFilterBar` dos outros filtros da barra (mesma altura, `highlighted` quando em uso). O frame é só a referência visual.
- Teclado: seta, espaço e Esc, como o `BaseSelect`; `role="listbox"` com `aria-multiselectable`. Montado sobre os componentes de `shared/` (`BaseSelect` hoje é de escolha única); se faltar primitivo de múltipla escolha, o componente usa o `BaseCombobox`/popover existentes e **não altera `shared/`** (se não for possível, é divergência: parar e perguntar na implementação).
- Enquanto `useGroupFilterOptions` carrega ou falha, o gatilho fica desabilitado com o texto "Todos os grupos"; um `?grupo=` de grupo que não existe mais (id fora das opções) é **descartado da URL** pelo efeito de limpeza (D10), como a categoria desconhecida na Inventory 05 D5.
- **Visão "Produzidos"** (`kind = semi_prepared`): o filtro de grupos **não aparece** (D4).

### 7.2. Categoria dependente — `useGroupedCategoryOptions`

- Sem grupo: opções planas das categorias ativas, como hoje.
- Com grupo(s): opções **agrupadas sob o nome do grupo** (`2039:1190`), só categorias **ativas**; a mesma categoria vinculada a dois grupos escolhidos aparece sob cada um, com o mesmo `id` (escolher qualquer das duas cópias grava a mesma `categoria` na URL).
- Trocar os grupos **mantém** a categoria escolhida se ela ainda estiver entre as opções; senão, limpa `categoria` e volta à página 1 (D10). Isso generaliza o efeito da Inventory 05 D5.
- "Produzidos": categorias do grupo de sistema Produção (o detalhe do grupo `is_system`, achado em `useGroupFilterOptions`), no lugar do filtro por nome "Semi-preparados" (`SEMI_PREPARED_CATEGORY_NAME` sai, D4).
- `setKind` limpa `grupo` ao ir para "Produzidos" e a categoria (como hoje); voltar a "Todos" ou "Comprados" não restaura grupos.

### 7.3. Cards — `InventorySummaryCards.vue`

- `useInventorySummary(kind, groupIds)`: o recorte de grupo troca os números (decisão 13); busca, nível, categoria e revenda **não** mexem nos cards (D2).
- Com `groupIds` não vazio: selo **"Filtrado"** (ícone `Layers`, tom primário) em cada card e borda destacada no card (`2034:5299`, tratamento C). Sem grupo: sem selo e sem borda.
- O card "Categorias ativas" (Inventory 47: categorias ativas vinculadas aos grupos do recorte, ou a qualquer grupo) mantém o rótulo; o texto de apoio não muda.
- O cozinheiro não vê cards (Inventory 41), então nada muda para ele.

### 7.4. Tabela — `InventoryItemsTable.vue`

- Coluna **"Grupo"** depois de "Insumo" e antes de "Categoria" (`2034:1190`), com o nome do grupo; o grupo Produção ganha o selo "Sistema" só na lista de grupos (Inventory 48), aqui é só texto.
- Coluna "Categoria": `categoryLabel(row.category)`; nula → "Sem categoria" em `text-text-muted`. Inativa: como hoje. Na visão "Produzidos" a célula continua "Produzido" (Inventory 13).
- **Cozinheiro:** colunas Nome, Unidade, **Grupo**, Categoria (D7).
- Largura: a coluna nova entra como `min-w` do nome do grupo; a tabela mantém a rolagem horizontal existente.

### 7.5. Filtro, limpeza e vazio

- "Limpar filtros" (vazio, `2039:1678`) limpa busca, grupos, categoria, nível, status e revenda, **mantendo o `kind`**, como hoje (`clear` mantém o `kind`).
- Os atalhos da Inventory 48 (`/estoque?grupo=<id>` e `&categoria=<id>`) funcionam sem trabalho extra: a leitura da URL (§5.2) e o efeito de limpeza (D10) tratam grupo e categoria.
- O botão "Importar insumos" e "Novo Insumo" não mudam; "Ver lotes" também não.

---

## 8. Cadastro e edição do insumo

Sem frame (§3, pergunta 2): mesma tela, os mesmos componentes e uma ordem nova.

### 8.1. Campos — `ItemGroupFields.vue` (substitui `CategoryField.vue`)

Dentro de `ItemDetailsSection`, na linha de três colunas onde hoje estão Categoria e Unidade: **Grupo** (obrigatório), **Categoria** (opcional) e **Unidade de medida**.

- **Grupo:** `BaseSelect` com `useGroupOptions()` (Inventory 48), rótulo "Grupo", marcado como obrigatório. Com **um só grupo**, ele já vem escolhido (decisão 18). Sem grupo nenhum: o formulário fica bloqueado (§8.3). O grupo Produção entra na lista (Inventory 47 D3).
- **Categoria:** `BaseSelect` com as categorias **ativas do grupo escolhido** (`useGroupCategoryChoices`), com a opção "Sem categoria" no topo (valor `null`); rótulo "Categoria" sem asterisco e texto de apoio "Opcional". Desabilitada, com o texto "Escolha o grupo primeiro", enquanto não há grupo. Grupo sem categoria vinculada: o campo mostra só "Sem categoria", e o apoio diz "Este grupo não tem categorias. Cadastre-as em Grupos." (com o link para o grupo, só para o admin; o estoquista vê o texto sem link).
- **Trocar o grupo:** se a categoria escolhida não está no novo grupo, o formulário a **limpa** (decisão 18); um aviso discreto sob o campo diz "A categoria foi removida: não pertence ao novo grupo." e some ao editar a categoria. Se está (mesmo id vinculado aos dois grupos), mantém.
- **Edição:** a categoria atual **inativa** continua como opção enquanto escolhida (`"Nome (inativa)"`), como o `CategoryField` fazia (Inventory 08 §9.3). Uma categoria **desvinculada** do grupo do insumo desde então não aparece na lista; se o insumo a mantém (a API aceita o par original ao salvar só outros campos, porque só valida quando um dos dois muda), o campo a mostra como opção atual com "(fora do grupo)". Trocar para outra e voltar não a oferece mais.
- Sem "Nova categoria" e sem "Usar categorias sugeridas" (D8; decisão 17). `useSuggestedCategories`, `CategoryField` e o modo sugestão do `CategoryFormDialog` saem.

### 8.2. Erros da API — `useCreateItem`, `useUpdateItem`

| Código | Campo | Texto e efeito |
|--------|-------|----------------|
| `CATEGORY_NOT_IN_GROUP` `422` | `categoryId` | A mensagem da API no campo Categoria; invalida o detalhe do grupo (o vínculo mudou no meio) |
| `GROUP_NOT_FOUND` `404` | `groupId` | A mensagem da API no campo Grupo; invalida `groupOptions` |
| `CATEGORY_NOT_FOUND` / `CATEGORY_INACTIVE` | `categoryId` | Como hoje; invalida o detalhe do grupo em vez de `categoryOptions` |
| `SEMI_PREPARED_MANAGED_BY_RECIPE` `409` | `groupId` ou `categoryId` | Já tratado (recarrega o insumo e mostra travado, D9) |

`TOP_LEVEL` do `useCreateItem` ganha `group_id: 'groupId'` e `ITEM_FORM_FIELD_ORDER` ganha `'groupId'` **antes** de `'categoryId'`.

### 8.3. Bloqueio sem grupo — `AddItemView.vue`

O `noCategories` (empresa sem categoria ativa) vira `noGroups` (`useGroupOptions` com sucesso e lista vazia): o formulário fica desabilitado com o alerta "Cadastre um grupo para criar insumos." e, para o admin, o link "Ir para Grupos" (`GROUPS_ROUTE_NAME`); estoquista e cozinheiro veem só o texto "Peça a um administrador para cadastrar um grupo." (cozinheiro não cadastra insumo, a rota já o barra). Sem grupo nenhum **não pode haver insumo**; o banco continua com o grupo Produção só depois da primeira ficha.

### 8.4. Detalhe do insumo — `ItemDetailView.vue`

- Cabeçalho (`supportLine`): `Grupo · Categoria · SKU` (categoria nula some; inativa com "(inativa)"). Ex.: "Carnes e Aves · Bovinos · SKU CAR-001".
- Cozinheiro: `unidade · grupo · categoria · Produzido/Comprado`, com a categoria omitida quando nula.
- **Insumo produzido:** grupo e categoria vêm da ficha (Inventory 47 decisão 10): a edição os mostra **travados** (`readonly` como o nome, `name-locked`), com a nota "Definido pela ficha técnica."; o payload nunca os leva.
- Histórico: `HistoryContext` ganha `groupName(id)` (das opções de grupo, depois do grupo do insumo) e `history.ts` trata `group_id` (`FIELD_ORDER` antes de `category_id`): "Grupo: A → B", ou "Grupo alterado" se o nome não é conhecido. `category_id` com `null`: "Categoria: Bovinos → sem categoria" (e "sem categoria → Bovinos"); hoje só mostra quando os dois nomes existem.

---

## 9. Importação — `ImportItemsView.vue`, `import-service.ts`, `useItemImport.ts`

Segue a Inventory 47 §4.5 e §6.7; sem frame (pergunta 2).

- **Campos mapeáveis:** acrescenta `group` ("Grupo", obrigatório, antes de "Categoria"); `category` ("Categoria") deixa de ser obrigatória. Os rótulos reconhecidos no cabeçalho da planilha incluem "Grupo".
- **Tabela da prévia:** coluna "Grupo" antes de "Categoria"; "Na planilha: X" abaixo quando `original_group` / `original_category` existir (nome diferente do cadastrado).
- **Sem criação:** saem `category_action`, `can_manage_category`, os botões "Criar categoria" e "Reativar categoria", `proposeCategory`, `needsCategoryReview` e o `CategoryFormDialog` da tela. O `rowSchema` perde os dois campos.
- **Textos das linhas com erro** vêm da API (Inventory 47 §6.7, por exemplo "Cadastre o grupo «X» em Grupos para importar este insumo."). Para a linha com erro de grupo ou categoria, a tela mostra um **link "Abrir Grupos"** (`GROUPS_ROUTE_NAME`, nova aba) para o admin e nada para os demais (o estoquista pode importar, mas não gerencia grupos).
- O botão "Reanalisar" aparece como hoje (`mappingChanged` ou colunas faltando); sai a condição de `needsCategoryReview`. Depois de cadastrar o grupo em outra aba, o usuário volta e usa "Reanalisar".
- **Modelo da planilha** (download): vem da API (Inventory 47 §6.7), que já traz a coluna "Grupo". Nada a gerar no frontend.
- **`IMPORTACAO.md`:** troca "Categoria obrigatória, criada ou reativada na importação" por "Grupo obrigatório; categoria opcional e já vinculada ao grupo; a importação não cria grupo nem categoria".

---

## 10. Decisões e perguntas desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Filtro de grupos de **seleção múltipla** (Alternativa A), `grupo` repetível na URL | Escolha do desenho (`2034:1643`); a API aceita `group_id` repetido (Inventory 47 §4.3) e o atalho "Ver insumos" da 48 já usa `?grupo=` |
| D2 | Os cards acompanham **só** `kind` e os grupos; "Filtrado" e a borda só com grupo no filtro | O contrato aprovado (Inventory 47 §4.4, decisão 13) só conhece esses dois. Os frames `2039:1954/2321/2780` recalculam também com busca, nível, categoria e revenda; isso exigiria Revisão na 47 (backend) e uma regra de custo (`GET /items/summary` com cinco filtros). **Pergunta 1** |
| D3 | As contagens do filtro vêm de `GET /groups?page_size=100`, não de `GET /groups/options` | `options` não traz `item_count`; são no máximo 11 grupos, uma página. A contagem é a da empresa (ativos e inativos, Inventory 46 §4), como no desenho |
| D4 | Visão "Produzidos": sem filtro de grupos; as categorias do filtro são as do grupo Produção; sai `SEMI_PREPARED_CATEGORY_NAME` | Todo produzido está no grupo de sistema (Inventory 47 decisão 10); filtrar grupo ali é sem efeito. O filtro por nome "Semi-preparados" não vale mais depois da Tech-spec 20 (categoria da sub-receita) |
| D5 | Insumo sem categoria mostra "Sem categoria" atenuado | Sem desenho; a coluna não pode ficar vazia e o texto não induz erro |
| D6 | Cadastro/edição: "Grupo", "Categoria" e "Unidade" na mesma linha, na ordem da decisão 18 | Sem frame; o menor desvio da tela atual. **Pergunta 2** |
| D7 | O cozinheiro e o aparelho veem o grupo | A categoria agora é opcional; sem o grupo a linha pode ficar sem classificação alguma |
| D8 | Nada de criar categoria no formulário do insumo | A categoria só existe vinculada a grupo (decisão 18) e o vínculo é gestão do admin, no detalhe do grupo (Inventory 48). Sai "Nova categoria" |
| D9 | Produzido: grupo e categoria travados na edição | Inventory 47 decisão 10 (`409 SEMI_PREPARED_MANAGED_BY_RECIPE`) |
| D10 | Trocar os grupos mantém a categoria se ainda for opção; senão a limpa; um `?grupo=` inexistente sai da URL | Uma regra só, que cobre os atalhos e os links antigos |
| D11 | Uma categoria vinculada a dois grupos aparece sob cada um no filtro, com o mesmo `id` | A categoria é uma só (Inventory 46); o grupo é só a moldura da lista |
| D12 | Sem grupo cadastrado, "Novo Insumo" abre o formulário bloqueado, com o caminho para Grupos | O botão não some (a regra "sem categoria" de hoje também não escondia) e o motivo fica explicado |
| D13 | A importação não ganha botão para cadastrar grupo ou categoria; só o link "Abrir Grupos" | Decisão 12: a importação não cria nem reativa |

**Perguntas ao usuário (respondidas em 2026-12-12: aprovadas as recomendações):**

1. **Cards recalculando com busca, nível, categoria e revenda** (frames `2039:1954`, `2039:2321`, `2039:2780`) ou só com o grupo (contrato aprovado)? *Recomendo só grupo* (D2): o contrato e a decisão 13 já estão aprovados, e os cards seguem o "estado do estoque no recorte do grupo", enquanto a busca e o nível são consulta da tabela. Se você quiser o desenho, é uma Revisão da Inventory 47 (backend: o resumo aceita busca, nível, categoria e revenda) e uma nota nesta spec.
2. **Cadastro, edição e importação não têm frame com grupo.** Posso seguir a proposta do §8 e §9 (Grupo antes de Categoria; "Sem categoria"; "Opcional"; sem "Nova categoria")? *Recomendo seguir*, e o design confirma na verificação no navegador; se preferir, peço o desenho antes de implementar.

---

## 11. Ações, acessibilidade e stories

- **Escritas e papéis:** inalterados. Cadastro e edição: admin e estoquista (como hoje). Cozinheiro só lê.
- **Acessibilidade:** o filtro de grupos com `aria-multiselectable`, caixas com rótulo, contagem lida ("Carnes e Aves, 42 insumos"); o selo "Filtrado" com texto (não só cor/ícone); borda de card com contraste do `design tokens`; campo "Categoria" desabilitado com `aria-describedby` do texto "Escolha o grupo primeiro".
- **Stories:** `InventoryView` (grupos aplicados, vazio com filtro, categorias agrupadas), `AddItemView` (um grupo; vários; sem grupo; categoria limpa pela troca), `ImportItemsView` (linha com erro de grupo), `GroupFilterSelect`.

---

## 12. Ajustes em outras specs

- **Inventory 47 §8** (nota de aplicação): zod do insumo, do cozinheiro e do aparelho, filtro repetido, histórico, importação e coluna de categoria vazia estão neste documento.
- **Inventory 48 §12:** a 49 usa `useGroupOptions`, `useGroup` e `GROUPS_ROUTE_NAME` e lê `?grupo=`; **e ela** reescreve o bloco de categoria da importação, como a 48 §11.7 anuncia.
- **Inventory 05, 07, 08, 13, 25, 26, 41, 43 (concluídas):** nota de revisão em cada uma ("categoria obrigatória do insumo foi substituída por grupo obrigatório e categoria opcional, Inventory 49").
- **Inventory 06 (concluída):** já cita a 48; o "Usar categorias sugeridas" da 06 e da 07 sai com esta spec (decisão 17).
- **`.agent/docs/inventory/CHANGELOG.md` e `SUMMARY.md`:** na implementação.

---

## 13. Critérios de aceite

- [x] A Visão Geral tem o filtro de grupos (múltipla escolha, contagens, "Todos os grupos"), com `?grupo=` repetido na URL, preservado no F5 e em link; some em "Produzidos".
- [x] A categoria do filtro depende dos grupos (opções agrupadas sob o nome do grupo), e trocar o grupo mantém ou limpa a categoria conforme D10.
- [x] Os cards seguem o recorte de grupo, com o selo "Filtrado" e a borda só quando há grupo; "Categorias ativas" conta as vinculadas aos grupos.
- [x] A tabela mostra "Grupo"; categoria nula aparece como "Sem categoria"; o cozinheiro vê Nome, Unidade, Grupo e Categoria.
- [x] Os atalhos "Ver insumos" da Inventory 48 (`?grupo=`, `?categoria=`) abrem a Visão Geral filtrada.
- [x] O cadastro exige o grupo, a categoria é opcional e só lista as do grupo; um grupo escolhe sozinho; trocar o grupo limpa a categoria que não pertence.
- [x] A edição troca grupo e categoria (inclusive limpar); o produzido os mostra travados.
- [x] `CATEGORY_NOT_IN_GROUP`, `GROUP_NOT_FOUND` e `SEMI_PREPARED_MANAGED_BY_RECIPE` aparecem no campo certo.
- [x] Sem grupo na empresa, "Novo Insumo" abre o formulário bloqueado com o caminho para Grupos.
- [x] O histórico mostra a troca de grupo e de categoria (inclusive para "sem categoria").
- [x] A importação reconhece a coluna "Grupo", mostra a prévia com grupo e categoria, usa os textos da API e não cria nem reativa categoria; sem "Criar categoria".
- [x] O detalhe, o cozinheiro e o aparelho abrem com `category` nulo e `group`.
- [x] `grep` não acha `CategoryField`, `useSuggestedCategories`, `suggestedName` nem `SEMI_PREPARED_CATEGORY_NAME` em `src/`.
- [x] Stories do §11 escritas (axe do Storybook não verificado: ver Revisão 1, item 7).
- [x] Verificação no navegador, com a API simulada (skill `verify`; sem a API real, Revisão 1 item 7) com admin, estoquista e cozinheiro: filtros, cards, cadastro, edição, produzido travado, importação, atalhos da 48. Compara os frames `2034:*` e `2039:*` (skill `design`).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` verdes, uma vez, depois da última mudança; `python3 .agent/tools/check_harness.py` sem achados (README da feature).

---

## 14. Casos de teste

### `filters.schema` e `useInventoryFilters.test.ts`
1. `?grupo=a&grupo=b` lê dois ids; um id inválido é descartado; duplicado cai; acima de 10, os 10 primeiros.
2. `toInventoryQuery` (hoje `Record<string, string>`; passa a aceitar `string[]` em `grupo`) escreve `grupo` repetido, em ordem estável; sem grupo, sem parâmetro.
3. `setGroups` volta à página 1; mantém a categoria que continua opção e limpa a que sumiu.
4. `setKind('semi_prepared')` limpa `grupo`; voltar não os restaura.
5. `clear` limpa os grupos e mantém o `kind`.
6. Um `?grupo=` fora das opções é removido da URL depois que as opções carregam.

### Serviço (`service.test.ts` ou o existente)
7. `listItems` e `getSummary` mandam `group_id=a&group_id=b` (formato repetido, não `group_id[]`); sem grupo, sem parâmetro.
8. `createItem` manda `group_id` e `category_id: null`; `updateItem` manda `category_id: null` para limpar.

### Schemas (`item.schema.test.ts`, `item-form.schema.test.ts`, `item-edit.schema.test.ts`)
9. Lista, detalhe, cozinheiro e aparelho aceitam `category: null` e exigem `group`.
10. Formulário: sem `groupId` → "Escolha o grupo."; sem `categoryId` passa.
11. `itemEditValues` com categoria nula dá `categoryId: null`.
12. Payload: troca de grupo, limpar categoria (`null`) e nada mudou (`{}`); produzido não leva os dois campos.

### `GroupFilterSelect.test.ts`
13. "Todos os grupos" marcado sem seleção; escolher um grupo o desmarca; "Todos os grupos" limpa.
14. Marcar todos os grupos vira "nenhum filtro".
15. Gatilho mostra "Todos os grupos", o nome ou "N grupos"; contagens à direita; teclado e `aria-multiselectable`.

### `InventoryFilters`, `InventorySummaryCards`, `InventoryItemsTable`, `InventoryView.test.ts`
16. Categoria dependente: sem grupo, lista plana; com grupos, opções sob o nome do grupo; categoria em dois grupos aparece nos dois com o mesmo id.
17. Em "Produzidos" o filtro de grupos não aparece e as categorias são as do grupo de sistema.
18. Cards: com grupo, selo "Filtrado" e borda e o pedido leva `group_id`; sem grupo, nada disso; busca e nível não refazem o resumo.
19. Tabela: coluna "Grupo"; categoria nula "Sem categoria"; inativa com "(inativa)"; cozinheiro com Grupo e Categoria.
20. Estado vazio com filtro: "Limpar filtros" limpa grupos e mantém o `kind`.
21. Atalho `?grupo=x&categoria=y` carrega o filtro e a lista pedida.

### `ItemGroupFields.test.ts` e `AddItemView.test.ts`
22. Um grupo só: vem escolhido; vários: pede escolha.
23. Categoria lista só as ativas do grupo, com "Sem categoria"; desabilitada sem grupo.
24. Trocar o grupo limpa a categoria incompatível e mostra o aviso; mantém a compatível.
25. Edição: categoria inativa atual continua opção "(inativa)"; categoria fora do grupo aparece como "(fora do grupo)" só enquanto escolhida.
26. Grupo sem categorias: texto de apoio; link para o admin e sem link para o estoquista.
27. Sem grupo na empresa: formulário bloqueado, link só para o admin.

### `useCreateItem.test.ts`, `useUpdateItem`
28. `CATEGORY_NOT_IN_GROUP` no campo `categoryId` e invalida o detalhe do grupo.
29. `GROUP_NOT_FOUND` no campo `groupId` e invalida `groupOptions`.
30. `SEMI_PREPARED_MANAGED_BY_RECIPE` recarrega o insumo.
31. `group_id` mapeia para o campo `groupId`; a ordem de foco põe `groupId` antes de `categoryId`.

### `ItemDetailView.test.ts` e `history`
32. Cabeçalho com grupo e categoria; categoria nula some; cozinheiro com grupo.
33. Produzido: grupo e categoria somente leitura com a nota.
34. Histórico: "Grupo: A → B"; "Categoria: Bovinos → sem categoria"; `group_id` com nome desconhecido → "Grupo alterado".

### `ImportItemsView.test.ts`, `useItemImport`, `import-service`
35. A prévia lê `original_group` e a falta de `category_action`/`can_manage_category`.
36. Coluna "Grupo" no mapeamento e na tabela, obrigatória; "Categoria" opcional.
37. Linha com erro de grupo mostra o texto da API e "Abrir Grupos" só para o admin.
38. Não há "Criar categoria" nem "Reativar categoria" na tela.

### Aparelho (`DeviceItemsView.test.ts`)
39. Item com `category: null` e `group` renderiza sem quebrar; o filtro de categoria continua funcionando.

### Remoções
40. `CategoryFormDialog.test.ts` perde o caso de modo sugestão; o resto passa.
