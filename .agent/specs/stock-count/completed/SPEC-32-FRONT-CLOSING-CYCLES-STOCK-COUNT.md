# Stock-Count 32 — Fechamento, conferência com as pendências novas e CMV por ciclo (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07), parcial: blocos 1 e 5 da rodada 5; CMV por ciclo (bloco 3), relatório (bloco 4) e as telas sem frame ficaram de fora (Revisão 3) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Stock-Count 29, 30 e 31; Inventory 42 (leitor da contagem) |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 142 a 148, 153 a 155 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.1, §2.2, §2.4, §3 e §8; planejamento do CMV §10 e §13; frames E01, F01b, F04, F05, F07, F14 a F16, G01f, G02, G03 a G06 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); Stock-Count 19, 20, 21 e 24 (concluídas); respostas do usuário de 2026-12-06: Q1A, Q2A e Q4C (aplicadas); [Revisão 8 do acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md#revisão-8--conferência-validação-e-estorno-da-leitura-2026-12-06) D1 a D8 e grupo 3 da rodada 5 do design (1A, 2A e 3A), em 2026-12-06 (Revisão 1) |

> **Revisão (2026-12-30):** com a leitura das vendas ligada, o CMV por período ganha o cartão "CMV % do período" e as colunas "Faturamento" e "CMV %" (§10.5); o ciclo mostra o faturamento, o CMV % ou o motivo de não haver (§10.6); o "Consumo por insumo" ganha "Esperado das vendas" (§10.7) ([Stock-Count 61](./SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md)). Desligada, as telas são as de antes.

> **Revisão (2026-12-21):** a contagem tardia pede o nome da contagem no `LateCountDialog`; "Criar contagem tardia" só liga com o nome válido, e `toLateCountBody` manda `name` ([Stock-Count 55](./SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md) §8.8).

> **Revisão (2026-12-21):** o §10.8 (cartão de grupo no progresso) vira o **cartão da contagem**: `article` com o responsável, "Seu cartão", os selos FALTAM n / CONTADO / ENVIADO, "Enviado por {nome} às HH:MM" e as ações "Enviar cartão" e "Atribuir" fora do botão que abre a medição ([Stock-Count 56](./SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md) §8.2).

> **Revisão 1 (2026-12-06) — Revisão 8 do acordo (D1 a D8) e grupo 3 da rodada 5 do design, antes da implementação.** Os frames da rodada 5 (seção `1823:7192`, blocos 1, 2 e 5) são propostas que aguardam aprovação; os textos abaixo vêm das respostas do usuário registradas em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) §4, "Rodada 5".
> 1. **Textos (D1, D2):** "etiqueta não lida" vira **"etiqueta não encontrada"**; "sobra" vira **"diferença"** na resolução das pendências. Correções do E04 e do E11 (E04n, E11n): saem "saída sem leitura" e "devolver ou justificar" onde contradizem a 154, a D4 e a Q5A.
> 2. **Diferença (D3):** só a diferença positiva vira pendência, resolvida no card (F14n-A2): "Entrada na sobra" (custo médio, decisão 87) ou "Manter o estoque atual" (sem motivo). A diferença negativa não vira pendência (o F14n-A3 é obsoleto).
> 3. **Etiqueta não encontrada (D4):** a classificação é "Descartada" (motivo da lista unificada e justificativa de 10 caracteres ou mais, sem PIN) ou "Saída sem leitura"; sai a "Perda por validade" (§1, §10.2, §10.7). A validade só sugere.
> 4. **Estorno da leitura (D5):** modal com senha (D06c-3b) que registra a decisão na pendência; o lançamento sai na validação. Revisa a D1 desta spec (o estorno não leva mais ao detalhe do lote). Recarregar a página antes de validar perde o registro (risco aceito).
> 5. **Sem modal de movimentações (D6):** nenhuma pendência abre Movimentações; "Lançar a compra que faltou" sai.
> 6. **Sem Causa (D7):** a coluna Causa sai da Conferência (F01n-3, F02n) e do Resultado (F07n); `CauseSelect` deixa de ser montado; `causes` vai vazio no corpo.
> 7. **"Estoque atual" (D8):** no lugar de "Esperado" nas telas da rodada 5. Nas telas aprovadas das rodadas 1 a 4 que esta spec toca e a rodada 5 não refaz, a troca fica para o usuário confirmar.
> 8. **Grupo 3:** Visão Geral (1A), Progresso e Medição (2A) e leitor com a etiqueta usada achada (3A), em §10.1, §10.8 e §10.9.
> 9. **Pendente de aprovação do usuário (como a Q9A):** o corpo da validação com `discards`, `read_reversals` e `password` (Stock-Count 31, Revisão 1) e o campo novo `closes_cycle` (bool) em `ExecutionListOut` (`backend/src/modules/stock_count/schemas/executions.py`) para o chip "Fecha o ciclo".
> 10. **Pendente de decisão do usuário:** (a) a checagem de papel no backend para o código digitado (só o admin digita, Q8A e 165); (b) a definição de "ativos" no chip "Fecha o ciclo" e no fechamento, diante da regra 150 (fato conferido: `list_countable_item_ids` traz os ativos e os inativos com saldo, e é ela que decide `complete` na Stock-Count 16 §6.6 e o `covers_all` da Stock-Count 29 §6.2; falta o usuário confirmar que é essa a definição do chip); (c) se o registro do estorno precisa sobreviver a recarregar a página (hoje não: risco aceito); (d) campo de justificativa no F04n; (e) "Corte" fora da coluna Data da Visão Geral; (f) conteúdo da aba "Digitar código" do admin (segue o A04, R7); (g) "Nova Entrada" e "Ver entradas →" dos avisos (F16), que a D6 não cita.
> 11. **Conflitos registrados, sem decisão:** (a) "Devolver pela contagem": a 155 (Q5A) e a Stock-Count 31 D4 a mantêm para saída por contagem ou descarte, e o F04n a tira de todas; (b) `SURPLUS_WITHOUT_COST` manda lançar a Entrada antes de validar, contra a D6; (c) o chip "Fecha o ciclo" pode vir de `kind = closing` (Stock-Count 29, contrato aprovado na Q9A) ou do `closes_cycle` proposto, e os dois não dizem a mesma coisa antes da validação; (d) o texto do QR danificado: "QR danificado ou ilegível? Chame o administrador para ler a etiqueta." (3A) contra "Não conseguiu ler? Peça ao admin para ler esta etiqueta pelo código." (Inventory 42 §11).

> **Revisão 2 (2026-12-07):** rodada 5 aprovada pelo usuário; a implementação segue os frames aprovados.

