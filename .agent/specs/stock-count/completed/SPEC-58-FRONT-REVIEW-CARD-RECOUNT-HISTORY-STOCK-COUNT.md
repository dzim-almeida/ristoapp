# Stock-Count 58 — Conferência e resultado por cartão, recontagem por cartão e textos do corte na finalização

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 56](./SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md) (`cardSchema`, `utils/cards`, finalização); [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) (recontagem reatribui o cartão, corte na finalização, sai `recounted_after_cut`); [Stock-Count 54](./SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) (`useResponsibles` com `withCooks`, `RESPONSIBLE_ROLE_LABELS`) |
| Bloqueia     | — (última spec de frontend da série) |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **195**, **197**, **201**, **202**, **204** e decisão 8 (mensagens de limitação); [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.3 e §2.6. **Sem frame:** design dispensado (decisão 203) |


> **Revisão 1 (2026-12-21) — notas da implementação:**
> - `recountNotice(cardNames, responsibleName)` perdeu o terceiro parâmetro (`itemCount`) da §6.1: o texto não usa a quantidade, que o aviso já traz em "Recontagem de {n} itens pedida." Sem cartão, devolve "A contagem voltou para {nome}." (o texto de antes), e um cartão só fala no singular ("O cartão A voltou para os responsáveis" vira "... para o responsável").
> - Arquivos de apoio fora da tabela §3: `cardsOfItems` em `utils/cards.ts` (os cartões dos itens marcados, sem repetir, na ordem congelada, para o aviso da recontagem em lote); `executionWithCards` e `executionWithoutCards` em `test-support/fixtures/review.ts`; e a regra do `RECOUNT_RESPONSIBLE_INVALID` por cartão está num getter do mapa de mensagens de `useRequestRecount(withCards)`, que recebe `byCard` da tela (a contagem carrega depois do composable).
> - O diálogo de recontagem usa um segundo observador `useResponsibles(ref(true), { withCooks: true })` na `ReviewView`, porque o `AssignDialog` da mesma tela continua sem cozinheiro (mesma chave de cache, `select` por observador). Sem cartões, o próprio `RecountBatchDialog` tira o cozinheiro da lista (Stock-Count 51 D6), em vez de a tela passar `withCooks` conforme `hasCards`.
> - `ResultHeader`: só o texto do estoquista sem responsabilidade mudou ("foi finalizada"). O texto de quem é o responsável da contagem ("Você enviou esta contagem...") ficou como está, porque a spec não define outro. Com a finalização só do admin, ele já não descreve o que aconteceu: aguarda decisão do usuário.
> - O caso 04 (contagem antiga sem responsável) vale pelo `hasCards` (`utils/cards.test.ts`) e pelas telas: `ReviewView` e `ResultView` não montam o bloco e mantêm "Filtrar por grupo" (caso 20). O `CardsSummary` não decide se aparece.
> - Verificação no navegador (§11): **não feita**. A spec a pede ao fim da série, com a skill `verify` (roteiro §6).

> **Revisão (2026-12-31):** o pedido de recontagem em lote também sai do rodapé da gaveta de pendências ("Pedir recontagem (N)"); o diálogo e o corpo não mudam.

> **Revisão (2026-12-31):** nos textos de tela, "cartão" passa a ser "grupo" (a parte da contagem que alguém mede e envia). Identificadores, códigos `CARD_*`, rotas e contrato não mudam.

---

## 1. Objetivo

1. **Conferência agrupada por cartão** (195): a conferência e o resultado mostram os cartões da contagem (responsável, quem enviou e quando) e filtram a tabela por cartão. A validação continua uma só, por contagem, tudo ou nada (195; decisões 52 e 53 da baixa).
2. **Recontagem por cartão** (195): pedir recontagem reabre o cartão de cada item. Trocar o responsável reatribui **esses cartões**, não a contagem inteira, e pode escolher um cozinheiro. Os outros cartões ficam como estão.
3. **Corte na finalização** (204): os textos que hoje dizem "primeiro envio" passam a dizer "finalização". Sai o aviso "recontado depois do corte" (Stock-Count 51 D2).
4. **Histórico** (197, 201): contagem antiga continua legível; cartão sem responsável aparece como "Sem responsável gravado"; o estorno não mexe nos cartões, que ficam como histórico.

## 2. Escopo

**Dentro do escopo**
- Bloco "Cartões" na conferência (`ReviewView`) e no resultado (`ResultView`).
- Filtro por cartão no lugar do filtro por grupo, nas contagens com cartões.
- `RecountBatchDialog` e `useRequestRecount` com a regra por cartão.
- `WarningsDrawer`, `utils/review.ts` e `pendings.schema.ts` sem `recounted_after_cut`.
- Textos do corte e da finalização na conferência, no resultado e no cabeçalho.
- Rótulo "Responsável da contagem" nos cabeçalhos.

**Fora do escopo**
- Regras da validação, das pendências, do estorno e do relatório: sem mudança (202, 197).
- Cozinheiro: não vê conferência nem resultado (192, Stock-Count 57).
- Progresso, medição e envio: Stock-Count 56.

## 3. Arquivos afetados

Conferidos no código em 2026-12-21 (branch `feat/stock-count-remodel`, com as Stock-Count 54 a 57 aprovadas e ainda não implementadas). Caminhos relativos a `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/CardsSummary.vue` (+ `.test.ts`) | criar | O bloco "Cartões" (§8.1) |
| `components/ResultFilters.vue` | alterar | "Filtrar por cartão" nas contagens com cartões (§8.2) |
| `components/RecountBatchDialog.vue` | alterar | Coluna "Cartão", opção "Manter o responsável de cada cartão", cozinheiros, textos (§8.3) |
| `composables/useRequestRecount.ts` | alterar | Aviso por cartão; mensagem de `RECOUNT_RESPONSIBLE_INVALID` (§8.3) |
| `utils/cards.ts` | alterar | `cardOfItem`, `recountNotice`, `hasCards` (§6.1) |
| `utils/review.ts` | alterar | Sai o caso `recounted_after_cut`; comentário do corte (§6.2) |
| `schemas/pendings.schema.ts` | alterar | `WarningOut.kind` sem `recounted_after_cut` (§5) |
| `schemas/execution.schema.ts` | alterar | Comentário de `cut_at`: a primeira finalização (204) |
| `components/ReviewHeaderCards.vue` | alterar | "Responsável da contagem"; legenda do corte "finalização" (§8.4) |
| `components/ExecutionHeaderCard.vue` | alterar | "Responsável da contagem" (§8.4) |
| `components/ResultHeader.vue` | alterar | Texto do estoquista depois da finalização (§8.4) |
| `views/ReviewView.vue` | alterar | `CardsSummary`; diálogo de recontagem com cartões; estado vazio "finalizada" (§8.5) |
| `views/ResultView.vue` | alterar | `CardsSummary`; estado vazio "finalizada" (§8.5) |
| `test-support/fixtures/review.ts` | alterar | Execução com cartões de responsáveis diferentes, um enviado pelo admin; uma antiga sem responsável |
| `README.md` (da feature) | alterar | `CardsSummary`; a recontagem por cartão |
| Testes (§12) | criar e alterar | Conforme a tabela |

**Sem mudança:** `ValidateDialog.vue` (o texto dele fala do corte gravado, que agora é a finalização, sem citar o envio; conferido), `ReverseCountDialog.vue`, `ReversedNotice.vue`, `CountReportView.vue` e o CMV (o título já vem da Stock-Count 54), `EventTimeline.vue` (os textos novos vêm da Stock-Count 56 §8.9).

## 4. Inventário (sem Figma)

Dispensado (sem Figma nesta série, decisão 203). O bloco "Cartões" segue o estilo dos cartões da conferência (`ReviewHeaderCards`) e do progresso (Stock-Count 56 §8.2), sem as ações. Textos desta spec.

## 5. Contrato consumido

| Rota | Mudança que a tela trata |
|------|--------------------------|
| `GET /stock-count/executions/{id}` | `groups[]` com `responsible`, `submitted_at`, `submitted_by_name` (já no `cardSchema` da 56) |
| `GET .../executions/{id}/items?group_id=` | O id do cartão como filtro (o mesmo `group_id` de hoje) |
| `POST .../executions/{id}/recount` (lote) | `responsible_id` reatribui o cartão de cada item; sem ele, cada cartão fica com quem está. Responde `422 RECOUNT_RESPONSIBLE_INVALID` com a mensagem que inclui o cozinheiro quando o item tem cartão (Stock-Count 51 §4.3) |
| `GET .../executions/{id}/pendings` | `warnings[].kind` sem `recounted_after_cut` (Stock-Count 51 D2) |
| `GET /stock-count/responsibles` | Com cozinheiros (`withCooks` no diálogo de recontagem) |

```ts
// schemas/pendings.schema.ts
  kind: z.enum(['order_open_at_cut', 'order_completed_while_measuring', 'consumption_below_estimate', 'purchase_after_marker']),
```

Um `recounted_after_cut` vindo de um servidor antigo quebra o schema. Não há servidor antigo depois da série (um PR para a `develop` com backend e frontend juntos).

## 6. Especificação técnica

### 6.1. `utils/cards.ts`

```ts
/** The count was divided by responsible (Stock-Count 49 on): at least one card has one. Old counts: none (decision 201). */
export const hasCards = (execution: Pick<Execution, 'groups'>): boolean => execution.groups.some((card) => card.responsible !== null)

/** The card of a result item: its first frozen group, the lowest position (Stock-Count 50 D4). Null: no card. */
export function cardOfItem(item: Pick<ResultItem, 'groups'>, cards: Card[]): Card | null

/**
 * The notice after a recount (decision 195): "Os cartões Laticínios e Hortifruti voltaram para Ana Souza."
 * or, keeping each one's responsible, "Os cartões Laticínios e Hortifruti voltaram para os responsáveis."
 * One card: "O cartão Laticínios voltou para ...". No card (an old count): the text of today.
 */
export function recountNotice(cardNames: string[], responsibleName: string | null, itemCount: number): string
```

`cardOfItem` procura, entre os `groups` do item (`refSchema`, os grupos congelados), o cartão de menor `position` da execução. A ordem da lista de nomes em `recountNotice` é a ordem congelada dos cartões, sem repetir.

### 6.2. `utils/review.ts`

- Sai o `case 'recounted_after_cut'` de `warningText`.
- O comentário "F11: the first submission writes the cut when it arrives" passa a "the first finalization writes the cut (remodeling decision 204)". A regra (o corte aparece quando a API o grava) não muda.

## 7. Dados

Sem consulta nova. A conferência e o resultado já leem a execução (`useExecution`) com os cartões. O diálogo de recontagem usa `useResponsibles(isAdmin, { withCooks: hasCards(execution) })`: com cartões, o cozinheiro pode ser escolhido (189); sem cartões, o responsável é da contagem e o cozinheiro não entra (Stock-Count 51 D6).

## 8. Componentes e telas

### 8.1. `CardsSummary` ("Cartões")

Props: `cards: Card[]`, `now: Date`, `activeCardId: string | null`. Emite `select: [cardId: string | null]`.

- Só aparece com `hasCards` (contagem antiga sem responsável: não aparece; a tabela e o filtro por grupo ficam como hoje).
- Título **"Cartões"**; subtítulo **"Cada cartão foi medido e enviado pelo seu responsável. A validação vale para a contagem inteira."**
- Uma linha por cartão, na ordem congelada (`data-part="summary-card"`): nome; `cardResponsibleText` (56); `cardSubmittedText` (56) ou, sem envio, **"Não enviado"** (só acontece numa contagem que voltou para recontagem); "{contados} de {total} insumos".
- Clicar numa linha filtra a tabela por aquele cartão (`select(card.id)`), e a linha fica marcada (`aria-pressed`). Clicar de novo tira o filtro (`select(null)`).
- No celular, as linhas empilham; no desktop, uma grade de até três colunas.

### 8.2. `ResultFilters`

- Prop nova `byCard: boolean` (= `hasCards`).
- Com `byCard`: rótulo **"Filtrar por cartão"** e a primeira opção **"Todos os cartões"**. Sem: o de hoje ("Filtrar por grupo", "Todos os grupos").
- O filtro e o `CardsSummary` usam o mesmo `groupId` da URL (`?grupo=`, sem mudança de palavra): marcar um atualiza o outro.

### 8.3. `RecountBatchDialog` e `useRequestRecount`

Props novas: `cards: Card[]` (vazio numa contagem antiga). `current` continua, para a contagem sem cartão.

**Com cartões:**
- Descrição: **"Os cartões destes itens voltam para medição. Os outros cartões não mudam. Depois de medidos, os cartões são enviados de novo e você finaliza de novo."**
- A tabela dos itens ganha a coluna **"Cartão"** (`cardOfItem(...).name`).
- Campo **"Responsável pela recontagem"**: primeira opção **"Manter o responsável de cada cartão"** (valor `null`, o padrão), depois cada pessoa (admin, estoquista e cozinheiro, `RESPONSIBLE_ROLE_LABELS`). Ajuda: **"Escolher alguém reatribui os cartões destes itens a essa pessoa."**
- Confirmar emite `(reason, responsibleId | null, responsibleName | null)`.

**Sem cartões (contagem antiga ainda aberta):** o diálogo de hoje, com o responsável da contagem marcado "(atual)" e a ajuda **"Trocar o responsável reatribui a contagem inteira."** (a regra de hoje, Stock-Count 51 §4.3).

**Aviso depois do pedido** (`useRequestRecount.batch.recount`), levado ao progresso:

| Caso | Aviso |
|------|-------|
| Com cartões, sem troca | "Recontagem de {n} itens pedida. {recountNotice(cartões, null)}" → "Os cartões A e B voltaram para os responsáveis." |
| Com cartões, com troca | "Recontagem de {n} itens pedida. Os cartões A e B voltaram para {nome}." |
| Sem cartões | O aviso de hoje ("A contagem voltou para {nome}.") |

**Erros:**

| Código | Texto |
|--------|-------|
| `RECOUNT_RESPONSIBLE_INVALID` com cartões | "Escolha um responsável ativo (administrador, estoquista ou cozinheiro)." |
| `RECOUNT_RESPONSIBLE_INVALID` sem cartões | "Escolha um administrador ou estoquista ativo." (como hoje) |
| `ITEM_VERSION_CONFLICT`, `RECOUNT_NOT_ALLOWED` | Como hoje |

A função `recount` de um item só (sem lote), que nenhuma tela chama hoje (conferido: a conferência marca itens e pede em lote), segue as mesmas regras de aviso e erro.

### 8.4. Cabeçalhos

| Onde | Hoje | Agora |
|------|------|-------|
| `ReviewHeaderCards`, cartão do responsável | Rótulo "Responsável" | **"Responsável da contagem"** |
| `ReviewHeaderCards`, cartão do corte | Legenda "primeiro envio" | **"finalização"** |
| `ExecutionHeaderCard` | Rótulo "Responsável" | **"Responsável da contagem"** (os cartões mostram o responsável de cada um, Stock-Count 56) |
| `ResultHeader` (estoquista, aguardando validação) | "Esta contagem foi enviada. O administrador vai conferir e validar..." | **"Esta contagem foi finalizada. O administrador vai conferir e validar. Aqui você só consulta o resultado."** |

### 8.5. `ReviewView` e `ResultView`

- `CardsSummary` logo acima da tabela, com `activeCardId` = o filtro de grupo da URL.
- `ResultFilters` com `byCard`.
- Estado vazio "resultado antes do envio" (hoje "O resultado só aparece depois que a contagem é enviada. Termine as medições e envie a contagem..."): **"O resultado só aparece depois que a contagem é finalizada. Os responsáveis enviam os cartões e o administrador finaliza a contagem."**
- `RecountBatchDialog` recebe `cards` e os responsáveis com `withCooks` (§7).
- A validação, as pendências, os avisos, a exclusão, as rodadas e o estorno não mudam.

### 8.6. Mensagens de limitação (decisão 8)

| Situação | Onde | Texto |
|----------|------|-------|
| Cartão que voltou para recontagem, não reenviado | `CardsSummary` | "Não enviado" na linha; a conferência não abre enquanto a contagem está em andamento (como hoje) |
| Contagem estornada | Resultado | `ReversedNotice` de hoje; os cartões continuam no `CardsSummary` com os envios gravados (197) |
| Cartão antigo sem responsável | `CardsSummary` não aparece; filtro por grupo | — (201) |

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Bloco "Cartões" acima da tabela, que filtra por cartão, em vez de uma tabela dividida em seções por cartão | 195 pede a tela agrupada por cartão. O bloco mostra o agrupamento (quem mediu, quando enviou) e o filtro leva aos itens, sem refazer a tabela, a paginação, as gavetas e a seleção de recontagem, que são por item |
| D2 | "Manter o responsável de cada cartão" como padrão da recontagem | 195: a recontagem reabre o cartão; sem troca, cada cartão volta para quem já o tinha. É o caso comum |
| D3 | O cozinheiro entra na lista do diálogo de recontagem só nas contagens com cartões | O servidor aceita o cozinheiro como responsável de cartão, nunca da contagem (Stock-Count 51 D6) |
| D4 | O filtro continua com a palavra `grupo` na URL | O id é o mesmo (o grupo congelado é o cartão); mudar a palavra quebraria links salvos sem ganho |
| D5 | `recounted_after_cut` sai do schema, em vez de ficar tolerado | O servidor não o emite mais (Stock-Count 51 D2) e a série vai num PR único; deixar o valor esconderia um texto que não vale mais (204) |

## 10. Ajustes em outras specs e testes existentes

**Notas de revisão a aplicar ao concluir:** [Stock-Count 11](./SPEC-11-FRONT-REVIEW-VALIDATION-STOCK-COUNT.md) (recontagem reatribui o cartão), [Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md) (sai o aviso "recontado depois do corte") e [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) (legenda do corte: "finalização").

| Teste | Hoje | Depois |
|-------|------|--------|
| `components/RecountBatchDialog.test.ts` | "Trocar o responsável reatribui a contagem inteira." | Casos 06 a 10; o caso de hoje vale para a contagem sem cartões |
| `composables/useRequestRecount.test.ts` | "A contagem voltou para {nome}." | Casos 11 a 13 |
| `utils/review.test.ts` | Texto de `recounted_after_cut` | O caso sai |
| `schemas/pendings.schema.test.ts` | — | Caso 14 |
| `components/ResultFilters.test.ts` | Grupo | Caso 05 |
| `components/ReviewHeaderCards.test.ts`, `ExecutionHeaderCard.test.ts`, `ResultHeader.test.ts` | Textos de hoje | Casos 16 a 18 |
| `views/ReviewView.test.ts` (pelo `review-view-harness.ts`), `views/ResultView.test.ts` | Sem cartões | Casos 19 a 21 |

## 11. Critérios de aceite

- [x] Conferência e resultado mostram os cartões com responsável e envio, e filtram a tabela por cartão; contagem antiga sem responsável fica como hoje (casos 01 a 05, 19 a 21).
- [x] Recontagem por cartão: coluna "Cartão", "Manter o responsável de cada cartão" por padrão, cozinheiros na lista, aviso pelos cartões (casos 06 a 13).
- [x] Sem `recounted_after_cut` no schema e nos textos (caso 14).
- [x] Textos do corte e da finalização (casos 16 a 18, 21).
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- [ ] Verificação no navegador (skill `verify`) ao fim da série: conferir uma contagem com dois cartões, pedir recontagem de um item de um deles para um cozinheiro, ver o outro cartão continuar enviado, reenviar, finalizar de novo e validar.

## 12. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `components/CardsSummary.test.ts` | Dois cartões enviados, um pelo admin | Duas linhas com "Responsável: ..." e "Enviado por ... às HH:MM" |
| 02 | `components/CardsSummary.test.ts` | Cartão reaberto | "Não enviado" |
| 03 | `components/CardsSummary.test.ts` | Clicar numa linha, e de novo | `select(id)` com `aria-pressed="true"`; depois `select(null)` |
| 04 | `components/CardsSummary.test.ts` | Execução sem nenhum responsável (antiga) | `hasCards` falso; a tela não monta o bloco (caso 20) |
| 05 | `components/ResultFilters.test.ts` | `byCard` | "Filtrar por cartão" e "Todos os cartões"; sem `byCard`, o texto de hoje |
| 06 | `components/RecountBatchDialog.test.ts` | Com cartões | Descrição da §8.3; coluna "Cartão" com o nome do cartão de cada item |
| 07 | `components/RecountBatchDialog.test.ts` | Opções do responsável | Primeira "Manter o responsável de cada cartão", marcada; cozinheiros na lista com "(Cozinheiro)" |
| 08 | `components/RecountBatchDialog.test.ts` | Confirmar sem trocar | `confirm(motivo, null, null)` |
| 09 | `components/RecountBatchDialog.test.ts` | Confirmar com um cozinheiro | `confirm(motivo, id, nome)` |
| 10 | `components/RecountBatchDialog.test.ts` | Sem cartões | O diálogo de hoje, sem cozinheiros e com "(atual)" |
| 11 | `utils/cards.test.ts` | `recountNotice(['Laticínios', 'Hortifruti'], 'Ana Souza', 3)` e com `null` | "Os cartões Laticínios e Hortifruti voltaram para Ana Souza." e "... voltaram para os responsáveis." |
| 12 | `utils/cards.test.ts` | `recountNotice` com um cartão | "O cartão Laticínios voltou para ..." |
| 13 | `composables/useRequestRecount.test.ts` | `RECOUNT_RESPONSIBLE_INVALID` com e sem cartões | Os dois textos da §8.3 |
| 14 | `schemas/pendings.schema.test.ts` | Aviso `recounted_after_cut` | Falha; os outros quatro passam |
| 15 | `utils/cards.test.ts` | `cardOfItem` com o item em dois grupos congelados | O de menor `position`; sem grupo, `null` |
| 16 | `components/ReviewHeaderCards.test.ts` | Cabeçalho | "Responsável da contagem"; legenda "finalização" no corte |
| 17 | `components/ExecutionHeaderCard.test.ts` | Cabeçalho | "Responsável da contagem" |
| 18 | `components/ResultHeader.test.ts` | Estoquista, aguardando validação | "Esta contagem foi finalizada. O administrador vai conferir e validar..." |
| 19 | `views/ReviewView.test.ts` | Contagem com cartões; clicar no cartão B | Bloco "Cartões"; a lista pede `group_id=B` e o filtro mostra B |
| 20 | `views/ResultView.test.ts` | Contagem antiga sem responsável | Sem bloco "Cartões"; filtro "Filtrar por grupo" |
| 21 | `views/ResultView.test.ts` | Execução em andamento (sem resultado) | Estado vazio "O resultado só aparece depois que a contagem é finalizada..." |

## 13. Perguntas antes da aprovação

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | Como a conferência mostra o agrupamento por cartão (195)? | **A: bloco "Cartões" acima da tabela, que filtra por cartão (D1).** B: a tabela dividida em seções por cartão, com o cabeçalho de cada uma (mais fiel ao "agrupada", mas refaz a paginação, a seleção de recontagem e as gavetas, que são por item). C: só o filtro por cartão, sem bloco (não mostra quem enviou nem quando) |
| P2 | Padrão do responsável no pedido de recontagem | **A: "Manter o responsável de cada cartão" (D2).** B: o admin que pede (ele assume os cartões dos itens). C: obrigar a escolher alguém a cada pedido |
