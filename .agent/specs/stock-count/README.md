# `stock-count` — Contagens de estoque

Índice das specs do módulo. O planejamento está no [acordo](../../docs/stock-count/ACORDO.md) (decisões 1 a 33, fechado em 2026-11-24) e a visão geral no [README do módulo](../../docs/stock-count/README.md). **As sete specs de backend** foram escritas e aprovadas em 2026-11-24 (motivos com até 500 caracteres) e receberam a **Revisão 1** em 2026-11-25, com o que o design aprovado pediu ([`REVISOES-DAS-SPECS.md`](../../docs/stock-count/figma/REVISOES-DAS-SPECS.md)). As **oito de frontend** (Stock-Count 07 a 12, UI 17 e Transactions 19) foram escritas em 2026-11-25 a partir dos frames aprovados ([`LINKS.md`](../../docs/stock-count/figma/LINKS.md)) e aguardam a aprovação do usuário. A ordem de implementação, os pontos de atenção de cada passo e a verificação final estão no [roteiro](./ROTEIRO-IMPLEMENTACAO.md) (escrito em 2026-11-25, aguardando a revisão do usuário).

## Mapa

| Ordem | Spec | Módulo | Camada | Situação | Decisões do acordo |
|-------|------|--------|--------|----------|--------------------|
| 1 | [Stock-Count 01 — Fundação](./completed/SPEC-01-FOUNDATION-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-11-25) | 9, 13, 18, 33, 34 |
| 2 | [Inventory 27 — Leituras para contagens](../inventory/completed/SPEC-27-STOCK-COUNT-READS-INVENTORY.md) | `inventory` | Backend | Concluída (2026-11-25) | 6 |
| 3 | [Stock-Count 02 — Grupos](./completed/SPEC-02-GROUPS-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-11-25) | 15, 16, 36 |
| 4 | [Stock-Count 03 — Rotinas, agenda e Visão Geral](./completed/SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-11-25) | 9, 10, 11, 19, 20, 32, 35, 37 |
| 5 | [Stock-Count 04 — Execução](./completed/SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-11-25) | 12, 22, 24, 25, 33 |
| 6 | [Stock-Count 05 — Medição](./completed/SPEC-05-MEASUREMENT-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-11-25) | 5, 6, 26, 27, 28 |
| 7 | [Stock-Count 06 — Conferência, recontagem e validação](./completed/SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-11-25) | 7, 8, 13, 29, 30, 31, 34 |
| 8 | [UI 17 — Componentes base das telas de contagem](../components/completed/SPEC-17-COUNT-BASE-COMPONENTS-UI.md) | `components` | Frontend | Concluída | 19, 32 |
| 9 | [Transactions 19 — Atalho "Ajustar estoque"](../transactions/completed/SPEC-19-FRONT-ADJUSTMENT-LINK-TRANSACTIONS.md) | `transactions` | Frontend | Concluída | 3, 14 |
| 10 | [Stock-Count 07 — Base da feature e Visão Geral](./completed/SPEC-07-FRONT-BASE-OVERVIEW-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-11-25) | 13, 32 |
| 11 | [Stock-Count 08 — Grupos](./completed/SPEC-08-FRONT-GROUPS-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-11-26) | 15, 16, 36 |
| 12 | [Stock-Count 09 — Rotinas e contagem avulsa](./completed/SPEC-09-FRONT-ROUTINES-AD-HOC-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-11-26) | 9, 11, 17, 19, 22, 35, 37 |
| 13 | [Stock-Count 10 — Progresso e medição](./completed/SPEC-10-FRONT-PROGRESS-MEASUREMENT-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-11-26) | 8, 12, 21, 26, 27, 28 |
| 14 | [Stock-Count 11 — Conferência, recontagem e validação](./completed/SPEC-11-FRONT-REVIEW-VALIDATION-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-11-26) | 4, 6, 7, 24, 29, 30, 34 |
| 15 | [Stock-Count 12 — Resultado, histórico e contagem corretiva](./completed/SPEC-12-FRONT-RESULT-HISTORY-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-11-26) | 3, 7, 13, 14, 31, 33 |
| 16 | [Stock-Count 13 — Responsivo das telas de contagem](./completed/SPEC-13-FRONT-RESPONSIVE-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-11-26) | 13 (anotações dos frames 13, 20 e 26) |
| 17 | [Stock-Count 14 — Correções do usuário nas telas de contagem](./completed/SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md) | `stock-count` (com a ponte em `shared/` e o host em `movements`) | Frontend e backend do módulo | Concluída (2026-11-26) | 1, 3, 5, 13, 14, 17, 29, 32, 33, 35 (revisões de 3 e 14) |

