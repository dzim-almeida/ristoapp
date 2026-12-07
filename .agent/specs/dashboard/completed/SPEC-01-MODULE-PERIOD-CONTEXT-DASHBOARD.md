# Dashboard 01 — Módulo, período, comparação e `GET /dashboard/context`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 29 (`get_recent_counts` com `closing_day`, `get_period_cmv`, `operational_day`, `keep_last_cut_per_day` e constantes), Sales 22 (`get_sales_status`); ambas na `feat/count-and-label`, que entra na `develop` (acordo, decisão 38) |
| Bloqueia     | Dashboard 02 a 06, Dashboard 07 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 2, 4, 6, 29, 31, 37, 40, 42, 48 e 52; §4 (rotas e erros) |

> **Revisão 1 (2026-12-05) — decisão 76 do acordo do dashboard:** a espera pela `feat/count-and-label` na `develop` deixou de valer. A `feat/dashboard` recebeu a `feat/count-and-label` (merges `fb44024` e `a162bcc`) e a série é implementada sobre ela: o código a conferir é o da `feat/dashboard`, não mais o de `origin/feat/count-and-label`.

> **Revisão 2 (2026-12-05) — implementação:** (1) a spec foi movida direto do backlog para `completed/`, sem passar por `active/`: esquecimento da sessão, sem efeito no código. (2) O `router.py` usa o prefixo inteiro (`/api/v1/dashboard`), como os outros módulos, e aplica o `admin_dependency` a todas as rotas. (3) Sem `tests/modules/dashboard/__init__.py` (as pastas de teste do projeto não têm), e os testes se chamam `test_dashboard_period.py` e `test_dashboard_context.py` (nomes únicos na suíte). (4) `load_period` devolve `LoadedPeriod` (período, agora, hoje, contagens e dias de corte), no lugar da tupla. (5) O `today` do caso 36 é coberto no teste puro (`period_instants`) e na rota. (6) `COMPARISON_MIN_YEAR` em `constants.py`. (7) Fora da lista: `.agent/docs/dashboard/CHANGELOG.md` (criado) e o P10 do acordo (§8).

> Os arquivos de outros módulos foram conferidos em `origin/feat/count-and-label` (2026-12-03). O módulo `dashboard` **não existe** ainda e **não tem tabela**: só lê.

---

## 1. Objetivo

Criar o módulo `dashboard`, só leitura e só do admin, e a primeira rota dele: `GET /dashboard/context`. É ela que o cabeçalho do painel chama. Responde: qual é o período que o painel mostra (o seletor da decisão 31 resolvido em dias), contra qual período ele compara (decisões 4 e 52), qual é o selo de precisão do CMV (decisões 6 e 40), se o restaurante usa vendas (decisão 42) e em que pé está a contagem (primeira contagem completa, decisão 6). As cinco rotas de seção (Dashboard 02 a 06) recebem o **mesmo** período e usam o resolvedor desta spec, para todos os cards falarem do mesmo intervalo.

## 2. Escopo

**Dentro do escopo**
- Esqueleto do módulo `dashboard` (§3), registro do roteador e do prefixo sem cache.
- Dependência de papel admin e o erro `DASHBOARD_PERIOD_INVALID` (§4 e §7).
- Resolvedor de período e de comparação, **puro** e reaproveitado pelas seis rotas (§6.1 e §6.2).
- `GET /dashboard/context` (§5 e §6.3).

