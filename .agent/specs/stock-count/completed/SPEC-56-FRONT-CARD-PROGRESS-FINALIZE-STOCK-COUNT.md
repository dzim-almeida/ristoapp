# Stock-Count 56 — Progresso e medição por cartão: responsável, envio do cartão, finalização pelo admin e reatribuição

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 55](./SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md) (contagens nascem com cartões e responsáveis); [Stock-Count 50](./SPEC-50-COOK-CARD-ACCESS-SUBMIT-STOCK-COUNT.md) (medição pelo responsável do cartão, envio do cartão, `CARD_NOT_YOURS`, `CARD_NOT_FOUND`); [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) (finalização do admin, corte na finalização, reatribuição do cartão, cancelar só admin); [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) (campos do cartão) |
| Bloqueia     | Stock-Count 57 (cozinheiro), 58 (conferência e recontagem por cartão) |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **189**, **191**, **192**, **193**, **194**, **196**, **197**, **201**, **204** e decisão 8 (mensagens de limitação); [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.3 e §2.6; resposta Q2 A do usuário na lista de specs (2026-12-21): "Enviar cartão" no fim da medição do cartão e no cartão do progresso. **Sem frame:** design dispensado (decisão 203) |


> **Revisão (2026-12-30):** o `FinalizeDialog` pergunta o último dia de vendas incluído quando o detalhe traz `sales_day`; finalizar confirma o dia mostrado ([Stock-Count 61](./SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md)).

> **Revisão 2 (2026-12-21) — notas da implementação:**
> - `cutText` (`utils/review.ts`) passou a dizer "ao finalizar, hoje (dd/mm/yyyy)" (antes "ao enviar…"), pela decisão 204; o `FinalizeDialog` e a conferência leem o mesmo texto.
> - A faixa "Nenhum cartão desta contagem está com você…" aparece só para o estoquista sem nenhum cartão na contagem em andamento; admin e quem tem cartão não veem faixa de responsável da contagem. A tela de medição passa `measure` à faixa e usa a faixa própria do cartão (§8.8).
> - O `AssignDialog` ficou com o texto "O responsável da contagem a inicia. Os cartões não mudam: atribua cada cartão no próprio cartão." e a opção "Você passa a ser o responsável e a inicia."
> - O cartão do `executionInProgress` (fixture) segue o responsável da contagem (decisão D2 da Stock-Count 52); os testes que precisam de cartões de outras pessoas sobrescrevem `responsible`.
> - "Iniciar contagem" não mudou: o admin que não é o responsável vê o botão desligado com "Assuma a contagem para iniciar." (a API já deixa o admin iniciar; ajuste fica para depois, fora desta spec).
> - No cartão do progresso, "Enviar cartão" com insumos faltando abre o `SubmitPendingDialog` com os nomes de `listExecutionItems(status: 'pending')` do cartão, sem chamar a API; se o servidor ainda recusar com `ITEMS_PENDING`, o mesmo diálogo abre.
> - Na medição, com o cartão do usuário completo no último grupo, "Enviar cartão" é o botão principal e "Voltar ao progresso" fica ao lado.

> **Revisão 3 (2026-12-31), pedido do usuário:** cartão enviado em verde: selo "ENVIADO", barra de progresso e "Enviado por" (no cartão do progresso e a barra na medição). A barra de um cartão não enviado não muda. A D9 separava "ENVIADO" de "CONTADO" pela cor; os dois passam a ser verdes a pedido do usuário, e o texto do selo os distingue.

> **Revisão (2026-12-31):** nos textos de tela, "cartão" passa a ser "grupo" (a parte da contagem que alguém mede e envia). Identificadores, códigos `CARD_*`, rotas e contrato não mudam.

---

## 1. Objetivo

Levar para as telas de **admin e estoquista** o novo jeito de contar:

1. **Cada cartão mostra o responsável** (189) e o estado: pendente, com medições, contado ou **enviado** ("Enviado por {nome} às HH:MM", 192). Cartão antigo sem responsável mostra "Sem responsável gravado" (201).
2. **Quem mede é o responsável do cartão** (189): a tela de medição só deixa gravar o responsável do cartão aberto. Os outros leem.
3. **"Enviar cartão"** (194, Q2 A): no fim da medição do cartão e no próprio cartão do progresso. O cartão enviado fica em só leitura.
4. **"Finalizar contagem" só para o admin** (193), no lugar de "Enviar contagem". Com cartão pendente, o botão fica desligado e diz quais faltam. A finalização é o corte do ciclo (204), e o diálogo explica a rolagem pelo livro.
5. **O admin reatribui ou assume qualquer cartão** (196) e pode enviar o cartão no lugar do responsável. Cartão enviado não é reatribuído: a correção é a recontagem (Stock-Count 58).
6. **Cancelar fica só com o admin** (189, D3 do acordo).

## 2. Escopo

**Dentro do escopo**
- `ExecutionProgressView`, `MeasureView`, `GroupProgressCard`, `ProgressSummary`, `ExecutionStatusBanner`, `ExecutionActions`, `ExecutionRowMenu`/`ExecutionsTable` (cancelar) e o rodapé de envio.
- Diálogos novos: enviar cartão, atribuir cartão e finalizar (no lugar do `SubmitDialog`).
- Serviço e composables do envio e da reatribuição do cartão.
- Schema do cartão em `ExecutionOut.groups`.
- Textos da trilha para os eventos de cartão.
- A leitura de etiquetas recusa item de cartão alheio com uma linha própria.

**Fora do escopo**
- Telas do cozinheiro: **Stock-Count 57**. Nesta spec o cozinheiro continua fora do módulo (a rota `contagem` segue com `admin` e `stockist`).
- Recontagem por cartão, conferência agrupada por cartão e o aviso `recounted_after_cut`: **Stock-Count 58**.
- Escolha do responsável na abertura: **Stock-Count 55**.
- Iniciar a contagem: continua com o responsável da contagem ou o admin, como hoje (Stock-Count 51 D5). O botão "Iniciar contagem" não muda.
- Contagens sem cartão (as antigas por itens ou categorias, ainda abertas): continuam com a regra do responsável da contagem (Stock-Count 50 §4.1). A tela mantém o cartão único "Insumos da contagem" (`ALL_ITEMS_GROUP`) para elas.

## 3. Arquivos afetados

Conferidos no código em 2026-12-21 (branch `feat/stock-count-remodel`, com as Stock-Count 54 e 55 aprovadas e ainda não implementadas). Caminhos relativos a `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/execution-detail.schema.ts` | alterar | `cardSchema` com `responsible`, `submitted_at`, `submitted_by_name` (§5) |
| `types.ts` | alterar | `Card` (no lugar de `GroupProgress`, que vira alias) e `CardState` (§6.1) |
| `utils/cards.ts` (+ `.test.ts`) | criar | Estado do cartão, permissões e textos (§6.1) |
| `utils/index.ts` | alterar | Reexporta `cards` |
| `utils/events.ts` | alterar | Textos de `submitted` e `assigned` com `card`; finalização (§8.9) |
| `service/items.ts` | alterar | `submitCard`, `assignCard`; `submitExecution` passa a se chamar `finalizeExecution` (mesma rota) (§7) |
| `composables/useSubmitCard.ts` (+ `.test.ts`) | criar | Envio do cartão com o diálogo de pendentes (§7) |
| `composables/useAssignCard.ts` (+ `.test.ts`) | criar | Reatribuir e assumir o cartão (§7) |
| `composables/useSubmitExecution.ts` → `composables/useFinalizeExecution.ts` (+ `useFinalizeExecution.test.ts`, novo) | renomear (`git mv`) e alterar | Finalização: `COUNT_NOT_ALL_CARDS_SENT` (§7) |
| `composables/useMeasurementAutosave.ts` | alterar | `CARD_NOT_YOURS` como `NOT_RESPONSIBLE` (§8.8) |
| `composables/useCountLabelReading.ts` | alterar | `CARD_NOT_YOURS` vira linha recusada (§8.8) |
| `components/GroupProgressCard.vue` | alterar | Responsável, estado "Enviado", ações do cartão (§8.2) |
| `components/ProgressSummary.vue` | alterar | "{n} de {m} cartões enviados" (§8.3) |
| `components/ExecutionStatusBanner.vue` | alterar | Faixas por cartão e texto de "aguardando validação" (§8.4) |
| `components/ExecutionActions.vue` | alterar | Cancelar só admin; "Atribuir contagem" (§8.5) |
| `components/ExecutionRowMenu.vue`, `components/ExecutionsTable.vue` | alterar | Cancelar só admin |
| `components/AssignDialog.vue` | alterar | Título e descrição: a contagem, não os cartões (§8.5) |
| `components/SubmitCardDialog.vue` (+ `.test.ts`) | criar | "Enviar o cartão {nome}?" (§8.6) |
| `components/AssignCardDialog.vue` (+ `.test.ts`) | criar | "Atribuir o cartão {nome}" (§8.7) |
| `components/SubmitDialog.vue` → `components/FinalizeDialog.vue` (+ `.test.ts`) | renomear (`git mv`) e alterar | "Finalizar a contagem {código}?" com a rolagem (§8.6) |
| `components/SubmitPendingDialog.vue` | alterar | Título e texto valem para o cartão e para a contagem sem cartão (§8.6) |
| `views/ExecutionProgressView.vue` | alterar | Cartões, rodapé de finalização, diálogos (§8.1) |
| `views/MeasureView.vue` | alterar | Edição pelo responsável do cartão; "Enviar cartão" no fim; faixa do cartão (§8.8) |
| `test-support/fixtures/executions.ts`, `review.ts` | alterar | Cartões com responsável e envio |
| `README.md` (da feature) | alterar | Componentes, composables e `utils/cards` novos; "Enviar contagem" vira "Finalizar" |
| Testes (§12) | criar e alterar | Conforme a tabela |

`grep -rn "SubmitDialog\|useSubmitExecution\|submitExecution\|isResponsible\|primaryDisabled" frontend/src/features/stock-count` antes de implementar.

**Sem mudança:** `route.ts` (a rota de medição continua `execucoes/:executionId/grupos/:groupId`, com o id do cartão), `ReviewView` e `ResultView` (Stock-Count 58), `features/auth`, `shared/`.

## 4. Inventário (sem Figma)

Dispensado (sem Figma nesta série, decisão 203). O cartão do progresso parte do E02n (Stock-Count 32 §10.8); os diálogos seguem o `SubmitDialog` de hoje. Textos desta spec.

## 5. Contrato consumido

| Rota | Quem | Uso |
|------|------|-----|
| `GET /stock-count/executions/{id}` | admin, estoquista | `groups[]` com `responsible`, `submitted_at`, `submitted_by_name` |
| `PATCH .../items/{item_id}` e etiquetas | responsável do cartão do item | `403 CARD_NOT_YOURS` para os outros (Stock-Count 50 §4.1) |
| `POST .../executions/{id}/cards/{card_id}/submit` | responsável do cartão; admin em qualquer cartão | Envio. `404 CARD_NOT_FOUND`, `409 EXECUTION_STATUS_INVALID`, `403 CARD_NOT_YOURS`, `422 ITEMS_PENDING` (nomes em `details`); reenvio devolve `200` |
| `POST .../executions/{id}/cards/{card_id}/assign` | admin | `{ responsible_id }`. `404 CARD_NOT_FOUND`, `409 EXECUTION_STATUS_INVALID`, `409 CARD_ALREADY_SUBMITTED`, `422 CARD_RESPONSIBLE_INVALID` |
| `POST .../executions/{id}/submit` | admin | A finalização. `409 COUNT_NOT_ALL_CARDS_SENT` (nomes em `details`), `422 ITEMS_PENDING` (contagem sem cartão), `422 ALL_ITEMS_EXCLUDED`; estoquista recebe `403 FORBIDDEN_ROLE` |
| `POST .../executions/{id}/cancel` | admin | Estoquista recebe `403 FORBIDDEN_ROLE` |
| `GET /stock-count/responsibles` | admin | `withCooks` no diálogo do cartão |
| `GET .../executions/{id}/events` | admin, estoquista | `submitted` com `details.card` (cartão) ou `details.cards` (finalização); `assigned` com `details.card` |

```ts
// schemas/execution-detail.schema.ts
/** A card: the item group frozen in the count (remodeling decision 189; Stock-Count 49 §5). */
export const cardSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  position: z.number().int(),
  total: z.number().int(),
  counted: z.number().int(),
  excluded: z.number().int(),
  /** Null on cards frozen before Stock-Count 49 (decision 201). */
  responsible: refSchema.nullable(),
  submitted_at: instantSchema.nullable(),
  submitted_by_name: z.string().nullable(),
})
// executionSchema: groups: z.array(cardSchema)
```

## 6. Especificação técnica

### 6.1. `utils/cards.ts`

```ts
export type CardState = 'pending' | 'partial' | 'counted' | 'submitted'

/** Pending, partial or counted by the progress; submitted wins (decision 194). */
export function cardState(card: Card): CardState {
  if (card.submitted_at !== null) return 'submitted'
  const status = groupStatus(card)
  return status === 'complete' ? 'counted' : status
}

export const cardMissing = (card: Card): number => Math.max(card.total - card.counted - card.excluded, 0)

/** Who measures the card: only its responsible, the admin included (decision 189). */
export const isCardResponsible = (card: Card, userId: string | undefined): boolean =>
  userId !== undefined && card.responsible?.id === userId

/** Who sends it: the responsible, or any admin (decision 196). Only while the count is in progress. */
export function canSubmitCard(card: Card, execution: Pick<Execution, 'status'>, userId: string | undefined, isAdmin: boolean): boolean {
  return execution.status === 'in_progress' && card.submitted_at === null && (isAdmin || isCardResponsible(card, userId))
}

/** The admin reassigns any card not submitted, while the count is open (Stock-Count 51 §4.2). */
export function canAssignCard(card: Card, execution: Pick<Execution, 'status'>, isAdmin: boolean): boolean {
  return isAdmin && card.submitted_at === null && ['draft', 'in_progress', 'awaiting_validation'].includes(execution.status)
}

/** "Enviado por Ana Souza às 14:32" (decision 192); with the day when it was not today. */
export function cardSubmittedText(card: Card, now: Date): string | null

/** "Responsável: Ana Souza", or "Sem responsável gravado" on an old card (decision 201). */
export function cardResponsibleText(card: Card): string

/** The cards not submitted, in the frozen order: the finalization waits for them (decision 193). */
export const pendingCards = (cards: Card[]): Card[] =>
  [...cards].sort((a, b) => a.position - b.position).filter((card) => card.submitted_at === null)
```

`cardSubmittedText`: "Enviado por {nome} às HH:MM" no mesmo dia local; "Enviado por {nome} em DD/MM às HH:MM" em outro dia (o `formatDate` e o `instantTime` de hoje). Sem `submitted_by_name` (não acontece com `submitted_at` preenchido, pelo CHECK da Stock-Count 49): "Enviado às HH:MM".

### 6.2. Regras da tela de progresso

| Situação | Admin | Estoquista |
|----------|-------|------------|
| Cartão próprio, não enviado, em andamento | Mede; "Enviar cartão"; "Atribuir" | Mede; "Enviar cartão" |
| Cartão alheio, não enviado, em andamento | Lê; "Enviar cartão" (196); "Atribuir" (inclui "Assumir") | Lê |
| Cartão enviado | Lê; "Enviado por..." | Lê; "Enviado por..." |
| Rascunho | "Atribuir" em cada cartão | Lê |
| Aguardando validação | "Atribuir" só nos não enviados (não há nenhum, pela 193) | Lê |
| Rodapé | "Finalizar contagem" | Nenhum botão; o texto "{n} de {m} cartões enviados. O administrador finaliza a contagem." |

O estoquista **não** finaliza nem cancela (51). O botão "Ver resultado" do estoquista em aguardando validação e concluída não muda.

## 7. Dados

```ts
// service/items.ts
  /** The card submission (Stock-Count 50 §4.2): the count stays in progress. */
  async submitCard(executionId: string, cardId: string): Promise<Execution>
  // POST /stock-count/executions/{id}/cards/{cardId}/submit

  /** Reassign a card, or assume it with one's own id (Stock-Count 51 §4.2, decision 196). */
  async assignCard(executionId: string, cardId: string, responsibleId: string): Promise<Execution>
  // POST /stock-count/executions/{id}/cards/{cardId}/assign  { responsible_id }

  /** The admin's finalization (decision 193): same route as the old submission. */
  async finalizeExecution(id: string): Promise<Execution>
  // POST /stock-count/executions/{id}/submit
```

As três respostas passam pelo `executionSchema` e atualizam o cache do detalhe como as ações de hoje (`useExecutionAction`).

**`useSubmitCard()`** → `{ submit(executionId, card): Promise<string | null>, pending, error, pendingDialog, pendingNames }`:
- Sucesso: "Cartão {nome} enviado."
- `ITEMS_PENDING`: abre o diálogo de pendentes com os nomes de `details` (o servidor manda os nomes; sem consulta extra).
- Erros: §8.10.

**`useAssignCard()`** → `{ assign(executionId, card, responsibleId, selfId): Promise<string | null>, pending, error }`:
- Sucesso: "Cartão {nome} atribuído a {pessoa}." ou, com o próprio id, "Você assumiu o cartão {nome}."
- Erros: §8.10.

**`useFinalizeExecution()`** (renomeado de `useSubmitExecution`):
- Sucesso: "Contagem finalizada. Agora é com a conferência."
- `COUNT_NOT_ALL_CARDS_SENT`: a mensagem da §8.10 com os nomes de `details`, e o detalhe é lido de novo.
- `ITEMS_PENDING` (contagem sem cartão): o diálogo de pendentes de hoje.
- `ALL_ITEMS_EXCLUDED`: como hoje.

## 8. Componentes e telas

### 8.1. `ExecutionProgressView`

- Título: `executionTitle` (Stock-Count 54).
- Seção dos cartões: título **"Cartões"** (com cartões) e subtítulo **"Cada cartão é um grupo de insumo. O responsável mede e envia o cartão. A leitura de etiquetas (no topo) vale para os seus cartões."**. Contagem sem cartão: título "Insumos" e o cartão único de hoje.
- Ordem dos cartões: os do usuário primeiro, depois os outros, cada bloco na ordem congelada (`position`). "Continuar em {cartão}" passa a apontar para o primeiro cartão **do usuário** não contado e não enviado; sem nenhum, o botão some.
- "Ler etiquetas da contagem": visível quando a contagem está em andamento e o usuário é responsável de algum cartão não enviado com insumo semipronto (era: responsável da contagem).
- Rodapé (`submit-footer`), só em andamento:
  - **Admin:** texto "{n} de {m} cartões enviados." ou "Todos os cartões foram enviados." e o botão **"Finalizar contagem"** (`Check`). Desligado com cartão pendente; embaixo, **"Faltam enviar: {nomes, separados por vírgula}."** Contagem sem cartão: o texto de hoje ("Faltam N insumos...") e o botão ligado, que abre o diálogo de pendentes quando faltam.
  - **Estoquista:** só o texto **"{n} de {m} cartões enviados. O administrador finaliza a contagem."**
- No celular, "Finalizar contagem" vai para a barra fixa de baixo (o lugar do "Enviar contagem" de hoje).
- Diálogos montados na tela: `SubmitCardDialog`, `AssignCardDialog`, `FinalizeDialog`, `SubmitPendingDialog`, `AssignDialog` (contagem), `CancelExecutionDialog`.

### 8.2. `GroupProgressCard` (o cartão)

O cartão deixa de ser um `<button>` inteiro (botões dentro de botão não são válidos): vira um `<article data-part="group-card">` com:

1. **Área que abre a medição** (`<button data-part="card-open">`, a mesma de hoje): nome, selo, "{contados} de {total} insumos", barra de progresso, etiquetas lidas.
2. **Linha do responsável** (`data-part="card-responsible"`): ícone `UserRound` e `cardResponsibleText`. No cartão do próprio usuário, um selo **"Seu cartão"** (`brand`).
3. **Selo do estado** (`data-part="group-status"`):

   | Estado | Selo | Tom |
   |--------|------|-----|
   | `pending`, `partial` | "FALTAM {n}" | `amber` |
   | `counted` | "CONTADO" | `success` |
   | `submitted` | "ENVIADO" | `violet` |

4. **Linha do envio** (`data-part="card-submitted"`), só no enviado: `cardSubmittedText`.
5. **Ações** (`data-part="card-actions"`), fora da área que abre:
   - **"Enviar cartão"** (`Send`, `secondary`, `size="sm"`) quando `canSubmitCard`. No cartão alheio (admin), o rótulo é **"Enviar no lugar de {primeiro nome}"**.
   - **"Atribuir"** (`UserRoundCog`, `ghost`, `size="sm"`) quando `canAssignCard`.

Props novas: `card: Card` (no lugar de `group`), `mine: boolean`, `canSubmit: boolean`, `canAssign: boolean`, `now: Date`. Emite `open`, `submit`, `assign`. O cartão único "Insumos da contagem" (sem cartão) não mostra responsável, selo de envio nem ações.

### 8.3. `ProgressSummary`

Com cartões, uma linha a mais embaixo do total: **"{n} de {m} cartões enviados"** (`data-part="cards-submitted"`). No celular (`bar`), o texto curto "{n}/{m} cartões". Sem cartão, nada muda.

### 8.4. `ExecutionStatusBanner`

| Status | Concluída (2026-12-21) |
|--------|------|-------|
| `in_progress`, com cartões, usuário sem cartão não enviado | Faixa "Você não é o responsável por esta contagem..." | Estoquista: **"Nenhum cartão desta contagem está com você. Você acompanha o progresso; só o responsável de cada cartão mede."** Admin: sem faixa (as ações estão nos cartões) |
| `in_progress`, com cartões, usuário com cartão | — | Sem faixa |
| `draft` e contagem sem cartão | Faixa pelo responsável da contagem, com "Assumir contagem" | Como hoje |
| `awaiting_validation` | "Contagem enviada. Aguardando validação do administrador..." | **"Contagem finalizada. Aguardando a conferência e a validação do administrador. As medições não podem mais ser alteradas."** |
| `completed`, `cancelled` | — | Como hoje |

Props novas: `cards: Card[]` e `userId: string | undefined`.

### 8.5. Ações da contagem (`ExecutionActions`, menu da linha, `AssignDialog`)

- "Assumir ou atribuir" passa a **"Atribuir contagem"**, só admin, como hoje. O `AssignDialog` ganha o título **"Atribuir a contagem {código}"** e a descrição **"O responsável da contagem a inicia. Os cartões não mudam: atribua cada cartão no próprio cartão."** (Stock-Count 51 §6.5: a reatribuição da contagem não leva os cartões).
- **"Cancelar contagem" só para o admin** (era também o responsável). Vale para `ExecutionActions`, `ExecutionRowMenu` e `ExecutionsTable` (`canCancel`).

### 8.6. Diálogos de envio e finalização

**`SubmitCardDialog`** (novo). Título **"Enviar o cartão {nome}?"**; descrição "{contados} insumos · {excluídos} excluídos". Corpo:

- `BaseAlert tone="info"`: **"Depois de enviado, o cartão fica só para leitura. Para corrigir, o administrador pede a recontagem dos itens."**
- Admin em cartão alheio: `BaseAlert tone="warning"`: **"Este cartão é de {nome}. Você vai enviá-lo no lugar dele."**
- Botões "Voltar" e **"Enviar cartão"**.

**`FinalizeDialog`** (renomeado de `SubmitDialog`). Título **"Finalizar a contagem {código}?"**; descrição "{título} · {n} cartões · {contados} insumos". Os cartões de números de hoje (insumos, etiquetas, potes). Alerta `warning`, título **"A finalização é o corte do ciclo"**, texto:

> **"Cada cartão é levado ao corte pelo livro: as compras, produções e outros lançamentos com data entre o envio do cartão e agora entram na conta. Um movimento que ninguém lançou aparece na próxima contagem, como falta ou sobra. Finalizar de novo, depois de uma recontagem, não muda o corte."**

Linha "Corte: {agora ou o corte gravado}" (`cutText`, como hoje). Botões "Voltar" e **"Finalizar contagem"**.

**`SubmitPendingDialog`**: prop `subject: 'card' | 'count'`. Título **"Ainda há insumos sem medição neste cartão"** (`card`) ou o de hoje (`count`). Para o cartão, a lista vem dos nomes do `ITEMS_PENDING` e "Ver pendentes" abre a medição do cartão na aba "Pendentes".

### 8.7. `AssignCardDialog`

Título **"Atribuir o cartão {nome}"**; descrição **"Quem é responsável mede e envia o cartão. As medições já feitas ficam com quem as fez."**

- Botão de atalho **"Assumir eu mesmo"** (`secondary`), quando o admin não é o responsável: chama `assign` com o próprio id.
- `BaseSelect` "Novo responsável", com admin, estoquista e cozinheiro (`useResponsibles(isAdmin, { withCooks: true })`, rótulos `RESPONSIBLE_ROLE_LABELS`), começando no responsável atual. Sem mudança, "Atribuir" fica desligado.
- Erro do servidor num `BaseAlert` dentro do diálogo.
- Botões "Voltar" e **"Atribuir"**.

### 8.8. `MeasureView` (medição de um cartão)

- `editable` = contagem em andamento **e** cartão não enviado **e** `isCardResponsible(card, userId)`. Contagem sem cartão (`ALL_ITEMS_GROUP`): a regra de hoje, pelo responsável da contagem.
- Faixas do topo (no lugar da faixa da contagem, nos cartões):

  | Situação | Faixa |
  |----------|-------|
  | Cartão enviado | `info`, `CircleCheck`: **"{cardSubmittedText}. O cartão está só para leitura. Para corrigir, o administrador pede a recontagem."** |
  | Cartão alheio, não enviado, estoquista | `warning`: **"Este cartão é de {nome}. Só o responsável mede. Peça ao administrador para atribuí-lo a você."** |
  | Cartão alheio, não enviado, admin | `warning`: **"Este cartão é de {nome}. Só o responsável mede."** com a ação **"Assumir cartão"** (chama `assignCard` com o próprio id) |
  | Cartão antigo sem responsável | `neutral`: **"Sem responsável gravado. Este cartão é de uma contagem anterior à divisão por responsável."** |

- **Fim da tela** (`data-part="measure-footer"`): hoje só "Voltar ao progresso". Passa a ter também **"Enviar cartão"** (`Send`, botão principal), quando `canSubmitCard` e o usuário é o responsável. Com itens pendentes no cartão, o botão abre o `SubmitPendingDialog` (`subject="card"`) em vez do diálogo de envio. Depois do envio, volta para o progresso com o aviso "Cartão {nome} enviado.".
- `useMeasurementAutosave`: `CARD_NOT_YOURS` segue o caminho do `NOT_RESPONSIBLE` (mensagem do servidor, estado de erro e o detalhe lido de novo).
- `useCountLabelReading`: `CARD_NOT_YOURS` vira uma linha recusada (como `LABEL_ITEM_NOT_IN_COUNT`), com o texto **"Este insumo é do cartão de outra pessoa. Só o responsável do cartão lê as etiquetas dele."**

### 8.9. Trilha (`utils/events.ts`)

| Evento | Detalhes | Texto |
|--------|----------|-------|
| `submitted` com `card` | `{ card, items }` | Título **"Cartão enviado"**; "{card}: {items} itens." |
| `submitted` com `cards` | `{ items, excluded, cards }` | Título **"Contagem finalizada"**; "{items} itens, {excluded} excluídos, {cards} cartões." |
| `submitted` sem `card` nem `cards` | antigo | Como hoje ("Contagem enviada") |
| `assigned` com `card` | `{ card, from, to }` | Título **"Cartão atribuído"**; "{card}: de {from} para {to}." |
| `assigned` sem `card` | antigo e da contagem | Como hoje ("Responsável alterado") |

O "corte" da trilha (o último `submitted` da lista, Stock-Count 20 §9.4) passa a ser o último `submitted` **sem** `card`: o envio do cartão não é corte (204).

### 8.10. Ações e erros

| Código | Ação | Texto na tela |
|--------|------|---------------|
| `CARD_NOT_YOURS` | Medir, ler etiqueta, enviar | "Este cartão é de outra pessoa. Peça ao administrador para atribuí-lo a você." (do servidor); na leitura de etiqueta, o texto da §8.8 |
| `CARD_NOT_FOUND` | Enviar, atribuir | "Este cartão não existe mais nesta contagem. Atualize a página." (e o detalhe é lido de novo) |
| `EXECUTION_STATUS_INVALID` | Enviar, atribuir, finalizar | "A contagem mudou de situação. Atualize a página." (e o detalhe é lido de novo) |
| `ITEMS_PENDING` | Enviar cartão; finalizar sem cartão | Diálogo de pendentes (§8.6) |
| `CARD_ALREADY_SUBMITTED` | Atribuir | "Este cartão já foi enviado. Para corrigir, peça a recontagem dos itens na conferência." |
| `CARD_RESPONSIBLE_INVALID` | Atribuir | "Escolha um responsável ativo (administrador, estoquista ou cozinheiro)." |
| `COUNT_NOT_ALL_CARDS_SENT` | Finalizar | "Ainda há cartões não enviados: {nomes}. Finalize depois que todos forem enviados." |
| `ALL_ITEMS_EXCLUDED` | Finalizar | "Todos os itens foram excluídos. Cancele a contagem." (como hoje) |
| `FORBIDDEN_ROLE` | Finalizar, cancelar (estoquista, só por URL ou tela antiga) | "Só o administrador pode fazer esta ação." |
| Rede | Qualquer | `NETWORK_MESSAGE` (como hoje) |

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Enviar cartão" no fim da medição do cartão e no cartão do progresso | Resposta Q2 A do usuário (2026-12-21) |
| D2 | O admin vê "Enviar no lugar de {nome}" no cartão alheio, com aviso no diálogo | 196 permite; o rótulo diferente evita enviar o cartão de outra pessoa por engano |
| D3 | Os cartões do usuário vêm primeiro no progresso, e "Continuar em" aponta para eles | Quem abre a contagem quer o próprio cartão; o estoquista e o admin veem todos (191) |
| D4 | O estoquista não vê "Finalizar"; vê quantos cartões faltam | 193: só o admin finaliza. O texto diz quem finaliza, sem botão desligado que não leva a nada |
| D5 | O cartão vira `<article>` com uma área que abre e ações fora dela | Botão dentro de botão não é HTML válido e quebra o leitor de tela |
| D6 | A trilha separa envio do cartão e finalização pelos detalhes (`card` e `cards`) | O tipo do evento é o mesmo (Stock-Count 50 D3); o corte da trilha é a finalização (204) |
| D7 | O cancelamento some para o estoquista em todas as telas | Stock-Count 51 §4.4: o servidor recusa com 403 |
| D8 | "Atribuir contagem" continua e diz que não mexe nos cartões | Stock-Count 51 §6.5: o responsável da contagem só inicia; os cartões têm reatribuição própria |
| D9 | O selo do cartão enviado é `violet`, "ENVIADO" | Distinto do `amber` de "FALTAM" e de "Aguardando validação" e do `success` de "CONTADO": enviado é um passo depois de contado |

## 10. Ajustes em outras specs e testes existentes

**Notas de revisão a aplicar ao concluir:** [Stock-Count 10](./SPEC-10-FRONT-PROGRESS-MEASUREMENT-STOCK-COUNT.md) (quem mede, envio), [Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md) (o `SubmitDialog` vira `FinalizeDialog`; o texto do corte muda pela 204) e [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) §10.8 (cartão E02n com responsável e ações).

| Teste | Hoje | Depois |
|-------|------|--------|
| `views/ExecutionProgressView.test.ts` | "Enviar contagem" do responsável; banner da contagem | Casos 01 a 12; os casos do envio da contagem passam à finalização |
| `views/MeasureView.test.ts` | `editable` pelo responsável da contagem | Casos 13 a 19 |
| `components/GroupProgressCard.test.ts` | Botão inteiro, selos "CONTADA"/"FALTAM" | Casos 20 a 24 |
| `components/SubmitDialog.test.ts` → `FinalizeDialog.test.ts` | "O primeiro envio é o corte do ciclo" | Caso 25 |
| `components/ExecutionStatusBanner.test.ts` | Faixa da contagem | Casos 26 e 27 |
| `components/ExecutionActions.test.ts`, `ExecutionsTable.test.ts` (o menu da linha) | Estoquista responsável cancela | Caso 28 |
| `composables/useFinalizeExecution.test.ts` (novo; hoje sem teste próprio) | — | Casos 29 e 30 |
| `composables/useMeasurementAutosave.test.ts` | `NOT_RESPONSIBLE` | Caso 31 |
| `composables/useCountLabelReading.test.ts` | — | Caso 32 |
| `utils/events.test.ts` | `submitted` e `assigned` antigos | Casos 33 a 35; os antigos continuam |
| `service/index.test.ts` | `submitExecution` | Caso 36 |
| `schemas/execution-detail.schema.test.ts` | Cartão sem responsável | Caso 37 |

## 11. Critérios de aceite

- [x] Cada cartão mostra o responsável (ou "Sem responsável gravado"), o selo do estado e "Enviado por {nome} às HH:MM" quando enviado (casos 20 a 23, 37 a 41).
- [x] Só o responsável do cartão edita a medição; cartão enviado e cartão alheio ficam em só leitura, com a faixa certa (casos 13 a 17).
- [x] "Enviar cartão" no fim da medição e no cartão do progresso; o admin envia qualquer cartão; pendentes abrem o diálogo (casos 04 a 06, 18, 19, 24).
- [x] "Finalizar contagem" só para o admin, desligado com cartão pendente e com os nomes; o diálogo explica o corte pela 204 (casos 07 a 09, 25, 29, 30).
- [x] O admin atribui e assume o cartão; o cartão enviado não oferece atribuir (casos 10, 11, 21, 42 a 44).
- [x] Cancelar só para o admin (caso 28).
- [x] Trilha com os textos de cartão e de finalização (casos 33 a 35).
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- [ ] Verificação no navegador (skill `verify`) ao fim da série: dois cartões, um de cada estoquista; enviar os dois; finalizar como admin; tentar finalizar com um pendente.

## 12. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `views/ExecutionProgressView.test.ts` | Estoquista com o cartão B, admin com A | Cartão B primeiro, com "Seu cartão"; "Continuar em B" |
| 02 | `views/ExecutionProgressView.test.ts` | Estoquista sem cartão | Faixa "Nenhum cartão desta contagem está com você..."; sem "Continuar em" |
| 03 | `views/ExecutionProgressView.test.ts` | "Ler etiquetas da contagem" | Aparece só para quem tem cartão não enviado com semipronto |
| 04 | `views/ExecutionProgressView.test.ts` | Estoquista clica "Enviar cartão" no próprio cartão contado | `SubmitCardDialog`; confirmar chama `POST .../cards/{id}/submit` e mostra "Cartão B enviado." |
| 05 | `views/ExecutionProgressView.test.ts` | Admin no cartão do estoquista | Botão "Enviar no lugar de {nome}" e o aviso no diálogo |
| 06 | `views/ExecutionProgressView.test.ts` | Envio responde `422 ITEMS_PENDING` com dois nomes | Diálogo "Ainda há insumos sem medição neste cartão" com os dois nomes |
| 07 | `views/ExecutionProgressView.test.ts` | Admin, um cartão pendente | "Finalizar contagem" desligado; "Faltam enviar: A." |
| 08 | `views/ExecutionProgressView.test.ts` | Admin, todos enviados | Botão ligado; `FinalizeDialog`; confirmar chama `POST .../submit` e mostra "Contagem finalizada..." |
| 09 | `views/ExecutionProgressView.test.ts` | Estoquista | Sem "Finalizar"; texto "{n} de {m} cartões enviados. O administrador finaliza a contagem." |
| 10 | `views/ExecutionProgressView.test.ts` | Admin "Atribuir" num cartão | `AssignCardDialog` com cozinheiros na lista |
| 11 | `views/ExecutionProgressView.test.ts` | Contagem sem cartão em andamento | Cartão único "Insumos da contagem"; rodapé do admin com o texto de pendentes e o botão ligado |
| 12 | `views/ExecutionProgressView.test.ts` | Título | `display_name` |
| 13 | `views/MeasureView.test.ts` | Responsável do cartão, em andamento | Campos editáveis |
| 14 | `views/MeasureView.test.ts` | Cartão enviado | Só leitura; faixa "Enviado por ... O cartão está só para leitura..." |
| 15 | `views/MeasureView.test.ts` | Estoquista em cartão alheio | Só leitura; faixa "Este cartão é de {nome}... Peça ao administrador..." |
| 16 | `views/MeasureView.test.ts` | Admin em cartão alheio, clica "Assumir cartão" | `POST .../cards/{id}/assign` com o próprio id; aviso "Você assumiu o cartão {nome}."; campos editáveis |
| 17 | `views/MeasureView.test.ts` | Cartão antigo sem responsável | Faixa "Sem responsável gravado..." |
| 18 | `views/MeasureView.test.ts` | Responsável, cartão completo, "Enviar cartão" | Diálogo; confirmar envia e volta ao progresso com o aviso |
| 19 | `views/MeasureView.test.ts` | Responsável, cartão com pendentes, "Enviar cartão" | Abre o diálogo de pendentes, sem chamar a API |
| 20 | `components/GroupProgressCard.test.ts` | Cartão `partial` de "Ana Souza", do usuário | "Responsável: Ana Souza", "Seu cartão", "FALTAM n" |
| 21 | `components/GroupProgressCard.test.ts` | Cartão enviado | "ENVIADO", "Enviado por Ana Souza às 14:32"; sem "Atribuir" nem "Enviar" |
| 22 | `components/GroupProgressCard.test.ts` | `responsible: null` | "Sem responsável gravado" |
| 23 | `components/GroupProgressCard.test.ts` | Clicar no nome | `open`; clicar em "Enviar cartão" emite `submit` sem `open` |
| 24 | `components/GroupProgressCard.test.ts` | Estrutura | `article` com um único `button` de abertura; nenhum botão dentro de outro |
| 25 | `components/FinalizeDialog.test.ts` | Abrir | Título "Finalizar a contagem CT-0042?"; alerta "A finalização é o corte do ciclo" com o texto da §8.6 |
| 26 | `components/ExecutionStatusBanner.test.ts` | `awaiting_validation` | "Contagem finalizada. Aguardando a conferência..." |
| 27 | `components/ExecutionStatusBanner.test.ts` | Admin sem cartão, em andamento | Sem faixa |
| 28 | `components/ExecutionActions.test.ts`, `ExecutionsTable.test.ts` | Estoquista responsável da contagem | Sem "Cancelar contagem"; admin com |
| 29 | `composables/useFinalizeExecution.test.ts` | `409 COUNT_NOT_ALL_CARDS_SENT` com `details` A e B | Erro "Ainda há cartões não enviados: A, B. ..." |
| 30 | `composables/useFinalizeExecution.test.ts` | Sucesso | "Contagem finalizada. Agora é com a conferência." |
| 31 | `composables/useMeasurementAutosave.test.ts` | `403 CARD_NOT_YOURS` | Estado de erro com a mensagem do servidor e `onExecutionChanged` |
| 32 | `composables/useCountLabelReading.test.ts` | `403 CARD_NOT_YOURS` | Linha recusada "Este insumo é do cartão de outra pessoa..." |
| 33 | `utils/events.test.ts` | `submitted` com `{ card: 'Laticínios', items: 8 }` | "Cartão enviado" · "Laticínios: 8 itens." |
| 34 | `utils/events.test.ts` | `submitted` com `{ items: 40, excluded: 2, cards: 3 }` | "Contagem finalizada" · "40 itens, 2 excluídos, 3 cartões." |
| 35 | `utils/events.test.ts` | Corte da trilha com dois envios de cartão e uma finalização | O corte é a finalização |
| 36 | `service/index.test.ts` | `submitCard`, `assignCard`, `finalizeExecution` | Rotas e corpo certos; respostas validadas |
| 37 | `schemas/execution-detail.schema.test.ts` | Cartão com `responsible: null` e sem envio; cartão sem a chave `responsible` | O primeiro passa; o segundo falha |
| 38 | `utils/cards.test.ts` | `cardState` dos quatro estados | `pending`, `partial`, `counted`, `submitted` (enviado vence) |
| 39 | `utils/cards.test.ts` | `canSubmitCard`: responsável, admin em alheio, estoquista em alheio, cartão enviado, rascunho | `true`, `true`, `false`, `false`, `false` |
| 40 | `utils/cards.test.ts` | `canAssignCard`: admin em rascunho, em andamento, enviado; estoquista | `true`, `true`, `false`, `false` |
| 41 | `utils/cards.test.ts` | `cardSubmittedText` hoje e em outro dia | "Enviado por Ana Souza às 14:32"; "Enviado por Ana Souza em 19/12 às 14:32" |
| 42 | `components/AssignCardDialog.test.ts` | Admin não responsável | "Assumir eu mesmo" emite o próprio id; "Atribuir" desligado sem mudança |
| 43 | `composables/useAssignCard.test.ts` | `409 CARD_ALREADY_SUBMITTED` | Texto da §8.10 |
| 44 | `composables/useAssignCard.test.ts` | Sucesso para outra pessoa e para si | "Cartão B atribuído a {nome}."; "Você assumiu o cartão B." |
| 45 | `composables/useSubmitCard.test.ts` | `404 CARD_NOT_FOUND` e `409 EXECUTION_STATUS_INVALID` | Textos da §8.10 e o detalhe lido de novo |

## 13. Perguntas antes da aprovação

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | No cartão alheio, o admin vê "Enviar no lugar de {nome}" direto no cartão, ou só dentro do menu do cartão? | **A: direto no cartão, com o rótulo próprio e o aviso no diálogo (D2).** B: num menu de três pontos do cartão, junto com "Atribuir" (menos visível, um clique a mais). C: o admin não envia pelo cartão; assume e envia como responsável (contraria a 196, que permite enviar no lugar) |
| P2 | Ordem dos cartões no progresso: os do usuário primeiro (D3) ou a ordem congelada para todos? | **A: os do usuário primeiro.** B: ordem congelada para todos, com o selo "Seu cartão" (mesma ordem para todos, mais fácil de combinar em voz alta). C: os pendentes primeiro, enviados no fim |
