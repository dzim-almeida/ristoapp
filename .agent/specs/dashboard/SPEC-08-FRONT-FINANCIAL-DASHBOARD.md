# Dashboard 08 — Frontend: visão financeira (cards, CMV Real × Teórico do período e perdas por causa)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03; tablet e celular sem frame, ver P9) |
| Camada       | Frontend |
| Dependências | Dashboard 02 (`GET /dashboard/financial`) e Dashboard 07 (base da feature); Transactions 21 (destinos de Movimentações e Perdas declaradas no período) |
| Bloqueia     | Dashboard 14 (cores dos gráficos) |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 3, 4, 6, 7, 9, 35, 36, 39 a 43, 49, 51, 59, 60 e 62; Figma GH1 `1764:1521`, GH2 `1764:2137` (valem para a visão financeira), P2 `1702:1293`, E1 `1712:1317`, E2 `1712:1877`, E3 `1712:2367`, E4 `1712:2912`, P1-A `1685:1286`, P4 `1720:1390` (`figma/LINKS.md`) |

> **Revisão 1 (2026-12-04) — decisões 59, 60 e 62 do acordo (telas GH1 e GH2 aprovadas):** o gráfico por dia e o card "Diferença entre CMVs" deram lugar a um card "CMV REAL × TEÓRICO" do período; "Perdas declaradas por causa" passa a descrever o que o frame mostra (barra única dividida); entram as cores dos gráficos. A evolução por contagem é a Dashboard 14.

> Os frames são lidos pelo Figma MCP na implementação (skill `design`); os textos abaixo são os do frame ou do mapa dos campos, e o que **não tem frame** está marcado "proposta".

---

## 1. Objetivo

Montar a seção "Visão financeira" do Painel com os dados de `/dashboard/financial`: os **quatro cards do topo** (CMV do período, Estoque no fim, Compras recebidas, Perdas declaradas) com a variação contra o período anterior; o card **"CMV REAL × TEÓRICO"** do período (Teórico, Real e Diferença); e **"Perdas declaradas por causa"**. Declara também as cores dos gráficos (decisão 62), que as Dashboard 09, 11 e 14 usam. A seção troca o bloco reservado da Dashboard 07 e usa o `DashboardSection` dela.

## 2. Escopo

**Dentro do escopo**
- Os componentes da §7 e a leitura de `financial` (`useFinancial`, `financial.schema.ts`).
- Estados: pronto, sem dados (padrão A), incompleto, parcial, nunca lançou venda, sem posição, carregando e erro.
- Os atalhos de cada card (§7.5).
- Os tokens de cor dos gráficos (§7.7).

**Fora do escopo**
- Calcular qualquer R$, percentual, variação ou cor de variação: tudo vem pronto de `financial` (Dashboard 02); o frontend só formata.
- As telas de destino (Transactions 21; relatório da contagem existe).
- A evolução por contagem (Dashboard 14).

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
| `features/dashboard/components/CmvPeriodCard.vue` | criar | §7.2 |
| `shared/assets/style.css` | alterar | Tokens de cor dos gráficos (§7.7) |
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
- Não há biblioteca de gráfico (`package.json`); as barras desta seção são `div` com largura proporcional.

## 4. Contrato consumido

`GET /dashboard/financial` (Dashboard 02 §5): `FinancialOut`. Erros: os do Dashboard 07 §7.5. Valores em R$ chegam como texto e **não** viram `number`; `change_percent` e os percentuais chegam como texto de uma casa e são exibidos como vêm (com vírgula, `pt-BR`).

## 5. Textos (do frame ou do mapa)

