# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-04: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-07 — `label_pending` no evento do pote aceito (Stock-Count 31, Revisão 3; Stock-Count 32, Revisão 13)
**Módulos afetados:** stock-count (backend)
### Adicionado
- `GET /stock-count/executions/{id}/events`: os `details` do evento `pot_accepted` ganham `label_pending` (booleano), lido na hora da leitura do estado da etiqueta nova do lote no `inventory` (`true` até a impressão em `POST /inventory/lots/{id}/label-prints`). Campo aditivo, sem migração; o `details` gravado no banco não muda.
### Pendente
- O aviso "Imprima a nova etiqueta do lote {código}" na tela do resultado (frontend, outra sessão).

## 2026-12-07 — Textos aprovados do G06n no CMV por período e no relatório (Stock-Count 32, Revisão 10)
**Módulos afetados:** stock-count (frontend)
### Alterado
- Relatório, "Contagem parcial": a frase "O CMV só fecha com uma contagem completa." entra depois de "não fecha ciclo.".
- CMV por período, "Ciclo incompleto": um aviso por ciclo, com as datas e o número de insumos sem medição, no lugar do aviso somado.
- CMV por período, aviso de revisão: "O ciclo de {dd/mm a dd/mm} foi revisado em {data}." e o motivo abaixo.
- CMV por período, vazio: "Nenhum ciclo fechado entre {início} e {fim}.", sem a frase sobre dois fechamentos completos.
### Pendente
- "Ciclo incompleto" no relatório, "Contagem estornada" no relatório, os estados que dependem de dado que o contrato não tem e "Primeira contagem do insumo" (ver a Revisão 10 da Stock-Count 32).

## 2026-12-07 — Componentes do relatório antigo apagados (Stock-Count 32, Revisão 9)
**Módulos afetados:** stock-count (frontend)
### Removido
- `ReportSummaryCards`, `ReportRawTable`, `ReportSemiTable`, `ReportReturnsTable`, `ReportBandBadge` e `ReportItemMenu`, sem uso desde o G01i-1, a pedido do usuário. A divergência do CT-0041 entre os frames e o backend fica aceita: a tela mostra o valor do backend.

## 2026-12-07 — CMV por ciclo fechado e relatório do ciclo (Stock-Count 32, Revisão 6)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- "CMV por período" lista os ciclos fechados (G03a, proposta A): cartões com a soma, os ciclos e os revisados; banner âmbar da revisão por estorno; tabela com o ciclo, a contagem, o CMV fechado e "Fechado" ou "Revisado em {data}"; nota do custo médio só no ciclo com contagem parcial; aviso de ciclo incompleto sem valor; vazio "Nenhum ciclo fechado neste período".
- Detalhe do ciclo (`/contagem/cmv/ciclos/:executionId`): saldo inicial, entradas, saldo final e CMV por insumo, com o alerta "Sobra" e os totais do ciclo.
- Relatório da contagem com o cartão "CMV do ciclo" (G01i-1: saldo inicial + compras − saldo final = CMV fechado, barra do valor de estoque e composição em Consumo, Perdas e ajustes e Abatimentos) e a tabela "Consumo por insumo".
### Alterado
- A página de CMV e o relatório leem o formato de ciclos do backend (`cycles`, `incomplete`; `cycle` e `cycle_status`), o que corrige a página que quebrava contra `GET /stock-count/cmv`.
- O seletor do período perde "Dia"; sem selo, dia a dia, faturamento nem "Não explicado".
### Removido
- `CmvDayChart`, `CmvDaysTable`, `CmvSealNotice` e `CmvParts24.test.ts`.
### Não implementado
- G02n (contagem parcial com o consumo dos itens contados) e os textos propostos do G06n, a aprovar; a coluna "Validada em" do G03a, que o contrato não traz.

## 2026-12-07 — Pote com peso irregular na conferência (Stock-Count 32, Revisão 5)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Pendência "Pote com peso irregular" resolvida na gaveta: "Aceitar o peso" abre o diálogo (`IrregularPotDialog`) com "O pote pesou {peso}, acima do saldo de {saldo} em mais de 5%.", o motivo (mínimo de 10 caracteres) e "Emitir nova etiqueta" (marcado); "Pedir recontagem" abre a recontagem do item. Sem frame: texto da spec (decisão do usuário). O peso vem da etiqueta lida na contagem; o saldo é o peso menos o excesso da pendência.
- Validação com `irregular_pots` (`portion_id`, `reason`, `reissue_label`); "Validar e baixar" deixa de ficar bloqueado para sempre por um pote irregular.
### Não implementado
- F04n só confirmação (decisão do usuário de 2026-12-07): o backend exige a justificativa (`found_labels` com `justify` pede `reason` de 10 caracteres, e o banco exige `outcome_reason` na etiqueta justificada). Sem mudança de backend, a confirmação sem texto deixaria a pendência aberta na validação. O diálogo segue como estava, à espera da decisão.

