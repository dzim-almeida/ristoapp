# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-21: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Stock-Count 71: reabrir um grupo enviado
**Módulos afetados:** stock-count (backend, com migração `a7d2c9f4b1e3`, e frontend).
### Adicionado
- "Reabrir grupo" (`POST /stock-count/executions/{id}/cards/{card_id}/reopen`): o responsável do grupo ou o administrador, enquanto a contagem não foi finalizada. Voltam a abrir só os itens fechados pelo último envio; medições, etiquetas lidas e a marca de estoque ficam. Evento "Grupo reaberto" na trilha.
### Alterado
- Os textos que mandavam pedir a recontagem para corrigir um grupo enviado agora falam da reabertura; depois da finalização, continuam falando da recontagem. A mensagem da API para um item já enviado (`ITEM_NOT_EDITABLE`) também mudou.
### Decisões
- Revisa, por pedido do usuário, as decisões 194 e 197 da remodelagem e a linha da ADR-004.

## 2026-12-31 — Stock-Count 70: modo medição no celular
**Módulos afetados:** stock-count (frontend).
### Adicionado
- "Medir um por vez", só no celular e com o grupo editável (estoquista, administrador e cozinheiro): um insumo por vez, teclado numérico na tela, ajuste rápido, unidades e fardos em um toque, soma de quantidades, "Pular" e "Próximo item". No fim: medir os pulados, enviar o grupo, ir ao próximo ou sair. O endereço guarda o modo (`?modo=medicao`).
### Corrigido
- "Medir de novo" do insumo que não é semi-preparado, depois de "O estoque deste insumo mudou durante a medição", falhava sempre. Agora a próxima medição reinicia o insumo.
- Leitura de etiquetas: o peso do pote diz o insumo e o lote (antes, "Porção 1"), o pote lido mostra a unidade do peso, e a instrução da câmera aparece uma vez só (Revisão 4).
### Decisões
- Unidades e fardos ficam todos numa linha que desliza para o lado, sem "Mais" (Revisão 3).
- O botão de entrada fica logo abaixo do título, e "Ler etiquetas" é secundário enquanto ele aparece (Revisão 2).
- O que está sendo digitado só vai ao servidor em "Próximo item", ao voltar, sair ou trocar de app; "Pular" descarta. "Próximo grupo" exige insumo pendente.

## 2026-12-31 — Sales 43: seeds de verificação voltam a rodar
**Módulos afetados:** stock-count (`backend/scripts`, só dados de teste).
### Corrigido
- `seed_count_and_label.py` e `seed_cmv_cycles.py` voltam a terminar num banco limpo: grupos das categorias de ficha, grupos de insumo no lugar dos de contagem, nome e envio por cartão, leitura por QR da estoquista e perda declarada num aparelho da cozinha.

## 2026-12-31 — Stock-Count 69: faturamento a confirmar e nome da cobertura (frontend)
**Módulos afetados:** stock-count (frontend). Só aparece com a leitura das vendas ligada.
### Alterado
- O ciclo sem CMV % por faturamento a confirmar diz qual lançamento confirmar, com o link no código; "Com ficha" vira "Faturamento com ficha ou revenda", no ciclo e no CMV do período.

## 2026-12-31 — Stock-Count 68: motivo "faturamento a confirmar" (backend)
**Módulos afetados:** stock-count (backend). Sem migração; a leitura segue desligada.
### Adicionado
- `sales.reasons` pode trazer `incomplete_value`, com os lançamentos em `sales.postings_incomplete_value`: o ciclo fica sem CMV % até o faturamento ser confirmado no lançamento, e não entra na soma do período. O CMV em R$ não muda.

## 2026-12-31 — Stock-Count 67: relatório da contagem com gráficos
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Aba "Contagem" no relatório de toda contagem validada: números da contagem e maiores faltas e sobras; diferença por grupo e por categoria, com os recontados; saiu e previsto pelas produções, com as perdas declaradas; evolução da acuracidade. Cada bloco carrega e falha sozinho.
### Alterado
- O CMV do ciclo e o "Consumo por insumo" ficam na aba "Ciclo" (`?aba=ciclo`), que só aparece quando a contagem fecha ciclo. O relatório abre na aba "Contagem".
### Corrigido
- A contagem completa que não fecha ciclo não diz mais "Contagem parcial" no relatório.
### Decisões
- A acuracidade só se compara com contagens do mesmo tipo (completa ou parcial). O insumo de uso direto em prato fica fora da comparação com as produções (decisão 118).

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

