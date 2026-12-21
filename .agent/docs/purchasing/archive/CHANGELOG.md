# purchasing — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

## 2026-12-19 — Purchasing 12: filtros e cartões da Visão Geral (backend)
**Módulos afetados:** purchasing (backend). Sem migração (os índices vieram na Purchasing 10).
### Adicionado
- `GET /purchases` com `date_from`, `date_to` (dia local de São Paulo, inclusive; `date_to` antes de `date_from` dá `422` em `date_to`) e `supplier_id` (compras com ao menos uma linha do fornecedor; de outra empresa, lista vazia). O período vale pela data da compra (`placed_at`) e, com `status=draft`, pela criação. Os filtros entram no mesmo `_list_filter` da página e do total; o número de consultas não muda.
- `GET /purchases/summary`: `month`, `placed_count` (Feitas e Concluídas do mês, sem canceladas), `purchased_total` (recebimentos ativos pela data da entrega, Q3 A), `awaiting_receipt_count` e `draft_count` (qualquer mês), numa só consulta.
- `services/periods.py`: dia e mês locais como instantes UTC; o fuso da sessão do banco não muda o resultado.
### Verificado
- Casos 01 a 30 (`test_purchases_overview.py`, `test_periods.py`); suíte completa do backend (ver o resumo).

## 2026-12-19 — Purchasing 11: origem da compra (backend)
**Módulos afetados:** purchasing (backend). Sem migração (as colunas vieram na Purchasing 10) nem rota nova.
### Adicionado
- `POST /purchases` aceita `source_list_id`: a lista é lida com `FOR KEY SHARE` (a exclusão a trava com `FOR UPDATE`, sem deadlock) e a compra grava a origem com a cópia do nome de agora. Lista inexistente ou de outra empresa: `404 PURCHASE_LIST_NOT_FOUND` com `field=source_list_id`, nada gravado e o contador `CP-` intacto; lista Inativa é aceita.
- `source_list` (`id`, `name`; `id` nulo depois de excluir a lista; `null` sem origem) em `PurchaseOut` e `PurchaseListOut`, sem consulta a mais. O `PATCH` não aceita `source_list_id` (`422`).
### Verificado
- Casos 01 a 14 de `test_purchase_origin.py`; suíte completa do backend (ver o resumo).

> Entradas anteriores a 2026-12-19: [`archive/CHANGELOG.md`](../archive/CHANGELOG.md).