## 2026-12-07 — Senha do estorno da leitura só na validação (Stock-Count 32, Revisão 4)
**Módulos afetados:** stock-count (frontend)
### Alterado
- O modal de estorno da leitura (D06c-3b) registra a decisão na pendência e não pede senha (decisão do usuário, seguindo a recomendação; §12 da spec).
- O diálogo de validar pede a senha do admin quando há estorno de leitura e a envia em `password`, junto com `read_reversals`; sem a senha, "Validar e baixar" fica desabilitado. "Senha incorreta." aparece sob o campo e nada é gravado (`INVALID_PASSWORD`).
- `discards`, `read_reversals` e `password` saem do "pendente de aprovação" na spec: o corpo da validação já é aceito pelo backend.

## 2026-12-07 — Conferência, gaveta de pendências, validação e contagem nas telas da rodada 5 (Stock-Count 32)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Gaveta "Pendências para resolver" com a resolução no próprio card: sobra positiva ("Entrada na sobra", com motivo, ou "Manter o estoque atual"), etiqueta não encontrada ("Descartada" com motivo e justificativa de 10 caracteres, ou "Saída sem leitura") e etiqueta usada ("Estornar leitura", D06c-3b, com senha conferida na validação, ou "Justificar").
- Validação com `kept_surpluses`, `discards`, `unread_labels`, `read_reversals` e `password`; `causes` vai vazio (sem coluna Causa).
- Visão Geral: aviso "O ciclo da semana ainda não fechou" com os dias desde a última contagem completa, e a coluna Composição com "Fecha o ciclo", "Parcial · não fecha" e "Tardia de CT-NNNN" (`kind` e `closing` da lista).
- Diálogo "Validar e baixar o estoque?" nos três estados (F05n-a, F05n-b e F05n-c), com o aceite e o botão desabilitados enquanto houver pendência.
### Alterado
- Conferência e resultado sem coluna Causa; "Estoque atual" no lugar de "Esperado" (D8).
- Progresso: botão "Continuar em {categoria}", só os contadores de pendentes e de excluídos (quando houver), cartões de categoria com "CONTADA" ou "FALTAM n" e envio no rodapé.
- Medição: "Estoque atual", rótulos de seção, "Quantidade sem etiqueta"; "Salvo às" sai da linha (o do cabeçalho fica).
- Envio: "O primeiro envio é o corte do ciclo"; etiqueta não encontrada não impede o envio.
- Leitor: o estoquista vê o texto do QR danificado (E07n).
### Não implementado (Stock-Count 32, Revisão 3)
- CMV por ciclo (bloco 3, duas propostas sem escolha) e relatório (bloco 4): §10.5 a §10.7.
- Pote com peso irregular, sem medição no fechamento na conferência e "Contar os que faltaram": sem frame na rodada 5.
- F04n na medição (a justificativa não tem destino definido) e o estorno pelo detalhe do lote (bloco 2, da Production).

## 2026-12-07 — Etiqueta não encontrada classificada, pote irregular e devolução por leitura recusada (Stock-Count 31)
**Módulos afetados:** stock-count (backend; migração `c7e41a9b5d08`)
### Adicionado
- `unread_labels` (lista de `portion_id`) em `POST /executions/{id}/validate`: a "Saída sem leitura" (`count_consumption`, `outcome = 'missing'`) da etiqueta ou do pote não encontrado (Q4C; decisões 154 e 172). Etiqueta ou pote não encontrado que não está em `unread_labels` nem em `discards` ("Descartada") dá `409 VALIDATION_PENDINGS` (campo `unread_label`), sem gravar nada. Um pote nunca é "Descartada" (`422 PENDING_ITEM_INVALID`).
- `unread_labels` em `GET /executions/{id}/pendings` (etiqueta, `portioning`, quantidade, `lot_expired` e a dica `suggested`: `discarded` para porção de lote vencido, senão `left_without_reading`).
- Pote irregular (decisão 153): o pote pesado mais de 5% acima do saldo (`POT_TOLERANCE_PERCENT`) vira a pendência `pot_irregular` (`quantity` = o excesso, `tolerance` = os 5%). `irregular_pots` (`portion_id`, `reason`, `reissue_label`, padrão `true`) a aceita: grava a sobra do pote, deixa a etiqueta `label_pending` quando pedido, guarda o motivo em `outcome_reason`, `label_reissued` e o evento `pot_accepted` na trilha. Com "Manter o estoque atual" o pote não é gravado e a nova etiqueta não é pedida.
- `exit` (`reading`, `loss`, `discard`, `count`) e `use_id` nas pendências `used_label_found` (decisão 155).
- `422 FOUND_LABEL_REVERSAL_REQUIRED`: `found_labels` com `return` para etiqueta que saiu por leitura ou perda (decisão 174).
- Migração `c7e41a9b5d08`: coluna `stock_count_labels.label_reissued`, `event_type` `pot_accepted` e o `CHECK outcome_consistent` aceitando motivo no `pot`. O `downgrade` recusa se houver evento `pot_accepted`, motivo de pote ou etiqueta reemitida.
### Alterado
- A etiqueta não encontrada deixa de sair sozinha como `missing`: a validação espera a classificação do validador (revisa a 111 e a 154).
- A pendência `surplus_above_tolerance` do semi-preparado olha só o "Sem lote" (decisões 49 e 50); a diferença dos potes segue a 153 e as etiquetas não entram. `quantity` da pendência é o "Sem lote".
- "Devolver pela contagem" só vale para etiqueta que saiu por contagem ou descarte.
### Verificação
- 38 casos novos (`test_unread_labels`, `test_irregular_pots`, `test_found_labels_reversal`) e 12 testes antigos ajustados; ver a Revisão 2 da spec para o que ficou diferente do texto original. `upgrade head`, `alembic check`, `downgrade -1` (autorizado pelo usuário) e `upgrade head` no banco local; a recusa do `downgrade` com evento `pot_accepted` também foi provada.

