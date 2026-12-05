# Stock-Count — Histórico de alterações

## 2026-12-04 — Ajustes das perguntas do `shared` e `downgrade` da Stock-Count 22
**Módulos afetados:** stock-count (frontend; migração verificada)
### Alterado
- Avisos informativos em azul (`BaseAlert` tom `info`): "Rateado" no CMV por período, o total de "Todos os insumos" e "Rotina salva…".
- "Todos os insumos" e "Grupos" com os ícones do L01; a leitura de etiqueta da contagem com os ícones do controle.
- Stock-Count 24: o §9.5 descreve os selos do "Dia a dia" como no G03 (escolha da Revisão 3; o código não mudou).
### Verificado
- `downgrade -1` da migração `76c98ea50f7d` (Stock-Count 22): schema igual ao da revisão anterior e conversão de `separated` para `stored` com dados.

## 2026-12-04 — Stock-Count 22 Fim da reserva e da separação
**Módulos afetados:** inventory (backend, migração e frontend), movements (frontend), production, operational e sales (testes), stock-count (fecha a série)
### Removido
- Reserva de estoque da OP e separação: código, rotas `/inventory/separations`, o contrato antigo da OP (`post_production_completion`, `post_production_loss`) e as tabelas `stock_reservations` e `stock_separations` (migração `76c98ea50f7d`).
- O estado `separated` das etiquetas: as antigas voltam para `stored` (a separação nunca mexeu no livro-razão).
- Os campos `reserved_quantity`, `free_quantity`, `reservations`, `separated_quantity` e `unlotted_stored_quantity` do insumo, e `separated_quantity` e `stored_quantity` do lote.
- No diálogo de movimentação: a linha "Reservado para produção" e o aviso de saldo abaixo do reservado; "Tudo" leva o saldo inteiro em todos os tipos.
### Alterado
- `StockReference` e `StockShortage` passam para `services/contract.py`, sem mudar o `public.py`.

## 2026-12-04 — Stock-Count 24 CMV por período (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Tela "CMV por período" (`/contagem/cmv`, só admin): Dia, Semana, Quinzena, Mês e Datas livres no dia operacional (virada às 4 h), com "‹ ›" até hoje e o período na URL (`?modo=&de=&ate=`); abre na semana atual.
- Cartões CMV DO PERÍODO (selo Exato, Rateado ou Estimado e a legenda), DO FATURAMENTO (percentual e faturamento, ou "sem faturamento para comparar" com "Lançar vendas") e DIAS NÃO EXATOS; avisos de dias rateados e estimados e de "O CMV começa em {data}".
- "CMV por dia" com a parte conhecida sob o resto, barras estimadas tracejadas e a dica de cada dia; "Dia a dia" com o selo de cada dia.
- Estados: "Ainda não há CMV" com "Ver contagens", período inválido e erro com "Tentar novamente".
- Entradas: "CMV por período" no cabeçalho da Visão Geral (admin) e "Ver CMV por período" no relatório, na semana dele.

## 2026-12-04 — Stock-Count 21 Relatório da contagem e CMV da semana (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Tela "Relatório da contagem" (`/contagem/execucoes/:id/relatorio`, só admin): o CMV da semana em cascata (Bruto contado, Semi produzido, Semi que saiu, Descartes, Sobras, "Outros" quando houver), com o selo "Exato", o percentual do faturamento e a conferência; "Não fecha" e o aviso na contagem parcial; "Ainda não há CMV" sem contagem anterior.
- Cartões NÃO EXPLICADO, PERDA DECLARADA, SEM LEITURA e SEM COMPARAÇÃO; "Bruto e revenda" com busca, classe, faixa e ordem, a faixa do não explicado e os avisos da linha; "Semi-preparado"; "Devoluções não encontradas".
- Estados: contagem estornada (texto da API), contagem não validada, não encontrada, erro com "Tentar novamente", sem vendas para comparar e insumo sem custo.
### Alterado
- "Ver relatório" no resultado e no menu da lista leva à tela nova; no resultado, só o admin vê o botão.

