# Stock-Count 21 — Relatório da contagem e CMV da semana (tela)

> **Revisão 6 (2026-12-06) — substituição planejada pela ADR-003:** a [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) (concluída em 2026-12-07) troca o "CMV da semana" por "CMV do ciclo", esconde as colunas de vendas e soma "Perda por validade" no semi (decisões 146, 147 e 154). O status continua "Concluída" porque a tela implementada ainda é a desta spec.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Stock-Count 28 (dados que faltavam do Figma), Stock-Count 18 (backend: `GET /executions/{id}/report`), Stock-Count 20 ("Ver relatório" no resultado) |
| Bloqueia     | Stock-Count 24 ("Ver CMV por período" leva à tela dela) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 116 a 119 e 128; [acordo da baixa](../../../docs/stock-count/ACORDO-BAIXA.md) decisões 59 a 62, 72, 73 e 75; [Stock-Count 18](./SPEC-18-REPORT-WEEK-CMV-STOCK-COUNT.md) §4 e §5; Figma G01, G01f, G02 e G06 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) (§3, "G · Relatório e CMV") |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As perguntas abertas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) o que o G01 mostra e a API não traz fica de fora ou vira contagem: "{%} do faturamento" do CMV da semana sai; os cartões "Perda declarada" e "Sem leitura" mostram o que dá para somar (D1); (2) "Devoluções por pessoa" mostra só as devoluções não encontradas (`returns_not_found`), com o título "Devoluções não encontradas" (D2); (3) a contagem estornada mostra o estado do G06 com o texto da API, porque o backend não devolve relatório dela (D3).


> **Revisão 2 (2026-12-03) — respostas da revisão do conjunto:** parte da D1 deixa de valer: o CMV da semana mostra "{%} do faturamento" (`week.cmv_percent`) e o faturamento (`week.revenue`), da Stock-Count 28; sem `revenue`, "sem faturamento para comparar"; semana aberta mostra o faturamento sem o percentual. O R$ de "Sem leitura" e a OP de custo incompleto continuam fora. As outras decisões da Revisão 1 continuam a confirmar.


> **Revisão 3 (2026-12-04) — implementação:** (1) a API traz `use` só como `direct`, `sub_recipe_only` ou nulo: as classes do G01 "Uso direto e sub-receita" e "Revenda" não existem; nulo mostra "—", e o filtro tem "Todas as classes", "Uso direto em prato" e "Só em sub-receita"; (2) cartões: PERDA DECLARADA diz "{n} insumos" (não há declarações na API); SEM LEITURA mostra "{n} semi-preparados" sem R$ (D1); SEM COMPARAÇÃO usa a lacuna mais comum, com "faltam vendas de alguns dias" para `missing_days` (a API não diz quantos dias); (3) cascata: a legenda de "Descartes" é "descartes da semana" (o "1 lote vencido" do Figma não vem na API); com a contagem completa e a anterior parcial (`closed` falso), o aviso é "A contagem anterior é parcial"; sem `cmv_percent` e com `revenue`, "faturamento de R$ {x}"; (4) "Primeira medição deste insumo…" é uma marca "primeira medição" com a dica, na célula do insumo; (5) "Ver movimentações" abre Movimentações em nova aba, filtrada pelo nome do insumo, e só aparece com a rota; (6) a quantidade das devoluções leva a unidade do insumo do relatório (`stock_item_id`); (7) estado "Contagem não encontrada" para `EXECUTION_NOT_FOUND`; (8) `ResultHeader` passou a mostrar "Ver relatório" só ao admin (antes, o estoquista via o botão e o `requireAdmin` o levava à Visão Geral; ver a Revisão 4 da Stock-Count 20); (9) arquivos de apoio fora da tabela do §5: `ReportItemMenu.vue` (menu da linha), `CMV_ROUTE_NAME` em `constants.ts` (a rota é da Stock-Count 24), `schemas/report.schema.test.ts`, `ResultParts12.test.ts` e `ExecutionsTable.test.ts`; `kind` ficou `string` no schema, como no resultado.

---

## 1. Objetivo