## 2026-12-19 — Purchasing 10: listas de compra e a migração da Onda 3 (backend)
**Módulos afetados:** purchasing (backend), com a [Inventory 55 Revisão 3](../../../specs/inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (`LastPurchase.quantity_base`) feita antes.
### Adicionado
- Listas de compra: `GET/POST /purchase-lists` e `GET/PATCH/DELETE /purchase-lists/{list_id}` (admin e estoquista). A lista guarda nome, descrição, calendário indicativo (diária, semanal, quinzenal, mensal; fuso de São Paulo gravado) e os insumos em ordem; não gera rascunho nem expira. `PATCH` com `expected_updated_at` muda dados, situação (Ativa/Inativa) e a lista completa de insumos; só os insumos que entram são conferidos (o inativado depois não trava a lista).
- Leitura: `next_dates` (até duas) e `due_today` calculados a cada resposta; por insumo, o fornecedor mostrado (o da última compra, mesmo inativo ou desvinculado; sem histórico, o de menor preço), a última compra (quantidade, preço e data), o preço de referência e o `problem` (`item_inactive`, `supplier_unavailable`). Revisão 2: `last_purchase` (última compra feita a partir da lista, sem rascunho) na linha e no detalhe, `supplier_names` e `suppliers_count` na linha. Número fixo de consultas para qualquer número de insumos ou listas.
- Erros novos: `PURCHASE_LIST_NOT_FOUND`, `PURCHASE_LIST_NAME_TAKEN`, `PURCHASE_LIST_CHANGED`, `PURCHASE_LIST_LIMIT_REACHED` (50 por empresa), `PURCHASE_LIST_STARTS_IN_PAST`.
- Migração `7d6ec646cf40` (encadeada em `345c6ac08893`): tabelas `purchase_lists` e `purchase_list_items`, `purchases.source_list_id` e `source_list_name` (FK composta `RESTRICT`, `CHECK` da cópia do nome) e os índices da Visão Geral (`ix_purchases_company_placed`, `ix_purchases_company_source_list`, `ix_purchase_items_company_supplier`, `ix_purchase_receipts_company_active_received`). Nenhum `CHECK` existente muda; as compras da Onda 2 ficam com a origem nula.
- Excluir a lista limpa a origem das compras (`FOR UPDATE` na lista; a cópia do nome fica). Nenhuma rota grava a origem ainda: é a [Purchasing 11](../../../specs/purchasing/completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md).
### Verificado
- Casos 01 a 63 (calendário, rotas, constraints, concorrência, migração); ver o resumo e o estado do `downgrade` na spec.

## 2026-12-19 — Onda 3: respostas Q-F1 a Q-F3 e Revisão 2 da Purchasing 10
**Módulos afetados:** purchasing (specs e docs). Sem código de produção.
### Decisões (usuário)
- **Q-F1 B:** a lista de listas mostra a última compra feita com a lista e os fornecedores; o detalhe, a última compra. Reabre a decisão leve 8 (só a **última**, sem histórico).
- **Q-F2 A:** prévia da próxima compra calculada na tela. **Q-F3:** cartões da Visão Geral sem legenda e sem atalhos (como o frame).
### Alterado
- [Purchasing 10](../../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) **Revisão 2**: `last_purchase` (`PurchaseListLastOrderOut`) na linha e no detalhe, `supplier_names` e `suppliers_count` na linha; casos 56 a 63; sem migração nova.
- Specs de frontend [14](../../../specs/purchasing/completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md), [15](../../../specs/purchasing/completed/SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md), [16](../../../specs/purchasing/completed/SPEC-16-FRONT-PURCHASE-LIST-FORM-PURCHASING.md) e [18](../../../specs/purchasing/completed/SPEC-18-FRONT-OVERVIEW-PURCHASING.md) com as respostas; índice e roteiro atualizados. As specs de frontend continuam em backlog, a aprovar uma a uma.

## 2026-12-19 — Onda 3: specs de frontend (Purchasing 14 a 19) e roteiro proposto
**Módulos afetados:** purchasing (specs e docs). Sem código de produção.
### Adicionado
- Specs de frontend da Onda 3, em backlog e **não aprovadas**: [Purchasing 14](../../../specs/purchasing/completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (base das listas e Fornecedores em `/compras/fornecedores`, com redirecionamento das rotas antigas), [15](../../../specs/purchasing/completed/SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) (Listas de compra: lista e detalhe), [16](../../../specs/purchasing/completed/SPEC-16-FRONT-PURCHASE-LIST-FORM-PURCHASING.md) (Nova lista e Editar lista, inativar e excluir), [17](../../../specs/purchasing/completed/SPEC-17-FRONT-PURCHASE-FROM-LIST-PURCHASING.md) (Nova compra a partir da lista, sobre o rascunho da Purchasing 06), [18](../../../specs/purchasing/completed/SPEC-18-FRONT-OVERVIEW-PURCHASING.md) (Visão Geral: cartões, filtros de período e fornecedor, botões e menu ⋯ por situação) e [19](../../../specs/purchasing/completed/SPEC-19-FRONT-PRICE-ANALYSIS-PURCHASING.md) (Análise de preços), cada uma com o Inventário do Figma e a tabela campo do frame × campo da API.
- [`ROTEIRO-IMPLEMENTACAO-ONDA-3.md`](../../../specs/purchasing/ROTEIRO-IMPLEMENTACAO-ONDA-3.md), **proposto**: ordem B0 a B4 e F1 a F6, gate e verificação final; seção da Onda 3 no [índice](../../../specs/purchasing/README.md) com rotas e dependências.
### Pendente (decisões do usuário)
- **Q-F1:** o frame das listas mostra a "última compra" da lista e os "fornecedores", que a Purchasing 10 não tem (decisão leve 8). Recomendação C: Revisão 2 da Purchasing 10 só com a última compra.
- **Q-F2:** prévia da próxima compra no formulário (recomendação A: calcular na tela). **Q-F3:** legenda e atalho dos cartões da Visão Geral (recomendação A: os textos aprovados).
- Desenhos mínimos sem frame marcados "proposta, a aprovar" (Nova lista, diálogos, estados, menu ⋯ das situações sem frame, celular). Comparação visual com os frames: não verificada (o Figma MCP leu estrutura e textos; a imagem é bloqueada pelo proxy).

## 2026-12-19 — Onda 3: volta do design, revisões das specs de backend (Revisão 1)
**Módulos afetados:** purchasing (specs e docs), inventory (nota de revisão na Inventory 55). Sem código de produção.
### Alterado
- A **recorrência virou "Lista de compra"** e não gera rascunho (decisão 1 do design). [Purchasing 10](../../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) reescrita (só os insumos; `next_dates` e `due_today` calculados na leitura; situação Ativa/Inativa no `PATCH`; migração sem `expired`) e [Purchasing 11](../../../specs/purchasing/completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) reescrita (sai a geração e o "Expirado"; fica a origem da compra, `source_list`). Os arquivos foram renomeados.
- [Purchasing 12](../../../specs/purchasing/completed/SPEC-12-OVERVIEW-PURCHASING.md): sai o `status=expired`; atalho "Listas de compra". [Purchasing 13](../../../specs/purchasing/completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md): `quantity_effect`, `without_reference_paid`, `not_received_estimated` e `estimated_total` por linha, para o texto do "resto da diferença".
- [Inventory 55](../../../specs/inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) **Revisão 3** (`LastPurchase.quantity_base`); notas nas concluídas [Purchasing 02](../../../specs/purchasing/completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (origem; a quantidade zerada fica só na tela, o `CHECK` não muda) e [Purchasing 05](../../../specs/purchasing/completed/SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (menu ⋯ por linha, para a spec de frontend da Onda 3).
### Adicionado
- [`figma/REVISOES-ONDA-3.md`](../figma/REVISOES-ONDA-3.md): o que o design mudou, por spec, com as decisões leves a confirmar.
### Decisões
- Usuário (2026-12-19): última compra com quantidade → **estender o `inventory`** (Inventory 55 Revisão 3). Quantidade zerada: opção (a), só na tela, como decisão leve (a Purchasing 06 já bloqueia o salvamento em branco).
### Pendente
- Specs de frontend da Onda 3 (com o Inventário do Figma), índice final e `ROTEIRO-IMPLEMENTACAO-ONDA-3.md` (skill `series` §6, itens 3 a 6).

## 2026-12-19 — Onda 3: specs de backend de Compras (Purchasing 10 a 13)
**Módulos afetados:** purchasing (specs de backend, índice). Sem código de produção.
### Adicionado
- [Purchasing 10](../../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) (recorrências: cadastro, calendário diário, semanal, quinzenal e mensal, pausar, reativar, excluir; a migração única da Onda 3), [11](../../../specs/purchasing/completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (`POST /recurrences/generate`: o rascunho da ocorrência mais recente e o anterior "Expirado" na mesma transação; `PURCHASE_EXPIRED`), [12](../../../specs/purchasing/completed/SPEC-12-OVERVIEW-PURCHASING.md) (Visão Geral: período e fornecedor em `GET /purchases`, cards em `GET /purchases/summary`) e [13](../../../specs/purchasing/completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md) (Análise de preços da compra Concluída).
- No índice: endpoints, mapa de dependências, perguntas Q1 a Q4 (specs escritas com a recomendação A), decisões leves e a lista de telas e estados da Onda 3 para o design.
### Decisões
- Usuário (2026-12-19): "aprovo todas as recomendações": Q1 A (recorrência guarda a quantidade), Q2 A (rota própria de geração), Q3 A (valor comprado = recebimentos ativos pela data da entrega), Q4 A (impacto sobre a quantidade recebida), as 13 decisões leves e Fornecedores no menu Compras (mover, com redirecionamento; fica para o design e o frontend).

## 2026-12-19 — Onda 2 de Compras: verificação no navegador com o backend real

- Verificado com backend e Vite locais (Playwright, 1280 e 390 px, sem overflow horizontal): lista, Nova compra, salvar, "Fazer compra", entregas por Pedido (com "Não veio" e fornecedor inativo), Movimentações com a origem Compras, corrigir valor (senha errada e certa), cancelar recebimento, "Concluir compra", "Cancelar compra" e duas abas no mesmo rascunho.
- Corrigido o que a verificação achou: na segunda entrega de uma compra (Pedido que continua com pendentes) o editor quebrava no render e o resumo ficava velho; ver `learn/2026-12-19-response-arrives-before-the-record-closes.md` e a Revisão 3 da Purchasing 08.
- Não verificado no navegador: estoquista e cozinheiro, a Sugestão com base de consumo e a comparação com os frames do Figma.

## 2026-12-19 — Purchasing 09: ajustes e encerramento da compra (frontend)

- Barra de ações no fim da tela (`PurchaseActionsBar`): "Concluir compra" (cancela os pendentes com um motivo) e "Cancelar compra" (com motivo; desabilitado com recebimento ativo, com a dica visível; também na Concluída sem recebimento ativo).
- Menu ⋯ das linhas recebidas, só para o admin (Feita e Concluída): "Corrigir valor" (estorno mais Entrada nova) e "Cancelar recebimento" (estorno), ambos com motivo e senha; erros pelo `code` (senha no campo, `INSUFFICIENT_STOCK` no diálogo, "alguém mudou a compra" fecha, relê e avisa; "Corrigir sem fornecedor" depois da recusa do fornecedor).
- Compra Concluída e Cancelada em leitura: subtítulo, aviso com o motivo, Pedidos cancelados, trilha na linha ("Corrigido em … · antes …", "Recebimento cancelado · motivo"); a linha estornada continua na sua entrega.
- `purchaseService.closePurchase`, `cancelPurchase`, `cancelReceipt`, `correctReceipt`; `deliveryLines` virou `deliveryLinesWithTrail`.
- Não verificado: navegador e pilha real (só Vitest, vue-tsc e lint).

## 2026-12-19 — Purchasing 08: Receber compra (frontend)

- A compra Feita em `/compras/:purchaseId` (`PurchaseReceive`): cabeçalho, resumo com progresso e totais (`ReceiveSummaryCard`), um cartão por Pedido na ordem parcial, aguardando, "Sem fornecedor" e entregue (`SupplierOrderCard`), faixas de entrega com "Ver itens" (`DeliveryStrip`).
- "Receber entrega" abre o registro (`DeliveryLinesEditor`): quantidade recebida, valor total pago ou "Não veio"; um registro por vez. "Registrar entrega" abre "Confirmar entrega" (`ConfirmDeliveryDialog`) com data e hora de agora e "Recebido por". A entrega manda todos os pendentes do Pedido, em `received` ou `missed`.
- Fornecedor inativo (selo, aviso e "Receber sem fornecedor" marcado) e desvinculado (alerta depois da recusa, reenvio com `without_supplier`); erros da entrega no lugar certo pelo `code`; sair ou trocar de Pedido com registro começado pergunta.
- `purchaseService.receiveDelivery`; os schemas da compra ganham `orders`, entregas, recebimentos e `missed_delivery`.
- Não verificado: navegador e pilha real (só Vitest, vue-tsc e lint).

## 2026-12-19 — Transactions 22: Movimentações mostra a origem Compras

- A lista de Movimentações aceita `origin: "purchasing"`, filtra por "Compras" e liga `CP-NNNN` à compra; a Entrada de compra só se estorna pela compra (ver `docs/transactions/CHANGELOG.md`).

## 2026-12-19 — Purchasing 07: Sugestão de Compras no rascunho (frontend)

- Cartão "Sugestão de Compras" entre "Dados da compra" e "Insumos da compra" (`RecommendationsCard`, `RecommendationRow`): as 4 primeiras e "Ver todas as N", estoque, uso médio e um selo por linha ("Acaba em ~N dias" com a previsão, ou "Abaixo do mínimo"), estados de carregando, erro (sem travar o rascunho), sem base, nenhuma sugestão e todas incluídas.
- "Incluir" põe o insumo na compra com o fornecedor sugerido e a quantidade em branco (foco na quantidade); a sugestão sai do cartão e volta se a linha for removida.
- `DraftLine.packages` aceita `null` (linha vinda da sugestão): os fardos são lidas ao abrir a linha (`GET /inventory/items/{id}`, `useItemPackages`) e o preço de referência chega com a lista de fornecedores.
- `purchaseService.getRecommendations` e `getItemPackages`; chaves `recommendations` e `itemPackages`.
- Não verificado: navegador e pilha real (só Vitest, vue-tsc e lint).

## 2026-12-19 — Purchasing 06: Nova compra e rascunho (frontend)

- Telas `/compras/nova` e `/compras/:purchaseId` (`PurchaseView` → `PurchaseDraftEditor`): dados da compra, busca de insumos (mínimo 2 letras, "Já na compra"), linhas com quantidade por unidade ou fardo, fornecedor e preço de referência, estimativa e total, barra com Descartar, Salvar rascunho e Fazer compra, confirmações e "Sair sem salvar?".
- `purchaseService` ganha `getPurchase`, `createPurchase`, `updatePurchase`, `confirmPurchase`, `discardPurchase`, `listPurchaseItemOptions` e `listItemSuppliers`; erros da API viram erros de campo por `code` (`PURCHASE_CHANGED` pede recarregar, `PURCHASE_NOT_DRAFT` recarrega).
- Compra já feita mostra um ramo provisório ("Esta compra já foi feita.") até a Purchasing 08. O aviso de rascunho descartado aparece na lista (`history.state.notice`).
- Não verificado: navegador e pilha real (só Vitest, vue-tsc e lint).

## 2026-12-19 — Purchasing 05: base da Onda 2 e lista de Compras (frontend)
**Módulos afetados:** purchasing (frontend), nav (`/compras`). Sem backend novo.
### Adicionado
- `/compras` deixa de ser placeholder: rota-mãe `compras` (só admin e estoquista; o cozinheiro perde o item do menu e cai em `forbidden`) com a lista `compras-lista`, abas Compras e Rascunhos, situação (Feitas, Concluídas, Canceladas), busca por nome ou código, paginação e filtros na URL, cartões no celular e os estados de carregando, erro, vazio e sem resultado.
- `purchaseService.listPurchases`, schemas da compra e dos filtros, `purchasingKeys.purchases*`, rótulos e selos de situação (`PurchaseStatusBadge`, "Recebendo" em azul) e os nomes de rota `compras-nova` e `compras-compra` (as rotas entram nas Purchasing 06 e 08).
### Removido
- `PurchasingView` (o placeholder).
### Verificado
- Vitest inteiro (3008 testes), `vue-tsc -p tsconfig.app.json` e lint sem achados. No navegador e contra a pilha real: não verificado (ver o resumo da série).

## 2026-12-19 — Purchasing 04: entrega por Pedido, estorno, correção e Concluir compra (backend)
**Módulos afetados:** purchasing (backend), inventory (`apply_price` com `take_ownership`, Inventory 54 Revisão 1). Sem migração.
### Adicionado
- Rotas `POST /purchases/{id}/deliveries` (um Pedido por vez, tudo ou nada, com "Não veio", `without_supplier` e a data do fato), `.../items/{item_id}/cancel-receipt` e `.../correct` (admin, com senha; a Entrada nova antes do estorno da antiga) e `POST /purchases/{id}/close` (cancela os pendentes com motivo).
- `PurchaseOut` com recebimentos, entregas, `received_total`, `active_receipts`, diferença recebida e `missed_delivery`; conclusão automática da compra; travas compra → insumos (em lote, por id) → fornecedor → vínculo.
### Alterado
- Inventory: `apply_price(take_ownership=True)` na Entrada: o mesmo custo confirmado por uma Entrada mais nova passa a ser dela (sem histórico novo), e o estorno da antiga não mexe no preço (a Revisão 1 da Inventory 54 estava na spec e faltava no código).
### Verificado
- 76 testes novos (casos 01 a 51 e a 38 da Inventory 54 Revisão 1); concorrência dos casos 44 e 50 provada sem a trava.

## 2026-12-18 — Purchasing 03: Insumos importantes (backend)
**Módulos afetados:** purchasing (backend). Sem migração.
### Adicionado
- `GET /api/v1/purchasing/purchases/recommendations`: os insumos brutos e ativos que entram por cobertura abaixo de 7 dias ou saldo projetado abaixo do mínimo, por menor cobertura, até 50 (`total` antes do corte), com saldo projetado, uso diário, janela do consumo e fornecedor sugerido. Sem quantidade nem valor sugeridos. Sem base de consumo vira `consumption_base = "none"`, não erro.
- `services/recommendations.py` (regras puras `evaluate` e a leitura, com número fixo de consultas) e `schemas/recommendations.py`.
### Alterado
- `stock_projection.days_since` nunca devolve dias negativos (corte à frente do relógio conta como agora).
### Verificado
- 27 testes novos (casos 01 a 26) e a suíte do backend.

## 2026-12-18 — Purchasing 02: compra e rascunho (backend)
**Módulos afetados:** purchasing (backend). Sem migração.
### Adicionado
- Rotas de `/api/v1/purchasing/purchases`: criar rascunho, listar (sem `status`: Feito, Concluído e Cancelado), detalhe, editar (lista completa de linhas, token `expected_updated_at`, `PURCHASE_CHANGED`), confirmar ("Feito", copia de novo e congela as linhas e o total), descartar o rascunho (`DELETE`, apaga), cancelar com motivo e a busca de insumo (`item-options`, até 20, com fornecedor sugerido e preço de referência).
- O detalhe devolve os **Pedidos** (`orders[]`, um por fornecedor e "Sem fornecedor", derivados das linhas, com vendedor principal e situação do fornecedor) e, no rascunho, o contexto de estoque de cada linha (`category`, `stock`, `last_purchase`, `packages`; Revisão 2), com número fixo de consultas.
- Serviços `pricing` (decisão 11), `purchase_lines`, `stock_projection` (funções puras), `purchases` e `purchase_reads`; trava da compra `FOR NO KEY UPDATE`.
### Verificado
- 94 testes novos (casos 01 a 75) na suíte do backend; os de concorrência falham sem a trava.

## 2026-12-18 — Purchasing 01: fundação do módulo (backend + migração)
**Módulos afetados:** purchasing (backend + migração `345c6ac08893`). Sem rota.
### Adicionado
- Módulo `backend/src/modules/purchasing/` (`public.py` vazio, `constants`, `dependencies` com `PurchasingContext`, `errors.forbidden_role`, `database/model` e `repository`).
- Tabelas `purchases`, `purchase_items`, `purchase_deliveries`, `purchase_receipts` e `purchase_counters`, com FKs compostas para `inventory_items` e `suppliers`, o código `CP-NNNN` por empresa (contador por upsert) e as constraints dos status. O `downgrade` apaga as cinco (e todas as compras).
### Verificado
- 23 testes novos (casos 01 a 22; os 15 e 16 num banco de teste isolado, com diff de schema no `downgrade`) e a suíte do backend.

## 2026-12-18 — Purchasing 02 Revisão 2: dados de estoque na linha do rascunho (spec)
**Módulos afetados:** purchasing (Purchasing 02 e 03, specs). Sem código de produção.
### Alterado
- Purchasing 02: `PurchaseItemOut` ganha `category`, `stock` (`balance`, `projected_balance`, `daily_consumption`, `coverage_days`), `last_purchase` e `packages`, só no detalhe do rascunho e lidos na hora (D13, §6.7b, casos 67 a 75). Usuário aprovou (P2 A). O formato é o do §7.1 da Purchasing 06.
- Purchasing 03: as fórmulas de projeção passam a `services/stock_projection.py`, compartilhado com a 02; regras e casos iguais.

## 2026-12-18 — Onda 2: specs de frontend de Compras (Purchasing 05 a 09) e Transactions 22
**Módulos afetados:** purchasing (specs de frontend, índice, roteiro), transactions (Transactions 22, spec). Sem código de produção.
### Adicionado
- Purchasing 05 (base da Onda 2 e lista de Compras em `/compras`, abas Compras e Rascunhos), 06 (Nova compra e rascunho), 07 (Sugestão de Compras), 08 (Receber compra: Pedidos, entrega, "Confirmar entrega") e 09 (Corrigir valor, Cancelar recebimento, Concluir e Cancelar compra, compra fechada em leitura), todas aprovadas pelo usuário.
- Transactions 22: Movimentações aceita a origem `purchasing` (filtro "Compras", link `CP-NNNN`); sem ela, a primeira Entrada de compra quebra a lista.
- [`ROTEIRO-IMPLEMENTACAO-ONDA-2.md`](../../../specs/purchasing/ROTEIRO-IMPLEMENTACAO-ONDA-2.md) e o aprendizado sobre campos do frame sem campo na API.
### Decisões
- Usuário (2026-12-18): P1 A (Transactions 22), P2 A (Revisão 2 da Purchasing 02 para a linha do rascunho: `category`, `stock`, `last_purchase`, `packages`; **pendente**, com a coordenadora), P3 (sem telefone do vendedor no rascunho), divisão em cinco specs e desenhos sem frame pelas recomendações (lista com abas, entrega na unidade da compra, fornecedor inativo avisado antes e desvinculado depois, botões no fim da tela, "Fazer compra").
- `/compras` passa a ser só de admin e estoquista: o cozinheiro perde o item "Compras" do menu (decisão 3).

## 2026-12-18 — Compras: "Pedidos" viram Compras e Pedido é o grupo do fornecedor (specs)
**Módulos afetados:** purchasing (specs de backend, docs), inventory (Inventory 55, spec), stock-count (Stock-Count 39, texto). Sem código de produção.
### Alterado
- Acordo: decisão 2 corrigida (a requisição é a **Compra**, `CP-NNNN`) e decisão 22 nova (**Pedido** = grupo do fornecedor dentro da compra, derivado; entrega com tabela própria; Concluir e Cancelar valem para a compra inteira).
- Purchasing 01 a 04 renomeadas e revisadas (Revisão 1): `/purchases`, `purchases*`, `PURCHASE_*`, `orders[]`, `purchase_deliveries`, `POST .../deliveries` (entrega por Pedido, "Não veio" pendente), `POST .../close` (Concluir compra); a Purchasing 03 perde quantidade e valor sugeridos. A spec 02 mudou de nome de arquivo (`SPEC-02-PURCHASES-DRAFTS-PURCHASING.md`).
- Inventory 55: `get_supplier_summaries` (vendedor principal e telefone do fornecedor).
### Adicionado
- `figma/REVISOES-ONDA-2.md` (revisões pedidas pelo design da Onda 2) e o aprendizado do vocabulário.
### Decisões
- Os frames do Figma continuam com "Pedido"; servem só de exemplo e base, e o padrão do sistema prevalece (`figma/LINKS.md`).

## 2026-12-18 — Purchasing 04: insumos e preços no Editar fornecedor (frontend)
**Módulos afetados:** purchasing (frontend).
### Adicionado
- Cartão "Insumos e preços" no Editar fornecedor: tabela paginada de vínculos (insumo, SKU e categoria, preço por unidade de exibição, data e origem da última atualização), busca de insumos para vincular ("Já vinculado" e "Limite de 20 fornecedores" desabilitados), diálogo "Editar preço" (com "Limpar preço"), desvincular desfazível e "Informar preço" nos insumos sem preço.
- Alterações de vínculo, preço e desvínculo ficam pendentes (selos "Novo" e "Alterado"), contam na barra e vão no Salvar único como bloco `items` (`link`, `set_price`, `unlink`) só com a diferença; erros por insumo, inclusive de outra página.
- Fornecedor inativo: busca desabilitada; vincular com Situação "Inativo" é barrado antes de enviar.
- `listSupplierItems` e `listItemOptions` no `service`, schemas `supplier-item` e `supplier-price`, `usePendingItemChanges`, `useSupplierItems`, `useItemOptions`.
### Alterado
- `useSupplierEditForm` é dono das alterações pendentes e entrega um `EditSubmission` ao Salvar; `useSaveSupplier` aceita `items` e devolve `itemErrors`.
### Decisões
- API simulada na verificação no navegador; a pilha real não foi exercitada (sem Docker no ambiente).

## 2026-12-18 — Purchasing 03: editar fornecedor (frontend)
**Módulos afetados:** purchasing (frontend).
### Adicionado
- Tela `/estoque/fornecedores/:supplierId` ("Fornecedor" no breadcrumb): cabeçalho com nome, selo e datas; cartões de dados (com Situação Ativo/Inativo) e de vendedores; barra fixa com "N alterações pendentes", "Descartar alterações" e "Salvar alterações".
- Salvar único: um `PATCH` com `expected_updated_at` e só o que mudou (`vendors` como lista completa). `SUPPLIER_CHANGED` e `VENDOR_NOT_FOUND` mostram o alerta "Recarregar e descartar minhas alterações" sem perder o digitado; erros de nome e de telefone por campo e por linha; confirmações de inativar, descartar e sair.
- Aviso "Fornecedor cadastrado…" quando a tela abre vinda do Cadastrar; ponto de encaixe da seção de insumos (Purchasing 04) e `items` já aceito no corpo.
### Decisões
- O fornecedor é uma fotografia (`staleTime: Infinity`, sem refetch ao voltar o foco): o `updated_at` dela é o token do Salvar.

## 2026-12-18 — Purchasing 02: cadastrar fornecedor (frontend)
**Módulos afetados:** purchasing (frontend).
### Adicionado
- Tela `/estoque/fornecedores/novo` ("Cadastrar fornecedor"): nome e descrição (contador `N/500`), vendedores no padrão dos fardos (nome, telefone com máscara, rádio "Principal", lixeira, botão tracejado, até 10) e o aviso "Insumos e preços". O primeiro vendedor nasce principal e a lixeira do principal fica desabilitada enquanto há outros.
- Erros por `code`: `SUPPLIER_ALREADY_EXISTS` no campo Nome; `VALIDATION_ERROR` por campo e por linha (`vendors.1.phone`); alerta geral nos demais.
- Saída com dados preenchidos pede "Descartar o cadastro?" (`useLeaveGuard`, também no fechamento da aba). Depois de salvar abre o Editar do novo fornecedor com `state.created` (a rota do Editar entra na Purchasing 03).
- `createSupplier` no `service`, `supplier-form.schema.ts`, `useCreateSupplier`, `SupplierDataFields` e `SupplierVendorsEditor`, reaproveitados na edição.
### Decisões
- Rádio "Principal" nativo (`<input type="radio">`), sem `reka-ui` (Revisão 2 da spec).

## 2026-12-18 — Purchasing 01: base de Fornecedores e Lista (frontend)
**Módulos afetados:** purchasing (frontend); inventory (frontend: botão na Visão Geral e `createInventoryRoutes`); nav (rota `/estoque/fornecedores`).
### Adicionado
- Lista de fornecedores em `/estoque/fornecedores` (admin e estoquista; o cozinheiro cai em `forbidden`): busca por fornecedor ou vendedor, filtro de situação, vendedor principal com telefone, nº de vendedores e de insumos, menu ⋮ com "Editar fornecedor", cartões no celular e os estados de carregando, erro, vazio e sem resultado. Filtros na URL (`busca`, `situacao`, `pagina`).
- Base da feature `purchasing`: `service.ts` (`listSuppliers`), schemas zod (`supplierSchema`, `vendorSchema`), `purchasingKeys`, constantes de limite.
- Botão "Fornecedores" na Visão Geral de Estoque (só admin e estoquista).
### Alterado
- `createInventoryRoutes(extraChildren)` no `inventory`; o `router.ts` pendura `supplierRoutes` sob `estoque`. `/compras` segue o placeholder.
### Decisões
- Fornecedores ficam no menu Estoque até a Onda 3 (decisão do usuário, Revisão 1 da spec).
- Selo de situação com ponto e linha inativa esmaecida, como no frame; o rodapé usa `BaseTableFooter` (UI-04), não o texto do frame.