## 2026-12-07 — CMV por ciclo fechado e relatório sem vendas (Stock-Count 30)
**Módulos afetados:** stock-count (backend; sem migração), inventory e production (só limpeza de leituras sem uso)
### Adicionado
- `GET /stock-count/cmv?start=&end=`: os ciclos fechados inteiros dentro do período (de um fechamento ao seguinte, os dois completos), com total, partes (`raw_counted`, `semi_produced`, `semi_out`, `losses`, `surpluses`, `adjustments`, `others`), saldo inicial, entradas e saldo final; ciclo incompleto só com a contagem dos insumos sem medição (`missing_items`), sem valor.
- `GET /stock-count/cmv/cycles/{execution_id}`: o ciclo por insumo, com `negative` quando o CMV é negativo (`404 CYCLE_NOT_FOUND`, `409 CYCLE_NOT_CLOSED`).
- `revisions` do ciclo (148): estorno datado depois do fechamento, fechamento estornado que voltou por tardias e insumo cujo CMV mudou desde a validação (pelo `ledger_marker_end`, só o insumo afetado).
- `cycle` e `cycle_status` (`closed`, `incomplete`, `first_closing`, `not_a_closing`) no relatório da contagem; `SALES_COMPARISON_ENABLED = False` deixa `revenue`, `cmv_percent`, `expected` e `sales_gaps` nulos ou vazios (147).
### Alterado
- A perda do insumo no relatório é toda linha `waste` da janela (cozinheiro, lote, descarte e manual).
### Removido
- O CMV por período (janelas, rateio, estimativa e selo, Stock-Count 23) e o bloco `week` do relatório.
- `GET /stock-count/declared-losses` e `/summary` (164) e as leituras sem uso do `inventory` (`get_declared_losses`, `list_declared_loss_rows`, `list_declared_loss_actors`, `get_daily_ledger_totals` e os tipos delas) e da `production` (`get_completed_order_costs`).
### Verificação
- 32 casos novos (8 por propriedades com semente fixa: `hypothesis` não entrou, ver a Revisão 1 da spec) e a suíte do `stock_count` passando; sem migração.

## 2026-12-07 — Estorno da leitura na validação (Revisão 8 D5; Stock-Count 16, Revisão 8)
**Módulos afetados:** stock-count (backend; sem migração), inventory (só a função de contrato `reverse_label_reading`)
### Adicionado
- `read_reversals` (lista de `portion_id`) e `password` em `POST /executions/{id}/validate` (decisão 172). A senha é conferida uma vez, antes dos locks (`422 INVALID_PASSWORD`, nada gravado); cada leitura é estornada na transação da validação e a pendência `used_label_found` da etiqueta some. Os dois campos vêm juntos e sem repetição, e a etiqueta não pode vir também em `found_labels` (`422 VALIDATION_ERROR`). Etiqueta fora das usadas achadas desta contagem, ou cuja última saída não é uma leitura: `422 PENDING_ITEM_INVALID` (campo `read_reversals`).
- `reverse_label_reading` no `public.py` do `inventory`: o mesmo estorno da leitura de `reverse_label_use`, sem senha e sem `commit` (a rota `reverse_label_use` passa a chamar o mesmo núcleo e não muda).
### Alterado
- O evento `validated` ganha `read_reversed` (quantas leituras foram estornadas) em `details`, só quando há estorno.

