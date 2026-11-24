# Stock-Count 03 — Rotinas, agenda virtual e Visão Geral

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 01](./SPEC-01-FOUNDATION-STOCK-COUNT.md), [Stock-Count 02](./SPEC-02-GROUPS-STOCK-COUNT.md) |
| Bloqueia     | Stock-Count 04 |
| Referência   | [Acordo](../../docs/stock-count/ACORDO.md) decisões 9, 10, 11, 13, 17, 18, 19, 20 e 32; proposta v2 RF-01 e RF-03 |

---

## 1. Objetivo

Dar ao admin o cadastro de **rotinas** (regra de calendário, grupos, responsável padrão e modalidade) e calcular, **na leitura e sem gravar nada**, as ocorrências previstas, a atrasada e as não realizadas. Entrega também a **Visão Geral** (indicadores). Quem inicia uma ocorrência é a Stock-Count 04; esta spec só calcula o que pode ser iniciado.

## 2. Escopo

**Dentro do escopo**
- Rotas, schemas, serviços e repositório de rotinas; o cálculo de recorrência; `GET /schedule` e `GET /overview`; erros; registro do router; testes.

**Fora do escopo**
- Iniciar ou cancelar uma ocorrência (Stock-Count 04); qualquer job ou agendador (decisão 10); fuso por empresa (acordo §7); notificações e lembretes (acordo §7.2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/routers/routines.py` | criar | Rotas das rotinas, da agenda e da Visão Geral (§4) |
| `backend/src/modules/stock_count/schemas/routines.py` | criar | Requests, query e `*Out` das rotinas (§5) |
| `backend/src/modules/stock_count/schemas/schedule.py` | criar | `ScheduleQuery`, `ScheduleItemOut`, `OverviewOut` (§5) |
| `backend/src/modules/stock_count/services/recurrence.py` | criar | Função pura de recorrência e o "hoje" local (§6.1) |
| `backend/src/modules/stock_count/services/schedule.py` | criar | Estado das ocorrências, agenda e indicadores (§6.2) |
| `backend/src/modules/stock_count/services/routines.py` | criar | Casos de uso das rotinas (§6.3) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Consultas de rotinas e de execuções por janela (§6.4) |
| `backend/src/modules/stock_count/errors.py` | alterar | Fábricas `routine_*` e `schedule_range_invalid` (§6.5) |
| `backend/src/main.py` | alterar | `include_router(stock_count_routines_router)` |
| `backend/src/modules/stock_count/README.md` | alterar | Resumo das pastas, se mudar |
| `backend/tests/modules/stock_count/test_recurrence.py` | criar | Casos 01 a 14 (função pura) |
| `backend/tests/modules/stock_count/test_routines_api.py` | criar | Casos 15 a 36 |
| `backend/tests/modules/stock_count/test_schedule_api.py` | criar | Casos 37 a 52 |

Conferido no código (2026-11-24):
- Papéis do módulo: `member_dependency` e `AdminContext` (Stock-Count 01 §6.4). A busca de "membro apto" é `auth.public.get_active_member_by_user(session, company_id=..., user_id=...)` (`auth/members.py:132-139`), que devolve `MemberInfo` com `role`, ou `None` se o usuário, o vínculo ou a empresa estiverem inativos.
- Busca por insumo: `inventory.public.search_item_ids(session, ctx, search, limit=500)` devolve os ids dos insumos pelo nome sem acento (`stock_items.py:68-84`); a rotina acha pelos grupos que os contêm.
- `zoneinfo.ZoneInfo("America/Sao_Paulo")` funciona nos dois ambientes (Stock-Count 01 §3).
- Sales usa a data UTC (`sales/services/status.py:21`) por não haver fuso por empresa; o `stock_count` usa o fuso da rotina (decisão 9), então os dois podem divergir de noite: é aceito e registrado no acordo.

## 4. Contrato da API

Prefixo `/api/v1/stock-count`, `no-store`. Leitura: admin e estoquista. Escrita das rotinas: só admin.

| Método e rota | Quem | Sucesso | Corpo |
|---------------|------|---------|-------|
| `GET /routines` | admin, estoquista | `200` | `PaginatedResponse[RoutineListOut]` |
| `GET /routines/{routine_id}` | admin, estoquista | `200` | `SuccessResponse[RoutineOut]` |
| `POST /routines` | admin | `201` | `SuccessResponse[RoutineOut]` |
| `PATCH /routines/{routine_id}` | admin | `200` | `SuccessResponse[RoutineOut]` |
| `PATCH /routines/{routine_id}/status` | admin | `200` | `SuccessResponse[RoutineOut]` (pausar e retomar) |
| `GET /schedule` | admin, estoquista | `200` | `SuccessResponse[list[ScheduleItemOut]]` |
| `GET /overview` | admin, estoquista | `200` | `SuccessResponse[OverviewOut]` |

`GET /schedule` e `GET /overview` são rotas estáticas, declaradas antes de qualquer `/{id}`.

**Erros:**

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `ROUTINE_NOT_FOUND` | `404` | Id inexistente ou de outra empresa | "Rotina não encontrada." |
| `ROUTINE_NAME_TAKEN` | `409` | Nome normalizado já usado (`field: name`) | "Já existe uma rotina com este nome." |
| `ROUTINE_RESPONSIBLE_INVALID` | `422` | Responsável inexistente, inativo ou cozinheiro (`field: default_responsible_id`) | "Escolha um responsável ativo (administrador ou estoquista)." |
| `ROUTINE_GROUP_INVALID` | `422` | Grupo inexistente, de outra empresa ou inativo **novo** (`field: group_ids`) | "Algum grupo escolhido não existe ou está inativo." |
| `ROUTINE_NO_ACTIVE_GROUPS` | `422` | Nenhum grupo ativo na seleção (`field: group_ids`) | "A rotina precisa de ao menos um grupo ativo." |
| `SCHEDULE_RANGE_INVALID` | `422` | Período fora da janela ou maior que 31 dias (`field: date_from`) | "Escolha um período de até 31 dias, entre 90 dias atrás e 30 dias à frente." |
| `VALIDATION_ERROR` | `422` | Frequência incoerente com `weekdays`/`month_day`, lista de grupos vazia ou com mais de 20 | (do `core`) |

## 5. Schemas

```python
class RoutineBody(BaseModel):                       # common fields, extra="forbid"
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=NAME_MAX_LENGTH)]
    instructions: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=TEXT_MAX_LENGTH)] = None
    default_responsible_id: uuid.UUID
    modality: Modality = Modality.BLIND
    frequency: Frequency
    weekdays: list[Annotated[int, Field(ge=1, le=7)]] | None = None   # ISO, weekly only: 1..7 distinct
    month_day: Annotated[int, Field(ge=1, le=31)] | None = None       # monthly only
    scheduled_time: time                                              # local, "08:00"
    group_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=ROUTINE_GROUPS_MAX)]

