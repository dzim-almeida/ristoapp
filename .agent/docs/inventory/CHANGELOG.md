# Inventory — Histórico de alterações

> Entradas anteriores a 2026-11-05: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-13 — Custo inicial opcional na importação de insumos

- Saldo inicial positivo pode ser importado com custo total zero ou em branco. O movimento inicial registra custo zero nesses casos.
## 2026-12-11 — Confirmação de nova categoria na importação de insumos

- A prévia exibe os nomes de categorias com inicial maiúscula e reconhece grafias equivalentes em qualquer caixa.
- A ação Criar categoria abre uma confirmação com o nome formatado e atualiza a prévia após o cadastro.

## 2026-12-10 — Conferência antes de confirmar a importação

- A confirmação pede uma nova prévia se o cadastro de categorias mudar o vínculo de um insumo depois da conferência.

## 2026-12-11 — Fator de Correção na importação de insumos

- O modelo, a associação de colunas e a prévia incluem o Fator de Correção. Quando ausente, o cadastro usa 1,00.

## 2026-12-10 — Precisão numérica na importação Excel

- Remove resíduos de ponto flutuante das células numéricas, mantendo a validação de casas decimais e o texto informado na planilha.

## 2026-12-09 — Categorias na importação de insumos

- A prévia reconhece categorias ativas com grafia equivalente, sugere criar ou reativar as demais e pode ser atualizada após o ajuste.
- A prévia mostra o campo e o motivo da validação em português, incluindo nome longo e limites de estoque inválidos.
- Insumos em unidades (un) exigem números inteiros no mínimo, máximo e saldo inicial da planilha.

## 2026-12-03 — Conferência de importação de insumos

- Removido o passo a passo. A prévia usa o rodapé padrão e exibe 20 linhas por página.
- A seleção em lote prioriza insumos com limites pendentes. O cadastro confirmado volta automaticamente para a Visão Geral do Estoque.

## 2026-12-02 — Limites de estoque pendentes na importação
**Módulos afetados:** inventory, sales e recipes
### Alterado
- Mínimo e máximo ausentes deixam de bloquear a importação. A prévia mostra as pendências e o Estoque oferece um aviso com acesso à lista filtrada.
- A lista, os indicadores, Vendas e Fichas Técnicas passam a reconhecer o estado de limites pendentes.

## 2026-12-02 — Padronização da importação de insumos
**Módulo afetado:** inventory (frontend)
### Alterado
- Envio de CSV e Excel por seletor ou arraste, com leitura automática, cartão do arquivo e opção de troca no padrão de Vendas.
- Seletores do sistema para associar colunas e prévia paginada com situação por linha, valores de estoque e contador da seleção.

## 2026-12-01 — Importação de insumos CSV e Excel
**Módulos afetados:** inventory, core (leitor tabular), sales (adaptador do leitor)
### Adicionado
- Modelo CSV e rotas de prévia e confirmação para Admin e Estoquista; associação manual de colunas, indicação de linhas inválidas/repetidas e seleção das válidas.
- Confirmação relê e valida arquivo e colunas e grava os insumos selecionados em uma transação; cadastro existente gera auditoria e saldo inicial com custo.
- Nova página em Estoque e instruções em `frontend/src/features/inventory/IMPORTACAO.md`.
### Alterado
- Leitura de CSV/XLSX extraída de vendas para `core/tabular.py`, mantendo o adaptador do módulo de vendas.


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

## 2026-11-19 — Inventory 25 Item de revenda no cadastro, no detalhe e na lista
**Módulos afetados:** inventory (frontend), série do `sales`
### Adicionado
- Caixa "Item de revenda" com a ajuda, no cadastro e no detalhe do insumo bruto (oculta para semi-preparado; desabilitada para o cozinheiro); `RESALE_NOT_ALLOWED` aparece embaixo dela.
- Selo "Revenda" (tom `info`) na lista e no título do detalhe.
- Filtro "Revenda e demais / Só revenda / Sem revenda" na Visão Geral, guardado em `?revenda=sim|nao` e enviado como `is_resale`; some e é limpo na visão "Insumo semi-preparado".
- Histórico: "Item de revenda: Não → Sim" e "Sim → Não".
### Alterado
- `is_resale` obrigatório em `itemSchema` e `itemListSchema`; `isResale` nos valores do formulário, enviado no cadastro e, no `PATCH`, só quando muda.
- A faixa de filtros da Visão Geral quebra linha no `xl` com o quinto controle (como Movimentações).
### Decisões
- D4: implementado sem frame novo; o usuário aprova pelas capturas no fim da série (decisão de 2026-11-19). Ver [Inventory 25](../../specs/inventory/completed/SPEC-25-FRONT-ITEM-RESALE-INVENTORY.md), revisão 1.

