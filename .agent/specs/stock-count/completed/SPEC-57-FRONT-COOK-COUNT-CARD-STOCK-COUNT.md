# Stock-Count 57 — Cozinheiro na contagem: "Minhas contagens" e o cartão sem valores

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 56](./SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md) (`utils/cards`, `useSubmitCard`, `SubmitCardDialog`, `SubmitPendingDialog` do cartão, faixas e erros do cartão); [Stock-Count 50](./SPEC-50-COOK-CARD-ACCESS-SUBMIT-STOCK-COUNT.md) (rotas abertas ao cozinheiro, `CookExecutionListOut`, `CookExecutionOut`, `CookItemOut`, 404 e 403); [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) (o cozinheiro como responsável de cartão) |
| Bloqueia     | — |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **190**, **192**, **194**, **200**, Pr2 e decisão 8 (mensagens de limitação); [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.4; resposta Q1 A do usuário na lista de specs (2026-12-21): mesmo item "Contagem" do menu, com a lista do cozinheiro e guardas próprios. **Sem frame:** design dispensado (decisão 203) |


> **Revisão 2 (2026-12-21) — notas da implementação:**
> - Os cartões do cozinheiro não têm `responsible` (o `cookCardSchema` da spec): `cardState` passou a aceitar só `total`, `counted`, `excluded` e `submitted_at`, e `SubmitCardDialog` aceita `responsible` opcional no cartão.
> - A leitura de etiquetas e a medição também invalidam a chave do detalhe do cozinheiro (`stockCountKeys.cookExecution`), no `CountLabelReadingDialog` e no `replaceItem` de `useExecutionItems` (arquivos de apoio do próprio módulo, fora da tabela §3).
> - "Ler etiquetas" olha os itens do cartão (`GET items?group_id=…`, uma página de 100), não a lista inteira da contagem, que o cozinheiro não lê.
> - O `CookCardView` guarda a saída com medição não salva (o mesmo aviso da medição dos outros papéis) e só oferece as abas "Todos" e "Pendentes".
> - As stories `CookCountsView.stories.ts` e `CookCardView.stories.ts` foram criadas como a tabela pede.

> **Revisão 3 (2026-12-31):** o cartão do cozinheiro segue a [Stock-Count 10](./SPEC-10-FRONT-PROGRESS-MEASUREMENT-STOCK-COUNT.md) Revisão 9: "Pendentes" sem o item já medido ao voltar, esqueleto na troca de aba e salvamento aplicado mesmo depois que o cartão sai da tela.

> **Revisão 4 (2026-12-31), pedido do usuário:** o cartão enviado fica verde em "Minhas contagens" (selo, barra e "Enviado por") e na tela do cartão (barra e selo), como na [Stock-Count 56](./SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md) Revisão 3. A situação da contagem não muda.

> **Revisão (2026-12-31):** nos textos de tela, "cartão" passa a ser "grupo" (a parte da contagem que alguém mede e envia). Identificadores, códigos `CARD_*`, rotas e contrato não mudam.

---

## 1. Objetivo

1. **O cozinheiro entra na contagem pelo app, sem PIN** (200, Pr2): o item "Contagem" do menu passa a aparecer para ele.
2. **"Minhas contagens"** (190): a lista das contagens em andamento ou aguardando validação em que ele tem cartão, só com os cartões dele. Sem as contagens dos outros, sem responsáveis, sem valores.
3. **O cartão do cozinheiro** (190, 192, 194): a medição dos insumos do próprio cartão, sempre **cega** (sem saldo, esperado, diferença nem custo), a leitura de etiquetas dos insumos dele e o envio do cartão. Depois do envio, "Enviado por você às HH:MM" em só leitura. Depois da validação, a contagem some da lista: ele não vê resultado em nenhum momento.
4. **Nenhuma outra tela da contagem abre para ele:** qualquer endereço de admin ou estoquista o leva de volta a "Minhas contagens".

## 2. Escopo

**Dentro do escopo**
- `meta.roles` da rota `contagem` com `cook`; redirecionamento da mãe por papel; guardas `requireMember`, `requireAdmin` (ajustado) e `requireCook`.
- Rotas novas `contagem/minhas` e `contagem/minhas/:executionId/cartoes/:cardId`.
- Telas `CookCountsView` e `CookCardView`.
- Schemas e serviço das respostas do cozinheiro (§5 e §7).
- Mensagens de limitação do cozinheiro (§8.5).

**Fora do escopo**
- Contagem no aparelho compartilhado (200, D6): fica fora, como hoje.
- Lotes do item (`/lots`): o cozinheiro não alcança (Stock-Count 50 D8). A tela dele não mostra lotes.
- Resultado, conferência, relatório e CMV: nunca para o cozinheiro (192).
- Atribuir cartão ao cozinheiro: é a "Nova Contagem" (55) e a reatribuição (56).

## 3. Arquivos afetados

Conferidos no código em 2026-12-21 (branch `feat/stock-count-remodel`, com as Stock-Count 54 a 56 aprovadas e ainda não implementadas). Caminhos relativos a `frontend/src/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/stock-count/route.ts` | alterar | Papéis da mãe, `redirect` por papel, guardas e as duas rotas novas (§6.1) |
| `features/stock-count/constants.ts` | alterar | `MY_COUNTS_ROUTE_NAME = 'contagem-minhas'`, `COOK_CARD_ROUTE_NAME = 'contagem-minha-cartao'`, chaves `cookExecutions` e `cookExecution(id)`, `COOK_LIST_PAGE_SIZE = 50` |
| `features/stock-count/schemas/cook.schema.ts` (+ `.test.ts`) | criar | `cookCardSchema`, `cookExecutionListSchema`, `cookExecutionSchema` (§5) |
| `features/stock-count/schemas/item.schema.ts` | alterar | `cookItemSchema`; `executionItemSchema` com ele no fim da união (§5) |
| `features/stock-count/types.ts` | alterar | `CookCard`, `CookExecutionListEntry`, `CookExecution`, `CookItem` |
| `features/stock-count/service/cook.ts` | criar | `listCookExecutions`, `getCookExecution`, `submitCookCard` (§7) |
| `features/stock-count/service/index.ts` | alterar | Compõe `cookService` |
| `features/stock-count/composables/useCookExecutions.ts`, `useCookExecution.ts`, `useSubmitCookCard.ts` (+ testes) | criar | §7 |
| `features/stock-count/utils/cards.ts` | alterar | `cookCardSubmittedText` ("Enviado por você às HH:MM") (§6.2) |
| `features/stock-count/components/CookCountCard.vue` (+ `.test.ts`) | criar | Uma contagem da lista do cozinheiro, com os cartões dele (§8.2) |
| `features/stock-count/views/CookCountsView.vue` (+ `.test.ts`, `.stories.ts`) | criar | "Minhas contagens" (§8.1) |
| `features/stock-count/views/CookCardView.vue` (+ `.test.ts`, `.stories.ts`) | criar | O cartão do cozinheiro (§8.3) |
| `features/stock-count/components/MeasureItemCard.vue` | alterar | O tipo da prop `item` aceita `CookItem` (sem `other_executions`, que nenhuma tela lê hoje); não muda o que mostra |
| `features/stock-count/components/SubmitCardDialog.vue` | alterar | Prop `self` para o texto do cozinheiro (§8.4) |
| `features/stock-count/test-support/fixtures/cook.ts` (+ `index.ts`) | criar | Respostas de exemplo do cozinheiro, nomes fictícios |
| `features/stock-count/test-support/test-utils.ts` | alterar | Sessão `cook`; as duas rotas novas em `LATER_ROUTES` |
| `features/stock-count/route.test.ts` | alterar | Casos 01 a 06 |
| `router.test.ts` | alterar | Menu do cozinheiro com "Contagem"; papéis da mãe (§10) |
| `features/stock-count/README.md` | alterar | Propósito (o cozinheiro entra, só no próprio cartão); views, componentes, schemas, serviço e composables novos |
| `.agent/docs/stock-count/...` | — | Sem mudança nesta spec (SUMMARY e COMO-FUNCIONA no fim da série) |

**Sem mudança:** `features/auth`, `shared/layout` (o menu lê `meta.roles` da mãe), `MeasureView` e `ExecutionProgressView` (só admin e estoquista), `useMeasurementAutosave` (o `PATCH` do item é o mesmo; `CARD_NOT_YOURS` já tratado na 56), `CountLabelReadingDialog` e `useCountLabelReading` (as rotas de etiqueta são as mesmas; `CARD_NOT_YOURS` já é linha recusada na 56).

## 4. Inventário (sem Figma)

Dispensado (sem Figma nesta série, decisão 203). O cozinheiro usa o app no celular: as duas telas são de uma coluna, pensadas primeiro para 390 px, e reaproveitam o cartão de item da medição (`MeasureItemCard`) e o cartão do progresso (estilo do `GroupProgressCard`). Textos desta spec.

## 5. Contrato consumido

Todas as rotas com o papel `cook` respondem pelos schemas do cozinheiro (Stock-Count 50 §5), sem nenhum campo de valor.

| Rota | Resposta para o cozinheiro | Erros que a tela trata |
|------|----------------------------|------------------------|
| `GET /stock-count/executions` | `CookExecutionListOut[]` paginado: só em andamento ou aguardando validação, com cartão dele | — |
| `GET /stock-count/executions/{id}` | `CookExecutionOut` (só os cartões dele, `instructions`) | `404 EXECUTION_NOT_FOUND` |
| `GET .../executions/{id}/items?group_id={cardId}` | `CookItemOut[]` paginado | `403 CARD_NOT_YOURS`, `404 EXECUTION_NOT_FOUND` |
| `PATCH .../items/{item_id}` | `CookItemOut` | `403 CARD_NOT_YOURS`, os de hoje da medição |
| `GET`, `POST`, `DELETE .../items/{item_id}/labels...` | Como hoje | `403 CARD_NOT_YOURS` |
| `POST .../executions/{id}/cards/{card_id}/submit` | `CookExecutionOut` | `403 CARD_NOT_YOURS`, `404 CARD_NOT_FOUND`, `409 EXECUTION_STATUS_INVALID`, `422 ITEMS_PENDING` |
| Qualquer outra rota da contagem | `403 FORBIDDEN_ROLE` | A tela não a chama |

```ts
// schemas/cook.schema.ts
/** CardOut (Stock-Count 50 §5): a card as the cook sees it, progress counts only (decisions 190 and 192). */
export const cookCardSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  position: z.number().int(),
  total: z.number().int(),
  counted: z.number().int(),
  excluded: z.number().int(),
  submitted_at: instantSchema.nullable(),
  submitted_by_name: z.string().nullable(),
})

/** CookExecutionListOut: no responsible of the count, no routine, no accuracy, no other card. */
export const cookExecutionListSchema = z.object({
  id: z.uuid(),
  code: z.string(),
  name: z.string().nullable(),
  display_name: z.string(),
  status: z.enum(['in_progress', 'awaiting_validation']),
  started_at: instantSchema.nullable(),
  cards: z.array(cookCardSchema),
})

/** CookExecutionOut: the list entry and the instructions. */
export const cookExecutionSchema = cookExecutionListSchema.extend({ instructions: z.string().nullable() })
```

```ts
// schemas/item.schema.ts
/** CookItemOut (Stock-Count 50 §5): never `expected` nor the other open counts. */
export const cookItemSchema = itemSchema.omit({ other_executions: true })

/** The open one first (it keeps `expected`), then ItemOut, then the cook's: each wider one would drop a field. */
export const executionItemSchema = z.union([itemOpenSchema, itemSchema, cookItemSchema])
```

`status` do `cookExecutionListSchema` é um `enum` estreito de propósito: o servidor só manda esses dois para o cozinheiro (Stock-Count 50 D1). Outro valor quebra o schema, e o teste do caso 09 mostra isso.

## 6. Especificação técnica

### 6.1. Rotas e guardas (`route.ts`)

```ts
const auth = () => useAuthStore()

/** The cook works only in his own cards (remodeling decision 190): any other screen sends him to them. */
export const requireMember: NavigationGuard = () => !auth().hasRole('cook') || { name: MY_COUNTS_ROUTE_NAME }

/** Admin-only screens (review, report, CMV): the stockist goes back to the overview, the cook to his counts. */
export const requireAdmin: NavigationGuard = () =>
  auth().hasRole('admin') || { name: auth().hasRole('cook') ? MY_COUNTS_ROUTE_NAME : OVERVIEW_ROUTE_NAME }

/** The cook's screens: admin and stockist have the overview and the progress instead. */
export const requireCook: NavigationGuard = () => auth().hasRole('cook') || { name: OVERVIEW_ROUTE_NAME }
```

- Mãe `contagem`: `meta.roles: ['admin', 'stockist', 'cook']`; `redirect: () => ({ name: auth().hasRole('cook') ? MY_COUNTS_ROUTE_NAME : OVERVIEW_ROUTE_NAME })`.
- Filhas de hoje (Visão Geral, `nova`, `execucoes/:executionId`, `execucoes/:executionId/grupos/:groupId`, `execucoes/:executionId/resultado`): `beforeEnter: requireMember`. As que já têm `requireAdmin` (conferência, relatório, `cmv`, `cmv/ciclos/:executionId`) ficam com ele, que agora também manda o cozinheiro para a lista dele.
- Filhas novas, com `beforeEnter: requireCook`:

```ts
{ path: 'minhas', name: MY_COUNTS_ROUTE_NAME, component: () => import('./views/CookCountsView.vue'), meta: { title: 'Minhas contagens' }, beforeEnter: requireCook },
{
  path: 'minhas/:executionId/cartoes/:cardId',
  name: COOK_CARD_ROUTE_NAME,
  component: () => import('./views/CookCardView.vue'),
  meta: { title: 'Cartão' },
  beforeEnter: requireCook,
},
```

- O comentário do `requireAdmin` deixa de dizer que o guarda do app "soma os papéis": desde a Inventory 34 cada registro da rota precisa permitir o papel (`hasRequiredRoles`, `features/auth/route.ts`). O redirecionamento continua no `beforeEnter` porque leva a uma tela útil, em vez da página "Sem permissão".
- Por que não `meta.roles` nas filhas: o guarda global roda antes do `beforeEnter` e mandaria o cozinheiro para "Sem permissão" (D2).

### 6.2. `utils/cards.ts`

```ts
/** "Enviado por você às 14:32" (decision 192): the cook reads his own submission; another sender (the admin, decision 196) by name. */
export function cookCardSubmittedText(card: CookCard, selfName: string | undefined, now: Date): string | null
```

Quem enviou é o próprio cozinheiro quando `submitted_by_name === selfName`; senão (o admin enviou no lugar dele, 196), "Enviado por {nome} às HH:MM". Mesma regra de dia da `cardSubmittedText` (Stock-Count 56 §6.1).

## 7. Dados

```ts
// service/cook.ts — the same routes as the admin's; the server answers the cook with his own schemas (Stock-Count 50)
export const cookService = {
  /** One page of the cook's counts: no filter (the server keeps only his, in progress or awaiting validation). */
  async listCookExecutions(): Promise<Paginated<CookExecutionListEntry>>
  // GET /stock-count/executions?page=1&page_size=COOK_LIST_PAGE_SIZE

  async getCookExecution(id: string): Promise<CookExecution>
  // GET /stock-count/executions/{id}

  async submitCookCard(executionId: string, cardId: string): Promise<CookExecution>
  // POST /stock-count/executions/{id}/cards/{cardId}/submit
}
```

| Composable | Chave | O quê |
|------------|-------|-------|
| `useCookExecutions()` | `['stock-count', 'cook', 'executions']` | A lista; `refetchOnWindowFocus` ligado (o cozinheiro volta à tela depois de o admin atribuir) |
| `useCookExecution(id)` | `['stock-count', 'cook', 'executions', id]` | O detalhe; `retry: false` para o 404 |
| `useExecutionItems(executionId, cardId, filters)` | a de hoje | Os itens do cartão (a união da §5 aceita o `CookItemOut`) |
| `useSubmitCookCard()` | — | Envio do cartão. Sucesso: escreve a resposta no cache do detalhe, invalida a lista e devolve "Cartão {nome} enviado." `ITEMS_PENDING`: o diálogo de pendentes com os nomes de `details`. Erros: §8.5 |

Uma página de 50 contagens (`COOK_LIST_PAGE_SIZE`), sem paginação na tela (D3). Se `meta.total_items` passar de 50, a lista mostra embaixo "Mostrando 50 de {N} contagens.".

## 8. Componentes e telas

### 8.1. `CookCountsView` ("Minhas contagens", `/contagem/minhas`)

- Título **"Minhas contagens"**; subtítulo **"Os cartões que o administrador atribuiu a você. Meça os insumos e envie cada cartão."**
- Uma `CookCountCard` por contagem, na ordem da API (a lista do servidor, mais recente primeiro).
- Carregando: três esqueletos de cartão.
- Vazia: `BaseEmptyState`, ícone `ClipboardList`, título **"Nenhum cartão com você agora"**, texto **"Quando o administrador atribuir um cartão de contagem a você, ele aparece aqui."**
- Erro: o estado de erro de hoje, com "Tentar novamente".
- Sem filtros, sem busca e sem botão "Nova contagem" (190: só o admin e o estoquista abrem).

### 8.2. `CookCountCard`

`<article data-part="cook-count">` com:

- Cabeçalho: `display_name` (`font-semibold`), o código `CT-NNNN` em `font-mono`, e o selo da situação: **"EM ANDAMENTO"** (`amber`) ou **"ENVIADA AO ADMINISTRADOR"** (`violet`, para `awaiting_validation`).
- Uma linha por cartão dele (`data-part="cook-card-row"`), na ordem `position`: nome, "{contados} de {total} insumos", barra de progresso e, à direita:
  - cartão não enviado, contagem em andamento: botão **"Abrir"** (`ChevronRight`), que leva a `COOK_CARD_ROUTE_NAME`;
  - cartão enviado: o selo **"ENVIADO"** (`violet`) e `cookCardSubmittedText` embaixo; a linha também abre o cartão, em só leitura.

### 8.3. `CookCardView` (o cartão, `/contagem/minhas/:executionId/cartoes/:cardId`)

- Link de volta: **"Voltar para Minhas contagens"**.
- Lê `useCookExecution(executionId)` e acha o cartão `cardId` entre os cartões dele. Sem o cartão na resposta: o estado da §8.5 ("Este cartão não está com você").
- Cabeçalho: nome do cartão (`h1`), embaixo "{display_name} · {código}", e o selo do cartão (`cardState` da 56: "FALTAM n", "CONTADO" ou "ENVIADO").
- Instruções da contagem, quando houver: `BaseAlert tone="info"`, título "Instruções", com o texto.
- Faixa do envio (cartão enviado): `info`, **"{cookCardSubmittedText}. O cartão está só para leitura."**
- Progresso: "{contados} de {total} insumos" com a barra.
- Abas "Todos" e "Pendentes" e a busca, como na `MeasureView` (`useItemsFilters`), sem a aba de outros cartões.
- Lista: um `MeasureItemCard` por item, `editable` = contagem em andamento e cartão não enviado. O cartão de item não mostra "Estoque atual" (o `CookItemOut` não tem `expected`).
- Indicador de salvamento (`SaveIndicator`), como na medição.
- **"Ler etiquetas"** (`ScanLine`): quando editável e há insumo semipronto no cartão. Abre o `CountLabelReadingDialog` de hoje, com a câmera (Q8A: sem código digitado, que é só do admin).
- **Rodapé** (`data-part="cook-card-footer"`), fixo embaixo no celular: texto "Faltam {n} insumos." ou "Todos os insumos estão medidos." e o botão principal **"Enviar cartão"** (`Send`), quando editável. Com pendentes, o botão abre o `SubmitPendingDialog` (`subject="card"`, Stock-Count 56 §8.6) e "Ver pendentes" troca para a aba "Pendentes". Sem pendentes, abre o `SubmitCardDialog` (§8.4). Depois do envio, a tela fica em só leitura, com a faixa e o aviso "Cartão {nome} enviado.".
- Nenhum valor em nenhum lugar: sem saldo, esperado, diferença, custo, responsável de outros cartões nem lotes (190).

### 8.4. `SubmitCardDialog` para o cozinheiro

Prop nova `self?: boolean` (padrão `false`). Com `self`, o texto do alerta passa a **"Depois de enviado, o cartão fica só para leitura. Se precisar corrigir, avise o administrador: ele pede a recontagem."** O resto do diálogo é o da 56.

### 8.5. Ações, erros e mensagens de limitação

| Situação ou código | Onde | Texto |
|--------------------|------|-------|
| `404 EXECUTION_NOT_FOUND` no detalhe ou nos itens | `CookCardView` | Estado vazio, ícone `SearchX`, título **"Esta contagem não está mais com você"**, texto **"Ela pode ter sido finalizada, cancelada ou validada, ou o cartão foi atribuído a outra pessoa."**, botão "Voltar para Minhas contagens" |
| Cartão ausente do detalhe, ou `403 CARD_NOT_YOURS` (itens, medição, envio) | `CookCardView` | Estado vazio, título **"Este cartão não está com você"**, texto **"O administrador atribuiu este cartão a outra pessoa. Seus cartões estão em Minhas contagens."**, o mesmo botão. A lista é invalidada |
| `404 CARD_NOT_FOUND` | Envio | O mesmo estado do cartão ausente |
| `409 EXECUTION_STATUS_INVALID` | Envio, medição | **"A contagem mudou de situação. Atualize a página."** e o detalhe lido de novo |
| `422 ITEMS_PENDING` | Envio | Diálogo de pendentes com os nomes |
| Endereço de admin ou estoquista | Qualquer | O guarda leva a "Minhas contagens" (§6.1), sem mensagem |
| Contagem validada | Lista | Some da lista (o servidor não a manda); nenhuma mensagem (192: o cozinheiro não vê resultado) |
| Rede | Qualquer | `NETWORK_MESSAGE` (como hoje) |

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Telas próprias do cozinheiro (`CookCountsView`, `CookCardView`), com schemas próprios, em vez de condicionar as telas de admin e estoquista | As respostas do cozinheiro têm outra forma (`cards`, sem `groups`, `progress` nem `responsible`). Um tipo único espalharia `if` por papel em seis telas, e um descuido mostraria valor ao cozinheiro. As telas dele reaproveitam os componentes do item e do cartão |
| D2 | Guardas por `beforeEnter` que redirecionam, não `meta.roles` nas filhas | Resposta Q1 A: o cozinheiro volta à lista dele. O guarda global, com `meta.roles`, mandaria para "Sem permissão" |
| D3 | Uma página de 50, sem paginação | O cozinheiro só vê contagens em andamento ou aguardando validação com cartão dele (Stock-Count 50 D1). Passar de 50 é improvável; a linha "Mostrando 50 de N" cobre o caso |
| D4 | "ENVIADA AO ADMINISTRADOR" no lugar de "Aguardando validação" | O cozinheiro não valida e não vê resultado (192). O texto diz em que pé está, sem prometer um resultado que ele não vai ver |
| D5 | "Enviado por você" quando o próprio cozinheiro enviou; o nome de quem enviou, quando foi o admin | 192 pede "Enviado por [nome]". Para o próprio, "você" lê melhor; o admin que envia no lugar dele (196) aparece pelo nome |
| D6 | A leitura de etiquetas só pela câmera | Q8A (estoquista e cozinheiro sem código digitado); o `CountLabelReadingDialog` já trata o papel |

## 10. Ajustes em outras specs e testes existentes

**Notas de revisão a aplicar ao concluir:** [Stock-Count 07](./SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md) (o cozinheiro entra no módulo; revisa a decisão 13 do ACORDO, como a ADR-004 §2.4 registra).

| Teste | Hoje | Depois |
|-------|------|--------|
| `router.test.ts` ("contagem" com `['admin', 'stockist']`, linha 134) | O cozinheiro fora | `['admin', 'stockist', 'cook']`; o menu do cozinheiro passa a ter "Contagem" (caso 07) |
| `route.test.ts` | Admin e estoquista | Casos 01 a 06 |
| `schemas/item.schema.test.ts` | Dois formatos | Caso 10 |
| `components/MeasureItemCard.test.ts` | `ItemOut` e aberto | Caso 18 |

## 11. Critérios de aceite

- [x] O cozinheiro vê "Contagem" no menu; `/contagem` o leva a "Minhas contagens"; qualquer outra tela da contagem também (casos 01 a 07).
- [x] A lista mostra só as contagens dele, com os cartões dele, sem valores nem responsáveis; vazia, o texto da §8.1 (casos 11 a 14).
- [x] O cartão abre a medição cega, sem "Estoque atual" nem outras contagens; mede, lê etiquetas pela câmera e envia (casos 15 a 21).
- [x] Depois do envio, só leitura com "Enviado por você às HH:MM"; enviado pelo admin, o nome dele (casos 22, 23).
- [x] 404 e 403 viram os estados da §8.5 (casos 24 a 26).
- [x] Admin e estoquista não abrem `/contagem/minhas` (caso 05).
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- [ ] Verificação no navegador (skill `verify`) ao fim da série, no tamanho de celular: um cozinheiro com um cartão mede, envia e vê "Enviado por você"; tenta abrir `/contagem` e `/contagem/execucoes/{id}` e cai na lista dele; depois da validação, a contagem some.

## 12. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `route.test.ts` | Papéis da mãe `contagem` | `['admin', 'stockist', 'cook']` |
| 02 | `route.test.ts` | Cozinheiro em `/contagem` | Vai para `/contagem/minhas` |
| 03 | `route.test.ts` | Cozinheiro em `/contagem/nova`, `/contagem/execucoes/{id}`, `/contagem/execucoes/{id}/grupos/{g}` | Vai para `/contagem/minhas` |
| 04 | `route.test.ts` | Cozinheiro em `/contagem/execucoes/{id}/conferencia` e `/contagem/cmv` | Vai para `/contagem/minhas` |
| 05 | `route.test.ts` | Admin e estoquista em `/contagem/minhas` e no cartão do cozinheiro | Vão para a Visão Geral |
| 06 | `route.test.ts` | Estoquista em `/contagem/cmv` | Visão Geral (como hoje) |
| 07 | `router.test.ts` | Menu do cozinheiro | Inclui "Contagem" |
| 08 | `schemas/cook.schema.test.ts` | `CookExecutionListOut` de exemplo | Passa; sem `responsible`, `progress` nem `groups` no resultado |
| 09 | `schemas/cook.schema.test.ts` | `status: 'completed'` | Falha |
| 10 | `schemas/item.schema.test.ts` | Item sem `other_executions` nem `expected` | Passa pela `executionItemSchema` como `CookItem`; um item aberto continua com `expected` |
| 11 | `views/CookCountsView.test.ts` | Duas contagens, uma com dois cartões | Duas `cook-count`; três `cook-card-row`; nenhum texto "R$", "Estoque atual" ou nome de outro responsável |
| 12 | `views/CookCountsView.test.ts` | Lista vazia | "Nenhum cartão com você agora" e o texto da §8.1 |
| 13 | `views/CookCountsView.test.ts` | `awaiting_validation` | Selo "ENVIADA AO ADMINISTRADOR" |
| 14 | `views/CookCountsView.test.ts` | `total_items: 60` | "Mostrando 50 de 60 contagens." |
| 15 | `views/CookCardView.test.ts` | Cartão em andamento, não enviado | Itens editáveis; sem "Estoque atual"; "Enviar cartão" no rodapé |
| 16 | `views/CookCardView.test.ts` | Instruções preenchidas | Alerta "Instruções" com o texto |
| 17 | `views/CookCardView.test.ts` | Medir um item | `PATCH .../items/{id}` como na medição de hoje |
| 18 | `components/MeasureItemCard.test.ts` | `CookItem` | Sem `data-part="expected"` |
| 19 | `views/CookCardView.test.ts` | "Enviar cartão" com pendentes | `SubmitPendingDialog` do cartão; "Ver pendentes" abre a aba "Pendentes" |
| 20 | `views/CookCardView.test.ts` | "Enviar cartão" sem pendentes, confirmar | `POST .../cards/{id}/submit`; aviso "Cartão {nome} enviado."; tela em só leitura |
| 21 | `views/CookCardView.test.ts` | Cartão com semipronto | Botão "Ler etiquetas"; o diálogo abre sem o campo de código digitado |
| 22 | `utils/cards.test.ts` | `cookCardSubmittedText` com `submitted_by_name` igual ao do usuário | "Enviado por você às 14:32" |
| 23 | `utils/cards.test.ts` | Enviado pelo admin | "Enviado por {admin} às 14:32" |
| 24 | `views/CookCardView.test.ts` | Detalhe `404 EXECUTION_NOT_FOUND` | "Esta contagem não está mais com você" e o botão de volta |
| 25 | `views/CookCardView.test.ts` | `cardId` fora dos cartões do detalhe | "Este cartão não está com você" |
| 26 | `composables/useSubmitCookCard.test.ts` | `403 CARD_NOT_YOURS` | Estado "Este cartão não está com você"; a lista invalidada |
| 27 | `components/SubmitCardDialog.test.ts` | `self` | O texto "Se precisar corrigir, avise o administrador..." |

## 13. Perguntas antes da aprovação

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | Telas próprias para o cozinheiro (D1) ou as telas de admin e estoquista com um modo "cozinheiro"? | **A: telas próprias, reaproveitando os componentes do item e do cartão.** B: um modo por papel nas telas de hoje (menos arquivos, mais `if` e mais risco de mostrar valor). C: uma tela só, com a lista e o cartão juntos (menos navegação, lista longa no celular) |
| P2 | Selo da contagem aguardando validação, para o cozinheiro | **A: "ENVIADA AO ADMINISTRADOR" (D4).** B: "AGUARDANDO VALIDAÇÃO", como para os outros papéis. C: esconder a contagem da lista assim que todos os cartões dele forem enviados (contraria o "Enviado por" visível até a validação, Stock-Count 50 D1) |
