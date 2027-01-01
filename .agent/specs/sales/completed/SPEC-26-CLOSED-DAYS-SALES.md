# Sales 26 — Dias sem vendas (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Sales 20](./SPEC-20-ANALYTIC-SALES-SALES.md) (concluída) |
| Bloqueia     | [Sales 27](./SPEC-27-OVERLAP-CONFIRMATION-SALES.md) (cadeia de migração), [Sales 28](./SPEC-28-WINDOW-SUMMARY-SALES.md), [Sales 29](./SPEC-29-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões **212 a 215**, 220, 227; [ADR-003](../../../docs/sales/adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md) §2 item 3 |

---

## 1. Objetivo

O admin declara os dias em que não houve venda. Um dia marcado conta como coberto, com faturamento zero, e nunca convive com uma venda confirmada no mesmo dia.

## 2. Escopo

**Dentro do escopo**
- Tabela `sale_closed_days` e as rotas de listar, marcar (um dia ou um intervalo) e desmarcar.
- Confirmar lançamento que cobre dia marcado desfaz a marcação na mesma transação; a conferência avisa antes.
- Trava por empresa entre marcar, desmarcar e confirmar.

**Fora do escopo**
- Usar a marcação na leitura da contagem: Sales 28.
- Lembrete de vendas atrasadas (`GET /sales/status`): `posted_until` continua só com lançamentos. Registrado como sugestão.
- Dia fixo de folga por empresa (toda segunda): registrado como sugestão, não pedido.
- Mostrar as marcações desfeitas: ficam no banco com autor e data, sem rota.

## 3. Arquivos afetados

Conferidos no código em 2026-12-30. Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/database/model.py` | alterar | `SaleClosedDay`, `CLOSED_DAY_UNIQUE_INDEX` |
| `alembic/versions/<rev>_sales_create_closed_days.py` | criar | §6.1. `down_revision` = head no momento (hoje `d953578246e2`, depois da união com a `develop` em 2026-12-30) |
| `src/modules/sales/database/repository.py` | alterar | §6.2 |
| `src/modules/sales/services/closed_days.py` | criar | §6.3 |
| `src/modules/sales/services/confirming.py` | alterar | §6.4 |
| `src/modules/sales/services/review.py` | alterar | `closed_days` na conferência |
| `src/modules/sales/schemas/closed_days.py` | criar | §5 |
| `src/modules/sales/schemas/postings.py` | alterar | `PreviewOut.closed_days` |
| `src/modules/sales/constants.py`, `errors.py`, `router.py`, `README.md` | alterar | §4 e §6.5 |
| `tests/modules/sales/conftest.py` | alterar | `purge_sales` apaga `SaleClosedDay` antes dos lançamentos |
| `tests/modules/sales/test_sales_closed_days_api.py`, `test_sales_closed_days_concurrency.py` | criar | §10 |

`alembic/env.py` já importa os models do `sales` (linha 18): sem mudança. O frontend atual ignora o campo novo da conferência (o schema zod descarta chave desconhecida).

## 4. Contrato da API

Tudo no router do admin (`403 FORBIDDEN_ROLE` para estoquista e cozinheiro).

| Rota | Sucesso |
|------|---------|
| `GET /sales/closed-days?start=2026-11-01&end=2026-11-30` | `200 SuccessResponse[list[ClosedDayOut]]`, só as marcações ativas, por dia. Lista sem paginação com teto de 366 dias (`api-contract` §4.7) |
| `POST /sales/closed-days` com `{"start": "2026-11-09", "end": "2026-11-09"}` | `201 SuccessResponse[list[ClosedDayOut]]`: os dias do intervalo, todos marcados |
| `DELETE /sales/closed-days/{day}` | `204` |

| Código | Quando |
|--------|--------|
| `409 DAY_HAS_SALES` | Algum dia do intervalo é coberto por lançamento confirmado. `details`: um por lançamento, `field` = id, `message` = código. Nada é gravado |
| `422 CLOSED_DAYS_INVALID` | Fim antes do início, intervalo com mais de 31 dias, dia depois do dia operacional de hoje ou há mais de 366 dias |
| `404 CLOSED_DAY_NOT_FOUND` | Desmarcar dia que não está marcado na empresa (inclusive marcado só em outra) |
| `422 PERIOD_INVALID` / `422 PERIOD_TOO_LONG` | Consulta com fim antes do início / com mais de 366 dias |

Marcar um dia já marcado não é erro: a marcação antiga fica, com autor e data originais (D2).

`POST /sales/postings/preview` ganha `closed_days`: os dias marcados que o período cobre e que a confirmação vai desfazer. Lista vazia quando não há.

## 5. Schemas

```python
# schemas/closed_days.py
class ClosedDaysQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: date
    end: date


class ClosedDaysRequest(BaseModel):
    """One day (start = end) or a run of days, all or nothing."""

    model_config = ConfigDict(extra="forbid")

    start: date
    end: date


class ClosedDayOut(BaseModel):
    day: date
    created_at: datetime
    created_by_name: str


# schemas/postings.py
class PreviewOut(BaseModel):
    ...
    closed_days: list[date]  # marked as without sales: the confirmation undoes them (decision 214)
```

## 6. Especificação técnica

### 6.1. Model e migração

```python
class SaleClosedDay(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A day the admin declared without sales (decision 212). Undone by hand or by a posting that covers it
    (214): the row stays, with who and when."""

    __tablename__ = "sale_closed_days"
    __table_args__ = (
        CheckConstraint(
            "(removed_at IS NULL) = (removed_by IS NULL) AND (removed_at IS NULL) = (removed_by_name IS NULL)",
            name="removed_triple",
        ),
        # One active marking per day; the undone ones do not count
        Index(CLOSED_DAY_UNIQUE_INDEX, "company_id", "day", unique=True, postgresql_where=text("removed_at IS NULL")),
    )

    day: Mapped[date] = mapped_column(Date, nullable=False)
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    removed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    removed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
```

`CLOSED_DAY_UNIQUE_INDEX = "uq_sale_closed_days_company_day"`. O índice parcial também serve às leituras por intervalo. A migração só cria a tabela e o índice; o `downgrade` apaga os dois. Seguir a skill `migration`.

### 6.2. Repository

```python
async def lock_sale_days(session, *, company_id) -> None:
    """Serializes marking, unmarking and confirming of one company until the commit (decision 215)."""
    key = f"sale_days:{company_id}"
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0))))

async def closed_days_between(session, *, company_id, start, end) -> list[SaleClosedDay]: ...   # active, by day
async def add_closed_days(session, rows) -> None: ...
async def remove_closed_days(session, *, company_id, start, end, actor_id, actor_name) -> list[date]: ...
```

- `closed_days_between` com `execution_options(populate_existing=True)`.
- `remove_closed_days` é um `UPDATE ... WHERE removed_at IS NULL ... RETURNING day`, com `removed_at = clock_timestamp()` e `updated_at = now()`.
- A leitura dos lançamentos do intervalo é a `postings_in_window` que já existe.

### 6.3. `services/closed_days.py`

```python
def now_utc() -> datetime: ...          # patched by the tests

def operational_today() -> date:
    """The day from 4 a.m. to 4 a.m. in São Paulo, as the stock count reads it (count decision 131)."""
```

**`list_days(session, ctx, query)`**: valida o intervalo (`end < start` → `period_invalid("end", PERIOD_END_BEFORE_START)`; mais de 366 dias → `closed_days_period_too_long()`), lê e devolve.

**`mark_days(session, ctx, payload)`**:
1. `_validate_range`: `start <= end`; no máximo `CLOSED_DAYS_MARK_MAX = 31` dias; `end <= operational_today()`; `start >= operational_today() - 366 dias`.
2. `lock_sale_days`.
3. `postings_in_window(start, end)`; algum → `day_has_sales(postings)`.
4. Lê os dias já marcados e insere só os que faltam, com `created_by_name = ctx.name`.
5. `commit`, log `sales_closed_days_marked` com `company_id`, `actor_id`, `days` (quantos).
6. Devolve os dias do intervalo.

**`unmark_day(session, ctx, day)`**: `lock_sale_days`; `remove_closed_days(day, day)`; vazio → `closed_day_not_found()`; `commit`; log `sales_closed_day_removed`.

A leitura vem **depois** da trava, em outro comando. O banco usa `READ COMMITTED` (nenhum `isolation_level` em `core/database/session.py`), então o comando seguinte já vê o que a outra transação gravou.

### 6.4. Confirmação

Em `confirm_posting`, dentro do `begin_nested` externo, antes de `next_code_number`:

```python
        await repository.lock_sale_days(session, company_id=ctx.company_id)
```

e, depois de `add_posting`:

```python
        # The sale is the stronger fact: a day marked as without sales is undone (decision 214)
        reopened = await repository.remove_closed_days(
            session, company_id=ctx.company_id, start=request.period_start, end=request.period_end,
            actor_id=ctx.user_id, actor_name=ctx.name,
        )
```

`reopened` vai ao log como contagem (`closed_days_undone`). A resposta não muda.

**Ordem das travas**, igual em todo caso de uso, para não haver ciclo:

| Caso de uso | 1º | 2º | 3º |
|-------------|----|----|----|
| Confirmar | `hold_item_references` (compartilhada) | `lock_sale_days` | contador (`next_code_number`) |
| Marcar, desmarcar | — | `lock_sale_days` | — |
| Cancelar lançamento | linha do lançamento | — | — |

O cancelamento não pega a trava: se ele confirma antes da leitura de `mark_days`, o dia está livre; se depois, a marcação é recusada e o admin tenta de novo. Nenhuma das ordens deixa dia marcado com venda confirmada.

**Estorno (214):** cancelar o lançamento não refaz a marcação. O dia volta a faltar.

### 6.5. Constantes e erros

```python
# constants.py
CLOSED_DAYS_MARK_MAX = 31  # one request
CLOSED_DAYS_BACK_MAX = 366  # decision 215; also the longest list
# As the stock count (count decision 131). `sales` cannot import it: a test compares the two
OPERATIONAL_DAY_START_HOUR = 4
SALES_TIMEZONE = "America/Sao_Paulo"
```

| Fábrica | Mensagem |
|---------|----------|
| `day_has_sales(postings)` | "Já há venda lançada em parte desses dias ({códigos}). Cancele o lançamento antes de marcar." |
| `closed_days_invalid(field, message)` | "O fim deve ser igual ou depois do início." · "Marque no máximo 31 dias por vez." · "Só dias até hoje podem ser marcados." · "Só dias dos últimos 366 dias podem ser marcados." |
| `closed_day_not_found()` | "Este dia não está marcado como sem vendas." |
| `closed_days_period_too_long()` | Código `PERIOD_TOO_LONG`, campo `end`: "O período pode ter no máximo 366 dias." |

A mensagem de `day_has_sales` cita até 3 códigos e "e mais N". `details` traz até 10.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `POST` recebe um intervalo, tudo ou nada | Feriado prolongado e férias são o uso comum, e o único seletor de datas do design system é de intervalo (`BaseDateRangePicker`). Um dia é `start = end` |
| D2 | Repetir a marcação é aceito | Clique duplo e resposta perdida não viram erro; o autor original fica |
| D3 | `CLOSED_DAYS_INVALID` e `CLOSED_DAY_NOT_FOUND` somam-se aos códigos do acordo §4 | A 215 fixa os limites e a rota de desmarcar existe no acordo; faltava só o código |
| D4 | Corte das 4 h copiado em `sales`, com teste de igualdade | A dependência é `stock_count → sales`. Importar no outro sentido fecharia um ciclo, e mover para o `core` mudaria outro módulo por uma constante |
| D5 | Trava consultiva por empresa, não a linha do contador | O contador só existe depois do primeiro lançamento do ano, e marcar um dia não deve criar linha nele |
| D6 | `clock_timestamp()` no `removed_at` | `now()` é o início da transação: esperar a trava deixaria a remoção com hora anterior à marcação |

## 8. Ajustes em outras specs

Ao concluir: nota na [Sales 05](./SPEC-05-REVIEW-SALES.md) (`closed_days`) e na [Sales 06](./SPEC-06-CONFIRM-POSTING-SALES.md) (trava e desfazer). Decisão 61 da contagem: nota na [Stock-Count 62](../../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md), que fecha a série.

## 9. Critérios de aceite

- [x] Só o admin marca, lista e desmarca; a marcação guarda autor e data, e a desfeita guarda quem desfez e quando.
- [x] Dia com venda confirmada não é marcado, e nada do intervalo é gravado.
- [x] Confirmar um lançamento desfaz as marcações do período na mesma transação; confirmação que falha não desfaz nada.
- [x] A conferência lista os dias que serão desfeitos, sem gravar.
- [x] Sob corrida real, nunca sobra dia marcado com venda confirmada (casos 18 e 19), e os dois casos falham com `lock_sale_days` trocada por um no-op (registrar a prova no relatório).
- [x] Migração sobe do zero, `alembic heads` tem uma head e `alembic check` não acha diferença.
- [x] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

Relógio fixo por `monkeypatch` de `closed_days.now_utc` em todo caso que compara com hoje.

`tests/modules/sales/test_sales_closed_days_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Marcar um dia | `201`, um item com autor e data; a lista o traz |
| 02 | Marcar 3 dias seguidos | 3 linhas |
| 03 | Marcar de novo um intervalo que inclui um dia já marcado, por outro admin | `201`; o autor do dia antigo não muda; uma linha ativa por dia |
| 04 | Dia coberto por lançamento de um dia; e por um semanal que o contém | `409 DAY_HAS_SALES` com o código em `details` |
| 05 | Intervalo com um dia livre e um com venda | `409`; o dia livre não é marcado |
| 06 | Dia coberto só por lançamento cancelado | `201` |
| 07 | Hoje operacional às 3 h (o dia anterior no calendário) e às 5 h | O dia operacional é aceito; o seguinte, `422` |
| 08 | 366 e 367 dias atrás; 31 e 32 dias; fim antes do início | Aceito e `422 CLOSED_DAYS_INVALID` em cada par |
| 09 | Desmarcar | `204`; some da lista; a linha fica com `removed_by_name` |
| 10 | Desmarcar dia não marcado; desmarcar duas vezes | `404 CLOSED_DAY_NOT_FOUND` |
| 11 | Marcar de novo depois de desmarcar | `201`; duas linhas, uma ativa |
| 12 | Conferência de período com 2 dias marcados | `closed_days` com os 2, em ordem; nada desfeito |
| 13 | Confirmar esse período | As 2 marcações saem com o autor da confirmação; marcação fora do período fica |
| 14 | Confirmação que falha depois da trava (mesmo arquivo já lançado) | A marcação continua ativa |
| 15 | Cancelar o lançamento do caso 13 | O dia não volta a ficar marcado |
| 16 | Estoquista e cozinheiro nas 3 rotas | `403` |
| 17 | Empresa B: lista, desmarca o dia da A, confirma venda no mesmo dia | Lista vazia, `404`, e a marcação da A continua |

`tests/modules/sales/test_sales_closed_days_concurrency.py` (sessões e commits reais, `committed_sales_company`)

| # | Caso | Esperado |
|---|------|----------|
| 18 | A marcação começa antes: a leitura dos lançamentos pausa 0,3 s depois de ler, e a confirmação é enviada durante a pausa | Marcação `201`, confirmação `201`; no fim nenhuma marcação ativa no dia |
| 19 | A confirmação começa antes: `next_code_number` pausa 0,3 s, e a marcação é enviada durante a pausa | Confirmação `201`, marcação `409 DAY_HAS_SALES` |
| 20 | Dois pedidos marcam o mesmo dia ao mesmo tempo, o primeiro pausado depois da trava | Dois `201`, uma linha ativa |

Os casos 18 e 19 esperam um evento (`asyncio.Event` disparado na pausa) antes de enviar o segundo pedido, para a corrida acontecer sempre ([aprendizado](../../../docs/_shared/learn/2026-12-23-concurrent-test-that-never-races.md)).

`tests/modules/sales/test_sales_closed_days_api.py`, também:

| # | Caso | Esperado |
|---|------|----------|
| 21 | `operational_today` do `sales` e `operational_day` da contagem para 03:59, 04:00, 11:59 e 23:00 | Mesmo dia |