## 2026-11-19 — Inventory 24 revisão 5: categoria no `StockItemInfo`
**Módulos afetados:** inventory (contrato), sales (consumidor)
### Adicionado
- `StockItemInfo.category` (nome da categoria), carregado por `get_stock_items` numa consulta a mais por chamada (`get_items_by_ids(with_category=True)`). Pedido pela conferência das vendas (Sales 05); decisão do usuário.

## 2026-11-19 — Inventory 24 Insumo de revenda (`is_resale`)
**Módulos afetados:** inventory (backend), operational (leitura), série do `sales`
### Adicionado
- Coluna `inventory_items.is_resale` (padrão `false`) com o `CHECK resale_only_raw`; migração `2189bbaa3a5c` (validada com `upgrade`, `downgrade -1`, `upgrade` e `alembic check` no banco local).
- `POST /items` e `PATCH /items/{id}` aceitam `is_resale` (auditado; `null` recusado; semi-preparado marcado → `422 RESALE_NOT_ALLOWED`); `ItemOut` e `ItemListOut` trazem o campo; `GET /items` filtra por `is_resale` e por `base_unit`.
- `services/resale.py`: `mark_resale` (bruto ativo, idempotente, auditado, sem `commit`) e `ResaleMark`, exportados no `public.py`. `StockItemInfo` ganha `is_resale` e `min_stock`.
- Testes: `test_item_resale_api.py` (casos 01 a 13 e 20), `test_item_resale_public.py` (15 a 17 e 19), caso 14 em `test_item_models.py`.
### Alterado
- O histórico de criação e de exclusão do insumo guarda `is_resale` (o texto do campo no histórico vem na Inventory 25).

## 2026-11-19 — Inventory 23 Contrato de consumo por venda: prévia e baixa parcial
**Módulos afetados:** inventory (backend), série do `sales`
### Adicionado
- `services/sales_ledger.py`: `preview_sale_consumption` (sem gravar e sem trava) e `post_sale_consumption` (insumos travados um por vez em ordem de id; uma linha `sale_consumption` por insumo com cobertura, origem `sales` e a referência do lançamento). Uma só conta para as duas (`_plan`): cobertura da Saída manual sem reservas (separado e lote vencido intocados), arredondamento único half up, falta com motivo `NO_STOCK` ou `ONLY_EXPIRED`, custo médio do momento, nível depois da baixa. Nunca recusa por falta de saldo; insumo sem cobertura não gera linha.
- `units.round_to_base`; `lots.plan_outgoing_parts` (alocação PVPS sem gravar); `_outgoing_parts` com `lock`.
- `public.py` e `test_architecture`: `SaleShortfallReason`, `SaleConsumptionRequest`, `SaleConsumptionLine`, `SaleConsumption`, `preview_sale_consumption`, `post_sale_consumption`.
- Testes: `test_sale_ledger_public.py` (casos 01 a 16, com a paridade com a Saída manual) e `test_sale_ledger_concurrency.py` (casos 17 a 20, provados falhando sem a trava do insumo).
### Decisões
- A cobertura é arredondada **para baixo** à precisão da base (g e ml inteiros, `un` com 3 casas) antes de comparar com o pedido: um saldo legado fracionário nunca gera uma linha inexata. Sem efeito nos saldos exatos (revisão 1 da spec).

## 2026-11-13 — Inventory 22 Contrato do estoque para o Modo Operacional
**Módulos afetados:** inventory, operational (consumidor), production (lançamentos)
### Adicionado
- `public.py` exporta as leituras do aparelho (lotes, etiquetas, histórico e insumos do lote, separação, insumos e opções de categoria), as gravações (`separate`, `return_separated`, `register_label_prints`, `discard_lot`, `register_expired_loss`) e os schemas que elas usam.
- `device_id` opcional em `discard_lot`, `register_expired_loss`, `post_production_completion` e `post_production_loss`, gravado nas linhas do livro-razão.
- `tests/modules/inventory/test_inventory_device_contract.py`.
### Alterado
- Leituras de lotes, separação, insumos, categorias, reservas e da produção tipam `TenantContext` (CORE-02). Nenhuma regra mudou.
### Decisões
- Separação, devolução e reimpressão não ganham `device_id` (não gravam livro-razão nem auditoria); o rastro do aparelho fica no evento `declared_action` do `operational` (decisão do usuário, 2026-11-13).

## 2026-11-11 — Auditoria de responsividade: forma do custo inicial sem corte
**Módulos afetados:** inventory (frontend)
### Alterado
- Forma do custo inicial do insumo usa `wrap`, então "Preço por ..." e "Valor total" aparecem inteiros no celular. O filtro de tipo passa a usar `wrap` (ISSUE-002), sem o ajuste local de antes.

