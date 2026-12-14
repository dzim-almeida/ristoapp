# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-07: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-14 — Stock-Count 38: contagem completa dividida pelos grupos de insumo (backend)
**Módulos afetados:** stock-count (backend + migração `da9b1aaa41cd`), inventory (leitura pública). Sem rota ou campo novo.
### Alterado
- A contagem completa (avulsa e da rotina "Todos os insumos") congela um grupo por grupo de insumo que conta no CMV e tem insumo contável, por nome: a tela mostra um cartão por grupo com o progresso, em vez do cartão único. Contagens já criadas ficam em lista única. A prévia da completa lista os grupos.
### Adicionado
- `stock_count_execution_groups.inventory_group_id` (sem FK; `group_id` passa a anulável; CHECK `one_source`). O downgrade apaga os grupos congelados das contagens completas (os insumos ficam).
- Inventory: `get_item_groups` e `ItemGroupRef` no `public.py`.

## 2026-12-14 — Stock-Count 37: contagem completa ou parcial (frontend)
**Módulos afetados:** stock-count (frontend). Sem mudança de API.
### Alterado
- Contagem avulsa: "O que contar" abre com os cartões **Completa** e **Parcial** (os da ficha técnica). A Completa mostra o aviso "Entram só os grupos que contam no CMV", com o total e o link "Ver grupos de insumo"; a Parcial traz as abas Insumos, Categorias e Grupos (volta à última aba usada). O resumo da completa diz "N insumos do CMV".
- Rotina: o controle "Todos os insumos" · "Grupos" vira os mesmos cartões; a Parcial segue por grupos de contagem.
- "Todos os insumos" vira "Completa" na tabela de rotinas, no cabeçalho da rotina e no da execução.
### Adicionado
- `COUNT_NO_CMV_GROUPS`: a prévia da avulsa mostra o aviso e desliga "Iniciar contagem" e "Salvar rascunho"; a criação e o início da ocorrência mostram a mensagem; a prévia da rotina com 0 mostra o aviso (a rotina ainda salva). Novo texto de `SELECTION_EMPTY` na completa.
- `CountKindCards` e `CompleteCountNotice`.

## 2026-12-13 — Stock-Count 36 (fechamento e CMV pela opção): fechamento e CMV pelos grupos que contam no CMV (backend)
**Módulos afetados:** stock-count (backend). Sem rota, campo ou erro novo; mudam valores de campos existentes.
### Alterado
- Uma contagem fecha o ciclo quando cobre os insumos dos grupos marcados (`covers_cmv`, antes `covers_all`); sem insumo CMV nada fecha. A prévia (`closing`) e o `kind` seguem a regra.
- O fechamento grava em `stock_count_closing_items` só os insumos da contagem que são CMV na validação; a completude (`complete`/`partial`, "faltam N") e `missing_at_closing` seguem o mesmo conjunto, lido uma vez por validação.
- O CMV de cada ciclo (`GET /cmv`, `/cmv/cycles/{id}`, relatório da contagem) soma só os insumos que o fechamento do fim exigiu; mudar a opção ou o grupo do insumo não muda ciclo fechado. Fechamentos antigos mantêm o CMV (exigiram todos os contáveis).
### Mantido
- Insumo fora do CMV contado num fechamento é medido e baixado do estoque normalmente; aparece no relatório da contagem, não no cartão do ciclo.

## 2026-12-13 — Stock-Count 35 (contagem completa pelos grupos CMV): contagem completa pelos grupos que contam no CMV (backend)
**Módulos afetados:** stock-count (backend). Sem rota ou campo novo.
### Alterado
- `scope="all"` e a rotina "Todos os insumos" (`all_items`) trazem só os insumos contáveis (ativos, e inativos com saldo) dos grupos do inventory que contam no CMV, em lista única, na ordem de categoria e nome. Com todos os grupos marcados (o padrão) nada muda.
- `composition.cmv_item_ids` para a Stock-Count 36 (da mesma série).
### Adicionado
- Erro `422 COUNT_NO_CMV_GROUPS` na prévia e na criação da avulsa e ao iniciar a ocorrência; a prévia da rotina com `all_items` mostra `unique_item_count=0`. A contagem aberta mantém a composição congelada.
- Numerada 35 e 36 (a 33 e a 34 são as specs do estoque do ciclo e dos anéis, do mesmo dia).

## 2026-12-13 — Stock-Count 34: cartão "CMV do ciclo" com os anéis (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- O cartão "CMV do ciclo" do relatório da contagem segue o G01i-1 novo (`2064:1373`): a equação saldo inicial + compras − saldo final = CMV total, o anel do estoque do ciclo (com as compras listradas) e o anel da composição do CMV. Todos os valores vêm da API (Stock-Count 33).
- `WeekCmvCascade` dá lugar a `CycleCmvCard` e `CmvRing`.
### Removido
- A cascata, a barra "Valor de estoque", a legenda Aumenta/Reduz, a linha-ponte "Soma dos insumos…" do "Consumo por insumo" e o `sumMoney`.
### Corrigido
- **Teste instável do frontend:** um caso de `ExecutionsTable.test.ts` falhava quando o arquivo rodava inteiro. O helper `menuOf` agora espera o menu fechado devolver o foco.

