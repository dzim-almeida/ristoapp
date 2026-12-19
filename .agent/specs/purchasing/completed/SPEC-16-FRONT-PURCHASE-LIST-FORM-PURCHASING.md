# Purchasing 16 — Nova lista e Editar lista: salvar, inativar e excluir (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 15 de frontend](./SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) (rotas `listas`, `PurchaseListItemsTable`, textos do calendário, `usePurchaseList`); [Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (service e schemas); [Purchasing 06](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (`PurchaseItemSearchField`, `useLeaveGuard`, `useNotice`); backend [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) (`POST`, `PATCH`, `DELETE /purchase-lists`) |
| Bloqueia     | — |
| Referência   | Decisões 1, 2 e 3 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4 (decisões leves 6, 7 e 9); [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-01. Frame **Listas de compra 03 · Editar lista** (`2149:2600`). **Sem frame:** Nova lista, diálogos de excluir, inativar e sair sem salvar, estados (§9.6) |


> **Revisão 1 (2026-12-19):** (pedido do usuário) os dias da semana ficam ao lado de "Frequência" e "Começa em" numa linha abaixo; em lista nova "Começa em" acompanha o primeiro dia dos dias escolhidos até ser digitado; o cabeçalho "Insumos da lista" vem antes da busca; **a D4 muda:** a busca passa a trazer a última compra (`last_purchase`: quantidade, preço e data), então o insumo incluído mostra "6 kg · 18/12" (ou "Sem compras ainda") em vez de "—".

> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), junto com os desenhos mínimos marcados "proposta, a aprovar" que ela traz: valem como especificados. O que o usuário pedir diferente na verificação visual entra como Revisão.

> **Gate:** não verificada contra a pilha real até a Purchasing 10 (backend) estar implementada. Até lá, `axios-mock-adapter` e API simulada no navegador.

> **Desenhos mínimos a aprovar:** a Nova lista (§9.1), os diálogos (§9.5) e os estados (§9.6) são **proposta, a aprovar pelo usuário** (skill `series` §6, item 4). A pergunta **Q-F2** (§11, D3) foi respondida pelo usuário em 2026-12-19: **A** (prévia calculada na tela).

---

## 1. Objetivo

Cadastrar e editar uma **lista de compra** (R-01): nome, descrição, situação (Ativa/Inativa), **quando comprar** (diária, semanal com os dias, quinzenal, mensal com o dia, e a data de início) e os **insumos**, num formulário único com "Salvar lista". Da mesma tela: **inativar** (pela situação, com confirmação) e **excluir** a lista (as compras feitas com ela continuam).

## 2. Escopo

**Dentro do escopo**
- Rotas `/compras/listas/nova` e `/compras/listas/:listId/editar`.
- Um formulário para as duas (`PurchaseListFormView`), com três cartões (Dados da lista, Quando comprar, Insumos da lista) e a barra de ações no fim.
- Busca de insumo para incluir (a da Nova compra), remover insumo, limite de 100, insumo repetido.
- Próximas datas calculadas na tela enquanto se edita (Q-F2 A, resposta do usuário).
- Salvar (`POST` ou `PATCH` com `expected_updated_at` e a lista completa de insumos), inativar com confirmação, excluir com confirmação, sair sem salvar, conflito `PURCHASE_LIST_CHANGED`, erros por campo e por insumo.

**Fora do escopo**
- Reordenar insumos: a ordem é a de inclusão (a API aceita a ordem, mas a tela não oferece arrastar, como a Purchasing 06).
- Quantidade, unidade, embalagem ou fornecedor por insumo: a lista guarda só o insumo (decisão 2 do design).
- Horário, responsável, lembrete, fuso editável: fora (Purchasing 10 D2 e D4).
- Ativar ou inativar direto do detalhe ou da lista, sem o formulário: fora (Purchasing 10 D11: a situação muda no Salvar).

---

## 3. Inventário do Figma

