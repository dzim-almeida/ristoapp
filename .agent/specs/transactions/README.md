# Specs das Movimentações (`transactions`) — RistoApp

Índice das specs do motor de movimentações: entradas, saídas, perdas, ajustes e estornos sobre o livro-razão do `inventory`. As decisões numeradas estão no [acordo](../../docs/transactions/ACORDO.md); o funcionamento do módulo, no [documento do módulo](../../docs/transactions/README.md).

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela. As onze specs foram escritas em 2026-10-13, de uma vez, a pedido do usuário (em vez de uma por vez, skill `spec` §0), e aprovadas no mesmo dia, com o pedido de implementação da série; a ordem de implementação está no [roteiro](./ROTEIRO-IMPLEMENTACAO.md). O código do motor fica dentro do módulo `inventory` do backend e na feature `movements` do frontend (acordo, decisão 5).

---

## 1. Mapa das specs

A série cruza módulos: as specs de `auth`, `inventory` e `components` ficam na pasta do próprio módulo (acordo §5).

| Ordem | Spec | Arquivo | Camada | Situação | O que entrega |
|-------|------|---------|--------|----------|---------------|
| 1 | Auth 16 | [`SPEC-16-PASSWORD-CHECK-AUTH.md`](../auth/completed/SPEC-16-PASSWORD-CHECK-AUTH.md) | Backend | Concluída | Função pública que confere a senha do usuário |
| 2 | Inventory 09 | [`SPEC-09-SINGLE-VALUATION-INVENTORY.md`](../inventory/completed/SPEC-09-SINGLE-VALUATION-INVENTORY.md) | Backend | Concluída | Custo médio como único critério; `average_cost` e `last_purchase_cost` (ADR-001) |
| 3 | Inventory 10 | [`SPEC-10-FRONT-SINGLE-VALUATION-INVENTORY.md`](../inventory/completed/SPEC-10-FRONT-SINGLE-VALUATION-INVENTORY.md) | Frontend | Concluída | Telas do estoque sem regra de valoração; última compra como informação |
| 4 | Transactions 01 | [`SPEC-01-LEDGER-BALANCE-TRANSACTIONS.md`](./completed/SPEC-01-LEDGER-BALANCE-TRANSACTIONS.md) | Backend | Concluída | Colunas novas do livro-razão, `balance_after`, índices e migração das linhas existentes |
| 5 | Transactions 02 | [`SPEC-02-CREATE-MOVEMENT-TRANSACTIONS.md`](./completed/SPEC-02-CREATE-MOVEMENT-TRANSACTIONS.md) | Backend | Concluída | `POST /movements` |
| 6 | Transactions 03 | [`SPEC-03-HISTORY-SUMMARY-TRANSACTIONS.md`](./completed/SPEC-03-HISTORY-SUMMARY-TRANSACTIONS.md) | Backend | Concluída | `GET /movements` e `GET /movements/summary` |
| 7 | Transactions 04 | [`SPEC-04-REVERSAL-TRANSACTIONS.md`](./completed/SPEC-04-REVERSAL-TRANSACTIONS.md) | Backend | Concluída | `POST /movements/{movement_id}/reversal` |
| 8 | UI-06 | [`SPEC-06-DATE-RANGE-COMBOBOX-UI.md`](../components/completed/SPEC-06-DATE-RANGE-COMBOBOX-UI.md) | Frontend | Concluída | `BaseDateRangePicker` e `BaseCombobox` |
| 9 | Transactions 05 | [`SPEC-05-FRONT-MOVEMENTS-PAGE-TRANSACTIONS.md`](./completed/SPEC-05-FRONT-MOVEMENTS-PAGE-TRANSACTIONS.md) | Frontend | Concluída | Página `/movimentacoes` |
| 10 | Transactions 06 | [`SPEC-06-FRONT-MOVEMENT-DRAWER-TRANSACTIONS.md`](./completed/SPEC-06-FRONT-MOVEMENT-DRAWER-TRANSACTIONS.md) | Frontend | Concluída | Modal "Nova Movimentação" |
| 11 | Transactions 07 | [`SPEC-07-FRONT-REVERSAL-TRANSACTIONS.md`](./completed/SPEC-07-FRONT-REVERSAL-TRANSACTIONS.md) | Frontend | Concluída | Diálogo de estorno |
| 12 | Transactions 08 | [`SPEC-08-PACKAGE-ENTRY-TRANSACTIONS.md`](./completed/SPEC-08-PACKAGE-ENTRY-TRANSACTIONS.md) | Backend | Concluída | Entrada por fardo no `POST /movements` (decisão 41) |
| 13 | Transactions 09 | [`SPEC-09-FRONT-PACKAGE-ENTRY-TRANSACTIONS.md`](./completed/SPEC-09-FRONT-PACKAGE-ENTRY-TRANSACTIONS.md) | Frontend | Concluída | Bloco "Fardo / unidade" e equivalência no modal |
| 14 | Transactions 10 | [`SPEC-10-FRONT-FIGMA-REMODEL-TRANSACTIONS.md`](./completed/SPEC-10-FRONT-FIGMA-REMODEL-TRANSACTIONS.md) | Frontend | Concluída | Remodelação da página e do modal no padrão do Figma |
| — | Transactions 11 | [`SPEC-11-PRODUCTION-LEDGER-TRANSACTIONS.md`](./completed/SPEC-11-PRODUCTION-LEDGER-TRANSACTIONS.md) | Backend | Concluída | Lançamentos da ordem de produção: tipo `production_output`, origem e referência, estorno recusado (série do [`production`](../production/README.md)) |
| — | Transactions 12 | [`SPEC-12-FRONT-PRODUCTION-LEDGER-TRANSACTIONS.md`](./completed/SPEC-12-FRONT-PRODUCTION-LEDGER-TRANSACTIONS.md) | Frontend | Concluída | Movimentações com a produção: tipo novo, código da OP, origem, estorno indisponível, livre no modal (série do [`production`](../production/README.md)) |
| — | Transactions 13 | [`SPEC-13-LOT-MOVEMENTS-TRANSACTIONS.md`](./completed/SPEC-13-LOT-MOVEMENTS-TRANSACTIONS.md) | Backend | Concluída (2026-11-05) | Lote opcional na Saída e no Ajuste positivo, lotes no `MovementOut` (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |
| — | Transactions 14 | [`SPEC-14-FRONT-LOT-MOVEMENTS-TRANSACTIONS.md`](./completed/SPEC-14-FRONT-LOT-MOVEMENTS-TRANSACTIONS.md) | Frontend | Concluída (2026-11-06) | Lote no modal, "Consumo em OP" e lotes no histórico (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |


### Série do `operational` (planejada)

Specs deste módulo na série do Modo Operacional ([acordo](../../docs/operational/ACORDO.md) revisado em 2026-11-13). Ordem da série inteira no [roteiro do `operational`](../operational/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Transactions 15 | [`SPEC-15-DEVICE-ID-LEDGER-TRANSACTIONS.md`](./completed/SPEC-15-DEVICE-ID-LEDGER-TRANSACTIONS.md) | Backend | Concluída | `device_id` no livro-razão e na auditoria (revoga a decisão 15) |

### Série do `sales` (planejada)

Specs deste módulo na série de Vendas e baixa de estoque ([acordo](../../docs/sales/ACORDO.md), [roteiro](../sales/ROTEIRO-IMPLEMENTACAO.md)). Escritas em 2026-11-18, em backlog.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Transactions 16 | [`SPEC-16-SALE-TYPE-ORIGIN-TRANSACTIONS.md`](./completed/SPEC-16-SALE-TYPE-ORIGIN-TRANSACTIONS.md) | Backend | Concluída | Tipo `sale_consumption` e origem `sales` no livro-razão, migração, estorno de linha de venda recusado com mensagem própria |
| Transactions 17 | [`SPEC-17-FRONT-SALE-MOVEMENTS-TRANSACTIONS.md`](./completed/SPEC-17-FRONT-SALE-MOVEMENTS-TRANSACTIONS.md) | Frontend | Concluída | Movimentações com "Consumo por venda", origem `sales`, filtros e nota no painel |
| Transactions 18 | [`SPEC-18-SALE-POSTING-REVERSAL-TRANSACTIONS.md`](./completed/SPEC-18-SALE-POSTING-REVERSAL-TRANSACTIONS.md) | Backend | Concluída | Estorno do lançamento de vendas inteiro: uma linha de estorno por linha, mesmos lotes, custo médio refeito |
| Transactions 19 | [`SPEC-19-FRONT-ADJUSTMENT-LINK-TRANSACTIONS.md`](./completed/SPEC-19-FRONT-ADJUSTMENT-LINK-TRANSACTIONS.md) | Frontend | Concluída | Atalho `?novo=ajuste&insumo&sentido&quantidade&motivo`: o painel de Movimentações abre com o ajuste preenchido (resultado da contagem, série `stock-count`) |
| Transactions 20 | [`SPEC-20-FRONT-RECEIPT-DECLARED-LOSSES-TRANSACTIONS.md`](./completed/SPEC-20-FRONT-RECEIPT-DECLARED-LOSSES-TRANSACTIONS.md) | Frontend | Concluída (2026-12-03) | Movimentações só com Entrada e data do recebimento, tipos da contagem e da etiqueta, aba "Perdas declaradas" e diálogos de perda (série da contagem e da etiqueta) |

### Série dos ciclos de fechamento (planejada)

[ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) e decisões 142 a 167. Ordem da série inteira no [índice do `stock-count`](../stock-count/README.md#série-dos-ciclos-de-fechamento-adr-003-concluída).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Transactions 21 | [`SPEC-21-FRONT-MANUAL-MOVEMENTS-BACK-TRANSACTIONS.md`](./completed/SPEC-21-FRONT-MANUAL-MOVEMENTS-BACK-TRANSACTIONS.md) | Frontend | Concluída (2026-12-07; navegador não verificado) | Movimentações de volta com Saída, Perda e Ajuste no "Nova movimentação" para admin e estoquista; saem a aba "Perdas declaradas" e "Minhas movimentações" (164, 159) |

### Compras, Onda 2 (série do `purchasing`)

Spec do `transactions` pedida pela série de frontend da Onda 2 de Compras (P1 A, aprovada pelo usuário em 2026-12-18). Ordem no [roteiro da Onda 2 de Compras](../purchasing/README.md#specs-de-frontend-da-onda-2-fase-4).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Transactions 22 | [`SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md`](./completed/SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md) | Frontend | Concluída (2026-12-19) | Movimentações aceita a origem `purchasing`: filtro "Compras", link `CP-NNNN` para a compra e o texto de não estornável |
| Transactions 23 | [`SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md`](./completed/SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md) | Frontend | Concluída (2026-12-19) | Fornecedor opcional na Entrada da "Nova movimentação" (só vinculados e ativos) e aviso discreto de que o custo atualiza o preço do fornecedor (V2 I-03 e I-04; sem frame no Figma) |

### Ajuste de custo (série do acordo da unidade e do custo)

Do [acordo da unidade e do custo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md), depois da Inventory 60.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Transactions 24 | [`SPEC-24-FRONT-COST-ADJUSTMENT-TRANSACTIONS.md`](./completed/SPEC-24-FRONT-COST-ADJUSTMENT-TRANSACTIONS.md) | Frontend | Concluída (2026-12-22) | Tipo "Ajuste de custo" no histórico: selo, filtro, valor com sinal e detalhe |
| Transactions 25 | [`SPEC-25-REVERSAL-COST-COMPENSATION-TRANSACTIONS.md`](./completed/SPEC-25-REVERSAL-COST-COMPENSATION-TRANSACTIONS.md) | Backend | Concluída (2026-12-23) | Estorno de lançamento anterior a um ajuste de custo grava a compensação; prévia do estorno; relatório dos já afetados |
| Transactions 26 | [`SPEC-26-FRONT-REVERSAL-COST-NOTICE-TRANSACTIONS.md`](./completed/SPEC-26-FRONT-REVERSAL-COST-NOTICE-TRANSACTIONS.md) | Frontend | Concluída (2026-12-23) | Aviso no diálogo de estorno e compensação no histórico |

Ordem e commits das duas: [roteiro](../inventory/ROTEIRO-IMPLEMENTACAO-TROCA-DE-UNIDADE.md).

## 2. Dependências

```mermaid
flowchart LR
  A16["Auth 16<br/>conferir senha"] --> T04
  I09["Inventory 09<br/>custo médio único"] --> I10["Inventory 10<br/>telas do estoque"]
  I09 --> T01["Transactions 01<br/>livro-razão e saldo"]
  T01 --> T02["Transactions 02<br/>lançar"]
  T02 --> T03["Transactions 03<br/>histórico e cards"]
  T02 --> T04["Transactions 04<br/>estorno"]
  UI06["UI-06<br/>período e busca"] --> T05 & T06
  T03 --> T05["Transactions 05<br/>página"]
  T02 & T05 & I10 --> T06["Transactions 06<br/>modal"]
  T04 & T05 --> T07["Transactions 07<br/>estorno na tela"]
  T02 --> T08["Transactions 08<br/>entrada por fardo"]
  T08 & T06 --> T09["Transactions 09<br/>fardo no modal"]
```

## 3. Endpoints

Prefixo `/api/v1/inventory`, com `Cache-Control: no-store`. Papéis pelas decisões 8, 18 e 32 do acordo.

| Método e rota | Papéis | Spec |
|---------------|--------|------|
| `POST /movements` | admin, estoquista | Transactions 02 |
| `GET /movements` | admin, estoquista | Transactions 03 |
| `GET /movements/summary` | admin, estoquista | Transactions 03 |
| `POST /movements/{movement_id}/reversal` | admin | Transactions 04 |
| ~~`PATCH /items/{item_id}/valuation-method`~~ | — | Removida pela Inventory 09 |

## 4. Referências

- [Acordo](../../docs/transactions/ACORDO.md): decisões 1 a 40, endpoints e erros (§4), mapeamento (§5), fora do escopo (§7).
- [Documento do módulo](../../docs/transactions/README.md).
- [ADR-001 do `inventory`](../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md): custo médio móvel como único critério.
- Figma: [`docs/transactions/figma/LINKS.md`](../../docs/transactions/figma/LINKS.md).
