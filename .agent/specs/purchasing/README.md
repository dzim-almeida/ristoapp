# Specs de Compras — RistoApp

Módulo `purchasing` (menu "Compras"). **Acordo fechado em 2026-12-18**, 22 decisões numeradas em [`ACORDO.md`](../../docs/purchasing/ACORDO.md) (skill `series`, fase 1). Onda 1 (Fornecedores) **implementada em 2026-12-18**: backend Inventory 52 a 54 e frontend Purchasing 01 a 04 (design em [links](../../docs/purchasing/figma/LINKS.md) e [revisões](../../docs/purchasing/figma/REVISOES-DAS-SPECS.md)). **Onda 2: specs de backend escritas em 2026-12-18 (fase 2); Q1, Q2, Q4, Q5 e Q6 respondidas e aplicadas; **aprovadas em 2026-12-18**, com as respostas Q1 a Q6 e as decisões leves; design da Onda 2 **aprovado** (2026-12-18) e as specs de backend revisadas pela volta do design (**Revisão 1**: a requisição é a **Compra**, `CP-NNNN`; **Pedido** é o grupo de um fornecedor dentro da compra; entrega por fornecedor; [revisões](../../docs/purchasing/figma/REVISOES-ONDA-2.md)); specs de frontend da Onda 2 **escritas e aprovadas em 2026-12-18** (Purchasing 05 a 09 e Transactions 22, [roteiro da Onda 2](./ROTEIRO-IMPLEMENTACAO-ONDA-2.md)); Revisão 2 da Purchasing 02 (backend) escrita e aprovada** ([Onda 2](#onda-2-compra-rascunho-insumos-importantes-e-recebimento)). O [roteiro da Onda 1](./ROTEIRO-IMPLEMENTACAO.md) está concluído.

## Onde ler (nesta ordem)

1. [`docs/purchasing/ACORDO.md`](../../docs/purchasing/ACORDO.md): decisões 1–21, consequências, esboço de endpoints, mapa de ondas (§5) e pendências (§6).
2. [`docs/purchasing/VISAO-FUNCIONALIDADES-V2.md`](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md): lista objetiva por código (F-, I-, P-, R-, E-, V-, A-); cada spec cita os códigos que cobre.
3. `docs/purchasing/anexos/` e a V1: só sob demanda, para tirar dúvida do texto original.

## Onda 1: base de fornecedores no `inventory`

Quase toda a onda mora no `inventory` (decisão 7, opção C: fornecedor, vendedores, vínculo insumo × fornecedor e preço no `inventory`, com tabelas e arquivos próprios para extração futura). O backend do `purchasing` só começa na Onda 2. Os arquivos das specs ficam em `.agent/specs/inventory/`; este índice mantém o mapa da série.

Specs de backend escritas e **aprovadas em 2026-12-18** (skill `series`, fase 2), com a recomendação A das perguntas Q1 a Q4 e as decisões leves. Roteiro: [`ROTEIRO-IMPLEMENTACAO.md`](./ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | Cobre | Decisões |
|------|---------|--------|----------|-------|----------|
| Inventory 52 — Fornecedores e vendedores | [`SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md`](../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) | Backend | Concluída (2026-12-18) | F-01, F-02, F-05 | 3, 7, 8 |
| Inventory 53 — Vínculo, preço e histórico | [`SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md`](../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) | Backend | Concluída (2026-12-18) | F-03, F-04, I-01, I-02, I-05 | 3, 7, 9 |
| Inventory 54 — Fornecedor na Entrada, origem `purchasing` e contrato | [`SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md`](../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) | Backend | Concluída (2026-12-18) | I-03, I-04; base de E-01 e E-03 | 3, 5, 7, 9, 15, 17 |

A divisão proposta (três specs) foi mantida: cada uma é uma entrega testável e a ordem segue as tabelas (fornecedor → vínculo → livro-razão).

### Specs de frontend de Fornecedores (fase 4)

Feature `frontend/src/features/purchasing/` (rotas penduradas em `/estoque` até a Onda 3, [Revisão 1 da Purchasing 01](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md)), que lê a API `/inventory/suppliers` com schema próprio (acordo §3). Uma branch para a série, um commit por spec, um PR no fim. Frames: [`figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md). As recomendações das decisões abertas foram aprovadas em 2026-12-18.

| Spec | Arquivo | Camada | Situação | Cobre | Depende de |
|------|---------|--------|----------|-------|------------|
| Purchasing 01 — Base de Fornecedores e Lista | [`SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md`](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-05; rota `/estoque/fornecedores`, service, schemas | Inventory 52 |
| Purchasing 02 — Cadastrar fornecedor | [`SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md`](./completed/SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-01, F-02 | Purchasing 01, Inventory 52 |
| Purchasing 03 — Editar fornecedor: dados, situação, vendedores e Salvar único | [`SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md`](./completed/SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-01, F-02 | Purchasing 02, Inventory 52 (rev. 1) |
| Purchasing 04 — Insumos e preços no Editar | [`SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md`](./completed/SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-03, F-04, I-05 (origem do preço na tela) | Purchasing 03, Inventory 53 (rev. 1) |

```mermaid
flowchart LR
  I52["Inventory 52<br/>(rev. 1)"] --> P01["Purchasing 01<br/>base e lista"]
  P01 --> P02["Purchasing 02<br/>cadastrar"]
  P02 --> P03["Purchasing 03<br/>editar (Salvar único)"]
  I53["Inventory 53<br/>(rev. 1)"] --> P04["Purchasing 04<br/>insumos e preços"]
  P03 --> P04
```

Gate backend → frontend: cada spec de frontend só é **verificada contra a pilha real** quando a spec de backend que ela consome estiver implementada (01 a 03: Inventory 52; 04: Inventory 53). Até lá, a verificação usa a API simulada e registra "não verificado" para a pilha real.

**Fora desta série (sem frame):** fornecedor no detalhe do insumo (I-01, I-02) e fornecedor na Nova movimentação (I-03); cada um tem spec própria: [Inventory 56](../inventory/SPEC-56-FRONT-ITEM-SUPPLIERS-INVENTORY.md) (detalhe do insumo) e [Transactions 23](../transactions/SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md) (Entrada), escritas em 2026-12-19 e aguardando aprovação.

| Rota | Tela | Spec |
|------|------|------|
| `/compras` | Continua o placeholder "em desenvolvimento" até a Onda 2 | Purchasing 01 D1 |
| `/estoque/fornecedores` | Lista (botão "Fornecedores" na Visão Geral de Estoque; passa para Compras na Onda 3) | Purchasing 01 |
| `/estoque/fornecedores/novo` | Cadastrar | Purchasing 02 |
| `/estoque/fornecedores/:supplierId` | Editar | Purchasing 03 e 04 |

### Dependências

```mermaid
flowchart LR
  I52["Inventory 52<br/>fornecedores e vendedores"] --> I53["Inventory 53<br/>vínculo, preço e histórico"]
  I53 --> I54["Inventory 54<br/>fornecedor na Entrada,<br/>origem purchasing e contrato"]
  I52 & I53 & I54 -.-> D["Design (fase 3)"]
  D -.-> F["Specs de frontend da Onda 1 (fase 4)"]
  I54 -.-> O2["Onda 2: recebimento e estorno do compra"]
```

### Endpoints da Onda 1

Prefixo `/api/v1/inventory`, admin e estoquista (cozinheiro `403`).

| Método e rota | Spec |
|---------------|------|
| `GET /suppliers`, `POST /suppliers` | Inventory 52 §4 |
| `GET /suppliers/{supplier_id}`, `PATCH /suppliers/{supplier_id}`, `PATCH /suppliers/{supplier_id}/status` | Inventory 52 §4 |
| `POST /suppliers/{supplier_id}/vendors`, `PATCH .../vendors/{vendor_id}`, `POST .../vendors/{vendor_id}/primary`, `DELETE .../vendors/{vendor_id}` | Inventory 52 §4 |
| `GET /suppliers/{supplier_id}/items`, `POST /suppliers/{supplier_id}/items` | Inventory 53 §4 |
| `PATCH /suppliers/{supplier_id}/items/{item_id}`, `DELETE /suppliers/{supplier_id}/items/{item_id}` | Inventory 53 §4 |
| `GET /items/{item_id}/suppliers` | Inventory 53 §4 |
| `POST /movements` (Entrada com `supplier_id`), `POST /movements/{movement_id}/reversal` (recusa `purchasing`) | Inventory 54 §4 |
| Contrato público: `post_purchase_entry`, `reverse_purchase_entry` | Inventory 54 §6.5 |

## Onda 2: compra, rascunho, insumos importantes e recebimento

Specs de backend da Onda 2 (skill `series`, fase 2), escritas e **aprovadas em 2026-12-18**, com as respostas às perguntas abaixo. A Onda 2 não depende de nada da Onda 3. Uma spec muda o `stock_count` (leitura pública nova, decisão 4) e uma o `inventory` (leituras previstas na Inventory 52 §6.7 e 54 §2; pergunta Q5).

| Ordem | Spec | Módulo | Camada | Situação | Cobre | Decisões |
|-------|------|--------|--------|----------|-------|----------|
| 1 | [Stock-Count 39 — Leitura pública do consumo por ciclo validado](../stock-count/completed/SPEC-39-CONSUMPTION-READ-STOCK-COUNT.md) | `stock-count` | Backend | Concluída (2026-12-18) | base de P-02 e §8 | 4, 19 |
| 2 | [Inventory 55 — Leituras de fornecedor, preço e última compra para Compras](../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) | `inventory` | Backend | Concluída (2026-12-18) | base de P-03 e §8; resumo do fornecedor | 4, 7, 10, 11, 22 |
| 3 | [Purchasing 01 — Fundação do módulo](./completed/SPEC-01-FOUNDATION-PURCHASING.md) | `purchasing` | Backend + migração | Concluída (2026-12-18) | base de P e E; T-02 | 2, 3, 4, 5, 10, 12, 13, 15 a 18, 22 |
| 4 | [Purchasing 02 — Compra e rascunho](./completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) | `purchasing` | Backend | Concluída (2026-12-18) | P-01, P-03 a P-06, T-01 a T-03 | 2, 3, 10 a 13, 18, 20 (parcial), 22 |
| 5 | [Purchasing 03 — Insumos importantes](./completed/SPEC-03-RECOMMENDATIONS-PURCHASING.md) | `purchasing` | Backend | Concluída (2026-12-18) | P-02, §8 | 3, 4, 11, 19 |
| 6 | [Purchasing 04 — Entrega por fornecedor, cancelamento de recebimento, correção e Concluir compra](./completed/SPEC-04-RECEIPTS-PURCHASING.md) | `purchasing` | Backend | Concluída (2026-12-18) | E-01 a E-04, P-06 | 3, 5, 12, 15 a 18, 22 |

Divisão: a sugerida pela coordenadora (A a E), mais a **Inventory 55**, porque a compra precisa ler fornecedor, preço, última compra e o estoque máximo, e mudança de contrato de outro módulo é spec desse módulo (skill `spec` §2.4). As tabelas da compra nascem todas na Purchasing 01 (uma migração só; os recebimentos inclusive), e as regras chegam nas 02 a 04.

### Dependências da Onda 2

```mermaid
flowchart LR
  I53["Inventory 53"] --> I55["Inventory 55<br/>leituras para Compras"]
  I54["Inventory 54<br/>contrato de compras"] --> I55
  I52["Inventory 52"] & I53 & I54 --> P01["Purchasing 01<br/>fundação"]
  SC39["Stock-Count 39<br/>consumo por ciclo"] --> P03
  P01 --> P02["Purchasing 02<br/>compra e rascunho"]
  I55 --> P02
  P02 --> P03["Purchasing 03<br/>insumos importantes"]
  I55 --> P03
  P02 --> P04["Purchasing 04<br/>recebimento"]
  I54 --> P04
  P02 & P03 & P04 -.-> D["Design da Onda 2 (fase 3)"]
  D -.-> F["Specs de frontend da Onda 2 (fase 4)"]
```

Ordem de implementação sugerida (o roteiro sai na fase 4): Stock-Count 39 e Inventory 55 (independentes entre si, depois da Onda 1) → Purchasing 01 → 02 → 03 e 04.

### Endpoints da Onda 2

Prefixo `/api/v1/purchasing`. Admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`; compra de outra empresa `404`.

| Método e rota | Papéis | Spec |
|---------------|--------|------|
| `GET /purchases` (lista básica: status, busca, paginação) | admin, estoquista | Purchasing 02 §4.2 |
| `POST /purchases` (rascunho) | admin, estoquista | Purchasing 02 §4.1 |
| `GET /purchases/item-options` (busca de insumo, até 20) | admin, estoquista | Purchasing 02 §4.7 |
| `GET /purchases/recommendations` (Insumos importantes, até 50) | admin, estoquista | Purchasing 03 §4 |
| `GET /purchases/{purchase_id}` | admin, estoquista | Purchasing 02 §4.3; recebimentos na Purchasing 04 §5.2 |
| `PATCH /purchases/{purchase_id}` (rascunho, lista completa, `expected_updated_at`) | admin, estoquista | Purchasing 02 §4.4 |
| `DELETE /purchases/{purchase_id}` (descartar rascunho) | admin, estoquista | Purchasing 02 §4.9 |
| `POST /purchases/{purchase_id}/confirm` ("Feito") | admin, estoquista | Purchasing 02 §4.5 |
| `POST /purchases/{purchase_id}/cancel` (motivo; Feito e Concluído) | admin, estoquista | Purchasing 02 §4.6 |
| `POST /purchases/{purchase_id}/deliveries` (entrega de um Pedido: recebidos e "Não veio", tudo ou nada) | admin, estoquista | Purchasing 04 §4.1 |
| `POST /purchases/{purchase_id}/items/{purchase_item_id}/cancel-receipt` (estorna o recebido) | admin, com senha | Purchasing 04 §4.2 |
| `POST /purchases/{purchase_id}/items/{purchase_item_id}/correct` | admin, com senha | Purchasing 04 §4.3 |
| `POST /purchases/{purchase_id}/close` (Concluir compra: cancela os pendentes, com motivo) | admin, estoquista | Purchasing 04 §4.4 |
| Contrato público `stock_count`: `get_item_consumption`, `ItemConsumption` | — | Stock-Count 39 §4 |
| Contrato público `inventory`: `get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`, `ItemSupplierLink`, `LastPurchase`, `SupplierSummary`; `StockItemInfo.max_stock` | — | Inventory 55 §4 |
| Lido pela tela, sem mudança: `GET /inventory/items/{item_id}/suppliers` (seletor de fornecedor da linha) | admin, estoquista | Inventory 53 §4 |

Códigos de erro do acordo §4: `PURCHASE_NOT_DRAFT`, `PURCHASE_HAS_RECEIPTS`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` mantidos (`PURCHASE_EXPIRED` fica para a recorrência, Onda 3). Novos: `PURCHASE_NOT_FOUND`, `PURCHASE_CHANGED`, `PURCHASE_EMPTY`, `PURCHASE_ALREADY_CANCELLED`, `PURCHASE_IS_DRAFT`, `PURCHASE_NOT_PLACED`, `PURCHASE_ITEM_NOT_FOUND`, `PURCHASE_ITEM_CANCELLED`, `ITEM_NOT_RECEIVED`, e, da Revisão 1, `DELIVERY_ITEMS_MISMATCH` e `DELIVERY_EMPTY` (`ITEM_ALREADY_RECEIVED` e `PASSWORD_REQUIRED` saíram). `NO_CONSUMPTION_BASE` virou o estado `consumption_base = "none"` da resposta (Purchasing 03 D7).

### Perguntas da Onda 2

**Respostas do usuário (2026-12-18):** Q1 **C**, Q2 **A**, Q3′ **A** (rascunho sem prazo), Q4 **B**, Q5 **A**, Q6 **A**, todas aplicadas nas specs (notas no topo de cada uma). A Q3 original (renovar o prazo) caiu: o usuário achou ruim o rascunho com prazo e escolheu a Q3′ A.

| # | Pergunta | Resposta | Onde |
|---|----------|----------|------|
| Q1 | O que conta como consumo do ciclo | **C:** tudo o que saiu, menos entradas e perdas (`waste`) | Stock-Count 39 D1, §6.1 (6) |
| Q2 | Histórico menor que 14 dias | **A:** usa o que houver (pelo menos um ciclo de 1 dia) | Stock-Count 39 D8 |
| Q3 / Q3′ | Rascunho: prazo ou não | **Q3′ A:** rascunho sem prazo; descartar apaga; não se cancela. Decisão 13 do acordo **(corrigido)** | Purchasing 01 D2, D7; 02 D3, §4.9 |
| Q4 | Fornecedor da compra desvinculado ou inativado no recebimento | **B:** recebe sem fornecedor (`without_supplier`) | Purchasing 04 D2, §6.1 |
| Q5 | Leituras novas no `inventory` | **A:** spec própria (Inventory 55) | Inventory 55 |
| Q6 | Correção: ordem e preço | **A:** Entrada nova antes do estorno, com a Revisão 1 da Inventory 54 (e a Revisão 2 da 53) | Purchasing 04 §6.3, D5 |

**Q3′. O que fazer com o rascunho** — respondida: **A** (registro das opções).

- **A (recomendada) — Rascunho sem prazo.** A compra nasce rascunho e fica salvo até alguém dar "Feito" ou **descartar** (descartar apaga o rascunho, que não tem Entrada nem histórico; o código `CP-NNNN` não volta). Sem expiração por tempo: sai `PURCHASE_EXPIRED` da Onda 2, `expires_at` e o índice dele. "Expirado" só nasce na Onda 3, quando a próxima ocorrência de uma recorrência substitui o rascunho não enviado (R-04). A lista "Rascunhos" mostra "atualizado em", para achar os esquecidos. Ganha: ninguém perde trabalho; menos regra e menos estado na tela. Custa: rascunhos velhos acumulam até alguém descartar.
- B — Sem rascunho gravado. A compra é montado na tela e só vai para o banco no "Feito", que já nasce com código. Ganha: o mais simples no backend. Custa: perde a compra ao trocar de aparelho (começar no celular, terminar no computador) ou recarregar a página; ninguém continua a compra de outra pessoa; a recorrência da Onda 3 precisa de rascunho gravado de qualquer jeito.
- C — Um rascunho por empresa ("compra em montagem"), sem prazo. Compras abre sempre nele; o "Feito" o fecha e o próximo começa vazio. Ganha: a equipe monta uma compra só, junto. Custa: não dá para preparar dois compras ao mesmo tempo (hortifrúti e laticínios) e briga com o rascunho próprio de cada recorrência.

Descartada: manter o prazo com outro valor (o problema apontado é a ideia de prazo, não os 3 dias).

### Decisões leves (aprovadas em bloco em 2026-12-18)

1. `CP-NNNN` por empresa, sem ano, 4 dígitos mínimos (Purchasing 01 D1).
2. Até 100 linhas por compra; um insumo uma vez por compra (01 D8).
3. Sem "Expirado" na Onda 2 (rascunho sem prazo, Q3′ A); o status gravado nasce com a recorrência na Onda 3 (01 D2). Rascunho descartado é apagado e o `CP-NNNN` não volta.
4. Rascunho com `expected_updated_at` obrigatório e `PATCH` com a lista completa de linhas (02 D1, D2).
5. Cópias da linha refeitas a cada gravação do rascunho e congeladas no "Feito" (02 D4).
6. Fornecedor sem preço cai para a última compra; sugestão "único vínculo" quando nenhum tem preço (02 D6, D7).
7. Lista básica sem `status` = Feito, Concluído e Cancelado; rascunhos pelo filtro, por `updated_at` desc (02 D8; Q-04).
8. Cancelar compra vale de Feito e Concluído sem Entrada ativa; rascunho não se cancela, descarta-se (Q3′ A, `PURCHASE_IS_DRAFT`); sem token, sem senha (01 D7; 02 D10).
9. Insumos importantes: alvo = maior entre 7 dias e o mínimo; sem consumo fica fora mesmo abaixo do mínimo; máximo que zera a compra tira o insumo; passo = menor embalagem ativa (sem embalagem, 1 unidade de exibição), arredondando para cima depois do teto; até 50 por menor cobertura (03 D2 a D6).
10. `NO_CONSUMPTION_BASE` vira estado da resposta, não erro HTTP (03 D7).
11. Recebimento aceita quantidade maior e unidade ou embalagem diferente da pedida; ações devolvem o `PurchaseOut` inteiro (04 D1, D9).
12. Ordem de travas compra → insumos (em lote) → fornecedor → vínculo, com o motivo (04 §6.4, D10); diverge da sugestão "insumos → … → compra" do prompt da série.
13. Sem migração nem índice novo no `stock_count` e no `inventory` (Stock-Count 39 §6.4; Inventory 55 D4).
14. Busca de insumo da compra só por nome; seletor de fornecedor da linha pela rota da Inventory 53 (02 D9; Inventory 55 D5).

### Specs de frontend da Onda 2 (fase 4)

Feature `frontend/src/features/purchasing/` (as telas de Compras), que lê a API `/api/v1/purchasing` com schema próprio. Divisão, rotas e desenhos sem frame **aprovados pelo usuário em 2026-12-18** ("aprovo as recomendações"); cada spec aprovada uma a uma no mesmo dia. Frames: [`figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md) (Pedidos 01 a 06; leia "Pedido" do topo como Compra, [revisões](../../docs/purchasing/figma/REVISOES-ONDA-2.md) §1). Roteiro: [`ROTEIRO-IMPLEMENTACAO-ONDA-2.md`](./ROTEIRO-IMPLEMENTACAO-ONDA-2.md).

Decisões do usuário na proposta (2026-12-18): **P1 A** (spec Transactions 22: Movimentações aceita a origem `purchasing`, com filtro e link); **P2 A** (Revisão 2 da Purchasing 02: a linha do rascunho traz `category`, `stock`, `last_purchase` e `packages`; escrita e aprovada em 2026-12-18, casos 67 a 75); **P3** (sem telefone do vendedor no rascunho); divisão em cinco specs; desenhos sem frame pelas recomendações.

| Spec | Arquivo | Camada | Situação | Depende de |
|------|---------|--------|----------|------------|
| Purchasing 05 — Base da Onda 2 e lista de Compras | [`SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md`](./completed/SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) | Frontend | Concluída (2026-12-19) | Purchasing 02 (backend) |
| Purchasing 06 — Nova compra e rascunho | [`SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md`](./completed/SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) | Frontend | Concluída (2026-12-19) | Purchasing 05; Purchasing 02 (backend, com a Revisão 2) |
| Purchasing 07 — Sugestão de Compras no rascunho | [`SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md`](./completed/SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md) | Frontend | Concluída (2026-12-19) | Purchasing 06; Purchasing 03 (backend) |
| Purchasing 08 — Receber compra: Pedidos, entrega e "Confirmar entrega" | [`SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md`](./completed/SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md) | Frontend | Concluída (2026-12-19) | Purchasing 06; Purchasing 04 (backend); Transactions 22 antes ou junto |
| Purchasing 09 — Ajustes e encerramento da compra | [`SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md`](./completed/SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) | Frontend | Concluída (2026-12-19) | Purchasing 08; Purchasing 02 e 04 (backend) |
| Transactions 22 — Origem "Compras" em Movimentações | [`SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md`](../transactions/completed/SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md) | Frontend (`transactions`) | Concluída (2026-12-19) | Inventory 54; Purchasing 06 (rota da compra). Entra antes ou junto da Purchasing 08 |

```mermaid
flowchart LR
  P02B["Purchasing 02<br/>backend (+ Revisão 2)"] --> F05["Purchasing 05<br/>lista e base"]
  F05 --> F06["Purchasing 06<br/>Nova compra e rascunho"]
  P02B --> F06
  F06 --> F07["Purchasing 07<br/>Sugestão de Compras"]
  P03B["Purchasing 03<br/>backend"] --> F07
  F06 --> F08["Purchasing 08<br/>Receber compra"]
  P04B["Purchasing 04<br/>backend"] --> F08
  T22["Transactions 22<br/>origem Compras"] --> F08
  F06 --> T22
  F08 --> F09["Purchasing 09<br/>ajustes e encerramento"]
  P04B --> F09
```

Gate backend → frontend: cada spec de frontend é **verificada contra a pilha real** só quando a de backend que ela consome estiver implementada (05 e 06: Purchasing 02, a 06 com a Revisão 2; 07: Purchasing 03; 08 e 09: Purchasing 04; Transactions 22: Purchasing 04 gravando Entradas). Até lá, testes com `axios-mock-adapter`, verificação no navegador com a API simulada e "não verificado" para a pilha real.

| Rota | Nome | Tela | Spec |
|------|------|------|------|
| `/compras` | `compras` → `compras-lista` | Lista de Compras (abas Compras e Rascunhos); só admin e estoquista (o cozinheiro perde o item do menu) | Purchasing 05 |
| `/compras/nova` | `compras-nova` | Nova compra (local até o primeiro salvamento) | Purchasing 06 e 07 |
| `/compras/:purchaseId` | `compras-compra` | Rascunho (06, 07) ou Receber compra, Concluída e Cancelada (08, 09), pela situação | Purchasing 06 a 09 |
| `/estoque/fornecedores…` | — | Fornecedores, sem mudança até a Onda 3 | Purchasing 01 a 04 |

### Telas e estados da Onda 2 (insumo do design, fase 3)

Só o que as specs da Onda 2 tornam possível. **Fora:** Visão Geral com cards e filtros por período e fornecedor, Compras recorrentes e Análise de preços (Onda 3), mesmo com frames antigos; telas de Fornecedores (Onda 1, já desenhadas). Valores em R$ visíveis a admin e estoquista; o cozinheiro não entra em Compras (estado "sem permissão", como a Contagem). Textos de erro do backend estão nas specs (§4) e aguardam o design.

1. **Compras (lista básica)** — `GET /purchases` → `PurchaseListOut`: `code`, `name`, `status` (`draft`, `placed`, `completed`, `cancelled`), `receiving` ("Recebendo"), `created_at`, `created_by_name`, `updated_at`, `placed_at`, `completed_at`, `cancelled_at`, `estimated_total`, `items_count`, `supplier_names` (até 3) e `suppliers_count`. Filtro de status (padrão: Feito, Concluído e Cancelado; "Rascunhos" à parte, por "atualizado em"), busca por nome ou código, paginação. Estados: carregando, vazio, busca sem resultado, erro com "Tentar novamente" (T-03), sem permissão. Ação: "Nova compra".
2. **Nova compra / rascunho** — `POST /purchases`, `GET`/`PATCH /purchases/{purchase_id}` → `PurchaseOut`: `code`, `name`, `description`, `status`, `updated_at` (token), `estimated_total`, `items_without_price` e `items[]` com `item` (`name`, `sku`, `unit`, `base_unit`), `quantity`, `unit` ou `package` (`name`, `factor`), `quantity_display`, `supplier`, `reference_price` (por unidade de exibição) e `reference_source` (`supplier` ou `last_purchase`), `estimated_total`. Seções:
   - **Insumos importantes** (`GET /purchases/recommendations` → `RecommendationsOut`; Revisão 1: **sem quantidade nem valor sugeridos**): `consumption_base` (`ready`/`none`), `total`, `items[]` com `item`, `category`, `balance`, `projected_balance` ("Estoque"), `daily_consumption` ("Uso médio"), `coverage_days` ("Acaba em ~N dias" e a data prevista, de `generated_at` + `coverage_days`), `min_stock`, `max_stock`, `reasons` (`coverage`, `below_min`: "Abaixo do mínimo"), `suggested_supplier` e `suggested_supplier_source` (pré-preenchem a linha), `window`. Estados: sem base ("ainda não há duas contagens validadas"), nenhum insumo importante, mais de 50 (`total`), insumo já na compra (a tela sabe pelas linhas; a sugestão incluída sai da lista), incluir na compra (um toque; a linha entra com a quantidade em branco).
   - **Insumos da compra**: busca (`GET /purchases/item-options` → `item`, `category`, `balance`, `packages[]`, `suggested_supplier`, `suggested_supplier_source`, `reference_price`, `reference_source`, `last_purchase_price`), quantidade, unidade ou embalagem, fornecedor (lista de `GET /inventory/items/{item_id}/suppliers`, com preço e inativos fora), subtotal, remover. Estados: rascunho vazio, linha sem preço, busca sem resultado, insumo semi-preparado não aparece.
   - Ações: salvar (`PATCH`), "Feito" (`confirm`), descartar rascunho (`DELETE /purchases/{purchase_id}`, com confirmação; sem motivo). Erros: por linha (`field = items.{i}.item_id|unit|package_id|supplier_id`: `ITEM_INACTIVE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `UNIT_NOT_ALLOWED`, `PACKAGE_INACTIVE`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE`), `PURCHASE_CHANGED` (recarregar), `PURCHASE_EMPTY`, `PURCHASE_NOT_DRAFT`.
3. ~~Rascunho expirado~~ — sai da Onda 2 (Q3′ A). Em vez dele: **confirmação de descarte** do rascunho ("o rascunho será apagado").
4. **Compra Feita / Recebendo** — `PurchaseOut` com `placed_at`, `placed_by_name`, `estimated_total` (congelado), `received_total`, `active_receipts`, **`orders[]`** (os **Pedidos**, um por fornecedor e o "Sem fornecedor": `supplier` com vendedor principal e telefone, `status` `awaiting`/`partial`/`delivered`/`cancelled`, `item_ids`, `pending_count`, totais e `deliveries[]`: data, hora, quem recebeu, nº de insumos e total) e, por linha, `status` (`pending`, `received`, `cancelled`), `receipt` (ativo), `receipts[]` (trilha), `received_quantity_display`, `difference_display` (Q-03), `missed_delivery` ("não veio na entrega de {data}"), `cancelled_*`. Ações: **Receber entrega** (por Pedido), Estornar recebimento e Corrigir (só admin), **Concluir compra** e **Cancelar compra** (a compra inteira; Cancelar desabilitada com `active_receipts > 0`; `PURCHASE_HAS_RECEIPTS`), estes dois no fim da tela.
5. **Receber entrega e modal "Confirmar entrega"** (frames Pedidos 02 a 05) — por insumo pendente do Pedido: `quantity`, `unit` ou `package_id` (pode diferir da compra), `total_value` (valor total pago) ou "Não veio" (o insumo fica pendente); depois, no modal, `received_at` (data e hora, padrão agora) e quem recebe (o usuário logado). Corpo `ReceiveDeliveryRequest`. Erros: `DELIVERY_ITEMS_MISMATCH` (recarregar), `DELIVERY_EMPTY`, `PURCHASE_NOT_PLACED`, por insumo (`field = received.{i}.…`: `ITEM_INACTIVE`, `UNIT_NOT_ALLOWED`, `PACKAGE_*`, `SUPPLIER_NOT_LINKED`), `SUPPLIER_INACTIVE` e `SUPPLIER_NOT_LINKED` (Q4 B: duas saídas, ir a Fornecedores ou "Receber sem fornecedor", `without_supplier`), `RECEIVED_AT_IN_FUTURE`.
6. **Pop-up Estornar recebimento** (só admin; **sem frame**) — insumo **recebido**: motivo (10 a 500) e senha. Erros: `INVALID_PASSWORD`, `INSUFFICIENT_STOCK`, `FORBIDDEN_ROLE`, `ITEM_NOT_RECEIVED`.
7. **Pop-up Corrigir valor** (só admin; **sem frame**) — quantidade, unidade ou embalagem e valor total, motivo e senha, com o recebimento atual ao lado (`CorrectReceiptRequest`). Erros: `ITEM_NOT_RECEIVED`, `INVALID_PASSWORD`, `INSUFFICIENT_STOCK` e os da entrega.
8. **Modais Concluir compra** (frame Pedidos 06: os pendentes, insumo e fornecedor, e **Motivo** obrigatório; `POST /purchases/{purchase_id}/close`) **e Cancelar compra** (**sem frame**: motivo de 10 a 500; `PURCHASE_HAS_RECEIPTS`, `PURCHASE_IS_DRAFT`, `PURCHASE_ALREADY_CANCELLED`).
9. **Compra Concluída / Cancelada** (**sem frame**) — somente leitura, com os Pedidos, as entregas, a trilha de recebimentos (ativo, estornado, `replaces_receipt_id` da correção, `reversal_movement`) e o motivo do cancelamento; na Concluída, Estornar e Corrigir continuam para o admin.

Responsivo: celular e computador (P-03, "uso fácil"); a busca mais adicionar em até 2 toques (V2 §12).

## Pendências que as specs da Onda 1 resolvem ou registram

- ~~Constraint `(company_id, id)` em `inventory_items`~~: decidida na Inventory 53 (D1), com a recomendação A da pergunta Q1 (aprovada).
- ~~Como obter consumo por ciclo no `stock_count` (parcial, estornado)~~: Stock-Count 39 §6.1.
- Nomes finais de menu e termos na tela: ficam para o design.
- ~~Leituras de fornecedor e preço para o compra~~: Inventory 55. ~~Recebimento com fornecedor desvinculado ou inativado~~: Purchasing 04 D2 (Q4). ~~Índice em `stock_movements.supplier_id`~~: não precisa (Inventory 55 D4).

## Ondas seguintes

- **Onda 3 (gestão):** recorrência (com o status gravado "Expirado" e a chave por recorrência e período), Visão Geral completa e Análise de preços.
