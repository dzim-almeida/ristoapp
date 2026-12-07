# Stock-Count 33 — Contrato público da contagem para o painel, por ciclo fechado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Merge da `feat/count-and-label` na `feat/dashboard` (decisões 76 e 101). Na CAL: Stock-Count 29 (fechamento de ciclos), Stock-Count 30 (CMV por ciclo, `services/cmv.py`), Stock-Count 18 (relatório) e Inventory 27 (`get_cycle_ledger_totals`) |
| Bloqueia     | Dashboard 01, 02, 05, 06 e 13; Sales 22 (janela de vendas do ciclo) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 10, 12, 20, 79 a 89, 94 e 96 a 98; fato F17; ADR-003 do `stock-count` §2.1 e §2.2.6 a §2.2.8 (`origin/feat/count-and-label:.agent/docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md`, ainda fora desta branch) |

> **Revisão 4 (2026-12-07) — reescrita pela ADR-003 (acordo do dashboard, decisões 79 a 98; renumeração da decisão 91):** era a Stock-Count 29, com o contrato por período de dias (`get_period_cmv`, `CmvPeriodOut`, `WeekCmvOut`, janelas entre cortes, selos e `closing_day`), implementada em 2026-12-05 (`services/contract.py` desta branch). A CAL de 06/12 troca o CMV por período pelo **CMV por ciclo fechado**, sem selo, sem rateio e sem estimativa, e o `stock_count/public.py` dela está vazio. Esta versão declara o contrato novo: ciclos fechados com as compras separadas dos saldos iniciais (decisões 85 e 98), fechamentos (decisões 10, 88 e 96), relatório, pendências, a janela de vendas do ciclo e a chave `SALES_COMPARISON_ENABLED`. Saem `get_period_cmv`, `CmvQuery`, `CmvPeriodOut`, `CmvDayOut`, `CmvWindowOut`, `CmvSeal`, `CmvDayStatus`, `CmvSpread`, `WeekCmvOut`, `CountRef` (com `closing_day`), `get_recent_counts`, `keep_last_cut_per_day`, `operational_day` e as três constantes de calendário. As Revisões 1 a 3 (2026-12-04 e 05) descrevem a versão anterior e ficam no histórico do git (`git show 398da67:.agent/specs/stock-count/completed/SPEC-29-DASHBOARD-CONTRACT-STOCK-COUNT.md`).

> **Revisão 5 (2026-12-07) — implementação (B1 do roteiro):** (1) **`services/contract.py` foi criado, não alterado:** o merge da CAL na `feat/dashboard` restaurou o `stock_count` ao estado da CAL (decisão do usuário: o contrato de 05/12 sai), então `contract.py`, `closing_day.py`, `recent_validated_executions` e `RECENT_COUNTS_MAX` já não existiam; `RECENT_CYCLES_MAX = 50` entrou em `constants.py` e `test_public_contract.py` foi escrito do zero (casos 1 a 16 mais o 17 em `test_architecture.py`; o caso 18 virou `test_the_public_contract_exposes_no_model`). (2) **Perguntas da §11 aplicadas pelas recomendações:** P1 (a), só a função pública, sem rota nova; P2 (a), só o fechamento validado mais novo; P3 (a), o texto do acordo é da sessão dona do acordo; P4 (a), sem comparação com ciclo não vizinho (regra da Dashboard 01). (3) **`closing_day`:** a coluna `stock_count_executions.closing_day` (migração `7bc732d4d19a`) e a constraint `closing_day_after_cut` seguem mapeadas no model, sem uso, por decisão da coordenadora (nenhuma coluna cai agora; a migração de merge `f00c64f10acb` junta as duas pontas). Fica para uma migração própria, se decidida. (4) `sales_window_of` recebe `CycleEndOut`, como na §6.4, e `_revenue` a usa passando `_end(cycle.start)` e `_end(cycle.end)`.

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (`f1a1ef9`, 2026-12-07). Esta spec só se implementa **depois** do merge da CAL na `feat/dashboard`.

---

## 1. Objetivo

O painel lê a contagem para cinco coisas, todas pelo `public.py` (regra de fronteira, `backend-architecture` §4):