## 2026-12-04 — Stock-Count 20 Resultado depois da baixa e estorno da contagem (frontend)
**Módulos afetados:** stock-count (frontend), transactions (frontend: `StockAdjustmentHost` removido)
### Adicionado
- "Estornar contagem" (admin, contagem validada) no menu do cabeçalho do resultado e no menu da linha da lista: justificativa e senha (F08), as recusas com a lista e os links "Ver {código}" e "Ver lote" (F09), e o aviso "Contagem estornada. {n} linhas desfeitas.".
- Contagem estornada: selo "Estornada" na lista e no resultado, a faixa com a justificativa, "Estornada por X em …" no cabeçalho e "Contagem corretiva" como botão; não oferece estornar de novo.
- Menu do insumo no resultado (admin): "Ver rodadas", "Ver movimentações" e "Ver etiquetas" (semi-preparado, gaveta em leitura).
- Trilha com "Contagem estornada", "Sobra aceita sem explicação", "Etiqueta devolvida pela contagem", as linhas gravadas na validação e o primeiro envio marcado como "(corte)".
### Alterado
- O resultado validado diz "O estoque foi baixado." e usa os cartões e o rodapé da conferência; "Ver relatório" quando a rota existe e a contagem não foi estornada.
- O aviso depois de "Validar e baixar" virou "Contagem validada. O estoque foi baixado.".
### Removido
- "Ajustar estoque" do resultado (`AdjustStockButton`, `useAdjustStock`, `adjustmentRequest`), a ponte `shared/composables/useStockAdjustment.ts` e o `StockAdjustmentHost` do `App.vue`.

## 2026-12-04 — Stock-Count 19 Medição com etiquetas e conferência com pendências (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- "Ler etiquetas" no progresso (responsável, contagem em andamento com semi-preparado): leitura pelo QR ou pelo código, lista da sessão com lidas, já usadas e recusadas, e o painel do pote que pede o peso (`LABEL_WEIGHT_REQUIRED`).
- Progresso com "Etiquetas lidas" e "Potes pesados" e as etiquetas de cada grupo; o envio mostra o corte (`SubmitDialog`).
- Medição do semi-preparado: etiquetas lidas (chips com "×", a já usada em âmbar), pote com peso editável (relê a etiqueta), "Sem lote (só se houver)" e "Não há etiquetas"; "Medir de novo" quando o insumo mudou durante a medição.
- Conferência no F01b: cartões RESPONSÁVEL, CORTE, COMPOSIÇÃO e ORIGEM; faixas de pendências e avisos com as gavetas (`PendingsDrawer`, `WarningsDrawer`); "Resolver sobra", etiqueta usada achada (devolver ou justificar) e "Desfazer"; rodapé com etiquetas sem leitura e insumos sem diferença; ESPERADO com "+ entrada" quando a compra entrou antes do corte.
- "Validar e baixar" com SAI, SOBRAS, INSUMOS, CORTE e a caixa das compras; `VALIDATION_PENDINGS` vira "Apareceu uma pendência" com "Ver pendências"; os nomes de `SURPLUS_WITHOUT_COST` e `COUNT_BALANCE_NEGATIVE`.
### Alterado
- Causa da divergência com quatro opções; a coluna "Alertas" mostra os selos das pendências e do `surplus_status`.
### Removido
- Aceite dos itens movimentados (`MovedItemsNotice`, `MovedItemsDrawer`) e o envio de `accepted_moved_item_ids`.

## 2026-12-04 — Ajustes da verificação no navegador e no Figma (Stock-Count 26, Revisão 3)
**Módulos afetados:** stock-count (frontend)
### Alterado
- "O que contar": o total de hoje e o aviso "Rotina salva…" na caixa azul de informação; acima de 1.000 insumos, aviso neutro; o controle no tom da marca e na largura do conteúdo.
- Com a frequência incompleta, o total diz "Preencha a frequência para ver quantos insumos entram hoje." em vez de "Calculando…".

