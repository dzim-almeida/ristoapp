# Stock-Count 32 — Frontend: o período da contagem

> **INVALIDADA (2026-12-07) — não implementar.** Depende da Stock-Count 31 (dia que a contagem fecha), também invalidada pela decisão 80 do acordo do dashboard. Substituída pela **Stock-Count 32 da `feat/count-and-label`** (`SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md`, telas do fechamento de ciclos), sobre a ADR-003 (`origin/feat/count-and-label:.agent/docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md`, ainda fora desta branch) do `stock-count`. Saem o `ClosingDayChoice.vue`, a pergunta do dia no envio e na validação e o período "De … até" na conferência e no relatório; a legenda da semana em aberto do card de perdas (decisão 72) perde o objeto, porque a aba de perdas saiu da CAL (Inventory 39 e Transactions 21 de lá). Sem número novo (decisão 91): o 32 é da CAL. O código de 05/12 sai no merge (decisão 100).

> **Revisão 1 (2026-12-07):** substituída, como a Stock-Count 31 (acordo do dashboard, decisão 80). O número 32 é da CAL (`FRONT-CLOSING-CYCLES`, ativa). Os frames de envio e validação com escolha de dia (P9) saem da lista de telas a aprovar.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) — invalidada em 2026-12-07 (decisão 80) |
| Camada       | Frontend (Vue 3 + TanStack Query) |
| Dependências | Stock-Count 31 (`SubmitRequest`, `ValidateRequest.closing_day`, `closing_day`, `closing_day_choices`, `period_start`, `covers_all_items`) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 63 a 67 e 72; Figma do envio E03 (Stock-Count 19, `feat/count-and-label`) |

> Os arquivos foram conferidos em `origin/feat/count-and-label` (`f3d3cdf`, 2026-12-04). Os textos novos são **propostas** do agente e entram na checagem de design antes de fechar.

> **Revisão 1 (2026-12-05) — implementação:** (1) O bloco do período é um componente da feature, `components/ClosingDayChoice.vue`, usado pelos dois diálogos (fora da lista). A pergunta fica visível acima dos cartões e nomeia o grupo por `aria-labelledby`, porque a `legend` do `BaseOptionCardGroup` só vira `aria-label`. (2) Também fora da lista, na feature: `components/ReviewHeaderCards.vue` (o período da conferência fica no card "Corte", abaixo de "primeiro envio"), `utils.ts` (`dayMonth`, `weekdayDayMonth`, `periodStartOf`, `closingPeriodText`, `countPeriodText`), o tipo `ClosingDayChoices` em `types.ts` e as stories `SubmitDialog.stories.ts` e `ValidateDialog.stories.ts`. (3) O envio com um dia recusado (`COUNT_CLOSING_DAY_INVALID`) deixa o diálogo aberto com a mensagem do servidor, e a página não repete o erro. (4) As opções mostram "{dia abreviado}, {dd/mm}" ("Sex, 04/12"). (5) Testes antigos ajustados ao contrato novo: o envio de `ExecutionProgressView.test.ts` marca um dia, e a validação de `ReviewView.test.ts` leva `closing_day`. (6) Verificação no navegador (stack local na nuvem): envio sem marcação, marcação por teclado, 375 px, envio com o dia anterior, conferência "Até 04/12", troca para o dia do corte na validação e relatório "Até 05/12". O `409` de `GET .../pendings` logo depois de validar vem da invalidação da validação, que já existia, e não desta spec.

---

## 1. Objetivo

No diálogo "Enviar a contagem", a pessoa vê o período da contagem e marca o último dia: hoje ou o anterior. Depois, o período aparece na conferência do admin, que pode corrigir o dia no diálogo de validar, e no relatório.

## 2. Escopo

**Dentro do escopo**
- O período no `SubmitDialog`, a escolha do dia, o envio e o erro.
- O período na conferência e no relatório.
- A legenda do card "Maiores que a saída" da aba de perdas.
- A mesma escolha no diálogo de validar.

