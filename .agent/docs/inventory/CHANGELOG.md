# Inventory — Histórico de alterações

> Entradas anteriores a 2026-11-20: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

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
**Módulos afetados:** inventory (backend e frontend), operational (aparelho). Relatório: [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](../stock-count/VERIFICACAO-CONTAGEM-E-ETIQUETA.md)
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

## 2026-12-03 — Inventory 32 Estoque sem reserva e leitura da etiqueta no app (frontend)
**Módulos afetados:** inventory (frontend), shared (ponte), App.vue
### Adicionado
- Diálogo "Ler etiqueta" (`LabelReadingDialog`) atrás da ponte `shared/composables/useLabelReading` e do `LabelReadingHost` no `App.vue`: leitura pelo QR e pelo código do lote com a grade de porções, lote inteiro por quantidade ("Tirar" e "Devolver"), devolução, "Desfazer", sobra etiquetada com "Ver lote", descarte do lote vencido, correção da OP concluída e leitura dentro de uma OP. Cada leitura grava na hora.
- "contado há X dias" abaixo do saldo na Visão Geral e no detalhe, em cinza, âmbar e vermelho; faixa "Última contagem completa há X dias" com "Ver contagens".
- "Declarar perda" no menu da linha e no menu "Ações" do insumo bruto, pela ponte da perda declarada.
- Detalhe do bruto: legendas "média das entradas" e "saldo × custo médio" e o aviso de que o saldo do bruto é o da última contagem mais as entradas.
### Removido
- Reservas do detalhe (`ItemReservations`), a coluna "Separado" do bloco Lotes e o aviso de saldo desatualizado das vendas no Estoque (`useSalesStatus`, `getSalesStatus`); os schemas deixam de ler reserva, livre, separado e vencido.

## 2026-12-03 — Inventory 36 Tipo do insumo nas movimentações (backend)
**Módulos afetados:** inventory
### Adicionado
- `MovementOut.item.kind` (`raw` ou `semi_prepared`) e o filtro `item_kind` em `GET /inventory/movements`, para separar "Consumo da contagem" de "Saída sem leitura" (J03).

## 2026-12-03 — Inventory 35 Leitura das perdas declaradas para a aba de Movimentações (backend)
**Módulos afetados:** inventory (contrato), stock-count (próximo consumidor)
### Adicionado
- `list_declared_loss_rows` no `public.py`: perdas com canceladas opcionais, categoria, busca pelo nome do insumo, filtros por insumo, pessoa, causa e período, `from_device` e o valor estimado pelo custo médio de agora; paginação opcional.
- `list_declared_loss_actors`: quem já declarou, para o filtro de pessoas.
### Alterado
- `can_edit` passa a ser `False` em perda cancelada (só visível na leitura nova; a rota da Inventory 29 continua sem canceladas).

## 2026-12-02 — Separação desativada no app (Operational 09, revisão 2)
**Módulos afetados:** inventory (rotas), operational
### Removido
- As rotas da separação deixam de ser registradas no app (decisão 101 da contagem): `GET /inventory/separations`, `.../summary`, `POST /inventory/separations`, `.../returns` e `.../expired-losses` respondem `404`. Nada foi apagado: router, serviços, schemas, testes e tabelas ficam até a Stock-Count 22, e os testes montam o router só durante a execução (`separation_routes`).

## 2026-12-02 — Inventory 33 Leituras do cozinheiro sem quantidade e movimentações dos cozinheiros (backend)
### Adicionado
- `GET /inventory/my-movements`: o que a pessoa fez nos últimos 7 dias (leituras, devoluções, sobras, produções, descartes e perdas declaradas), com a quantidade da própria ação; `list_kitchen_movements` para o aparelho.
### Alterado
- Cozinheiro (e aparelho): insumos e lotes sem estoque, saldo nem R$; lotes com "7 de 10 porções de 0,5 kg" e lote inteiro sem quantidade. Resumo, histórico do insumo e histórico do lote passam a `403` para ele; o aparelho perde o histórico do lote.

## 2026-12-01 — Inventory 29 Data do recebimento, Movimentações restritas e perda declarada (backend)
### Adicionado
- `received_at` na Entrada, gravado como data do fato, e `effective_at` em `MovementOut`.
- Perda declarada do bruto (`/inventory/declared-losses`): todos declaram; corrige e cancela quem declarou até a contagem seguinte do insumo, depois só o admin; lista para admin (com valor) e estoquista. Só explica: não baixa. Migração `d1f90a52c6b8`.
### Removido
- Saída, Perda e Ajuste manuais (`MANUAL_MOVEMENT_NOT_ALLOWED`) e o estorno deles. O estorno manual é só da Entrada. **O frontend atual ainda mostra essas ações até a Transactions 20.**

