# Stock-Count 61 — Dia de vendas, faturamento e CMV % nas telas

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md), [Sales 29](../../sales/completed/SPEC-29-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md) |
| Bloqueia     | [Stock-Count 62](../SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões 205 a 211, 216, **218**, 219, 221, 222, 224, 227 e P5. **Sem frame no Figma** |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) 239 e 258):** texto do faturamento a confirmar, e "Com ficha" vira "Faturamento com ficha ou revenda" ([Stock-Count 64](../SPEC-64-FRONT-REVENUE-LABELS-STOCK-COUNT.md)).

> **Aprovada em 2026-12-30 pelo usuário**, sem frame no Figma (P5) e com os textos da §8.

> **Revisão 1 (2026-12-30) — CMV % do período (decisão do usuário, 222 corrigida):** o cartão mostra a porcentagem dos ciclos confiáveis e diz quantos entraram, em vez de sumir quando falta um. Mudam a §8.6, a D5, a §11 e o caso 15.

---

> **Revisão 2 (2026-12-30, implementação; divergências sem mudança de contrato):** (a) com dois fechamentos sem dia confirmado, os botões dizem "Confirmar o dia de CT-0036" e "Confirmar o dia de CT-0041", porque dois botões iguais não dizem qual abre o quê (§8.4); (b) o campo do dia só começa no dia confirmado quando ele ainda está dentro dos limites; fora deles (medição refeita), começa no sugerido (§8.2); (c) um motivo conhecido que chegue sem o detalhe, ou um ciclo sem CMV % e sem motivo, mostra o texto geral; (d) entraram `useSetSalesDay`, `utils/sales.ts` e o `README.md` da feature, como na §5; o teste `CmvSummaryCards.test.ts` é novo.

> **Revisão 3 (2026-12-30), navegador:** CMV por período, ciclo, relatório e resultado conferidos em 390, 768 e 1.280 px, sem rolagem lateral. Os fluxos do roteiro foram ensaiados com a leitura ligada **só na memória** de um servidor local, sem religar: V6, V7, V9, V10 (estoquista e outra empresa) e V8 passaram; do V1, só a sugestão do próprio dia e "Confirmar depois" (a véspera depende da hora). O critério continua com a Stock-Count 62.

## 1. Objetivo

O admin confirma o último dia de vendas ao finalizar um fechamento, ou corrige depois. As telas de CMV e do relatório mostram faturamento, CMV % e quanto dele tem ficha. Quando não há CMV %, mostram o motivo e o caminho para resolver.

## 2. Escopo

**Dentro do escopo:** finalização, resultado, CMV por período, ciclo e relatório da contagem.

**Fora do escopo**
- Telas do cozinheiro e do estoquista: nada muda.
- Gráfico de barras dos ciclos (`CmvCyclesChart`): continua em R$.
- Escolher o período do CMV: a tela segue com os últimos 366 dias. Consequência na D5.
- "Não explicado" por insumo na tabela de consumo: a tela não o mostra hoje, e o acordo pede só o esperado.

## 3. Regra de exibição

**A API decide.** Com a leitura desligada, `sales_day`, `sales` e `composition.sales` vêm nulos, e a tela fica **exatamente** como hoje: sem campo, sem coluna, sem cartão, e "Vendas –" na legenda da composição. Não há constante no frontend.

No relatório de contagem parcial não há ciclo. Ali, a leitura está ligada quando algum insumo tem `expected` ou `sales_gaps`.

## 4. Inventário do Figma

Não há frame. Blocos reaproveitados: `BaseField` com `BaseSelect` (dia), `BaseAlert` (motivos), os cartões de `CmvSummaryCards`, o cartão `CycleCmvCard`, `BaseTable`.

## 5. Estrutura de arquivos