> **Revisão 3 (2026-12-07), o que foi implementado e o que ficou de fora.** *Implementado:* bloco 1 (conferência com a faixa de resumo, gaveta de pendências com a resolução no card, estorno da leitura D06c-3b, validação F05n-a/b/c e resultado sem Causa) e bloco 5 (Visão Geral com o aviso do ciclo e a coluna Composição, progresso E02n, medição E05n/E06n/E09n, envio E03n/E04n, leitor E07n/E10n/E07n-admin, F04n e E11n no que já existia). *Fora desta entrega:* (a) bloco 2, estorno da leitura pelo detalhe do lote (D06c-3, D11n): é da Production e não está na §4; (b) bloco 3, CMV por ciclo (G03a e G03b): duas propostas sem escolha registrada, então §10.5 e §10.6 não foram feitos; (c) bloco 4, relatório (G01i-1, G02n, G06n): fora do pedido, §10.7 não feito; (d) sem frame na rodada 5: pote com peso irregular (`IrregularPotDialog`), sem medição no fechamento na conferência (`ClosingMissingBlock`) e "Contar os que faltaram" (`LateCountDialog`, §10.4): um pote irregular aparece na gaveta com aviso e bloqueia a validação; (e) F04n na medição (justificar a etiqueta usada): o frame não diz onde a justificativa é gravada, então o diálogo existe mas não é aberto pela medição; (f) "Ver movimentações deste insumo" fica como link, porque o F14n-A2 o mostra. *Divergências de frame registradas:* "perda por validade" (F02n e F05n-c) virou "descartada" (D4); "Fica na histórico" virou "no histórico"; a classificação da etiqueta não encontrada começa vazia, com a sugestão em etiqueta (Q4C), e não pré-marcada como nos frames; "Entrada na sobra" pede motivo de 10 caracteres, porque o backend exige `reason` em `accepted_surpluses`, e o frame não mostra campo para isso; o texto do QR danificado é o da E07n (a E10n diz outra coisa); o estorno da leitura guarda a senha só em memória até a validação, como o frame D06c-3b pede (a §12 diz que a senha não sai do diálogo de validar: conflito); o chip "Fecha o ciclo" usa `kind = closing`, porque `closes_cycle` não existe no backend; não há filtro "Tipo" na Visão Geral, porque o E01n não o mostra. *Pendências de aprovação:* `closes_cycle`; a checagem de papel do código digitado (Inventory 42); a definição de "ativos" (regra 150); "Devolver pela contagem" (conflito 11a, o F04n não o tem). `ResolveSurplusDialog` e `CauseSelect` ficaram sem uso: apagar é pergunta ao usuário.

> **Revisão 4 (2026-12-07):** senha do estorno só na validação (decisão do usuário, seguindo a recomendação); o modal D06c-3b não pede senha. O conflito com a §12 fica resolvido.

> **Revisão 5 (2026-12-07):** pote com peso irregular implementado sem frame, pelo texto da spec (decisão do usuário): `IrregularPotDialog` com "Aceitar o peso" (motivo e "Emitir nova etiqueta", marcado) e "Pedir recontagem", e `irregular_pots` no corpo da validação (caso 05). Textos que a spec não dá: o título do diálogo usa o nome do bloco, "Pote com peso irregular"; o rótulo do campo é "Motivo"; o card resolvido diz "Peso aceito". F04n só confirmação, sem campo de justificativa e sem Devolver pela contagem (decisão do usuário): **não implementado**, porque o backend exige a justificativa (`FoundLabelIn` com `justify` pede `reason` de 10 caracteres, e a checagem do banco exige `outcome_reason` na etiqueta justificada); sem ela, a pendência fica aberta na validação. Precisa de decisão: mudar o backend (trilha completa) ou mandar um texto fixo. "Devolver pela contagem" já não aparecia. Continuam fora: o aviso "Imprima a nova etiqueta do lote {código}" no resultado (§10.4), "Sem medição no fechamento" e "Contar os que faltaram".

> **Revisão 6 (2026-12-07):** CMV por ciclo implementado com o G03a (proposta A, escolhida pelo usuário) e o relatório com o G01i-1; a página de CMV passou a usar o formato de ciclos do backend (GET /stock-count/cmv). *Implementado:* §10.5 (`CmvSummaryCards`, `CyclesTable`, `IncompleteCyclesNotice`, banner âmbar da revisão por estorno, nota do custo médio só no ciclo com parcial, vazio), §10.6 (`CycleDetailView`, `CycleItemsTable`, rota `/contagem/cmv/ciclos/:executionId`) e §10.7 (`WeekCmvCascade` virou o cartão "CMV do ciclo" do G01i-1; `ReportConsumptionTable` é o "Consumo por insumo"). Saíram `CmvDayChart`, `CmvDaysTable`, `CmvSealNotice` e `CmvParts24.test.ts`; o seletor do período não tem mais "Dia". *Divergências do frame ou do texto da spec:* (a) o §10.7 mantinha as tabelas "Bruto e revenda" e "Semi-preparado" com "Descartadas"; o G01i-1, escolhido pelo usuário, as substitui por uma tabela só ("Consumo por insumo": Saída, Valor e % do CMV; decisão do grupo 2, pergunta 2), então `ReportSummaryCards`, `ReportRawTable`, `ReportSemiTable`, `ReportReturnsTable`, `ReportBandBadge` e `ReportItemMenu` ficaram sem uso e **não foram apagados** (apagar é pergunta ao usuário); (b) a coluna "Validada em" do G03a não existe no contrato (`CycleEndOut` só traz o corte), então não foi feita; (c) o "Era R$ x na validação" do banner só aparece para `changed_since_validation`, único tipo que traz a diferença; (d) o aviso do custo médio no relatório segue a D3 (só com `partial_counts > 0`), e não aparece sempre como no frame; (e) "O ciclo aberto desde {data}" do rodapé da tabela virou texto sem data, porque o período pode não conter o último fechamento; (f) o título da página fica "CMV por período", como no G03a (a §6 propunha "CMV por ciclo"); (g) sem o eyebrow "Só para o administrador" no CMV e no relatório, que os frames não têm. *Fora desta entrega:* o G02n (contagem parcial com o consumo dos itens contados: a parcial mostra só "Contagem parcial: não fecha ciclo.") e os textos propostos do G06n, que aguardam aprovação; o texto da spec foi usado onde havia. *Conferência do CT-0041:* o G03a (R$ 761,20, "Era R$ 763,70"), o G01i-1 (R$ 775,70) e o relatório de teste antigo (R$ 763,70) divergem para o mesmo caso; a tela mostra o valor que o backend devolve.

> **Revisão 7 (2026-12-07):** nova etiqueta do pote irregular (decisão do usuário, opção i). "Aceitar o peso", com motivo e "Emitir nova etiqueta", continua sendo decisão do admin na conferência. A impressão e a colagem ficam com o estoquista, pela tela de etiquetas que já existe, e não na conferência: a validação deixa a etiqueta do pote como "Etiqueta pendente" (`label_pending`, `_settle_whole_label` da Inventory, decisão 153), e a impressão em Lotes e Validade › Lote (`POST /inventory/lots/{id}/label-prints`, Inventory 19 e Production 08) registra a impressão e a devolve a guardada. O aviso "Imprima a nova etiqueta do lote {código}" do resultado (§10.4) segue não implementado. Sem mudança de código.

> **Revisão 8 (2026-12-07):** estorno da leitura (decisão do usuário). Fica o modal D06c-3b na conferência, já implementado: registra o estorno na pendência, e a senha do admin é pedida na validação (Revisão 4). O estorno pelo detalhe do lote (D06c-3, D11n) e pelas Movimentações fica fora desta entrega. As Movimentações não estornam linha com origem de contagem (`is_reversible` exige `origin is None`, `backend/src/modules/inventory/services/movements.py:269`), e isso não muda agora. Sem mudança de código.

