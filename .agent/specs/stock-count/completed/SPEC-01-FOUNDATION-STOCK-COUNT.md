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

Criar `backend/src/modules/stock_count/` com tudo o que as specs 02 a 06 assumem, sem nenhuma rota: as **doze tabelas** e a migração; o código `CT-NNNN` da execução (contador por empresa, nunca reaproveitado; rotina e grupo só têm nome único por empresa); o esqueleto (`constants.py`, `dependencies.py`, `errors.py`, `public.py` vazio, `routers/`, README de código, registro no `alembic/env.py` e `NO_STORE_PREFIXES`); as fixtures de teste.

## 2. Escopo

**Dentro:** models, enums e migração; `format_code` e `next_code_number`; `dependencies.py`; registro em `alembic/env.py` e `NO_STORE_PREFIXES`; README do módulo; fixtures.

**Fora:** qualquer rota e regra de negócio (Stock-Count 02 em diante); leitura do marcador do livro-razão (Inventory 27); o `include_router` (cada spec registra o seu); a linha do `CODEMAP` (feita ao implementar, §8); `SUMMARY.md` e `CHANGELOG.md` (fim da série).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/__init__.py`, `database/__init__.py`, `routers/__init__.py`, `schemas/__init__.py`, `services/__init__.py` | criar | Marcam os pacotes |
| `backend/src/modules/stock_count/constants.py` | criar | Fuso, prefixo, limites e `format_code` (§6.2) |
| `backend/src/modules/stock_count/dependencies.py` | criar | Papéis do módulo (§6.4) |
| `backend/src/modules/stock_count/errors.py` | criar | Ajudantes de erro, sem fábricas (§6.5) |
| `backend/src/modules/stock_count/public.py` | criar | Contrato público, `__all__` vazio (§6.6) |
| `backend/src/modules/stock_count/database/model.py` | criar | Models e enums (§5, §6.1) |
| `backend/src/modules/stock_count/database/repository.py` | criar | `next_code_number` (§6.3) |
| `backend/src/modules/stock_count/README.md` | criar | README de código (`AGENT.md` §5) |
| `backend/alembic/versions/<rev>_stock_count_create_tables.py` | criar | Tabelas, `CHECK`s e índices (§6.7) |
| `backend/alembic/env.py` | alterar | `import src.modules.stock_count.database.model` |
| `backend/src/main.py` | alterar | `"/api/v1/stock-count"` em `NO_STORE_PREFIXES` |
| `backend/tests/modules/stock_count/conftest.py` | criar | Fixtures (§6.8) |
| `backend/tests/modules/stock_count/test_stock_count_models.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/stock_count/test_stock_count_foundation.py` | criar | Casos 15 a 18 |

Padrões reaproveitados: `production` (`ProductionOrderCounter`, `next_code_number` com upsert `RETURNING`: transação revertida devolve o número); mixins `TenantMixin`, `AuditMixin`, `TimestampMixin`, `UUIDPrimaryKeyMixin` (`core/database/base.py`, nomes `ck_%(table_name)s_%(constraint_name)s`, `uq_%(table_name)s_%(column_0_name)s`); `require_roles`, `CompanyRole`, `AdminContext`, `SecurityContext` de `auth.public`; `test_architecture.py` percorre `src/modules/*` sozinho. Sem teste de nomes do contrato público (nenhum módulo consome o `stock_count`). Logging sem configuração própria (`logging.getLogger(__name__)`). Fuso `zoneinfo.ZoneInfo("America/Sao_Paulo")`: nenhuma dependência nova.

## 4. Contrato da API

Nenhuma rota. `main.py` só inclui o prefixo em `NO_STORE_PREFIXES`; `/api/v1/stock-count/qualquer` responde `404` com `Cache-Control: no-store`.

## 5. Schemas (tabelas)

Todas com `TenantMixin`, prefixo `stock_count_`.

| Tabela | Para quê | Colunas principais |
|--------|----------|--------------------|
| `stock_count_groups` | Grupo de insumos (decisões 15, 16) | `name`, `normalized_name`; `description` (nula); `is_active`; `last_changed_by_name`; auditoria e tempo |
| `stock_count_group_items` | Insumos do grupo, em ordem | `group_id` (`CASCADE`), `item_id` (`inventory_items`, `RESTRICT`), `position` |
| `stock_count_routines` | Regra da rotina (decisões 9, 19) | `name`, `normalized_name`; `instructions` (nula); `default_responsible_id` (`users`, `RESTRICT`), `default_responsible_name`; `modality`; `frequency`; `weekdays` (`ARRAY(SmallInteger)`, nula); `month_day` (`SmallInteger`, nula); `starts_on` (`Date`); `scheduled_time` (`Time`); `timezone`; `status`; `last_changed_by_name`; auditoria e tempo |
| `stock_count_routine_groups` | Grupos da rotina, em ordem | `routine_id` (`CASCADE`), `group_id` (`RESTRICT`), `position` |
| `stock_count_executions` | A execução (decisões 2, 10 a 12) | `code_number`; `scope`; `routine_id` (nulo, `RESTRICT`), `routine_name` (cópia); `scheduled_for` (`Date`, nula); `timezone`; `modality`; `instructions` (congeladas); `status`; `default_responsible_id` (nulo), `responsible_id`, `responsible_name`; `created_by_name`; `corrects_execution_id` (nulo); `started_at`, `submitted_at`, `validated_at`, `validated_by`, `validated_by_name`, `cancelled_at`, `cancelled_by`, `cancelled_by_name`, `cancel_reason`; auditoria e tempo |
| `stock_count_execution_groups` | Grupos congelados na execução | `execution_id` (`CASCADE`), `group_id` (`RESTRICT`), `group_name` (cópia), `position` |
| `stock_count_items` | Resultado único de um insumo (decisões 16, 23, 24, 26) | `execution_id` (`CASCADE`), `item_id` (`RESTRICT`), `position`; cópias `item_name`, `item_sku`, `category_name`, `kind`, `unit`, `base_unit`; `status`; `version`; `cause` (código da lista fechada); `excluded_at`, `excluded_by`, `excluded_by_name`, `excluded_reason`; tempo |
| `stock_count_execution_group_items` | Itens de cada grupo congelado | `execution_group_id` (`CASCADE`), `count_item_id` (`CASCADE`), `position` |
| `stock_count_rounds` | Tentativa de conferir um item (decisões 6, 30) | `count_item_id` (`CASCADE`), `number`, `kind`, `status`; referência: `reference_balance`, `reference_average_cost`, `ledger_marker_start`, `ledger_marker_end`, `moved_during_count`, `reference_taken_at`; `requested_by`, `requested_by_name`, `request_reason` (só recontagem); `started_at`, `submitted_at` |
| `stock_count_measurements` | Parcela física medida (decisões 5, 28) | `round_id` (`CASCADE`), `position`; `input_quantity`, `input_unit` ou `package_id` + `package_name`, `applied_factor`, `base_quantity`; `created_by_name`; auditoria |
| `stock_count_events` | Trilha só de inserção (decisão 33) | `execution_id` (`CASCADE`), `count_item_id` (nulo, `CASCADE`), `event_type`, `actor_name`, `reason`, `details` (`JSONB`), `created_at`; `created_by` |
| `stock_count_counters` | Contador do `CT-NNNN` | PK `(company_id, kind)` (só `kind = 'execution'`), `last_number` |

## 6. Especificação técnica

### 6.1. `database/model.py`

Enums (`StrEnum`, `_values(enum)`): `Modality` (`BLIND`, `OPEN`), `Frequency` (`DAILY`, `WEEKLY`, `BIWEEKLY`, `MONTHLY`), `RoutineStatus` (`ACTIVE`, `PAUSED`), `ExecutionStatus` (`DRAFT`, `IN_PROGRESS`, `AWAITING_VALIDATION`, `COMPLETED`, `CANCELLED`), `ExecutionScope` (`ROUTINE`, `ALL`, `CATEGORIES`, `GROUPS`, `ITEMS`), `ItemStatus` (`PENDING`, `COUNTED`, `EXCLUDED`), `RoundKind` (`INITIAL`, `RECOUNT`), `RoundStatus` (`OPEN`, `SUBMITTED`, `SUPERSEDED`), `EventType` (`STARTED`, `SUBMITTED`, `ASSIGNED`, `ITEM_EXCLUDED`, `CANCELLED`, `RECOUNT_REQUESTED`, `VALIDATED`, `DAY_CANCELLED`), `CauseCode` (`breakage`, `waste`, `unlogged_consumption`, `unlogged_entry`, `count_error`, `unidentified`), `CounterKind` (`EXECUTION`).

- **`StockCountGroup`**: `uq_stock_count_groups_company_name` `(company_id, normalized_name)`; `CHECK name_not_blank`.
- **`StockCountGroupItem`**: `uq_stock_count_group_items_group_item`; `CHECK position_not_negative`; índice `ix_stock_count_group_items_group_position` `(group_id, position)`. A ordem não é única (reordenar troca posições): vem de `(position, id)`.
- **`StockCountRoutine`**: `uq_stock_count_routines_company_name`; `CHECK modality_valid`, `frequency_valid`, `status_valid`, `name_not_blank`; `CHECK weekdays_match`: `(frequency = 'weekly') = (weekdays IS NOT NULL) AND (weekdays IS NULL OR (cardinality(weekdays) BETWEEN 1 AND 7 AND weekdays <@ ARRAY[1..7]::smallint[]))`; `CHECK month_day_match`: `(frequency = 'monthly') = (month_day IS NOT NULL) AND (month_day IS NULL OR month_day BETWEEN 1 AND 31)`; `timezone` `String(40)`, `server_default 'America/Sao_Paulo'`; `weekdays` em dias ISO (1 = segunda, 7 = domingo).
- **`StockCountRoutineGroup`**: `uq_stock_count_routine_groups_routine_group`; `CHECK position_not_negative`.
- **`StockCountExecution`**: `uq_stock_count_executions_company_code` `(company_id, code_number)`; `CHECK status_valid`, `scope_valid`, `modality_valid`; `CHECK routine_consistent`: `(routine_id IS NULL) = (scheduled_for IS NULL) AND (routine_id IS NULL) = (routine_name IS NULL) AND (scope = 'routine') = (routine_id IS NOT NULL)`; `CHECK draft_is_ad_hoc`: `status <> 'draft' OR routine_id IS NULL`; `CHECK correction_not_self`; `CHECK status_columns_consistent`: `draft` sem `started_at`, `submitted_at`, `validated_at`, `cancelled_at`; `in_progress` com `started_at` e sem `validated_at`/`cancelled_at` (aceita `submitted_at`: a recontagem devolve a execução a esse estado); `awaiting_validation` com `started_at` e `submitted_at`, sem `validated_at`/`cancelled_at`; `completed` com `started_at`, `submitted_at`, `validated_at`, `validated_by`, `validated_by_name`, sem `cancelled_at`; `cancelled` com `cancelled_at`, `cancelled_by`, `cancelled_by_name`, `cancel_reason`, sem `validated_at`. Únicos parciais: `uq_stock_count_executions_routine_date` `(routine_id, scheduled_for)` onde `routine_id IS NOT NULL` (decisão 10); `uq_stock_count_executions_open_per_routine` `(routine_id)` onde `status IN ('in_progress', 'awaiting_validation')` (decisão 11); `uq_stock_count_executions_correction` `(corrects_execution_id)` onde `corrects_execution_id IS NOT NULL AND status <> 'cancelled'` (decisão 31: uma correção ativa por contagem). Comuns: `ix_stock_count_executions_company_status` `(company_id, status)`; `ix_stock_count_executions_company_scheduled` `(company_id, scheduled_for)`; `ix_stock_count_executions_company_validated` `(company_id, validated_at)` onde `validated_at IS NOT NULL`. FKs `responsible_id`, `default_responsible_id`, `validated_by`, `cancelled_by` → `users.id RESTRICT`; `corrects_execution_id` → `stock_count_executions.id RESTRICT`.
- **`StockCountExecutionGroup`**: únicos `(execution_id, group_id)` e `(execution_id, position)` (`uq_stock_count_execution_groups_group`, `..._position`); imutável.
- **`StockCountItem`**: `uq_stock_count_items_execution_item`, `uq_stock_count_items_execution_position`; `CHECK status_valid`, `version_positive` (`version >= 1`, default 1), `kind_valid` (`raw`, `semi_prepared`), `cause_valid` (`cause IS NULL OR cause IN (CauseCode)`), `exclusion_consistent`: `(status = 'excluded') = (excluded_at, excluded_by, excluded_by_name e excluded_reason todos preenchidos)`; índice por `execution_id`; FKs `item_id` → `inventory_items.id RESTRICT`, `excluded_by` → `users.id RESTRICT`. Tamanhos: `item_name` 120, `item_sku` 40, `category_name` 80, `unit` e `base_unit` 2, `cause` 30, `excluded_reason` 500 (`REASON_MAX_LENGTH`; o mesmo teto vale para `cancel_reason`, `request_reason` e `reason` do evento).
- **`StockCountExecutionGroupItem`**: únicos `(execution_group_id, count_item_id)` e `(execution_group_id, position)`.
- **`StockCountRound`**: `uq_stock_count_rounds_item_number` `(count_item_id, number)`; `CHECK number_positive`, `kind_valid`, `status_valid`, `reference_not_negative` (`reference_balance >= 0 AND ledger_marker_start >= 0`), `recount_has_request`: `(kind = 'recount') = (request_reason, requested_by e requested_by_name preenchidos)`, `submitted_consistent`: `(status = 'open') = (submitted_at IS NULL)`; único parcial `uq_stock_count_rounds_live_per_item` `(count_item_id)` onde `status IN ('open', 'submitted')` (uma rodada viva por item). Tipos: `reference_balance` `Numeric(20,4)`, `reference_average_cost` `Numeric(20,8)` (nulo), `ledger_marker_start`/`ledger_marker_end` `BigInteger`, `moved_during_count` `Boolean` default false, `reference_taken_at` `timestamptz` default `now()`.
- **`StockCountMeasurement`**: `uq_stock_count_measurements_round_position`; `CHECK quantity_not_negative` (`input_quantity >= 0 AND base_quantity >= 0`), `factor_positive`, `unit_or_package` (`(input_unit IS NULL) <> (package_id IS NULL)`), `input_unit_valid` (`kg`, `g`, `l`, `ml`, `un`), `package_name_match` (`(package_id IS NULL) = (package_name IS NULL)`); `input_quantity` `Numeric(14,3)`, `applied_factor` `Numeric(14,4)`, `base_quantity` `Numeric(20,4)`; FK `package_id` → `inventory_item_packages.id` `NO ACTION` (fardo usado não se apaga, como no livro-razão).
- **`StockCountEvent`**: `CHECK event_type_valid`; índice `ix_stock_count_events_execution_created` `(execution_id, created_at)`; `details` `JSONB`; `created_at` `timestamptz` default `now()`. Só de inserção **pela aplicação** (D3).
- **`StockCountCounter`**: PK `(company_id, kind)`, FK `companies.id RESTRICT`; `last_number` `Integer`; `CHECK kind_valid`.

### 6.2. `constants.py`

`DEFAULT_TIMEZONE = "America/Sao_Paulo"`; `CODE_PREFIX = "CT-"`; `CODE_MIN_DIGITS = 4` (números maiores crescem); `ACTOR_NAME_MAX_LENGTH = 150`; `NAME_MAX_LENGTH = 120`; `TEXT_MAX_LENGTH = 1000`; `REASON_MIN_LENGTH = 10`; `REASON_MAX_LENGTH = 500`; `GROUPS_PER_COMPANY_MAX = 200` (limita `GET /groups/options`, `api-contract` §4.7); `GROUP_ITEMS_MAX = 500`; `ROUTINE_GROUPS_MAX = 20`; `EXECUTION_ITEMS_MAX = 1000`; `MEASUREMENTS_PER_ITEM_MAX = 20`; `SCHEDULE_WINDOW_PAST_DAYS = 90`; `SCHEDULE_WINDOW_FUTURE_DAYS = 30`; `SCHEDULE_RANGE_MAX_DAYS = 31`. `format_code(number)` → `"CT-0042"` (por empresa, nunca reaproveitado; decisão 18).

### 6.3. `database/repository.py`

`next_code_number(session, *, company_id) -> int`: upsert com `RETURNING` (como `production/database/repository.py`), com `StockCountCounter`, `kind = 'execution'`, `index_elements=[company_id, kind]`. Nenhuma função do repositório faz `commit`.

### 6.4. `dependencies.py`

`MEMBER_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)` (o cozinheiro fica fora da V1, decisão 13); `StockCountMemberContext = Annotated[SecurityContext, Depends(require_roles(*MEMBER_ROLES))]`; `member_dependency = Depends(require_roles(*MEMBER_ROLES))` para `APIRouter(dependencies=[...])`. Cada router declara `dependencies=[member_dependency]` (cozinheiro recebe `403 FORBIDDEN_ROLE` em tudo); rotas só do admin acrescentam `AdminContext` (de `auth.public`).

### 6.5. `errors.py`

Importa `AppError`, `ConflictError`, `ForbiddenError`, `NotFoundError` de `src.core.errors` e `ErrorDetail`; define `_unprocessable(code, message, field=None, details=None)` (`422`) como `sales/errors.py`. Sem fábricas: cada spec acrescenta as suas.

### 6.6. `public.py`

Docstring "Public contract of the stock_count module: nothing yet (no module consumes it)" e `__all__: list[str] = []`.

### 6.7. Migração

Skill `migration`. `down_revision = "6eefddedecbd"`. `upgrade` cria as doze tabelas, `CHECK`s e índices do §6.1. `downgrade` apaga as tabelas na ordem inversa das chaves e **recusa** quando existe execução (`DO $$ ... RAISE EXCEPTION 'stock_count_executions has rows: the downgrade would erase count history' ... $$`, padrão da `b5841d7828da`). Validar `upgrade` → `downgrade -1` (**confirmação do usuário antes**, `AGENT.md` §6.2) → `upgrade` no banco local e `uv run alembic check` limpo.

### 6.8. `tests/modules/stock_count/conftest.py`

Importa por nome as fixtures de `tests/modules/inventory/conftest.py` (lista de `tests/modules/sales/conftest.py`: empresas A e B, papéis, `headers_of`, `make_item`, `make_category`, `committed_company`...) e define `purge_stock_count(session, company_id)` (apaga eventos, medições, rodadas, associações, itens, grupos de execução, execuções com as correções antes das originais, rotinas e seus grupos, grupos e contadores, **antes** do `purge_company` do estoque; a fixture `committed_stock_count_company` o chama no `finally`), `make_group(...)`, `make_routine(...)`, `make_execution(...)` (mínimo válido: grupo com um insumo; rotina diária ativa; execução `in_progress` avulsa) e `STOCK_COUNT_URL = "/api/v1/stock-count"`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Contador só da execução, por empresa e sem ano | Decisão 18 revisada: só o `CT-NNNN` é citado; a chave `(empresa, tipo)` evita refazer a migração se um código voltar |
| D2 | `draft` só para avulsa (`draft_is_ad_hoc`) | Ocorrência de rotina nasce iniciada ou cancelada (decisão 10) |
| D3 | Eventos só de inserção pela aplicação, sem gatilho no banco | Repositório só tem `insert` e um teste de arquitetura confere; a trilha é informativa. Reabrir se uma auditoria pedir |
| D4 | `position` não é único em grupos e rotinas; é em execuções | Grupos e rotinas reordenam; a execução é congelada |
| D5 | Cópias de nome, SKU e categoria nos itens, nome da rotina e do grupo na execução | Histórico não muda com o cadastro (decisão 23); FKs `RESTRICT` |
| D6 | `package_id` `NO ACTION` e `package_name` copiado | O fardo usado não se apaga e o nome histórico se mantém |
| D7 | Uma rodada viva por item (índice único parcial) | O banco impede duas rodadas abertas ou enviadas do mesmo item |
| D8 | Nomes de responsável e de quem agiu copiados nas linhas | O funcionário pode ser desativado; o módulo não lê `users` |
| D9 | `weekdays` em dias ISO (1 a 7) | `date.isoweekday()` e `CHECK` simples |

## 8. Ajustes em outras specs e regras

- Testes existentes: nenhum quebra (`test_architecture.py` inclui `stock_count` por `MODULES`).
- `.agent/CODEMAP.md`: a linha do `stock-count` passa a `backend/src/modules/stock_count/` e o módulo entra na tabela de dependências (`auth`, `inventory`). `rules/backend-architecture.md` §4: sem linha nova.
- `SUMMARY.md` e `CHANGELOG.md` do módulo nascem ao concluir a série.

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