Conferida no código em 2026-12-30. Caminhos em `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/SalesDayField.vue` + teste | criar | O campo do dia, usado nos dois diálogos |
| `components/SalesDayCard.vue`, `SalesDayDialog.vue` + testes | criar | Mostrar, confirmar e corrigir no resultado |
| `components/CycleSalesPanel.vue` + teste | criar | Faturamento, CMV %, cobertura e motivos |
| `components/FinalizeDialog.vue` + teste | alterar | Campo do dia |
| `components/CmvSummaryCards.vue` + teste | alterar / criar teste | Cartão do CMV % do período |
| `components/CycleCmvCard.vue`, `CyclesTable.vue`, `ReportConsumptionTable.vue` + testes | alterar | §8 |
| `composables/useFinalizeExecution.ts` | alterar | `finalize(id, lastSalesDay)` |
| `composables/useSetSalesDay.ts` + teste | criar | `PATCH` |
| `views/ExecutionProgressView.vue`, `ResultView.vue`, `CycleDetailView.vue` + testes | alterar | §8 |
| `service/items.ts`, `service/index.test.ts` | alterar | Corpo da finalização; `setSalesDay` |
| `schemas/execution-detail.schema.ts`, `cmv.schema.ts` + testes | alterar | §6 |
| `utils/cmv.ts`, `events.ts`, `report.ts` + testes; `utils/sales.ts` + teste; `utils/index.ts` | alterar / criar | Textos e opções |
| `constants.ts` | alterar | Rotas de vendas por nome; `RING_TONE_CLASSES.sales` |
| `test-support/fixtures/{cmv,executions,report}.ts`, `README.md` | alterar | Campos novos |

`PeriodCmvView` e `CountReportView` não mudam: os componentes filhos recebem os dados pelas props atuais. `schemas/report.schema.ts` não muda: `cycle` usa o `cycleSchema`, e `sales_gaps` já é texto livre.

## 6. Contrato consumido e schemas

| Endpoint | Uso |
|----------|-----|
| `POST /stock-count/executions/{id}/submit` | `{ last_sales_day }` quando o campo aparece |
| `PATCH /stock-count/executions/{id}/sales-day` | Confirmar ou corrigir |
| `GET` do detalhe, do CMV, do ciclo e do relatório | Campos novos |

```ts
// execution-detail.schema.ts
export const salesDaySchema = z.object({
  suggested: daySchema.nullable(), confirmed: daySchema.nullable(),
  earliest: daySchema, latest: daySchema, spans_days: z.boolean(),
})
// in executionSchema; absent on an older API reads as null
sales_day: salesDaySchema.nullable().default(null),

// cmv.schema.ts
// cycleCompositionSchema
sales: decimalTextSchema.nullable().default(null),
// cycleSchema
sales: cycleSalesSchema.nullable().default(null),
// cmvCyclesSchema
sales: periodSalesSchema.nullable().default(null),
```

`cycleSalesSchema` e `periodSalesSchema` espelham `CycleSalesOut` e `PeriodSalesOut` (Stock-Count 60 §5). `reasons` é `z.array(z.string())`: um motivo desconhecido vira o texto geral, nunca erro. O schema do cozinheiro (`cook.schema.ts`) não ganha nada.

## 7. Dados e rota

- `finalizeExecution(id, lastSalesDay?)`: sem o campo na tela, chama sem corpo, como hoje. Com ele, envia `{ last_sales_day: dia ou null }`.
- `useSetSalesDay()` sobre `useExecutionAction`, que já invalida `['stock-count']` inteiro.
- Rotas de vendas por nome, com `router.hasRoute`: `vendas-lancamento` (`params.postingId`), `vendas-novo` e `vendas-historico` com `?abrir=dias-sem-vendas`. Sem a rota, o texto aparece sem link.
- "Confirmar o dia" leva ao resultado do fechamento (`contagem-resultado`) com `state: { action: 'sales-day' }`, o mecanismo que a tela já usa para corrigir e estornar.

## 8. Componentes e textos

### 8.1. O campo do dia (`SalesDayField`)

`BaseSelect` com um dia por opção, de `latest` a `earliest`: "Ter 24/11/2026". Os limites da API são poucos dias. Se passarem de 60 opções (fechamento antigo com medição muito anterior), mostra os 60 mais recentes, sempre com o sugerido e o confirmado.

