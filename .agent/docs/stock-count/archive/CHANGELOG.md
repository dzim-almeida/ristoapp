# stock-count — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

## 2026-12-31 — Contagem: melhorias de uso
**Módulos afetados:** stock-count (backend e frontend)
### Adicionado
- Gaveta de pendências: "Pedir recontagem (N)" no rodapé, com o mesmo diálogo do pé da tela, quando há insumo marcado.
- Gaveta de pendências: "Dar entrada em todas as sobras (N)" (2 ou mais), com um motivo só para as sobras ainda abertas e não marcadas para recontagem; cada uma continua podendo ser desfeita.
- Rascunho das decisões da conferência no servidor (`GET`/`PUT /executions/{id}/review-draft`, tabela `stock_count_review_drafts`, migração `95598b92b5a7`; Stock-Count 64).
- A Conferência salva sozinha as decisões (800 ms depois da última mudança) e as traz de volta ao abrir; o cabeçalho mostra "Salvo às" ou "Não salvo", e um conflito de versão recarrega a versão do servidor (Stock-Count 65).
- Sair da Conferência com decisão não salva, ou da Nova Contagem com nome, seleção ou responsáveis alterados, pede confirmação (rota e fechar a aba), pela guarda compartilhada `useLeaveGuard` (Stock-Count 66).

### Alterado
- Conferência: o pote não encontrado pode ser "Descartada"; sai como perda pelo saldo do lote, e não como consumo (Stock-Count 63, acordo 205).
- Na tela, a parte da contagem que alguém mede e envia passa a se chamar "grupo" no lugar de "cartão" (frontend e mensagens da API). Identificadores, códigos `CARD_*`, rotas e contrato não mudam; "grupo de insumo" continua sendo o cadastro do estoque.

## 2026-12-31 — Correções da contagem: erros e visual
**Módulos afetados:** stock-count (frontend)
### Corrigido
- Conferência: o pote não encontrado não oferece mais "Descartada" (o servidor recusava só na validação).
- Conferência: prévia dos descartes recusada ou sem resposta bloqueia "Validar e baixar", com aviso e "Tentar novamente".
- Medição: os filtros por situação acompanham o que foi salvo (o medido sai de "Pendentes" ao voltar e aparece em "Contados"), a troca de aba não mostra a lista da aba anterior e o salvamento de quem já saiu da tela atualiza lista e contadores.
### Alterado
- Cartão enviado em verde (selo, barra de progresso e "Enviado por"), no progresso, na medição e nas telas do cozinheiro.
- Clicar num cartão ou filtro (Visão Geral, medição, Conferência, Resultado, cartão do cozinheiro) não leva mais a tela ao topo; "Ver itens pendentes" rola até a lista.

## 2026-12-30 — Stock-Count 61: dia de vendas, faturamento e CMV % nas telas
**Módulos afetados:** stock-count (frontend). Só aparece com a leitura das vendas ligada.
### Adicionado
- A finalização pergunta o último dia de vendas; o resultado mostra, confirma ou corrige o dia.
- Ciclo e relatório mostram faturamento, CMV % e quanto dele tem ficha, ou o motivo de não haver, com o caminho para resolver; o CMV por período diz quantos ciclos entraram na porcentagem.
- "Vendas" na composição do CMV e "Esperado das vendas" no consumo por insumo; o evento do dia na trilha.

## 2026-12-30 — Stock-Count 60: vendas no CMV e no relatório pela mesma data (backend)
**Módulos afetados:** stock-count (backend). Sem migração; a leitura segue desligada.
### Alterado
- CMV % e relatório usam o último dia de vendas confirmado: a janela vai do dia seguinte ao do fechamento anterior até o do fechamento final. Nas contagens parciais e tardias, a linha do insumo usa a regra da hora da própria medição.
- O ciclo diz por que não há CMV % (`sales.reasons`, todos os motivos) e a cobertura; o período soma só os ciclos confiáveis (`sales.cycles_used`).
- A composição ganha "vendas" (esperado dos insumos brutos do ciclo), que sai do não explicado; o CMV em R$ não muda.
- O esperado segue a troca de unidade do insumo; as vendas de todos os ciclos são lidas de uma vez.

## 2026-12-30 — Stock-Count 59: último dia de vendas no fechamento (backend)
**Módulos afetados:** stock-count (backend). Migração `c8ffefdd8a8c` (coluna `last_sales_day` e evento `sales_day_set`).
### Adicionado
- A finalização aceita, opcionalmente, o último dia de vendas do fechamento; `PATCH /stock-count/executions/{id}/sales-day` confirma ou corrige depois, também validado ou estornado. Cada mudança tem evento na trilha.
- O detalhe ganha `sales_day` (sugestão pela hora da medição, dia confirmado, limites e aviso de medições que atravessam dias), só para o admin e só com a leitura das vendas ligada.
### Alterado
- A trilha esconde o evento do dia de quem não é admin. `operational_day` mora em `services/sales_day.py`.

## 2026-12-30 — "Produzido", "Comprado" e "Só em preparos" (Tech-spec 35)
**Módulos afetados:** stock-count (frontend)
### Alterado
- Etiqueta "Semi" e cartão de medição dizem "Produzido"; o filtro de tipo diz "Comprado"; o relatório diz "Só em preparos"; o aviso da conferência diz "O insumo produzido".

## 2026-12-25 — Insumo sem categoria na Nova Contagem e saldo com entrada na conferência
**Módulos afetados:** stock-count (frontend)
### Corrigido
- A busca de insumos da contagem parcial não listava nada quando a resposta trazia um insumo sem categoria (opcional desde a Inventory 47). Agora ele aparece com "Sem categoria".
- "{marco} + entrada {q}" na conferência descontava a entrada do saldo, que já vem no marco: 6 kg com entrada de 2 kg aparecia como "4 + entrada 2 kg". Só o texto estava errado; a diferença e a baixa não mudam.

