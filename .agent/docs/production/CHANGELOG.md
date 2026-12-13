# Production — Histórico de alterações

> Entradas anteriores a 2026-11-10: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-13 — Sem tag de módulo no cabeçalho (frontend)
**Módulos afetados:** production (frontend)
### Alterado
- "Módulo de produção" sai do cabeçalho da Visão Geral e de Lotes e Validade.

## 2026-12-10 — Revisão de nomenclatura e lotes esgotados fora da tabela (Production 24, [ADR-002](../inventory/adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md))
**Módulos afetados:** production (frontend), inventory (Inventory 44)
### Alterado
- Visão Geral: coluna "Código / Data" vira **"Código"** (a data continua abaixo do código). Lotes e Validade: "Lote / Fabricação" vira **"Lote"**.
- "Semi-preparado" vira "Produzido" nas tabelas, selos e textos; Nova Produção troca "sub-receita" por **"processo"**.
- Mensagens de erro da produção: "Só processos abrem ordem de produção." e "Separe os produzidos antes de concluir." (Inventory 45).
- Lotes e Validade abre sem os lotes esgotados; eles aparecem com busca, situação (inclusive "Esgotado") ou categoria. A tela manda `exclude_depleted=true` só sem filtro nem busca.

## 2026-12-07 — Production 23 OP com check "etiqueta lida", perda pelo lote, descarte com justificativa e estorno da leitura (frontend)
**Módulos afetados:** production (frontend); transactions e inventory só nos contratos consumidos. Decisões 151, 152 e 156 a 163 do acordo; Figma aprovado nas rodadas C e D (divergências em §4 da spec).
### Adicionado
- Concluir a OP com semi na ficha pede o check "Li as etiquetas dos semi-preparados usados nesta produção" (`labels_read`); o botão "Concluir" fica desabilitado sem ele. No aparelho, a conclusão tem duas etapas: dados e PIN.
- "Registrar perda" na linha do lote não vencido (app e aparelho): causa, justificativa e, no lote porcionado, as etiquetas perdidas; no lote inteiro, "O pote inteiro sai do estoque.". No aparelho, o PIN é a última etapa.
- "Estornar leitura" para o admin no detalhe do lote, com senha e justificativa; a leitura estornada mostra o selo "Estornada".
- Aviso do que faltou no cancelamento com perda (`loss_short`), só com os nomes.
- `LotLossDialog`, `ReverseReadingDialog`, `useLotLoss`, `useReverseReading` e `schemas/lot-action-form.schema.ts`.
### Alterado
- "Descartar vencido" com justificativa (mínimo de 10 caracteres) e confirmação; no aparelho, com PIN no fim.
- Cozinheiro no app só consulta: sem "Nova Produção", "Concluir", "Cancelar", "Registrar perda" e "Descartar vencido". A rota `producao/nova` é só do admin e do estoquista.
- Cancelar sem uso não pede mais a devolução das leituras.
- Detalhe da OP sem a leitura: sem "Ler etiquetas", sem a lista de etiquetas lidas e sem a coluna "Etiquetas lidas" da receita.
### Removido
- `OrderLabelUses`, `OrderLabelCheck`, `AdminReturnDialog`, `ExpiryReviewBanner`, `ExpiryReviewDrawer`, `useOrderLabelUses`, `useLabelReturn`, `useExpiryAlerts` e `schemas/expiry-alert.schema.ts`.
- Na Visão Geral: "Ler etiqueta" do app, "Declarar perda" do aparelho (a ponte `useDeclaredLoss`) e a faixa de "Validade a revisar".
- Do contrato consumido: `label_uses` da OP e `remaining_quantity`, `can_return`, `needs_password` e `return_refusal` da leitura (entram `reversed`, `can_reverse` e `reversal_refusal`).
### Testes
- `closing-dialogs`, `order-detail`, `OrdersTable`, `action-forms`, `completion`, `OrderDetailView`, `LotsView`, `LotDetailView`, `ProductionView`, `production-device`, `service` e `route` atualizados para os casos 01 a 12 de §16 da spec. Suíte completa do frontend na verificação final desta entrada.
- Não verificado no navegador: ver §15 da spec (`verify` ao fim da série).

