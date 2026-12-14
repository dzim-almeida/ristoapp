# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-07: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-14 — Responsivo no celular: tabelas do CMV, medição, histórico e celular deitado (frontend)
**Módulos afetados:** stock-count (frontend)
Origem: varredura das telas em 390, 360 e 320 px e em paisagem (667 px) com o backend e os dados dos seeds. Nenhuma tela estourava a largura da página; os defeitos estavam em tabelas com rolagem lateral e em componentes apertados.
### Corrigido
- **Tabelas do CMV no celular (< 640 px):** `CycleItemsTable` (o ciclo, com o CMV fora da tela), `ReportConsumptionTable` ("% do CMV" cortado, valores em duas linhas) e `CyclesTable` ("Situação" cortada, período em cinco linhas) viram cartões, no padrão do módulo (`usePhone`, `BaseTable` com `stacked` e o slot `card`). Os `data-part` da tabela se mantêm nos cartões. O cartão do ciclo fecha com o "Total do ciclo".
- **Medição:** as três abas dividem a largura do celular (`block` e `wrap` do `BaseSegmentedControl`), em vez de rolar de lado e esconder "Contados". A linha de medição quebra em duas (quantidade, depois unidade e lixeira) onde não cabe em uma, e o campo "Quantidade" deixa de ficar com 96 px e o placeholder cortado.
- **Progresso:** o botão "Mostrar histórico" sai de ao lado do título (que quebrava em três linhas) e vai para baixo do cabeçalho do cartão.
- **Celular deitado (640 a 767 px):** a Visão Geral perdia as colunas finais, e o menu ⋮ da linha ficava fora da tela. Abaixo de 1024 px a "Composição" desce para baixo da origem (`useTablet`), a coluna de ações encolhe para o botão, e abaixo de 768 px o recuo das células é de 8 px (`px-2!`). A tabela de resultado ganha o mesmo recuo e perde a rolagem de 6 a 16 px que tinha só por causa dele.
- **Filtros (640 a 767 px):** o `FiltersPanel` abre o painel "Filtros" abaixo de 768 px (novo `useCompact`), e não de 640. Entre 640 e 767 px a barra empilhava os quatro filtros um por linha. O `BaseFilterBar` (compartilhado) não mudou.
### Pendente
- **A 1024 px (tablet deitado, menu lateral aberto)** a Visão Geral, o resultado e a conferência ainda rolam de lado (702 px de área para 857 a 1002 px de tabela). Já era assim e não é de celular; não foi tratado.
- **Menores, não pedidos:** placeholders cortados nas buscas ("Buscar por cód…"), "Contagem Estela…" na ficha da medição, o banner "Você não é o responsável" apertado, o ⋮ solto à esquerda de "Editar rotina" e links de código com 17 a 24 px de altura.
- O gráfico "CMV fechado por ciclo" rola de lado no celular (8 barras em 266 px); é rolagem proposital e ficou como está.
### Verificado
- Vitest inteiro (373 arquivos, 2619 testes), `vue-tsc -p tsconfig.app.json` e lint sem achados. No navegador (Chromium emulado): 390, 360, 320, 640, 667 e 768 px sem rolagem lateral além do gráfico.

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

