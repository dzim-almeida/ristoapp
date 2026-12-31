# Sales 40 — Dias faltantes e atraso que desconta os dias sem vendas (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Sales 33](./SPEC-33-OPERATIONAL-DAY-SALES.md), [Sales 26](./SPEC-26-CLOSED-DAYS-SALES.md) |
| Bloqueia     | [Sales 41](./SPEC-41-FRONT-HISTORY-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **264, 265**, 269; fato F6; decisões 212 e 227 |

> **Revisão 1 (2026-12-31), implementação.** (1) `SalesWindow` também passou para `coverage_days`, junto de `runs` (a leitura do CMV o importa de lá; `public.py` não mudou). (2) `missing_days` responde vazio se os lançamentos forem todos cancelados entre a primeira consulta e a segunda. (3) O caso 13 ficou em `test_sales_missing_days_concurrency.py` (sessões reais); sem a trava dos dias ele falha. (4) A suíte completa fica para o fim do grupo C ([roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).

---

## 1. Objetivo

O sistema diz quais dias ficaram sem venda no meio do que já foi lançado, e o atraso deixa de contar os dias em que o restaurante não vendeu.

## 2. Escopo

**Dentro do escopo:** `GET /missing-days`; `days_behind` e `overdue`. **Fora do escopo:** marcar e lançar (já existem); as lacunas de um ciclo do CMV, que têm janela própria (Sales 28).

## 3. Arquivos afetados

| Arquivo (em `backend/`) | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/services/coverage_days.py` | criar | §6 |
| `src/modules/sales/services/status.py` | alterar | Atraso |
| `src/modules/sales/services/expected.py` | alterar | `_runs` passa a vir de `coverage_days` |
| `src/modules/sales/schemas/status.py`, `router.py`, `constants.py`, `README.md` | alterar | §4 e §5; `MISSING_DAYS_BACK = 90` |
| `src/modules/sales/database/repository.py` | alterar | `first_period_start` |
| `tests/modules/sales/test_sales_missing_days_api.py` | criar | §10 |
| `tests/modules/sales/test_sales_status_api.py` | alterar | Atraso com dias marcados |

## 4. Contrato da API

### 4.1. `GET /api/v1/sales/missing-days` (nova, só admin)

`200`, `SuccessResponse[MissingDaysOut]`. Sem parâmetros. Fica no router do admin.

### 4.2. `GET /status`

Mesmos campos. `days_behind` conta desde o último dia **coberto** (lançado, ou marcado em seguida ao último lançado); `overdue` segue dele. `posted_until` continua sendo o último dia lançado.

## 5. Schemas

```python
class MissingRangeOut(BaseModel):
    start: date
    end: date
    days: int


class MissingDaysOut(BaseModel):
    since: date | None  # the first day looked at; None without any posting
    ranges: list[MissingRangeOut]  # the newest first
    total_days: int
```

Sem paginação: são no máximo 45 intervalos em 90 dias (`api-contract` §4.7).

## 6. Especificação técnica

```python
def runs(days: Sequence[date]) -> tuple[SalesWindow, ...]: ...  # moved from expected.py
async def missing_days(session, ctx) -> MissingDaysOut: ...
async def covered_until(session, ctx, posted_until: date) -> date: ...
```

- **Intervalo olhado:** do maior entre o primeiro dia já lançado (`first_period_start`, só confirmados) e `hoje − 89`, até o menor entre `posted_until` e ontem. `hoje` = `clock.operational_today()`.
- Falta o dia sem lançamento confirmado que o cubra e sem marcação ativa. Consultas: `postings_in_window` e `closed_days_between`, que já existem.
- Antes do primeiro lançamento não falta nada: o restaurante ainda não usava Vendas.
- Depois de `posted_until` é atraso, não falta: o histórico já tem o lembrete.
- `covered_until`: a partir de `posted_until`, avança enquanto o dia seguinte estiver marcado, no máximo até hoje.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rota própria, e não campos em `/status` | O estoquista lê o `/status`, e as marcações são só do admin (227) |
| D2 | 90 dias | Cobre o que ainda se corrige; buraco mais velho aparece no CMV do ciclo dele |
| D3 | Lançamento com período repetido cobre o dia | A repetição tem aviso próprio (216) |

## 8. Ajustes em outras specs

Nota já aplicada na [Sales 09](./SPEC-09-STATUS-RHYTHM-SALES.md) e na decisão 30 do acordo de vendas.

## 9. Critérios de aceite

- [x] Cancelar um lançamento do meio faz o intervalo dele aparecer; marcar ou lançar faz sumir.
- [x] Três semanas marcadas depois do último lançamento não geram atraso.
- [x] No máximo quatro consultas, com qualquer número de lançamentos.
- [x] Suíte inteira verde com `TEST_DB=local`. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

Relógio fixo.

| # | Caso | Esperado |
|---|------|----------|
| 01 | Semanas 1 e 3 lançadas | Um intervalo de 7 dias |
| 02 | Dois buracos | Dois, o mais novo primeiro; `total_days` |
| 03 | Buraco com parte marcada | Só o que sobra, dividido |
| 04 | Sem lançamento | `since` nulo, lista vazia |
| 05 | Buraco de 100 dias atrás e outro que atravessa o limite | Fora; cortado em `since` |
| 06 | Último lançamento até anteontem | Ontem não falta |
| 07 | Lançamento até hoje | Hoje nunca falta |
| 08 | Cancelar o lançamento do meio | O intervalo aparece |
| 09 | Atraso com 3 dias marcados logo depois do último; e com um dia aberto antes deles | Desconta; não desconta |
| 10 | `days_behind` nunca negativo | 0 |
| 11 | Lançamentos e marcas da empresa B | Não mudam a A |
| 12 | Estoquista e cozinheiro em `/missing-days`; estoquista em `/status` | `403`; `200` sem lista de dias |
| 13 | Marcar enquanto outra sessão confirma | Leitura coerente com o que foi gravado |
