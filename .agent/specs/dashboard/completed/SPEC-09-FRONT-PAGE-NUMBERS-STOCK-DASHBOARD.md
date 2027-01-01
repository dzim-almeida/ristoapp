# Dashboard 09 — A página: números, avisos, estados e Estoque contado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | [UI-22](../../components/completed/SPEC-22-DASHBOARD-BASE-UI.md), [NAV-03](../../nav/completed/SPEC-03-HOME-BY-ROLE-NAV.md), Dashboard [07](./SPEC-07-FRONT-FOUNDATION-DASHBOARD.md) e [08](./SPEC-08-FRONT-PERIOD-FIELD-DASHBOARD.md) |
| Bloqueia     | Dashboard 10 a 14 (cada uma põe os blocos dela na página) |
| Referência   | Figma [1](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2196-2530), [4](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2234-5844), [6](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2234-4603), 7 a 9, [12](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-10296), [13](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-11211) e [14](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-8538) |

> **Revisão 1 (2026-12-31, implementação):** lançamento que atravessa uma contagem entre dois ciclos do período não termina nem começa fora dele: o aviso diz só "Ele vai de 07/11 a 12/11." e o que não aparece. Período vazio de últimos 3 meses: "Nenhum ciclo completo nos últimos 3 meses.". Vários lançamentos que atravessam: "2 lançamentos de vendas cobrem dias de dois períodos" e os códigos. No mapa, o valor que não cabe inteiro não aparece (fica o nome), além dos tamanhos mínimos da §8.1. O caso 08 com `/purchases` fica na Dashboard 13, a primeira spec que usa essa rota; aqui o erro por bloco é testado com `/cmv`. A cor e o nome do grupo ficaram em `utils/group.ts`. Diferenças entre esta spec e o Figma, seguindo a spec: em 768 px o frame 12 empilha mapa e lista (aqui, lado a lado); o mapa do celular tem 230 px no frame 13 (aqui, 208); as seções têm 22 px entre si no frame 1 (aqui, 28).

> **Revisão 2 (2026-12-31, fechamento do lote na Dashboard 15, decisão da coordenação: seguir o Figma):** **(1)** espaço entre seções de 22 px no computador e no celular e 28 px no tablet; **(2)** título da página de 24/32 no celular; **(3)** §8: o mapa fica embaixo do total, na largura toda (230 px de altura no celular, 260 no tablet, 16 px até a lista), e só vai para o lado da lista quando o cartão tem 896 px ou mais. A medida é a do cartão, e não a da janela: com 1024 px de tela e o menu aberto sobram 704 px, onde os nomes dos grupos não caberiam ao lado; **(4)** §8.1: o texto grande do bloco começa em 170×100, e não 180×96 ("Secos" e "Hortifrúti" do frame 12); **(5)** com esses mesmos 704 px, os quatro números ficam dois a dois, porque o ícone cortava os rótulos ("CMV DO PER…"); com três números, seguem numa linha.

> **Revisão 3 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 1: o aviso diz os dias, "Faltam vendas de 4 dias: 10/11 a 13/11" (até 3 trechos e "e mais N períodos"), e o botão abre Lançar vendas já com eles (`de` e `ate`): "Lançar estes dias", "Lançar este dia" ou, com vários trechos, "Lançar 10/11 a 13/11", o primeiro. Item 5: abaixo de 768 px, os quatro números ficam dois a dois; com valor de sete dígitos ou mais, até 1024 px.

> **Revisão 4 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 6: o cartão do CMV diz "32,0% do faturamento" embaixo do valor, só com todas as vendas do período lançadas e confiáveis (`sales.status = "complete"` e todos os ciclos com faturamento) e CMV não negativo. Sem isso, o cartão fica como antes. Muda a decisão 12 (agora, a 27). Item 21: o título tem 24/32 em qualquer largura, como nas outras telas.

> **Revisão 5 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** itens 7, 10 e 19. "Voltar para o Painel" abre a página no bloco da lista de onde a pessoa veio (`useReturnToBlock`), e não no topo. No mapa do estoque, um nome sozinho só aparece inteiro: se não cabe, o bloco fica sem texto, e a lista ao lado traz nome e valor. "Ver contagem" com área de toque maior, sem mudar o visual (`components/tap-area.ts`, item 19).

---

## 1. Objetivo

Abrir o Painel de verdade no lugar da tela provisória: quanto foi o CMV, quanto há parado no estoque e em que grupo, e um aviso claro quando falta algum dado.

## 2. Escopo

**Dentro do escopo:** a página e a ordem das seções, os quatro números, os avisos, os estados (carregando, erro, vazio) e o bloco Estoque contado.
**Fora do escopo:** os outros blocos (10 a 14). Até a spec de cada um, a seção não aparece.

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `views/DashboardView.vue` | alterar | A página, no lugar do `ModuleUnderConstruction` |
| `components/DashboardHeader.vue` | criar | Título, subtítulo e campo do período |
| `components/{SectionTitle,BlockCard,BlockError}.vue` | criar | §4 e §7 |
| `components/SummaryNumbers.vue` | criar | §5 |
| `components/PeriodAlerts.vue` | criar | §6 |
| `components/StockBlock.vue`, `components/StockMap.vue` | criar | §8 |
| `charts/treemap.ts` | criar | §8.1 |
| `utils/alerts.ts` | criar | Que aviso mostrar e com que texto |
| `*.test.ts`, stories, `README.md` | criar / alterar | — |

