# Stock-Count 29 — Contrato público da contagem para o painel

> **Revisão 1 (2026-12-07):** o contrato muda. A CAL de 06/12 tem ciclos fechados (ADR-003): o painel consome o contrato de ciclo (`CmvCyclesOut`, `CycleOut`), não o CMV por período com janelas. Compras saem separadas dos saldos iniciais (acordo, decisão 85). O número é 33 na renumeração (decisão 91); esta spec mantém o 29 até o merge com a CAL. Ver acordo do dashboard, §M, decisões 79 a 85.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 18 (relatório), 23 (CMV por período) e 28, concluídas na `feat/count-and-label`, que entra na `develop` (acordo do dashboard, decisão 38); Stock-Count 31 (dia que a contagem fecha) |
| Bloqueia     | Dashboard 01, 02, 05 e 06 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 2, 5, 6, 21, 22, 28, 35 e 37; fatos F15 a F17 e F22 |

> **Revisão 1 (2026-12-04) — decisão 63 do acordo:** o `CountRef` traz `closing_day` (o dia efetivo, `closing_day_of` da Stock-Count 31), e o contrato exporta `keep_last_cut_per_day`.

> **Revisão 2 (2026-12-05) — decisão 76 do acordo do dashboard:** a espera pela `feat/count-and-label` na `develop` deixou de valer. A `feat/dashboard` recebeu a `feat/count-and-label` (merges `fb44024` e `a162bcc`) e a série é implementada sobre ela: o código a conferir é o da `feat/dashboard`, não mais o de `origin/feat/count-and-label`.

> **Revisão 3 (2026-12-05) — implementação:** (1) `operational_day` vem de `services/closing_day.py` (para onde a Stock-Count 31 o moveu), não de `services/cmv.py`. (2) `RECENT_COUNTS_MAX = 50` em `constants.py`. (3) O caso 17 da Stock-Count 01 (`test_the_public_contract_is_empty`) passa a conferir só que o contrato não expõe model: a lista fica no `tests/test_architecture.py`. (4) Fora da lista: `constants.py`, `tests/modules/stock_count/test_stock_count_foundation.py`, `.agent/rules/backend-architecture.md` §4 e o F17 do acordo (docs).

> Esta spec muda o `stock_count/public.py`, que hoje está **vazio** ("nenhum módulo o consome"). Os arquivos foram conferidos em `origin/feat/count-and-label` (2026-12-03).

---

## 1. Objetivo

O módulo `dashboard` lê a contagem para quatro coisas: o CMV de um período (com selo), a lista das últimas contagens validadas (para achar o último intervalo exato), o relatório da última contagem (o "não explicado" da Confiabilidade) e as pendências (aguardando validação, atrasadas e a data da última contagem completa). Pela regra de fronteira entre módulos (`backend-architecture` §4), isso só pode passar pelo `public.py`. Esta spec abre essas quatro leituras **sem mudar nenhuma regra de cálculo**.

## 2. Escopo

**Dentro do escopo**
- Reexportar `get_period_cmv`, `get_count_report` e os schemas deles.
- Função nova `get_recent_counts` (últimas contagens validadas e não estornadas).
- Função nova `get_count_pendings` (três números da Visão Geral).
- Reexportar as regras de calendário que o painel precisa para falar o mesmo "dia" que o CMV: `operational_day`, `OPERATIONAL_DAY_START_HOUR`, `DEFAULT_TIMEZONE` e `CMV_PERIOD_MAX_DAYS` (D6).
- Teste de arquitetura do contrato.

