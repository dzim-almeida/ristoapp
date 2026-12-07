# Dashboard 01 — Módulo, ciclo e `GET /dashboard/context`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Merge da `feat/count-and-label` na `feat/dashboard` (decisões 76 e 101). Stock-Count 33 (`get_recent_cycles`, `get_closings`, `CycleSummary`, `ClosingRef`) |
| Bloqueia     | Dashboard 02, 03, 04, 05, 06 e 13; Dashboard 07 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 29, 37, 79, 80, 87, 88, 97, 100 e 112 a 124; [situação de 07/12](../../../docs/dashboard/SITUACAO-2026-12-07.md) §N (decisões 102 a 124); ADR-003 do `stock-count` §2.1 (`origin/feat/count-and-label:.agent/docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md`); frames D1, S1 a S3, S6 e S7 do Figma |

> **Revisão 3 (2026-12-07) — reescrita pelo ciclo fechado e pelo painel sem filtro de período (acordo, decisões 79 a 101; decisões 120 e 121):** era "Módulo, período, comparação e `GET /dashboard/context`", implementada em 2026-12-05. O resolvedor de período por dias (`day`, `week`, `fortnight`, `month`, `custom`), o recuo para a semana, a comparação por janela de dias, o selo do CMV, o dia declarado e o `CountState` não existem mais: a ADR-003 trocou o CMV por período pelo CMV por **ciclo fechado**, e o painel não tem filtro de período (decisão 120). Esta versão devolve os últimos ciclos fechados (o menu do filtro dos cards financeiros, decisão 121), o último fechamento (completo ou não) e a hora da leitura. Fica a casca do módulo (papel admin, `no-store`, README), que já existe no código. O texto anterior está no git: `git show 2f074a4:.agent/specs/dashboard/completed/SPEC-01-MODULE-PERIOD-CONTEXT-DASHBOARD.md`. As Revisões 1 e 2 daquela versão (decisão 76 e a implementação de 05/12) valem só para a casca.

> **Revisão 4 (2026-12-07) — leitura dos frames pela Dashboard 02 (frames D1, S3 e S7):** (1) o filtro é **por card** (o rodapé do S7 diz que escolher outro ciclo muda só aquele card): a `CycleQuery` com um `cycle` serve às maiores compras (Dashboard 06); a Dashboard 02 tem os parâmetros próprios `cmv_cycle` e `losses_cycle`. (2) O menu do S7 mostra "Último ciclo" e "revisado em 10/11" em cada item: o `CycleRef` ganha `revised_at`. (3) O texto de "Sem comparação" depende do motivo: o `SelectedCycle` ganha `no_previous`.

> **Revisão 5 (2026-12-07) — implementação (B4 do roteiro):** (1) o código de 05/12 do módulo (`period.py`, `instants.py`, `schemas/period.py`, `context` por período) e os testes dele já tinham saído no merge da CAL, porque dependiam do contrato antigo do `stock_count`; esta spec criou `schemas/cycle.py`, `services/cycles.py` e reescreveu `reads`, `context`, `errors`, `constants` e o roteador, com testes novos do zero. (2) **Caso 24:** a contagem de consultas compara a rota com as duas leituras do contrato (`get_recent_cycles` com limite 9 e `get_closings` com limite 1), e aceita no máximo 3 a mais (token, usuário e empresa da requisição): o `stock_count` faz consultas por ciclo ao marcar as revisões (`_changed_revisions`), e isso é dele, não do painel. (3) **Caso 21** confere só a aritmética das bordas de `from_at` e `to_at` (`from_at > start`, `from_at <= end < to_at`), sem lançamento no livro: a inclusão por data é do `inventory` (Inventory 46, fora do caminho). (4) `CycleQuery` existe e é testada, mas nenhuma rota a usa ainda (a Dashboard 06 e as seguintes a usam); o contexto não tem query.

> **Fatos conferidos** em `origin/feat/count-and-label` (`f1a1ef9`, 2026-12-07), pela [Stock-Count 33](../../stock-count/completed/SPEC-33-DASHBOARD-CYCLES-CONTRACT-STOCK-COUNT.md): `stock_count/public.py` é vazio hoje; a Stock-Count 33 o preenche. O módulo `dashboard` **não tem tabela**: só lê.