| Onde | Texto |
|------|-------|
| Cards | "CMV do período", "Estoque no fim", "Compras recebidas", "Perdas declaradas" |
| Linha de variação | "▲ 4,7% vs. 16 a 22/11" (seta pelo sentido do valor, cor pelo tom); base anterior zero: "▲ R$ 120,00 vs. 16 a 22/11" |
| Sem variação | "Sem comparação"; CMV estimado: "Sem comparação: estimado"; perdas com declaração sem valor: "Sem comparação · {n} sem valor" |
| CMV sem vendas | só o valor; com `percent`: "33,5% das vendas" |
| CMV com vendas parciais | "vendas parciais" no lugar do percentual (frame E1): `uses_sales`, `percent` nulo e `theoretical.partial` com `theoretical.value` |
| CMV sem CMV | "Ainda não há CMV" / "Espera a próxima contagem completa" (padrão A, no card do topo o ícone ocupa o lugar do ícone da métrica) |
| CMV incompleto | "{n} dias sem CMV" (proposta) |
| Estoque sem posição | "Sem posição no corte" / "O período não termina em contagem." (frames E3, E4 e GH2; padrão A) |
| Estoque sem custo | "{n} insumos sem custo" (proposta; decisão 10) |
| Período | título "CMV REAL × TEÓRICO"; subtítulo "Real: o que saiu do estoque. Teórico: o que as vendas pediam."; colunas "TEÓRICO", "REAL" e "DIFERENÇA" |
| Teórico | "{x}% das vendas"; parcial: rótulo "TEÓRICO · PARCIAL" e "Só {c} de {n} dias com vendas lançadas"; sem nenhum lançamento no período: "Sem vendas" e "Nenhum dia com vendas lançadas" (proposta) |
| Real | "{x}% das vendas"; sem percentual e exato: "Período completo"; rótulos "REAL · RATEADO" e "REAL · ESTIMADO"; estimado: "Pela média do último intervalo contado" no lugar do percentual |
| Diferença | "+R$ 1.800,00" e "Real − Teórico · +4,5 p.p."; sem diferença: "Sem diferença" e o motivo; link "Consultar vendas ›" |
| Rodapé do período | com diferença: "Diferença não comprova desperdício automaticamente."; estimado: "Estimativa para ver a tendência. Muda quando a próxima contagem for validada." |
| Sem vendas | título "CMV REAL", subtítulo "O que saiu do estoque entre uma contagem e outra.", só a coluna "REAL" e "Ver relatório ↗" |
| Referência da seção | "Período: 23/11 a 29/11/2026"; com dias inexatos: "· 3 dias estimados, R$ 5.750,00" ou "· 4 dias rateados, R$ 8.780,00" |
| Primeira contagem | "O CMV aparece depois da próxima contagem completa"; "A contagem de {dd/mm/aaaa} é o ponto de partida. Quando a próxima for validada, o painel mostra o custo do período entre as duas."; "Ver contagens ›" |
| Cards na primeira contagem (`awaiting_day`) | CMV: "Aguardando" / "Aparece depois da próxima."; Estoque: o valor e "Posição em {dd/mm}" (`awaiting_day`), sem "Sem comparação"; Compras e Perdas (`no_interval`): "Sem intervalo" / "Falta a próxima contagem." |
| Perdas por causa | título "Perdas declaradas por causa"; total e selo "No período"; "{n} declarações sem valor ficam fora da soma"; "Ver perdas declaradas ›"; "Cores identificam causas, não gravidade." |

Motivos de "Sem diferença": `sales_gap` "Faltam vendas de {dd/mm} e {dd/mm}." (até 3 datas de `coverage.missing_days`; com mais, "Faltam vendas em {n} dias.", proposta) ou, sem dia faltante, "Há vendas que cruzam o período." (proposta); `no_cmv` "Falta a próxima contagem completa." (proposta); `incomplete_cmv` "O CMV do período está incompleto." (proposta); `no_revenue` "As vendas lançadas não têm valor." (proposta). O link "Consultar vendas ›" aparece em `sales_gap` e `no_revenue`.

## 6. Regras de exibição

1. **Cor** (decisão 41): o tom vem do backend; `favorable` usa o verde de sucesso, `unfavorable` o vermelho de erro e `neutral` o texto suave. A seta nunca depende da cor (também lida pelo leitor de tela: "subiu 4,7% em relação a 16 a 22/11, favorável").
2. **Sem variação** (`variation == null`) num card com valor: a linha diz "Sem comparação", neutra e sem seta, com o motivo da §5 quando há (`seal == estimated` no CMV; `without_value_count > 0` nas perdas). Card sem dados ou incompleto não leva essa linha (acordo, decisão 68).
3. **Selo** do CMV: só `prorated` e `estimated` (decisão 40), como `BaseBadge` no card do CMV; o texto vem de `sealLabel` (Dashboard 07).
4. **Perdas e CMV com valor ausente ficam neutros** (P1/E1: dado ausente fica neutro, decisão 50).
5. **Bloco com contagem zero fica neutro**, sem vermelho nem âmbar (decisão 50, leve).
6. **Quem nunca lançou venda** (`uses_sales == false`): o card vira "CMV REAL", só com o Real; Teórico e Diferença **não** são renderizados e o CMV não tem "% das vendas" (decisões 42 e 59).
7. **Sem frame (P9):** os estados sem CMV, incompleto e sem nenhum lançamento do card do período, e o de quem nunca lançou venda dentro do card novo; os textos deles são propostas.

## 7. Componentes

### 7.1. `MetricCard`, `VariationLine`, `FinancialCards`