## 2026-12-07 — Production 22 OP com check "etiqueta lida", sem leitura dentro dela, e cancelamento com perda no livro (backend)
**Módulos afetados:** production, inventory (limpeza), operational (lote de etiquetas). Migração `c8c1681ad041`. Decisões 88, 90 a 92, 125, 127, 140 e 156 a 159 do acordo; contrato aprovado na Q9A (2026-12-06)
### Adicionado
- `CompletionRequest.labels_read` e a coluna `labels_read_confirmed`: concluir uma OP cuja ficha tem semi-preparado exige o check "etiqueta lida" (`422 LABELS_READ_REQUIRED`). É uma declaração: a conclusão não confere leitura nenhuma. Sem semi na ficha, `labels_read_confirmed` fica `null`.
- `loss_short` (nomes dos insumos brutos que o livro não tinha) na resposta do cancelamento e no detalhe da OP; coluna `loss_short_item_ids`.
- `ProductionWriterContext` (admin e estoquista) em abrir, concluir e cancelar pelo app. O cozinheiro lê (lista, detalhe, prévia) e escreve só no aparelho, com PIN.
### Alterado
- Cancelar com perda grava o bruto da ficha no livro como `waste`, com a referência da OP, até o saldo que existe (`post_order_loss`, Inventory 39); o semi-preparado da ficha não sai. `loss_cost` passa a ser o valor gravado, não uma estimativa.
- Cancelar sem uso não olha mais as leituras (`ORDER_HAS_LABEL_USES` saiu).
- O lote novo nasce com a validade do modo de conservação (`produced_at + shelf_life_hours`): as leituras de lotes que vencem antes não limitam mais, e não há "origem não informada" em lote novo (decisão 156).
- Detalhe da OP: `read_quantity` sempre `null` (nada é lido dentro da OP); `consumed_lots` vem das Saídas gravadas no livro (OP concluída antes da Production 20).
### Removido
- `POST /production/orders/{id}/label-uses`, `GET /production/expiry-alerts`, `POST /production/expiry-alerts/{use_id}/seen`, `label_uses` do detalhe da OP, o `order_id` do lote de etiquetas do aparelho e, no `inventory`, o parâmetro `reference` de `use_label` e as funções `get_reference_label_uses`, `list_reference_uses`, `list_expiry_alerts` e `acknowledge_expiry_alert`. As linhas antigas `production_use` continuam no livro e são estornáveis pela rota da Inventory 38.
### Testes
- Novos: `test_completion_label_check.py` (01 a 06), `test_cancel_loss_ledger.py` (07 a 12), `test_no_reading_in_order.py` (13 a 17), `test_production_cook_app_read_only.py` (18 a 21). Saíram `test_orders_lot_reading.py` e `test_orders_lot_concurrency.py` (leitura na OP contra o fechamento). O helper `read_in_order` de `label_helpers.py` grava a leitura antiga com referência, para os testes do histórico.

## 2026-12-04 — Componentes da separação apagados
**Módulos afetados:** production (frontend)
### Removido
- `PortionChips.vue` e `LeftoverLabelDialog.vue`, sem uso desde a Production 21.

## 2026-12-04 — Conclusão sem porcionamento padrão (F5 da verificação)
**Módulos afetados:** production (frontend; app e aparelho). Relatório: [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](../stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md)
### Alterado
- Concluir a OP não vem mais com "Lote inteiro" marcado. O cozinheiro escolhe "Lote inteiro" ou "Porcionar", e sem escolha aparece "Escolha "Lote inteiro" ou "Porcionar"." A porção segue sem vir da ficha (decisão 46). Ver a Revisão 4 da Production 10.
### Corrigido
- Dois testes de `order-detail.test.ts` usavam instantes em UTC e esperavam a hora em UTC; falhavam fora do UTC. Agora usam a hora local.

## 2026-12-04 — Stock-Count 22 Fim da reserva e da separação
**Módulos afetados:** production (testes), inventory
### Removido
- O contrato antigo da OP no estoque (`post_production_completion`, `post_production_loss`) e a tabela `stock_reservations`. A OP usa só o `post_production_output` (Inventory 31).