class CreateRoutineRequest(RoutineBody):
    starts_on: date | None = None                   # default: today in the routine's time zone

class UpdateRoutineRequest(BaseModel):              # PATCH: every field optional, same rules when sent
    ...  # the fields above, plus starts_on

class RoutineStatusRequest(BaseModel):
    status: Literal["active", "paused"]
```

Um validator do corpo exige: `weekly` ⇒ `weekdays` não vazio e sem repetição; `monthly` ⇒ `month_day`; as outras frequências recusam os dois campos; ids de grupo sem repetição. No `PATCH`, a coerência vale sobre o valor **resultante** (a rotina atual com o corpo aplicado).

Saídas:

| Schema | Campos |
|--------|--------|
| `RoutineListOut` | `id`, `code` ("RT-007"), `name`, `status`, `modality`, `frequency`, `weekdays`, `month_day`, `scheduled_time`, `timezone`, `default_responsible` (`{id, name}`), `groups` (`[{id, code, name, is_active}]`), `unique_item_count` (insumos distintos nos grupos, de qualquer situação), `next_date` (próxima ocorrência prevista ainda sem execução, ou `null`), `overdue_date` (a atrasada, ou `null`), `not_performed_count`, `open_execution` (`{id, code, status}` ou `null`) |
| `RoutineOut` | `RoutineListOut` + `instructions`, `starts_on`, `created_at`, `updated_at` |
| `ScheduleItemOut` | `routine` (`{id, code, name}`), `scheduled_for`, `scheduled_time`, `kind` (`occurrence` · `execution`), `condition` (`planned` · `today` · `overdue`, só em `occurrence`), `execution` (`{id, code, status}`, só em `execution`), `responsible` (`{id, name}`), `modality`, `can_start`, `blocked_by` (`{id, code}` ou `null`) |
| `OverviewOut` | `today`, `scheduled_today`, `in_progress`, `awaiting_validation`, `completed_this_month`, `overdue` |

`ScheduleQuery`: `date_from` e `date_to` (`date`, padrão hoje e hoje + 6), com `routine_id` opcional. `ListRoutinesQuery(PaginationParams)`: `search` (nome, código, nome de grupo ou de insumo), `status` (`active`·`paused`·`all`, padrão `all`), `frequency`, `responsible_id`.

## 6. Especificação técnica

### 6.1. `services/recurrence.py` (função pura, sem banco)

```python
def occurrences(
    *, frequency: Frequency, starts_on: date, weekdays: Sequence[int] | None,
    month_day: int | None, date_from: date, date_to: date,
) -> list[date]:
    """Expected dates in [date_from, date_to], never before starts_on, ascending."""