**Fora do escopo**
- Os números dos cards (Dashboard 02 a 06).
- Rótulo textual do período ("23/11 a 29/11"): o frontend formata as datas (D3).
- Navegar entre períodos (anterior e próximo): o frontend manda a âncora do período vizinho (D2).
- Qualquer escrita, tabela ou migração.
- Cache (decisão 37: `no-store`).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/__init__.py` | criar | Vazio |
| `backend/src/modules/dashboard/public.py` | criar | `__all__: list[str] = []` (nenhum módulo consome o painel) |
| `backend/src/modules/dashboard/constants.py` | criar | `COUNT_CUTS_LOOKUP = 50` e `COMPARISON_MAX_DAYS = 366` |
| `backend/src/modules/dashboard/dependencies.py` | criar | `AdminContext` e `admin_dependency` (§7, D1) |
| `backend/src/modules/dashboard/errors.py` | criar | `period_invalid(field)` (§4) |
| `backend/src/modules/dashboard/schemas/period.py` | criar | `PeriodMode`, `PeriodQuery`, `PeriodOut` com `start_at` e `end_at` (§5) |
| `backend/src/modules/dashboard/schemas/context.py` | criar | `CountState`, `ContextOut` (§5) |
| `backend/src/modules/dashboard/services/instants.py` | criar | `period_instants(span)` → `(start_at, end_at)`, usado também pelas outras rotas |
| `backend/src/modules/dashboard/services/period.py` | criar | `ResolvedPeriod` e `resolve_period` (§6.1, §6.2) |
| `backend/src/modules/dashboard/services/context.py` | criar | `get_context` (§6.3) |
| `backend/src/modules/dashboard/services/reads.py` | criar | `load_period(session, ctx, query)`: lê os cortes e resolve o período; reaproveitado por Dashboard 02 a 06 (§6.3) |
| `backend/src/modules/dashboard/routers/context.py` | criar | `GET /dashboard/context` |
| `backend/src/modules/dashboard/router.py` | criar | `APIRouter(prefix="/dashboard", tags=["dashboard"])` que inclui os roteadores de `routers/` |
| `backend/src/modules/dashboard/routers/__init__.py` | criar | Vazio |
| `backend/src/modules/dashboard/README.md` | criar | Índice do primeiro nível (§5 do AGENT.md) |
| `backend/src/main.py` | alterar | `app.include_router(dashboard_router)` e `"/api/v1/dashboard"` em `NO_STORE_PREFIXES` |
| `backend/tests/modules/dashboard/__init__.py`, `conftest.py` | criar | Fixtures: empresa A e B, admin, estoquista e cozinheiro, contagens completas em datas fixas |
| `backend/tests/modules/dashboard/test_period.py` | criar | Casos 1 a 22 (§10) |
| `backend/tests/modules/dashboard/test_context.py` | criar | Casos 23 a 34 e 36 (§10) |
| `.agent/CODEMAP.md`, `.agent/AGENT.md` §1 | alterar | A linha do `dashboard` ganha o caminho do backend e a situação |

Conferido no código (2026-12-03):
- `tests/test_architecture.py` percorre `src/modules/*` sozinho (`MODULES`): o módulo novo entra nos testes de fronteira (só `public.py` dos outros) sem editar o teste.
- `main.py` registra os roteadores e tem `NO_STORE_PREFIXES` (tupla de prefixos `/api/v1/...`); o prefixo do painel entra nela.
- `auth/public` expõe `CompanyRole`, `SecurityContext` e `require_roles`; `require_roles` recusa com `403 FORBIDDEN_ROLE`.
- O CMV do `stock_count` trabalha em **dias operacionais** (virada às 4 h, `America/Sao_Paulo`), com ponta inicial e final **incluídas**, no máximo 366 dias e sem terminar depois de hoje (`CMV_PERIOD_INVALID`); duas contagens completas no mesmo dia operacional valem uma, a última (D2 da Stock-Count 23).
- Nenhum módulo tem hoje um recurso "sem tabela": o `dashboard` não tem `database/`, e isso é novo no projeto. O README do módulo diz isso.

## 4. Contrato da API

Prefixo `/api/v1/dashboard`, `GET`, só admin, `Cache-Control: no-store` (decisão 37).

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/context` | `admin` | `200` com `SuccessResponse[ContextOut]` |

**Query do período** (a mesma nas seis rotas):

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `mode` | enum | `last_interval` (padrão), `day`, `week`, `fortnight`, `month`, `custom` |
| `anchor` | data | Qualquer dia **dentro** do período, nos modos `day`, `week`, `fortnight` e `month`. Sem ele, vale hoje. Ignorado nos outros modos |
| `start`, `end` | data | Só em `custom`: ambos obrigatórios, ponta inicial e final **incluídas**. Ignorados nos outros modos |

Campo desconhecido na query: `422 VALIDATION_ERROR` (`extra="forbid"`).

**Erros**

| Código | Status | Quando | Campo |
|--------|--------|--------|-------|
| `FORBIDDEN_ROLE` | `403` | Estoquista e cozinheiro (e qualquer papel que não seja admin) | — |
| `DASHBOARD_PERIOD_INVALID` | `422` | `custom` sem `start` ou sem `end`; `start` depois de `end`; período de mais de 366 dias; `end` depois de hoje; `anchor` depois de hoje | `start`, `end` ou `anchor` |

Mensagem: "Escolha um período de até 366 dias, que não termine depois de hoje." (mesmo texto do `CMV_PERIOD_INVALID`). Sem contagem, sem venda ou sem dado **não é erro**: a rota responde `200` com o estado vazio (§6.3).

## 5. Schemas

```python
class PeriodMode(StrEnum):
    LAST_INTERVAL = "last_interval"
    DAY = "day"
    WEEK = "week"
    FORTNIGHT = "fortnight"
    MONTH = "month"
    CUSTOM = "custom"

class PeriodQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: PeriodMode = PeriodMode.LAST_INTERVAL
    anchor: date | None = None
    start: date | None = None
    end: date | None = None

class PeriodOut(BaseModel):
    start: date           # operational day, included
    end: date             # operational day, included, never after today
    days: int
    is_partial: bool      # the calendar period (week, fortnight, month) is still open: end is today
    start_at: datetime    # UTC instant: `start` at 4 a.m. local; the shortcuts to other screens use [start_at, end_at)
    end_at: datetime      # UTC instant, excluded: the day after `end` at 4 a.m. local

class CountState(StrEnum):
    NONE = "none"          # no complete count validated
    SINGLE = "single"      # one cut day only: wait for the next complete count (decision 6)
    INTERVAL = "interval"  # at least two cut days: there is a closed interval

class ContextOut(BaseModel):
    generated_at: datetime            # the server clock, UTC
    today: date                       # the operational day of generated_at
    requested_mode: PeriodMode
    mode: PeriodMode                  # the one applied
    fell_back: bool                   # last_interval asked, there is no usable interval: week applied
    period: PeriodOut
    comparison: PeriodOut | None
    seal: CmvSeal | None              # exact | prorated | estimated; None: no day with a CMV
    count_state: CountState
    awaiting_day: date | None         # last_interval asked with one cut day only: the day it closes (state E2)
    last_complete_count_at: datetime | None   # the cut of the last complete count, not reversed
    uses_sales: bool                  # at least one valid posting, any date (decision 42)
```

## 6. Especificação técnica

### 6.1. Resolver o período (`resolve_period`, função pura)

```python
@dataclass(frozen=True, slots=True)
class Span:
    start: date          # included
    end: date            # included
    is_partial: bool

    @property
    def days(self) -> int: ...

@dataclass(frozen=True, slots=True)
class ResolvedPeriod:
    requested_mode: PeriodMode
    mode: PeriodMode
    fell_back: bool
    period: Span
    comparison: Span | None
    awaiting_day: date | None  # the only cut day, when last_interval was asked

def resolve_period(query: PeriodQuery, *, today: date, cut_days: Sequence[date]) -> ResolvedPeriod: ...
```

`today` é o dia operacional de agora (`operational_day(now)`); `cut_days` são os dias que as contagens completas fecham (decisão 63), em ordem crescente e **sem repetir** (a regra "dois cortes no mesmo dia valem um" já aplicada, §6.3). A função não lê banco nem relógio.

| Modo | Período | É parcial quando |
|------|---------|------------------|
| `last_interval` | `[cut_days[-2] + 1 dia, cut_days[-1]]`, o último intervalo entre duas contagens completas (decisão 2), a mesma janela que `CmvWindowOut` calcula | Nunca |
| `day` | `[anchor, anchor]` | Nunca |
| `week` | Segunda a domingo que contém `anchor`, com o fim cortado em `today` | O domingo é depois de `today` |
| `fortnight` | Dia 1 a 15 ou dia 16 ao último dia do mês que contém `anchor`, cortado em `today` | O último dia é depois de `today` |
| `month` | Mês civil que contém `anchor`, cortado em `today` | O último dia é depois de `today` |
| `custom` | `[start, end]` | Nunca |

`anchor` ausente vale `today`. Cálculo de calendário é do backend (D2): o frontend só manda o modo e uma âncora, e navega para o período vizinho mandando a âncora dele.

`PeriodOut.start_at` e `end_at` são os instantes do dia operacional (início de `start` às 4 h locais e início de `end + 1` às 4 h locais, em UTC): é o intervalo `[start_at, end_at)` que os atalhos mandam para Movimentações, Perdas declaradas e Produções, para a lista abrir com **exatamente** a população do card (decisão 11 do acordo). Um período em andamento tem `end_at` no futuro; a lista não perde nada por isso.

**Recuo de `last_interval`.** Com menos de dois dias de corte, ou quando o intervalo teria mais de 366 dias, o painel abre na **semana atual** (decisão 52): `mode = week`, `fell_back = true`, `requested_mode = last_interval`. O recuo só vale para `last_interval`; outro modo nunca recua.

**Primeira contagem** (acordo, decisão 70; frame E2). `last_interval` com **um** dia de corte: além do recuo acima, `awaiting_day = cut_days[0]`. O topo e a visão financeira mostram o estado de espera (Dashboard 02 §6.5 e 07); as outras seções seguem a semana do recuo. Nos demais casos, `awaiting_day` é `None`.

**Validação** (erro `DASHBOARD_PERIOD_INVALID`, campo entre parênteses): `custom` sem `start` (`start`) ou sem `end` (`end`); `start > end` (`start`); mais de 366 dias (`end`); `end > today` (`end`); `anchor > today` (`anchor`). `day` com `anchor` de hoje é válido (dia operacional em andamento).

### 6.2. Comparar (decisões 4, 52 e 71)

| Modo | Período de comparação |
|------|-----------------------|
| `last_interval` | A janela fechada anterior: `[cut_days[-3] + 1 dia, cut_days[-2]]`. Sem terceiro corte, `None` |
| Período **em andamento** (`week`, `fortnight` ou `month` com `is_partial`, inclusive o recuo para a semana) | Os **mesmos primeiros N dias** do período civil anterior, com `N = period.days`: segunda em diante da semana anterior; dia 1 ou 16 em diante da quinzena anterior; dia 1 em diante do mês anterior. O fim nunca passa do fim daquele período (fevereiro, quinzena de 13 a 16 dias). Sempre existe (acordo, decisão 71) |
| Qualquer outro | O período de **mesmo tamanho imediatamente antes**: `[start − N dias, start − 1 dia]`, com `N = period.days`. Sempre existe |

A comparação nunca é `partial`. Se o período de comparação teria mais de 366 dias ou começaria antes do ano 2000, é `None` (rede de segurança; o período já tem no máximo 366 dias e não acontece em uso normal). **Se há dado ou não** no período anterior é decisão de cada seção (Dashboard 02 a 06): o contexto só diz qual é o intervalo.

### 6.3. `get_context` e `load_period`

```python
async def load_period(session, ctx: SecurityContext, query: PeriodQuery) -> tuple[ResolvedPeriod, date, list[CountRef]]: ...
async def get_context(session, ctx: SecurityContext, query: PeriodQuery) -> ContextOut: ...
```

`load_period` (reaproveitado por Dashboard 02 a 06):
1. `now = datetime.now(UTC)` e `today = operational_day(now)` (do `stock_count.public`).
2. `counts = get_recent_counts(session, ctx, limit=COUNT_CUTS_LOOKUP, complete_only=True)`: contagens completas, validadas e não estornadas, da mais nova para a mais antiga.
3. `cut_days`: `closing_day` de cada corte que `keep_last_cut_per_day(counts)` mantém (decisão 63; dois cortes que fecham o mesmo dia valem um), em ordem crescente. Só os três últimos dias importam; 50 contagens cobrem com folga.
4. `resolve_period(query, today=today, cut_days=cut_days)`.

`get_context` soma ao resultado de `load_period`:
- `seal`: `get_period_cmv(session, ctx, CmvQuery(start=period.start, end=period.end)).seal` (o valor `None` quando nenhum dia tem CMV). É a mesma conta do card "CMV do período" (Dashboard 02), então o selo do cabeçalho e o do card não divergem. A rota paga uma leitura do CMV; é aceito (D5).
- `count_state`: `NONE` sem contagem completa; `SINGLE` com uma contagem (ou várias no mesmo dia); `INTERVAL` com dois dias de corte ou mais. **Independe** do modo escolhido e do recuo.
- `last_complete_count_at`: o `cut_at` da primeira de `counts`, ou `None`.
- `uses_sales`: `get_sales_status(session, ctx).posted_until is not None` (Sales 22, D1: já lançou venda = ao menos um lançamento confirmado e não estornado, de qualquer data).
- `today`, `generated_at` e os modos.

Não commita (só leitura). Todas as leituras isolam por `ctx.company_id`; nenhuma consulta recebe empresa do cliente.

### 6.4. Roteador

```python
@router.get("/context", response_model=SuccessResponse[ContextOut])
async def read_context(ctx: AdminContext, query: Annotated[PeriodQuery, Query()], session: SessionDep) -> SuccessResponse[ContextOut]: ...
```

Os outros cinco roteadores (`financial`, `stock`, `sales_menu`, `production_count`, `purchases_pending`) entram nas specs deles, no mesmo `router.py`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A dependência de papel é `require_roles(CompanyRole.ADMIN)` num `dependencies.py` do módulo | O `stock_count` faz igual com os papéis dele; o painel é só do admin (decisão 29) e todas as rotas usam a mesma dependência |
| D2 | O backend calcula semana, quinzena e mês; o frontend manda `mode` e `anchor` | **Diverge da §4 do acordo**, que dizia "`start` e `end` nos modos de dia que o frontend calcula". Calcular o calendário nos dois lados duplicaria a regra (como a decisão 37 da contagem evitou na prévia das rotinas), e a comparação precisa dos mesmos limites. O acordo ganha a nota no P10. Semana de segunda a domingo, quinzena 1–15 e 16–fim, como na Stock-Count 24 |
| D3 | Sem campo de rótulo | **Diverge da §4 do acordo** ("rótulo"). O texto "23/11 a 29/11" é formatação de data do frontend, que já a tem (Stock-Count 24); o backend devolve as datas |
| D4 | Período em andamento compara com os mesmos primeiros dias do período civil anterior; os fechados, com o mesmo tamanho imediatamente antes | Decisão 71: comparar segunda e terça com o fim de semana anterior engana num restaurante |
| D5 | O contexto lê o CMV só para o selo | O selo é derivado da mesma conta (dias exatos, rateados e estimados) e reimplementá-lo duplicaria a regra do `stock_count`. O custo é uma leitura a mais por abertura do painel; se pesar, a Dashboard 02 pode entregar o selo e o contexto deixar de lê-lo |
| D6 | O período do painel termina no mais tarde em hoje (dia operacional) | `get_period_cmv` recusa `end` depois de hoje (`CMV_PERIOD_INVALID`); o painel recorta e marca `is_partial` em vez de errar |
| D7 | `last_interval` com mais de 366 dias recua para a semana | O CMV recusa períodos maiores; um restaurante que contou pela última vez há mais de um ano abre numa semana útil, com `fell_back` |
| D8 | Rotas de seção repetem a query e o erro, sem passar pelo contexto | Cada seção falha sozinha (decisão 37); o frontend manda a mesma query nas seis |

## 8. Ajustes em outras specs

- Acordo, §4: a query do período usa `mode`, `anchor`, `start` e `end` (D2); sem rótulo (D3); entra como P10.
- `AGENT.md` §1, `CODEMAP.md`: a linha do `dashboard` passa a ter o caminho do backend (`backend/src/modules/dashboard`), com `Implementado` só no fim da série.
- Nenhuma nota de revisão em spec concluída.

## 9. Critérios de aceite

- [x] O módulo existe, passa nos testes de arquitetura (só `public.py` dos outros) e não tem `database/`.
- [x] Estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`; admin, `200`; sem token, `401`.
- [x] A resposta vem com `Cache-Control: no-store`.
- [x] `last_interval` devolve o último intervalo entre duas contagens completas e a janela anterior como comparação; sem dois cortes, a semana atual, com `fell_back`.
- [x] Semana, quinzena e mês seguem o calendário e cortam em hoje, com `is_partial`.
- [x] Período em andamento compara com os mesmos primeiros dias do período civil anterior; os outros modos, com o período de mesmo tamanho imediatamente antes.
- [x] O selo é o do CMV do mesmo período; período sem CMV traz `seal` nulo.
- [x] `uses_sales` é falso para quem nunca lançou venda, inclusive depois de estornar o único lançamento.
- [x] Período inválido responde `422 DASHBOARD_PERIOD_INVALID` com o campo certo.
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_period.py`** (resolvedor puro, `today` e `cut_days` fixos)

1. `last_interval` com cortes nos dias 01/11, 08/11 e 15/11: período `[09/11, 15/11]`, 7 dias, não parcial; comparação `[02/11, 08/11]`.
2. `last_interval` com dois cortes: período do intervalo e comparação `None`.
3. `last_interval` com um corte, com zero cortes e com mais de 366 dias entre os dois últimos: semana atual, `fell_back`, `mode == week`, `requested_mode == last_interval`; `awaiting_day` só com um corte, e `None` quando outro modo é pedido.
4. `day` sem `anchor`: hoje; com `anchor` no passado: esse dia; comparação é o dia anterior.
5. `week` com `anchor` numa quarta: segunda a domingo; quando o domingo é depois de hoje, `end == today` e `is_partial`.
6. `week` fechada (semana passada): sete dias, não parcial; comparação são os sete dias anteriores.
7. `fortnight` com `anchor` no dia 10: 1 a 15; no dia 16 e no dia 31: 16 ao fim do mês; fevereiro de ano comum e bissexto terminam em 28 e 29.
8. `month` do mês corrente, cortado em hoje; do mês passado, inteiro (28, 30 e 31 dias).
9. `custom` válido: o período dado; comparação com o mesmo número de dias imediatamente antes.
10. Comparação de período em andamento: hoje terça, semana de 2 dias, comparação de segunda e terça da semana anterior; quinzena e mês do mesmo jeito; mês de 30 dias parciais depois de fevereiro e segunda quinzena de 16 dias depois de uma de 15: o fim é cortado no fim do período anterior.
11. `custom` sem `start`, sem `end`, com `start > end`: `DASHBOARD_PERIOD_INVALID` com os campos `start` e `end`.
12. `custom` de 367 dias e `end` depois de hoje: `DASHBOARD_PERIOD_INVALID`; de 366 dias exatos e `end == today`: válido.
13. `anchor` depois de hoje em `day`, `week`, `fortnight` e `month`: `DASHBOARD_PERIOD_INVALID` no campo `anchor`.
14. `start` e `end` são ignorados fora de `custom`, e `anchor` é ignorado em `custom` e em `last_interval`.
15. `cut_days` usa o dia declarado: um corte de 04/11 às 7 h que fecha 03/11 vale 03/11; dois cortes que fecham o mesmo dia contam um só.
16. A virada de dia às 4 h: às 03:59 local `today` é o dia anterior; às 04:00, o dia do instante.
17. `PeriodQuery` recusa campo desconhecido e `mode` fora do enum.
18. A comparação de `last_interval` quando o terceiro corte cai no mesmo dia do segundo: não vira janela de zero dia.
19. O período nunca começa depois de `end` e `days` bate com `end − start + 1` em todos os modos.
20. A comparação nunca é parcial.
21. `week` com `anchor` num domingo: o domingo é o último dia da semana dele.
22. `month` e `fortnight` virando o ano (dezembro e janeiro) calculam a comparação sem erro.

**`tests/modules/dashboard/test_context.py`** (rota, banco de testes)

23. Admin: `200`, com `period`, `comparison`, `seal`, `count_state`, `last_complete_count_at` e `uses_sales`.
24. Estoquista e cozinheiro: `403 FORBIDDEN_ROLE`; sem token: `401`.
25. Cabeçalho `Cache-Control: no-store` na resposta.
26. Sem nenhuma contagem completa: `count_state == none`, `fell_back`, `seal` nulo, `last_complete_count_at` nulo.
27. Uma contagem completa: `count_state == single`, `last_complete_count_at` é o corte dela, `seal` nulo (decisão 6) e, no modo padrão, `awaiting_day` é o dia que ela fecha.
28. Duas contagens completas: `count_state == interval`, período é o intervalo, `seal == exact` (decisão 40: o selo "exato" é devolvido; o frontend é quem não o mostra).
29. Contagem parcial e contagem estornada **não** entram nos cortes; estornar a mais nova faz o painel voltar ao intervalo anterior.
30. Período com uma ponta dentro de um intervalo: `seal == prorated`; período depois do último corte com intervalo fechado: `seal == estimated`.
31. `uses_sales`: falso sem lançamento; verdadeiro com um lançamento confirmado de qualquer data; falso depois de estornar o único.
32. `custom` inválido: `422 DASHBOARD_PERIOD_INVALID` com `field == "start"` ou `"end"`; campo desconhecido na query: `422 VALIDATION_ERROR`.
33. Empresa B com contagens e vendas não muda nada na resposta da empresa A.
34. O número de consultas é limitado (contagens, CMV, status de vendas), sem laço por contagem.
36. `start_at` e `end_at`: para o dia 03/12 (`day`), `start_at` é 03/12 às 04:00 locais (07:00 UTC) e `end_at` 04/12 às 04:00 locais; `end_at - start_at` é de 24 h por dia do período, e o intervalo cobre o período inteiro sem sobra nem falta.

**`tests/test_architecture.py`**

35. Os testes parametrizados por módulo passam para `dashboard`: o módulo só importa `public.py` dos outros (nenhum import de `database`, `services` ou `schemas` de outro módulo).
