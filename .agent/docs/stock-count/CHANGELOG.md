# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-18: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Correções da contagem: erros e visual
**Módulos afetados:** stock-count (frontend)
### Corrigido
- Conferência: o pote não encontrado não oferece mais "Descartada" (o servidor recusava só na validação).
- Conferência: prévia dos descartes recusada ou sem resposta bloqueia "Validar e baixar", com aviso e "Tentar novamente".
- Medição: os filtros por situação acompanham o que foi salvo (o medido sai de "Pendentes" ao voltar e aparece em "Contados"), a troca de aba não mostra a lista da aba anterior e o salvamento de quem já saiu da tela atualiza lista e contadores.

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
Troca de terminologia nos textos, nas mensagens da API, nos testes, nas specs e nos docs deste módulo, sem mudança de comportamento. Detalhes no [Inventory](../inventory/CHANGELOG.md).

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
