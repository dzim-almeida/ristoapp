# Stock-Count 01 — Fundação do módulo: tabelas, migração, contadores e esqueleto

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Backend (FastAPI) |
| Dependências | — (Sales 01 a 19 concluídas; cabeça do Alembic `6eefddedecbd`) |
| Bloqueia     | Stock-Count 02 a 06 (e, por elas, toda a série) |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 1, 2, 9, 10, 11, 12, 13, 16, 18, 24, 26 e 33; modelo: [Sales 01](../../sales/completed/SPEC-01-STRUCTURE-SALES.md) |

> **Revisão 3 (2026-12-03) — migração:** `downgrade -1` da `5a09cf00f85f` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 1 (2026-11-25) — sessão de Figma:** (1) **Sem código de rotina e de grupo** (acordo, decisão 18 revisada): saem `code_number` de `stock_count_groups` e `stock_count_routines`, `routine_code_number` da execução e `group_code_number` dos grupos congelados; o contador guarda só o `CT-NNNN` da execução e `format_code` perde o parâmetro de tipo. (2) **`last_changed_by_name`** em grupos e rotinas (a tela diz "Última alteração por Marcos Silva em 12/11/2026"). (3) **Causa da divergência em lista fechada** (acordo, decisão 34): `stock_count_items.cause` vira o código `CauseCode` (`String(30)` com `CHECK cause_valid`), no lugar do texto livre de 400 caracteres; `CAUSE_MAX_LENGTH` sai. (4) **Eventos `started` e `submitted`** (acordo, decisão 33 ampliada): a trilha da tela de resultado mostra "Contagem iniciada" e "Contagem enviada". O §1, o §5, o §6.1 a §6.3, o §7 (D1) e os casos 01, 02, 04, 11 e 18 valem com essas mudanças.

> **Revisão 2 (2026-11-25) — implementação:** (1) O §6.1 ainda citava `uq_stock_count_routines_company_code`: não existe, pois a rotina não tem código (Revisão 1). (2) Além do §6.1, por segurança e desempenho: `CHECK position_not_negative` em itens, grupos congelados, associações e medições; `CHECK name_not_blank` na rotina; índices simples nas chaves estrangeiras usadas nas junções (`item_id`, `group_id`, `count_item_id`, `round_id`, `package_id`). (3) `stock_count_measurements` ganha `created_at` (`server_default now()`), que o `MeasurementOut` e o `last_saved_at` (Stock-Count 04 e 05) leem. (4) `constants.py` ganha os tamanhos das cópias do insumo (`ITEM_NAME_MAX_LENGTH` 120, `ITEM_SKU_MAX_LENGTH` 40, `CATEGORY_NAME_MAX_LENGTH` 80, `PACKAGE_NAME_MAX_LENGTH` 60, iguais aos do `inventory`) e `TIMEZONE_MAX_LENGTH` 40. (5) Os `CHECK`s entram dentro do `create_table` gerado pelo autogenerate, com os mesmos nomes (no lugar de `op.create_check_constraint`). (6) Fixtures: `make_execution(company, *, routine, scheduled_for, **colunas)`, `make_group(name, *, items, company)` e `make_routine(name, *, groups, responsible, company)`; o `purge_stock_count` desfaz o vínculo das correções antes de apagar as execuções. (7) O `CHANGELOG.md` do módulo nasce nesta spec (instrução do usuário: uma entrada por spec concluída). (8) **Não verificado:** o `downgrade -1` no banco local foi recusado pela permissão do ambiente da sessão; `upgrade head` e `alembic check` passaram, e o `downgrade` fica para o usuário rodar.

> **Revisão (2026-12-21) — Stock-Count 50:** o `MEMBER_ROLES` continua como guarda do módulo; as rotas de contagem (lista, detalhe, itens, etiquetas e envio do cartão) passam a aceitar também o cozinheiro (`CARD_ROLES`), com a regra de cartão no serviço. Ver [Stock-Count 50](./SPEC-50-COOK-CARD-ACCESS-SUBMIT-STOCK-COUNT.md).

---

## 1. Objetivo

Criar `backend/src/modules/stock_count/` com tudo o que as specs 02 a 06 assumem, sem nenhuma rota:

