# Stock-Count 04 — Execução: avulsa, ocorrência de rotina, composição congelada e ciclo de vida

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 03](SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md), [Inventory 27](../../inventory/completed/SPEC-27-STOCK-COUNT-READS-INVENTORY.md) |
| Bloqueia     | Stock-Count 05, Stock-Count 06 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 2, 10, 11, 12, 13, 16, 17, 21, 22, 23, 24, 25, 33; proposta v2 RF-04, RF-05 e RF-08 |

> **Revisão (2026-12-21) — remodelagem da contagem:** a [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) acrescenta `name` (obrigatório) ao corpo de `POST /executions` e `name`, `display_name` e o responsável de cada cartão à saída da execução.

> **Revisão 5 (2026-12-02) — série da contagem e da etiqueta:** a [Stock-Count 16](./SPEC-16-VALIDATE-AND-WRITE-OFF-STOCK-COUNT.md) grava o **corte** (`cut_at`) no primeiro envio; recontar e reenviar não o move (decisão 119). A lista de execuções ganha `cut_at`, `completeness` e `missing_items`.

> **Revisão 4 (2026-12-01) — série da contagem e da etiqueta:** a [Stock-Count 25](./SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) põe os inativos com saldo no escopo "todos" e recusa a ocorrência acima de 1.000 itens com `COUNT_TOO_MANY_ITEMS`.

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Stock-Count 15](./SPEC-15-MARKER-LABELS-STOCK-COUNT.md) muda a referência da rodada, que fica só como histórico: o resultado usa o marco do primeiro salvamento.

> **Revisão 1 (2026-11-25) — sessão de Figma:** (1) **Sem código de rotina e de grupo** (acordo, decisão 18 revisada): `routine` vira `{id, name}` e os grupos congelados perdem o `code` em `ExecutionListOut`, `ExecutionOut` e `PreviewOut`; o `CT-NNNN` fica. (2) **Lista de execuções** (tela 2 e histórico da rotina, tela 8): filtro `origin` (`routine` · `ad_hoc` · `correction`), `origin`, `moved_count` ("1 item movimentado") e `day_cancelled` ("Dia cancelado") em `ExecutionListOut`. (3) **Aviso de outra contagem aberta** (tela 15, achado 5.3): `ExecutionOut.overlaps` soma, por outra execução aberta, quantos insumos desta contagem estão nela. (4) **"Salvo automaticamente às 07:48":** `ExecutionOut.last_saved_at`. (5) **Evento `started`** gravado ao iniciar (a trilha do resultado mostra "Contagem iniciada"; Stock-Count 01, revisão 1). O §4 a §6, o §9 e os casos 29 e 51 a 58 valem com essas mudanças.

> **Revisão 2 (2026-11-25) — implementação:** (1) **Seleção:** no escopo `items`, id desconhecido ou de outra empresa é `SELECTION_INVALID` e o inativo é pulado e contado; no escopo `categories`, a categoria precisa estar entre as ativas da empresa (`list_category_options`), senão `SELECTION_INVALID`. O `POST /executions/preview` não recusa por tamanho nem por vazio: devolve `too_large` e `item_count` (no `all`, lido até 1.001); o `item_count` de cada grupo é o dos insumos ativos dele, antes de deduplicar. (2) **Falha ao gravar a composição:** a violação da chave do insumo vira `422 SELECTION_INVALID` e o contador volta junto (tudo num `begin_nested`). (3) **Ordem das checagens de `POST /routines/{id}/occurrences`:** rotina pausada; papel (estoquista só como responsável padrão, `NOT_RESPONSIBLE`; `responsible_id` de outro, `EXECUTION_ACTION_FORBIDDEN`); execução já gravada da data (devolve com `200`, ou `OCCURRENCE_CANCELLED` se o dia foi cancelado); data iniciável; execução aberta; responsável. A rotina fica travada (`FOR UPDATE`) e os índices únicos são a última barreira. (4) **Cancelar o dia** consome um número `CT` (a coluna é obrigatória) e grava o evento com `details = {"scheduled_for": <data>}`; o responsável da linha é o padrão da rotina. (5) **Lista:** a busca casa o código (`CT-0042` ou `42`), o nome da rotina e o do grupo congelado (`ILIKE`, sem tirar acento) e, por `search_item_ids`, os insumos; `corrected_by` é a correção não cancelada. (6) Casos 32 e 44: pela D1 da Stock-Count 03, a atrasada é a data perdida mais recente **depois** da última gravada; por isso o 32 não grava a execução de hoje antes, e o 44 cancela a atrasada antes de hoje. O caso 58 confere o id do grupo congelado; o filtro `group_id` dos itens é da Stock-Count 05. (7) **Fora da lista:** `CodeRefOut` foi para `schemas/common.py` (a agenda da Stock-Count 03 também o usa); a fixture `make_execution` passou a pegar o número do contador do módulo. (8) Qualquer execução cancelada da data (iniciada ou não) faz o iniciar responder `OCCURRENCE_CANCELLED` e o cancelar devolver `200`; a busca por nome de rotina e de grupo ignora acentos (`translate`, como o histórico do `sales`).

