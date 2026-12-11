# Production 21 — Produção sem reserva, leitura na OP e validade a revisar (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 20 (backend da OP sem estoque), Inventory 30 e 31 (leitura, devolução e lote do cozinheiro), Inventory 32 (diálogo "Ler etiqueta" e a ponte `useLabelReading`) |
| Bloqueia     | Operational 10 (a leitura dentro da OP no aparelho reaproveita o detalhe da OP desta spec) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 88 a 93, 101, 122, 125, 127 e 139 a 141; [Production 20](./SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md) §4 e §5; Figma C, D e M em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) (§3, "M · Produção") |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As perguntas abertas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) a leitura na OP do app usa o diálogo da Inventory 32 com a OP no pedido da ponte (D1); (2) no aparelho, "Ler etiquetas" na OP fica para a Operational 10 (D2); (3) a separação sai inteira do frontend, e os arquivos dela são apagados na implementação, com a confirmação do usuário pedida ao ativar a spec (D3); (4) a "perda por validade" do separado sai, e o lote vencido usa "Descartar lote" (D4); (5) a coluna "Última leitura" das etiquetas do lote junta as leituras pela porção (D6).

> **Revisão 2 (2026-12-03):** a Operational 10 liga no aparelho o "Ler etiquetas" da OP, o "Ler etiqueta" da Visão Geral e o da etapa "Etiquetas lidas", pelo host do aparelho da ponte `useLabelReading`. A D2 vale só até ela ser implementada.


> **Revisão 3 (2026-12-03) — respostas da revisão do conjunto:** a D3 está aprovada pelo usuário: os arquivos da separação são apagados nesta spec, sem nova confirmação ao ativar.

> **Revisão 4 (2026-12-04) — implementação:** o que ficou diferente do texto acima, pelo contrato real da API: (1) `real_missing_cost` é booleano, não um número; o aviso "Custo incompleto" aparece quando ele é verdadeiro. (2) `LabelUseOut` não tem `corrects_use_id`: a marca "etiqueta certa, ligada à correção" não aparece; o aviso do C09 junta a leitura devolvida com a leitura do mesmo insumo feita depois dela. (3) `OrderLotOut` não traz `labels_in_stock` nem `portion_count`: o cartão do lote mostra "{n} etiquetas" para todos e o kg só com `balance`. (4) `LotListOut` do gestor não traz a contagem de porções: na lista, admin e estoquista seguem com o saldo em kg (o "7 de 10 porções e 1 sobra" do D02 fica só no detalhe, montado das porções do lote). (5) `LotOut` não traz custo: o cartão CUSTO DA FICHA do D05 não foi feito. (6) o aparelho não tem as rotas de devolução nem de leituras do lote: lá não aparecem "Devolver" nem "Última leitura" (Operational 10). (7) "Devolver leitura" sem senha (dentro do prazo) devolve direto pela rota, sem abrir o diálogo da Inventory 32: a ponte não tem um pedido de "painel de devolução". (8) As etiquetas do lote trocam a coluna "Última impressão" pela "Última leitura" e as ações viram um menu ("Ler esta etiqueta", "Devolver leitura", "Reimprimir"). (9) `ProductionAlerts.vue` virou `ExpiryReviewBanner.vue` (`git mv`): os alertas de lotes passaram para os cartões. (10) `useOpenOrders` perde `details` e `reloadPreview` (não há mais `INSUFFICIENT_FREE_STOCK`), e o confirmar da Nova Produção não espera a prévia. (11) `PortionChips.vue` e `LeftoverLabelDialog.vue` ficaram sem uso com a separação; não foram apagados por não estarem na lista aprovada (pendência). (12) O caso 18 é verificado no `OrderDetailView.test.ts`; os casos 29 a 31 no `production-device.test.ts`; os de schema (1 a 4) em `service.test.ts`, `closing-form.schema.test.ts` e `new-order.schema.test.ts`.

> **Revisão 5 (2026-12-04) — verificação no navegador e no Figma:** (1) C02: "Etiquetas lidas" em âmbar com "Nenhuma ainda" e em verde com leituras; "Quem leu" com avatar; ícone da etiqueta em bloco vermelho; as ações da leitura viram o menu ⋮ ("Ver lote" e, quando pode, "Devolver"). (2) M01: os quatro cartões numa linha a partir de `@3xl`. (3) D05: o "Registrar Saída" do cabeçalho apontava para o atalho `?novo=saida`, que a Transactions 20 tirou; no lugar, "Ler etiqueta" abre a leitura no scan, sem pedido (o "Ler etiqueta" do modo QR segue com `{ lotId, portionNumber }`). (4) D05 "Insumos da receita": a rota `GET lots/{id}/inputs` lista só as leituras, e o bruto (que não tem lote) sumia da tabela; agora a tabela vem dos itens da OP do lote (`getOrder(reference_id)`), com Insumo, Lote de origem (lotes lidos do semi, "Origem não informada" sem leitura, "Sem lote" no bruto) e Quantidade da receita. Saem `listLotInputs`, `lotInputSchema`, `LotInput`, `LOT_INPUTS` e `lotKeys.inputs`. (5) O histórico do lote (`GET lots/{id}/movements`) é só de quem escreve (Inventory 33 D1): o cozinheiro recebia `403` e via a tabela vazia; agora nem o cozinheiro nem o aparelho pedem ou mostram "Movimentações do Lote", como o D03. (6) D01: para o cozinheiro e o aparelho a coluna é "Porções", com a barra das porções guardadas, e sem "Responsável" (a tabela cabe em 1280 px). (7) Fica como está: no D02 (admin), a coluna "Responsável" e a tabela que só cabe sem rolagem a partir de 1440 px (revisão R15); o saldo em kg (Revisão 4, item 4); o cartão "Custo da ficha" (Revisão 4, item 5).

