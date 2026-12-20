# Purchasing — Histórico de alterações

## 2026-12-20 — Nomenclatura: "embalagem" passa a se chamar "fardo"
Troca de terminologia nos textos, nas mensagens da API, nos testes, nas specs e nos docs deste módulo, sem mudança de comportamento. Detalhes no [Inventory](../inventory/CHANGELOG.md).

## 2026-12-19 — Barra de ações compartilhada (UI 18)
**Módulos afetados:** purchasing (frontend)
### Alterado
- As barras do rascunho, da lista, do fornecedor e do recebimento, e o Novo fornecedor, usam a `BaseActionBar`. O Recebimento e o Novo fornecedor passam a flutuar (revisão da Purchasing 09 D1).

## 2026-12-19 — Ajustes da Visão Geral e da Sugestão de Compras (frontend, trilha leve)
**Módulos afetados:** purchasing (frontend e backend). Revisão das Purchasing 02, 07, 10, 16 e 18.
### Alterado
- Cartões da Visão Geral com o ícone colorido: valor em verde (`success`), aguardando recebimento em âmbar, os demais em cinza. Os rótulos passaram a **"Valor de compras no mês"** e **"Compras concluídas"** (só o rótulo, a pedido: o número continua sendo `placed_count`, compras feitas ou concluídas no mês, sem mudança no backend).
- Filtro de período como em Movimentações: um seletor (Todo o período, Hoje, Últimos 7 dias, Este mês, Personalizado) e, em "Personalizado", o calendário de dois dias. Na URL: `?periodo=hoje|7-dias|mes|personalizado` (e `de`/`ate` só no personalizado, os dois dias juntos). Sem `periodo` vale o período todo, como antes. Os presets viram `date_from`/`date_to` no dia de São Paulo ao consultar a lista (`purchasePeriodDays`). A Purchasing 18 aceitava `?de=&ate=` soltos: esse endereço agora vale o período todo.
- Sugestão de Compras: cartão na cor da marca em tom bem suave (antes âmbar); cabeçalho de colunas único (Insumo, Estoque, Uso médio, Previsão) e linhas em colunas de largura fixa (`RECOMMENDATION_COLUMNS`), para os valores manterem a posição; no celular cada valor leva o nome embaixo, como antes.
- Quantidades da Sugestão com duas casas (`5,66 kg`, `3,70 kg/dia`, `mínimo 5,00 L`) e a unidade `un` sempre inteira (`6 un`), arredondando para o mais próximo (`quantityText`).
- Formulário da lista de compra: em "Quando comprar" os dias da semana ficam ao lado de "Frequência" (embaixo dela no celular) e "Começa em" fica sempre numa linha abaixo; em lista nova, "Começa em" acompanha o primeiro dia que cai num dos dias escolhidos (`nextWeekdayDate`) até o usuário digitar uma data, e volta a hoje fora do semanal; a lista salva não muda sozinha.
- Cartão "Insumos da lista": o cabeçalho vem primeiro, depois a busca, depois a tabela, com o mesmo espaçamento (a busca entra pelo slot `toolbar` da tabela).
- Insumo recém-incluído na lista mostra a **última compra** que a busca já traz ("6 kg · 18/12", ou "Sem compras ainda") em vez de "—"; a busca de insumos devolve `last_purchase` (`quantity_display`, `unit_price`, `date`), e a linha do rascunho vinda da busca mostra "Última compra" com preço e data em vez de "Sem compra" (`OptionLastPurchaseOut` no backend).
- Registro da entrega: cabeçalho de colunas (Insumo, Quantidade recebida, Valor total pago (R$), Situação) sobre linhas de colunas fixas (`DELIVERY_COLUMNS`); cada linha diz "Pedido: N kg" sob o nome (antes só aparecia quando a quantidade mudava); no celular os rótulos ficam sobre os campos.
- Compra Concluída: o alternador "Entregas · Análise de preços" ocupa só a largura das opções (`self-start`), não a linha toda.
- **Backend (contrato):** `GET /purchasing/purchases/item-options` e os itens de `GET /purchasing/purchase-lists/{id}` ganharam `projected_balance`, `daily_consumption` e `coverage_days` (nulos sem base de consumo, como em `LineStockOut`). O cálculo saiu de `build_draft_context` para `services/line_stock.py` (`read_line_stocks`), compartilhado pelo rascunho, pela busca e pela lista, sem consulta a mais por item. No frontend, `lineFromOption`, `lineFromListItem` e `listItemFromOption` levam os três números para a linha: o "Uso por dia" e a "Previsão de acabar" aparecem no rascunho vindo de "Fazer compra" ou da busca, antes de salvar.
## 2026-12-19 — Purchasing 19: Análise de preços da compra Concluída (frontend)
**Módulos afetados:** purchasing (frontend). Sem mudança de contrato nem de backend.
### Adicionado
- Na compra **Concluída**, o alternador "Entregas · Análise de preços" (`?vista=analise`, gravada com `router.replace`; ignorada nas outras situações). A Análise lê `GET /purchasing/purchases/{id}/price-analysis` (`usePriceAnalysis`, `price-analysis.schema.ts`) só com a vista aberta.
- `PriceAnalysisPanel`: resumo Estimado, Pago e Diferença (vermelha quando pagou mais, verde quando pagou menos), barra de dois segmentos (`PriceAnalysisBar`, `role="img"`), legenda com "N% do estimado", a explicação do efeito do preço ("Os preços subiram/baixaram R$ X (Y%) nos N insumos comparados.") e o resto da diferença (insumo sem referência, o que não veio, a quantidade); um `PriceAnalysisOrderCard` por Pedido ("Sem fornecedor" por último) com a tabela por insumo, selos "Sem referência", "Não veio" (com o motivo), "Valor corrigido" e o efeito no Pedido; cartões no celular.
- Estados: carregando, erro com "Tentar novamente", `PURCHASE_NOT_COMPLETED` (alerta informativo e a compra é relida), nada recebido e redução de preço.
- Os textos só escolhem entre as parcelas da resposta (`signedMoney`, `signedPercent`, `impactTone`, `paidShareText`, `priceEffectText`, `restText`, `analysisOrderLines` em `utils.ts`); a única conta é a razão pago/estimado do texto.
### Verificado
- Casos 1 a 27 mais extras; suíte completa do frontend (452 arquivos, 3537 testes), `vue-tsc`, `lint` e `check_harness.py` limpos.
- Navegador com a pilha real (Purchasing 13 com a Revisão 1) em 1280 e 390 px. Não verificado no navegador: `PURCHASE_NOT_COMPLETED` e a comparação com o frame `2149:2717`.

