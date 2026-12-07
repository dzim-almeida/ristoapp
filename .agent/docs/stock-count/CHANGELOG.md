# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-07: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-07 — Visão Geral: atribuir e cancelar na linha, nome da contagem como link; "Ler etiquetas" olha a contagem inteira (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- **Tabela de contagens:** toda contagem aberta (rascunho, em andamento, aguardando validação) tem os botões "Atribuir" (só o admin) e "Cancelar" (admin, ou o estoquista na própria contagem) na linha e no cartão do celular, sem entrar nela. Os diálogos abrem na própria Visão Geral e a tela fica onde está, com os filtros (`useCancelExecution({ redirect: false })`). Contagem concluída ou cancelada continua sem esses botões.
- **Nome da contagem:** "Contagem avulsa" (ou o nome da rotina) vira link para a mesma tela do código.
- **"Ler etiquetas da contagem" na medição:** o botão passa a olhar todos os itens da contagem, não só a página em tela. Antes sumia ao filtrar ou numa categoria sem semi-preparado. Continua escondido numa contagem sem nenhum semi-preparado (a API recusa a leitura, `LABEL_ITEM_NOT_IN_COUNT`) e para quem não é o responsável.
### Corrigido
- **Item 7:** "Erro ao salvar… Verifique sua conexão" ao criar a avulsa vinha de `409 CLOSING_ALREADY_OPEN` ("Já há um fechamento em andamento (CT-0007)…"). `useCreateExecution` e `occurrenceError` mostram a mensagem do servidor. Pendência de produto: avisar antes de abrir o formulário que há um fechamento aberto.

## 2026-12-07 — Pendências de tela da Contagem: conferência, gaveta de pendências, progresso, medição, CMV e resultado (frontend + 1 regra no backend)
**Módulos afetados:** stock-count (frontend e backend), production, movements e sales (só os cartões de resumo)
### Alterado
- **Cartões de resumo (todas as visões gerais):** sem a legenda (`caption`) em Movimentações, Produção e Vendas.
- **Conferência:** título `h1` com o nome da contagem, chip do código e selo de situação, igual ao progresso e ao resultado (o resultado também deixou de usar "Nome · CT-0000"); "Diferença total" neutra; faixa das etiquetas e dos insumos sem diferença no **topo** do cartão da tabela, tingida por estado (âmbar enquanto há etiqueta a classificar, verde depois). O resultado usa a mesma faixa e **não tem mais o rodapé**. "Validar e baixar" fica numa barra fixa no rodapé; "Assumir ou atribuir" e "Cancelar contagem" são botões na tela (`ExecutionActions`) e saíram do menu de três pontos (`ExecutionMenu` só tem corretiva e estorno).
- **Coluna "Diferença":** sem a porcentagem, na conferência, no resultado e na gaveta do item.
- **Gaveta de pendências:** cada cartão abre com "Resolver" (ícone de check) ao lado de "Recontagem" (ícone), e as opções só aparecem depois de "Resolver" (`PendingOptions`: botão de rádio à esquerda, borda vermelha na escolhida, "Sugerida" dentro da opção). Texto "outra contagem no marco" trocado por "o estoque mudou depois que você contou".
- **Histórico (avulso e em andamento):** `EventTimeline` no padrão do histórico do sistema.
- **Progresso e medição (frames 1880 e 1881):** "Categorias" e o texto novo; categoria seguinte com borda vermelha; rodapé sem a linha e com o ícone de check; ícones do cartão da ficha em caixa; cartão do insumo com cabeçalho (nome, meta, "Estoque atual", selo e total) e corpo com rótulos à esquerda; resumo da contagem em uma linha, com "Mostrar detalhes"; botão "Ler etiquetas da contagem"; texto "faltam N" nas etiquetas.
- **CMV por período:** sem o seletor; lista os ciclos fechados da janela fixa de 365 dias, com estado vazio próprio. `CmvPeriodPicker` e `cmv-filters.schema` apagados.
### Corrigido
- **Validação depois de resolver pendências:** a decisão sobre uma etiqueta que deixou de fazer parte da contagem (item excluído ou recontado) seguia no corpo da validação e a API respondia `PENDING_ITEM_INVALID`. `useReviewState.prune` descarta a decisão que não está mais na lista.
- **Excluir todos os itens na conferência:** o último item não pode ser excluído (menu e gaveta desabilitados; backend `LAST_ITEM_CANNOT_BE_EXCLUDED`, 422).
### Divergências e pendências
- Backend: a regra nova da exclusão do último item é uma mudança de contrato (código de erro novo), aprovada pelo usuário na conversa.
- Figma ainda mostra "Validar e baixar" no topo, o menu de três pontos com assumir/cancelar e as opções do pendente sempre abertas; a instrução do usuário prevaleceu.
- Progresso e medição **não** estão estritamente iguais ao Figma: faltam o papel do responsável (o dado não vem da API), os chips de todas as etiquetas lidas aparecem (o Figma só mostra a usada), o peso do pote fica dentro de "Etiquetas" (no Figma é a linha "Peso do conteúdo"), e o aviso de quem não é responsável e os avisos de sobreposição não existem nos frames. O seletor de abas da medição usa o componente compartilhado (aba ativa sem a borda vermelha do frame).
- Gaveta de pendências: não reverificada no navegador depois da última mudança (sem contagem com pendências no banco local).