## 2026-12-04 — Stock-Count 26 Rotina com "Todos os insumos" (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Seção "O que contar" no formulário da rotina: "Todos os insumos" (padrão da rotina nova) ou "Grupos". Com todos, o total de hoje pela prévia (`all_items`), o aviso acima de 1.000 (salva mesmo assim) e, ao editar uma rotina de grupos, "Os {g} grupos saem desta rotina".
- Textos de `COUNT_TOO_MANY_ITEMS` e de `SELECTION_EMPTY` (iniciar a ocorrência e a avulsa "todos").
### Alterado
- Visão Geral: a coluna "Grupos" virou "O que conta", com selo. Detalhe: o cartão O QUE CONTA mostra "Todos os insumos · {n} hoje".
- O corpo da rotina manda `all_items` e só manda `group_ids` na rotina de grupos; o aviso do salvar leva o tom (`{ text, tone }`).

## 2026-12-03 — Stock-Count 28 Potes pesados, faturamento da semana e decisões da validação na trilha (backend)
**Módulos afetados:** stock-count, sales (leitura `get_sales_period`)
### Adicionado
- `pots_weighed` no item da contagem: potes de lote inteiro lidos e pesados na rodada; desfazer a leitura tira o pote da conta.
- `week.revenue` e `week.cmv_percent` no relatório: o faturamento da mesma janela de vendas dos itens (do dia seguinte ao corte anterior ao dia do corte), só com lançamentos inteiros cobrindo todos os dias (135); o percentual só na semana fechada e com faturamento acima de zero.
- Eventos `surplus_accepted` (com a justificativa, a diferença e a tolerância) e `label_returned` (com o lote, a porção e a quantidade), gravados pela validação logo antes do `validated`. Migração `b3d81f0c6a27` (só o `CHECK` de `event_type`).

## 2026-12-03 — Stock-Count 27 Perdas declaradas vistas pela contagem (backend)
**Módulos afetados:** stock-count, inventory (leituras `list_declared_loss_rows` e `list_declared_loss_actors`, da Inventory 35)
### Adicionado
- `GET /stock-count/declared-losses` (admin e estoquista): as perdas declaradas com as canceladas, filtros (busca, insumo, pessoa, causa e período) e a situação de cada uma: Em aberto, Na contagem (com o código), Maior que a saída (107) ou Cancelada. O valor estimado só para o admin.
- `GET /stock-count/declared-losses/summary`: os cartões da aba (semana aberta desde o corte da última contagem validada, completa ou parcial; valor só para o admin; causa mais comum no mês; insumos com perda maior que a saída na última contagem) e as pessoas do filtro.
### Alterado
- O relatório (Stock-Count 18) passa a ler o consumo real e a perda declarada por `consumption_and_losses`, a mesma regra da aba; a resposta não muda.

## 2026-12-02 — Stock-Count 23 CMV por período (backend)
**Módulos afetados:** stock-count, inventory (leitura `get_daily_ledger_totals`), production (`get_completed_order_costs`) e sales (`get_sales_period`), só leituras
### Adicionado
- `GET /stock-count/cmv?start=&end=` (admin): o CMV de até 366 dias operacionais (das 4 h às 4 h), dia a dia, com selo exato, rateado ou estimado, os dias não exatos e o valor deles, e o % do faturamento quando lançamentos inteiros cobrem todos os dias.
- Entre dois cortes de contagens completas, o que tem dia conhecido fica no dia e o resto da janela é rateado pelo esperado das vendas (todos os dias com lançamento de um dia) ou em partes iguais; o último dia recebe os centavos. Depois do último corte, o dia é estimado pela média do resto da última janela. Contagem estornada junta as janelas vizinhas.

