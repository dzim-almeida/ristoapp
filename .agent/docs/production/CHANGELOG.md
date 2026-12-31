# Production — Histórico de alterações

> Entradas anteriores a 2026-12-02: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-30 — "Preparo" no lugar de "processo" e "receita" (Tech-spec 35)
**Módulos afetados:** production (frontend)
### Alterado
- Nova Produção: "1 preparo selecionado", "Limite de N preparos por vez." e busca por insumo. Ordem e lote: "Insumos da ficha" e "Quantidade da ficha". "Status" vira "Situação".

## 2026-12-30 — Mensagem de ficha que não é preparo (Inventory 70)
**Módulos afetados:** production (backend)
### Alterado
- `RECIPE_NOT_SUB_RECIPE` diz "Só preparos abrem ordem de produção."

## 2026-12-27 — Production 27: preparo usado em outro preparo (backend)
**Módulos afetados:** production (backend). Sem rota nem migração.
### Adicionado
- `get_nested_semi_use` no `production/public.py`: quanto valem, em cada intervalo de datas, os preparos usados em outros preparos (o caldo dentro do molho), para o Painel não contar os dois em "Produção". Só ordens concluídas com a etiqueta lida. O CMV da Contagem não mudou.

## 2026-12-23 — Production 26: ordens pendentes na troca de unidade do insumo (backend)
**Módulos afetados:** production (backend). Sem migração.
### Adicionado
- Ordem pendente passa a pedir o insumo novo, na quantidade convertida da cópia que ela guarda, e conclui ou cancela normalmente. Ordens concluídas e canceladas não mudam.

## 2026-12-19 — Barra de ações flutuante (Production 25)
**Módulos afetados:** production (frontend)
### Alterado
- Nova produção e Detalhe da ordem usam a `BaseActionBar`; os avisos de sucesso flutuam no rodapé (UI 20).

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
**Módulos afetados:** production (frontend; app e aparelho). Relatório: `VERIFICACAO-CONTAGEM-E-ETIQUETA.md`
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

