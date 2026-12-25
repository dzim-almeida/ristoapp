# Specs de Compras — RistoApp

Módulo `purchasing` (menu "Compras"). **Acordo fechado em 2026-12-18**, 22 decisões em [`ACORDO.md`](../../docs/purchasing/ACORDO.md) (skill `series`). Situação: **Ondas 1, 2 e 3 implementadas** (todas as specs abaixo em `completed/` ou nos módulos de origem). Design: [`LINKS.md`](../../docs/purchasing/figma/LINKS.md), [revisões da Onda 1](../../docs/purchasing/figma/REVISOES-DAS-SPECS.md), [Onda 2](../../docs/purchasing/figma/REVISOES-ONDA-2.md) (a requisição é a **Compra**, `CP-NNNN`; **Pedido** é o grupo de um fornecedor dentro da compra) e [Onda 3](../../docs/purchasing/figma/REVISOES-ONDA-3.md) (a recorrência virou **Lista de compra**, não gera rascunho; sem "Expirado"). Roteiros de implementação (concluídos): [Onda 1](./ROTEIRO-IMPLEMENTACAO.md), [Onda 2](./ROTEIRO-IMPLEMENTACAO-ONDA-2.md), [Onda 3](./ROTEIRO-IMPLEMENTACAO-ONDA-3.md). Nenhuma onda planejada depois da Onda 3 (fora do escopo: [acordo](../../docs/purchasing/ACORDO.md) §7).

## Onde ler (nesta ordem)

1. [`docs/purchasing/ACORDO.md`](../../docs/purchasing/ACORDO.md): decisões 1–22, consequências, esboço de endpoints, mapa de ondas (§5) e pendências (§6).
2. [`docs/purchasing/VISAO-FUNCIONALIDADES-V2.md`](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md): lista por código (F-, I-, P-, R-, E-, V-, A-); cada spec cita os códigos que cobre.
3. `docs/purchasing/anexos/` e a V1: só sob demanda.

Gate backend → frontend (todas as ondas): uma spec de frontend só é **verificada contra a pilha real** quando a de backend que ela consome está implementada; até lá, `axios-mock-adapter` e API simulada (`page.route`), com "não verificado" para a pilha real. As Revisões de cada spec registram o que foi verificado.

## Onda 1: base de fornecedores no `inventory`

Decisão 7 (opção C): fornecedor, vendedores, vínculo insumo × fornecedor e preço moram no `inventory` (arquivos próprios, para extração futura); o backend do `purchasing` só começa na Onda 2. Aprovada em 2026-12-18 (Q1 a Q4 A e decisões leves).

