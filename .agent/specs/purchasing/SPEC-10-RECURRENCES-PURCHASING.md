# Purchasing 10 — Recorrências: cadastro, calendário, pausar e excluir (e a migração da Onda 3)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Purchasing 01](./completed/SPEC-01-FOUNDATION-PURCHASING.md) (tabelas da compra), [Purchasing 02](./completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (`build_lines`, `pricing`, erros das linhas) |
| Bloqueia     | [Purchasing 11](./SPEC-11-RECURRENCE-DRAFTS-PURCHASING.md) (geração e "Expirado"), [Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md) (índices da Visão Geral nesta migração); specs de frontend da Onda 3 (fase 4) |
| Referência   | [Acordo](../../docs/purchasing/ACORDO.md) decisões 3, 10, 13 (corrigida) e 14; [V2](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-01, R-06, T-01, T-03, §12 (recorrência idempotente). Precedente de calendário: rotinas da Contagem ([Stock-Count 03](../stock-count/completed/SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md)), `stock_count/services/recurrence.py`. Sem frame (o design da Onda 3 vem depois desta fase) |

> **Aprovada pelo usuário em 2026-12-19**, com as recomendações A de Q1 a Q4 e as decisões leves da Onda 3. **Q1 A** (quantidade na recorrência) (a recorrência guarda a quantidade de cada insumo, como a Nova compra). Ver o índice, [perguntas da Onda 3](./README.md#perguntas-da-onda-3).

---

## 1. Objetivo

Cadastrar **recorrências** de compra (R-01): nome, descrição, **calendário** (diária, semanal, quinzenal ou mensal) e os **insumos**, no mesmo padrão das linhas da Nova compra (insumo, quantidade em unidade ou embalagem e fornecedor opcional). A recorrência pode ser **pausada**, **reativada**, **editada** e **excluída**. Esta spec também traz a **migração única da Onda 3**: as tabelas da recorrência, as colunas da compra gerada e do status "Expirado" (usadas pela [Purchasing 11](./SPEC-11-RECURRENCE-DRAFTS-PURCHASING.md)) e os índices da Visão Geral ([Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md)). Gerar o rascunho fica na 11.

## 2. Escopo

**Dentro do escopo**
- Tabelas `purchase_recurrences` e `purchase_recurrence_items`.
- Colunas novas em `purchases` (`recurrence_id`, `recurrence_name`, `occurrence_on`, `expired_at`), o valor `expired` no `CHECK` de status, e os índices da Onda 3 (§6.3).
- Rotas `GET/POST /recurrences`, `GET/PATCH/DELETE /recurrences/{recurrence_id}`, `PATCH /recurrences/{recurrence_id}/status`.
- Calendário puro (`services/recurrence_calendar.py`): datas da recorrência e a próxima ocorrência.
- Teste de arquitetura sem mudança (`public.py` continua vazio).

**Fora do escopo**
- Gerar o rascunho ao acessar Compras, expirar o anterior e o `PURCHASE_EXPIRED`: [Purchasing 11](./SPEC-11-RECURRENCE-DRAFTS-PURCHASING.md). Nesta spec, `purchases.status = 'expired'` existe no banco, mas nenhuma rota o grava.
- Histórico de compras por recorrência (lista das ocorrências): fora do MVP (V2 não pede); o detalhe mostra só o último rascunho gerado (§5).
- Lembrete, notificação, horário e responsável da recorrência: fora do escopo (acordo §7; decisão 14, "sem agendador nem notificação").
- Frequência "personalizada" (a cada X dias, datas avulsas) do texto original (`anexos/RistoApp_Compras_Recorrentes.md` §3): fora (D2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/constants.py` | alterar | `DEFAULT_TIMEZONE`, `TIMEZONE_MAX_LENGTH`, `RECURRENCES_MAX`, `RECURRENCE_NAME_*` (§6.1) |
| `backend/src/modules/purchasing/database/model.py` | alterar | Enums `RecurrenceFrequency`, `RecurrenceStatus`; `PurchaseStatus.EXPIRED`; tabelas novas; colunas, `CHECK`s e índices de `purchases` e `purchase_items` (§6.3) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Leituras e escritas da recorrência (§6.8) |
| `backend/src/modules/purchasing/routers/recurrences.py` | criar | Rotas do §4 |
| `backend/src/modules/purchasing/schemas/recurrences.py` | criar | §5 |
| `backend/src/modules/purchasing/services/recurrence_calendar.py` | criar | Calendário puro (§6.4) |
| `backend/src/modules/purchasing/services/recurrences.py` | criar | Criar, editar, pausar e reativar, excluir (§6.5 a §6.7) |
| `backend/src/modules/purchasing/services/recurrence_reads.py` | criar | Lista e detalhe, com os avisos das linhas (§6.9) |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.7 |
| `backend/src/modules/purchasing/README.md` | alterar | Arquivos novos em `routers/`, `schemas/`, `services/`; a recorrência no propósito |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_recurrences_router)` |
| `backend/alembic/versions/<rev>_purchasing_add_recurrences.py` | criar | §6.10 (encadeada em `345c6ac08893`) |
| `backend/tests/modules/purchasing/conftest.py` | alterar | `purge_purchasing` apaga também `purchase_recurrence_items` e `purchase_recurrences` (antes das compras: a FK da compra para a recorrência é `RESTRICT`) |
| `backend/tests/modules/purchasing/test_purchasing_models.py` | alterar | Caso 06 da Purchasing 01 (ver §8) |
| `backend/tests/modules/purchasing/test_recurrence_calendar.py` | criar | Casos 01 a 12 |
| `backend/tests/modules/purchasing/test_recurrences.py` | criar | Casos 13 a 44 |
| `backend/tests/modules/purchasing/test_recurrence_models.py` | criar | Casos 45 a 52 |
| `backend/tests/modules/purchasing/test_recurrences_migration.py` | criar | Casos 53 e 54 (Postgres local) |

Conferido no código (2026-12-19):
- Calendário da Contagem: `stock_count/services/recurrence.py` (`occurrences`, `local_today`, quinzenal a cada 14 dias desde `starts_on`, mensal no último dia quando o mês é mais curto) e `stock_count/schemas/routines.py` (`calendar_problem`, dias ISO 1 a 7). O `purchasing` **não** importa esses arquivos (só `public.py`, `backend-architecture.md` §4.1) e o `public.py` da Contagem não os expõe: o calendário é copiado (D3).
- `purchase_lines.build_lines` valida e copia as linhas com leituras em lote (Purchasing 02 §6.2); a recorrência usa a mesma função (mesmas regras e códigos, `field = items.{i}.{campo}`).
- `inventory` `delete_item` trata a FK `RESTRICT` como `ITEM_IN_USE` (`inventory/services/items.py:847`): um insumo numa recorrência não se apaga (como numa compra). Embalagem: `package_id` sem FK, com nome e fator copiados (Purchasing 01 D6); apagar a embalagem não quebra a recorrência.
- Teste `test_there_is_no_expired_status_and_deleting_a_purchase_deletes_its_lines` (`tests/modules/purchasing/test_purchasing_models.py:99`) espera `status='expired'` recusado: passa a recusar só o `expired` **sem** as colunas do §6.3 (§8).
- O teste de migração da Purchasing 01 (`test_purchasing_migration.py`) sobe e desce entre revisões fixas (`d301118bfa41` ↔ `345c6ac08893`): não quebra com a migração nova.
- `api-contract.md` §2: alteração de regra própria por `PATCH /{id}/status` (precedente `PATCH /inventory/suppliers/{supplier_id}/status`, Inventory 52).

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. Todas as rotas: `PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`, decisão 3). Recorrência de outra empresa: `404 RECURRENCE_NOT_FOUND`. Rotas estáticas (`/recurrences/generate`, da Purchasing 11) antes de `/{recurrence_id}`.

### 4.1. `GET /recurrences` — lista

`ListRecurrencesQuery` (§5): `page`, `page_size`, `status` (`active`, `paused`), `search` (nome sem acento). Ordem: `normalized_name`, `id`. `200 PaginatedResponse[RecurrenceListOut]`.

### 4.2. `POST /recurrences` — cadastrar

Corpo `CreateRecurrenceRequest`. `201 SuccessResponse[RecurrenceOut]`, `status="active"`.

### 4.3. `GET /recurrences/{recurrence_id}` — detalhe

`200 SuccessResponse[RecurrenceOut]`.

### 4.4. `PATCH /recurrences/{recurrence_id}` — editar

Corpo `UpdateRecurrenceRequest`: `expected_updated_at` obrigatório; os demais campos opcionais; `items` é a **lista completa** (como o rascunho, Purchasing 02 D1). `200 SuccessResponse[RecurrenceOut]`. Corpo sem mudança efetiva → `200`, nada gravado. A edição vale para as **próximas** ocorrências: o rascunho já gerado não muda (é uma cópia).

### 4.5. `PATCH /recurrences/{recurrence_id}/status` — pausar ou reativar

Corpo `RecurrenceStatusRequest` (`status`: `active` ou `paused`). `200 SuccessResponse[RecurrenceOut]`. Mesmo status → `200`, nada gravado. Sem token: pausar e reativar não perdem edição de ninguém.

### 4.6. `DELETE /recurrences/{recurrence_id}` — excluir

`204`. Apaga a recorrência e as linhas dela. As compras que ela gerou ficam (com a cópia do nome e da data da ocorrência, §6.7); o rascunho ainda aberto vira um rascunho comum e não expira mais.

### 4.7. Erros

| Código | Status | `field` | Quando | Rotas |
|--------|--------|---------|--------|-------|
| `RECURRENCE_NOT_FOUND` (novo) | `404` | — | Inexistente ou de outra empresa | detalhe, editar, status, excluir |
| `RECURRENCE_NAME_TAKEN` (novo) | `409` | `name` | Outra recorrência da empresa com o mesmo nome normalizado | cadastrar, editar |
| `RECURRENCE_CHANGED` (novo) | `409` | — | `expected_updated_at` diferente do atual | editar |
| `RECURRENCE_LIMIT_REACHED` (novo) | `409` | — | A empresa já tem `RECURRENCES_MAX` recorrências | cadastrar |
| `RECURRENCE_STARTS_IN_PAST` (novo) | `422` | `starts_on` | `starts_on` antes de hoje (fuso da recorrência), ao cadastrar ou ao mudar a data | cadastrar, editar |
| Erros das linhas | Purchasing 02 §4.8 | `items.{i}.{campo}` | `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE`, `UNIT_NOT_ALLOWED`, `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` | cadastrar, editar (com `items`) |
| `VALIDATION_ERROR` | `422` | caminho | Formato (§5): nome, sem itens, mais de 100, insumo repetido, calendário incoerente (`weekdays`, `month_day`) | cadastrar, editar, status |

Mensagens novas (texto de tela, aguardam o design):
- `RECURRENCE_NOT_FOUND`: "Recorrência não encontrada."
- `RECURRENCE_NAME_TAKEN`: "Já existe uma recorrência com este nome."
- `RECURRENCE_CHANGED`: "Esta recorrência foi alterada por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças."
- `RECURRENCE_LIMIT_REACHED`: "Limite de 50 recorrências atingido. Exclua uma recorrência antes de cadastrar outra."
- `RECURRENCE_STARTS_IN_PAST`: "A data de início não pode ser anterior a hoje."

## 5. Schemas (`schemas/recurrences.py`)

```python
class RecurrenceFrequency(StrEnum):  # D2: the calendar of the Contagem routines, without time nor responsible
    DAILY = "daily"
    WEEKLY = "weekly"  # weekdays: ISO 1 (Monday) to 7, at least one
    BIWEEKLY = "biweekly"  # every 14 days from starts_on
    MONTHLY = "monthly"  # month_day 1 to 31; the last day when the month is shorter


class RecurrenceStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"


Weekday = Annotated[int, Field(ge=1, le=7)]
MonthDay = Annotated[int, Field(ge=1, le=31)]
RecurrenceName = PurchaseName  # 2 to 120 after strip, as the purchase (it becomes the draft's name)


class CreateRecurrenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RecurrenceName
    description: PurchaseDescription | None = None  # blank -> None; copied to every generated draft
    frequency: RecurrenceFrequency
    weekdays: list[Weekday] | None = None  # weekly only, distinct (stored ascending)
    month_day: MonthDay | None = None  # monthly only
    starts_on: date | None = None  # default: today in the recurrence's time zone; never before today
    items: Annotated[list[PurchaseItemRequest], Field(min_length=1)]  # <= 100, each item_id once (R-01)
    # validator: calendar coherence (as calendar_problem of the Contagem) -> 422 with field weekdays|month_day


class UpdateRecurrenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime
    name: RecurrenceName | None = None  # explicit null -> 422
    description: PurchaseDescription | None = None  # explicit null clears; absent keeps
    frequency: RecurrenceFrequency | None = None  # explicit null -> 422
    weekdays: list[Weekday] | None = None
    month_day: MonthDay | None = None
    starts_on: date | None = None  # explicit null -> 422
    items: list[PurchaseItemRequest] | None = None  # full list, >= 1; explicit null -> 422
    # validator: when frequency, weekdays or month_day comes, the resulting calendar (body over the stored one)
    # is checked in the service with the same rule -> 422 VALIDATION_ERROR with the field


class RecurrenceStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: RecurrenceStatus


class ListRecurrencesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    status: RecurrenceStatus | None = None
    search: SearchText | None = None


# --- out ---------------------------------------------------------------------------------------

class RecurrenceLineProblem(StrEnum):  # what the generation would do with the line today (Purchasing 11 §6.3)
    ITEM_INACTIVE = "item_inactive"  # left out of the draft (also a semi-prepared item)
    PACKAGE_UNAVAILABLE = "package_unavailable"  # inactive or deleted: left out of the draft
    SUPPLIER_UNAVAILABLE = "supplier_unavailable"  # unlinked or inactive: the line goes without supplier


class GeneratedPurchaseRefOut(BaseModel):
    id: uuid.UUID
    code: str  # "CP-0042"
    status: PurchaseDisplayStatus  # draft, placed, completed, cancelled or expired (Purchasing 11)
    occurrence_on: date


class RecurrenceItemOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ItemRefOut  # read now from the stock (the recurrence is a template, not a frozen copy)
    category: str
    quantity: Decimal  # as typed, 3 places
    unit: Unit | None
    package: PackageRefOut | None  # the copy kept by the recurrence (name and factor of when it was saved)
    quantity_display: Decimal  # display unit, 3 places
    supplier: OrderSupplierOut | None  # name, is_active and primary vendor read now (Inventory 55)
    reference_price: Decimal | None  # now, per display unit, 4 places (Purchasing 02 §6.3)
    reference_source: ReferenceSource | None
    estimated_total: Decimal | None  # now, 2 places
    problem: RecurrenceLineProblem | None


class RecurrenceOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    frequency: RecurrenceFrequency
    weekdays: list[int] | None
    month_day: int | None
    starts_on: date
    timezone: str  # "America/Sao_Paulo" (D4); shown only if the screen wants it
    status: RecurrenceStatus
    next_occurrence_on: date | None  # None when paused
    last_occurrence_on: date | None  # the last occurrence that generated (or would have generated) a draft
    last_purchase: GeneratedPurchaseRefOut | None  # the purchase of the last occurrence, if it still exists
    estimated_total: Decimal  # sum of the lines' estimated_total now, 2 places
    items_without_price: int
    items_with_problem: int
    created_at: datetime
    created_by_name: str
    updated_at: datetime  # the token of PATCH
    updated_by_name: str
    items: list[RecurrenceItemOut]  # by position


class RecurrenceListOut(BaseModel):
    id: uuid.UUID
    name: str
    frequency: RecurrenceFrequency
    weekdays: list[int] | None
    month_day: int | None
    status: RecurrenceStatus
    next_occurrence_on: date | None
    last_purchase: GeneratedPurchaseRefOut | None
    items_count: int
    supplier_names: list[str]  # distinct, by name, at most 3 (as PurchaseListOut)
    suppliers_count: int
    updated_at: datetime
```

`ItemRefOut`, `PackageRefOut`, `OrderSupplierOut`, `PurchaseItemRequest`, `PurchaseName`, `PurchaseDescription`, `PurchaseDisplayStatus` e `ReferenceSource` vêm de `schemas/purchases.py` e do model (mesmo módulo). `RecurrenceFrequency` e `RecurrenceStatus` moram no `database/model.py` (como os enums da compra) e o schema os reexporta.

## 6. Especificação técnica

### 6.1. `constants.py`

```python
DEFAULT_TIMEZONE = "America/Sao_Paulo"  # D4: the same zone the Contagem uses (stock_count decision 9)
TIMEZONE_MAX_LENGTH = 40
RECURRENCES_MAX = 50  # per company (D7)
RECURRENCE_LOOKAHEAD_DAYS = 400  # horizon to find the next occurrence (a monthly one always has one in 31 days)
```

### 6.2. Enums e status da compra (`database/model.py`)

- `PurchaseStatus` ganha `EXPIRED = "expired"` (decisão 12; gravado só pela [Purchasing 11](./SPEC-11-RECURRENCE-DRAFTS-PURCHASING.md)). `PurchaseDisplayStatus` (schema) ganha o mesmo valor na 11.
- `RecurrenceFrequency` e `RecurrenceStatus` (§5).

### 6.3. Tabelas, colunas e índices

**`purchase_recurrences`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`)

| Coluna | Tipo | Nota |
|--------|------|------|
| `name`, `normalized_name` | `String(120)` | `UNIQUE (company_id, normalized_name)` (`uq_purchase_recurrences_company_name`) |
| `description` | `String(500)` | opcional |
| `frequency` | `String(10)` | `RecurrenceFrequency` |
| `weekdays` | `ARRAY(SmallInteger)` | só semanal, 1 a 7, sem repetição |
| `month_day` | `SmallInteger` | só mensal, 1 a 31 |
| `starts_on` | `Date` | primeira data possível |
| `timezone` | `String(40)` | `server_default 'America/Sao_Paulo'` (D4) |
| `status` | `String(10)` | `RecurrenceStatus`, padrão `active` |
| `next_occurrence_on` | `Date` | a próxima data a gerar; `NULL` ⇔ pausada (§6.4) |
| `last_occurrence_on` | `Date` | a última data gerada (Purchasing 11); `NULL` antes da primeira |
| `created_by_name`, `updated_by_name` | `String(150)` | nomes na hora |

Constraints: `UNIQUE (company_id, id)` (`uq_purchase_recurrences_company_id`, alvo das FKs compostas); `ck_..._name_not_blank`; `ck_..._frequency_valid`; `ck_..._status_valid`; `ck_..._weekdays_match` e `ck_..._month_day_match` (os mesmos `CHECK`s da rotina da Contagem); `ck_..._next_matches_status` (`(status = 'paused') = (next_occurrence_on IS NULL)`); `ck_..._next_after_last` (`last_occurrence_on IS NULL OR next_occurrence_on IS NULL OR next_occurrence_on > last_occurrence_on`). Índice `ix_purchase_recurrences_company_status_next (company_id, status, next_occurrence_on)`: a geração da Purchasing 11 acha as vencidas sem varrer a empresa.

**`purchase_recurrence_items`** (`UUIDPrimaryKeyMixin`, `TenantMixin`): como `purchase_items`, sem cópia de insumo, de fornecedor nem de preço (a recorrência é modelo; o rascunho gerado é que congela).

| Coluna | Tipo | Nota |
|--------|------|------|
| `recurrence_id` | `UUID` | FK composta `(company_id, recurrence_id)` → `purchase_recurrences (company_id, id)` `ON DELETE CASCADE` |
| `position` | `Integer` | `UNIQUE (recurrence_id, position)` |
| `item_id` | `UUID` | FK composta → `inventory_items (company_id, id)` `RESTRICT`; `UNIQUE (recurrence_id, item_id)` |
| `quantity` | `Numeric(12, 3)` | como digitada (Q1 A) |
| `input_unit` | `String(2)` | ou |
| `package_id`, `package_name`, `package_factor` | `UUID`, `String(60)`, `Numeric(20, 4)` | embalagem, cópia de quando foi salva (`package_id` opaco, sem FK, Purchasing 01 D6) |
| `supplier_id` | `UUID` | opcional; FK composta → `suppliers (company_id, id)` `RESTRICT` |

Constraints: `ck_..._unit_or_package` e `ck_..._quantity_positive` (como em `purchase_items`); índice `ix_purchase_recurrence_items_company_item (company_id, item_id)`.

**`purchases`** — colunas novas (todas opcionais; as compras da Onda 2 ficam com `NULL`):

| Coluna | Tipo | Nota |
|--------|------|------|
| `recurrence_id` | `UUID` | a recorrência que gerou o rascunho; FK composta `(company_id, recurrence_id)` → `purchase_recurrences (company_id, id)` `RESTRICT` (excluir a recorrência limpa a coluna antes, §6.7) |
| `recurrence_name` | `String(120)` | cópia do nome na geração (fica depois de excluir a recorrência) |
| `occurrence_on` | `Date` | a data da ocorrência que gerou |
| `expired_at` | `DateTime(tz)` | quando expirou (Purchasing 11) |

- `ck_purchases_status_valid` passa a aceitar `expired`.
- `ck_purchases_status_columns` ganha o ramo `expired`: `placed_*`, `completed_at` e `cancelled_*` nulos, `expired_at` e `occurrence_on` preenchidos. Os outros ramos passam a exigir `expired_at` nulo.
- `ck_purchases_recurrence_copy`: `(recurrence_name IS NULL) = (occurrence_on IS NULL)` e `recurrence_id IS NULL OR occurrence_on IS NOT NULL` (compra gerada tem as duas cópias; a recorrência pode sumir depois).
- **Índice único parcial** `uq_purchases_recurrence_occurrence (company_id, recurrence_id, occurrence_on) WHERE recurrence_id IS NOT NULL`: um rascunho por recorrência e ocorrência (decisão 14; rede de segurança da Purchasing 11 §6.4).
- Índice `ix_purchases_company_placed (company_id, placed_at) WHERE placed_at IS NOT NULL`: período da Visão Geral ([Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md) §6.2).

**`purchase_items`** — índice `ix_purchase_items_company_supplier (company_id, supplier_id) WHERE supplier_id IS NOT NULL`: filtro por fornecedor da Visão Geral (12 §6.2).

**`purchase_receipts`** — índice `ix_purchase_receipts_company_active_received (company_id, received_at) WHERE status = 'active'`: "valor comprado no mês" (12 §6.3).

FKs para outro módulo pelo nome em string; nenhum import do `inventory` no model (`backend-architecture.md` §4.4).

### 6.4. Calendário (`services/recurrence_calendar.py`, funções puras)

Cópia da regra das rotinas da Contagem (`stock_count/services/recurrence.py`), sem banco:

```python
def occurrences(*, frequency, starts_on, weekdays, month_day, date_from, date_to) -> list[date]:
    """Expected dates in [date_from, date_to], never before starts_on, ascending (the Contagem rule:
    biweekly every 14 days from starts_on; monthly on month_day or the month's last day)."""


def next_occurrence(*, frequency, starts_on, weekdays, month_day, on_or_after: date) -> date:
    """The first expected date >= max(on_or_after, starts_on), within RECURRENCE_LOOKAHEAD_DAYS."""


def local_today(timezone: str, now: datetime | None = None) -> date:
    """The date in the given IANA zone (`now` defaults to the UTC clock)."""
```

**Próxima ocorrência** (`next_occurrence_on`), recalculada sempre com a mesma fórmula:

```
next = next_occurrence(on_or_after = max(today, starts_on, last_occurrence_on + 1 day))
```

- Cadastrar: `last_occurrence_on = NULL` → a primeira data ≥ `max(hoje, starts_on)`. Se hoje é uma data da recorrência, `next = hoje` e o rascunho de hoje nasce no próximo acesso a Compras (R-02, Purchasing 11).
- Editar o **calendário** (`frequency`, `weekdays`, `month_day` ou `starts_on`): recalcula. Datas já geradas nunca voltam (`last_occurrence_on + 1`); datas que passaram sem geração não são recuperadas (`hoje`).
- Reativar: recalcula a partir de hoje (D5). Pausar: `next_occurrence_on = NULL`.
- `today = local_today(recurrence.timezone, now)`, com `now` lido uma vez por requisição. O dia vira à meia-noite do fuso da recorrência (D4).

### 6.5. Cadastrar e editar (`recurrences.create_recurrence`, `recurrences.update_recurrence`)

- **Cadastrar:** `count_recurrences >= RECURRENCES_MAX` → `RECURRENCE_LIMIT_REACHED` → `starts_on` (padrão hoje) antes de hoje → `RECURRENCE_STARTS_IN_PAST` → `build_lines` (Purchasing 02 §6.2; para no primeiro erro, `items.{i}.{campo}`) → grava a recorrência (`status=active`, `next_occurrence_on` do §6.4, `created_by_name = updated_by_name = ctx.name`) e as linhas (`position` = índice; da linha construída só `item_id`, `quantity`, `input_unit`, `package_*` e `supplier_id`) → `commit`. Nome repetido: `IntegrityError` em `uq_purchase_recurrences_company_name` → `409 RECURRENCE_NAME_TAKEN` (dentro de `begin_nested`, `_shared/2026-10-29`).
- **Editar:** trava a recorrência (`FOR NO KEY UPDATE` + `populate_existing`) → `404` → `RECURRENCE_CHANGED` → aplica nome, descrição e calendário (calendário incoerente → `422 VALIDATION_ERROR`; `starts_on` mudado para antes de hoje → `RECURRENCE_STARTS_IN_PAST`) → se `items` veio, `build_lines` e troca as linhas se a lista mudou (`line_key` da Purchasing 02, sem o preço) → se o calendário mudou e a recorrência está ativa, recalcula `next_occurrence_on` → se algo mudou: `updated_at = now`, `updated_by_name = ctx.name` → `commit`.
- Nada aqui gera nem expira rascunho: isso é só da geração (Purchasing 11).

### 6.6. Pausar e reativar (`recurrences.set_recurrence_status`)

Trava → `404` → mesmo status: devolve sem gravar → `paused`: `next_occurrence_on = NULL` → `active`: `next_occurrence_on` do §6.4 → `updated_at`, `updated_by_name` → `commit`. O rascunho já gerado não muda: pausar não o expira (só a ocorrência seguinte expira, decisão 14).

### 6.7. Excluir (`recurrences.delete_recurrence`)

Trava → `404` → `UPDATE purchases SET recurrence_id = NULL WHERE company_id = ctx.company_id AND recurrence_id = :id` (as cópias `recurrence_name` e `occurrence_on` ficam) → apaga a recorrência (as linhas vão pela cascata) → `commit`. Log `purchase_recurrence_deleted`.

### 6.8. Repository

`get_recurrence(..., lock=False)`, `get_recurrence_items(...)`, `count_recurrences(...)`, `add_recurrence(...)`, `add_recurrence_items(...)`, `replace_recurrence_items(...)` (apaga, `flush`, insere), `delete_recurrence(...)`, `detach_recurrence_purchases(...)`, `list_recurrences(...)` (página + `count`), `recurrence_line_aggregates(...)` (linhas e fornecedores das recorrências da página, uma consulta), `last_generated_purchases(...)` (para cada recorrência, a compra de maior `occurrence_on`: `DISTINCT ON (recurrence_id)`, uma consulta), todos com `company_id` no `where`. Sem `commit`.

### 6.9. Leituras (`recurrence_reads`)

- **Detalhe:** recorrência + linhas (duas consultas) + `last_generated_purchases` (uma) + leituras em lote do `inventory` (`get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`): número fixo de consultas para 1 ou 100 linhas.
- `reference_price`, `reference_source` e `estimated_total` pelo `pricing` da Purchasing 02 §6.3, com o vínculo **atual** do fornecedor da linha (sem vínculo → a última compra).
- `problem` de cada linha, na ordem: insumo inativo ou semi-preparado → `item_inactive`; embalagem que não está entre as ativas do insumo → `package_unavailable`; fornecedor sem vínculo com o insumo ou inativo → `supplier_unavailable`; senão `None`. É o que a geração fará com a linha (Purchasing 11 §6.3); a tela avisa antes.
- **Lista:** uma consulta paginada + `count` + `recurrence_line_aggregates` + `last_generated_purchases`: quatro consultas, fixas. Nomes dos fornecedores pela leitura em lote `get_supplier_summaries` (a recorrência não copia o nome): cinco.

### 6.10. Migração (`purchasing: add recurrences`)

- `upgrade()`: cria `purchase_recurrences` e `purchase_recurrence_items`; em `purchases`, adiciona as quatro colunas, troca `ck_purchases_status_valid` e `ck_purchases_status_columns` (drop + create com o novo texto), cria `ck_purchases_recurrence_copy`, a FK composta e os índices; cria os índices de `purchase_items` e `purchase_receipts` (§6.3). Tabelas com dados (compras da Onda 2): colunas nulas, sem preenchimento; os `CHECK`s novos valem para elas (nenhuma tem `expired_at`).
- `downgrade()`: o inverso, na ordem inversa. Antes de recriar os `CHECK`s antigos, **apaga as compras `expired`** (`DELETE FROM purchases WHERE status = 'expired'`; as linhas vão pela cascata, e uma compra expirada não tem entrega nem recebimento). **Apaga todas as recorrências** e o vínculo das compras geradas (o rascunho gerado vira rascunho comum). Confirmação do usuário antes de validar o `downgrade` (`AGENT.md` §6.2).
- Encadeada em `345c6ac08893` (Purchasing 01). Gerada por `autogenerate` e revista à mão (skill `migration`: `CHECK`s e o índice parcial não vêm sozinhos); validada no Postgres local (`_shared/2026-10-08-host-alembic-uses-neon.md`), com o `downgrade` provado por diff de schema (`_shared/2026-12-04-downgrade-checked-by-schema-diff.md`).

### 6.11. Logs

`purchase_recurrence_created`, `..._updated`, `..._paused`, `..._resumed`, `..._deleted`: `recurrence_id`, número de linhas. Nunca nome, valores em R$ ou descrição.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A recorrência guarda insumo, quantidade, unidade ou embalagem e fornecedor; não guarda preço nem cópia do insumo | **Q1 A (aprovada em 2026-12-19).** "Itens no mesmo padrão da Nova compra" (R-01); o preço e a cópia congelada são do rascunho gerado (decisão 10), que lê o preço do dia |
| D2 | Calendário diário, semanal (dias da semana), quinzenal e mensal (dia do mês), sem horário | Mesmo calendário da Contagem, já conhecido pela equipe; a geração é por dia (decisão 14), então horário não muda nada. "Personalizada" do texto original fica fora (não está na V2) |
| D3 | Calendário copiado em `services/recurrence_calendar.py`, sem importar o `stock_count` | `backend-architecture.md` §4.1 (só `public.py`); expor o calendário da Contagem é mudança de contrato de outro módulo para 40 linhas puras; duplicação entre módulos é preferível a acoplá-los (skill `code-review` §2.5) |
| D4 | Fuso `America/Sao_Paulo` gravado na recorrência, sem edição; o dia vira à meia-noite local | O mesmo da Contagem (decisão 9 dela); a coluna deixa a porta aberta para fuso por empresa sem migração de dados |
| D5 | Reativar e editar o calendário contam de hoje em diante; nada se recupera | R-05 (só o período mais recente gera) e o precedente da rotina pausada da Contagem: pausa não acumula rascunho |
| D6 | `next_occurrence_on` gravado; a geração filtra por ele | A geração roda a cada acesso a Compras (Purchasing 11): sem nada vencido, é uma consulta pelo índice, sem calcular calendário |
| D7 | Até 50 recorrências por empresa, até 100 linhas cada; nome único na empresa | A geração trava as vencidas numa transação (Purchasing 11 §6.4); o nome vira o nome do rascunho e identifica a recorrência na lista |
| D8 | Excluir apaga a recorrência; as compras geradas ficam, com as cópias | A V2 pede excluir (R-01); a compra é histórico (T-02). O rascunho aberto vira comum: sem recorrência, não há "próxima ocorrência" para expirá-lo |
| D9 | `starts_on` não pode ser antes de hoje | Data passada não gera nada (D5); aceitar só confundiria a tela |
| D10 | Linhas validadas como as da Nova compra ao salvar; a leitura avisa (`problem`) o que mudou depois | Mesmo código e mesmo texto de erro (Purchasing 02 §4.8); o insumo pode ser inativado ou o fornecedor desvinculado depois, e a tela da recorrência precisa mostrar antes da geração |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Purchasing 01](./completed/SPEC-01-FOUNDATION-PURCHASING.md): nota de revisão — `expired` volta ao `CHECK` de status (com `expired_at` e `occurrence_on`), colunas de recorrência em `purchases`, índices da Onda 3. O caso 06 passa a esperar `IntegrityError` só para `expired` **sem** essas colunas (o teste `test_there_is_no_expired_status_and_deleting_a_purchase_deletes_its_lines` é renomeado e ajustado; a parte da cascata continua).
- [Purchasing 02](./completed/SPEC-02-PURCHASES-DRAFTS-PURCHASING.md): nota de revisão — `build_lines` passa a ser usado também pela recorrência (sem mudança de comportamento).
- `rules/backend-architecture.md` §4: sem mudança (o `public.py` continua vazio).
- `docs/purchasing/SUMMARY.md`, `CHANGELOG.md`, `README.md` do módulo; [índice](./README.md).

## 9. Critérios de aceite

- [ ] Calendário puro com os mesmos resultados da Contagem para as quatro frequências, perto da meia-noite local e no fim do mês (casos 01 a 12).
- [ ] Cadastrar, editar, pausar, reativar e excluir com as regras e recusas do §4 (casos 13 a 40).
- [ ] `next_occurrence_on` coerente com o §6.4 em toda gravação (casos 17, 18, 27 a 31).
- [ ] Linhas validadas como as da Nova compra; `problem` nas leituras (casos 19, 20, 33 a 35).
- [ ] Cozinheiro `403`; outra empresa `404` em toda rota; nenhuma leitura vaza dado de outra empresa (casos 41, 42).
- [ ] Número fixo de consultas no detalhe e na lista (caso 43); concorrência sem `500` (caso 44).
- [ ] Constraints novas barram os estados inválidos (casos 45 a 52); migração sobe e desce, `alembic check` limpo (casos 53 e 54).
- [ ] Suíte completa do backend verde, com o caso 06 da Purchasing 01 ajustado.

## 10. Casos de teste

### `test_recurrence_calendar.py` (funções puras)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Diária de 01/12 a 05/12 | 5 datas |
| 02 | Semanal seg e qui, `starts_on` quarta | Primeira data quinta |
| 03 | Quinzenal desde 01/12 | 01/12, 15/12, 29/12 |
| 04 | Mensal dia 31 em fevereiro de 2027; em abril | 28/02/2027; 30/04 |
| 05 | Mensal dia 15 com `starts_on` 20/12 | Primeira 15/01 |
| 06 | `next_occurrence` com `on_or_after` numa data da recorrência | A própria data |
| 07 | `next_occurrence` com `last + 1` depois de hoje | A primeira depois da última gerada |
| 08 | `local_today` às 23:30 de 21/12 em São Paulo (02:30 UTC de 22/12) | 21/12 |
| 09 | `local_today` às 00:10 de 22/12 em São Paulo (03:10 UTC) | 22/12 |
| 10 | Semanal sem dias; mensal sem dia | `ValueError` |
| 11 | Mensal dia 29 em ano bissexto (2028) e não bissexto | 29/02/2028; 28/02/2027 |
| 12 | `next_occurrence` sempre acha data em 400 dias para cada frequência | Sem exceção |

### `test_recurrences.py`

| # | Caso | Esperado |
|---|------|----------|
| 13 | `POST /recurrences` semanal (seg, qui) com 2 linhas | `201`; `status="active"`, `weekdays=[1,4]`, `next_occurrence_on` a próxima seg ou qui ≥ hoje |
| 14 | Nome com 1 caractere, 121, só espaços; sem itens; 101 itens; insumo repetido | `422 VALIDATION_ERROR` com o campo |
| 15 | Semanal sem `weekdays`; diária com `weekdays`; mensal sem `month_day`; `month_day=32`; `weekdays=[0]` ou repetido | `422`, `field=weekdays` ou `month_day` |
| 16 | `starts_on` ontem | `422 RECURRENCE_STARTS_IN_PAST`, `field=starts_on` |
| 17 | Diária cadastrada hoje sem `starts_on` | `starts_on` = hoje, `next_occurrence_on` = hoje |
| 18 | Mensal dia 10 cadastrada em 15/12 | `next_occurrence_on = 10/01` |
| 19 | Linha com insumo da empresa B; inativo; semi-preparado; unidade incompatível; embalagem inativa; fornecedor não vinculado; inativo | Os códigos da Purchasing 02 §4.8 com `items.{i}.{campo}`; nada gravado |
| 20 | Linha em embalagem; linha sem fornecedor | Gravadas; `package` com nome e fator; `supplier=null` |
| 21 | Mesmo nome (com outra caixa e acento) de outra recorrência | `409 RECURRENCE_NAME_TAKEN`, `field=name`; nada gravado |
| 22 | Mesmo nome numa empresa B | Aceito |
| 23 | 51ª recorrência | `409 RECURRENCE_LIMIT_REACHED` |
| 24 | `PATCH` só com o nome | `200`; `updated_at` e `updated_by_name` mudam; calendário e `next_occurrence_on` iguais |
| 25 | `PATCH` igual ao gravado | `200`; `updated_at` igual |
| 26 | `PATCH` com `expected_updated_at` velho | `409 RECURRENCE_CHANGED` |
| 27 | `PATCH` trocando semanal por mensal dia 5 | `weekdays=null`, `month_day=5`, `next_occurrence_on` recalculado |
| 28 | `PATCH` do calendário numa recorrência com `last_occurrence_on` = hoje | `next_occurrence_on` > hoje (a data gerada não volta) |
| 29 | `PATCH` com `frequency=weekly` sem `weekdays` numa mensal | `422`, `field=weekdays` |
| 30 | Pausar | `status="paused"`, `next_occurrence_on=null`; mesmo status de novo: `200`, nada gravado |
| 31 | Reativar 10 dias depois (diária) | `next_occurrence_on` = hoje (os 10 dias não voltam) |
| 32 | `PATCH` com `items` (troca, inclui, remove, reordena) | Linhas iguais à lista; `position` 0..n |
| 33 | Detalhe depois de inativar o insumo de uma linha | `problem="item_inactive"`; `items_with_problem=1` |
| 34 | Detalhe depois de inativar a embalagem; depois de apagá-la | `problem="package_unavailable"`; `package` com a cópia |
| 35 | Detalhe depois de desvincular o fornecedor; de inativá-lo | `problem="supplier_unavailable"`; `reference_source` cai para `last_purchase` |
| 36 | Detalhe com preço do fornecedor R$ 32,90/kg, linha de 2 kg | `reference_price="32.9000"`, `estimated_total="65.80"` (igual à Nova compra) |
| 37 | Excluir uma recorrência sem compra gerada | `204`; detalhe `404`; linhas apagadas |
| 38 | Excluir uma recorrência com rascunho e compra Feita gerados | `204`; as duas compras ficam com `recurrence_id=null`, `recurrence_name` e `occurrence_on` |
| 39 | Lista com filtro `status`, busca sem acento e paginação | Ordem por nome; `supplier_names` até 3; `items_count` |
| 40 | `last_purchase` na lista e no detalhe | A compra de maior `occurrence_on` da recorrência, com `status` |
| 41 | Cozinheiro em cada rota | `403 FORBIDDEN_ROLE` |
| 42 | Recorrência da empresa B em detalhe, `PATCH`, status e `DELETE` | `404 RECURRENCE_NOT_FOUND` |
| 43 | Detalhe com 1 e 100 linhas; lista com 1 e 20 recorrências | Mesmo número de consultas |
| 44 | Dois `PATCH` com o mesmo token (`committed_company`) | Um `200`, outro `409 RECURRENCE_CHANGED`; nunca `500` |

### `test_recurrence_models.py`

| # | Caso | Esperado |
|---|------|----------|
| 45 | Recorrência pausada com `next_occurrence_on`; ativa sem | `IntegrityError` (`ck_purchase_recurrences_next_matches_status`) |
| 46 | `next_occurrence_on` ≤ `last_occurrence_on` | `IntegrityError` (`next_after_last`) |
| 47 | Semanal sem `weekdays`; mensal com `month_day=0` | `IntegrityError` |
| 48 | Linha com unidade e embalagem; com insumo da empresa B | `IntegrityError` |
| 49 | Compra `expired` sem `expired_at` ou sem `occurrence_on`; `placed` com `expired_at` | `IntegrityError` (`ck_purchases_status_columns`) |
| 50 | Compra `expired` com `expired_at`, `occurrence_on` e `recurrence_name` | Aceita |
| 51 | Duas compras da mesma recorrência com a mesma `occurrence_on` | `IntegrityError` (`uq_purchases_recurrence_occurrence`) |
| 52 | Apagar a recorrência com compra apontando para ela | `IntegrityError` (`RESTRICT`); depois de limpar `recurrence_id`, apaga |

### `test_recurrences_migration.py` (Postgres local)

| # | Caso | Esperado |
|---|------|----------|
| 53 | `upgrade` a partir de `345c6ac08893` com compras da Onda 2 gravadas | Tabelas, colunas, constraints e índices do §6.3; as compras antigas intactas |
| 54 | `downgrade` com uma recorrência e uma compra `expired` | Tabelas removidas, compra `expired` apagada, schema igual ao de `345c6ac08893` (diff) |