## 2026-12-25 — Remodelagem unida à troca de unidade da `develop` (Stock-Count 44 e 49 a 58)
**Módulos afetados:** stock-count (backend), testes do inventory e da troca de unidade.
### Alterado
- Migração de merge `3ae8ca4c588e`: junta o arquivamento das rotinas e a troca de unidade, sem operação. Sem ela, `alembic upgrade head` falha com duas pontas.
- Testes da troca de unidade: contagem com nome, finalização pelo admin e grupo de contagem criado no banco (sem rota desde a Stock-Count 53).
- A Inventory 60 da remodelagem (leituras por grupo de insumo) virou **Inventory 65**; a 60 é o ajuste de custo.

## 2026-12-21 — Stock-Count 58: conferência e resultado por cartão, recontagem por cartão e o corte na finalização (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- O bloco "Cartões" (`CardsSummary`) na conferência e no resultado, logo acima da tabela: uma linha por cartão, na ordem congelada, com o responsável, "Enviado por {nome} às HH:MM" (ou "Não enviado", num cartão que voltou para recontagem) e "{contados} de {total} insumos". Clicar na linha filtra a tabela pelo cartão (o mesmo `?grupo=` da URL) e de novo tira o filtro. Só aparece quando a contagem tem cartões (`hasCards`); a contagem antiga, sem responsável, fica como era.
- A recontagem em lote reabre o cartão de cada item: o diálogo ganha a coluna "Cartão", o padrão "Manter o responsável de cada cartão" e os cozinheiros na lista; escolher alguém reatribui os cartões dos itens. O aviso diz quais cartões voltaram ("Os cartões A e B voltaram para os responsáveis."). Sem cartões, o diálogo e o aviso são os de antes.
- `utils/cards.ts`: `hasCards`, `cardOfItem`, `cardsOfItems` e `recountNotice`.
### Alterado
- "Filtrar por cartão" e "Todos os cartões" no lugar do filtro por grupo, nas contagens com cartões.
- O corte aparece como "finalização" (era "primeiro envio") e o rótulo "Responsável" virou "Responsável da contagem" nos cabeçalhos; o estoquista lê "Esta contagem foi finalizada..." e o estado vazio diz que o resultado só aparece depois que a contagem é finalizada.
- `RECOUNT_RESPONSIBLE_INVALID` diz "Escolha um responsável ativo (administrador, estoquista ou cozinheiro)." quando a contagem tem cartões.
### Removido
- O aviso "recontado depois do corte" (`recounted_after_cut`): o servidor deixou de emiti-lo na Stock-Count 51, e o schema o recusa.
### Pendente
- Verificação no navegador, ao fim da série (roteiro §6).
- `ResultHeader`: para quem é o responsável da contagem, o texto "Você enviou esta contagem..." ficou como estava; com a finalização só do admin ele já não descreve o que houve. Aguarda decisão do usuário.

## 2026-12-21 — Stock-Count 57: o cozinheiro na contagem, com "Minhas contagens" e o cartão sem valores (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- O cozinheiro entra no módulo sem PIN: "Contagem" aparece no menu dele e leva a "Minhas contagens" (`/contagem/minhas`), a lista das contagens em andamento ou aguardando validação em que ele tem cartão, só com os cartões dele (`CookCountsView`, `CookCountCard`); sem responsáveis, sem valores e sem "Nova contagem".
- O cartão do cozinheiro (`/contagem/minhas/:executionId/cartoes/:cardId`, `CookCardView`): medição sempre cega (o `CookItemOut` não tem saldo nem outras contagens), instruções, abas "Todos" e "Pendentes", "Ler etiquetas" só pela câmera e "Enviar cartão" no rodapé (com pendentes, o diálogo de pendentes do cartão). Depois do envio, só leitura com "Enviado por você às HH:MM" (ou o nome do admin que enviou no lugar dele).
- Schemas e serviço próprios (`schemas/cook.schema.ts`, `service/cook.ts`), `useCookExecutions`, `useCookExecution`, `useSubmitCookCard` e `cookCardSubmittedText`; `SubmitCardDialog` ganhou `self` (o aviso do cozinheiro).
### Alterado
- A mãe `contagem` aceita `cook` e redireciona por papel; os guardas `requireMember` (cozinheiro vai a "Minhas contagens"), `requireAdmin` (idem) e `requireCook` (admin e estoquista vão à Visão Geral). 404 e `CARD_NOT_YOURS` viram "Esta contagem não está mais com você" e "Este cartão não está com você".
- Isso revisa a decisão 13 do acordo original (o cozinheiro fora do módulo), como a ADR-004 §2.4 registra.

