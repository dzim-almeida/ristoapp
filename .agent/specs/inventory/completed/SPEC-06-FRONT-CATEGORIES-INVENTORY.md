# Inventory 06 — Tela de categorias

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-08) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 01 (rotas de categoria), Inventory 02 (`item_count`, `CATEGORY_IN_USE`), Inventory 05 (feature e rota-mãe), UI-01 a UI-05, Spec 12 (guarda por papel) |
| Bloqueia     | Inventory 07 (reaproveita o diálogo e as sugeridas) |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 8, 13, 16, 22, 26; sem frame no Figma (decisão 8: tela desenhada pelo agente, no padrão da [Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md)) |

> **Revisão (2026-12-12) — Inventory 49:** o botão "Usar categorias sugeridas" (e o modo sugestão do `CategoryFormDialog`) sai: não há mais categorias obrigatórias no cadastro do insumo (decisão 17 do acordo dos grupos). Ver [Inventory 49](./SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md).

> **Revisão 1 (2026-10-08) — implementação:** (1) Depois de renomear pelo diálogo, a tela avisa "{nome} foi renomeada." (a §9 só define o aviso de criação). (2) O `409 CATEGORY_IN_USE` no `DELETE` usa o título "{nome} tem insumos vinculados" quando a lista ainda mostrava 0 insumos. (3) O estado "Nenhuma categoria cadastrada" só aparece na primeira página sem filtros; numa página além do fim vale "Nenhuma categoria encontrada" até o `replace` para a última página. (4) O `id` do formulário do `CategoryFormDialog` usa `useId()`, porque o diálogo aparece em mais de uma tela (Inventory 07). (5) O erro das sugeridas e o da reativação usam o aviso em tom `danger`, como na Inventory 05.

> **Revisão 2 (2026-10-08) — "Voltar para Estoque" (decisão do usuário):** quando o usuário chega às Categorias vindo do módulo Estoque, o cabeçalho mostra o botão secundário "Voltar para Estoque" (o mesmo do cadastro de insumo), acima de "Módulo de suprimentos". A origem vem de `history.state.back`, que o vue-router grava em cada navegação e que sobrevive ao F5; o botão leva exatamente a essa página, com os filtros da lista. Aberta pelo endereço ou vinda de outro módulo, a tela não mostra o botão. Testes em `CategoriesView.test.ts`.

> **Revisão 3 (2026-10-08) — filtros (decisão do usuário, como a Inventory 05 Revisão 3):** sem o selo "Filtro ativo"; o seletor de status fica destacado quando em uso (`BaseSelect` `highlighted`) e a busca tem o X do design (`BaseInput` `clearable`), que limpa e aplica na hora. O status já começava em "Todos os status". Teste em `categories.test.ts`.

> **Revisão 4 (2026-12-12) — Inventory 48:** a tela de categorias (`/estoque/categorias`) foi substituída pelas telas de grupos; `CategoryFormDialog` e `useSaveCategory` seguem em uso (renomear no detalhe do grupo) e o status da categoria passa a ser alterado no detalhe do grupo. Ver [Inventory 48](./SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md).

---

## 1. Objetivo

Criar a tela **Categorias** em `/estoque/categorias`, só para o admin (decisão 16). Ela tem:

1. **Lista paginada** com busca, filtro de status, quantidade de insumos por categoria e data de criação.
2. **Cadastrar e renomear** num diálogo reutilizável, o mesmo que o "+ Nova categoria" do cadastro de insumo usa (Inventory 07).
3. **Inativar, reativar e excluir.** Uma categoria com insumos não pode ser excluída, e a tela explica o motivo e oferece inativar (decisões 13 e 16).
4. **"Usar categorias sugeridas"** quando a empresa ainda não tem nenhuma (decisão 13).

E o botão **"Categorias"** no cabeçalho da Visão Geral, visível só para o admin.

## 2. Escopo

**Dentro do escopo**
- Rota filha `categorias` em `estoque`, com `roles: ['admin']`.
- View, filtros na URL, tabela, menu da linha, diálogo de categoria e confirmações, no padrão da Equipe (decisão 26).
- `CategoryFormDialog` e `useSuggestedCategories` prontos para o cadastro de insumo usar.
- Botão "Categorias" na Visão Geral (encaixe da Inventory 05 §9.1).

**Fora do escopo**
- O select de categoria do cadastro de insumo: Inventory 07.
- Ordenação por coluna. A ordem é fixa no backend: ativas primeiro, depois por nome (Inventory 01 §4.1).
- Contadores no topo: a tela é simples, e o número de categorias ativas já está na Visão Geral.