**Fora do escopo**
- Qualquer mudança na conta do CMV, do rateio, da estimativa ou do relatório (Stock-Count 18 e 23).
- Rota HTTP nova: o painel lê pela rota própria (Dashboard 01 a 06).
- Escrever na contagem: o contrato é só de leitura.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/public.py` | alterar | Exportar as entradas da §5 |
| `backend/src/modules/stock_count/services/contract.py` | criar | `CountRef`, `CountPendings`, `get_recent_counts`, `get_count_pendings` (§6) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | `recent_validated_executions` (§6.2) |
| `backend/tests/test_architecture.py` | alterar | `STOCK_COUNT_PUBLIC_API` e o teste do contrato (§6.4) |
| `backend/tests/modules/stock_count/test_public_contract.py` | criar | §10 |
| `backend/src/modules/stock_count/README.md` | alterar | `public.py` deixa de ser vazio; linha de `services/contract.py` |

Conferido no código (2026-12-03):
- `services/cmv.py` expõe `get_period_cmv(session, ctx, query: CmvQuery) -> CmvPeriodOut`, que valida o período e levanta `CMV_PERIOD_INVALID` (422). O dia operacional vira às 4 h (`OPERATIONAL_DAY_START_HOUR`).
- `services/report.py` expõe `get_report(session, ctx, execution_id) -> CountReportOut`; recusa contagem que não está concluída (`EXECUTION_STATUS_INVALID`) ou estornada (`COUNT_REVERSED`).
- `services/schedule.py` tem `build_overview(session, ctx) -> OverviewOut` com `awaiting_validation`, `overdue` e `last_complete_count_at`.
- O corte de uma contagem é `coalesce(cut_at, submitted_at)` (`repository._cut()`); `last_completed_execution` traz a última concluída e não estornada, de qualquer completude, e `complete_cuts` só as completas.
- `stock_count/public.py` hoje é `__all__: list[str] = []`, e nenhum teste de arquitetura fixa o contrato dele (os de `inventory`, `recipes`, `production` e `sales` fixam).

## 4. Contrato da API

Nenhuma rota. Contrato público do módulo.

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class CountRef:
    execution_id: uuid.UUID
    code: str                  # "CT-0042"
    cut_at: datetime           # coalesce(cut_at, submitted_at)
    closing_day: date          # declared day the count closes, or the operational day of the cut (Stock-Count 31)
    completeness: str          # "complete" | "partial"
    missing_items: int         # 0 when complete

@dataclass(frozen=True, slots=True)
class CountPendings:
    awaiting_validation: int   # counts submitted and not yet validated
    overdue: int               # routines with an occurrence overdue
    last_complete_count_at: datetime | None
```

Exportados também, **sem mudar**: as constantes `OPERATIONAL_DAY_START_HOUR` (4), `DEFAULT_TIMEZONE` (`"America/Sao_Paulo"`) e `CMV_PERIOD_MAX_DAYS` (366), a função `operational_day(moment) -> date` (de `services/cmv.py`), a função `keep_last_cut_per_day` (Stock-Count 31), e os schemas `CmvQuery`, `CmvPeriodOut`, `CmvDayOut`, `CmvWindowOut`, `CmvSeal`, `CmvDayStatus`, `CmvSpread`, `CountReportOut`, `ReportItemOut`, `WeekCmvOut`, `ReportBand`.

## 6. Especificação técnica

### 6.1. Funções

```python
async def get_period_cmv(session, ctx: SecurityContext, query: CmvQuery) -> CmvPeriodOut          # reexport
async def get_count_report(session, ctx: SecurityContext, execution_id: uuid.UUID) -> CountReportOut  # alias of get_report

async def get_recent_counts(
    session: AsyncSession, ctx: SecurityContext, *, limit: int, complete_only: bool = False
) -> list[CountRef]: ...

async def get_count_pendings(session: AsyncSession, ctx: SecurityContext) -> CountPendings: ...
```

- `get_recent_counts`: contagens **concluídas e não estornadas**, a mais nova primeiro (corte decrescente, depois `code_number` decrescente). `complete_only=True` deixa só as completas. `limit` de 1 a 50; fora disso levanta `ValueError`. Uma consulta.
- `get_count_pendings`: chama `build_overview` e devolve só os três campos, para o painel não depender do formato da Visão Geral. Não commita.
- Os dois recebem `SecurityContext` (como o resto do módulo) e isolam por `ctx.company_id`. **O papel é do chamador**: o `dashboard` só entrega a admin (Dashboard 01 D2); o contrato não checa papel (padrão do `sales` e do `inventory`).

### 6.2. Repositório

`recent_validated_executions(session, *, company_id, limit, complete_only)` → linhas de `StockCountExecution` com `status == "completed"` e `reversed_at IS NULL`, ordenadas por `_cut().desc(), code_number.desc()`, com `completeness == "complete"` quando pedido. Contagem validada antes da série (sem `completeness`) conta como `partial` (como o relatório faz: `completeness or PARTIAL`).

### 6.3. `public.py`

Exporta as entradas da §5 e §6.1 e nada mais (constantes e `operational_day` entram porque são regra pública do módulo: a virada às 4 h e o fuso) (nenhum model, nenhum `repository`). O docstring do arquivo passa a dizer que o `dashboard` consome o módulo.

### 6.4. Arquitetura

