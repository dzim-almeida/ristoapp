# Stock-Count 24 — CMV por período (tela)

> **Revisão 6 (2026-12-06) — substituição planejada pela ADR-003:** a [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) (concluída em 2026-12-07) troca esta tela pela lista de ciclos fechados, sem selo, sem dia a dia e sem faturamento (decisões 146 e 147). O status continua "Concluída" porque a tela implementada ainda é a desta spec.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Stock-Count 23 (backend: `GET /stock-count/cmv`), Stock-Count 21 ("Ver CMV por período" no relatório) |
| Bloqueia     | — |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 131 a 135; [Stock-Count 23](./SPEC-23-PERIOD-CMV-STOCK-COUNT.md) §4 e §5; Figma G03, G04, G05 e G06 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As perguntas abertas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) a tela abre também por um botão "CMV por período" no cabeçalho da Visão Geral, para o admin (D1); (2) a tela abre na semana atual (D2); (3) o gráfico é feito em SVG na própria feature, sem biblioteca (D3); (4) o período fica na URL (D4).


> **Revisão 2 (2026-12-04) — implementação:** (1) **divergência com o §9.5, a confirmar com o usuário:** o G03 aprovado mostra "Rateado" nos dias de uma semana Exata, e o §3 lista os selos "Rateado", "Parte conhecida" e "Estimado"; a tabela segue o Figma: "Estimado" no dia estimado, "Parte conhecida" com parte conhecida e resto, "Rateado" só com resto, e sem selo quando o dia é todo conhecido (`cmvDaySeal`); (2) o gráfico é feito em HTML e CSS, não em SVG, pelo mesmo motivo da D3 (sem biblioteca) e porque a dica do `BaseTooltip` pede um gatilho HTML; continua com `role="img"` e a tabela como alternativa; (3) o aviso de "Rateado" usa o tom neutro do `BaseAlert` (não há tom informativo; pergunta em aberto do `shared`); (4) "Ver CMV por período" do relatório abre em "Datas livres" com os dias operacionais da semana do relatório; (5) o texto do "CMV por dia" muda com o modo e o selo ("O total da semana é exato.", "da quinzena tem dias rateados nas pontas", "do mês é estimado depois da última contagem completa"); (6) "Datas livres" também recusa o início depois do fim ("A data inicial vem antes da final."); `CMV_PERIOD_INVALID` da API mostra "Período inválido" com o texto dela e o erro no campo; (7) no celular, "CMV por período" entra no menu do cabeçalho da Visão Geral; (8) arquivos de apoio: `OPERATIONAL_DAY_START_HOUR` e `CMV_PERIOD_MAX_DAYS` em `constants.ts` (o `NEW_SALES_ROUTE_NAME` já existia), `CountReportView.test.ts`, `schemas/cmv.schema.test.ts` e `components/CmvParts24.test.ts`.

> **Revisão 3 (2026-12-04):** o usuário confirmou a divergência (1) da Revisão 2: a tabela segue o Figma (G03) nos selos dos dias.

> **Revisão 4 (2026-12-04) — verificação ponta a ponta, F17 e F8:** um período que termina depois de hoje é pedido até hoje (o backend recusa o futuro com `CMV_PERIOD_INVALID`), e o rótulo segue mostrando o período escolhido. O vazio diz "O CMV começa na primeira contagem completa. Outra, num dia seguinte, fecha a primeira semana." (também na cascata da semana).

> **Revisão 5 (2026-12-04) — texto dos selos e tom do aviso:** (1) a escolha da Revisão 3 (selos pelo G03), repetida pelo usuário nesta data, entra no texto: o selo sai dos valores do dia, não do `status`, e o §9.5 foi reescrito assim. (2) O aviso "Rateado" usa o tom `info` novo do `BaseAlert` (Revisão 2, item 3). "O CMV começa em…" segue neutro: a spec não dá tom a ele.
> **Revisão 7 (2026-12-07), [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) (concluída em parte):** CMV por período substituído pela lista de ciclos fechados não entrou nesta entrega (bloco 3 da rodada 5 sem escolha entre as propostas A e B); a tela atual continua como estava (Stock-Count 32, Revisão 3).


---

## 1. Objetivo