## 2026-12-04 — Ajustes da verificação no navegador e no Figma (Production 21, Revisão 5)
**Módulos afetados:** production (frontend)
### Corrigido
- Detalhe do lote: "Registrar Saída" levava a um atalho que não existe mais; no lugar, "Ler etiqueta" abre a leitura.
- "Insumos da receita" do lote vem dos itens da OP: o insumo bruto não aparecia na tabela. Sai a chamada a `lots/{id}/inputs`.
- O cozinheiro e o aparelho não pedem mais o histórico do lote (a API respondia `403`); a seção "Movimentações do Lote" some para eles.
### Alterado
- OP: "Etiquetas lidas" em âmbar ("Nenhuma ainda") ou verde, "Quem leu" com avatar e as ações da leitura num menu ⋮ ("Ver lote", "Devolver").
- Visão geral: os quatro cartões numa linha.
- Lotes do cozinheiro e do aparelho: coluna "Porções" com barra e sem "Responsável".

## 2026-12-04 — Production 21 OP sem reserva, leituras na OP e validade a revisar (frontend)
**Módulos afetados:** production (frontend), `shared/composables/useLabelReading` (consumidor), inventory (diálogo de devolução da Inventory 32, por referência)
### Adicionado
- Detalhe da OP: coluna "Etiquetas lidas" por item, botão "Ler etiquetas" (ponte da leitura com a OP), seção de leituras com "Devolver" (com senha do admin fora do prazo) e conferência das leituras no concluir e no cancelar.
- Lista: cartões de lotes vencendo e vencidos com link para os Lotes filtrados; faixa e painel "Validade a revisar" (só admin), com "Marcar como visto".
- Lotes: botão "Ler etiqueta"; no detalhe do lote, "Última leitura" por etiqueta, menu de ações ("Ler esta etiqueta", "Devolver leitura", "Reimprimir") e o modo QR com a porção em destaque e o aviso de que abrir o link não baixa nada.
- Nova Produção: coluna "Usar primeiro" com os lotes por vencimento e a nota de que abrir não reserva.
### Alterado
- Cozinheiro vê porções no lugar de kg e R$ nos lotes; gestor vê o saldo e "3 de 4 porções…" no detalhe.
- `ProductionAlerts.vue` virou `ExpiryReviewBanner.vue`.
### Removido
- Separação inteira (rota, telas, diálogo, componentes e textos), saldo e situação da prévia, da lista e do detalhe. `PortionChips.vue` e `LeftoverLabelDialog.vue` ficaram sem uso (aguardam aprovação para apagar).

## 2026-12-02 — Production 20 OP sem reserva, leitura da etiqueta na OP e estimativas (backend)
**Módulos afetados:** production, inventory (`list_lots_to_use`, `list_reference_uses`), operational (schemas do cozinheiro)
### Adicionado
- `POST /production/orders/{id}/label-uses`: a etiqueta lida dentro da OP baixa na hora, com a referência dela.
- Avisos de validade (`/production/expiry-alerts`), só admin. Leituras para a contagem no `public.py`.
- Detalhe e conclusão com schema próprio do cozinheiro, sem R$ nem saldo do lote.
### Alterado
- Abrir não reserva; concluir não exige saldo e grava a Entrada pelo custo da ficha (`real_missing_cost`); cancelar sem uso pede as etiquetas devolvidas (`ORDER_HAS_LABEL_USES`); cancelar com perda declara o bruto como perda e usa as cinco causas da perda declarada. Migração `e7b31c9d4f02` (libera as reservas ativas).
### Removido
- Saldo, situação e separado da prévia, da lista e do detalhe.

## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** production (frontend), components
### Alterado
- Ordens, Lotes e Separação: as barras usam o `BaseFilterBar` e o contador saiu delas; a Separação ganhou o intervalo no rodapé, ao lado da nota do PVPS.