def local_today(timezone: str, now: datetime | None = None) -> date:
    """The date in the given IANA time zone (`now` defaults to the UTC clock)."""
```

`occurrences` levanta `ValueError` quando recebe `weekly` sem `weekdays` ou `monthly` sem `month_day` (o schema já recusa antes; é a rede de segurança do cálculo). Regras (decisão 19): **diária** todo dia ≥ `starts_on`; **semanal** `date.isoweekday()` em `weekdays`; **quinzenal** `(d - starts_on).days % 14 == 0`; **mensal** o dia `month_day` do mês, ou o **último dia** quando o mês é mais curto (31 em abril = 30, 30 em fevereiro = 28 ou 29).

### 6.2. `services/schedule.py` (agenda e indicadores)

`hoje` é `local_today(rotina.timezone)`. Para cada rotina **ativa**, a janela de cálculo é `[max(starts_on, hoje − 90), hoje + 30]` (decisão 20). `P` são as datas das execuções gravadas da rotina na janela, de qualquer situação (inclusive o dia cancelado); `P_passado` são as de `P` que são ≤ hoje.

- **Prevista (`planned`)**: data esperada > hoje, sem execução gravada.
- **Hoje (`today`)**: data esperada = hoje, sem execução gravada.
- **Atrasada (`overdue`)**: a **mais recente** data esperada < hoje, sem execução gravada e **maior que** `max(P_passado)` (se `P_passado` está vazio, qualquer uma). Nunca mais de uma por rotina (decisão 11).
- **Não realizadas (`not_performed_count`)**: datas esperadas < hoje sem execução gravada, **exceto** a atrasada. É derivado e nada é gravado.
- **Rotina pausada**: nenhuma ocorrência virtual, nem passada (D3); as execuções gravadas continuam aparecendo.
- **`can_start`** (só em `occurrence` com `condition` `today` ou `overdue`): rotina ativa, **sem** execução aberta da mesma rotina (`in_progress` ou `awaiting_validation`) e, para o estoquista, ele ser o `default_responsible`. `blocked_by` traz a execução aberta quando é ela que impede.

`build_schedule(session, ctx, query)` valida o período (`SCHEDULE_RANGE_INVALID`: `date_from ≤ date_to`, no máximo 31 dias, dentro de `[hoje − 90, hoje + 30]`), lê em lote as rotinas ativas com o responsável e as execuções da janela (duas consultas, sem consulta por rotina, RNF-10) e devolve, em ordem de `scheduled_for`, `scheduled_time` e nome da rotina, as ocorrências virtuais e as execuções gravadas dentro do período pedido.

`build_overview(session, ctx)` (fuso `DEFAULT_TIMEZONE`, decisão 9), tudo em execuções (decisão 32):
- `scheduled_today`: execuções gravadas com `scheduled_for = hoje` e situação diferente de `cancelled` **mais** as ocorrências virtuais de hoje; sem duplicar;
- `in_progress` e `awaiting_validation`: execuções gravadas nessas situações (avulsas incluídas);
- `completed_this_month`: `completed` com `validated_at` dentro do mês local;
- `overdue`: rotinas com ocorrência atrasada.

### 6.3. `services/routines.py`

- `create_routine`: valida responsável (`get_active_member_by_user`, papel admin ou estoquista), grupos (`_check_groups`), `clean_name`/`normalize_name`, `starts_on` (padrão hoje), código `RT-NNN` (`next_code_number(kind="routine")`), copia `default_responsible_name`, grava a rotina e `stock_count_routine_groups` (`position` 0..n-1); `commit`; log `stock_count_routine_created`.
- `update_routine`: trava a rotina; aplica só o enviado. **Quando `frequency`, `weekdays`, `month_day`, `scheduled_time` ou `starts_on` mudam**, e `starts_on` não veio, `starts_on` vira a data de hoje (D2): o calendário novo vale daqui para frente e não inventa atrasos para trás. Mudar nome, instruções, modalidade, responsável ou grupos **não** mexe em `starts_on`. Não altera execuções já gravadas (composição, instruções e responsável delas são cópias).
- `set_status`: trava a rotina; `paused` → `active` também reseta `starts_on` para hoje (os dias parados não viram "não realizadas"); idempotente.
- `list_routines`: filtros no SQL; a busca por texto casa o nome e o código da rotina, o nome dos grupos e, por `search_item_ids`, os grupos que contêm o insumo; ordem: ativas primeiro, depois `normalized_name`, `id`. Os campos de agenda de cada linha vêm de **uma** chamada em lote a `schedule` para os ids da página.
- `_check_groups(ids, already)`: `ROUTINE_GROUP_INVALID` para id inexistente/de outra empresa ou grupo inativo **novo** (um grupo já ligado e depois inativado pode ficar); `ROUTINE_NO_ACTIVE_GROUPS` se, no conjunto final, nenhum grupo estiver ativo.
- Nome duplicado: `IntegrityError` em `uq_stock_count_routines_company_name` → `ROUTINE_NAME_TAKEN` (`field: name`).

### 6.4. `database/repository.py`

`list_routines`, `get_routine(..., for_update)`, `add_routine`, `replace_routine_groups`, `get_routines_groups(routine_ids)` (grupos de várias rotinas), `count_routine_items(routine_ids)` (insumos distintos por rotina), `list_executions_in_window(company_id, routine_ids, date_from, date_to)`, `open_executions_by_routine(company_id, routine_ids)` e `overview_counts(company_id, today, month_start, month_end)`. Toda função filtra por `company_id`; nenhuma faz `commit`.

### 6.5. `errors.py`

`routine_not_found()`, `routine_name_taken()` (`ConflictError`, `field="name"`), `routine_responsible_invalid()`, `routine_group_invalid()`, `routine_no_active_groups()`, `schedule_range_invalid()` (os quatro últimos em `_unprocessable`).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A atrasada é a mais recente data perdida **depois** da última execução gravada | Se alguém já contou depois, as datas anteriores sem execução são só "não realizadas": não há o que iniciar nelas (decisão 11) |
| D2 | Mudar o calendário (ou retomar) reposiciona `starts_on` para hoje | Evita atrasos inventados quando a frequência muda de semanal para diária; o histórico gravado nunca é reescrito (RF-03) |
| D3 | Rotina pausada não mostra nenhuma ocorrência virtual | O acordo diz que rotina pausada não gera ocorrência; mostrar atrasadas de uma rotina parada confunde |
| D4 | Janela fixa de 90 dias para trás e 30 para frente, período pedido de até 31 dias | Decisão 20; limita o custo e mantém a leitura previsível |
| D5 | Indicadores do `OverviewOut` usam `DEFAULT_TIMEZONE` e o resto o fuso da rotina | Hoje é o mesmo valor (decisão 9); quando houver fuso por empresa, o overview o adota |
| D6 | `unique_item_count` conta insumos ligados nos grupos da rotina, de qualquer situação | Mesmo motivo do `item_count` dos grupos (Stock-Count 02 D2) |
| D7 | `GET /schedule` devolve ocorrências futuras também (`planned`) | A tela de rotinas mostra a próxima programação; só `today` e `overdue` são iniciáveis |

## 8. Ajustes em outras specs e regras

- **Testes existentes:** nenhum quebra.
- Nota para o acordo: `GET /overview` e `GET /schedule` (acordo §4) ficam como acima; o contador "não realizadas" aparece em `RoutineListOut` e não em `OverviewOut`.
- Depende da lista `ROUTINE_GROUP_INVALID` e do uso de grupos da Stock-Count 02: nenhuma mudança lá.

## 9. Critérios de aceite

- [ ] Admin cria, edita, pausa e retoma rotinas; estoquista lê; cozinheiro recebe `403`.
- [ ] As quatro frequências geram as datas certas, inclusive mês curto e 14 dias.
- [ ] `GET /schedule` e `GET /overview` não gravam nada (conferido pelo número de linhas das tabelas).
- [ ] A atrasada é única por rotina; "não realizadas" é derivado; pausada não mostra virtuais.
- [ ] `can_start` respeita papel, rotina pausada e execução aberta.
- [ ] Mudar o calendário não cria atrasos para trás.
- [ ] Casos da §10 e suíte completa do backend verdes.

## 10. Casos de teste

**`test_recurrence.py`** (parametrizado, sem banco)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Diária, `starts_on` dia 10, período 8 a 12 | 10, 11 e 12 |
| 02 | Semanal segunda e quinta, uma semana | As duas datas da semana, em ordem |
| 03 | Semanal com `weekdays=[7]` | Só domingos |
| 04 | Quinzenal com âncora dia 1º, período de 40 dias | Dias 1º, 15 e 29 contados a partir da âncora |
| 05 | Quinzenal, período que começa antes da âncora | Nada antes da âncora |
| 06 | Mensal dia 15 | Dia 15 de cada mês do período |
| 07 | Mensal dia 31 em abril, fevereiro de 2028 (bissexto) e 2027 | 30 de abril; 29 de fevereiro de 2028; 28 de fevereiro de 2027 |
| 08 | Mensal dia 30, mês de 31 dias | Dia 30 |
| 09 | `date_from > date_to` | `[]` |
| 10 | `local_today` às 01:30 UTC de 5 de março | 4 de março em `America/Sao_Paulo` |
| 11 | `local_today` às 12:00 UTC | O mesmo dia |
| 12 | Período que atravessa a virada do ano com mensal dia 31 | 31 de dezembro e 31 de janeiro |
| 13 | `starts_on` posterior ao fim do período | `[]` |
| 14 | Semanal sem dias selecionados passado direto à função | `ValueError` (o schema já recusa) |

**`test_routines_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 15 | Admin cria rotina diária com dois grupos | `201`, `RT-001`, `starts_on` = hoje, grupos na ordem |
| 16 | Nome igual com outra caixa e acento | `409 ROUTINE_NAME_TAKEN` |
| 17 | Responsável cozinheiro; responsável inativo; responsável de outra empresa | `422 ROUTINE_RESPONSIBLE_INVALID` nos três |
| 18 | Grupo inexistente; de outra empresa; inativo | `422 ROUTINE_GROUP_INVALID` |
| 19 | Só grupos inativos já ligados na edição | `422 ROUTINE_NO_ACTIVE_GROUPS` |
| 20 | Semanal sem `weekdays`; diária com `weekdays`; mensal sem `month_day`; `weekdays` repetidos | `422 VALIDATION_ERROR` |
| 21 | Mais de 20 grupos; lista vazia | `422 VALIDATION_ERROR` |
| 22 | Estoquista cria; cozinheiro lista | `403 FORBIDDEN_ROLE`; estoquista lista com `200` |
| 23 | PATCH do nome | `200`; `starts_on` intacto |
| 24 | PATCH da frequência sem `starts_on` | `starts_on` = hoje |
| 25 | PATCH da frequência com `starts_on` explícito | O valor enviado |
| 26 | PATCH que deixa um semanal sem `weekdays` | `422 VALIDATION_ERROR` |
| 27 | PATCH de `group_ids` com grupo que já estava e foi inativado | `200`, permanece |
| 28 | PATCH não altera uma execução já gravada da rotina | Nome, instruções e responsável da execução intactos |
| 29 | `PATCH /status` pausa; repete; retoma | `200` nos três; ao retomar, `starts_on` = hoje |
| 30 | `GET /routines` padrão | Ativas primeiro, depois por nome, com `meta` |
| 31 | `status=paused`; `frequency=weekly`; `responsible_id` | Filtros certos |
| 32 | `search` pelo nome da rotina, por `RT-001`, pelo nome do grupo e pelo nome de um insumo do grupo | Acha a rotina em todos |
| 33 | `unique_item_count` com o mesmo insumo em dois grupos | Conta uma vez |
| 34 | Rotina de outra empresa em `GET`, `PATCH` e `status` | `404 ROUTINE_NOT_FOUND` |
| 35 | Duas criações simultâneas do mesmo nome | Uma `201`, a outra `409` |
| 36 | A lista de 50 rotinas faz um número fixo de consultas | Sem consulta por rotina |

