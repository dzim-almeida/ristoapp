# Inventory — Histórico de alterações

> Entradas anteriores a 2026-12-03: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-07 — Inventory 42, Revisão 4: a guarda do código digitado também no aparelho

**Módulos afetados:** operational (backend), inventory (docs)

### Alterado
- `GET /operational/inventory/lots/by-code` responde sempre 403 `FORBIDDEN_ROLE` (código digitado é só do admin e o aparelho nunca é admin). `GET /operational/inventory/labels` com `code` responde 403; com `lot_id` e porção (QR) segue 200.

## 2026-12-07 — Inventory 42, Revisão 3: o código digitado é só do admin, no servidor e no aparelho

**Módulos afetados:** inventory (backend e frontend)

### Alterado
- `GET /inventory/labels/by-code` com `code` e `GET /inventory/lots/by-code`: só o admin (decisão 168). Estoquista e cozinheiro recebem 403 `FORBIDDEN_ROLE`, sem dado. O admin recebe o mesmo de antes. A leitura por `lot_id` e porção segue aberta a todos.
- Aparelho: o `DeviceLabelReadingDialog` lê só pela câmera (sai a aba "Digitar código").

### Removido
- `lookup` e `findLot` do `useDeviceLabelReading`, a prop `mode` do `DeviceReadList` e as props `device` e `included` do `LabelCodeLookup` (só o aparelho as usava).

## 2026-12-07 — Operational 13: Insumos no aparelho, perda pela linha e leitura só de baixa

**Módulos afetados:** inventory (frontend), transactions (frontend: rota e tela de Movimentações do aparelho saíram)

### Alterado
- Aparelho: o menu tem **Insumos** (ordem 17) e não tem **Movimentações** (decisão 159). `DeviceItemsView` lista os insumos com nome, unidade e categoria, sem saldo, com busca e filtro de categoria.
- Insumo bruto: "Registrar perda" abre `DeviceLossDialog` (quantidade, causa, justificativa de 10 a 500 caracteres, confirmação e PIN no fim). A perda grava como Perda no livro (decisão 160). Sem corrigir nem cancelar: só o admin estorna. Semi-preparado: "Ver lotes" leva à lista de lotes do aparelho.
- Ler etiqueta do aparelho: cada leitura entra como "Porção baixada" ou "Pote baixado" (decisão 151). Sem devolução, sem sobra e sem quantidade do pote. Etiqueta já usada é recusada. O lote só manda operações `use`.

### Removido
- `features/movements/device/` (Movimentações e perda do aparelho), `MyMovementsTable`, `MyMovementBadge`, `MyMovementActionsMenu`, `DeclaredLossFields`, `useLossItemSearch` e `useDeclaredLosses`. O `App.vue` deixa de montar o `DeviceDeclaredLossHost`.

### Não alterado
- `shared/composables/useDeclaredLoss.ts` segue no código por decisão do usuário (a), sem consumidor de produção.
- Sem migração e sem mudança de API. Verificação no navegador do aparelho: não feita.

## 2026-12-07 — Inventory 42 Leitor só QR; "Digitar código" só para o admin (tela e guarda do código no servidor)
**Módulos afetados:** inventory (frontend e backend), stock-count (backend, só a guarda do `code`)
### Alterado
- `LabelReadingDialog` (app) e `CountLabelReadingDialog` (contagem): a aba "Digitar código" só aparece para o admin (sessão em `features/auth/store.ts`, `hasRole('admin')`). Para os outros papéis não há seletor de modo: a câmera fica direto, e aparece a linha "Não conseguiu ler? Peça ao admin para ler esta etiqueta pelo código." (D3, texto da §11 da spec). Sem campo de código fora do admin.
- Backend, por decisão 168 (opção A, autorizada pelo usuário na sessão): `GET /inventory/labels/by-code` com `code` e `POST /stock-count/executions/{id}/labels` com `code` respondem 403 `FORBIDDEN_ROLE` para o estoquista, antes da checagem de responsável. A leitura pela câmera (`lot_id` e porção) não muda.
### Não alterado
- Aparelho (`features/inventory/device/`, `DeviceLabelReadingDialog`): a aba segue até a Operational 13, por instrução do coordenador.
- `BaseQrScanner` e `qr-decoder.ts`: sem mudança. O texto de câmera negada ou ausente (§11) não foi trocado: o componente escreve o próprio texto, que diz "ou use Digitar código".
### Pendente
- O estoquista ainda digita pelo caminho do lote do app (`GET /inventory/lots/by-code` e leitura por `lot_id`). A guarda pedida não cobre esse caminho; ver a decisão em `docs/inventory/SUMMARY.md`.
- O cozinheiro segue lendo por `code` em `labels/by-code`, como antes; a 168 diz "só o admin".
### Verificação
- Backend: `test_typed_code_is_not_for_stockist` nos dois arquivos (403 do estoquista com `code`, leitura pela câmera ainda 200 para o estoquista, e admin com `code`); suíte completa `TEST_DB=local uv run pytest`: 2769 passando, 0 falhando.
- Frontend: `LabelReadingDialog.test.ts` e `CountLabelReadingDialog.test.ts` (sessão de admin nos testes antigos; casos de estoquista novos): 14 passando nos dois arquivos. Suíte completa do frontend: 2535 testes passando nas linhas do reporter, 0 falhando; o resumo do vitest não saiu (o processo travou na finalização). `npm run lint` e `vue-tsc --noEmit -p tsconfig.app.json` sem erro.
- Navegador não verificado (critérios de navegador não rodados nesta sessão).