- Rótulo: **Último dia de vendas incluído**
- Apoio: "As vendas até este dia já tinham saído do estoque quando você contou. Contou antes de abrir? É o dia anterior."
- O sugerido leva "(sugerido)" no fim da opção.
- `spans_days`: alerta de atenção "As medições atravessaram mais de um dia. Confira qual foi o último dia de vendas antes da contagem."

### 8.2. Finalizar (`FinalizeDialog`)

O campo entra depois do alerta do corte, só com `sales_day` preenchido. Vem com o dia já confirmado; sem ele, com o sugerido. Última opção: **"Confirmar depois"**, que envia `null` e mostra "Sem esse dia, o CMV % deste ciclo não aparece. Você pode confirmar no resultado da contagem."

O botão continua "Finalizar contagem": clicar nele é a confirmação do dia mostrado. "Confirmar depois" numa nova finalização mantém o dia antigo (Stock-Count 59 §4.1), então, com dia já confirmado, essa opção não aparece.

`SALES_DAY_INVALID`: o diálogo fica aberto, com a mensagem do servidor no campo e o detalhe lido de novo.

### 8.3. Resultado (`ResultView`)

`SalesDayCard`, abaixo dos cartões do cabeçalho, só com `sales_day` preenchido:
- Confirmado: "Último dia de vendas incluído" · "Ter 24/11/2026" · botão "Corrigir".
- Não confirmado, em tom de atenção: "Dia de vendas não confirmado" · "O CMV % deste ciclo e do próximo não aparece até você confirmar." · botão "Confirmar dia".

`SalesDayDialog`: título "Confirmar o dia de vendas" ou "Corrigir o dia de vendas"; texto "O CMV em R$ não muda. Muda só o faturamento comparado com ele."; o campo; "Cancelar" e "Salvar". Sucesso: "Dia de vendas salvo."

### 8.4. Faturamento e CMV % do ciclo (`CycleSalesPanel`)

No `CycleCmvCard` (relatório), entre a equação e os anéis, e na `CycleDetailView`, antes dos insumos. Só com `cycle.sales`.

**Com CMV %:** três números: "CMV %" (`10,7%`), "Faturamento" (`R$ 2.800,00`) e "Com ficha" (`92% do faturamento`), com a linha "Vendas de 01/11 a 07/11/2026." Com cobertura abaixo de 100%: "O restante vem de produtos sem ficha ou em Ignorar. Eles entram no faturamento, mas não no consumo esperado."

**Sem CMV %:** título "Sem CMV % neste ciclo" e um item por motivo, na ordem da API:

| Motivo | Texto | Ação |
|--------|-------|------|
| `sales_day_unconfirmed` | "Dia de vendas não confirmado em {CT-0041}." · dois: "... em {CT-0036} e {CT-0041}." | "Confirmar o dia", por fechamento |
| `empty_window` | "Não há nenhum dia de venda entre os dois fechamentos." | "Conferir o dia" no fechamento final |
| `crossing_posting` | "O lançamento {VD-2026-004} (03/11 a 09/11/2026) atravessa o fechamento. Lance as vendas em períodos que terminem no dia {07/11/2026}." | O código liga ao lançamento |
| `missing_days` | "Faltam vendas de 03/11, 05/11 a 07/11." · um: "Faltam vendas de 03/11." | "Lançar vendas" e "Marcar dia sem vendas" |
| `unconfirmed_overlap` | "{VD-2026-004} e {VD-2026-007} têm dias em comum. Confirme que são vendas diferentes ou cancele um deles." | Os códigos ligam aos lançamentos |
| `missing_value` | "{VD-2026-004} não tem valor de venda. Cancele e lance de novo com o valor." | O código liga ao lançamento |
| `no_revenue` | "Todos os dias do ciclo estão marcados como sem vendas: não há faturamento para comparar." | — |
| desconhecido | "Não foi possível comparar com as vendas deste ciclo." | — |