O admin vê quanto custou o que saiu do estoque num período qualquer: dia, semana, quinzena, mês ou datas livres (131). O total vem com selo (132): Exato quando as pontas são cortes de contagens completas, Rateado quando uma ponta cai dentro de uma semana fechada (133) e Estimado depois da última contagem completa (134); com faturamento, mostra o CMV em % (135).

## 2. Escopo

**Dentro:** rota e tela (G03 a G05) com os estados do G06; botões de entrada "Ver CMV por período" (relatório, 21) e "CMV por período" (Visão Geral, D1).

**Fora:** exportar ou imprimir o CMV; mudar a regra de rateio (backend).

## 3. Inventário do Figma

| Frame | O que entra | Componente |
|-------|-------------|------------|
| G03 | "SÓ PARA O ADMINISTRADOR"; "CMV por período" / "Quanto custou o que saiu do estoque. O dia vira às 4 h da manhã."; "Voltar para Contagem"; `BaseSegmentedControl` Dia, Semana, Quinzena, Mês, Datas livres; navegador do período ("‹ 23/11 a 29/11/2026 ›"); cartões CMV DO PERÍODO (valor, selo "Exato", "As duas pontas são contagens completas."), DO FATURAMENTO ("{%}", "R$ {faturamento} em {n} dias de vendas"), DIAS NÃO EXATOS ("{n} de {total}", "R$ {valor}"); "CMV por dia" / "O total da semana é exato. Por dia, a parte conhecida é o semi lido, o descarte e a devolução; o resto é rateado pelas vendas de cada dia." com barras empilhadas (Dia conhecido, Rateado) e o maior valor rotulado; "Dia a dia" / "A soma dos dias é igual ao CMV do período. Serve para ver tendência, não para cobrar um dia." com DIA, DIA CONHECIDO, RATEADO OU ESTIMADO, CMV DO DIA, SELO ("Rateado", "Parte conhecida", "Estimado") | `PeriodCmvView`, `CmvPeriodPicker`, `CmvSummaryCards`, `CmvDayChart`, `CmvDaysTable` |
| G04 | Quinzena com selo "Rateado" e "Uma ponta cai dentro de uma semana já fechada."; aviso informativo "Rateado: {n} dia não é exato (R$ {v})" / "O dia {d} vem de uma semana que começou em {início}. A soma dos dias dela bate com o CMV da semana." | `CmvSealNotice` |
| G05 | Mês com selo "Estimado", "Até {data}. Muda quando a próxima contagem fechar."; DO FATURAMENTO "—" e "sem faturamento para comparar: faltam vendas de {n} dias"; aviso âmbar "Estimado: {n} dias depois da última contagem completa (R$ {v})" / "{dias} usam a parte conhecida de cada dia e a média diária da última semana. Serve para tendência, não para cobrar um dia." com "Ver contagens"; barras estimadas tracejadas; dias futuros sem barra | `CmvSealNotice`, `CmvDayChart` |
| G06 | "Ainda não há CMV" / "O CMV começa na primeira contagem completa. A segunda fecha a primeira semana." com "Ver contagens"; `CMV_PERIOD_INVALID` "O período pode ter até 366 dias." e "Escolha uma data até hoje." nos campos; "O CMV começa em {data}, na primeira contagem completa. Os dias anteriores ficam fora."; "A contagem de {data} foi estornada." / "As duas semanas vizinhas viraram uma só: {início} a {fim}."; "Sem faturamento para comparar: faltam vendas de {n} dias." com "Lançar vendas"; dica num dia ("{dia da semana} {dd/mm}", Dia conhecido, Rateado, CMV do dia); "Não foi possível calcular o CMV" com "Tentar novamente" | Vários |

## 4. Rota e navegação

Nova rota filha de `contagem`: `cmv`, nome `contagem-cmv` (`CMV_ROUTE_NAME`), `beforeEnter: requireAdmin`, `meta.title: 'CMV por período'`. Query `?modo=dia|semana|quinzena|mes|livre&de=YYYY-MM-DD&ate=YYYY-MM-DD` (D4); valores inválidos caem no padrão (D2). Entradas: "Ver CMV por período" no relatório (21) e "CMV por período" (secundário, `ChartColumn`) no cabeçalho da Visão Geral, só admin (D1). "Ver contagens" → Visão Geral, aba das execuções; "Lançar vendas" → `vendas-novo`.