## 2026-12-19 — Purchasing 18: Visão Geral de Compras (frontend)
**Módulos afetados:** purchasing (frontend). Sem mudança de contrato nem de backend.
### Adicionado
- `/compras` ganhou a Visão Geral: botões "Listas de compra" e "Fornecedores" ao lado de "Nova compra", as abas acima de quatro cartões do mês (valor comprado, compras do mês, aguardando recebimento, rascunhos abertos; só rótulo e valor, sem legenda nem atalho; "—" e "Tentar novamente" quando falham, sem travar a lista), em `PurchasesSummaryCards` e `usePurchasesSummary`.
- Filtros de período (`?de=&ate=`) e de fornecedor (`?fornecedor=`, inativos marcados, até 100) na aba Compras, junto de situação, busca e página; período impossível na URL é ignorado; "Limpar filtros" zera os quatro.
- A linha mostra "CP-NNNN · da lista {nome}" (`source_list`) e ganhou a coluna de ações com o menu ⋯ (`PurchaseRowMenu`) nas duas abas: abrir, receber entrega, análise de preços (`?vista=analise`, a vista é da Purchasing 19), **descartar rascunho** e **cancelar compra** direto da lista (com os diálogos e os erros das Purchasing 06 e 09; cancelar fica desabilitado com recebimento, com a dica à vista).
- `purchaseService.getPurchasesSummary`, `supplierService.listSupplierOptions`, `usePurchaseRowActions`, `useSupplierOptions`.
### Verificado
- Casos 2 a 30 (utils, serviço, filtros na URL, cartões, menu, tabela e tela); suíte completa do frontend (449 arquivos, 3504 testes), `vue-tsc`, `lint` e `check_harness.py` limpos.
- Navegador com a pilha real em 1280 e 390 px: cartões, origem, filtros de fornecedor e período, menus de cada situação, descartar e cancelar pela lista com os avisos e a releitura dos cartões. Comparação visual com o frame `2149:2261` e o aviso `PURCHASE_NOT_FOUND` do descarte: não verificados no navegador.