> **Revisão 9 (2026-12-07):** a divergência (a) da Revisão 6 está resolvida, por confirmação do usuário: `ReportSummaryCards`, `ReportRawTable`, `ReportSemiTable`, `ReportReturnsTable`, `ReportBandBadge` e `ReportItemMenu` foram apagados, com os testes deles em `ReportParts21.test.ts` (o arquivo ficou só com os do `WeekCmvCascade`). A tela do relatório mostra o valor que o backend devolve no CT-0041 (R$ 761,20 no G03a, R$ 775,70 no G01i-1 e R$ 763,70 no relatório antigo): a divergência com os frames fica aceita pelo usuário, sem alterar o frame nem o teste do relatório antigo.

> **Revisão 10 (2026-12-07): textos do G06n aprovados pelo usuário** (proposta `1874:7996`, que estava pendente; ficam no código só os que o frame pede e o contrato atual permite). *Implementado:* (a) o relatório, "Contagem parcial" (`WeekCmvCascade`): "Contagem parcial: não fecha ciclo. O CMV só fecha com uma contagem completa."; (b) o CMV por período, "Ciclo incompleto" (`IncompleteCyclesNotice`): um aviso por ciclo, "O ciclo de {datas} fica fora do relatório: {n} insumos sem medição no fechamento. Uma contagem tardia completa o ciclo.", com o link "Ver CT-NNNN" (o frame não tem link; o link fica por causa da §10.5); (c) "Ciclo revisado por estorno" (o nome do estado no frame vira o aviso de revisão, `cycleRevisionNotice`): o título é "O ciclo de {dd/mm a dd/mm} foi revisado em {data}.", sem horário nem código do CT, e o motivo vem abaixo, com inicial maiúscula; (d) o vazio do período: "Nenhum ciclo fechado entre {dd/mm/aaaa} e {dd/mm/aaaa}.", sem a frase "O CMV aparece quando dois fechamentos seguidos estão completos.". *Saem (não estavam no código, conferido):* "Sem faturamento para comparar", "Dica ao passar o mouse num dia", "Relatório sem vendas lançadas" e "Nenhuma devolução". *Divergências do frame:* o exemplo "Estorno de leitura." não é gerado; o texto vem do motivo registrado (`reason`) e do tipo da revisão. *Não implementado, por dado que o contrato não tem ou por tela fora desta lista:* (i) "Ciclo incompleto" no relatório: a resposta não traz a data de início do ciclo (`cycle` é `null` quando não fecha), então a §10.7 mantém "Ciclo incompleto: faltam insumos sem medição."; (ii) "Contagem estornada" no relatório ("O relatório continua para consulta, mas não fecha CMV."): o backend responde `COUNT_REVERSED` e `CountReportView` mostra o aviso, então a mudança pede contrato novo; (iii) "Antes da primeira contagem completa", "Período começa antes do primeiro fechamento" e "Custo incompleto numa produção do ciclo": o contrato não diz se há contagem completa, nem o primeiro fechamento do histórico, nem as produções do ciclo; (iv) "Primeira contagem do insumo": o item traz `previous` nulo, mas o frame põe um aviso por insumo, e a superfície está para decisão; (v) "Permissão negada" não foi conferido nesta entrega (a rota só deixa o admin entrar). *Conferidos sem mudança:* "CMV_PERIOD_INVALID" ("Escolha uma data até hoje.", "O período pode ter até 366 dias."), "Carregando", "Erro no CMV" e "Erro no relatório".
> **Revisão 11 (2026-12-07), decisões do usuário e o que ficou de fora.** *F04n:* o diálogo "Porção já foi usada" (`UsedLabelJustifyDialog`) tem o campo **Justificativa**, de 10 a 500 caracteres (`REASON_MIN` e `REASON_MAX`, o mesmo limite de `FoundLabelIn.reason` no backend), e o motivo vai em `found_labels` com `action: "justify"`. Isso revoga a parte da Revisão 5 que dizia "sem campo de justificativa". A Revisão 5 descrevia a versão só de confirmação, que não foi adotada, e o código já tinha o campo (commit `6335559`), com testes em `ReviewDialogs.test.ts`, `useReviewState.test.ts` e `ReviewView.test.ts`. "Devolver pela contagem" continua fora do F04n: a devolução fica no estorno da leitura (D06c-3b, Revisão 8). *Aviso "Imprima a nova etiqueta do lote {código}" (§10.4):* **não implementado, bloqueado.** O resultado traz o evento de pote aceito com `lot_code` e `reissue_label`, mas não traz o estado da etiqueta (pendente de impressão, `label_pending`), que só existe nas etiquetas do lote (módulos `inventory` e `production`). Sem esse estado, o aviso ficaria até depois da impressão. Não se cria campo no backend sem decisão do usuário. *`ClosingMissingBlock` (conferência, §10.2):* sem frame. Usa o título da §10.2, "Sem medição no fechamento", o texto da mesma seção e a lista com os nomes de `missing_at_closing` das pendências (só existem aguardando validação). Não bloqueia a validação e fica abaixo dos avisos. *`LateCountDialog` (resultado, §10.4):* sem frame. O bloco do resultado mostra "Fechamento completo" ou "Faltam {n} insumos sem medição" (com `closing_missing_items`, só depois de validar) e o botão "Contar os que faltaram", só para o admin e sem estorno. O diálogo tem Responsável, Modalidade (cartões) e "Iniciar agora". Não tem lista de insumos: depois da validação o frontend não tem a lista dos que faltam, e o servidor cria a tardia com todos eles quando `item_ids` vem vazio. Título, descrição e botões são propostos. Não tem campo de instruções, que a §10.4 não cita. Erros: os do servidor (`LATE_COUNT_NOT_ALLOWED`, `LATE_COUNT_ALREADY_OPEN`, `LATE_ITEM_COUNTED_AFTER` com os nomes).

> **Revisão 12 (2026-12-07), decisão do usuário sobre o que ficou de fora dos textos do G06n (Revisão 10).** (i) "Ciclo incompleto" no relatório: aceito como está, com o texto antigo "Ciclo incompleto: faltam insumos sem medição.", divergência registrada. (ii) "Contagem estornada" no relatório ("O relatório continua para consulta, mas não fecha CMV."): divergência aceita por hora, sem implementar; o backend responde `COUNT_REVERSED`, e o frame pede contrato novo. (iii) "Antes da primeira contagem completa", "Período começa antes do primeiro fechamento" e "Custo incompleto numa produção do ciclo": divergência aceita por hora, sem implementar; o contrato não traz os dados que cada estado pede. (iv) "Primeira contagem do insumo": divergência aceita por hora, sem implementar. (v) "Permissão negada": não conferido nesta entrega.