> **Revisão 6 (2026-12-04) — Operational 10:** a D2 deixou de valer: o aparelho ganhou "Ler etiquetas" no detalhe da OP pendente e "Ler etiqueta" (com "Declarar perda") no cabeçalho da Visão Geral. O pedido da ponte com `order` leva também `responsibleName`, para o aparelho marcar primeiro quem abriu a OP.

> **Revisão 7 (2026-12-04) — `PortionChips` e `LeftoverLabelDialog` apagados:** com a autorização do usuário, os dois componentes sem uso da Revisão 4, item 11, saíram. Nenhum arquivo os importava (sem testes nem stories). O critério "Nenhum arquivo, rota ou texto da separação restante no frontend" fica cumprido.

---

> **Revisão 2 (2026-12-07):** sem leitura na OP, com o check "Li as etiquetas dos semi-preparados usados" na conclusão, aviso do que faltou no cancelamento, perda pelo lote, descarte com justificativa e estorno da leitura pelo admin no lugar da devolução (Production 23; decisões 151, 152, 156 a 163). A validade do aviso de "Validade a revisar" sai da Visão Geral.

## 1. Objetivo

As telas de Produção deixam de falar de estoque: a OP não reserva, não bloqueia e não mostra saldo (88, 89). O que a OP mostra é o que a ficha pede, os lotes a usar primeiro e as etiquetas lidas nela. A leitura da etiqueta dentro da OP é o que tira o semi-preparado do estoque (94); o bruto só sai na contagem. O admin passa a ver a "Validade a revisar" (140) e a devolver leituras depois do prazo, com senha (139).

## 2. Escopo

**Dentro do escopo**

- Visão Geral (M01): quatro cartões, faixa "Validade a revisar" com a gaveta M04 (só admin), botão "Ler etiqueta", sem a aba Separação.
- Nova Produção (M02): prévia com Insumo, Qtd. necessária e "Usar primeiro"; sem saldo, status nem bloqueio.
- Detalhe da OP pendente (C02) e concluída (C09, C10): insumos com "Etiquetas lidas", seção "Etiquetas lidas nesta OP", "Ler etiquetas" no app, "Origem corrigida", custo incompleto.
- Concluir com a etapa "Confira as etiquetas lidas" (C05, C06) e cancelar sem uso com as leituras a devolver (C07) ou com perda pelas cinco causas (C08). Os diálogos servem ao app e ao aparelho.
- Lotes e Validade (D01, D02), detalhe do lote (D03 a D05), devolução pelo admin com senha (D06) e página do QR (D07).
- Saída da separação: aba, tela, botões, diálogos, composables, schemas e rotas.

**Fora do escopo**

- O diálogo "Ler etiqueta" (painéis, desfazer, sobra, código digitado): Inventory 32.
- A leitura dentro da OP no aparelho (C03, PIN no fim, `/operational/labels/batch`): Operational 10.
- Telas de Movimentações e de Estoque: Transactions 20 e Inventory 32.

## 3. Inventário do Figma