Frame **Listas de compra 03 · Editar lista** (`2149:2600`), lido pelo Figma MCP (`get_metadata`) em 2026-12-19; sem imagem (proxy). **Comparação visual: não verificada contra o frame.**

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Breadcrumb | "Início › Compras › Listas de compra › Hortifrúti da semana › Editar" | "… › Listas de compra › Lista de compra › Editar" (título estático) |
| Voltar | "Voltar para a lista" | Igual (para o detalhe); na Nova lista, "Voltar para Listas de compra" |
| Título | "Editar lista"; "Hortifrúti da semana · Atualizada por Marina Lopes em 15/12/2026 às 10:12" | Igual; Nova lista: `h1` "Nova lista", sem a linha (decisão do `LINKS.md`, "Sem frame") |
| Cartão "Dados da lista" | `BaseSectionHeader` (prancheta); "Nome da lista *" (`BaseInput`, 2/3 da largura) e "Situação" (`BaseSelect` "Ativa", 1/3); "Descrição (opcional)" (`BaseTextarea`) | Igual; contador `N/500` na descrição; na Nova lista, sem "Situação" (§9.1) |
| Cartão "Quando comprar" | `BaseSectionHeader` (calendário); "Frequência *" (`BaseSegmentedControl` Diária · Semanal · Quinzenal · Mensal); "Começa em" (`BaseInput` com ícone de calendário, "07/12/2026"); "Dias da semana *" (`BaseChipGroup` Seg … Dom); `Repeat` "Próxima compra: hoje, sáb 19/12 · depois seg 21/12" | Igual; "Dia do mês *" na mensal (sem frame, §9.3) |
| Cartão "Insumos da lista" | `BaseSectionHeader` (lista) + selo "9 insumos"; busca "Buscar insumo por nome para adicionar à lista"; tabela INSUMO · FORNECEDOR · ÚLTIMA COMPRA · PREÇO DE REFERÊNCIA · lixeira; rodapé "9 insumos" + a dica da quantidade | `PurchaseListItemsTable` com `removable` (Purchasing 15 §9.5) e `PurchaseItemSearchField` |
| Barra de ações (fixa) | "Excluir lista" (lixeira) · "Alterações não salvas" · "Cancelar" (secundário) · "Salvar lista" (primário, disquete) | Igual; "Excluir lista" só no Editar |

### 3.1. Campo do frame × campo da API

| Campo do frame | Envio (`CreatePurchaseListRequest` / `UpdatePurchaseListRequest`) | Leitura |
|----------------|-------------------------------------------------------------------|---------|
| Nome da lista | `name` (2 a 120) | `name` |
| Situação | `status` (só `PATCH`) | `status` |
| Descrição | `description` (até 500; vazio → `null`) | `description` |
| Frequência, Dias da semana, Dia do mês | `frequency`, `weekdays` (ISO 1 a 7), `month_day` (1 a 31) | iguais |
| Começa em | `starts_on` (`YYYY-MM-DD`; no `POST`, padrão hoje; no `PATCH`, só se mudou) | `starts_on` |
| "Atualizada por {nome} em {data} às {hora}" | — | `updated_by_name`, `updated_at` |
| **"Próxima compra: …" enquanto edita** | — | **Não há rota de prévia.** O detalhe traz `next_dates` do que está **gravado**; ao mudar a frequência na tela, o valor gravado fica errado. Q-F2 A: a tela calcula (§11, D3) |
| Insumos | `item_ids` (lista completa, 1 a 100, sem repetir; a ordem é a posição) | `items[]` |
| Fornecedor, última compra e referência de um insumo **recém-incluído** | — | Da busca (`PurchaseItemOptionOut`: `suggested_supplier`, `reference_price`); **sem a última compra** (quantidade e data) até salvar |

**Sobras e diferenças do desenho** (a spec vence):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Selo do cabeçalho do cartão diz "6 insumos" no nome da camada e "9 insumos" no texto | Sobra | O número real (`N insumos`) |
| "Começa em" com data no passado (07/12/2026) no Editar | Exemplo real: a data gravada pode estar no passado | Aceita sem mudar; só a **mudança** para antes de hoje é recusada (Purchasing 10 §6.5) |
| Unidades "maço", "cx 4 kg" | Exemplos | Unidades do sistema (Purchasing 15 §3) |
| Topbar desenhado no frame | Casca | `AppHeader` existente |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── route.ts                                   # ALTERAR — 'nova' e ':listId/editar' (§5)
├── constants.ts                               # ALTERAR — opções, textos e ordem dos campos (§8.1)
├── types.ts                                   # ALTERAR — PurchaseListFormValues, PurchaseListFeedback (§7.2)
├── utils.ts                                   # ALTERAR — calendário local, corpo do POST e do PATCH, erros (§8.3)
├── utils.test.ts                              # ALTERAR — casos 1 a 8
├── schemas/
│   ├── purchase-list-form.schema.ts           # CRIAR — o formulário (§7.1)
│   └── purchase-list-form.schema.test.ts      # CRIAR — casos 9 a 13
├── composables/
│   ├── usePurchaseListForm.ts                 # CRIAR — valores, baseline, sujo, insumos (§8.4)
│   ├── usePurchaseListForm.test.ts            # CRIAR — casos 14 a 17
│   ├── useSavePurchaseList.ts                 # CRIAR — salvar, excluir e erros (§8.5)
│   └── useSavePurchaseList.test.ts            # CRIAR — casos 18 a 25
├── components/
│   ├── PurchaseItemSearchField.vue            # ALTERAR — props `placeholder` e `alreadyLabel` (padrões de hoje)
│   ├── PurchaseItemSearchField.test.ts        # ALTERAR — caso 26
│   ├── PurchaseListDataCard.vue               # CRIAR — nome, situação, descrição (§9.2)
│   ├── PurchaseListScheduleCard.vue           # CRIAR — quando comprar (§9.3)
│   ├── PurchaseListScheduleCard.test.ts       # CRIAR — casos 27 a 30
│   ├── PurchaseListItemsCard.vue              # CRIAR — busca e tabela de insumos (§9.4)
│   └── PurchaseListFormBar.vue                # CRIAR — barra de ações (§9.4)
└── views/
    ├── PurchaseListFormView.vue               # CRIAR — a tela (§9.1)
    └── PurchaseListFormView.test.ts           # CRIAR — casos 31 a 40