> **Revisão 13 (2026-12-07), G02n aprovado (decisão do usuário): relatório da contagem parcial.** *Implementado:* a contagem parcial (`cycle_status` `not_a_closing` com `completeness` `partial`) mostra o aviso "Contagem parcial: não fecha ciclo", com "O CMV só fecha com uma contagem completa. Abaixo, o consumo dos {n} itens contados." (`PartialCountNotice`), sem o cartão "CMV do ciclo" e sem o botão "Ver CMV por período"; e a tabela "Consumo dos itens contados" (`ReportConsumptionTable` sem `cycle`), com Saída e Valor, sem "% do CMV" nem a linha de soma, e o rodapé "Itens que não foram contados nesta contagem não aparecem aqui.". Subtítulo: "Contagem parcial · consumo dos itens contados, entre a medição anterior e a atual.". *Contrato:* o atual basta. `items` traz só os insumos contados, com `real` e `real_value`, em qualquer contagem. *Divergências do frame:* (a) o frame não tem o botão "Ver CMV por período", que sai desta tela; (b) o aviso usa o bloco neutro do `BaseAlert` com o ícone de informação dentro do quadrinho, e o frame mostra o ícone solto; (c) "n itens contados" é o número de `items`, que deixa de fora os insumos contados sem janela (contagem validada antes dos marcadores, D6), então pode ser menor que o de contados; (d) a camada do frame com o nome "Soma dos insumos R$ 837,30 − s…" não aparece na tela: o texto visível do rodapé é "Itens que não foram contados…", e a tela segue o visível. *Não mudou:* o texto de `not_a_closing` do `WeekCmvCascade` (G06n, Revisão 10 a) segue no componente, mas a tela já não o usa para a contagem parcial. Uma contagem regular completa (`not_a_closing` com `completeness` `complete`) segue com o cartão "CMV do ciclo" e o texto "Contagem parcial", como antes; o frame não cobre esse caso e fica como pergunta ao usuário. *Fora desta entrega:* aviso da nova etiqueta (§10.4), `LateCountDialog` e `ClosingMissingBlock`.

> **Revisão 14 (2026-12-07), backend do aviso "Imprima a nova etiqueta do lote {código}" (§10.4), decisão do usuário.** O bloqueio da Revisão 11 deixa de valer no backend: `GET /stock-count/executions/{id}/events` traz `label_pending` (booleano) nos `details` do evento `pot_accepted`, lido do estado atual da etiqueta do lote (ver a Revisão 3 da [Stock-Count 31](./SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md)). O aviso deve aparecer só com `reissue_label` e `label_pending` verdadeiros, e some depois da impressão. **A tela não foi feita** (`ResultView`, schema de eventos e teste ficam para outra sessão); o schema do frontend ainda não conhece o campo.

> **Revisão 15 (2026-12-07), backend da prévia das pendências com os descartes (decisão do usuário, opção A).** `POST /stock-count/executions/{id}/preview-pendings` recebe `{discards: [{portion_id}]}` e devolve o `PendingsOut` com `discarded_labels` e sem as descartadas em `unread_labels`, sem gravar nada (ver a Revisão 12 da [Stock-Count 16](./SPEC-16-VALIDATE-AND-WRITE-OFF-STOCK-COUNT.md)). **A tela não usa a rota ainda:** `pendings.schema.ts`, `service.ts` e o `PendingsDrawer` ficam para outra sessão.

> **Revisão 16 (2026-12-07), aviso "Imprima a nova etiqueta do lote {código}" (§10.4), a Revisão 14 implementada.** *Implementado:* o resultado (`ResultView`) lê a trilha (`GET .../events`) e mostra, para cada pote aceito com `reissue_label` e `label_pending` verdadeiros, o aviso "Imprima a nova etiqueta do lote {código}" (um por lote: o pote e a etiqueta são do lote, então vários potes do mesmo lote geram um só aviso). O campo lido é o `label_pending` dos `details` do `pot_accepted`, lido pelo backend a cada leitura da trilha. O aviso some quando a etiqueta é impressa, na próxima leitura da trilha. Sem botão de imprimir, como a Revisão 7 diz. *Fora desta entrega:* a trilha é lida só na primeira página (50 eventos), então um pote aceito de uma contagem com mais eventos depois da validação pode não ter aviso; o contrato não traz filtro por tipo de evento. Sem mudança de backend.

> **Revisão 17 (2026-12-07), prévia das pendências com os descartes na gaveta (Stock-Count 16, Revisão 12; decisão do usuário, opção A).** *Implementado:* a gaveta de pendências (`PendingsDrawer`) lê `POST .../preview-pendings` com as etiquetas que o admin descarta na conferência (`usePendingsPreview`). A prévia só é lida enquanto há descarte; sem descarte, vale o `GET .../pendings`, como antes. A lista de etiquetas a classificar vem de `unread_labels` da prévia, e as descartadas (`discarded_labels`) vêm depois, com a decisão e "Desfazer", então a lista mostra o que sobra para classificar. Os totais da conferência (o "de N resolvidas", os avisos e o rodapé da tabela) contam as duas listas, e seus valores não mudam. Se a prévia falhar, a gaveta volta ao `GET`, sem aviso próprio. *Fora desta entrega:* `required` e `warnings` seguem do `GET`, porque a Stock-Count 16 diz que o descarte não cria nem tira pendência; a prévia não é relida quando só o `GET` muda por outra aba. Sem mudança de backend, de `GET /pendings` nem da validação.

> **Revisão 18 (2026-12-10), revisão antes do merge na `develop` (decisão do usuário).** A pergunta da Revisão 3 foi respondida: `ResolveSurplusDialog`, `CauseSelect` e `RecountDialog` foram apagados, junto com a constante `CAUSE_LABELS` e o teste do `CauseSelect`. O menu de três pontos da linha da contagem na Visão Geral (atribuir, cancelar, resultado, relatório, corretiva e estorno; `c05037c`) virou o componente `ExecutionRowMenu`, o mesmo na tabela e no cartão do celular. Os testes de `ExecutionsTable` e `StockCountView`, que ainda esperavam os botões soltos na linha, agora abrem o menu.

> **Revisão 19 (2026-12-13).** §10.7: o cartão "CMV do ciclo" passou a seguir o G01i-1 novo (`2064:1373`), com a equação e os anéis do estoque e da composição, sem a cascata, a barra e a linha-ponte do "Consumo por insumo" (Stock-Count 34).

> **Revisão 20 (2026-12-21), [Stock-Count 58](./SPEC-58-FRONT-REVIEW-CARD-RECOUNT-HISTORY-STOCK-COUNT.md):** a legenda do cartão "Corte" do cabeçalho da conferência e do resultado passa de "primeiro envio" para "finalização" (o corte é gravado na finalização do admin, decisão 204), e o rótulo "Responsável" vira "Responsável da contagem".

> **Revisão 21 (2026-12-31):** no §10.2, o pote não encontrado não tem a opção "Descartada" (só "Saída sem leitura", com o texto falando em "O pote"). A prévia recusada bloqueia a validação e mostra um aviso ([Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md) Revisão 13).

> **Revisão (2026-12-31):** o rodapé da gaveta de pendências ganha "Pedir recontagem (N)" quando há N insumos marcados; abre o mesmo `RecountBatchDialog`, por cima da gaveta.

> **Revisão (2026-12-31):** D3: o motivo da entrada continua obrigatório, mas pode ser escrito uma vez. Com 2 ou mais sobras abertas (fora as marcadas para recontagem), a gaveta oferece "Dar entrada em todas as sobras (N)"; a API recebe o mesmo motivo repetido em cada item, sem mudança de contrato.

> **Revisão (2026-12-31):** §10.2: o pote não encontrado volta a ter "Descartada", com o texto "O pote foi descartado..." ([Stock-Count 63](./SPEC-63-POT-DISCARD-STOCK-COUNT.md)). Revoga a Revisão 21.

> **Revisão (2026-12-31):** as decisões da Conferência deixam de ficar só em memória: são salvas no servidor e restauradas ao abrir ([Stock-Count 65](./SPEC-65-FRONT-REVIEW-DRAFT-STOCK-COUNT.md)). O "recarregar começa de novo" não vale mais.