| Frame | O que entra | Componente |
|-------|-------------|------------|
| M01 | Cabeçalho com "Ler etiqueta" (secundário) e "Nova Produção"; abas "Visão Geral" e "Lotes e Validade"; faixa âmbar "{n} lotes com validade a revisar" / "A etiqueta usada na correção da OP vence antes do lote novo." / "Ver detalhes"; cartões ORDENS PENDENTES ("aguardando conclusão"), CONCLUÍDAS HOJE ("desde a meia-noite"), VENCEM EM 24 H ("lotes saem primeiro"), VENCIDOS COM SALDO ("aguarda descarte"); tabela sem a coluna de separação | `ProductionView`, `OrdersSummaryCards`, `ExpiryReviewBanner` |
| M04 | Gaveta "Validade a revisar" / "A etiqueta usada na correção vence antes do lote novo. A validade impressa no lote pode ser maior que a segura: confira o lote."; um cartão por aviso: "{item do lote} · {código}", "Etiqueta lida: {item} · {código}", LOTE VENCE e ETIQUETA VENCE (âmbar), "{nome} corrigiu a origem em {dd/mm} às {hh:mm}", "Ver lote →", "Marcar como visto"; rodapé "Os avisos vistos não voltam. O lote não muda." e "Fechar" | `ExpiryReviewDrawer` |
| M02 | "Escolha as sub-receitas e as quantidades. A abertura mostra o que a ficha pede e quais lotes usar primeiro."; bloco "Insumos" / "O que as fichas pedem para esta produção, somado por insumo"; colunas INSUMO (com selo "Semi-preparado"), QTD. NECESSÁRIA, USAR PRIMEIRO (até 3 códigos com "vence dd/mm"; "—" no bruto); nota "Abrir não reserva nem confere saldo. O semi-preparado sai do estoque quando a etiqueta é lida na OP; o bruto, na contagem."; "Confirmar Pedido de Produção" sempre habilitado com receita escolhida | `NewProductionView`, `OrderPreviewTable` |
| M03 | Estados: "Nenhum lote válido" no semi sem lote; `EXPIRY_ALERT_NOT_FOUND`; prévia carregando e com erro | — |
| C02 | Cartões Rendimento esperado, Ficha técnica, Validade; "Insumos da receita" com Quantidade da receita, Usar primeiro, Etiquetas lidas ("2 porções · 1 kg", "Nenhuma ainda", "—" no bruto); "Ler etiquetas"; "Etiquetas lidas nesta OP" / "{n} etiquetas · cada leitura já saiu do estoque" com Etiqueta, Quantidade, Quem leu, Hora, Ações; nota "A produção não reserva nem baixa nada. O bruto só sai do estoque na contagem; o semi-preparado sai na leitura da etiqueta."; "Cancelar produção" e "Concluir produção" | `OrderDetailView`, `OrderItemsTable`, `OrderLabelUses` |
| C09 | Selos "Concluída" e "Origem corrigida"; aviso informativo "Origem corrigida" / "{quem} devolveu a {porção} do {item} ({lote}) às {hh:mm} e leu a {porção}. O custo e a validade impressa deste lote não mudam."; cartão Lote "6 de 6 porções de 2 un · vence …"; aviso "Custo incompleto"; colunas Estimado da ficha, Lido na OP ("Origem não informada"), Custo da ficha ("Sem custo"); linhas de leitura "etiqueta certa, ligada à correção" e "devolvida por {nome} às {hh:mm}" (riscada) | `OrderDetailView`, `OrderLabelUses`, `OrderCostCard` |
| C10 | A mesma OP concluída para cozinheiro e aparelho: sem R$ nem saldo do lote | `OrderDetailView` |
| C04 a C06 | Concluir em etapas: Dados, Etiquetas lidas ("Confira as etiquetas lidas" / "São as que entraram nesta produção? Devolva as que não foram usadas."), Responsável e PIN (só aparelho); linha "{item} · {porção}", lote, "{nome}, {hh:mm}", quantidade, "Devolver"; aviso âmbar "{semi}: nenhuma etiqueta lida" / "A receita pede {q}. Sem leitura, a produção é concluída com "Origem não informada"." com "Ler etiqueta"; "Voltar" e "Conferi, continuar" | `CompleteOrderDialog`, `OrderLabelCheck` |
| C07 | Cancelar "Insumos não usados" com leituras: aviso âmbar "Devolva antes as {n} etiquetas lidas nesta OP" / "Se nada foi usado, elas precisam voltar ao estoque para cancelar."; a lista com "Devolver"; "Continuar" desabilitado até devolver todas | `CancelOrderDialog`, `OrderLabelCheck` |
| C08 | "Houve perda" / "Os insumos foram usados e perdidos. Nada volta."; CAUSA DA PERDA: Estragou, Queda ou quebra, Contaminação, Erro de preparo, Outro; JUSTIFICATIVA "Mínimo de 10 caracteres."; aviso informativo "O bruto da ficha vira perda declarada" / "{insumos com quantidade}. As {n} etiquetas já lidas contam como perda no relatório." | `CancelOrderForm` |
| C11 | Estados: `ORDER_HAS_LABEL_USES`, `ORDER_NOT_PENDING`, erros da leitura | — |
| D01 | Lotes e Validade do cozinheiro e do aparelho: "{n} de {total} porções de {q}", sem saldo em kg | `LotsTable` |
| D02 | Lotes e Validade do admin e do estoquista: "Ler etiqueta" e "Nova Produção" no cabeçalho; cartões Lotes válidos, Vencem em 24 h, Vencidos com saldo; saldo "7 de 10 porções e 1 sobra" | `LotsView`, `LotsSummaryCards` |
| D03, D04 | Detalhe do lote do cozinheiro e do aparelho (porcionado e lote inteiro): sem saldo em kg nem custo | `LotDetailView` |
| D05 | Detalhe do lote do admin: cartões SALDO ATUAL ("{n} de {total} porções de {q} e {m} sobra de {q}"), VALIDADE, CONSERVAÇÃO, CUSTO DA FICHA ("Só o administrador vê"); "Insumos da receita" com LOTE DE ORIGEM ("Sem lote" no bruto); "Etiquetas" / "Uma por porção, com quem leu por último." com ETIQUETA, QUANTIDADE, SITUAÇÃO, ÚLTIMA LEITURA, AÇÕES; "Ler etiqueta" e "Imprimir etiquetas" | `LotDetailView`, `LotLabelsTable` |
| D06 | "Devolver leitura" / "{porção} de {item} · {lote}"; "Lida por {nome} em {data} às {hora}" / "{q} · dentro da {OP} (concluída)"; aviso âmbar "Passaram {h} horas da leitura. A porção volta a "Guardada" e ficam registrados os dois nomes. Confira se ela está mesmo na geladeira."; Justificativa (mínimo 10) e "Sua senha"; "Cancelar" e "Devolver ao estoque" | `AdminReturnDialog` |
| D07 | Página do QR no celular: cartão da porção destacada ("Porção 3 de 10", "{q} · vence …", situação), "Ler etiqueta" e "Abrir este link não tira nada do estoque."; lote, porções e etiquetas com a porção do QR destacada | `LotDetailView` (modo QR) |
| D10 | Menus de três pontos: OP pendente (Ver detalhes, Ler etiquetas, Concluir, Cancelar); lote (Ver lote, Imprimir etiquetas, Descartar lote); etiqueta do lote (Ler esta etiqueta, Devolver leitura — admin, Reimprimir) | `OrderActionsMenu`, `LotActionsMenu`, `LotLabelsTable` |

