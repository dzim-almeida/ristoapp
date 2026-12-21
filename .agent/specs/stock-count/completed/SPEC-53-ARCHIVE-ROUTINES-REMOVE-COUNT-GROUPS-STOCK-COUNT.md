# Stock-Count 53 — Rotinas arquivadas e fora do produto; rotas de grupos de contagem removidas

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Backend (FastAPI) + migração de dados |
| Dependências | [Stock-Count 52](./SPEC-52-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md) (ocorrências fora; abertura sem grupos de contagem), [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) (coluna `archived_at`) |
| Bloqueia     | Specs de frontend da série |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **184**, **185**, **201**, item 1 da §1.1, Pr4, D5; [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.1 e §2.2; desenho confirmado pelo usuário em 2026-12-20 ("Arquivar rotina é tirar todas as funcionalidades dessa feature da tela"; "Sim, escrever a spec 53 com esse desenho"). Sem frame |

> **Revisão 1 (2026-12-21) — implementação:** (1) `test_occurrences_api.py` ficou (a Stock-Count 52 já o reduziu aos casos de lista que não dependem de rota removida e ao caso 19); ele não está na lista da §8. (2) Os três casos de composição da rotina "Todos os insumos" que valem para toda contagem completa (limite de 1.000 itens, exatamente no limite, grupo marcado sem insumo) passaram para `test_cmv_complete_count_api.py` antes de `test_all_items_routines_api.py` sair. (3) `local_today` mora em `services/overview.py` (o `recurrence.py` saiu) e o `conftest.py` o importa de lá. (4) O caso 16 da Stock-Count 50 (rotas de grupos e rotinas fechadas ao cozinheiro) passou a conferir `/overview`, `/responsibles` e `/cmv`. (5) Saíram também `get_execution_by_routine_date`, `routine_no_active_groups`, `count_too_many_items` e `GROUPS_PER_COMPANY_MAX`, que só o removido usava. Ficam, sem uso e fora desta spec: `card_responsible_required` (Stock-Count 52), `_day_start`, `OPEN_STATUSES`, `counted_rounds_of_items` e `last_completed_execution`, que já estavam sem uso antes da série. (6) Migração `5e8a1d4b7c93`.

---

## 1. Objetivo

1. **Arquivar todas as rotinas de uma vez** (184): uma migração de dados grava `archived_at` em todas as rotinas existentes. Não apaga nada (Pr4).
2. **Tirar a funcionalidade de rotinas da API**: saem criar, editar, pausar e reativar, prévia, lista, detalhe e agenda. Sem tela para chamar, não há rota de "arquivar" uma a uma (desenho do usuário).
3. **Visão Geral sem rotina**: saem "Previstas hoje" (`scheduled_today`) e "Atrasadas" (`overdue`). Ficam os contadores de contagens e a última contagem completa.
4. **Tirar as rotas de grupos de contagem** (185, D5). As tabelas ficam.
5. **Remover o código que ficou sem uso** depois das Stock-Count 52 e 53: serviços, schemas, repositórios, erros e constantes que só rotinas, agenda e grupos de contagem usavam.
6. **Histórico preservado** (201): contagens antigas abertas por rotina ou por grupos de contagem continuam legíveis, com o nome da rotina copiado (`routine_name`) e os grupos congelados.

## 2. Escopo

**Dentro do escopo**
- Migração de dados que arquiva as rotinas.
- Remoção das rotas de rotina, agenda e grupos de contagem.
- Visão Geral sem os dois indicadores de rotina.
- `/responsibles` passa a incluir os cozinheiros, para o cartão (P2).
- Reorganização do que fica: o router `routines.py` vira `overview.py` (Visão Geral, CMV e responsáveis).
- Remoção do código e dos testes sem uso, listados na §3 e na §8. **Apagar arquivos que o agente não criou pede a confirmação do usuário (`AGENT.md` §6.2). Esta spec lista cada arquivo, e a aprovação dela é pedida também como essa confirmação (P1).**

**Fora do escopo**
- Apagar tabelas, colunas ou dados de rotinas e grupos de contagem (Pr4, P5 do acordo): os models `StockCountRoutine`, `StockCountRoutineGroup`, `StockCountGroup` e `StockCountGroupItem` ficam, com os enums que os CHECKs usam (`RoutineStatus`, `Frequency`, `Modality`).
- Filtros de histórico da lista de contagens (`routine_id`, `origin=routine`, `scope=routine|groups|categories`): ficam, porque as contagens antigas os têm (201).
- Restaurar rotina (decisão 1 do usuário).
- Telas: spec de frontend.

## 3. Arquivos afetados

Conferidos no código em 2026-12-20 (branch `feat/stock-count-remodel`, com as Stock-Count 49 a 52 aprovadas e ainda não implementadas).

### 3.1. Removidos (P1)

| Arquivo | Por quê |
|---------|---------|
| `backend/src/modules/stock_count/routers/groups.py` | Rotas de grupos de contagem (185) |
| `backend/src/modules/stock_count/services/groups.py` | Só as rotas de grupos o usam |
| `backend/src/modules/stock_count/services/routines.py` | Rotas de rotina; `list_responsibles` muda para `services/overview.py` |
| `backend/src/modules/stock_count/services/schedule.py` | Agenda; `build_overview` muda para `services/overview.py`, sem rotina |
| `backend/src/modules/stock_count/services/recurrence.py` | Datas previstas das rotinas (só a agenda usa) |
| `backend/src/modules/stock_count/services/executions/occurrences.py` | Ocorrências (rotas removidas na Stock-Count 52) |
| `backend/src/modules/stock_count/schemas/groups.py` | Só as rotas de grupos |
| `backend/src/modules/stock_count/schemas/routines.py` | Só as rotas de rotina; `ResponsibleOut` muda para `schemas/overview.py` |
| `backend/src/modules/stock_count/schemas/schedule.py` | Agenda; `OverviewOut` muda para `schemas/overview.py` |
| `backend/src/modules/stock_count/database/repository/groups.py` | Consultas só das rotas de grupos |
| `backend/src/modules/stock_count/database/repository/routines.py` | Consultas só de rotina e agenda; `overview_counts` muda para `repository/executions.py` |

### 3.2. Criados ou alterados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev>_stock_count_archive_routines.py` | criar | Migração de dados (§6.1); `down_revision` = a migração da Stock-Count 52 |
| `backend/src/modules/stock_count/routers/routines.py` → `routers/overview.py` | renomear (`git mv`) e alterar | Fica só `/overview`, `/cmv`, `/cmv/cycles/{execution_id}` e `/responsibles` (§6.2) |
| `backend/src/main.py` | alterar | Tira `stock_count_groups_router`; troca o import do router de rotinas pelo `overview` |
| `backend/src/modules/stock_count/services/overview.py` | criar | `build_overview` sem rotina e `list_responsibles` com cozinheiros (§6.3) |
| `backend/src/modules/stock_count/schemas/overview.py` | criar | `OverviewOut` sem `scheduled_today` e `overdue`; `ResponsibleOut` com `"cook"` (§5) |
| `backend/src/modules/stock_count/database/repository/executions.py` | alterar | Recebe `overview_counts`, sem a contagem de "previstas hoje" |
| `backend/src/modules/stock_count/database/repository/__init__.py` | alterar | Tira as reexportações dos dois repositórios removidos |
| `backend/src/modules/stock_count/services/composition.py` | alterar | Remove `compose_routine` e `_from_groups` (sem chamada desde a 52) |
| `backend/src/modules/stock_count/services/executions/__init__.py` | alterar | Tira `start_occurrence` e `cancel_occurrence`; docstring sem "routine occurrences" |
| `backend/src/modules/stock_count/schemas/executions.py` | alterar | Remove `OccurrenceRequest` e `OccurrenceCancelRequest` |
| `backend/src/modules/stock_count/errors.py` | alterar | Remove as fábricas sem uso: `group_*`, `routine_*`, `occurrence_*` e as do agendamento (a lista sai do `grep` na implementação) |
| `backend/src/modules/stock_count/constants.py` | alterar | Remove `GROUPS_PER_COMPANY_MAX`, `GROUP_ITEMS_MAX`, `ROUTINE_GROUPS_MAX` e `SCHEDULE_*`, se ficarem sem uso. `NAME_MAX_LENGTH` fica (os models usam) |
| `backend/src/modules/stock_count/README.md` | alterar | Tabela sem `groups`, `routines`, `schedule`, `recurrence`; com `overview`; propósito sem "grupos, rotinas" |
| `backend/tests/modules/stock_count/test_overview_api.py` | criar | Casos 01 a 08 |
| `backend/tests/modules/stock_count/test_archive_routines_migration.py` | criar | Casos 09 e 10 |

**Sem mudança:** models e enums de rotina e grupo, `services/executions/reading.py` (o `routine` da contagem vem de `routine_id` e `routine_name`, copiados), `services/cmv.py`, `services/report.py`, `public.py`, `alembic/env.py` (os models continuam registrados).

## 4. Contrato da API

### 4.1. Rotas removidas (`404`)

| Rota | Origem |
|------|--------|
| `GET /stock-count/routines`, `GET /stock-count/routines/{id}` | Stock-Count 03 |
| `POST /stock-count/routines`, `PATCH /stock-count/routines/{id}`, `PATCH /stock-count/routines/{id}/status` | Stock-Count 03 |
| `POST /stock-count/routines/preview` | Stock-Count 03 |
| `GET /stock-count/schedule` | Stock-Count 03 |
| `GET`, `POST /stock-count/groups`; `GET /stock-count/groups/options`; `GET`, `PATCH /stock-count/groups/{id}`; `PATCH /stock-count/groups/{id}/status` | Stock-Count 02 |

### 4.2. `GET /stock-count/overview`

Admin e estoquista, como hoje. Saem `scheduled_today` e `overdue` (desenho do usuário: "tirar do contrato").

```json
{ "data": { "today": "2026-12-21", "in_progress": 2, "awaiting_validation": 1, "completed_this_month": 7, "last_complete_count_at": "2026-12-18T22:10:00Z" } }
```

### 4.3. `GET /stock-count/responsibles`

Só admin, como hoje. Passa a listar também os cozinheiros ativos, com `role: "cook"` (P2). A tela usa a lista inteira para o responsável do cartão e filtra admin e estoquista para o responsável da contagem. O servidor valida os dois (`RESPONSIBLE_ROLES` e `CARD_RESPONSIBLE_ROLES`, Stock-Count 51).

### 4.4. Sem mudança

`GET /stock-count/cmv` e `GET /stock-count/cmv/cycles/{execution_id}` (mesmo caminho, só mudam de arquivo). A lista e o detalhe de contagens mantêm `routine` (`{id, name}` copiado) e os filtros de histórico.

## 5. Schemas

```python
# schemas/overview.py
class OverviewOut(BaseModel):
    today: date
    in_progress: int
    awaiting_validation: int
    completed_this_month: int
    last_complete_count_at: datetime | None  # the cut of the last complete count, not reversed (R19)


class ResponsibleOut(BaseModel):
    id: uuid.UUID  # the user's id: what responsible_id asks for
    name: str
    role: Literal["admin", "stockist", "cook"]  # cook: card only (remodeling decision 189)
```

## 6. Especificação técnica

### 6.1. Migração de dados

Revisão escrita à mão (não há mudança de schema para o autogenerate), com a skill `migration`:

```python
def upgrade() -> None:
    # Remodeling decision 184: every routine is archived; nothing is deleted (Pr4)
    op.execute("UPDATE stock_count_routines SET archived_at = now() WHERE archived_at IS NULL")


def downgrade() -> None:
    # No-op: before this revision no routine was archived, but the archive is the product decision and
    # is not undone by a schema rollback. Reverting it is `archived_at = NULL` by hand (ADR-004 §7)
    pass
```

### 6.2. `routers/overview.py`

`git mv routers/routines.py routers/overview.py`. Ficam `get_overview`, `list_cmv`, `get_cmv_cycle` e `list_responsibles`, com os contextos de hoje. Saem as rotas da §4.1. Docstring: "Overview, CMV by closed cycle and the responsibles list". Prefixo `/api/v1/stock-count` e `member_dependency` como hoje.

### 6.3. `services/overview.py`

```python
async def build_overview(session: AsyncSession, ctx: SecurityContext) -> OverviewOut:
    """Indicators count executions (decision 32), in the module's time zone (D5). Routines are archived
    (remodeling decision 184): nothing is scheduled or overdue any more."""
    zone = ZoneInfo(DEFAULT_TIMEZONE)
    today = local_today(DEFAULT_TIMEZONE)
    month_start = datetime(today.year, today.month, 1, tzinfo=zone)
    next_month = (month_start + timedelta(days=32)).replace(day=1)
    counts = await repository.overview_counts(session, company_id=ctx.company_id, month_start=month_start, month_end=next_month)
    return OverviewOut(
        today=today, in_progress=counts["in_progress"], awaiting_validation=counts["awaiting_validation"],
        completed_this_month=counts["completed_this_month"],
        last_complete_count_at=await repository.last_complete_cut(session, company_id=ctx.company_id),
    )


async def list_responsibles(session: AsyncSession, ctx: SecurityContext) -> list[ResponsibleOut]:
    """Active admins, stockists and cooks of the company, by name (Stock-Count 51: a card may be a cook's)."""
```

`list_responsibles` é a de `services/routines.py`, movida, com o filtro de papéis trocado por `CARD_RESPONSIBLE_ROLES` (mesma leitura de membros pelo `public.py` do `auth`, `list_members`, e mesma ordem). `last_complete_cut` já está em `repository/report.py` e não muda. `repository.overview_counts` perde o parâmetro `today` e o contador `scheduled_today`.

### 6.4. Limpeza

Ordem da implementação, para a suíte não ficar quebrada no meio:
1. `routers/overview.py` e `main.py`.
2. `services/overview.py` e `schemas/overview.py`.
3. Remover os arquivos da §3.1 e os testes da §8.
4. `grep -rn` em `src/` e `tests/` atrás de cada nome removido (funções, schemas, erros, constantes, fixtures). O que só servia ao removido sai. O que ainda tem uso fica, e a spec ganha uma nota de revisão.
5. `python3 .agent/tools/check_harness.py` (o README do módulo muda de tabela).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Arquivar todas as rotinas pela migração, sem rota de arquivo | Desenho do usuário em 2026-12-20: a funcionalidade inteira sai das telas, e não há quem chame uma rota por rotina |
| D2 | `scheduled_today` e `overdue` saem do contrato da Visão Geral | Desenho do usuário ("tirar do contrato"). Os dois só existiam por causa das rotinas |
| D3 | `/responsibles` lista também os cozinheiros | A "Nova Contagem" escolhe o responsável de cada cartão (199), que pode ser cozinheiro (189). Pergunta P2 |
| D4 | O router que sobra vira `overview.py` | O nome `routines.py` não descreveria mais nada do que fica nele |
| D5 | O `downgrade` da migração de dados é vazio | Desarquivar não é rollback de schema. A ADR-004 §7 diz como reverter à mão |
| D6 | Models, enums e tabelas de rotina e grupo ficam | Pr4: apagar é migração destrutiva, com confirmação própria e fora desta série |

## 8. Ajustes em outras specs e testes existentes

**Testes removidos (P1):**

| Arquivo ou pasta | Por quê |
|------------------|---------|
| `tests/modules/stock_count/test_groups_api/` | Rotas de grupos |
| `tests/modules/stock_count/test_routines_api/` | Rotas de rotina |
| `tests/modules/stock_count/test_schedule_api.py` | Agenda e Visão Geral antiga (os casos da Visão Geral passam para `test_overview_api.py`) |
| `tests/modules/stock_count/test_recurrence.py` | `recurrence.py` removido |
| `tests/modules/stock_count/test_all_items_routines_api.py` | Rotina "Todos os insumos" |
| `tests/modules/stock_count/routine_helpers.py` | Se ficar sem uso depois do resto |

**Testes alterados:**
- Os que usam `make_routine` ou `make_group` para montar **histórico** (contagem antiga por rotina ou por grupos de contagem: `test_executions_api.py`, `test_review_api.py`, `test_measurements_api.py`, `test_submit_api.py`, `test_closings_api.py`, `test_cmv_complete_count_*`, `test_stock_count_models.py`) ficam. As fixtures `make_routine` e `make_group` do `conftest.py` gravam direto no banco e continuam valendo.
- Os que chamam uma rota removida para montar o cenário passam a usar as fixtures.
- `grep -rn "/routines\|/groups\|/schedule\|scheduled_today\|overdue" backend/tests/modules/stock_count/` antes de implementar.

**Notas de revisão a aplicar ao concluir:** [Stock-Count 02](./SPEC-02-GROUPS-STOCK-COUNT.md) e [Stock-Count 03](./SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md) ("rotas removidas na Stock-Count 53"); [Stock-Count 25](./SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md); [ACORDO](../../../docs/stock-count/ACORDO.md), decisões 9 a 11, 15, 16, 19, 20 e 32 (no que tratam de rotina, agenda e grupos de contagem); [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.1 (arquivo pela migração, sem rota) e o acordo da remodelagem §4 ("nova rota de arquivo" não existe). No fim da série: `SUMMARY.md` e `COMO-FUNCIONA.md` do `stock-count` sem rotinas e grupos de contagem.

## 9. Critérios de aceite

- [x] Depois da migração, toda rotina tem `archived_at`; nenhuma linha de rotina, grupo ou contagem foi apagada.
- [x] As rotas da §4.1 respondem `404`.
- [x] A Visão Geral responde sem `scheduled_today` e `overdue`, com os outros contadores certos.
- [x] `/responsibles` traz admins, estoquistas e cozinheiros ativos, por nome.
- [x] `/cmv` e `/cmv/cycles/{id}` respondem como antes.
- [x] Contagem antiga por rotina continua com `routine` (`{id, name}`) na lista e no detalhe, e o filtro `routine_id` ainda a encontra.
- [x] Nenhuma referência sobra a arquivo removido (`grep` limpo em `src/` e `tests/`).
- [x] `check_harness.py` sem achados; suíte completa do backend (`TEST_DB=local uv run pytest`) verde.

## 10. Casos de teste

**`tests/modules/stock_count/test_overview_api.py`**

1. A Visão Geral traz `today`, `in_progress`, `awaiting_validation`, `completed_this_month` e `last_complete_count_at`, e nenhuma chave `scheduled_today` nem `overdue` (`keys_of`).
2. Contadores: duas em andamento, uma aguardando validação, uma concluída neste mês e uma no mês anterior → 2, 1, 1.
3. `last_complete_count_at` é o corte da última completa não estornada (regressão da R19).
4. Estoquista lê a Visão Geral; cozinheiro recebe `403 FORBIDDEN_ROLE`.
5. `/responsibles`: admin, estoquista e cozinheiro ativos, por nome; inativo e de outra empresa não aparecem.
6. As rotas da §4.1 (rotinas, prévia, agenda e grupos): `404`.
7. Contagem antiga por rotina (`make_routine` e `make_execution`): `GET /executions?routine_id=` acha a contagem, com `routine.name` copiado.
8. Contagem antiga por grupos de contagem: o detalhe mostra os grupos congelados (201).

**`tests/modules/stock_count/test_archive_routines_migration.py`** (banco de rascunho, `TEST_DB=local`)

9. Com uma rotina ativa e uma pausada, o `upgrade` grava `archived_at` nas duas; `status`, grupos da rotina e contagens dela não mudam.
10. O `downgrade` não falha e não mexe nos dados.
