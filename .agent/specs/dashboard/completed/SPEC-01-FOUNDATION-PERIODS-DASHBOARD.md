# Dashboard 01 — Fundação do módulo e período (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Stock-Count 70](../../stock-count/completed/SPEC-70-CLOSINGS-READ-STOCK-COUNT.md) |
| Bloqueia     | Dashboard 02 a 06 |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §2, §5, §6 e §7; [visão](../../../docs/dashboard/VISAO-DE-NEGOCIO.md) §2 e decisões 2 a 4, 9 e 14; Figma telas 2, 3, 7 a 10-2 e 14 |

---

## 1. Objetivo

Criar o módulo `dashboard`, só de leitura, e a regra que todas as rotas usam: transformar a escolha do dono ("novembro", "últimos 3 ciclos", "ciclo em aberto") numa lista de ciclos completos, dizendo o que ficou de fora e por quê.

## 2. Escopo

**Dentro do escopo:** o módulo, os parâmetros de período, `GET /periods` e a linha do tempo.
**Fora do escopo:** qualquer valor em R$ (Dashboard 02 em diante); textos prontos: a API manda datas e contagens, e a tela escreve a frase.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/__init__.py`, `README.md` | criar | Pacote e índice |
| `backend/src/modules/dashboard/router.py` | criar | Prefixo `/api/v1/dashboard`; `GET /periods` |
| `backend/src/modules/dashboard/errors.py`, `constants.py` | criar | §4.3; limites da §6.5 |
| `backend/src/modules/dashboard/schemas/{__init__,common,periods}.py` | criar | §5 |
| `backend/src/modules/dashboard/services/{__init__,clock,timeline,periods}.py` | criar | §6 |
| `backend/src/main.py` | alterar | Registra o router; `/api/v1/dashboard` em `NO_STORE_PREFIXES` |
| `.agent/rules/backend-architecture.md` | alterar | §4: `dashboard` lê `auth`, `inventory`, `recipes`, `production`, `sales` e `stock_count`; ninguém importa o `dashboard`, que não tem `public.py` nem `database/` |
| `.agent/CODEMAP.md` | alterar | Backend do módulo e a linha de dependências |
| `backend/tests/test_architecture.py` | alterar | Caso 24 |
| `backend/tests/modules/dashboard/{__init__,conftest}.py`, `test_timeline.py`, `test_dashboard_periods_api.py` | criar | §10 |

## 4. Contrato da API

### 4.1. Acesso

Só o admin (`AdminContext`): `403 FORBIDDEN_ROLE` para estoquista e cozinheiro, `401` sem sessão. A empresa vem do contexto. Vale para todas as rotas do módulo.

### 4.2. Parâmetros de período

Iguais em **todas** as rotas do módulo (`PeriodQuery`, `extra="forbid"`):

| Parâmetro | Quando |
|-----------|--------|
| `period` | `last_cycle`, `last_3_cycles`, `custom`, `month`, `last_3_months`, `year` ou `open`. Sem ele: `last_cycle` se houver ciclo completo, senão `open` |
| `first_count_id`, `last_count_id` | Obrigatórios em `custom` |
| `month` | Obrigatório em `month`: `2026-11` |
| `year` | Obrigatório em `year`: `2026` |

### 4.3. `GET /dashboard/periods` → `200 SuccessResponse[PeriodsOut]`

Traz as opções do campo e o período escolhido já resolvido (`selected`). É a única rota que diz o nome, as datas e os avisos do período; as páginas "Ver todos" também a chamam.

| Erro | Código | Quando |
|------|--------|--------|
| `422` | `PERIOD_INVALID` (com `field`) | Falta o parâmetro do período; `custom` com a primeira contagem igual ou posterior à última, ou com uma contagem incompleta. "Escolha um período válido." |
| `404` | `PERIOD_COUNT_NOT_FOUND` | Contagem desconhecida, parcial ou de outra empresa. "Contagem não encontrada." |
| `422` | `VALIDATION_ERROR` | Formato errado ou parâmetro desconhecido |

Período sem ciclo completo **não é erro**: responde `200` com `stage = "empty"`.

## 5. Schemas

```python
class PeriodStage(StrEnum):
    CLOSED = "closed"  # at least one complete cycle
    EMPTY = "empty"  # the choice has no complete cycle ("Nenhum ciclo completo em outubro.")
    OPEN = "open"  # since the last complete count until today
    FIRST_COUNT = "first_count"  # open, and the company has a single complete count
    NO_COUNT = "no_count"  # no complete count: since the start of the use until today


