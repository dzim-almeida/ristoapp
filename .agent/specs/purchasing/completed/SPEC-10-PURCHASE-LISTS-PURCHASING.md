# Purchasing 10 — Listas de compra: cadastro, calendário indicativo, situação e exclusão (e a migração da Onda 3)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Purchasing 01](./SPEC-01-FOUNDATION-PURCHASING.md) (tabelas da compra), [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (`pricing`, `PurchaseItemOptionOut`, `SuggestionSource`), [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) **Revisão 3** (`LastPurchase.quantity_base`) |
| Bloqueia     | [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (origem da compra, nesta migração), [Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md) (índices da Visão Geral nesta migração); specs de frontend da Onda 3 |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 10, 11 e 14; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-01, R-06, T-01, T-03. Precedente de calendário: rotinas da Contagem ([Stock-Count 03](../../stock-count/completed/SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md)), `stock_count/services/recurrence.py`. **Design aprovado (2026-12-19):** frames "Listas de compra 01 a 04" em [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md); mudanças em [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) |

> **Revisão 5 (2026-12-23) — Troca de unidade ([Purchasing 20](./SPEC-20-ITEM-REPLACEMENT-PURCHASING.md)):** a primeira instrução das escritas é a trava de vínculos (`hold_item_references`, [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2), antes de qualquer outra trava.

> **Revisão 4 (2026-12-19):** (pedido do usuário) `PurchaseListItemOut` ganha `projected_balance`, `daily_consumption` e `coverage_days` (nulos sem base de consumo), calculados como na linha do rascunho (`services/line_stock.py`), para a Compra a partir da lista mostrar o uso por dia e a previsão antes de salvar.

> **Aprovada pelo usuário em 2026-12-19**, com as recomendações A de Q1 a Q4 e as decisões leves da Onda 3.
>
> **Revisão 1 (2026-12-19) — a recorrência virou "Lista de compra" (design da Onda 3, usuário):** o usuário trocou o comportamento no design (decisão 1 do [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)). A recorrência **não gera rascunho**: é uma **lista** salva com os insumos e um calendário **só indicativo**; "Fazer compra" abre a Nova compra já montada ([Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md)). Esta spec foi reescrita (arquivo renomeado de `SPEC-10-RECURRENCES-PURCHASING.md`). O que mudou, em ordem:
> 1. **Vocabulário:** recorrência → lista de compra (`purchase_lists`, `purchase_list_items`, `/purchase-lists`, `PURCHASE_LIST_*`); `paused` → `inactive`.
> 2. **Só os insumos (a Q1 A cai):** a lista não guarda quantidade, unidade, fardo nem fornecedor. A leitura devolve, por insumo, o fornecedor sugerido, a última compra (quantidade e data) e o preço de referência.
> 3. **Calendário indicativo:** sem `next_occurrence_on`, sem `last_occurrence_on`, sem geração. A leitura calcula `next_dates` (até duas datas) e `due_today` ("Para hoje").
> 4. **Situação** Ativa/Inativa no `PATCH` (sai a rota `PATCH .../status`); sem "pausar" nem "reativar".
> 5. **Migração enxuta:** sem `expired`, `occurrence_on` e `expired_at` na compra; a compra ganha só a **origem** (`source_list_id`, `source_list_name`). A [Purchasing 01](./SPEC-01-FOUNDATION-PURCHASING.md) **não muda** (o `CHECK` de status e o caso 06 ficam).
> 6. **`problem` da linha:** `item_inactive` e `supplier_unavailable` (sai `package_unavailable`: a lista não guarda fardo).
> 7. **Quantidade zerada:** resolvida **só na tela** (a Purchasing 06 já bloqueia salvar com a linha em branco ou 0); nada muda no `CHECK` da Purchasing 02 ([`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4, item 1).
>
> **Revisão 2 (2026-12-19) — última compra da lista e fornecedores na linha (spec de frontend [Purchasing 15](./SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md), pergunta Q-F1, resposta do usuário: B):** o frame aprovado "Listas de compra 01" mostra, na linha, a **última compra feita a partir da lista** (código, situação, data) e os **fornecedores**; o "Listas de compra 02" mostra a mesma última compra no resumo. A decisão leve 8 (`REVISOES-ONDA-3.md` §4) tinha tirado a "última compra da lista"; o usuário a trouxe de volta (só a **última**, sem histórico: a decisão 4 do design continua). Acrescenta, **sem mudar campo existente** nem a migração:
> 1. `PurchaseListLastOrderOut` (`id`, `code`, `status`, `receiving`, `date`) como `last_purchase` em `PurchaseListRowOut` e `PurchaseListDetailOut` (§5): a compra mais recente com `source_list_id` = a lista, **fora os rascunhos**, pela data da compra (`placed_at`); `null` sem nenhuma.
> 2. `supplier_names` (até 3, distintos, por nome) e `suppliers_count` em `PurchaseListRowOut`: os fornecedores que "Fazer compra" usaria hoje, isto é, o fornecedor mostrado (D6) dos insumos **sem `problem`**.
> 3. A leitura da lista passa a ler os insumos de todas as listas da página e as leituras em lote do `inventory`, como o detalhe, com número **fixo** de consultas (§6.7); o índice `ix_purchases_company_source_list` (já na migração) serve a última compra.
> 4. Casos 56 a 63 (§10). O nome do campo `last_purchase` do detalhe da lista não colide com o `last_purchase` de cada insumo (`PurchaseListItemOut`), que continua como está.
>
> **Revisão 3 (2026-12-19) — notas da implementação (sem mudar contrato nem migração):**
> 1. **Caso 45** vive em `test_purchase_lists_concurrency.py` (sessões reais, como `test_purchases_concurrency.py`), não em `test_purchase_lists.py`; ganhou o caso `PATCH` × `DELETE` (um vencedor, nunca `500`). Arquivos de apoio novos: `tests/modules/purchasing/purchase_list_helpers.py` e a fixture `make_purchase_list` no `conftest.py`.
> 2. **`purchase_list_items`** ganhou `ck_purchase_list_items_position_not_negative` (`position >= 0`), igual ao `stock_count_routine_groups`; a spec não o citava (§6.3). Não muda a leitura nem a API.
> 3. **Casos 14 e 15** comparam o primeiro segmento do caminho do campo (`weekdays`, `item_ids`...): o erro de um elemento da lista pode trazer o índice (`weekdays.0`).
> 4. **Caso 53:** a compra `expired` é recusada por `ck_purchases_status_columns` ou `ck_purchases_status_valid` (o Postgres devolve a primeira que falha); o teste aceita as duas.
> 5. **Insumo de outra empresa** numa lista no `POST` responde `404 ITEM_NOT_FOUND` com `item_ids.{i}` (caso 19), pelo `get_stock_items`, que omite ids de outra empresa.
> 6. A criação **não trava** a contagem de listas: duas criações simultâneas na 50ª posição podem passar de 50 (limite de conveniência, não de integridade; sem consequência no `purchasing`).

---

## 1. Objetivo

Cadastrar **listas de compra** (R-01): nome, descrição, **calendário indicativo** (diária, semanal, quinzenal ou mensal) e os **insumos** que a equipe compra sempre. A lista pode ser **editada**, **inativada**, **reativada** e **excluída**. Ela **não gera nada**: o calendário só diz "Para hoje" e "Próxima compra". Para cada insumo, a leitura mostra o fornecedor que a Nova compra vai usar, a última compra e o preço de referência. Esta spec também traz a **migração única da Onda 3**: as tabelas da lista, a origem na compra (usada pela [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md)) e os índices da Visão Geral ([Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md)).

## 2. Escopo

**Dentro do escopo**
- Tabelas `purchase_lists` e `purchase_list_items`.
- Colunas `source_list_id` e `source_list_name` em `purchases` e os índices da Onda 3 (§6.3).
- Rotas `GET/POST /purchase-lists`, `GET/PATCH/DELETE /purchase-lists/{list_id}`.
- Calendário puro (`services/purchase_list_calendar.py`): datas da lista e as próximas.
- Teste de arquitetura sem mudança (`public.py` continua vazio).

**Fora do escopo**
- Gerar rascunho, expirar, agendador, notificação, lembrete, horário e responsável: **não existem** (decisão 1 do design; acordo §7).
- Gravar a origem na compra e a rota da compra: [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md). Nesta spec as colunas existem, e nenhuma rota as grava.
- Quantidade, unidade, fardo e fornecedor por insumo na lista: fora (decisão 2 do design).
- Histórico de compras por lista: fora (decisão 4 do design); a leitura mostra só a última compra **do insumo**.
- Frequência "personalizada" do texto original (`anexos/RistoApp_Compras_Recorrentes.md` §3): fora (D2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/constants.py` | alterar | `DEFAULT_TIMEZONE`, `TIMEZONE_MAX_LENGTH`, `PURCHASE_LISTS_MAX`, `CALENDAR_LOOKAHEAD_DAYS` (§6.1) |
| `backend/src/modules/purchasing/database/model.py` | alterar | Enums `PurchaseListFrequency`, `PurchaseListStatus`; tabelas novas; colunas, `CHECK` e índices de `purchases`, `purchase_items` e `purchase_receipts` (§6.3) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Leituras e escritas da lista (§6.8) |
| `backend/src/modules/purchasing/routers/purchase_lists.py` | criar | Rotas do §4 |
| `backend/src/modules/purchasing/schemas/purchase_lists.py` | criar | §5 |
| `backend/src/modules/purchasing/services/purchase_list_calendar.py` | criar | Calendário puro (§6.4) |
| `backend/src/modules/purchasing/services/purchase_lists.py` | criar | Criar, editar, excluir (§6.5 e §6.6) |
| `backend/src/modules/purchasing/services/purchase_list_reads.py` | criar | Lista e detalhe, com fornecedor, última compra e referência (§6.7) |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.6 |
| `backend/src/modules/purchasing/README.md` | alterar | Arquivos novos em `routers/`, `schemas/`, `services/`; a lista de compra no propósito |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_purchase_lists_router)` |
| `backend/alembic/versions/<rev>_purchasing_add_purchase_lists.py` | criar | §6.9 (encadeada em `345c6ac08893`) |
| `backend/tests/modules/purchasing/conftest.py` | alterar | `purge_purchasing` apaga `purchase_list_items` e `purchase_lists` **depois** das compras (a FK da compra para a lista é `RESTRICT`) |
| `backend/tests/modules/purchasing/test_purchase_list_calendar.py` | criar | Casos 01 a 12 |
| `backend/tests/modules/purchasing/test_purchase_lists.py` | criar | Casos 13 a 45 |
| `backend/tests/modules/purchasing/test_purchase_list_models.py` | criar | Casos 46 a 53 |
| `backend/tests/modules/purchasing/test_purchase_lists_migration.py` | criar | Casos 54 e 55 (Postgres local) |

Conferido no código (2026-12-19):
- Calendário da Contagem: `stock_count/services/recurrence.py` (`occurrences`, `local_today`, quinzenal a cada 14 dias desde `starts_on`, mensal no último dia quando o mês é mais curto) e `stock_count/schemas/routines.py` (`calendar_problem`, dias ISO 1 a 7). O `purchasing` **não** importa esses arquivos (só `public.py`, `backend-architecture.md` §4.1): o calendário é copiado (D3).
- `inventory` `get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases` e `get_supplier_summaries` (Inventory 55): leituras em lote já públicas, usadas pelo `purchase_reads`. `LastPurchase` hoje tem `unit_cost`, `received_at` e `supplier_id`, **sem quantidade**: a [Inventory 55 Revisão 3](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) acrescenta `quantity_base` (resposta do usuário, 2026-12-19). Esta spec só começa depois dela.
- `pricing.suggest_supplier` e `pricing.reference_price` (Purchasing 02 §6.3): reaproveitados (§6.7).
- `inventory` `delete_item` trata a FK `RESTRICT` como `ITEM_IN_USE`: um insumo numa lista não se apaga (como numa compra).
- Teste `test_there_is_no_expired_status_and_deleting_a_purchase_deletes_its_lines` (`test_purchasing_models.py`): **continua valendo** (nenhuma coluna de `expired` volta, Revisão 1).
- O teste de migração da Purchasing 01 sobe e desce entre revisões fixas (`d301118bfa41` ↔ `345c6ac08893`): não quebra com a migração nova.

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. Todas as rotas: `PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`, decisão 3). Lista de outra empresa: `404 PURCHASE_LIST_NOT_FOUND`.

### 4.1. `GET /purchase-lists` — lista

`ListPurchaseListsQuery` (§5): `page`, `page_size`, `status` (`active`, `inactive`), `search` (nome sem acento). Ordem: `normalized_name`, `id`. `200 PaginatedResponse[PurchaseListRowOut]`.

### 4.2. `POST /purchase-lists` — cadastrar

Corpo `CreatePurchaseListRequest`. `201 SuccessResponse[PurchaseListDetailOut]`, `status="active"`.

### 4.3. `GET /purchase-lists/{list_id}` — detalhe

`200 SuccessResponse[PurchaseListDetailOut]`.

### 4.4. `PATCH /purchase-lists/{list_id}` — editar, inativar ou reativar

Corpo `UpdatePurchaseListRequest`: `expected_updated_at` obrigatório; os demais campos opcionais; `item_ids` é a **lista completa**. `200 SuccessResponse[PurchaseListDetailOut]`. Corpo sem mudança efetiva → `200`, nada gravado. A situação (`status`) muda por aqui, com o mesmo token: inativar e reativar não têm regra própria (não há geração a proteger).

### 4.5. `DELETE /purchase-lists/{list_id}` — excluir

`204`. Apaga a lista e os insumos dela. As compras feitas a partir dela ficam, com a cópia do nome (§6.6).

### 4.6. Erros

| Código | Status | `field` | Quando | Rotas |
|--------|--------|---------|--------|-------|
| `PURCHASE_LIST_NOT_FOUND` (novo) | `404` | — | Inexistente ou de outra empresa | detalhe, editar, excluir |
| `PURCHASE_LIST_NAME_TAKEN` (novo) | `409` | `name` | Outra lista da empresa com o mesmo nome normalizado | cadastrar, editar |
| `PURCHASE_LIST_CHANGED` (novo) | `409` | — | `expected_updated_at` diferente do atual | editar |
| `PURCHASE_LIST_LIMIT_REACHED` (novo) | `409` | — | A empresa já tem `PURCHASE_LISTS_MAX` listas | cadastrar |
| `PURCHASE_LIST_STARTS_IN_PAST` (novo) | `422` | `starts_on` | `starts_on` antes de hoje (fuso da lista), ao cadastrar ou ao mudar a data | cadastrar, editar |
| `ITEM_NOT_FOUND` | `404` | `item_ids.{i}` | Insumo inexistente ou de outra empresa | cadastrar, editar (com `item_ids`) |
| `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | `409` | `item_ids.{i}` | Insumo produzido | cadastrar, editar (com `item_ids`) |
| `ITEM_INACTIVE` | `409` | `item_ids.{i}` | Insumo inativo ao cadastrar ou ao incluir na lista | cadastrar, editar (com `item_ids`) |
| `VALIDATION_ERROR` | `422` | caminho | Formato (§5): nome, sem insumos, mais de 100, insumo repetido, calendário incoerente (`weekdays`, `month_day`) | cadastrar, editar |

Os três erros de insumo têm o mesmo texto da Purchasing 02 §4.8. Insumo que **já estava** na lista e ficou inativo depois **não** recusa o `PATCH` (a lista só avisa, §6.7): o erro vale para insumo que **entra** na lista.

Mensagens novas (texto de tela, no padrão dos frames aprovados):
- `PURCHASE_LIST_NOT_FOUND`: "Lista de compra não encontrada."
- `PURCHASE_LIST_NAME_TAKEN`: "Já existe uma lista de compra com este nome."
- `PURCHASE_LIST_CHANGED`: "Esta lista foi alterada por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças."
- `PURCHASE_LIST_LIMIT_REACHED`: "Limite de 50 listas de compra atingido. Exclua uma lista antes de cadastrar outra."
- `PURCHASE_LIST_STARTS_IN_PAST`: "A data de início não pode ser anterior a hoje."

## 5. Schemas (`schemas/purchase_lists.py`)

```python
class PurchaseListFrequency(StrEnum):  # D2: the calendar of the Contagem routines, without time nor responsible
    DAILY = "daily"
    WEEKLY = "weekly"  # weekdays: ISO 1 (Monday) to 7, at least one
    BIWEEKLY = "biweekly"  # every 14 days from starts_on
    MONTHLY = "monthly"  # month_day 1 to 31; the last day when the month is shorter


class PurchaseListStatus(StrEnum):  # Revision 1: replaces active/paused
    ACTIVE = "active"
    INACTIVE = "inactive"


Weekday = Annotated[int, Field(ge=1, le=7)]
MonthDay = Annotated[int, Field(ge=1, le=31)]
PurchaseListName = PurchaseName  # 2 to 120 after strip, as the purchase (it becomes the draft's name)


class CreatePurchaseListRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PurchaseListName
    description: PurchaseDescription | None = None  # blank -> None
    frequency: PurchaseListFrequency
    weekdays: list[Weekday] | None = None  # weekly only, distinct (stored ascending)
    month_day: MonthDay | None = None  # monthly only
    starts_on: date | None = None  # default: today in the list's time zone; never before today
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=100)]  # each item once; the order is the position
    # validator: calendar coherence (as calendar_problem of the Contagem) -> 422 with field weekdays|month_day


class UpdatePurchaseListRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime
    name: PurchaseListName | None = None  # explicit null -> 422
    description: PurchaseDescription | None = None  # explicit null clears; absent keeps
    frequency: PurchaseListFrequency | None = None  # explicit null -> 422
    weekdays: list[Weekday] | None = None
    month_day: MonthDay | None = None
    starts_on: date | None = None  # explicit null -> 422
    status: PurchaseListStatus | None = None  # explicit null -> 422
    item_ids: list[uuid.UUID] | None = None  # full list, 1 to 100, distinct; explicit null -> 422
    # when frequency, weekdays or month_day comes, the resulting calendar (body over the stored one)
    # is checked in the service with the same rule -> 422 VALIDATION_ERROR with the field


class ListPurchaseListsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    status: PurchaseListStatus | None = None
    search: SearchText | None = None


# --- out ---------------------------------------------------------------------------------------

class PurchaseListLineProblem(StrEnum):  # what "Fazer compra" will do with the insumo today (Purchasing 11)
    ITEM_INACTIVE = "item_inactive"  # "Insumo inativo: não entra na compra"
    SUPPLIER_UNAVAILABLE = "supplier_unavailable"  # "Fornecedor inativo: entra sem fornecedor" (unlinked or inactive)


class PurchaseListLastPurchaseOut(BaseModel):
    quantity_display: Decimal  # the quantity of the last Entrada, display unit, 3 places
    unit_price: Decimal  # R$ per display unit, 4 places
    date: datetime  # received_at of that Entrada


class PurchaseListItemOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ItemRefOut  # read now from the stock (the list is a template, not a frozen copy)
    category: str  # as PurchaseItemOptionOut
    balance: Decimal  # display unit, 3 places (as PurchaseItemOptionOut)
    packages: list[PackageRefOut]  # active ones, by name (as PurchaseItemOptionOut)
    supplier: OrderSupplierOut | None  # the one shown: the supplier of the last purchase, or the cheapest link (D6)
    supplier_source: SuggestionSource | None  # "last_purchase" | "lowest_price" | "only_link"
    reference_price: Decimal | None  # now, per display unit, 4 places (Purchasing 02 §6.3)
    reference_source: ReferenceSource | None
    last_purchase: PurchaseListLastPurchaseOut | None  # None for an item never bought
    problem: PurchaseListLineProblem | None


class PurchaseListLastOrderOut(BaseModel):  # Revision 2: the last purchase made from the list (not a draft)
    id: uuid.UUID
    code: str  # "CP-0041"
    status: PurchaseDisplayStatus  # placed | completed | cancelled
    receiving: bool  # placed with an item received (as PurchaseListOut)
    date: datetime  # placed_at


class PurchaseListDetailOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    frequency: PurchaseListFrequency
    weekdays: list[int] | None
    month_day: int | None
    starts_on: date
    timezone: str  # "America/Sao_Paulo" (D4); shown only if the screen wants it
    status: PurchaseListStatus
    next_dates: list[date]  # up to 2 upcoming dates, today included when it is one; [] when inactive (D5)
    due_today: bool  # active and today is a date of the list ("Para hoje")
    items_count: int
    items_with_problem: int
    last_purchase: PurchaseListLastOrderOut | None  # Revision 2
    created_at: datetime
    created_by_name: str
    updated_at: datetime  # the token of PATCH
    updated_by_name: str
    items: list[PurchaseListItemOut]  # by position


class PurchaseListRowOut(BaseModel):
    id: uuid.UUID
    name: str
    frequency: PurchaseListFrequency
    weekdays: list[int] | None
    month_day: int | None
    status: PurchaseListStatus
    next_dates: list[date]
    due_today: bool
    items_count: int
    last_purchase: PurchaseListLastOrderOut | None  # Revision 2
    supplier_names: list[str]  # Revision 2: distinct, by name, at most 3; the suppliers of the items without problem
    suppliers_count: int  # Revision 2
    updated_at: datetime
```

`ItemRefOut`, `PackageRefOut`, `OrderSupplierOut`, `PurchaseDisplayStatus` (Revisão 2), `PurchaseName`, `PurchaseDescription`, `SuggestionSource` e `ReferenceSource` vêm de `schemas/purchases.py`, de `services/pricing.py` e do model (mesmo módulo). `PurchaseListFrequency` e `PurchaseListStatus` moram no `database/model.py` (como os enums da compra) e o schema os reexporta.

## 6. Especificação técnica

### 6.1. `constants.py`

```python
DEFAULT_TIMEZONE = "America/Sao_Paulo"  # D4: the same zone the Contagem uses (stock_count decision 9)
TIMEZONE_MAX_LENGTH = 40
PURCHASE_LISTS_MAX = 50  # per company (D7)
PURCHASE_LIST_ITEMS_MAX = 100
CALENDAR_LOOKAHEAD_DAYS = 400  # horizon to find the next dates (a monthly list always has one in 31 days)
```

### 6.2. Enums (`database/model.py`)

`PurchaseListFrequency` e `PurchaseListStatus` (§5). `PurchaseStatus` **não muda** (sem `expired`).

### 6.3. Tabelas, colunas e índices

**`purchase_lists`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`)

| Coluna | Tipo | Nota |
|--------|------|------|
| `name`, `normalized_name` | `String(120)` | `UNIQUE (company_id, normalized_name)` (`uq_purchase_lists_company_name`) |
| `description` | `String(500)` | opcional |
| `frequency` | `String(10)` | `PurchaseListFrequency` |
| `weekdays` | `ARRAY(SmallInteger)` | só semanal, 1 a 7, sem repetição |
| `month_day` | `SmallInteger` | só mensal, 1 a 31 |
| `starts_on` | `Date` | primeira data possível |
| `timezone` | `String(40)` | `server_default 'America/Sao_Paulo'` (D4) |
| `status` | `String(10)` | `PurchaseListStatus`, padrão `active` |
| `created_by_name`, `updated_by_name` | `String(150)` | nomes na hora |

Constraints: `UNIQUE (company_id, id)` (`uq_purchase_lists_company_id`, alvo das FKs compostas); `ck_..._name_not_blank`; `ck_..._frequency_valid`; `ck_..._status_valid`; `ck_..._weekdays_match` e `ck_..._month_day_match` (os mesmos `CHECK`s da rotina da Contagem). Índice `ix_purchase_lists_company_status (company_id, status)`. **Sem** `next_occurrence_on` nem `last_occurrence_on` (D5: as datas são calculadas na leitura).

**`purchase_list_items`** (`UUIDPrimaryKeyMixin`, `TenantMixin`): só o insumo.

| Coluna | Tipo | Nota |
|--------|------|------|
| `list_id` | `UUID` | FK composta `(company_id, list_id)` → `purchase_lists (company_id, id)` `ON DELETE CASCADE` |
| `position` | `Integer` | `UNIQUE (list_id, position)` |
| `item_id` | `UUID` | FK composta → `inventory_items (company_id, id)` `RESTRICT`; `UNIQUE (list_id, item_id)` |

Índice `ix_purchase_list_items_company_item (company_id, item_id)`. Sem quantidade, unidade, fardo, fornecedor nem preço (decisão 2 do design).

**`purchases`** — colunas novas (opcionais; as compras da Onda 2 ficam com `NULL`):

| Coluna | Tipo | Nota |
|--------|------|------|
| `source_list_id` | `UUID` | a lista que originou a compra; FK composta `(company_id, source_list_id)` → `purchase_lists (company_id, id)` `RESTRICT` (excluir a lista limpa a coluna antes, §6.6) |
| `source_list_name` | `String(120)` | cópia do nome na criação (fica depois de excluir a lista) |

- `ck_purchases_source_list_copy`: `source_list_id IS NULL OR source_list_name IS NOT NULL` (compra com origem tem o nome copiado; a lista pode sumir depois).
- Índice parcial `ix_purchases_company_source_list (company_id, source_list_id) WHERE source_list_id IS NOT NULL`: a exclusão da lista limpa a origem sem varrer a empresa.
- Índice `ix_purchases_company_placed (company_id, placed_at) WHERE placed_at IS NOT NULL`: período da Visão Geral ([Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md) §6.2).

**`purchase_items`** — índice `ix_purchase_items_company_supplier (company_id, supplier_id) WHERE supplier_id IS NOT NULL`: filtro por fornecedor da Visão Geral (12 §6.2).

**`purchase_receipts`** — índice `ix_purchase_receipts_company_active_received (company_id, received_at) WHERE status = 'active'`: "valor comprado no mês" (12 §6.3).

FKs para outro módulo pelo nome em string; nenhum import do `inventory` no model (`backend-architecture.md` §4.4).

### 6.4. Calendário (`services/purchase_list_calendar.py`, funções puras)

Cópia da regra das rotinas da Contagem (`stock_count/services/recurrence.py`), sem banco:

```python
def occurrences(*, frequency, starts_on, weekdays, month_day, date_from, date_to) -> list[date]:
    """Expected dates in [date_from, date_to], never before starts_on, ascending (the Contagem rule:
    biweekly every 14 days from starts_on; monthly on month_day or the month's last day)."""


def next_dates(*, frequency, starts_on, weekdays, month_day, on_or_after: date, count: int = 2) -> list[date]:
    """The first `count` expected dates >= max(on_or_after, starts_on), within CALENDAR_LOOKAHEAD_DAYS."""


def local_today(timezone: str, now: datetime | None = None) -> date:
    """The date in the given IANA zone (`now` defaults to the UTC clock)."""
```

**Leitura (`next_dates` e `due_today`)**, calculada a cada resposta, sem gravar:

```
today = local_today(list.timezone, now)            # `now` read once per request
next_dates = [] if list.status == 'inactive' else next_dates(on_or_after=today, count=2)
due_today = bool(next_dates) and next_dates[0] == today
```

O dia vira à meia-noite do fuso da lista (D4). A lista é **indicativa**: nada depende dessas datas (D5).

### 6.5. Cadastrar e editar (`purchase_lists.create_purchase_list`, `purchase_lists.update_purchase_list`)

- **Cadastrar:** `count_lists >= PURCHASE_LISTS_MAX` → `PURCHASE_LIST_LIMIT_REACHED` → `starts_on` (padrão hoje) antes de hoje → `PURCHASE_LIST_STARTS_IN_PAST` → confere os insumos em lote (`get_stock_items`; para no primeiro erro, `item_ids.{i}`: inexistente → `ITEM_NOT_FOUND`, produzido → `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, inativo → `ITEM_INACTIVE`) → grava a lista (`status=active`, `created_by_name = updated_by_name = ctx.name`) e os insumos (`position` = índice) → `commit`. Nome repetido: `IntegrityError` em `uq_purchase_lists_company_name` → `409 PURCHASE_LIST_NAME_TAKEN` (dentro de `begin_nested`, `_shared/2026-10-29`).
- **Editar:** trava a lista (`FOR NO KEY UPDATE` + `populate_existing`) → `404` → `PURCHASE_LIST_CHANGED` → aplica nome, descrição, calendário e situação (calendário incoerente → `422 VALIDATION_ERROR`; `starts_on` mudado para antes de hoje → `PURCHASE_LIST_STARTS_IN_PAST`) → se `item_ids` veio e a lista de insumos mudou, confere **só os que entram** (os que já estavam não são recusados por terem sido inativados) e troca as linhas → se algo mudou: `updated_at = now`, `updated_by_name = ctx.name` → `commit`.
- Nada aqui gera, expira nem avisa ninguém.

### 6.6. Excluir (`purchase_lists.delete_purchase_list`)

Trava a lista com **`FOR UPDATE`** (conflita com o `FOR KEY SHARE` da criação da compra, [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) §6.1: uma compra em criação termina antes, e a exclusão a enxerga) + `populate_existing` → `404` → `UPDATE purchases SET source_list_id = NULL WHERE company_id = ctx.company_id AND source_list_id = :id` (a cópia `source_list_name` fica) → apaga a lista (os insumos vão pela cascata) → `commit`. Log `purchase_list_deleted`.

### 6.7. Leituras (`purchase_list_reads`)

- **Detalhe:** lista + insumos (duas consultas) + leituras em lote do `inventory` (`get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`): número fixo de consultas para 1 ou 100 insumos.
- **Fornecedor mostrado e referência (D6):**
  1. A lista usa o **fornecedor da última compra** (`LastPurchase.supplier_id`): é o que se mostra, com `supplier_source = last_purchase`, mesmo que hoje esteja inativo ou desvinculado.
  2. Sem última compra com fornecedor, o **vinculado ativo de menor preço** (`pricing.suggest_supplier` sem histórico: `lowest_price`, ou `only_link` quando nenhum tem preço).
  3. `reference_price`: o preço do vínculo do fornecedor mostrado, se ele está ativo e vinculado (`reference_source = supplier`); senão, o custo da última compra (`last_purchase`); sem nenhum, `None`.
  4. `last_purchase` (`PurchaseListLastPurchaseOut`): `quantity_display = to_display(LastPurchase.quantity_base, unit)`, `unit_price = display_price(unit_cost)`, `date = received_at`; `None` para insumo nunca comprado.
- **`problem`** de cada insumo, na ordem: inativo ou produzido → `item_inactive`; fornecedor mostrado inativo ou sem vínculo ativo com o insumo → `supplier_unavailable`; senão `None`. É o que "Fazer compra" fará com a linha (Purchasing 11 §6.2); a tela avisa antes.
- **Lista:** uma consulta paginada + `count` + contagem de insumos por lista (uma consulta): três consultas, fixas. `next_dates` e `due_today` vêm do calendário puro.
- **Revisão 2 — última compra da lista** (lista e detalhe): uma consulta para as listas da página (ou a do detalhe): `DISTINCT ON (source_list_id)` em `purchases` com `company_id = ctx.company_id`, `source_list_id IN (...)`, `status <> 'draft'`, ordem `source_list_id, placed_at DESC, id DESC`, com `receiving` por `EXISTS` de linha `received` (como `PurchaseListOut`). Usa `ix_purchases_company_source_list`.
- **Revisão 2 — fornecedores da linha:** os insumos de todas as listas da página numa consulta, as leituras em lote do `inventory` uma vez para todos os insumos (as mesmas do detalhe) e o fornecedor mostrado de cada insumo pela regra D6; entram só os insumos sem `problem`; `supplier_names` = até 3 nomes distintos por nome normalizado, `suppliers_count` = o total distinto. A lista passa de três para um número **fixo** maior de consultas (página, `count`, insumos, última compra e as leituras do `inventory`), igual para 1 ou 20 listas (caso 44).

### 6.8. Repository

`get_purchase_list(..., lock=False)`, `get_purchase_list_items(...)`, `count_purchase_lists(...)`, `add_purchase_list(...)`, `add_purchase_list_items(...)`, `replace_purchase_list_items(...)` (apaga, `flush`, insere), `delete_purchase_list(...)`, `detach_list_purchases(...)`, `list_purchase_lists(...)` (página + `count`) e `list_item_counts(...)` (uma consulta), todos com `company_id` no `where`. Sem `commit`.

### 6.9. Migração (`purchasing: add purchase lists`)

- `upgrade()`: cria `purchase_lists` e `purchase_list_items`; em `purchases`, adiciona as duas colunas, o `CHECK`, a FK composta e os índices; cria os índices de `purchase_items` e `purchase_receipts` (§6.3). Tabelas com dados (compras da Onda 2): colunas nulas, sem preenchimento. **Nenhum `CHECK` existente muda.**
- `downgrade()`: o inverso, na ordem inversa. **Apaga todas as listas** e a origem das compras (as compras ficam; só perdem a origem). Confirmação do usuário antes de validar o `downgrade` (`AGENT.md` §6.2).
- Encadeada em `345c6ac08893` (Purchasing 01). Gerada por `autogenerate` e revista à mão (skill `migration`: `CHECK`s e os índices parciais não vêm sozinhos); validada no Postgres local (`_shared/2026-10-08-host-alembic-uses-neon.md`), com o `downgrade` provado por diff de schema (`_shared/2026-12-04-downgrade-checked-by-schema-diff.md`).

### 6.10. Logs

`purchase_list_created`, `..._updated`, `..._deleted`: `list_id`, número de insumos. Nunca nome, valores em R$ ou descrição.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A lista guarda **só o insumo**; fornecedor, última compra e preço vêm da leitura | **Decisão 2 do design (usuário, 2026-12-19).** A quantidade de cada insumo é informada na hora da compra; o fornecedor e o preço de hoje não envelhecem na lista |
| D2 | Calendário diário, semanal (dias da semana), quinzenal e mensal (dia do mês), sem horário | Mesmo calendário da Contagem, já conhecido pela equipe; é só indicativo, então horário não muda nada. "Personalizada" fica fora (não está na V2) |
| D3 | Calendário copiado em `services/purchase_list_calendar.py`, sem importar o `stock_count` | `backend-architecture.md` §4.1 (só `public.py`); duplicação entre módulos é preferível a acoplá-los (skill `code-review` §2.5) |
| D4 | Fuso `America/Sao_Paulo` gravado na lista, sem edição; o dia vira à meia-noite local | O mesmo da Contagem (decisão 9 dela); a coluna deixa a porta aberta para fuso por empresa |
| D5 | Datas **calculadas na leitura**, nada gravado; lista Inativa não tem próximas datas | O calendário é indicativo (decisão 1 do design): sem geração, não há o que recuperar, expirar nem indexar |
| D6 | Fornecedor mostrado = o da última compra, mesmo indisponível; sem histórico, o vinculado de menor preço | **Decisão 2 do design.** Difere do `suggest_supplier` da Nova compra, que pula o fornecedor indisponível: aqui o aviso `supplier_unavailable` precisa dizer qual fornecedor sumiu |
| D7 | Até 50 listas por empresa, até 100 insumos cada; nome único na empresa | Limites pequenos e testáveis; o nome identifica a lista e vira o nome sugerido da compra |
| D8 | Excluir apaga a lista; as compras feitas a partir dela ficam, com o nome copiado | A compra é histórico (T-02); a origem aparece como "CP-0047 · da lista {nome}" |
| D9 | `starts_on` não pode ser antes de hoje | Data passada não indica nada; aceitar só confundiria a tela |
| D10 | Insumo inativado depois de entrar na lista não recusa o `PATCH`; a leitura avisa | A lista não pode ficar presa por um insumo que a equipe nem vê; o aviso `item_inactive` basta |
| D11 | Situação no `PATCH` com `expected_updated_at` | Inativar não tem regra própria; sem rota `/status`, o formulário "Editar lista" salva tudo de uma vez (Situação Ativa/Inativa nos Dados) |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md): **Revisão 3** (já escrita): `LastPurchase.quantity_base`. Implementar **antes** desta spec.
- [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md): nota (já escrita): `PurchaseOut`, `PurchaseListOut` e `CreatePurchaseRequest` ganham a origem (Purchasing 11).
- `rules/backend-architecture.md` §4: sem mudança (o `public.py` continua vazio).
- `docs/purchasing/SUMMARY.md`, `CHANGELOG.md`, `README.md` do módulo; [índice](../README.md).

## 9. Critérios de aceite

- [x] Calendário puro com os mesmos resultados da Contagem para as quatro frequências, perto da meia-noite local e no fim do mês (casos 01 a 12).
- [x] Cadastrar, editar, inativar, reativar e excluir com as regras e recusas do §4 (casos 13 a 40).
- [x] `next_dates` e `due_today` coerentes com o §6.4 em toda leitura (casos 17, 18, 29, 30).
- [x] Leitura com fornecedor, última compra, referência e `problem` como no §6.7 (casos 32 a 38).
- [x] Cozinheiro `403`; outra empresa `404` em toda rota; nenhuma leitura vaza dado de outra empresa (casos 42, 43).
- [x] Número fixo de consultas no detalhe e na lista (caso 44); concorrência sem `500` (caso 45).
- [x] Constraints novas barram os estados inválidos (casos 46 a 53); migração sobe e desce, `alembic check` limpo (casos 54 e 55).
- [x] Revisão 2: `last_purchase` na lista e no detalhe, `supplier_names` e `suppliers_count` na lista, com número fixo de consultas (casos 56 a 63).
- [x] Suíte completa do backend verde, sem mexer no caso 06 da Purchasing 01.

## 10. Casos de teste

### `test_purchase_list_calendar.py` (funções puras)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Diária de 01/12 a 05/12 (`occurrences`) | 5 datas |
| 02 | Semanal seg e qui, `starts_on` quarta | Primeira data quinta |
| 03 | Quinzenal desde 01/12 | 01/12, 15/12, 29/12 |
| 04 | Mensal dia 31 em fevereiro de 2027; em abril | 28/02/2027; 30/04 |
| 05 | Mensal dia 15 com `starts_on` 20/12 | Primeira 15/01 |
| 06 | `next_dates` com `on_or_after` numa data da lista | A própria data primeiro |
| 07 | `next_dates` com `count=2` | Duas datas, ascendentes e distintas |
| 08 | `local_today` às 23:30 de 21/12 em São Paulo (02:30 UTC de 22/12) | 21/12 |
| 09 | `local_today` às 00:10 de 22/12 em São Paulo (03:10 UTC) | 22/12 |
| 10 | Semanal sem dias; mensal sem dia | `ValueError` |
| 11 | Mensal dia 29 em ano bissexto (2028) e não bissexto | 29/02/2028; 28/02/2027 |
| 12 | `next_dates` sempre acha as duas datas em 400 dias para cada frequência | Sem exceção |

### `test_purchase_lists.py`

| # | Caso | Esperado |
|---|------|----------|
| 13 | `POST /purchase-lists` semanal (seg, qui) com 2 insumos | `201`; `status="active"`, `weekdays=[1,4]`, `next_dates` com 2 datas seg ou qui ≥ hoje |
| 14 | Nome com 1 caractere, 121, só espaços; sem insumos; 101; insumo repetido | `422 VALIDATION_ERROR` com o campo |
| 15 | Semanal sem `weekdays`; diária com `weekdays`; mensal sem `month_day`; `month_day=32`; `weekdays=[0]` ou repetido | `422`, `field=weekdays` ou `month_day` |
| 16 | `starts_on` ontem | `422 PURCHASE_LIST_STARTS_IN_PAST`, `field=starts_on` |
| 17 | Diária cadastrada hoje sem `starts_on` | `starts_on` = hoje; `next_dates = [hoje, amanhã]`; `due_today=true` |
| 18 | Mensal dia 10 cadastrada em 15/12 | `next_dates = [10/01, 10/02]`; `due_today=false` |
| 19 | Insumo da empresa B; inativo; semi-preparado | `404 ITEM_NOT_FOUND`; `409 ITEM_INACTIVE`; `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `field=item_ids.{i}`; nada gravado |
| 20 | Insumos em ordem 3, 1, 2 | `position` 0, 1, 2 na ordem enviada |
| 21 | Mesmo nome (com outra caixa e acento) de outra lista | `409 PURCHASE_LIST_NAME_TAKEN`, `field=name`; nada gravado |
| 22 | Mesmo nome numa empresa B | Aceito |
| 23 | 51ª lista | `409 PURCHASE_LIST_LIMIT_REACHED` |
| 24 | `PATCH` só com o nome | `200`; `updated_at` e `updated_by_name` mudam; calendário igual |
| 25 | `PATCH` igual ao gravado | `200`; `updated_at` igual |
| 26 | `PATCH` com `expected_updated_at` velho | `409 PURCHASE_LIST_CHANGED` |
| 27 | `PATCH` trocando semanal por mensal dia 5 | `weekdays=null`, `month_day=5`, `next_dates` recalculadas |
| 28 | `PATCH` com `frequency=weekly` sem `weekdays` numa mensal | `422`, `field=weekdays` |
| 29 | `PATCH` com `status="inactive"` | `status="inactive"`, `next_dates=[]`, `due_today=false`; mesmo status de novo: `200`, nada gravado |
| 30 | `PATCH` com `status="active"` depois de dias inativa | `next_dates` a partir de hoje (nada se recupera) |
| 31 | `PATCH` com `item_ids` (troca, inclui, remove, reordena) | Insumos iguais à lista; `position` 0..n |
| 32 | Detalhe de insumo com última compra do fornecedor F (ativo e vinculado, preço R$ 32,90/kg) | `supplier=F`, `supplier_source="last_purchase"`, `reference_price="32.9000"`, `reference_source="supplier"`; `last_purchase` com `quantity_display`, `unit_price` e `date` |
| 33 | Insumo sem última compra, com dois vínculos de preços diferentes | `supplier` = o de menor preço; `supplier_source="lowest_price"` |
| 34 | Fornecedor da última compra inativado | `supplier.is_active=false` (ainda mostrado), `problem="supplier_unavailable"`, `reference_source="last_purchase"` |
| 35 | Fornecedor da última compra desvinculado do insumo | O mesmo do caso 34 |
| 36 | Detalhe depois de inativar o insumo de uma linha | `problem="item_inactive"`; `items_with_problem=1`; o `PATCH` da lista continua aceito |
| 37 | Insumo nunca comprado, com um vínculo sem preço | `last_purchase=null`; `supplier_source="only_link"`; `reference_price=null` |
| 38 | Insumo com fardos ativas e uma inativa | `packages` só as ativas, por nome |
| 39 | Excluir uma lista sem compra feita a partir dela | `204`; detalhe `404`; insumos apagados |
| 40 | Excluir uma lista com duas compras feitas a partir dela | `204`; as compras ficam com `source_list_id=null` e `source_list_name` |
| 41 | Lista com filtro `status`, busca sem acento e paginação | Ordem por nome; `items_count`; `next_dates` e `due_today` |
| 42 | Cozinheiro em cada rota | `403 FORBIDDEN_ROLE` |
| 43 | Lista da empresa B em detalhe, `PATCH` e `DELETE` | `404 PURCHASE_LIST_NOT_FOUND` |
| 44 | Detalhe com 1 e 100 insumos; lista com 1 e 20 listas | Mesmo número de consultas |
| 45 | Dois `PATCH` com o mesmo token (`committed_company`) | Um `200`, outro `409 PURCHASE_LIST_CHANGED`; nunca `500` |

### `test_purchase_list_models.py`

| # | Caso | Esperado |
|---|------|----------|
| 46 | Semanal sem `weekdays`; mensal com `month_day=0` | `IntegrityError` |
| 47 | `status` ou `frequency` fora dos valores | `IntegrityError` |
| 48 | Insumo da empresa B numa lista da A | `IntegrityError` (FK composta) |
| 49 | Mesmo insumo duas vezes na mesma lista; mesma `position` | `IntegrityError` |
| 50 | Compra com `source_list_id` e sem `source_list_name` | `IntegrityError` (`ck_purchases_source_list_copy`) |
| 51 | Compra da empresa A com `source_list_id` de uma lista da B | `IntegrityError` (FK composta) |
| 52 | Apagar a lista com compra apontando para ela | `IntegrityError` (`RESTRICT`); depois de limpar `source_list_id`, apaga |
| 53 | Compra com `status='expired'` | `IntegrityError` (o `CHECK` da Purchasing 01 continua; o caso 06 dela não muda) |

### `test_purchase_lists_migration.py` (Postgres local)

| # | Caso | Esperado |
|---|------|----------|
| 54 | `upgrade` a partir de `345c6ac08893` com compras da Onda 2 gravadas | Tabelas, colunas, constraints e índices do §6.3; as compras antigas intactas |
| 55 | `downgrade` com uma lista e uma compra com origem | Tabelas removidas, compra mantida sem origem, schema igual ao de `345c6ac08893` (diff) |

### `test_purchase_lists.py` — Revisão 2 (última compra da lista e fornecedores)

| # | Caso | Esperado |
|---|------|----------|
| 56 | Lista sem compra feita a partir dela | `last_purchase=null` na lista e no detalhe |
| 57 | Duas compras feitas com a lista (Concluída em 12/12, Feita em 18/12) e um rascunho mais novo | `last_purchase` = a Feita de 18/12 (o rascunho não conta) |
| 58 | A última é Feita com um insumo recebido | `status="placed"`, `receiving=true` |
| 59 | A última é Cancelada | Aparece, `status="cancelled"` |
| 60 | Compra mais nova feita com outra lista da mesma empresa; compra da empresa B com uma lista dela | Nenhuma das duas vira a `last_purchase` da lista |
| 61 | Lista com 3 insumos: dois do fornecedor A (última compra), um com fornecedor inativo | `supplier_names=["A"]`, `suppliers_count=1` (o inativo não entra) |
| 62 | Lista com insumos de 5 fornecedores | 3 nomes por ordem alfabética, `suppliers_count=5` |
| 63 | Lista com 1 e 20 listas, cada uma com até 100 insumos | Mesmo número de consultas (com a última compra e as leituras do `inventory`) |

> **Verificação do `downgrade` (2026-12-19, com autorização do usuário, só bancos locais):** casos 54 e 55 passam no banco de rascunho; `downgrade -1` no `ristoapp_dev` deixa o `pg_dump --schema-only` idêntico ao de um banco levado até `345c6ac08893`; `upgrade head` e `alembic check` limpos depois.