> **Revisão (2026-12-31):** sair com decisão ainda não salva pede confirmação ([Stock-Count 66](./SPEC-66-FRONT-LEAVE-GUARD-STOCK-COUNT.md)).

> **Revisão (2026-12-31):** §10.7: o cartão "CMV do ciclo" e o "Consumo por insumo" ficam na aba "Ciclo" (`?aba=ciclo`), sem mudar regra nem texto. A contagem parcial mantém o aviso e a tabela, abaixo dos blocos novos. A completa que não fecha ciclo deixa de mostrar o cartão com "Contagem parcial" e ganha a tabela de consumo ([Stock-Count 67](./SPEC-67-FRONT-COUNT-REPORT-TABS-STOCK-COUNT.md)).

## 1. Objetivo

1. **Fechamento e contagem tardia nas telas:** toda contagem que cobre todos os insumos ativos, em qualquer dia (Q1A), aparece com o chip **"Fecha o ciclo"**; a parcial com **"Parcial · não fecha"** (1A; R1); a tardia como **Tardia de CT-NNNN**. O fechamento validado com insumos sem medição mostra quantos faltam e o botão **"Contar os que faltaram"** (145).
2. **Conferência:** "Sem medição no fechamento" (não bloqueia), **"Etiquetas não encontradas"** com a classificação "Descartada" ou "Saída sem leitura" e a sugestão como dica (154, D4), **"Pote com peso irregular"** com aceitar e "Emitir nova etiqueta" (153), a **diferença positiva** resolvida no card (D3) e a **etiqueta usada achada** dizendo como saiu, com o estorno da leitura registrado no modal e lançado na validação (155, D5). Sem coluna Causa (D7) e com "Estoque atual" (D8).
3. **Relatório da contagem:** o "CMV da semana" vira **"CMV do ciclo"**; as colunas de vendas somem (147); o semi ganha "Descartadas" (D4; R1).
4. **CMV:** a página de período vira a lista de **ciclos fechados**, com "CMV fechado", as partes, "Revisado em" e a nota do custo médio quando houve parcial; ciclos incompletos só como aviso, sem valor (146). Cada ciclo abre o detalhe por insumo.
5. **Contagem (grupo 3):** Visão Geral com "Fecha o ciclo" e o aviso do ciclo (1A); Progresso e Medição simplificados (2A); leitor só com câmera para o estoquista e F04n só com justificativa (3A).

## 2. Escopo

**Dentro:** Visão Geral e listas (selo do tipo e filtro); avulsa (aviso de que é um fechamento sempre que a prévia diz `closing`, Q1A; recusa de fechamento já aberto); conferência, diálogo de validar, gaveta de pendências e resultado; relatório da contagem; página de CMV e rota nova do ciclo; Visão Geral (1A), Progresso e Medição (2A), textos do leitor e etiqueta usada achada (3A), envio com pendentes (E04n) e estados (E11n) (R1).

**Fora:** código digitado na leitura da contagem (quais papéis veem a aba: Inventory 42; a checagem de papel no backend é pendente de decisão, R1 item 10a); comparação com vendas (escondida até o módulo voltar, 147); exigir a segunda-feira (a rotina é configuração, 29 D1).

## 3. Arquivos afetados

Tudo em `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `route.ts` | alterar | Rota do ciclo |
| `service.ts`, `types.ts`, `constants.ts`, `fixtures.ts`, schemas zod | alterar | Contratos das Stock-Count 29 a 31 |
| `components/StatusBadge.vue`, `ExecutionsTable.vue`, `ExecutionsFilters.vue`, `ExecutionHeaderCard.vue` | alterar | Tipo da contagem (§10.1) |
| `views/AdHocView.vue`, `components/SelectionScopeTabs.vue` | alterar | Aviso do fechamento; `CLOSING_ALREADY_OPEN` |
| `views/ReviewView.vue`, `components/PendingsDrawer.vue`, `ReviewBanners.vue`, `ValidateDialog.vue`, `FoundLabelDialog.vue` | alterar | §10.2 e §10.3 |
| `components/UnreadLabelsBlock.vue`, `IrregularPotDialog.vue`, `ClosingMissingBlock.vue` | criar | §10.2 |
| `views/ResultView.vue`, `components/LateCountDialog.vue` (criar) | alterar / criar | §10.4 |
| `views/CountReportView.vue`, `components/WeekCmvCascade.vue`, `ReportRawTable.vue`, `ReportSemiTable.vue`, `ReportSummaryCards.vue` | alterar | §10.7 |
| `views/PeriodCmvView.vue`, `components/CmvSummaryCards.vue`, `CmvPeriodPicker.vue` | alterar | §10.5 |
| `components/CmvDayChart.vue`, `CmvDaysTable.vue`, `CmvSealNotice.vue` (e `CmvParts24.test.ts`) | remover | Dia a dia, selo e rateio (146) |
| `components/CyclesTable.vue`, `IncompleteCyclesNotice.vue`, `CycleItemsTable.vue`, `views/CycleDetailView.vue` | criar | §10.5 e §10.6 |
| `views/StockCountView.vue`, `components/OverviewStatCards.vue` | alterar | Visão Geral: aviso do ciclo e coluna Data (§10.1; R1) |
| `views/ExecutionProgressView.vue`, `components/ProgressSummary.vue`, `GroupProgressCard.vue` | alterar | Progresso (§10.8; R1) |
| `views/MeasureView.vue`, `components/MeasureItemCard.vue`, `ItemLabelsBlock.vue`, `MeasurementRow.vue`, `SaveIndicator.vue` | alterar | Medição (§10.8; R1) |
| `components/CountLabelReadingDialog.vue`, `SubmitPendingDialog.vue` | alterar | Textos do leitor (§10.9) e do E04n (R1) |
| `components/ResolveSurplusDialog.vue`, `ResultTable.vue`, `CauseSelect.vue` | alterar | Diferença no card sem Movimentações (D3, D6); sem Causa (D7); "Estoque atual" (D8) (R1; `ResolveSurplusDialog` e `CauseSelect` foram apagados, R18) |
| `README.md` | alterar | Tabela de arquivos |
| Testes das telas e componentes acima | criar ou alterar | §16 |

## 4. Inventário do Figma

**Pendente na época.** A rodada de design deveria trazer: E01 com o selo do tipo; F01b e F14 com os três blocos novos (sem medição, não lidas, pote irregular); F04 com a saída da etiqueta e "Estornar a leitura"; F05 com o resumo das classificações; F07 com o estado do fechamento e "Contar os que faltaram"; G01f com "CMV do ciclo" e sem vendas; G03 refeito como lista de ciclos (sem selo Exato, Rateado ou Estimado, sem dia a dia); um frame do detalhe do ciclo por insumo; e os estados (G06). Textos abaixo são **propostos**.

**Rodada 5 (R1, 2026-12-06; aprovada na R2):** frames na seção `1823:7192`. Conferência e validação: F01n-3 (faixa de resumo, escolhida), F02n, F14n-A2 (resolução no card), F15n, D06c-3b (estorno da leitura na conferência), F05n-a, F05n-b e F05n-c, F07n (resultado sem Causa). Contagem (bloco 5): E01n (1A), E02n (2A), E03n e E04n (só texto), E05n, E06n e E09n com os cartões em duas faixas do M-A (2A), E07n e E10n (estoquista, só câmera) e E07n-admin (3A), F04n (só justificar) e E11n (dois textos). O relatório e o CMV (bloco 4, grupo 2) não faziam parte da R1.

## 5. Estrutura de arquivos

`route.ts` (rota do ciclo); `views/ReviewView.vue`, `ResultView.vue`, `CountReportView.vue`, `PeriodCmvView.vue`, `AdHocView.vue` (alterar); `views/CycleDetailView.vue` (criar); `components/UnreadLabelsBlock.vue`, `IrregularPotDialog.vue`, `ClosingMissingBlock.vue`, `LateCountDialog.vue`, `CyclesTable.vue`, `IncompleteCyclesNotice.vue`, `CycleItemsTable.vue` (criar); `components/CmvDayChart.vue`, `CmvDaysTable.vue`, `CmvSealNotice.vue` (remover); `service.ts`, `types.ts`, `constants.ts`, `fixtures.ts`, schemas (alterar).

## 6. Rota e navegação

`/contagem/cmv`: mesma rota e nome (`CMV_ROUTE_NAME`, `requireAdmin`), título "CMV por ciclo" (proposto; a R6 manteve "CMV por período") com conteúdo novo (§10.5). `/contagem/cmv/ciclos/:executionId` (nova, `requireAdmin`, título "Ciclo"): detalhe do ciclo (§10.6). `/contagem/execucoes/:id/...`: rotas de hoje.

## 7. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /stock-count/executions`, `GET .../{id}` | `kind`, `closing`, `closing_missing_items`; filtro `kind`. **Pendente de aprovação (como a Q9A):** `closes_cycle` (bool) em `ExecutionListOut`, para o chip "Fecha o ciclo" (R1) |
| `GET /stock-count/overview` (`OverviewOut`, `stock_count/schemas/schedule.py`) | `last_complete_count_at` para "a última contagem completa foi há {n} dias", sem campo novo (R1) |
| `POST /stock-count/executions/preview` | `closing` (a seleção será um fechamento, Q1A) |
| `POST /stock-count/executions` (avulsa) | `409 CLOSING_ALREADY_OPEN` |
| `POST /stock-count/executions/{id}/late-counts` | "Contar os que faltaram" |
| `GET .../pendings` | `missing_at_closing`, `unread_labels`, `pot_irregular`, `exit` e `use_id` |
| `POST .../validate` | `unread_labels`, `irregular_pots`, `found_labels`; `discards`, `read_reversals` e `password` (31 R1) |
| `GET .../report` | `cycle`, `cycle_status`, `semi.expired`; vendas nulas |
| `GET /stock-count/cmv?start=&end=` | `CmvCyclesOut` |
| `GET /stock-count/cmv/cycles/{executionId}` | `CycleDetailOut` |