---

## 3. Layout (sem Figma, decisão 8)

Mesma grade da tela de Equipe e da Visão Geral:

```
Início › Estoque › Categorias                                   (breadcrumb do MainLayout)

MÓDULO DE SUPRIMENTOS                                     [ + Nova Categoria ]
Categorias de Insumo
Organize os insumos do restaurante. Categorias com insumos
vinculados podem ser inativadas, mas não excluídas.

┌──────────────────────────────────────────────────────────────────┐
│ [🔍 Buscar categoria...          ] [Todos os status ▾]   Exibindo 6 categorias │
├──────────────────────────────────────────────────────────────────┤
│ CATEGORIA            INSUMOS        CRIADA EM               ⋮    │
│ Bebidas                   12        07/10/2026              ⋮    │
│ Descartáveis  INATIVA      0        07/10/2026              ⋮    │
├──────────────────────────────────────────────────────────────────┤
│                                           ‹ 1 2 › (some com 1 página) │
└──────────────────────────────────────────────────────────────────┘
```

| Elemento | Componentes |
|----------|-------------|
| Sobretítulo, título e subtítulo | Os mesmos estilos da Visão Geral (Inventory 05 §3) |
| "+ Nova Categoria" | `BaseButton` primário com `Plus` |
| Barra de filtros | `BaseInput` de busca com o selo "Filtro ativo", `BaseSelect` de status, contador com `aria-live` |
| Tabela | `BaseTable` dentro do cartão, sem borda própria, `rowMuted` nas inativas |
| Menu | `BaseDropdownMenu` com `BaseIconButton` (`EllipsisVertical`) |
| Diálogos | `BaseDialog` (categoria e explicação) e `BaseConfirmDialog` (inativar e excluir) |

A tela é validada pelas stories e pela skill `verify`; não há frame a comparar.

---

## 4. Estrutura de arquivos

```
frontend/src/features/inventory/
├── route.ts                                  # ALTERAR — filha 'categorias' (§5)
├── service.ts                                # ALTERAR — 6 funções de categoria (§8.1)
├── types.ts                                  # ALTERAR
├── constants.ts                              # ALTERAR — chaves, tamanho de página, textos
├── utils.ts                                  # ALTERAR — formatDate, categoriesNoun
├── schemas/
│   ├── category.schema.ts                    # ALTERAR — categorySchema, suggestedSchema, formulário (§7)
│   └── category-filters.schema.ts            # CRIAR — filtros na URL (§7.3)
├── composables/
│   ├── useCategoryFilters.ts                 # CRIAR
│   ├── useCategories.ts                      # CRIAR
│   ├── useSaveCategory.ts                    # CRIAR — cadastro e renomeação (§9.4)
│   ├── useSuggestedCategories.ts             # CRIAR (§9.5)
│   └── useCategoryActions.ts                 # CRIAR — status e exclusão (§10)
├── components/
│   ├── CategoryFormDialog.vue                # CRIAR (§9.4)
│   ├── CategoryFilters.vue                   # CRIAR
│   ├── CategoriesTable.vue                   # CRIAR
│   └── CategoryActionsMenu.vue               # CRIAR
└── views/
    ├── CategoriesView.vue                    # CRIAR (§9.1)
    └── InventoryView.vue                     # ALTERAR — botão "Categorias" para o admin (§9.6)
```

Testes ao lado, como na Inventory 05, mais a story `views/CategoriesView.stories.ts`. Nenhum teste existente quebra. Os testes da Inventory 05 que contam botões do cabeçalho ganham o caso do admin (§14, caso 34).

---

## 5. Rota — `route.ts`

```ts
export const CATEGORIES_ROUTE_NAME = 'estoque-categorias'

// child of 'estoque' (Inventory 05 §5)
{
  path: 'categorias',
  name: CATEGORIES_ROUTE_NAME,
  component: () => import('./views/CategoriesView.vue'),
  meta: { title: 'Categorias', roles: ['admin'] },
}
```

- **Breadcrumb:** "Início › Estoque › Categorias". A aba fica "Categorias · RistoApp", e o item "Estoque" da sidebar continua ativo.
- **Estoquista ou cozinheiro:** a guarda leva à tela de acesso negado (Spec 12). A API também responde `403` às escritas (Inventory 01).