> **Revisão 6 (2026-12-13) — grupos que contam no CMV ([Stock-Count 35](./SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md)):** `scope="all"` traz só os insumos contáveis dos grupos do inventory que contam no CMV; sem nenhum grupo marcado, `422 COUNT_NO_CMV_GROUPS`.

> **Revisão (2026-12-21) — Stock-Count 51:** só o admin cancela (a regra do estoquista responsável sai); `reassign` da execução troca só o responsável da execução, sem levar os cartões. Ver [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md).

> **Revisão (2026-12-21) — Stock-Count 52:** os escopos de `SelectionBody` são `all`, `item_groups` (grupos de insumo do inventory) e `items`; `categories` e `groups` (grupos de contagem) respondem `422 VALIDATION_ERROR` ao abrir (as contagens antigas seguem legíveis). Toda contagem nova nasce dividida em cartões pelos grupos de insumo, cada um com um responsável (`cards` no corpo, padrão o da contagem). Ver [Stock-Count 52](./SPEC-52-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md).

---

## 1. Objetivo

Criar e conduzir a **execução**: a contagem avulsa, a ocorrência de uma rotina (iniciar e cancelar o dia), a **composição congelada** (grupos, itens, ordem e dados do insumo), a primeira **rodada** de cada item com sua referência de estoque, e as ações de ciclo de vida: iniciar, assumir (reatribuir) e cancelar. A medição é a Stock-Count 05; a conferência e a validação, a 06.

## 2. Escopo

**Dentro do escopo**
- `GET /executions` (lista e histórico) e `GET /executions/{id}`; `POST /executions/preview`, `POST /executions`, `/start`, `/assign`, `/cancel`; `POST /routines/{id}/occurrences` e `.../occurrences/cancel`; composição; rodada inicial; eventos `assigned`, `cancelled` e `day_cancelled`; erros; testes.