## 2026-12-19 — Purchasing 17: Nova compra a partir da lista (frontend)
**Módulos afetados:** purchasing (frontend). Sem mudança de contrato nem de backend.
### Adicionado
- `/compras/nova?lista={id}` (só UUID; outro valor é ignorado): lê o detalhe da lista (`usePurchaseList`) e semeia o editor da Purchasing 06 com o nome, a descrição e uma linha por insumo ativo, na ordem da lista, com o fornecedor da lista (sem fornecedor quando indisponível), a referência, a última compra e a quantidade em branco. Nada é gravado até salvar: "Alterações não salvas" já ao abrir e sair pergunta.
- Subtítulo "Criada a partir da lista {nome} · ainda não salva" e, depois do primeiro salvamento, "CP-NNNN · da lista {nome} · Criada por …"; o primeiro `POST` manda `source_list_id` (o `PATCH` nunca), e a URL passa a `/compras/{id}` sem `?lista=`.
- Aviso dos insumos inativos que ficaram de fora; estados "Lista de compra não encontrada" (com "Nova compra" e "Voltar para Listas de compra") e de erro com "Tentar novamente". Lista excluída antes do primeiro salvamento: alerta e o próximo salvamento grava sem a origem.
### Alterado
- Em **todo** rascunho: a linha com quantidade em branco mostra "0 {unidade}" em cinza (antes "Informe") e o campo aberto fica vazio com o placeholder "0"; o rodapé do cartão de insumos diz "N com quantidade zerada" (Purchasing 06 ganhou a Revisão 4).
### Verificado
- Casos 1 a 21 mais os extras (utils, formulário e salvamento do rascunho, editor, linha, tela); suíte completa do frontend (447 arquivos, 3472 testes), `vue-tsc`, `lint` e `check_harness.py` limpos.
- Navegador com a pilha real em 1280 e 390 px: "Fazer compra" no detalhe, linhas e rodapé, erro de quantidade em cada linha, salvar com a origem (CP-NNNN · da lista …, também depois de recarregar), descartar, lista inexistente, `?lista=abc` e a pergunta de sair. Não verificado no navegador: o aviso de insumo inativo (só Vitest).

## 2026-12-19 — Purchasing 16: Nova lista e Editar lista (frontend)
**Módulos afetados:** purchasing (frontend). Sem mudança de contrato nem de backend.
### Adicionado
- `/compras/listas/nova` e `/compras/listas/:listId/editar` (`PurchaseListFormView`): cartões "Dados da lista", "Calendário" (semanal com dias marcados, quinzenal, mensal com dia do mês, "Começa em"; seletor no celular) e "Insumos da lista" (busca com "Já na lista", limite de 100, lixeira), barra de salvar fixa no rodapé em 390 px.
- Prévia "Próxima compra" calculada na tela com a regra do backend (`previewNextDates`), só para exibir.
- Grava com `POST` na Nova lista e `PATCH` só com o que mudou e `expected_updated_at` na edição; abre o detalhe com "Lista de compra salva." ou "Alterações salvas.". Inativar, excluir ("Lista excluída.") e sair com alterações pedem confirmação; erros do §10 no campo, no insumo ou no alerta, e o conflito oferece "Recarregar e descartar minhas alterações".
- `PurchaseItemSearchField` e `PurchaseListItemsTable` ganharam props para o formulário (texto, erros, insumo novo).
### Verificado
- Casos 1 a 40 (schemas, utils, composables, componentes, tela e rotas); suíte completa do frontend (447 arquivos, 3447 testes), `vue-tsc`, `lint` e `check_harness.py` limpos.
- Navegador com a pilha real em 1280 e 390 px: Nova lista, Editar (conflito de nome, mensal com dia 31, data passada, sair com alterações, inativar, excluir, lista excluída). Com as rotas desta spec, a verificação de navegador da Purchasing 15 também foi feita com a pilha real (lista, filtros, detalhe, estados vazios e erro).

