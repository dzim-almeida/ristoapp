# Auditoria Figma x frontend — série "contagem e etiqueta"

> **Arquivado em 2026-12-10.** Auditoria de uma rodada já encerrada. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../../SUMMARY.md); decisões: [SUMMARY.md](../../SUMMARY.md).

Branch `feat/count-and-label`, HEAD `f3d3cdf`. Figma `uQ1EIUdvEy6pG1Uu570cXb`, página `1504:1190`. Método: captura (`get_screenshot`) ou metadados de cada frame, comparados com a leitura do código Vue. Sem navegador. Desvios já aceitos em notas de revisão das specs ou no commit `50c6274` aparecem como "já registrado" e não contam nos totais.

Gravidade: **alta** = muda significado/fluxo ou expõe dado proibido; **média** = texto/elemento visível diferente; **baixa** = detalhe visual.

---

## A · Ler etiqueta no aparelho (A02–A14)

Frames: A03 `1506:1348`, A04 `1506:1489`, A06 `1506:1764`, A07 `1506:1803`, A09 `1506:2109`, A10 `1505:1410`, A12 `1506:2196`, A13 `1506:2061`, A14 `1506:2004` (A02, A05, A08, A11 não capturados; os textos estão no §3.1 da Operational 10).

Código: `frontend/src/features/inventory/device/DeviceLabelReadingDialog.vue`, `DeviceReadList.vue`, `DeviceLabelResult.vue`; painéis `frontend/src/features/inventory/components/LabelCodeLookup.vue`, `LabelReturnPanel.vue`, `LabelWholeLotPanel.vue`, `LabelLeftoverPanel.vue`, `LabelDiscardPanel.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| A-1 | Disposição da etapa 1 | A03/A04: duas colunas: leitor (ou "Digitar código") à esquerda, "Lidas agora · n" à direita | Uma coluna: leitor, aviso e lista empilhados (`DeviceLabelReadingDialog.vue:180-232`) | baixa |
| A-2 | Painéis (já usada, lote inteiro, sobra, descarte) substituem a tela | A06, A07, A09, A14: só o painel, sem a lista; título e descrição do diálogo mudam ("Esta etiqueta já foi usada.", "Etiqueta do lote inteiro.", "Etiquetar sobra", "Descartar lote") | A lista "Lidas agora" continua embaixo de todos os painéis (`DeviceLabelReadingDialog.vue:232`, fora do `v-if` do painel); o cabeçalho do diálogo fica "Ler etiqueta / Leia tudo o que vai usar…" e o painel repete título dentro do corpo (`header`, `:87-101`) | média |
| A-3 | Código do lote nas linhas da lista | A03: cada linha traz o código do lote/OP em vermelho mono ao lado do selo ("OP-2026-084") | `DeviceReadList.vue:62-76` mostra selo, "{item} · Porção n de m" e o detalhe, sem o código do lote | média |
| A-4 | Selo "Recusada" | A03: selo claro com contorno (danger soft) e ícone `CircleX` | `tone: 'danger-solid'` sem ícone (`DeviceReadList.vue:47`) | baixa |
| A-5 | Botão do lote inteiro | A07: "Incluir · tirar 1,2 kg" | "Incluir 1,2 kg" (`LabelWholeLotPanel.vue:46`) | baixa |
| A-6 | Botão da devolução no aparelho | A06: "Devolver ao estoque" (ícone `Undo2`) | "Incluir a devolução" (`LabelReturnPanel.vue:85`). A spec (§3.1, Rev. 3 da Inventory 32) manda "Incluir" no lugar de gravar; o frame aprovado não | média (divergência frame × spec, a confirmar) |
| A-7 | Aviso da sobra | A09: "… uma vez por leitura. Ela é impressa depois do PIN." | Sem a segunda frase (`LabelLeftoverPanel.vue:50-52`) | baixa |
| A-8 | Descarte do lote vencido | A14: linha "Sai como perda · 3 de 10 porções de 0,5 kg"; etapa "Revisão"; aviso "Esta ação não pode ser desfeita. Quem confirmar fica registrado como autor do descarte."; botão "Continuar" | Sem "Sai como perda"; etapa "Leitura"; aviso do aparelho "…não entra na lista: o PIN de quem descarta é pedido agora."; botão "Descartar lote" (`LabelDiscardPanel.vue:27-43`, `DeviceLabelReadingDialog.vue:135,159`) | média |
| A-9 | Ícone do cabeçalho na etapa 2 | A10: cadeado (`Lock`) | Sempre `ScanLine` (`DeviceLabelReadingDialog.vue:149`) | baixa |
| A-10 | Cabeçalho depois do PIN com sobra | A12: título "Etiqueta da sobra", descrição "{item} · {lote}" | Título do diálogo "Etiquetas gravadas" / "Nada mais precisa do PIN.", e "Etiqueta da sobra" como `h3` no corpo (`DeviceLabelReadingDialog.vue:97-99`, `DeviceLabelResult.vue:120-127`) | média |
| A-11 | Devolvida de OP concluída | A13: cabeçalho "Ler etiqueta / Gravado no nome de {nome}."; ícone grande e título "Porção 3 devolvida ao estoque"; "Ela estava na {OP} ({ficha})…"; aviso azul (info) | Cabeçalho "Etiquetas gravadas"; alerta verde "Gravado no nome de…" com o resumo; sem o título "Porção n devolvida ao estoque"; frase começa por "{Porção n de m} estava na…" e usa `corrected_lot.item_name`; aviso em `warning` (âmbar) (`DeviceLabelResult.vue:106-117`) | média |
| A-12 | Ordem dos rodapés | A03: "Cancelar" à esquerda, dica do som ao centro, "Continuar" à direita; A10: "Voltar" à esquerda, "As leituras da etapa 1 são preservadas." à direita | Dica primeiro (`sm:order-first`) e "Cancelar" ao lado de "Continuar"; na etapa 2, texto à esquerda e "Voltar" à direita (`:258-283`) | baixa |
| A-13 | Barra de etapas | A03: duas barras que ocupam a largura, "Etapa 1 de 2" à direita, "✓ Leitura" em verde na etapa 2 | Barras curtas de 32 px antes de cada rótulo, sem o ✓ (`:160-170`) | baixa |

## A01 · Menu do aparelho e Visão Geral de Produção (`1505:1191`)

Código: `frontend/src/features/production/views/ProductionView.vue:131-166`, `components/OrdersSummaryCards.vue`, `components/ProductionTabs.vue`, `components/OrdersTable.vue:44-51`; menu em `features/*/route.ts` (`meta.nav`).

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| A01-1 | Cartões do aparelho | Três: Ordens pendentes, Concluídas hoje, Ordens canceladas | Quatro do M01 (Ordens pendentes, Concluídas hoje, Vencem em 24 h, Vencidos com saldo). A Operational 10 §3.2 manda manter "os de hoje", mas o M01 os trocou para todos | baixa (a spec já descarta o terceiro cartão do A01; seguir o M01 parece intencional — confirmar) |
| A01-2 | Sobretítulo e abas | Só título e subtítulo; sem abas (Lotes e Validade é item do menu) | Sobretítulo "Módulo de produção" e abas "Visão Geral / Lotes e Validade" também no aparelho (`ProductionView.vue:135-138,169`) | baixa |
| A01-3 | Colunas da tabela | CÓDIGO OP, FICHA TÉCNICA, PREVISTO, SITUAÇÃO, RESPONSÁVEL, ⋮ | "Código / Data", "Ficha técnica", "Previsto", "Rendido", "Status", "Responsável", ⋮ (`OrdersTable.vue:44-51`, tabela anterior à série) | baixa |

Conferido sem achado: botões "Declarar perda" (secundário), "Nova Produção" (secundário) e "Ler etiqueta" (primário, por último) e o subtítulo do aparelho.

## B03–B08 · Declarar perda (aparelho e app)

Frames: B03 `1508:1810`, B06 `1508:2052`, B07 `1508:2164` (B04, B05 e B08 não capturados; textos conferidos pelo §3.1 da Operational 10).

Código: `frontend/src/features/movements/device/DeviceDeclaredLossDialog.vue`, `components/DeclaredLossFields.vue`, `components/DeclaredLossDialog.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| B-1 | Insumo escolhido e "Quando" | B03/B06: insumo como campo preenchido com ação "Trocar"; "Quando" como "Hoje, 03/12 às 14:20" com ação "Mudar" | Combobox de busca e campo com máscara `DD/MM/AAAA HH:MM` (`DeclaredLossFields.vue:2-35`) | já registrado (Transactions 20, Rev. 1 item 2, máscara; Operational 10 reaproveita os campos) |
| B-2 | Barra de etapas | Barras "Dados / Responsável e PIN / Etapa 1 de 2" | Texto simples "Dados · Etapa 1 de 2" (`DeviceDeclaredLossDialog.vue:225-227`) | baixa |
| B-3 | Rodapé de "Corrigir perda declarada" | B06: só "Cancelar a declaração" (contorno vermelho) e "Continuar" | Também "Cancelar" (secundário) entre os dois (`DeviceDeclaredLossDialog.vue:262-275`) | baixa |

Conferido sem achado: títulos e descrições ("A perda só explica a diferença…", "Corrigir perda declarada / Declarada por…"), as cinco causas, "Fica no seu nome ({nome})…" no app (B07), "Os dados da etapa 1 são preservados.".

## B09–B11 · Movimentações do aparelho e Minhas movimentações

Frames: B09 `1508:2329`, B11 `1508:2668` (B10 não capturado).

Código: `frontend/src/features/movements/device/DeviceMovementsView.vue`, `components/MyMovementsTable.vue`, `components/MyMovementBadge.vue`, `views/MyMovementsView.vue`, `constants.ts:234-241`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| B-4 | Agrupamento por dia (B11) | Um único cartão com "Hoje, 03/12" e "Ontem, 02/12" como faixas dentro dele | Um cartão (tabela) por dia, com o título do dia fora (`MyMovementsTable.vue:24-35`) | baixa |
| B-5 | Rótulo do menu do cozinheiro (B11) | O menu lateral do B11 diz "Movimentações" (o N01 diz "Minhas movimentações") | "Minhas movimentações" (`movements/route.ts:32`), segue o N01 | sem achado (frames em conflito; o código segue o N01, que é posterior) |

Conferido sem achado: B09 título, subtítulo "O que a cozinha fez nas últimas 12 horas.", botões, chips "Todos" + cozinheiros, colunas Hora / O que foi feito / Item / Quantidade / Quem / ⋮, selos (Leitura, Perda declarada, Devolução, Sobra, Descarte, Produção concluída) e o rodapé ""Devolver" abre a leitura…". B11: colunas sem "Quem", "O que fiz", subtítulo dos 7 dias, sem saldo nem R$.

## C · Detalhe da OP, concluir e cancelar (C01–C11)

Frames: C02 `1511:2114`, C05 `1511:2598`, C08 `1511:2836`, C09 `1511:2910`, C10 `1511:3213` (C01, C03, C04, C06, C07, C11 não capturados; textos conferidos pelo §3 da Production 21).

Código: `frontend/src/features/production/views/OrderDetailView.vue:198-299`, `components/OrderHeader.vue`, `OrderItemsTable.vue`, `OrderLabelUses.vue`, `OrderLabelCheck.vue`, `OrderYieldCard.vue`, `OrderRecipeCard.vue`, `OrderShelfLifeCard.vue`, `OrderLotCard.vue`, `OrderCostCard.vue`, `CompleteOrderDialog.vue`, `CancelOrderForm.vue`, `CancelOrderDialog.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| C-1 | Cartão "Responsável" a mais | C02/C09/C10: quem abriu/concluiu só na linha sob o título ("Aberta hoje às 13:05 por Marcos Silva") | Além da linha, um `OperatorCard` "Quem encerrou a ordem, ou quem abriu enquanto ela está pendente" (`OrderDetailView.vue:240-243`) | baixa |
| C-2 | Cartões da OP concluída | C09 (admin): três cartões RENDIMENTO ("Previsto: 12 un"), LOTE ("6 de 6 porções de 2 un · vence …"), CUSTO DA FICHA ("R$ 74,40 / R$ 6,20 por un"); C10 (cozinheiro/aparelho): RENDIMENTO e LOTE | Rendimento + Ficha técnica + Validade, um cartão largo "Lote gerado" (Lote, Validade, Conservação, Saldo · etiquetas, "Imprimir etiquetas") e o cartão "Custos da produção" (Custo real, Custo teórico, Valor da perda) (`OrderDetailView.vue:233-247`) | média |
| C-3 | "Custo incompleto" | C09: aviso âmbar próprio, com o insumo ("Carne moída ainda não teve entrada com custo…") | Frase genérica dentro do cartão de custos (`OrderCostCard.vue:31`) | já registrado (Production 21, Rev. 4 item 1: `real_missing_cost` é booleano) |
| C-4 | Subtítulo e rodapé de "Insumos da receita" na OP concluída | C09: subtítulo "Estimado da ficha. O bruto não saiu do estoque: ele sai na contagem."; sem rodapé | Subtítulo "{n} insumos"; rodapé "Quantidades da ficha. O semi-preparado saiu do estoque na leitura da etiqueta." + "Ver lançamentos" (`OrderItemsTable.vue:93-94,172-183`) | média |
| C-5 | Colunas da OP concluída para cozinheiro/aparelho | C10: "Quantidade da receita" e "Etiquetas lidas" ("2 porções · 1 kg"; "Origem não informada") | "Estimado da ficha" e "Lido na OP" para todos (`OrderItemsTable.vue:50-55`) | baixa |
| C-6 | Leitura "etiqueta certa, ligada à correção" | C09: marca na linha da leitura certa | Não aparece | já registrado (Production 21, Rev. 4 item 2) |
| C-7 | Ordem no "Houve perda" | C08: Causa → Justificativa → aviso "O bruto da ficha vira perda declarada" | Causa → aviso → Justificativa (`CancelOrderForm.vue:89-110`) | baixa |

Conferido sem achado: C02 colunas (Insumo, Quantidade da receita, Usar primeiro, Etiquetas lidas), "Nenhuma ainda" âmbar, "Ler etiquetas", "Etiquetas lidas nesta OP" com Etiqueta / Quantidade / Quem leu / Hora / Ações, nota "A produção não reserva nem baixa nada…", "Cancelar produção" (contorno vermelho) e "Concluir produção"; C05 "Confira as etiquetas lidas", linhas com "Devolver", aviso do semi sem leitura com "Ler etiqueta", "Conferi, continuar"; C08 títulos dos dois cartões e as cinco causas; C09 selos "Concluída" + "Origem corrigida" e o aviso "{quem} devolveu a …". Visibilidade: custo só com `canSeeValues` = admin/estoquista fora do aparelho (`OrderDetailView.vue:41`), de acordo com a N02 (estoquista vê R$ fora de Perdas declaradas).

## D · Lotes e Validade e detalhe do lote (D01–D11)

Frames: D01 `1513:2259`, D02 `1513:2583`, D03 `1513:2950`, D05 `1513:3421` (D04, D06, D07, D08–D11 não capturados).

Código: `frontend/src/features/production/views/LotsView.vue`, `components/LotsTable.vue:35-48`, `LotsSummaryCards.vue`, `views/LotDetailView.vue`, `components/LotHeader.vue`, `LotSummaryCards.vue`, `LotInputsTable.vue`, `LotLabelsTable.vue`, `LotMovementsTable.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| D-1 | Selo "Usar primeiro" na lista de lotes | D01/D02: selo azul "Usar primeiro" sob a validade dos lotes que saem primeiro | Não existe na `LotsTable` (só a validade, a conservação e o rodapé "Ordenado por validade (PVPS)…") | média |
| D-2 | Subtítulo do aparelho/cozinheiro | D01: "O que vence primeiro e quantas porções restam. Descartar pede o PIN de quem executa." | "Lotes produzidos e o que vence primeiro. Descartar pede o PIN de quem executa." (`LotsView.vue:11`) | média |
| D-3 | Faixa dos vencidos | D01/D02: "1 lote vencido para descartar" / "Lote vencido não pode ser usado. O descarte lança a perda com o motivo "Validade vencida"." | "1 lote vencido ainda tem saldo" / "Lote vencido fica bloqueado para uso. Descarte para lançar a perda…" (`LotsView.vue:30-35`) | média |
| D-4 | Cabeçalho no aparelho | D01: só "Ler etiqueta" (primário), sem abas | "Ler etiqueta" (secundário) + "Nova Produção" (primário) e as abas "Visão Geral / Lotes e Validade" (`LotsView.vue:15-24`) | baixa |
| D-5 | Terceiro cartão no aparelho | D01: "VENCIDOS A DESCARTAR" | "Vencidos com saldo" para todos (`LotsSummaryCards.vue:31`) | baixa |
| D-6 | Saldo do admin na lista | D02: "1,5 kg / 3 de 10 porções" | Só o kg | já registrado (Production 21, Rev. 4 item 4) |
| D-7 | Coluna "Responsável" no admin | D02 não tem | Tem | já registrado (Rev. 5 item 7, R15) |
| D-8 | Cartões do detalhe do lote | D03: PORÇÕES, VALIDADE, CONSERVAÇÃO; D05: SALDO ATUAL, VALIDADE, CONSERVAÇÃO, CUSTO DA FICHA | Quarto cartão "Porcionamento" (ex.: "10 × 0,5 kg / 10 etiquetas") para todos; sem CUSTO DA FICHA (`LotSummaryCards.vue:62-66`) | baixa (custo: já registrado, Rev. 4 item 5) |
| D-9 | Subtítulo das etiquetas no aparelho/cozinheiro | D03: "Uma por porção. A reimpressão usa as datas gravadas no lote." | "Uma por porção, com quem leu por último." para todos (`LotLabelsTable.vue:69`), e no aparelho sem "Última leitura" | baixa (sem a coluna: já registrado, Rev. 4 item 6) |
| D-10 | Capitalização de botões | "Imprimir etiquetas", "Imprimir todas" | "Imprimir Etiquetas", "Imprimir Todas" (`LotHeader.vue:67`, `LotLabelsTable.vue:73`) | baixa |

Conferido sem achado: D01 coluna "Porções" com barra e sem "Responsável" (cozinheiro/aparelho), cozinheiro sem kg nem R$; D05 "Insumos da receita" com Lote de origem e "Sem lote"; colunas das etiquetas (Etiqueta, Quantidade, Situação, Última leitura, Ações) e o menu "Ler esta etiqueta / Devolver leitura / Reimprimir"; "Movimentações do lote" só para quem escreve (Rev. 5 item 5).

## E01 · Visão Geral de Contagem (`1527:2877`)

Código: `frontend/src/features/stock-count/views/StockCountView.vue`, `components/ExecutionsTable.vue:76-82`, `components/StatusBadge.vue`, `components/OverviewStatCards.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| E01-1 | Coluna "Composição" (R19) | Coluna COMPOSIÇÃO com selo "Completa" (verde, ✓) ou "Parcial" e "148 insumos · 62 etiquetas" / "faltam 136 insumos" | Não existe: colunas Código, Contagem / Origem, Responsável, Situação, Data (`ExecutionsTable.vue:76-82`); `completeness` só é lido na conferência/resultado | média (R19 cabe à Stock-Count 18, backend; nenhuma spec de tela da série cobre o E01) |
| E01-2 | Faixa da última contagem completa (R19) | Faixa âmbar "Última contagem completa há 8 dias" / "A próxima fecha o CMV da semana. Sem ela, o bruto continua no estoque e o CMV fica estimado." com "Ver CMV" | Não existe na Visão Geral de Contagem (há uma faixa parecida só no Estoque, `inventory/components/LastCountBanner.vue`); no lugar, o botão "CMV por período" no cabeçalho (Stock-Count 24 D1) | média |
| E01-3 | Linhas de apoio da situação e da data | "3 pendências", "6 de 12 insumos", "Estoque baixado"; "Enviada", "Iniciada", "Validada", "Corte · 22:40" | Não conferido em detalhe; `ExecutionsTable` não tem esses textos (grep sem resultado) | baixa |
| E01-4 | Botão "CMV por período" | Não está no E01 | Secundário no cabeçalho, só admin (`StockCountView.vue:155-162`) | sem achado (decisão D1 da Stock-Count 24) |

Conferido sem achado: selo "Estornada" ao lado de "Concluída" (`StatusBadge.vue:23-25`).

## E02b–E11 · Progresso, medição e leitura da contagem (Stock-Count 19)

Frames: E02b `1533:5046`, E05b `1533:4110`, E07b `1533:5346` (E03, E04, E06b, E08b, E09b, E10b, E11 não capturados).

Código: `frontend/src/features/stock-count/views/ExecutionProgressView.vue`, `components/ProgressSummary.vue`, `components/GroupProgressCard.vue`, `components/ExecutionHeaderCard.vue`, `views/MeasureView.vue`, `components/MeasureItemCard.vue`, `components/ItemLabelsBlock.vue`, `components/CountLabelReadingDialog.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| E-1 | Nome da seção dos cartões | E02b: "Categorias" / "Abra uma categoria para medir os insumos. "Ler etiquetas" vale para a contagem inteira."; E05b: "PROGRESSO DA CATEGORIA", "9 itens nesta categoria" | "Grupos" / "Abra um grupo para medir…" (`ExecutionProgressView.vue:261-262`); "itens neste grupo" (`MeasureView.vue:293`) — os cartões são grupos de contagem, nome de antes da série | média (frame × vocabulário do módulo; confirmar qual vale) |
| E-2 | ORIGEM da rotina de todos | E02b/F01b/F07/F11: "Rotina semanal / Todos os insumos" | "Prevista {dia}" (`ExecutionHeaderCard.vue:37`, `ReviewHeaderCards.vue:33`); a execução não lê `all_items` da rotina | média |
| E-3 | Etiquetas no cartão de progresso da medição | E05b: "6 de 9 insumos · 28 etiquetas" | Só "{n} de {m} insumos" com barra (`MeasureView.vue:193-200`) | baixa |

Conferido sem achado: E02b "Ler etiquetas" (secundário) e "Enviar contagem", contadores Contados / Pendentes / Etiquetas lidas / Potes pesados / Excluídos, "Salvo automaticamente às", selos COMPLETO/PARCIAL e "Continuar"/"Revisar"; E05b aviso da contagem cega, "Sem lote (só se houver)", "Não há etiquetas", "Nenhuma etiqueta lida", chip "já usada" e o texto da geladeira, "Lote inteiro: ao ler a etiqueta…", "Pote lido e pesado", abas Todos/Pendentes/Contados; E07b título, descrição, "Cada leitura já conta. Nada sai do estoque aqui.", "Remover".

## F · Conferência, validação, resultado e estorno (Stock-Count 19 e 20)

Frames: F01b `1536:4546`, F07 `1528:4716`, F11 `1528:5674` (F02–F06, F08–F10, F12–F16 não capturados).

Código: `frontend/src/features/stock-count/views/ReviewView.vue`, `components/ReviewHeaderCards.vue`, `ReviewBanners.vue`, `ResultSummaryCards.vue`, `ReadOnlySummaryCards.vue`, `ResultTable.vue:73-85`, `views/ResultView.vue`, `components/ResultHeader.vue`, `EventTimeline.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| F-1 | Aviso de valores ao estoquista | F11: faixa azul com cadeado "Valores em R$ e custos aparecem só para o administrador." | Não existe; no rodapé da tabela, "Somente leitura. Dúvidas sobre algum item? Fale com o administrador." (`ResultView.vue:269-271`) | média |
| F-2 | Subtítulo do estoquista na contagem concluída | F11: "Validada por … O estoque foi baixado. Aqui você só consulta." | Sem "Aqui você só consulta." no concluído (`ResultHeader.vue:30-32`) | baixa |
| F-3 | Legenda do cartão LÍQUIDO | F01b/F07: "todos os itens têm custo" | "Faltas e sobras somadas" quando não há item sem custo (`ResultSummaryCards.vue:40`) | baixa |
| F-4 | Selos "{n} sem leitura" / "Devolvida e não achada" por insumo, "· {n} etiquetas" no insumo, R$ do semi no rodapé | F01b/F07/F11 | Omitidos | já registrado (Stock-Count 19, Rev. 3 item 1) |

Conferido sem achado: F01b subtítulo e "Validar e baixar" desabilitado, cartões RESPONSÁVEL / CORTE ("primeiro envio") / COMPOSIÇÃO / ORIGEM, faixas "{n} pendências para resolver / Sem resolver todas, não dá para validar." e "{n} avisos / Não impedem a validação." com "Ver detalhes", cartões ACURACIDADE / FALTAS / SOBRAS / LÍQUIDO, colunas (Insumos / Grupo, Esperado, Físico, Diferença, Valor est., Causa, Alertas); F07 "Validada por … O estoque foi baixado.", "Ver relatório" só admin, "Histórico da contagem / Trilha de tudo…"; F11 cartões do estoquista (Acuracidade, Com divergência, Contados, Excluídos) e tabela sem "Valor est." nem "Causa" (o valor some porque a API não manda `estimated_value`; causa por `show-cause="isAdmin"`).

## G01/G01f/G02 · Relatório da contagem (Stock-Count 21)

Frames: G01f `1554:5983` (base do G01 com o bloco escolhido); G01 `1539:4778`, G02 `1539:5410` e G06 `1539:7111` não capturados.

Código: `frontend/src/features/stock-count/views/CountReportView.vue`, `components/WeekCmvCascade.vue`, `ReportSummaryCards.vue`, `ReportRawTable.vue`, `ReportSemiTable.vue`, `ReportReturnsTable.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| G-1 | Legenda fixa de "Semi produzido" | G01f: "molho e base" é o dado de exemplo do frame (os semis produzidos na semana) | Texto fixo `caption: 'molho e base'` para qualquer empresa e semana (`WeekCmvCascade.vue:28`) | alta (mostra informação falsa: a legenda afirma quais semis foram produzidos) |
| G-2 | Legenda de "Descartes" | "1 lote vencido" | "descartes da semana" | já registrado (Stock-Count 21, Rev. 3 item 3) |
| G-3 | Cartões PERDA DECLARADA e SEM LEITURA | "R$ 34,00 / 3 declarações"; "R$ 9,00 / 1 pote" | "{n} insumos"; "{n} semi-preparados" sem R$ | já registrado (Rev. 3 item 2) |
| G-4 | Classes "Uso direto e sub-receita" e "Revenda" | Na tabela do bruto | Não existem | já registrado (Rev. 3 item 1) |
| G-5 | "Devoluções por pessoa" (Pessoa, Devoluções, Quantidade, Não encontradas na contagem) | G01f | "Devoluções não encontradas" (Pessoa, Insumo, Etiquetas, Quantidade) (`ReportReturnsTable.vue:18-30`) | já registrado (Rev. 1 D2) |

Conferido sem achado: "Só para o administrador", título, "Voltar para o resultado", "Ver CMV por período", cascata de cima para baixo com Soma/Subtrai, "Confere: …", selo "Exato", "{%} do faturamento", colunas do bruto (Saiu, Estimado OPs, Esperado vendas, Perda decl., Não explicado) e do semi (Lido, Sem leitura, Descartado, Estimado OPs, Esperado vendas, Não explicado), filtros "Todas as classes / Todas as faixas / Maior valor primeiro".

## G03–G06 · CMV por período (Stock-Count 24)

Frames: G03 `1539:6011` (G04, G05, G06 não capturados).

Código: `frontend/src/features/stock-count/views/PeriodCmvView.vue`, `components/CmvPeriodPicker.vue`, `CmvSummaryCards.vue`, `CmvDayChart.vue`, `CmvDaysTable.vue`, `CmvSealNotice.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| G-6 | Selos dos dias | G03: "Rateado" nos dias de uma semana Exata | Segue o Figma | já registrado (Stock-Count 24, Rev. 2 item 1 e Rev. 3) |
| G-7 | Gráfico em HTML/CSS e aviso de "Rateado" em tom neutro | — | — | já registrado (Rev. 2 itens 2 e 3) |

Conferido sem achado: título, "Quanto custou o que saiu do estoque. O dia vira às 4 h da manhã.", abas Dia/Semana/Quinzena/Mês/Datas livres, cartões CMV DO PERÍODO (selo e "As duas pontas são contagens completas."), DO FATURAMENTO, DIAS NÃO EXATOS, "CMV por dia" com "Dia conhecido"/"Rateado", "Dia a dia" com Dia / Dia conhecido / Rateado ou estimado / CMV do dia / Selo.

## H · Perdas declaradas em Movimentações (Transactions 20)

Frames: H01 `1540:5246`, H02 `1540:5675` (H03–H06 não capturados).

Código: `frontend/src/features/movements/components/DeclaredLossesTab.vue`, `DeclaredLossesSummaryCards.vue`, `DeclaredLossesTable.vue:41-48`, `DeclaredLossesFilters.vue`, `DeclaredLossDrawer.vue`, `DeclaredLossActionsMenu.vue`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|

Sem achados. Conferido: aviso "A perda declarada só explica a diferença da contagem. Ela não tira nada do estoque.", cartões NA SEMANA ABERTA / VALOR NA SEMANA (admin) ou "Insumos com perda" (estoquista) / CAUSA MAIS COMUM / MAIORES QUE A SAÍDA, filtros, colunas Data da perda / Insumo / Categoria / Quantidade / Valor est. (só admin) / Causa / Declarada por / Situação / ⋮; o estoquista não vê R$ na tabela, nos cartões nem na gaveta (`DeclaredLossDrawer.vue:43-48`), de acordo com H02 e N02.

## I01–I02 · Estoque (Inventory 32)

Frames: I01 `1557:6098`, I02 `1557:6527`.

Código: `frontend/src/features/inventory/views/InventoryView.vue`, `components/LastCountBanner.vue`, `InventorySummaryCards.vue`, `InventoryItemsTable.vue:54-61`, `views/ItemDetailView.vue`, `components/ItemSummaryCards.vue`, `CountedAgo.vue`, `utils.ts:115`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| I-1 | R$ para o estoquista no Estoque | J03 (quadro "Estoquista"): "O estoquista vê saldos e "contado há", sem valores em R$." | `canViewCosts = !cook` (`InventoryView.vue:31`, `ItemDetailView.vue:57`): o estoquista vê "Valor em estoque", custo médio e o cartão de valor. A N02 diz o contrário ("Custo e R$: Sim, menos em Perdas declaradas") | alta, a confirmar (dois frames aprovados se contradizem; o código segue a N02) |
| I-2 | Rótulo do cartão de valor | I01: "VALOR EM ESTOQUE" | "Valor total em estoque" (`InventorySummaryCards.vue:37`) | baixa |
| I-3 | Insumo nunca contado | J03: "nunca contado" | "ainda não contado" (`utils.ts:115`) | baixa (o texto da spec veio antes do J03: Inventory 32, Rev. 1 item 6) |
| I-4 | Detalhe do insumo (I02): quarto cartão "MÍNIMO E IDEAL", "contado há 2 dias · CT-0041" dentro do cartão, "Histórico / Entradas e o que a contagem baixou" com Data / Tipo / Referência / Quantidade / Saldo, botão "Editar" no cabeçalho | I02 | Três cartões, "contado há" abaixo do cartão, formulário de limites na própria página, sem a tabela de movimentações do insumo | já registrado (Inventory 32, Rev. 1 item 4 "do I02, só legendas e aviso" e Rev. 6 item 6) |

Conferido sem achado: faixa "Última contagem completa há {n} dias" com relógio e "Ver contagens", "O bruto só baixa na contagem…", cartão "Categorias ativas", colunas (Código, Insumo, Categoria, Saldo com "contado há", Mínimo, Valor em estoque com "custo médio", Nível), I02 "média das entradas", "saldo × custo médio" e o aviso "O saldo do bruto é o da última contagem mais as entradas depois dela…".

## J01–J03 · Movimentações e Nova Entrada (Transactions 20)

Frames: J01 `1557:6793`, J03 `1557:7347` (J02 não capturado).

Código: `frontend/src/features/movements/views/MovementsView.vue:170-186`, `components/MovementsSummaryCards.vue`, `MovementsTable.vue:35-42`, `constants.ts:58-90,125`, `components/MovementDrawer.vue`, `utils.ts:174`.

| # | Discrepância | Figma | Código | Gravidade |
|---|--------------|-------|--------|-----------|
| J-1 | Coluna "Motivo" a mais | J01: Código / Data, Insumo / Categoria, Tipo, Quantidade, Valor, Usuário, ⋮ | Também "Motivo" (`MovementsTable.vue:41`) | baixa |
| J-2 | Subtítulo na aba "Perdas declaradas" | H01/H02: "Acompanhe as entradas do estoque e as perdas declaradas." | Sempre "…e o que a contagem, as etiquetas e a produção registraram." (`MovementsView.vue:179`) | baixa |

Conferido sem achado: cartões Entradas no mês / Saídas no mês ("contagem, etiqueta e OP") / Descartes no mês / Estornos; rótulos e tons dos tipos novos e dos só de histórico (J03), chip "Saída sem leitura"; textos de `RECEIVED_AT_IN_FUTURE`, `MANUAL_MOVEMENT_NOT_ALLOWED`, semi-preparado em Nova Entrada e "Entrada registrada. Ela foi recebida antes do corte…".


---

## K01/K05 · Vendas (Sales 21)

- Frames: K01 (lista de lançamentos), K05 (confirmação). Código: `frontend/src/features/sales/` (views e `constants.ts`).
- Textos de K01 e K05 conferidos: batem, salvo o item abaixo. Desvios aceitos já estão em Sales 21, Rev. 2 (já registrado).

| # | Discrepância | Figma | Código | Gravidade |
|---|---|---|---|---|
| K-1 | Erro ao confirmar ainda fala em baixa de estoque | K05: a venda não baixa estoque nesta série (a contagem baixa) | `CONFIRM_FAILED = 'Não foi possível confirmar o lançamento. Nada foi baixado.'` (`sales/constants.ts:129`, usado em `useConfirmPosting.ts:36`) | média (texto da regra antiga; induz a achar que a venda baixa) |

## L01/L02 · Rotina de contagem: criar e detalhe (Stock-Count 26)

- L01 → `stock-count/views/RoutineFormView.vue:224-316`, `components/RoutineFormFields.vue`, `ScheduleFields.vue:56`, `RoutineScopeSection.vue:33-81`.
- L02 → `stock-count/views/RoutineDetailView.vue:175-239`, `components/RoutineHeaderCard.vue:61-109`.
- Títulos, subtítulos, "Próximas ocorrências…", "O que contar" com "Todos os insumos / Grupos", a caixa "{n} insumos hoje: os ativos e os inativos que ainda têm saldo…", a legenda "É a contagem completa…", "Salvar rotina", a faixa "Ocorrência atual / Prevista para / Progresso" e "O QUE CONTA · Todos os insumos · 148 hoje / ativos e inativos com saldo": batem.

| # | Discrepância | Figma | Código | Gravidade |
|---|---|---|---|---|
| L-1 | Modalidade | L01: controle segmentado "Cega / Aberta" | Dois cartões de opção (`ModalityCards`) | já registrado (Stock-Count 09, Rev. 2; Stock-Count 14) |
| L-2 | "Histórico de execuções", "execuções" no rodapé e "Pode ser trocado em cada execução" | L01/L02 | "Histórico de contagens", "contagens", "cada contagem" | já registrado (Stock-Count 14, troca de vocabulário) |
| L-3 | Ícones no controle "Todos os insumos / Grupos" e tons dos avisos | L01 | Sem ícones; tons diferentes | já registrado (Stock-Count 26, Rev. 2 e 3) |

## M01/M02/M04 · Validade a revisar (Production)

- M01 e M02 (faixa e lista): batem.
- M04 → `frontend/src/features/production/components/ExpiryReviewDrawer.vue:34-60`.

| # | Discrepância | Figma | Código | Gravidade |
|---|---|---|---|---|
| M-1 | Descrição da gaveta | "A etiqueta usada na correção vence antes do lote novo. A validade impressa no lote pode ser maior que a segura: confira o lote." | "A etiqueta lida na correção vence antes do lote. Confira a etiqueta impressa e marque como visto." (`:34`) | média (o Figma manda conferir o lote; o código, a etiqueta) |
| M-2 | Corpo do cartão | Subtítulo "Etiqueta lida: {semi} · {OP}"; blocos "LOTE VENCE" e "ETIQUETA VENCE" (data da etiqueta em laranja); "{nome} corrigiu a origem em {data}" | Prosa: "O lote vence {data}." / "… vence {data}. Lida por {nome} em {data}." (`:45-49`) | média |
| M-3 | Rodapé da gaveta | "Os avisos vistos não voltam. O lote não muda." + botão "Fechar" | Não existe | baixa |

## N01/N02 · Menus e visibilidade por papel

- N01: a ordem e os rótulos do menu em `route.ts` (`meta.nav`) batem por papel. "Vendas" só para o admin (`roles: ['admin']`). O menu do aparelho (Ler etiqueta / Produções / Lotes e Validade / Movimentações / Fichas Técnicas) bate.
- N02, conferida por leitura do código:
  - o cozinheiro não vê R$ nem saldo: os gates `canSeeValues` / `canViewCosts` excluem o `cook` e o aparelho;
  - o estoquista não tem Vendas, Relatório nem a faixa "Validade a revisar";
  - Perdas declaradas: R$ só para o admin.
- Única divergência: o R$ do estoquista no Estoque, que contradiz o J03 (ver I-1, alta, a confirmar).

---

## Frames sem implementação

- **E01:**
  - coluna "Composição" na tabela de execuções (`ExecutionsTable.vue:76-82`);
  - faixa da última contagem completa (R19 sem frontend).
- **D01/D02:** selo "Usar primeiro" (D-1).
- **F11:** aviso "Valores em R$ e custos aparecem só para o administrador." (F-1).
- **M04:** rodapé "Os avisos vistos não voltam…" e o botão "Fechar" (M-3).
- **I02:** já registrado (Inventory 32, Rev. 1 e 6):
  - tabela "Histórico" do insumo;
  - cartão "Mínimo e ideal".

## Telas e elementos implementados sem frame

- **E01:** botão "CMV por período" no cabeçalho da Visão Geral de Contagem (decisão D1 da Stock-Count 24).
- **Detalhe da OP:** cartão `OperatorCard` (`OrderDetailView.vue:233-247`). O OP concluído tem os cartões "Lote gerado" e "Custos da produção", diferentes do frame.
- **Detalhe do lote:** cartão "Porcionamento" (`LotSummaryCards.vue`).
- **Movimentações:** coluna "Motivo" (`MovementsTable.vue:41`).
- **Aparelho:** quarto cartão, sobrancelha e abas em Produções (`ProductionView.vue:131-166`). "Nova Produção" e as abas em Lotes e Validade (`LotsView.vue:15-24`).

## Não verificado (e por quê)

- **Frames não capturados**, por limite de tempo e contexto (priorizei um frame por tela):
  - A02, A05, A08, A11;
  - B04, B05, B08, B10;
  - C01, C03, C04, C06, C07, C11;
  - D04, D06–D11;
  - E03, E04, E06b, E08b–E11;
  - F02–F06, F08–F10, F12–F16;
  - G02, G04–G06;
  - H03–H06;
  - J02;
  - K02–K04;
  - L03;
  - M03.

  Alguns deles foram conferidos só pelos textos do inventário do Figma (§3) das specs.
- **Frames responsivos** (E09b, E10b, D07, D08 e as variações de tablet e celular): não comparados. A auditoria foi feita lendo o código, sem rodar o app no navegador.
- **Estados de erro e vazios:** conferidos só por grep dos textos. Sem execução, não dá para ver quando cada um aparece.
- **Cores e tons dos selos:** conferidos pelas props `tone` / `variant` no código, não pelo pixel renderizado.
