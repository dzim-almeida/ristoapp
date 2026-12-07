# Dashboard 11 — Frontend: produção e contagens (desvio de rendimento e confiabilidade do estoque)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), com as stories com axe e a verificação visual adiadas para a passada final (pedido do usuário) |
| Camada       | Frontend |
| Dependências | Dashboard 05 (`GET /dashboard/production-count`), Dashboard 07 (base) e 08 (tokens de cor dos gráficos); Production 25 (filtros de Produções por conclusão e rendimento) |
| Bloqueia     | — |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 21 a 25, 42, 46, 47, 49, 62, 74, 82, 111 e 116; frames D1 (`1913:1251`), S1 (`1924:1252`), S2 (`1927:1264`), S5 (`1928:1465`), R1 (`1937:1326`) e R2 (`1937:1868`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 2 (2026-12-07) — ciclo fechado e frames finais (acordo, decisões 82, 111, 116 e 121; Dashboard 05 reescrita):** (1) o rendimento segue o **último ciclo fechado** ("Ordens concluídas no ciclo · 23/11 a 29/11"), não um seletor; (2) a **"Confiabilidade do estoque"** deixa de ter "Não explicado", os "3 maiores" e a cobertura "N de M": o card mostra o **fechamento da contagem** ("Fechamento do ciclo · CT-0082 · 29/11 · completa"), as **sobras encontradas** (R$), os **insumos contados no fechamento** e os **insumos sem custo (valem zero)**, mais a nota "Sobras mantidas na contagem não entram neste valor." (frame D1, decisão 116); (3) sai o selo "Contagem de {dd/mm}" e o aviso de uso direto sem vendas (decisões 82 e 47 não valem sem o teórico); (4) a barra do rendimento usa `--rs-chart-green` no lugar de `--rs-chart-theoretical`. O texto anterior está no git: `git show 9123e9d2:.agent/specs/dashboard/SPEC-11-FRONT-PRODUCTION-COUNT-DASHBOARD.md`.

> **Revisão 4 (2026-12-07) — fechamento (sessão de frontend):** feita sem os atalhos ("Ver na tabela de produções ›", a linha "Rendimento baixo" clicável, "Ver relatório da contagem ›" e "Ver contagens" saem). Entregue: `production-count.schema.ts` (a chave `yield` lida pelo nome da API), `useProductionCount` (sem filtro), `YieldCard` com `YieldBar` (barra de três faixas em HTML, sem espaço entre elas, com a legenda que mantém o zero), `ReliabilityCard` (sobras, contagens, custo faltante em âmbar e a nota de sobras mantidas) e `ProductionCountSection`. **Pendentes:** stories com axe e verificação visual (D1, R1, R2), na passada final. **Não verificado** até lá.

> **Atalhos adiados (2026-12-07):** por pedido do usuário, esta spec **não implementa os atalhos** no primeiro passo: nada de links "Ver … ›", células ou barras clicáveis e `DESTINATIONS`. As telas entregam os mesmos números e textos **sem link**, e os destinos (§6) entram num passo final do roteiro (Dashboard, "Atalhos"). O contrato dos destinos continua valendo para esse passo, e os critérios e casos de teste de atalho só contam nele.

---

## 1. Objetivo

Montar a seção **"Produção e contagens"** (frame D1) com dois cards lado a lado: **"Desvio de rendimento"** ("N de M ordens renderam menos que o planejado" e a barra de três faixas, do último ciclo, decisão 46) e **"Confiabilidade do estoque"** (o fechamento mais recente que a Dashboard 05 escolhe, com as sobras encontradas e a cobertura de custo). Não há filtro (decisão 121).

## 2. Escopo

**Dentro do escopo**
- Os dois cards, a barra de três faixas em CSS próprio, os estados e os atalhos (§6).

**Fora do escopo**
- Calcular faixas, sobras ou cobertura: vem do backend (Dashboard 05).
- A tela de Produções e o relatório da contagem (existem; os filtros novos são da Production 25).
- "Não explicado", os 3 maiores e o aviso de uso direto sem vendas (saíram, decisão 82).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/dashboard/schemas/production-count.schema.ts` | criar | Zod do `ProductionCountOut` (a chave `yield` vira `yield_` no tipo) |
| `features/dashboard/composables/useProductionCount.ts` | criar | `useDashboardSection('production-count', schema)`, sem filtro |
| `features/dashboard/components/YieldCard.vue` | criar | §5.1 |
| `features/dashboard/components/YieldBar.vue` | criar | Barra contínua de três faixas |
| `features/dashboard/components/ReliabilityCard.vue` | criar | §5.2 |
| `features/dashboard/components/ProductionCountSection.vue` | criar | Junta e os estados (§5.3) |
| `features/dashboard/constants.ts`, `utils.ts` | alterar | `DESTINATIONS.productionCount`, rótulos das faixas |
| `features/dashboard/views/DashboardView.vue`, `fixtures.ts`, `README.md` | alterar | Usa a seção; fixtures; arquivos novos |
| Testes da §9 | criar | — |

Conferido no código (2026-12-07):
- A lista de Produções (`producao`) filtra por `?status=`, `?busca=` e período pela abertura; a Production 25 acrescenta `?fechadas-de=<ISO>&fechadas-ate=<ISO>` (conclusão, instantes com microssegundos) e `?rendimento=baixo|abaixo-do-planejado`, e o Painel manda junto `status=concluidas`.
- O relatório da contagem é `contagem-relatorio` (`executionId`, só admin); a Visão Geral é `contagem-visao-geral`.
- `shared/components` tem `BaseProgress`, `BaseBadge`, `BaseEmptyState` e `BaseCard`; nenhuma barra de três faixas: a `YieldBar` é nova na feature.

## 4. Contrato consumido

`GET /dashboard/production-count` (Dashboard 05 §5): `ProductionCountOut(yield, reliability)`, sem parâmetro. `yield`: `state` (`ready`, `no_orders`, `no_cycle`), `cycle`, `total`, `below_planned`, `low`, `slightly_below`, `on_target`. `reliability`: `state` (`ready`, `no_closing`), `closing`, `surplus_value`, `counted_items`, `cost_missing_items`. Erros: os da Dashboard 07.

## 5. Componentes e textos

### 5.1. Desvio de rendimento

- Título "Desvio de rendimento"; subtítulo "Ordens concluídas no ciclo · {dd/mm} a {dd/mm}" (`formatCycleShort`, Dashboard 08 §7.9).
- Destaque: **"{below_planned} de {total}"** em corpo grande e, ao lado, **"ordens renderam menos que o planejado"**. Sem percentual de desvio e sem lista de receitas.
- `YieldBar`: barra contínua, **sem espaço entre as faixas**, com larguras proporcionais a `low`, `slightly_below` e `on_target` (somam `total`): **"Rendimento baixo (mais de 20% a menos)"** (`--rs-chart-real`), **"Um pouco abaixo (até 20% a menos)"** (`--rs-chart-mustard`) e **"No planejado ou acima"** (`--rs-chart-green`). Faixa com zero some da barra, mas a legenda mantém o 0. A legenda tem bolinha, rótulo e "{n} ordens" ("1 ordem"); `role="img"` com resumo textual.
- Link **"Ver na tabela de produções ›"** → `producao` com as ordens concluídas no ciclo e `rendimento=abaixo-do-planejado` (§6); clicar na linha "Rendimento baixo" da legenda usa `rendimento=baixo`.
- `state == no_orders`: padrão A, "Nenhuma ordem concluída no ciclo". `state == no_cycle`: padrão A, "Aparece depois da segunda contagem completa". Os dois sem o link.

### 5.2. Confiabilidade do estoque

- Título "Confiabilidade do estoque"; subtítulo "Fechamento do ciclo · {code} · {dd/mm} · completa" (`closing.code`, `closing.day`; só há fechamento completo aqui, decisão 111).
- Quadro em destaque: **`surplus_value`** em corpo grande (R$) e o rótulo **"Sobras encontradas"**, com dica (`title`) "Itens contados a mais que o saldo do livro-razão" (P1). `surplus_value` nulo (o fechamento não termina um ciclo): "—" com o rótulo "Sem ciclo para comparar" (P2 da Dashboard 05).
- Duas linhas com número à direita: **"Insumos contados no fechamento"** (`counted_items`) e **"Insumos sem custo (valem zero)"** (`cost_missing_items`, em âmbar quando maior que zero).
- Nota: **"Sobras mantidas na contagem não entram neste valor."**
- Link **"Ver relatório da contagem ›"** → `contagem-relatorio` com `closing.execution_id`.
- `state == no_closing`: padrão A, "Nenhuma contagem completa validada" com "Ver contagens" (→ `contagem-visao-geral`).

### 5.3. `ProductionCountSection`

`DashboardSection` (`label` "PRODUÇÃO E CONTAGENS", sem nota). Os dois cards lado a lado no desktop (frame D1) e em coluna única no tablet e no celular (R1 e R2). Cada card tem o estado vazio dele (padrão A); a rota inteira em erro mostra o `SectionError` da Dashboard 07 (D3).

## 6. Destinos

| Atalho | Destino | Query |
|--------|---------|-------|
| "Ver na tabela de produções ›" | `producao` | `status=concluidas&fechadas-de={cycle.from_at}&fechadas-ate={cycle.to_at}&rendimento=abaixo-do-planejado` |
| Linha "Rendimento baixo" | `producao` | o mesmo com `rendimento=baixo` |
| "Ver relatório da contagem ›" | `contagem-relatorio` | `executionId = closing.execution_id` |
| "Ver contagens" | `contagem-visao-geral` | — |

`from_at` e `to_at` vão **como vieram** (texto com microssegundos; Dashboard 07 §5). Os nomes de rota e os valores de query são os da Production 25 e da contagem; um teste confere.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A barra mostra só contagens, sem percentual de desvio | Decisão 46: o percentual confundia; o destaque é "N de M" |
| D2 | O atalho leva o ciclo como instantes (`from_at`, `to_at`) | O dia operacional vira às 4 h; a lista só bate com o contador se receber os mesmos instantes (Dashboard 05) |
| D3 | Um erro de rota derruba os dois cards | São uma rota só (decisão 37) |
| D4 | O fechamento do card é o mais recente completo, não o do ciclo do painel | A Dashboard 05 escolhe o último completo não estornado; o subtítulo diz o código e o dia, e a coincidência com o último ciclo é a regra, não uma garantia |

## 8. Critérios de aceite

- [ ] "N de M" e a barra mostram as três faixas e somam o total de ordens concluídas do ciclo.
- [ ] "Ver na tabela de produções ›" abre a lista com a mesma população do contador (conferido no navegador).
- [ ] A confiabilidade mostra o fechamento (código e dia), as sobras, os insumos contados e os sem custo, com a nota; o valor das sobras é o do relatório aberto por "Ver relatório da contagem ›".
- [ ] Nenhuma tela de "Não explicado", dos 3 maiores ou de uso direto sem vendas.
- [ ] `no_orders`, `no_cycle` e `no_closing` têm o estado padrão A com o texto certo.
- [ ] Tablet e celular em coluna única (R1 e R2).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` verdes; os estados conferem com D1 no navegador (skill `verify`).

## 9. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 1 | `production-count.schema.test.ts` | Aceita o corpo completo; a chave `yield` é lida; recusa `state` desconhecido |
| 2 | `YieldBar.test.ts` | Larguras proporcionais; faixa com zero some; sem espaço entre as faixas |
| 3 | `YieldBar.test.ts` | `role="img"` com o resumo; legenda com as três contagens ("1 ordem" no singular) |
| 4 | `YieldCard.test.ts` | "N de M ordens renderam menos que o planejado" e o subtítulo do ciclo; sem lista de receitas |
| 5 | `YieldCard.test.ts` | O link leva `status=concluidas`, `fechadas-de`, `fechadas-ate` e `rendimento=abaixo-do-planejado`, com `from_at` e `to_at` exatos; a linha "Rendimento baixo" leva `rendimento=baixo` |
| 6 | `YieldCard.test.ts` | `no_orders` e `no_cycle`: padrão A, sem link |
| 7 | `ReliabilityCard.test.ts` | Subtítulo "Fechamento do ciclo · CT-0082 · 29/11 · completa"; sobras e rótulo |
| 8 | `ReliabilityCard.test.ts` | `surplus_value` nulo: "—" e "Sem ciclo para comparar" |
| 9 | `ReliabilityCard.test.ts` | "Insumos contados" e "Insumos sem custo (valem zero)" (âmbar só quando maior que zero); a nota das sobras mantidas |
| 10 | `ReliabilityCard.test.ts` | `no_closing`: padrão A com "Ver contagens" |
| 11 | `ReliabilityCard.test.ts` | "Ver relatório da contagem ›" abre `contagem-relatorio` com o `execution_id` |
| 12 | `ProductionCountSection.test.ts` | Carregando, erro com "Tentar novamente" (no lugar dos dois), conteúdo |
| 13 | `ProductionCountSection.test.ts` | Sem texto de "Não explicado", "3 maiores" ou "sem vendas para comparar" |
| 14 | `constants.test.ts` | Nomes de rota e valores de `rendimento` existem nas telas de destino |
| 15 | `ProductionCountSection.stories.ts` | D1, sem ordens, sem ciclo, sem fechamento, sobras nulas, tablet e celular |

## 10. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O frame D1 mostra "Sobras encontradas" sem explicar o que é uma sobra. Vale uma dica no rótulo ("itens contados a mais que o livro-razão") | **Sim**, `title`/tooltip no rótulo, sem mudar o texto do frame |
| P2 | O card mostra o último fechamento **completo**; se houver um incompleto mais novo, ele fica de fora e só a faixa e as pendências avisam (Dashboard 12). Basta? | **Sim**: é o que a decisão 111 diz e o frame S3 já avisa no CMV |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