## 2026-12-21 — Stock-Count 56: progresso e medição por cartão, envio do cartão e finalização pelo admin (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- O cartão da contagem (`GroupProgressCard`) mostra o responsável, o selo "Seu cartão", o estado (FALTAM n, CONTADO, ENVIADO), "Enviado por {nome} às HH:MM" e as ações "Enviar cartão" (ou "Enviar no lugar de {nome}") e "Atribuir"; os cartões do usuário vêm primeiro e "Continuar em {cartão}" aponta o primeiro aberto dele.
- "Enviar cartão" no fim da medição do cartão e no cartão do progresso (`SubmitCardDialog`, `useSubmitCard`); com insumos faltando, o `SubmitPendingDialog` (`subject="card"`) nomeia os pendentes sem chamar a API. O admin envia qualquer cartão não enviado.
- "Atribuir" e "Assumir cartão" para o admin (`AssignCardDialog`, `useAssignCard`, `POST .../cards/{id}/assign`); a medição mostra a faixa do cartão (enviado, de outra pessoa, sem responsável gravado).
- `utils/cards.ts` (estado, responsável, permissões e textos do cartão) e os textos da trilha para cartão enviado, cartão atribuído e contagem finalizada.
### Alterado
- "Enviar contagem" vira **"Finalizar contagem"**, só do admin, desligada enquanto houver cartão não enviado (com "Faltam enviar: {nomes}."); `SubmitDialog` virou `FinalizeDialog`, `useSubmitExecution` virou `useFinalizeExecution` e o corte passa a ser "ao finalizar". O estoquista só lê "{n} de {m} cartões enviados.".
- Quem mede é o responsável do **cartão** (não mais o da contagem); a contagem sem cartões mantém a regra antiga e o cartão único "Insumos da contagem". "Ler etiquetas" vale para quem tem cartão não enviado com semi-preparado.
- "Atribuir contagem" e "Cancelar contagem" passam a ser só do administrador (tela, menu da linha e tabela); `CARD_NOT_YOURS` vira aviso na medição e linha recusada na leitura de etiquetas.
### Corrigido
- Nada. O "Iniciar contagem" do admin que não é o responsável continua desligado (a API já deixa iniciar; ajuste fora desta spec).

## 2026-12-21 — Stock-Count 55: "Nova Contagem" com nome e responsável por cartão (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Nome obrigatório (1 a 80 caracteres, sem sugestão) na "Nova Contagem", na contagem corretiva e na tardia (`CountNameField`); o `VALIDATION_ERROR` do nome vira "Dê um nome à contagem, com até 80 caracteres."
- Seção "Cartões e responsáveis" (`CardResponsiblesSection`): um cartão por grupo de insumo da prévia; o admin escolhe o responsável de cada um ("Mesmo da contagem (…)" ou admin, estoquista e cozinheiro) e o corpo manda só os que diferem da contagem; o estoquista vê "Você" e não manda `cards`. Erros `CARD_RESPONSIBLE_*` e `SELECTION_INVALID` de `cards` (que pede a prévia de novo) aparecem nos cartões.
- `SelectionSummary` mostra os cartões, avisa que a seleção parcial fecha o ciclo (`closing`) e nomeia os grupos escolhidos que ficaram sem cartão.
### Alterado
- A contagem avulsa vira a "Nova Contagem" em `/contagem/nova` (`/contagem/avulsa` sai, sem redirecionamento). A parcial tem as abas "Grupos de insumo" (abre nela) e "Insumos", lidas de `GET /inventory/groups/options`; as de categorias e de grupos de contagem saem.
- `AdHocView`, `useAdHocForm` e o schema `ad-hoc-form` viram `NewCountView`, `useNewCountForm` e `new-count-form`; o texto do responsável da contagem diz que o cozinheiro só é responsável de cartão.
### Removido
- `useGroupOptions` e `useCategoryOptions` (e as consultas de grupos de contagem e de categorias da tela).
### Corrigido
- —

## 2026-12-21 — Stock-Count 54: Visão Geral sem rotinas, nome da contagem nas telas (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- A Visão Geral vira só a lista de contagens: três cartões ("Em andamento", "Aguardando validação", "Concluídas no mês"), sem abas, com "CMV por período" (admin) e "Nova contagem" (admin e estoquista, agora o botão principal). A URL perde `aba`, `grupo` e `frequencia`; um link antigo com `aba=` abre a lista.
- Cada contagem aparece pelo `display_name` (o nome; o código nas antigas) em todas as telas; a contagem antiga sem nome ganha a linha "Rotina X", "Contagem avulsa" ou "Contagem corretiva" na lista. A busca diz "nome, código ou insumo".
- `/responsibles` com cozinheiro passa no schema; `useResponsibles` filtra o cozinheiro por padrão (`withCooks` para os cartões). `RESPONSIBLE_ROLE_LABELS` (com "Cozinheiro") vira o rótulo único dos papéis nos seletores.
### Removido
- As telas, componentes, composables, schemas e o store de rotinas, agenda e grupos de contagem (e seus testes e stories); as seis rotas de rotina e de grupos caem na "Página não encontrada". O serviço `routines` vira `executions`.
### Corrigido
- —

## 2026-12-21 — Stock-Count 53: rotinas arquivadas e fora da API; grupos de contagem sem rotas (backend)
**Módulos afetados:** stock-count (backend)
### Alterado
- Migração de dados `5e8a1d4b7c93`: arquiva todas as rotinas (`archived_at`); nada é apagado e o `downgrade` não faz nada.
- `GET /stock-count/overview` perde `scheduled_today` e `overdue`; `GET /stock-count/responsibles` passa a listar também os cozinheiros ativos (`role: "cook"`). O router vira `overview.py` (Visão Geral, CMV e responsáveis).
### Removido
- As rotas de rotina (`/routines`, `/routines/{id}`, status e prévia), a agenda (`/schedule`) e os grupos de contagem (`/groups`): respondem `404`.
- O código sem uso: serviços, schemas e repositórios de rotina, agenda, recorrência, ocorrências e grupos de contagem, e as fábricas de erro e constantes que só eles usavam. Os models e as tabelas ficam, como histórico das contagens antigas.
### Corrigido
- —