## 2026-12-13 — Stock-Count 33: estoque do ciclo e composição do CMV (backend)
**Módulos afetados:** stock-count (backend)
### Adicionado
- **API (aditivo):** o ciclo fechado (`CycleOut`) traz `stock_value` (saldo inicial + compras), `stock_cmv_percent` (CMV sobre o estoque do ciclo, uma casa, meia para cima; `null` sem estoque) e `composition` (`unexplained`, `production`, `adjustments`, `losses`, `others`, `surpluses`), com a soma, menos as sobras, igual ao `total`. Vale em `GET /stock-count/cmv`, no detalhe do ciclo e no `cycle` do relatório. Sem migração.

## 2026-12-13 — Spec do cartão "CMV do ciclo" com os anéis (docs)
**Módulos afetados:** nenhum código.
### Adicionado
- [Stock-Count 33](../../specs/stock-count/completed/SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) (backend) e [Stock-Count 34](../../specs/stock-count/completed/SPEC-34-FRONT-CYCLE-CMV-RINGS-STOCK-COUNT.md) (tela), aprovadas pelo usuário em 2026-12-13. A tela troca a barra e a cascata do cartão "CMV do ciclo" por dois anéis: o do estoque do ciclo e o da composição do CMV (frame G01i-1 novo, `2064:1373`).
- Contrato aditivo aprovado pelo usuário: o ciclo ganha `stock_value`, `stock_cmv_percent` e `composition`, porque todos os dados do cartão vêm do backend (Q1-B). As respostas Q2 a Q5 ficaram com a opção A e estão na §13 da Stock-Count 34.
### Alterado
- [Links do Figma](./figma/LINKS-CONTAGEM-E-ETIQUETA.md): o G01i-1 `2064:1373` substitui o `1867:7980`, que saiu do arquivo. Os textos que o usuário trocou na conversa ficam registrados ("CMV total", "Compras" e "Estoque final").

## 2026-12-13 — Sem tag de módulo no cabeçalho (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- "Módulo de auditoria e estoque" sai do cabeçalho da Visão Geral da contagem.

## 2026-12-10 — Documentação enxugada: arquivo, funcionamento unificado e status atualizado (docs)
**Módulos afetados:** nenhum código.
### Alterado
- Documentos superados e registros de verificação movidos para [`archive/`](./archive/), fora do índice: acordo e planejamento da baixa, o CMV por período antigo, ADR-001, verificações V1–V16 e C1–C11, progresso, coordenação da ADR-003, anexos e os links de Figma de rodadas antigas.
- `PLANEJAMENTO-CONTAGEM-E-ETIQUETA` virou [`COMO-FUNCIONA`](./COMO-FUNCIONA.md), o documento único de funcionamento. O CMV por ciclo (ADR-003) substitui o CMV por período da versão anterior (§5.6).
- README e SUMMARY reescritos com o estado atual: implementado, série dos ciclos de fechamento concluída e pendências listadas.
- Status "planejada" e "backlog" corrigido no índice das specs, no roteiro e na ADR-003 (specs 29 a 32 concluídas).
- `AGENT.md`: situação da tabela de módulos encurtada; o detalhe fica no SUMMARY de cada módulo.

## 2026-12-10 — Arquivos de código divididos (sem mudança de comportamento)
**Módulos afetados:** stock-count (backend e frontend)
### Alterado
- **Backend:** `database/repository.py` vira a pasta `repository/` (um arquivo por agregado), `database/model.py` vira `model/` e `services/executions.py` vira `executions/`; os `__init__.py` reexportam tudo, então os imports de fora não mudam. O `alembic check` não acusa operação e o DDL gerado é o mesmo.
- **Testes do backend:** `test_write_off_api`, `test_validation_api`, `test_routines_api` e `test_groups_api` viram pastas com um arquivo por cenário. Os auxiliares compartilhados estão em `write_off_helpers.py` e `routine_helpers.py`. A suíte coleta os mesmos 2793 testes.
- **Frontend:** `utils.ts` vira `utils/` e `service.ts` vira `service/` (um arquivo por assunto ou tela, com `index.ts`). A lógica da `ReviewView` vai para `useReviewPendings`, `usePendingDialogs` e `useReviewValidation`; `usePendings` e `usePendingsPreview` passam a fazer parte do `useReviewPendings`.
- **Apoio de teste do frontend:** `fixtures.ts` (dividido por tela), `test-utils.ts` e `test-screen.ts` saem da pasta de produção para `test-support/`. Os testes sem fonte de mesmo nome (`ResultParts`, `ReviewDialogs`, `useReviewActions` e outros) passam a ter um arquivo por componente, composable ou schema.