**Fora do escopo**
- Medir, excluir item e enviar (Stock-Count 05); recontar, validar e corrigir (06); tela (Stock-Count 07 a 12); notificação ao responsável (acordo §7.2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/routers/executions.py` | criar | Rotas das execuções e das ocorrências (§4) |
| `backend/src/modules/stock_count/schemas/executions.py` | criar | Requests, query e `*Out` (§5) |
| `backend/src/modules/stock_count/services/composition.py` | criar | Monta e congela a composição (§6.1) |
| `backend/src/modules/stock_count/services/executions.py` | criar | Casos de uso (§6.2) |
| `backend/src/modules/stock_count/services/access.py` | criar | Regras de quem pode agir (§6.3) |
| `backend/src/modules/stock_count/services/events.py` | criar | `record_event` (§6.4) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Consultas e escritas de execuções (§6.5) |
| `backend/src/modules/stock_count/errors.py` | alterar | Fábricas de erro (§6.6) |
| `backend/src/main.py` | alterar | `include_router(stock_count_executions_router)` |
| `backend/src/modules/stock_count/README.md` | alterar | Resumo das pastas, se mudar |
| `backend/tests/modules/stock_count/test_executions_api.py` | criar | Casos 01 a 30 |
| `backend/tests/modules/stock_count/test_occurrences_api.py` | criar | Casos 31 a 50 |

Conferido no código (2026-11-24):
- Contratos de leitura: `get_stock_items` (nome, `sku` depois da Inventory 27, categoria, tipo, unidade, `is_active`), `list_active_item_ids`, `get_stock_markers` (Inventory 27) e `search_item_ids` (`inventory/public.py`). O módulo não consulta tabelas do `inventory`.
- Membro apto: `auth.public.get_active_member_by_user` devolve `MemberInfo.role` e `name` (`auth/members.py:132-139`).
- A tabela `stock_count_executions` já traz os índices únicos que sustentam a idempotência e a "uma aberta por rotina" (Stock-Count 01 §6.1); aqui eles viram `409`/resposta idempotente.
- Padrão de idempotência sob corrida do projeto: o `IntegrityError` da constraint é capturado, a transação revertida e o registro existente relido (`inventory/services/movements.py:388`, `_REVERSAL_UNIQUE_INDEX`).
- Rotas com ação fora do CRUD usam `POST /{recursos}/{id}/{acao-em-kebab}` e `200` (`api-contract.md` §2).

## 4. Contrato da API

Prefixo `/api/v1/stock-count`, `no-store`, `member_dependency` em todas. Quem pode agir está na decisão 13 e no §6.3.

| Método e rota | Quem | Sucesso | Corpo |
|---------------|------|---------|-------|
| `GET /executions` | admin, estoquista | `200` | `PaginatedResponse[ExecutionListOut]` |
| `GET /executions/{execution_id}` | admin, estoquista | `200` | `SuccessResponse[ExecutionOut]` |
| `POST /executions/preview` | admin, estoquista | `200` | `SuccessResponse[PreviewOut]` (não grava) |
| `POST /executions` | admin; estoquista (a própria) | `201` | `SuccessResponse[ExecutionOut]` (`draft`, ou `in_progress` com `start: true`) |
| `POST /executions/{execution_id}/start` | responsável ou admin | `200` | `SuccessResponse[ExecutionOut]` |
| `POST /executions/{execution_id}/assign` | admin | `200` | `SuccessResponse[ExecutionOut]` |
| `POST /executions/{execution_id}/cancel` | admin; estoquista (a própria) | `200` | `SuccessResponse[ExecutionOut]` |
| `POST /routines/{routine_id}/occurrences` | admin; estoquista responsável | `201` (nova) ou `200` (já existia) | `SuccessResponse[ExecutionOut]` (`in_progress`) |
| `POST /routines/{routine_id}/occurrences/cancel` | admin | `201` (ou `200` se o dia já estava cancelado) | `SuccessResponse[ExecutionOut]` (`cancelled`) |

`POST /executions/preview` é declarada antes de `/{execution_id}`.

**Erros:**

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `EXECUTION_NOT_FOUND` | `404` | Id inexistente ou de outra empresa | "Contagem não encontrada." |
| `EXECUTION_STATUS_INVALID` | `409` | A ação não vale na situação atual | "Esta contagem está {situação} e não aceita esta ação." |
| `NOT_RESPONSIBLE` | `403` | Quem não é o responsável tenta iniciar ou agir | "Só o responsável por esta contagem pode fazer isso. Peça ao administrador para atribuí-la." |
| `EXECUTION_ACTION_FORBIDDEN` | `403` | Papel sem direito: estoquista escolhendo modalidade aberta, outro responsável ou cancelando a de outro | "Você não pode fazer esta ação." |
| `RESPONSIBLE_INVALID` | `422` | Responsável inexistente, inativo ou cozinheiro (`field: responsible_id`) | "Escolha um responsável ativo (administrador ou estoquista)." |
| `SELECTION_INVALID` | `422` | Id de categoria, grupo ou insumo desconhecido, de outra empresa ou grupo inativo (`field`) | "Algum item da seleção não existe ou está inativo." |
| `SELECTION_EMPTY` | `422` | A composição fica sem nenhum insumo ativo | "Nenhum insumo ativo na seleção." |
| `SELECTION_TOO_LARGE` | `422` | Mais de 1.000 insumos | "A seleção passa de 1.000 insumos. Divida em mais de uma contagem." |
| `ROUTINE_NOT_FOUND` | `404` | Rotina inexistente ou de outra empresa | (da Stock-Count 03) |
| `ROUTINE_PAUSED` | `409` | Iniciar ou cancelar dia de rotina pausada | "A rotina está pausada. Retome-a para iniciar." |
| `ROUTINE_NO_ACTIVE_GROUPS` | `422` | A rotina não tem nenhum grupo ativo, no momento de iniciar (sem `field`) | "A rotina não tem grupo ativo. Revise a rotina." |
| `OCCURRENCE_INVALID_DATE` | `422` | A data não é iniciável: fora da regra, no futuro, ou não é a de hoje nem a atrasada (`field: scheduled_for`); no cancelamento, passada que não é a atrasada | "Esta data não pode ser iniciada." |
| `OCCURRENCE_BLOCKED_BY_OPEN` | `409` | A rotina já tem uma contagem aberta | "Conclua ou cancele a contagem {código} antes de iniciar outra desta rotina." |
| `OCCURRENCE_CANCELLED` | `409` | O dia já foi cancelado e se tenta iniciar | "Este dia foi cancelado." |
| `OCCURRENCE_ALREADY_STARTED` | `409` | Cancelar um dia que já tem execução em andamento ou concluída | "Este dia já foi iniciado e não pode ser cancelado." |
| `VALIDATION_ERROR` | `422` | Corpo fora do schema (motivo curto, seleção incoerente com `scope`) | (do `core`) |

## 5. Schemas (`schemas/executions.py`, `extra="forbid"`)

```python
class SelectionBody(BaseModel):
    scope: Literal["all", "categories", "groups", "items"]
    category_ids: Annotated[list[uuid.UUID], Field(min_length=1)] | None = None   # scope=categories
    group_ids: Annotated[list[uuid.UUID], Field(min_length=1)] | None = None       # scope=groups
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None  # scope=items

class CreateExecutionRequest(SelectionBody):
    responsible_id: uuid.UUID | None = None         # admin only; default: the caller
    modality: Modality | None = None                # admin only; default: blind
    instructions: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=TEXT_MAX_LENGTH)] = None
    start: bool = False                             # create and start in one transaction

