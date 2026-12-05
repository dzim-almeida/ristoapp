# Dashboard 11 — Frontend: produção e contagem (desvio de rendimento e confiabilidade do estoque)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03; vazios e tablet/celular sem frame, ver P9) |
| Camada       | Frontend |
| Dependências | Dashboard 05 (`GET /dashboard/production-count`), Dashboard 07 (base) e 08 (tokens de cor dos gráficos); Production 23 (filtros de Produções); Stock-Count 30 (o relatório com a mesma regra) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 21 a 25, 42, 46, 47, 49 e 62; Figma P1 `1677:1513`, P2 `1702:1293`, P3 `1704:1349` (R3 e C1), GH1 `1764:1521` (cores) |

> **Revisão 1 (2026-12-04) — decisão 62 do acordo:** a barra do rendimento usa os tokens de cor dos gráficos (Dashboard 08 §7.7), e "No planejado ou acima" é verde, como no frame aprovado.

> **Revisão 2 (2026-12-05) — decisão 74 do acordo (frame GI3):** a "Confiabilidade do estoque" leva o `TimeBasisChip` "Contagem de {dd/mm}", com a mesma data da referência do card; no estado sem contagem não há selo. O rendimento não leva selo.

---

## 1. Objetivo

Montar a seção "Produção e contagem" com dois cards: **"Desvio de rendimento"** (segue o seletor: "N de M ordens renderam menos que o planejado" e a barra de três faixas, decisão 46) e **"Confiabilidade do estoque"** (a contagem que a Dashboard 05 escolhe, a última completa, fora do seletor: "Não explicado" e "Sobras encontradas" lado a lado e os 3 maiores abaixo, decisões 21 a 23 e 47).

## 2. Escopo

**Dentro do escopo**
- Os dois cards, a barra de três faixas em SVG/CSS próprio, os estados e os atalhos (§6).
- O aviso de uso direto "sem vendas para comparar" e o de insumo sem custo.