## 4. Rotas e navegação

- Saem `producao-separacao` e `dispositivo-producao-separacao`; a URL antiga cai no `NotFound` de hoje.
- Sai a aba "Separação" do `ProductionTabs`.
- `l/:lotId` continua redirecionando ao detalhe do lote com `?p=` e `?q=`; o detalhe entra no modo QR (D07) quando há `p`.
- O cozinheiro continua abrindo Produção, Lotes e Validade e o detalhe do lote (todas as rotas sem `roles`).

## 5. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `features/production/schemas/order.schema.ts` | alterar | §8.1 |
| `features/production/schemas/new-order.schema.ts` | alterar | Prévia sem `free_quantity`, `status`, `separated_quantity`, `can_open`; com `use_first` |
| `features/production/schemas/lot.schema.ts` | alterar | §8.2 |
| `features/production/schemas/expiry-alert.schema.ts` | criar | §8.3 |
| `features/production/schemas/label-use.schema.ts` | criar | `LabelUseOut` da Inventory 30 (mesmos campos da Inventory 32 §8.1; a feature não importa `inventory`) |
| `features/production/schemas/separation.schema.ts` | apagar | D3 |
| `features/production/service.ts` | alterar | §9.1 |
| `features/production/constants.ts`, `types.ts`, `fixtures.ts` | alterar | Chaves de cache novas; sem separação; fixtures da §8 |
| `features/production/route.ts` | alterar | §4 |
| `features/production/composables/useExpiryAlerts.ts` | criar | §9.2 |
| `features/production/composables/useOrderLabelUses.ts` | criar | §9.3 |
| `features/production/composables/useLabelReturn.ts` | criar | Devolução simples e pelo admin (§9.4) |
| `features/production/composables/useLotLabelUses.ts` | criar | `GET /inventory/lots/{id}/label-uses` |
| `features/production/composables/useOrderPreview.ts`, `useCloseOrder.ts`, `useOrdersSummary.ts`, `useLots.ts`, `useLot.ts` | alterar | Sem saldo; `CANCEL` com as cinco causas; summary do dia |
| `features/production/composables/useSeparate.ts`, `useSeparations.ts`, `useReturnSeparated.ts`, `useExpiredLoss.ts` | apagar | D3 e D4 |
| `features/production/views/ProductionView.vue` | alterar | §10.1 |
| `features/production/views/NewProductionView.vue` | alterar | §10.2 |
| `features/production/views/OrderDetailView.vue` | alterar | §10.3 |
| `features/production/views/LotsView.vue` | alterar | §10.5 |
| `features/production/views/LotDetailView.vue` | alterar | §10.6 |
| `features/production/views/SeparationView.vue` (+ `.test.ts`, `.stories.ts`) | apagar | D3 |
| `features/production/components/ExpiryReviewBanner.vue`, `ExpiryReviewDrawer.vue` | criar | §10.1 |
| `features/production/components/OrderLabelUses.vue` | criar | Seção "Etiquetas lidas nesta OP" (§10.3) |
| `features/production/components/OrderLabelCheck.vue` | criar | Lista de leituras com "Devolver" e aviso do semi sem leitura (C05 a C07) |
| `features/production/components/AdminReturnDialog.vue` | criar | D06 |
| `features/production/components/OrdersSummaryCards.vue`, `OrdersTable.vue`, `OrderPreviewTable.vue`, `OrderItemsTable.vue`, `OrderHeader.vue`, `OrderLotCard.vue`, `OrderCostCard.vue`, `OrderActionsMenu.vue`, `CompleteOrderDialog.vue`, `CompleteOrderForm.vue`, `CancelOrderDialog.vue`, `CancelOrderForm.vue`, `ProductionTabs.vue`, `ProductionAlerts.vue`, `LotsTable.vue`, `LotsSummaryCards.vue`, `LotSummaryCards.vue`, `LotHeader.vue`, `LotLabelsTable.vue`, `LotActionsMenu.vue`, `LotInputsTable.vue` | alterar | §10 |
| `features/production/components/SeparateButton.vue`, `SeparateByCode.vue`, `SeparateByQr.vue`, `SeparateDialog.vue`, `SeparateUnlotted.vue`, `SeparatedCoverageList.vue`, `SeparationFilters.vue`, `SeparationSummaryCards.vue`, `SeparationTable.vue`, `ReturnDialog.vue`, `StockStatusBadge.vue`, `ExpiredLossDialog.vue`, `ExpiredLossReview.vue` | apagar | D3 e D4 |
| `features/production/components/order-status-presentation.ts`, `lot-presentation.ts` | alterar | Situação da porção sem `separated`; causas novas |
| `features/production/README.md` | alterar | Sem separação; arquivos novos |
| Stories das views e componentes alterados | alterar | Respostas novas |
| Testes do §13 | alterar | — |