O admin vê, por contagem validada, quanto saiu de cada insumo entre a medição anterior e a atual, o que as OPs e as vendas explicam, as perdas declaradas e o que sobra sem explicação, com a faixa de cor (73). No topo, o CMV da semana em cascata (G01f), exato quando as duas pontas são contagens completas (115).

## 2. Escopo

**Dentro do escopo**

- Rota e tela do relatório (G01 com o bloco G01f; G02 parcial).
- Estados do G06 do relatório.
- "Ver relatório" no resultado e no menu da lista (Stock-Count 20 já prevê os botões).

**Fora do escopo**

- CMV por período: Stock-Count 24 (o botão "Ver CMV por período" leva a ela; até lá, não aparece).

## 3. Inventário do Figma

| Frame | O que entra | Componente |
|-------|-------------|------------|
| G01 | "SÓ PARA O ADMINISTRADOR"; "Relatório da contagem" / "{nome} · {código} · consumo de cada insumo entre a medição anterior e a atual."; "Voltar para o resultado"; "Ver CMV por período"; cartões NÃO EXPLICADO, PERDA DECLARADA, SEM LEITURA, SEM COMPARAÇÃO; "Bruto e revenda" / "Não explicado = saiu − estimado das OPs − esperado das vendas − perda declarada. É uma pista para conferir, não uma acusação."; filtros "Todas as classes", "Todas as faixas", "Maior valor primeiro"; colunas INSUMO (com "Uso direto em prato", "Uso direto e sub-receita", "Só em sub-receita", "Revenda"), SAIU (com R$), ESTIMADO OPS, ESPERADO VENDAS ("sem vendas para comparar"), PERDA DECL., NÃO EXPLICADO (quantidade, R$ e selo da faixa com %); aviso na linha "Perda declarada maior que a saída"; legenda "até 5%", "até 15%", "acima de 15%" "do que saiu"; "Semi-preparado" / "O que foi lido, o que saiu sem leitura e o que era esperado." com LIDO, SEM LEITURA ("pote pesado"), DESCARTADO, ESTIMADO OPS, ESPERADO VENDAS, NÃO EXPLICADO; "Devoluções por pessoa" | `CountReportView`, `ReportSummaryCards`, `ReportRawTable`, `ReportSemiTable`, `ReportReturnsTable` |
| G01f | "CMV da semana" / "De {início} a {fim}; entre duas contagens completas." com selo "Exato"; cascata de cima para baixo com os valores em coluna: Bruto contado ("{n} insumos", +), Semi produzido ("molho e base", −), Semi que saiu ("lido e sem leitura", +), Descartes (+), Sobras ("sobras da contagem", −), CMV da semana (total); legenda Soma/Subtrai e a conferência "{a} + {b} − {c} = {total}" | `WeekCmvCascade` |
| G02 | Contagem parcial: selo "Não fecha"; aviso "Contagem parcial: faltam {n} insumos" / "O consumo dos insumos contados está abaixo. O CMV da semana só fecha com a contagem completa."; a cascata some | `WeekCmvCascade` |
| G06 | "Não foi possível carregar o relatório" com "Tentar novamente"; "Sem vendas para comparar" / "Só os insumos de sub-receita são julgados. Os de uso direto mostram o que saiu, sem não explicado."; "Primeira medição deste insumo: o consumo parte do saldo inicial."; "A {OP} tem custo incompleto: o CMV pode estar menor."; "Contagem estornada" / "O relatório continua para consulta, mas não fecha CMV."; "Nenhuma devolução na semana."; "Sem acesso" / "O relatório e o CMV são só do administrador." | Vários |

Sobra de design (não entra): G01b a G01e (propostas não escolhidas).

## 4. Rota e navegação

- Nova rota filha de `contagem`: `execucoes/:executionId/relatorio`, nome `contagem-relatorio` (`REPORT_ROUTE_NAME`), `beforeEnter: requireAdmin`, `meta.title: 'Relatório da contagem'`.
- "Voltar para o resultado" → `RESULT_ROUTE_NAME`.
- O estoquista cai na Visão Geral pelo `requireAdmin`, como nas outras telas só do admin (D4).

