# Dashboard 14 — Como evoluiu: resultado por ciclo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | [Dashboard 09](./SPEC-09-FRONT-PAGE-NUMBERS-STOCK-DASHBOARD.md); [12](./SPEC-12-FRONT-DISHES-CHART-DASHBOARD.md) (`charts/scale.ts`) |
| Bloqueia     | — |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §3.2 e §4.6; Figma 1, 3, 4, 5, [6](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2234-4603), 6-1, 13, 13-1 e [14](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-8538) (contagem incompleta) |

> **Revisão 1 (2026-12-31, implementação):** arquivos de apoio além dos da §3: `components/ResultsPlot.vue` (o que linhas e barras têm em comum) e `charts/scale.ts` (os passos redondos, agora também para este eixo). **Do Figma, além desta spec:** no "Último ciclo", os nomes no alto são "Ciclo anterior" e "Último ciclo", e com um ou dois ciclos uma linha liga os dois valores de cada um (frame 2); sem período anterior, os meses têm fundo cinza alternado (frame 3); a barra tem até 72 px, e não 64, e o eixo começa em "0 mil" (frame 5); "Estoque" no lugar de "Estoque contado" quando o cartão é estreito (frame 12). **Completado:** por mês, o apoio diz "de cada mês". O eixo em % aumenta o passo quando o rótulo do menor ponto não caberia acima das datas. Com muitos ciclos, os rótulos aparecem de dois em dois ou de três em três, sempre com o do último; a tabela tem todos. Quando falta só o valor das vendas, "Acima do previsto" mostra o percentual que existe, e não o motivo. Mês com todos os ciclos fora dos dados: "sem ciclo". A linha compacta da tabela vale abaixo de 768 px, como em Grupos e insumos.

> **Revisão 2 (2026-12-31, Dashboard 15):** a linha que liga os dois valores vale também para o ponto sem vizinho desenhado (entre dois ciclos sem CMV %), que antes não mostrava a diferença. Com colunas estreitas, o rótulo se afasta do ponto só o que a linha sobe ou desce embaixo dele; nos frames 1 a 3 e 13 nada muda. O story de 12 ciclos tem doze ciclos diferentes, de junho a novembro.

> **Revisão 3 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 14: muda a D3. A tabela por mês mostra até 12 meses; acima disso, a nota "A tabela mostra os 12 meses mais novos. O total soma todos.". Item 16: o subtítulo é "Em % do faturamento de cada ciclo" ("de cada mês").

> **Revisão 4 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 19: "Ver CMV por período" com área de toque maior, sem mudar o visual (`components/tap-area.ts`, item 19).

---

## 1. Objetivo

Mostrar se o CMV % está subindo ou caindo de um ciclo para o outro e quanto ele passou do previsto pelas fichas. É o único lugar do Painel com CMV % e com comparação entre períodos.

## 2. Escopo