## 2026-12-07 — Inventory 41 Estoque do cozinheiro e leitura no app como baixa total (tela)
**Módulos afetados:** inventory (frontend), e os arquivos do aparelho que parseiam o contrato da Inventory 38 (sem mudança de comportamento)
### Adicionado
- Visão do cozinheiro no Estoque: lista com Insumo, Unidade e Categoria (`InventoryItemsTable` com `cook`), sem cartões, nível, aviso de contagem nem ações; detalhe com nome, unidade, categoria e tipo, e "Ver lotes" para o semi-preparado (`ItemDetailView` com `cookMode`).
- `useCookItem` (`GET /inventory/items/{id}` com `ItemCookOut`), `inventoryService.listCookItems`, `getCookItem`; `itemCookSchema`. O descarte do vencido pelo diálogo de leitura usa o `discardLot(lotId, justification)` da Inventory 20 Revisão 3.
- Justificativa do descarte no diálogo de leitura, de 10 a 500 caracteres (decisão 163); fecha a pendência da Inventory 20 Revisão 3 para a leitura da etiqueta.
### Alterado
- Rota `estoque` aberta ao cozinheiro (`roles: admin, stockist, cook`); categorias e troca de unidade continuam restritas.
- `LabelReadingDialog` e `useLabelReading` são leitura de baixa total: sem quantidade, devolução, sobra nem "Desfazer". Mensagens "Porção baixada." e "Pote baixado: o lote acabou.".
- `labelUseSchema` e `labelInfoSchema` seguem o contrato da Inventory 38 (sem os seis campos; com `reversed`, `can_reverse` e `reversal_refusal`).
- Aparelho: só para parsear o contrato novo. O passo de quantidade do pote e a devolução e a sobra do aparelho ficam como estavam (decisão do usuário, opção B; mudança fica para a Operational 13).
### Removido
- "Declarar perda" do menu do insumo e do detalhe (decisão 159).
- `returnLabel` e `labelLeftover` do serviço do app, e os tipos `LabelReturnResult` e `LabelLeftoverResult`.
### Verificação
- Suíte completa do frontend: 342 arquivos e 2531 testes passando, depois da última mudança de código (com o merge da `origin`); `npm run lint` e `vue-tsc` sem erros. Navegador não verificado (fica para a skill `verify`).
## 2026-12-07 — Descarte de lote com justificativa (Inventory 20 Revisão 3)
**Módulos afetados:** inventory (frontend)
### Alterado
- "Descartar lote" do bloco Lotes do insumo pede a justificativa (decisão 163): campo de 10 a 500 caracteres, sem espaços nas pontas, e o botão só habilita com ela. O texto vai no corpo de `POST /inventory/lots/{id}/discard`. Um 422 na justificativa aparece sob o campo.
### Pendente
- A leitura da etiqueta (A14, `useLabelReading`) ainda descarta sem justificativa: a API recusa com 422 até o painel de descarte ganhar o campo.
### Verificação
- `ItemLotsSection.test.ts` (campo, botão, envio e 422) e `service.test.ts` (corpo do descarte); sem migração nem backend.