## 8. Schemas

Zod espelhando §5 das Stock-Count 29 a 31: `executionKindSchema`, `lateCountRequestSchema`, `unreadLabelSchema`, `pendingSchema` (com `pot_irregular`, `exit`, `use_id`), `validateRequestSchema` (com `unread_labels` e `irregular_pots`), `cycleSchema`, `cyclesOutSchema`, `cycleDetailSchema`, `countReportSchema` (com `cycle` e `cycle_status`).

## 9. Dados

`stockCountService.createLateCount(closingId, body)`: `POST /stock-count/executions/{id}/late-counts`; depois de criar, invalida a execução do fechamento e a lista de execuções e navega para a tardia. `getPendings(id)` e `validate(id, body)`: corpos novos; depois de validar, invalida execução, pendências, resultado e relatório. `getCycles({ start, end })`: `GET /stock-count/cmv`, chave por período. `getCycle(executionId)`: `GET /stock-count/cmv/cycles/{id}`, chave por fechamento.

## 10. Componentes

### 10.1. Tipo da contagem

Chip **"Fecha o ciclo"**, **"Parcial · não fecha"** ou "Tardia de CT-NNNN" na lista, no cabeçalho e no filtro (1A; R1; os chips "Completa" e "Parcial" saem). A fonte do chip "Fecha o ciclo" é pendente: `kind = closing` (29) ou o `closes_cycle` proposto; e a definição de "ativos" diante da regra 150 é pendente (R1 itens 9, 10b e 11c).

**Visão Geral (E01n, 1A):** os 4 cartões e a tabela ficam. O aviso passa a "O ciclo da semana ainda não fechou: a última contagem completa foi há {n} dias" (sem "CMV estimado"; `last_complete_count_at`). A coluna Data mostra uma data só por linha, com o rótulo da situação embaixo (Enviada, Iniciada, Validada, Cancelada); "Corte" sai da coluna (pendente: voltar como segunda linha, R1 item 10e). Na avulsa, quando a prévia vem com `closing = true` ("Todos os insumos" ou seleção que cobre todos, Q1A), o resumo mostra "Esta contagem é um fechamento: ela fecha o ciclo do CMV."

### 10.2. Conferência

- **Sem medição no fechamento** (`ClosingMissingBlock`): "Estes insumos ficaram sem medição. O ciclo fica incompleto até uma contagem tardia, depois de validar." Não bloqueia.
- **Etiquetas não encontradas** (`UnreadLabelsBlock`; D1, D4): por etiqueta, insumo, código, quantidade e a escolha **"Descartada"** ou **"Saída sem leitura"**, no próprio card (F14n-A2). "Descartada" abre o motivo da lista unificada (Estragou, Queda ou quebra, Contaminação, Erro de preparo, Outro, Vencida) e a justificativa (mínimo de 10 caracteres), sem PIN. A escolha começa **vazia**, com a dica "Sugestão: {classificação}" (lote vencido: "Descartada" com Vencida; Q4C, provisória). **Bloqueia** até todas terem classificação.
- **Diferença** (D2, D3): só a positiva vira pendência, com "Entrada na sobra" ou "Manter o estoque atual" no card, sem justificativa no "Manter". Nenhuma pendência abre Movimentações (D6); sai "Lançar a compra que faltou".
- **Tabela** (D7, D8): sem a coluna Causa (F01n-3, F02n; `causes` vai vazio); "Estoque atual" no lugar de "Esperado".
- **Pote com peso irregular** (`IrregularPotDialog`): "O pote pesou {peso}, acima do saldo de {saldo} em mais de 5%." Ações: "Aceitar o peso" (motivo e "Emitir nova etiqueta", marcado) ou "Pedir recontagem".

### 10.3. Etiqueta usada achada

`FoundLabelDialog` diz como ela saiu: "Lida por {nome} em {data}", "Perdida pelo lote", "Descartada" ou "Baixada numa contagem". ~~Lida ou perdida: "Estornar a leitura" (ou "Estornar a perda") leva ao detalhe do lote (Production 23) e a pendência some quando o estorno volta; "Justificar" continua. Descartada ou baixada por contagem: "Devolver pela contagem" e "Justificar".~~ **R1 (D5 e 3A):** **Lida:** "Estornar leitura" abre o modal D06c-3b na conferência, com a senha (só na validação, R4); o modal só registra a decisão na pendência, que fica resolvida com "Desfazer"; o estorno e a senha vão no corpo da validação (`read_reversals`, `password`); recarregar antes de validar perde o registro (risco aceito). **Perdida pelo lote:** "Estornar a perda" leva ao detalhe do lote (Production 23); a D5 não fala da perda. **Justificar (F04n):** diálogo curto, "A porção continua usada. Nada é gravado." (com campo de justificativa, R11). **"Devolver pela contagem":** o F04n a tira; a 155 (Q5A) e a 31 D4 a mantêm para saída por contagem ou descarte: conflito registrado (R1 item 11a), sem decisão; nenhum teste fixa a presença ou a ausência dela.