## Dependências

```mermaid
flowchart LR
    SC01[SC 01 Fundação] --> SC02[SC 02 Grupos] --> SC03[SC 03 Rotinas e agenda] --> SC04[SC 04 Execução] --> SC05[SC 05 Medição] --> SC06[SC 06 Conferência]
    INV27[Inventory 27 Leituras] --> SC02
    INV27 --> SC04
    INV27 --> SC05
    SC03 --> SC07[SC 07 Visão Geral]
    SC04 --> SC07
    UI17[UI 17 Componentes] --> SC09
    SC07 --> SC08[SC 08 Grupos] --> SC09[SC 09 Rotinas e avulsa] --> SC10[SC 10 Progresso e medição] --> SC11[SC 11 Conferência] --> SC12[SC 12 Resultado]
    SC06 --> SC11
    UI17 --> SC10
    TX19[Transactions 19 Atalho] --> SC12
    SC12 --> SC13[SC 13 Responsivo]
    SC13 --> SC14[SC 14 Correções do usuário]
```

## Referências

- [Acordo](../../docs/stock-count/ACORDO.md): decisões, endpoints, erros e a lista de telas para o Figma (§3.1).
- [Proposta funcional v2](../../docs/stock-count/anexos/RistoApp_Contagens_Proposta_Funcional_v2.md): material de origem; os cenários T01 a T32 e o que mudou estão na §6.2 do acordo.
- [Roteiro de implementação](./ROTEIRO-IMPLEMENTACAO.md): ordem dos 15 passos, o que conferir em cada um e a verificação final ponta a ponta (V1 a V16).

## Série da baixa por contagem (planejada)

[Acordo da contagem e da etiqueta](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) (decisões 81 a 141, fechado em 2026-11-30) e [ADR-002](../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md). A ordem das 29 specs está na §5 do acordo. A [Inventory 28](../inventory/completed/SPEC-28-COUNT-LEDGER-INVENTORY.md) foi reescrita em 2026-12-01. As Stock-Count 16, 17, 18 e 23 foram escritas e concluídas em 2026-12-02; e as de frontend foram escritas em 2026-12-03 e aguardam a revisão do usuário.