## 2026-12-07 — Card "Líquido" vira "Diferença total" no resumo da validação e do resultado (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- O card de resumo (`ResultSummaryCards.vue`, usado na Conferência e no Resultado do admin) tem o rótulo **"Diferença total"**, como no frame atual da validação (F01n-3, no Figma). Antes dizia "Líquido".
- Sem o subtítulo padrão "Faltas e sobras somadas" (o frame não tem legenda). A nota "item sem custo fica fora" continua quando há item sem custo, porque informa que o valor não os inclui.
- Só texto e aparência. A conta do valor não mudou.
### Divergências não corrigidas (para decisão do usuário)
- O frame F07n (Resultado) ainda mostra "LÍQUIDO" com "todos os itens têm custo". O F01n-3 é o frame da validação e não tem legenda.
- Chips de alerta da tabela: o frame traz "Diferença acima da tolerância", "2 a classificar", "1 a classificar" e "Devolvida e não achada"; o código usa "Sobra acima da tolerância", "Etiqueta usada achada" e "Recontagem pendente". Não corrigido, por envolver o estado das pendências.
- Rodapé da tabela: o frame traz "Iguais ao estoque atual." e o código, "iguais ao estoque atual".

## 2026-12-07 — Verificação C8 feita no computador do usuário, com o navegador (docs)
**Módulos afetados:** nenhum código. Relatório: [`VERIFICACAO-C8.md`](./VERIFICACAO-C8.md)
### Verificado
- C8 com o valor do acordo: CMV fechado **R$ 69,00** na API, no relatório da contagem e no CMV por período, e R$ 57,00 na contraprova com a compra antes da OP (os R$ 12,00 de diferença de preço). O C8 passa de "✅ parcial" a ✅. Fecha a pendência abaixo.
- Relatório, CMV por período, Movimentações e Estoque abrem com os contratos novos, sem erro, no commit `bd830f9`.
### Observações
- O1: o relatório não mostra a origem dos R$ 12,00. O2: a coluna "% DO CMV" é sobre a soma dos insumos, não sobre o CMV fechado. Para decisão do usuário.

## 2026-12-07 — Verificação C8 no navegador pendente no computador do usuário (docs)
**Módulos afetados:** stock-count (docs)
### Pendente
- Verificação ponta a ponta C8 no navegador, com Docker: **não verificada na nuvem**. O usuário roda no computador dele (`C:/dev/ristoapp`). Não está marcada como feita. Registro em `PROGRESSO-CONTAGEM-E-ETIQUETA.md` §8.5, item 7.

## 2026-12-07 — Prévia das pendências com os descartes na gaveta (Stock-Count 16, Revisão 12; Stock-Count 32, Revisão 17)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- `usePendingsPreview` e `stockCountService.previewPendings`: a gaveta de pendências lê `POST .../preview-pendings` com as etiquetas que o admin descarta na conferência; sem descarte, vale o `GET .../pendings`. Schema `pendingsPreviewSchema` (`schemas/pendings.schema.ts`) com `discarded_labels`.
- A gaveta lista primeiro as etiquetas a classificar (`unread_labels` da prévia) e depois as descartadas, com a decisão e "Desfazer". Os totais da conferência contam as duas listas, como antes.
### Pendente
- Se a prévia falhar (por exemplo, uma etiqueta já classificada em outra aba), a gaveta volta ao `GET`, sem aviso próprio. A prévia não é relida quando só o `GET` muda por outra aba.

## 2026-12-07 — Aviso "Imprima a nova etiqueta do lote" no resultado (Stock-Count 32, Revisão 16)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- `ResultView`: um aviso por lote, "Imprima a nova etiqueta do lote {código}", para cada pote aceito com `reissue_label` e `label_pending` verdadeiros nos eventos da contagem (um só por lote, mesmo com vários potes). Sem botão de imprimir: a impressão fica em Lotes e Validade. Função `pendingReprintLots` (`utils.ts`) e `potAcceptedDetailsSchema` (`schemas/event.schema.ts`).
### Pendente
- Os eventos vêm na primeira página da trilha (50 por página): uma contagem com mais de 50 eventos depois da validação pode deixar um pote de fora do aviso.

## 2026-12-07 — Prévia das pendências com os descartes (Stock-Count 16, Revisão 12; Stock-Count 32, Revisão 15)
**Módulos afetados:** stock-count (backend)
### Adicionado
- `POST /stock-count/executions/{id}/preview-pendings` (admin): recebe os `discards` escolhidos até agora (só `portion_id`) e devolve as pendências com a lista `discarded_labels` e sem as descartadas em `unread_labels`. Não grava nada; sem migração. `GET .../pendings` e a validação não mudaram.
### Pendente
- A tela (`PendingsDrawer`, `pendings.schema.ts`, `service.ts`) ainda não usa a rota (frontend, outra sessão).

## 2026-12-07 — Relatório da contagem parcial, G02n (Stock-Count 32, Revisão 13)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Relatório de contagem parcial: aviso "Contagem parcial: não fecha ciclo" com o número de itens contados (`PartialCountNotice`), e a tabela "Consumo dos itens contados" com Saída e Valor (`ReportConsumptionTable` sem ciclo). Subtítulo próprio.
### Removido
- Na contagem parcial, sai o cartão "CMV do ciclo", a coluna "% do CMV", a linha de soma e o botão "Ver CMV por período".
### Pendente
- Contagem regular completa (`not_a_closing` com `completeness` `complete`) ainda mostra "Contagem parcial" no cartão do CMV (pré-existente; ver a Revisão 13 da Stock-Count 32).

## 2026-12-07 — `label_pending` no evento do pote aceito (Stock-Count 31, Revisão 3; Stock-Count 32, Revisão 14)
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