## 5. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/stock-count/schemas/report.schema.ts` | criar | §8 |
| `features/stock-count/service.ts` | alterar | `getReport(executionId)` |
| `features/stock-count/constants.ts` | alterar | `REPORT_ROUTE_NAME`, chave de cache, rótulos de uso e faixas |
| `features/stock-count/route.ts` | alterar | §4 |
| `features/stock-count/composables/useReport.ts` | criar | Query |
| `features/stock-count/views/CountReportView.vue` | criar | §9 |
| `features/stock-count/components/WeekCmvCascade.vue`, `ReportSummaryCards.vue`, `ReportRawTable.vue`, `ReportSemiTable.vue`, `ReportReturnsTable.vue`, `ReportBandBadge.vue` | criar | §9 |
| `features/stock-count/components/ResultHeader.vue`, `ExecutionsTable.vue` | alterar | "Ver relatório" leva à rota |
| `features/stock-count/utils.ts` | alterar | Textos de uso, faixa e lacunas de vendas |
| `features/stock-count/fixtures.ts` | alterar | Relatório completo e parcial |
| `features/stock-count/README.md` | alterar | Arquivos novos |
| `features/stock-count/views/CountReportView.stories.ts` | criar | Completa, parcial, sem vendas |
| Testes do §11 | criar | — |

## 6. Contrato consumido

`GET /stock-count/executions/{id}/report` (admin): `CountReportOut` da Stock-Count 18 §5. `409 COUNT_REVERSED` ("Esta contagem foi estornada e não tem relatório."), `409 EXECUTION_STATUS_INVALID`.

## 7. Ações e erros

| Situação | Tela |
|----------|------|
| Erro de rede | "Não foi possível carregar o relatório" / "Verifique sua conexão e tente novamente." com "Tentar novamente" |
| `COUNT_REVERSED` | Caixa vermelha "Contagem estornada" com a mensagem da API e "Voltar para o resultado" (D3) |
| `EXECUTION_STATUS_INVALID` | "O relatório só existe para contagem validada." e "Voltar para o resultado" |

## 8. Schemas

```ts
export const reportBandSchema = z.enum(['green', 'amber', 'red'])
export const reportItemSchema = z.object({
  item: refSchema,
  stock_item_id: z.uuid(),
  kind: z.enum(['raw', 'semi_prepared']),
  unit: unitSchema,
  use: z.enum(['direct', 'sub_recipe_only']).nullable(),
  window_start: z.string().nullable(),
  window_end: z.string(),
  real: decimalTextSchema, real_value: decimalTextSchema,
  estimated: decimalTextSchema, estimated_value: decimalTextSchema,
  expected: decimalTextSchema.nullable(), expected_value: decimalTextSchema.nullable(),
  sales_gaps: z.array(z.string()),
  losses: decimalTextSchema, losses_value: decimalTextSchema,
  unexplained: decimalTextSchema.nullable(), unexplained_value: decimalTextSchema.nullable(),
  unexplained_percent: decimalTextSchema.nullable(),
  band: reportBandSchema.nullable(),
  judged: z.boolean(),
  semi: z.object({ read: decimalTextSchema, without_reading: decimalTextSchema, discarded: decimalTextSchema, surplus: decimalTextSchema }).nullable(),
  cost_missing: z.boolean(),
})
export const weekCmvSchema = z.object({
  previous: codeRefSchema,
  start: z.string(), end: z.string(),
  closed: z.boolean(),
  raw_counted: decimalTextSchema, semi_produced: decimalTextSchema, semi_out: decimalTextSchema,
  discards: decimalTextSchema, surpluses: decimalTextSchema, others: decimalTextSchema, total: decimalTextSchema,
})
export const countReportSchema = z.object({
  execution: codeRefSchema,
  cut_at: z.string(),
  completeness: z.enum(['complete', 'partial']),
  missing_items: z.number().int(),
  week: weekCmvSchema.nullable(),
  items: z.array(reportItemSchema),
  returns_not_found: z.array(z.object({ returned_by_name: z.string(), item: refSchema, labels: z.number().int(), quantity: decimalTextSchema })),
})
```

