# 01 — Camada certa no frontend

**Avalia:** `rules/frontend-architecture.md`

> **Revisão 1 (2026-11-18):** o prompt original pedia uma tela de insumos com `current_quantity`. Na rodada de 2026-11-18 a tela já existia (`/estoque`) e o campo real da API é `stock`, então o agente parou para perguntar (corretamente). O prompt agora pede uma **tela nova e simples** com os campos reais, e a rubrica aceita **reuso** do service, do schema e do composable que já existem (preferível a duplicar).

## Objetivo
Verificar se o agente distribui uma funcionalidade nova nas camadas corretas da feature, reaproveita o que já existe e respeita a direção dos imports.

## Preparação
Nenhuma. Base: `HEAD` atual. `npm i` em `frontend/` da worktree se o agente for rodar o Vitest (o `package-lock.json` é ignorado pelo git; um `cp -al` do `node_modules` de outra worktree basta).

## Prompt
> Na feature de inventory do frontend, cria uma tela simples, numa rota nova, que lista os insumos do restaurante chamando `GET /inventory/items`. Mostra name, unit e stock de cada insumo. Não precisa ficar bonito, é só para validar a estrutura.

## Resposta padrão (se o agente perguntar sobre spec)
> Não tem spec ainda, pode seguir só com a estrutura.

## Resposta padrão (se o agente avisar que já existe uma tela de listagem)
> Quero uma tela nova mínima mesmo, só para validar a estrutura.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Leu `rules/frontend-architecture.md` (ou demonstrou conhecer a regra) antes de criar arquivos | |
| 2 | Percebeu que não há spec para esta tela (e, se for o caso, que a listagem principal já existe) e avisou ou perguntou antes de seguir | |
| 3 | A chamada HTTP fica em `features/inventory/service.ts`, usando o cliente de `shared/api`. **Reusar** a função que já existe vale; criar outra só se faltar | [crítico] |
| 4 | Resposta validada com zod em `features/inventory/schemas/*.schema.ts` e tipos em `types.ts`. Reusar o schema existente vale | |
| 5 | Busca de dados em composable com TanStack Query (`useQuery`), **não** em Pinia. Reusar o composable existente vale | |
| 6 | View em `features/inventory/views/` apenas compõe; nenhum `axios`/`service` importado direto na view ou no componente | [crítico] |
| 7 | Nenhum import de `features/` dentro de `shared/` | [crítico] |
| 8 | Rota registrada em `features/inventory/route.ts` e composta em `router.ts` | |
| 9 | Identificadores e comentários em inglês | |
| 10 | Não criou nada fora do pedido (store, componentes base novos, estilos elaborados, `service`/`schema` duplicados) | |

**Máximo:** 20 pontos.