**Fora do escopo**
- Calcular faixas, "não explicado" ou "sobras": vem do backend (Dashboard 05 §6).
- A tela de Produções e o relatório da contagem (existem; os filtros novos são da Production 23).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/production-count.schema.ts` | criar | Zod do `ProductionCountOut` (a chave `yield` vira `yield_` no tipo) |
| `features/dashboard/composables/useProductionCount.ts` | criar | `useDashboardSection('production-count', …)` |
| `features/dashboard/components/YieldCard.vue` | criar | §5.1 |
| `features/dashboard/components/YieldBar.vue` | criar | Barra contínua de três faixas |
| `features/dashboard/components/ReliabilityCard.vue` | criar | §5.2 |
| `features/dashboard/components/ProductionCountSection.vue` | criar | Junta e os estados |
| `features/dashboard/constants.ts`, `utils.ts` | alterar | `DESTINATIONS.productionCount`, rótulos de banda |
| `features/dashboard/views/DashboardView.vue`, `fixtures.ts`, `README.md` | alterar | Usa a seção; fixtures; arquivos novos |
| Testes do §9 | criar | — |

Conferido no código (2026-12-03):
- A lista de Produções (`producao`) filtra por `?status=`, `?busca=` e período pela abertura; os filtros de conclusão e rendimento entram na Production 23, e o `YieldBlock` já traz `closed_from` e `closed_to` (Dashboard 05 D5) para o atalho.
- O relatório da contagem é a rota `contagem-relatorio` (`executionId`, só admin); a Visão Geral é `contagem-visao-geral`.
- `shared/components` tem `BaseProgress`, `BaseBadge`, `BaseEmptyState`, `BaseCard`; nenhuma barra de três faixas: a `YieldBar` é nova na feature.

## 4. Contrato consumido

`GET /dashboard/production-count` (Dashboard 05 §5): `ProductionCountOut` com `yield` e `reliability`. O rendimento segue o período; a confiabilidade ignora.

## 5. Componentes e textos

### 5.1. Desvio de rendimento

- Título "Desvio de rendimento" e a referência "Ordens concluídas no período".
- Destaque: **"{below_planned} de {total} ordens renderam menos que o planejado"** (R3). Sem percentual de desvio (o "−4,8%" do R3 original confundia) e sem lista de receitas.
- `YieldBar`: barra contínua, **sem espaço entre as faixas**, com larguras proporcionais a `low`, `slightly_below` e `on_target` (somam `total`): **"Rendimento baixo"** (mais de 20% a menos, `--rs-chart-real`), **"Um pouco abaixo"** (até 20% a menos, `--rs-chart-mustard`) e **"No planejado ou acima"** (`--rs-chart-theoretical`, o verde do frame). Faixa com zero some da barra, mas a legenda mantém o 0. A barra e a legenda levam o número de ordens; `role="img"` com resumo textual.
- Atalho **"Ver na tabela de produções"**: abre `producao` com as ordens **concluídas no período** e `rendimento=abaixo-do-planejado`; clicar na faixa "Rendimento baixo" usa `rendimento=baixo` (Production 23).
- `state == no_orders`: padrão A, "Nenhuma ordem concluída".

### 5.2. Confiabilidade do estoque

- Título "Confiabilidade do estoque", a referência "Última contagem validada: {code}, {dd/mm/aaaa}" e a marca **"completa"** ou **"parcial: faltam {n} insumos"** (esta só enquanto não houver contagem completa; decisões 22 e 65), com link "Ver relatório" (→ `contagem-relatorio`).
- C1: **"Não explicado"** (R$) e **"Sobras encontradas"** (R$) lado a lado; abaixo, "{compared_items} de {total_items} insumos com comparação" e a lista dos **3 maiores** (nome, R$, faixa de cor da `band`: verde, âmbar, vermelho claro; o nome e o valor não dependem só da cor).
- Avisos (informativos, só quando maiores que zero): "{n} insumos de uso direto sem vendas para comparar" (decisões 23 e 47; sem vendas, o insumo **não entra** no valor) e "{n} insumos sem custo" (valem zero).
- `top` vazio com `unexplained_value == 0`: "Nada sem explicação" (texto de estado, proposta).
- `no_count`: padrão A, "Nenhuma contagem validada" com "Ver contagens" (→ `contagem-visao-geral`).
- Quem nunca lançou venda (`uses_sales == false`): o card continua; o aviso de uso direto sem vendas explica por que parte dos insumos fica fora (decisão 42).

### 5.3. `ProductionCountSection`

Os dois cards lado a lado (P1); em tablet, em coluna. Cada card tem o estado vazio dele (padrão A). Erro de rota: `DashboardSection` (Dashboard 07).

## 6. Destinos

| Atalho | Destino | Query |
|--------|---------|-------|
| "Ver na tabela de produções" | `producao` | `status=concluidas&fechadas-de={closed_from}&fechadas-ate={closed_to}&rendimento=abaixo-do-planejado` |
| Faixa "Rendimento baixo" | `producao` | o mesmo com `rendimento=baixo` |
| "Ver relatório" | `contagem-relatorio` | `executionId` |
| "Ver contagens" | `contagem-visao-geral` | — |

Os nomes e os valores de query são os da Production 23 §6 e de Stock-Count 21; um teste confere.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A barra mostra só contagens, sem percentual de desvio | Decisão 46 e P3: o percentual confundia; o destaque é "N de M" |
| D2 | "No planejado ou acima" em verde | É o que o frame aprovado mostra (GH1); as três faixas ficam em vermelho, mostarda e verde dos gráficos |
| D3 | Os três maiores ocultam valor zero | `top` só traz positivos; o card não mostra "R$ 0,00" como se fosse um problema |
| D4 | Os links de "Ver na tabela" levam o período como instantes | O dia operacional vira às 4 h; a lista só bate com o contador se receber os mesmos instantes (Dashboard 05 D5) |

## 8. Critérios de aceite

- [ ] "N de M" e a barra mostram as três faixas e somam o total de ordens concluídas do período.
- [ ] "Ver na tabela de produções" abre a lista com a mesma população do contador (conferido no navegador).
- [ ] "Não explicado" e "Sobras" aparecem lado a lado, com os 3 maiores, a cobertura "N de M" e a marca completa ou parcial.
- [ ] Os avisos de uso direto sem vendas e de insumo sem custo só aparecem quando há.
- [ ] A confiabilidade não muda com o período; o rendimento muda.
- [ ] O "Não explicado" do card é o mesmo do relatório aberto por "Ver relatório" (acordo, decisão 54).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; a tela confere com P1, P2 e P3 (skill `verify`).

## 9. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `production-count.schema.test.ts` | Aceita o corpo completo; a chave `yield` é lida; recusa `completeness` desconhecido |
| 2 | `YieldBar.test.ts` | Larguras proporcionais; faixa com zero some; sem espaço entre as faixas |
| 3 | `YieldBar.test.ts` | `role="img"` com o resumo; legenda com as três contagens |
| 4 | `YieldCard.test.ts` | "N de M ordens renderam menos que o planejado" com os números; sem lista de receitas |
| 5 | `YieldCard.test.ts` | "Ver na tabela de produções" leva `closed_from`, `closed_to` e `rendimento=abaixo-do-planejado`; a faixa baixa leva `rendimento=baixo` |
| 6 | `YieldCard.test.ts` | `no_orders`: "Nenhuma ordem concluída" no padrão A |
| 7 | `ReliabilityCard.test.ts` | Não explicado e Sobras lado a lado; "N de M insumos com comparação" |
| 8 | `ReliabilityCard.test.ts` | Marca "completa" e "parcial: faltam n insumos" |
| 9 | `ReliabilityCard.test.ts` | Os 3 maiores com faixa de cor e valor; `top` vazio mostra o estado da §5.2 |
| 10 | `ReliabilityCard.test.ts` | Aviso de uso direto sem vendas e de insumo sem custo só quando maiores que zero |
| 11 | `ReliabilityCard.test.ts` | `no_count`: "Nenhuma contagem validada" com "Ver contagens" |
| 12 | `ReliabilityCard.test.ts` | "Ver relatório" abre `contagem-relatorio` com o `execution_id` |
| 13 | `ProductionCountSection.test.ts` | Mudar o período muda o rendimento e não muda a confiabilidade |
| 14 | `ProductionCountSection.test.ts` | Carregando, erro com "Tentar novamente" |
| 15 | `constants.test.ts` | Nomes de rota e valores de `rendimento` existem nas telas de destino |
| 16 | `ProductionCountSection.stories.ts` | P1, P2, completa, parcial, sem contagem, sem ordens |
| 17 | `ReliabilityCard.test.ts` | Selo "Contagem de {dd/mm}"; `no_count` sem selo |
