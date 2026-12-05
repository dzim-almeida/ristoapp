# Specs da Contagem de estoque (`stock_count`) — RistoApp

O módulo da contagem (Stock-Count 01 a 28) mora na `feat/count-and-label` e ainda não está na `develop`; o índice completo entra aqui quando ela chegar. Esta pasta guarda, por enquanto, só as specs escritas para o painel.

**Como usar este índice:** abra só a spec indicada.

## 1. Mapa das specs

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Stock-Count 29 | [`SPEC-29-DASHBOARD-CONTRACT-STOCK-COUNT.md`](./SPEC-29-DASHBOARD-CONTRACT-STOCK-COUNT.md) | Backend | Backlog (série do dashboard) | `stock_count/public.py` com o CMV por período, o relatório da última contagem validada, as janelas entre cortes, as pendências e as constantes do dia operacional |
| Stock-Count 31 | [`SPEC-31-CLOSING-DAY-STOCK-COUNT.md`](./SPEC-31-CLOSING-DAY-STOCK-COUNT.md) | Backend | Backlog (série do dashboard; antes da 29) | O período da contagem: o dia que ela fecha, declarado no envio; CMV por período e relatório usam esse dia; a completa compara desde a completa anterior; a semana em aberto das perdas começa na última completa |
| Stock-Count 32 | [`SPEC-32-FRONT-CLOSING-DAY-STOCK-COUNT.md`](./SPEC-32-FRONT-CLOSING-DAY-STOCK-COUNT.md) | Frontend | Backlog (série do dashboard) | O período e a escolha do dia no envio e na validação; o período na conferência e no relatório; legenda do card de perdas |
| Stock-Count 30 | [`SPEC-30-FRONT-UNEXPLAINED-SHORTAGES-STOCK-COUNT.md`](./SPEC-30-FRONT-UNEXPLAINED-SHORTAGES-STOCK-COUNT.md) | Frontend | Backlog (série do dashboard) | Relatório da contagem: "Não explicado" só com as faltas, sobras à parte |

Planejamento: [acordo do dashboard](../../docs/dashboard/ACORDO.md) (decisões 2, 5, 6, 21, 22, 28, 35, 37, 54 e 63).