Em `crossing_posting`, o dia citado é o último dia de vendas do fechamento que o lançamento atravessa: `sales.end` quando ele passa do fim; senão, o dia anterior a `sales.start`. Listas com mais de 5 lançamentos ou pares mostram 5 e "e mais N".

### 8.5. Composição (`CycleCmvCard`, `cmvComposition`)

"Vendas" recebe `composition.sales`: positivo entra na legenda e no anel (`RingTone` novo `sales`, `fill-indigo-500` e `bg-indigo-500`, a cor que o marcador tracejado já usa); nulo continua "–", sem fatia. "Não explicado" negativo já vai para baixo da linha, com "−", pela regra atual.

### 8.6. CMV por período

- **`CmvSummaryCards`:** quarto cartão "CMV % do período", só com `cmv.sales`. N é `cycles_used` e M é a quantidade de `cycles`. Com todos os ciclos: `28,4%` e "R$ 11.200,00 de faturamento · 92% com ficha". Com parte deles: a mesma porcentagem e a mesma linha, mais "Calculado com {N} de {M} ciclos: R$ 3.180,80 de CMV. Os outros não têm faturamento confiável." (o CMV vem de `sales.cmv`, porque o cartão do total soma todos os ciclos). Com nenhum: "—" e "Nenhum ciclo do período tem faturamento confiável." Com N maior que zero e faturamento somado zero: "—" e "Sem faturamento no período". A grade passa a 4 colunas a partir de `xl` e 2 em `md`.
- **`CyclesTable`:** colunas "Faturamento" e "CMV %" quando algum ciclo tem `sales`. Sem valor, "—" na primeira e, na segunda, o primeiro motivo em texto curto, com o link para o ciclo:

| Motivo | Texto curto |
|--------|-------------|
| `sales_day_unconfirmed` | "Dia não confirmado" |
| `empty_window` | "Sem dia de venda" |
| `crossing_posting` | "Lançamento atravessa" |
| `missing_days` | "Faltam vendas" |
| `unconfirmed_overlap` | "Período repetido" |
| `missing_value` | "Lançamento sem valor" |
| `no_revenue` | "Sem faturamento" |

No celular, os dois entram no cartão da linha.

### 8.7. Consumo por insumo (`ReportConsumptionTable`)

Coluna "Esperado das vendas", só com a leitura ligada (§3): `quantityText(expected, unit)`, ou "—" com o texto de `salesGapText`. Textos acrescentados: `sales_day_unconfirmed` → "dia de vendas não confirmado"; `unconfirmed_overlap` → "período de vendas repetido"; `no_previous_count` → "primeira contagem do insumo".

### 8.8. Trilha (`events.ts`)

`sales_day_set`: sem `from`, "Dia de vendas confirmado" · "Último dia incluído: 24/11/2026."; com `from`, "Dia de vendas corrigido" · "De 23/11/2026 para 24/11/2026."

## 9. Ações e erros

| Ação | Código | Tela |
|------|--------|------|
| Finalizar, salvar o dia | `SALES_DAY_INVALID` | Mensagem do servidor no campo |
| Salvar o dia | `EXECUTION_STATUS_INVALID` | "A contagem mudou de situação. Atualize a página." |
| Salvar o dia | `EXECUTION_NOT_FOUND` | "Contagem não encontrada." |
| Outros | — | Os textos atuais de `useExecutionAction` |

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Lista de dias, não calendário | Os limites da 208 são poucos dias; a lista não deixa escolher dia inválido, e o design system não tem seletor de data única |
| D2 | O diálogo não pergunta "tem certeza?" | O dia vem preenchido e à vista; finalizar é a confirmação (205) |
| D3 | Só o resultado permite corrigir, não a conferência | Um lugar só. A finalização, logo antes, já perguntou |
| D4 | Motivos com ação ao lado | A 218 pede o motivo; sem o caminho, o admin não sabe onde resolver |
| D5 | O cartão do período diz quantos ciclos entraram e o CMV deles | A tela lista 366 dias e os fechamentos antigos nascem sem dia confirmado. Pela 222, a porcentagem usa só os confiáveis; sem dizer quais somas usou, ela não bateria com o cartão do CMV total |
| D6 | Campos novos com `.default(null)` | Publicação do backend e do frontend em instantes diferentes |

