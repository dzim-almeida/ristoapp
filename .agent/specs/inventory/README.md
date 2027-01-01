# Specs do Estoque (`inventory`) — RistoApp

Índice das specs do módulo `inventory`, fase 1: cadastro de insumos e categorias apoiado num livro-razão de movimentações, com estoque valorado desde o primeiro registro. O planejamento e as decisões numeradas estão no [acordo do `inventory`](../../docs/inventory/ACORDO.md); o plano do time, em [`docs/inventory/README.md`](../../docs/inventory/README.md).

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela. As nove specs da fase 1 estão aprovadas (2026-10-07) e em backlog; a ordem de implementação está no roteiro.

---

## 1. Mapa das specs

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Inventory 01 | [`SPEC-01-STRUCTURE-CATEGORIES-INVENTORY.md`](./completed/SPEC-01-STRUCTURE-CATEGORIES-INVENTORY.md) | Backend | Concluída | Estrutura do módulo, normalização de nomes, categorias (7 rotas), log de auditoria somente-inserção |
| Inventory 02 | [`SPEC-02-ITEMS-LEDGER-INVENTORY.md`](./completed/SPEC-02-ITEMS-LEDGER-INVENTORY.md) | Backend | Concluída | Insumos, fardos e livro-razão; cadastro com saldo inicial; custo médio móvel; nome parecido |
| Inventory 03 | [`SPEC-03-LIST-SUMMARY-INVENTORY.md`](./completed/SPEC-03-LIST-SUMMARY-INVENTORY.md) | Backend | Concluída | Lista de insumos (saldo, valor, faixas, filtros, ordenação) e resumo dos cards |
| Inventory 04 | [`SPEC-04-ITEM-LIFECYCLE-INVENTORY.md`](./completed/SPEC-04-ITEM-LIFECYCLE-INVENTORY.md) | Backend | Concluída | Edição, regra de valoração, status, troca de unidade base, exclusão, fardos, histórico |
| UI-05 | [`../components/SPEC-05-FORM-INPUTS-UI.md`](../components/completed/SPEC-05-FORM-INPUTS-UI.md) | Frontend | Concluída | Área de texto, campo decimal, alternador, card clicável, `decimal.ts` |
| Inventory 05 | [`SPEC-05-FRONT-OVERVIEW-INVENTORY.md`](./completed/SPEC-05-FRONT-OVERVIEW-INVENTORY.md) | Frontend | Concluída | Tela `/estoque` |
| Inventory 06 | [`SPEC-06-FRONT-CATEGORIES-INVENTORY.md`](./completed/SPEC-06-FRONT-CATEGORIES-INVENTORY.md) | Frontend | Concluída | Tela `/estoque/categorias` e diálogo de categoria |
| Inventory 07 | [`SPEC-07-FRONT-ADD-ITEM-INVENTORY.md`](./completed/SPEC-07-FRONT-ADD-ITEM-INVENTORY.md) | Frontend | Concluída | Tela `/estoque/insumos/novo` |
| Inventory 08 | [`SPEC-08-FRONT-ITEM-DETAIL-INVENTORY.md`](./completed/SPEC-08-FRONT-ITEM-DETAIL-INVENTORY.md) | Frontend | Concluída | Tela `/estoque/insumos/:itemId` |
| Inventory 09 | [`SPEC-09-SINGLE-VALUATION-INVENTORY.md`](./completed/SPEC-09-SINGLE-VALUATION-INVENTORY.md) | Backend | Concluída | Custo médio como único critério; `average_cost` e `last_purchase_cost`; sai a troca de regra ([ADR-001](../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md); série do `transactions`) |
| Inventory 10 | [`SPEC-10-FRONT-SINGLE-VALUATION-INVENTORY.md`](./completed/SPEC-10-FRONT-SINGLE-VALUATION-INVENTORY.md) | Frontend | Concluída | Telas sem regra de valoração; última compra no detalhe (série do `transactions`) |
| Inventory 11 | [`SPEC-11-ITEM-KIND-CORRECTION-FACTOR-INVENTORY.md`](./completed/SPEC-11-ITEM-KIND-CORRECTION-FACTOR-INVENTORY.md) | Backend | Concluída | Tipo do insumo (`kind`) e FC padrão; filtro `kind` na lista e no resumo (série do [`tech-spec`](../tech-spec/README.md)) |
| Inventory 12 | [`SPEC-12-PUBLIC-CONTRACT-SEMI-PREPARED-INVENTORY.md`](./completed/SPEC-12-PUBLIC-CONTRACT-SEMI-PREPARED-INVENTORY.md) | Backend | Concluída | `inventory/public.py`; insumo semi-preparado criado e sincronizado pela ficha; travas; `ITEM_IN_USE` (série do `tech-spec`) |
| Inventory 13 | [`SPEC-13-FRONT-SEMI-PREPARED-INVENTORY.md`](./completed/SPEC-13-FRONT-SEMI-PREPARED-INVENTORY.md) | Frontend | Concluída | Telas do estoque: seletor de tipo, FC padrão, insumo semi-preparado travado, custo teórico, Entrada indisponível no modal (série do `tech-spec`) |
| Inventory 14 | [`SPEC-14-STOCK-RESERVATIONS-INVENTORY.md`](./completed/SPEC-14-STOCK-RESERVATIONS-INVENTORY.md) | Backend | Concluída | Reservas de saldo, saldo livre no insumo, Saída barrada pela reserva, reservas no `public.py` (série do [`production`](../production/README.md)) |
| Inventory 15 | [`SPEC-15-FRONT-RESERVATIONS-INVENTORY.md`](./completed/SPEC-15-FRONT-RESERVATIONS-INVENTORY.md) | Frontend | Concluída | Reservado, livre e OPs no detalhe do insumo (série do [`production`](../production/README.md)) |
| Inventory 16 | [`SPEC-16-CONSERVATION-MODES-INVENTORY.md`](./completed/SPEC-16-CONSERVATION-MODES-INVENTORY.md) | Backend | Concluída (2026-11-05) | Modos de conservação: cadastro, sugeridos, teto, limite (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |
| Inventory 17 | [`SPEC-17-LOTS-ALLOCATIONS-INVENTORY.md`](./completed/SPEC-17-LOTS-ALLOCATIONS-INVENTORY.md) | Backend | Concluída (2026-11-05) | Lotes, porções, alocações, "Sem lote", ordem automática, vencido, descarte, estorno (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |
| Inventory 18 | [`SPEC-18-STOCK-SEPARATION-INVENTORY.md`](./completed/SPEC-18-STOCK-SEPARATION-INVENTORY.md) | Backend | Concluída (2026-11-05) | Separação, devolução com sobra, perda por validade, movimentações só no guardado (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |
| Inventory 19 | [`SPEC-19-LABELS-LOT-HISTORY-INVENTORY.md`](./completed/SPEC-19-LABELS-LOT-HISTORY-INVENTORY.md) | Backend | Concluída (2026-11-05) | Etiquetas, impressões, histórico e origem do lote (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |
| Inventory 20 | [`SPEC-20-FRONT-ITEM-LOTS-INVENTORY.md`](./completed/SPEC-20-FRONT-ITEM-LOTS-INVENTORY.md) | Frontend | Concluída (2026-11-06) | Lotes no detalhe do insumo e "Ver lotes" (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |
| Inventory 43 | [`SPEC-43-IMPORT-LIMITS-INVENTORY.md`](./completed/SPEC-43-IMPORT-LIMITS-INVENTORY.md) | Backend e frontend | Concluída (2026-12-08) | Spec avulsa (veio da `develop` como 27): importa insumos com limites ausentes e permite revisar as pendências no Estoque |

Ordem de implementação: [roteiro](./ROTEIRO-IMPLEMENTACAO.md). Série dos grupos (Inventory 46 a 49 e Tech-spec 20 e 21): [roteiro dos grupos](./ROTEIRO-IMPLEMENTACAO-GRUPOS.md).

### Série do `operational` (planejada)

Specs deste módulo na série do Modo Operacional ([acordo](../../docs/operational/ACORDO.md) revisado em 2026-11-13). Ordem da série inteira no [roteiro do `operational`](../operational/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Inventory 22 | [`SPEC-22-DEVICE-CONTRACT-INVENTORY.md`](./completed/SPEC-22-DEVICE-CONTRACT-INVENTORY.md) | Backend | Concluída | Leituras por `TenantContext`, exportação no `public.py` e `device_id` nas gravações do aparelho |

### Série do `sales` (planejada)

Specs deste módulo na série de Vendas e baixa de estoque ([acordo](../../docs/sales/ACORDO.md), [roteiro](../sales/ROTEIRO-IMPLEMENTACAO.md)). Escritas em 2026-11-18, em backlog.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Inventory 23 | [`SPEC-23-SALE-CONSUMPTION-CONTRACT-INVENTORY.md`](./completed/SPEC-23-SALE-CONSUMPTION-CONTRACT-INVENTORY.md) | Backend | Concluída | Prévia e baixa parcial do consumo por venda no contrato do estoque |
| Inventory 24 | [`SPEC-24-ITEM-RESALE-FLAG-INVENTORY.md`](./completed/SPEC-24-ITEM-RESALE-FLAG-INVENTORY.md) | Backend | Concluída | `is_resale` no insumo bruto, filtro, auditoria e `mark_resale` no contrato público |
| Inventory 25 | [`SPEC-25-FRONT-ITEM-RESALE-INVENTORY.md`](./completed/SPEC-25-FRONT-ITEM-RESALE-INVENTORY.md) | Frontend | Concluída | Campo, selo e filtro de item de revenda no cadastro, no detalhe e na lista |
| Inventory 26 | [`SPEC-26-FRONT-STALE-BALANCE-INVENTORY.md`](./completed/SPEC-26-FRONT-STALE-BALANCE-INVENTORY.md) | Frontend | Concluída | Marcador, legenda e lembrete de saldo desatualizado na Visão Geral e no detalhe do insumo |
| Inventory 44 | [`SPEC-44-LOTS-EXCLUDE-DEPLETED-INVENTORY.md`](./completed/SPEC-44-LOTS-EXCLUDE-DEPLETED-INVENTORY.md) | Backend | Concluída | Filtro `exclude_depleted` em `GET /inventory/lots` (ADR-002) |
| Inventory 45 | [`SPEC-45-API-MESSAGES-NOMENCLATURE-INVENTORY.md`](./completed/SPEC-45-API-MESSAGES-NOMENCLATURE-INVENTORY.md) | Backend | Concluída | Mensagens de erro do `inventory`, `sales`, `recipes` e `production` com a nomenclatura do ADR-002 |
| Inventory 46 | [`SPEC-46-ITEM-GROUPS-INVENTORY.md`](./completed/SPEC-46-ITEM-GROUPS-INVENTORY.md) | Backend | Concluída (2026-12-12) | Grupos de insumos: tabelas `inventory_groups` e `inventory_group_categories`, migração dos dados, rotas de grupos e vínculos (série de grupos, [acordo](../../docs/inventory/ACORDO-GRUPOS.md)) |
| Inventory 47 | [`SPEC-47-ITEM-GROUP-REQUIRED-INVENTORY.md`](./completed/SPEC-47-ITEM-GROUP-REQUIRED-INVENTORY.md) | Backend | Concluída (2026-12-12) | Grupo obrigatório no insumo e categoria opcional presa ao grupo; filtro e resumo por grupo; importação com grupo; fallback do `category` no `public.py`; produzido com grupo e categoria travados |
| Inventory 48 | [`SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md`](./completed/SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md) | Frontend | Concluída (2026-12-12) | Telas de grupos: lista, detalhe com as categorias vinculadas, criar, renomear e excluir; botão "Grupos" no lugar de "Categorias" (série de grupos, [acordo](../../docs/inventory/ACORDO-GRUPOS.md)) |
| Inventory 49 | [`SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md`](./completed/SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md) | Frontend | Concluída (2026-12-12) | Grupo no insumo: filtro de grupos e cards, coluna "Grupo", cadastro e edição com grupo e categoria opcional, histórico, importação com "Grupo" |

### Série do `stock-count` (planejada)

Spec deste módulo na série de Contagens de estoque ([acordo](../../docs/stock-count/ACORDO.md), [índice](../stock-count/README.md)). Escrita em 2026-11-24, em backlog.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Inventory 27 | [`SPEC-27-STOCK-COUNT-READS-INVENTORY.md`](./completed/SPEC-27-STOCK-COUNT-READS-INVENTORY.md) | Backend | Concluída | Leituras para contagens no `public.py`: marcador do livro-razão com saldo e custo, fardos por insumo, ids dos insumos ativos e `sku` no `StockItemInfo` |

## 2. Dependências

```mermaid
flowchart LR
  A08["Auth 08<br/>SecurityContext"] --> I01["Inventory 01<br/>estrutura e categorias"]
  I01 --> I02["Inventory 02<br/>insumos e livro-razão"]
  I02 --> I03["Inventory 03<br/>lista e resumo"]
  I02 --> I04["Inventory 04<br/>ciclo de vida"]
  UI05["UI-05<br/>campos de formulário"] --> I05 & I06 & I07
  I03 & I04 --> I05["Inventory 05<br/>visão geral"]
  I01 & I02 --> I06["Inventory 06<br/>categorias"]
  I02 & I06 --> I07["Inventory 07<br/>cadastro"]
  I04 & I07 --> I08["Inventory 08<br/>detalhe"]
```

## 3. Endpoints

Prefixo `/api/v1/inventory`, todos com `Cache-Control: no-store`. Papéis pela decisão 16 do acordo.

| Método e rota | Spec |
|---------------|------|
| `GET /categories` | Inventory 01 §4.1 |
| `GET /categories/options` | Inventory 01 §4.2 |
| `POST /categories` | Inventory 01 §4.3 |
| `POST /categories/suggested` | Inventory 01 §4.4 |
| `PATCH /categories/{category_id}` | Inventory 01 §4.5 |
| `PATCH /categories/{category_id}/status` | Inventory 01 §4.6 |
| `DELETE /categories/{category_id}` | Inventory 01 §4.7; bloqueio com insumos: Inventory 02 §4.6 |
| `GET /items/similar` | Inventory 02 §4.4 |
| `POST /items` | Inventory 02 §4.2 |
| `GET /items/{item_id}` | Inventory 02 §4.3 |
| `GET /items` | Inventory 03 §4.1 |
| `GET /items/summary` | Inventory 03 §4.2 |
| `PATCH /items/{item_id}` | Inventory 04 §4.2 |
| ~~`PATCH /items/{item_id}/valuation-method`~~ | Inventory 04 §4.3; removida pela [Inventory 09](./completed/SPEC-09-SINGLE-VALUATION-INVENTORY.md) |
| `PATCH /items/{item_id}/status` | Inventory 04 §4.4 |
| `POST /items/{item_id}/base-unit-change` | Inventory 04 §4.5 |
| `DELETE /items/{item_id}` | Inventory 04 §4.6 |
| `POST /items/{item_id}/packages`, `PATCH`/`DELETE /items/{item_id}/packages/{package_id}`, `PATCH .../status` | Inventory 04 §4.7 |
| `GET /items/{item_id}/history` | Inventory 04 §4.8 |

### Rotas do frontend

| Rota | Tela | Papéis | Spec |
|------|------|--------|------|
| `/estoque` | Visão Geral | Todos | Inventory 05 |
| ~~`/estoque/categorias`~~ | Categorias (admin); substituída pelas telas de grupos | admin | Inventory 06; sai na [Inventory 48](./completed/SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md) |
| `/estoque/grupos` | Grupos (lista) | Todos (escrita só admin) | Inventory 48 |
| `/estoque/grupos/:groupId` | Detalhe do grupo, com as categorias | Todos (escrita só admin) | Inventory 48 |
| `/estoque/insumos/novo` | Cadastro de insumo | admin, stockist | Inventory 07 |
| `/estoque/insumos/:itemId` | Detalhe | Todos (cook só lê) | Inventory 08 |
| `/estoque/insumos/:itemId/unidade-base` | Troca de unidade base | admin, stockist | Inventory 08 |

## 4. Referências

- Acordo: [`../../docs/inventory/ACORDO.md`](../../docs/inventory/ACORDO.md)
- Objetivos da fase: [`../../docs/inventory/OBJECTIVE.md`](../../docs/inventory/OBJECTIVE.md)
- Figma: [`../../docs/inventory/figma/LINKS.md`](../../docs/inventory/figma/LINKS.md)

## 5. Ajustes da revisão (planejados)

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Inventory 21 | [`SPEC-21-FRONT-SEMI-PREPARED-INVENTORY.md`](./completed/SPEC-21-FRONT-SEMI-PREPARED-INVENTORY.md) | Frontend | Concluída (2026-11-10) | Filtros de semi-preparados, custo com 2 casas e por kg, detalhe por tipo de insumo (R1 a R4 do [acordo da revisão](../../docs/production/ACORDO-REVISAO.md)) |

## 6. Série da baixa por contagem (planejada)

Acordo: [contagem e etiqueta](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md), fechado em 2026-11-30. Ordem da série na §5 dele. A Inventory 28 foi reescrita em 2026-12-01 e aguarda a aprovação do usuário; as Inventory 32 e 34 foram escritas em 2026-12-03 e aguardam a revisão do usuário.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Inventory 28 | [`SPEC-28-COUNT-LEDGER-INVENTORY.md`](./completed/SPEC-28-COUNT-LEDGER-INVENTORY.md) | Backend | Concluída (2026-12-01) | Data do fato em toda linha, tipos e origem da contagem, gravar e estornar (bruto, pote e etiquetas), leituras da validação, `last_counted_at` |
| Inventory 29 | [`SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md`](./completed/SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md) | Backend | Concluída (2026-12-01) | Data do recebimento na Entrada, Movimentações só com Entrada e perda declarada |
| Inventory 30 | [`SPEC-30-LABEL-USE-INVENTORY.md`](./completed/SPEC-30-LABEL-USE-INVENTORY.md) | Backend | Concluída (2026-12-01) | Leitura da etiqueta, devolução, sobra etiquetada e consulta por código |
| Inventory 33 | [`SPEC-33-COOK-READS-MOVEMENTS-INVENTORY.md`](./completed/SPEC-33-COOK-READS-MOVEMENTS-INVENTORY.md) | Backend | Concluída (2026-12-02) | Cozinheiro sem quantidade de estoque e "Minhas movimentações" |
| Inventory 35 | [`SPEC-35-DECLARED-LOSS-ROWS-INVENTORY.md`](./completed/SPEC-35-DECLARED-LOSS-ROWS-INVENTORY.md) | Backend | Concluída (2026-12-03) | Leitura das perdas declaradas no contrato, com canceladas, causa, busca e origem, para a aba de Movimentações |
| Inventory 32 | [`SPEC-32-FRONT-STOCK-LABEL-READING-INVENTORY.md`](./completed/SPEC-32-FRONT-STOCK-LABEL-READING-INVENTORY.md) | Frontend | Concluída (2026-12-03) | Estoque sem reserva e separado, "contado há X dias", faixa da última contagem completa, "Declarar perda" no bruto e o diálogo Ler etiqueta do app com a ponte `useLabelReading` |
| Inventory 34 | [`SPEC-34-FRONT-COOK-MY-MOVEMENTS-INVENTORY.md`](./completed/SPEC-34-FRONT-COOK-MY-MOVEMENTS-INVENTORY.md) | Frontend | Concluída (2026-12-03) | Cozinheiro sem Estoque e a tela "Minhas movimentações" |
| Inventory 36 | [`SPEC-36-MOVEMENT-ITEM-KIND-INVENTORY.md`](./completed/SPEC-36-MOVEMENT-ITEM-KIND-INVENTORY.md) | Backend | Concluída (2026-12-03) | Tipo do insumo nas movimentações (`item.kind` e filtro `item_kind`), para o selo "Saída sem leitura" |

## 7. Série dos ciclos de fechamento (planejada)

[ADR-003](../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) e decisões 142 a 167 do [acordo](../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md). Escritas em 2026-12-06. Ordem da série inteira no [índice do `stock-count`](../stock-count/README.md#série-dos-ciclos-de-fechamento-adr-003-concluída).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Inventory 37 | [`SPEC-37-CYCLE-DATES-READS-INVENTORY.md`](./completed/SPEC-37-CYCLE-DATES-READS-INVENTORY.md) | Backend | Concluída | Estorno com a data de hoje em ciclo fechado (148); leituras do livro por ciclo e dos estornos datados |
| Inventory 38 | [`SPEC-38-LABEL-READING-TOTAL-INVENTORY.md`](./completed/SPEC-38-LABEL-READING-TOTAL-INVENTORY.md) | Backend | Concluída (2026-12-06) | Leitura como baixa total, sem devolução e sobra; estorno da leitura pelo admin; nova etiqueta do pote na contagem; última saída da etiqueta |
| Inventory 39 | [`SPEC-39-LOSSES-IN-LEDGER-INVENTORY.md`](./completed/SPEC-39-LOSSES-IN-LEDGER-INVENTORY.md) | Backend + migração | Concluída (2026-12-06) | Perda no livro (insumo, lote, vencido com justificativa), estorno da perda, perda da OP até o saldo; o app do cozinheiro só consulta |
| Inventory 40 | [`SPEC-40-MANUAL-MOVEMENTS-BACK-INVENTORY.md`](./completed/SPEC-40-MANUAL-MOVEMENTS-BACK-INVENTORY.md) | Backend | Concluída (2026-12-06) | Saída, Perda e Ajuste manuais de volta para admin e estoquista; semi só no "Sem lote" |
| Inventory 41 | [`SPEC-41-FRONT-COOK-STOCK-READING-INVENTORY.md`](./completed/SPEC-41-FRONT-COOK-STOCK-READING-INVENTORY.md) | Frontend | Concluída (2026-12-07) | Estoque do cozinheiro com nome e unidade; leitura no app sem quantidade nem devolução |
| Inventory 42 | [`SPEC-42-FRONT-QR-ONLY-TYPED-ADMIN-INVENTORY.md`](./completed/SPEC-42-FRONT-QR-ONLY-TYPED-ADMIN-INVENTORY.md) | Frontend | Concluída (2026-12-07), com pendências | Leitor só QR; código digitado só para o admin no app e na contagem (guarda no backend, decisão 168, opção A); aparelho fica para a Operational 13 |
| [31 — Contrato da OP: Entrada pelo custo da ficha](./completed/SPEC-31-PRODUCTION-OUTPUT-INVENTORY.md) | Backend | 30 | Concluída (2026-12-01) |

## 8. Série dos grupos que contam no CMV (em planejamento)

Do [acordo dos grupos CMV](../../docs/stock-count/ACORDO-GRUPOS-CMV.md) (Revisão 1, 2026-12-13). O índice da série está no [índice do `stock-count`](../stock-count/README.md#série-dos-grupos-que-contam-no-cmv-em-planejamento).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 50 — Opção "conta no CMV" no grupo de insumo](./completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md) | Backend | Concluída (2026-12-13) | `counts_in_cmv` no grupo (padrão marcado), rota `PATCH /groups/{id}/cmv`, filtro e leituras públicas dos insumos CMV |
| [Inventory 51 — Opção "conta no CMV" nas telas de grupos](./completed/SPEC-51-FRONT-GROUP-CMV-FLAG-INVENTORY.md) | Frontend | Concluída (2026-12-14) | Coluna e filtro CMV na lista; "Tirar do CMV" e "Incluir no CMV" no detalhe do grupo |

## 9. Série de Compras, Onda 1 (em planejamento)

Do [acordo de Compras](../../docs/purchasing/ACORDO.md) (fechado em 2026-12-18; decisão 7: fornecedor no `inventory`). O mapa da série, as dependências e os endpoints estão no [índice do `purchasing`](../purchasing/README.md). Escritas e aprovadas em 2026-12-18.

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 52 — Fornecedores e vendedores](./completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) | Backend | Concluída | `suppliers` e `supplier_vendors`, CRUD, Ativo/Inativo, vendedor principal, lista com busca e contadores; fachada `supplier_bridge` |
| [Inventory 53 — Vínculo insumo × fornecedor, preço e histórico](./completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) | Backend | Concluída | `supplier_items` e `supplier_price_history`, preço por unidade-base, correção manual, fornecedores do insumo; `UNIQUE (company_id, id)` em `inventory_items` |
| [Inventory 54 — Fornecedor na Entrada, origem `purchasing` e contrato](./completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) | Backend | Concluída | Fornecedor na Entrada e preço na mesma transação; origem `purchasing`; `post_purchase_entry` e `reverse_purchase_entry` no `public.py` |

## 10. Série de Compras, Onda 2 (em especificação)

Leituras para o `purchasing` previstas na Inventory 52 §6.7 e na 54 §2. Mapa, dependências e perguntas no [índice do `purchasing`](../purchasing/README.md#onda-2-compra-rascunho-insumos-importantes-e-recebimento).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 55 — Leituras de fornecedor, preço e última compra para Compras](./completed/SPEC-55-PURCHASING-READS-INVENTORY.md) | Backend | Concluída (2026-12-18) | `get_item_supplier_links`, `get_last_purchases` e `StockItemInfo.max_stock` no `public.py`, só leitura, sem migração |

## 11. Fornecedor no detalhe do insumo (frontend, em especificação)

Duas telas pequenas, sem frame no Figma (desenho mínimo aprovado pelo usuário em 2026-12-19; sessão de especificação de frontend, fase de specs). A segunda está no módulo `transactions` ([Transactions 23](../transactions/completed/SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md)). Depende só do backend já concluído (Inventory 53 e 54).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 56 — Fornecedores no detalhe do insumo](./completed/SPEC-56-FRONT-ITEM-SUPPLIERS-INVENTORY.md) | Frontend | Concluída (2026-12-19) | Cartão "Fornecedores" no `ItemDetailView`: lista com preço, data e origem da última mudança; vincular, editar preço e desvincular pelas rotas por par (V2 I-01, I-02 e I-05) |
| [Inventory 58 — Fornecedores no cadastro do insumo (backend)](./completed/SPEC-58-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md) | Backend | Concluída (2026-12-20) | `suppliers` no `POST /items`, atômico: insumo, embalagens, saldo e vínculos com preço em uma transação |
| [Inventory 59 — Fornecedores no cadastro do insumo (frontend)](./completed/SPEC-59-FRONT-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md) | Frontend | Concluída (2026-12-20) | Seção "Fornecedores" no cadastro: busca de fornecedor ativo, preço opcional, até 20, erros por linha |
| [Inventory 57 — Barra de ações em Novo insumo e Detalhe do insumo](./completed/SPEC-57-FRONT-ACTION-BAR-INVENTORY.md) | Frontend | Concluída (2026-12-19) | `BaseActionBar` flutuante nas duas telas; Importar e Trocar unidade ficam de fora |

### Série da troca de unidade e do ajuste de custo (Inventory 60 a 64)

Decisões e ordem no [acordo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) e na [ADR-004](../../docs/inventory/adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md). O ajuste de custo (ordens 1 a 3 do acordo) está implementado. O estorno com compensação e a troca de unidade (ordens 4 a 13) têm specs escritas e esperam aprovação: siga o [roteiro](./ROTEIRO-IMPLEMENTACAO-TROCA-DE-UNIDADE.md).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 60 — Ajuste manual do custo médio](./completed/SPEC-60-COST-ADJUSTMENT-INVENTORY.md) | Backend | Concluída (2026-12-22) | Lançamento `cost_adjustment` e `POST /items/{id}/cost-adjustment` |
| [Inventory 61 — "Ajustar custo médio" no detalhe do insumo (frontend)](./completed/SPEC-61-FRONT-COST-ADJUSTMENT-INVENTORY.md) | Frontend | Concluída (2026-12-22) | Ação no menu do detalhe e diálogo com custo novo, motivo e prévia do valor do estoque |
| [Inventory 62 — Base da troca de unidade](./completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) | Backend | Concluída (2026-12-23) | Insumo novo com o valor do antigo, trava do antigo, trava de vínculos e contrato dos módulos |
| [Inventory 63 — Prévia e confirmação da troca](./completed/SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) | Backend | Concluída (2026-12-23) | `POST /items/{id}/unit-change` e a prévia; sai o `base-unit-change`; testes de estresse |
| [Inventory 64 — "Trocar unidade de medida" (frontend)](./completed/SPEC-64-FRONT-UNIT-CHANGE-INVENTORY.md) | Frontend | Concluída (2026-12-23) | Aviso com campos, conferência das fichas, insumo antigo travado e recadastro dos fardos |

## 12. Série da remodelagem da contagem

Do [acordo da remodelagem da contagem](../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) (decisão 186). O índice da série está no [índice do `stock-count`](../stock-count/README.md).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 65 — Leituras públicas dos insumos contáveis por grupo de insumo](./completed/SPEC-65-GROUP-COUNTABLE-READS-INVENTORY.md) | Backend | Concluída (2026-12-21) | `get_group_refs` e `list_countable_item_ids_of_groups` no `public.py`, para a parcial por grupo de insumo (Stock-Count 52) |

## 13. Série da importação de pratos e produções

Do [acordo da importação](../../docs/tech-spec/ACORDO-IMPORTACAO.md). O índice da série está no [índice do `tech-spec`](../tech-spec/README.md). As Inventory 66 e 67 são da série do Painel (seção 15).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 68 — Limites opcionais no produzido e catálogos](./completed/SPEC-68-RECIPE-IMPORT-CONTRACT-INVENTORY.md) | Backend | Concluída (2026-12-30) | `SemiPreparedRequest` sem limites obrigatórios; `get_item_catalog` e `get_conservation_mode_catalog` |

## 14. Série da revisão das fichas técnicas

Do [acordo da revisão](../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) e da [ADR-005](../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md). Ordem no [roteiro](../tech-spec/ROTEIRO-REVISAO-FICHAS.md).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 69 — Excluir o insumo produzido pelo contrato público](./completed/SPEC-69-DELETE-SEMI-PREPARED-INVENTORY.md) | Backend | Concluída (2026-12-30) | `delete_semi_prepared` e a trava exclusiva no `public.py`, para a exclusão de ficha |
| [Inventory 70 — "Preparo" no backend](./completed/SPEC-70-PREPARO-NAMING-INVENTORY.md) | Backend | Concluída (2026-12-30) | Grupo de sistema "Preparos" em todas as empresas (migração de dados) e mensagens alinhadas |

## 15. Série do Painel, lote 1

Leituras e dados que o [Painel](../../docs/dashboard/ARQUITETURA.md) vai usar. Escritas e aprovadas em 2026-12-27. Ordem do lote: Tech-spec 24 → Sales 23 → Sales 24 (primeiras, porque o custo na venda só vale daqui para frente) → Inventory 66, Inventory 67 e Production 27, sem dependência entre si.

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 66 — Cor fixa do grupo de insumo](./completed/SPEC-66-GROUP-COLOR-POSITION-INVENTORY.md) | Backend (migração) | Concluída (2026-12-27) | Posição da cor no grupo e em `ItemGroupRef` |
| [Inventory 67 — Compras por insumo e fornecedor e preço de referência](./completed/SPEC-67-PURCHASE-TOTALS-REFERENCE-PRICE-INVENTORY.md) | Backend | Concluída (2026-12-27) | `get_purchase_totals` e `get_supplier_last_purchases` no `public.py` |

## 16. Série do Painel, lote 2

Leituras que o [Painel](../dashboard/README.md) precisa. Escritas e aprovadas pelo usuário em 2026-12-31. A ordem do lote está no índice do Painel.

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Inventory 71](./completed/SPEC-71-LOSSES-BY-CAUSE-INVENTORY.md) | Backend | Concluída (2026-12-31) | `get_loss_totals`: perdas por causa e intervalo de datas |
| [Inventory 72](./completed/SPEC-72-DASHBOARD-READS-INVENTORY.md) | Backend | Concluída (2026-12-31) | Grupo que conta no CMV, número de compras e as duas últimas compras de cada insumo |