## 5. Arquivos afetados

Tudo em `features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/cmv.schema.ts`, `cmv-filters.schema.ts` | criar | §8; query da URL (§4) |
| `service.ts` | alterar | `getPeriodCmv(start, end)` |
| `constants.ts`, `route.ts` | alterar | `CMV_ROUTE_NAME`, chave de cache, rota |
| `utils.ts` | alterar | Dia operacional (virada às 4 h), limites de semana (segunda a domingo), quinzena (1–15, 16–fim) e mês; navegação anterior e próximo |
| `composables/usePeriodCmv.ts` | criar | Query e período pela URL |
| `views/PeriodCmvView.vue` (+ `PeriodCmvView.stories.ts`: exato, rateado, estimado, sem CMV) | criar | §9 |
| `components/CmvPeriodPicker.vue`, `CmvSummaryCards.vue`, `CmvSealNotice.vue`, `CmvDayChart.vue`, `CmvDaysTable.vue` | criar | §9 |
| `views/StockCountView.vue`, `views/CountReportView.vue` | alterar | Botão "CMV por período" (D1); "Ver CMV por período" leva à rota (com a semana do relatório) |
| `fixtures.ts`, `README.md` | alterar | Fixtures e arquivos novos |
| Testes do §11 | criar | — |

Estado de partida (2026-12-03): sem biblioteca de gráfico; o `shared` tem `BaseSegmentedControl`, `BaseDateRangePicker` e `BaseTooltip`; o `utils.ts` da feature já formata o dia local de São Paulo (`dayFormat`).

## 6. Contrato consumido

`GET /stock-count/cmv?start&end` (admin): `CmvPeriodOut` da Stock-Count 23 §5. `422 CMV_PERIOD_INVALID` ("Escolha um período de até 366 dias, que não termine depois de hoje.", campo `start`).

## 7. Ações e erros

| Situação | Tela |
|----------|------|
| `CMV_PERIOD_INVALID` em "Datas livres" | Mais de 366 dias → "O período pode ter até 366 dias." no "Até"; fim depois de hoje → "Escolha uma data até hoje."; validados no cliente antes de chamar, e a mensagem da API como reserva |
| Erro de rede | "Não foi possível calcular o CMV" / "Verifique sua conexão e tente novamente." com "Tentar novamente" |
| `seal` nulo e nenhum dia com valor | "Ainda não há CMV" (G06) |
| Algum dia `none` antes do primeiro corte | Aviso "O CMV começa em {primeiro dia com valor}, na primeira contagem completa. Os dias anteriores ficam fora." |

O "›" do navegador fica desabilitado quando o próximo período começa depois de hoje.

## 8. Schemas

Zod espelhando a Stock-Count 23 §5: `cmvSealSchema` (`exact`·`prorated`·`estimated`); `cmvDaySchema` (`day`, `status` `exact`·`prorated`·`estimated`·`none`, `value` e `known` decimais nullable); `cmvWindowSchema` (`start`, `end`, `first_day`, `last_day`, `total`, `known`, `spread` `sales`·`even`); `cmvPeriodSchema` (`start`, `end`, `seal` nullable, `total` nullable, `inexact_days` int, `inexact_value`, `days_without_cmv` int, `revenue` nullable, `cmv_percent` nullable, `days`, `windows`).

## 9. Componentes e telas

### 9.1. `CmvPeriodPicker`

`BaseSegmentedControl` com os cinco modos e, para os quatro fixos, "‹ {rótulo} ›" ("{dd/mm}/{aaaa}", "{dd/mm} a {dd/mm/aaaa}", "{Mês} de {aaaa}"). "Datas livres" mostra `BaseDateRangePicker` com máximo em hoje. Mudar o modo mantém o dia de referência (o fim do período atual, ou hoje).

### 9.2. `CmvSummaryCards`