`ModuleUnderConstruction.vue` fica sem uso no app, só na story. Não se apaga aqui.

## 4. Página

Título "Painel" (28/36, Plus Jakarta) e "Como o restaurante foi no período e onde perdeu dinheiro."; o campo do período à direita e, abaixo de 768 px, embaixo do título. 28 px entre seções. `SectionTitle`: `h2` de 20/26 e apoio de 13/18, a 14 px do cartão. `BlockCard`: fundo branco, borda, raio 16 px, sombra leve; título `h3` de 16/22.

| Situação (`selected.stage`) | Seções, na ordem |
|-----------------------------|------------------|
| `closed` | Números · Estoque contado · Onde foi gasto · O que pesou · Por que encareceu · Como evoluiu |
| `open`, `first_count` | Aviso · Números · Estoque contado · Perdas · Pratos · Por que encareceu |
| `no_count` | Números · Estoque contado (vazio) · Perdas · Pratos · Por que encareceu |
| `empty` | Aviso de ciclos fora, se houver · estado vazio da §6 |

Os textos das seções são os do Figma ([especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4): "Estoque contado — Onde está o dinheiro parado, por grupo de insumos"; os outros ficam na spec de cada bloco.

## 5. Números

`BaseStatCard size="lg"`, um por campo de `summary` que não é nulo: "CMV do período" (`ChartLine`, `brand`), "Estoque contado" (`Package`, `neutral`), "Compras recebidas" (`ShoppingCart`, `info`), "Perdas registradas" (`TriangleAlert`, `amber`). Valor com `wholeMoney`. Colunas iguais, vão de 16 px; em 768 px, na mesma linha; abaixo de 640 px, dois por linha com 12 px.

## 6. Avisos

`BaseAlert`, entre o cabeçalho e os números. No máximo um de cada linha da tabela, nesta ordem.

| Quando | Tom | Título | Texto | Botão |
|--------|-----|--------|-------|-------|
| `open` | neutro | "Dados desde 03/12" | "Este ciclo ainda não fechou. Compras, vendas e perdas são parciais, e o CMV aparece depois da próxima contagem completa." | — |
| `first_count` | neutro | "Esta é a sua primeira contagem completa" | "O CMV começa a ser calculado na próxima." | — |
| `excluded[]` | atenção | "Dois ciclos ficaram fora dos dados" ("Um ciclo ficou"; de três em diante, em algarismo) | "De 26/10 a 03/12: 3 insumos não foram contados em 09/11." Uma linha por trecho | "Ver contagem": a incompleta mais nova |
| `sales.status = "incomplete"` | atenção | tabela abaixo, pelo primeiro de `reasons` | | |

| Motivo | Título | Texto | Botão |
|--------|--------|-------|-------|
| `missing_days` | "Faltam vendas de 4 dias" | "O CMV % e o gasto acima do previsto aparecem quando todas forem lançadas." | "Lançar vendas" |
| `crossing_posting` | "Um lançamento de vendas cobre dias de dois períodos" | "Ele vai de 01/12 a 06/12, e o período termina em 03/12. Por isso, o CMV % e o gasto acima do previsto não aparecem." Se atravessa o começo: "e o período começa em 26/10" | "Ver lançamento" |
| `sales_day_unconfirmed` * | "Falta confirmar o último dia de vendas" | "Confirme em CT-0021. Depois disso, o CMV % e o gasto acima do previsto aparecem." | "Confirmar o dia" (resultado da contagem, com `state: { action: 'sales-day' }`) |
| `empty_window` * | "Não há dia de vendas entre duas contagens" | "Confira o último dia de vendas de cada uma. Sem isso, o CMV % e o gasto acima do previsto não aparecem." | "Ver CMV por período" |
| `unconfirmed_overlap` * | "Dois lançamentos de vendas têm dias em comum" | "VD-2026-004 e VD-2026-007. Confirme que são vendas diferentes ou cancele um deles." | "Ver lançamento" (o segundo) |
| `missing_value` * | "Um lançamento está sem valor de venda" | "VD-2026-004 não tem valor em R$. Por isso, o CMV % não aparece. O gasto acima do previsto continua." | "Ver lançamento" |
| `incomplete_value` * | "Um lançamento tem faturamento a confirmar" | "VD-2026-004 tem produtos sem valor de venda. Confirme o faturamento no lançamento para ver o CMV %." | "Ver lançamento" |
| `no_revenue` * | "Não houve vendas no período" | "Todos os dias estão marcados como sem vendas. Por isso, o CMV % não aparece." | — |
| desconhecido * | "As vendas do período estão incompletas" | "O CMV % e o gasto acima do previsto não aparecem." | "Ver CMV por período" |

\* Sem frame: **textos a aprovar**. Mais de um lançamento no mesmo motivo: "3 lançamentos estão sem valor de venda" e os códigos, até 3 e "e mais N".

`never_posted` e `off` não geram aviso: nunca ter lançado vendas é uma escolha, e a tela já funciona sem elas.

**Período sem ciclo (`empty`):** `BaseEmptyState` com "Nenhum ciclo completo em outubro." ("em 2025", "entre as duas contagens") e o botão "Ver último ciclo" quando `last_cycle` existe. **Botão a aprovar.**

## 7. Carregando e erro

- Cada rota tem o próprio estado. Enquanto carrega, esqueletos do frame 14 no lugar dos blocos dela.
- `/periods` falhou: a página mostra "Não foi possível carregar o Painel", "Verifique sua conexão e tente novamente." e "Tentar novamente", que refaz tudo.
- Outra rota falhou: `BlockError` no lugar do cartão dela, com "Não foi possível carregar este bloco" (**a aprovar**), o mesmo apoio e o mesmo botão, que refaz só ela. O resto da página continua. `/cmv` alimenta vários blocos: um `BlockError` só, no lugar do primeiro.

## 8. Estoque contado

Cartão com 20 px de espaço e 28 px entre as colunas.

- **Lista (300 px):** total (32/40), "Na contagem de 03/12 · CT-0021", uma linha de 26 px por grupo (quadrado de 10 px, nome com reticências, valor semibold, percentual em 44 px à direita) e "Ver contagem CT-0021 ›" embaixo.
- **Mapa:** ocupa o resto, altura mínima 268 px, acompanhando a lista. Blocos com raio 10 px e vão de 4 px, na cor do grupo. Só visual (`aria-hidden`): a lista traz os mesmos dados.
- Tablet: lista e mapa lado a lado, como no computador. Celular: total, mapa (208 px de altura), lista e link.
- `no_count`: "Nenhuma contagem completa", "Faça uma contagem completa para começar a acompanhar o CMV." e "Nova contagem" (`contagem-nova`).
- Grupo com valor zero ou negativo: fica na lista, sem bloco.

### 8.1. `treemap.ts`

`treemap(values, width, height, gap)`: método *squarified* sobre um retângulo de `width + gap` por `height + gap`, e cada bloco perde `gap` na largura e na altura. Com as medidas do frame 1 (7400, 4500, 3300, 2100, 2100, 1100 em 590×268, vão 4) devolve exatamente as do Figma: 210,4×268; 222×152,9; 222×111,1; 149,6×103,8 duas vezes; 149,6×52,5.

Texto do bloco pelo tamanho: a partir de 180×96, nome 15/18 e valor 24/32, com 16 px de espaço; a partir de 88×44, nome 13 e valor 15/20, com 12 px (6 px em cima e embaixo se a altura é menor que 60); a partir de 60×32, só o nome; menor, sem texto. No celular o par maior usa os tamanhos do par médio.

O tamanho vem de `useElementSize`, com 590×268 antes de medir (e nos testes).

## 9. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Um aviso de vendas por vez, o primeiro da ordem da API. Resolvido, aparece o próximo |
| D2 | O número que não existe some, como nas telas 7 a 9, em vez de "—" |
| D3 | Erro por bloco: preço de insumo fora do ar não esconde o CMV |

## 10. Critérios de aceite

- [x] `/painel` abre no último ciclo, com os quatro números e o estoque do exemplo.
- [x] Cada situação da §4 mostra as seções dela, e cada aviso da §6, o texto e o destino dele.
- [x] Uma rota com erro não esconde as outras, e "Tentar novamente" refaz só ela.
- [x] 11 grupos com nomes longos (frame 4) cabem na lista e no mapa, sem texto cortado no meio.
- [x] 1280, 768 e 390 px comparados com os frames 1, 12 e 13, sem rolagem horizontal.

## 11. Casos de teste

**`charts/treemap.test.ts`**
1. As medidas da §8.1, com tolerância de 0,1.
2. Um grupo: 590×268. Dois (7400 e 4500): lado a lado, 365,4 e 220,6 de largura.
3. Zero, negativo e lista vazia: sem bloco e sem erro. A soma das áreas acompanha os valores.

**`utils/alerts.test.ts`**
4. Uma linha por aviso da §6, com singular e plural.
5. `crossing_posting` no começo e no fim do período; vários lançamentos: "e mais N".
6. `never_posted`, `off` e `complete`: nenhum aviso de vendas.

**`DashboardView.test.ts`**
7. As seções de cada `stage`, na ordem.
8. `/periods` com erro: o erro da página, e tentar de novo refaz todas. `/purchases` com erro: só o bloco dela.
9. `empty`: "Nenhum ciclo completo em outubro.", e "Ver último ciclo" troca a URL.

**`SummaryNumbers.test.ts`**
10. Quatro, três e dois números conforme os nulos; "R$ 43.100".

**`StockBlock.test.ts`**
11. Total, contagem, lista com cor, valor e percentual; o link leva a `contagem-resultado`.
12. Grupo negativo sem bloco; excluído com "(excluído)"; nome longo com o `title` completo.
13. `no_count`: o estado vazio e "Nova contagem".