## 2026-12-21 — Stock-Count 52: abertura por grupo de insumo, com responsável em cada cartão (backend)
**Módulos afetados:** stock-count (backend)
### Adicionado
- Escopo `item_groups` em `POST /stock-count/executions` e na prévia (`item_group_ids`, até 20 grupos de insumo): traz os insumos contáveis (ativos e inativos com saldo) dos grupos escolhidos, contem ou não no CMV; grupo sem insumo contável não gera cartão.
- `cards` no corpo de abertura (`item_group_id` + `responsible_id`): o responsável de cada cartão, com o da contagem como padrão. Erros `CARD_RESPONSIBLE_INVALID` (`field = "cards"`) e `SELECTION_INVALID` para cartão repetido ou que não existe; o estoquista só indica a si mesmo (`403 EXECUTION_ACTION_FORBIDDEN`). A prévia mostra o `responsible` padrão de cada grupo.
- Migração `3c9d2e51a7b4`: o CHECK do escopo da execução aceita `item_groups`.
### Alterado
- Todo escopo (`all`, `item_groups`, `items`) divide a contagem em cartões pelos grupos de insumo, por nome; as contagens corretiva e tardia nascem assim também, com o responsável da contagem.
### Removido
- Os escopos `categories` e `groups` (grupos de contagem) ao abrir: respondem `422 VALIDATION_ERROR`. As contagens antigas seguem legíveis.
- As rotas `POST /routines/{id}/occurrences` e `/occurrences/cancel` (`404`); rotinas e agenda saem na Stock-Count 53.
### Corrigido
- —

## 2026-12-21 — Stock-Count 51: finalização pelo admin, corte na finalização, recontagem e reatribuição por cartão (backend)
**Módulos afetados:** stock-count (backend)
### Adicionado
- `POST /stock-count/executions/{id}/cards/{card_id}/assign` (só admin): reatribui um cartão não enviado a admin, estoquista ou cozinheiro (inclusive o admin assumindo); evento `assigned` com `card`. Erros `CARD_ALREADY_SUBMITTED` e `CARD_RESPONSIBLE_INVALID`.
- Erro `COUNT_NOT_ALL_CARDS_SENT` (409) na finalização, com o nome de cada cartão pendente.
### Alterado
- `POST /stock-count/executions/{id}/submit` passa a ser a finalização: só o admin, com todos os cartões enviados; o corte (`cut_at`) é gravado na primeira finalização (antes, no primeiro envio). O evento `submitted` da finalização traz `cards` nos detalhes.
- A recontagem reabre o cartão do item e, com `responsible_id`, reatribui só esse cartão (o responsável da execução muda apenas para item sem cartão; o cozinheiro pode receber o cartão).
- `assign` da execução volta a trocar só o responsável da execução (os cartões deixam de segui-lo).
- Cancelar a contagem é só do admin (o estoquista responsável deixa de cancelar).
### Removido
- O aviso `recounted_after_cut` (decisão 119): com o corte na finalização, o livro já leva a medição da recontagem ao corte.
### Corrigido
- —

## 2026-12-21 — Stock-Count 50: cozinheiro no módulo, acesso por cartão e envio do cartão (backend)
**Módulos afetados:** stock-count (backend)
### Adicionado
- O cozinheiro entra nas rotas de contagem: lista só as contagens em andamento ou aguardando validação em que tem cartão e vê só os próprios cartões (`CookExecutionListOut`, `CookExecutionOut` e `CookItemOut`: sem esperado, saldo, outras contagens, responsável da contagem nem cartão alheio).
- `POST /stock-count/executions/{execution_id}/cards/{card_id}/submit`: fecha as rodadas dos itens do cartão, grava o envio no cartão e um evento `submitted` com `card`; a contagem continua em andamento. Reenvio é idempotente; admin envia qualquer cartão.
- Erros `CARD_NOT_FOUND` (404) e `CARD_NOT_YOURS` (403).
### Alterado
- Medir, ler e desfazer etiqueta exige ser o responsável do **cartão do item** (admin e estoquista incluídos); item sem cartão segue o responsável da execução. O cozinheiro nunca digita código de etiqueta.
- Contagem sem cartão do cozinheiro, ou fora de em andamento e aguardando validação, responde `404 EXECUTION_NOT_FOUND` a ele (antes: `403 FORBIDDEN_ROLE`).
### Corrigido
- —

## 2026-12-21 — Stock-Count 49: nome da contagem, responsável por cartão e rotina arquivada (dados)
**Módulos afetados:** stock-count (backend + migração `7b8f707fa0d9`)
### Adicionado
- `name` (1 a 80 caracteres, sem unicidade) obrigatório em `POST /stock-count/executions`, `/corrections` e `/late-counts`; erro de nome é `VALIDATION_ERROR` com `field = "name"`.
- `name` e `display_name` (o nome, senão `CT-NNNN`) na lista e no detalhe da execução; a busca da lista também procura no nome.
- Cada cartão (grupo congelado) tem `responsible`, `submitted_at` e `submitted_by_name`. O cartão nasce com o responsável da execução; a migração preenche os cartões das contagens abertas.
- `archived_at` na rotina (só a coluna; o uso é da Stock-Count 53).
### Alterado
- Reatribuir a execução (rota `assign` e recontagem com outro responsável) leva junto os cartões ainda não enviados, até a Stock-Count 51.
- O frontend atual não envia `name`: a criação de contagem pela tela fica indisponível até a Stock-Count 55 (série numa branch só, PR único no fim).
### Corrigido
- —

## 2026-12-23 — Stock-Count 44: contagem, CMV e consumo na troca de unidade do insumo (backend)
**Módulos afetados:** stock-count (backend). Sem migração.
### Adicionado
- Grupos e itens ainda não medidos de contagem aberta passam para o insumo novo.
- CMV do ciclo, consumo (Sugestão de Compras) e relatório tratam o antigo e o novo como um insumo só: o CMV do ciclo da troca é o mesmo que seria sem ela.
- A troca é recusada quando o insumo já foi medido numa contagem aberta ou ficou sem medição num fechamento que ainda aceita contagem atrasada.
### Alterado
- Estornar ou corrigir contagem que mediu um insumo trocado depois responde `409 COUNT_ITEM_REPLACED`.