```

README da feature ganha as linhas novas. `PurchaseListItemsTable.vue` (Purchasing 15) é usado com `removable` e `pendingItemIds`, sem mudança.

Conferido no código (2026-12-19): `PurchaseItemSearchField.vue` tem o placeholder "Buscar insumo por nome para adicionar à compra" e "Já na compra" fixos (linhas 35 e 67): ganham props com esses padrões, sem mudar o uso da Purchasing 06. `useLeaveGuard(isDirty)` libera a saída depois de confirmar (`composables/useLeaveGuard.ts`). `BaseChipGroup` (UI 17) e o modelo de "Começa em" digitado como `dd/mm/aaaa` (o `BaseInput` não tem tipo data) estão em `stock-count/components/ScheduleFields.vue:41-57`, que **não** pode ser importado: o padrão é repetido em `PurchaseListScheduleCard`. Os textos "Sair sem salvar?" e "Recarregar e descartar minhas alterações" já existem em `PurchaseDraftEditor.vue:134,197`. `BaseSegmentedControl` no tom `brand` (Purchasing 05 §9.1).

---

## 5. Rota e navegação

Na rota-pai `listas` da Purchasing 15:

```ts
// before ':listId' (the static segment wins)
{
  path: 'nova',
  name: PURCHASE_LIST_NEW_ROUTE_NAME,
  component: () => import('./views/PurchaseListFormView.vue'),
  meta: { title: 'Nova lista' },
},
// child of the ':listId' parent, next to the detail
{
  path: 'editar',
  name: PURCHASE_LIST_EDIT_ROUTE_NAME,
  component: () => import('./views/PurchaseListFormView.vue'),
  props: true, // listId comes from the parent's param
  meta: { title: 'Editar' },
},
```

- Breadcrumb: "Início › Compras › Listas de compra › Nova lista" e "… › Listas de compra › Lista de compra › Editar".
- Títulos da aba: "Nova lista · RistoApp" e "Editar · RistoApp". `h1`: "Nova lista" e "Editar lista".
- Depois de salvar: `router.replace` para o detalhe (`PURCHASE_LIST_ROUTE_NAME`) com `state.notice` ("Lista de compra salva." ou "Alterações salvas."), liberando o guarda de saída. A resposta vai para o cache `purchasingKeys.purchaseList(id)` (o detalhe não lê de novo).
- Depois de excluir: `router.replace` para `PURCHASE_LISTS_ROUTE_NAME` com `state.notice` "Lista excluída.".
- "Cancelar" e "Voltar": para o detalhe (Editar) ou para a lista de listas (Nova), pelo guarda de saída.

---

## 6. Contrato consumido

| Chamada | Corpo | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `GET /purchasing/purchase-lists/{id}` (Editar) | — | `PurchaseListDetailOut` | `PURCHASE_LIST_NOT_FOUND` |
| `GET /purchasing/purchases/item-options?search=` (busca) | — | `PurchaseItemOptionOut[]` (Purchasing 02) | rede: a busca mostra o erro dela (Purchasing 06 §9.5) |
| `POST /purchasing/purchase-lists` | `name`, `description?`, `frequency`, `weekdays?`, `month_day?`, `starts_on?`, `item_ids` | `201 PurchaseListDetailOut` | `PURCHASE_LIST_NAME_TAKEN` (`name`), `PURCHASE_LIST_LIMIT_REACHED`, `PURCHASE_LIST_STARTS_IN_PAST` (`starts_on`), `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE` (`item_ids.{i}`), `VALIDATION_ERROR` |
| `PATCH /purchasing/purchase-lists/{id}` | `expected_updated_at` + só o que mudou; `item_ids` completo quando os insumos mudaram | `PurchaseListDetailOut` | os de cima (menos o limite), `PURCHASE_LIST_CHANGED`, `PURCHASE_LIST_NOT_FOUND` |
| `DELETE /purchasing/purchase-lists/{id}` | — | `204` | `PURCHASE_LIST_NOT_FOUND` |

- `weekdays` vai só na semanal e `month_day` só na mensal; ao trocar de frequência, o `PATCH` manda `frequency` com o campo da nova (o outro vai `null` quando existia: `weekdays: null` ao sair da semanal, `month_day: null` ao sair da mensal), para o calendário resultante passar na regra do serviço (Purchasing 10 §5).
- Insumo que **já estava** na lista e ficou inativo não recusa o `PATCH` (Purchasing 10 D10); o erro de insumo vale para o que **entra**.

---

## 7. Schemas

### 7.1. `schemas/purchase-list-form.schema.ts`

```ts
export const purchaseListFormSchema = z
  .object({
    name: z.string().trim().min(PURCHASE_LIST_NAME_MIN, NAME_MESSAGE).max(PURCHASE_LIST_NAME_MAX, NAME_MESSAGE),
    description: z.string().max(PURCHASE_LIST_DESCRIPTION_MAX, 'Use no máximo 500 caracteres.'),
    status: purchaseListStatusSchema,
    frequency: purchaseListFrequencySchema,
    weekdays: z.array(z.number().int().min(1).max(7)),
    monthDay: z.number().int().min(1).max(31).nullable(),
    startsOn: z.string().nullable(), // 'YYYY-MM-DD'; null while the typed text is not a real day
    startsOnChanged: z.boolean(), // only a changed date is checked against today (Purchasing 10 §6.5)
    items: z.array(listFormItemSchema).max(PURCHASE_LIST_ITEMS_MAX, 'Limite de 100 insumos por lista.'),
  })
  .superRefine((values, ctx) => {
    // weekly without days -> weekdays: 'Escolha ao menos um dia da semana.'
    // monthly without day -> monthDay: 'Escolha o dia do mês.'
    // startsOn null -> startsOn: 'Informe a data no formato dd/mm/aaaa.'
    // startsOnChanged and startsOn < today (São Paulo) -> startsOn: 'A data de início não pode ser anterior a hoje.'
    // no items -> items: 'Inclua ao menos um insumo.'
  })
