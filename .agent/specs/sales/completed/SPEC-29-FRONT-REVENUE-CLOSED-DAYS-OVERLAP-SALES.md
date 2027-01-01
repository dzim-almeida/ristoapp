# Sales 29 — Valor no registro manual, dias sem vendas e período repetido (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Sales 25](./SPEC-25-MANUAL-REVENUE-SALES.md), [Sales 26](./SPEC-26-CLOSED-DAYS-SALES.md), [Sales 27](./SPEC-27-OVERLAP-CONFIRMATION-SALES.md) |
| Bloqueia     | [Stock-Count 61](../../stock-count/completed/SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md) (liga para "Dias sem vendas"), [Stock-Count 62](../../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões 212 a 219, 227 e P5. **Sem frame no Figma** |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** os textos sobre o CMV % mudam ([Sales 37](./SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md), [Sales 41](./SPEC-41-FRONT-HISTORY-SALES.md), 259), a caixa "São vendas diferentes" passa para a página única, e o diálogo dos dias sem vendas aceita um intervalo inicial ([Sales 41](./SPEC-41-FRONT-HISTORY-SALES.md)).

> **Aprovada em 2026-12-30 pelo usuário**, sem frame no Figma (P5: reaproveitar os componentes de `shared/components`) e com os textos da §8.

---

> **Revisão 1 (2026-12-30), implementação:** (1) `overlap_confirmations` só vai no corpo quando há ids: o backend anterior recusa campo desconhecido, e o frontend pode entrar no ar antes dele. No backend novo, omitir e mandar `[]` é o mesmo. (2) A §8.1 não dá o rótulo do campo do valor: ficou "Total do período". (3) Com um só lançamento além da lista, o texto vai no singular: "Há mais 1 lançamento nesses dias. Confirme o outro no detalhe deste lançamento." (4) A passada no navegador (V2 a V5) fica para a verificação do fim da série.

---

> **Revisão 2 (2026-12-30), navegador:** V2 a V5 feitos em 1.280 px, com Chromium, backend e banco locais; em 390 px, a conferência com o período repetido, o diálogo dos dias (marcar, recusar e desmarcar) e o par pendente nos dois lançamentos. A tabela do histórico e a do consumo esperado rolam de lado no celular; a série não mexeu nelas.

## 1. Objetivo

O admin informa o total vendido no registro manual, marca e desmarca dias sem vendas, e diz quando dois lançamentos do mesmo período são vendas diferentes.

## 2. Escopo

**Dentro do escopo:** as três ações acima nas telas de Vendas, com os avisos na conferência e no detalhe.

**Fora do escopo**
- CMV %, motivos e dia de vendas: Stock-Count 61.
- Selo de pendência na lista do histórico e lembrete que considera dia sem vendas: registrados como sugestão (Sales 26 §2 e 27 §2).
- Componente base novo: nenhum.

## 3. Inventário do Figma

Não há frame. Blocos reaproveitados: `BaseField` com `BaseDecimalInput` (valor), `BaseDialog` com `BaseDateRangePicker` (dias), `BaseAlert` com `BaseCheckbox` e `BaseButton` (período repetido). Espaçamento e cartões seguem as seções vizinhas da mesma tela.

## 4. Estrutura de arquivos

Conferida no código em 2026-12-30. Caminhos em `frontend/src/features/sales/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/ManualRevenueField.vue` + teste | criar | Seção "Valor total vendido" |
| `components/ClosedDaysDialog.vue` + teste | criar | Lista, marcar e desmarcar |
| `components/PendingOverlaps.vue` + teste | criar | Aviso do detalhe, com a confirmação |
| `components/OverlapNotice.vue` + teste | alterar / criar teste | Texto novo e caixa de confirmação na conferência |
| `components/ReviewNotices.vue` + teste | alterar | Repassa a caixa; dias marcados; registro sem valor |
| `composables/useClosedDays.ts`, `useConfirmOverlap.ts` + testes | criar | §7 |
| `composables/useConfirmPosting.ts`, `usePostingPreview.ts` | alterar | Ação `recalculate`; invalida `['stock-count']` |
| `views/NewPostingView.vue`, `ReviewView.vue`, `PostingDetailView.vue`, `SalesView.vue` + testes | alterar | §8 |
| `store.ts`, `utils.ts`, `service.ts`, `constants.ts`, `types.ts`, `fixtures.ts` + testes | alterar | §6 e §7 |
| `schemas/review.schema.ts`, `schemas/manual.schema.ts` | alterar | §6 |
| `schemas/closed-days.schema.ts` + teste | criar | §6 |
| `README.md` | alterar | Componentes e composables |

`ManualEntryPanel.vue` **não muda**: o período e o rodapé já ficam na página (Sales 13 D6), e o valor é do registro inteiro, como o período. `OverlapNotice` é usado por `NewPostingView` (sem `consequence`) e `ReviewNotices` (com).

## 5. Rota e navegação

Nenhuma rota nova. `/vendas?abrir=dias-sem-vendas` abre o diálogo e limpa a URL, como o `?aviso=` de hoje. É por aí que a contagem chega (rota `vendas-historico`).

## 6. Contrato consumido e schemas

| Endpoint | Uso |
|----------|-----|
| `POST /sales/postings`, `/preview` | `revenue` e `overlap_confirmations`; `closed_days` e `overlaps_total` na resposta |
| `POST /sales/postings/{id}/overlap-confirmation` | "São vendas diferentes" no detalhe |
| `GET`, `POST /sales/closed-days`, `DELETE /sales/closed-days/{day}` | Diálogo |

```ts
// review.schema.ts: absent on an older API (the deploys are not at the same instant)
closed_days: z.array(daySchema).default([]),
overlaps_total: z.number().int().default(0),
// postingDetailSchema
pending_overlaps: z.array(overlapSchema).default([]),
pending_overlaps_total: z.number().int().default(0),

// closed-days.schema.ts
export const closedDaySchema = z.object({ day: daySchema, created_at: z.iso.datetime({ offset: true }), created_by_name: z.string() })

// manual.schema.ts: null or blank is fine; "0" is not (Sales 25 D2)
export const manualRevenueSchema = z.string().nullable().superRefine(...)
```

`manualRevenueSchema`: vazio passa; zero ou negativo → "Informe um valor maior que zero ou deixe em branco."; acima de 999.999.999.999,99 → "Valor acima do permitido.".

## 7. Dados

- **Store:** `manualRevenue: Ref<string | null>` e `setManualRevenue`. Volta a `null` em `reset`, `setImport` e ao trocar para arquivo. Só memória, como o resto do rascunho.
- **`buildPostingRequest`:** no manual, inclui `revenue` só quando preenchido. Nunca envia `null`.
- **`useConfirmPosting.confirm(body)`** recebe `{ ...body, overlap_confirmations }`. A conferência continua calculada uma vez, com o corpo sem os ids.
- **`useClosedDays()`**: consulta `salesKeys.closedDays` dos últimos 366 dias, só com o diálogo aberto; mutações `mark(start, end)` e `unmark(day)`. Cada uma invalida `['sales']` e `['stock-count']`.
- **`useConfirmOverlap()`**: `confirm(postingId, otherId)`; grava a resposta em `salesKeys.posting(id)` e invalida `['sales']` e `['stock-count']`.
- `useConfirmPosting` passa a invalidar também `['stock-count']`, escrito como texto, igual ao `useReversePosting`: uma venda nova muda o CMV %.

"Hoje" do diálogo é o dia operacional de São Paulo (vira às 4 h). `utils.ts` ganha `operationalToday(now)`, porque uma feature não importa a outra.

## 8. Componentes e textos

### 8.1. Nova venda, modo manual (`ManualRevenueField`)

Seção depois do período e antes dos itens. Campo com `places = 2`, `fixed`, sufixo `R$`.

- Título: **Valor total vendido (opcional)**
- Apoio: "O total do caixa no período informado. Sem ele, o CMV % das contagens desses dias não aparece. O consumo esperado continua valendo."
- Valor inválido mostra o erro no campo e desliga "Continuar para a conferência".

### 8.2. Conferência (`ReviewNotices`, `OverlapNotice`)

**Período repetido.** O título continua "Já existem vendas lançadas em parte desse período". Na conferência, a lista mostra **todos** os lançamentos recebidos (até 10), porque o admin só confirma o que viu. Na "Nova venda", continuam 3 e "e mais N".

O texto "Lançar de novo conta esses dias duas vezes na comparação da contagem. O sistema só avisa: você decide." sai. No lugar:

> "Você pode lançar mesmo assim. Mas o CMV % e o consumo esperado das contagens desses dias só aparecem depois que você confirmar que são vendas diferentes ou cancelar um dos lançamentos."

Caixa: **"São vendas diferentes"**, com o apoio "Marque se os lançamentos acima não repetem as mesmas vendas (salão e delivery, por exemplo)." Começa desmarcada e não bloqueia "Confirmar lançamento". Marcada, os ids da lista vão em `overlap_confirmations`.

Com `overlaps_total` maior que a lista: "Há mais {N} lançamentos nesses dias. Confirme os outros no detalhe deste lançamento."

**Dia marcado** (`closed_days`), alerta neutro:
- Um: "10/11 está marcado como dia sem vendas. Ao confirmar o lançamento, a marcação é desfeita."
- Vários: "10/11, 11/11 e 12/11 estão marcados como dias sem vendas. Ao confirmar o lançamento, as marcações são desfeitas."

**Sem valor** (`coverage.revenue.percent` nulo), alerta neutro: "Este lançamento não tem valor de venda. O CMV % das contagens desses dias não vai aparecer." No manual, com o link "Informar o valor", que volta para o registro.

### 8.3. Detalhe do lançamento

`PendingOverlaps`, alerta de atenção, só em lançamento confirmado com pendência:

- Título: "Período repetido com outro lançamento"
- Texto: "O CMV % e o consumo esperado das contagens desses dias não aparecem até você resolver. Se for a mesma venda, cancele um dos lançamentos."
- Uma linha por lançamento: "VD-2026-007 (03/11 a 09/11/2026): 08/11 e 09/11 em comum", com o código ligando para o detalhe dele, e o botão **"São vendas diferentes"**.
- Passou de 10: "e mais {N} lançamentos. Eles aparecem aqui depois destes."
- Sucesso: "Confirmado: {código} e {código} são vendas diferentes."

Confirmado e sem valor, alerta neutro: "Este lançamento não tem valor de venda, e por isso o CMV % das contagens desses dias não aparece. Para incluir o valor, cancele e lance de novo."

### 8.4. Dias sem vendas (`SalesView`, `ClosedDaysDialog`)

Botão secundário **"Dias sem vendas"** no cabeçalho, ao lado do ritmo.

- Título: "Dias sem vendas". Descrição: "Marque os dias em que o restaurante não vendeu. Eles contam como lançados, com faturamento zero, no CMV %."
- Campo "Dia ou período" (`BaseDateRangePicker`, `max` = hoje) e botão "Marcar".
- Lista do mais novo para o mais velho: "Ter 10/11/2026", "Marcado por Rafael Souza" e o botão "Desmarcar" (nome acessível "Desmarcar 10/11/2026"). Sem confirmação: marcar de novo desfaz o engano.
- Vazia: "Nenhum dia marcado nos últimos 12 meses."
- Carregando, erro de carga com "Tentar novamente", e ações bloqueadas durante o envio.
- Celular: o diálogo já limita a largura; a lista rola dentro dele.

## 9. Ações e erros

Decisão sempre pelo `code`.

| Ação | Código | Mensagem |
|------|--------|----------|
| Marcar | `DAY_HAS_SALES` | A do servidor, no campo |
| Marcar | `CLOSED_DAYS_INVALID` | A do servidor, no campo |
| Desmarcar | `CLOSED_DAY_NOT_FOUND` | Sem erro: a lista é lida de novo |
| Marcar, desmarcar | outros | "Não foi possível salvar. Tente de novo." |
| Confirmar lançamento | `OVERLAP_INVALID`, `POSTING_NOT_FOUND` | "Um dos lançamentos repetidos mudou. Calcule a conferência de novo.", com o botão "Calcular de novo", que refaz a conferência e desmarca a caixa |
| "São vendas diferentes" no detalhe | `OVERLAP_INVALID`, `POSTING_NOT_FOUND`, `POSTING_ALREADY_REVERSED` | "O lançamento mudou. Os dados foram atualizados.", com o detalhe lido de novo |
| Idem | outros | "Não foi possível confirmar. Tente de novo." |

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma caixa para todos os sobrepostos da conferência; um botão por par no detalhe | Na conferência, o caso comum é uma resposta só. O caso misto se resolve no detalhe |
| D2 | A caixa nasce desmarcada | Confirmar é uma declaração do admin (217); nunca por omissão |
| D3 | Aviso de "sem valor" também para arquivo sem valores | O efeito no CMV % é o mesmo |
| D4 | "Dias sem vendas" em diálogo, não em tela própria | Poucos itens e uma ação. Evita rota e menu novos |
| D5 | Campos novos com `.default(...)` no zod | Vercel e Render não publicam no mesmo instante; sem isso a conferência quebraria na troca |

## 11. Critérios de aceite

- [x] Registro manual com valor vai com `revenue`; sem valor, o corpo é o de hoje.
- [x] Nenhum par é confirmado sem o admin marcar a caixa ou clicar no botão.
- [x] Os ids enviados são exatamente os da lista mostrada.
- [x] O texto "O sistema só avisa: você decide." não existe mais no código.
- [x] Marcar, desmarcar, confirmar par e confirmar lançamento relêem Vendas e Contagem.
- [x] Teclado e leitor de tela: rótulo em todos os campos, avisos com `live`.
- [x] Vendas continua só do admin (guarda atual).
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes.
- [x] No navegador (skill `verify`, junto com a série): os fluxos V2 a V5 do [roteiro](../ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md), também em 390 px.

## 12. Casos de teste

Relógio fixo (`vi.setSystemTime`) onde houver "hoje".

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `utils.test.ts` | `buildPostingRequest` manual com valor, sem valor e com texto vazio |
| 02 | `utils.test.ts` | `operationalToday` às 3 h e às 5 h de São Paulo |
| 03 | `store.test.ts` | O valor some ao trocar para arquivo, ao importar e no `reset`; fica ao mudar o período |
| 04 | `manual.schema` (em `utils.test.ts` ou teste próprio) | Vazio, `0.00`, `0.01`, acima do limite |
| 05 | `closed-days.schema.test.ts`, `service.test.ts` | Contrato das três rotas e o caminho com o dia |
| 06 | `service.test.ts` | Conferência e detalhe sem os campos novos passam no schema |
| 07 | `NewPostingView.test.ts` | O campo só aparece no manual; valor inválido desliga o continuar |
| 08 | `ReviewNotices.test.ts` | Texto novo; 5 sobrepostos, os 5 na lista; total 12 com a frase dos outros |
| 09 | `ReviewView.test.ts` | Confirmar sem marcar: `overlap_confirmations` vazio; marcando: os ids da lista |
| 10 | `ReviewView.test.ts` | `OVERLAP_INVALID`: mensagem, "Calcular de novo" refaz a prévia e desmarca a caixa |
| 11 | `ReviewNotices.test.ts` | Um e três dias marcados; lançamento sem valor, manual e arquivo |
| 12 | `PendingOverlaps.test.ts` | Linhas, dias em comum, total maior que 10; nada sem pendência |
| 13 | `PostingDetailView.test.ts` | Confirmar um par tira a linha e mostra o aviso; cancelado não mostra pendência |
| 14 | `PostingDetailView.test.ts` | Código de erro do par: relê e avisa |
| 15 | `ClosedDaysDialog.test.ts` | Lista, vazio, erro de carga, marcar um dia e um intervalo, desmarcar |
| 16 | `ClosedDaysDialog.test.ts` | `DAY_HAS_SALES` no campo; `CLOSED_DAY_NOT_FOUND` sem erro |
| 17 | `SalesView.test.ts` | `?abrir=dias-sem-vendas` abre e limpa a URL |
| 18 | `useConfirmPosting`, `useClosedDays`, `useConfirmOverlap` | Invalidam `['sales']` e `['stock-count']` |

**Testes existentes que mudam:** `ReviewNotices.test.ts` ("warns of a repeated period…") e `ReviewView.test.ts` (linha 118) afirmam o texto antigo; `fixtures.ts` (`preview`, `posting`) ganha os campos.

## 13. Ajustes em outras specs

Ao concluir: notas de revisão na [Sales 13](./SPEC-13-FRONT-MANUAL-ENTRY-SALES.md), na [Sales 14](./SPEC-14-FRONT-REVIEW-RESULT-SALES.md) e na [Sales 21](./SPEC-21-FRONT-ANALYTIC-SALES-SALES.md).