## 2026-12-22 — Stock-Count 43: "Ajuste de custo" no cartão e na tabela do CMV (frontend)
**Módulos afetados:** stock-count (frontend). Usa a Stock-Count 42. Sem frame no Figma.
### Adicionado
- Cartão "CMV do ciclo" (relatório da contagem e detalhe do ciclo): com ajuste de custo no ciclo, a conta ganha o bloco "Ajuste de custo" entre Compras e Saldo final (saldo inicial + compras + ajuste − saldo final = CMV), com o valor sem sinal (`R$ 510,00`) e o operador "−" antes dele quando o ajuste baixou o estoque (decisão do usuário, Revisão 2 da spec); o anel do estoque passa a "Estoque do ciclo · inicial + compras + ajuste" e a legenda ganha a linha "Ajuste de custo".
- Tabela de insumos do ciclo: coluna "Ajuste de custo" entre Entradas e Saldo final, e o mesmo campo no cartão do celular, só quando o ciclo ou um insumo tem ajuste.
- `cost_adjustments_value` nos schemas do ciclo e do insumo do ciclo.
### Verificado
- Vitest do `stock-count` (131 arquivos), `vue-tsc -p tsconfig.app.json` e lint.

## 2026-12-22 — Stock-Count 42: ajuste de custo no CMV do ciclo (backend)
**Módulos afetados:** stock-count (backend). Usa a Inventory 60. Sem rota ou migração.
### Adicionado
- `cost_adjustments_value` no ciclo (`CycleOut`) e no insumo do ciclo (`CycleItemOut`): soma das linhas `cost_adjustment` do ciclo, com sinal.
### Alterado
- Fórmula do CMV: saldo inicial + entradas + ajuste de custo − saldo final. O ajuste não é consumo nem "outras saídas"; entra no valor do estoque do ciclo (`stock_value`). O detalhe do ciclo lista também o insumo que só teve ajuste.
- `services/consumption.py` deixa o ajuste fora do consumo (relatório e leitura pública do `purchasing`).
### Verificado
- 5 testes novos (`test_cmv_cost_adjustment.py`) e a suíte do backend inteira.

## 2026-12-20 — Nomenclatura: "embalagem" passa a se chamar "fardo"
Troca de terminologia nos textos, nas mensagens da API, nos testes, nas specs e nos docs deste módulo, sem mudança de comportamento. Detalhes no [Inventory](../../inventory/CHANGELOG.md).

## 2026-12-19 — Barra de ações e próximo grupo na medição (Stock-Count 40 e 41)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Medição: "Próximo grupo" (primário, abre quando o grupo está todo contado ou excluído) e "Voltar ao progresso" (secundário) no fim de cada grupo; no último grupo só o voltar.
- Perguntar antes de trocar de grupo com medição não salva.
### Alterado
- Formulários de grupo e rotina, contagem avulsa, conferência e progressão usam a `BaseActionBar` (flutua também no desktop); a ação primária da progressão sai do cabeçalho.
- A seção "Categorias" da progressão e os textos "nesta categoria" da medição passam a "Grupos" e "neste grupo".

## 2026-12-18 — Stock-Count 39: leitura pública do consumo por ciclo validado (backend)
**Módulos afetados:** stock-count (backend). Sem rota, migração ou campo novo.
### Adicionado
- `get_item_consumption` e `ItemConsumption` no `public.py`, o primeiro contrato do módulo: consumo (sem entradas nem perdas), dias e ciclos por insumo, na janela dos últimos ciclos validados que somam `min_window_days`. Ciclo por insumo; contagem estornada não é corte; insumo contado uma vez, ou com janela de menos de 1 dia, fica de fora. Duas consultas, qualquer que seja o número de insumos. Lido pelo `purchasing` (Insumos importantes).
### Alterado
- `services/report.py` passa a usar `consumed_quantity` e `consumed_value` de `services/consumption.py`; o relatório não muda.
### Verificado
- 17 testes novos (casos 01 a 16, com o 11 em dois) e a suíte do backend (ver o resumo da sessão).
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
- [Stock-Count 33](../../../specs/stock-count/completed/SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) (backend) e [Stock-Count 34](../../../specs/stock-count/completed/SPEC-34-FRONT-CYCLE-CMV-RINGS-STOCK-COUNT.md) (tela), aprovadas pelo usuário em 2026-12-13. A tela troca a barra e a cascata do cartão "CMV do ciclo" por dois anéis: o do estoque do ciclo e o da composição do CMV (frame G01i-1 novo, `2064:1373`).
- Contrato aditivo aprovado pelo usuário: o ciclo ganha `stock_value`, `stock_cmv_percent` e `composition`, porque todos os dados do cartão vêm do backend (Q1-B). As respostas Q2 a Q5 ficaram com a opção A e estão na §13 da Stock-Count 34.
### Alterado
- [Links do Figma](../figma/LINKS-CONTAGEM-E-ETIQUETA.md): o G01i-1 `2064:1373` substitui o `1867:7980`, que saiu do arquivo. Os textos que o usuário trocou na conversa ficam registrados ("CMV total", "Compras" e "Estoque final").

## 2026-12-13 — Sem tag de módulo no cabeçalho (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- "Módulo de auditoria e estoque" sai do cabeçalho da Visão Geral da contagem.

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
- Documentos superados e registros de verificação movidos para `archive/`, fora do índice: acordo e planejamento da baixa, o CMV por período antigo, ADR-001, verificações V1–V16 e C1–C11, progresso, coordenação da ADR-003, anexos e os links de Figma de rodadas antigas.
- `PLANEJAMENTO-CONTAGEM-E-ETIQUETA` virou [`COMO-FUNCIONA`](../COMO-FUNCIONA.md), o documento único de funcionamento. O CMV por ciclo (ADR-003) substitui o CMV por período da versão anterior (§5.6).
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
**Módulos afetados:** nenhum código. Relatório: `VERIFICACAO-C8.md` (arquivo removido)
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
**Módulos afetados:** stock-count (frontend). Relatório: `VERIFICACAO-CONTAGEM-E-ETIQUETA.md` (arquivo removido)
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