**`test_schedule_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 37 | Rotina diária sem nenhuma execução, hoje às 10h | Ocorrência `today` iniciável, a de ontem `overdue`, as anteriores contadas em `not_performed_count` |
| 38 | Rotina diária com execução gravada ontem | Ontem como `execution`; nenhuma `overdue`; anteontem vira "não realizada" |
| 39 | Execução gravada para três dias atrás e nada depois | A atrasada é ontem; os dias entre eles são "não realizadas" |
| 40 | Execução gravada para hoje | `kind: execution` hoje; não aparece `today` virtual duplicado |
| 41 | Dia cancelado (execução `cancelled`) | Conta como tratado: não é atrasada nem "não realizada" |
| 42 | Rotina pausada com execuções gravadas | Só as gravadas; nenhuma virtual |
| 43 | Execução `in_progress` da rotina | `can_start: false` e `blocked_by` com o código |
| 44 | Estoquista que não é o responsável; o responsável; o admin | `can_start` falso; verdadeiro; verdadeiro |
| 45 | `GET /schedule` com 40 dias | `422 SCHEDULE_RANGE_INVALID` |
| 46 | `date_from` 91 dias atrás; `date_to` 31 dias à frente; `date_from > date_to` | `422 SCHEDULE_RANGE_INVALID` |
| 47 | Período padrão | Hoje até hoje + 6 |
| 48 | `GET /schedule` e `GET /overview` não criam linha alguma | Contagem das tabelas igual antes e depois |
| 49 | `GET /overview` com duas execuções `in_progress` (uma avulsa), uma `awaiting_validation`, duas `completed` no mês e uma no mês passado | `in_progress` 2, `awaiting_validation` 1, `completed_this_month` 2 |
| 50 | `scheduled_today` com uma execução gravada hoje e uma virtual de outra rotina | 2, sem duplicar |
| 51 | `overdue` com duas rotinas atrasadas e uma com execução aberta | Conta as atrasadas (uma por rotina) |
| 52 | Isolamento: a empresa B não vê rotina nem execução da A | Listas e contagens independentes |