```

`NAME_MESSAGE = 'Informe o nome da lista, com 2 a 120 caracteres.'` (mesmo molde da compra). `listFormItemSchema` é o `purchaseListItemSchema` da Purchasing 14 (o insumo como a tabela mostra); um insumo incluído pela busca é montado por `listItemFromOption` (§8.3).

### 7.2. `types.ts` (acréscimos)

`PurchaseListFormValues = z.input<typeof purchaseListFormSchema>`; `PurchaseListFeedback = { alert: string | null; stale: boolean; notFound: boolean; limit: boolean; fields: Record<string, string> }` (campos: `name`, `description`, `weekdays`, `monthDay`, `startsOn`, `items`, `items.{itemId}`).

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const FREQUENCY_OPTIONS = [
  { value: 'daily', label: 'Diária' },
  { value: 'weekly', label: 'Semanal' },
  { value: 'biweekly', label: 'Quinzenal' },
  { value: 'monthly', label: 'Mensal' },
] as const
/** Chips from Monday, as the frame; the value is the ISO weekday. */
export const LIST_WEEKDAY_CHIPS = [1, 2, 3, 4, 5, 6, 7].map((weekday) => ({ value: String(weekday), label: WEEKDAY_SHORT[weekday % 7]! }))
export const MONTH_DAY_OPTIONS = Array.from({ length: 31 }, (_, index) => ({ value: String(index + 1), label: String(index + 1) }))
export const PURCHASE_LIST_STATUS_OPTIONS = [
  { value: 'active', label: 'Ativa' },
  { value: 'inactive', label: 'Inativa' },
] as const
export const PURCHASE_LIST_FORM_FIELD_ORDER = ['name', 'description', 'weekdays', 'monthDay', 'startsOn', 'items'] as const // to focus the first error
export const LIST_TIMEZONE = 'America/Sao_Paulo' // Purchasing 10 D4: the only zone of the lists
export const PURCHASE_LIST_SAVED_NOTICE = 'Lista de compra salva.'
export const PURCHASE_LIST_UPDATED_NOTICE = 'Alterações salvas.'
export const PURCHASE_LIST_DELETED_NOTICE = 'Lista excluída.'
export const PURCHASE_LIST_GONE_NOTICE = 'Esta lista já tinha sido excluída.'
```

### 8.2. Service

Já existe (Purchasing 14): `createPurchaseList`, `updatePurchaseList`, `deletePurchaseList`; `listPurchaseItemOptions` (Purchasing 06) para a busca.

### 8.3. `utils.ts` (acréscimos, funções puras)

```ts
localToday(now: Date, timeZone = LIST_TIMEZONE): string // 'YYYY-MM-DD' in São Paulo (Intl.DateTimeFormat parts)
previewNextDates(calendar, today: string, count = 2): string[]
  // mirror of Purchasing 10 §6.4 (the Contagem rule): daily; weekly on the ISO days; biweekly every 14 days
  // from starts_on; monthly on month_day or the month's last day; never before starts_on; [] when incomplete
listItemFromOption(option: PurchaseItemOption, position: number): PurchaseListItem
  // supplier from suggested_supplier (is_active true, no vendor), supplier_source and reference from the option,
  // last_purchase null, problem null: what the table shows until the save brings the server's reading
toListValues(detail: PurchaseListDetail | null, now: Date): PurchaseListFormValues
  // null (new): status active, weekly with no day, startsOn = today, startsOnChanged false, no items
toCreateListBody(values): CreatePurchaseListBody
toUpdateListBody(values, baseline, expectedUpdatedAt): UpdatePurchaseListBody // only what changed (§6)
countListChanges(values, baseline): number
toListErrors(error: ApiError, sentItemIds: string[]): PurchaseListFeedback // §10
```