## 2026-12-02 — Stock-Count 23 CMV por período (backend)
**Módulos afetados:** stock-count, inventory (leitura `get_daily_ledger_totals`), production (`get_completed_order_costs`) e sales (`get_sales_period`), só leituras
### Adicionado
- `GET /stock-count/cmv?start=&end=` (admin): o CMV de até 366 dias operacionais (das 4 h às 4 h), dia a dia, com selo exato, rateado ou estimado, os dias não exatos e o valor deles, e o % do faturamento quando lançamentos inteiros cobrem todos os dias.
- Entre dois cortes de contagens completas, o que tem dia conhecido fica no dia e o resto da janela é rateado pelo esperado das vendas (todos os dias com lançamento de um dia) ou em partes iguais; o último dia recebe os centavos. Depois do último corte, o dia é estimado pela média do resto da última janela. Contagem estornada junta as janelas vizinhas.

> Entradas anteriores a 2026-11-26: [`archive/CHANGELOG.md`](../archive/CHANGELOG.md).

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
- [ADR-002](../adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) (aceita) e [acordo da contagem e da etiqueta](../ACORDO-CONTAGEM-E-ETIQUETA.md) (fechado, decisões 81 a 141, 29 specs propostas, 31 casos simulados).
- [Planejamento](../COMO-FUNCIONA.md), documento explicativo (arquivo removido) e PDF do cliente (arquivo removido). Os dois últimos são anteriores às Revisões 4 e 5 (CMV por período e lacunas das telas).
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

## 2026-11-26 — Stock-Count 12 Resultado, histórico e contagem corretiva (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- `/contagem/execucoes/:executionId/resultado` (admin e estoquista; o admin de uma contagem enviada vai à conferência): cabeçalho com "Validada por...", aviso de contagem já corrigida, aviso de vendas (admin), cartões em R$ (admin) ou de contagem (estoquista, sem valor nem causa), tabela com a causa em texto e "Ajustar estoque" (três pontos que abrem Movimentações preenchido, sem gravar nada), excluídos e a trilha de eventos.
- "Contagem corretiva" (admin, contagem concluída sem correção): diálogo com os itens, "Marcar com divergência", responsável, modalidade e instruções; cria o rascunho e abre o progresso.
- Progresso: "Ver resultado" para o estoquista depois do envio.
### Alterado
- Tabela do resultado (conferência e resultado): a coluna "Insumos / Grupo" mostra só o nome e o grupo; a diferença e o percentual ficam só na coluna "Diferença" (pedido do usuário).
### Decisões
- Revisão 1 da spec: textos e aparência sem frame, a etapa "Validada" na ficha, o contrato de `details` dos eventos.

## 2026-11-26 — Stock-Count 11 Conferência, recontagem e validação (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- `/contagem/execucoes/:executionId/conferencia` (só o admin, `requireAdmin`; as outras situações levam ao progresso ou ao resultado): ficha com "Enviada", aviso de vendas atrasadas, aviso e gaveta dos itens movimentados (aceitar, desfazer, pedir recontagem), quatro cartões do resumo, filtros na URL, tabela com diferença em cor e sinal, valor estimado, causa (padrão "Não identificada"), alertas e lotes do semi-preparado lidos sob demanda, bloco dos excluídos.
- Menu do item com "Pedir recontagem" (troca opcional do responsável, leva ao progresso), "Ver rodadas anteriores" (gaveta) e "Excluir item"; "Validar contagem" só com todos os movimentados decididos, diálogo com o resumo e os bloqueios da API, e o resultado com "Contagem validada.".
### Decisões
- Revisão 1 da spec: a versão do item lida antes de excluir e recontar, todas as faltas e sobras enviadas com causa ao validar, padrões do sistema no tablet e no celular.

## 2026-11-26 — Stock-Count 10 Progresso e medição (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- `/contagem/execucoes/:executionId` (admin e estoquista): ficha da contagem, aviso de outra contagem aberta, progresso com contadores e itens repetidos, cartões dos grupos (ou "Insumos da contagem" na avulsa sem grupos), "Enviar contagem" só para o responsável (desabilitado com a dica para o admin), "Iniciar contagem" no rascunho, diálogo "Há itens sem medição" sem chamar a API, menu com "Assumir ou atribuir" e "Cancelar contagem", avisos de enviada, cancelada e não responsável.
- `/contagem/execucoes/:executionId/grupos/:groupId` (e `.../grupos/todos`): abas e busca na URL, parcelas por unidade ou fardo, total na hora calculado como o backend, "Saldo esperado" só na contagem aberta, salvamento automático 600 ms depois da última tecla, em fila por item com a versão da resposta, "Salvando…", "Salvo às…", "Erro ao salvar" com "Tentar novamente", conflito de versão com "Entendi" e o aviso ao sair com medição não salva.
### Decisões
- Revisão 1 da spec: a ficha sem o papel do responsável (o contrato não manda), o bloqueio do salvamento pendente na saída da medição, textos sem frame decididos, padrões do sistema no celular.