class CountRefOut(BaseModel):
    id: uuid.UUID
    code: str
    day: date


class IncompleteCountOut(CountRefOut):
    missing_items: int


class ExcludedRunOut(BaseModel):
    """Consecutive cycles left out of every number: the two around a count with items not measured."""

    cycles: int
    start_day: date
    end_day: date
    counts: list[IncompleteCountOut]


class PeriodOut(BaseModel):
    period: PeriodKind
    stage: PeriodStage
    first_month: str | None  # "2026-09"; month kinds only
    last_month: str | None  # equal to first_month in "month"
    year: int | None
    start_day: date | None  # of the first count; None in no_count and empty
    end_day: date | None  # of the last count, or today when open; None in empty
    cycles: int
    first_count: CountRefOut | None
    last_count: CountRefOut | None  # the one of "Estoque contado"
    excluded: list[ExcludedRunOut]


class CyclesOptionOut(BaseModel):
    cycles: int  # 1 to 3
    start_day: date
    end_day: date


class MonthOptionOut(BaseModel):
    month: str
    cycles: int
    excluded_cycles: int


class MonthsRangeOut(BaseModel):
    first_month: str
    last_month: str
    cycles: int


class YearOptionOut(BaseModel):
    year: int
    cycles: int


class CountOptionOut(CountRefOut):
    complete: bool
    closes_cycle: bool  # the cycle that ends in it is complete: the screen counts the cycles of "Personalizado"


class PeriodsOut(BaseModel):
    selected: PeriodOut
    last_cycle: CyclesOptionOut | None
    last_3_cycles: CyclesOptionOut | None
    months: list[MonthOptionOut]  # with some cycle, newest first
    last_3_months: MonthsRangeOut | None
    years: list[YearOptionOut]  # newest first
    open_since: date | None  # day of the last complete count
    counts: list[CountOptionOut]  # newest first