## 2026-11-11 — Auditoria de responsividade: enhancements de insumos e categorias
**Módulos afetados:** inventory (frontend)
### Alterado
- Tabela de insumos: no celular saem as colunas Código e Categoria; o nome do insumo fica visível ao rolar (ENH-001).
- Tabela de categorias: a coluna "Criada em" some no celular (até 768 px), para as ações ficarem ao alcance (ENH-002).
- Mensagens de sucesso de categorias: passam a flutuar na parte de baixo da tela e não empurram filtros e tabela (ENH-003).
- Aviso de nome semelhante no cadastro de insumo: flutua sobre os campos abaixo, sem deslocá-los (ENH-004). Mensagem de nome idêntico continua embaixo do campo.

## 2026-11-11 — Auditoria de responsividade: filtro de tipo de insumo no celular
**Módulos afetados:** inventory (frontend)
### Alterado
- Filtro "Todos / Insumo bruto / Insumo semi-preparado" (`InventoryKindSelector`): no celular os rótulos quebram em duas linhas em vez de terminar em "To..." ou "Insumo ...". O ajuste fica no componente da feature, sem mudar `BaseSegmentedControl`.

## 2026-11-10 — Inventory 21 Semi-preparados: filtros, custo e detalhe (telas)
**Módulos afetados:** inventory (frontend), série da revisão de estoque, fichas e produções
### Alterado
- Custo unitário com 2 casas na lista e no detalhe; insumo em g ou ml mostra o custo por kg ou L (`displayUnitCost`). O valor guardado e as contas não mudam.
- Filtro de nível antes do de status. Na visão de semi-preparados, a categoria oferece só "Semi-preparados"; trocar o tipo limpa a categoria escolhida.
- Detalhe do semi-preparado sem "Última compra" (fica o custo teórico da ficha).
### Decisões
- As movimentações continuam com o custo por unidade digitada em até 4 casas (fora do pedido da revisão).

## 2026-11-06 — Inventory 20 Lotes no detalhe do insumo e "Ver lotes" (telas)
**Módulos afetados:** inventory (frontend), série da parte 3 do `production`
### Adicionado
- Bloco "Lotes" no detalhe do insumo semi-preparado: "Sem lote" primeiro com "Regularizar", lotes por validade com guardado, separado e situação, "Imprimir" (leva ao lote com `?imprimir=todas`), "Descartar lote" no vencido, "Mostrar esgotados", rodapé com a conta do saldo e "Ver em Lotes e Validade".
- Botão "Ver lotes" e a nota na Visão Geral do Estoque com o seletor em "Semi-preparado"; a lista não muda (V7).
- `item.schema.ts`: `unlotted_quantity`, `expired_quantity`, `separated_quantity`.
### Verificado
- 12 testes novos; suíte do `inventory` com 247 testes verdes; `vue-tsc` e lint limpos; axe sem violações na story "com lotes"; bloco conferido contra o preview.

## 2026-11-05 — Concorrência dos lotes provada e corrigida
**Módulos afetados:** inventory (backend), production (testes)
### Corrigido
- Leituras com trava (`get_lot`, `lots_with_balance`, `active_separations`, `portions_for_update`, `get_conservation_mode`) relêem a linha (`populate_existing`): antes, um lote lido antes da trava voltava com o saldo antigo, e dois "Descartar lote" simultâneos gravavam a segunda Perda (recusada pelo banco com erro 500).
### Adicionado
- `test_lots_races.py`: dois descartes, separação × Saída com lote, duas devoluções e duas perdas por validade do mesmo lote; e conclusão × devolução do mesmo separado na produção. Todos os testes de concorrência da série foram provados falhando com as travas desligadas.

## 2026-11-05 — Inventory 19 Etiquetas, impressões e histórico do lote
**Módulos afetados:** inventory (backend), série da produção parte 3
### Adicionado
- Tabela `stock_lot_label_prints` (migração `f0803b682216`): uma linha por etiqueta pedida, com quem e quando.
- `GET /lots/{id}/labels`: dados de cada etiqueta (rótulo, quantidade, situação da porção, datas do lote, modo e faixa, responsável, quantidade do lote), `printable` com o motivo e o resumo de impressões (`print_count`, última e quem); substituídas por último. Sem o nome da empresa (vem da sessão, decisão 91).
- `POST /lots/{id}/label-prints`: registra a impressão das etiquetas pedidas (todos os papéis) e devolve só elas; lote vencido (`LOT_EXPIRED`), esgotado (`LOT_DEPLETED`) e porção Usada ou Substituída (`PORTION_NOT_PRINTABLE`) não imprimem; a sobra em "Etiqueta pendente" vira Guardada.
- `GET /lots/{id}/movements`: histórico do lote, mais recente primeiro, com o rótulo ("Entrada de produção", "Consumo em OP", "Saída", "Perda", "Ajuste", "Estorno"), a OP de referência e o saldo corrido do lote.
- `GET /lots/{id}/inputs`: origem do lote — insumos consumidos pela OP e, no semi-preparado, de quais lotes (ou "Sem lote") vieram.

