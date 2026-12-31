# Stock-Count 55 — "Nova Contagem": nome, completa ou parcial por grupo de insumo ou por insumos, e responsável de cada cartão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 54](./SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) (Visão Geral, `useResponsibles` com `withCooks`, rótulos dos papéis); [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) (`name` na criação, na corretiva e na tardia); [Stock-Count 52](./SPEC-52-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md) (escopos `all`, `item_groups` e `items`, `cards`, prévia com o responsável); [Stock-Count 53](./SPEC-53-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md) (`/responsibles` com cozinheiros) |
| Bloqueia     | Stock-Count 56 (progresso por cartão) |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **186**, **187**, **188**, **189**, **198**, **199**, **202** (mensagens de limitação, decisão 8), D4 e D8; [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.3 e §2.5; [Stock-Count 37](./SPEC-37-FRONT-COUNT-KIND-STOCK-COUNT.md) (cartões Completa · Parcial e aviso da completa, que continuam). **Sem frame:** design dispensado (decisão 203) |

> **Revisão 2 (2026-12-21) — notas da implementação:** (a) `SelectionSummary` ganhou a prop `chosenGroups` (id e nome dos grupos escolhidos): sem ela a nota "Sem insumo para contar, fica de fora" não saberia quais grupos o usuário marcou. (b) `executionScopeSchema` ganhou `item_groups` e o `ExecutionHeaderCard` o rótulo "Grupos de insumo" para esse escopo. (c) O fixture `GROUP_OPTIONS` virou `ITEM_GROUP_OPTIONS` (três grupos de insumo, o terceiro "Carnes e Aves"), e o `CATEGORIES` fica só para os itens do fixture de busca. (d) Caso 20: a busca do teste é "car" ("Carnes e Aves"), porque o fixture não tem "Laticínios". (e) `CountSettingsFields` marca o texto de ajuda com `data-part="responsible-help"`; `CardResponsiblesSection` usa o valor `null` da opção "Mesmo da contagem" do `BaseSelect`. (f) As stories de `NewCountView` foram reescritas (`Grupos`, `Completa`, `GrandeDemais`, `Insumos`, `Estoquista`, `Tablet`, `Celular`). (g) Verificação no navegador: não feita nesta spec, fica para o fim da série.

> **Revisão (2026-12-31):** sair da Nova Contagem com nome, seleção ou responsáveis alterados pede confirmação ([Stock-Count 66](./SPEC-66-FRONT-LEAVE-GUARD-STOCK-COUNT.md)).

> **Revisão (2026-12-31):** nos textos de tela, "cartão" passa a ser "grupo" (a parte da contagem que alguém mede e envia). Identificadores, códigos `CARD_*`, rotas e contrato não mudam.

---

## 1. Objetivo

1. **"Nova Contagem" é a única forma de abrir contagem** (187). A tela da contagem avulsa vira a tela "Nova Contagem", em `/contagem/nova`.
2. **Nome obrigatório** (188), de 1 a 80 caracteres, sem sugestão, em toda contagem nova: na "Nova Contagem", na contagem corretiva e na tardia do fechamento.
3. **Completa ou parcial** (186, D4): a completa pelos grupos que contam no CMV, como hoje. A parcial tem duas formas: **por grupo de insumo**, com todos os insumos do grupo, e **por insumos**. Saem as abas "Categorias" e "Grupos" (de contagem).
4. **Responsável de cada cartão** (189, 199): a prévia mostra os cartões que a contagem vai ter, um por grupo de insumo. O admin escolhe o responsável de cada um (admin, estoquista ou cozinheiro). Cartão sem escolha fica com o responsável da contagem.
5. **Mensagens de limitação** (decisão 8) nos pontos em que a tela recusa ou restringe (§8.7).

## 2. Escopo

**Dentro do escopo**
- Rota, tela e formulário renomeados de "avulsa" para "nova contagem".
- Campo de nome.
- Parcial com as abas "Grupos de insumo" e "Insumos". Leitura dos grupos de insumo pelo caminho da API (`GET /inventory/groups/options`).
- Seção "Cartões e responsáveis", alimentada pela prévia.
- Corpo novo de `POST /executions` (`name`, `item_group_ids`, `cards`) e da prévia.
- Campo de nome nos diálogos da contagem corretiva e da tardia.
- Remoção do que só a avulsa antiga usava (§3.1, o que a Stock-Count 54 §3.3 deixou para cá).

**Fora do escopo**
- Responsável no cartão do progresso, envio do cartão, finalização e reatribuição do cartão: **Stock-Count 56**.
- Cozinheiro no módulo: **Stock-Count 57**.
- Início da contagem: continua com o responsável da contagem ou o admin (Stock-Count 51 D5), como hoje.
- O selo "Fecha o ciclo" da lista (Stock-Count 32) não muda. A prévia passa a avisar quando a parcial vira fechamento (§8.3), sem mudar a regra (Stock-Count 52 §2).

## 3. Arquivos afetados

Conferidos no código em 2026-12-21 (branch `feat/stock-count-remodel`, depois da Stock-Count 54 aprovada e ainda não implementada). Caminhos relativos a `frontend/src/features/stock-count/`.

### 3.1. Removidos (pergunta P1)

| Arquivo | Por quê |
|---------|---------|
| `composables/useGroupOptions.ts` (e o teste, se houver) | Aba "Grupos" de contagem (a rota da API saiu na Stock-Count 53) |
| `composables/useCategoryOptions.ts` (e o teste, se houver) | Aba "Categorias" (sai, D4 do acordo) |

Saem também, sem apagar arquivo: `listGroupOptions` de `service/overview.ts`, `groupOptionSchema` de `schemas/overview.schema.ts`, `listCategoryOptions` de `service/groups.ts`, o tipo `GroupOption`, as chaves `groupOptions` e `categoryOptions` de `stockCountKeys`, e as fixtures `GROUP_OPTIONS` e `CATEGORIES`.

### 3.2. Renomeados (`git mv`) e alterados

| De | Para | O quê |
|----|------|-------|
| `views/AdHocView.vue` (e `.test.ts`, `.stories.ts`) | `views/NewCountView.vue` | A tela (§8.1) |
| `schemas/ad-hoc-form.schema.ts` (e `.test.ts`) | `schemas/new-count-form.schema.ts` | Nome, escopos novos e cartões (§6.1) |
| `composables/useAdHocForm.ts` | `composables/useNewCountForm.ts` | Formulário com o nome e os cartões (§6.2) |

### 3.3. Criados e alterados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/CountNameField.vue` | criar | Campo do nome (§8.2); usado pela tela e pelos dois diálogos |
| `components/CardResponsiblesSection.vue` | criar | "Cartões e responsáveis" (§8.5) |
| `composables/useItemGroupOptions.ts` | criar | `GET /inventory/groups/options` (§7) |
| `schemas/item-option.schema.ts` | alterar | `itemGroupOptionSchema` (§5); sai `categoryOptionSchema` (e o tipo `CategoryOption`), sem outro uso |
| `schemas/preview.schema.ts` | alterar | `responsible` em cada cartão; `closing` (§5) |
| `schemas/correction-form.schema.ts`, `schemas/late-count-form.schema.ts` | alterar | `name` (§6.1) |
| `service/groups.ts` | alterar | `listItemGroupOptions`; sai `listCategoryOptions` |
| `service/requests.ts` | alterar | `SelectionBody` e `CreateExecutionBody` novos (§6.1) |
| `service/overview.ts`, `schemas/overview.schema.ts` | alterar | Saem `listGroupOptions` e `groupOptionSchema` |
| `constants.ts` | alterar | `AD_HOC_ROUTE_NAME` → `NEW_COUNT_ROUTE_NAME = 'contagem-nova'`; `COUNT_NAME_MAX = 80`; chave `itemGroupOptions`; saem `groupOptions` e `categoryOptions`; mensagens da §8.7 |
| `types.ts` | alterar | `ItemGroupOption`; `NewCountFormValues` no lugar de `AdHocFormValues`; sai `GroupOption` |
| `route.ts` | alterar | `path: 'nova'`, `name: NEW_COUNT_ROUTE_NAME`, `meta.title: 'Nova Contagem'`, componente `NewCountView` |
| `components/SelectionScopeTabs.vue` | alterar | Abas "Grupos de insumo" e "Insumos" (§8.3) |
| `components/SelectionSummary.vue` | alterar | Sem a conta de "insumo em mais de um grupo"; número de cartões; aviso de fechamento (§8.4) |
| `components/CountSettingsFields.vue` | alterar | Textos do responsável da contagem (§8.6) |
| `components/CorrectionDialog.vue`, `components/LateCountDialog.vue` | alterar | `CountNameField` no topo (§8.8) |
| `composables/useCreateExecution.ts` | alterar | Corpo novo e erros novos (§8.7) |
| `composables/useSelectionPreview.ts` | alterar | Tipo do corpo novo |
| `composables/useCreateCorrection.ts`, `composables/useCreateLateCount.ts` | alterar | `name` no corpo; erro de nome (§8.8) |
| `views/StockCountView.vue` | alterar | "Nova contagem" vai para `NEW_COUNT_ROUTE_NAME` |
| `test-support/test-utils.ts`, `route.test.ts` | alterar | Rota `/contagem/nova` |
| `test-support/fixtures/groups.ts` | alterar | `ITEM_GROUP_OPTIONS`; saem `CATEGORIES` e `GROUP_OPTIONS` (de `overview.ts`) |
| `README.md` (da feature) | alterar | "Nova Contagem" no lugar da avulsa; os componentes e composables novos |
| Testes (§12) | criar e alterar | Conforme a tabela |

`grep -rn "AD_HOC_ROUTE_NAME\|AdHocView\|useAdHocForm\|ad-hoc-form\|AdHocForm\|useGroupOptions\|useCategoryOptions\|GROUP_OPTIONS\|CATEGORIES" frontend/src` antes de implementar: todos os usos mudam nesta spec.

**Sem mudança:** `CountKindCards.vue`, `CompleteCountNotice.vue`, `ModalityCards.vue`, `useItemPicker.ts` e `service/groups.ts#searchItems`, `features/inventory`.

## 4. Inventário (sem Figma)

Dispensado (sem Figma nesta série, decisão 203). A tela mantém o layout da avulsa de hoje (frames 19 e 20 da primeira série e Stock-Count 37), com a seção nova de cartões. Textos desta spec.

## 5. Contrato consumido

| Rota | Uso |
|------|-----|
| `GET /inventory/groups/options` | `[{ id, name, is_system }]`, por nome. Qualquer membro da empresa lê (`CurrentContext`, conferido em `inventory/routers/groups.py`) |
| `GET /stock-count/responsibles` | Admin. Com cozinheiros (Stock-Count 53); a tela usa `withCooks` só nos cartões |
| `POST /stock-count/executions/preview` | Corpo: `scope` e `item_group_ids` ou `item_ids`. Resposta com `groups[].responsible` e `closing` |
| `POST /stock-count/executions` | Corpo da §6.1 |
| `POST /stock-count/executions/{id}/corrections`, `POST .../{id}/late-counts` | Corpo de hoje mais `name` |

```ts
// schemas/item-option.schema.ts
/** GroupOptionOut of the inventory (Inventory 48): the item groups for the partial count (decision 186). */
export const itemGroupOptionSchema = z.object({ id: z.uuid(), name: z.string(), is_system: z.boolean() })
```

```ts
// schemas/preview.schema.ts
/** PreviewOut (Stock-Count 52 §4.2): one card per item group, with the default responsible (the caller). */
export const selectionPreviewSchema = z.object({
  item_count: z.number().int(),
  skipped_inactive: z.number().int(),
  groups: z.array(z.object({ id: z.uuid(), name: z.string(), item_count: z.number().int(), responsible: refSchema })),
  too_large: z.boolean(),
  /** The selection covers every countable CMV item: the count will close the cycle (Stock-Count 29). */
  closing: z.boolean(),
})
```

`groups[].id` é o id do **grupo de insumo**, o mesmo que vai em `cards[].item_group_id`.

## 6. Especificação técnica

### 6.1. Schemas do formulário e corpos

```ts
// schemas/new-count-form.schema.ts
export const countNameSchema = z
  .string()
  .trim()
  .min(1, 'Dê um nome à contagem.')
  .max(COUNT_NAME_MAX, `O nome pode ter até ${COUNT_NAME_MAX} caracteres.`)

export const SCOPE_FIELDS = { item_groups: 'itemGroupIds', items: 'itemIds' } as const
const EMPTY_MESSAGES = {
  item_groups: 'Escolha ao menos um grupo de insumo.',
  items: 'Escolha ao menos um insumo.',
} as const

export const newCountFormSchema = z
  .object({
    name: countNameSchema,
    scope: z.enum(['all', 'item_groups', 'items']),
    itemGroupIds: z.array(z.uuid()),
    itemIds: z.array(z.uuid()),
    /** null: the caller (the stockist always counts for themselves). */
    responsibleId: z.uuid().nullable(),
    /** Only the cards the admin changed: item group id → responsible id (decision 199). */
    cardResponsibles: z.record(z.uuid(), z.uuid()),
    modality: modalitySchema,
    instructions: z.string().max(TEXT_MAX, `As instruções podem ter até ${TEXT_MAX} caracteres.`),
  })
  .superRefine(/* as today: only the list of the scope, not empty */)

export interface SelectionBody {
  scope: 'all' | 'item_groups' | 'items'
  item_group_ids?: string[]
  item_ids?: string[]
}

/** The selection of POST /executions/preview and POST /executions. */
export function toSelectionBody(values: Pick<NewCountFormOutput, 'scope' | 'itemGroupIds' | 'itemIds'>): SelectionBody {
  if (values.scope === 'item_groups') return { scope: 'item_groups', item_group_ids: values.itemGroupIds }
  if (values.scope === 'items') return { scope: 'items', item_ids: values.itemIds }
  return { scope: 'all' }
}

/**
 * `cards` of POST /executions: only the cards of this selection whose responsible differs from the
 * count's (D2). Nothing to send: the field is left out.
 */
export function toCardsBody(
  values: Pick<NewCountFormOutput, 'cardResponsibles'>,
  cardIds: readonly string[],
  countResponsibleId: string,
): { item_group_id: string; responsible_id: string }[] | undefined {
  const cards = cardIds
    .filter((id) => values.cardResponsibles[id] !== undefined && values.cardResponsibles[id] !== countResponsibleId)
    .map((id) => ({ item_group_id: id, responsible_id: values.cardResponsibles[id]! }))
  return cards.length > 0 ? cards : undefined
}
```

```ts
// service/requests.ts
export interface CreateExecutionBody extends SelectionBody {
  name: string
  responsible_id: string | null
  modality: 'blind' | 'open' | null
  instructions: string | null
  cards?: { item_group_id: string; responsible_id: string }[]
  start: boolean
}
```

`correctionFormSchema` e `lateCountFormSchema` ganham `name: countNameSchema`, e `toCorrectionBody` e `toLateCountBody` mandam `name`.

### 6.2. `useNewCountForm`

Valores iniciais: `name: ''`, `scope: 'all'` (como hoje), listas vazias, `responsibleId` (o admin; `null` para o estoquista), `cardResponsibles: {}`, `modality: 'blind'`, `instructions: ''`. Como hoje, só a lista do escopo aberto é validada e enviada.

`cardResponsibles` guarda **só as escolhas do admin**. O responsável mostrado em cada cartão é `cardResponsibles[id] ?? responsável da contagem`. Assim, trocar o responsável da contagem leva junto os cartões que o admin não mexeu (D2). Uma escolha de um cartão que saiu da seleção fica guardada e volta se o cartão voltar, mas não vai no corpo (`toCardsBody` filtra pelos cartões da prévia).

### 6.3. `useCreateExecution`

```ts
async function create(values: NewCountFormOutput, start: boolean, asAdmin: boolean, cardIds: readonly string[], selfId: string): Promise<boolean>
```

- Corpo: `{ ...toSelectionBody(values), name: values.name, responsible_id, modality, instructions, cards, start }`, com `cards = asAdmin ? toCardsBody(values, cardIds, values.responsibleId ?? selfId) : undefined`. O estoquista não manda `cards` (Stock-Count 52 §4.3: recusa com 403 se indicar outra pessoa).
- Erros: §8.7. Além de `selectionError`, `responsibleError`, `alert` e `saveFailed`, o composable expõe `nameError` (campo do nome) e `cardsError` (seção dos cartões), limpos a cada envio. A volta para o progresso da contagem nova não muda.

### 6.4. `NewCountView`

- `cardIds` = `previewData.groups.map(g => g.id)`. A prévia é a fonte dos cartões: sem prévia (seleção vazia, completa recusada), não há cartões nem `cards`.
- O botão "Iniciar contagem" continua desligado quando a prévia está vazia, passa do limite ou recusa a completa (`blocked`, como hoje). O nome vazio não desliga o botão: o envio mostra o erro do campo, como os outros campos obrigatórios do app.
- Um `SELECTION_INVALID` com `field = "cards"` pede a prévia de novo (`preview.refetch()`).

## 7. Dados

| Consulta | Chave | Quando |
|----------|-------|--------|
| `useItemGroupOptions()` → `stockCountService.listItemGroupOptions()` | `['stock-count', 'item-groups', 'options']` | Ao abrir a tela; a lista vem inteira (no máximo 11 grupos, Inventory 47) e a busca é local, como a de grupos de hoje |
| `useResponsibles(isAdmin)` | `stockCountKeys.responsibles` | Só o admin: o seletor da contagem (sem cozinheiro) |
| `useResponsibles(isAdmin, { withCooks: true })` | a mesma | Só o admin: os seletores dos cartões. Uma leitura só para as duas formas (Stock-Count 54 §6.5) |
| `useSelectionPreview(selection)` | como hoje | 400 ms depois da última mudança, como hoje |

```ts
// service/groups.ts
  /** The item groups of the company, by name (GET /inventory/groups/options; remodeling decision 186). */
  async listItemGroupOptions(): Promise<ItemGroupOption[]> {
    const { data } = await http.get<unknown>('/inventory/groups/options')
    return itemGroupOptionsEnvelope.parse(data).data
  },
```

Com `const itemGroupOptionsEnvelope = successEnvelope(itemGroupOptionSchema.array())` no topo do arquivo, no lugar de `categoryOptionsEnvelope`.

## 8. Componentes e telas

### 8.1. `NewCountView` (`/contagem/nova`)

- Título **"Nova Contagem"**; subtítulo **"Dê um nome, escolha o que contar e quem conta cada cartão."**
- Ordem das seções: Nome (§8.2) → O que contar (§8.3) → Resumo (§8.4) → Responsável e modalidade (§8.6) → Cartões e responsáveis (§8.5) → botões. No tablet, o resumo continua antes da seleção (frame 20).
- Botões "Cancelar", "Salvar rascunho" e "Iniciar contagem", como hoje. No celular, a barra fixa mostra o total ("N insumos · M cartões").
- O erro de carga do estado vazio de hoje ("Não foi possível carregar as opções") passa a olhar só `useItemGroupOptions`.

### 8.2. `CountNameField`

```vue
<BaseField label="Nome da contagem" :error="error" required data-field="name">
  <BaseInput v-model="name" :maxlength="COUNT_NAME_MAX" placeholder="Ex.: Câmara fria — sexta" :invalid="Boolean(error)" />
</BaseField>
<p class="text-xs text-text-muted">Aparece na lista e em todas as telas da contagem. Até 80 caracteres.</p>
```

Props: `error?: string`. `v-model` de texto. O erro do schema aparece depois do primeiro envio (o padrão da tela). O `maxlength` corta a digitação; o `trim` do schema recusa um nome só de espaços.

### 8.3. "O que contar" (`SelectionScopeTabs`)

- `CountKindCards` e `CompleteCountNotice` sem mudança.
- Parcial: `BaseSegmentedControl` com **"Grupos de insumo"** (`item_groups`) e **"Insumos"** (`items`), nessa ordem. Ao ir de Completa para Parcial, abre em "Grupos de insumo"; ao voltar para Parcial, mantém a última aba escolhida nesta tela (como hoje).
- Ajudas: **"Entram todos os insumos de cada grupo escolhido, contem ou não no CMV."** · **"Busque e escolha os insumos que entram na contagem."**
- Aba "Grupos de insumo": busca local ("Buscar grupo por nome...") e uma lista com caixa de seleção por grupo, por nome. O grupo do sistema (`is_system`) aparece como os outros. Lista vazia: **"Nenhum grupo de insumo cadastrado."** Busca sem resultado: **"Nenhum grupo encontrado."**
- Aba "Insumos": a de hoje.
- Props: saem `categories`, `groups`, `categoryIds` e `groupIds`; entram `itemGroups: ItemGroupOption[]` e o `v-model:item-group-ids`.

### 8.4. `SelectionSummary`

- Rótulo do número: "insumos do CMV" na completa (como hoje); **"insumos"** na parcial.
- Linha nova: **"{M} cartões"** (`preview.groups.length`; "1 cartão").
- Sai a nota "N insumos aparecem em mais de um grupo" (um insumo tem um grupo de insumo só).
- Fica a nota dos inativos que ficam de fora (`skipped_inactive`, escopo `items`).
- Nota nova, tom `info`, quando `closing` e o escopo não é `all`: **"Esta seleção cobre todos os insumos do CMV: a contagem vai fechar o ciclo."**
- Nota nova, tom `amber`, quando um grupo escolhido não virou cartão (escolhido e ausente de `preview.groups`): **"Sem insumo para contar, fica de fora: {nomes, separados por vírgula}."** (198)
- Problemas (borda vermelha, botão desligado): seleção vazia na parcial, **"Nenhum insumo para contar na seleção. Escolha outro grupo ou insumo."**; o resto como hoje.

### 8.5. `CardResponsiblesSection` ("Cartões e responsáveis")

Cabeçalho com `BaseIconTile` (`LayoutGrid`), título **"Cartões e responsáveis"** e subtítulo **"Cada cartão é um grupo de insumo. Quem é responsável mede e envia o cartão."**

Props:

```ts
defineProps<{
  cards: { id: string; name: string; itemCount: number }[]   // from the preview
  /** Item group id → the chosen responsible; missing = the count's (D2). */
  chosen: Record<string, string>
  countResponsible: { id: string; name: string } | null
  /** Admin, stockist and cook, for the admin; null for the stockist (no choice). */
  responsibles: Responsible[] | null
  loading?: boolean
  error?: string
}>()
// emits 'update:chosen'
```

- Uma linha por cartão, na ordem da prévia: nome, "{N} insumos" e, à direita, o seletor.
- **Admin:** `BaseSelect` com a primeira opção **"Mesmo da contagem ({nome})"** (valor `null`, que tira a entrada de `chosen`) e depois cada pessoa, "{nome} ({Administrador|Estoquista|Cozinheiro})" (`RESPONSIBLE_ROLE_LABELS`, Stock-Count 54 Revisão 1).
- **Estoquista:** sem seletor; cada linha mostra **"Você"**, e um texto embaixo: **"Você fica com todos os cartões. Só o administrador distribui os cartões."**
- Sem prévia (seleção vazia ou recusada): o texto **"Os cartões aparecem quando você escolher o que contar."**
- Carregando a prévia: três linhas de esqueleto.
- `error`: texto vermelho embaixo da lista (`role="alert"`, `data-part="cards-error"`).

### 8.6. `CountSettingsFields` (responsável da contagem)

- O seletor continua só com admin e estoquista (`useResponsibles` sem `withCooks`).
- Texto de ajuda do responsável passa a: **"Inicia a contagem e fica com os cartões sem outra escolha. O cozinheiro só pode ser responsável de cartão."** (admin) e **"O estoquista cria a contagem para si."** (estoquista, travado).

### 8.7. Ações e erros

| Código | Onde aparece | Texto |
|--------|--------------|-------|
| Nome vazio ou só espaços (schema) | Campo do nome | "Dê um nome à contagem." |
| Nome com mais de 80 (schema; o `maxlength` já impede) | Campo do nome | "O nome pode ter até 80 caracteres." |
| `VALIDATION_ERROR` com `details[].field = "name"` | Campo do nome | "Dê um nome à contagem, com até 80 caracteres." |
| `COUNT_NO_CMV_GROUPS` | Seleção | `NO_CMV_GROUPS_MESSAGE` (como hoje) |
| `SELECTION_EMPTY` na completa | Seleção | `ALL_ITEMS_EMPTY_MESSAGE` (como hoje) |
| `SELECTION_EMPTY` na parcial | Seleção | "Nenhum insumo para contar na seleção. Escolha outro grupo ou insumo." |
| `SELECTION_TOO_LARGE` | Seleção | Como hoje |
| `SELECTION_INVALID`, `field = "item_group_ids"` | Seleção | "Algum grupo escolhido não existe mais. Atualize a página e escolha de novo." |
| `SELECTION_INVALID`, `field = "item_ids"` | Seleção | "Algum insumo da seleção não existe ou está inativo." |
| `SELECTION_INVALID`, `field = "cards"` | Cartões | "Os cartões mudaram desde a prévia. Confira os responsáveis e tente de novo." (e a prévia é pedida de novo) |
| `CARD_RESPONSIBLE_INVALID` | Cartões | "Escolha um responsável ativo para cada cartão (administrador, estoquista ou cozinheiro)." |
| `CARD_RESPONSIBLE_REQUIRED` | Cartões | "Escolha um responsável para: {nomes de `details`}." |
| `RESPONSIBLE_INVALID` | Responsável da contagem | "Escolha um responsável ativo (administrador ou estoquista)." (como hoje) |
| `EXECUTION_ACTION_FORBIDDEN` | Alerta do topo | "Você não pode fazer esta ação." (como hoje) |
| `CLOSING_ALREADY_OPEN` | Alerta do topo | A mensagem do servidor (como hoje) |
| Outro erro | Alerta "Erro ao salvar" | Como hoje |

### 8.8. Contagem corretiva e tardia

- `CorrectionDialog` e `LateCountDialog`: `CountNameField` como primeiro campo, vazio a cada abertura (sem sugestão, 188). "Criar contagem corretiva" e o botão da tardia só ligam com o nome válido (o `check` do schema, como hoje com os itens).
- `useCreateCorrection` e `useCreateLateCount`: `VALIDATION_ERROR` mostra "Dê um nome à contagem, com até 80 caracteres." no erro do diálogo.
- As duas contagens nascem divididas em cartões, todos com o responsável escolhido no diálogo (Stock-Count 52 §6.3). O diálogo não mostra cartões (D5).

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rota `/contagem/nova` e tela "Nova Contagem", sem redirecionar `/contagem/avulsa` | 187: só existe "Nova Contagem". Link antigo cai na "Página não encontrada", como na Stock-Count 54 D5 |
| D2 | O formulário guarda só os cartões que o admin mudou; os outros seguem o responsável da contagem, e o corpo manda só os diferentes | Stock-Count 52 D2: cartão sem entrada fica com o responsável da contagem. A prévia mostra quem chama como padrão; a tela mostra o responsável escolhido no formulário, que é o que o servidor grava |
| D3 | A parcial abre em "Grupos de insumo" | É a forma da decisão 186; "Insumos" é o caso de exceção (D4 do acordo) |
| D4 | O nome não desliga "Iniciar contagem"; o envio mostra o erro no campo | Padrão das telas do app: campo obrigatório vazio aparece no envio. Desligar o botão sem dizer por quê confunde |
| D5 | Corretiva e tardia sem seção de cartões | O corpo delas não tem `cards` (Stock-Count 52 §6.3); todos os cartões ficam com o responsável escolhido. A troca é pela reatribuição do cartão (Stock-Count 56) |
| D6 | Grupos de insumo pelo caminho da API, sem importar a feature `inventory` | Regra de dependência entre features (`frontend-architecture`), como `searchItems` |
| D7 | Aviso de fechamento na parcial (`closing`) | A parcial que cobre todo o CMV vira fechamento (Stock-Count 52 §2, P4). Sem o aviso, o admin descobre só na lista |

## 10. Ajustes em outras specs e testes existentes

**Notas de revisão a aplicar ao concluir:** [Stock-Count 09](./SPEC-09-FRONT-ROUTINES-AD-HOC-STOCK-COUNT.md) (a avulsa virou "Nova Contagem"), [Stock-Count 37](./SPEC-37-FRONT-COUNT-KIND-STOCK-COUNT.md) (abas da Parcial), [Stock-Count 12](./SPEC-12-FRONT-RESULT-HISTORY-STOCK-COUNT.md) (nome na corretiva) e [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) (nome na tardia).

| Teste | Hoje | Depois |
|-------|------|--------|
| `views/AdHocView.test.ts` → `NewCountView.test.ts` | Abas Insumos, Categorias e Grupos; sem nome | Casos 01 a 14; os casos de categorias e grupos de contagem saem |
| `schemas/ad-hoc-form.schema.test.ts` → `new-count-form.schema.test.ts` | Escopos antigos | Casos 15 a 19 |
| `components/SelectionScopeTabs.test.ts` | Três abas da Parcial | Casos 20 a 22 |
| `components/SelectionSummary.test.ts` | Nota de "mais de um grupo" | Casos 23 a 25 |
| `composables/useCreateExecution.test.ts` | Corpo sem nome | Casos 26 a 29 |
| `components/CorrectionDialog.test.ts`, `components/LateCountDialog.test.ts` | Sem nome | Casos 30 a 32 |
| `schemas/correction-form.schema.test.ts`, `late-count-form.schema.test.ts` | Sem nome | Caso 33 |
| `service/index.test.ts` | `listGroupOptions`, `listCategoryOptions` | Caso 34; os casos removidos saem |
| `route.test.ts` | `/contagem/avulsa` | Caso 35 |
| `schemas/overview.schema.test.ts` | `GROUP_OPTIONS` | O caso de `groupOptionSchema` sai |
| `views/StockCountView.test.ts` | "Nova contagem" para `avulsa` | Espera `/contagem/nova` |

## 11. Critérios de aceite

- [x] `/contagem/nova` abre a "Nova Contagem" para admin e estoquista; `/contagem/avulsa` não existe (caso 35).
- [x] Nome obrigatório de 1 a 80 na "Nova Contagem", na corretiva e na tardia, e enviado no corpo (casos 01, 02, 15, 16, 26, 30 a 33).
- [x] Parcial por grupos de insumo e por insumos; sem categorias nem grupos de contagem (casos 03 a 05, 20 a 22).
- [x] Cartões da prévia com o responsável; o admin escolhe; o corpo manda só os cartões diferentes; o estoquista vê "Você" (casos 06 a 11, 17 a 19, 27).
- [x] As mensagens da §8.7 (casos 12 a 14, 28, 29).
- [x] Nenhum arquivo importa `useGroupOptions`, `useCategoryOptions`, `GroupOption` ou `AD_HOC_ROUTE_NAME`.
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- [ ] Verificação no navegador (skill `verify`) ao fim da série: criar completa e parcial por grupo, com um cartão para um cozinheiro.

## 12. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `views/NewCountView.test.ts` | Enviar sem nome | Erro "Dê um nome à contagem." no campo; nenhuma chamada a `POST /executions` |
| 02 | `views/NewCountView.test.ts` | Nome "  Câmara fria  " e completa | Corpo com `name: 'Câmara fria'` e `scope: 'all'` |
| 03 | `views/NewCountView.test.ts` | Parcial | Abas "Grupos de insumo" e "Insumos", nessa ordem; abre em "Grupos de insumo" |
| 04 | `views/NewCountView.test.ts` | Marcar dois grupos | Prévia com `{ scope: 'item_groups', item_group_ids: [a, b] }` |
| 05 | `views/NewCountView.test.ts` | `GET /inventory/groups/options` falha | Estado "Não foi possível carregar as opções" com "Tentar novamente" |
| 06 | `views/NewCountView.test.ts` | Admin, prévia com dois cartões | Duas linhas com nome, total e o seletor em "Mesmo da contagem ({admin})" |
| 07 | `views/NewCountView.test.ts` | Admin escolhe um cozinheiro para o cartão B e inicia | Corpo com `cards: [{ item_group_id: B, responsible_id: cozinheiro }]` |
| 08 | `views/NewCountView.test.ts` | Admin troca o responsável da contagem para um estoquista | O cartão não mexido mostra "Mesmo da contagem (estoquista)"; o mexido continua com o cozinheiro |
| 09 | `views/NewCountView.test.ts` | Seletor do responsável da contagem | Sem cozinheiros; o dos cartões, com |
| 10 | `views/NewCountView.test.ts` | Estoquista | Cartões com "Você", sem seletor; corpo sem `cards`; texto "Você fica com todos os cartões..." |
| 11 | `views/NewCountView.test.ts` | Seleção vazia | "Os cartões aparecem quando você escolher o que contar." |
| 12 | `views/NewCountView.test.ts` | Grupo escolhido sem insumo contável (fora de `preview.groups`) | Nota "Sem insumo para contar, fica de fora: {nome}." |
| 13 | `views/NewCountView.test.ts` | `422 SELECTION_INVALID` com `field: 'cards'` | Erro nos cartões e nova chamada à prévia |
| 14 | `views/NewCountView.test.ts` | `422 CARD_RESPONSIBLE_INVALID` | Erro nos cartões com o texto da §8.7 |
| 15 | `schemas/new-count-form.schema.test.ts` | Nome "", "   ", 80 e 81 caracteres | Os dois primeiros e o último falham; 80 passa |
| 16 | `schemas/new-count-form.schema.test.ts` | `toSelectionBody` dos três escopos | `{scope:'all'}`, `{scope:'item_groups', item_group_ids}`, `{scope:'items', item_ids}` |
| 17 | `schemas/new-count-form.schema.test.ts` | `toCardsBody` sem escolhas | `undefined` |
| 18 | `schemas/new-count-form.schema.test.ts` | `toCardsBody` com uma escolha igual ao responsável da contagem e outra diferente | Só a diferente |
| 19 | `schemas/new-count-form.schema.test.ts` | `toCardsBody` com escolha de um cartão fora da prévia | Fica de fora |
| 20 | `components/SelectionScopeTabs.test.ts` | Aba "Grupos de insumo", busca "lat" | Só "Laticínios"; marcar emite `update:itemGroupIds` |
| 21 | `components/SelectionScopeTabs.test.ts` | Lista de grupos vazia | "Nenhum grupo de insumo cadastrado." |
| 22 | `components/SelectionScopeTabs.test.ts` | Completa → Parcial → Insumos → Completa → Parcial | Volta em "Insumos" |
| 23 | `components/SelectionSummary.test.ts` | Prévia com 42 insumos e 3 cartões, parcial | "42 insumos" e "3 cartões" |
| 24 | `components/SelectionSummary.test.ts` | `closing: true` na parcial | Nota "Esta seleção cobre todos os insumos do CMV..." |
| 25 | `components/SelectionSummary.test.ts` | Parcial com `item_count: 0` | Problema "Nenhum insumo para contar na seleção..." |
| 26 | `composables/useCreateExecution.test.ts` | `create` do admin | Corpo com `name`, seleção, `responsible_id`, `modality`, `cards` |
| 27 | `composables/useCreateExecution.test.ts` | `create` do estoquista com escolhas guardadas | Sem `cards`, `responsible_id: null`, `modality: null` |
| 28 | `composables/useCreateExecution.test.ts` | `SELECTION_INVALID` com `field: 'item_group_ids'` | `selectionError` "Algum grupo escolhido não existe mais..." |
| 29 | `composables/useCreateExecution.test.ts` | `VALIDATION_ERROR` com `details: [{ field: 'name' }]` | `nameError` com o texto da §8.7 |
| 30 | `components/CorrectionDialog.test.ts` | Abrir | Campo "Nome da contagem" vazio; "Criar contagem corretiva" desligado até o nome |
| 31 | `components/CorrectionDialog.test.ts` | Nome e confirmar | `confirm` com `name` |
| 32 | `components/LateCountDialog.test.ts` | Abrir, sem nome; depois com nome | Botão desligado; com nome, `confirm` com `name` |
| 33 | `schemas/correction-form.schema.test.ts`, `late-count-form.schema.test.ts` | `toCorrectionBody` e `toLateCountBody` | Mandam `name` aparado |
| 34 | `service/index.test.ts` | `listItemGroupOptions` | `GET /inventory/groups/options` validado pelo schema |
| 35 | `route.test.ts` | Rota `contagem-nova` | `path` `nova`, título "Nova Contagem", admin e estoquista; sem `contagem-avulsa` |

## 13. Perguntas antes da aprovação

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | Apagar `useGroupOptions.ts` e `useCategoryOptions.ts` (e os testes, se houver), que o agente não criou (`AGENT.md` §6.2): a aprovação desta spec vale como a confirmação, como na 53 e na 54? | **Sim** |
| P2 | Onde fica a escolha do responsável de cada cartão? | **A: seção "Cartões e responsáveis" na própria tela, alimentada pela prévia (§8.5).** B: um passo seguinte, depois de "Iniciar" (dois cliques a mais e um estado intermediário sem rota). C: só depois de criar, pela reatribuição do cartão no progresso (contraria a 199: "Na tela Nova Contagem, cada cartão tem um responsável") |
| P3 | O nome vazio desliga "Iniciar contagem" ou mostra o erro no envio? | **Mostra o erro no envio (D4).** Alternativa: desligar o botão até o nome, como os diálogos da corretiva e da tardia (onde o botão já liga pelo `check`) |