## 2026-11-18 — Docs do módulo numa pasta só
**Módulos afetados:** docs de `production` (sem mudança de comportamento)
### Alterado
- `docs/production/` deixou de ser três pastas (`process/`, `batch/`, `revisao/`) e passou a seguir a estrutura dos outros módulos: `README.md`, `SUMMARY.md`, `CHANGELOG.md`, `learn/`, `figma/` e `previews/` na raiz.
- Os três acordos ficam lado a lado, cada um com a sua numeração de decisões: `ACORDO.md` (ordens), `ACORDO-LOTES.md` (parte 3, antes `batch/ACORDO.md`) e `ACORDO-REVISAO.md` (revisão, antes `revisao/ACORDO.md`).
- Os materiais anexos (documento de visão, escopo e PDFs) foram para `anexos/`. Os dois `figma/LINK.md` viraram um `figma/LINKS.md`.
- Links e menções às pastas antigas atualizados em specs, docs e READMEs. As entradas antigas que citam `process/` e `batch/` (em [`archive/CHANGELOG.md`](./archive/CHANGELOG.md)) contam o que era verdade na época.

## 2026-11-13 — Production 19 Produção no modo dispositivo
**Módulos afetados:** production (frontend), operational (consumidor), `router.ts`
### Adicionado
- Rotas `/dispositivo/producao` (visão geral, nova, separação, lotes, lote e OP), com "Produções" no menu do aparelho; `/dispositivo` abre a visão geral.
- `device/service.ts`, `useProductionApi`, `OperatorStep`, `DeviceActionDialog`, `StepBars`, `DeclaredOperatorDialog`, `usePinErrors`, `useOperators` e `useDeclaredOperator`.
- Testes `views/production-device.test.ts` (11 casos).
### Alterado
- No aparelho: concluir, cancelar, descartar lote e perda de vencidos pedem nome e PIN em duas etapas; abertura, separação, devolução e reimpressão pedem só o nome. Menus "⋯" com cadeado nas ações protegidas. Sem custos, sem "Registrar Saída" e sem a aba "Sem lote".
- `service.ts` virou a fábrica `createProductionService`, usada pelo app e pelo aparelho. O app continua igual.

## 2026-11-13 — Production 18 "Responsável" no app e formulários de ação reutilizáveis
**Módulos afetados:** production (frontend)
### Adicionado
- Cartão "Responsável" no detalhe da OP e coluna "Responsável" na lista, com `responsible_name`.
- `CompleteOrderForm`, `CancelOrderForm`, `LotDiscardReview` e `ExpiredLossReview`, montáveis sem o diálogo (a Production 19 os usa como etapa 1).
### Alterado
- Os diálogos de concluir, cancelar, descartar e perda de vencidos passam a montar esses componentes, com o mesmo comportamento.

## 2026-11-13 — Production 17 Contrato da produção para o Modo Operacional
**Módulos afetados:** production, inventory (lançamentos), operational (consumidor)
### Adicionado
- Colunas `production_orders.opened_device_id` e `closed_device_id` (UUID nulo, sem FK; migração `08920836af76`).
- `responsible_name` em `OrderListOut` e `OrderOut`: quem encerrou nas OPs encerradas, quem abriu nas pendentes (decisão 48 do `operational`).
- `device_id` opcional em `open_orders`, `complete_order` e `cancel_order`, gravado na OP e repassado aos lançamentos.
- `public.py` exporta leituras, prévia, abertura, conclusão, cancelamento e seus schemas.
- `tests/modules/production/test_production_device_contract.py`.
### Alterado
- Leituras e prévia tipam `TenantContext` (CORE-02). As rotas do app não mudaram de corpo.
### Decisões
- Decisão 1 do acordo (nenhum módulo usa o `production`) revista pela decisão 51 do `operational`: só o `operational` usa o `public.py`.

## 2026-11-11 — Auditoria de responsividade: devolução e separação sem corte
**Módulos afetados:** production (frontend)
### Alterado
- Devolução de porção: as opções "Intacta", "Usada em parte" e "Usada" usam `wrap` no celular (ISSUE-010 e família).
- Separação: usa `wrap` em vez do ajuste local.

## 2026-11-11 — Auditoria de responsividade: métodos de separação legíveis no celular
**Módulos afetados:** production (frontend)
### Alterado
- Modal "Separar insumo": os três métodos (Ler QR Code, Digitar código, Sem lote) quebram em duas linhas no celular, em vez de terminar em "Ler Q..." e "Digit..." (ISSUE-010).

