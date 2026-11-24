# `stock-count` — Contagens de estoque

Índice das specs do módulo. O planejamento está no [acordo](../../docs/stock-count/ACORDO.md) (decisões 1 a 33, fechado em 2026-11-24) e a visão geral no [README do módulo](../../docs/stock-count/README.md). **As sete specs de backend foram escritas e aprovadas pelo usuário em 2026-11-24** (com o teto dos motivos em 500 caracteres). As de frontend (Stock-Count 07 a 12 e Transactions 19) só são escritas depois da sessão de Figma. A ordem abaixo é a proposta da §5 do acordo.

## Mapa

| Ordem | Spec | Módulo | Camada | Situação | Decisões do acordo |
|-------|------|--------|--------|----------|--------------------|
| 1 | [Stock-Count 01 — Fundação](./SPEC-01-FOUNDATION-STOCK-COUNT.md) | `stock-count` | Backend | Backlog (escrita em 2026-11-24) | 18, 9, 13 |
| 2 | [Inventory 27 — Leituras para contagens](../inventory/SPEC-27-STOCK-COUNT-READS-INVENTORY.md) | `inventory` | Backend | Backlog (escrita em 2026-11-24) | 6 |
| 3 | [Stock-Count 02 — Grupos](./SPEC-02-GROUPS-STOCK-COUNT.md) | `stock-count` | Backend | Backlog (escrita em 2026-11-24) | 15, 16 |
| 4 | [Stock-Count 03 — Rotinas, agenda e Visão Geral](./SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md) | `stock-count` | Backend | Backlog (escrita em 2026-11-24) | 9, 10, 11, 19, 20, 32 |
| 5 | [Stock-Count 04 — Execução](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md) | `stock-count` | Backend | Backlog (escrita em 2026-11-24) | 12, 22, 24, 25, 33 |
| 6 | [Stock-Count 05 — Medição](./SPEC-05-MEASUREMENT-STOCK-COUNT.md) | `stock-count` | Backend | Backlog (escrita em 2026-11-24) | 5, 6, 26, 27, 28 |
| 7 | [Stock-Count 06 — Conferência, recontagem e validação](./SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) | `stock-count` | Backend | Backlog (escrita em 2026-11-24) | 7, 8, 29, 30, 31 |
| 8 | Transactions 19 — Atalho "Ajustar estoque" | `transactions` | Frontend | A escrever | 3, 14 |
| 9 | Stock-Count 07 — Base da feature e Visão Geral | `stock-count` | Frontend | A escrever | 13, 32 |
| 10 | Stock-Count 08 — Grupos | `stock-count` | Frontend | A escrever | 15, 16 |
| 11 | Stock-Count 09 — Rotina e contagem avulsa | `stock-count` | Frontend | A escrever | 19, 22 |
| 12 | Stock-Count 10 — Progresso e medição | `stock-count` | Frontend | A escrever | 8, 26, 27 |
| 13 | Stock-Count 11 — Conferência, recontagem e validação | `stock-count` | Frontend | A escrever | 4, 7, 8, 29, 30 |
| 14 | Stock-Count 12 — Resultado, histórico e corretiva | `stock-count` | Frontend | A escrever | 14, 31, 32 |

## Dependências

```mermaid
flowchart LR
    SC01[SC 01 Fundação] --> SC02[SC 02 Grupos] --> SC03[SC 03 Rotinas e agenda] --> SC04[SC 04 Execução] --> SC05[SC 05 Medição] --> SC06[SC 06 Conferência]
    INV27[Inventory 27 Marcador] --> SC05
    SC03 --> SC07[SC 07 Visão Geral]
    SC07 --> SC08[SC 08 Grupos] --> SC09[SC 09 Rotina e avulsa] --> SC10[SC 10 Medição] --> SC11[SC 11 Conferência] --> SC12[SC 12 Resultado]
    SC06 --> SC11
    TX19[Transactions 19 Atalho] --> SC12
```

## Referências

- [Acordo](../../docs/stock-count/ACORDO.md): decisões, endpoints, erros e a lista de telas para o Figma (§3.1).
- [Proposta funcional v2](../../docs/stock-count/anexos/RistoApp_Contagens_Proposta_Funcional_v2.md): material de origem; os cenários T01 a T32 e o que mudou estão na §6.2 do acordo.
- Roteiro de implementação (`ROTEIRO-IMPLEMENTACAO.md`) e verificação final: seguram até as specs de frontend, depois do Figma (decisão do usuário em 2026-11-24).