| Spec | Camada | Situação | Decisões |
|------|--------|----------|----------|
| [Stock-Count 15 — Marco por insumo, etiquetas e peso do pote](./completed/SPEC-15-MARKER-LABELS-STOCK-COUNT.md) | Backend | Concluída (2026-12-01) | 100, 108, 110 a 112, 120, 128 |
| [Stock-Count 25 — Rotina com "Todos os insumos"](./completed/SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) | Backend | Concluída (2026-12-01) | 115, 136 |
| [Stock-Count 27 — Perdas declaradas vistas pela contagem](./completed/SPEC-27-DECLARED-LOSSES-VIEW-STOCK-COUNT.md) | Backend | Concluída (2026-12-03) | 105 a 107, 116, 138 |
| [Stock-Count 16 — Pendências e "Validar e baixar"](./completed/SPEC-16-VALIDATE-AND-WRITE-OFF-STOCK-COUNT.md) | Backend | Concluída (2026-12-02) | 109, 111 a 115, 119 a 121, 128; da baixa, 49 a 53 |
| [Stock-Count 17 — Estorno da contagem](./completed/SPEC-17-REVERSE-STOCK-COUNT.md) | Backend | Concluída (2026-12-02) | 114, 129, 130; da baixa, 56 a 58 |
| [Stock-Count 18 — Relatório da contagem e CMV da semana](./completed/SPEC-18-REPORT-WEEK-CMV-STOCK-COUNT.md) | Backend | Concluída (2026-12-02) | 85, 115 a 119, 128, R19; da baixa, 59 a 62, 72, 73, 75 |
| [Stock-Count 23 — CMV por período](./completed/SPEC-23-PERIOD-CMV-STOCK-COUNT.md) | Backend | Concluída (2026-12-02) | 130 a 135 |
| [Stock-Count 28 — Potes pesados, faturamento da semana e decisões da validação na trilha](./completed/SPEC-28-POTS-REVENUE-EVENTS-STOCK-COUNT.md) | Backend | Concluída (2026-12-03) | 112, 115, 117, 120, 135; da baixa, 49 e 62 |
| [Stock-Count 26 — Rotina com "Todos os insumos" (tela)](./completed/SPEC-26-FRONT-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) | Frontend | Concluída (2026-12-04) | 115, 136 |
| [Stock-Count 19 — Medição com etiquetas e conferência com pendências (telas)](./completed/SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md) | Frontend | Concluída (2026-12-04) | 108 a 115, 119, 120 |
| [Stock-Count 20 — Resultado e estorno da contagem (telas)](./completed/SPEC-20-FRONT-RESULT-REVERSAL-STOCK-COUNT.md) | Frontend | Concluída (2026-12-04) | 114, 129; da baixa, 56 a 58 |
| [Stock-Count 21 — Relatório da contagem e CMV da semana (tela)](./completed/SPEC-21-FRONT-REPORT-STOCK-COUNT.md) | Frontend | Concluída (2026-12-04) | 116 a 119, 128; da baixa, 59 a 62, 72, 73, 75 |
| [Stock-Count 24 — CMV por período (tela)](./completed/SPEC-24-FRONT-PERIOD-CMV-STOCK-COUNT.md) | Frontend | Concluída (2026-12-04) | 131 a 135 |
| [Stock-Count 22 — Fim da reserva e da separação (código, tabelas e docs)](./completed/SPEC-22-REMOVE-RESERVATION-SEPARATION-STOCK-COUNT.md) | Backend + migração (ajuste no frontend) | Concluída (2026-12-04) | 88, 101 |

**Onde cada caso da simulação (§3.2 do acordo) vira teste:**

| Spec | Casos |
|------|-------|
| Inventory 28 | C15, C16, C24, C25 e C29 (a parte do livro) |
| Inventory 29 | C10 (data do recebimento) |
| Inventory 30 | C13, C17, C21, C23 |
| Production 20 | C12 (perda declarada), C18, C19 |
| Stock-Count 16 | C2, C9, C10, C11, C14, C15, C16, C22 |
| Stock-Count 17 | C24, C25 |
| Stock-Count 18 | C1 a C9, C12, C14, C20, C26 |
| Stock-Count 23 | C27 a C31 |

## Série do dashboard

Planejamento: [acordo do dashboard](../../docs/dashboard/ACORDO.md) (decisões 2, 5, 6, 21, 22, 28, 35, 37, 54 e 63 a 67 e 72).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Stock-Count 33 | [`SPEC-33-DASHBOARD-CYCLES-CONTRACT-STOCK-COUNT.md`](./SPEC-33-DASHBOARD-CYCLES-CONTRACT-STOCK-COUNT.md) | Backend | Backlog (reescrita em 2026-12-07) | `stock_count/public.py` com o CMV por período, o relatório da última contagem validada, as janelas entre cortes, as pendências e as constantes do dia operacional |
| Stock-Count 31 | [`SPEC-31-CLOSING-DAY-STOCK-COUNT.md`](./completed/SPEC-31-CLOSING-DAY-STOCK-COUNT.md) | Backend | Concluída (2026-12-05) | O período da contagem: o dia que ela fecha, declarado no envio; CMV por período e relatório usam esse dia; a completa compara desde a completa anterior; a semana em aberto das perdas começa na última completa |
| Stock-Count 32 | [`SPEC-32-FRONT-CLOSING-DAY-STOCK-COUNT.md`](./completed/SPEC-32-FRONT-CLOSING-DAY-STOCK-COUNT.md) | Frontend | Concluída (2026-12-05) | O período e a escolha do dia no envio e na validação; o período na conferência e no relatório; legenda do card de perdas |
| Stock-Count 30 | [`SPEC-30-FRONT-UNEXPLAINED-SHORTAGES-STOCK-COUNT.md`](./completed/SPEC-30-FRONT-UNEXPLAINED-SHORTAGES-STOCK-COUNT.md) | Frontend | Concluída (2026-12-05) | Relatório da contagem: "Não explicado" só com as faltas, sobras à parte |