`previewNextDates` usa a mesma regra do backend; quando os dois divergirem, vale o do servidor, que o detalhe mostra depois de salvar (D3).

### 8.4. `usePurchaseListForm(detail)`

Como `usePurchaseDraftForm` (Purchasing 06 §8.4): `values` (reativo), `baseline`, `changeCount`, `isDirty`, `addItem(option)` (recusa repetido e acima de 100), `removeItem(itemId)`, `setFrequency(frequency)` (zera `weekdays` fora da semanal e `monthDay` fora da mensal), `setStartsOn(day | null)` (marca `startsOnChanged`), `reseed(detail)` e `discard()`. `pendingItemIds`: insumos incluídos que não estão no `baseline`. `preview`: `previewNextDates` dos valores, com `now` lido uma vez por montagem. Cópia dos valores com função própria, não `structuredClone` (aprendizado `vue-reactive-proxies-break-structuredclone`).

### 8.5. `useSavePurchaseList(listId)`

- `save(values, baseline, expectedUpdatedAt)`: valida (`purchaseListFormSchema`), monta o corpo e chama `createPurchaseList` ou `updatePurchaseList`. Sucesso: `setQueryData(purchaseList(id))`, `invalidateQueries(purchasingKeys.all, refetchType: 'none')`, navega (§5). Erro: `feedback = toListErrors(...)`; foco no primeiro campo com erro (`PURCHASE_LIST_FORM_FIELD_ORDER`).
- `remove()`: `deletePurchaseList`. Sucesso ou `PURCHASE_LIST_NOT_FOUND`: remove do cache, invalida `purchasingKeys.all` e navega para a lista de listas (com o aviso de excluída ou de já excluída). Outro erro: `BaseAlert` no diálogo.
- `saving` e `deleting` desabilitam os botões; uma ação por vez.

---

## 9. Componentes

### 9.1. `PurchaseListFormView.vue`

Props `listId?`. Sem `listId`: Nova lista. Com: carrega pelo `usePurchaseList` e monta o formulário quando chega.

Cabeçalho: "Voltar para a lista" (Editar) ou "Voltar para Listas de compra" (Nova), `size="sm"`, `ArrowLeft`; `h1` "Editar lista" ou "Nova lista"; no Editar, a linha "{nome} · Atualizada por {updated_by_name} em {dd/mm/aaaa} às {hh:mm}" (`formatDateTime`).

Corpo: `<form novalidate>` com `PurchaseListDataCard`, `PurchaseListScheduleCard`, `PurchaseListItemsCard` e `PurchaseListFormBar`. O `BaseAlert` do `feedback.alert` fica acima do primeiro cartão (com "Recarregar e descartar minhas alterações" quando `stale`).

**Nova lista (proposta, a aprovar):** o mesmo formulário, com `h1` "Nova lista", **sem** a linha "Atualizada por…", **sem** o campo "Situação" (a lista nasce Ativa) e **sem** "Excluir lista"; "Começa em" preenchido com hoje; frequência inicial "Semanal" sem dia marcado (o erro só aparece ao salvar); insumos vazios com o estado do §9.6.

### 9.2. `PurchaseListDataCard.vue`

`BaseCard` com `BaseSectionHeader` (`BaseIconTile` `ClipboardList`, "Dados da lista"). Grade `sm:grid-cols-3`: "Nome da lista" (`BaseField required`, `BaseInput`, `maxlength` 120, `sm:col-span-2`) e "Situação" (`BaseSelect` com `PURCHASE_LIST_STATUS_OPTIONS`; só no Editar). "Descrição" (`BaseField` com "(opcional)", `BaseTextarea`, contador `N/500`). Erros vêm por props; `blur` emite para validar o campo.

### 9.3. `PurchaseListScheduleCard.vue`

`BaseCard` com `BaseSectionHeader` (`CalendarDays`, "Quando comprar").
1. Linha 1: "Frequência" (`BaseField required`, `BaseSegmentedControl` `tone="brand"`, `legend` "Frequência", opções `FREQUENCY_OPTIONS`) e "Começa em" (`BaseInput` com `CalendarDays` à esquerda, máscara `##/##/####`, `inputmode="numeric"`, placeholder "dd/mm/aaaa"; o texto vira `YYYY-MM-DD` só quando é um dia real, como `ScheduleFields`).
2. Semanal: "Dias da semana" (`fieldset` com `legend`, `BaseChipGroup` com `LIST_WEEKDAY_CHIPS`, erro abaixo).
3. Mensal (sem frame, proposta): "Dia do mês" (`BaseField required`, `BaseSelect` com `MONTH_DAY_OPTIONS`, placeholder "Escolha o dia", `hint` "Em meses mais curtos, vale o último dia.", `sm:max-w-xs`).
4. Diária e quinzenal: nada além da linha 1 (a quinzenal conta 14 dias a partir de "Começa em").
5. Prévia: `Repeat` + "Próxima compra:" + `nextDatesText({ next_dates: preview, due_today: preview[0] === today })` (Purchasing 15 §8.3). Situação Inativa: "Lista inativa: fora do calendário." (proposta). Calendário incompleto (semanal sem dia, mensal sem dia, data inválida): "Escolha os dias para ver a próxima compra." (proposta).