1. **Os últimos ciclos fechados** (decisões 12, 20 e 83): o seletor dos cards financeiros, o CMV do período (o `total` do ciclo, decisão 81), o estoque no fim (`closing_value`, decisão 95), as compras **sem** os saldos iniciais (decisão 98), as parciais do ciclo (decisão 89) e as revisões (decisões 84 e 94).
2. **Os fechamentos**, completos ou não: onde começa o ciclo em aberto (decisão 96), qual é a última contagem completa da Confiabilidade (decisão 10) e quantos insumos faltam num fechamento incompleto (decisão 88).
3. **O relatório** de um fechamento (Confiabilidade).
4. **As pendências** de contagem (aguardando validação e atrasadas).
5. **A janela de vendas** de um ciclo, para o ranking de vendas seguir o ciclo (decisão 86) com a mesma regra que o CMV da CAL já usa.

Nenhuma regra de cálculo muda: a conta do ciclo é a da Stock-Count 30 da CAL.

## 2. Escopo

**Dentro do escopo**
- `get_recent_cycles` e `CycleSummary` (§6.1).
- `get_closings` e `ClosingRef` (§6.2).
- `get_count_report` (reexporta `report.get_report`) e `get_count_pendings` (§6.3).
- `sales_window_of`, tirada de `cmv._revenue` sem mudar o resultado (§6.4).
- Reexportar os schemas de saída do ciclo e do relatório e a constante `SALES_COMPARISON_ENABLED` (§5).
- Teste de arquitetura do contrato.

**Fora do escopo**
- Qualquer mudança na conta do ciclo, nas revisões, no relatório ou nas rotas `GET /stock-count/cmv` e `GET /stock-count/cmv/cycles/{execution_id}`: o corpo delas não muda (D2).
- Rota HTTP nova no `stock_count`: o painel lê pelas rotas próprias (Dashboard 01 a 06 e 13). A forma de expor "as últimas N contagens" é a pergunta P1 (§11).
- Compras e perdas do **ciclo em aberto** (decisão 96): o painel soma o livro desde o último fechamento pelo `inventory` (`get_cycle_ledger_totals`), com o `cut_at` que `get_closings` devolve.
- Perdas por causa: Inventory 45.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/public.py` | alterar | Exportar as entradas da §5; o docstring diz que o `dashboard` o consome |
| `backend/src/modules/stock_count/services/contract.py` | alterar (existe desta branch, de 05/12) | Reescrever: `CycleSummary`, `ClosingRef`, `CountPendings`, `get_recent_cycles`, `get_closings`, `get_count_pendings` (§6). Saem `CountRef`, `get_recent_counts` e as leituras por período |
| `backend/src/modules/stock_count/services/cmv.py` | alterar | `ItemCycle.purchases` e `Cycle.purchases_value` em `build_cycles` (§6.1); `sales_window_of` e `_revenue` passa a usá-la (§6.4) |
| `backend/src/modules/stock_count/constants.py` | alterar | `RECENT_COUNTS_MAX` (de 05/12) vira `RECENT_CYCLES_MAX = 50` |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Sai `recent_validated_executions` (de 05/12), sem outro chamador. `completed_closings` e `unmeasured_items` (da CAL) não mudam |
| `backend/src/modules/stock_count/README.md` | alterar | `public.py` deixa de ser vazio; linha de `services/contract.py` |
| `backend/tests/test_architecture.py` | alterar | `STOCK_COUNT_PUBLIC_API` (§6.5) |
| `backend/tests/modules/stock_count/test_public_contract.py` | alterar (existe desta branch) | Reescrever com os casos 1 a 16 (§10) |
| `backend/tests/modules/stock_count/test_stock_count_foundation.py` | alterar | O caso 17 (`test_the_public_contract_is_empty`, da CAL) passa a conferir só que o contrato não expõe model, como a Revisão 3 da versão anterior já fazia |

Conferido em `origin/feat/count-and-label` (`f1a1ef9`):
- `stock_count/public.py` é `__all__: list[str] = []`.
- `services/cmv.py`: `build_cycles(closings, totals, kinds)` é pura; `Cycle.closed` é `start.complete and end.complete`; `ItemCycle.entries` soma as linhas `purchase` e `initial_balance` do segmento; `_cycle_outs` monta `CycleOut` com as revisões e `partial_counts`; `get_cmv` devolve os ciclos **inteiros dentro** de um período de datas, do mais antigo ao mais novo; `_revenue` devolve `(None, None)` com `SALES_COMPARISON_ENABLED = False` e, ligada, lê `get_sales_period(SalesWindow(start=operational_day(start.cut_at) + 1 dia, end=operational_day(end.cut_at)))`, sem janela quando o início passa do fim ou quando passa de `CMV_PERIOD_MAX_DAYS`.
- `get_cycle_ledger_totals` (`inventory`) separa por segmento pela **data do fato** de cada linha (`effective_at`), e o estorno leva o **tipo da original** (`count_reads.CycleLedgerTotal`, `repository.cycle_ledger_totals`).
- `repository.completed_closings` lista os fechamentos (`kind = 'closing'`) concluídos, **inclusive os estornados**, por corte; `complete` = nenhum insumo exigido sem medição. `repository.unmeasured_items(closing_ids)` devolve, por fechamento, os insumos sem medição.
- `repository.last_complete_cut` (usado pela Visão Geral, `OverviewOut.last_complete_count_at`) lê `completeness == 'complete'`, não o fechamento de ciclo: não serve para a decisão 10.
- As rotas do CMV são `GET /api/v1/stock-count/cmv?start&end` e `GET /api/v1/stock-count/cmv/cycles/{execution_id}` (`routers/routines.py`, prefixo `/api/v1/stock-count`), só admin. Os erros do ciclo são `404 CYCLE_NOT_FOUND` e `409 CYCLE_NOT_CLOSED`.
- `SALES_COMPARISON_ENABLED = False` em `constants.py` (decisão 147 do acordo da contagem).

## 4. Contrato da API

Nenhuma rota. Contrato público do módulo (P1 da §11 pergunta se o "últimas N contagens" ganha rota).

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class CycleSummary:
    cycle: CycleOut                    # the same object GET /stock-count/cmv returns for this cycle
    purchases_value: Decimal           # R$ of the purchase lines of the cycle; a reversal carries the type of its original
    initial_balances_value: Decimal    # cycle.entries_value - purchases_value


@dataclass(frozen=True, slots=True)
class ClosingRef:
    execution_id: uuid.UUID
    code: str                          # "CT-0042"
    cut_at: datetime
    day: date                          # operational day of the cut (4 a.m., count decision 131)
    complete: bool                     # no item required by the closing is left without a measurement
    missing_items: int                 # 0 when complete
    reversed: bool


@dataclass(frozen=True, slots=True)
class CountPendings:
    awaiting_validation: int           # counts submitted and not yet validated
    overdue: int                       # routines with an occurrence overdue
```