## 2026-12-19 — Purchasing 15: Listas de compra, lista e detalhe (frontend)
**Módulos afetados:** purchasing (frontend). Sem mudança de contrato nem de backend.
### Adicionado
- `/compras/listas` (rota-mãe `listas`, breadcrumb "Início › Compras › Listas de compra"): tabela com nome, frequência, próxima compra ("Para hoje", data ou "Inativa"), última compra (código e situação), fornecedores e insumos; busca e situação (`?busca`, `?situacao=ativas|inativas`, `?pagina`) na URL; cartões em 390 px.
- `/compras/listas/:listId`: cabeçalho com selo, frequência e próximas datas, "Editar lista" e "Fazer compra" (`/compras/nova?lista={id}`, desabilitado com a dica quando todos os insumos estão inativos), cartão-resumo (descrição, última compra, quem atualizou) e a tabela de insumos com fornecedor e sua origem, última compra, preço de referência e os avisos do que "Fazer compra" fará. Estados "não encontrada" e erro com "Tentar novamente".
- `PurchaseListItemsTable` já aceita `removable` e `pendingItemIds` para o formulário da Purchasing 16.
### Verificado
- Casos 1 a 34 (utils, filtros, tabelas, telas e rotas); suíte completa do frontend (442 arquivos, 3374 testes), `vue-tsc` e `lint` limpos.
- A verificação de navegador da tela foi feita depois, com a pilha real, junto da Purchasing 16.

## 2026-12-19 — Purchasing 14: base da Onda 3 e Fornecedores no menu Compras (frontend)
**Módulos afetados:** purchasing (frontend), inventory (o botão "Fornecedores" saiu da Visão Geral de Estoque), nav (rotas) e `shared/layout` (`SUPPLIERS_ROUTE_NAME` removido).
### Adicionado
- Schemas das listas de compra (`purchase-list.schema.ts`: linha, detalhe, insumo, `last_purchase`, `supplier_names`), `source_list` na compra e na linha da lista de compras, tipos, chaves `purchaseLists`/`purchaseList` e as cinco funções do `purchaseService` (`listPurchaseLists`, `getPurchaseList`, `createPurchaseList`, `updatePurchaseList`, `deletePurchaseList`); `createPurchase` aceita `source_list_id`. Nomes das rotas das listas (as rotas entram nas Purchasing 15 e 16).
- `supplierRedirectRoutes`: `/estoque/fornecedores`, `/novo` e `/:supplierId` redirecionam para os endereços novos, mantendo a `query`.
### Alterado
- Fornecedores passou para `/compras/fornecedores…` (rotas filhas de `compras`, nomes `compras-fornecedores`, `compras-fornecedor-novo`, `compras-fornecedor`); breadcrumb "Início › Compras › Fornecedores"; `roles` vêm do pai `compras`. `SUPPLIERS_ROUTE_NAME` voltou para `features/purchasing/route.ts`.
- Sem subitem na barra lateral (decisão D2): o item "Compras" fica ativo.
### Verificado
- Casos 1 a 17 (`service.test.ts`, `purchase-list.schema.test.ts`, `inventory/route.test.ts`, `InventoryView.test.ts`, `router.test.ts`); suíte completa do frontend (437 arquivos, 3330 testes), `vue-tsc` e `lint` limpos; navegador com a pilha real (1280 e 390 px).

## 2026-12-19 — Purchasing 13: Análise de preços da compra Concluída (backend)
**Módulos afetados:** purchasing (backend). Sem migração nem `public.py`.
### Adicionado
- `GET /purchases/{purchase_id}/price-analysis` (admin e estoquista): só para compra Concluída (`409 PURCHASE_NOT_COMPLETED` nas demais, inclusive a cancelada depois). Por insumo, a referência congelada no "Feito" contra o recebimento ativo (valor corrigido, se houve): diferença por unidade, percentual (só informativo) e impacto em R$ sobre a quantidade recebida; linha cancelada, sem referência, corrigida e recebida sem fornecedor tratadas à parte.
- Totais da compra e de cada Pedido, com a identidade exata `difference = price_impact + quantity_effect + without_reference_paid − not_received_estimated` (Revisão 1) e `estimated_total` congelado em cada linha, também na cancelada.
- Três consultas fixas (compra, linhas, recebimentos), sem ler o `inventory` e sem gravar nada.
### Verificado
- Casos 01 a 31 (`test_price_analysis.py`); suíte completa do backend (ver o resumo).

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

