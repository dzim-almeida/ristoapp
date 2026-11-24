# `stock-count` — Contagens de estoque

Índice das specs do módulo. O planejamento está no [acordo](../../docs/stock-count/ACORDO.md) (decisões 1 a 33, fechado em 2026-11-24) e a visão geral no [README do módulo](../../docs/stock-count/README.md). **Nenhuma spec foi escrita ainda:** a ordem abaixo é a proposta da §5 do acordo, e as specs são escritas uma a uma, com a skill `spec`, depois da sessão de Figma (as de frontend) ou logo após (as de backend).

## Mapa

| Ordem | Spec | Módulo | Camada | Situação | Decisões do acordo |
|-------|------|--------|--------|----------|--------------------|
| 1 | Stock-Count 01 — Fundação | `stock-count` | Backend | A escrever | 18, 9, 13 |
| 2 | Inventory 27 — Marcador do livro-razão | `inventory` | Backend | A escrever | 6 |
| 3 | Stock-Count 02 — Grupos | `stock-count` | Backend | A escrever | 15, 16 |
| 4 | Stock-Count 03 — Rotinas, agenda e Visão Geral | `stock-count` | Backend | A escrever | 9, 10, 11, 19, 20, 32 |
| 5 | Stock-Count 04 — Execução | `stock-count` | Backend | A escrever | 12, 22, 24, 25, 33 |
| 6 | Stock-Count 05 — Medição | `stock-count` | Backend | A escrever | 5, 6, 26, 27, 28 |
| 7 | Stock-Count 06 — Conferência, recontagem e validação | `stock-count` | Backend | A escrever | 7, 8, 29, 30, 31 |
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
- Roteiro de implementação (`ROTEIRO-IMPLEMENTACAO.md`) e verificação final: saem junto das specs.