```python
STOCK_COUNT_PUBLIC_API = {
    "CmvQuery", "CmvPeriodOut", "CmvDayOut", "CmvWindowOut", "CmvSeal", "CmvDayStatus", "CmvSpread",
    "CountReportOut", "ReportItemOut", "WeekCmvOut", "ReportBand",
    "CountRef", "CountPendings",
    "OPERATIONAL_DAY_START_HOUR", "DEFAULT_TIMEZONE", "CMV_PERIOD_MAX_DAYS", "operational_day", "keep_last_cut_per_day",
    "get_period_cmv", "get_count_report", "get_recent_counts", "get_count_pendings",
}

def test_stock_count_public_contract_exposes_the_readings_and_no_model():
    public = importlib.import_module("src.modules.stock_count.public")
    assert set(public.__all__) == STOCK_COUNT_PUBLIC_API
    assert not [obj for obj in (getattr(public, n) for n in public.__all__) if isinstance(obj, type) and issubclass(obj, Base)]
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Reexportar os schemas Pydantic do CMV e do relatório em vez de criar dataclasses próprias | Evita uma cópia que divergiria; os schemas são de saída e não têm lógica |
| D2 | `get_count_pendings` devolve três números, não o `OverviewOut` | O painel não deve depender de campos da Visão Geral que ele não usa (`scheduled_today`, `in_progress`...) |
| D3 | `get_recent_counts` traz contagens parciais e completas, e o chamador escolhe | O painel precisa das duas: a confiabilidade usa a última completa e, sem ela, a última validada (decisões 22 e 65); o intervalo é entre completas (decisão 2) |
| D4 | O contrato não checa papel | Quem chama é um módulo que já decidiu o acesso; o `inventory` e o `sales` fazem igual |
| D5 | O limite máximo é 50 | O painel só precisa das 3 últimas; evita ler o histórico inteiro por engano |
| D6 | A virada do dia (4 h), o fuso, o limite de 366 dias e `operational_day` saem pelo `public.py` | O painel resolve períodos em dias operacionais e precisa ser idêntico ao CMV; copiar as constantes no `dashboard` deixaria duas fontes da mesma regra |

## 8. Ajustes em outras specs

- Nenhuma nota de revisão: nenhuma regra muda. O docstring de `stock_count/public.py` ("no module consumes it") passa a dizer que o `dashboard` o consome.
- Acordo do dashboard, F17: o `public.py` deixa de estar vazio depois desta spec.

## 9. Critérios de aceite

- [x] Um módulo de fora lê o CMV, o relatório, as últimas contagens e as pendências só pelo `public.py`, e o teste de arquitetura passa.
- [x] `get_recent_counts` devolve só contagens concluídas e não estornadas, da mais nova para a mais antiga, e filtra as completas.
- [x] `get_count_pendings` devolve os mesmos números da Visão Geral (`GET /stock-count/overview`).
- [x] O CMV e o relatório lidos pelo contrato são idênticos aos das rotas.
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/stock_count/test_public_contract.py`**

1. `get_recent_counts(limit=3)` com cinco contagens validadas: devolve as três mais novas, em ordem decrescente de corte.
2. Contagem estornada não entra; contagem em andamento ou enviada, também não.
3. `complete_only=True` deixa só as completas; contagem validada antes da série (sem `completeness`) vem como `partial`.
4. Dois cortes iguais: desempata por `code_number` decrescente.
5. `limit=0` e `limit=51` levantam `ValueError`.
6. `get_count_pendings` devolve `awaiting_validation`, `overdue` e `last_complete_count_at` iguais ao de `GET /stock-count/overview`.
7. Sem nenhuma contagem: `get_recent_counts` devolve `[]` e `last_complete_count_at` é `None`.
8. `get_period_cmv` lido pelo contrato é igual ao corpo de `GET /stock-count/cmv` para o mesmo período.
9. `get_count_report` é igual ao de `GET /stock-count/executions/{id}/report`; contagem estornada levanta `COUNT_REVERSED`.
10. Empresa B com contagens não aparece em nenhuma leitura da empresa A.
10a. `CountRef.closing_day` é o dia declarado e, sem declaração, o dia operacional do corte.

**`tests/test_architecture.py`** (alterar)

11. `test_stock_count_public_contract_exposes_the_readings_and_no_model` passa (§6.4).
12. `operational_day` exportado devolve o dia de 03:59 local como o dia anterior e o de 04:00 como o dia do próprio instante; as três constantes têm os valores 4, `America/Sao_Paulo` e 366 (a mesma fonte que o CMV usa).