```

## 6. Especificação técnica

### 6.1. A linha do tempo (`timeline.py`, pura)

`build_timeline(closings, now) -> Timeline`: um `TimelineCycle` entre cada par de contagens completas seguidas, com `index` (posição do corte final, que é o número do segmento nas leituras por data), `closed` (as duas pontas completas), `days` e `month`.

`Timeline.breaks` = os cortes de todas as contagens, na ordem, mais `now`. É a lista que as leituras de compras, perdas e preparos recebem, sempre a mesma: o ciclo `k` é o segmento `k`, e o ciclo em aberto é a soma dos segmentos depois da última contagem **completa**.

### 6.2. O mês do ciclo

O mês com mais dias; no empate, o mês em que termina. Contam os dias do seguinte à contagem inicial até o da final.

| Ciclo | Dias | Mês |
|-------|------|-----|
| 26/10 a 09/11 | 5 e 9 | Novembro |
| 09/11 a 03/12 | 21 e 3 | Novembro |
| 24/10 a 07/11 | 7 e 7 | Novembro (empate) |

### 6.3. Que ciclos entram

`select_period(timeline, query) -> Selection`, com os ciclos completos do período (`cycles`), os incompletos do intervalo (`excluded`) e o intervalo anterior (`previous`, §6.4).

| Período | Ciclos completos | Incompletos avisados |
|---------|------------------|----------------------|
| `last_cycle`, `last_3_cycles` | Os 1 ou 3 mais novos (menos, se não houver) | Do começo do primeiro escolhido até a contagem mais nova: o dono entende por que o mais novo não está ali |
| `custom` | Entre as duas contagens | Entre as duas contagens |
| `month` | Do mês | Do mês |
| `last_3_months` | Do último mês com ciclo completo e dos 2 meses anteriores do calendário | Dos mesmos meses |
| `year` | Dos meses do ano | Dos mesmos meses |
| `open` | Nenhum | Depois da última contagem completa |

- Os incompletos seguidos formam um `ExcludedRunOut`, com as contagens incompletas do trecho.
- `last_cycle` ou `last_3_cycles` pedido na URL sem nenhum ciclo completo: `empty`. Só o padrão, sem parâmetro, cai em `open`.
- Sem contagem completa, `open` responde `no_count`.

### 6.4. O período anterior

Usado por "Resultado por ciclo" (Dashboard 02) e "Preço dos insumos" (Dashboard 05).

| Período | Anterior |
|---------|----------|
| N ciclos (`last_*` e `custom`) | Os N ciclos completos anteriores ao primeiro escolhido (menos, se não houver) |
| `month`, `last_3_months`, `year` | O mês, os 3 meses ou o ano imediatamente antes |
| `open` | O último ciclo completo |

`Selection.previous_is_whole`: verdadeiro quando o anterior tem a mesma duração (N ciclos imediatamente antes; ou todos os meses com ciclo completo) e nenhum ciclo incompleto. É a regra do Figma para o anterior entrar em "Como evoluiu". Nos preços, o anterior vale mesmo quando não é inteiro.

### 6.5. Limites

`counts`: as 200 mais novas. `months`: os 60 mais novos. `years`: todos. São opções de um campo de seleção (`api-contract` §4.7).

### 6.6. Relógio

`clock.now_utc()` é o único relógio do módulo, e o dia é `operational_day` da Contagem. Os testes trocam `clock.now_utc`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O período resolvido vem de uma rota só | As respostas paginadas não têm onde levar o período, e uma regra em um lugar só não diverge |
| D2 | Período vazio é `200` | "Mês sem ciclo" é uma situação da tela, não um erro |
| D3 | `first_count` só com **uma** contagem completa na história | Com duas separadas por uma incompleta também não há ciclo, mas "Esta é a sua primeira contagem completa" seria falso |
| D4 | Contagens completas de toda a empresa, sem teto de 366 dias | O teto da rota da Contagem é da tela dela. O "Ano" passa por ciclos que começam no ano anterior |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Casos da §10 e `test_architecture.py` verdes (só estes; a suíte completa roda no fim do lote).
- [x] `backend/src/modules/dashboard` não tem `database/`, `commit`, `select` nem import de outro módulo abaixo de `public`.
- [x] `GET /periods` faz o mesmo número de consultas com 2 e com 40 contagens.
- [x] `python3 .agent/tools/check_harness.py` sem achados.

## 10. Casos de teste

`test_timeline.py` (puros):

| # | Caso | Esperado |
|---|------|----------|
| 1 | Os três ciclos da §6.2 | Os meses da tabela |
| 2 | Ciclo de 31/12 a 14/01 | Janeiro do ano seguinte |
| 3 | Contagem incompleta no meio de quatro | Dois ciclos fora, num trecho; um completo |
| 4 | Duas incompletas seguidas; duas separadas por ciclos completos | Um trecho com 3 ciclos e 2 contagens; dois trechos |
| 5 | Último ciclo com a contagem mais nova incompleta | O completo mais novo, e o trecho avisado |
| 6 | Últimos 3 com só 2 completos | 2 ciclos |
| 7 | Novembro da especificação | 2 ciclos, 26/10 a 03/12 |
| 8 | Últimos 3 meses quando o mês atual não tem ciclo | Termina no último mês com ciclo |
| 9 | Ano com 11 meses | Todos os ciclos do ano; anterior, o ano de antes |
| 10 | Personalizado passando por uma incompleta | Os completos; o trecho avisado |
| 11 | Anterior: mês inteiro; mês sem ciclo; mês com incompleto | `previous_is_whole` verdadeiro; vazio; falso |
| 12 | Anterior de 3 ciclos com só 2 antes | 2 ciclos, `previous_is_whole` falso |
| 13 | Segmentos do ciclo em aberto depois de uma incompleta | Os dois últimos segmentos |

`test_dashboard_periods_api.py`:

| # | Caso | Esperado |
|---|------|----------|
| 14 | Sem parâmetro, com ciclos | `last_cycle`, `closed`, datas e contagens certas |
| 15 | Sem parâmetro, com uma completa; com duas e uma incompleta entre elas; sem nenhuma | `first_count`; `open`; `no_count` com `start_day` nulo |
| 16 | `month=2026-10` sem ciclo | `200`, `empty` |
| 17 | `month` sem `month`; `year` sem `year`; `custom` com um só | `422 PERIOD_INVALID` com o campo |
| 18 | `custom` invertido; com uma incompleta | `422 PERIOD_INVALID` |
| 19 | `custom` com contagem parcial, desconhecida e da empresa B | `404 PERIOD_COUNT_NOT_FOUND` nos três |
| 20 | `month=2026-13`, `period=foo`, parâmetro a mais | `422 VALIDATION_ERROR` |
| 21 | Lista de contagens | Mais nova primeiro, com `complete` e `closes_cycle` |
| 22 | Contagem tardia completa o ciclo | O ciclo entra sem mais nada mudar |
| 23 | Estoquista, cozinheiro e sem sessão | `403`, `403`, `401` |
| 24 | `test_architecture.py`: algum módulo importa `dashboard` | Nenhum |
| 25 | Cabeçalho | `Cache-Control: no-store` |
