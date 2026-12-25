# Stock-Count 03 — Rotinas, agenda virtual e Visão Geral

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 01](SPEC-01-FOUNDATION-STOCK-COUNT.md), [Stock-Count 02](SPEC-02-GROUPS-STOCK-COUNT.md) |
| Bloqueia     | Stock-Count 04 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 9, 10, 11, 13, 17, 18, 19, 20 e 32; proposta v2 RF-01 e RF-03 |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Stock-Count 25](./SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) cria a rotina de todos os insumos, sem grupos (`all_items`).

> **Revisão 1 (2026-11-25) — sessão de Figma:** (1) **Sem código de rotina** (acordo, decisão 18 revisada): saem o `code` das respostas, a busca por `RT-NNN` e o contador `RT`; os grupos de uma rotina não trazem código. (2) **Lista de rotinas** com o filtro `group_id` ("Todos os grupos"), `startable_date` e `can_start` (a data que se pode iniciar agora e se o chamador pode iniciá-la: o botão "Iniciar" e "Cancelar o dia" do detalhe) e `last_changed_by_name`. (3) **Modalidade trava depois da primeira contagem iniciada** (telas 6 e 7): `PATCH` que troca a modalidade de uma rotina que já iniciou contagens responde `409 ROUTINE_MODALITY_LOCKED`; `RoutineOut` traz `modality_locked`. (4) **`POST /routines/preview`** (admin): as "próximas ocorrências", o total de insumos únicos e quantos aparecem em mais de um grupo, que a tela 6 mostra antes de salvar. (5) **`GET /responsibles`** (admin): os membros ativos que podem ser responsáveis, para o formulário da rotina e para os diálogos de atribuir, avulsa e recontagem (Stock-Count 04 e 06). (6) As mensagens de `ROUTINE_NAME_TAKEN` e `ROUTINE_NO_ACTIVE_GROUPS` passam aos textos das telas. O §1 a §10 valem com essas mudanças; os casos 15 e 32 mudam e os casos 53 a 62 são novos.

> **Revisão 2 (2026-11-25) — implementação:** (1) **`GET /responsibles`** chama `list_members` sem filtro de situação e fica com os membros de vínculo ativo, inclusive os pendentes de primeiro acesso: o filtro `active` do `team` exclui os pendentes, e `get_active_member_by_user` (a validação do responsável) os aceita; a lista e a validação ficam iguais. A ordem do `team` (ativos primeiro) garante que a primeira página de 100 os traga (D9). (2) **`PATCH` do calendário:** uma frequência nova apaga o campo da frequência antiga que não veio no corpo (de semanal para diária, `weekdays` vira `null`); a incoerência do resultado responde `422 VALIDATION_ERROR` com o campo em `details`. "Mudar o calendário" compara valores: reenviar os mesmos não reposiciona `starts_on`. `weekdays` é guardado em ordem. (3) `null` explícito em campo obrigatório do `PATCH` (nome, responsável, modalidade, frequência, horário, `starts_on`, grupos) é `422 VALIDATION_ERROR`; `weekdays`, `month_day` e `instructions` aceitam `null` (limpam). (4) **Agenda:** a validação do período usa o "hoje" do fuso do módulo; "até 31 dias" são até 31 datas, com as pontas inclusas. As datas "não realizadas" não aparecem como itens, só no contador. As execuções gravadas de rotina pausada aparecem; `scheduled_time` do item gravado é o horário atual da rotina (a execução não guarda horário). `blocked_by` só vem em ocorrência `today` ou `overdue`. `next_date` pode ser hoje. (5) Os casos 53 a 62 ficam em `test_routines_api.py`. (6) **Fora da lista:** `schemas/schedule.py` importa `ExecutionRefOut` de `schemas/routines.py`; o `conftest.py` ganha `today()`, `completed(user)` e `cancelled(user)`. (7) As execuções gravadas aparecem na agenda desde hoje − 90 dias, mesmo antes de `starts_on` (uma rotina retomada não esconde o que já foi gravado); teste a mais no caso 42.

> **Revisão (2026-12-21) — Stock-Count 52:** as rotas `POST /routines/{id}/occurrences` e `POST /routines/{id}/occurrences/cancel` saem (`404`); a contagem abre pelo `POST /executions`. Rotinas e agenda saem na Stock-Count 53. Ver [Stock-Count 52](./SPEC-52-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md).