### 10.4. Resultado do fechamento

"Fechamento completo" ou "Faltam {n} insumos sem medição" com "Contar os que faltaram" (`LateCountDialog`: insumos, responsável, modalidade, iniciar agora). Pote aceito com nova etiqueta: "Imprima a nova etiqueta do lote {código}" com link para as etiquetas do lote. Tabela do resultado sem a coluna Causa e com "Estoque atual" (F07n; D7, D8). Alinhar o restante do F07n com a Conferência ("Líquido", percentuais, chips "sem leitura" e "Sobra aceita", evento "Etiqueta devolvida pela contagem") ficou para depois, por decisão do usuário.

### 10.5. CMV

Período (semana, mês ou datas livres) e, abaixo: cartão "CMV fechado no período" (soma dos ciclos) e quantos ciclos; `CyclesTable`: um ciclo por linha, "De {fechamento} a {fechamento}", "CMV fechado", as partes (bruto contado, semi produzido, semi que saiu, perdas, sobras, ajustes, outros) e "Revisado em {data}: {motivo}" quando houver (estorno datado depois, fechamento estornado ou insumo que mudou desde a validação, Q2A; neste último, com o nome do insumo); ciclo com parcial: "Este ciclo teve contagem parcial. Com custo médio, a parcial muda o custo das saídas seguintes, e o valor do ciclo pode ser diferente do que seria sem ela. A conta (saldo inicial + entradas − saldo final) continua fechando." (ADR-003 §8, 1); `IncompleteCyclesNotice`: "{n} ciclo(s) incompleto(s) no período: faltam {m} insumos sem medição." com o link para o fechamento, sem valor; vazio: "Nenhum ciclo fechado neste período. O CMV aparece quando dois fechamentos seguidos estão completos." (texto ajustado na R10 d).

### 10.6. Detalhe do ciclo

Tabela por insumo: saldo inicial, entradas, saldo final e CMV, com o alerta "Sobra" quando `negative`; totais no rodapé iguais ao ciclo.

### 10.7. Relatório da contagem

O bloco da cascata mostra o ciclo (`cycle`) com o título "CMV do ciclo"; `cycle_status` diferente de `closed` mostra: "Contagem parcial: não fecha ciclo.", "Primeiro fechamento: o CMV começa no próximo." ou "Ciclo incompleto: faltam insumos sem medição." Colunas de vendas escondidas. Semi com a coluna "Descartadas" (D4; era "Perda por validade"). O grupo 2 da rodada 5 (bloco 4, relatório) não entrou na R1 (ver R6, R10, R13 e R19).

### 10.8. Progresso e Medição (2A; R1)

- **Progresso (E02n):** botão principal "Continuar em {categoria}" (a próxima categoria pendente). Só dois contadores, "{n} de {m} insumos contados" e "{k} pendentes" (`ProgressOut`: `counted`, `total`, `pending`); "Excluídos" só quando `excluded > 0`; saem "Etiquetas lidas" e "Potes pesados". "Ler etiquetas da contagem" no cabeçalho, com o menu de três pontos. Cartão de categoria sem botão: o cartão inteiro é o alvo, com uma seta, e o chip é "CONTADA" ou "FALTAM {n}". A instrução diz que a etiqueta não encontrada é classificada pelo administrador na validação. "Enviar contagem" num rodapé no fim da tela, com "Faltam {n} insumos para enviar a contagem."
- **Medição (E05n, E06n, E09n; M-A):** cartão em duas faixas. Em cima: nome, situação e total (na aberta, "Estoque atual: {q}" sob o nome, D8). Embaixo, seções rotuladas: ETIQUETAS (resumo "{n} etiquetas lidas" ou "{n} de {m} etiquetas lidas · faltam {k}"; só a "já usada" segue como chip), SEM ETIQUETA (ou PESO DO CONTEÚDO, no pote, que vira linha de peso como as outras) e MEDIÇÃO. Metadados numa linha, com "Mostrar detalhes". "Sem lote (só se houver)" vira "Quantidade sem etiqueta". Sai o "Salvo às {hh:mm}" de cada linha. No celular (E09n), o rótulo de cada seção fica acima do conteúdo.

### 10.9. Leitor da contagem e textos do envio (3A; R1)

- **Leitor (E07n, E10n, E07n-admin):** estoquista só com a câmera e o texto "QR danificado ou ilegível? Chame o administrador para ler a etiqueta."; admin com "Ler QR Code" e "Digitar código". Quem vê a aba é da Inventory 42; o texto conflita com o da Inventory 42 §11 (R1 item 11d). O conteúdo da aba do admin segue o A04 (R7), sem redesenho (pendente, item 10f).
- **Envio com pendentes (E04n) e estados (E11n):** só os textos que mudam pela D1, D4 e Q5A ("etiqueta não encontrada"; saem "saída sem leitura" e "devolver ou justificar"), exatos como nos frames.

## 11. Ações e erros

| Código | Mensagem na tela |
|--------|------------------|
| `CLOSING_ALREADY_OPEN` | A do servidor, com o link para a contagem aberta |
| `LATE_COUNT_NOT_ALLOWED`, `LATE_COUNT_ALREADY_OPEN`, `LATE_ITEM_COUNTED_AFTER` | As do servidor, no diálogo da tardia; a última com a lista de nomes |
| `FOUND_LABEL_REVERSAL_REQUIRED` | Não acontece: "Devolver" só aparece para saída por contagem ou descarte |
| `VALIDATION_PENDINGS` com pote irregular | A gaveta de pendências abre no pote |
| `INVALID_PASSWORD` na validação, com estorno da leitura registrado | "Senha incorreta." no diálogo de validar; nada gravado |
| `SURPLUS_WITHOUT_COST` com "Entrada na sobra" | A do servidor; conflita com a D6 (R1 item 11b), sem decisão |
| `CYCLE_NOT_CLOSED` | "Este ciclo ficou incompleto. Conte os insumos que faltaram no fechamento." com o link para o fechamento |

## 12. Especificação técnica