Conferido no código (2026-12-03): `OrderDetailView`, `ProductionView` e `LotsView` importam a separação (`SeparateDialog`, `SeparateButton`, `useUnlottedItems`); o resumo das ordens (`count_summary`) devolve as pendentes de agora e as concluídas no período, então o dia de hoje dá "Concluídas hoje"; `LotsSummaryOut` já tem `expiring_count` e `expired_with_balance_count`; `GET /inventory/lots` e o detalhe devolvem `LotCookListOut`/`LotCookOut` ao cozinheiro e ao aparelho (Inventory 31).

### 5.1. Testes existentes que quebram

| Arquivo | O que fazer |
|---------|-------------|
| `schemas/order.schema.test.ts`, `new-order.schema.test.ts` | Fixtures sem os campos de saldo e separação; casos 1 a 4 |
| `components/new-order.test.ts`, `order-detail.test.ts`, `closing-dialogs.test.ts`, `action-forms.test.ts`, `OrdersTable.test.ts` | Sem status de estoque, sem "Separar", causas novas; casos 8 a 20 |
| `views/ProductionView.test.ts`, `NewProductionView.test.ts`, `OrderDetailView.test.ts`, `LotsView.test.ts`, `LotDetailView.test.ts`, `completion.test.ts`, `production-device.test.ts` | Sem separação; casos 5 a 7 e 21 a 32 |
| `views/SeparationView.test.ts` | Apagar com a tela (D3) |

## 6. Contrato consumido

| Rota | Uso |
|------|-----|
| `GET /production/orders/summary?day=hoje` | `pending_count` (agora) e `completed_count` (hoje) |
| `GET /inventory/lots/summary` | `expiring_count` e `expired_with_balance_count` nos cartões da Visão Geral; os quatro em Lotes e Validade |
| `GET /production/expiry-alerts` (admin) | Faixa e gaveta |
| `POST /production/expiry-alerts/{use_id}/seen` (admin) | `204`; `404 EXPIRY_ALERT_NOT_FOUND` |
| `POST /production/orders/preview` | `PreviewItemOut { item, required_quantity, use_first }` |
| `GET /production/orders/{id}` | `OrderOut` (admin e estoquista) ou `OrderCookOut` (cozinheiro e aparelho) |
| `POST /production/orders/{id}/label-uses` | Pela ponte da Inventory 32 (D1) |
| `POST /production/orders/{id}/completion`, `.../cancellation` | Como hoje; `loss.category` nas cinco causas; `409 ORDER_HAS_LABEL_USES` |
| `POST /inventory/label-uses/{id}/return` `{ quantity?, password?, justification? }` | "Devolver" na conclusão, no cancelamento e no lote; o admin depois do prazo manda senha e justificativa (139) |
| `GET /inventory/lots/{id}/label-uses` | Última leitura de cada etiqueta e "Devolver leitura" do admin |
| `GET /inventory/lots`, `GET /inventory/lots/{id}` | `LotListOut`/`LotOut` ou `LotCookListOut`/`LotCookOut` |

## 7. Ações e erros

| Ação | Sucesso | Erro → texto |
|------|---------|--------------|
| Marcar como visto | O cartão sai; ao sair o último, a gaveta fecha e a faixa some | `EXPIRY_ALERT_NOT_FOUND` → "Este aviso já foi marcado como visto." e a lista recarrega; outro → "Não foi possível marcar o aviso. Tente de novo." |
| Ler etiquetas (OP) | Ao fechar o diálogo com `changed`, a OP recarrega | Os da leitura, no diálogo (Inventory 32 §9) |
| Devolver (conclusão, cancelamento) | A linha sai da lista; a OP recarrega | Mensagem da API no `BaseAlert` do diálogo; `LABEL_RETURN_*` com o texto da Inventory 32 §9 |
| Cancelar sem uso | Como hoje | `ORDER_HAS_LABEL_USES` → "Devolva as etiquetas lidas nesta ordem antes de cancelar." e a lista recarrega |
| Cancelar com perda | Como hoje | `VALIDATION_ERROR` na causa ou na justificativa, no campo |
| Devolver leitura (admin) | Fecha; "Leitura devolvida ao estoque." na página; lote e leituras recarregam | `INVALID_PASSWORD` → "Senha incorreta." no campo; `LABEL_RETURN_*` → texto da Inventory 32 §9 |
| Abrir ordem | Como hoje, sem `INSUFFICIENT_FREE_STOCK` | — |

## 8. Schemas

### 8.1. `order.schema.ts`

