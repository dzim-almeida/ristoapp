# Specs da Produção (`production`) — RistoApp

Índice das specs do módulo de produção: ordens de produção de sub-receitas, reserva de saldo, conclusão com custo real, cancelamento e perda. As decisões numeradas estão no [acordo](../../docs/production/ACORDO.md); o funcionamento do módulo, no [documento do módulo](../../docs/production/README.md). O código fica no módulo `production` do backend e na feature `production` do frontend (acordo, decisão 1).

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela. As specs são escritas em três lotes de revisão (acordo, decisão 36); a ordem de implementação está no [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

---

## 1. Mapa das specs

A série cruza módulos: as specs do estoque, das movimentações e das fichas ficam na pasta de cada um (acordo §5). Os nomes de arquivo sem link são os previstos; o link entra quando a spec é escrita.

| Ordem | Lote | Spec | Arquivo | Camada | Situação | O que entrega |
|-------|------|------|---------|--------|----------|---------------|
| 1 | 1 | Inventory 14 | [`../inventory/SPEC-14-STOCK-RESERVATIONS-INVENTORY.md`](../inventory/completed/SPEC-14-STOCK-RESERVATIONS-INVENTORY.md) | Backend | Concluída (2026-10-29) | Reservas, saldo livre no insumo, Saída barrada pela reserva, reservas no `public.py` |
| 2 | 1 | Transactions 11 | [`../transactions/SPEC-11-PRODUCTION-LEDGER-TRANSACTIONS.md`](../transactions/completed/SPEC-11-PRODUCTION-LEDGER-TRANSACTIONS.md) | Backend | Concluída (2026-10-29) | Tipo `production_output`, referência, estorno recusado, filtro de origem, lançamentos da OP pelo `public.py` |
| 3 | 1 | Tech-spec 09 | [`../tech-spec/SPEC-09-PUBLIC-CONTRACT-PRODUCTION-TECH-SPEC.md`](../tech-spec/completed/SPEC-09-PUBLIC-CONTRACT-PRODUCTION-TECH-SPEC.md) | Backend | Concluída (2026-10-29) | `recipes/public.py` com a ficha para a OP e o custo teórico |
| 4 | 2 | Production 01 | [`SPEC-01-MODULE-ORDER-OPENING-PRODUCTION.md`](./completed/SPEC-01-MODULE-ORDER-OPENING-PRODUCTION.md) | Backend | Concluída (2026-10-29) | Módulo, tabelas, código `OP-AAAA-NNN`, prévia e abertura em lote com reserva |
| 5 | 2 | Production 02 | [`SPEC-02-COMPLETION-CANCELLATION-PRODUCTION.md`](./completed/SPEC-02-COMPLETION-CANCELLATION-PRODUCTION.md) | Backend | Concluída (2026-10-29) | Concluir, cancelar sem uso e registrar perda |
| 6 | 2 | Production 03 | [`SPEC-03-LIST-SUMMARY-DETAIL-PRODUCTION.md`](./completed/SPEC-03-LIST-SUMMARY-DETAIL-PRODUCTION.md) | Backend | Concluída (2026-10-29) | Lista, filtros, cards e detalhe |
| 7 | 3 | Production 04 | [`SPEC-04-FRONT-MENU-OVERVIEW-PRODUCTION.md`](./completed/SPEC-04-FRONT-MENU-OVERVIEW-PRODUCTION.md) | Frontend | Concluída (2026-10-29) | Menu, rota e Visão Geral de Produção |
| 8 | 3 | Inventory 15 | [`../inventory/SPEC-15-FRONT-RESERVATIONS-INVENTORY.md`](../inventory/completed/SPEC-15-FRONT-RESERVATIONS-INVENTORY.md) | Frontend | Concluída (2026-10-29) | Reservado, livre e OPs no detalhe do insumo |
| 9 | 3 | Transactions 12 | [`../transactions/SPEC-12-FRONT-PRODUCTION-LEDGER-TRANSACTIONS.md`](../transactions/completed/SPEC-12-FRONT-PRODUCTION-LEDGER-TRANSACTIONS.md) | Frontend | Concluída (2026-10-29) | Livre e aviso no modal; tipo novo, código da OP, origem e estorno indisponível no histórico |
| 10 | 3 | Production 05 | [`SPEC-05-FRONT-NEW-ORDER-PRODUCTION.md`](./completed/SPEC-05-FRONT-NEW-ORDER-PRODUCTION.md) | Frontend | Concluída (2026-10-29) | Nova Produção com prévia consolidada |
| 11 | 3 | Production 06 | [`SPEC-06-FRONT-ORDER-DETAIL-PRODUCTION.md`](./completed/SPEC-06-FRONT-ORDER-DETAIL-PRODUCTION.md) | Frontend | Concluída (2026-10-29) | Detalhe da OP e diálogos de concluir e cancelar |

### Série do `operational` (planejada)

Specs deste módulo na série do Modo Operacional ([acordo](../../docs/operational/ACORDO.md) revisado em 2026-11-13). Ordem da série inteira no [roteiro do `operational`](../operational/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Production 17 | [`SPEC-17-DEVICE-CONTRACT-PRODUCTION.md`](./completed/SPEC-17-DEVICE-CONTRACT-PRODUCTION.md) | Backend | Concluída | Leituras por `TenantContext`, `opened_device_id`, `closed_device_id`, `responsible_name`, exportação no `public.py` |
| Production 18 | [`SPEC-18-FRONT-RESPONSIBLE-FORMS-PRODUCTION.md`](./completed/SPEC-18-FRONT-RESPONSIBLE-FORMS-PRODUCTION.md) | Frontend | Concluída | "Responsável" no app e formulários de ação reutilizáveis |
| Production 19 | [`SPEC-19-FRONT-DEVICE-MODE-PRODUCTION.md`](./completed/SPEC-19-FRONT-DEVICE-MODE-PRODUCTION.md) | Frontend | Concluída | Produção no aparelho: telas, identificação e diálogos de duas etapas |
| Production 24 | [`SPEC-24-FRONT-LOTS-HIDE-DEPLETED-PRODUCTION.md`](./completed/SPEC-24-FRONT-LOTS-HIDE-DEPLETED-PRODUCTION.md) | Frontend | Concluída | Lotes esgotados fora da tabela de Lotes e Validade por padrão (ADR-002) |
| Production 25 | [`SPEC-25-FRONT-ACTION-BAR-PRODUCTION.md`](./completed/SPEC-25-FRONT-ACTION-BAR-PRODUCTION.md) | Frontend | Concluída (2026-12-19) | `BaseActionBar` flutuante em Nova produção e no Detalhe da ordem |

## 2. Dependências

```mermaid
flowchart LR
  I14["Inventory 14<br/>reservas"] --> T11["Transactions 11<br/>lançamentos da OP"]
  TS09["Tech-spec 09<br/>ficha para a OP"]
  I14 & TS09 --> P01["Production 01<br/>abertura"]
  P01 & T11 --> P02["Production 02<br/>concluir e cancelar"]
  P02 --> P03["Production 03<br/>lista e detalhe"]
  P03 --> P04["Production 04<br/>Visão Geral (tela)"]
  I14 & P04 --> I15["Inventory 15<br/>reservado (tela)"]
  T11 & P04 --> T12["Transactions 12<br/>movimentações (tela)"]
  P01 & P04 --> P05["Production 05<br/>Nova Produção (tela)"]
  P02 & P03 & P05 --> P06["Production 06<br/>detalhe (tela)"]
```

## 3. Endpoints

Prefixo `/api/v1/production`, todos com `Cache-Control: no-store` e abertos a todos os papéis (acordo, decisão 17); valores em R$ `null` para o cozinheiro (decisão 26). Mudanças no estoque e nas fichas: acordo §4.1 e §4.2.

| Método e rota | Spec |
|---------------|------|
| `POST /orders/preview` | Production 01 |
| `POST /orders` | Production 01 |
| `POST /orders/{order_id}/completion` | Production 02 |
| `POST /orders/{order_id}/cancellation` | Production 02 |
| `GET /orders` | Production 03 |
| `GET /orders/summary` | Production 03 |
| `GET /orders/{order_id}` | Production 03 |

## 4. Referências

- [Acordo](../../docs/production/ACORDO.md) — decisões 1 a 38
- Documento de visão (`docs/production/anexos/`, removido do repositório em 2026-12-21; as regras dele estão nas decisões do acordo)
- [Figma](../../docs/production/figma/LINKS.md) — `480-538`, `480-286`, `480-868` (o `480-2` saiu pela decisão 2)

## 5. Parte 3 — lotes, validade e etiquetas (planejada)

Decisões 39 a 92 no [acordo da parte 3](../../docs/production/ACORDO-LOTES.md); ordem e passos no [roteiro da parte 3](./ROTEIRO-IMPLEMENTACAO-PARTE-3.md); telas sem frame e escolhas V1 a V8 no [Anexo B do acordo](../../docs/production/ACORDO-LOTES.md#anexo-b-previews-das-telas-sem-frame-2026-11-04) (os SVGs dos previews foram removidos em 2026-12-21). As 15 specs foram escritas de uma vez (decisão 92) e aprovadas em 2026-11-05 (decisão 93); ficam na pasta de cada módulo.

**Situação (2026-11-06):** as 15 specs estão concluídas e a verificação final do roteiro (§4, V1 a V12) foi feita; o resultado e as correções estão no [`CHANGELOG.md`](../../docs/production/CHANGELOG.md). O título da seção mantém "(planejada)" porque é âncora de links.

| Ordem | Revisão | Spec | Arquivo | Camada | Situação |
|-------|---------|------|------------------|--------|----------|
| 1 | 1 | Inventory 16 | [`SPEC-16-CONSERVATION-MODES-INVENTORY.md`](../inventory/completed/SPEC-16-CONSERVATION-MODES-INVENTORY.md) | Backend | Concluída (2026-11-05) |
| 2 | 1 | Tech-spec 10 | [`SPEC-10-SHELF-LIFE-TECH-SPEC.md`](../tech-spec/completed/SPEC-10-SHELF-LIFE-TECH-SPEC.md) | Backend | Concluída (2026-11-05) |
| 3 | 1 | Inventory 17 | [`SPEC-17-LOTS-ALLOCATIONS-INVENTORY.md`](../inventory/completed/SPEC-17-LOTS-ALLOCATIONS-INVENTORY.md) | Backend | Concluída (2026-11-05) |
| 4 | 1 | Inventory 18 | [`SPEC-18-STOCK-SEPARATION-INVENTORY.md`](../inventory/completed/SPEC-18-STOCK-SEPARATION-INVENTORY.md) | Backend | Concluída (2026-11-05) |
| 5 | 2 | Transactions 13 | [`SPEC-13-LOT-MOVEMENTS-TRANSACTIONS.md`](../transactions/completed/SPEC-13-LOT-MOVEMENTS-TRANSACTIONS.md) | Backend | Concluída (2026-11-05) |
| 6 | 2 | Production 07 | [`SPEC-07-LOT-COMPLETION-PRODUCTION.md`](./completed/SPEC-07-LOT-COMPLETION-PRODUCTION.md) | Backend | Concluída (2026-11-05) |
| 7 | 2 | Inventory 19 | [`SPEC-19-LABELS-LOT-HISTORY-INVENTORY.md`](../inventory/completed/SPEC-19-LABELS-LOT-HISTORY-INVENTORY.md) | Backend | Concluída (2026-11-05) |
| 8 | 3 | UI 08 | [`SPEC-08-QR-READER-CODE-FIELD-UI.md`](../components/completed/SPEC-08-QR-READER-CODE-FIELD-UI.md) | Frontend | Concluída (2026-11-06) |
| 9 | 3 | UI 09 | [`SPEC-09-LABEL-PRINT-UI.md`](../components/completed/SPEC-09-LABEL-PRINT-UI.md) | Frontend | Concluída (2026-11-06) |
| 10 | 3 | Tech-spec 11 | [`SPEC-11-FRONT-CONSERVATION-SHELF-LIFE-TECH-SPEC.md`](../tech-spec/completed/SPEC-11-FRONT-CONSERVATION-SHELF-LIFE-TECH-SPEC.md) | Frontend | Concluída (2026-11-06) |
| 11 | 3 | Production 08 | [`SPEC-08-FRONT-LOTS-PAGES-PRODUCTION.md`](./completed/SPEC-08-FRONT-LOTS-PAGES-PRODUCTION.md) | Frontend | Concluída (2026-11-06) |
| 12 | 3 | Production 09 | [`SPEC-09-FRONT-SEPARATION-PRODUCTION.md`](./completed/SPEC-09-FRONT-SEPARATION-PRODUCTION.md) | Frontend | Concluída (2026-11-06) |
| 13 | 3 | Production 10 | [`SPEC-10-FRONT-COMPLETION-LABELS-PRODUCTION.md`](./completed/SPEC-10-FRONT-COMPLETION-LABELS-PRODUCTION.md) | Frontend | Concluída (2026-11-06) |
| 14 | 3 | Inventory 20 | [`SPEC-20-FRONT-ITEM-LOTS-INVENTORY.md`](../inventory/completed/SPEC-20-FRONT-ITEM-LOTS-INVENTORY.md) | Frontend | Concluída (2026-11-06) |
| 15 | 3 | Transactions 14 | [`SPEC-14-FRONT-LOT-MOVEMENTS-TRANSACTIONS.md`](../transactions/completed/SPEC-14-FRONT-LOT-MOVEMENTS-TRANSACTIONS.md) | Frontend | Concluída (2026-11-06) |

## 6. Ajustes da revisão (planejados)

Dez specs que atendem o PDF de revisão (estoque, fichas e produções). Decisões R1 a R20 no [acordo da revisão](../../docs/production/ACORDO-REVISAO.md); ordem e passos no [roteiro](./ROTEIRO-AJUSTES-REVISAO.md). **Situação (2026-11-10):** as dez concluídas. O título mantém "(planejados)" porque é âncora de links.

| Ordem | Spec | Arquivo | Camada | Situação |
|-------|------|---------|--------|----------|
| 1 | UI 10 | [`../components/completed/SPEC-10-ALERT-INLINE-WARNING-UI.md`](../components/completed/SPEC-10-ALERT-INLINE-WARNING-UI.md) | Frontend | Concluída (2026-11-10) |
| 2 | Inventory 21 | [`../inventory/completed/SPEC-21-FRONT-SEMI-PREPARED-INVENTORY.md`](../inventory/completed/SPEC-21-FRONT-SEMI-PREPARED-INVENTORY.md) | Frontend | Concluída (2026-11-10) |
| 3 | Tech-spec 12 | [`../tech-spec/completed/SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md`](../tech-spec/completed/SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md) | Frontend | Concluída (2026-11-10) |
| 4 | Tech-spec 13 | [`../tech-spec/completed/SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md`](../tech-spec/completed/SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md) | Backend | Concluída (2026-11-10) |
| 5 | Tech-spec 14 | [`../tech-spec/completed/SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md`](../tech-spec/completed/SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md) | Frontend | Concluída (2026-11-10) |
| 6 | Production 11 | [`SPEC-11-FRONT-OVERVIEW-SECTIONS-PRODUCTION.md`](./completed/SPEC-11-FRONT-OVERVIEW-SECTIONS-PRODUCTION.md) | Frontend | Concluída (2026-11-10) |
| 7 | Production 12 | [`SPEC-12-SEPARATION-RULES-PRODUCTION.md`](./completed/SPEC-12-SEPARATION-RULES-PRODUCTION.md) | Backend | Concluída (2026-11-10) |
| 8 | Production 13 | [`SPEC-13-FRONT-SEPARATION-REVIEW-PRODUCTION.md`](./completed/SPEC-13-FRONT-SEPARATION-REVIEW-PRODUCTION.md) | Frontend | Concluída (2026-11-10) |
| 9 | Production 14 | [`SPEC-14-FRONT-LOTS-TABLE-PRODUCTION.md`](./completed/SPEC-14-FRONT-LOTS-TABLE-PRODUCTION.md) | Frontend | Concluída (2026-11-10) |
| 10 | Production 15 | [`SPEC-15-FRONT-YIELD-RATIO-PRODUCTION.md`](./completed/SPEC-15-FRONT-YIELD-RATIO-PRODUCTION.md) | Frontend | Concluída (2026-11-10) |

### Série da baixa pela contagem e pela etiqueta

[Acordo da contagem e da etiqueta](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md), decisões 88 a 93.

| Spec | Arquivo | Camada | Situação |
|------|---------|--------|----------|
| Production 20 | [`SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md`](./completed/SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md) | Backend | Concluída (2026-12-02) |
| Production 21 | [`SPEC-21-FRONT-ORDERS-WITHOUT-STOCK-PRODUCTION.md`](./completed/SPEC-21-FRONT-ORDERS-WITHOUT-STOCK-PRODUCTION.md) | Frontend | Concluída (2026-12-04) |

### Série dos ciclos de fechamento

[ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md), decisões 156 a 163. Ordem da série inteira no [índice do `stock-count`](../stock-count/README.md#série-dos-ciclos-de-fechamento-adr-003-concluída).

| Spec | Arquivo | Camada | Situação |
|------|---------|--------|----------|
| Production 22 | [`SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md`](./completed/SPEC-22-LABEL-CHECK-LOSS-PRODUCTION.md) | Backend | Concluída (2026-12-07) |
| Production 23 | [`SPEC-23-FRONT-LABEL-CHECK-LOT-LOSSES-PRODUCTION.md`](./completed/SPEC-23-FRONT-LABEL-CHECK-LOT-LOSSES-PRODUCTION.md) | Frontend | Concluída (2026-12-07); navegador não verificado |

### Série da troca de unidade

Do [acordo da unidade e do custo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md). Ordem e commits no [roteiro](../inventory/ROTEIRO-IMPLEMENTACAO-TROCA-DE-UNIDADE.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Production 26 | [`SPEC-26-ITEM-REPLACEMENT-PRODUCTION.md`](./completed/SPEC-26-ITEM-REPLACEMENT-PRODUCTION.md) | Backend | Concluída (2026-12-23) | Ordens pendentes pedem o insumo novo, na quantidade convertida |

### Série do Painel, lote 1

Leituras e dados que o [Painel](../../docs/dashboard/ARQUITETURA.md) vai usar. Escritas e aprovadas em 2026-12-27. Ordem do lote: Tech-spec 24 → Sales 23 → Sales 24 (primeiras, porque o custo na venda só vale daqui para frente) → Inventory 66, Inventory 67 e Production 27, sem dependência entre si.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Production 27 | [`SPEC-27-NESTED-SEMI-USE-PRODUCTION.md`](./completed/SPEC-27-NESTED-SEMI-USE-PRODUCTION.md) | Backend | Concluída (2026-12-27) | Valor dos preparos usados em outros preparos, por intervalo |