### 9.4. `PurchaseListItemsCard.vue` e `PurchaseListFormBar.vue`

**Insumos:** `BaseCard` com `PurchaseItemSearchField` (`placeholder` "Buscar insumo por nome para adicionar à lista", `alreadyLabel` "Já na lista", `existingKeys` = ids na lista, `disabled` com 100 insumos e `disabledHint` "Limite de 100 insumos por lista.") e `PurchaseListItemsTable` (`removable`, `pendingItemIds`; a coluna Última compra mostra "—" nos insumos ainda não salvos). Escolher na busca chama `addItem`; a lixeira, `removeItem` (sem confirmação: só sai ao salvar). Erro de insumo da API aparece na linha dele (texto `danger` abaixo do nome) e no `items`.

**Barra** (fixa no fim, como `PurchaseDraftBar`; no celular, fixa no rodapé com botões na largura total): "Excluir lista" (`ghost`, `Trash2`; só no Editar) · "Alterações não salvas" (com `isDirty`) · "Cancelar" (secundário) · "Salvar lista" (primário, `Save`, `loading` ao salvar; desabilitado sem mudança no Editar, com a dica "Nenhuma alteração para salvar" no `title` e para leitores de tela).

### 9.5. Diálogos (**proposta, a aprovar pelo usuário**)

| Diálogo | Quando | Conteúdo |
|---------|--------|----------|
| Inativar | "Salvar lista" com a situação mudada de Ativa para Inativa | `BaseConfirmDialog` `tone="neutral"`, título "Inativar a lista?", texto "A lista sai do calendário e deixa de aparecer como "Para hoje". Os insumos e as compras feitas com ela continuam, e você pode reativá-la depois.", botões "Inativar e salvar" e "Continuar editando". Reativar não pergunta |
| Excluir | "Excluir lista" | `BaseConfirmDialog` `tone="danger"`, título "Excluir a lista {nome}?", texto "A lista e os insumos dela são excluídos. As compras feitas com ela continuam." (texto do `LINKS.md`), botões "Excluir lista" e "Continuar editando". Alterações não salvas são descartadas sem outra pergunta |
| Sair sem salvar | Sair (voltar, cancelar, menu, outra rota) com `isDirty` | `BaseConfirmDialog` `tone="neutral"`, título "Sair sem salvar?", texto "Há alterações desta lista que ainda não foram salvas. Se sair agora, elas serão perdidas.", botões "Sair sem salvar" e "Continuar editando" (o mesmo da Purchasing 06) |

### 9.6. Estados (**proposta, a aprovar pelo usuário**)

| Estado | Mostra |
|--------|--------|
| Editar: carregando | Esqueletos dos três cartões |
| Editar: `PURCHASE_LIST_NOT_FOUND` ao abrir | O estado "não encontrada" da Purchasing 15 §9.8 |
| Sem insumos | Na tabela, `BaseEmptyState` compacto: título "Nenhum insumo na lista", texto "Busque os insumos que você compra sempre para incluir na lista." |
| Busca sem resultado | O da busca da Purchasing 06 ("Nenhum insumo encontrado") |
| Insumo repetido | Na busca, a opção com "Já na lista" e desabilitada |
| Limite de 100 insumos | Busca desabilitada com a dica |
| Nome repetido | Erro no campo "Nome da lista" com a mensagem do servidor |
| Limite de listas (Nova) | `BaseAlert` `danger` acima dos cartões com a mensagem do servidor; o formulário fica como está |
| Data no passado | Erro no campo "Começa em" |
| Alteração por outra pessoa | `BaseAlert` `danger` com a mensagem do servidor e "Recarregar e descartar minhas alterações" (relê, refaz o baseline e o formulário) |
| Salvando / excluindo | Botão com `loading`; os outros desabilitados |
| Sem permissão | Guarda de rota → `forbidden` |
| Celular | Cartões em coluna; nome e situação empilhados; tabela em cartões; barra fixa no rodapé |

---

## 10. Ações e erros