| Spec | Arquivo | Camada | Situação | Cobre | Decisões | Depende de |
|------|---------|--------|----------|-------|----------|------------|
| Inventory 52 — Fornecedores e vendedores | [`SPEC-52`](../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) | Backend | Concluída (2026-12-18) | F-01, F-02, F-05 | 3, 7, 8 | — |
| Inventory 53 — Vínculo, preço e histórico | [`SPEC-53`](../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) | Backend | Concluída (2026-12-18) | F-03, F-04, I-01, I-02, I-05 | 3, 7, 9 | Inventory 52 |
| Inventory 54 — Fornecedor na Entrada, origem `purchasing` e contrato | [`SPEC-54`](../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) | Backend | Concluída (2026-12-18) | I-03, I-04; base de E-01 e E-03 | 3, 5, 7, 9, 15, 17 | Inventory 52, 53 |
| Purchasing 01 — Base de Fornecedores e Lista | [`SPEC-01-FRONT-SUPPLIERS-LIST`](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-05 | 2, 3, 7, 8 | Inventory 52 |
| Purchasing 02 — Cadastrar fornecedor | [`SPEC-02-FRONT-SUPPLIER-CREATE`](./completed/SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-01, F-02 | 3, 8 | Purchasing 01, Inventory 52 |
| Purchasing 03 — Editar fornecedor (Salvar único) | [`SPEC-03-FRONT-SUPPLIER-EDIT`](./completed/SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-01, F-02 | 3, 7, 8 | Purchasing 02, Inventory 52 (rev. 1) |
| Purchasing 04 — Insumos e preços no Editar | [`SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES`](./completed/SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-03, F-04, I-05 | 7, 9 | Purchasing 03, Inventory 53 (rev. 1) |

Série de frontend: uma branch, um commit por spec, um PR no fim; feature `frontend/src/features/purchasing/` com schema próprio sobre `/inventory/suppliers`. Rotas passaram de `/estoque/fornecedores…` para `/compras/fornecedores…` na Purchasing 14 (as antigas redirecionam). Fora da série (sem frame): fornecedor no detalhe do insumo ([Inventory 56](../inventory/completed/SPEC-56-FRONT-ITEM-SUPPLIERS-INVENTORY.md)) e na Nova movimentação ([Transactions 23](../transactions/completed/SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md)).

**Endpoints** (`/api/v1/inventory`; admin e estoquista, cozinheiro `403`): `GET|POST /suppliers`, `GET|PATCH /suppliers/{supplier_id}` (Inventory 52 §4; `PATCH` único com vendedores e `items`, Revisão 1); `GET /suppliers/{id}/items`, `GET /suppliers/{id}/item-options`, `GET /items/{item_id}/suppliers` e, por par insumo × fornecedor (o detalhe do insumo grava por elas), `POST /suppliers/{supplier_id}/items` e `PATCH|DELETE /suppliers/{supplier_id}/items/{item_id}` (Inventory 53 §4); `POST /movements` com `supplier_id` e `POST /movements/{movement_id}/reversal` (recusa a origem `purchasing`) (Inventory 54 §4); contrato público `post_purchase_entry` e `reverse_purchase_entry` (Inventory 54 §6.5).

## Onda 2: compra, rascunho, insumos importantes e recebimento

Specs de backend aprovadas em 2026-12-18; a Onda 2 não depende da Onda 3. Divisão da coordenadora (A a E) mais a **Inventory 55** (mudança de contrato de outro módulo é spec desse módulo, skill `spec` §2.4). As tabelas da compra nascem todas na Purchasing 01 (uma migração só); as regras chegam nas 02 a 04.

| Ordem | Spec | Camada | Situação | Cobre | Decisões |
|-------|------|--------|----------|-------|----------|
| 1 | [Stock-Count 39 — Consumo por ciclo validado](../stock-count/completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) | Backend (`stock-count`) | Concluída (2026-12-18) | base de P-02 e §8 | 4, 19 |
| 2 | [Inventory 55 — Leituras de fornecedor, preço e última compra](../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) | Backend (`inventory`) | Concluída (2026-12-18) | base de P-03 e §8 | 4, 7, 10, 11, 22 |
| 3 | [Purchasing 01 — Fundação do módulo](./completed/SPEC-01-FOUNDATION-PURCHASING.md) | Backend + migração | Concluída (2026-12-18) | base de P e E; T-02 | 2, 3, 4, 5, 10, 12, 13, 15 a 18, 22 |
| 4 | [Purchasing 02 — Compra e rascunho](./completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) | Backend | Concluída (2026-12-18) | P-01, P-03 a P-06, T-01 a T-03 | 2, 3, 10 a 13, 18, 20, 22 |
| 5 | [Purchasing 03 — Insumos importantes](./completed/SPEC-03-RECOMMENDATIONS-PURCHASING.md) | Backend | Concluída (2026-12-18) | P-02, §8 | 3, 4, 11, 19 |
| 6 | [Purchasing 04 — Entrega, cancelar recebimento, correção e Concluir compra](./completed/SPEC-04-RECEIPTS-PURCHASING.md) | Backend | Concluída (2026-12-18) | E-01 a E-04, P-06 | 3, 5, 12, 15 a 18, 22 |
| 7 | [Purchasing 05 — Base da Onda 2 e lista de Compras](./completed/SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) | Frontend | Concluída (2026-12-19) | T-03, Q-04 | Purchasing 02 |
| 8 | [Purchasing 06 — Nova compra e rascunho](./completed/SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) | Frontend | Concluída (2026-12-19) | P-01, P-03 a P-05 | Purchasing 05; Purchasing 02 (com a Rev. 2) |
| 9 | [Purchasing 07 — Sugestão de Compras](./completed/SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md) | Frontend | Concluída (2026-12-19) | P-02 | Purchasing 06; Purchasing 03 |
| 10 | [Purchasing 08 — Receber compra](./completed/SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md) | Frontend | Concluída (2026-12-19) | E-01, E-02 | Purchasing 06; Purchasing 04; Transactions 22 antes ou junto |
| 11 | [Purchasing 09 — Ajustes e encerramento](./completed/SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) | Frontend | Concluída (2026-12-19) | E-02 a E-04, P-06 | Purchasing 08; Purchasing 02 e 04 |
| 12 | [Transactions 22 — Origem "Compras" em Movimentações](../transactions/completed/SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md) | Frontend (`transactions`) | Concluída (2026-12-19) | P1 A | Inventory 54; Purchasing 06 |

Ordem de implementação do backend: Stock-Count 39 e Inventory 55 (independentes) → Purchasing 01 → 02 → 03 e 04. Frontend: 05 → 06 → 07 e 08 (Transactions 22 antes ou junto) → 09. Gates: 05 e 06 → Purchasing 02 (a 06 com a Rev. 2); 07 → 03; 08 e 09 → 04.

**Endpoints** (`/api/v1/purchasing`; admin e estoquista, cozinheiro `403 FORBIDDEN_ROLE`, compra de outra empresa `404`): `GET /purchases` e `POST /purchases` (02 §4.1, §4.2); `GET /purchases/item-options` (02 §4.7); `GET /purchases/recommendations` (03 §4); `GET|PATCH|DELETE /purchases/{purchase_id}` (02 §4.3, §4.4, §4.9; `PATCH` com lista completa e `expected_updated_at`); `POST .../confirm` ("Feito") e `POST .../cancel` (motivo; Feito e Concluído) (02 §4.5, §4.6); `POST .../deliveries` (entrega de um Pedido, tudo ou nada), `POST .../items/{purchase_item_id}/cancel-receipt` (admin, senha), `POST .../items/{purchase_item_id}/correct` (admin, senha), `POST .../close` (Concluir compra) (04 §4.1 a §4.4). Contratos públicos: `stock_count.get_item_consumption`/`ItemConsumption` (Stock-Count 39 §4); `inventory.get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`, `StockItemInfo.max_stock` (Inventory 55 §4). Lido sem mudança: `GET /inventory/items/{item_id}/suppliers`. Erros: `PURCHASE_NOT_DRAFT`, `PURCHASE_HAS_RECEIPTS`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` (acordo §4) e novos `PURCHASE_NOT_FOUND`, `PURCHASE_CHANGED`, `PURCHASE_EMPTY`, `PURCHASE_ALREADY_CANCELLED`, `PURCHASE_IS_DRAFT`, `PURCHASE_NOT_PLACED`, `PURCHASE_ITEM_NOT_FOUND`, `PURCHASE_ITEM_CANCELLED`, `ITEM_NOT_RECEIVED`, `DELIVERY_ITEMS_MISMATCH`, `DELIVERY_EMPTY` (`ITEM_ALREADY_RECEIVED`, `PASSWORD_REQUIRED` e `PURCHASE_EXPIRED` saíram); `NO_CONSUMPTION_BASE` virou o estado `consumption_base = "none"` (03 D7).

**Rotas de frontend:** `/compras` (`compras` → `compras-lista`; só admin e estoquista, o cozinheiro perde o item do menu), `/compras/nova` (`compras-nova`), `/compras/:purchaseId` (`compras-compra`: rascunho 06/07 ou Receber, Concluída e Cancelada 08/09, pela situação).

### Perguntas da Onda 2

Respostas do usuário (2026-12-18), aplicadas nas specs: **Q1 C** (consumo = tudo o que saiu, menos entradas e perdas; Stock-Count 39 D1); **Q2 A** (histórico menor que 14 dias usa o que houver; Stock-Count 39 D8); **Q3′ A** (rascunho **sem prazo**; descartar apaga e o `CP-NNNN` não volta; não se cancela; decisão 13 **corrigida**; a Q3 original, renovar o prazo, caiu; opções descartadas: B sem rascunho gravado, C um rascunho por empresa; Purchasing 01 D2, D7, 02 D3); **Q4 B** (fornecedor desvinculado ou inativado: recebe sem fornecedor, `without_supplier`; Purchasing 04 D2); **Q5 A** (leituras novas do `inventory` em spec própria, Inventory 55); **Q6 A** (correção: Entrada nova antes do estorno, com a Revisão 1 da Inventory 54 e a Revisão 2 da 53; Purchasing 04 §6.3, D5).

### Decisões leves da Onda 2 (aprovadas em bloco em 2026-12-18)

(1) `CP-NNNN` por empresa, sem ano, 4 dígitos (01 D1). (2) Até 100 linhas por compra; um insumo uma vez (01 D8). (3) Sem "Expirado"; rascunho descartado é apagado (01 D2). (4) `expected_updated_at` obrigatório e `PATCH` com lista completa (02 D1, D2). (5) Cópias da linha refeitas a cada gravação do rascunho e congeladas no "Feito" (02 D4). (6) Fornecedor sem preço cai para a última compra; sugestão "único vínculo" (02 D6, D7). (7) Lista sem `status` = Feito, Concluído e Cancelado; rascunhos pelo filtro por `updated_at` desc (02 D8, Q-04). (8) Cancelar vale de Feito e Concluído sem Entrada ativa; rascunho se descarta; sem token nem senha (01 D7; 02 D10). (9) Insumos importantes: sem consumo fica fora mesmo abaixo do mínimo; saldo projetado no máximo tira o insumo (Revisão 1: sem quantidade sugerida); até 50 por menor cobertura (03). (10) Recebimento aceita quantidade maior e unidade ou fardo diferente; ações devolvem o `PurchaseOut` inteiro (04 D1, D9). (11) Travas compra → insumos (em lote) → fornecedor → vínculo (04 §6.4, D10). (12) Sem migração nem índice novo no `stock_count` e no `inventory` (Stock-Count 39 §6.4; Inventory 55 D4). (13) Busca de insumo só por nome; seletor de fornecedor pela rota da Inventory 53 (02 D9; Inventory 55 D5). Decisões do usuário no frontend: **P1 A** (Transactions 22), **P2 A** (Revisão 2 da Purchasing 02: a linha do rascunho traz `category`, `stock`, `last_purchase`, `packages`), **P3** (sem telefone do vendedor no rascunho).

## Onda 3: listas de compra, Visão Geral e Análise de preços

Specs de backend aprovadas em 2026-12-19 ("aprovo todas as recomendações": Q1 a Q4 A e decisões leves) e revisadas na volta do design (Revisão 1: **recorrência → Lista de compra**, sem geração de rascunho, sem `expired`). Uma migração só, na Purchasing 10 (tabelas da lista, origem na compra, índices da Visão Geral). Specs `SPEC-10-RECURRENCES` e `SPEC-11-RECURRENCE-DRAFTS` foram renomeadas.

| Ordem | Spec | Camada | Situação | Cobre | Decisões |
|-------|------|--------|----------|-------|----------|
| 0 | [Inventory 55 — Revisão 3: quantidade da última compra](../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) | Backend (`inventory`) | Concluída (2026-12-18); Rev. 3 implementada antes da 10 | `LastPurchase.quantity_base` | 4, 7, 11 |
| 1 | [Purchasing 10 — Listas de compra (e a migração da Onda 3)](./completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) | Backend + migração | Concluída (2026-12-19) | R-01, R-06 (parte) | 3, 10, 11, 14 |
| 2 | [Purchasing 11 — Compra a partir da lista: a origem da compra](./completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) | Backend | Concluída (2026-12-19) | R-03 | 10, 13 |
| 3 | [Purchasing 12 — Visão Geral: filtros e cards](./completed/SPEC-12-OVERVIEW-PURCHASING.md) | Backend | Concluída (2026-12-19) | V-01, V-02 | 3, 12, 16, 20 |
| 4 | [Purchasing 13 — Análise de preços](./completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md) | Backend | Concluída (2026-12-19) | A-01 a A-03 | 9, 10, 11, 16, 17, 21, 22 |

Ordem: Inventory 55 Rev. 3 → 10 → 11 → 12; a 13 independe e pode ir em paralelo.

**Endpoints** (`/api/v1/purchasing`; admin e estoquista; recurso de outra empresa `404`): `GET|POST /purchase-lists`, `GET|PATCH|DELETE /purchase-lists/{list_id}` (Purchasing 10 §4; `PATCH` com `expected_updated_at`, lista completa de insumos e situação; a lista traz última compra e fornecedores, Rev. 2); `POST /purchases` com `source_list_id` e `source_list` em `GET /purchases` e `GET /purchases/{id}` (11 §4); `GET /purchases` com `date_from`, `date_to`, `supplier_id` (12 §4.1); `GET /purchases/summary` (12 §4.2); `GET /purchases/{purchase_id}/price-analysis` (13 §4.1). Saíram: `POST /recurrences/generate`, `PATCH .../status`, `expired`. Códigos novos: `PURCHASE_LIST_NOT_FOUND`, `PURCHASE_LIST_NAME_TAKEN`, `PURCHASE_LIST_CHANGED`, `PURCHASE_LIST_LIMIT_REACHED`, `PURCHASE_LIST_STARTS_IN_PAST` (a 11 reaproveita o primeiro com `field=source_list_id`), `PURCHASE_NOT_COMPLETED` (13); insumos da lista usam `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE` com `field=item_ids.{i}`.

### Perguntas da Onda 3

Respostas do usuário (2026-12-19): **Q1 A** e **Q2 A** **caíram** na Revisão 1 (a lista guarda só os insumos e não gera rascunho; decisões 1 e 2 do `LINKS.md`); **Q3 A** (card "valor comprado no mês" = soma do `total_value` dos recebimentos **ativos** pela **data da entrega** no mês; alternativas descartadas: B soma do estimado, C soma do pago das compras feitas no mês; Purchasing 12 D4) e **Q4 A** (impacto em R$ = (preço pago − referência) × quantidade **recebida**; resumo com estimado da compra, pago, diferença total e o impacto só do preço; alternativas descartadas: B sobre a quantidade pedida, C só o resumo; Purchasing 13 D4) valem. A pergunta que o design abriu (quantidade zerada na Nova compra a partir da lista) ficou **só na tela**, sem mudar o `CHECK` ([`REVISOES-ONDA-3.md`](../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4); a da última compra sem quantidade foi respondida: estender o `inventory` (Inventory 55 Rev. 3). "Fornecedores no menu Compras" (sem backend) foi cumprido pela Purchasing 14 (mover, com redirecionamento).

### Decisões leves da Onda 3 (aprovadas em bloco em 2026-12-19)

Valem para a lista de compra (Revisão 1): (1) calendário diário, semanal, quinzenal e mensal (último dia quando o mês é mais curto), sem horário, como a Contagem; "personalizada" fora (10 D2); (2) calendário copiado no `purchasing` (10 D3); (3) fuso `America/Sao_Paulo`, o mesmo nos filtros e no mês da Visão Geral (10 D4, 12 D6); (4) nada se recupera; `starts_on` não pode ser passado (10 D5, D9); (5) até 50 listas por empresa, 100 insumos cada, nome único (10 D7); (6) a lista valida os insumos como a Nova compra e mostra `problem` quando algo muda depois (10 D10); (7) período da lista pela data da compra (`placed_at`), rascunho pela criação; fornecedor de outra empresa no filtro dá lista vazia (12 D3, D7); (8) cards: compras do mês sem as canceladas; aguardando recebimento e rascunhos sem limite de mês; `GET /purchases/summary` no lugar de `/overview/summary` (12 D2, D5); (9) Análise: só Concluída; referência congelada; pago vigente; linha sem referência aparece sem comparação; totais também por Pedido (13 D1 a D3, D5, D8). Saíram ou mudaram (excluir, geração, nome do rascunho gerado, Expirado): [`REVISOES-ONDA-3.md`](../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4.

### Specs de frontend da Onda 3

Feature `frontend/src/features/purchasing/`; aprovadas uma a uma em 2026-12-19, com os desenhos mínimos "proposta, a aprovar" que trazem. Frames: [`figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md), seção "Onda 3" (lidos em estrutura e textos; comparação visual "não verificada": a imagem é bloqueada pelo proxy). Gates: 14 (listas) e 15 a 17 → Purchasing 10 (e 11 para a origem); 18 → 12; 19 → 13 com a Rev. 1; a parte de Fornecedores da 14 não tem gate.

| Spec | Arquivo | Camada | Situação | Depende de |
|------|---------|--------|----------|------------|
| Purchasing 14 — Base da Onda 3 e Fornecedores no menu Compras | [`SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS`](./completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) | Frontend | Concluída (2026-12-19) | 05 a 09 de frontend; Purchasing 10 e 11 |
| Purchasing 15 — Listas de compra: lista e detalhe | [`SPEC-15-FRONT-PURCHASE-LISTS`](./completed/SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) | Frontend | Concluída (2026-12-19) | 14; Purchasing 10 com a Rev. 2 |
| Purchasing 16 — Nova lista e Editar lista | [`SPEC-16-FRONT-PURCHASE-LIST-FORM`](./completed/SPEC-16-FRONT-PURCHASE-LIST-FORM-PURCHASING.md) | Frontend | Concluída (2026-12-19) | 15; Purchasing 10 |
| Purchasing 17 — Nova compra a partir da lista | [`SPEC-17-FRONT-PURCHASE-FROM-LIST`](./completed/SPEC-17-FRONT-PURCHASE-FROM-LIST-PURCHASING.md) | Frontend | Concluída (2026-12-19) | 15, 06 e 07; Purchasing 10 e 11 |
| Purchasing 18 — Visão Geral: cartões, filtros, atalhos e menu ⋯ | [`SPEC-18-FRONT-OVERVIEW`](./completed/SPEC-18-FRONT-OVERVIEW-PURCHASING.md) | Frontend | Concluída (2026-12-19) | 14, 15, 05 e 09; Purchasing 12 e 11 |
| Purchasing 19 — Análise de preços | [`SPEC-19-FRONT-PRICE-ANALYSIS`](./completed/SPEC-19-FRONT-PRICE-ANALYSIS-PURCHASING.md) | Frontend | Concluída (2026-12-19) | 14, 08 e 09; Purchasing 13 com a Rev. 1 |

Perguntas respondidas (2026-12-19): **Q-F1 B** (a linha da lista mostra a última compra feita com a lista e os fornecedores; o detalhe, a última compra; campos na [Purchasing 10 Rev. 2](./completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md), casos 56 a 63); **Q-F2 A** (a prévia "Próxima compra" do formulário é calculada na tela com a regra do backend, só para exibir; Purchasing 16 D3); **Q-F3 B** (cartões da Visão Geral sem legenda e sem atalhos, como o frame; Purchasing 18 §3).

| Rota | Nome | Tela | Spec |
|------|------|------|------|
| `/compras` | `compras` → `compras-lista` | Visão Geral: cartões, filtros (`?de`, `?ate`, `?fornecedor`), menu ⋯ | 18 (sobre a 05) |
| `/compras/fornecedores` · `/novo` · `/:supplierId` | `compras-fornecedores`, `compras-fornecedor-novo`, `compras-fornecedor` | Fornecedores (telas da Onda 1) | 14 |
| `/estoque/fornecedores…` | — | Redirecionam para `/compras/fornecedores…` (com a `query`) | 14 |
| `/compras/listas` · `/nova` · `/:listId` · `/:listId/editar` | `compras-listas`, `compras-listas-nova`, `compras-listas-lista`, `compras-listas-editar` | Listas de compra | 15, 16 |
| `/compras/nova?lista={id}` | `compras-nova` | Nova compra a partir da lista | 17 |
| `/compras/:purchaseId?vista=analise` | `compras-compra` | Análise de preços (compra Concluída) | 19 |

### Série da troca de unidade

Do [acordo da unidade e do custo](../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md). Ordem e commits no [roteiro](../inventory/ROTEIRO-IMPLEMENTACAO-TROCA-DE-UNIDADE.md).

| Spec | Camada | Situação | Entrega |
|------|--------|----------|---------|
| [Purchasing 20](./completed/SPEC-20-ITEM-REPLACEMENT-PURCHASING.md) | Backend | Concluída (2026-12-23) | Compras não recebidas e listas passam para o insumo novo |

## Ondas seguintes

Nenhuma planejada depois da Onda 3. Fora do escopo registrado no [acordo](../../docs/purchasing/ACORDO.md) §7.