class OccurrenceRequest(BaseModel):
    scheduled_for: date
    responsible_id: uuid.UUID | None = None         # admin only; default: the routine's responsible

class OccurrenceCancelRequest(BaseModel):
    scheduled_for: date
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)]

class AssignRequest(BaseModel):
    responsible_id: uuid.UUID

class CancelRequest(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)]
```

Um validator exige que só o campo do `scope` venha preenchido (`all` não leva nenhum).

`ListExecutionsQuery(PaginationParams)`: `status`, `scope`, `routine_id`, `responsible_id`, `date_from`, `date_to` (sobre a data prevista da rotina ou, na avulsa, o dia local de criação), `origin` (`routine`: veio de rotina; `correction`: corrige outra contagem; `ad_hoc`: avulsa que não corrige nenhuma), `search` (código, nome da rotina, nome do grupo ou do insumo) e `sort` (`-created_at` padrão, `created_at`, `-scheduled_for`; desempate por `id`).

Saídas:

| Schema | Campos |
|--------|--------|
| `ProgressOut` | `total`, `counted`, `pending`, `excluded` |
| `ExecutionListOut` | `id`, `code` ("CT-0042"), `scope`, `origin` (`routine` · `ad_hoc` · `correction`), `status`, `modality`, `routine` (`{id, name}` ou `null`), `scheduled_for`, `responsible` (`{id, name}`), `progress`, `moved_count` (itens com movimento durante a contagem, nas rodadas vivas; 0 antes do envio), `day_cancelled` (verdadeiro na execução `cancelled` de rotina que nunca foi iniciada), `created_at`, `started_at`, `submitted_at`, `validated_at`, `cancelled_at`, `corrects` (`{id, code}` ou `null`), `corrected_by` (`{id, code}` ou `null`) |
| `ExecutionOut` | `ExecutionListOut` + `timezone`, `instructions`, `created_by_name`, `validated_by_name`, `cancelled_by_name`, `cancel_reason`, `last_saved_at` (a última medição gravada, ou `null`), `groups: list[GroupProgressOut]` (`{id, name, position, total, counted, excluded}`; `id` é o do grupo **congelado**), `overlaps` (`[{execution: {id, code}, item_count}]`: outras contagens abertas que têm insumos desta; vazio sem sobreposição) |
| `PreviewOut` | `item_count`, `skipped_inactive`, `groups` (`[{id, name, item_count}]`, vazio fora de `groups`), `too_large` |

Sem `company_id`. Quantidades, saldos e custos **nunca** aparecem aqui (cabe à Stock-Count 05 e 06, que respeitam a contagem cega).

## 6. Especificação técnica

### 6.1. `services/composition.py`

`compose(session, ctx, selection) -> Composition` (`groups: list[FrozenGroup]`, `items: list[FrozenItem]`, `skipped_inactive: int`):
- `all`: `list_active_item_ids(ctx, limit=EXECUTION_ITEMS_MAX + 1)`; `categories`: o mesmo com `category_ids` (id desconhecido → `SELECTION_INVALID`); `items`: `item_ids` na ordem recebida, sem repetidos; `groups`: grupos ativos pedidos (inativo ou desconhecido → `SELECTION_INVALID`), seus insumos na ordem do grupo.
- Rotina: os grupos **ativos** da rotina, na ordem dela (`position`); se não sobrar grupo ativo, `ROUTINE_NO_ACTIVE_GROUPS`.
- Em grupos e rotinas, um insumo em mais de um grupo vira **um** `FrozenItem`, na posição da primeira aparição; cada grupo guarda a lista dos seus insumos (associação item–grupo).
- `get_stock_items` traz nome, `sku`, categoria, tipo, unidade e `is_active`; insumo **inativo ou ausente** é pulado e contado em `skipped_inactive`. `SELECTION_EMPTY` se nada sobra; `SELECTION_TOO_LARGE` se passa de 1.000.

### 6.2. `services/executions.py`

- `preview(session, ctx, body)`: `compose` sem gravar; devolve `PreviewOut`.
- `create_ad_hoc(session, ctx, body)`: o estoquista só cria para si, em modalidade `blind` (`EXECUTION_ACTION_FORBIDDEN` se mandar `responsible_id` de outro ou `modality: open`); o admin escolhe (responsável validado por `get_active_member_by_user`, `RESPONSIBLE_INVALID`). Congela a composição (`_freeze`: grava `stock_count_execution_groups`, `stock_count_items` com as cópias e `position`, e `stock_count_execution_group_items`), com `status = draft`, `scope`, código `CT-NNNN` (`next_code_number(company_id=...)`, Stock-Count 01 §6.3), `timezone = DEFAULT_TIMEZONE`, `responsible_name`, `created_by_name`. Com `start: true`, chama `_start`.
- `start(session, ctx, execution_id)`: trava a execução; só `draft` (se já `in_progress`, **devolve a execução com `200`**: reenviar não duplica, RNF-02); só o responsável ou o admin; `_start` lê `get_stock_markers` de todos os itens (uma consulta) e cria a **rodada 1** de cada item (`kind=initial`, `status=open`, `reference_balance`, `reference_average_cost`, `ledger_marker_start = entry_number`, `started_at = now`); muda a execução para `in_progress` com `started_at` e grava o evento `started` (`details = {"scope": <escopo>, "modality": <modalidade>, "items": <n>}`).
- `start_occurrence(session, ctx, routine_id, body)`: trava a rotina (`FOR UPDATE`); `ROUTINE_PAUSED`; valida a data pelo cálculo da Stock-Count 03 (só **hoje** ou a **atrasada**: `OCCURRENCE_INVALID_DATE`); se já existe execução da data: `in_progress`, `awaiting_validation` ou `completed` → devolve essa execução com `200`; `cancelled` → `OCCURRENCE_CANCELLED`; se a rotina tem outra execução aberta → `OCCURRENCE_BLOCKED_BY_OPEN` com o código; o estoquista só se for o responsável padrão (`NOT_RESPONSIBLE`); o responsável efetivo é o `responsible_id` do admin ou o padrão da rotina (`RESPONSIBLE_INVALID` se o padrão foi desativado e o admin não informou outro, mensagem "O responsável padrão foi desativado. Escolha outro."). Cria a execução (`scope=routine`, cópias do nome e do código da rotina, `instructions` e `modality` da rotina) já `in_progress`, congela, abre as rodadas e grava o evento `started`; `201`. A corrida entre dois cliques cai no `uq_stock_count_executions_routine_date` (relê e devolve a existente, `200`) ou no `uq_stock_count_executions_open_per_routine` (`OCCURRENCE_BLOCKED_BY_OPEN`).
- `cancel_occurrence(session, ctx, routine_id, body)` (só admin): trava a rotina; data permitida: hoje, a atrasada ou uma futura dentro de 30 dias que a regra prevê (`OCCURRENCE_INVALID_DATE` nas demais); grava uma execução `cancelled` sem itens (`scope=routine`, `started_at` nulo, motivo, quem e quando) e o evento `day_cancelled`; se já está cancelada, `200` com ela; se já tem execução em outra situação, `OCCURRENCE_ALREADY_STARTED`. Rotina pausada: `ROUTINE_PAUSED`.
- `assign(session, ctx, execution_id, body)` (só admin): situações `draft`, `in_progress` e `awaiting_validation`; novo responsável validado como acima; se for o mesmo, `200` sem evento; troca `responsible_id` e `responsible_name`, e grava o evento `assigned` com `details = {"from": <name>, "to": <name>}`. A autoria das medições anteriores não muda.
- `cancel(session, ctx, execution_id, body)`: situações `draft`, `in_progress` e `awaiting_validation`; admin cancela qualquer uma, estoquista a que ele é responsável (`EXECUTION_ACTION_FORBIDDEN` nas outras); preenche `cancelled_at`, `cancelled_by`, `cancelled_by_name`, `cancel_reason`; mantém itens, rodadas e medições; evento `cancelled`; se já `cancelled`, `200` com a mesma execução.
- `list_executions` e `get_execution`: filtros e ordem no SQL; o `progress` e o das listas por grupo vêm de contagens agregadas de `stock_count_items` e de `stock_count_execution_group_items` (sem consulta por execução); `corrects` e `corrected_by` por `LEFT JOIN` próprio. A busca por insumo usa `search_item_ids` e filtra as execuções que têm esses insumos. `moved_count` conta as rodadas vivas com `moved_during_count` verdadeiro, em lote; `origin` se deduz de `routine_id` e `corrects_execution_id`; `day_cancelled` de `status = cancelled` com `routine_id` e sem `started_at`. No detalhe, `last_saved_at` é o `MAX(created_at)` das medições da execução e `overlaps` vem de uma consulta que cruza os insumos desta execução com os de outras em `draft`, `in_progress` ou `awaiting_validation` (uma linha por execução, com o total em comum).

### 6.3. `services/access.py`

`require_responsible(execution, ctx)` (admin sempre passa nas ações do §6.2 que o permitem; para medir, ver Stock-Count 05) e `can_cancel(execution, ctx)`. Centraliza as regras para API e testes.

### 6.4. `services/events.py`

`record_event(session, ctx, *, execution_id, event_type, count_item_id=None, reason=None, details=None)`: só `INSERT`, com `actor_name = ctx.name`. É o único ponto que grava em `stock_count_events` (D3 da Stock-Count 01).

### 6.5. `database/repository.py`

`add_execution`, `get_execution(..., for_update)`, `list_executions`, `executions_progress(ids)`, `groups_progress(ids)`, `add_frozen(groups, items, links)`, `add_rounds`, `get_open_execution_of_routine`, `get_execution_by_routine_date`, `update_execution_status`. Todas filtram por `company_id`; nenhuma faz `commit`.

### 6.6. `errors.py`

Fábricas para todos os códigos da tabela do §4 (`execution_not_found`, `execution_status_invalid(status_label)`, `not_responsible`, `execution_action_forbidden`, `responsible_invalid`, `selection_invalid`, `selection_empty`, `selection_too_large`, `routine_paused`, `occurrence_invalid_date`, `occurrence_blocked_by_open(code)`, `occurrence_cancelled`, `occurrence_already_started`). `routine_not_found` e `routine_no_active_groups` já existem (Stock-Count 03); esta spec dá à segunda o parâmetro `field` (padrão `"group_ids"`, como na criação da rotina) e a chama com `field=None` ao iniciar uma ocorrência.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Avulsa nasce `draft` com a composição congelada; a **referência de estoque** só é lida no `start` | O saldo de referência tem de ser o do momento da medição (decisão 6); o rascunho permite o admin preparar e atribuir antes |
| D2 | `start: true` cria e inicia na mesma transação | O estoquista que abre a contagem para si não precisa de dois cliques |
| D3 | Iniciar de novo uma execução em andamento devolve `200` com ela | Idempotência (RNF-02) sem criar erro para o duplo clique |
| D4 | Só a ocorrência de hoje ou a atrasada se inicia | Decisão 11; datas antigas viram "não realizadas" |
| D5 | Cancelar dia aceita datas futuras até 30 dias | Feriado e fechamento se registram com antecedência (RF-03) |
| D6 | O estoquista só cria avulsa para si, cega, e só inicia ocorrência de que é responsável padrão | Matriz de papéis (decisão 13) e modalidade aberta só do admin (decisão 17) |
| D7 | `assign` aceita `awaiting_validation` | Uma recontagem devolve a execução ao fluxo e o admin pode precisar reatribuí-la (decisão 30, lida na Stock-Count 06) |
| D8 | A lista não traz saldo nem valor | Evita vazar o esperado na contagem cega; a conferência é da Stock-Count 06 |

## 8. Ajustes em outras specs e regras

- **Revisão do acordo §4:** `POST /executions/preview` entra (era "resumo antes de abrir", decisão 22); `CANCEL_REASON_REQUIRED` sai (o schema com `min_length` já responde `VALIDATION_ERROR`); `OCCURRENCE_ALREADY_STARTED`, `ROUTINE_PAUSED`, `EXECUTION_ACTION_FORBIDDEN`, `RESPONSIBLE_INVALID`, `SELECTION_*` entram.
- **Testes existentes:** nenhum quebra.

## 9. Critérios de aceite

- [x] Avulsa por `all`, `categories`, `groups` e `items` congela a composição deduplicada e na ordem certa; inativos são pulados e contados.
- [x] Ocorrência de rotina nasce `in_progress` já com a rodada 1 de cada item; iniciar duas vezes não duplica.
- [x] Só uma execução aberta por rotina; datas inválidas, rotina pausada e dia cancelado são recusados.
- [x] Papéis: estoquista só cria avulsa cega para si; assumir é do admin; cancelar segue a matriz.
- [x] Eventos `assigned`, `cancelled` e `day_cancelled` gravados com autor e motivo.
- [x] Nenhuma resposta traz saldo, custo ou diferença.
- [x] Casos da §10 e suíte completa do backend verdes.

## 10. Casos de teste

**`test_executions_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Admin cria avulsa `all` com 5 insumos ativos e 1 inativo | `201 draft`, 5 itens na ordem categoria/nome, `skipped_inactive` no preview |
| 02 | Avulsa `categories` com duas categorias | Só os insumos delas |
| 03 | Avulsa `groups` com dois grupos que repetem um insumo | Um item único; os dois grupos congelados com suas listas; progresso por grupo |
| 04 | Avulsa `items` na ordem pedida | Mesma ordem; repetidos tratados como um |
| 05 | Seleção que deixa a lista vazia; com 1.001 insumos | `422 SELECTION_EMPTY`; `422 SELECTION_TOO_LARGE` |
| 06 | Categoria, grupo ou insumo de outra empresa; grupo inativo | `422 SELECTION_INVALID` |
| 07 | Corpo com `scope: all` e `group_ids` | `422 VALIDATION_ERROR` |
| 08 | Preview não grava | Nenhuma linha nova; contagens iguais às de uma criação real |
| 09 | Estoquista cria avulsa para si | `201`, responsável ele mesmo, `blind` |
| 10 | Estoquista manda `modality: open` ou `responsible_id` de outro | `403 EXECUTION_ACTION_FORBIDDEN` |
| 11 | Admin atribui a um estoquista ativo; a um cozinheiro; a um inativo | `201`; `422 RESPONSIBLE_INVALID` nas duas últimas |
| 12 | `start: true` | `201 in_progress` com a rodada 1 de cada item e `ledger_marker_start` igual ao `entry_number` atual |
| 13 | `start` de uma `draft` pelo responsável; pelo admin; por outro estoquista | `200`; `200`; `403 NOT_RESPONSIBLE` |
| 14 | `start` repetido | `200`, mesma execução, nenhuma rodada nova |
| 15 | `start` de `completed` ou `cancelled` | `409 EXECUTION_STATUS_INVALID` |
| 16 | Referência da rodada | `reference_balance` e custo iguais ao estoque no `start`, não na criação |
| 17 | Movimento criado entre a criação e o `start` | A referência reflete o saldo do `start` |
| 18 | `assign` pelo admin | `200`, `responsible` novo, evento `assigned` com `from` e `to` |
| 19 | `assign` ao mesmo responsável | `200`, nenhum evento novo |
| 20 | `assign` pelo estoquista | `403 FORBIDDEN_ROLE` |
| 21 | `assign` de execução `completed` | `409 EXECUTION_STATUS_INVALID` |
| 22 | `cancel` pelo admin e pelo estoquista responsável | `200 cancelled`, motivo, quem e quando, evento `cancelled` |
| 23 | `cancel` pelo estoquista que não é o responsável | `403 EXECUTION_ACTION_FORBIDDEN` |
| 24 | `cancel` com motivo de 5 letras | `422 VALIDATION_ERROR` |
| 25 | `cancel` repetido | `200` |
| 26 | Execução cancelada mantém itens, rodadas e medições | Linhas intactas |
| 27 | `GET /executions` com filtros de situação, responsável, período e `search` por insumo | Filtros certos; `progress` coerente |
| 28 | `GET /executions/{id}` de outra empresa | `404 EXECUTION_NOT_FOUND` |
| 29 | Nenhuma resposta traz `company_id`, saldo, custo, diferença, nem `code` de rotina ou de grupo | Campos ausentes |
| 30 | Cozinheiro em qualquer rota | `403 FORBIDDEN_ROLE` |

