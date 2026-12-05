# Dashboard 14 — Frontend: evolução por contagem

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-04; tablet sem frame, ver P9) |
| Camada       | Frontend (Vue 3 + TanStack Query) |
| Dependências | Dashboard 13 (`GET /dashboard/count-history`), 07 (base e `DashboardSection`) e 08 (tokens de cor e atalho do relatório) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 35, 42, 49, 51, 61 e 62; Figma GH1 `1764:1521` e GH2 `1764:2137` (seção), estados G2 `1758:1551`, G3 `1758:1720`, G4 `1758:1884` e G5 `1758:1997` (`figma/LINKS.md`) |

> Os frames são lidos pelo Figma MCP na implementação (skill `design`). Nos estados G2 a G5, o destaque do intervalo do período e os valores no topo do card **não valem** mais (decisão 61).

---

## 1. Objetivo

Montar a seção "Evolução por contagem", logo abaixo da visão financeira: um gráfico de barras com o CMV Teórico e o Real dos últimos intervalos entre contagens, com o trecho em aberto como Real estimado. A seção não muda com o seletor de período.

## 2. Escopo

**Dentro do escopo**
- A consulta, o gráfico, a dica, o clique, o celular e os estados.

**Fora do escopo**
- Calcular CMV, Teórico ou diferença: vêm da Dashboard 13.
- Alternar entre R$ e %, escolher quantidade de intervalos ou navegar para os mais antigos.
- Biblioteca de gráfico (decisão 51).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/history.schema.ts` | criar | Zod do `CountHistoryOut` |
| `features/dashboard/service.ts`, `types.ts`, `constants.ts` | alterar | `getCountHistory()`, tipos, `dashboardKeys.countHistory()` |
| `features/dashboard/composables/useCountHistory.ts` | criar | `useQuery` sem o período na chave |
| `features/dashboard/components/CountHistorySection.vue` | criar | Seção, referência, legenda e estados |
| `features/dashboard/components/CountHistoryChart.vue` | criar | Barras, dica, clique e celular (§6) |
| `features/dashboard/utils.ts` | alterar | `formatInterval`, `formatCompactDifference`, `axisStep` |
| `features/dashboard/views/DashboardView.vue` | alterar | A seção depois da visão financeira |
| `features/dashboard/fixtures.ts`, `README.md` | alterar | Histórico de teste; arquivos novos |
| Testes do §10 | criar | — |

## 4. Contrato consumido

`GET /dashboard/count-history` (Dashboard 13 §5), sem parâmetro. Erros: os da Dashboard 07 §7.3. Valores em R$ chegam como texto; viram `number` **só** para a geometria das barras, a escala do eixo e o rótulo abreviado, nunca para somar ou subtrair.

## 5. Textos

| Onde | Texto |
|------|-------|
| Seção | "Evolução por contagem"; referência "Últimos 8 intervalos · não muda com o período" (com menos, "Últimos {n} intervalos"; com um, "Último intervalo"; proposta) |
| Legenda | "Teórico", "Real", "Real estimado" (este só quando há trecho em aberto; "Teórico" não aparece para quem nunca lançou venda) |
| Eixo | "R$ 0", "R$ 5 mil", "R$ 10 mil", "R$ 15 mil" |
| Sob a coluna | "23–29/11" (mesmo mês) ou "26/10–01/11"; abaixo, "+1,8 mil", "sem vendas" ou "estimado" |
| Coluna em aberto | "{n} dias" acima da barra |
| Dica | "{dd/mm} a {dd/mm}", "Teórico", "Real", "Diferença", "Clique para ver o relatório ›"; sem Teórico: "Sem diferença: faltam vendas neste intervalo."; em aberto: "Real estimado" e "Pela média do último intervalo contado" (proposta) |
| Celular | "Teórico R$ 11.500 · Real R$ 12.800", "Diferença +R$ 1.300", "Ver relatório ›" |
| Vazio | "Ainda não há intervalo entre contagens" / "Aparece depois de duas contagens completas." (proposta) |

## 6. Gráfico

- **Barras agrupadas**, uma coluna por intervalo, da mais antiga (esquerda) para a mais nova: Teórico (`--rs-chart-theoretical`) e Real (`--rs-chart-real`). Sem Teórico, só a barra do Real, na mesma posição.
- **Trecho em aberto:** depois de uma linha vertical tracejada, barra do Real tracejada e clara (a mesma cor), sem barra de Teórico quando ele não vem.
- **Eixo:** começa em zero; três divisões. `axisStep(max)` é o menor valor de 1, 2 ou 5 × 10ⁿ cujo triplo alcança o maior valor mostrado. Valor negativo (Dashboard 13 D5) desenha barra de altura zero; a dica e o rótulo mostram o número.
- **Rótulo abreviado:** de R$ 1.000 para cima, uma casa em "mil"; abaixo, o inteiro. Sinal sempre explícito.
- **Dica** no mouse e no foco do teclado; `Esc` fecha.
- **Clique:** coluna fechada é um link para `contagem-relatorio` com `report.execution_id`; a coluna em aberto não é link.
- **Celular (< 640 px):** os 4 últimos intervalos; o toque numa coluna mostra os valores abaixo do gráfico, com "Ver relatório ›" (sem o link na em aberto). A mais nova fechada vem selecionada.
- **Acessibilidade:** cada coluna é focável, com `aria-label` com datas, valores e a diferença; tabela equivalente `sr-only`. Nada depende só de cor: o estimado é tracejado e rotulado.

## 7. Estados

A seção usa o `DashboardSection` (carregando e erro próprios, com "Tentar novamente"). `intervals` vazio: padrão A com o texto da §5. Quem nunca lançou venda (`uses_sales == false`): só o Real, sem Teórico na legenda, na dica e na tabela, e sem a linha de diferença.

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Consulta própria, sem o período na chave | A seção não segue o seletor (decisão 61); trocar de período não a refaz nem mostra esqueleto |
| D2 | Barras em HTML ou SVG próprio na feature | Decisão 51 |
| D3 | A escala é calculada no frontend | É geometria de desenho, não número de negócio |
| D4 | A coluna em aberto não é link | Não há contagem que a feche |

## 9. Critérios de aceite

- [ ] A seção mostra as colunas na ordem, com a diferença, "sem vendas" ou "estimado" embaixo.
- [ ] Trocar o período não refaz a consulta nem muda a seção.
- [ ] A dica abre no mouse e no teclado; clicar numa coluna fechada abre o relatório da contagem certa.
- [ ] No celular aparecem 4 intervalos e o toque mostra os valores.
- [ ] Quem nunca lançou venda vê só o Real.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com GH1 e GH2 no navegador (skill `verify`).

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `history.schema.test.ts` | Aceita a resposta completa e a vazia; recusa `kind` desconhecido |
| 2 | `utils.test.ts` | `formatInterval` no mesmo mês, entre meses e entre anos |
| 3 | `utils.test.ts` | `formatCompactDifference`: "+1,8 mil", "+850", "−1,2 mil", zero |
| 4 | `utils.test.ts` | `axisStep`: 14.200 dá 5.000; 900 dá 500; tudo zero não quebra |
| 5 | `useCountHistory.test.ts` | A chave não leva o período; mudar a URL não refaz a consulta |
| 6 | `CountHistoryChart.test.ts` | Uma coluna por intervalo, alturas proporcionais, só o Real sem Teórico, negativo com altura zero |
| 7 | `CountHistoryChart.test.ts` | Trecho em aberto: separador, tracejado, "3 dias", "estimado", sem link |
| 8 | `CountHistoryChart.test.ts` | Dica no mouse e no foco, com os três casos da §5; `Esc` fecha |
| 9 | `CountHistoryChart.test.ts` | Coluna fechada aponta para `contagem-relatorio` com o `execution_id` |
| 10 | `CountHistoryChart.test.ts` | Celular: 4 colunas, a mais nova fechada selecionada, toque troca os valores |
| 11 | `CountHistorySection.test.ts` | Carregando, erro com "Tentar novamente", vazio, referência com 8, com menos e com 1 |
| 12 | `CountHistorySection.test.ts` | Quem nunca lançou venda: sem Teórico na legenda, na dica e na tabela |
| 13 | `CountHistorySection.stories.ts` | GH1, GH2, sem vendas, quem nunca lançou, vazio |