Reexportados **sem mudar**, da CAL: `CycleOut`, `CycleEndOut`, `CyclePartsOut`, `CycleRevisionOut` (`schemas/cmv.py`), `CountReportOut`, `ReportItemOut`, `ReportBand` (`schemas/report.py`) e `SALES_COMPARISON_ENABLED` (`constants.py`).

## 6. Especificação técnica

### 6.1. `get_recent_cycles`

```python
async def get_recent_cycles(session: AsyncSession, ctx: SecurityContext, *, limit: int) -> list[CycleSummary]:
    """The `limit` newest closed cycles, newest first (dashboard decisions 12, 20 and 83)."""
```

- `limit` de 1 a `RECENT_CYCLES_MAX` (50); fora disso, `ValueError`. O painel pede 9: os 8 do seletor e da evolução, mais o anterior ao mais antigo, para a comparação (decisão 87).
- Usa `cmv._build` e `cmv._cycle_outs` da CAL: fica com os ciclos `closed`, pega os `limit` mais novos e devolve do **mais novo para o mais antigo** (D3). Cada `cycle` é igual, campo a campo, ao item do mesmo ciclo em `GET /stock-count/cmv` (revisões, `partial_counts`, `revenue` e `cmv_percent` incluídos).
- Ciclo incompleto (algum dos dois fechamentos sem todas as medições) **não entra**: não é período (decisão 79). Dois ciclos seguidos da lista são vizinhos quando `mais_novo.cycle.start.execution.id == mais_antigo.cycle.end.execution.id`; o painel lê assim se há um incompleto no meio.
- Menos de dois fechamentos: `[]`.
- **Compras separadas** (decisões 85 e 98): `build_cycles` passa a somar, por insumo, as linhas do segmento com `movement_type == PURCHASE` em `ItemCycle.purchases` (o estorno de uma compra já chega com o tipo dela); `Cycle.purchases_value` soma os insumos. `initial_balances_value = cycle.entries_value - purchases_value`. Nenhum campo de `CycleOut` muda (D2).