---

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /inventory/categories?page&page_size&search&status` | Tabela | Inventory 01 §4.1 (+ `item_count`, Inventory 02 §4.6) |
| `POST /inventory/categories` | Nova categoria | Inventory 01 §4.3 |
| `POST /inventory/categories/suggested` | Sugeridas | Inventory 01 §4.4 |
| `PATCH /inventory/categories/{id}` | Renomear | Inventory 01 §4.5 |
| `PATCH /inventory/categories/{id}/status` | Inativar e reativar | Inventory 01 §4.6 |
| `DELETE /inventory/categories/{id}` | Excluir | Inventory 01 §4.7 e Inventory 02 §4.6 |

| Código | Onde aparece |
|--------|--------------|
| `409 CATEGORY_ALREADY_EXISTS` | Erro no campo "Nome", com a mensagem da API (ativa ou inativa) |
| `409 CATEGORY_LIMIT_REACHED` | Alerta dentro do diálogo, ou aviso no caso das sugeridas |
| `409 CATEGORY_IN_USE` | Diálogo de explicação (§10.2): um insumo foi vinculado enquanto a tela estava aberta |
| `404 CATEGORY_NOT_FOUND` | Aviso "Esta categoria não existe mais. A lista foi atualizada." e lista invalidada |
| `422 VALIDATION_ERROR` | Erros de campo (`fields`) |
| `403 FORBIDDEN_ROLE` | Mensagem da API: o papel mudou |

---

## 7. Schemas

### 7.1. Resposta — `category.schema.ts`

```ts
export const categorySchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  item_count: z.number().int().nonnegative(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const suggestedCategoriesSchema = z.object({
  created: z.array(categorySchema),
  skipped: z.array(z.string()),
})
```

### 7.2. Formulário — `category.schema.ts`

```ts
export const CATEGORY_NAME_MAX = 80

export const categoryFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Informe o nome da categoria.')
    .max(CATEGORY_NAME_MAX, 'O nome pode ter no máximo 80 caracteres.'),
})
```

O backend também colapsa os espaços internos (Inventory 01 §6.2). O frontend só faz `trim`, e o nome devolvido pela API é o que aparece.

### 7.3. Filtros na URL — `category-filters.schema.ts`

| Filtro | Parâmetro | Valor inválido |
|--------|-----------|----------------|
| Busca | `busca` | Cortada em 80 caracteres |
| Status | `status` (`active`, `inactive`; ausente = todas) | Ignorado |
| Página | `pagina` | `1` |

Mesmo padrão do `filters.schema.ts` da Equipe e da Inventory 05 (`.catch` por campo, primeiro valor de um parâmetro repetido, vazios fora da URL).

Aqui o padrão é **todas**, diferente da lista de insumos (só ativos): segue a API (Inventory 01 §4.1). As inativas vêm atenuadas no fim da lista.

---

## 8. Dados

### 8.1. Serviço — `service.ts`

```ts
listCategories(filters: CategoryFilters): Promise<Paginated<Category>>
createCategory(name: string): Promise<Category>
createSuggestedCategories(): Promise<SuggestedCategories>
renameCategory(categoryId: string, name: string): Promise<Category>
setCategoryStatus(categoryId: string, isActive: boolean): Promise<Category>
deleteCategory(categoryId: string): Promise<void>     // 204
```

Respostas validadas com o envelope (`api-contract` §6), e ids com `encodeURIComponent`.

### 8.2. Consultas

```ts
// constants.ts
export const CATEGORIES_PAGE_SIZE = 20
// inventoryKeys (Inventory 05) gains:
categories: (filters: CategoryFilters) => ['inventory', 'categories', filters] as const,
```

- `useCategories(filters)`: `useQuery` com `keepPreviousData`, e a regra de página além do fim (Inventory 05 §8.2).
- **Toda escrita de categoria** invalida `inventoryKeys.all`. Isso atualiza a lista de categorias, as opções do select, o card "Categorias ativas" e o nome da categoria na lista de insumos.

### 8.3. Filtros — `useCategoryFilters`

O mesmo do `useInventoryFilters`, só com busca, status e página: espera de 300 ms na busca, `replace` e `clear()`.

---

## 9. Componentes

### 9.1. Página — `views/CategoriesView.vue`

Estrutura da `TeamView`:
- cabeçalho com "+ Nova Categoria";
- aviso pós-ação (`BaseAlert` de sucesso, por 6 s);
- cartão com filtros, tabela e paginação;
- `CategoryFormDialog`;
- `BaseConfirmDialog` para inativar e excluir;
- `BaseDialog` de explicação (§10.2).

**Textos do cabeçalho:**
- sobretítulo "MÓDULO DE SUPRIMENTOS";
- `h1` "Categorias de Insumo";
- subtítulo "Organize os insumos do restaurante. Categorias com insumos vinculados podem ser inativadas, mas não excluídas."

### 9.2. Tabela — `CategoriesTable.vue`

| Coluna | Conteúdo |
|--------|----------|
| Categoria | Nome em `font-semibold` (truncado com `title`) e selo "Inativa" (`neutral`) quando inativa |
| Insumos | `item_count` em `tabular-nums`, alinhado à direita |
| Criada em | `created_at` em dd/mm/aaaa (`formatDate`, fuso do navegador), em `text-xs text-text-muted` |
| Ações | `CategoryActionsMenu` |

**Estados vazios:**

| Situação | Título | Descrição | Ações |
|----------|--------|-----------|-------|
| Erro | "Não foi possível carregar as categorias" | Mensagem da API | "Tentar novamente" |
| Com filtro | "Nenhuma categoria encontrada" | "Ajuste a busca ou o filtro." | "Limpar filtros" |
| Empresa sem nenhuma | "Nenhuma categoria cadastrada" | "Comece pelas categorias mais comuns em restaurantes ou crie as suas." | "Usar categorias sugeridas" (primário) e "Nova Categoria" (secundário) |

O "sem nenhuma" vale quando a lista está vazia **sem filtros** na primeira página.

### 9.3. Menu da linha — `CategoryActionsMenu.vue`

"Ações para {nome}":
- "Renomear" (`Pencil`);
- separador;
- "Inativar" (`EyeOff`) ou "Reativar" (`Eye`);
- "Excluir" (`Trash2`).

O menu só pede; a tela decide (§10).

### 9.4. Diálogo — `CategoryFormDialog.vue` e `useSaveCategory`

```ts
const { category = null } = defineProps<{
  /** null = new category; otherwise rename this one. */
  category?: Category | null
}>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ saved: [category: Category, created: boolean] }>()
```

O componente é autônomo: chama o `useSaveCategory()` (mutação de cadastro ou renomeação) e só emite `saved` com a categoria devolvida pela API. Assim a Inventory 07 abre o mesmo diálogo dentro do cadastro de insumo, sem repetir regra.

| Elemento | Detalhe |
|----------|---------|
| Título e ícone | "Nova Categoria" (`Tag`) ou "Renomear Categoria" (`Pencil`); `size="sm"` |
| Campo | `BaseField` "Nome da categoria" (obrigatório) com `BaseInput` `maxlength="80"` e `autocomplete="off"`; no renomear, abre com o nome atual |
| Rodapé | "Cancelar" (secundário) e "Salvar" (primário, com `loading`); o formulário tem `id`, e o "Salvar" é `type="submit" form="..."` (padrão do `EditMemberDialog`) |
| Validação | TanStack Form com `categoryFormSchema` em `onChange` e `onSubmit`; erro exibido depois do blur ou do envio (Specs 10 e 11) |
| `409 CATEGORY_ALREADY_EXISTS` e `422` com `fields.name` | Erro no campo, com a mensagem da API; foco no campo |
| `409 CATEGORY_LIMIT_REACHED`, rede, `5xx` | `BaseAlert` de erro no topo do diálogo |
| `404 CATEGORY_NOT_FOUND` (renomear) | Fecha o diálogo e emite `gone` (D2); quem abriu mostra o aviso de inexistente e invalida a lista |
| Sucesso | Emite `saved(category, created)` e fecha; invalida `inventoryKeys.all` |
| Cada abertura | Recomeça do zero (renomear: nome atual; nova: vazio), sem erros antigos |
| Nome igual ao atual no renomear | Envia mesmo assim: a API responde `200` sem auditoria (Inventory 01 §4.5) |

Emite também `gone: []` no `404` (D2).

### 9.5. Sugeridas — `useSuggestedCategories`

```ts
export function useSuggestedCategories() {
  // mutation POST /categories/suggested; on success invalidates inventoryKeys.all
  // and returns the notice text built by suggestedNotice(result)
}
```

| Resultado | Aviso |
|-----------|-------|
| 6 criadas | "6 categorias sugeridas foram criadas." |
| 4 criadas, 2 já existiam | "4 categorias sugeridas foram criadas. 2 já existiam." |
| 1 criada | "1 categoria sugerida foi criada." |
| Nenhuma criada | "Todas as categorias sugeridas já existem." |
| `409 CATEGORY_LIMIT_REACHED` | Mensagem da API |

A Inventory 07 usa a mesma função no select vazio do cadastro.

### 9.6. Botão "Categorias" na Visão Geral — `InventoryView.vue`

No `div` de ações do cabeçalho (Inventory 05 §9.1), só com `auth.hasRole('admin')`:
- `BaseButton` secundário "Categorias", com o ícone `Tags`;
- navegação por `RouterLink custom` para `CATEGORIES_ROUTE_NAME`, como o "Adicionar Membro" da Equipe;
- antes do botão "Novo Insumo" (Inventory 07).

---

## 10. Ações — `composables/useCategoryActions.ts`

### 10.1. Status

| Ação | Confirmação | Sucesso |
|------|-------------|---------|
| Inativar | `BaseConfirmDialog` tom `danger`: "Inativar {nome}?", corpo "A categoria deixa de aparecer para novos insumos. Os insumos que já a usam continuam com ela.", botão "Inativar" | Aviso "{nome} foi inativada." |
| Reativar | Sem confirmação | Aviso "{nome} foi reativada." |

### 10.2. Exclusão

| Situação | O que a tela faz |
|----------|------------------|
| `item_count = 0` | `BaseConfirmDialog` tom `danger`: "Excluir {nome}?", corpo "A categoria será excluída. Esta ação não pode ser desfeita.", botão "Excluir". Sucesso: aviso "{nome} foi excluída." e foco no título da tabela |
| `item_count > 0` e ativa | Diálogo de explicação (`BaseConfirmDialog`, tom `neutral`): "{nome} tem {N} insumo(s)", corpo "Categorias com insumos vinculados não podem ser excluídas. Inative-a para que não apareça em novos cadastros.", botão "Inativar categoria", que segue o fluxo do §10.1 |
| `item_count > 0` e inativa | `BaseDialog` informativo, com o mesmo título e o corpo "Categorias com insumos vinculados não podem ser excluídas. Ela já está inativa e não aparece em novos cadastros.", e só o botão "Entendi" |
| `409 CATEGORY_IN_USE` ao excluir | Um insumo foi vinculado depois que a lista carregou. A tela troca a confirmação pelo diálogo de explicação, com o texto da API, e invalida a lista |

**Erros comuns às ações:**
- `404`: aviso de inexistente e lista invalidada;
- outros: mensagem da API no diálogo aberto (ou no aviso, no reativar).

Uma ação por vez, com os menus desabilitados enquanto ela roda.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `CategoryFormDialog` autônomo (chama a mutação e emite `saved`) | Reuso no cadastro de insumo sem duplicar validação nem tratamento de erro |
| D2 | Evento `gone` para o `404` ao renomear | A tela que abriu o diálogo decide o aviso e a atualização |
| D3 | "Excluir" sempre no menu; com insumos, um diálogo explica e oferece inativar | Decisões 13 e 16: a tela explica o motivo, e o admin não fica procurando a opção |
| D4 | "Usar categorias sugeridas" só no estado vazio (aqui e no select da Inventory 07) | É a implantação; depois disso, o admin cria as que quiser. Ver pergunta 1 da entrega |
| D5 | Lista mostra todas por padrão | Segue a API; uma tela de manutenção precisa ver as inativas para reativá-las |
| D6 | Sem cards de contagem | O total de ativas já está na Visão Geral; a lista tem o contador |

---

## 12. Ajustes em outras specs

- **Inventory 05:** o cabeçalho ganha o botão "Categorias" (§9.6). Sem nota de revisão, porque a Inventory 05 já deixou o ponto de encaixe (§9.1 e §12 dela).

---

## 13. Critérios de aceite

- [x] `/estoque/categorias` abre para o admin e leva estoquista e cozinheiro ao acesso negado; breadcrumb "Início › Estoque › Categorias", com a sidebar em "Estoque".
- [x] O botão "Categorias" aparece na Visão Geral só para o admin.
- [x] Lista, busca sem acento, filtro de status, paginação e contador funcionam e ficam na URL.
- [x] O diálogo cadastra e renomeia, mostra o `409` de nome repetido no campo e o de limite no alerta.
- [x] Inativar pede confirmação; reativar não; excluir sem insumos confirma e exclui; com insumos, explica e oferece inativar.
- [x] Empresa sem categorias vê o estado vazio com "Usar categorias sugeridas"; o aviso conta criadas e já existentes.
- [x] Toda escrita atualiza a lista, as opções do select e o card "Categorias ativas".
- [x] Story da tela (cheia, vazia e com o diálogo aberto); axe sem violações.
- [x] Verificação no navegador (skill `verify`): os três papéis, sugeridas numa empresa nova, cadastro com nome repetido e exclusão com e sem insumos.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` verdes.

