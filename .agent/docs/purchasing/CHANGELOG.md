# Purchasing — Histórico de alterações

> Entradas anteriores a 2026-12-19 estão no histórico do git (a pasta `archive/` saiu do repositório em 2026-12-21).

## 2026-12-30 — Busca de insumo: "Insumos produzidos não entram em compras." (Tech-spec 35)
**Módulos afetados:** purchasing (frontend)
### Alterado
- O texto da busca dizia "Semi-preparados".

## 2026-12-23 — Purchasing 20: compras abertas e listas na troca de unidade do insumo (backend)
**Módulos afetados:** purchasing (backend). Sem migração.
### Adicionado
- Linhas ainda não recebidas e listas passam para o insumo novo: quantidade convertida, linha por fardo vira quantidade, preço por unidade nova e total estimado igual. O já recebido fica como estava.
### Alterado
- Cancelar ou corrigir o recebimento de um insumo que trocou de unidade responde `409 ITEM_REPLACED`.

## 2026-12-20 — Editar fornecedor: vínculos mantidos após salvar e Situação em select (frontend, trilha leve)
**Módulos afetados:** purchasing (frontend). Revisão das Purchasing 03 e 04. Sem mudança de contrato nem de backend.
### Corrigido
- Ao salvar o Editar fornecedor com insumos vinculados ou desvinculados, a tabela "Insumos e preços" voltava ao estado anterior ao salvar: as alterações pendentes eram limpas, mas a página de vínculos em cache só era marcada como velha (`refetchType: 'none'`). O `useSaveSupplier` agora busca de novo as páginas de vínculos e a busca do "Vincular insumo" desse fornecedor (`supplierItemsOf` e `itemOptionsOf` em `purchasingKeys`) antes de devolver o resultado, então o formulário só reinicia com o dado novo na tela.
### Alterado
- A **Situação** do fornecedor deixou de ser o controle segmentado (Ativo | Inativo) e virou um select (`BaseSelect` dentro de `BaseField`), com o mesmo texto de apoio. A pergunta ao inativar e o aviso de "inativo não aceita novos vínculos" não mudam.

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