- `orderListItemSchema`: sai `separation_status`.
- `lossCategorySchema = z.enum(['spoiled', 'dropped', 'contamination', 'prep_error', 'other', 'burn', 'weighing_error'])`: as duas últimas só para o histórico (Production 20 D1); o formulário oferece as cinco primeiras.
- `orderItemSchema` (cozinheiro): `item`, `required_quantity`, `read_quantity: decimalText.nullable()`, `use_first: z.array(lotRefSchema)`, `consumed_lots`. Para admin e estoquista, `.extend({ posted_total_value, posted_unit_cost })` com `.nullable().optional()`: um schema só, os campos de R$ opcionais (D5).
- `orderLotSchema`: `balance` opcional; entra `origin_corrected: z.boolean()`.
- `orderSchema`: entram `label_uses: z.array(labelUseSchema)` e `real_missing_cost: decimalText.nullable().optional()`; os campos de R$ ficam `.nullable().optional()`.
- `consumedLotSchema`: sai `portions_label` do planejado (só `lot` e `quantity`).

### 8.2. `lot.schema.ts`

- `portionStatusSchema`: sai `separated`.
- `lotListItemSchema` (admin e estoquista): saem `separated_quantity`; `lotSchema`: sai `stored_quantity`, entra `origin_corrected`.
- `lotCookListItemSchema` e `lotCookSchema` (Inventory 31): sem `initial_quantity`, `balance`; com `portioning`, `labels_in_stock`, `portion_count`, `portion_quantity`; porções com `quantity` nulo no lote inteiro.
- `anyLotListItemSchema = z.union([lotListItemSchema, lotCookListItemSchema])` e `anyLotSchema` idem; o tipo distingue pela presença de `balance` (`isManagerLot(lot)`).

### 8.3. `expiry-alert.schema.ts`

```ts
export const expiryAlertSchema = z.object({
  use_id: z.uuid(),
  label_item_name: z.string().min(1),
  label_lot_code: z.string().min(1),
  label_expires_at: z.string().min(1),
  lot: lotRefSchema, // of the order
  order_code: z.string().min(1).optional(), // absent today: the card falls back to the lot code
  actor_name: z.string().min(1),
  created_at: z.string().min(1),
})
```

O cartão mostra "{lot.item_name} · {lot.code}" (o código do lote é o da OP, decisão 43).

## 9. Dados

### 9.1. `service.ts`

`getExpiryAlerts()`, `markExpiryAlertSeen(useId)`, `readLabelInOrder(orderId, body)` (usado só pela ponte, D1), `returnLabelUse(useId, body)`, `getLotLabelUses(lotId, page)`; `getLots`/`getLot` passam a `anyLot*`. Saem `getSeparations`, `getSeparationsSummary`, `separate`, `returnSeparated`, `registerExpiredLoss`, `getUnlottedItems`.

### 9.2. `useExpiryAlerts`

Query só com `role === 'admin'` (`enabled`); mutação `markSeen` que remove o aviso do cache e, no `404`, invalida a query.

### 9.3. `useOrderLabelUses(order)`

Deriva de `order.label_uses`: as leituras com `remaining_quantity > 0` (as que impedem o cancelamento sem uso), os semis da ficha sem leitura (aviso do C05/C06) e o texto "{n} etiquetas · cada leitura já saiu do estoque".

### 9.4. `useLabelReturn`

`returnUse(use, { password?, justification? })` → `POST /inventory/label-uses/{id}/return` com `quantity` só quando o lote é inteiro (a quantidade restante). Invalida a OP, o lote e as leituras do lote.

## 10. Componentes e telas

### 10.1. Visão Geral (`ProductionView`)

- Cabeçalho: "Ler etiqueta" (secundário, ícone `ScanLine`) chama `requestLabelReading()`; some sem host (`isLabelReadingAvailable()` falso) e no aparelho até a Operational 10 (D2). "Nova Produção" como hoje.
- `ExpiryReviewBanner` (admin, com avisos): `BaseAlert` âmbar com o texto do M01 e "Ver detalhes", que abre `ExpiryReviewDrawer` (`BaseDrawer`, padrão das pendências da contagem). "Ver lote →" leva a `producao-lote`.
- `OrdersSummaryCards`: os quatro cartões do M01, sempre visíveis (zero sem lote); os dois de validade são links para `producao-lotes` com `?situacao=vence-em-breve` e `?situacao=vencido` (o filtro que já existe).
- `OrdersTable`: sai a coluna/selo de separação.
- Saem `SeparateButton` e o aviso de separado.

### 10.2. Nova Produção

`OrderPreviewTable` com INSUMO (selo "Semi-preparado" no semi), QTD. NECESSÁRIA e USAR PRIMEIRO: até 3 linhas "{código} vence dd/mm"; "Nenhum lote válido" no semi com `use_first` vazio; "—" no bruto. Nota informativa do M02 abaixo da tabela. Saem os cartões e textos de saldo, "Estoque OK", "Atenção necessária", "Há insumos sem saldo livre suficiente." e o selo "Insumos validados em estoque". O botão de confirmar só depende de ter receita válida.

### 10.3. Detalhe da OP