## 14. Casos de teste

### Schemas e utilitários

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `categorySchema` com `item_count`; sem `item_count` | Aceita; recusa |
| 02 | `suggestedCategoriesSchema` com `created` vazio | Aceita |
| 03 | `categoryFormSchema`: `"  Carnes  "`, `""`, `"   "`, 81 caracteres | Aceita como "Carnes"; recusa os três últimos com as mensagens da §7.2 |
| 04 | Filtros da URL: padrão, valores válidos, inválidos, repetidos | Como na §7.3 |
| 05 | `suggestedNotice` dos quatro resultados | Textos da §9.5 |

### Rota

| # | Cenário | Esperado |
|---|---------|----------|
| 06 | Admin em `/estoque/categorias` | Abre a tela; breadcrumb e sidebar como na §5 |
| 07 | Estoquista e cozinheiro | Acesso negado |

### Componentes

| # | Cenário | Esperado |
|---|---------|----------|
| 08 | Linha ativa com 12 insumos | Nome, "12", data dd/mm/aaaa, menu com "Renomear", "Inativar", "Excluir" |
| 09 | Linha inativa | Atenuada, selo "Inativa", menu com "Reativar" |
| 10 | Estados vazios: erro, com filtro, sem nenhuma | Textos e ações da §9.2 |
| 11 | Contador | "Exibindo 1 categoria" / "Exibindo 6 categorias" |