CMV DO PERÍODO: `total` (ou "—"), selo (Exato `success` com `Check`, Rateado `info` com `Scale`, Estimado `amber` com `Clock`) e legenda por selo: "As duas pontas são contagens completas.", "Uma ponta cai dentro de uma semana já fechada.", "Até {último dia com valor}. Muda quando a próxima contagem fechar.". DO FATURAMENTO: `cmv_percent` e "R$ {revenue} em {n} dias de vendas"; sem `revenue`, "—" e "sem faturamento para comparar" (G05) com "Lançar vendas". DIAS NÃO EXATOS: "{inexact_days} de {dias do período}" e `inexact_value`.

### 9.3. `CmvSealNotice`

Rateado: aviso informativo do G04, com os dias `prorated` e a `windows` que os contém. Estimado: aviso âmbar do G05, com os dias `estimated` e "Ver contagens". Estorno no meio (a API não diz qual contagem foi estornada): sem aviso próprio (D5).

### 9.4. `CmvDayChart`

Uma barra por dia, empilhada em `known` (vermelho escuro, "Dia conhecido") e `value − known` (vermelho claro, "Rateado"); `estimated` com contorno tracejado; `none` e dias futuros sem barra. Eixo Y com três marcas arredondadas; rótulo do maior valor; eixo X com o dia (no mês, de 5 em 5). `BaseTooltip` por barra com o G06. `role="img"` com `aria-label` do total; a tabela abaixo é a alternativa acessível. Implementado em HTML e CSS (R2 item 2; D3 dizia SVG).

### 9.5. `CmvDaysTable`

Dias com valor, do primeiro ao último: DIA, DIA CONHECIDO, RATEADO OU ESTIMADO (`value − known`), CMV DO DIA, SELO pelos valores do dia, como no G03 (R5): "Estimado" no `estimated`; "Parte conhecida" com parte conhecida (`known` > 0) e resto (`value − known` > 0); "Rateado" só com resto; sem selo quando o dia é todo conhecido. Um dia de semana Exata com resto rateado mostra "Rateado".

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "CMV por período" também no cabeçalho da Visão Geral (admin) | Sem relatório aberto, o admin não teria como chegar à tela |
| D2 | Abre na semana atual | A semana é a unidade da contagem; é o G03 |
| D3 | Gráfico próprio, sem biblioteca (SVG na spec; HTML e CSS na implementação, R2) | Não há biblioteca de gráfico; instalar uma pede confirmação |
| D4 | Período na URL | Volta e compartilha o mesmo período, como os filtros das outras telas |
| D5 | Sem aviso de "contagem estornada no meio" | A resposta não diz qual contagem foi estornada; a janela longa aparece no gráfico e na tabela |

## 11. Critérios de aceite

- [x] Os cinco modos calculam o período no dia operacional (virada às 4 h) e chamam a API com `start` e `end`.
- [x] Os cartões, o selo, os avisos e o gráfico seguem o G03, o G04 e o G05.
- [x] Os estados do G06 aparecem com os textos do §7.
- [x] Só o admin abre a tela; as duas entradas levam a ela.
- [x] Os casos da §12 passam; `npm run test`, `vue-tsc` e `lint` limpos.

## 12. Casos de teste

**`utils.test.ts`**
1. Dia operacional: 03:59 é o dia anterior; 04:00 é o dia.
2. Semana de segunda a domingo; quinzena 1–15 e 16–fim; mês; anterior e próximo.

**Schemas**
3. `cmvPeriodSchema` aceita exato, rateado, estimado e `seal` nulo.
4. `cmv-filters.schema`: modo e datas inválidos caem na semana atual.

**Componentes**
5. `CmvSummaryCards`: três selos com as legendas; sem faturamento com "—" e "Lançar vendas".
6. `CmvSealNotice`: rateado e estimado com os dias e valores.
7. `CmvDayChart`: barras empilhadas, tracejado no estimado, sem barra no `none`.
8. `CmvDaysTable`: selos por dia.
9. `CmvPeriodPicker`: "›" desabilitado no período atual; "Datas livres" recusa mais de 366 dias e fim depois de hoje.

**`views/PeriodCmvView.test.ts`**
10. Admin abre na semana atual; mudar o modo muda a URL e a chamada.
11. Erro de rede e "Ainda não há CMV".
12. Estoquista volta à Visão Geral; o botão da Visão Geral só aparece para o admin.