## 11. Critérios de aceite

- [x] Com `sales_day` e `sales` nulos, nenhuma tela muda (os testes atuais passam sem alterar asserção).
- [x] O dia enviado é o que estava na tela; "Confirmar depois" envia nulo.
- [x] Nenhum lugar mostra CMV % sem faturamento confiável, e todo ciclo sem CMV % mostra ao menos um motivo.
- [x] O CMV % do período calculado com parte dos ciclos sempre diz quantos entraram.
- [x] Todo motivo da API tem texto e, quando há o que fazer, a ação.
- [x] Nada aparece para estoquista e cozinheiro.
- [x] Tabelas sem corte em 390 px, 768 px e 1.280 px.
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes.
- [ ] No navegador (skill `verify`, na Stock-Count 62, com a leitura ligada): fluxos V1 a V8 do [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md). (no fim da série)

## 12. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `utils/sales.test.ts` | Opções entre os limites, do mais novo ao mais velho, com o sugerido; mais de 60 |
| 02 | `utils/sales.test.ts` | Texto de cada motivo, longo e curto; um e vários; desconhecido |
| 03 | `utils/sales.test.ts` | O dia citado no lançamento que atravessa o início e o fim |
| 04 | `utils/cmv.test.ts` | Composição com vendas: legenda e fatia; nula: "–" sem fatia; não explicado negativo |
| 05 | `utils/events.test.ts` | Confirmado e corrigido; o evento não vira o corte |
| 06 | `execution-detail.schema.test.ts`, teste do `cmv.schema` | Campo ausente vira nulo; motivo desconhecido passa |
| 07 | `service/index.test.ts` | Finalizar sem corpo, com dia e com nulo; `PATCH` |
| 08 | `FinalizeDialog.test.ts` | Sem `sales_day`, sem campo; com ele, vem o sugerido; confirmado vence o sugerido e tira "Confirmar depois" |
| 09 | `FinalizeDialog.test.ts` | Aviso de medições em dias diferentes |
| 10 | `ExecutionProgressView.test.ts` | Finaliza com o dia; `SALES_DAY_INVALID` mantém o diálogo aberto com a mensagem |
| 11 | `SalesDayCard.test.ts`, `SalesDayDialog.test.ts` | Os dois estados; salvar; erro no campo |
| 12 | `ResultView.test.ts` | Cartão só para o admin; `state.action = 'sales-day'` abre o diálogo |
| 13 | `CycleSalesPanel.test.ts` | Com CMV %; cobertura de 100% sem a frase; cada motivo com a ação; mais de 5 lançamentos |
| 14 | `CycleSalesPanel.test.ts` | Sem as rotas de vendas, texto sem link |
| 15 | `CmvSummaryCards.test.ts` | Sem `sales`, três cartões; todos os ciclos, sem a frase; parte deles, com "Calculado com 5 de 12 ciclos" e o CMV usado; nenhum; soma zero |
| 16 | `CyclesTable.test.ts` | Sem `sales`, as quatro colunas de hoje; com ele, as seis; motivo curto; celular |
| 17 | `ReportConsumptionTable.test.ts` | Sem leitura, sem coluna; com ela, esperado e lacuna; contagem parcial |
| 18 | `CycleDetailView.test.ts` | O painel aparece com `sales` |

`CycleCmvCard.test.ts` tem o caso "has no cascade… nothing of sales": continua valendo com `sales` nulo e ganha o par com `sales` preenchido.

## 13. Ajustes em outras specs

Ao concluir: notas de revisão nas Stock-Count [32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md), [34](./SPEC-34-FRONT-CYCLE-CMV-RINGS-STOCK-COUNT.md) e [56](./SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md).