## 2026-11-26 — Stock-Count 09 Rotinas e contagem avulsa (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- `/contagem/rotinas/nova` e `/contagem/rotinas/:routineId/editar` (só o admin): dados, as quatro frequências com o campo de cada uma, prévia das próximas ocorrências e dos insumos únicos vinda do servidor (400 ms depois da última mudança), grupos com o diálogo de adicionar, a modalidade travada depois da primeira contagem, `PATCH` só com o que mudou, erros da API no campo certo e a pergunta ao sair com alterações. "Criar novo grupo" guarda o formulário em memória e volta com o grupo novo escolhido.
- `/contagem/rotinas/:routineId` (admin e estoquista): faixa da ocorrência com o progresso, cartão de configuração, histórico com filtros na URL (acurácia só para o admin), "Iniciar" (com "Quem conta?" quando o responsável padrão foi desativado) e "Continuar contagem", menu com pausar, retomar e cancelar o dia.
- `/contagem/avulsa` (admin e estoquista): os quatro escopos, resumo deduplicado com avisos e limite, responsável e modalidade (travados para o estoquista), "Salvar rascunho" e "Iniciar contagem".
### Alterado
- Menu da linha da rotina na Visão Geral: pausar e retomar de verdade e o item "Cancelar o dia".
### Decisões
- Revisão 1 da spec: progresso pela execução aberta (`GET /executions/{id}`), horário e data com máscara (o `BaseInput` não tem `time` nem `date`), textos sem frame decididos, padrões do sistema no celular.

## 2026-11-26 — Stock-Count 08 Grupos de insumos (frontend)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- `/contagem/grupos` (admin e estoquista): busca, filtros de categoria e situação na URL, tabela com insumos, rotinas vinculadas e data, inativar e reativar pelo menu da linha (só o admin).
- `/contagem/grupos/novo` e `/contagem/grupos/:groupId` (só o admin, `requireAdmin`): nome, descrição, lista ordenada por arrastar e por setas, diálogo de adicionar insumos em lote, bloqueio de insumo inativo, erros da API no lugar certo, "Erro ao salvar" sem perder o formulário e a pergunta ao sair com alterações.
- `?retorno=` (lista branca) para a Stock-Count 09 voltar à rotina com o grupo criado.
### Decisões
- Revisão 1 da spec: o inativo é casado pelo nome (a API não manda o id), `?rotina=` para voltar à edição da rotina, avisos no estado da navegação, padrões do sistema no celular.

## 2026-11-25 — Stock-Count 07 Base da feature e Visão Geral (frontend)
**Módulos afetados:** stock-count (frontend), nav (o item "Contagem" passa a admin e estoquista)
### Adicionado
- `features/stock-count`: rotas da série em `constants.ts`, `stockCountRoutes` (mãe `contagem` com a Visão Geral) e `requireAdmin` para as telas só do admin; service, schemas zod do contrato real, filtros na URL e utilitários de data no fuso de São Paulo.
- Visão Geral em `/contagem`: quatro indicadores, abas Rotinas e Execuções com o total, busca e filtros na URL, tabelas com selo de situação, ocorrência atrasada em vermelho, menu da linha da rotina (admin), estados de carregando, vazio, vazio filtrado e erro. Stories `StockCount/StockCountView`.
### Alterado
- O cozinheiro deixa de ver "Contagem" e recebe "sem permissão" pela URL; o placeholder `ModuleUnderConstruction` saiu da feature.
### Decisões
- Revisão 1 da spec: calendário real (24/11/2026 é terça), textos derivados, filtro de situação sobre uma página de até 100 rotinas, padrões do sistema no celular.

## 2026-11-25 — Stock-Count 06 Conferência, recontagem, validação e corretiva
**Módulos afetados:** stock-count (backend)
### Adicionado
- `GET /executions/{id}/result` e `/result/summary` (a partir do envio): esperado, físico, diferença, percentual e, só para o admin, valor estimado; faltas e sobras separadas, líquido, acuracidade sem tolerância e itens sem custo fora das somas. O estoquista recebe outro schema, sem nenhum campo de valor, e não filtra por custo (`RESULT_FILTER_NOT_ALLOWED`).
- `POST .../items/{item_id}/recount` (admin): nova rodada com referência e marcador de agora, reatribuição opcional, execução de volta a `in_progress`; `GET .../rounds` (admin) e `GET .../lots` (semi-preparado, só leitura).
- `POST /executions/{id}/validate` (admin): reavalia o movimento, exige aceitar os itens movidos (`MOVED_ITEMS_NOT_ACKNOWLEDGED`), grava as causas em lista fechada e conclui; concluída é imutável. `POST /executions/{id}/corrections`: contagem avulsa ligada à original, uma ativa por vez.
- `GET /executions/{id}/events` (trilha, do mais novo ao mais antigo) e `accuracy` na lista de execuções.
- Nenhuma rota do módulo escreve em `stock_movements` (decisão 1; caso 34).
### Decisões
- Revisão 2 da spec: execução concluída ou cancelada responde `EXECUTION_STATUS_INVALID` também na recontagem; o resultado lista só os contados.

## 2026-11-25 — Stock-Count 05 Medição
**Módulos afetados:** stock-count (backend)
### Adicionado
- `GET /executions/{id}/items` (filtros de grupo congelado, situação, busca por nome ou SKU e movimento) e `GET .../items/{item_id}`: cópias congeladas do insumo, fardos ativas lidas na hora, grupos, parcelas, total na unidade de exibição, exclusão, movimento e outras contagens abertas. Na contagem cega não existe o campo `expected`; na aberta, só durante a medição.
- `PATCH .../items/{item_id}`: o responsável efetivo substitui as parcelas (unidade ou fardo, zero válido, fator guardado, quantidade na base sem arredondar), com controle de versão (`409 ITEM_VERSION_CONFLICT`).
- `POST .../items/{item_id}/exclude` (admin, com motivo e evento `item_excluded`) e `POST /executions/{id}/submit` (bloqueia pendentes e contagem sem item contável; fecha as rodadas com o marcador do livro-razão e marca o movimento, sem bloquear; evento `submitted`).
### Decisões
- Revisão 2 da spec: a regra de exatidão na base é repetida no módulo (não está no contrato do `inventory`); o caso 09 testa 0,5 g.