`sales_gaps` fica `string[]`: um código novo do backend vira o texto genérico "sem vendas para comparar", nunca erro.

## 9. Componentes e telas

### 9.1. `WeekCmvCascade` (G01f, G02)

- `week` nulo: "Ainda não há CMV" / "O CMV começa na primeira contagem completa. A segunda fecha a primeira semana." (G06).
- `closed` e contagem completa: selo "Exato" (success); a cascata em linhas: rótulo, legenda, barra horizontal (CSS, largura proporcional ao maior valor; vermelho escuro soma, vermelho claro subtrai) e o valor com sinal em coluna. Linhas: Bruto contado (+ `raw_counted`, "{n} insumos" brutos do relatório), Semi produzido (− `semi_produced`), Semi que saiu (+ `semi_out`, "lido e sem leitura"), Descartes (+ `discards`), Sobras (− `surpluses`, "sobras da contagem"), "Outros" só quando `others` ≠ 0, e CMV da semana (`total`). Rodapé: legenda e "Confere: {soma das linhas} = R$ {total}".
- Parcial (`completeness === 'partial'` ou `closed` falso): selo "Não fecha" (neutral), o aviso do G02 com `missing_items`, sem a cascata.

Sem biblioteca de gráfico (D5).

### 9.2. `ReportSummaryCards`

- NÃO EXPLICADO: soma de `unexplained_value` dos julgados; "{n} insumos" com não explicado diferente de zero.
- PERDA DECLARADA: soma de `losses_value`; "{n} insumos" com perda (D1).
- SEM LEITURA: soma de `semi.without_reading` não sai em R$ na API; o cartão mostra "{n} semi-preparados" com saída sem leitura e a legenda "saída sem leitura" (D1).
- SEM COMPARAÇÃO: "{n} insumos" com `judged` falso; legenda pela lacuna mais comum (`missing_days` → "faltam vendas de {n} dias" quando o texto do dia estiver no gap; senão "sem vendas para comparar").

### 9.3. `ReportRawTable` (bruto e revenda)

Os itens `kind === 'raw'`. Classe: "Uso direto em prato" (`use === 'direct'`), "Só em sub-receita" (`sub_recipe_only`), "Revenda" (o nome da classe vem do uso; `null` mostra "—"). Filtros no cliente: classe, faixa e ordem ("Maior valor primeiro" por `|unexplained_value|`, "Nome"). Colunas do G01; `expected` nulo mostra "sem vendas para comparar" (G06); `judged` falso não mostra não explicado ("—"); `losses > real` mostra o aviso "Perda declarada maior que a saída"; `window_start` nulo mostra "Primeira medição deste insumo: o consumo parte do saldo inicial." como dica; `cost_missing` mostra "sem custo" no R$. `ReportBandBadge`: verde "{%}" com `Check`, âmbar com `TriangleAlert`, vermelho com `CircleX`. Legenda das faixas abaixo da tabela. Menu da linha: "Ver movimentações" (Movimentações com o insumo, nova aba).

### 9.4. `ReportSemiTable`

Os itens `semi_prepared`: LIDO (`semi.read`), SEM LEITURA (`semi.without_reading`), DESCARTADO, ESTIMADO OPS, ESPERADO VENDAS, NÃO EXPLICADO com a faixa.

### 9.5. `ReportReturnsTable` (D2)

"Devoluções não encontradas" / "Etiquetas devolvidas na semana que a contagem não achou."; colunas PESSOA, INSUMO, ETIQUETAS, QUANTIDADE. Vazio: "Nenhuma devolução na semana." (G06).

### 9.6. Avisos da página

