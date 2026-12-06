# Stock-Count 32 — Fechamento, conferência com as pendências novas e CMV por ciclo (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (aguarda a rodada de design da série ADR-003) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Stock-Count 29, 30 e 31; Inventory 42 (leitor da contagem) |
| Bloqueia     | — |
| Referência   | [Acordo](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 142 a 148, 153 a 155 (Revisão 7); [ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.1, §2.2, §2.4, §3 e §8; [planejamento do CMV](../../docs/stock-count/PLANEJAMENTO-CMV.md) §10 e §13; frames E01, F01b, F04, F05, F07, F14 a F16, G01f, G02, G03 a G06 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); Stock-Count 19, 20, 21 e 24 (concluídas); respostas do usuário de 2026-12-06: Q1A, Q2A e Q4C (aplicadas) |

## 1. Objetivo

1. **Fechamento e contagem tardia nas telas:** toda contagem que cobre todos os insumos ativos, em qualquer dia (Q1A), aparece como **Fechamento**; a parcial como **Parcial**; a tardia como **Tardia de CT-NNNN**. O fechamento validado com insumos sem medição mostra quantos faltam e o botão **"Contar os que faltaram"** (145).
2. **Conferência:** "Sem medição no fechamento" (não bloqueia), **"Etiquetas não lidas"** com a classificação sugerida e trocável (154), **"Pote com peso irregular"** com aceitar e "Emitir nova etiqueta" (153), e a **etiqueta usada achada** dizendo como saiu e levando ao estorno (155).
3. **Relatório da contagem:** o "CMV da semana" vira **"CMV do ciclo"**; as colunas de vendas somem (147); o semi ganha "Perda por validade".
4. **CMV:** a página de período vira a lista de **ciclos fechados**, com "CMV fechado", as partes, "Revisado em" e a nota do custo médio quando houve parcial; os ciclos incompletos aparecem só como aviso, sem valor (146). Cada ciclo abre o detalhe por insumo.

## 2. Escopo

**Dentro do escopo**
- Visão Geral e listas: selo do tipo e filtro.
- Avulsa: aviso de que é um fechamento sempre que a prévia diz `closing` ("Todos os insumos" ou uma seleção que cobre todos, Q1A); recusa de fechamento já aberto.
- Conferência, diálogo de validar, gaveta de pendências e resultado.
- Relatório da contagem.
- Página de CMV e a rota nova do ciclo.

**Fora do escopo**
- Código digitado na leitura da contagem: Inventory 42.
- Comparação com vendas: escondida até o módulo voltar (147).
- Exigir a segunda-feira: a rotina é configuração (Stock-Count 29 D1).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/route.ts` | alterar | Rota do ciclo |
| `frontend/src/features/stock-count/service.ts`, `types.ts`, `constants.ts`, `fixtures.ts`, schemas zod | alterar | Contratos das Stock-Count 29 a 31 |
| `frontend/src/features/stock-count/components/StatusBadge.vue`, `ExecutionsTable.vue`, `ExecutionsFilters.vue`, `ExecutionHeaderCard.vue` | alterar | Tipo da contagem (§10.1) |
| `frontend/src/features/stock-count/views/AdHocView.vue`, `components/SelectionScopeTabs.vue` | alterar | Aviso do fechamento; `CLOSING_ALREADY_OPEN` |
| `frontend/src/features/stock-count/views/ReviewView.vue`, `components/PendingsDrawer.vue`, `ReviewBanners.vue`, `ValidateDialog.vue`, `FoundLabelDialog.vue` | alterar | §10.2 e §10.3 |
| `frontend/src/features/stock-count/components/UnreadLabelsBlock.vue`, `IrregularPotDialog.vue`, `ClosingMissingBlock.vue` | criar | §10.2 |
| `frontend/src/features/stock-count/views/ResultView.vue`, `components/LateCountDialog.vue` (criar) | alterar / criar | §10.4 |
| `frontend/src/features/stock-count/views/CountReportView.vue`, `components/WeekCmvCascade.vue`, `ReportRawTable.vue`, `ReportSemiTable.vue`, `ReportSummaryCards.vue` | alterar | §10.7 |
| `frontend/src/features/stock-count/views/PeriodCmvView.vue`, `components/CmvSummaryCards.vue`, `CmvPeriodPicker.vue` | alterar | §10.5 |
| `frontend/src/features/stock-count/components/CmvDayChart.vue`, `CmvDaysTable.vue`, `CmvSealNotice.vue` (e `CmvParts24.test.ts`) | remover | Dia a dia, selo e rateio (146) |
| `frontend/src/features/stock-count/components/CyclesTable.vue`, `IncompleteCyclesNotice.vue`, `CycleItemsTable.vue`, `views/CycleDetailView.vue` | criar | §10.5 e §10.6 |
| `frontend/src/features/stock-count/README.md` | alterar | Tabela de arquivos |
| Testes das telas e componentes acima | criar ou alterar | §16 |

## 4. Inventário do Figma

**Pendente.** A rodada de design deve trazer: E01 com o selo do tipo; F01b e F14 com os três blocos novos (sem medição, não lidas, pote irregular); F04 com a saída da etiqueta e "Estornar a leitura"; F05 com o resumo das classificações; F07 com o estado do fechamento e "Contar os que faltaram"; G01f com "CMV do ciclo" e sem vendas; G03 refeito como lista de ciclos (sem selo Exato, Rateado ou Estimado, sem dia a dia); um frame do detalhe do ciclo por insumo; e os estados (G06). Textos abaixo são **propostos**.

## 5. Estrutura de arquivos

```
frontend/src/features/stock-count/
├── route.ts                                   alterar: rota do ciclo
├── views/ReviewView.vue, ResultView.vue, CountReportView.vue, PeriodCmvView.vue, AdHocView.vue   alterar
├── views/CycleDetailView.vue                  criar
├── components/UnreadLabelsBlock.vue, IrregularPotDialog.vue, ClosingMissingBlock.vue,
│   LateCountDialog.vue, CyclesTable.vue, IncompleteCyclesNotice.vue, CycleItemsTable.vue   criar
├── components/CmvDayChart.vue, CmvDaysTable.vue, CmvSealNotice.vue   remover
└── service.ts, types.ts, constants.ts, fixtures.ts, schemas   alterar
```

## 6. Rota e navegação

- `/contagem/cmv`: mesma rota e nome (`CMV_ROUTE_NAME`, `requireAdmin`), título "CMV por ciclo" (proposto) no lugar de "CMV por período", conteúdo novo (§10.5).
- `/contagem/cmv/ciclos/:executionId` (nova, `requireAdmin`, título "Ciclo"): detalhe do ciclo (§10.6).
- `/contagem/execucoes/:id/...`: rotas de hoje.

## 7. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /stock-count/executions`, `GET .../{id}` | `kind`, `closing`, `closing_missing_items`; filtro `kind` |
| `POST /stock-count/executions/preview` | `closing` (a seleção será um fechamento, Q1A) |
| `POST /stock-count/executions` (avulsa) | `409 CLOSING_ALREADY_OPEN` |
| `POST /stock-count/executions/{id}/late-counts` | "Contar os que faltaram" |
| `GET .../pendings` | `missing_at_closing`, `unread_labels`, `pot_irregular`, `exit` e `use_id` |
| `POST .../validate` | `unread_labels`, `irregular_pots`, `found_labels` |
| `GET .../report` | `cycle`, `cycle_status`, `semi.expired`; vendas nulas |
| `GET /stock-count/cmv?start=&end=` | `CmvCyclesOut` |
| `GET /stock-count/cmv/cycles/{executionId}` | `CycleDetailOut` |

## 8. Schemas

Zod espelhando §5 das Stock-Count 29 a 31: `executionKindSchema`, `lateCountRequestSchema`, `unreadLabelSchema`, `pendingSchema` (com `pot_irregular`, `exit`, `use_id`), `validateRequestSchema` (com `unread_labels` e `irregular_pots`), `cycleSchema`, `cyclesOutSchema`, `cycleDetailSchema`, `countReportSchema` (com `cycle` e `cycle_status`).

## 9. Dados

- `stockCountService.createLateCount(closingId, body)`: `POST /stock-count/executions/{id}/late-counts`; depois de criar, invalida a execução do fechamento e a lista de execuções, e navega para a tardia.
- `stockCountService.getPendings(id)` e `validate(id, body)`: corpos novos; depois de validar, invalida execução, pendências, resultado e relatório, como hoje.
- `stockCountService.getCycles({ start, end })`: `GET /stock-count/cmv`, chave por período.
- `stockCountService.getCycle(executionId)`: `GET /stock-count/cmv/cycles/{id}`, chave por fechamento.

## 10. Componentes

### 10.1. Tipo da contagem

Selo "Fechamento", "Parcial" ou "Tardia de CT-NNNN" na lista, no cabeçalho e no filtro. Na avulsa, quando a prévia vem com `closing = true` ("Todos os insumos" ou uma seleção que cobre todos os insumos, Q1A), o resumo mostra "Esta contagem é um fechamento: ela fecha o ciclo do CMV."

### 10.2. Conferência

- **Sem medição no fechamento** (`ClosingMissingBlock`): "Estes insumos ficaram sem medição. O ciclo fica incompleto até uma contagem tardia, depois de validar." Não bloqueia.
- **Etiquetas não lidas** (`UnreadLabelsBlock`): por etiqueta, insumo, código, quantidade e a escolha "Saída sem leitura" ou "Perda por validade". A escolha começa **vazia**, com a dica "Sugestão: {classificação}" ao lado (Q4C, provisória). **Bloqueia** até todas terem classificação.
- **Pote com peso irregular** (`IrregularPotDialog`): "O pote pesou {peso}, acima do saldo de {saldo} em mais de 5%." Ações: "Aceitar o peso" (motivo e "Emitir nova etiqueta", marcado) ou "Pedir recontagem".

### 10.3. Etiqueta usada achada

`FoundLabelDialog` diz como ela saiu: "Lida por {nome} em {data}", "Perdida pelo lote", "Descartada" ou "Baixada numa contagem". Lida ou perdida: "Estornar a leitura" (ou "Estornar a perda") leva ao detalhe do lote (Production 23) e a pendência some quando o estorno volta; "Justificar" continua. Descartada ou baixada por contagem: "Devolver pela contagem" e "Justificar".

### 10.4. Resultado do fechamento

"Fechamento completo" ou "Faltam {n} insumos sem medição" com "Contar os que faltaram" (`LateCountDialog`: insumos, responsável, modalidade, iniciar agora). Pote aceito com nova etiqueta: "Imprima a nova etiqueta do lote {código}" com o link para as etiquetas do lote.

### 10.5. CMV

Período (semana, mês ou datas livres, como hoje) e, abaixo:
- Cartão "CMV fechado no período" (soma dos ciclos) e quantos ciclos.
- `CyclesTable`: um ciclo por linha, "De {fechamento} a {fechamento}", "CMV fechado", as partes (bruto contado, semi produzido, semi que saiu, perdas, sobras, ajustes, outros) e "Revisado em {data}: {motivo}" quando houver (estorno datado depois, fechamento estornado ou insumo que mudou desde a validação, Q2A; neste último, com o nome do insumo). Ciclo com parcial: "Este ciclo teve contagem parcial. Com custo médio, a parcial muda o custo das saídas seguintes, e o valor do ciclo pode ser diferente do que seria sem ela. A conta (saldo inicial + entradas − saldo final) continua fechando." (ADR-003 §8, 1).
- `IncompleteCyclesNotice`: "{n} ciclo(s) incompleto(s) no período: faltam {m} insumos sem medição." com o link para o fechamento. Sem valor.
- Vazio: "Nenhum ciclo fechado neste período. O CMV aparece quando dois fechamentos seguidos estão completos."

### 10.6. Detalhe do ciclo

Tabela por insumo: saldo inicial, entradas, saldo final e CMV, com o alerta "Sobra" quando `negative`; totais no rodapé iguais ao ciclo.

### 10.7. Relatório da contagem

O bloco da cascata mostra o ciclo (`cycle`) com o título "CMV do ciclo"; `cycle_status` diferente de `closed` mostra: "Contagem parcial: não fecha ciclo.", "Primeiro fechamento: o CMV começa no próximo." ou "Ciclo incompleto: faltam insumos sem medição." Colunas de vendas escondidas. Semi com a coluna "Perda por validade".

## 11. Ações e erros

| Código | Mensagem na tela |
|--------|------------------|
| `CLOSING_ALREADY_OPEN` | A do servidor, com o link para a contagem aberta |
| `LATE_COUNT_NOT_ALLOWED`, `LATE_COUNT_ALREADY_OPEN`, `LATE_ITEM_COUNTED_AFTER` | As do servidor, no diálogo da tardia; a última com a lista de nomes |
| `FOUND_LABEL_REVERSAL_REQUIRED` | Não acontece: "Devolver" só aparece para saída por contagem ou descarte |
| `VALIDATION_PENDINGS` com pote irregular | A gaveta de pendências abre no pote |
| `CYCLE_NOT_CLOSED` | "Este ciclo ficou incompleto. Conte os insumos que faltaram no fechamento." com o link para o fechamento |

## 12. Especificação técnica

- **Corpo da validação:** `unread_labels` leva a classificação escolhida pelo validador para cada etiqueta não lida (a tela não preenche nenhuma sozinha, Q4C); `irregular_pots` leva os potes aceitos com motivo e `reissue_label`.
- **"Validar":** desabilitado enquanto houver pendência obrigatória sem resolução, agora incluindo `pot_irregular` e etiqueta não lida sem classificação (Q4C); os sem medição no fechamento nunca bloqueiam.
- **Etiqueta usada achada:** o botão de estorno navega pelo nome da rota do detalhe do lote (feature `production`), sem importar código de outra feature.
- **Período do CMV:** os atalhos calculam as datas no frontend, como hoje; o fim nunca passa de hoje.

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O estorno da etiqueta achada abre o detalhe do lote, não um diálogo na conferência | Uma feature não importa a outra; o estorno já tem tela na Production 23 |
| D2 | Ciclo incompleto como aviso, sem número | 146 |
| D3 | A nota do custo médio só aparece em ciclo com parcial | ADR-003 §8 (1): explicar onde o efeito pode acontecer |

## 14. Ajustes em outras specs

Notas de planejamento já aplicadas em 2026-12-06 nas specs concluídas citadas abaixo, que dizem "substituição planejada". Ao concluir esta spec, cada uma recebe a nota de revisão final (skill `doc`).

- **Stock-Count 19, 20, 21 e 24** (concluídas): nota de revisão "conferência com etiquetas não lidas classificadas, pote irregular e etiqueta achada pelo estorno; resultado do fechamento com a tardia; relatório com 'CMV do ciclo' e sem vendas; CMV por ciclo no lugar do CMV por período (Stock-Count 32; decisões 142 a 148 e 153 a 155)".

## 15. Critérios de aceite

- [ ] Tipo da contagem visível e filtrável; fechamento já aberto é avisado.
- [ ] A conferência mostra os três blocos novos; pote irregular e etiqueta não lida sem classificação bloqueiam; os sem medição não.
- [ ] A etiqueta usada achada diz como saiu e oferece só a correção que vale para ela.
- [ ] O resultado do fechamento incompleto cria a tardia.
- [ ] A página de CMV lista só ciclos fechados, com "Revisado em" e a nota do custo médio; não há dia a dia, selo nem vendas.
- [ ] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes; verificação no navegador com a skill `verify` ao fim da série (fluxos da §12.1 a §12.3 do planejamento do CMV).

## 16. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `ExecutionsTable.test.ts` | Linhas de fechamento, parcial e tardia | Selos certos; tardia com o código do fechamento |
| 02 | `AdHocView.test.ts` | "Todos os insumos"; seleção por grupos com prévia `closing = true`; `CLOSING_ALREADY_OPEN` | Aviso do fechamento nos dois; erro com link |
| 03 | `ReviewView.test.ts` | Pendências com os três blocos | Blocos visíveis; escolhas das não lidas vazias, com a dica; "Validar" desabilitado até classificar todas |
| 04 | `ValidateDialog.test.ts` | Classificar as não lidas (uma diferente da dica) e aceitar um pote | Corpo com `unread_labels` (todas) e `irregular_pots` |
| 05 | `ReviewView.test.ts` | Pote irregular sem resolver | "Validar" desabilitado |
| 06 | `ReviewDialogs.test.ts` | Etiqueta lida achada | "Estornar a leitura" leva ao lote; sem "Devolver" |
| 07 | `ReviewDialogs.test.ts` | Etiqueta descartada achada | "Devolver pela contagem" e "Justificar" |
| 08 | `ResultView.test.ts` | Fechamento com 2 sem medição | "Faltam 2 insumos"; diálogo cria a tardia |
| 09 | `PeriodCmvView.test.ts` | Dois ciclos fechados, um com parcial e um revisado | Soma no cartão; nota do custo médio no primeiro; "Revisado em" no segundo |
| 10 | `PeriodCmvView.test.ts` | Um ciclo incompleto | Aviso sem valor |
| 11 | `PeriodCmvView.test.ts` | Sem ciclos | Texto de vazio |
| 12 | `CycleDetailView.test.ts` | Insumo com sobra | Alerta "Sobra"; totais iguais ao ciclo |
| 13 | `CountReportView.test.ts` | `cycle_status` de cada tipo | Mensagens de §10.7; sem colunas de vendas |
