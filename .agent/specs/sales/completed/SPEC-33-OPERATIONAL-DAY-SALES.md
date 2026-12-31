# Sales 33 — Dia operacional em todo o módulo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | — |
| Bloqueia     | [Sales 37](./SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md), Sales 39 e 40 |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisão **250**; fato F7; decisão 131 da contagem |

> **Revisão 1 (2026-12-31), implementação.** (1) Os instantes gravados (`uploaded_at`, `reversed_at`, `value_confirmed_at`) seguem com `datetime.now(UTC)`: só marcam quando aconteceu, e o dia deles não entra em regra. (2) `importing.py` também passa a data local ao erro de arquivo repetido. (3) Teste a mais trocado: `test_sales_models.py` (o período de uma semana usava a data UTC). (4) O critério do relógio foi conferido com `clock.now_utc` congelado em 01:00 e 23:30 UTC por um apoio fora do repositório: só falham os dois testes que comparam instantes e deixam de fazer sentido com o relógio parado. (5) A suíte completa fica para o fim do grupo C.

---

## 1. Objetivo

"Hoje" é o mesmo dia em todo o módulo: o que vira às 4 h em São Paulo. Hoje, depois das 21 h, o sistema já está no dia seguinte (UTC): o atraso sobe, e em 31/12 o código sai com o ano novo.

## 2. Escopo

**Dentro do escopo:** ano do código, mês do cartão, atraso, limite do período e a data da mensagem de arquivo repetido. **Fora do escopo:** fuso por empresa (não existe); as telas (Sales 37 e 41); códigos já gravados.

## 3. Arquivos afetados

| Arquivo (em `backend/`) | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/services/clock.py` | criar | §6.1 |
| `src/modules/sales/services/closed_days.py`, `periods.py`, `status.py`, `confirming.py`, `history.py` | alterar | Usam o `clock` |
| `src/modules/sales/errors.py` | alterar | Mensagens do período; `file_already_posted` recebe a data já local |
| `src/modules/sales/README.md` | alterar | `clock` |
| `tests/modules/sales/test_sales_clock.py` | criar | §10 |
| `tests/modules/sales/conftest.py` e os testes da §8 | alterar | §8 |

## 4. Contrato da API

- `PERIOD_INVALID` passa a recusar fim ou início **depois de hoje**: "O fim do período não pode passar de hoje." e "O início do período não pode passar de hoje." O código e o campo não mudam.
- `GET /status`: `today` e `days_behind` pelo dia operacional.
- `GET /postings/summary`: `month_postings` conta a partir das 4 h do dia 1, em São Paulo.
- `FILE_ALREADY_POSTED`: a data da mensagem é a de São Paulo.

O frontend atual aceita amanhã no calendário; nesse caso, o servidor recusa e a mensagem aparece no campo, como já faz (`usePeriodCheck`).

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. `services/clock.py`

```python
def now_utc() -> datetime: ...
def operational_day(moment: datetime) -> date:
    """The day from 4 a.m. to 4 a.m. in São Paulo, as the stock count reads it (count decision 131)."""
def operational_today() -> date: ...
def day_start(day: date) -> datetime:
    """The instant, in UTC, when an operational day begins."""
def local_date(moment: datetime) -> date:
    """The calendar day in São Paulo, for the texts."""
```

`now_utc` é o único relógio do módulo: os testes trocam `clock.now_utc`. Quem chama usa `clock.operational_today()`, nunca uma cópia importada.

### 6.2. Usos

| Onde | Hoje | Passa a |
|------|------|---------|
| `periods.validate_period(today=)` | UTC + 1 dia de folga | `operational_today()`, sem folga |
| `status.today_utc` | UTC | Sai; `operational_today()` |
| `confirming`: `code_year` | `confirmed_at.year` | `operational_day(confirmed_at).year` |
| `history.get_summary` | dia 1 em UTC | `day_start` do dia 1 do mês operacional |
| `closed_days.operational_today` e `now_utc` | próprios | Saem; `clock` |
| `errors.file_already_posted` | `confirmed_at` em UTC | Quem chama passa `local_date(confirmed_at)` |

`confirmed_at`, `uploaded_at` e `reversed_at` continuam em UTC no banco.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Sem folga de um dia | Ela existia por falta de fuso (Vendas 22). Com o dia operacional, "amanhã" é sempre erro |
| D2 | O ano do código segue o dia operacional | Venda lançada à 1 h de 1º de janeiro é do dia 31 |
| D3 | O dia de hoje é aceito | Quem lança depois de fechar, antes das 4 h, lança o próprio dia |

## 8. Ajustes em outras specs e testes

Notas já aplicadas: Sales [04](./SPEC-04-MANUAL-ENTRY-PERIOD-SALES.md), [06](./SPEC-06-CONFIRM-POSTING-SALES.md) e [09](./SPEC-09-STATUS-RHYTHM-SALES.md).

| Teste existente | O que fazer |
|-----------------|-------------|
| `conftest.py` (`make_posting`, corpos de arquivo e manual) | Usa `datetime.now(UTC).date()`: entre 0 h e 7 h UTC daria um dia depois de hoje, e o `POST` responderia `422`. Passa a `clock.operational_today()` |
| `test_sales_confirm_api.py`, `test_sales_options_api.py`, `test_sales_history_api.py`, `test_sales_status_api.py` | Mesma troca nos "hoje" |
| `test_sales_period_rules.py`, `test_sales_options_api.py` (253), `test_sales_review_api.py` (85) | O limite passa de amanhã para hoje |
| `test_sales_closed_days_api.py` (37, 315) e `_concurrency.py` (33) | `monkeypatch` em `clock.now_utc`; a comparação com `cmv.operational_day` fica |

## 9. Critérios de aceite

- [x] `grep -rn "now(UTC)" backend/src/modules/sales` só acha o `clock.py` e instantes gravados (`uploaded_at`, `reversed_at`, `confirmed_at`).
- [x] A suíte de vendas passa com o relógio em 01:00 e em 23:30 UTC.
- [x] Suíte inteira verde com `TEST_DB=local`. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | `operational_day` às 3:59 e às 4:00 de São Paulo; virada de mês e de ano | Dia anterior; próprio dia |
| 02 | Confirmar em 01/01/2027 às 02:00 de São Paulo | Código `VD-2026-…` |
| 03 | Confirmar em 31/12/2026 às 22:00 de São Paulo (já 2027 em UTC) | `VD-2026-…` |
| 04 | Período com fim hoje, amanhã; início amanhã | Aceito; `PERIOD_INVALID` em `period_end`; em `period_start` |
| 05 | `GET /status` às 22:00 de São Paulo, lançado até ontem | `days_behind` 1, não 2 |
| 06 | `month_postings` com lançamentos às 3 h e às 5 h do dia 1 | Só o das 5 h |
| 07 | `FILE_ALREADY_POSTED` de lançamento das 22 h | Data de São Paulo na mensagem |
| 08 | Igualdade com `cmv.operational_day` em 24 horas seguidas | Iguais |
| 09 | Duas empresas confirmando na virada do ano | Um contador para cada, sem número repetido |