| Código | Status | Onde aparece |
|--------|--------|--------------|
| `PURCHASE_LIST_NAME_TAKEN` | 409 (`name`) | Campo "Nome da lista" |
| `PURCHASE_LIST_STARTS_IN_PAST` | 422 (`starts_on`) | Campo "Começa em" |
| `PURCHASE_LIST_LIMIT_REACHED` | 409 | Alerta acima dos cartões (`limit`) |
| `PURCHASE_LIST_CHANGED` | 409 | Alerta com "Recarregar e descartar minhas alterações" (`stale`) |
| `PURCHASE_LIST_NOT_FOUND` | 404 | Salvar ou excluir: volta à lista de listas com "Esta lista já tinha sido excluída." |
| `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE` | 404/409 (`item_ids.{i}`) | Na linha do insumo de índice `i` do corpo enviado (`sentItemIds[i]`) e o alerta "Revise os insumos marcados." |
| `VALIDATION_ERROR` | 422 (`name`, `description`, `weekdays`, `month_day`, `starts_on`, `item_ids`) | No campo correspondente (`month_day` → `monthDay`, `starts_on` → `startsOn`, `item_ids` → `items`) |
| `FORBIDDEN_ROLE`, rede, 5xx | — | Alerta com a mensagem do servidor; o formulário fica como está |

Decisão sempre pelo `code` (`toApiError`).

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Um formulário para Nova e Editar, com Salvar único | Decisão 3 do design (formulário com Dados, Quando comprar e Insumos) e Purchasing 10 D11 (situação no mesmo `PATCH`) |
| D2 | A situação muda no Salvar; inativar pede confirmação, reativar não | Purchasing 10 D11; inativar tira a lista do calendário (efeito que a pessoa pode não esperar), reativar não tira nada |
| D3 | **Q-F2 — prévia da próxima compra calculada na tela (A, resposta do usuário em 2026-12-19).** A tela repete a regra do calendário da Purchasing 10 §6.4 (`previewNextDates`, fuso de São Paulo) só para mostrar a prévia enquanto se edita | O frame mostra a prévia no formulário e a API não tem rota de prévia. **Alternativas:** B — mostrar a prévia só do que está gravado (fica errada ao mudar a frequência; na Nova lista, nada); C — rota de prévia na Purchasing 10 (`GET /purchase-lists/preview`, como a Contagem tem), com uma chamada por mudança. A custa uma regra duplicada (pequena, testada com os mesmos casos do backend) e vale só para exibir; quem decide é o servidor, cujo resultado o detalhe mostra depois de salvar |
| D4 | O insumo incluído mostra o fornecedor e a referência da busca e "—" na última compra até salvar | A busca (`PurchaseItemOptionOut`) não traz a quantidade nem a data da última compra; a leitura do servidor chega com a resposta do Salvar. Sem rota nova |
| D5 | `PATCH` só com o que mudou; `item_ids` completo quando a lista de insumos mudou | Contrato da Purchasing 10 §4.4; um insumo já inativo que ficou na lista não recusa o envio (D10 dela) |
| D6 | Erro de insumo pelo índice do corpo enviado | O `field` da API é `item_ids.{i}`; a tela guarda a ordem enviada (`sentItemIds`), como a Purchasing 06 faz com as linhas |
| D7 | Excluir pede confirmação e descarta alterações não salvas | A exclusão é definitiva; as compras ficam (Purchasing 10 D8) |
| D8 | `PurchaseItemSearchField` ganha props de texto em vez de um componente novo | Mesma busca (`item-options`), mesma regra de mínimo de 2 letras; só os textos mudam |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

---

## 13. Critérios de aceite

- [x] Nova lista grava nome, descrição, calendário e insumos (`POST`) e abre o detalhe com "Lista de compra salva."; a lista nasce Ativa.
- [x] Editar lista abre com os valores gravados, a linha "Atualizada por …" e grava só o que mudou (`PATCH` com `expected_updated_at`), abrindo o detalhe com "Alterações salvas.".
- [x] Trocar a frequência mostra só o campo dela (dias, dia do mês) e a prévia "Próxima compra: …" acompanha; dados incompletos pedem os dias.
- [x] Incluir pela busca ("Já na lista" no repetido; limite de 100), remover pela lixeira.
- [x] Inativar pede confirmação; excluir pede confirmação e volta à lista de listas com "Lista excluída."; sair com alterações pergunta.
- [x] Erros do §10 no lugar certo; conflito oferece recarregar.
- [x] Em 390 px: cartões em coluna, barra fixa no rodapé, sem rolagem horizontal.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam; `check_harness.py` sem achados.
- [x] Navegador (skill `verify`) verificado com a pilha real (backend da Purchasing 10 já concluído), em 1280 e 390 px.

## 14. Casos de teste