`MetricCard`: título, valor (`formatMoney`), ícone de métrica (`BaseIconTile`), `VariationLine`, e `slot` de nota. É um `<a>`/botão com `aria-label` quando tem destino. Estados: carregando (`BaseSkeleton`), sem dados (padrão A: `BaseEmptyState` pequeno com `BaseIconTile` de marca, título escuro e motivo abaixo, no lugar do ícone da métrica), pronto. `VariationLine` recebe `Variation | null` e o rótulo do período de comparação (do contexto da Dashboard 07).

`FinancialCards`: grade de 4 (§7.4 da Dashboard 07 para tablet e celular). Ícones lucide: `Gauge` (CMV), `Boxes` (Estoque), `ShoppingCart` (Compras), `TriangleAlert` (Perdas) (propostas).

### 7.2. `CmvPeriodCard`

Recebe `cmv`, `theoretical`, `difference` e `uses_sales`. Três colunas (Teórico, Real, Diferença), cada uma com rótulo, valor (`formatMoney`) e a linha de apoio da §5; um traço na cor da série acima de Teórico e de Real, e o valor deles na mesma cor; a Diferença fica na cor do texto (Dashboard 02 D4). Com diferença disponível, duas barras horizontais (Teórico e Real), a maior com a largura toda e a outra proporcional; sem diferença, sem barras. Estados do Real: `waiting`, "Sem CMV" e "Espera a próxima contagem completa" (proposta); `incomplete`, o valor conhecido e "{n} dias sem CMV" (proposta). Sinal explícito na diferença ("+" ou "−"); percentuais com uma casa. O card não tem atalho para quem usa vendas (o frame não traz; o relatório abre pelo card do topo).

### 7.3. `LossesByCause`

Total em destaque com o selo "No período"; abaixo, uma **barra única dividida** entre as causas, na ordem da resposta (maior valor primeiro), e a lista de causas com a cor e o valor. `without_value_count > 0` mostra o aviso da §5. "Estragou" usa o vermelho dos gráficos; as outras causas usam as cores do frame GH1 (tokens da §7.7), lidas na implementação (skill `design`). Cada causa é um link (§7.5). Vazio: "Nenhuma perda declarada no período" (padrão A).

### 7.5. Atalhos

Em `constants.ts`: `DESTINATIONS` com os **nomes de rota** como texto (a feature não importa de outra feature; um teste confere que cada nome existe no router):

| Card | Destino | Query |
|------|---------|-------|
| CMV do período e "Ver relatório" (sem vendas) | `contagem-relatorio` (`executionId = report.execution_id`) | — (sem `report`, o card não é clicável) |
| Estoque no fim | `estoque` | — |
| Compras recebidas | `movimentacoes` | `tipo=entrada&periodo=painel&de={period.start_at}&ate={period.end_at}` (Transactions 21) |
| Perdas declaradas e "Ver perdas declaradas" | `movimentacoes` | `aba=perdas&perda-periodo=painel&perda-de={period.start_at}&perda-ate={period.end_at}`; clicar numa causa soma `causa={cause}` |
| "Consultar vendas ›" | `vendas` | — (Sales já mostra a cobertura) |

### 7.6. `FinancialSection`

`DashboardSection` com os cards na linha de cima e, abaixo, o título "Visão financeira" com a referência da §5 e a linha `CmvPeriodCard` (cerca de dois terços) ao lado de `LossesByCause`. E2 (`awaiting_day`): só "Estoque no fim" tem valor, a seção não leva a referência de período e, no lugar da linha, o aviso da §5 com "Ver contagens ›". E1, E3 e E4 valem para os cards do topo e para os textos de cada estado; o desenho da linha é o de GH1 e GH2.

### 7.7. Cores dos gráficos (decisão 62)

Em `shared/assets/style.css`, com o mapeamento em `@theme inline`:

```css
--rs-chart-real: var(--rs-primary-hover); /* #b91c1c: the only red of the charts */
--rs-chart-theoretical: #4b806c;
--rs-chart-mustard: #b78642;
--rs-chart-blue: #6e91be;
--rs-chart-grey: #929da8;
```

Real, Real estimado, "Estragou", "Proteínas" (Dashboard 09) e "Rendimento baixo" (Dashboard 11) usam `--rs-chart-real`. `--rs-primary`, links, botões e alertas não mudam.

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `MetricCard` próprio, sem estender `BaseStatCard` | O stat card não tem variação, seta nem clique; estendê-lo mudaria um componente de 8 telas por uma só |
| D2 | Tom, seta e percentual vêm prontos do backend | Uma só regra de cor (Dashboard 02 §6.2); o frontend não compara percentuais |
| ~~D3 a D5~~ | ~~Regras do gráfico por dia~~ | Saíram com ele (decisões 59 e 61) |
| D6 | Textos marcados "proposta" | O Figma não os traz; entram na checagem de design antes de fechar |
| D7 | O card do período não abre o relatório para quem usa vendas | O frame aprovado não traz o atalho; o card do topo já abre (decisão 35) e a evolução abre por intervalo |
| D8 | Cores dos gráficos como tokens em `shared` | Quatro specs usam as mesmas; um valor solto em cada componente deixaria o vermelho divergir |