**`test_occurrences_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 31 | Iniciar a ocorrência de hoje (admin) | `201 in_progress`, `scope=routine`, `scheduled_for` hoje, nome e código da rotina copiados, rodada 1 aberta |
| 32 | Iniciar a ocorrência atrasada | `201` |
| 33 | Iniciar uma data futura; uma data que a regra não prevê; uma passada que não é a atrasada | `422 OCCURRENCE_INVALID_DATE` |
| 34 | Iniciar duas vezes a mesma data | A segunda: `200` com a mesma execução |
| 35 | Dois cliques simultâneos (duas sessões) | Uma `201` e uma `200`; uma única linha |
| 36 | Iniciar outra data com a primeira ainda `in_progress` ou `awaiting_validation` | `409 OCCURRENCE_BLOCKED_BY_OPEN` com o código |
| 37 | Iniciar outra data depois de a primeira ser `completed` ou `cancelled` | `201` |
| 38 | Rotina pausada | `409 ROUTINE_PAUSED` |
| 39 | Todos os grupos da rotina inativos | `422 ROUTINE_NO_ACTIVE_GROUPS` |
| 40 | Grupo inativo é ignorado e os demais congelam; insumo inativado depois do grupo é pulado | Composição só com ativos |
| 41 | Estoquista responsável; estoquista que não é o responsável | `201`; `403 NOT_RESPONSIBLE` |
| 42 | Responsável padrão desativado, sem `responsible_id`; com `responsible_id` do admin | `422 RESPONSIBLE_INVALID`; `201` |
| 43 | Rotina editada depois de iniciada (nome, grupos, instruções) | A execução mantém as cópias congeladas (T13) |
| 44 | Cancelar o dia de hoje, um dia futuro e a atrasada | `201 cancelled` sem itens, motivo, evento `day_cancelled`; o dia não é mais atrasada nem prevista em `GET /schedule` |
| 45 | Cancelar o mesmo dia de novo | `200` |
| 46 | Cancelar dia já iniciado; dia passado que não é a atrasada; data de 40 dias à frente | `409 OCCURRENCE_ALREADY_STARTED`; `422 OCCURRENCE_INVALID_DATE` nos dois últimos |
| 47 | Iniciar um dia cancelado | `409 OCCURRENCE_CANCELLED` |
| 48 | Estoquista cancelando dia | `403 FORBIDDEN_ROLE` |
| 49 | Falha ao gravar um item (insumo apagado simulado em `begin_nested`) | Nenhuma execução, nenhum código consumido |
| 50 | Isolamento: rotina e execuções da empresa A com a empresa B | `404` em tudo |
| 51 | `GET /executions?origin=` com uma de rotina, uma avulsa e uma corretiva | Cada valor devolve só a sua; `origin` presente em cada linha |
| 52 | `moved_count` com dois itens movimentados e um não; antes do envio | 2; 0 |
| 53 | `day_cancelled` em um dia cancelado, em uma execução de rotina cancelada depois de iniciada e em uma avulsa cancelada | Verdadeiro; falso; falso |
| 54 | `GET /executions/{id}` com dois insumos também em outra execução aberta e um em uma `completed` | `overlaps` com a outra aberta e `item_count` 2; a `completed` não entra |
| 55 | `last_saved_at` antes de qualquer medição e depois de salvar uma | `null`; o instante da medição |
| 56 | `start` de avulsa e `start_occurrence` | Evento `started` com `scope`, `modality` e `items`; um só evento ao repetir o `start` |
| 57 | `PreviewOut` por grupos | Cada grupo com `id`, `name` e `item_count`, sem `code` |
| 58 | `ExecutionOut.groups[].id` | É o id do grupo congelado, e `GET /executions/{id}/items?group_id=` o aceita (Stock-Count 05) |