**Dentro do escopo:** o gráfico (linhas em % ou barras em R$) e a tabela dos ciclos.
**Fora do escopo:** o detalhe do ciclo, que é da Contagem.

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/ResultsBlock.vue` | criar | Cartão, legenda, nota e rodapé |
| `components/ResultsLines.vue`, `components/ResultsBars.vue` | criar | §4 e §5 |
| `components/ResultsTable.vue` | criar | §6 |
| `charts/results-plot.ts`, `utils/results.ts` | criar | Geometria; motivos e linhas da tabela |
| `views/DashboardView.vue` | alterar | A seção |
| `*.test.ts`, stories, `README.md` | criar / alterar | — |

Seção "Como evoluiu — O resultado de cada ciclo, de uma contagem completa à outra". Título "Resultado por ciclo" ("Resultado por mês" quando `chart_by` é `month`: **a aprovar**; o frame 4 mantém "por ciclo", mas mostra meses).

## 4. Linhas (`chart_unit = "percent"`)

Subtítulo "Em % das vendas de cada ciclo". Legenda: "CMV %", "Previsto pelas fichas" (no celular, "Previsto") e "Acima do previsto".

SVG de 918×280; área de x = 40 a 918; uma coluna igual por ponto, com o ponto no centro.

| Parte | Regra |
|-------|-------|
| Eixo | Múltiplos de 2: o menor valor − 1 para baixo e o maior + 1 para cima. Frame 1: 28,1 e 32,2 → de 26% a 34%; frame 4: 26,8 e 32,3 → de 24% a 34%. Mais de 6 divisões: passo de 5, 10 ou 20. Nunca abaixo de 0%. Topo em y = 34 e base em y = 234 |
| Período anterior (`previous`) | Fundo cinza na coluna, nomes apagados e linha tracejada. O trecho que sai de um ponto anterior também é tracejado |
| Área "Acima do previsto" | Vermelho a 18%, só onde o CMV % está acima do previsto. As linhas se cruzam: a área para no cruzamento |
| Rótulos | O valor maior fica acima do ponto; o menor, abaixo. CMV % em vermelho, previsto em verde escuro |
| Base | "26/10 a 09/11" e "CT-0018"; no celular, só "09/11". Por mês: "Nov" e "2 ciclos" |
| No alto | O nome do mês na primeira coluna de cada mês |
| Ciclo sem CMV % | A linha é interrompida, e a coluna mostra uma caixa tracejada: "Sem CMV %" e o motivo (§4.1). No celular, só "Sem CMV %" |

Previsto sem CMV % (venda sem valor em R$) não desenha ponto: não há faturamento para o percentual.

### 4.1. Motivos

| Situação | Na caixa | Na tabela |
|----------|----------|-----------|
| Contagem final incompleta | "3 insumos não contados em 09/11" | "Incompleta" |
| Ciclo que começa nela | "Começa na contagem incompleta" | "Fora dos dados" |
| `missing_days` | "Faltam vendas de 4 dias" | "Faltam vendas" |
| `crossing_posting` | "Um lançamento cruza o fim do período" (ou "o começo") | "Lançamento cruza" |
| `sales_day_unconfirmed` * | "Dia de vendas não confirmado" | "Dia não confirmado" |
| `empty_window` * | "Sem dia de vendas entre as contagens" | "Sem dia de venda" |
| `unconfirmed_overlap` * | "Dois lançamentos com dias em comum" | "Período repetido" |
| `missing_value` * | "Um lançamento está sem valor" | "Lançamento sem valor" |
| `incomplete_value` * | "Faturamento a confirmar" | "Faturamento a confirmar" |
| `no_revenue` * | "Nenhuma venda no ciclo" | "Sem faturamento" |
| desconhecido * | "Vendas incompletas" | "Sem comparação" |

\* Sem frame. A coluna da tabela repete os termos que o CMV por período da Contagem já usa.

## 5. Barras (`chart_unit = "money"`)

Subtítulo "CMV de cada ciclo, em R$. Os ciclos têm durações diferentes.", sem legenda. Mesma área e mesmas colunas; barra de até 64 px, valor em cima ("R$ 27.200"), período anterior em contorno. Eixo de 0 com até 4 divisões ("10 mil", "20 mil"; abaixo de mil, "R$ 500"). CMV negativo: a barra desce, e o eixo desce com ela. Base: datas e "24 dias".

Ciclo excluído: a caixa diz "Sem CMV", com o motivo da contagem.

## 6. Tabela

Colunas: CONTAGEM FINAL, CICLO, ESTOQUE CONTADO, CMV, CMV %, ACIMA DO PREVISTO. Sem vendas: CONTAGEM FINAL, CICLO, DIAS, ESTOQUE CONTADO, CMV. Só ciclos do período, do mais novo ao mais antigo; os anteriores ficam no gráfico.

- Linha: "CT-0021 · 03/12", "09/11 a 03/12", "R$ 20.500", "R$ 27.200", "32,2%", "10,7% do CMV" e a seta. A linha inteira leva ao ciclo (`contagem-ciclo`, com o id da contagem final); no teclado, o link é o código.
- `above_forecast_percent` negativo: "3,1% abaixo" (**a aprovar**), sem cor de alerta. O cabeçalho continua o mesmo.
- Mais de um mês: cada mês abre com uma linha de subtotal ("Novembro", "2 ciclos"), em cinza e negrito, e a última é "Total" ("Total do ano" no ano).
- `chart_by = "month"`: MÊS e CICLOS no lugar das duas primeiras colunas; os 5 meses mais novos e o total.
- Um ciclo só: sem total.
- Celular: "CT-0021 · 03/12" e "09/11 a 03/12" à esquerda; "R$ 27.200" e "CMV 32,2%" (sem vendas, "24 dias") à direita, com a seta.

O gráfico é `aria-hidden` no detalhe e tem um resumo escrito: "CMV % de 30,5% em 12/10 a 32,2% em 03/12". A tabela traz os números.

## 7. Notas e rodapé

Embaixo da tabela, em 12 px, quando valem (**a aprovar**):

- `cycles_with_revenue` menor que `cycles`: "CMV % com as vendas de 1 de 2 ciclos."
- `ignored_products` ou `missing_cost_products` acima de zero: "O gasto acima do previsto pode estar maior que o real: há produtos ignorados ou pratos sem custo completo nas vendas."

Rodapé: "Ver CMV por período ›" (`contagem-cmv`).

## 8. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | O previsto só aparece junto do CMV %. Sem faturamento, os dois ficam vazios |
| D2 | O cruzamento das linhas é calculado, para a área nunca pintar trecho abaixo do previsto |
| D3 | Meses na tabela só até 5, como nos limites do Figma; o total soma todos |

## 9. Critérios de aceite

- [x] Os gráficos das telas 1, 3, 4, 5, 6 e 14 com os mesmos eixos, rótulos e trechos.
- [x] O CMV abaixo do previsto não pinta a área e troca a posição dos rótulos.
- [x] Cada linha abre o ciclo certo na Contagem.
- [x] 12 ciclos no computador sem rótulos encavalados; 4 no celular como no frame 13.

## 10. Casos de teste

**`charts/results-plot.test.ts`**
1. Eixos dos frames 1 e 4; valores de 3% a 48%: passo de 10; mínimo de 0,5%: base em 0%.
2. Frame 1: centro da primeira coluna em x = 149,8; 34% em y = 34; 26% em y = 234.
3. Trechos: tracejado a partir de um ponto anterior; interrompido no ciclo sem CMV %.
4. Área com cruzamento: para no ponto certo; sempre abaixo: sem área.
5. Barras: 27.200 → eixo até 30 mil, de 10 em 10; negativo desce o eixo.

**`utils/results.test.ts`**
6. Uma linha por motivo da §4.1, na caixa e na tabela; excluído vence o motivo de vendas.
7. Linhas com subtotal por mês, "Total" e "Total do ano"; um ciclo: sem total.
8. "10,7% do CMV", "3,1% abaixo" e "—".

**`ResultsBlock.test.ts`**
9. Percentual e dinheiro: subtítulo, legenda e colunas de cada um.
10. Por mês: título, colunas e 5 linhas mais o total.
11. As duas notas da §7, cada uma só quando vale.

**`ResultsTable.test.ts`**
12. Ordem da mais nova à mais antiga; anteriores fora; o link da linha.
13. `usePhone`: a linha compacta.