> **Revisão (2026-12-21) — Stock-Count 53:** as rotas de rotina (`/routines`, prévia e status) e a agenda (`/schedule`) saem da API (`404`); uma migração de dados arquiva todas as rotinas (`archived_at`) e a Visão Geral perde `scheduled_today` e `overdue`. `/responsibles` e `/overview` passam ao router `overview.py`, e `/responsibles` lista também os cozinheiros. Ver [Stock-Count 53](./SPEC-53-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md).

> **Nota (2026-12-02) — Stock-Count 18:** a Visão Geral (`GET /overview`) ganha `last_complete_count_at`: o corte da última contagem completa e não estornada (revisão R19 do design), ou `null`.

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
| `POST /routines/preview` | admin | `200` | `SuccessResponse[RoutinePreviewOut]` (não grava) |
| `GET /responsibles` | admin | `200` | `SuccessResponse[list[ResponsibleOut]]` (membros ativos, admin e estoquista; até 100) |

`GET /schedule`, `GET /overview`, `GET /responsibles` e `POST /routines/preview` são rotas estáticas, declaradas antes de qualquer `/{routine_id}`.

**Erros:**

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `ROUTINE_NOT_FOUND` | `404` | Id inexistente ou de outra empresa | "Rotina não encontrada." |
| `ROUTINE_NAME_TAKEN` | `409` | Nome normalizado já usado (`field: name`) | "Já existe uma rotina com este nome. Escolha outro nome." |
| `ROUTINE_MODALITY_LOCKED` | `409` | `PATCH` troca a modalidade de uma rotina que já iniciou contagens (`field: modality`) | "Esta rotina já iniciou contagens. A modalidade não muda depois disso." |
| `ROUTINE_RESPONSIBLE_INVALID` | `422` | Responsável inexistente, inativo ou cozinheiro (`field: default_responsible_id`) | "Escolha um responsável ativo (administrador ou estoquista)." |
| `ROUTINE_GROUP_INVALID` | `422` | Grupo inexistente, de outra empresa ou inativo **novo** (`field: group_ids`) | "Algum grupo escolhido não existe ou está inativo." |
| `ROUTINE_NO_ACTIVE_GROUPS` | `422` | Nenhum grupo ativo na seleção (`field: group_ids`) | "Adicione ao menos um grupo ativo com insumos para salvar a rotina." |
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

class RoutinePreviewRequest(BaseModel):             # nothing is saved
    frequency: Frequency
    weekdays: list[Annotated[int, Field(ge=1, le=7)]] | None = None
    month_day: Annotated[int, Field(ge=1, le=31)] | None = None
    starts_on: date | None = None
    group_ids: Annotated[list[uuid.UUID], Field(max_length=ROUTINE_GROUPS_MAX)] = []   # may be empty while the form is half filled

class RoutineStatusRequest(BaseModel):
    status: Literal["active", "paused"]