**Fora do escopo**
- Trocar o dia de uma contagem já validada.
- Calcular o início ou os dias aceitos: vêm do backend.
- Sugerir um dia.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/stock-count/components/SubmitDialog.vue` (+ `.test.ts`) | alterar | O período e a escolha do dia (§6) |
| `features/stock-count/components/ValidateDialog.vue` (+ `.test.ts`) | alterar | O período e a escolha do dia (§6.1) |
| `features/stock-count/schemas/review-actions.schema.ts`, `composables/useValidateExecution.ts` | alterar | `ValidateBody.closing_day` e o erro novo |
| `features/stock-count/composables/useSubmitExecution.ts`, `service.ts` | alterar | `submitExecution(id, closingDay)` |
| `features/stock-count/views/ExecutionProgressView.vue` | alterar | Passa as opções, o dia e o período ao diálogo |
| `features/stock-count/views/ReviewView.vue`, `views/CountReportView.vue` | alterar | Mostram o período |
| `features/stock-count/schemas/`, `types.ts` | alterar | Os campos novos da execução e do relatório |
| `features/movements/components/DeclaredLossesSummaryCards.vue` (+ teste) | alterar | A legenda "na última contagem" vira "na última contagem completa" |
| Fixtures e stories | alterar | Com os campos novos |
| Testes que usam o envio (`useExecutionActions.test.ts`) | alterar | Mandam o dia |

## 4. Contrato consumido

Stock-Count 31 §4, §5 e §6.8. Erro `COUNT_CLOSING_DAY_INVALID`: a mensagem aparece no diálogo (de envio ou de validar) e a execução é relida, para as opções novas.

## 5. Textos (propostas)

| Onde | Texto |
|------|-------|
| Título do bloco | "Período desta contagem" |
| Início, quando há | "De {dd/mm}" (texto fixo, sem edição) |
| Primeira contagem completa | "Primeira contagem completa: não há início para comparar." |
| Parte dos insumos | "Contagem de parte dos insumos: cada um é comparado desde a própria última contagem." |
| Pergunta | "Até que dia esta contagem vale?" |
| Opções | "{dia da semana}, {dd/mm}" e, abaixo, "Dia anterior" ou "Hoje" (na validação, "Dia anterior" ou "Dia do corte") |
| Apoio | "As vendas até o dia marcado entram nesta contagem. Contou antes de abrir? Marque o dia anterior." |
| Apoio na validação | "As vendas até o dia marcado entram nesta contagem. Depois de validada, o dia não muda." |
| Reenvio | "De {dd/mm} até {dd/mm}" ou "Até {dd/mm}" (sem opções) |
| Conferência e relatório | "Período: {dd/mm} a {dd/mm}" ou, sem início, "Até {dd/mm}", junto do corte |
| Aba de perdas, card "Maiores que a saída" | "na última contagem completa" |

## 6. Comportamento

- No primeiro envio, o bloco fica abaixo do resumo e acima do aviso do corte, que não muda.
- A escolha é um `BaseOptionCardGroup` (`legend` com a pergunta, `columns` 2, `size="compact"`) com dois `BaseOptionCard`, o dia anterior primeiro. **Nenhum vem marcado.**
- "Enviar contagem" fica desabilitado até um dia ser marcado.
- "De {dd/mm}" aparece quando `period_start` vem e não é posterior ao dia marcado; antes de marcar, quando não é posterior a `closing_day_choices.same` (comparação das datas como texto ISO).
- `covers_all_items` falso: o texto de parte dos insumos. Verdadeiro e `period_start` nulo: o de primeira contagem completa.
- No reenvio (`closing_day_choices` nulo), só o texto, o botão fica habilitado e o envio vai sem o campo.
- Ao reabrir o diálogo, nada vem marcado.
- As datas são formatadas, nunca calculadas, no frontend.

### 6.1. Diálogo de validar

- O bloco "Período desta contagem" fica abaixo do resumo e acima da caixa das compras, com o mesmo "De", o mesmo grupo de opções e a mesma regra do "De".
- Vem marcado o `closing_day` da execução, que é o que quem enviou declarou. Ao reabrir o diálogo, volta a ele.
- `confirm` passa a levar o dia junto de `purchasesAttested`; o "Tentar novamente" leva o dia marcado.
- Depois de um `COUNT_CLOSING_DAY_INVALID`, a execução é relida; se o dia marcado não está entre as opções novas, a marcação sai e "Validar e baixar" fica desabilitado.
- Na visão de pendência nova (F06), o bloco não aparece.
- A linha "Janela: até {corte}" não muda: ela fala das compras, pelo instante.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Escolha dentro do diálogo que já existe | Um passo a mais seria atrito numa ação que a cozinha faz no celular |
| D2 | Duas opções em cartão, com a data escrita, e nenhuma marcada | Decisão 67: sem inferência; com só dois dias possíveis, marcar é mais direto que um campo de data |
| D3 | Sem tipo "diária" ou "semanal" na tela | O que separa as contagens é a completude (decisões 64 e 65) |
| D4 | A troca do admin é no diálogo de validar, não no cabeçalho da conferência | O dia só é gravado junto da validação; uma escolha solta na tela pareceria já salva |

## 8. Ajustes em outras specs

- Nota de revisão na Stock-Count 19 (§9.2, o diálogo de envio; §9.7, o de validar), aplicada na implementação.
- Nota de revisão na Transactions 20 (legenda do card "Maiores que a saída"), na implementação.

## 9. Critérios de aceite

- [x] O primeiro envio mostra o período e os dois dias sem nenhum marcado, só envia com um marcado e manda o escolhido.
- [x] O reenvio mostra o período gravado, sem opções.
- [x] A conferência e o relatório mostram o período.
- [x] O admin corrige o dia no diálogo de validar, e o relatório mostra o dia novo.
- [x] A escolha funciona por teclado e em 375 px de largura.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; fluxo conferido no navegador (skill `verify`).

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `SubmitDialog.test.ts` | "De" fixo, as duas opções com as datas, nenhuma marcada e o botão desabilitado; os três casos de texto da §5 |
| 2 | `SubmitDialog.test.ts` | Marcar habilita o botão e confirmar emite a data; `period_start` posterior ao dia marcado some; reabrir limpa |
| 3 | `SubmitDialog.test.ts` | Reenvio: texto fixo, sem opções, botão habilitado, confirma sem data |
| 4 | `useExecutionActions.test.ts` | O envio manda `closing_day`; `COUNT_CLOSING_DAY_INVALID` mostra a mensagem e relê a execução |
| 5 | `ReviewView` e `CountReportView` (testes das views) | "Período: {dd/mm} a {dd/mm}" e "Até {dd/mm}" |
| 6 | `ValidateDialog.test.ts` | O dia declarado marcado; trocar e confirmar emite o dia novo; F06 sem o bloco |
| 7 | `useReviewActions.test.ts` | A validação manda `closing_day`; `COUNT_CLOSING_DAY_INVALID` mostra a mensagem e relê a execução |
| 8 | `DeclaredLossesSummaryCards.test.ts` | A legenda "na última contagem completa" |
