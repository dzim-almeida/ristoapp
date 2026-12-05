# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-03: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-05 — Stock-Count 32 O período da contagem na tela
**Módulos afetados:** stock-count (frontend), transactions (legenda da aba de perdas)
### Adicionado
- "Período desta contagem" no envio: o início fixo ("De dd/mm"), a primeira contagem completa ou a de parte dos insumos e os dois dias ("Dia anterior" e "Hoje"), sem nenhum marcado; "Enviar contagem" só com um marcado, e o dia vai em `closing_day`. No reenvio, só o período gravado (`ClosingDayChoice`).
- O mesmo bloco no diálogo de validar, com o dia declarado marcado; o admin troca e valida com o dia novo ("Dia do corte").
- O período na conferência (card "Corte") e no relatório: "Período: dd/mm a dd/mm" ou "Até dd/mm".
- `COUNT_CLOSING_DAY_INVALID` aparece no diálogo, e a execução é relida com as opções novas.
### Alterado
- Aba de perdas: o card "Maiores que a saída" diz "na última contagem completa".

## 2026-12-05 — Stock-Count 29 Contrato público da contagem para o painel
**Módulos afetados:** stock-count (contrato), dashboard (consumidor)
### Adicionado
- `public.py` deixa de ser vazio: `get_period_cmv`, `get_count_report`, os schemas do CMV e do relatório, `get_recent_counts` (`CountRef`, concluídas e não estornadas, a mais nova primeiro, `complete_only`), `get_count_pendings` (`CountPendings`) e as regras de calendário (`operational_day`, `keep_last_cut_per_day`, `OPERATIONAL_DAY_START_HOUR`, `DEFAULT_TIMEZONE`, `CMV_PERIOD_MAX_DAYS`). Implementação em `services/contract.py`.

## 2026-12-05 — Stock-Count 31 O período da contagem
**Módulos afetados:** stock-count (backend, migração `7bc732d4d19a`); frontend na Stock-Count 32; dashboard (Stock-Count 29, Dashboard 01, 02 e 13)
### Adicionado
- `stock_count_executions.closing_day`: o dia que a contagem fecha, declarado no primeiro envio (`POST .../submit` com `closing_day`, o dia operacional do envio ou o anterior, sem sugestão; `422 COUNT_CLOSING_DAY_INVALID`) e trocável pelo admin ao validar, entre os dois dias do corte, com a troca na trilha.
- `ExecutionOut`: `closing_day`, `closing_day_choices`, `covers_all_items` e `period_start`. Relatório: `closing_day`, `period_start` e `week.previous_closing_day`.
- `services/closing_day.py`: `operational_day`, `closing_day_of`, `closing_day_choices` e `keep_last_cut_per_day`.
### Alterado
- CMV por período: dias das janelas pelo dia declarado; as linhas seguem divididas pelo instante do corte.
- Relatório: a janela de venda segue os dias declarados; a contagem completa compara desde a completa anterior (semana e itens, com as parciais do meio somadas).
- Aba de perdas: a semana em aberto começa na última completa; o "excede" usa a janela do relatório.

## 2026-12-05 — Stock-Count 30 "Não explicado" só com as faltas
**Módulos afetados:** stock-count (frontend)
### Alterado
- O card "Não explicado" do relatório soma só as faltas: uma sobra não abate a falta de outro insumo. A contagem cita os insumos com falta, e a legenda mostra "sobras de R$ {valor}" quando há sobras. O valor bate com o "Não explicado" do Painel (acordo do dashboard, decisão 54). Stock-Count 21, Revisão 6.

## 2026-12-04 — Ajustes das perguntas do `shared` e `downgrade` da Stock-Count 22
**Módulos afetados:** stock-count (frontend; migração verificada)
### Alterado
- Avisos informativos em azul (`BaseAlert` tom `info`): "Rateado" no CMV por período, o total de "Todos os insumos" e "Rotina salva…".
- "Todos os insumos" e "Grupos" com os ícones do L01; a leitura de etiqueta da contagem com os ícones do controle.
- Stock-Count 24: o §9.5 descreve os selos do "Dia a dia" como no G03 (escolha da Revisão 3; o código não mudou).
### Verificado
- `downgrade -1` da migração `76c98ea50f7d` (Stock-Count 22): schema igual ao da revisão anterior e conversão de `separated` para `stored` com dados.

