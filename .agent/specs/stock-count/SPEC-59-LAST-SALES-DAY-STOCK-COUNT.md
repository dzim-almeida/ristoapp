# Stock-Count 59 — Último dia de vendas no fechamento (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Sales 27](../sales/completed/SPEC-27-OVERLAP-CONFIRMATION-SALES.md) (só a cadeia de migração), [Stock-Count 51](./completed/SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) (concluída) |
| Bloqueia     | [Stock-Count 60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md), [Stock-Count 61](./SPEC-61-FRONT-SALES-DAY-CMV-STOCK-COUNT.md) |
| Referência   | [Acordo](../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões **205**, **207 a 211**, 220, 227; [ADR-003 de vendas](../../docs/sales/adr/ADR-003-DIA-DE-VENDAS-DO-FECHAMENTO.md); fatos F2 a F4 e F12 |

---

## 1. Objetivo

Cada fechamento guarda o último dia de vendas que já tinha saído do estoque contado. O sistema sugere o dia pela hora da medição, e o admin confirma ao finalizar ou depois. Ninguém lê esse dia ainda: o CMV % e o relatório passam a usá-lo na Stock-Count 60.

## 2. Escopo

**Dentro do escopo**
- Coluna `last_sales_day` em `stock_count_executions` e evento na trilha.
- Corpo opcional na finalização; rota para confirmar ou corrigir depois.
- `sales_day` no detalhe da contagem, só para o admin.
- `operational_day` num arquivo próprio.

**Fora do escopo**
- Janela, CMV % e relatório: Stock-Count 60. Telas: Stock-Count 61.
- Impedir a finalização sem o dia (209, P2 do acordo).
- Apagar um dia já confirmado: o acordo só prevê confirmar e corrigir.

## 3. Arquivos afetados

Conferidos no código em 2026-12-30. Caminhos em `backend/`, com `sc/` = `src/modules/stock_count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `sc/database/model/executions.py`, `enums.py` | alterar | Coluna, `CHECK` e `EventType.SALES_DAY_SET` |
| `alembic/versions/<rev>_stock_count_last_sales_day.py` | criar | §6.1. `down_revision` = revisão da Sales 27 |
| `sc/constants.py` | alterar | `SALES_DAY_SPLIT_HOUR = 12` |
| `sc/services/sales_day.py` | criar | §6.2 e §6.4 |
| `sc/services/cmv.py` | alterar | `operational_day` sai daqui e é importada de `sales_day` (continua acessível como `cmv.operational_day`, que `cycle_world.py` usa) |
| `sc/services/measurements.py` | alterar | `submit` recebe o corpo (§6.3) |
| `sc/services/executions/reading.py` | alterar | `execution_out` preenche `sales_day` (§6.5) |
| `sc/services/review.py`, `sc/database/repository/review.py` | alterar | A trilha esconde o evento de quem não é admin (§6.6) |
| `sc/database/repository/items.py`, `sc/database/repository/__init__.py` | alterar | `measurement_span` |
| `sc/schemas/executions.py`, `sc/errors.py`, `sc/routers/items.py`, `sc/README.md` | alterar | §4 e §5 |
| `tests/modules/stock_count/test_sales_day_api.py`, `test_sales_day_concurrency.py`, `test_sales_day_migration.py` | criar | §10 |

`grep` de quem usa `operational_day`: só `cmv.py` e `tests/modules/stock_count/cycle_world.py`. De quem chama `measurements.submit`: só o router. Os helpers de teste finalizam sem corpo e continuam valendo.

**Sem mudança:** `services/recount.py`, `validation.py`, `closings.py`, `reversal.py` (nenhum mexe no dia, ver §6.7), `CookExecutionOut`, `ExecutionListOut`.

## 4. Contrato da API

### 4.1. `POST /stock-count/executions/{execution_id}/submit`

Corpo passa a ser aceito e continua opcional: `{"last_sales_day": "2026-11-24"}`. Sem corpo, sem o campo ou com `null`: como hoje, e o dia fica como estava.

| Situação | Resposta |
|----------|----------|
| Contagem que não é fechamento, com o dia | `422 SALES_DAY_INVALID` |
| Dia fora dos limites (§6.2) | `422 SALES_DAY_INVALID`; nada é gravado, a contagem segue em andamento |
| Já finalizada (`awaiting_validation`) | `200` sem gravar nada, como hoje. O corpo é ignorado: para mudar o dia, a rota da §4.2 |

### 4.2. `PATCH /stock-count/executions/{execution_id}/sales-day` (nova)

Corpo `{"last_sales_day": "2026-11-24"}`, obrigatório. Só admin. Resposta `200 SuccessResponse[ExecutionOut]`.

| Situação | Resposta |
|----------|----------|
| Fechamento em `awaiting_validation` ou `completed`, estornado ou não | Grava |
| Mesmo dia já confirmado | `200`, sem evento |
| Não é fechamento, ou dia fora dos limites | `422 SALES_DAY_INVALID`, `field = "last_sales_day"` |
| Em rascunho, em andamento (inclusive em recontagem) ou cancelada | `409 EXECUTION_STATUS_INVALID` |
| Inexistente ou de outra empresa | `404 EXECUTION_NOT_FOUND` |
| Estoquista ou cozinheiro | `403 FORBIDDEN_ROLE` |

> **Diferença do acordo:** a §4 do acordo, marcada como preliminar, escreveu `PUT`. O `api-contract` §2 não usa `PUT` (a única exceção é o PIN) e pede `PATCH /{recurso}/{id}/{campo}` para campo com regra própria.

### 4.3. `ExecutionOut.sales_day`

```json
"sales_day": { "suggested": "2026-11-23", "confirmed": null, "earliest": "2026-11-23", "latest": "2026-11-24", "spans_days": false }
```

`null` quando a contagem não é fechamento, está em rascunho ou cancelada, quem lê não é admin, ou a leitura das vendas está desligada (D2). O cozinheiro recebe outro schema, sem o campo.

## 5. Schemas

```python
class FinalizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    last_sales_day: date | None = None  # closings only; None keeps what is there (decisions 209 and 211)


class SalesDayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    last_sales_day: date


class SalesDayOut(BaseModel):
    """The last day of sales a closing includes (sales decisions 205 to 211). Admin only."""

    suggested: date | None  # by the latest measurement; None before any
    confirmed: date | None  # None: no CMV % (209)
    earliest: date  # the limits of decision 208
    latest: date
    spans_days: bool  # the measurements lead to different suggestions


class ExecutionOut(ExecutionListOut):
    ...
    sales_day: SalesDayOut | None
```

## 6. Especificação técnica

### 6.1. Model e migração

```python
    # The last day of sales already out of the stock when it was counted, confirmed by the admin (sales decision
    # 205). Null: not confirmed, no CMV % (209). Never deduced here: the suggestion is computed on read
    last_sales_day: Mapped[date | None] = mapped_column(Date)
```

```python
        CheckConstraint("last_sales_day IS NULL OR kind = 'closing'", name="sales_day_only_closing"),
```

`kind` só é escrito no início da contagem (`writing._classify`), antes de qualquer finalização, então o `CHECK` nunca pega uma contagem que muda de tipo.

A migração adiciona a coluna anulável, cria o `CHECK` e recria `ck_stock_count_events_event_type_valid` com `'sales_day_set'`. Nenhuma linha existente muda. O `downgrade` recusa enquanto houver dia gravado ou evento `sales_day_set` (padrão da `c7e41a9b5d08`), e depois desfaz os três.

### 6.2. Regras puras (`services/sales_day.py`)

```python
def operational_day(moment: datetime) -> date:
    """The day from 4 a.m. to 4 a.m., local (count decision 131)."""


def suggested_sales_day(moment: datetime) -> date:
    """Sales decision 207: counted from 4 a.m. to before noon, the last sales are the ones of the day before;
    at any other time, the ones of the operational day itself."""
    local = moment.astimezone(_ZONE)
    day = operational_day(moment)
    return day - timedelta(days=1) if OPERATIONAL_DAY_START_HOUR <= local.hour < SALES_DAY_SPLIT_HOUR else day


@dataclass(frozen=True, slots=True)
class SalesDayLimits:
    earliest: date  # a day before the operational day of the first measurement
    latest: date  # the operational day of the finalization


def limits(first_measured: datetime, finalized: datetime) -> SalesDayLimits: ...
def spans_days(first_measured: datetime, last_measured: datetime) -> bool: ...
```

| Medição (São Paulo) | Dia operacional | Sugestão |
|---------------------|-----------------|----------|
| 24/11 às 08:00 | 24/11 | 23/11 |
| 24/11 às 11:59 | 24/11 | 23/11 |
| 24/11 às 12:00 | 24/11 | 24/11 |
| 24/11 às 22:00 | 24/11 | 24/11 |
| 25/11 às 01:30 | 24/11 | 24/11 |
| 25/11 às 04:00 | 25/11 | 24/11 |

A sugestão nunca diminui com a hora. Por isso basta comparar a da primeira com a da última medição, e ela sempre cai dentro dos limites.

- **Medição** = `marked_at` da rodada viva (a primeira gravação do item, decisão 108 da contagem), a mesma data que o relatório usa. Insumo excluído e rodada ainda sem marca ficam de fora.
- **Finalização** = a última (`submitted_at`), não o corte: uma recontagem pode ser medida um dia depois do corte, e o dia dela precisa caber. Durante a contagem, é agora.
- Fechamento antigo sem nenhuma `marked_at`: usa o corte como única medição.

### 6.3. Finalização (`measurements.submit`)

```python
async def submit(session, ctx, execution_id, body: FinalizeRequest | None = None) -> ExecutionOut: ...
```

Depois das checagens de hoje e **antes** de qualquer escrita, com `last_sales_day` preenchido: `sales_day.check(execution.kind, day, marks, now)`, com as marcas das rodadas já lidas. Dentro do mesmo `begin_nested`, depois do evento `submitted`: `await sales_day.record(session, ctx, execution, day, suggested)`.

### 6.4. Gravar o dia

```python
async def record(session, ctx, execution, day: date, suggested: date | None) -> bool:
    """Writes the day and its event. Same day: nothing. Never commits."""


async def set_sales_day(session, ctx, execution_id, body: SalesDayRequest) -> ExecutionOut:
    """Locks the count, checks status, kind and limits, records, commits (decision 210)."""
```

Evento `sales_day_set`, com `details = {"from": "2026-11-23" ou null, "to": "2026-11-24", "suggested": "2026-11-24"}`. Autor e data são os do evento. Log `stock_count_sales_day_set` com `execution_id`.

`set_sales_day` trava com `get_or_404(..., for_update=True)`, que já relê o objeto (`populate_existing`). Duas correções ao mesmo tempo ficam em fila, e o `from` da segunda é o `to` da primeira. É a mesma linha que a finalização, a recontagem e a validação travam. Não há item gravado, então não precisa de `hold_item_references`.

### 6.5. Leitura

`repository.measurement_span(session, company_id, execution_id) -> tuple[datetime, datetime] | None`: menor e maior `marked_at` das rodadas vivas dos itens não excluídos, numa consulta. `execution_out` só a chama para fechamento, com admin e com a leitura ligada: as outras respostas não ganham consulta.

### 6.6. Trilha

`GET /executions/{id}/events` é aberto ao estoquista. `review.list_events` passa `hidden=(EventType.SALES_DAY_SET,)` ao repository quando quem lê não é admin, e o filtro vale na lista e no total. Sem isso, o dia de vendas chegaria ao estoquista (227).

### 6.7. O que acontece em cada caminho

| Caminho | Dia de vendas |
|---------|---------------|
| Recontagem e nova finalização sem corpo | Mantém o confirmado (211) |
| Nova finalização com outro dia | Troca, com evento |
| Contagem tardia | Não tem dia próprio. O ciclo usa o do fechamento |
| Contagem corretiva | Se cobre todos os insumos, é um fechamento novo, com dia próprio. Se não, não tem dia |
| Estorno do fechamento | O dia fica e ainda pode ser corrigido: o fechamento estornado continua sendo o limite do ciclo |
| Cancelamento | O dia fica gravado, sem uso |

### 6.8. Erro

```python
def sales_day_invalid(message: str) -> AppError:
    return _unprocessable("SALES_DAY_INVALID", message, "last_sales_day")
```

Mensagens: "Só uma contagem completa tem dia de vendas." e "O último dia de vendas deve ficar entre {dd/mm/aaaa} e {dd/mm/aaaa}."

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Tipo de evento novo, `sales_day_set` | A spec já traz migração. Reusar `submitted` com `details` estragaria a linha do tempo, que lê o `submitted` mais antigo como o corte |
| D2 | Com a constante desligada, `sales_day` sai nulo; a gravação continua aceita | A tela esconde tudo por um só sinal e não pede ao admin um dado que nada mostra. Religar ou desligar não perde dia já gravado |
| D3 | Os limites vão na resposta | A tela oferece só os dias válidos, sem repetir a regra das 4 h |
| D4 | Campo nulo para o estoquista, em vez de outro schema | Nulo é também o valor de toda contagem parcial: não revela nada |
| D5 | O limite de cima usa a última finalização | §6.2. Com o corte, uma recontagem do dia seguinte teria sugestão fora do limite |

## 8. Ajustes em outras specs e testes existentes

- Testes que comparam a resposta inteira do detalhe ou da finalização: procurar com `grep -rn "ExecutionOut\|set(.*keys" backend/tests/modules/stock_count`. O campo novo entra nulo.
- `test_stock_count_models.py`: se confere a lista de `EventType` ou as colunas, acrescentar.
- Notas de revisão ao concluir: [Stock-Count 51](./completed/SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) (a finalização aceita corpo) e [Stock-Count 06](./completed/SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) (trilha filtrada).

## 9. Critérios de aceite

- [ ] Finalizar sem corpo funciona como antes, e o dia fica nulo.
- [ ] O dia só é gravado por ação do admin; a sugestão nunca é gravada sozinha.
- [ ] Toda mudança do dia tem evento com autor, data, valor anterior e novo.
- [ ] Nenhuma resposta ao estoquista ou ao cozinheiro traz o dia, nem na trilha nem no total dela.
- [ ] CMV em R$, validação e estorno não mudam (suíte da contagem verde).
- [ ] Migração: sobe do zero, `downgrade` recusa com dado e desce sem dado, `alembic check` limpo.
- [ ] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

Base: fechamento medido, com `marked_at` ajustado por `cycle_world` e a constante ligada por `monkeypatch` nos módulos que a importam.

`tests/modules/stock_count/test_sales_day_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | `suggested_sales_day` nos 6 horários da §6.2 | A tabela |
| 02 | Detalhe do fechamento em andamento, medido às 22 h | Sugestão, limites e `confirmed` nulo |
| 03 | Sem nenhuma medição | `suggested` nulo |
| 04 | Medições às 10 h e às 14 h do mesmo dia | `spans_days = true`; sugestão pela das 14 h |
| 05 | Medições às 14 h e às 22 h | `spans_days = false` |
| 06 | Finalizar com o dia | `200`; `confirmed`; eventos `submitted` e `sales_day_set`, com `from` nulo |
| 07 | Finalizar sem corpo, com `{}` e com `null` | `200`; dia nulo; só `submitted` |
| 08 | Finalizar com dia abaixo de `earliest`; acima de `latest` | `422`; a contagem segue em andamento, sem corte e sem evento |
| 09 | Nos dois limites | `200` |
| 10 | Contagem parcial e contagem tardia finalizadas com dia | `422 SALES_DAY_INVALID` |
| 11 | Repetir a finalização com outro dia, já aguardando validação | `200`; o dia não muda |
| 12 | `PATCH` aguardando validação, validada e estornada | `200` em cada uma; evento com `from` e `to` |
| 13 | `PATCH` com o mesmo dia | `200`, sem evento novo |
| 14 | `PATCH` em andamento, em recontagem e cancelada | `409 EXECUTION_STATUS_INVALID` |
| 15 | Fechamento validado antes desta spec (dia nulo, sem `marked_at`) | Limites pelo corte; `PATCH` grava |
| 16 | Recontagem no dia seguinte e nova finalização sem corpo; e com outro dia | Mantém; troca com evento. `latest` acompanha a nova finalização |
| 17 | CMV do ciclo antes e depois do `PATCH` | Mesmo `total` e mesmas parcelas |
| 18 | Estoquista: detalhe, trilha (lista e total), `PATCH` e finalização | `sales_day` nulo; sem o evento; `403` nas duas |
| 19 | Cozinheiro com cartão: detalhe | Sem a chave `sales_day` |
| 20 | Admin da B: `PATCH` e finalização na contagem da A | `404`; nada gravado |
| 21 | Constante desligada | `sales_day` nulo para o admin; `PATCH` grava mesmo assim |

`tests/modules/stock_count/test_sales_day_concurrency.py` (sessões e commits reais)

| # | Caso | Esperado |
|---|------|----------|
| 22 | Dois `PATCH` com dias diferentes; o primeiro pausa 0,3 s depois da trava, e o segundo é enviado durante a pausa | Dois `200`; dois eventos encadeados (`to` do primeiro = `from` do segundo); vale o segundo |
| 23 | `PATCH` enviado enquanto a finalização com dia pausa depois da trava | A finalização grava; o `PATCH` espera, vê `awaiting_validation` e troca o dia, com `from` igual ao dado pela finalização |

Os dois têm de falhar sem o `for_update` (registrar a prova no relatório).

`tests/modules/stock_count/test_sales_day_migration.py` (banco próprio, padrão de `test_cmv_groups_migration.py`)

| # | Caso | Esperado |
|---|------|----------|
| 24 | Subir com contagens existentes | Dia nulo em todas; nada mais muda |
| 25 | `CHECK`: dia em contagem `regular` | Recusado |
| 26 | Descer com dia gravado; com evento; sem nada | Recusa, recusa, desce |
