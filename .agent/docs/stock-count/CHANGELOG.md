# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-07: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-07 — Stock-Count 33 Contrato público da contagem para o painel (por ciclo fechado)
**Módulos afetados:** stock-count (contrato); dashboard (consumidor, Dashboard 01 a 06 e 13); sales (Sales 22 usa `sales_window_of`)
### Adicionado
- `public.py` deixa de ser vazio: `get_recent_cycles` (`CycleSummary`: o `CycleOut` das rotas do CMV, as compras e os saldos iniciais separados), `get_closings` (`ClosingRef`: completo ou não, quantos insumos faltam, estornado), `get_count_report`, `get_count_pendings` (`CountPendings`) e `sales_window_of`, mais os schemas do ciclo e do relatório e `SALES_COMPARISON_ENABLED`.
- `ItemCycle.purchases` e `Cycle.purchases_value` em `build_cycles`; o estorno de uma compra entra no ciclo em que caiu.
- `RECENT_CYCLES_MAX = 50`.
### Alterado
- `_revenue` lê a janela de vendas por `sales_window_of`; o resultado e o corpo das rotas `GET /stock-count/cmv` e `/cmv/cycles/{id}` não mudam.
### Removido
- O contrato de 05/12 (`get_period_cmv`, `get_recent_counts`, `closing_day.py`) já saiu no merge da CAL. A coluna `closing_day` segue no banco, sem uso.

## 2026-12-07 — Recontagem em lote na conferência (backend + frontend)
**Módulos afetados:** stock-count (backend e frontend)
### Adicionado
- **API:** `POST /stock-count/executions/{id}/recount` (admin). Corpo: `items[{item_id, version}]`, `reason` (uma vez para todos) e `responsible_id` opcional. Tudo ou nada: versão desatualizada, item excluído ou sem rodada enviada recusa o lote inteiro (`ITEM_VERSION_CONFLICT`, `RECOUNT_NOT_ALLOWED`, `ITEM_NOT_FOUND`). Cada item abre uma rodada RECOUNT e gera o evento `recount_requested`; o responsável é trocado uma só vez; a contagem volta para `in_progress` num commit só. `POST /items/{item_id}/recount` segue valendo.
- **Conferência:** "Recontagem" (cartão da gaveta, menu da linha, gaveta do item) só **marca** o item, com o selo "Recontagem marcada" e a ação "Tirar da recontagem". As pendências do item marcado contam como resolvidas. Com itens marcados, a barra do rodapé troca "Validar e baixar" por "Pedir recontagem (N)", que abre `RecountBatchDialog`: tabela dos itens (estoque atual, físico, diferença, tirar da lista), um motivo e o responsável. A validação fica bloqueada enquanto houver marca; depois do pedido a contagem volta ao responsável, que mede só os itens marcados e envia de novo.

## 2026-12-07 — Visão Geral: atribuir e cancelar na linha, nome da contagem como link; "Ler etiquetas" olha a contagem inteira (frontend)
**Módulos afetados:** stock-count (frontend)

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