### Diálogo (`CategoryFormDialog`)

| # | Cenário | Esperado |
|---|---------|----------|
| 12 | Nova, digitar "Congelados" e salvar | `POST` com `{ name: "Congelados" }`; `saved(categoria, true)`; fecha; consultas `['inventory']` invalidadas |
| 13 | Renomear abre com o nome atual; salvar "Carnes Bovinas" | `PATCH` com o nome; `saved(categoria, false)` |
| 14 | Salvar vazio | Erro "Informe o nome da categoria." e nenhum envio |
| 15 | `409 CATEGORY_ALREADY_EXISTS` | Mensagem da API no campo, foco nele; diálogo aberto |
| 16 | `409 CATEGORY_LIMIT_REACHED` | `BaseAlert` com a mensagem; diálogo aberto |
| 17 | `404` ao renomear | Emite `gone`; fecha |
| 18 | Fechar e abrir de novo | Campo e erros do zero |
| 19 | Enviando | "Salvar" com `loading`; Enter não envia de novo |

### Ações

| # | Cenário | Esperado |
|---|---------|----------|
| 20 | Inativar e confirmar | `PATCH /status` com `false`; aviso; invalidação |
| 21 | Reativar | `PATCH /status` com `true` sem confirmação; aviso |
| 22 | Excluir com `item_count = 0` e confirmar | `DELETE`; aviso; foco no título da tabela |
| 23 | Excluir com `item_count = 3`, ativa | Diálogo "... tem 3 insumos" com "Inativar categoria"; confirmar inativa; nenhum `DELETE` |
| 24 | Excluir com `item_count = 1`, inativa | Diálogo informativo "... tem 1 insumo" com "Entendi"; nenhuma chamada |
| 25 | `409 CATEGORY_IN_USE` no `DELETE` | Troca para o diálogo de explicação com o texto da API; lista invalidada |
| 26 | `404` em qualquer ação | Aviso de inexistente; lista invalidada |
| 27 | Ação em andamento | Menus desabilitados |
| 28 | Sugeridas no estado vazio | `POST /suggested`; aviso; lista invalidada |
| 29 | Sugeridas com `409 CATEGORY_LIMIT_REACHED` | Mensagem da API no aviso de erro |

### Tela

| # | Cenário | Esperado |
|---|---------|----------|
| 30 | Montada com dados | `h1` "Categorias de Insumo", subtítulo, "+ Nova Categoria", tabela e paginação |
| 31 | "+ Nova Categoria" | Abre o diálogo vazio |
| 32 | Salvar uma nova pelo diálogo | Aviso "{nome} foi criada." |
| 33 | Erro na lista | Mensagem no lugar da tabela e "Tentar novamente" |
| 34 | Visão Geral com admin, estoquista e cozinheiro | Botão "Categorias" só com o admin; leva a `/estoque/categorias` |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).
