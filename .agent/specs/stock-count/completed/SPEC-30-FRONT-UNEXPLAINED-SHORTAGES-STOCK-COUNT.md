# Stock-Count 30 — Relatório da contagem: "Não explicado" só com as faltas

> **Revisão 2 (2026-12-07) — situação em aberto (pergunta ao usuário):** o destino desta spec diverge entre duas fontes e **não foi decidido** aqui. A decisão 91 do acordo do dashboard a renumera para **Stock-Count 34** e a decisão 92 manda **revisá-la**; o pedido desta rodada de specs a **invalida**. Por isso o arquivo não foi renomeado nem marcado como invalidado. Fatos conferidos em `origin/feat/count-and-label` (`f1a1ef9`): (1) `frontend/src/features/stock-count/components/ReportSummaryCards.vue`, o único arquivo que esta spec altera (§3), **foi apagado** no commit `2cc607d` ("the report shows the cycle CMV and one consumption table", G01i-1); (2) a tela do relatório da CAL não mostra mais o card "Não explicado" (nenhum componente lê `unexplained_value`; o campo segue só no schema); (3) o "não explicado" sai do painel enquanto `SALES_COMPARISON_ENABLED = False` (decisão 7 desta rodada). **Recomendação:** invalidar, sem número novo, porque o arquivo e o card que ela muda não existem na CAL; a regra "só faltas" (decisão 54) volta numa spec nova quando a comparação com vendas voltar. Alternativa (decisões 91 e 92): renumerar para 34 e reescrever sobre a tabela de consumo da CAL.

> **Revisão 1 (2026-12-07):** número 34 na renumeração (decisão 91). Antes do merge, conferir se a CAL de 06/12 já traz o ajuste "não explicado só com as faltas" (commit `f3e0e56d` da `feat/dashboard-front`): a Stock-Count 30 da CAL é outra spec, o relatório por ciclo. Ver acordo do dashboard, decisões 54 e 92.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Frontend |
| Dependências | Stock-Count 21 (relatório), na `feat/count-and-label` que entra na `develop` (acordo do dashboard, decisão 38) |
| Bloqueia     | Dashboard 11 (o "Ver relatório" precisa abrir o mesmo número) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisão 54; fato F24; [Dashboard 05](../../dashboard/completed/SPEC-05-PRODUCTION-COUNT-DASHBOARD.md) D1 |

> **Revisão 1 (2026-12-05) — implementação:** (1) a nota da §8 entrou como Revisão 6 da Stock-Count 21. (2) Os casos 2 e 4 já valiam antes da mudança (só faltas; item não julgado fora) e ficam como guarda; os casos 1 e 3 falharam por asserção. (3) Verificação visual do card no frame G01 (`1539:4959`) em 1280, 768 e 390 px: a legenda cabe numa linha no card de 228 px.

---

## 1. Objetivo

O card "Não explicado" do relatório soma hoje os valores **com sinal**: a sobra de um insumo abate a falta de outro. O Painel soma só as faltas e mostra as sobras à parte. Com R$ 100 de falta e R$ 30 de sobra, o relatório diria R$ 70 e o Painel R$ 100, na tela que o próprio Painel abre. Esta spec leva o relatório à regra do Painel.

## 2. Escopo

**Dentro do escopo**
- O card "Não explicado" do resumo do relatório: valor, contagem de insumos e legenda das sobras.

**Fora do escopo**
- O backend: `unexplained_value` continua com sinal, por insumo (Stock-Count 18).
- As tabelas do relatório: o valor de cada insumo continua com o próprio sinal, e a ordem não muda.
- Os outros três cards.
- Mudar a `feat/count-and-label`: a spec é implementada na série do painel, depois do merge.

## 3. Inventário do Figma

O card está no frame G01 da Stock-Count 21. Não há frame para a legenda das sobras: é **proposta** desta spec.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/components/ReportSummaryCards.vue` | alterar | A conta e a legenda do card (§6) |
| `frontend/src/features/stock-count/components/ReportParts21.test.ts` | alterar | O caso do resumo (§9) |

Conferido no código de `origin/feat/count-and-label` (`f3d3cdf`):
- `ReportSummaryCards.vue` soma com `sumMoney` o `unexplained_value` de todos os itens `judged` com valor, e conta os que têm `unexplained` diferente de zero.
- O teste espera `R$ 147,60` e "4 insumos" sobre `REPORT.items` (150,00 + 3,20 − 12,00 + 6,40).
- `compareDecimal` e `formatMoney` vêm de `@/shared/utils/decimal`; `sumMoney` é do `utils.ts` da feature.

## 5. Contrato consumido

`GET /stock-count/executions/{id}/report` (Stock-Count 18), sem mudança.

## 6. Especificação técnica

Sobre os itens `judged` com `unexplained_value` não nulo:

- **Valor do card:** soma dos `unexplained_value` **positivos**. Nunca é negativo.
- **Contagem:** itens com `unexplained` (quantidade) **maior que zero**.
- **Sobras:** soma do módulo dos `unexplained_value` **negativos**.
- **Legenda:** "{n} insumos", ou "{n} insumos · sobras de R$ {valor}" quando as sobras são maiores que zero.

A soma é em texto decimal, como hoje; nenhum valor vira `number`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Só as faltas no valor | Acordo do dashboard, decisão 54, escolhida pelo usuário |
| D2 | As sobras entram na legenda do mesmo card, sem card novo | Não esconder a sobra que saiu da soma, sem mudar a grade de quatro cards |
| D3 | A soma continua no frontend | O relatório já devolve o valor por insumo, e a mudança fica em um componente |

## 8. Ajustes em outras specs

- **Stock-Count 21** §9.2, nota de revisão a aplicar: o "Não explicado" soma só as faltas e a legenda traz as sobras (Stock-Count 30).

## 9. Critérios de aceite

- [x] Uma sobra não reduz o "Não explicado".
- [x] A legenda mostra as sobras só quando existem.
- [x] O valor do card é igual ao "Não explicado" do Painel para a mesma contagem.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`ReportParts21.test.ts`** (`ReportSummaryCards`)

1. Sobre `REPORT.items`: valor `R$ 159,60` e legenda "3 insumos · sobras de R$ 12,00"; os outros três cards como antes.
2. Só faltas: a legenda não cita sobras.
3. Só sobras: valor `R$ 0,00`, legenda "0 insumos · sobras de R$ {valor}".
4. Item não julgado fica fora do valor, da contagem e das sobras.