- `OrderItemsTable` pendente: Insumo, Quantidade da receita, Usar primeiro, Etiquetas lidas ("{n} porções · {q}" pelas leituras do item; "Nenhuma ainda" no semi; "—" no bruto). Concluída: Estimado da ficha, Lido na OP ("Origem não informada" quando o semi não teve leitura), Custo da ficha (admin e estoquista; "Sem custo" quando nulo). Sai o botão "Separar".
- "Ler etiquetas" (pendente, app): `requestLabelReading({ order: { id, code } })`; com `changed`, invalida a OP.
- `OrderLabelUses`: a seção do C02/C09; leitura devolvida riscada com "devolvida por {nome} às {hh:mm}"; a leitura com `corrects_use_id` mostra "etiqueta certa, ligada à correção". Ações da linha (pendente): "Devolver" (`useLabelReturn`).
- `OrderHeader`: selo "Origem corrigida" (`lot.origin_corrected`); aviso informativo do C09 montado a partir da leitura devolvida e da que a corrigiu.
- `OrderCostCard`: aviso "Custo incompleto" com `real_missing_cost` maior que zero.
- `OrderLotCard`: "{labels_in_stock} de {portion_count} porções de {q} · vence …" para todos; o saldo em kg só com `balance`.
- Nota do C02 abaixo dos insumos na OP pendente.

### 10.4. Concluir e cancelar

- `CompleteOrderDialog`: etapa nova "Etiquetas lidas" depois de "Dados" (no app: 2 etapas; no aparelho: 3, com Responsável e PIN). `OrderLabelCheck` lista as leituras ativas com "Devolver" e o aviso âmbar por semi sem leitura com "Ler etiqueta" (no app, pela ponte com a OP; no aparelho, Operational 10). "Conferi, continuar" avança.
- `CancelOrderDialog` sem uso: com leituras ativas, aviso âmbar e `OrderLabelCheck`; "Continuar" desabilitado até a lista esvaziar.
- `CancelOrderForm` com perda: as cinco causas como `BaseSegmentedControl` (Estragou, Queda ou quebra, Contaminação, Erro de preparo, Outro); aviso informativo "O bruto da ficha vira perda declarada" com os insumos brutos e as quantidades da OP, e "As {n} etiquetas já lidas contam como perda no relatório." quando há leituras.

### 10.5. Lotes e Validade

- `LotsView`: "Ler etiqueta" no cabeçalho (como §10.1) e "Nova Produção"; sem `SeparateButton` nem o aviso de itens sem lote da separação.
- `LotsTable`: saldo "{n} de {total} porções de {q}" (e "e {m} sobra" no admin), para todos; o kg só com `balance`. Menu do D10.
- `LotsSummaryCards`: Lotes válidos, Vencem em 24 h, Vencidos com saldo.

### 10.6. Detalhe do lote

- `LotSummaryCards`: SALDO ATUAL só para admin e estoquista; CUSTO DA FICHA só admin, com "Só o administrador vê"; o cozinheiro vê porções e validade (D03, D04).
- `LotLabelsTable`: ETIQUETA, QUANTIDADE, SITUAÇÃO (Guardada, Usada, Etiqueta pendente, Substituída), ÚLTIMA LEITURA (D6) e AÇÕES: "Ler esta etiqueta" (`requestLabelReading({ lotId, portionNumber })`), "Devolver leitura" (admin, quando a última leitura tem `can_return` e `needs_password`; abre `AdminReturnDialog`; sem senha, abre o diálogo da Inventory 32 no painel de devolução), "Reimprimir".
- `AdminReturnDialog` (D06): `BaseDialog` com o resumo, o aviso de horas (`now − used_at`, arredondado para baixo), Justificativa (10 a 400) e "Sua senha" (`BaseInput` com olho); envia `{ password, justification }`.
- Modo QR (`?p=`): cartão da porção destacada no topo, "Ler etiqueta" de largura toda (`requestLabelReading({ lotId, portionNumber })`) e "Abrir este link não tira nada do estoque."; a linha da porção destacada na tabela. Abrir a página nunca grava (D07).
- `LotActionsMenu`: sai "Registrar perda por validade"; o vencido com saldo usa "Descartar lote" (D4).

## 11. Especificação técnica

A ponte da Inventory 32 ganha o contexto da OP (D1; nota de revisão na Inventory 32):

```ts
export type LabelReadingRequest =
  | { lotId: string; portionNumber: number }
  | { lotCode: string; portionLabel: string }
  | { order: { id: string; code: string } } // reads go to POST /production/orders/{id}/label-uses
```

Com `order`, o diálogo abre no scan, a descrição vira "As leituras entram na {código}." e cada leitura vai para a rota da OP, com o mesmo corpo e a mesma resposta (`LabelUseOut`). Desfazer e sobra continuam pelas rotas do `inventory`.

## 12. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A leitura na OP do app reaproveita o diálogo da Inventory 32 pela ponte, com `order` no pedido | Um diálogo só para os painéis de devolução, sobra e lote inteiro; a feature `production` não importa `inventory` |
| D2 | "Ler etiquetas" na OP e "Ler etiqueta" na Visão Geral não aparecem no aparelho nesta spec | O aparelho lê com o PIN no fim (`/operational/labels/batch`): Operational 10 |
| D3 | A separação sai inteira do frontend (tela, rota, componentes, composables e schema) | Decisão 88: não há mais separado; a confirmação de apagar arquivos é pedida ao ativar a spec (AGENT §6.2) |
| D4 | Sai a "perda por validade" do separado; o lote vencido usa "Descartar lote" | Sem separado, só resta o descarte (101) |
| D5 | Um schema de OP com os campos de R$ e saldo opcionais, não dois | O cozinheiro e o aparelho já usam a mesma tela com `canSeeValues` |
| D6 | "Última leitura" junta as leituras do lote pela porção, a mais nova | `LotPortionOut` não traz a leitura; o endpoint das leituras do lote já existe |
| D7 | Os cartões de validade da Visão Geral vêm de `GET /inventory/lots/summary` | `OrdersSummaryOut` não tem validade; a rota já existe para todos os papéis |

