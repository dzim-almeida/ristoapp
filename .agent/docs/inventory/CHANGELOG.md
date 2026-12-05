# Inventory — Histórico de alterações

> Entradas anteriores a 2026-11-20: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-05 — Inventory 41 Filtros do Painel no Estoque
**Módulos afetados:** inventory (frontend), dashboard (próximo consumidor: Dashboard 09 e 12)
### Adicionado
- Nível na URL e na lista: `?nivel=below_minimum_out_of_stock` ("Zerados, abaixo do mínimo") e `?nivel=below_minimum_with_balance` ("Com saldo, abaixo do mínimo"), as duas partes de "Abaixo do mínimo".
- Filtro "Saldo sem custo" (`?custo=sem`, `without_cost=true` na API): uma caixa na barra de filtros, que conta em "Limpar filtros" e volta para a página 1. A lista vazia diz "Nenhum insumo com saldo sem custo".

## 2026-12-05 — Inventory 40 Movimentações pela data do fato e estornos no filtro por tipo
**Módulos afetados:** inventory (backend), transactions (contrato de Movimentações; frontend na Transactions 21), dashboard (atalho de "Compras recebidas")
### Alterado
- `GET /inventory/movements` e `GET /inventory/movements/summary`: o período `[created_from, created_to)` filtra pela data do fato (`effective_at`), não pelo lançamento; os nomes dos parâmetros ficam. O estorno cai no período da original, e os cards se anulam nele.
### Adicionado
- `include_reversals` em `GET /inventory/movements`: com `movement_type`, traz também os estornos de linhas daquele tipo, para a lista bater com o card (decisão 58).

## 2026-12-05 — Inventory 39 Custo gravado na perda declarada e total por causa
**Módulos afetados:** inventory (backend, migração `7ae5f156f43e`, contrato), stock-count (aba de perdas herda o valor), dashboard (próximo consumidor: Dashboard 02)
### Adicionado
- `stock_declared_losses.unit_cost` (custo médio por unidade base no momento da declaração), gravado por `register_declared_loss` e `declare_losses` (uma leitura para todas as linhas); as perdas existentes recebem o custo do momento em que foram gravadas, tirado do livro.
- `get_declared_loss_totals`, `DeclaredLossTotals` e `CauseTotal` no `public.py`: total, divisão por causa e perdas sem valor no período `[start, end)` pela data do fato.
### Alterado
- `estimated_value` (rota do admin e linhas da aba) lê o custo gravado no lugar do custo médio de agora; corrigir a perda mantém o custo. Uma consulta a menos por página.

## 2026-12-05 — Inventory 38 Posição valorizada do estoque numa data
**Módulos afetados:** inventory (backend, contrato), dashboard (próximo consumidor: Dashboard 02)
### Adicionado
- `get_stock_position_at` e `PositionAt` no `public.py`: o valor do estoque num instante, pela data do fato (soma das quantidades até o instante e o custo médio da última linha por `effective_at`), com a cobertura de custo; uma consulta (`repository.position_at_rows`).

## 2026-12-05 — Inventory 37 Leituras de hoje para o painel e filtros novos
**Módulos afetados:** inventory (backend, contrato), dashboard (próximo consumidor: Dashboard 03 e 06)
### Adicionado
- `get_stock_position`, `get_level_counts` e `get_expiry_risks` no `public.py` (`services/position_reads.py`): valor do estoque por categoria com a cobertura de custo, abaixo do mínimo dividido em zerados (com mínimo, decisão 77) e com saldo, e lotes Vencidos, Em 24 horas e 2 a 3 dias pelo dia local, com os semi-preparados sem lote.
- `GET /inventory/items`: `stock_level=below_minimum_out_of_stock` e `below_minimum_with_balance` (somam o `below_minimum`) e `without_cost=true` (saldo sem custo; cozinheiro recebe `403 COST_FILTER_NOT_ALLOWED`).
- `GET /inventory/lots`: `status=in_2_to_3_days` (só filtro; a saída continua `valid`). `LOCAL_TIMEZONE` e `EXPIRY_BAND_LAST_DAY_OFFSET` nas constantes.
### Alterado
- O nível em SQL sai de `list_items` para `_severity_case`, usado também pelos contadores do painel.

## 2026-12-04 — Ajustes das perguntas do `shared`
**Módulos afetados:** inventory (frontend), movements (frontend)
### Alterado
- Leitura da etiqueta: "Ler QR Code"/"Digitar código" e "Tirar"/"Devolver" com os ícones dentro do controle (A04), também no aparelho.
- Detalhe do insumo: "contado há…" dentro do cartão "Saldo atual" (I02).
- Menu do cozinheiro: "Movimentações" no lugar de "Minhas movimentações", que saía cortado; o título da página não muda.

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