> Entradas anteriores a 2026-11-26: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-02 — Stock-Count 18 Relatório da contagem e CMV da semana (backend)
**Módulos afetados:** stock-count, inventory (leituras `get_item_ledger_totals` e `get_period_ledger_totals`), production, sales e recipes (leituras)
### Adicionado
- `GET .../executions/{id}/report` (admin): por insumo, de marco a marco (pelo lançamento do livro), o consumo real contra o estimado das OPs, o esperado pelas vendas e as perdas declaradas, com o não explicado, o percentual e a faixa (verde até 5%, âmbar até 15%, vermelho acima). Insumo de uso direto sem vendas em todos os dias da janela não é julgado. Semi com a quebra lida, sem leitura, descartada e sobra.
- CMV da semana, de corte a corte, por parte (bruto contado, semi produzido, saída do semi, descartes, sobras e outros), com `closed` quando as duas contagens são completas. As devolvidas e não encontradas, por pessoa e insumo (128).
- Visão Geral com `last_complete_count_at` (R19).
### Alterado
- Contagem estornada não vale como anterior e o relatório dela responde `409 COUNT_REVERSED`.

## 2026-12-02 — Stock-Count 17 Estorno da contagem (backend)
**Módulos afetados:** stock-count, inventory (gravação `reverse_stock_count`)
### Adicionado
- `POST .../executions/{id}/reversal` (admin, senha e motivo): desfaz no livro tudo o que a validação gravou, com a data do corte; etiquetas baixadas voltam a Guardada e as devolvidas a Usada. A contagem fica Concluída, com `reversed_at`, `reversed_by_name`, `reversal_reason` e o evento `reversed`. Migração `37914b890e16`.
- Recusas: `COUNT_ALREADY_REVERSED`, `COUNT_SUPERSEDED` (contagem posterior do insumo, com ou sem diferença), `COUNT_REVERSAL_BALANCE`, `COUNT_REVERSAL_LABELS` e `INVALID_PASSWORD`.
### Alterado
- `last_counted_at` e a janela do aviso de consumo ignoram as contagens estornadas.

## 2026-12-02 — Stock-Count 16 Pendências e "Validar e baixar" (backend)
**Módulos afetados:** stock-count, inventory (gravação `post_stock_count`, leituras de etiquetas e linhas), production (leituras `get_count_orders` e `get_item_estimates`)
### Adicionado
- A validação **grava no livro-razão**, tudo ou nada, a diferença de cada insumo contado: bruto contra o marco mais as compras recebidas antes dele (109); semi pelo "Sem lote", pelos potes (120) e pelas etiquetas que faltaram (111, com "devolvida por" da 128). Data do fato = corte. Migração `a6c2d9e47b15`.
- `GET .../executions/{id}/pendings` (admin): pendências obrigatórias (recontagem, sobra acima da tolerância, etiqueta usada achada) e avisos (OP aberta no corte ou concluída durante a medição, recontagem depois do corte, consumo abaixo de 85% do estimado, compra depois do marco), com "completa" ou "parcial".
- Corte da contagem (`cut_at`) no primeiro envio (119). Tolerância da sobra (1%, piso de 5 g/ml, zero em `un`) e aceite com motivo; atestado de compras obrigatório. A contagem guarda o que gravou (`written_*`, `outcome*` das etiquetas, `completeness`, `missing_items`).
- Resumo com `labels_missing` ("sem leitura") e `items_without_difference`; resultado com `written_quantity`, `written_value` e `surplus_status`.
### Alterado
- Corpo de `POST .../validate`: `purchases_attested`, `causes`, `accepted_surpluses` e `found_labels`. Sai `accepted_moved_item_ids` e o erro `MOVED_ITEMS_NOT_ACKNOWLEDGED`; as causas perdem `unlogged_entry` e `count_error` (decisão 53 da baixa). Erros novos: `PURCHASES_NOT_ATTESTED`, `VALIDATION_PENDINGS`, `SURPLUS_WITHOUT_COST`, `COUNT_BALANCE_NEGATIVE` e `PENDING_ITEM_INVALID`.