- Sem nenhum `expected` na contagem: aviso "Sem vendas para comparar" do G06.
- Com `cost_missing` em algum item: aviso âmbar "Há insumo sem custo médio: o CMV pode estar menor." (o G06 cita a OP; o relatório não traz a OP, D1).

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Sem "% do faturamento" na semana, sem R$ em "Sem leitura" e sem o código da OP de custo incompleto | `CountReportOut` não traz faturamento, valor da saída sem leitura nem a OP; a spec de tela não muda o contrato |
| D2 | O bloco de devoluções mostra só as não encontradas | A API traz `returns_not_found`; o total de devoluções por pessoa não existe nela |
| D3 | Contagem estornada mostra o estado com o texto da API | O backend responde `COUNT_REVERSED`; o G06 previa consulta, o contrato decidiu diferente (Stock-Count 18) |
| D4 | O estoquista é levado à Visão Geral pelo `requireAdmin` | É o padrão das telas só do admin da feature |
| D5 | Barras da cascata em CSS, sem biblioteca | Não há biblioteca de gráfico no projeto; instalar uma pede confirmação |

## 11. Critérios de aceite

- [x] O relatório abre pelo resultado e pela lista, só para o admin.
- [x] O CMV da semana segue o G01f na completa e o G02 na parcial.
- [x] As tabelas de bruto e semi mostram as colunas, faixas e avisos do G01 e do G06.
- [x] Os estados de erro, estornada e sem vendas aparecem com os textos do §7 e do §9.
- [x] Os casos da §12 passam; `npm run test`, `vue-tsc` e `lint` limpos.

## 12. Casos de teste

**Schemas**
1. `countReportSchema` aceita o relatório completo, o parcial e `week` nulo.

**Componentes**
2. `WeekCmvCascade`: completa com as seis linhas, sinais e a conferência; `others` só quando diferente de zero.
3. `WeekCmvCascade`: parcial com "Não fecha" e o aviso; `week` nulo com "Ainda não há CMV".
4. `ReportSummaryCards`: somas e contagens do §9.2.
5. `ReportRawTable`: classe, faixa e ordem filtram; "sem vendas para comparar"; não julgado com "—"; perda maior que a saída.
6. `ReportBandBadge`: os três tons.
7. `ReportSemiTable`: colunas do semi.
8. `ReportReturnsTable`: linhas e vazio.

**`views/CountReportView.test.ts`**
9. Admin abre; estoquista volta à Visão Geral.
10. `COUNT_REVERSED` mostra o estado; erro de rede mostra "Tentar novamente".
11. "Voltar para o resultado" leva ao resultado.
12. `ResultHeader` e `ExecutionsTable`: "Ver relatório" leva à rota nova.

> **Revisão 4 (2026-12-04), [Stock-Count 24](./SPEC-24-FRONT-PERIOD-CMV-STOCK-COUNT.md):** "Ver CMV por período" aparece com a rota nova e abre o CMV em "Datas livres" na semana do relatório.

> **Revisão 5 (2026-12-04), [verificação de 2026-12-04](../../../docs/stock-count/VERIFICACAO-CONTAGEM-E-ETIQUETA.md):** (1) F4: a tabela "Semi-preparado" ganha a coluna SAIU (`real` e `real_value`, como a do bruto), antes de LIDO. LIDO não inclui as leituras dentro de uma OP, e sem SAIU a conta Lido − Estimado não batia com o não explicado. Desvio do G01, aprovado pelo usuário. (2) G-1: a legenda de "Semi produzido" na cascata era o exemplo do frame ("molho e base") fixo no código; passa a "produção da semana" (a API não traz os semis produzidos).

> **Revisão 6 (2026-12-05), [Stock-Count 30](./SPEC-30-FRONT-UNEXPLAINED-SHORTAGES-STOCK-COUNT.md):** o card "Não explicado" (§9.2) soma só as faltas (valores positivos), conta os insumos com falta, e a legenda traz "sobras de R$ {valor}" quando há sobras. A sobra não abate a falta, como no Painel (acordo do dashboard, decisão 54).
> **Revisão 7 (2026-12-07), [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) (concluída em parte):** "CMV do ciclo" e relatório sem vendas ficam para depois, sem tela nesta entrega (bloco 4 fora do pedido); o CMV por ciclo (bloco 3) também não entrou (Stock-Count 32, Revisão 3).

