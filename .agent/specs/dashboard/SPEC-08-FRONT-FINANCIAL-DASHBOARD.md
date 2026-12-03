# Dashboard 08 — Frontend: visão financeira (cards, CMV Real × Teórico, diferença e perdas por causa)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03; gráfico em %, tablet e celular sem frame, ver P9) |
| Camada       | Frontend |
| Dependências | Dashboard 02 (`GET /dashboard/financial`) e Dashboard 07 (base da feature); Transactions 21 (destinos de Movimentações e Perdas declaradas no período) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 3 a 9, 35, 36, 39 a 43, 49 e 51; Figma P1 `1677:1513`, P2 `1702:1293`, E1 `1712:1317`, E2 `1712:1877`, E3 `1712:2367`, E4 `1712:2912`, P1-A `1685:1286`, P4 `1720:1390` (`figma/LINKS.md`) |

> Os frames são lidos pelo Figma MCP na implementação (skill `design`); os textos abaixo são os do frame ou do mapa dos campos, e o que **não tem frame** está marcado "proposta".

---

## 1. Objetivo

Montar a seção "Visão financeira" do Painel com os dados de `/dashboard/financial`: os **quatro cards do topo** (CMV do período, Estoque no fim, Compras recebidas, Perdas declaradas) com a variação contra o período anterior; o gráfico **"CMV REAL × TEÓRICO"** por dia; o card **"Diferença entre CMVs"**; e **"Perdas declaradas por causa"**. A seção troca o bloco reservado da Dashboard 07 e usa o `DashboardSection` dela.

## 2. Escopo

**Dentro do escopo**
- Os componentes da §7 e a leitura de `financial` (`useFinancial`, `financial.schema.ts`).
- Estados: pronto, sem dados (padrão A), incompleto, parcial, nunca lançou venda, sem posição, carregando e erro.
- Os atalhos de cada card (§7.5).
- Gráfico SVG próprio, sem biblioteca (decisão 51).