```python
# services/cmv.py (the rest unchanged)
@dataclass(frozen=True, slots=True)
class ItemCycle:
    ...
    purchases: Decimal = _ZERO  # the purchase lines of the segment, inside `entries` (dashboard decision 98)

# inside build_cycles
purchases = sum((row.value for row in lines if row.movement_type == MovementType.PURCHASE), _ZERO)
items[item_id] = ItemCycle(item_id, opening, entries, opening + movement, parts, purchases)

# Cycle
@property
def purchases_value(self) -> Decimal:
    return self._sum("purchases")
```

`ItemCycle` só é construído em `build_cycles` (conferido com `git grep` na CAL); o padrão `_ZERO` mantém qualquer outro uso igual.

### 6.2. `get_closings`

```python
async def get_closings(session: AsyncSession, ctx: SecurityContext, *, limit: int) -> list[ClosingRef]:
    """The `limit` newest closings validated, complete or not, reversed ones too, newest first."""
```

- Lê `repository.completed_closings` (a mesma lista que a conta do ciclo usa) e `repository.unmeasured_items` dos fechamentos devolvidos. Duas consultas; não lê o livro.
- `limit` de 1 a `RECENT_CYCLES_MAX`; fora disso, `ValueError`. Sem fechamento: `[]`.
- Ordem: corte decrescente e, no empate, `code_number` decrescente (o inverso de `completed_closings`).
- `day = cmv.operational_day(cut_at)`; `reversed = reversed_at is not None`; `missing_items = len(unmeasured_items[execution_id])`.
- Quem usa o quê (o painel decide, D4): o **ciclo em aberto** começa no `cut_at` do primeiro da lista (decisão 96); a **Confiabilidade** usa o primeiro com `complete` e sem `reversed` (decisões 10 e 22); a pendência **"Ciclo sem fechamento completo: faltam N insumos"** sai do primeiro da lista quando `complete` é falso (decisão 88).

### 6.3. Relatório e pendências

```python
async def get_count_report(session, ctx: SecurityContext, execution_id: uuid.UUID) -> CountReportOut  # alias of report.get_report
async def get_count_pendings(session: AsyncSession, ctx: SecurityContext) -> CountPendings: ...
```

- `get_count_report` é o mesmo de `GET /stock-count/executions/{id}/report` (Stock-Count 18 e 30 da CAL), com os mesmos erros (`EXECUTION_STATUS_INVALID`, `COUNT_REVERSED`).
- `get_count_pendings` chama `schedule.build_overview` e devolve só `awaiting_validation` e `overdue`. Sai o `last_complete_count_at` da versão anterior: na CAL ele lê `completeness`, e a decisão 10 pede o fechamento de ciclo, que vem de `get_closings`. Não commita.
- Nenhuma leitura deste contrato checa papel: o `dashboard` só entrega a admin (D5).

### 6.4. `sales_window_of`

```python
def sales_window_of(start: CycleEndOut, end: CycleEndOut) -> SalesWindow | None:
    """The sales days of a cycle (count decision 147): from the day after the operational day of the
    start cut to the operational day of the end cut. None when that is empty (two closings on the same
    operational day) or longer than CMV_PERIOD_MAX_DAYS."""
```

- Pura. Sai de dentro de `cmv._revenue`, que passa a chamá-la: o resultado de `_revenue` não muda (caso 13).
- É a janela que o ranking de vendas do painel usa (Sales 22, decisão 86), para "o ciclo" ser o mesmo nos dois lugares.

### 6.5. `public.py` e arquitetura