1. as **doze tabelas** do módulo e a migração (grupos, rotinas, execuções, itens, rodadas, medições, eventos e contadores);
2. o **código** `CT-NNNN` da execução (contador por empresa, nunca reaproveitado); rotina e grupo não têm código, só o nome único por empresa;
3. o esqueleto: `constants.py`, `dependencies.py` (papéis), `errors.py`, `public.py` vazio, pasta `routers/`, README de código, registro no `alembic/env.py` e `NO_STORE_PREFIXES` no `main.py`;
4. as fixtures de teste do módulo.

## 2. Escopo

**Dentro do escopo**
- Models, enums e migração; `format_code` e `next_code_number`; `dependencies.py`; registro em `alembic/env.py` e `NO_STORE_PREFIXES`; README do módulo; fixtures.

**Fora do escopo**
- Qualquer rota e regra de negócio (Stock-Count 02 em diante); a leitura do marcador do livro-razão (Inventory 27); o `include_router` (cada spec registra o seu); a linha do `CODEMAP` com o caminho real (feita ao implementar esta spec, §8); `SUMMARY.md` e `CHANGELOG.md` (fim da série).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/stock_count/constants.py` | criar | Fuso, prefixo, limites e `format_code` (§6.2) |
| `backend/src/modules/stock_count/dependencies.py` | criar | Papéis do módulo (§6.4) |
| `backend/src/modules/stock_count/errors.py` | criar | Ajudantes de erro, sem fábricas ainda (§6.5) |
| `backend/src/modules/stock_count/public.py` | criar | Contrato público, `__all__` vazio (§6.6) |
| `backend/src/modules/stock_count/database/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/stock_count/database/model.py` | criar | Models e enums (§5, §6.1) |
| `backend/src/modules/stock_count/database/repository.py` | criar | `next_code_number` (§6.3) |
| `backend/src/modules/stock_count/routers/__init__.py`, `schemas/__init__.py`, `services/__init__.py` | criar | Marcam os pacotes |
| `backend/src/modules/stock_count/README.md` | criar | README de código (`AGENT.md` §5) |
| `backend/alembic/versions/<rev>_stock_count_create_tables.py` | criar | Tabelas, `CHECK`s e índices (§6.7) |
| `backend/alembic/env.py` | alterar | `import src.modules.stock_count.database.model` |
| `backend/src/main.py` | alterar | `"/api/v1/stock-count"` em `NO_STORE_PREFIXES` |
| `backend/tests/modules/stock_count/conftest.py` | criar | Fixtures (§6.8) |
| `backend/tests/modules/stock_count/test_stock_count_models.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/stock_count/test_stock_count_foundation.py` | criar | Casos 15 a 18 |

Conferido no código (2026-11-24):
- Modelo de pastas: `production` e `inventory` usam `routers/`, `schemas/`, `services/`, `database/{model,repository}.py`, `errors.py`, `constants.py`, `public.py` e README. O `stock_count` segue com `routers/` porque terá três recursos (grupos, rotinas, execuções).
- Contador: `ProductionOrderCounter` (`production/database/model.py:167-174`, PK `(company_id, year)`) e `next_code_number` (`production/database/repository.py:22-33`, upsert com `RETURNING`: transação revertida devolve o número). Aqui a chave é `(company_id, kind)`, sem ano (decisão 18).
- Mixins: `TenantMixin` (`company_id` com `FK companies.id RESTRICT`, indexado), `AuditMixin` (`created_by` com `FK users.id RESTRICT`), `TimestampMixin`, `UUIDPrimaryKeyMixin` (`core/database/base.py`). Convenção de nomes: `ck_%(table_name)s_%(constraint_name)s`, `uq_%(table_name)s_%(column_0_name)s`.
- Registro: `alembic/env.py:11-17` importa os models de cada módulo; `main.py:35-43` tem `NO_STORE_PREFIXES`.
- Papéis: `require_roles`, `CompanyRole`, `AdminContext`, `CurrentContext` e `SecurityContext` saem de `auth.public` (`auth/public.py`); o `inventory` define o próprio `InventoryWriterContext` em `dependencies.py` (admin e estoquista), padrão repetido aqui.
- `test_architecture.py` percorre `src/modules/*` sozinho (`MODULES`, linha 12): o módulo novo é conferido sem alteração. O contrato público do `stock_count` **não** tem teste de nomes (nenhum módulo o consome).
- Cabeça atual do Alembic: `6eefddedecbd` (`alembic/versions/6eefddedecbd_sales_create_settings.py`). Gerar com `alembic revision --autogenerate` já com o banco nessa cabeça.
- Logging: `core/logging.py` só configura `auth`, `team`, `inventory` e `core`; os demais módulos (inclusive `sales`) usam `logging.getLogger(__name__)` sem configuração própria. O `stock_count` faz o mesmo.
- Fuso: `zoneinfo.ZoneInfo("America/Sao_Paulo")` funciona (testado) e o `tzdata` já está no `uv.lock` para Windows (marcador `win32`): **nenhuma dependência nova**.

## 4. Contrato da API

Nenhuma rota. `main.py` apenas inclui o prefixo em `NO_STORE_PREFIXES`; uma chamada a `/api/v1/stock-count/qualquer` responde `404` com `Cache-Control: no-store`.

## 5. Schemas (tabelas)

Todas com `TenantMixin`. Nomes das tabelas com prefixo `stock_count_`. Colunas de nome e justificativa seguem `constants.py` (§6.2).

| Tabela | Para quê | Colunas principais |
|--------|----------|--------------------|
| `stock_count_groups` | Grupo de insumos (decisões 15, 16) | `name`, `normalized_name`; `description` (nula); `is_active`; `last_changed_by_name`; mixins de auditoria e tempo |
| `stock_count_group_items` | Insumos do grupo, em ordem | `group_id` (`CASCADE`), `item_id` (`inventory_items`, `RESTRICT`), `position` |
| `stock_count_routines` | Regra da rotina (decisões 9, 19) | `name`, `normalized_name`; `instructions` (nula); `default_responsible_id` (`users`, `RESTRICT`), `default_responsible_name`; `modality`; `frequency`; `weekdays` (`ARRAY(SmallInteger)`, nula); `month_day` (`SmallInteger`, nula); `starts_on` (`Date`); `scheduled_time` (`Time`); `timezone`; `status`; `last_changed_by_name`; auditoria e tempo |
| `stock_count_routine_groups` | Grupos da rotina, em ordem | `routine_id` (`CASCADE`), `group_id` (`RESTRICT`), `position` |
| `stock_count_executions` | A execução (decisões 2, 10 a 12) | `code_number`; `scope`; `routine_id` (nulo, `RESTRICT`), `routine_name` (cópia); `scheduled_for` (`Date`, nula); `timezone`; `modality`; `instructions` (congeladas); `status`; `default_responsible_id` (nulo), `responsible_id`, `responsible_name`; `created_by_name`; `corrects_execution_id` (nulo); `started_at`, `submitted_at`, `validated_at`, `validated_by`, `validated_by_name`, `cancelled_at`, `cancelled_by`, `cancelled_by_name`, `cancel_reason`; auditoria e tempo |
| `stock_count_execution_groups` | Grupos congelados na execução | `execution_id` (`CASCADE`), `group_id` (`RESTRICT`), `group_name` (cópia), `position` |
| `stock_count_items` | Resultado único de um insumo (decisões 16, 23, 24, 26) | `execution_id` (`CASCADE`), `item_id` (`RESTRICT`), `position`; cópias `item_name`, `item_sku`, `category_name`, `kind`, `unit`, `base_unit`; `status`; `version`; `cause` (código da lista fechada); `excluded_at`, `excluded_by`, `excluded_by_name`, `excluded_reason`; tempo |
| `stock_count_execution_group_items` | Quais itens cada grupo congelado traz | `execution_group_id` (`CASCADE`), `count_item_id` (`CASCADE`), `position` |
| `stock_count_rounds` | Tentativa de conferir um item (decisões 6, 30) | `count_item_id` (`CASCADE`), `number`, `kind`, `status`; referência: `reference_balance`, `reference_average_cost`, `ledger_marker_start`, `ledger_marker_end`, `moved_during_count`, `reference_taken_at`; `requested_by`, `requested_by_name`, `request_reason` (só recontagem); `started_at`, `submitted_at` |
| `stock_count_measurements` | Parcela física medida (decisões 5, 28) | `round_id` (`CASCADE`), `position`; `input_quantity`, `input_unit` ou `package_id` + `package_name`, `applied_factor`, `base_quantity`; `created_by_name`; auditoria |
| `stock_count_events` | Trilha só de inserção (decisão 33) | `execution_id` (`CASCADE`), `count_item_id` (nulo, `CASCADE`), `event_type`, `actor_name`, `reason`, `details` (`JSONB`), `created_at`; `created_by` |
| `stock_count_counters` | Contador do código `CT-NNNN` | PK `(company_id, kind)` (só `kind = 'execution'`), `last_number` |

## 6. Especificação técnica

### 6.1. `database/model.py`

Enums (`StrEnum`, com `_values(enum)` como nos outros módulos): `Modality` (`BLIND = "blind"`, `OPEN = "open"`), `Frequency` (`DAILY`, `WEEKLY`, `BIWEEKLY`, `MONTHLY`), `RoutineStatus` (`ACTIVE`, `PAUSED`), `ExecutionStatus` (`DRAFT = "draft"`, `IN_PROGRESS`, `AWAITING_VALIDATION`, `COMPLETED`, `CANCELLED`), `ExecutionScope` (`ROUTINE`, `ALL`, `CATEGORIES`, `GROUPS`, `ITEMS`), `ItemStatus` (`PENDING`, `COUNTED`, `EXCLUDED`), `RoundKind` (`INITIAL`, `RECOUNT`), `RoundStatus` (`OPEN`, `SUBMITTED`, `SUPERSEDED`), `EventType` (`STARTED`, `SUBMITTED`, `ASSIGNED`, `ITEM_EXCLUDED`, `CANCELLED`, `RECOUNT_REQUESTED`, `VALIDATED`, `DAY_CANCELLED`), `CauseCode` (`BREAKAGE = "breakage"`, `WASTE = "waste"`, `UNLOGGED_CONSUMPTION = "unlogged_consumption"`, `UNLOGGED_ENTRY = "unlogged_entry"`, `COUNT_ERROR = "count_error"`, `UNIDENTIFIED = "unidentified"`), `CounterKind` (`EXECUTION = "execution"`).

**`StockCountGroup`**: `UniqueConstraint("company_id", "normalized_name", name="uq_stock_count_groups_company_name")`; `CHECK name_not_blank` (`name <> ''`).

**`StockCountGroupItem`**: `UniqueConstraint("group_id", "item_id", name="uq_stock_count_group_items_group_item")`; `CHECK position_not_negative`; índice `ix_stock_count_group_items_group_position` em `(group_id, position)`. A ordem não é única no banco (reordenar troca posições): a ordem vem de `(position, id)`.

**`StockCountRoutine`**: `uq_stock_count_routines_company_code` e `uq_stock_count_routines_company_name` (como o grupo); `CHECK modality_valid`, `frequency_valid`, `status_valid`; `CHECK weekdays_match` : `(frequency = 'weekly') = (weekdays IS NOT NULL) AND (weekdays IS NULL OR (cardinality(weekdays) BETWEEN 1 AND 7 AND weekdays <@ ARRAY[1,2,3,4,5,6,7]::smallint[]))`; `CHECK month_day_match`: `(frequency = 'monthly') = (month_day IS NOT NULL) AND (month_day IS NULL OR month_day BETWEEN 1 AND 31)`; `timezone` `String(40)` com `server_default` `'America/Sao_Paulo'`; `weekdays` usa dias ISO (1 = segunda, 7 = domingo).

**`StockCountRoutineGroup`**: `UniqueConstraint("routine_id", "group_id", name="uq_stock_count_routine_groups_routine_group")`; `CHECK position_not_negative`.

**`StockCountExecution`**:
- `UniqueConstraint("company_id", "code_number", name="uq_stock_count_executions_company_code")`.
- `CHECK status_valid`, `scope_valid`, `modality_valid`.
- `CHECK routine_consistent`: `(routine_id IS NULL) = (scheduled_for IS NULL) AND (routine_id IS NULL) = (routine_name IS NULL) AND (scope = 'routine') = (routine_id IS NOT NULL)`.
- `CHECK draft_is_ad_hoc`: `status <> 'draft' OR routine_id IS NULL`.
- `CHECK correction_not_self`: `corrects_execution_id IS NULL OR corrects_execution_id <> id`.
- `CHECK status_columns_consistent`:
  `(status = 'draft' AND started_at IS NULL AND submitted_at IS NULL AND validated_at IS NULL AND cancelled_at IS NULL)`
  `OR (status = 'in_progress' AND started_at IS NOT NULL AND validated_at IS NULL AND cancelled_at IS NULL)`
  `OR (status = 'awaiting_validation' AND started_at IS NOT NULL AND submitted_at IS NOT NULL AND validated_at IS NULL AND cancelled_at IS NULL)`
  `OR (status = 'completed' AND started_at IS NOT NULL AND submitted_at IS NOT NULL AND validated_at IS NOT NULL AND validated_by IS NOT NULL AND validated_by_name IS NOT NULL AND cancelled_at IS NULL)`
  `OR (status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_by IS NOT NULL AND cancelled_by_name IS NOT NULL AND cancel_reason IS NOT NULL AND validated_at IS NULL)`.
  (`in_progress` aceita `submitted_at` preenchido: uma recontagem devolve a execução a esse estado depois de enviada.)
- Índices únicos parciais: `uq_stock_count_executions_routine_date` em `(routine_id, scheduled_for)` onde `routine_id IS NOT NULL` (decisão 10); `uq_stock_count_executions_open_per_routine` em `(routine_id)` onde `status IN ('in_progress', 'awaiting_validation')` (decisão 11); `uq_stock_count_executions_correction` em `(corrects_execution_id)` onde `corrects_execution_id IS NOT NULL AND status <> 'cancelled'` (decisão 31: uma correção ativa por contagem).
- Índices comuns: `ix_stock_count_executions_company_status` em `(company_id, status)`; `ix_stock_count_executions_company_scheduled` em `(company_id, scheduled_for)`; `ix_stock_count_executions_company_validated` em `(company_id, validated_at)` onde `validated_at IS NOT NULL`.
- `FK responsible_id`, `default_responsible_id`, `validated_by`, `cancelled_by` → `users.id RESTRICT`; `FK corrects_execution_id` → `stock_count_executions.id RESTRICT`.

**`StockCountExecutionGroup`**: `UniqueConstraint("execution_id", "group_id")` e `UniqueConstraint("execution_id", "position")` (nomes curtos `uq_stock_count_execution_groups_group` e `..._position`); imutável depois de criado.

**`StockCountItem`**: `UniqueConstraint("execution_id", "item_id", name="uq_stock_count_items_execution_item")`; `UniqueConstraint("execution_id", "position", name="uq_stock_count_items_execution_position")`; `CHECK status_valid`; `CHECK version_positive` (`version >= 1`, `server_default 1`); `CHECK kind_valid` (`kind IN ('raw', 'semi_prepared')`); `CHECK exclusion_consistent`: `(status = 'excluded') = (excluded_at IS NOT NULL AND excluded_by IS NOT NULL AND excluded_by_name IS NOT NULL AND excluded_reason IS NOT NULL)`; índice por `execution_id`; `FK item_id` → `inventory_items.id RESTRICT`; `FK excluded_by` → `users.id RESTRICT`. Tamanhos: `item_name` 120, `item_sku` 40, `category_name` 80, `unit` e `base_unit` 2, `cause` 30 (com `CHECK cause_valid`: `cause IS NULL OR cause IN (<valores de CauseCode>)`) e `excluded_reason` 500 (`REASON_MAX_LENGTH`). Pelo mesmo teto de 500, `cancel_reason` (execução), `request_reason` (rodada) e `reason` (evento) usam `String(REASON_MAX_LENGTH)`.

**`StockCountExecutionGroupItem`**: `UniqueConstraint("execution_group_id", "count_item_id")` e `UniqueConstraint("execution_group_id", "position")`.

**`StockCountRound`**: `UniqueConstraint("count_item_id", "number", name="uq_stock_count_rounds_item_number")`; `CHECK number_positive`, `kind_valid`, `status_valid`, `reference_not_negative` (`reference_balance >= 0 AND ledger_marker_start >= 0`); `CHECK recount_has_request`: `(kind = 'recount') = (request_reason IS NOT NULL AND requested_by IS NOT NULL AND requested_by_name IS NOT NULL)`; `CHECK submitted_consistent`: `(status = 'open') = (submitted_at IS NULL)`; índice único parcial `uq_stock_count_rounds_live_per_item` em `(count_item_id)` onde `status IN ('open', 'submitted')` (uma rodada viva por item); `reference_balance` `Numeric(20,4)`, `reference_average_cost` `Numeric(20,8)` (nulo), `ledger_marker_start` e `ledger_marker_end` `BigInteger`, `moved_during_count` `Boolean` com `server_default false`, `reference_taken_at` `timestamptz` com `server_default now()`.

**`StockCountMeasurement`**: `UniqueConstraint("round_id", "position", name="uq_stock_count_measurements_round_position")`; `CHECK quantity_not_negative` (`input_quantity >= 0 AND base_quantity >= 0`), `factor_positive`, `unit_or_package` (`(input_unit IS NULL) <> (package_id IS NULL)`), `input_unit_valid` (`input_unit IS NULL OR input_unit IN ('kg', 'g', 'l', 'ml', 'un')`), `package_name_match` (`(package_id IS NULL) = (package_name IS NULL)`); `input_quantity` `Numeric(14,3)`, `applied_factor` `Numeric(14,4)`, `base_quantity` `Numeric(20,4)`; `FK package_id` → `inventory_item_packages.id` com `NO ACTION` (um fardo usada não é apagada, como no livro-razão).

**`StockCountEvent`**: `CHECK event_type_valid`; índice `ix_stock_count_events_execution_created` em `(execution_id, created_at)`; `details` `JSONB`; `created_at` `timestamptz` com `server_default now()`. Só de inserção **pela aplicação** (D3).

**`StockCountCounter`**: PK `(company_id, kind)` com `FK companies.id RESTRICT`; `last_number` `Integer`; `CHECK kind_valid`.

### 6.2. `constants.py`

```python
from datetime import time

DEFAULT_TIMEZONE = "America/Sao_Paulo"  # decision 9; the routine and the execution keep their own column
CODE_PREFIX = "CT-"  # decision 18 (revised): only the execution has a code
CODE_MIN_DIGITS = 4  # CT-0001; wider numbers grow
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
NAME_MAX_LENGTH = 120  # groups and routines, as the inventory items
TEXT_MAX_LENGTH = 1000  # description and instructions
REASON_MIN_LENGTH = 10  # cancel, exclusion and recount reasons, as the ledger reversal
REASON_MAX_LENGTH = 500  # same ceiling as the ledger reason (inventory MOVEMENT_REASON_MAX_LENGTH)
GROUPS_PER_COMPANY_MAX = 200  # bounds GET /groups/options (api-contract §4.7)
GROUP_ITEMS_MAX = 500
ROUTINE_GROUPS_MAX = 20
EXECUTION_ITEMS_MAX = 1000
MEASUREMENTS_PER_ITEM_MAX = 20  # as the packages of an item
SCHEDULE_WINDOW_PAST_DAYS = 90  # decision 20
SCHEDULE_WINDOW_FUTURE_DAYS = 30
SCHEDULE_RANGE_MAX_DAYS = 31


def format_code(number: int) -> str:
    """CT-0042: per company, never reused (decision 18)."""
    return f"{CODE_PREFIX}{number:0{CODE_MIN_DIGITS}d}"
```

### 6.3. `database/repository.py`

`next_code_number(session, *, company_id) -> int`: o upsert com `RETURNING` de `production/database/repository.py:22-33`, com `StockCountCounter`, `kind = 'execution'` e `index_elements=[company_id, kind]`. Nenhuma função do repositório faz `commit`.

### 6.4. `dependencies.py`

```python
# Who reads and works in the stock count module: the cook stays out of V1 (decision 13).
MEMBER_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)
StockCountMemberContext = Annotated[SecurityContext, Depends(require_roles(*MEMBER_ROLES))]
member_dependency = Depends(require_roles(*MEMBER_ROLES))  # for APIRouter(dependencies=[...])
```

Cada router do módulo declara `dependencies=[member_dependency]` (cozinheiro recebe `403 FORBIDDEN_ROLE` em tudo); as rotas só do admin acrescentam `AdminContext` (de `auth.public`) no parâmetro.

### 6.5. `errors.py`

Importa `AppError`, `ConflictError`, `ForbiddenError`, `NotFoundError` de `src.core.errors` e `ErrorDetail`, e define os ajudantes `_unprocessable(code, message, field=None, details=None)` (status `422`) como o `sales/errors.py:13-17`. Sem fábricas: cada spec acrescenta as suas.

### 6.6. `public.py`

Docstring "Public contract of the stock_count module: nothing yet (no module consumes it)" e `__all__: list[str] = []`.

### 6.7. Migração

Skill `migration`. `down_revision = "6eefddedecbd"`. `upgrade` cria as doze tabelas, os `CHECK`s e os índices do §6.1 (`op.create_check_constraint` com o nome curto; a convenção põe o prefixo). `downgrade` apaga as tabelas na ordem inversa das chaves e **recusa** quando existe execução (`DO $$ ... RAISE EXCEPTION 'stock_count_executions has rows: the downgrade would erase count history' ... $$`), padrão da `b5841d7828da`. Validar `upgrade` → `downgrade -1` (**confirmação do usuário antes**, `AGENT.md` §6.2) → `upgrade` no banco local e `uv run alembic check` limpo.

### 6.8. `tests/modules/stock_count/conftest.py`

Importa por nome as fixtures de `tests/modules/inventory/conftest.py` (lista de `tests/modules/sales/conftest.py:17-53`: empresas A e B, papéis, `headers_of`, `make_item`, `make_category`, `committed_company`...) e define:
- `purge_stock_count(session, company_id)`: apaga, na ordem das chaves, eventos, medições, rodadas, associações de grupo, itens, grupos de execução, execuções (as correções antes das originais), rotinas e seus grupos, grupos e contadores da empresa, **antes** do `purge_company` do estoque (fixture `committed_stock_count_company` o chama no `finally`);
- `make_group(...)`, `make_routine(...)`, `make_execution(...)`: inserem o mínimo válido (grupo com um insumo; rotina diária ativa com o responsável pedido; execução `in_progress` avulsa) e devolvem o model;
- `STOCK_COUNT_URL = "/api/v1/stock-count"`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Contador só da execução, por empresa e sem ano | Decisão 18 revisada em 2026-11-24: só o `CT-NNNN` é citado (motivo do ajuste, contagem corretiva); rotina e grupo se identificam pelo nome único. A tabela mantém a chave `(empresa, tipo)` para não refazer a migração se um código voltar |
| D2 | O estado `draft` fica só para avulsa (`draft_is_ad_hoc`) | Ocorrência de rotina nasce já iniciada ou cancelada (decisão 10) |
| D3 | Eventos só de inserção pela aplicação, sem gatilho no banco | O repositório só tem `insert` e um teste de arquitetura de uso o confere; o gatilho do `inventory` protege dinheiro, aqui a trilha é informativa e o custo de manter outro gatilho não compensa. Reabrir se uma auditoria pedir |
| D4 | `position` não é único em grupos e rotinas, é em execuções | Grupos e rotinas reordenam; a execução é congelada |
| D5 | Cópias de nome, SKU e categoria nos itens, nome da rotina e do grupo na execução | O histórico não muda se o cadastro mudar (decisão 23); as `FK` são `RESTRICT` |
| D6 | `package_id` com `NO ACTION` e `package_name` copiado | O fardo usada não pode ser apagada e o nome histórico não se perde |
| D7 | Uma rodada viva por item por índice único parcial | O banco impede duas rodadas abertas ou enviadas do mesmo item |
| D8 | Nomes de responsável e de quem agiu copiados nas linhas | O funcionário pode ser desativado; o módulo não lê a tabela `users` (fronteira de módulos) |
| D9 | `weekdays` em dias ISO (1 a 7) | Python `date.isoweekday()` e `CHECK` simples |

## 8. Ajustes em outras specs e regras

- **Testes existentes:** nenhum quebra. `test_architecture.py` inclui `stock_count` por `MODULES` sem mudança.
- `.agent/CODEMAP.md`: ao implementar, a linha do `stock-count` troca "a criar na Stock-Count 01" por `backend/src/modules/stock_count/` e o módulo entra na tabela de dependências (`auth`, `inventory`).
- `rules/backend-architecture.md` §4: sem linha nova (nenhum módulo consome o `stock_count`).
- Os `SUMMARY.md` e `CHANGELOG.md` do `stock-count` nascem ao concluir a série.

## 9. Critérios de aceite

- [x] Doze tabelas criadas com os `CHECK` e índices do §6.1; `alembic check` limpo; `upgrade`/`downgrade -1`/`upgrade` validados no banco local. (`upgrade` e `alembic check` ok; `downgrade -1` não verificado, ver Revisão 2.)
- [x] `format_code(42)` = `"CT-0042"`; o contador é por empresa e só avança se a transação confirma.
- [x] `NO_STORE_PREFIXES` tem `/api/v1/stock-count`.
- [x] `test_architecture` verde com o módulo novo; README de código valida (`check_harness.py`).
- [x] Casos da §10 e suíte completa do backend (`TEST_DB=local uv run pytest`) verdes.

## 10. Casos de teste

**`test_stock_count_models.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `format_code` para 1, 42 e 12345 | `CT-0001`, `CT-0042`, `CT-12345` |
| 02 | `next_code_number` três vezes na empresa A e uma na B | 1, 2, 3; 1 |
| 03 | `next_code_number` numa transação revertida (`begin_nested` + rollback) | O número volta |
| 04 | Dois grupos com o mesmo nome normalizado na empresa A; o mesmo nome na B | `IntegrityError` (`uq_stock_count_groups_company_name`); a B passa |
| 05 | Rotina semanal sem `weekdays`; diária com `weekdays`; `weekdays` com 8; mensal sem `month_day`; `month_day` 32 | `IntegrityError` (`weekdays_match`, `month_day_match`) |
| 06 | Execução de rotina sem `scheduled_for`; avulsa com `scheduled_for`; `scope = 'routine'` sem rotina | `IntegrityError` `routine_consistent` |
| 07 | Execução `draft` de rotina; `completed` sem `validated_by`; `cancelled` sem motivo; `draft` com `started_at` | `IntegrityError` (`draft_is_ad_hoc`, `status_columns_consistent`) |
| 08 | Duas execuções da mesma rotina e data; a mesma data em outra rotina | `IntegrityError` `uq_stock_count_executions_routine_date`; a outra passa |
| 09 | Duas execuções `in_progress` (ou uma `in_progress` e uma `awaiting_validation`) da mesma rotina; uma `completed` e uma `in_progress` | `IntegrityError` `uq_stock_count_executions_open_per_routine`; a segunda combinação passa |
| 10 | Duas execuções não canceladas que corrigem a mesma; uma cancelada e uma ativa | `IntegrityError` `uq_stock_count_executions_correction`; a segunda combinação passa |
| 11 | Item excluído sem motivo; item não excluído com motivo; o mesmo insumo duas vezes na execução; `version` 0; `cause` fora da lista | `IntegrityError` (`exclusion_consistent`, `uq_stock_count_items_execution_item`, `version_positive`, `cause_valid`) |
| 12 | Duas rodadas vivas (`open` ou `submitted`) do mesmo item; uma `superseded` e uma `open`; rodada `recount` sem motivo; `open` com `submitted_at` | `IntegrityError` `uq_stock_count_rounds_live_per_item`, `recount_has_request`, `submitted_consistent`; a segunda combinação passa |
| 13 | Medição com `input_unit` e `package_id` juntos, nenhum dos dois, quantidade negativa, fator 0, `package_id` sem `package_name`; quantidade 0 explícita | `IntegrityError` nas quatro primeiras; a de zero passa |
| 14 | Apagar a execução remove itens, rodadas, medições, grupos congelados e eventos (cascata); apagar um insumo ou fardo usados é recusado | Cascata ok; `IntegrityError` (`RESTRICT`/`NO ACTION`) |

**`test_stock_count_foundation.py`**

| # | Caso | Esperado |
|---|------|----------|
| 15 | `src.main.NO_STORE_PREFIXES` e uma resposta de `/api/v1/stock-count/qualquer` (admin) | Contém o prefixo; `404` com `Cache-Control: no-store` |
| 16 | `dependencies.MEMBER_ROLES` e a dependência de papel | Admin e estoquista; cozinheiro recebe `FORBIDDEN_ROLE` numa rota de teste montada com `member_dependency` |
| 17 | `src.modules.stock_count.public.__all__` | `[]` e nenhum model exportado |
| 18 | `Base.metadata` | Contém as doze tabelas do §5 |