## 9. Critérios de aceite

- [ ] Os quatro cards mostram valor e variação (seta, % e período) e as cores seguem o tom devolvido.
- [ ] CMV e perdas seguem a regra de ausência ("Sem comparação" com o motivo, neutros); "Estoque no fim" mostra "Sem posição no corte"; o aviso de insumos sem custo aparece quando há.
- [ ] O card do período mostra Teórico, Real e Diferença, com o Teórico parcial e o Real rateado ou estimado marcados.
- [ ] A diferença mostra o valor e os p.p., ou "Sem diferença" com o motivo certo, sem barras.
- [ ] Quem nunca lançou venda não vê o Teórico, a diferença nem "% das vendas".
- [ ] O vermelho dos gráficos é um só (`--rs-chart-real`) e links e botões não mudam.
- [ ] Cada atalho abre o destino certo, com as datas do período (`start_at`, `end_at`).
- [ ] A seção carrega, falha e se refaz sozinha, sem afetar as outras.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com o frame no navegador (skill `verify`) nos estados GH1, GH2, P2, E1 a E4.

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `financial.schema.test.ts` | Aceita o `FinancialOut` completo e o de quem nunca lançou venda; recusa `tone` desconhecido |
| 2 | `utils.test.ts` | `formatVariation`: sobe com %, desce com %, base zero com R$, `flat` |
| 3 | `VariationLine.test.ts` | Seta e % pelo sentido, cor pelo tom (favorável, desfavorável, neutro); texto para leitor de tela |
| 4 | `VariationLine.test.ts` | `null`: "Sem comparação", sem seta; com motivo, ": estimado" e " · 2 sem valor" |
| 5 | `MetricCard.test.ts` | Valor, carregando, sem dados no padrão A, clicável com `aria-label` |
| 6 | `FinancialCards.test.ts` | Os quatro cards com os valores; "CMV do período" com "33,5% das vendas" só com `percent` |
| 7 | `FinancialCards.test.ts` | CMV `waiting`: "Ainda não há CMV"; `incomplete`: "n dias sem CMV", sem variação |
| 8 | `FinancialCards.test.ts` | Selo só em rateado e estimado |
| 9 | `FinancialCards.test.ts` | Estoque `no_position`: "Sem posição no corte" e o motivo, sem a linha de variação; `items_without_cost` mostra o aviso |
| 10 | `FinancialCards.test.ts` | "Sem comparação · n sem valor" nas perdas; "Sem comparação: estimado" no CMV; "vendas parciais" no CMV; card sem dados sem a linha |
| 11 | `CmvPeriodCard.test.ts` | Três colunas com valores e percentuais; "+R$ 1.800,00", "+4,5 p.p.", duas barras proporcionais e a nota |
| 12 | `CmvPeriodCard.test.ts` | Teórico parcial com "Só 1 de 3 dias com vendas lançadas"; sem lançamento, "Sem vendas" |
| 13 | `CmvPeriodCard.test.ts` | Real: "Período completo", "REAL · RATEADO", "REAL · ESTIMADO" com a frase e o rodapé de estimativa; `waiting` e `incomplete` |
| 14 | `CmvPeriodCard.test.ts` | Sem vendas (`uses_sales` falso): título "CMV REAL", só o Real, "Ver relatório" (sem `report`, sem link) |
| 15 | `CmvPeriodCard.test.ts` | Cada motivo de "Sem diferença" com o texto da §5; "Consultar vendas" só em `sales_gap` e `no_revenue`; sem barras |
| 16 | `LossesByCause.test.ts` | Ordem da resposta, barra dividida na proporção dos valores, aviso das sem valor, link por causa, vazio no padrão A |
| 17 | `FinancialSection.test.ts` | Carregando, erro com "Tentar novamente", conteúdo; falha só desta seção |
| 18 | `FinancialSection.test.ts` | E2 (`awaiting_day`): CMV "Aguardando", estoque com "Posição em {dd/mm}", compras e perdas "Sem intervalo", sem referência da seção, aviso com "Ver contagens" |
| 19 | `FinancialSection.test.ts` | Referência da seção sem e com dias rateados ou estimados; quem nunca lançou venda sem "% das vendas" |
| 20 | `constants.test.ts` | `DESTINATIONS`: cada nome de rota existe no router; os links levam `start_at` e `end_at` do período |
| 21 | `FinancialSection.stories.ts` | GH1, GH2, P2, E1, E2, E3 |