## 2026-11-25 — Stock-Count 04 Execução
**Módulos afetados:** stock-count (backend)
### Adicionado
- Contagem avulsa: `POST /executions/preview` (resumo deduplicado, sem gravar) e `POST /executions` por `all`, `categories`, `groups` ou `items` (rascunho com a composição congelada, ou já iniciada com `start`); o estoquista só cria para si e cega.
- Ocorrência de rotina: `POST /routines/{id}/occurrences` (hoje ou a atrasada, idempotente, uma aberta por rotina) e `.../occurrences/cancel` (hoje, a atrasada ou até 30 dias à frente, com motivo).
- Ciclo de vida: `POST /executions/{id}/start` (rodada 1 de cada item com saldo, custo e marcador do livro-razão do momento), `/assign` (admin) e `/cancel` (admin ou o próprio responsável), com os eventos `started`, `assigned`, `cancelled` e `day_cancelled`.
- `GET /executions` (filtros de situação, escopo, rotina, responsável, período, origem e busca; progresso, `moved_count`, `day_cancelled`, `corrects` e `corrected_by`) e `GET /executions/{id}` (grupos congelados com progresso, `overlaps` e `last_saved_at`). Nenhuma resposta traz saldo, custo ou diferença.
### Decisões
- Revisão 2 da spec: regras da seleção e do preview, ordem das checagens da ocorrência, cancelar o dia consome um código.

## 2026-11-25 — Stock-Count 03 Rotinas, agenda e Visão Geral
**Módulos afetados:** stock-count (backend)
### Adicionado
- Rotinas em `/api/v1/stock-count/routines`: lista (busca por rotina, grupo ou insumo; filtros `group_id`, `status`, `frequency` e `responsible_id`; ativas primeiro), detalhe com `modality_locked`, criação, edição (mudar o calendário reposiciona `starts_on` para hoje) e `PATCH /status` (retomar também reposiciona). A modalidade trava depois da primeira contagem iniciada (`409 ROUTINE_MODALITY_LOCKED`).
- Recorrência pura (`services/recurrence.py`): diária, semanal por dias ISO, quinzenal pela âncora e mensal com o último dia do mês curto; `local_today` no fuso da rotina.
- Agenda virtual (`GET /schedule`, até 31 dias entre 90 para trás e 30 à frente) e Visão Geral (`GET /overview`), calculadas na leitura sem gravar: só a atrasada mais recente depois da última execução gravada; "não realizadas" derivadas; rotina pausada sem ocorrência virtual; `can_start` e `blocked_by` pela execução aberta e pelo papel.
- Formulário: `POST /routines/preview` (próximas três datas, insumos únicos e repetidos) e `GET /responsibles` (admin e estoquista ativos), só do admin.
### Decisões
- Revisão 2 da spec: responsáveis incluem membros pendentes de primeiro acesso; frequência nova apaga o campo da antiga não enviado; validação do calendário resultante como `VALIDATION_ERROR`.

## 2026-11-25 — Stock-Count 02 Grupos
**Módulos afetados:** stock-count (backend)
### Adicionado
- `/api/v1/stock-count/groups`: `GET` (lista paginada com busca por nome, descrição ou insumo, filtro de categoria pelos insumos ativos, `status` padrão `all` com ativos primeiro, rotinas ligadas até 3 e `routine_count`, `last_changed_by_name`), `GET /options` (ativos, até 200), `GET /{id}` (insumos na ordem com SKU, categoria, tipo, unidade e situação; `active_item_count`; rotinas completas), `POST`, `PATCH /{id}` (troca o conjunto na ordem recebida) e `PATCH /{id}/status` (idempotente). Leitura para admin e estoquista; escrita só do admin.
- Erros `GROUP_NOT_FOUND`, `GROUP_NAME_TAKEN`, `GROUP_LIMIT_REACHED`, `GROUP_ITEM_DUPLICATED`, `GROUP_ITEM_NOT_FOUND` e `GROUP_ITEM_INACTIVE` (insumo inativo, novo ou já ligado, bloqueia salvar a lista).
### Decisões
- Revisão 2 da spec: os casos 25 e 26 sem código de grupo; `null` em `name` e `item_ids` é `422`; insumo apagado durante a gravação vira `GROUP_ITEM_NOT_FOUND`.

## 2026-11-25 — Stock-Count 01 Fundação do módulo
**Módulos afetados:** stock-count (backend)
### Adicionado
- Módulo `backend/src/modules/stock_count/` sem rotas: constantes (fuso `America/Sao_Paulo`, limites, `format_code` do `CT-NNNN`), `member_dependency` (admin e estoquista), ajudante de erros, `public.py` vazio, pastas `routers/`, `schemas/` e `services/` e README de código.
- Doze tabelas (`stock_count_groups`, `_group_items`, `_routines`, `_routine_groups`, `_executions`, `_execution_groups`, `_items`, `_execution_group_items`, `_rounds`, `_measurements`, `_events`, `_counters`) com os `CHECK`s e os índices únicos parciais (rotina e data, uma aberta por rotina, uma correção ativa, uma rodada viva por item). Migração `5a09cf00f85f`, cujo `downgrade` recusa apagar histórico de contagem.
- Contador `CT` por empresa (`next_code_number`, upsert com `RETURNING`).
- `/api/v1/stock-count` em `NO_STORE_PREFIXES`; models registrados no `alembic/env.py`.
### Decisões
- Revisão 2 da spec: `CHECK`s de posição e índices nas chaves estrangeiras além da lista; `created_at` nas medições; sem `uq_stock_count_routines_company_code` (o código da rotina saiu na Revisão 1). O `downgrade -1` da migração ficou sem validar nesta sessão (comando bloqueado pela permissão do ambiente).