## 2026-11-11 — Auditoria de responsividade: nome da ficha fixo e pré-visualização da etiqueta
**Módulos afetados:** production (frontend)
### Alterado
- Tabela de ordens de produção: a coluna "Ficha técnica" fica visível ao rolar na horizontal (no celular, o código da OP sai da tela ao rolar).
- Pré-visualização ampliada da etiqueta: escala 1× no celular e 1,6× a partir de 640 px, para caber na largura da tela.

## 2026-11-10 — Verificação final da revisão (roteiro §5)
**Módulos afetados:** production, recipes, inventory e components (frontend e backend), série da revisão
### Verificado
- Suítes completas: backend 1520 testes (`TEST_DB=local`), frontend 1465 testes; `vue-tsc` e lint limpos.
- No navegador (1440 px), com uma empresa fictícia criada no banco local: Separação em cartões por insumo com "Use primeiro" na linha; "Separar insumo" acha o lote pelo código sem mexer no prefixo, bloqueia o lote vencido, mostra o resumo em linhas e a aba "Sem lote" lista só o que está guardado; Lotes e Validade com o aviso âmbar, a lista dos insumos sem lote e o descarte do vencido pelo menu da linha; Visão Geral com as seções no visual do Estoque; detalhe da OP com "Foi 100% do previsto"; ficha do prato com "1 prato", o ícone entre "Qtd. líquida" e "Fator corr." e a composição do preço com a escala de margem; estoque com custo por kg.
- Não verificado no navegador: a tag "Falta separar" (precisa de uma OP que consome semi-preparado; coberta por teste) e os textos de Inventory 21 no detalhe do insumo (cobertos por teste).
### Corrigido
- Lotes e Validade: a coluna de ações empurrava a tabela para rolagem lateral a 1440 px; o rótulo "Ações" ficou só para leitor de tela e as colunas de saldo e conservação ficaram mais estreitas.
- Separação: larguras das colunas para "Use primeiro" caber na linha da situação e o nome do responsável não cortar.
### Pendências
- O aviso âmbar conta os insumos com saldo sem lote, inclusive os que já estão todo separados; a lista aberta pelo botão mostra só os que têm sem lote guardado.
- A empresa "Cantina Revisão" e a conta de verificação ficam no banco local.

## 2026-11-10 — Production 14 e 15 Cartões da separação, ações dos lotes, aviso sem lote e "Foi X% do previsto"
**Módulos afetados:** production (frontend), série da revisão
### Alterado
- Separação: um cartão por insumo, com cabeçalho próprio (lotes, separado válido, vencidos, cobertura) e "Use primeiro" na linha da situação.
- Lotes e Validade: coluna "Ações" (ver detalhes; descartar o lote vencido pelo diálogo de perda, sem sair da página).
- Aviso de saldo sem lote em âmbar, com a orientação de usar o sem lote primeiro e a lista dos insumos com o que está guardado.
- Detalhe da OP concluída: "Foi 100% do previsto" no lugar de "0,00% do previsto".
### Decisões
- A imagem 8 da revisão é a tabela da Separação; a lista de lotes segue paginada por validade.

## 2026-11-10 — Production 12 e 13 Separação: código, vencido, resumo e sem lote
**Módulos afetados:** production (frontend), inventory (backend), components (`BaseLotCodeInput`), série da revisão
### Corrigido
- "Buscar" no modal "Separar insumo" procurava o número sem o prefixo "OP-AAAA-" e respondia "Lote não encontrado" até o prefixo ser editado. O botão agora usa o mesmo envio do campo.
- A aba "Sem lote" listava insumos cujo saldo sem lote já estava todo separado.
### Adicionado
- `unlotted_stored_quantity` no detalhe do insumo semi-preparado: o sem lote ainda guardado.
### Alterado
- Lote vencido no modal: porções desligadas com o motivo, sem atalhos nem quantidade, e o aviso de descarte.
- Resumo da separação em linhas (o que sai, as porções, o que fica guardado).
- A aba "Sem lote" some quando não há sem lote guardado.