## 2026-12-01 — Inventory 31 Contrato da OP: Entrada pelo custo da ficha (backend)
### Adicionado
- `post_production_output`: lote, etiquetas e Entrada pelo último custo médio conhecido da ficha, sem saída e sem saldo exigido; "custo incompleto"; validade herdada das etiquetas ainda lidas na OP; "origem não informada" quando um semi da ficha não teve leitura.
### Alterado
- `GET /inventory/lots/{id}/inputs` mostra cada insumo uma vez, descontadas as devoluções e as sobras.

## 2026-12-01 — Inventory 30 Leitura da etiqueta, devolução e sobra
**Módulos afetados:** inventory
### Adicionado
- `POST /label-uses`, `GET /labels/by-code`, `POST /label-uses/{id}/return`, `POST /label-uses/{id}/leftover` e `GET /lots/{id}/label-uses`, para todos os papéis, sem saldo nem R$ (migração `9b3e6f12c8d4`).
- Contrato para a OP, o aparelho e a Contagem; `label_code` na impressão; `origin_corrected` no lote.
- Em lote porcionado, saldo = soma das etiquetas em estoque, conferido na leitura, na devolução, na sobra e na contagem.
### Decisões
- Código digitável `lote-número`; a etiqueta que gerou sobra fica `replaced`.

## 2026-12-01 — Inventory 28 Livro-razão da contagem
**Módulos afetados:** inventory, transactions (código em `inventory`), production (data das linhas da OP)
### Adicionado
- **Data do fato** (`effective_at`) em toda linha do livro, com índice por empresa; linhas antigas recebem o `created_at` e o estorno, a data da linha estornada (migração `7d20b5c9e6f1`).
- Tipos `count_consumption`, `count_surplus`, `label_use` e `label_return`; origem `stock_count`; `portion_id` na alocação; `last_counted_at` no insumo (lista e detalhe).
- Contrato `post_stock_count`, `reverse_stock_count`, `lock_stock_items` e `get_lines_since`, para o `stock_count`.
### Alterado
- `POST /movements/{id}/reversal` recusa linha de contagem; o card "Saídas" inclui contagem e etiquetas, líquidas.
### Decisões
- Uma linha por parte (insumo, pote ou etiqueta). No estorno com saldo refeito zero, o último custo médio conhecido fica (o fato F27 do acordo não valia nesse caso).

## 2026-12-01 — Sales 20 Sai o contrato de vendas
**Módulos afetados:** inventory, sales
### Removido
- `services/sales_ledger.py` e os dez nomes de vendas do `public.py`: as vendas não baixam mais o estoque. `sale_consumption` e a origem `sales` ficam no livro para o histórico.
### Adicionado
- `round_to_base` no `public.py`.

## 2026-11-25 — Inventory 27 Leituras para contagens
**Módulos afetados:** inventory (backend), stock-count
### Adicionado
- `public.py`: `get_stock_markers` (marcador do livro-razão, `entry_number` da última linha, com o saldo e o custo médio da mesma linha, numa consulta; `(0, 0, None)` sem lançamentos; inativos incluídos), `get_item_packages` (embalagens ativas e inativas por nome) e `list_active_item_ids` (ativos, por categoria e nome, com `limit` e filtro de categorias), com os DTOs `StockMarker` e `ItemPackageInfo`. Só leitura, sem trava e sem `commit`. Implementação em `services/count_reads.py`.
### Alterado
- `StockItemInfo` ganha `sku` (no fim do dataclass).

## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** inventory (frontend), components
### Alterado
- Insumos e Categorias: a barra usa o `BaseFilterBar` (busca na largura total quando os filtros não cabem) e o contador saiu dela; o rodapé da tabela mostra "Exibindo 1 a 10 de 124 insumos" (`BaseTableFooter`).

## 2026-11-20 — Ajuda do "Item de revenda" lida com a caixa
**Módulos afetados:** inventory (frontend), components
### Corrigido
- A ajuda do "Item de revenda" passou para a prop `hint` do `BaseCheckbox` e é lida pelos leitores de tela junto com a caixa.

## 2026-11-20 — Inventory 26 Aviso de saldo desatualizado
**Módulos afetados:** inventory (frontend), série do `sales`
### Adicionado
- Visão Geral: relógio ao lado de "Saldo" com o tooltip "Vendas lançadas até 09/11 · há 9 dias" (admin e estoquista) e, só para o admin, o lembrete "Última venda lançada há N dias" com "Lançar vendas".
- Detalhe do insumo: a legenda sob "Saldo atual" (admin e estoquista).
- `inventoryService.getSalesStatus` com schema próprio e a chave `['sales', 'status']`: o cozinheiro e o aparelho não chamam; qualquer falha some em silêncio.
### Alterado
- A grade dos cartões do detalhe alinha pelo topo (a legenda não empurra os outros cartões).