## 2026-12-06 — Inventory 38 Leitura como baixa total e estorno da leitura
**Módulos afetados:** inventory (backend), operational (lote do aparelho), production e stock_count (só testes)
### Adicionado
- `POST /inventory/label-uses/{id}/reversal` (admin, com senha e motivo): estorna a leitura feita por engano com uma linha `reversal` pelo valor da original, na data da decisão 148; a etiqueta volta a "Guardada" e o saldo volta ao lote, inclusive de lote vencido e de leitura dentro de uma OP. Recusas: `LABEL_USE_ALREADY_REVERSED`, `LABEL_REVERSAL_NOT_ALLOWED`.
- `LabelUseOut.reversed`, `can_reverse` e `reversal_refusal`; `reverse_label_use` no `public.py`.
- `get_label_exits` (`LabelExit`, `LabelExitKind`): a linha que tirou cada etiqueta usada do estoque (leitura, perda do lote, descarte ou contagem), para a Stock-Count 31.
- `CountLotLine.reissue_label`: o pote pesado na contagem fica com a etiqueta aguardando impressão; o estorno da contagem a devolve a "Guardada".
### Alterado
- A leitura é baixa total: a porção sai inteira e o pote sai com o saldo inteiro do lote (`POST /label-uses` sem `quantity` nem `corrects_use_id`). Só admin e estoquista leem pelo app (cozinheiro: `403`).
- O lote do aparelho (`POST /operational/labels/batch`) tem só leituras.
### Removido
- Devolução e sobra etiquetada (`/return`, `/leftover`, `return_label`, `label_leftover`, `LABEL_RETURN_HOURS` e os erros só deles). As linhas e a tabela `stock_label_returns` antigas continuam como histórico.
### Verificação
- 25 casos novos e a suíte completa passando; sem migração.

## 2026-12-06 — Inventory 40 Saída, Perda e Ajuste manuais de volta
**Módulos afetados:** inventory (backend)
### Adicionado
- `POST /inventory/movements` aceita de novo Saída (`production_use`), Perda (`waste`) e Ajuste (`stock_adjustment`) para admin e estoquista, sem `lot_id` e com a data de agora; só a Entrada leva `received_at`. Saída e Perda saem pelo custo médio do momento; o Ajuste positivo leva o preço digitado.
- Semi-preparado: o movimento manual mexe só no "Sem lote"; sem saldo nele, `409 SEMI_LOT_MANUAL_NOT_ALLOWED`, mesmo que os lotes tenham saldo.
- O admin estorna os quatro tipos sem origem; a data do estorno segue a decisão 148.
### Removido
- `MANUAL_MOVEMENT_NOT_ALLOWED` e `purchase_body` (a rota volta a ler o corpo por `create_movement_body`).
### Verificação
- 20 casos novos e a suíte completa passando; sem migração.

## 2026-12-06 — Inventory 39 Perda no livro; o app do cozinheiro só consulta
**Módulos afetados:** inventory (backend e migração), operational (aparelho)
### Adicionado
- `register_declared_loss` grava a linha `waste` agora, pelo custo médio, com causa e justificativa (10 a 500 caracteres), e a perda declarada ligada a ela (`movement_id`); recusa sem mostrar o saldo (`LOSS_EXCEEDS_STOCK`) e recusa semi-preparado (`LOSS_SEMI_BY_LOT`).
- `POST /inventory/lots/{id}/losses` (admin e estoquista): perda das etiquetas escolhidas de um lote porcionado ou do pote inteiro; lote vencido aponta o descarte (`LOT_EXPIRED_USE_DISCARD`); `register_lot_loss` no `public.py`.
- `post_order_loss` e `OrderLoss` no `public.py`: a perda da OP cancelada sai até o saldo e devolve o que faltou.
- Estorno de `waste` pelo admin: a perda pelo lote devolve as etiquetas (`LOSS_REVERSAL_NOT_ALLOWED` quando uma já foi usada de novo); o descarte de vencido não se estorna.
- Migração `d9eac3448fcc`: `stock_declared_losses.movement_id` (único) e `lot_id`.
### Alterado
- `POST /lots/{id}/discard` pede `justification` e vira `notes` da linha; descarte, perda pelo lote e reimpressão de etiquetas passam a admin e estoquista (cozinheiro: `403`). No aparelho, o descarte leva a justificativa junto do PIN.
### Removido
- `POST`, `GET`, `PATCH` e `DELETE /inventory/declared-losses`, `GET /inventory/my-movements`, e no aparelho a correção e o cancelamento da perda e `GET /inventory/kitchen-movements` (respondem `404`).
### Verificação
- 29 casos novos (38 testes) passando; `downgrade -1` não verificado (recusado pelo classificador da sessão).

## 2026-12-04 — Ajustes das perguntas do `shared`
**Módulos afetados:** inventory (frontend), movements (frontend)
### Alterado
- Leitura da etiqueta: "Ler QR Code"/"Digitar código" e "Tirar"/"Devolver" com os ícones dentro do controle (A04), também no aparelho.
- Detalhe do insumo: "contado há…" dentro do cartão "Saldo atual" (I02).
- Menu do cozinheiro: "Movimentações" no lugar de "Minhas movimentações", que saía cortado; o título da página não muda.

