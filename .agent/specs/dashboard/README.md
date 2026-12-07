# `dashboard` — Painel inicial do administrador

Índice das specs do módulo. O planejamento está no [acordo](../../docs/dashboard/ACORDO.md) (decisões 1 a 137), a situação depois da ADR-003 em [`SITUACAO-2026-12-07.md`](../../docs/dashboard/SITUACAO-2026-12-07.md), a visão geral no [README do módulo](../../docs/dashboard/README.md) e a ordem de implementação no [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

> **Revisão 2 (2026-12-07):** as 15 specs do `dashboard` e as dos outros módulos foram reescritas pelo **ciclo fechado** (ADR-003 da `feat/count-and-label`), pelo painel **sem filtro de período** (decisões 120 e 121) e pelos frames finais (página "Painel • Versão final (07-12-2026)": D1, D2, S1 a S7, R1 e R2). As perguntas das 15 specs foram decididas em 2026-12-07 (decisões 125 a 136, §O do acordo), e os **atalhos** para outras telas ficam para um passo final (decisão 137). Esta tabela traz os números novos da decisão 91 e a ordem do roteiro.

## Mapa

Backend primeiro (B), frontend depois (F), como no roteiro. "Atalhos" são os destinos de links, adiados (A).

| Ordem | Spec | Módulo | Camada | Situação |
|-------|------|--------|--------|----------|
| — | [Inventory 43](../inventory/completed/SPEC-43-DASHBOARD-READS-INVENTORY.md) | `inventory` | Backend | Concluída (2026-12-05): leituras de hoje, só consumida |
| — | [Production 24](../production/completed/SPEC-24-DASHBOARD-YIELD-PRODUCTION.md) | `production` | Backend | Concluída (2026-12-05): rendimento, só consumida |
| — | [Tech-spec 20](../tech-spec/completed/SPEC-20-DASHBOARD-CONTRACT-TECH-SPEC.md) | `recipes` | Backend | Concluída (2026-12-05): CMV unitário, só consumida |
| — | [Inventory 47](../inventory/completed/SPEC-47-FRONT-DASHBOARD-FILTERS-INVENTORY.md) | `inventory` | Frontend | Concluída (2026-12-05): filtros do Estoque (destino de atalho) |
| B1 | [Stock-Count 33](../stock-count/completed/SPEC-33-DASHBOARD-CYCLES-CONTRACT-STOCK-COUNT.md) | `stock_count` | Backend | Concluída (2026-12-07) |
| B2 | [Inventory 45](../inventory/completed/SPEC-45-LOSSES-BY-CAUSE-INVENTORY.md) | `inventory` | Backend | Concluída (2026-12-07) |
| B3 | [Sales 22](../sales/completed/SPEC-22-DASHBOARD-CONTRACT-SALES.md) | `sales` | Backend | Concluída (2026-12-07) |
| B4 | [Dashboard 01](./completed/SPEC-01-MODULE-CYCLE-CONTEXT-DASHBOARD.md) | `dashboard` | Backend | Concluída (2026-12-07) |
| B5 | [Dashboard 02](./completed/SPEC-02-FINANCIAL-DASHBOARD.md) | `dashboard` | Backend | Concluída (2026-12-07) |
| B6 | [Dashboard 13](./completed/SPEC-13-COUNT-HISTORY-DASHBOARD.md) | `dashboard` | Backend | Concluída (2026-12-07) |
| B7 | [Dashboard 03](./completed/SPEC-03-STOCK-DASHBOARD.md) | `dashboard` | Backend | Concluída (2026-12-07) |
| B8 | [Dashboard 04](./completed/SPEC-04-SALES-MENU-DASHBOARD.md) | `dashboard` | Backend | Concluída (2026-12-07) |
| B9 | [Dashboard 05](./completed/SPEC-05-PRODUCTION-COUNT-DASHBOARD.md) | `dashboard` | Backend | Concluída (2026-12-07) |
| B10 | [Dashboard 06](./completed/SPEC-06-PURCHASES-PENDING-DASHBOARD.md) | `dashboard` | Backend | Concluída (2026-12-07) |
| F1 | [NAV 03](../nav/completed/SPEC-03-ADMIN-HOME-NAV.md) | `nav` | Frontend | Concluída (2026-12-07) |
| F2 | [Dashboard 07](./completed/SPEC-07-FRONT-FOUNDATION-DASHBOARD.md) | `dashboard` | Frontend | Concluída (2026-12-07); stories, axe e verificação visual não verificados, adiados para a passada final |
| F3 | [Dashboard 08](./completed/SPEC-08-FRONT-FINANCIAL-DASHBOARD.md) | `dashboard` | Frontend | Concluída (2026-12-07); stories, axe e verificação visual não verificados, adiados para a passada final |
| F4 | [Dashboard 14](./completed/SPEC-14-FRONT-COUNT-HISTORY-DASHBOARD.md) | `dashboard` | Frontend | Concluída (2026-12-07); stories, axe e verificação visual não verificados, adiados para a passada final |
| F5 | [Dashboard 09](./completed/SPEC-09-FRONT-STOCK-DASHBOARD.md) | `dashboard` | Frontend | Concluída (2026-12-07); stories, axe e verificação visual não verificados, adiados para a passada final |
| F6 | [Dashboard 10](./completed/SPEC-10-FRONT-SALES-MENU-DASHBOARD.md) | `dashboard` | Frontend | Concluída (2026-12-07); stories, axe e verificação visual não verificados, adiados para a passada final |
| F7 | [Dashboard 11](./completed/SPEC-11-FRONT-PRODUCTION-COUNT-DASHBOARD.md) | `dashboard` | Frontend | Concluída (2026-12-07); stories, axe e verificação visual não verificados, adiados para a passada final |
| F8 | [Dashboard 12](./completed/SPEC-12-FRONT-PURCHASES-PENDING-DASHBOARD.md) | `dashboard` | Frontend | Concluída (2026-12-07); stories, axe e verificação visual não verificados, adiados para a passada final |
| F9 | [Dashboard 15](./completed/SPEC-15-FRONT-ALERT-STRIP-DASHBOARD.md) | `dashboard` | Frontend | Concluída (2026-12-07); stories, axe e verificação visual não verificados, adiados para a passada final |
| A1 | [Inventory 46](../inventory/SPEC-46-MOVEMENTS-BY-FACT-DATE-INVENTORY.md) | `inventory` | Backend | Backlog (ajustada em 2026-12-07); atalhos adiados (decisão 137) |
| A1 | [Transactions 22](../transactions/SPEC-22-FRONT-DASHBOARD-PERIOD-TRANSACTIONS.md) | `transactions` | Frontend | Backlog (ajustada em 2026-12-07); atalhos adiados |
| A1 | [Production 25](../production/SPEC-25-FRONT-DASHBOARD-FILTERS-PRODUCTION.md) | `production` | Frontend | Backlog (ajustada em 2026-12-07); atalhos adiados |
| A1 | Stock-Count 34 (relatório da contagem) | `stock_count` | Frontend | A reescrever; o texto de 05/12 é a Stock-Count 30 (`stock-count/completed/SPEC-30-FRONT-UNEXPLAINED-SHORTAGES-STOCK-COUNT.md`, concluída) |
| A1 | Inventory 48 (Lotes: `vencidos-e-a-vencer`) | `inventory` | Backend | **A escrever** (P25 do acordo, decisão 132) |
| A2 | Dashboard 16 — Atalhos | `dashboard` | Frontend | **A escrever** quando for a hora (decisão 137) |

**Substituídas (decisão 80, ADR-003):** [Stock-Count 31](../stock-count/completed/SPEC-31-CLOSING-DAY-STOCK-COUNT.md) e [32](../stock-count/completed/SPEC-32-FRONT-CLOSING-DAY-STOCK-COUNT.md) (dia declarado da contagem) e a Inventory 38 (posição por instante), que saiu do plano (decisão 81).

O que cada spec contém e de quem depende está na §5 do acordo (a tabela de lá é a de 05/12, com a ressalva no topo) e no cabeçalho de cada spec. Para ler: backend na ordem B1 a B10 (contratos dos outros módulos antes das rotas), depois NAV 03 e as telas F2 a F9, e por último os atalhos (A1 e A2).

## Divergências e pontos em aberto

Cada spec registra as suas decisões (tabela "Decisões desta spec") e as perguntas, **todas decididas em 2026-12-07** (acordo §O). Em aberto: P24 (frames curtos pedidos) e P25 (spec curta de Lotes), no acordo §6; e a P1 da Inventory 45 (a migração `7ae5f156f43e`).