**Fora do escopo**
- Calcular qualquer R$, percentual, variação ou cor de variação: tudo vem pronto de `financial` (Dashboard 02); o frontend só formata.
- As telas de destino (Transactions 21; relatório da contagem existe).
- O gráfico em % (sem frame, P9): o botão "Exibir" **saiu** do Figma; o modo % só entra quando houver frame (D3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/financial.schema.ts` | criar | Zod do `FinancialOut` (Dashboard 02 §5) |
| `features/dashboard/types.ts`, `constants.ts` | alterar | Tipos; `DESTINATIONS` (§7.5) |
| `features/dashboard/service.ts` | alterar | `getFinancial` (já cabe em `getSection`) |
| `features/dashboard/composables/useFinancial.ts` | criar | `useDashboardSection('financial', financialSchema)` |
| `features/dashboard/components/MetricCard.vue` | criar | Card do topo (§7.1) |
| `features/dashboard/components/VariationLine.vue` | criar | Seta, % ou R$ e "vs. período" (§7.1) |
| `features/dashboard/components/FinancialCards.vue` | criar | Os quatro cards (§7.1) |
| `features/dashboard/components/CmvChart.vue` | criar | Gráfico SVG (§7.2) |
| `features/dashboard/components/DifferenceCard.vue` | criar | §7.3 |
| `features/dashboard/components/LossesByCause.vue` | criar | §7.4 |
| `features/dashboard/components/FinancialSection.vue` | criar | Junta tudo e os estados (§7.6) |
| `features/dashboard/views/DashboardView.vue` | alterar | Usa `FinancialSection` |
| `features/dashboard/utils.ts` | alterar | `formatVariation`, `causeLabel` |
| `features/dashboard/fixtures.ts` | alterar | `financial` de teste (pronto, E1 a E4, sem vendas) |
| `features/dashboard/README.md` | alterar | Arquivos novos |
| Testes do §10 | criar | — |

Conferido no código (2026-12-03):
- `BaseStatCard` (UI-05) é um card de indicador sem seta de variação nem clique: o card do topo desta spec é um componente próprio da feature (D1), que reaproveita `BaseIconTile` e `BaseSkeleton`.
- `shared/utils/decimal.ts` tem `formatMoney(string | null)`; as causas de perda e seus rótulos vêm de Inventory 29 (`causa` na aba de Perdas); o `causeLabel` copia o texto da lista existente via constante da feature, não por import de outra feature (regra 3 da arquitetura).
- Não há biblioteca de gráfico (`package.json`); a Stock-Count 24 também usa SVG próprio.

## 4. Contrato consumido

`GET /dashboard/financial` (Dashboard 02 §5): `FinancialOut`. Erros: os do Dashboard 07 §7.5. Valores em R$ chegam como texto e **não** viram `number`; `change_percent` e os percentuais chegam como texto de uma casa e são exibidos como vêm (com vírgula, `pt-BR`).

## 5. Textos (do frame ou do mapa)

| Onde | Texto |
|------|-------|
| Cards | "CMV do período", "Estoque no fim", "Compras recebidas", "Perdas declaradas" |
| Linha de variação | "▲ 4,7% vs. 16 a 22/11" (seta pelo sentido do valor, cor pelo tom); base anterior zero: "▲ R$ 120,00 vs. 16 a 22/11" |
| CMV sem vendas | só o valor; com `percent`: "33,5% das vendas" |
| CMV sem CMV | "Ainda não há CMV" / "Espera a próxima contagem completa" (padrão A, no card do topo o ícone ocupa o lugar do ícone da métrica) |
| CMV incompleto | "{n} dias sem CMV" (proposta) |
| Estoque sem posição | "Sem posição no corte" |
| Estoque sem custo | "{n} insumos sem custo" (proposta; decisão 10) |
| Perdas sem valor | "{n} sem valor" (decisão 36: "avisar quando parte não tem valor") |
| Gráfico | título "CMV REAL × TEÓRICO"; subtítulo "Real: o que saiu do estoque. Teórico: o que as vendas pediam."; legenda "Teórico" e "Real"; nota "Os valores de cada dia são aproximados." |
| Sem vendas | título "CMV REAL", sem subtítulo de Teórico |
| Diferença | título "Diferença entre CMVs", legenda "CMV real − CMV teórico"; sem diferença: "Sem diferença" e o motivo |
| Perdas por causa | título "Perdas declaradas por causa"; atalho "Ver perdas declaradas" |

Motivos de "Sem diferença" (propostas, o frame E1 mostra o formato): `no_cmv` "Falta a próxima contagem completa"; `incomplete_cmv` "O CMV do período está incompleto"; `sales_gap` "Faltam vendas lançadas em {n} dias" (com `coverage.missing_days`) ou "Há vendas que cruzam o período"; `no_revenue` "As vendas lançadas não têm valor".

## 6. Regras de exibição

1. **Cor** (decisão 41): o tom vem do backend; `favorable` usa o verde de sucesso, `unfavorable` o vermelho de erro e `neutral` o texto suave. A seta nunca depende da cor (também lida pelo leitor de tela: "subiu 4,7% em relação a 16 a 22/11, favorável").
2. **Sem variação** (`variation == null`): a linha some e o card mantém só o valor.
3. **Selo** do CMV: só `prorated` e `estimated` (decisão 40), como `BaseBadge` no card do CMV; o texto vem de `sealLabel` (Dashboard 07).
4. **Perdas e CMV com valor ausente ficam neutros** (P1/E1: dado ausente fica neutro, decisão 50).
5. **Bloco com contagem zero fica neutro**, sem vermelho nem âmbar (decisão 50, leve).
6. **Quem nunca lançou venda** (`uses_sales == false`): o gráfico vira só "CMV REAL", a linha do Teórico e o card "Diferença entre CMVs" **não** são renderizados e o CMV não tem "% das vendas" (decisão 42).
7. **Sem frame (P9):** o gráfico em % e o estado "carregando" próprio do gráfico; o gráfico usa um esqueleto de bloco.

## 7. Componentes

### 7.1. `MetricCard`, `VariationLine`, `FinancialCards`

`MetricCard`: título, valor (`formatMoney`), ícone de métrica (`BaseIconTile`), `VariationLine`, e `slot` de nota. É um `<a>`/botão com `aria-label` quando tem destino. Estados: carregando (`BaseSkeleton`), sem dados (padrão A: `BaseEmptyState` pequeno com `BaseIconTile` de marca, título escuro e motivo abaixo, no lugar do ícone da métrica), pronto. `VariationLine` recebe `Variation | null` e o rótulo do período de comparação (do contexto da Dashboard 07).

`FinancialCards`: grade de 4 (§7.4 da Dashboard 07 para tablet e celular). Ícones lucide: `Gauge` (CMV), `Boxes` (Estoque), `ShoppingCart` (Compras), `TriangleAlert` (Perdas) (propostas).

### 7.2. `CmvChart`

SVG próprio. Eixo X: um tick por dia do período (rótulo curto "23", "24"...; em períodos de mais de 31 dias, um a cada N dias). Eixo Y: R$ do dia. Duas séries: **Real** (linha cheia, cor de marca) e **Teórico** (linha de cor neutra), com pontos nos dias com valor; dias sem valor interrompem a linha (não ligam). Dias com `real_status` `estimated` ficam **tracejados** (E4); `prorated` com ponto vazado. Tooltip ao passar o mouse e ao focar o dia (acessível por teclado): dia, "Real R$ x", "Teórico R$ y", e o selo do dia. O Teórico só existe nos dias com lançamento de um dia (`theoretical`); sem nenhum dia, a série some e aparece "Teórico do período: R$ {total}" como linha horizontal de resumo quando `theoretical.total` existe (lançamento semanal; proposta). `role="img"` com `aria-label` que resume o total e os dias; tabela equivalente escondida visualmente (`<table class="sr-only">`) para leitor de tela.

### 7.3. `DifferenceCard`

Mostra "R$ {value}" e "{percent_points} p.p." (sinal explícito, "+4,5 p.p." como no exemplo do Figma) com "CMV real − CMV teórico". Indisponível: "Sem diferença" + motivo (§5). Tom sempre neutro (Dashboard 02 D4).

### 7.4. `LossesByCause`

Lista das causas com valor, `count` e uma barra horizontal proporcional ao maior valor, ordenada como a resposta (maior valor primeiro). "{n} sem valor" quando `without_value_count > 0`. Atalho "Ver perdas declaradas". Vazio: "Nenhuma perda declarada no período" (padrão A).

### 7.5. Atalhos

Em `constants.ts`: `DESTINATIONS` com os **nomes de rota** como texto (a feature não importa de outra feature; um teste confere que cada nome existe no router):

| Card | Destino | Query |
|------|---------|-------|
| CMV do período e gráfico | `contagem-relatorio` (`executionId = report.execution_id`) | — (sem `report`, o card não é clicável) |
| Estoque no fim | `estoque` | — |
| Compras recebidas | `movimentacoes` | `tipo=entrada&periodo=painel&de={period.start_at}&ate={period.end_at}` (Transactions 21) |
| Perdas declaradas e "Ver perdas declaradas" | `movimentacoes` | `aba=perdas&perda-periodo=painel&perda-de={period.start_at}&perda-ate={period.end_at}`; clicar numa causa soma `causa={cause}` |
| Diferença entre CMVs | `vendas` | — (Sales já mostra a cobertura) |

### 7.6. `FinancialSection`

`DashboardSection` com os cards na linha de cima, e abaixo o gráfico ao lado do card de diferença e de "Perdas por causa" (como no P1). E2 (só a primeira contagem): só "Estoque no fim" tem valor e a seção vira o aviso do Dashboard 07 com "Ver contagens" no lugar do gráfico. E1 a E4: pelos estados da §6.

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `MetricCard` próprio, sem estender `BaseStatCard` | O stat card não tem variação, seta nem clique; estendê-lo mudaria um componente de 8 telas por uma só |
| D2 | Tom, seta e percentual vêm prontos do backend | Uma só regra de cor (Dashboard 02 §6.2); o frontend não compara percentuais |
| D3 | Sem modo % no gráfico | O frame não existe (P9) e o botão "Exibir" saiu do Figma; o backend já devolve `percent_available` e os percentuais por dia, para a spec ou revisão que trouxer o frame |
| D4 | O Teórico por lançamento semanal aparece como linha-resumo | O R$ por dia só existe em lançamento de um dia; esconder o Teórico inteiro tiraria a diferença que o card ainda calcula |
| D5 | O gráfico é acessível por tabela escondida | SVG sem alternativa textual não serve a leitor de tela; a tabela reaproveita os mesmos dados |
| D6 | Textos marcados "proposta" | O Figma não os traz; entram na checagem de design antes de fechar |

## 9. Critérios de aceite

- [ ] Os quatro cards mostram valor e variação (seta, % e período) e as cores seguem o tom devolvido.
- [ ] CMV e perdas seguem a regra de ausência (sem variação, neutros); "Estoque no fim" mostra "Sem posição no corte"; o aviso de insumos sem custo aparece quando há.
- [ ] O gráfico mostra Real e Teórico, interrompe a linha nos dias sem valor, tracejado nos estimados, com tooltip e alternativa em tabela.
- [ ] "Diferença entre CMVs" mostra o valor e os p.p., ou "Sem diferença" com o motivo certo.
- [ ] Quem nunca lançou venda não vê o Teórico, a diferença nem "% das vendas".
- [ ] Cada atalho abre o destino certo, com as datas do período (`start_at`, `end_at`).
- [ ] A seção carrega, falha e se refaz sozinha, sem afetar as outras.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com o frame no navegador (skill `verify`) nos estados P1, P2, E1 a E4.

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `financial.schema.test.ts` | Aceita o `FinancialOut` completo e o de quem nunca lançou venda; recusa `tone` desconhecido |
| 2 | `utils.test.ts` | `formatVariation`: sobe com %, desce com %, base zero com R$, `flat` |
| 3 | `VariationLine.test.ts` | Seta e % pelo sentido, cor pelo tom (favorável, desfavorável, neutro); texto para leitor de tela |
| 4 | `VariationLine.test.ts` | `null`: nada é renderizado |
| 5 | `MetricCard.test.ts` | Valor, carregando, sem dados no padrão A, clicável com `aria-label` |
| 6 | `FinancialCards.test.ts` | Os quatro cards com os valores; "CMV do período" com "33,5% das vendas" só com `percent` |
| 7 | `FinancialCards.test.ts` | CMV `waiting`: "Ainda não há CMV"; `incomplete`: "n dias sem CMV", sem variação |
| 8 | `FinancialCards.test.ts` | Selo só em rateado e estimado |
| 9 | `FinancialCards.test.ts` | Estoque `no_position`: "Sem posição no corte"; `items_without_cost` mostra o aviso |
| 10 | `FinancialCards.test.ts` | Perdas com `without_value_count`: "n sem valor" |
| 11 | `CmvChart.test.ts` | Um tick por dia; dias sem valor interrompem a linha; estimado tracejado |
| 12 | `CmvChart.test.ts` | Tooltip por mouse e por foco; tabela `sr-only` equivalente; `aria-label` |
| 13 | `CmvChart.test.ts` | Sem `theoretical`, a série some; com `theoretical.total` e sem dias, a linha-resumo |
| 14 | `CmvChart.test.ts` | Sem vendas (`uses_sales` falso): título "CMV REAL" e só uma série |
| 15 | `DifferenceCard.test.ts` | Valor e "+4,5 p.p."; cada motivo de indisponibilidade com o texto da §5 |
| 16 | `LossesByCause.test.ts` | Ordem da resposta, barras proporcionais, "n sem valor", vazio no padrão A |
| 17 | `FinancialSection.test.ts` | Carregando, erro com "Tentar novamente", conteúdo; falha só desta seção |
| 18 | `FinancialSection.test.ts` | E2 (primeira contagem): só o Estoque no fim; aviso com "Ver contagens" |
| 19 | `FinancialSection.test.ts` | Quem nunca lançou venda: sem Teórico, sem Diferença, sem "% das vendas" |
| 20 | `constants.test.ts` | `DESTINATIONS`: cada nome de rota existe no router; os links levam `start_at` e `end_at` do período |
| 21 | `FinancialSection.stories.ts` | P1, P2, E1, E2, E3, E4 |