> Entradas anteriores a 2026-12-19: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-19 — Purchasing 10: listas de compra e a migração da Onda 3 (backend)
**Módulos afetados:** purchasing (backend), com a [Inventory 55 Revisão 3](../../specs/inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (`LastPurchase.quantity_base`) feita antes.
### Adicionado
- Listas de compra: `GET/POST /purchase-lists` e `GET/PATCH/DELETE /purchase-lists/{list_id}` (admin e estoquista). A lista guarda nome, descrição, calendário indicativo (diária, semanal, quinzenal, mensal; fuso de São Paulo gravado) e os insumos em ordem; não gera rascunho nem expira. `PATCH` com `expected_updated_at` muda dados, situação (Ativa/Inativa) e a lista completa de insumos; só os insumos que entram são conferidos (o inativado depois não trava a lista).
- Leitura: `next_dates` (até duas) e `due_today` calculados a cada resposta; por insumo, o fornecedor mostrado (o da última compra, mesmo inativo ou desvinculado; sem histórico, o de menor preço), a última compra (quantidade, preço e data), o preço de referência e o `problem` (`item_inactive`, `supplier_unavailable`). Revisão 2: `last_purchase` (última compra feita a partir da lista, sem rascunho) na linha e no detalhe, `supplier_names` e `suppliers_count` na linha. Número fixo de consultas para qualquer número de insumos ou listas.
- Erros novos: `PURCHASE_LIST_NOT_FOUND`, `PURCHASE_LIST_NAME_TAKEN`, `PURCHASE_LIST_CHANGED`, `PURCHASE_LIST_LIMIT_REACHED` (50 por empresa), `PURCHASE_LIST_STARTS_IN_PAST`.
- Migração `7d6ec646cf40` (encadeada em `345c6ac08893`): tabelas `purchase_lists` e `purchase_list_items`, `purchases.source_list_id` e `source_list_name` (FK composta `RESTRICT`, `CHECK` da cópia do nome) e os índices da Visão Geral (`ix_purchases_company_placed`, `ix_purchases_company_source_list`, `ix_purchase_items_company_supplier`, `ix_purchase_receipts_company_active_received`). Nenhum `CHECK` existente muda; as compras da Onda 2 ficam com a origem nula.
- Excluir a lista limpa a origem das compras (`FOR UPDATE` na lista; a cópia do nome fica). Nenhuma rota grava a origem ainda: é a [Purchasing 11](../../specs/purchasing/completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md).
### Verificado
- Casos 01 a 63 (calendário, rotas, constraints, concorrência, migração); ver o resumo e o estado do `downgrade` na spec.

## 2026-12-19 — Onda 3: respostas Q-F1 a Q-F3 e Revisão 2 da Purchasing 10
**Módulos afetados:** purchasing (specs e docs). Sem código de produção.
### Decisões (usuário)
- **Q-F1 B:** a lista de listas mostra a última compra feita com a lista e os fornecedores; o detalhe, a última compra. Reabre a decisão leve 8 (só a **última**, sem histórico).
- **Q-F2 A:** prévia da próxima compra calculada na tela. **Q-F3:** cartões da Visão Geral sem legenda e sem atalhos (como o frame).
### Alterado
- [Purchasing 10](../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) **Revisão 2**: `last_purchase` (`PurchaseListLastOrderOut`) na linha e no detalhe, `supplier_names` e `suppliers_count` na linha; casos 56 a 63; sem migração nova.
- Specs de frontend [14](../../specs/purchasing/completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md), [15](../../specs/purchasing/completed/SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md), [16](../../specs/purchasing/completed/SPEC-16-FRONT-PURCHASE-LIST-FORM-PURCHASING.md) e [18](../../specs/purchasing/completed/SPEC-18-FRONT-OVERVIEW-PURCHASING.md) com as respostas; índice e roteiro atualizados. As specs de frontend continuam em backlog, a aprovar uma a uma.

## 2026-12-19 — Onda 3: specs de frontend (Purchasing 14 a 19) e roteiro proposto
**Módulos afetados:** purchasing (specs e docs). Sem código de produção.
### Adicionado
- Specs de frontend da Onda 3, em backlog e **não aprovadas**: [Purchasing 14](../../specs/purchasing/completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (base das listas e Fornecedores em `/compras/fornecedores`, com redirecionamento das rotas antigas), [15](../../specs/purchasing/completed/SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) (Listas de compra: lista e detalhe), [16](../../specs/purchasing/completed/SPEC-16-FRONT-PURCHASE-LIST-FORM-PURCHASING.md) (Nova lista e Editar lista, inativar e excluir), [17](../../specs/purchasing/completed/SPEC-17-FRONT-PURCHASE-FROM-LIST-PURCHASING.md) (Nova compra a partir da lista, sobre o rascunho da Purchasing 06), [18](../../specs/purchasing/completed/SPEC-18-FRONT-OVERVIEW-PURCHASING.md) (Visão Geral: cartões, filtros de período e fornecedor, botões e menu ⋯ por situação) e [19](../../specs/purchasing/completed/SPEC-19-FRONT-PRICE-ANALYSIS-PURCHASING.md) (Análise de preços), cada uma com o Inventário do Figma e a tabela campo do frame × campo da API.
- [`ROTEIRO-IMPLEMENTACAO-ONDA-3.md`](../../specs/purchasing/ROTEIRO-IMPLEMENTACAO-ONDA-3.md), **proposto**: ordem B0 a B4 e F1 a F6, gate e verificação final; seção da Onda 3 no [índice](../../specs/purchasing/README.md) com rotas e dependências.
### Pendente (decisões do usuário)
- **Q-F1:** o frame das listas mostra a "última compra" da lista e os "fornecedores", que a Purchasing 10 não tem (decisão leve 8). Recomendação C: Revisão 2 da Purchasing 10 só com a última compra.
- **Q-F2:** prévia da próxima compra no formulário (recomendação A: calcular na tela). **Q-F3:** legenda e atalho dos cartões da Visão Geral (recomendação A: os textos aprovados).
- Desenhos mínimos sem frame marcados "proposta, a aprovar" (Nova lista, diálogos, estados, menu ⋯ das situações sem frame, celular). Comparação visual com os frames: não verificada (o Figma MCP leu estrutura e textos; a imagem é bloqueada pelo proxy).

## 2026-12-19 — Onda 3: volta do design, revisões das specs de backend (Revisão 1)
**Módulos afetados:** purchasing (specs e docs), inventory (nota de revisão na Inventory 55). Sem código de produção.
### Alterado
- A **recorrência virou "Lista de compra"** e não gera rascunho (decisão 1 do design). [Purchasing 10](../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) reescrita (só os insumos; `next_dates` e `due_today` calculados na leitura; situação Ativa/Inativa no `PATCH`; migração sem `expired`) e [Purchasing 11](../../specs/purchasing/completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) reescrita (sai a geração e o "Expirado"; fica a origem da compra, `source_list`). Os arquivos foram renomeados.
- [Purchasing 12](../../specs/purchasing/completed/SPEC-12-OVERVIEW-PURCHASING.md): sai o `status=expired`; atalho "Listas de compra". [Purchasing 13](../../specs/purchasing/completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md): `quantity_effect`, `without_reference_paid`, `not_received_estimated` e `estimated_total` por linha, para o texto do "resto da diferença".
- [Inventory 55](../../specs/inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) **Revisão 3** (`LastPurchase.quantity_base`); notas nas concluídas [Purchasing 02](../../specs/purchasing/completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (origem; a quantidade zerada fica só na tela, o `CHECK` não muda) e [Purchasing 05](../../specs/purchasing/completed/SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (menu ⋯ por linha, para a spec de frontend da Onda 3).
### Adicionado
- [`figma/REVISOES-ONDA-3.md`](./figma/REVISOES-ONDA-3.md): o que o design mudou, por spec, com as decisões leves a confirmar.
### Decisões
- Usuário (2026-12-19): última compra com quantidade → **estender o `inventory`** (Inventory 55 Revisão 3). Quantidade zerada: opção (a), só na tela, como decisão leve (a Purchasing 06 já bloqueia o salvamento em branco).
### Pendente
- Specs de frontend da Onda 3 (com o Inventário do Figma), índice final e `ROTEIRO-IMPLEMENTACAO-ONDA-3.md` (skill `series` §6, itens 3 a 6).

## 2026-12-19 — Onda 3: specs de backend de Compras (Purchasing 10 a 13)
**Módulos afetados:** purchasing (specs de backend, índice). Sem código de produção.
### Adicionado
- [Purchasing 10](../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) (recorrências: cadastro, calendário diário, semanal, quinzenal e mensal, pausar, reativar, excluir; a migração única da Onda 3), [11](../../specs/purchasing/completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (`POST /recurrences/generate`: o rascunho da ocorrência mais recente e o anterior "Expirado" na mesma transação; `PURCHASE_EXPIRED`), [12](../../specs/purchasing/completed/SPEC-12-OVERVIEW-PURCHASING.md) (Visão Geral: período e fornecedor em `GET /purchases`, cards em `GET /purchases/summary`) e [13](../../specs/purchasing/completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md) (Análise de preços da compra Concluída).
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