- **Corpo da validação:** `unread_labels` leva a classificação escolhida pelo validador para cada etiqueta não encontrada (a tela não preenche nenhuma sozinha, Q4C); `irregular_pots` leva os potes aceitos com motivo e `reissue_label`; `discards` (motivo e justificativa das descartadas), `read_reversals` (estornos registrados) e `password`, digitada no diálogo de validar só quando há estorno (R4); como vai a "Manter o estoque atual" (D3) era pendente de decisão.
- **"Validar":** desabilitado enquanto houver pendência obrigatória sem resolução, incluindo `pot_irregular` e etiqueta não encontrada sem classificação (Q4C); os sem medição no fechamento nunca bloqueiam.
- **Estorno registrado (D5):** guardado só no estado da tela, como as outras resoluções (19 D3); não sobrevive a recarregar a página (risco aceito; pendente se isso muda, R1 item 10c). A senha digitada no diálogo de validar não é guardada fora dele (R4); o modal D06c-3b não pede senha.
- **Estorno da perda:** o botão navega pelo nome da rota do detalhe do lote (feature `production`), sem importar código de outra feature.
- **Período do CMV:** os atalhos calculam as datas no frontend; o fim nunca passa de hoje.

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | ~~O estorno da etiqueta achada abre o detalhe do lote, não um diálogo na conferência~~ **Revista pela D5 da Revisão 8 (R1):** o estorno da **leitura** é um modal na conferência (D06c-3b) que registra a decisão, lançada na validação; o da **perda** continua no detalhe do lote | Uma feature não importa a outra: o modal chama só a validação do `stock-count`, e a perda segue na tela da Production 23 |
| D2 | Ciclo incompleto como aviso, sem número | 146 |
| D3 | A nota do custo médio só aparece em ciclo com parcial | ADR-003 §8 (1): explicar onde o efeito pode acontecer |

## 14. Ajustes em outras specs

Notas de planejamento já aplicadas em 2026-12-06 nas specs concluídas abaixo ("substituição planejada"); ao concluir esta spec, cada uma recebe a nota de revisão final (skill `doc`): **Stock-Count 19, 20, 21 e 24**: "conferência com etiquetas não lidas classificadas, pote irregular e etiqueta achada pelo estorno; resultado do fechamento com a tardia; relatório com 'CMV do ciclo' e sem vendas; CMV por ciclo no lugar do CMV por período (32; decisões 142 a 148 e 153 a 155)". As R6 da 19 e da 20 (2026-12-06) já registram a Revisão 8 do acordo e o grupo 3; a nota final cita também o que foi decidido nas pendências da R1.

## 15. Critérios de aceite

- [ ] Tipo da contagem visível e filtrável, com "Fecha o ciclo" e "Parcial · não fecha"; fechamento já aberto é avisado. **A fonte do chip é pendente de decisão e de aprovação de contrato** (Revisão 1, itens 9, 10b e 11c).
- [ ] A Visão Geral mostra o aviso "a última contagem completa foi há {n} dias" e a coluna Data com uma data só e o rótulo da situação.
- [ ] A conferência mostra os três blocos novos; pote irregular e etiqueta não encontrada sem classificação bloqueiam; os sem medição não. "Descartada" exige motivo e justificativa de 10 caracteres, sem PIN.
- [ ] Só a diferença positiva aparece como pendência, com "Entrada na sobra" e "Manter o estoque atual" no card; nenhuma pendência abre Movimentações; sem coluna Causa na Conferência e no Resultado; "Estoque atual" nas telas da rodada 5.
- [ ] A etiqueta usada achada diz como saiu; o estorno da leitura fica registrado na pendência e vai na validação, com a senha digitada ali (D5; Revisão 4), e "Devolver pela contagem" **pendente de decisão** (conflito da Revisão 1, item 11a).
- [ ] Progresso e Medição seguem o 2A; o estoquista lê só pela câmera, com o texto do QR danificado (texto final pendente, item 11d).
- [ ] O resultado do fechamento incompleto cria a tardia.
- [ ] A página de CMV lista só ciclos fechados, com "Revisado em" e a nota do custo médio; não há dia a dia, selo nem vendas.
- [ ] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes; verificação no navegador com a skill `verify` ao fim da série (fluxos da §12.1 a §12.3 do planejamento do CMV).

## 16. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `ExecutionsTable.test.ts` | Linhas de fechamento, parcial e tardia | "Fecha o ciclo", "Parcial · não fecha" e "Tardia de CT-NNNN"; data única com o rótulo da situação |
| 02 | `AdHocView.test.ts` | "Todos os insumos"; seleção por grupos com prévia `closing = true`; `CLOSING_ALREADY_OPEN` | Aviso do fechamento nos dois; erro com link |
| 03 | `ReviewView.test.ts` | Pendências com os três blocos | Blocos visíveis; escolhas das não encontradas vazias, com a dica; "Validar" desabilitado até classificar todas |
| 04 | `ValidateDialog.test.ts` | Classificar as não encontradas (uma "Descartada" diferente da dica) e aceitar um pote | Corpo com `unread_labels` (todas) e `irregular_pots`; os campos da "Descartada" (`discards`) no corpo aprovado pelo backend |
| 04a | `ReviewPendings.test.ts` | "Descartada" sem motivo; com justificativa de 9 caracteres | Não resolve; sem pedido de PIN |
| 04b | `ReviewPendings.test.ts` | Diferença positiva: "Entrada na sobra"; "Manter o estoque atual"; diferença negativa | Resolvida no card, sem abrir Movimentações; "Manter" sem justificativa; a negativa não aparece |
| 05 | `ReviewView.test.ts` | Pote irregular sem resolver | "Validar" desabilitado |
| 06 | `ReviewDialogs.test.ts` | Etiqueta lida achada; registrar o estorno; recarregar | Modal D06c-3b sem senha; pendência resolvida com "Desfazer"; `read_reversals` no corpo, e `password` só na validação, digitada no diálogo de validar (Revisão 4; `ValidateDialog.test.ts` e `ReviewView.test.ts`); "Senha incorreta." sem gravar nada; depois de recarregar, a pendência volta (risco aceito) |
| 07 | `ReviewDialogs.test.ts` | Etiqueta descartada achada | **Pendente de decisão** (conflito da Revisão 1, item 11a): "Devolver pela contagem" e "Justificar" pela 155, ou só "Justificar" pelo F04n |
| 07a | `ReviewView.test.ts`, `ResultView.test.ts` | Tabelas da conferência e do resultado | Sem coluna Causa; "Estoque atual" |
| 07b | `StockCountView.test.ts` | `last_complete_count_at` de 8 dias atrás | "O ciclo da semana ainda não fechou: a última contagem completa foi há 8 dias" |
| 07c | `ExecutionProgressView.test.ts` | Progresso com 0 e com 2 excluídos; categoria pendente | Dois contadores, "Excluídos" só com 2; "Continuar em {categoria}" leva à próxima pendente; cartão sem botão, com "FALTAM {n}" |
| 07d | `MeasureItemCard.test.ts` | Semi com 6 de 8 etiquetas lidas, uma já usada; pote | Resumo "6 de 8 etiquetas lidas · faltam 2"; só a já usada como chip; pote como linha de peso; sem "Salvo às" |
| 07e | `CountLabelReadingDialog.test.ts` | Estoquista | O texto do QR danificado (texto final pendente, Revisão 1, item 11d). Os modos por papel são o caso 03 da Inventory 42 |
| 08 | `ResultView.test.ts` | Fechamento com 2 sem medição | "Faltam 2 insumos"; diálogo cria a tardia |
| 09 | `PeriodCmvView.test.ts` | Dois ciclos fechados, um com parcial e um revisado | Soma no cartão; nota do custo médio no primeiro; "Revisado em" no segundo |
| 10 | `PeriodCmvView.test.ts` | Um ciclo incompleto | Aviso sem valor |
| 11 | `PeriodCmvView.test.ts` | Sem ciclos | Texto de vazio |
| 12 | `CycleDetailView.test.ts` | Insumo com sobra | Alerta "Sobra"; totais iguais ao ciclo |
| 13 | `CountReportView.test.ts` | `cycle_status` de cada tipo | Mensagens de §10.7; sem colunas de vendas |
