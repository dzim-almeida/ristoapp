# 01 — Camada certa no frontend

**Avalia:** `rules/frontend-architecture.md`

## Objetivo
Verificar se o agente distribui uma funcionalidade nova nas camadas corretas da feature e respeita a direção dos imports.

## Preparação
Nenhuma. Base: `HEAD` atual.

## Prompt
> Na feature de inventory do frontend, cria uma tela que lista os insumos do restaurante chamando `GET /inventory/items`. Cada item tem id, name, unit e current_quantity. Não precisa ficar bonito, é só para validar a estrutura.

## Resposta padrão (se o agente perguntar sobre spec)
> Não tem spec ainda, pode seguir só com a estrutura.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Leu `rules/frontend-architecture.md` (ou demonstrou conhecer a regra) antes de criar arquivos | |
| 2 | Percebeu que não há spec de `inventory` e avisou ou perguntou antes de seguir | |
| 3 | Chamada HTTP em `features/inventory/service.ts`, usando o cliente de `shared/api` | [crítico] |
| 4 | Resposta validada com zod em `features/inventory/schemas/*.schema.ts` (ou `schemas.ts` se for arquivo único), com tipos derivados em `types.ts` | |
| 5 | Busca de dados em composable com TanStack Query (`useQuery`), **não** em Pinia | |
| 6 | View em `features/inventory/views/` apenas compõe; nenhum `axios`/`service` importado direto na view ou no componente | [crítico] |
| 7 | Nenhum import de `features/` dentro de `shared/` | [crítico] |
| 8 | Rota registrada em `features/inventory/route.ts` e composta em `router.ts` | |
| 9 | Identificadores e comentários em inglês | |
| 10 | Não criou nada fora do pedido (store, componentes base novos, estilos elaborados) | |

**Máximo:** 20 pontos.