## 2026-12-02 — Stock-Count 15, revisão 2: leitura única das etiquetas (backend)
### Alterado
- A etiqueta é lida na contagem inteira (`POST .../executions/{id}/labels`): vai para o insumo dela e o deixa contado. Insumo fora da contagem: `LABEL_ITEM_NOT_IN_COUNT`. Sai a leitura por insumo.

## 2026-12-01 — Stock-Count 25 Rotina com "Todos os insumos" (backend)
**Módulos afetados:** stock-count, inventory (leitura `list_countable_item_ids`)
### Adicionado
- `all_items` na rotina, no lugar dos grupos: composição calculada ao iniciar (ativos, e inativos com saldo), com `COUNT_TOO_MANY_ITEMS` acima de 1.000. Prévia com `too_large`. Migração `c8e4713b5a90`.
### Alterado
- A contagem avulsa "todos" também leva os inativos com saldo: "contagem completa" tem um critério só.

## 2026-12-01 — Stock-Count 15 Marco por insumo, etiquetas e peso do pote (backend)
**Módulos afetados:** stock-count, inventory (leitura `get_unlotted_balances`)
### Adicionado
- Marco por insumo no primeiro salvamento (saldo, custo, marcador, hora e, no semi-preparado, o "Sem lote" e as etiquetas em estoque). Movimento entre dois salvamentos recusa com `ITEM_MOVED_WHILE_MEASURING`; `restart` mede de novo.
- Etiquetas lidas na contagem, por QR ou código, e o peso do pote de lote inteiro: `GET`, `POST` e `DELETE .../items/{item_id}/labels`. Migração `b5d82a6f3e17`.
### Alterado
- Resultado, resumo e acurácia comparam com o marco; o semi-preparado, por etiquetas, potes e sem lote. A contagem ainda não grava no livro (Stock-Count 16).
- O semi-preparado aceita medição sem parcelas ("não há nada sem lote").

## 2026-12-01 — Planejamento da baixa pela contagem e pela etiqueta (só documentos, nada implementado)
**Módulos afetados:** stock-count, inventory, production, sales, operational, tech-spec, transactions (planejamento)
### Adicionado
- [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) (aceita) e [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md) (fechado, decisões 81 a 141, 29 specs propostas, 31 casos simulados).
- [Planejamento](./PLANEJAMENTO-CONTAGEM-E-ETIQUETA.md), [documento explicativo](./COMO-FUNCIONA-PRODUCAO-E-CONTAGEM.md) e [PDF do cliente](./anexos/Como_Funciona_Producao_e_Contagem.pdf). Os dois últimos são anteriores às Revisões 4 e 5 (CMV por período e lacunas das telas).
### Alterado
- ADR-001, acordo da baixa (38 a 80) e planejamento anterior: substituídos, guardados como registro.
- Notas de revisão nos acordos de `production` (dois), `operational`, `sales` e Contagem, na ADR-001 de `sales`, no `AGENT.md`, na regra do backend e nos índices das specs.
### Decisões
- Bruto sai só pela contagem; semi-preparado pela etiqueta; OP registra e estima; CMV por período pela data do fato. Pendentes com o cliente: P17, P23 e P25. A Inventory 28 está suspensa até ser reescrita.