```

Um validator do corpo exige: `weekly` ⇒ `weekdays` não vazio e sem repetição; `monthly` ⇒ `month_day`; as outras frequências recusam os dois campos; ids de grupo sem repetição. No `PATCH`, a coerência vale sobre o valor **resultante** (a rotina atual com o corpo aplicado).

Saídas:

| Schema | Campos |
|--------|--------|
| `RoutineListOut` | `id`, `name`, `status`, `modality`, `frequency`, `weekdays`, `month_day`, `scheduled_time`, `timezone`, `default_responsible` (`{id, name}`), `groups` (`[{id, name, is_active}]`), `unique_item_count` (insumos distintos nos grupos, de qualquer situação), `next_date` (próxima ocorrência prevista ainda sem execução, ou `null`), `overdue_date` (a atrasada, ou `null`), `startable_date` (a data que se pode iniciar agora: a de hoje ou a atrasada; `null` se pausada ou sem nada a iniciar), `can_start` (a rotina está ativa, não há execução aberta e o chamador pode iniciar: admin, ou estoquista que é o responsável padrão), `not_performed_count`, `open_execution` (`{id, code, status}` ou `null`), `last_changed_by_name` |
| `RoutineOut` | `RoutineListOut` + `instructions`, `starts_on`, `modality_locked` (a rotina já iniciou contagens), `created_at`, `updated_at` |
| `RoutinePreviewOut` | `next_dates` (as próximas 3 datas previstas a partir de hoje, ou da data inicial se futura), `group_count`, `unique_item_count`, `shared_item_count` (insumos que aparecem em mais de um dos grupos) |
| `ResponsibleOut` | `id` (o id do usuário, o que as outras rotas pedem em `responsible_id`), `name`, `role` (`admin` · `stockist`) |
| `ScheduleItemOut` | `routine` (`{id, name}`), `scheduled_for`, `scheduled_time`, `kind` (`occurrence` · `execution`), `condition` (`planned` · `today` · `overdue`, só em `occurrence`), `execution` (`{id, code, status}`, só em `execution`), `responsible` (`{id, name}`), `modality`, `can_start`, `blocked_by` (`{id, code}` ou `null`) |
| `OverviewOut` | `today`, `scheduled_today`, `in_progress`, `awaiting_validation`, `completed_this_month`, `overdue` |

`ScheduleQuery`: `date_from` e `date_to` (`date`, padrão hoje e hoje + 6), com `routine_id` opcional. `ListRoutinesQuery(PaginationParams)`: `search` (nome da rotina, nome de grupo ou de insumo), `group_id`, `status` (`active`·`paused`·`all`, padrão `all`), `frequency`, `responsible_id`.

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

- `create_routine`: valida responsável (`get_active_member_by_user`, papel admin ou estoquista), grupos (`_check_groups`), `clean_name`/`normalize_name`, `starts_on` (padrão hoje), copia `default_responsible_name` e grava `last_changed_by_name = ctx.name`, grava a rotina e `stock_count_routine_groups` (`position` 0..n-1); `commit`; log `stock_count_routine_created`.
- `update_routine`: trava a rotina; aplica só o enviado. **Quando `frequency`, `weekdays`, `month_day`, `scheduled_time` ou `starts_on` mudam**, e `starts_on` não veio, `starts_on` vira a data de hoje (D2): o calendário novo vale daqui para frente e não inventa atrasos para trás. Mudar nome, instruções, modalidade, responsável ou grupos **não** mexe em `starts_on`. Trocar a **modalidade** de uma rotina com alguma execução já iniciada (`started_at` preenchido, de qualquer situação) responde `ROUTINE_MODALITY_LOCKED`; reenviar a mesma modalidade passa. Toda mudança regrava `last_changed_by_name`. Não altera execuções já gravadas (composição, instruções e responsável delas são cópias).
- `set_status`: trava a rotina; `paused` → `active` também reseta `starts_on` para hoje (os dias parados não viram "não realizadas"); idempotente.
- `list_routines`: filtros no SQL (`group_id` filtra as rotinas que têm o grupo); a busca por texto casa o nome da rotina, o nome dos grupos e, por `search_item_ids`, os grupos que contêm o insumo; ordem: ativas primeiro, depois `normalized_name`, `id`. Os campos de agenda de cada linha (`next_date`, `overdue_date`, `startable_date`, `can_start`, `not_performed_count`, `open_execution`) vêm de **uma** chamada em lote a `schedule` para os ids da página.
- `_check_groups(ids, already)`: `ROUTINE_GROUP_INVALID` para id inexistente/de outra empresa ou grupo inativo **novo** (um grupo já ligado e depois inativado pode ficar); `ROUTINE_NO_ACTIVE_GROUPS` se, no conjunto final, nenhum grupo estiver ativo.
- Nome duplicado: `IntegrityError` em `uq_stock_count_routines_company_name` → `ROUTINE_NAME_TAKEN` (`field: name`).
- `preview_routine(session, ctx, body)` (só admin, sem gravar): `occurrences(...)` de hoje (ou de `starts_on`) a 400 dias à frente, as 3 primeiras datas; para os `group_ids` (existentes na empresa; um id desconhecido é ignorado), `group_count`, `unique_item_count` (insumos distintos) e `shared_item_count` (insumos em mais de um grupo), em uma consulta agregada.
- `list_responsibles(session, ctx)` (só admin): `auth.public.list_members(status=ativo, página de 100)`, fica com os papéis `admin` e `stockist`, por nome; devolve o id do **usuário**. Mais de 100 membros ativos não é esperado numa empresa (D9).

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
| D8 | A modalidade da rotina trava depois da primeira contagem **iniciada** (não do dia cancelado) | Decisão do desenho (telas 6 e 7): trocar a modalidade no meio da série misturaria contagens cegas e abertas no mesmo histórico |
| D9 | `GET /responsibles` lê só a primeira página de 100 membros | O `team` pagina em 100; uma empresa de restaurante não passa disso, e o limite aparece num teste |
| D10 | O `preview` e o `GET /responsibles` ficam neste módulo, não em `auth` ou `team` | Os formulários só precisam da lista de responsáveis possíveis; o `auth.public` já tem a leitura e nenhum contrato novo é preciso |

## 8. Ajustes em outras specs e regras

- **Testes existentes:** nenhum quebra.
- Nota para o acordo: `GET /overview` e `GET /schedule` (acordo §4) ficam como acima; o contador "não realizadas" aparece em `RoutineListOut` e não em `OverviewOut`.
- Depende da lista `ROUTINE_GROUP_INVALID` e do uso de grupos da Stock-Count 02: nenhuma mudança lá.

## 9. Critérios de aceite

- [x] Admin cria, edita, pausa e retoma rotinas; estoquista lê; cozinheiro recebe `403`.
- [x] As quatro frequências geram as datas certas, inclusive mês curto e 14 dias.
- [x] `GET /schedule` e `GET /overview` não gravam nada (conferido pelo número de linhas das tabelas).
- [x] A atrasada é única por rotina; "não realizadas" é derivado; pausada não mostra virtuais.
- [x] `can_start` respeita papel, rotina pausada e execução aberta.
- [x] Mudar o calendário não cria atrasos para trás.
- [x] Casos da §10 e suíte completa do backend verdes.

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
| 15 | Admin cria rotina diária com dois grupos | `201`, sem campo `code`, `starts_on` = hoje, grupos na ordem sem código, `last_changed_by_name` do admin |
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
| 32 | `search` pelo nome da rotina, pelo nome do grupo e pelo nome de um insumo do grupo | Acha a rotina nos três |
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
| 53 | `GET /routines?group_id=` com duas rotinas no grupo e uma fora; grupo de outra empresa | As duas; lista vazia |
| 54 | `startable_date` e `can_start`: diária hoje; atrasada sem hoje; pausada; com execução aberta; estoquista responsável e não responsável | Hoje, verdadeiro; a atrasada; `null` e falso; `null` ou data com falso e `blocked`; verdadeiro e falso |
| 55 | Modalidade: trocar numa rotina nova; trocar depois de uma execução iniciada; trocar depois só de um dia cancelado; reenviar a mesma | `200`; `409 ROUTINE_MODALITY_LOCKED`; `200`; `200` |
| 56 | `RoutineOut.modality_locked` antes e depois da primeira execução iniciada | Falso; verdadeiro |
| 57 | `last_changed_by_name` na criação, no `PATCH` por outro admin e em `PATCH /status` | O nome de quem mudou em cada um |
| 58 | `POST /routines/preview` semanal às segundas com dois grupos que repetem 3 insumos | Três segundas seguidas, `group_count` 2, `unique_item_count` e `shared_item_count` 3 |
| 59 | Preview com `starts_on` futuro; sem grupos; frequência incoerente (`weekly` sem `weekdays`); por estoquista | Datas a partir dele; contagens 0; `422 VALIDATION_ERROR`; `403 FORBIDDEN_ROLE` |
| 60 | Preview não grava nada | Contagem das tabelas igual antes e depois |
| 61 | `GET /responsibles` com admin, estoquista ativo, estoquista inativo, cozinheiro e membro da empresa B | Só o admin e o estoquista ativos, por nome, com o id do usuário e o papel |
| 62 | `GET /responsibles` por estoquista; textos de `ROUTINE_NAME_TAKEN` e `ROUTINE_NO_ACTIVE_GROUPS` | `403 FORBIDDEN_ROLE`; "Já existe uma rotina com este nome. Escolha outro nome."; "Adicione ao menos um grupo ativo com insumos para salvar a rotina." |
