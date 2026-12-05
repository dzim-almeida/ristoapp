# `dashboard` — Painel inicial do administrador

Índice das specs do módulo. O planejamento está no [acordo](../../docs/dashboard/ACORDO.md) (decisões 1 a 75) e a visão geral no [README do módulo](../../docs/dashboard/README.md). 24 specs foram escritas em 2026-12-03 cinco em 2026-12-04 (revisão contra a `feat/count-and-label`, redesenho do gráfico do CMV e o dia que a contagem fecha, decisões 59 a 63) e uma em 2026-12-05 (faixa de avisos, decisão 73); todas foram aceitas pelo usuário em 2026-12-05. A `feat/dashboard` recebeu a `feat/count-and-label` em 2026-12-05 e a série é implementada sobre ela (decisão 76, que substitui a 38), na ordem do [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

## Mapa

| Ordem | Spec | Módulo | Camada | Situação |
|-------|------|--------|--------|----------|
| 1 | [Inventory 37](../inventory/SPEC-37-DASHBOARD-READS-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 2 | [Inventory 38](../inventory/SPEC-38-POSITION-AT-DATE-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 3 | [Inventory 39](../inventory/SPEC-39-DECLARED-LOSS-COST-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 4 | [Inventory 40](../inventory/SPEC-40-MOVEMENTS-BY-FACT-DATE-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 4b | [Stock-Count 31](../stock-count/SPEC-31-CLOSING-DAY-STOCK-COUNT.md) | `stock_count` | Backend | Backlog (escrita em 2026-12-04, aceita em 2026-12-05) |
| 5 | [Stock-Count 29](../stock-count/SPEC-29-DASHBOARD-CONTRACT-STOCK-COUNT.md) | `stock_count` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 6 | [Sales 22](../sales/SPEC-22-DASHBOARD-CONTRACT-SALES.md) | `sales` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 7 | [Tech-spec 20](../tech-spec/SPEC-20-DASHBOARD-CONTRACT-TECH-SPEC.md) | `recipes` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 8 | [Production 22](../production/SPEC-22-DASHBOARD-YIELD-PRODUCTION.md) | `production` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 9 | [Dashboard 01](SPEC-01-MODULE-PERIOD-CONTEXT-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 10 | [Dashboard 02](SPEC-02-FINANCIAL-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 10b | [Dashboard 13](SPEC-13-COUNT-HISTORY-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-04, aceita em 2026-12-05) |
| 11 | [Dashboard 03](SPEC-03-STOCK-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 12 | [Dashboard 04](SPEC-04-SALES-MENU-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 13 | [Dashboard 05](SPEC-05-PRODUCTION-COUNT-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 14 | [Dashboard 06](SPEC-06-PURCHASES-PENDING-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 15 | [NAV 03](../nav/SPEC-03-ADMIN-HOME-NAV.md) | `nav` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 16 | [Dashboard 07](SPEC-07-FRONT-FOUNDATION-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 17 | [Dashboard 08](SPEC-08-FRONT-FINANCIAL-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 17b | [Dashboard 14](SPEC-14-FRONT-COUNT-HISTORY-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-04, aceita em 2026-12-05) |
| 18 | [Dashboard 09](SPEC-09-FRONT-STOCK-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 19 | [Dashboard 10](SPEC-10-FRONT-SALES-MENU-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 20 | [Dashboard 11](SPEC-11-FRONT-PRODUCTION-COUNT-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 21 | [Dashboard 12](SPEC-12-FRONT-PURCHASES-PENDING-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 21b | [Dashboard 15](SPEC-15-FRONT-ALERT-STRIP-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-05, aceita em 2026-12-05) |
| 22 | [Inventory 41](../inventory/SPEC-41-FRONT-DASHBOARD-FILTERS-INVENTORY.md) | `inventory` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 23 | [Transactions 21](../transactions/SPEC-21-FRONT-DASHBOARD-PERIOD-TRANSACTIONS.md) | `transactions` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 24 | [Production 23](../production/SPEC-23-FRONT-DASHBOARD-FILTERS-PRODUCTION.md) | `production` | Frontend | Backlog (escrita em 2026-12-03, aceita em 2026-12-05) |
| 25 | [Stock-Count 30](../stock-count/SPEC-30-FRONT-UNEXPLAINED-SHORTAGES-STOCK-COUNT.md) | `stock_count` | Frontend | Backlog (escrita em 2026-12-04, aceita em 2026-12-05) |
| 25b | [Stock-Count 32](../stock-count/SPEC-32-FRONT-CLOSING-DAY-STOCK-COUNT.md) | `stock_count` | Frontend | Backlog (escrita em 2026-12-04, aceita em 2026-12-05) |

O que cada spec contém e de quem depende está na §5 do acordo. Para ler: backend na ordem 1 a 14 (contratos dos outros módulos antes das rotas, 10b logo depois da 10), depois NAV 03, as telas 16 a 21 (17b depois da 17 e 21b depois da 21), as telas de destino 22 a 24 e o ajuste do relatório da contagem (25), que entra antes da Dashboard 11.

## Divergências e pontos em aberto

Cada spec registra as suas decisões (tabela "Decisões desta spec"). As que mudaram o acordo ou outra spec foram aceitas (acordo, §6, P10). Ainda em aberto na §6: os estados sem frame (P9).
