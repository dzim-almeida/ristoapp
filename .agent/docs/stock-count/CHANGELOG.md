# Stock-Count — Histórico de alterações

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
- `GET /executions/{id}/items` (filtros de grupo congelado, situação, busca por nome ou SKU e movimento) e `GET .../items/{item_id}`: cópias congeladas do insumo, embalagens ativas lidas na hora, grupos, parcelas, total na unidade de exibição, exclusão, movimento e outras contagens abertas. Na contagem cega não existe o campo `expected`; na aberta, só durante a medição.
- `PATCH .../items/{item_id}`: o responsável efetivo substitui as parcelas (unidade ou embalagem, zero válido, fator guardado, quantidade na base sem arredondar), com controle de versão (`409 ITEM_VERSION_CONFLICT`).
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