## 2026-12-06 — Inventory 37 Data do estorno em ciclo fechado e leituras do livro por ciclo
**Módulos afetados:** inventory (backend)
### Alterado
- Estorno manual (`reverse_movement`): a linha de estorno leva a data da linha original, salvo quando uma contagem validada mediu o insumo depois dela (`last_counted_at`); então leva a data de agora e cai no ciclo aberto (decisão 148). Saldo, custo médio e ordem do livro não mudam. O estorno da contagem não muda.
### Adicionado
- `get_cycle_ledger_totals` (`public.py`): R$ por trecho entre fechamentos, insumo e tipo, com compras e saldo inicial; `entries_until` limita cada insumo ao marcador da validação.
- `get_dated_reversals` (`public.py`): estornos datados depois da linha original, com a data da original.
- Teste de contrato da decisão 149 em `test_architecture.py`: `ledger.append` com data do fato só nos caminhos registrados.
### Pendente
- Divergência da decisão 149 (Inventory 37, Revisão 1): `items.change_base_unit` e `production_output.post_production_output` também datam a linha pelo fato. Aguardando decisão do usuário.

## 2026-12-04 — Correções da verificação ponta a ponta (F12, F7)
**Módulos afetados:** inventory (backend e frontend), operational (aparelho). Relatório: [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](../stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md)
### Corrigido
- **F12:** o insumo com mínimo 0 deixa de contar como "abaixo do mínimo" quando está sem estoque, no card do resumo e no filtro da lista (`valuation.is_below_minimum`). O nível segue "Sem estoque" (Inventory 03, Revisão 5).
- **F7:** "Ler etiqueta" do aparelho abre no último modo usado; pelo código, a grade marca "lida agora" e a escolha se limpa depois de incluir (`LabelCodeLookup` ganha `included`; Operational 10, Revisão 4).

## 2026-12-04 — Stock-Count 22 Fim da reserva e da separação
**Módulos afetados:** inventory (backend, migração e frontend)
### Removido
- Reserva (Inventory 14) e separação (Inventory 18): código, rotas, tabelas `stock_reservations` e `stock_separations` (migração `76c98ea50f7d`) e o estado `separated` das etiquetas (as antigas viram `stored`).
- Do insumo: `reserved_quantity`, `free_quantity`, `reservations`, `separated_quantity`, `unlotted_stored_quantity`. Do lote: `separated_quantity`, `stored_quantity`. O `portionStatusSchema` do frontend recusa `separated`.
### Alterado
- `StockReference` e `StockShortage` em `services/contract.py`.

## 2026-12-04 — Ajustes da verificação no navegador e no Figma (Inventory 32, Revisão 6)
**Módulos afetados:** inventory (frontend), `App.vue` (hosts das pontes; conserta também a Transactions 20 e a Stock-Count 14)
### Corrigido
- Os diálogos abertos pelas pontes ("Ler etiqueta", "Declarar perda" e o painel de movimentação) não abriam no app: os hosts do `App.vue` ganham um `BaseTooltipProvider`.
- A tabela do Estoque cabe em 960 px de novo: "contado há…" quebra em até duas linhas, e o menu ⋮ volta a aparecer sem rolagem.
- "Digitar código": depois de cada leitura, a grade do lote mostra a porção como "usada" e limpa a escolha.
### Alterado
- Faixa da última contagem com o ícone de relógio; "Ler QR Code" / "Digitar código" no tom da marca.

## 2026-12-03 — Inventory 34 Cozinheiro sem Estoque e "Minhas movimentações" (frontend)
**Módulos afetados:** inventory e movements (frontend), auth (guard), nav (menu do cozinheiro)
### Adicionado
- Tela "Minhas movimentações" (`/minhas-movimentacoes`, só o cozinheiro, `order: 30` no menu): o que a pessoa registrou nos últimos 7 dias (`GET /inventory/my-movements`), agrupado por dia ("Hoje, 03/12", "Ontem, 02/12"), com os selos Leitura, Devolução, Sobra, Produção concluída, Perda declarada e Descarte, 50 linhas por página.
- Botões "Declarar perda" e "Ler etiqueta" (pela ponte); menu da linha com "Ver lote" (lotes com a busca), "Devolver" (a leitura pela ponte, com o código do lote e a porção) e, na perda ainda editável, "Corrigir perda" e "Cancelar a declaração".
### Alterado
- O Estoque (`/estoque` e filhas) passa a ser só do admin e do estoquista: sai do menu do cozinheiro e a URL mostra "Acesso negado" (decisão 122).
- `CancelLossDialog` aceita `CancellableLoss` (id, item, quantidade, unidade e data), que a aba de perdas e a tela nova preenchem.
- Guard de rotas (`features/auth/route.ts`): cada rota do caminho com `roles` precisa aceitar o papel; uma filha mais estreita que a mãe continua estreita.

