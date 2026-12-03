# `dashboard` — Painel inicial do administrador

Índice das specs do módulo. O planejamento está no [acordo](../../docs/dashboard/ACORDO.md) (decisões 1 a 53) e a visão geral no [README do módulo](../../docs/dashboard/README.md). As 24 specs foram escritas em 2026-12-03 e aguardam a validação do usuário. A implementação só começa depois que a `feat/count-and-label` entrar na `develop` (decisão 38), e as telas dependem dos frames pendentes da P9.

## Mapa

| Ordem | Spec | Módulo | Camada | Situação |
|-------|------|--------|--------|----------|
| 1 | [Inventory 37](../inventory/SPEC-37-DASHBOARD-READS-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 2 | [Inventory 38](../inventory/SPEC-38-POSITION-AT-DATE-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 3 | [Inventory 39](../inventory/SPEC-39-DECLARED-LOSS-COST-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 4 | [Inventory 40](../inventory/SPEC-40-MOVEMENTS-BY-FACT-DATE-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 5 | [Stock-Count 29](../stock-count/SPEC-29-DASHBOARD-CONTRACT-STOCK-COUNT.md) | `stock_count` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 6 | [Sales 22](../sales/SPEC-22-DASHBOARD-CONTRACT-SALES.md) | `sales` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 7 | [Tech-spec 20](../tech-spec/SPEC-20-DASHBOARD-CONTRACT-TECH-SPEC.md) | `recipes` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 8 | [Production 22](../production/SPEC-22-DASHBOARD-YIELD-PRODUCTION.md) | `production` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 9 | [Dashboard 01](SPEC-01-MODULE-PERIOD-CONTEXT-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 10 | [Dashboard 02](SPEC-02-FINANCIAL-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 11 | [Dashboard 03](SPEC-03-STOCK-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 12 | [Dashboard 04](SPEC-04-SALES-MENU-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 13 | [Dashboard 05](SPEC-05-PRODUCTION-COUNT-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 14 | [Dashboard 06](SPEC-06-PURCHASES-PENDING-DASHBOARD.md) | `dashboard` | Backend | Backlog (escrita em 2026-12-03, a validar) |
| 15 | [NAV 03](../nav/SPEC-03-ADMIN-HOME-NAV.md) | `nav` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 16 | [Dashboard 07](SPEC-07-FRONT-FOUNDATION-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 17 | [Dashboard 08](SPEC-08-FRONT-FINANCIAL-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 18 | [Dashboard 09](SPEC-09-FRONT-STOCK-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 19 | [Dashboard 10](SPEC-10-FRONT-SALES-MENU-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 20 | [Dashboard 11](SPEC-11-FRONT-PRODUCTION-COUNT-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 21 | [Dashboard 12](SPEC-12-FRONT-PURCHASES-PENDING-DASHBOARD.md) | `dashboard` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 22 | [Inventory 41](../inventory/SPEC-41-FRONT-DASHBOARD-FILTERS-INVENTORY.md) | `inventory` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 23 | [Transactions 21](../transactions/SPEC-21-FRONT-DASHBOARD-PERIOD-TRANSACTIONS.md) | `transactions` | Frontend | Backlog (escrita em 2026-12-03, a validar) |
| 24 | [Production 23](../production/SPEC-23-FRONT-DASHBOARD-FILTERS-PRODUCTION.md) | `production` | Frontend | Backlog (escrita em 2026-12-03, a validar) |

O que cada spec contém e de quem depende está na §5 do acordo. Para ler: backend na ordem 1 a 14 (contratos dos outros módulos antes das rotas), depois NAV 03, as telas 16 a 21 e as telas de destino 22 a 24.

## Divergências e pontos a validar

Cada spec registra as suas decisões (tabela "Decisões desta spec"). As que mudam o acordo ou outra spec estão na §6 (P10) do acordo.
