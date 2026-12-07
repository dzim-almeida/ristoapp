# Dashboard 14 — Frontend: evolução por contagem (CMV Real dos últimos ciclos)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com as stories com axe e a verificação visual adiadas para a passada final (pedido do usuário) |
| Camada       | Frontend (Vue 3 + TanStack Query) |
| Dependências | Dashboard 13 (`GET /dashboard/count-history`), 07 (base, `DashboardSection`, `useDashboardSection`) e 08 (`variationSchema`, `revisionSchema`, `formatVariation`, `formatCycleShort`, tokens de cor, rota do relatório) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 35, 49, 51, 61, 62, 83, 84, 87, 94, 113, 114 e 121; frames D1 (`1913:1251`), S1 (`1924:1252`), S2 (`1927:1264`), S5 (`1928:1465`), R1 (`1937:1326`) e R2 (`1937:1868`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 4 (2026-12-07) — fechamento:** a spec sai de `active/`. **Revisão: stories+axe e verificação visual adiadas para a passada final (pedido do usuário).** Ficam como **não verificado**: stories com axe e a comparação com os frames D1, S1, S2, R1 e R2.

> **Revisão 3 (2026-12-07) — implementação (sessão de frontend):** feita sem os atalhos ("Atalhos adiados"). Entregue: `history.schema.ts`, `useCountHistory` (sem ciclo na chave), `CountHistorySection` (estados e nota), `CountHistoryChart` (oito posições, slots vazios, eixo, dica no mouse e no foco com Esc, celular com quatro e toque), `CountHistoryDetail`, `useCompactScreen` (`max-width: 639px`), e a geometria em `utils.ts`. Divergências: (1) sem "Ver relatório ›" nem "Ver contagens" (atalhos adiados); (2) eixo sem ciclo positivo: passo de R$ 1 mil (teto R$ 3 mil), porque a regra do triplo não dá o "0 a 5 mil" do texto; (3) o detalhe do celular mostra a coluna tocada e, por padrão, a mais nova. **Pendentes para a passada final:** stories com axe e verificação visual (D1, S1, S2, R1, R2).

> **Revisão 2 (2026-12-07) — reescrita pelo ciclo fechado (acordo, decisões 79 a 124; situação de 07/12, S12 e S13):** era o gráfico de **barras agrupadas** Teórico × Real por intervalo entre contagens, com o trecho em aberto como "Real estimado", a diferença embaixo de cada coluna e o caso de quem nunca lançou venda. Isso não existe mais (decisões 81, 82 e 114): o gráfico tem **uma barra por ciclo fechado, com a altura do CMV Real**, a variação sobre o ciclo anterior embaixo, o selo "revisado em" e o selo "último ciclo", e o clique abre o relatório do ciclo. A seção **não tem filtro** (decisão 121). O texto anterior está no git: `git show 9123e9d2:.agent/specs/dashboard/SPEC-14-FRONT-COUNT-HISTORY-DASHBOARD.md`.

> **Atalhos adiados (2026-12-07):** por pedido do usuário, esta spec **não implementa os atalhos** no primeiro passo: nada de links "Ver … ›", células ou barras clicáveis e `DESTINATIONS`. As telas entregam os mesmos números e textos **sem link**, e os destinos (§6 (o clique da barra)) entram num passo final do roteiro (Dashboard, "Atalhos"). O contrato dos destinos continua valendo para esse passo, e os critérios e casos de teste de atalho só contam nele.

---

## 1. Objetivo

Montar a seção **"Evolução por contagem"** (frame D1), logo abaixo da visão financeira: até 8 barras, do ciclo mais antigo ao mais novo, com a altura do **CMV Real do ciclo**, o intervalo "05–11/10", a variação "+3,3%" sobre o ciclo anterior, os selos e o atalho do relatório do ciclo. Em tela estreita, 4 barras e um painel de detalhe (frame R2).

## 2. Escopo

**Dentro do escopo**
- A consulta, o gráfico, a legenda, a dica, o clique, o celular e os estados.

**Fora do escopo**
- Calcular CMV, variação ou revisão: vêm da Dashboard 13.
- Alternar entre R$ e %, escolher quantos ciclos mostrar, navegar para os mais antigos (decisão 121).
- Teórico, diferença e "Real estimado" (decisões 82 e 114).
- Biblioteca de gráfico (decisão 51): SVG e HTML próprios.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/history.schema.ts` | criar | Zod do `CountHistoryOut` (usa `cycleRefSchema`, `variationSchema` e `revisionSchema`) |
| `features/dashboard/composables/useCountHistory.ts` | criar | `useDashboardSection('count-history', historySchema)`, sem filtro |
| `features/dashboard/components/CountHistorySection.vue` | criar | Seção, legenda, nota e estados (§7) |
| `features/dashboard/components/CountHistoryChart.vue` | criar | Barras, rótulos, dica, clique e celular (§6) |
| `features/dashboard/components/CountHistoryDetail.vue` | criar | Painel de detalhe do celular (§6) |
| `features/dashboard/utils.ts` | alterar | `formatCompactMoney`, `axisStep`, `barHeights` |
| `features/dashboard/views/DashboardView.vue` | alterar | A seção depois da visão financeira |
| `features/dashboard/fixtures.ts`, `README.md` | alterar | Histórico de teste (8, 4 e 1 ciclos; revisado; negativo); arquivos novos |
| Testes da §11 | criar | — |

Conferido (2026-12-07): `cycleRefSchema` e o `Variation` do `financial` são da Dashboard 07 e 08; a rota do relatório é `contagem-relatorio` (`executionId`); `formatCycleShort` (Dashboard 08 §7.9) já dá "23–29/11" e "26/10–01/11" com o início no dia seguinte ao corte.

## 4. Contrato consumido

`GET /dashboard/count-history` (Dashboard 13 §5), sem parâmetro: `cycles: HistoryCycle[]`, do mais antigo ao mais novo, no máximo 8. Erros: os da Dashboard 07. Os valores em R$ chegam como texto e viram `number` **só** para a geometria das barras, a escala do eixo e o rótulo abreviado (D3), nunca para somar ou subtrair; os rótulos exatos usam `formatMoney` sobre o texto.

## 5. Textos (do frame D1, S2 e R2)

| Onde | Texto |
|------|-------|
| Seção | rótulo "EVOLUÇÃO POR CONTAGEM"; nota "Últimos {n} ciclos · fechamentos de ciclo" (P1 da Dashboard 07; com um, "Último ciclo · fechamento de ciclo"; o frame S1 escreve "Últimas 4 contagens · 3 ciclos fechados") |
| Legenda | quadrado vermelho "CMV Real do ciclo (altura da barra)"; "23–29/11" + "dia seguinte ao corte anterior até o corte"; "+4,7%" + "variação sobre o ciclo anterior" |
| Eixo | "R$ 0", "R$ 5 mil", "R$ 10 mil", "R$ 15 mil" |
| Acima da barra | "R$ 12,4 mil" (valor abreviado); abaixo de R$ 1.000, o inteiro ("R$ 850") |
| Sob a barra | "05–11/10" e, abaixo, "+3,3%" (a variação, com sinal: "−1,5%"); sem variação (`first_cycle` ou `not_adjacent`): "sem comparação" (frame S1) |
| Slots vazios (S1) | caixa tracejada pequena na base e "—" sob ela |
| Rodapé (S1, só com menos de 8 ciclos) | "Novas colunas aparecem a cada contagem completa validada, até 8. A primeira coluna não tem ciclo anterior para comparar." |
| Selos | "revisado em 10/11" (âmbar claro) sob a barra revisada; "último ciclo" (cinza) sob a mais nova, que também leva a data em negrito |
| Dica | "{dd/mm} a {dd/mm}", "CMV Real R$ 13.400,00", "+4,7% · ciclo anterior R$ 12.800,00", "revisado em 10/11: {razão}" (quando há), "Clique para ver o relatório ›" |
| Sem variação na dica | "Sem comparação · primeiro ciclo" ou "Sem comparação · ciclo anterior incompleto" (os textos da Dashboard 08) |
| Celular | "Toque numa coluna para ver o detalhe" e o painel: "23–29/11 · CMV Real R$ 13.400,00", "+4,7% vs. ciclo anterior (R$ 12.800,00)", "Ver relatório ›" |
| Vazio (S2) | nota "Aparece depois de duas contagens completas"; título "Ainda não há contagens para comparar"; texto "A evolução mostra o CMV Real de cada ciclo, até 8 contagens. Valide a segunda contagem completa para ver a primeira coluna." (P1: "até 8 ciclos"); botão "Ver contagens" |
| Erro | "Não foi possível carregar a evolução por contagem" (Dashboard 07 §7.3) |

## 6. Gráfico

- **Uma barra por ciclo**, da mais antiga (esquerda) para a mais nova, todas em `--rs-chart-real` (frame D1). Sem Teórico, sem agrupamento e sem trecho em aberto.
- **Eixo:** começa em zero, com três divisões e linhas de grade claras. `axisStep(max)` é o menor valor de 1, 2 ou 5 × 10ⁿ cujo triplo alcança o maior valor mostrado (R$ 13.400 → passo 5.000, teto 15.000). Todos os valores zero ou negativos: eixo de 0 a 5 mil e barras de altura zero.
- **Valor negativo** (sobra, D3 da Dashboard 13): barra de altura zero, com o número real no rótulo ("−R$ 120") e na dica.
- **Altura:** `barHeights` converte o texto para `number` e devolve a fração do teto do eixo, só para desenho (D3).
- **Rótulo abreviado:** de R$ 1.000 para cima, uma casa em "mil" ("R$ 12,4 mil"); abaixo, o inteiro.
- **Sempre 8 posições** (frame S1): com menos de 8 ciclos, as posições mais antigas, à esquerda, são **slots vazios** (caixa tracejada na base e "—" sob ela) e as barras ficam encostadas à direita, com a mais nova na última posição. No celular, 4 posições.
- **Selos** sob a coluna, na ordem "revisado em" e "último ciclo" quando as duas coisas valem; o do último ciclo e o dia em negrito só na barra mais nova.
- **Dica** no mouse e no foco do teclado; `Esc` fecha; some ao tirar o foco.
- **Clique:** cada barra é um link para `contagem-relatorio` com `cycle.execution_id` (Dashboard 08 §7.6).
- **Tablet (frame R1):** as mesmas 8 barras em largura total, rótulos menores.
- **Celular (< 640 px, frame R2):** as **4 mais novas**, o toque numa barra a seleciona e o `CountHistoryDetail` mostra os valores abaixo do gráfico (com "Ver relatório ›"); a mais nova vem selecionada. As datas e a variação ficam sob cada barra, sem o selo "revisado" (que aparece no painel quando é a barra selecionada).
- **Acessibilidade:** cada barra é focável, com `aria-label` "05–11/10, CMV Real R$ 12.400,00, subiu 3,3% sobre o ciclo anterior"; tabela equivalente `sr-only`. Nada depende só de cor: a variação tem sinal e seta no texto da dica.

## 7. Estados

A seção usa o `DashboardSection` da Dashboard 07 (carregando e erro próprios, com "Tentar novamente"; nenhum filtro; a consulta não tem ciclo na chave).

| Estado | Como aparece |
|--------|--------------|
| 8 ciclos | Frame D1 |
| 1 a 7 ciclos (S1) | As barras à direita e os slots vazios tracejados à esquerda; a primeira barra com "sem comparação"; o rodapé "Novas colunas aparecem…" |
| 0 ciclos (S2) | O vazio padrão A da §5, com "Ver contagens" → `contagem-visao-geral` |
| Carregando e erro | Os da Dashboard 07 (S4 e S5) |

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Consulta própria, sem ciclo na chave e sem `keepPrevious` | A seção não tem filtro (decisão 121); recarrega só por `staleTime` ou pelo "Tentar novamente" |
| D2 | Barras em HTML e SVG próprios | Decisão 51 |
| D3 | A escala e a altura são calculadas no frontend, a partir do texto | É geometria de desenho, não número de negócio |
| D4 | Sem tom nas variações | Como na Dashboard 02 D2 e no frame D1 (todas em cinza) |
| D5 | Barra negativa com altura zero | Não há eixo para baixo no frame; o número real fica no rótulo e na dica |
| D6 | O selo "revisado em" some do gráfico com o ciclo fora dos últimos 8 | A rota só devolve esses (decisão 94) |

## 9. Ajustes em outras specs

- **Dashboard 13:** o histórico devolve `cycles` (sem `kind`, sem Teórico e sem "Real estimado"); já ajustada.
- **Dashboard 15:** nenhum.

## 10. Critérios de aceite

- [ ] A seção mostra uma barra por ciclo, na ordem, com a altura do CMV Real, o intervalo, a variação com sinal e os selos "revisado em" e "último ciclo".
- [ ] O valor de cada barra é igual ao `value` da Dashboard 13; a escala tem três divisões e começa em zero.
- [ ] A dica abre no mouse e no teclado; clicar numa barra abre o relatório do ciclo certo.
- [ ] No celular aparecem 4 ciclos e o toque mostra o detalhe; no tablet, as 8.
- [ ] Com 1 a 7 ciclos aparecem os slots vazios e o rodapé do frame S1; sem ciclo, o vazio da §7; nada quebra.
- [ ] Nada de Teórico, diferença ou "estimado" na tela; nenhum valor em R$ é somado como `number`.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com D1, S2, R1 e R2 no navegador (skill `verify`).

## 11. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `history.schema.test.ts` | Aceita a resposta completa e a vazia; recusa `direction` desconhecido |
| 2 | `utils.test.ts` | `formatCompactMoney`: "R$ 12,4 mil", "R$ 850", "−R$ 1,2 mil", zero |
| 3 | `utils.test.ts` | `axisStep`: 13.400 dá 5.000 (teto 15.000); 900 dá 500; tudo zero ou negativo não quebra |
| 4 | `utils.test.ts` | `barHeights`: frações proporcionais; negativo vira zero |
| 5 | `useCountHistory.test.ts` | A chave é só o nome da seção; mudar de rota e voltar dentro do `staleTime` não refaz a consulta |
| 6 | `CountHistoryChart.test.ts` | Uma barra por ciclo, na ordem recebida, alturas proporcionais, valor abreviado acima, intervalo e variação abaixo |
| 7 | `CountHistoryChart.test.ts` | Selos: "revisado em 10/11" só no ciclo revisado; "último ciclo" e data em negrito só na mais nova |
| 8 | `CountHistoryChart.test.ts` | Primeira barra sem variação: "sem comparação"; barra negativa com altura zero e o número real no rótulo |
| 8b | `CountHistoryChart.test.ts` | Com 3 ciclos: 5 slots vazios à esquerda (tracejados, com "—"), barras à direita, rodapé "Novas colunas aparecem…"; com 8, sem slots e sem rodapé |
| 9 | `CountHistoryChart.test.ts` | Dica no mouse e no foco, com e sem revisão e com os dois motivos de "Sem comparação"; `Esc` fecha |
| 10 | `CountHistoryChart.test.ts` | Cada barra aponta para `contagem-relatorio` com o `execution_id` do ciclo |
| 11 | `CountHistoryChart.test.ts` | Celular: 4 barras, a mais nova selecionada, o toque troca o `CountHistoryDetail` |
| 12 | `CountHistoryChart.test.ts` | `aria-label` de cada barra e a tabela `sr-only` com os mesmos valores |
| 13 | `CountHistorySection.test.ts` | Carregando, erro com "Tentar novamente", vazio com "Ver contagens"; nota com 8, com 3 e com 1 ciclo |
| 14 | `CountHistorySection.stories.ts` | D1, três ciclos, um ciclo, vazio (S2), revisado, negativo, tablet e celular |

## 12. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | Os frames contam **contagens**: D1 "Últimas 8 contagens" (com 8 barras), S1 "Últimas 4 contagens · 3 ciclos fechados" (com 3 barras) e S2 "até 8 contagens". Como 8 ciclos pedem 9 contagens, D1 contradiz S1 | "ciclos" em todo lugar (Dashboard 07 P1): "Últimos {n} ciclos"; se o desenho preferir contagens, "Últimas {n+1} contagens · {n} ciclos fechados" (S1) e corrigir o D1 |
| P2 | O frame D1 mostra o selo "revisado em" sob a barra, sem a razão. Mostrar a razão na dica (§5)? | **Sim**: a decisão 84 guarda a razão da revisão, e a dica é o único lugar sem custo de espaço |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