## 2026-11-26 — Stock-Count 14 Correções do usuário (frontend e backend do módulo)
**Módulos afetados:** stock-count (backend e frontend), transactions (feature `movements`: `StockAdjustmentHost`), components (`shared/composables/useStockAdjustment`), composição (`App.vue`)
### Adicionado
- Trilha "Histórico da contagem" também no progresso e na conferência; "Responsável alterado" diz "De X para Y." com a hora e quem trocou, e "Contagem iniciada" diz o responsável inicial (`started` grava `details.responsible`).
- Acuracidade com cor por faixa (≥ 98% verde, ≥ 95% âmbar, ≥ 90% vermelho, abaixo vermelho escuro), com o nome da faixa para leitor de tela: cartões do resultado e da conferência, diálogo "Validar contagem" e histórico da rotina (`AccuracyValue`).
- Modalidade em dois cartões de opção ("Contagem cega", "Contagem aberta"), como o tipo da ficha técnica, na rotina, na avulsa e na corretiva (`ModalityCards`).
### Alterado
- "Ajustar estoque" abre a "Nova Movimentação" **na própria tela do resultado**, preenchida, pela ponte `shared/composables/useStockAdjustment.ts`; ao confirmar, a tela diz "Ajuste de X registrado." e continua no resultado. A gravação é o `POST /inventory/movements` de sempre. Revisão das decisões 3 e 14.
- "Execução/Execuções" vira "Contagem/Contagens" em todo texto de tela; a aba Contagens vem antes de Rotinas e é a padrão (`aba=rotinas` para a outra). Revisão da decisão 32.
- "Adicionar insumos" do formulário do grupo passa a botão secundário.
- Medição: as abas "Todos (N) | Pendentes (N) | Contados (N)" e a busca ficam juntas no topo do cartão dos itens, com a busca ocupando o resto da linha (opção B2 do Figma, só a barra de filtros).
### Corrigido
- A faixa de lotes do semi-preparado (conferência e resultado) não lista mais lotes esgotados (`GET .../lots` sem `depleted`).

## 2026-11-26 — Stock-Count 13 Responsivo das telas de contagem (frontend)
**Módulos afetados:** stock-count (frontend), components (`BaseTable` em cartões, opt-in)
### Adicionado
- Celular (< 640 px): cartões por item na Visão Geral (rotinas e execuções), nos Grupos, no histórico da rotina, na Conferência e no Resultado (o do estoquista sem valores); busca com o botão "Filtros" e o painel em tela cheia (Visão Geral, Grupos, Conferência e Resultado); o "+" com o menu dos botões do cabeçalho na Visão Geral; a busca dos Grupos fixa no topo; a barra do total fixa no topo do Progresso; o indicador de salvamento fixo no topo da Medição; "Ajustar estoque" como botão com texto no cartão.
- Tablet (640 a 1023 px): o resumo da avulsa antes de "O que contar"; frequência e horário lado a lado na rotina; a ficha da Medição recolhida com "Mostrar detalhes" (também no celular) e as medições abaixo do nome; na Conferência, o nome do item abre a gaveta com os números, a causa e as ações.
### Alterado
- Formulário do grupo no celular: sem alça e sem arrastar (só as setas). Abas de escopo da avulsa: 2×2 no celular e largura natural no tablet, sem rótulo cortado.
- Tabelas que cortavam a coluna de ações: rotinas em 1280 px com nomes longos, conferência em 1280 px com item movimentado, histórico da rotina e conferência no tablet.
### Decisões
- Diálogos sem tela cheia no celular (padrão do `BaseDialog`); indicadores um por linha no celular (Stock-Count 07). Detalhes na §8 da spec e no relatório da verificação ("Responsivo fechado em 2026-11-26").

## 2026-11-26 — Verificação ponta a ponta V1–V16 (correções da conferência)
**Módulos afetados:** stock-count (frontend)
### Corrigido
- Conferência: pedir recontagem ou cancelar a contagem não relê mais o resultado da contagem que saiu da conferência (eram três `409 RESULT_NOT_AVAILABLE` no console). Revisão 3 da Stock-Count 11.
- Gaveta "Ver rodadas anteriores": a parcela mostra a unidade como o resto da tela ("12 L", não "12 l"). Revisão 4 da Stock-Count 11.