```python
STOCK_COUNT_PUBLIC_API = {
    "CycleOut", "CycleEndOut", "CyclePartsOut", "CycleRevisionOut",
    "CountReportOut", "ReportItemOut", "ReportBand",
    "CycleSummary", "ClosingRef", "CountPendings",
    "SALES_COMPARISON_ENABLED",
    "get_recent_cycles", "get_closings", "get_count_report", "get_count_pendings", "sales_window_of",
}


def test_stock_count_public_contract_exposes_the_readings_and_no_model():
    public = importlib.import_module("src.modules.stock_count.public")
    assert set(public.__all__) == STOCK_COUNT_PUBLIC_API
    assert not [obj for obj in (getattr(public, n) for n in public.__all__) if isinstance(obj, type) and issubclass(obj, Base)]
```

Nenhum model, nenhum `repository`. O docstring do `public.py` passa a dizer que o `dashboard` consome o módulo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O contrato reexporta os schemas Pydantic do ciclo e do relatório | Mesmo motivo da versão anterior: uma cópia divergiria; são schemas de saída, sem lógica |
| D2 | As compras separadas entram num `CycleSummary` ao lado do `CycleOut`, e o `CycleOut` não ganha campo | O `CycleOut` é o corpo de duas rotas e do relatório da CAL; mudar o corpo é mudança de contrato fora do escopo desta série (decisão 98 pede o dado no contrato do painel) |
| D3 | As duas listas vêm do mais novo para o mais antigo | São "os últimos N": o primeiro item é o último ciclo (o padrão do seletor, decisão 79) e o último fechamento. A evolução, que desenha do mais antigo ao mais novo, inverte |
| D4 | `get_closings` devolve fechamentos completos, incompletos e estornados, e o painel escolhe | O ciclo em aberto, a Confiabilidade e a pendência da decisão 88 precisam de recortes diferentes da mesma lista; uma função por recorte repetiria a consulta |
| D5 | O contrato não checa papel | Padrão do `inventory`, do `sales` e da versão anterior: quem chama é o `dashboard`, que já é só admin |
| D6 | `sales_window_of` é a regra de `_revenue`, tirada para uma função pública | O painel não pode copiar a regra de dias do ciclo (virada às 4 h e o dia seguinte ao corte); uma fonte só para o CMV e o ranking |
| D7 | Limite de 1 a 50 | O painel pede 9; o teto evita uma lista sem fim por engano, como na versão anterior |

## 8. Ajustes em outras specs

- **Sales 22** usa `sales_window_of` para a janela do ranking (Revisão 5 dela).
- **Inventory 45** lê as perdas do ciclo pelos instantes `cycle.start.cut_at` e `cycle.end.cut_at` deste contrato.
- **Stock-Count 30 da CAL** (CMV por ciclo): nota de revisão a aplicar na implementação: "`build_cycles` soma também as compras de cada insumo (`ItemCycle.purchases`) e `_revenue` lê a janela por `sales_window_of` (Stock-Count 33); o corpo das rotas não muda".
- Acordo do dashboard, F17: o `public.py` deixa de estar vazio depois desta spec. Os textos da §M que citam `GET /stock-count/routines/cmv/cycles/{execution_id}` devem dizer `GET /stock-count/cmv/cycles/{execution_id}` (P3).

## 9. Critérios de aceite