## 13. Ajustes em outras specs (notas de revisão a aplicar na conclusão)

- Inventory 32 (backlog): a ponte ganha `{ order }` (§11).
- Production 04, 05, 06, 08, 09, 10, 11, 13 e 14 (concluídas): separação, saldo e causas antigas saem das telas.

## 14. Critérios de aceite

- [x] A Visão Geral mostra os quatro cartões, sem a aba Separação; o admin vê a faixa e marca avisos como vistos na gaveta.
- [x] A Nova Produção abre sem saldo, com "Usar primeiro" e "Nenhum lote válido".
- [x] O detalhe da OP mostra as etiquetas lidas; no app, "Ler etiquetas" lê pela rota da OP e a tela recarrega.
- [x] Concluir passa por "Confira as etiquetas lidas"; cancelar sem uso exige devolver as leituras; cancelar com perda oferece as cinco causas.
- [x] O cozinheiro e o aparelho não veem saldo em kg nem R$ na OP e nos lotes.
- [x] O admin devolve uma leitura antiga com senha e justificativa.
- [x] A página do QR destaca a porção e não grava nada ao abrir.
- [x] Nenhum arquivo, rota ou texto da separação restante no frontend. (Rota, telas e textos saíram; `PortionChips.vue` e `LeftoverLabelDialog.vue` foram apagados em 2026-12-04, Revisão 7.)
- [x] Os casos da §15 passam; `npm run test`, `vue-tsc` e `lint` limpos.

## 15. Casos de teste

**Schemas**
1. `orderSchema` aceita a resposta do admin e a do cozinheiro (sem R$, `balance` nem `posted_*`).
2. `lossCategorySchema` aceita as cinco causas e as duas antigas.
3. `anyLotSchema` aceita `LotOut` e `LotCookOut`; `isManagerLot` distingue.
4. A prévia aceita `use_first` vazio e com 3 lotes.

**`views/ProductionView.test.ts`**
5. Quatro cartões com os números do summary do dia e do resumo de lotes; zero sem lote.
6. Admin com avisos: faixa e gaveta; "Marcar como visto" remove o cartão; no último, a gaveta fecha; `404` mostra o texto e recarrega.
7. Estoquista e cozinheiro: sem faixa e sem chamada a `/expiry-alerts`.

**`components/new-order.test.ts`**
8. Semi com lotes mostra até 3 códigos; sem lote, "Nenhum lote válido"; bruto, "—".
9. Sem textos de saldo; o confirmar não depende de estoque.

**`components/order-detail.test.ts`**
10. Pendente: "Etiquetas lidas" por item ("2 porções · 1 kg", "Nenhuma ainda", "—").
11. "Ler etiquetas" chama `requestLabelReading({ order })` e invalida a OP com `changed`.
12. Seção de leituras com a devolvida riscada e a da correção marcada.
13. Concluída com `origin_corrected`: selo e aviso; "Custo incompleto" com `real_missing_cost`.
14. Cozinheiro: sem Custo da ficha e sem saldo do lote.

**`components/closing-dialogs.test.ts`**
15. Concluir: a etapa de etiquetas lista as leituras; "Devolver" chama o return e tira a linha.
16. Semi sem leitura mostra o aviso com "Origem não informada".
17. Cancelar sem uso com leituras: "Continuar" desabilitado até devolver todas.
18. `ORDER_HAS_LABEL_USES` mostra o texto e recarrega.
19. Perda: cinco causas; o aviso lista o bruto e as etiquetas lidas.
20. Aparelho: concluir tem três etapas.

**`views/LotsView.test.ts`**
21. Admin: saldo em porções e sobra; cozinheiro: só porções.
22. "Ler etiqueta" chama a ponte sem pedido; sem host, o botão some.

**`views/LotDetailView.test.ts`**
23. Admin vê SALDO ATUAL e CUSTO DA FICHA; estoquista não vê o custo; cozinheiro não vê nenhum dos dois.
24. "Última leitura" mostra a leitura mais nova da porção.
25. "Ler esta etiqueta" chama a ponte com `{ lotId, portionNumber }`.
26. "Devolver leitura" com `needs_password` abre o D06; envia senha e justificativa; `INVALID_PASSWORD` no campo.
27. Modo QR: porção destacada, "Abrir este link não tira nada do estoque." e nenhuma escrita ao montar.
28. O menu do lote vencido tem "Descartar lote" e não tem "Registrar perda por validade".

**`views/production-device.test.ts`, `completion.test.ts`**
29. Aparelho: sem "Ler etiquetas" na OP e sem "Ler etiqueta" na Visão Geral (D2).
30. Aparelho: OP e lote abrem com as respostas do cozinheiro.
31. A rota `producao-separacao` não existe.
32. `OrdersTable` sem selo de separação.