---

## 1. Objetivo

Dar ao painel o que todo o cabeçalho e todas as seções precisam saber antes de desenhar:

1. **Quais são os últimos ciclos fechados** (até 8), do mais novo para o mais antigo: é o menu do filtro dos cards financeiros (decisão 121) e a lista de onde todas as seções tiram "o último ciclo" (decisão 112).
2. **Qual foi o último fechamento**, completo ou não, estornado ou não: é o que o estado "ciclo sem fechamento completo" (decisão 88; frame S3) e o "Sem dados" (frame S2) leem.
3. **A hora da leitura**, para o selo "Hoje · {data e hora}" (decisão 95).

E dar às seis rotas de seção um jeito único de **escolher o ciclo** (`CycleQuery` e `pick_cycle`, §6.2), para os cards falarem do mesmo ciclo e a comparação seguir a mesma regra em toda parte (decisão 87).

## 2. Escopo

**Dentro do escopo**
- Casca do módulo (§3): já existe; esta spec a conserva e troca o que dependia de período por dias.
- `GET /dashboard/context` (§4 e §6.3).
- `CycleQuery`, `CycleRef`, `load_cycles` e `pick_cycle`, reaproveitados por Dashboard 02 a 06 e 13 (§5 e §6).
- O erro `DASHBOARD_CYCLE_NOT_FOUND` no lugar do `DASHBOARD_PERIOD_INVALID` (§4).

**Fora do escopo**
- Os números dos cards (Dashboard 02 a 06 e 13).
- O CMV, as compras separadas dos saldos e as revisões de cada ciclo: vêm no `CycleSummary` da Stock-Count 33 e entram na Dashboard 02.
- Qualquer filtro de período, calendário ou "Personalizado" (decisões 79 e 120).
- Ciclo em aberto como bloco próprio: o `latest_closing.cut_at` já diz onde ele começa (decisão 96). Se o bloco for desenhado, é spec das seções (P1, §11).
- O selo do CMV (Exato, Rateado, Estimado), o dia declarado e o `uses_sales`: saem (decisões 80 a 82 e 93).
- Rótulo textual do ciclo ("23/11 a 29/11"): o frontend formata as datas (D3).
- Qualquer escrita, tabela ou migração; cache (decisão 37: `no-store`).

## 3. Arquivos afetados