## 2026-12-04 — Correções da verificação ponta a ponta (fase 2)
**Módulos afetados:** stock-count (frontend). Relatório: [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](./VERIFICACAO-CONTAGEM-E-ETIQUETA.md)
### Corrigido
- **F3:** "Ler etiquetas" da contagem lê o código do erro com `toApiError`. O pote de lote inteiro volta a pedir o peso, e as recusas mostram a mensagem certa, no lugar de "Tente novamente" (Stock-Count 19, Revisão 4).
- **F1:** o semi-preparado contado pelas etiquetas, ou por "Não há etiquetas", aparece como "Contado" na medição. O TOTAL mostra "{n} etiquetas · {m} potes" ou "Sem etiquetas" (Stock-Count 19, Revisão 4).
- **G-1:** a legenda de "Semi produzido" no CMV da semana deixa de ser o fixo "molho e base" e passa a "produção da semana" (Stock-Count 21, Revisão 5).
- **F17:** o CMV por período com fim depois de hoje pede até hoje, no lugar do erro `CMV_PERIOD_INVALID` (Stock-Count 24, Revisão 4).
- **F16:** "Digitar código" esvazia os campos depois de uma leitura boa (Stock-Count 19, Revisão 5).
- **F15:** a medição de uma contagem estornada diz "Contagem estornada", não "Contagem concluída" (Stock-Count 10, Revisão 5).
- Teste do menu "+" (`StockCountView.test.ts`) sem o `pointerdown`, que o jsdom recusa, e o do envio (`ExecutionProgressView.test.ts`) com o texto novo do corte.
### Alterado
- **F2:** Conferência e Resultado não mostram mais o aviso "Nenhuma venda foi lançada ainda… Lance as vendas antes de ajustar o estoque", porque as vendas são só análise (decisão 118). Ver as Revisões 7 da Stock-Count 11 e 4 da 12.
- **F4:** a tabela "Semi-preparado" do relatório ganha a coluna SAIU, com quantidade e R$, para que o não explicado feche com o que saiu (Stock-Count 21, Revisão 5).
- **F8:** o vazio do CMV por período e da cascata da semana explica quando o CMV começa (Stock-Count 24, Revisão 4).
- **F19:** o status do insumo em "Ler etiquetas" diz "lida(s) agora", porque conta só as leituras do diálogo (Stock-Count 19, Revisão 5).
- **F10 e F11:** "Composição" diz "Definida na validação" antes da validação; o corte do diálogo de validar mostra dia e hora sem quebrar; antes do envio, "Corte: ao enviar, hoje (data)"; o aviso do estorno não repete "Contagem estornada" (Stock-Count 11, Revisão 8; 10, Revisão 5; 20, Revisão 5).
- **F15:** a "Nova contagem" abre em "Todos os insumos" e o horário da rotina seleciona tudo ao focar (Stock-Count 09, Revisão 4).
### Removido
- Com o OK do usuário, o código do aviso de vendas que ficou sem uso depois do F2: `SalesStatusNotice.vue`, `useSalesStatus` e `schemas/sales-status.schema.ts` da contagem, mais `getSalesStatus`, `salesNoticeNeeded`, `SALES_STATUS_STALE_MS`, a chave `salesStatus`, o tipo `SalesStatus`, a fixture e os testes deles. O `useSalesStatus` de `sales` segue.
### Decidido (usuário, 2026-12-04)
- **I-1:** o estoquista vê os valores em R$ no Estoque. Fica como está; o frame J03 do Figma é que está desatualizado.
- **E-1:** a tela diz "Grupos". Fica como está.
- **F9:** o insumo sem ficha nenhuma é julgado no relatório. Fica como está (Stock-Count 18 §151).
- **P17:** as vendas são lançadas toda semana.
- **F13 e F18:** a lista de Movimentações segue a data mostrada, e o estorno de uma contagem conta uma vez no card "Estornos" (ver o CHANGELOG de transactions).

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