## 2026-11-05 — Inventory 18 Separação e devolução
**Módulos afetados:** inventory (backend), transactions (motor), série da produção parte 3
### Adicionado
- Tabela `stock_separations` (migração `67bb664ff881`): quantidade separada e o que resta dela, por lote e porção ou do "Sem lote", com autor; sem lançamento no livro-razão.
- Rotas (todos os papéis): `POST /separations` (porções lidas pelo QR ou escolhidas, quantidade de lote inteiro, quantidade do "Sem lote"), `POST /separations/returns` (intacta → Guardada; em parte → porção Substituída e sobra nova em "Etiqueta pendente", com as datas do lote; usada → Usada; "Sem lote" por quantidade), `POST /separations/expired-losses` (Perda "Validade vencida" do separado vencido), `GET /separations` (um grupo por insumo com a cobertura das reservas, entradas pelo PVPS, "Use primeiro") e `GET /separations/summary`.
- Recusas: `PORTION_NOT_FOUND`, `PORTION_ALREADY_SEPARATED` (com quem e quando em `details`), `PORTION_USED`, `PORTION_REPLACED`, `PORTION_LABEL_PENDING`, `INSUFFICIENT_STORED_STOCK`, `ITEM_NOT_SEMI_PREPARED`, `RETURN_TOTAL_MISMATCH`, `SEPARATED_EXPIRED_NOT_RETURNABLE`, `SEPARATED_NOT_EXPIRED`, `LOT_EXPIRED`, e os novos `PORTIONS_REQUIRED` e `NOTHING_SEPARATED`.
- Contrato: `get_separation_coverage`, `suggest_lots_to_separate`, `SeparationCoverage`, `SeparationSuggestion`, `SeparatedStockInsufficientError`; `use_separated` em `post_production_completion` (consome o separado pelo PVPS; porções Usadas quando o separado do lote zera) e em `post_production_loss` (separado primeiro).
### Alterado
- Saída, Perda e Ajuste negativo manuais só sobre o guardado (`409 SEPARATED_STOCK_LOCKED`); livre da Saída = guardado válido − max(reservas − separado válido, 0); a alocação manual tira só do guardado.
- "Descartar lote" lança guardado e separado juntos e fecha as separações.
- `ItemOut.separated_quantity`, `LotListOut.separated_quantity`, `LotOut.stored_quantity`.

## 2026-11-05 — Inventory 17 Lotes, porções e alocações
**Módulos afetados:** inventory (backend), transactions (motor), série da produção parte 3
### Adicionado
- Tabelas `stock_lots` (saldo gravado, validade, cópia do modo, porcionamento, "Origem sem lote", lote que limitou a validade), `stock_lot_portions` (etiquetas, sem saldo) e `stock_lot_allocations` (somente-inserção por gatilho; `lot_id` nulo = "Sem lote") e a FK de `stock_movements.lot_id` (migração `3ce6e0259042`). Índices da decisão 50; o `downgrade` recusa se houver lote.
- Toda linha de insumo semi-preparado aloca nos lotes logo depois do `ledger.append`, com o insumo travado: Saída tira do "Sem lote" e dos lotes válidos pela validade (empate: produzido antes), nunca do vencido; Perda e Ajuste negativo tiram dos vencidos primeiro; Ajuste positivo e saldo inicial entram no "Sem lote"; estorno devolve aos mesmos lotes (lote esgotado volta a ter saldo; vencido continua vencido).
- `409 EXPIRED_STOCK_ONLY` na Saída quando o vencido está no caminho; saldo livre sem o vencido no `ItemOut`, na Saída e na reserva; `ItemOut.unlotted_quantity` e `expired_quantity` (semi-preparado).
- Rotas `GET /lots` (busca por insumo ou código, situação, categoria, insumo; ordem PVPS), `GET /lots/summary`, `GET /lots/by-code`, `GET /lots/{id}` (porções e rótulos) e `POST /lots/{id}/discard` (Perda "Validade vencida" do saldo do lote vencido, todos os papéis).
- Contrato: `post_production_completion(..., lot=LotRequest)` cria o lote com o código da OP, porções e restante, validade pelo menor prazo e "Origem sem lote"; `PostedLine.allocations`, `ProductionPosting.lot`; leituras `get_lots` e `get_reference_allocations` para a produção.
### Alterado
- Excluir modo de conservação usado por lote → `409 CONSERVATION_MODE_IN_USE`.
- `InventoryContractError` mora em `services/contract.py` (mesmo nome no `public.py`).