**`utils.test.ts`**
1. `localToday` em 19/12/2026 01:30 UTC → "2026-12-18" (ainda 18 em São Paulo).
2. `previewNextDates` semanal seg, qua e sáb a partir de sáb 19/12 → `["2026-12-19", "2026-12-21"]`.
3. `previewNextDates` quinzenal a partir de 07/12 em 19/12 → `["2026-12-21", "2027-01-04"]`; mensal dia 31 em fevereiro → o último dia do mês.
4. `previewNextDates` com `starts_on` no futuro nunca devolve data antes dele; incompleto → `[]`.
5. `listItemFromOption`: fornecedor sugerido, origem e referência da busca; `last_purchase` e `problem` nulos.
6. `toCreateListBody`: semanal manda `weekdays` em ordem crescente e sem `month_day`; descrição vazia some.
7. `toUpdateListBody`: só o nome mudou → `expected_updated_at` e `name`; semanal → mensal → `frequency`, `month_day` e `weekdays: null`; `starts_on` só quando mudou; `item_ids` só quando os insumos mudaram.
8. `toListErrors`: `item_ids.1` vai para o segundo id enviado; `month_day` vira `monthDay`; `PURCHASE_LIST_CHANGED` → `stale`; `PURCHASE_LIST_LIMIT_REACHED` → `limit` e alerta.

**`schemas/purchase-list-form.schema.test.ts`**
9. Nome com 1 e com 121 caracteres → a mensagem do nome; descrição com 501 → limite.
10. Semanal sem dia → `weekdays`; mensal sem dia → `monthDay`.
11. `startsOn` nulo (texto inválido) → formato; mudado para ontem → "A data de início não pode ser anterior a hoje."; ontem sem mudar → aceito.
12. Sem insumos → "Inclua ao menos um insumo."; 101 → limite.
13. Valores válidos de cada frequência passam.

**`composables/usePurchaseListForm.test.ts`**
14. Nova: Ativa, semanal sem dia, hoje em "Começa em", sem insumos, `isDirty` falso.
15. `addItem` recusa o repetido e o 101º; `pendingItemIds` traz só os novos.
16. `setFrequency('monthly')` zera os dias; voltar ao valor gravado zera `changeCount`.
17. `reseed` depois de salvar: o novo detalhe vira o baseline e o formulário fica limpo.

**`composables/useSavePurchaseList.test.ts`**
18. Nova válida → `POST`, cache do detalhe preenchido, navega para o detalhe com o aviso.
19. Editar → `PATCH` com o corpo do caso 7 e o token; navega com "Alterações salvas.".
20. `PURCHASE_LIST_NAME_TAKEN` → erro no nome; foco no campo.
21. `PURCHASE_LIST_CHANGED` → `stale` com a mensagem do servidor.
22. `ITEM_INACTIVE` em `item_ids.0` → erro na linha do primeiro insumo e o alerta.
23. `PURCHASE_LIST_STARTS_IN_PAST` → erro em "Começa em".
24. `remove` → `DELETE`, navega para a lista de listas com "Lista excluída."; `404` → "Esta lista já tinha sido excluída.".
25. Erro de rede ao salvar mantém o formulário e mostra a mensagem.

**`components/PurchaseItemSearchField.test.ts` (alterar)**
26. Com `placeholder` e `alreadyLabel`, mostra os textos dados; sem eles, os da compra (regressão da Purchasing 06).

**`components/PurchaseListScheduleCard.test.ts`**
27. Semanal mostra os chips Seg a Dom; marcar Seg e Sáb emite `[1, 6]`.
28. Mensal mostra "Dia do mês" com a dica; diária e quinzenal, nem dias nem dia do mês.
29. "Começa em" aceita "21/12/2026" e emite "2026-12-21"; "31/02/2026" emite `null` e mantém o texto.
30. Prévia: "Próxima compra: hoje, sáb 19/12 · depois seg 21/12" (relógio simulado); incompleto: "Escolha os dias para ver a próxima compra."; Inativa: "Lista inativa: fora do calendário.".

**`views/PurchaseListFormView.test.ts`**
31. Nova: `h1` "Nova lista", sem "Situação", sem "Excluir lista", sem a linha "Atualizada por".
32. Editar: `h1` "Editar lista", a linha "{nome} · Atualizada por {nome} em … às …", valores gravados nos campos.
33. Incluir pela busca põe o insumo na tabela com "—" na última compra; a lixeira o remove.
34. Salvar sem mudança no Editar: botão desabilitado com a dica.
35. Mudar a situação para Inativa e salvar abre "Inativar a lista?"; "Inativar e salvar" envia `status: 'inactive'`; "Continuar editando" não envia.
36. "Excluir lista" abre o diálogo com "As compras feitas com ela continuam."; confirmar chama o `DELETE`.
37. Voltar com alterações abre "Sair sem salvar?"; "Sair sem salvar" sai; "Continuar editando" fica.
38. Conflito: "Recarregar e descartar minhas alterações" relê e o formulário volta ao servidor.
39. `PURCHASE_LIST_NOT_FOUND` ao abrir o Editar mostra o estado "não encontrada".
40. Rota: `/compras/listas/nova` e `/compras/listas/{id}/editar` resolvem para os nomes da Purchasing 14, com os breadcrumbs do §5.