## 2026-12-06 — Descarte de etiqueta não encontrada na validação (Revisão 8 D4; Stock-Count 16, Revisão 7)
**Módulos afetados:** stock-count (backend; sem migração), inventory (só a chamada de `post_count_discards`)
### Adicionado
- `discards` em `POST /executions/{id}/validate` (`portion_id`, `cause`, `reason`): cada etiqueta não encontrada descartada vira uma linha `waste` da contagem (`post_count_discards`), na transação da validação. Etiqueta que não é não encontrada nesta contagem: `422 PENDING_ITEM_INVALID` (campo `discards`).
### Alterado
- A etiqueta descartada deixa de sair como `MISSING`: fora do `missing_portions`, da diferença do item e do `labels_missing`; a linha da etiqueta fica sem `outcome`.
### Pendente
- As etiquetas não encontradas sem descarte ainda saem como `MISSING`: a "Saída sem leitura" explícita e a classificação obrigatória antes de validar (Q4C) são da Stock-Count 31. `read_reversals` e `password` (D5) saíram em 2026-12-07 (entrada acima).

## 2026-12-06 — Fechamento de ciclo e contagem tardia (Stock-Count 29)
**Módulos afetados:** stock-count (backend e migração `92cabb983d32`)
### Adicionado
- `kind` na contagem (`closing`, `regular`, `late`), calculado ao iniciar: a contagem que cobre todos os insumos contáveis (`scope = all`, rotina `all_items` ou seleção que os cobre) é fechamento, em qualquer dia (Q1A). A prévia traz `closing`.
- Um fechamento aberto por empresa (`409 CLOSING_ALREADY_OPEN`, índice único parcial para a corrida) e uma tardia aberta por fechamento (`409 LATE_COUNT_ALREADY_OPEN`).
- `stock_count_closing_items`: os insumos que o fechamento exigiu e quem mediu cada um. A validação grava a tabela; `closing_missing_items` na saída e `missing_at_closing` nas pendências (nunca bloqueiam).
- `POST /executions/{id}/late-counts` (admin): tardia dos itens sem medição de um fechamento concluído, sem outro fechamento iniciado depois. Ao validar, as linhas entram com a data do corte do fechamento; a validação refaz as checagens com o fechamento travado (`LATE_COUNT_NOT_ALLOWED`, `LATE_ITEM_COUNTED_AFTER`).
- Filtro `kind` em `GET /executions`; `kind`, `closing` e `closing_missing_items` em `ExecutionListOut`.
### Alterado
- O estorno de um fechamento ou de uma tardia devolve os insumos que ela mediu a "sem medição"; uma tardia validada não impede estornar o fechamento.
- Migração: classifica as contagens existentes (`scope = all` e rotinas `all_items` viram `closing`; só o aberto mais antigo de cada empresa) e grava os insumos dos fechamentos concluídos.
### Pendente
- `downgrade -1` e caso 22: recusados pelo classificador da sessão; não verificados, aceito pelo usuário. Caso 23 conferido com a decisão 169 (Revisão 2 da spec).

## 2026-12-06 — Linha `waste` pelo `inventory` (Stock-Count 16, Revisão 6; D4, decisão 171)
**Módulos afetados:** inventory (contrato e migração), stock-count (só a nota da spec)
### Adicionado
- `post_count_discards` e `CountDiscard` no `inventory/public.py`: a etiqueta não encontrada "Descartada" grava saída `waste` com a referência da contagem, sem PIN, com causa e justificativa de 10 caracteres ou mais. O estorno da contagem (`reverse_stock_count`) a desfaz.
- Migração `9e0dff833a45`: o `CHECK count_origin_types` aceita `waste`. O `downgrade` recusa enquanto houver linha `waste` de contagem (o livro não perde linhas).
### Verificado
- Backend: suíte completa de 2668 passando; `upgrade head` e `alembic check` sem diferença no banco local.
- `downgrade -1` da `9e0dff833a45` (liberado pelo usuário depois): o `CHECK` volta a recusar `waste` com origem `stock_count` e o `upgrade head` o restaura.
### Pendente
- Ligar o `stock_count`: `discards` em `ValidateRequest`, sair a baixa automática como `MISSING`, classificação obrigatória antes de validar. Hoje a validação segue baixando a etiqueta não encontrada como `count_consumption`.
- `read_reversals` e `password` (D5): dependem da Inventory 38.

## 2026-12-06 — "Manter o estoque atual" na validação (Stock-Count 16, Revisão 5; D3)
**Módulos afetados:** stock-count (backend)
### Adicionado
- `kept_surpluses` em `ValidateRequest`: o admin mantém o estoque atual de um item com diferença positiva acima da tolerância. Nada é gravado para o "Sem lote" e os potes, sem motivo e sem evento (risco aceito 178/(a)).
### Pendente (bloqueado)
- `discards` e a linha `waste` pelo `inventory` (171): pede migração do `CHECK count_origin_types`.
- `read_reversals` e `password`: dependem de `reverse_label_use` (Inventory 38).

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

