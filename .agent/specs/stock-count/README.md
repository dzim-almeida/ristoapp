# `stock-count` — Contagens de estoque

Índice das specs do módulo. O planejamento está no [acordo](../../docs/stock-count/ACORDO.md) (decisões 1 a 33, fechado em 2026-11-24), no [acordo da contagem e da etiqueta](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) (decisões 81 a 178) e no [funcionamento](../../docs/stock-count/COMO-FUNCIONA.md). A visão geral está no [README do módulo](../../docs/stock-count/README.md). As specs 01 a 34 estão concluídas (em `completed/`): a primeira série (01 a 14, UI 17 e Transactions 19), a baixa pela contagem e pela etiqueta (15 a 28), os ciclos de fechamento (29 a 32) e o cartão "CMV do ciclo" com os anéis (33 e 34, na seção "Série do cartão" abaixo). As pendências estão no [SUMMARY](../../docs/stock-count/SUMMARY.md). O roteiro da primeira série está no [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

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
- Proposta funcional v2 (removida do repositório em 2026-12-21 com `docs/stock-count/archive/`): material de origem; os cenários T01 a T32 e o que mudou estão na §6.2 do acordo.
- [Roteiro de implementação](./ROTEIRO-IMPLEMENTACAO.md): ordem dos 15 passos, o que conferir em cada um e a verificação final ponta a ponta (V1 a V16).

## Série da baixa por contagem (concluída)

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

## Série do cartão "CMV do ciclo" com os anéis (concluída)

O usuário pediu em 2026-12-13 o redesenho do cartão "CMV do ciclo" do relatório da contagem, pelo frame G01i-1 novo (`2064:1373`). Também decidiu que **todos os dados do cartão vêm do backend** (Q1-B). Por isso a série tem duas specs: a de backend acrescenta campos ao ciclo, e a de tela só desenha. Branch: uma para as duas, com um commit por spec (`AGENT.md` §7).

| Ordem | Spec | Módulo | Camada | Situação | Decisões | Depende de |
|-------|------|--------|--------|----------|----------|------------|
| 1 | [Stock-Count 33 — Estoque do ciclo e composição do CMV no contrato do ciclo](./completed/SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-12-13) | 85, 117, 146, 147 | Stock-Count 30 (concluída) |
| 2 | [Stock-Count 34 — Cartão "CMV do ciclo" com os anéis do estoque e da composição (tela)](./completed/SPEC-34-FRONT-CYCLE-CMV-RINGS-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-12-13) | 85, 117, 146, 147 | 1; Stock-Count 32 (concluída) |

**Contrato (aditivo, aprovado pelo usuário em 2026-12-13):** `CycleOut` ganha `stock_value`, `stock_cmv_percent` e `composition` (`unexplained`, `production`, `adjustments`, `losses`, `others`, `surpluses`). Esses campos aparecem em `GET /stock-count/cmv`, `GET /stock-count/cmv/cycles/{execution_id}` e no `cycle` de `GET /stock-count/executions/{id}/report` (Stock-Count 33 §4).

**Respostas do usuário (2026-12-13; Stock-Count 34 §13):**
- **Q1, B:** todos os dados vêm do backend.
- **Q2, A:** "Outros" é fatia; as sobras e as partes negativas ficam abaixo de um divisor, com "−".
- **Q3, A:** "CMV total" só no bloco da equação.
- **Q4, A:** a linha-ponte sai.
- **Q5, A:** o fundo das compras fica só sobre o Estoque final.

## Série dos ciclos de fechamento (ADR-003, concluída)

[ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md), aceita em 2026-12-06 e implementada pelas specs 29 a 32, e as decisões 142 a 167 do [acordo](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) (Revisão 7). Base de cálculo: planejamento do CMV §3 a §16. **15 specs escritas em 2026-12-06 e concluídas em 2026-12-06 e 2026-12-07** (ver a tabela). Branch: `feat/count-and-label` (166), um commit por spec, junção com a `develop` no fim.

### Ordem de execução

As de backend primeiro. As de frontend esperam a **rodada de design** da série (skill `series` §2, fase 3): elas já trazem o contrato e o comportamento, e o Inventário do Figma fica pendente até os frames novos.

| Ordem | Spec | Módulo | Camada | Situação | Decisões | Depende de |
|-------|------|--------|--------|----------|----------|------------|
| 1 | [Inventory 37 — Data do estorno em ciclo fechado e leituras por ciclo](../inventory/completed/SPEC-37-CYCLE-DATES-READS-INVENTORY.md) | `inventory` | Backend | Concluída (2026-12-06) | 145, 148, 149 | — |
| 2 | [Stock-Count 29 — Fechamento de ciclo e contagem tardia](./completed/SPEC-29-CLOSING-CYCLES-STOCK-COUNT.md) | `stock-count` | Backend + migração | Concluída (2026-12-06) | 142 a 145, 150, D7 | 1 |
| 3 | [Inventory 39 — Perda no livro e o app do cozinheiro só consulta](../inventory/completed/SPEC-39-LOSSES-IN-LEDGER-INVENTORY.md) | `inventory` | Backend + migração | Concluída (2026-12-06) | 149, 158 a 163 | 1 |
| 4 | [Stock-Count 30 — CMV por ciclo fechado e relatório sem vendas](./completed/SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-12-07) | 146 a 148, 164, 167 | 1, 2, 3 |
| 5 | [Inventory 38 — Leitura como baixa total e estorno da leitura](../inventory/completed/SPEC-38-LABEL-READING-TOTAL-INVENTORY.md) | `inventory` | Backend | Concluída (2026-12-06) | 151 a 153, 159 | 1, 3 |
| 6 | [Stock-Count 31 — Etiqueta não lida, pote irregular e etiqueta usada achada](./completed/SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md) | `stock-count` | Backend + migração | Concluída (2026-12-07) | 153 a 155 | 2, 5 |
| 7 | [Production 22 — Check "etiqueta lida", sem leitura na OP, perda no livro](../production/completed/SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md) | `production` | Backend + migração | Concluída (2026-12-07) | 156 a 159 | 3, 5 |
| 8 | [Inventory 40 — Saída, Perda e Ajuste manuais de volta](../inventory/completed/SPEC-40-MANUAL-MOVEMENTS-BACK-INVENTORY.md) | `inventory` | Backend | Concluída (2026-12-06) | 149, 152, 164 | 1, 3 |
| 9 | [Operational 12 — Perda pelo lote no aparelho e PIN em toda gravação](../operational/completed/SPEC-12-DEVICE-LOSSES-PIN-OPERATIONAL.md) | `operational` | Backend | Concluída (2026-12-07) | 159 a 163 | 3, 5, 7 |
| — | **Rodada de design** (sessão separada, skill `series`) | — | Figma | Concluída (rodadas 1 a 5 aprovadas, Stock-Count 32, Revisão 2) | 142 a 165 | 1 a 9 |
| 10 | [Inventory 41 — Estoque do cozinheiro e leitura no app (tela)](../inventory/completed/SPEC-41-FRONT-COOK-STOCK-READING-INVENTORY.md) | `inventory` | Frontend | Concluída (2026-12-07) | 151, 152, 159 | 3, 5 |
| 11 | [Inventory 42 — Leitor só QR, código digitado só para o admin (tela)](../inventory/completed/SPEC-42-FRONT-QR-ONLY-TYPED-ADMIN-INVENTORY.md) | `inventory` | Frontend | Concluída (2026-12-07), com pendências | 165 | 10 |
| 12 | [Production 23 — OP, perda pelo lote, descarte e estorno da leitura (telas)](../production/completed/SPEC-23-FRONT-LABEL-CHECK-LOT-LOSSES-PRODUCTION.md) | `production` | Frontend | Concluída (2026-12-07); navegador não verificado | 151, 152, 156 a 163 | 3, 5, 7, 9 |
| 13 | [Transactions 21 — Movimentações do admin de volta (tela)](../transactions/completed/SPEC-21-FRONT-MANUAL-MOVEMENTS-BACK-TRANSACTIONS.md) | `transactions` | Frontend | Concluída (2026-12-07; navegador não verificado) | 149, 159, 164 | 3, 4, 8, 10, 12 |
| 14 | [Operational 13 — Aparelho: Insumos, perda pela linha e menu (telas)](../operational/completed/SPEC-13-FRONT-DEVICE-ITEMS-LOSS-OPERATIONAL.md) | `operational` | Frontend | Concluída (2026-12-07), sem frames aprovados (autorização do usuário) | 151, 159 a 161 | 9, 11, 12, 13 |
| 15 | [Stock-Count 32 — Fechamento, conferência e CMV por ciclo (telas)](./completed/SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-12-07), parcial: CMV e relatório (blocos 3 e 4) ficam para depois (Revisão 3) | 142 a 148, 153 a 155 | 2, 4, 6, 11 |

As decisões 166 (branch) e 167 (`hypothesis` só nos testes, entra na Stock-Count 30) são de processo.

```mermaid
flowchart LR
    I37[Inventory 37] --> SC29[SC 29 Fechamento]
    I37 --> I39[Inventory 39 Perdas]
    SC29 --> SC30[SC 30 CMV por ciclo]
    I39 --> SC30
    I37 --> I38[Inventory 38 Leitura total]
    I39 --> I38
    SC29 --> SC31[SC 31 Etiquetas e potes]
    I38 --> SC31
    I38 --> P22[Production 22]
    I39 --> P22
    I39 --> I40[Inventory 40 Movimentações]
    P22 --> O12[Operational 12]
    I38 --> O12
    O12 --> D{{Rodada de design}}
    SC30 --> D
    SC31 --> D
    I40 --> D
    D --> I41[Inventory 41] --> I42[Inventory 42]
    D --> P23[Production 23]
    I41 --> T21[Transactions 21]
    P23 --> T21
    I42 --> O13[Operational 13]
    P23 --> O13
    T21 --> O13
    I42 --> SC32[SC 32]
    D --> SC32
```

### Endpoints da série

Prefixo `/api/v1`. Passos e verificação final no [roteiro](./ROTEIRO-IMPLEMENTACAO.md#7-série-dos-ciclos-de-fechamento-adr-003).

| Método e rota | Papéis | Spec (seção) |
|---------------|--------|--------------|
| `POST /stock-count/executions/{id}/late-counts` (nova) | admin | Stock-Count 29 §4 e §6.5 |
| `POST /stock-count/executions/preview` (`closing`) | admin, estoquista | Stock-Count 29 §4 e §6.2 |
| `POST /stock-count/executions` e `POST /stock-count/routines/{id}/occurrences` (fechamento, `CLOSING_ALREADY_OPEN`) | admin, estoquista | Stock-Count 29 §4 e §6.3 |
| `GET /stock-count/executions/{id}/pendings` (campos novos) | admin | Stock-Count 29 §5; Stock-Count 31 §5 |
| `POST /stock-count/executions/{id}/validate` (tardia no corte do fechamento; não lidas e potes) | admin | Stock-Count 29 §6.6; Stock-Count 31 §6.5 |
| `GET /stock-count/executions/{id}/report` (`cycle`, sem vendas) | admin | Stock-Count 30 §6.7; Stock-Count 31 §6.6 |
| `GET /stock-count/cmv` (saída nova) | admin | Stock-Count 30 §4 e §6.4 |
| `GET /stock-count/cmv/cycles/{execution_id}` (nova) | admin | Stock-Count 30 §4 e §6.5 |
| `GET /stock-count/declared-losses` e `/summary` | removidas | Stock-Count 30 §6.8 |
| `POST /inventory/label-uses` (sem quantidade) | admin, estoquista | Inventory 38 §4, §6.1 e §6.2 |
| `POST /inventory/label-uses/{id}/reversal` (nova) | admin | Inventory 38 §4 e §6.3 |
| `POST /inventory/label-uses/{id}/return` e `/leftover` | removidas | Inventory 38 §4 |
| `POST /inventory/lots/{id}/losses` (nova) | admin, estoquista | Inventory 39 §4 e §6.3 |
| `POST /inventory/lots/{id}/discard` (com justificativa) e `/label-prints` | admin, estoquista | Inventory 39 §4, §6.4 e §6.7 |
| `POST`, `GET`, `PATCH`, `DELETE /inventory/declared-losses`; `GET /inventory/my-movements` | removidas | Inventory 39 §4 |
| `POST /inventory/movements` (Saída, Perda e Ajuste de volta) | admin, estoquista | Inventory 40 §4 e §6 |
| `POST /inventory/movements/{id}/reversal` (data da 148; novos tipos) | admin | Inventory 37 §6.1; Inventory 39 §6.5; Inventory 40 §6.4 |
| `POST /production/orders`, `/{id}/completion` (`labels_read`), `/{id}/cancellation` (perda no livro) | admin, estoquista | Production 22 §4 e §6 |
| `POST /production/orders/{id}/label-uses`; `GET /production/expiry-alerts`, `POST .../{use_id}/seen` | removidas | Production 22 §4 |
| `POST /operational/inventory/lots/{id}/losses` (nova) | aparelho, com PIN | Operational 12 §4 e §6.1 |
| `POST /operational/labels/batch` (só leituras, sem `order_id`) | aparelho, com PIN | Inventory 38 §3; Production 22 §6.2 |
| `POST /operational/inventory/lots/{id}/discard` (com justificativa) | aparelho, com PIN | Inventory 39 §3 |
| `GET /operational/inventory/kitchen-movements`; `PATCH /operational/inventory/declared-losses/{id}` e `POST .../cancellation` | removidas | Inventory 39 §3 |

### Regra das remoções entre módulos

Quando uma spec remove ou muda uma função pública, ela atualiza no mesmo commit os chamadores de outros módulos, listados em "Arquivos afetados" como "alterar (chamador)" ou "alterar (limpeza)". Assim a suíte fica verde a cada spec. O frontend do aparelho e da aba de perdas fica desatualizado entre o backend e a spec de tela dele, como na série anterior; o PR único só sai com tudo pronto.

### Onde cada caso vira teste

| Caso | Spec |
|------|------|
| Planejamento §12.1 (carne, parcial no meio) | Inventory 37 (caso 12) e Stock-Count 30 (caso 09) |
| Planejamento §12.2 (queijo, contagem tardia) | Stock-Count 29 (caso 14) e Stock-Count 30 (casos 10 e 11) |
| Planejamento §12.3 (dois itens) | Stock-Count 30 (caso 12) |
| **Custo médio da ADR-003 §3 (R$ 85,00 com parcial, R$ 91,00 sem)** | Stock-Count 30 (caso 13) |
| T1 a T4, T6 a T8 (propriedades, `hypothesis`) | Stock-Count 30 (casos 01 a 07) |
| T5, T9 a T12 | Stock-Count 30 (casos 14 a 17) e Stock-Count 29 (casos 13, 14, 17) |
| Q1A: qualquer contagem completa fecha o ciclo | Stock-Count 29 (casos 23 a 25) |
| Q2A: insumo que mudou desde a validação | Inventory 37 (caso 16) e Stock-Count 30 (casos 30 a 32) |
| Q4C: validação espera a classificação | Stock-Count 31 (casos 03 e 04) e Stock-Count 32 (casos 03 e 04) |
| Q8A: estoquista só com câmera; QR danificado com o admin | Inventory 42 (casos 02, 03, 04 e 06) |
| Estorno datado hoje (148) | Inventory 37 (casos 02 e 06), Inventory 38 (17), Inventory 39 (08), Inventory 40 (17) |
| Sem PIN não grava (161) | Operational 12 (casos 07 a 09) |

### Perguntas respondidas (2026-12-06)

Respostas do usuário de 2026-12-06, registradas no [acordo](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) (142, 154, 155 e 157) e na [ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) (§2.1, §2.2, §2.4, §2.5 e §8), e aplicadas nas specs. **Todas as perguntas estão respondidas.** Q8A e Q9A chegaram depois, pela sessão coordenadora, e ainda não estão escritas no acordo nem na ADR-003.

| # | Pergunta | Spec | Situação |
|---|----------|------|----------|
| Q1 | Fechamento = qual contagem, e em que dia? | Stock-Count 29 D1; Stock-Count 32 | **Respondida (Q1A):** qualquer contagem completa de todos os insumos ativos fecha o ciclo, em qualquer dia; a segunda é a rotina de referência. A prévia avisa (`closing`) |
| Q2 | Snapshot por fechamento: estrutura ou valores? | Stock-Count 30 D1; Inventory 37 §6.2 | **Respondida (Q2A):** grava a estrutura; os valores vêm do livro a cada consulta; o total de cada insumo é comparado com o da validação pelo `ledger_marker_end`, e o insumo que mudou marca o ciclo "revisado em" |
| Q3 | Limite do período do CMV | Stock-Count 30 D6 | **Respondida:** 366 dias (a ADR-003 §8 (2) foi corrigida; o 135 era erro) |
| Q4 | Etiqueta não lida sem classificação | Stock-Count 31 D1; Stock-Count 32 | **Respondida (Q4C, provisória):** a validação espera o validador classificar cada uma; revisa a 154. A sugestão aplicada sozinha (Q4A) fica para uma spec própria, abaixo |
| Q5 | "Devolver pela contagem" | Stock-Count 31 D4 | **Respondida (Q5A):** só para etiqueta que saiu por contagem ou descarte; leitura e perda se corrigem pelo estorno |
| Q6 | Leitura dentro da OP | Production 22 D1 | **Respondida (Q6A):** a leitura acontece só fora da OP; a OP só tem o check da 157 |
| Q7 | Saída manual e a rota | Inventory 40 D1, D2 e §6.0; Transactions 21 D1 | **Respondida (Q7A):** Saída, Perda e Ajuste voltam na mesma rota de antes (`POST /inventory/movements`, conferida no `7d4a6d0^`) |
| Q8 | O estoquista também lê etiquetas só pela câmera, inclusive na contagem? | Inventory 42 D1 e D3; Stock-Count 31 D7 | **Respondida (Q8A):** sim, como o cozinheiro; código digitado só com o admin. Consequência: etiqueta com QR danificado é resolvida pelo admin (assume a contagem e lê pelo código, ou classifica a não lida na validação) |
| Q9 | Aprovar as mudanças de contrato da API (rotas removidas, rotas e campos novos, saída nova de `GET /stock-count/cmv`; tabela "Endpoints da série") | §4 das Inventory 38, 39 e 40, Stock-Count 29, 30 e 31, Production 22 e Operational 12 | **Respondida (Q9A):** aprovadas todas, como estão nas specs |
| Q10 | Alterações em outros módulos | Inventory 38 e 39; Production 22; Stock-Count 30 | **Respondida (Q10A):** aprovadas as listadas em "Arquivos afetados" |

**Spec futura prevista (não escrita):** sugestão aplicada sozinha às etiquetas não lidas (Q4A), que troca a regra provisória da Q4C. Depende da Stock-Count 31 e da 32.

### Revisões pendentes após a Revisão 8 (2026-12-06)

> Registro da Revisão 8. A situação de cada spec está no cabeçalho dela e no [SUMMARY](../../docs/stock-count/SUMMARY.md).

Decisões D1 a D8 do [acordo, Revisão 8](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md#revisão-8--conferência-validação-e-estorno-da-leitura-2026-12-06). As concluídas (16, 19, 20 e Inventory 30) pedem revisão formal antes de qualquer mudança de código. As do backlog (31 e 32) são ajustadas antes da implementação.

**Revisões aplicadas em 2026-12-06 (só documento):** Stock-Count 16 (Revisão 4), 19 (Revisão 6) e 20 (Revisão 6); Inventory 30 (Revisão 5, sem impacto); Stock-Count 31 e 32 (Revisão 1 de cada, com o corpo ajustado). A 19 e a 32 também registram o grupo 3 da rodada 5 (1A, 2A e 3A). O que ficou pendente está nas próprias revisões e na tabela abaixo.

| Spec | Situação | O que muda (decisão) |
|------|----------|----------------------|
| Stock-Count 16 (validação e baixa) | Concluída | Pendência só para diferença positiva, com "Entrada na sobra" ou "Manter o estoque atual", sem motivo (D3). "Descartada" com WASTE, justificativa e lista unificada, sem PIN; sai a baixa automática como MISSING (D4). `read_reversals` e `password` em `ValidateRequest` (D5). Sem modal de movimentações (D6). `causes` segue no contrato, sem tela (D7). Textos "não encontrada" e "diferença" (D1, D2) |
| Stock-Count 19 (telas de medição e conferência) | Concluída | Textos "não encontrada" e "diferença" (D1, D2). Card de pendência com as opções de D3. Sem "Lançar a compra que faltou" (D6). "Estoque atual" no lugar de "Esperado" (D8) |
| Stock-Count 20 (resultado e estorno da contagem) | Concluída | Coluna Causa sai do Resultado (D7; revisa a R14). Rótulo "Estoque atual" (D8) |
| Inventory 30 (leitura, devolução e sobra) | Concluída | Verificar se o estorno da leitura pela validação (D5) muda a devolução ou a sobra desta spec. Sobra continua pelo custo médio (decisão 87; sem mudança de custo) |
| Stock-Count 31 (etiqueta não encontrada e validação) | Concluída (2026-12-07; `unread_labels` = "Saída sem leitura", `discards` = "Descartada", migração `c7e41a9b5d08`, ver a Revisão 2 da spec) | Classificação "Descartada" ou "Saída sem leitura", obrigatória antes de validar (Q4C; D4). Justificativa de 10 caracteres ou mais, sem PIN. Sem baixa automática como MISSING. Textos (D1, D2) |
| Stock-Count 32 (telas de fechamento e conferência) | Concluída (2026-12-07; ver as Revisões 1 a 17 da spec) | Textos (D1, D2). Sem Causa no Resultado (D7). Sem modal de movimentações (D6). "Estoque atual" (D8) |
| Contrato da API (Q11) | **Aprovado em 2026-12-06** (decisão 172) | `ValidateRequest` ganha `discards` (`portion_id`, `cause`, `reason`), `read_reversals` (`portion_id`) e `password`. Os detalhes do corpo para a "Saída sem leitura" (Q4C) e a "Manter o estoque atual" (D3) ficam na Stock-Count 31 (decisão 178) |
| Contrato da API, grupo 3 | **Aprovado em 2026-12-06** (decisão 172) | `closes_cycle` (bool) em `ExecutionListOut` (`stock_count/schemas/executions.py`), para o chip "Fecha o ciclo" (Stock-Count 32, Revisão 1); o front não deriva o chip (decisão 176) |

Riscos aceitos pelo usuário (D5 e D3): "Manter o estoque atual" sem evento próprio no histórico; estorno registrado no modal se perde se a página recarregar antes de validar. Nova migração só se pedido.

**Pendências de decisão de 2026-12-06 (todas resolvidas na Revisão 9 do acordo, decisões 168 a 178; nenhuma continua aberta):**

| # | Pendência | Resolvida em |
|---|-----------|--------------|
| 1 | Checagem de papel no backend para o código digitado (Q8A e 165): `GET /inventory/labels/by-code` e `POST /stock-count/executions/{id}/labels` com `code` aceitavam qualquer papel (a Inventory 42 D2 registrava "só a tela") | 168 (guarda de papel no backend) |
| 2 | Definição de "ativos" para o chip "Fecha o ciclo" e para o fechamento (regra 150); `list_countable_item_ids` traz os ativos e os inativos com saldo e decide `complete` (Stock-Count 16 §6.6) e `covers_all` (Stock-Count 29 §6.2) | 169 (ativos com inativos com saldo) |
| 3 | O registro do estorno precisa sobreviver a recarregar a página? | 170 (risco aceito) |
| 4 | A linha `waste` da "Descartada" pela validação muda o contrato público do `inventory` (`post_stock_count` só grava `count_*`; Stock-Count 31, Revisão 1, item 6) | 171 (linha WASTE pelo `inventory`); contratos (`ValidateRequest`, `closes_cycle`) → 172; commit `371d4d3` → 173 |
| 5 | Conflitos: "Devolver pela contagem" (155 e Stock-Count 31 D4 contra o F04n); `SURPLUS_WITHOUT_COST` contra a D6; fonte do chip (`kind` ou `closes_cycle`); texto do QR danificado (3A contra a Inventory 42 §11); a D3 ("Manter o estoque atual") pede mudança no backend da validação sem spec dona | 174 (devolução só para contagem e descarte); 175 (custo da sobra: opção desabilitada sem custo); 176 (`closes_cycle` do backend); 177 (texto do QR); 178 (Stock-Count 31 é a dona de "Manter") |

## Série dos grupos que contam no CMV (em planejamento)

Decisões 179 a 183 e leves L1 a L5 do [acordo dos grupos CMV](../../docs/stock-count/ACORDO-GRUPOS-CMV.md) (fechado em 2026-12-13, com a Revisão 1: os grupos são os do inventory). Perguntas das specs de backend respondidas pelo usuário em 2026-12-13. Sem fase de design: o usuário a dispensou, e as specs de frontend seguem os padrões das telas de hoje.

| Ordem | Spec | Módulo | Camada | Situação | Decisões |
|-------|------|--------|--------|----------|----------|
| 1 | [Inventory 50 — Opção "conta no CMV" no grupo de insumo](../inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md) | `inventory` | Backend | Concluída (2026-12-13) | 179, 182, L1, L2 |
| 2 | [Stock-Count 35 — Contagem completa pelos grupos CMV](./completed/SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-12-13) | 180, L3 |
| 3 | [Stock-Count 36 — Fechamento e CMV pela opção](./completed/SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-12-13) | 181, 183, L4, L5 |
| 4 | [Inventory 51 — Opção "conta no CMV" nas telas de grupos](../inventory/completed/SPEC-51-FRONT-GROUP-CMV-FLAG-INVENTORY.md) | `inventory` | Frontend | Concluída (2026-12-14) | 179, L2 |
| 5 | [Stock-Count 37 — Contagem completa ou parcial](./completed/SPEC-37-FRONT-COUNT-KIND-STOCK-COUNT.md) | `stock-count` | Frontend | Concluída (2026-12-14) | 180, L3 |
| 6 | [Stock-Count 38 — Contagem completa dividida pelos grupos de insumo](./completed/SPEC-38-CMV-COMPLETE-COUNT-BY-GROUP-STOCK-COUNT.md) | `stock-count` | Backend + migração | Concluída (2026-12-14) | 180 (revisa a D2 da 35) |

## Série de Compras, Onda 2 (em especificação)

Do [acordo de Compras](../../docs/purchasing/ACORDO.md) (decisões 4 e 19): o `stock_count` ganha o primeiro consumidor do `public.py`, o `purchasing`. O mapa da série, as dependências e as perguntas estão no [índice do `purchasing`](../purchasing/README.md#onda-2-compra-rascunho-insumos-importantes-e-recebimento).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Stock-Count 39 — Leitura pública do consumo por ciclo validado](./completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) | Backend | Concluída (2026-12-18) | `get_item_consumption` no `public.py`: consumo e dias por insumo nos últimos ciclos validados (parcial, estornado e "nunca contado" definidos); o "consumo real" do relatório passa a vir do mesmo cálculo |
| [Stock-Count 40 — Barra de ações nas telas de contagem](./completed/SPEC-40-FRONT-ACTION-BAR-STOCK-COUNT.md) | Frontend | Concluída (2026-12-19) | `BaseActionBar` nos formulários, na avulsa, na conferência e na progressão |
| [Stock-Count 41 — Próximo grupo na medição e "Categorias" vira "Grupos"](./completed/SPEC-41-FRONT-MEASURE-NEXT-GROUP-STOCK-COUNT.md) | Frontend | Concluída (2026-12-19) | "Próximo grupo" (primário) e "Voltar ao progresso" no fim da medição; seção "Grupos" na progressão |

### Ajuste de custo no CMV (série do acordo da unidade e do custo)

Do [acordo da unidade e do custo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) (decisões 3 e 9), depois da [Inventory 60](../inventory/completed/SPEC-60-COST-ADJUSTMENT-INVENTORY.md).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Stock-Count 42 — Ajuste de custo fora do CMV do ciclo](./completed/SPEC-42-COST-ADJUSTMENT-CMV-STOCK-COUNT.md) | Backend | Concluída (2026-12-22) | Parcela `cost_adjustments_value` no ciclo e no insumo; fora do consumo |
| [Stock-Count 43 — "Ajuste de custo" no cartão e na tabela do CMV](./completed/SPEC-43-FRONT-COST-ADJUSTMENT-CMV-STOCK-COUNT.md) | Frontend | Concluída (2026-12-22) | Bloco na equação, legenda no anel e coluna na tabela, só com ajuste |

### Série da troca de unidade

Do [acordo da unidade e do custo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md). Ordem e commits no [roteiro](../inventory/ROTEIRO-IMPLEMENTACAO-TROCA-DE-UNIDADE.md).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Stock-Count 44](./completed/SPEC-44-ITEM-REPLACEMENT-STOCK-COUNT.md) | Backend | Concluída (2026-12-23) | Grupos e contagem aberta passam para o insumo novo; CMV, consumo e relatório somam os dois |

## Série da remodelagem da contagem (ADR-004, implementada)

[Acordo da remodelagem](../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) (decisões 184 a 204) e [ADR-004](../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md). Ordem na §5 do acordo, sem fase de design (decisão 203). As dez specs estão concluídas. Branch: `feat/stock-count-remodel`, um commit por spec.

| Ordem | Spec | Camada | Situação | Decisões | Depende de |
|-------|------|--------|----------|----------|------------|
| 1 | [Stock-Count 49 — Nome da contagem, responsável por cartão e rotina arquivada (dados)](./completed/SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) | Backend + migração | Concluída (2026-12-21) | 184, 188, 189, 201, 202 | Stock-Count 38 (concluída) |
| 2 | [Stock-Count 50 — Cozinheiro no módulo, acesso por cartão e envio do cartão](./completed/SPEC-50-COOK-CARD-ACCESS-SUBMIT-STOCK-COUNT.md) | Backend | Concluída (2026-12-21) | 189, 190, 191, 192, 194, 200 | Stock-Count 49 |
| 3 | [Stock-Count 51 — Finalização pelo admin, corte na finalização, recontagem e reatribuição por cartão](./completed/SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) | Backend | Concluída (2026-12-21) | 189, 193, 195, 196, 204 | Stock-Count 50 |
| 4 | [Stock-Count 52 — "Nova Contagem" por grupo de insumo, com responsável em cada cartão](./completed/SPEC-52-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md) | Backend + migração | Concluída (2026-12-21) | 186, 187, 198, 199 | Stock-Count 51; [Inventory 65](../inventory/completed/SPEC-65-GROUP-COUNTABLE-READS-INVENTORY.md) |
| 5 | [Stock-Count 53 — Rotinas arquivadas e fora do produto; rotas de grupos de contagem removidas](./completed/SPEC-53-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md) | Backend + migração de dados | Concluída (2026-12-21) | 184, 185, 201 | Stock-Count 52 |
| 6 | [Stock-Count 54 — Visão Geral sem rotinas, nome da contagem nas telas e saída das telas de rotina e de grupos de contagem](./completed/SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) | Frontend | Concluída (2026-12-21) | 184, 185, 188 (exibição), 201, 202 | Stock-Count 53, 39 |
| 7 | [Stock-Count 55 — "Nova Contagem": nome, completa ou parcial por grupo de insumo ou por insumos, e responsável de cada cartão](./completed/SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md) | Frontend | Concluída (2026-12-21) | 186, 187, 188, 189, 198, 199, 202 | Stock-Count 54, 39, 42, 43 |
| 8 | [Stock-Count 56 — Progresso e medição por cartão: responsável, envio do cartão, finalização pelo admin e reatribuição](./completed/SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md) | Frontend | Concluída (2026-12-21) | 189, 191 a 194, 196, 197, 201, 204 | Stock-Count 55, 40, 41 |
| 9 | [Stock-Count 57 — Cozinheiro na contagem: "Minhas contagens" e o cartão sem valores](./completed/SPEC-57-FRONT-COOK-COUNT-CARD-STOCK-COUNT.md) | Frontend | Concluída (2026-12-21) | 190, 192, 194, 200 | Stock-Count 56, 40, 41 |
| 10 | [Stock-Count 58 — Conferência e resultado por cartão, recontagem por cartão e textos do corte na finalização](./completed/SPEC-58-FRONT-REVIEW-CARD-RECOUNT-HISTORY-STOCK-COUNT.md) | Frontend | Concluída (2026-12-21) | 195, 197, 201, 202, 204 | Stock-Count 56, 41, 44 |

## Série das vendas no CMV (specs aprovadas)

[Acordo](../../docs/sales/ACORDO-VENDAS-E-CMV.md) (decisões 205 a 228) e [ADR-003 de vendas](../../docs/sales/adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md). Escrita e aprovada pelo usuário em 2026-12-30. As nove specs, a ordem e a verificação final estão no [roteiro](../sales/ROTEIRO-IMPLEMENTACAO-VENDAS-E-CMV.md). Branch: `feat/sales-cmv`.

| Ordem | Spec | Camada | Situação | Decisões | Depende de |
|-------|------|--------|----------|----------|------------|
| 5 | [Stock-Count 59 — Último dia de vendas no fechamento](./completed/SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md) | Backend + migração | Concluída (2026-12-30) | 205, 207 a 211 | Sales 27 |
| 6 | [Stock-Count 60 — Vendas no CMV e no relatório, pela mesma data](./completed/SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) | Backend | Concluída (2026-12-30) | 206, 211, 218, 221, 222, 224 a 226 | Sales 28, Stock-Count 59 |
| 8 | [Stock-Count 61 — Dia de vendas, faturamento e CMV % nas telas](./completed/SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md) | Frontend | Concluída (2026-12-30) | 205 a 211, 218, 221, 222, 224 | Stock-Count 60, Sales 29 |
| 9 | [Stock-Count 62 — Religar as vendas](./completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) | Backend + docs | Concluída (2026-12-31) | 228 | todas |

**Da remodelagem de vendas** ([acordo](../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md), decisões 239 e 258; [roteiro](../sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md)), antes da 62:

| Ordem | Spec | Camada | Situação | Decisões | Depende de |
|-------|------|--------|----------|----------|------------|
| A3 | [Stock-Count 68 — Motivo "faturamento a confirmar"](./completed/SPEC-68-INCOMPLETE-REVENUE-REASON-STOCK-COUNT.md) | Backend | Concluída (2026-12-31) | 239 | Sales 31 |
| A5 | [Stock-Count 69 — Texto do motivo e nome da cobertura](./completed/SPEC-69-FRONT-REVENUE-LABELS-STOCK-COUNT.md) | Frontend | Concluída (2026-12-31) | 239, 258 | Stock-Count 68 |

**Correções da contagem** (pedidos do usuário):

| Spec | Camada | Situação | Depende de |
|------|--------|----------|------------|
| [Stock-Count 71 — Reabrir um grupo enviado](./completed/SPEC-71-REOPEN-CARD-STOCK-COUNT.md) | Backend + frontend + migração | Concluída (2026-12-31) | Stock-Count 50, 56, 57 |

| Método e rota | Papel | Spec |
|---------------|-------|------|
| `POST /stock-count/executions/{id}/submit` (corpo opcional) | admin | Stock-Count 59 §4.1 |
| `PATCH /stock-count/executions/{id}/sales-day` (nova) | admin | Stock-Count 59 §4.2 |
| `GET /stock-count/cmv`, `/cmv/cycles/{id}` e `/executions/{id}/report` (campos novos) | admin | Stock-Count 60 §4 |

## Remodelagem da contagem (implementada, em verificação)

Acordo [ACORDO-REMODELAGEM-CONTAGEM](../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) e [ADR-004](../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md). Specs de backend 49 a 53, Inventory 65 e de frontend 54 a 58, todas concluídas. Falta a verificação ponta a ponta no navegador; o PR único para a `develop` está aberto (PR 55). Ordem, sessões e verificação final no [roteiro](./ROTEIRO-REMODELAGEM.md).
Resumo dos objetivos de cada spec, em uma página: [RESUMO-OBJETIVOS](./RESUMO-OBJETIVOS.md).

## Melhorias de uso (2026-12-31)

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Stock-Count 63](./completed/SPEC-63-POT-DISCARD-STOCK-COUNT.md) | Backend e frontend | Concluída (2026-12-31) | Pote não encontrado pode ser descartado |
| [Stock-Count 64](./completed/SPEC-64-REVIEW-DRAFT-STOCK-COUNT.md) | Backend + migração | Concluída (2026-12-31) | Rascunho das decisões da conferência |
| [Stock-Count 65](./completed/SPEC-65-FRONT-REVIEW-DRAFT-STOCK-COUNT.md) | Frontend | Concluída (2026-12-31) | A conferência salva sozinha e restaura |
| [Stock-Count 66](./completed/SPEC-66-FRONT-LEAVE-GUARD-STOCK-COUNT.md) | Frontend | Concluída (2026-12-31) | Aviso ao sair com edição não salva (Conferência e Nova Contagem) |
| [Stock-Count 67](./completed/SPEC-67-FRONT-COUNT-REPORT-TABS-STOCK-COUNT.md) | Frontend | Concluída (2026-12-31) | Relatório da contagem com gráficos e a aba "Ciclo" |
| [Stock-Count 70](./completed/SPEC-70-FRONT-MEASURE-MODE-STOCK-COUNT.md) | Frontend | Concluída (2026-12-31) | Modo medição no celular: um insumo por vez, com teclado próprio |

## Série do Painel, lote 2

Leituras que o [Painel](../dashboard/README.md) precisa. Escritas e aprovadas pelo usuário em 2026-12-31. A ordem do lote está no índice do Painel.

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Stock-Count 73](./completed/SPEC-73-CLOSINGS-READ-STOCK-COUNT.md) | Backend | Concluída (2026-12-31) | Contagens completas, grupo gravado de cada insumo e dias de vendas do ciclo no `public.py` |
| [Stock-Count 74](./completed/SPEC-74-CMV-READING-STOCK-COUNT.md) | Backend | Concluída (2026-12-31) | CMV dos ciclos por insumo e por caminho, estoque contado e previsto pelas fichas |
| [Stock-Count 72](./completed/SPEC-72-NESTED-PRODUCTION-STOCK-COUNT.md) | Backend | Concluída (2026-12-31) | "Produção" sem o preparo usado em outro preparo. |
| [Stock-Count 62](./completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) | Backend + docs | Concluída (2026-12-31) | Última do lote: religa as vendas |