Estado em `backend/src/modules/dashboard/` na `feat/dashboard` (conferido em 2026-12-07).

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/period.py` | **remover** | `PeriodMode`, `PeriodQuery`, `PeriodOut` |
| `schemas/cycle.py` | criar | `CycleQuery`, `CycleRef` (§5) |
| `schemas/context.py` | alterar | `ContextOut` e `ClosingOut` novos; sai `CountState` (§5) |
| `services/period.py` | **remover** | Resolvedor de período e comparação |
| `services/instants.py` | **remover** | Instantes de um período de dias |
| `services/cycles.py` | criar | `SelectedCycle` e `pick_cycle`, funções puras (§6.2) |
| `services/reads.py` | alterar | `load_cycles` no lugar de `load_period` (§6.1) |
| `services/context.py` | alterar | `get_context` (§6.3) |
| `routers/context.py` | alterar | Sem query (§6.4) |
| `errors.py` | alterar | `cycle_not_found` no lugar de `period_invalid` |
| `constants.py` | alterar | `SELECTOR_CYCLES = 8` e `CYCLES_LOOKUP = 9`; saem as três constantes de período |
| `README.md` | alterar | Primeiro nível novo: `cycle`, `reads`, `cycles`; texto do propósito sem "período em dias" (`AGENT.md` §5) |
| `dependencies.py`, `router.py`, `public.py`, `__init__.py`, `routers/__init__.py` | não mudam | Papel admin, roteador e contrato vazio |
| `backend/src/main.py` | não muda | Roteador e `NO_STORE_PREFIXES` já estão registrados |
| `backend/tests/modules/dashboard/test_dashboard_period.py` | **remover** | Os 22 casos do resolvedor deixam de existir |
| `backend/tests/modules/dashboard/test_dashboard_cycles.py` | criar | `pick_cycle` e `CycleQuery` (casos 1 a 11, §10) |
| `backend/tests/modules/dashboard/test_dashboard_context.py` | alterar | Reescrever (casos 12 a 24, §10) |
| `backend/tests/modules/dashboard/conftest.py` | alterar | Fixtures: fechamentos completos, incompletos e estornados em instantes fixos, no lugar das contagens por dia |
| `backend/tests/test_architecture.py` | não muda | `MODULES` já percorre `src/modules/*` |

Conferido no código (2026-12-07): `grep -rn "dashboard.services.period\|dashboard.services.instants\|dashboard.schemas.period\|load_period\|period_invalid" backend/src backend/tests` só acha os arquivos acima. Nenhuma outra rota do `dashboard` existe ainda.

## 4. Contrato da API

Prefixo `/api/v1/dashboard`, `GET`, só admin, `Cache-Control: no-store` (decisão 37).

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/context` | `admin` | `200` com `SuccessResponse[ContextOut]`. Sem parâmetro |

**Query do ciclo** (`CycleQuery`, na rota das maiores compras, Dashboard 06; a Dashboard 02 tem dois parâmetros próprios, `cmv_cycle` e `losses_cycle`; as outras seções seguem o último ciclo, decisão 121):

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `cycle` | uuid | O `execution_id` do **fechamento que termina** o ciclo (decisão 97), igual ao `CycleRef.execution_id`. Sem ele, vale o ciclo mais novo |

Campo desconhecido na query: `422 VALIDATION_ERROR` (`extra="forbid"`). `cycle` que não é uuid: `422 VALIDATION_ERROR`.

**Erros**

| Código | Status | Quando | Campo |
|--------|--------|--------|-------|
| `FORBIDDEN_ROLE` | `403` | Estoquista e cozinheiro (e qualquer papel que não seja admin) | — |
| `DASHBOARD_CYCLE_NOT_FOUND` | `404` | `cycle` não está entre os últimos 8 ciclos fechados (não existe, é de outra empresa, é incompleto ou já saiu da lista) | `cycle` |

Mensagem: "Esse ciclo não está entre os últimos 8 fechados." Sem ciclo fechado, sem fechamento ou sem venda **não é erro**: a rota responde `200` com o estado vazio (§6.3).

Este erro substitui o `DASHBOARD_PERIOD_INVALID` da §4 do acordo (ver §8).

## 5. Schemas

```python
class CycleQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cycle: uuid.UUID | None = None


class CycleRef(BaseModel):
    execution_id: uuid.UUID    # the closing that ends the cycle: the id the selector sends (decision 97)
    code: str                  # "CT-0042", of the same closing
    start_day: date            # operational day of the start cut (4 a.m. local)
    end_day: date              # operational day of the end cut
    start_cut_at: datetime     # cycle.start.cut_at, UTC
    end_cut_at: datetime       # cycle.end.cut_at, UTC
    from_at: datetime          # start_cut_at + 1 µs: the `from` of the shortcuts to other screens
    to_at: datetime            # end_cut_at + 1 µs: the `to` of the shortcuts, excluded
    revised_at: datetime | None  # `at` of the newest revision of the cycle (decision 84); None: never revised


class ClosingOut(BaseModel):
    execution_id: uuid.UUID
    code: str
    cut_at: datetime
    day: date
    complete: bool             # no item required by the closing is left without a measurement
    missing_items: int         # 0 when complete
    reversed: bool


class ContextOut(BaseModel):
    generated_at: datetime            # the server clock, UTC: the "Hoje" label (decision 95)
    cycles: list[CycleRef]            # the last closed cycles, newest first, at most SELECTOR_CYCLES; [] without any
    latest_closing: ClosingOut | None # the newest validated closing, complete or not; None without any
```

`from_at` e `to_at` existem porque o filtro das telas de destino é `[from, to)` e a janela do ciclo é `(corte anterior, corte]` (decisão 112): `[a + 1 µs, b + 1 µs)` é exatamente `(a, b]` (Inventory 46 D6). **O frontend repassa as duas strings como chegam**: o `Date` do JavaScript guarda milissegundos e perderia o microssegundo.

## 6. Especificação técnica

### 6.1. Ler os ciclos (`load_cycles`)

```python
@dataclass(frozen=True, slots=True)
class LoadedCycles:
    now: datetime
    summaries: list[CycleSummary]     # closed cycles, newest first, at most CYCLES_LOOKUP
    latest_closing: ClosingRef | None

async def load_cycles(session: AsyncSession, ctx: SecurityContext) -> LoadedCycles: ...
```

1. `now = datetime.now(UTC)`.
2. `summaries = await get_recent_cycles(session, ctx, limit=CYCLES_LOOKUP)`: 9 ciclos, os 8 do menu mais o anterior ao mais antigo, para a comparação dele (Stock-Count 33 §6.1).
3. `closings = await get_closings(session, ctx, limit=1)` e `latest_closing = closings[0] if closings else None`.

Duas leituras do `stock_count`, nenhuma do livro. Toda rota do painel que escolhe ciclo começa por aqui e falha sozinha (decisão 37).

### 6.2. Escolher o ciclo (`pick_cycle`, função pura)

```python
@dataclass(frozen=True, slots=True)
class SelectedCycle:
    summary: CycleSummary
    previous: CycleSummary | None     # the closed cycle right before it; None: "Sem comparação"
    no_previous: Literal["first_cycle", "not_adjacent"] | None  # why `previous` is None; None when it exists

def pick_cycle(summaries: Sequence[CycleSummary], cycle_id: uuid.UUID | None) -> SelectedCycle | None: ...
```

- Só os `SELECTOR_CYCLES` primeiros são escolhíveis. O nono existe só como `previous` do oitavo.
- `cycle_id` ausente: o primeiro (o mais novo). Sem ciclo: devolve `None`; a rota responde `200` com o estado vazio.
- `cycle_id` presente: o ciclo cujo `summary.cycle.end.execution.id` é esse id, entre os 8. Não achou: `AppError` `DASHBOARD_CYCLE_NOT_FOUND`.
- `previous`: o item seguinte da lista (mais antigo), **só se for vizinho**: `summaries[i].cycle.start.execution.id == summaries[i + 1].cycle.end.execution.id`. Entre os dois pode haver um fechamento incompleto, e comparar com um ciclo que não encosta mistura intervalos de tamanhos diferentes: sem vizinho, `None` (D4; P4 da Stock-Count 33).
- `no_previous`: `first_cycle` quando o ciclo é o último da lista lida (nenhum mais antigo); `not_adjacent` quando há um mais antigo que não encosta; `None` quando `previous` existe.

`cycle_ref(summary)` monta o `CycleRef`: `execution_id` e `code` de `cycle.end.execution`, dias e cortes de `cycle.start` e `cycle.end`, `from_at = start_cut_at + timedelta(microseconds=1)`, `to_at = end_cut_at + timedelta(microseconds=1)` e `revised_at = cycle.revisions[-1].at` quando há revisão (a lista vem da mais antiga para a mais nova).

### 6.3. `get_context`

```python
async def get_context(session: AsyncSession, ctx: SecurityContext) -> ContextOut: ...
```

`load_cycles`, depois `cycles = [cycle_ref(s) for s in summaries[:SELECTOR_CYCLES]]` e `latest_closing` convertido para `ClosingOut`. Não commita (só leitura). Todas as leituras isolam por `ctx.company_id`; nenhuma consulta recebe empresa do cliente.

Como o frontend lê o resultado (as regras ficam na Dashboard 07, aqui só a base):

| Resposta | Estado da tela |
|----------|----------------|
| `cycles` vazio e `latest_closing` nulo | Sem dados (frame S2) |
| `cycles` vazio e `latest_closing` com `complete` | Sem ciclo fechado ainda: só um fechamento (frame S2) |
| `latest_closing.complete` falso e não estornado | Ciclo sem fechamento completo, com `missing_items` (decisão 88; frame S3) |
| `cycles` com menos de 8 itens | Menos de 8 contagens (frame S1) |

### 6.4. Roteador

```python
@router.get("/context", response_model=SuccessResponse[ContextOut])
async def read_context(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[ContextOut]: ...
```

Os outros roteadores (`financial`, `stock`, `sales_menu`, `production_count`, `purchases_pending`, `count_history`) entram nas specs deles, no mesmo `router.py`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A dependência de papel segue `require_roles(CompanyRole.ADMIN)` | Painel só do admin (decisão 29); não muda |
| D2 | O ciclo é escolhido pelo `execution_id` do fechamento final, nunca por datas | Decisão 97: dois fechamentos no mesmo dia quebram uma janela por datas |
| D3 | O backend devolve datas e instantes; sem rótulo textual | Formatar "23/11 a 29/11" é do frontend, que já formata datas (Stock-Count 24) |
| D4 | Sem vizinho, sem comparação | Decisão 87 e P4 da Stock-Count 33: um ciclo com fechamento incompleto no meio não é "o ciclo anterior" |
| D5 | O contexto não lê o CMV, o selo nem as vendas | O CMV e as compras são da Dashboard 02. Sem selo (decisão 81) e sem `uses_sales` (decisões 82 e 93; as seções de vendas decidem o próprio estado vazio). O contexto fica com duas leituras baratas |
| D6 | `from_at` e `to_at` calculados no backend, com 1 µs | JavaScript perde o microssegundo; só o servidor garante `(a, b]` pelas bordas do `timestamptz` (Inventory 46 D6) |
| D7 | `latest_closing` traz o último fechamento mesmo estornado ou incompleto | O painel decide o que mostrar (Stock-Count 33 D4); o `cut_at` dele é onde começa o ciclo em aberto (decisão 96) |
| D8 | Rotas de seção repetem `CycleQuery` e o erro, sem passar pelo contexto | Cada seção falha sozinha (decisão 37) |
| D9 | O menu tem 8 ciclos, fixo na constante | Decisões 121 e 94: são os que a evolução mostra |
| D10 | `DASHBOARD_CYCLE_NOT_FOUND` é `404`, no campo `cycle` | O id é um recurso que não existe para a empresa; `404` também esconde um ciclo de outra empresa |

## 8. Ajustes em outras specs

- **Acordo, §4:** a query do período (`mode`, `anchor`, `start`, `end`) e `DASHBOARD_PERIOD_INVALID` dão lugar a `cycle` e `DASHBOARD_CYCLE_NOT_FOUND`. Nota na sessão dona do acordo.
- **Dashboard 02:** `FinancialQuery` com `cmv_cycle` e `losses_cycle`; usa `pick_cycle` para cada um.
- **Dashboard 02 a 06 e 13:** leem `load_cycles` e `pick_cycle`; nenhuma repete a regra do ciclo. A janela para o livro é `(cycle.start.cut_at, cycle.end.cut_at]`; a das telas de destino, `[from_at, to_at)`.
- **Dashboard 07:** o seletor de período sai (decisão 120); o cabeçalho lê `generated_at` e `cycles`.
- **Stock-Count 33:** nenhuma mudança; esta spec usa `get_recent_cycles` (limite 9) e `get_closings` (limite 1) como estão.
- `AGENT.md` §1 e `CODEMAP.md`: a linha do `dashboard` não muda.

## 9. Critérios de aceite

- [x] O módulo passa nos testes de arquitetura (só `public.py` dos outros: `auth` e `stock_count`) e não tem `database/`.
- [x] Estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`; admin, `200`; sem token, `401`.
- [x] A resposta vem com `Cache-Control: no-store`.
- [x] `cycles` traz até 8 ciclos fechados, do mais novo para o mais antigo, sem os que tocam um fechamento incompleto.
- [x] `latest_closing` mostra o último fechamento com `complete`, `missing_items` e `reversed`.
- [x] `from_at` e `to_at` são `corte + 1 µs`, e a janela `[from_at, to_at)` cobre o ciclo como `(corte anterior, corte]`.
- [x] `pick_cycle` escolhe o mais novo sem `cycle`, acha um dos 8 pelo id, recusa o resto com `DASHBOARD_CYCLE_NOT_FOUND` e só dá `previous` a um ciclo vizinho.
- [x] Nada do período por dias sobrou no módulo (`grep` do §3 sem resultado).
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_dashboard_cycles.py`** (puro: `CycleSummary` montados à mão)

1. Sem ciclos: `pick_cycle([], None)` devolve `None`.
2. Sem `cycle_id`: devolve o primeiro da lista, com o segundo como `previous` quando eles se encostam.
3. Dois ciclos com um fechamento incompleto no meio (o `start` do mais novo não é o `end` do mais antigo): `previous` é `None`.
4. `cycle_id` do terceiro ciclo: devolve o terceiro e o quarto como `previous`.
5. `cycle_id` do oitavo: devolve o oitavo, e o nono (fora do menu) é o `previous`.
6. `cycle_id` do nono: `DASHBOARD_CYCLE_NOT_FOUND` (campo `cycle`).
7. `cycle_id` que não existe: `DASHBOARD_CYCLE_NOT_FOUND`.
8. O primeiro e único ciclo: `previous` é `None`.
9. `cycle_ref`: `from_at == start_cut_at + 1 µs` e `to_at == end_cut_at + 1 µs`, com microssegundos preservados.
10. `CycleQuery` recusa campo desconhecido e `cycle` que não é uuid; sem `cycle` vale `None`.
11a. `no_previous`: `first_cycle` para o último da lista, `not_adjacent` com um mais antigo que não encosta, `None` com vizinho.
11b. `cycle_ref.revised_at` é o `at` da última revisão; sem revisão, `None`.
11. `cycle_ref.execution_id` e `code` são os do fechamento **final**, e `start_day` e `end_day` seguem a virada das 4 h (corte às 03:59 locais é o dia anterior).

**`tests/modules/dashboard/test_dashboard_context.py`** (rota, banco de testes)

12. Admin: `200` com `generated_at`, `cycles` e `latest_closing`.
13. Estoquista e cozinheiro: `403 FORBIDDEN_ROLE`; sem token: `401`.
14. Cabeçalho `Cache-Control: no-store` na resposta.
15. Empresa sem fechamento: `cycles == []` e `latest_closing` nulo.
16. Um só fechamento completo: `cycles == []` e `latest_closing` com `complete` verdadeiro.
17. Três fechamentos completos: dois ciclos, o mais novo primeiro, com `execution_id` e `code` do fechamento final de cada um.
18. Dez ciclos fechados: o contexto lista só os 8 mais novos.
19. Fechamento mais novo com dois insumos sem medição: `latest_closing.complete` falso e `missing_items == 2`, e os dois ciclos que tocam nele não aparecem em `cycles`.
20. Fechamento mais novo estornado: `latest_closing.reversed` verdadeiro.
21. A janela `[from_at, to_at)` de um ciclo inclui um lançamento datado no corte final e exclui um datado no corte inicial.
22. Contagem parcial entre dois fechamentos não cria nem quebra ciclo (`cycles` igual, `partial_counts` é da Dashboard 02).
23. Empresa B com fechamentos não muda nada na resposta da empresa A.
24. O número de consultas é limitado (ciclos e último fechamento), sem laço por ciclo.

**`tests/test_architecture.py`**

25. Os testes parametrizados por módulo passam para `dashboard`: só importa `public.py` dos outros.

## 11. Perguntas

Todas respondidas pelo usuário em 2026-12-07; nada em aberto.

| # | Pergunta | Resposta |
|---|----------|----------|
| P1 | O ciclo em aberto (decisão 96) ainda existe no painel? | **Não** (decisão 122). O `latest_closing.cut_at` fica no contexto, caso o bloco volte como seção nova |
| P2 | `uses_sales` e `sales_comparison_enabled` ficam no contexto? | **Não** (decisão 123) |
| P3 | Registrar as decisões S1 a S20 no acordo? | **Sim**, como decisões 102 a 121 (§N do acordo) |
| P4 | Ciclo fora do menu: `404` ou `422`? | **`404`** (decisão 124) |