- [x] Um módulo de fora lê ciclos, fechamentos, relatório, pendências, a janela de vendas e a chave da comparação só pelo `public.py`, e o teste de arquitetura passa.
- [x] Cada `CycleSummary.cycle` é igual ao item do mesmo ciclo em `GET /stock-count/cmv`.
- [x] `purchases_value + initial_balances_value == cycle.entries_value` em todo ciclo, e a compra estornada não conta.
- [x] `get_closings` mostra os fechamentos incompletos com quantos insumos faltam, e os estornados marcados.
- [x] As rotas `GET /stock-count/cmv` e `GET /stock-count/cmv/cycles/{id}` respondem igual a antes (a suíte da Stock-Count 30 da CAL continua verde).
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/stock_count/test_public_contract.py`** (reescrever)

1. Quatro fechamentos completos (três ciclos): `get_recent_cycles(limit=2)` devolve os dois ciclos mais novos, o mais novo primeiro.
2. Cada `cycle` devolvido é igual ao item do mesmo ciclo no corpo de `GET /stock-count/cmv` para um período que o contém.
3. Um fechamento do meio com um insumo sem medição: os dois ciclos que tocam nele não entram; os vizinhos devolvidos não são contíguos (`start` de um ≠ `end` do outro).
4. Ciclo com uma compra de R$ 100,00 e um saldo inicial de R$ 50,00: `purchases_value` 100,00, `initial_balances_value` 50,00, e a soma é `entries_value`.
5. Compra estornada dentro do mesmo ciclo: `purchases_value` 0,00.
6. Compra do ciclo 1 estornada depois do fechamento dele (estorno datado agora, decisão 148): o ciclo 1 não muda e tem uma revisão `reversal`; o estorno entra nas compras do ciclo em que caiu.
7. Um fechamento só, ou nenhum: `get_recent_cycles` devolve `[]`.
8. `limit=0` e `limit=51` levantam `ValueError`, nas duas listas.
9. `get_closings`: o mais novo primeiro; empate de corte desempata por `code_number` decrescente.
10. Fechamento com dois insumos sem medição: `complete` falso e `missing_items` 2; depois da contagem tardia que mede os dois, `complete` verdadeiro e `missing_items` 0.
11. Fechamento estornado aparece com `reversed` verdadeiro.
12. `ClosingRef.day`: corte às 03:59 locais é o dia anterior; às 04:00, o próprio dia.
13. `sales_window_of`: cortes numa segunda às 10:00 e na segunda seguinte às 10:00 dão terça a segunda; dois cortes no mesmo dia operacional dão `None`; mais de 366 dias dão `None`. Com `SALES_COMPARISON_ENABLED` ligado no teste (`monkeypatch`), `_revenue` lê `get_sales_period` com essa mesma janela.
14. `get_count_pendings` devolve `awaiting_validation` e `overdue` iguais aos de `GET /stock-count/overview`.
15. `get_count_report` é igual ao corpo de `GET /stock-count/executions/{id}/report`; contagem estornada levanta `COUNT_REVERSED`.
16. Empresa B com fechamentos e compras não aparece em nenhuma leitura da empresa A.

**`tests/test_architecture.py`** (alterar)

17. `test_stock_count_public_contract_exposes_the_readings_and_no_model` passa (§6.5).

**`tests/modules/stock_count/test_stock_count_foundation.py`** (alterar)

18. O caso 17 da CAL confere só que o contrato não expõe model.

## 11. Perguntas em aberto

| # | Pergunta | Opções | Recomendação |
|---|----------|--------|--------------|
| P1 | Forma exata da leitura "últimas N contagens" da decisão 12 (hoje não existe: `GET /stock-count/cmv` só aceita `start` e `end` em datas e devolve os ciclos inteiros dentro delas) | (a) só a função pública `get_recent_cycles`, consumida pela rota do painel `GET /dashboard/count-history` (Dashboard 13); (b) (a) e mais uma rota `GET /stock-count/cmv/cycles?limit=N` no `stock_count`; (c) `GET /stock-count/cmv` aceita `limit` no lugar das datas | **(a)**: a decisão 37 diz que o painel tem rotas próprias e lê os outros módulos só pelo `public.py`; nenhuma tela da contagem pede a lista hoje |
| P2 | A pendência "Ciclo sem fechamento completo" (decisão 88) cita também "a contagem em curso". Um fechamento ainda não validado conta? | (a) não: só o fechamento validado mais novo, por `get_closings`; (b) sim: o contrato soma os insumos ainda sem medida do fechamento aberto (`repository.get_open_closing`) | **(a)**: o fechamento aberto ainda está sendo contado; os insumos que faltam nele são o trabalho em andamento, que já aparece em "aguardando validação" |
| P3 | O acordo (§M, decisões 83 e o texto de abertura) cita `GET /stock-count/routines/cmv` e `.../routines/cmv/cycles/{execution_id}`; na CAL as rotas são `GET /stock-count/cmv` e `GET /stock-count/cmv/cycles/{execution_id}` | (a) corrigir o texto do acordo; (b) manter | **(a)**, na sessão dona do acordo (esta spec não edita o acordo) |
| P4 | Comparação contra o "ciclo fechado imediatamente antes" (decisão 87) quando o vizinho anterior é incompleto | (a) sem comparação ("Sem comparação"); (b) compara com o fechado mais novo antes dele | **(a)**: comparar com um ciclo não vizinho mistura intervalos de tamanho diferente. A regra é da Dashboard 01; este contrato já dá a vizinhança (§6.1) |