## 2026-12-10 — Ajustes da revisão antes do merge na `develop`
**Módulos afetados:** stock-count (backend e frontend), ferramentas do frontend
### Corrigido
- **Testes da Visão Geral:** `ExecutionsTable.test.ts` e `StockCountView.test.ts` voltam a passar. Eles ainda procuravam "Atribuir" e "Cancelar" como botões soltos na linha, que o `c05037c` levou para o menu de três pontos. Os testes agora abrem o menu, e o caso do estoquista confere que ele só cancela a contagem da qual é responsável.
- **Teste instável do backend:** `test_a_batch_recount_asks_every_item_at_once` (`test_validation_api.py`) falhava em cerca de metade das rodadas. O serviço devolve os itens do lote na ordem dos ids (a ordem das travas), e o teste esperava a ordem do pedido, com UUIDs aleatórios. O teste agora compara sem depender da ordem. O contrato não mudou.
- **Build:** `vue-router` travado em `~5.6.1` no `frontend/package.json`. A 5.7.0 (2026-12-10) tipa `router.options.history` sem `state`, e o `vue-tsc` dava 32 erros. O `package-lock.json` não é versionado, então o CI pegaria a versão nova.
- **CMV % do ciclo:** arredonda para cima a partir da metade (`ROUND_HALF_UP`), como os demais percentuais do módulo. Antes usava o arredondamento bancário do `Decimal`. O caminho segue desligado por `SALES_COMPARISON_ENABLED` (decisão 147).
### Alterado
- **`ExecutionRowMenu`:** o menu de três pontos da linha da contagem (atribuir, cancelar, ver resultado, ver relatório, corretiva e estorno) passa a ser um componente só, usado na tabela e no cartão do celular. Antes estava escrito duas vezes no `ExecutionsTable.vue`.
### Removido
- `ResolveSurplusDialog.vue`, `RecountDialog.vue` e `CauseSelect.vue`, que estavam sem uso (Stock-Count 32, Revisão 3), e a constante `CAUSE_LABELS`, que só o `CauseSelect` usava.
- `# noqa: F401` desnecessário em `backend/src/modules/stock_count/errors.py`.
### Docs
- `SUMMARY.md`, README do frontend da feature e `AGENT.md` §1: a Contagem escreve no livro-razão desde a série da baixa, e a série ADR-003 está implementada.

## 2026-12-07 — CMV por período: gráfico de barras por ciclo (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- **G03b:** `CmvCyclesChart` na tela "CMV por período", entre os cartões e a tabela: uma barra por ciclo fechado, do mais antigo para o mais novo, com o valor acima, o intervalo de dias embaixo e o eixo em R$ com teto redondo. Mostra no máximo os **8 últimos** ciclos (a tabela traz todos). Sem biblioteca, em HTML e CSS; no celular a área das barras rola na horizontal. O seletor de período do frame **não** foi restaurado, por decisão do usuário: a janela segue fixa em 365 dias.

## 2026-12-07 — Recontagem em lote na conferência (backend + frontend)
**Módulos afetados:** stock-count (backend e frontend)
### Adicionado
- **API:** `POST /stock-count/executions/{id}/recount` (admin). Corpo: `items[{item_id, version}]`, `reason` (uma vez para todos) e `responsible_id` opcional. Tudo ou nada: versão desatualizada, item excluído ou sem rodada enviada recusa o lote inteiro (`ITEM_VERSION_CONFLICT`, `RECOUNT_NOT_ALLOWED`, `ITEM_NOT_FOUND`). Cada item abre uma rodada RECOUNT e gera o evento `recount_requested`; o responsável é trocado uma só vez; a contagem volta para `in_progress` num commit só. `POST /items/{item_id}/recount` segue valendo.
- **Conferência:** "Recontagem" (cartão da gaveta, menu da linha, gaveta do item) só **marca** o item, com o selo "Recontagem marcada" e a ação "Tirar da recontagem". As pendências do item marcado contam como resolvidas. Com itens marcados, a barra do rodapé troca "Validar e baixar" por "Pedir recontagem (N)", que abre `RecountBatchDialog`: tabela dos itens (estoque atual, físico, diferença, tirar da lista), um motivo e o responsável. A validação fica bloqueada enquanto houver marca; depois do pedido a contagem volta ao responsável, que mede só os itens marcados e envia de novo.

## 2026-12-07 — Visão Geral: atribuir e cancelar na linha, nome da contagem como link; "Ler etiquetas" olha a contagem inteira (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- **Tabela de contagens:** toda contagem aberta (rascunho, em andamento, aguardando validação) tem "Atribuir contagem" (só o admin) e "Cancelar contagem" (admin, ou o estoquista na própria contagem) no menu de três pontos da linha e do cartão do celular, sem entrar nela. Os diálogos abrem na própria Visão Geral e a tela fica onde está, com os filtros (`useCancelExecution({ redirect: false })`). Contagem concluída ou cancelada continua sem esses botões.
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
**Módulos afetados:** nenhum código. Relatório: [`VERIFICACAO-C8.md`](./archive/VERIFICACAO-C8.md)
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

