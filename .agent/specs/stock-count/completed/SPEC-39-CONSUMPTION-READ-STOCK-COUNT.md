# Stock-Count 39 — Leitura pública do consumo por ciclo validado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 18 (janela do relatório, concluída); Stock-Count 17 (estorno da contagem, concluída) |
| Bloqueia     | [Purchasing 03](../../purchasing/completed/SPEC-03-RECOMMENDATIONS-PURCHASING.md) (Insumos importantes) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 4 e 19; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) §8, §12 e Q-02; [ADR-002](../../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) itens 1 e 7; [índice de Compras](../../purchasing/README.md). Sem tela |

> **Revisão 3 (2026-12-23) — Troca de unidade ([Stock-Count 44](./SPEC-44-ITEM-REPLACEMENT-STOCK-COUNT.md)):** o consumo do antigo e do novo é somado na unidade do mais novo e devolvido com o id dele.

> **Respostas do usuário (2026-12-18):** Q1 **C** (consumo sem as perdas) e Q2 **A** (histórico curto usa o que houver). Aplicadas no §6.1 (regra 6), no §6.2 e nas decisões D1 e D8.

> **Revisão 1 (2026-12-18) — vocabulário (design da Onda 2, usuário):** onde a spec dizia "pedido", leia **compra** ("Nova compra", `CP-NNNN`; Purchasing 02 Revisão 1). Só texto: o contrato `get_item_consumption` e os casos de teste não mudam.

---

## 1. Objetivo

O `stock_count` passa a ter o primeiro consumidor do seu `public.py`: o `purchasing` (decisão 4). A leitura devolve, por insumo, **quanto saiu do estoque** numa janela de ciclos validados da contagem e **quantos dias** ela cobre, para o "Insumos importantes" calcular consumo diário, saldo projetado e cobertura (decisão 19).

Motivo de a leitura morar aqui: o bruto só baixa na validação da contagem (ADR-002, item 1), então o saldo do livro fica velho entre contagens. Só a contagem sabe onde cada ciclo de cada insumo começa e termina.

## 2. Escopo

**Dentro do escopo**
- `get_item_consumption` e o DTO `ItemConsumption` no `public.py` (só leitura, sem `commit`, sem trava).
- Definição de ciclo, janela, parcial, estornado e "nunca contado" (§6.1).
- `services/consumption.py` com o cálculo. O "consumo real" do relatório e o consumo para Compras partem da mesma soma; o de Compras tira as perdas (Q1 C).
- Testes de arquitetura: `STOCK_COUNT_PUBLIC_API`.

**Fora do escopo**
- Regras de "Insumos importantes" (cobertura, dias-alvo, quantidade sugerida, fornecedor): [Purchasing 03](../../purchasing/completed/SPEC-03-RECOMMENDATIONS-PURCHASING.md).
- Rota HTTP: não há; a leitura é só do contrato.
- Migração: nenhuma (só leitura; índices de hoje bastam, §6.4).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/consumption.py` | criar | `ItemConsumption`, `get_item_consumption`, `consumed_quantity` (§6.2) |
| `backend/src/modules/stock_count/services/report.py` | alterar | `_consumed` e `_ENTRIES` saem daqui; usa `consumption.consumed_quantity(lines)` e `consumed_value(lines)` (sem `without_losses`: mesmo resultado de hoje) |
| `backend/src/modules/stock_count/database/repository/report.py` | alterar | `consumption_windows(...)` (§6.3); `counted_rounds_of_items` fica como está |
| `backend/src/modules/stock_count/database/repository/__init__.py` | alterar | Reexporta `consumption_windows` |
| `backend/src/modules/stock_count/public.py` | alterar | Bloco "Consumption, for the purchasing module (Stock-Count 39)" |
| `backend/src/modules/stock_count/README.md` | alterar | `public.py` deixa de ser vazio; `services/consumption.py` na linha de `services/`; "Quem usa: `purchasing`" |
| `backend/tests/test_architecture.py` | alterar | `STOCK_COUNT_PUBLIC_API` e o teste "sem model do ORM" |
| `backend/tests/modules/stock_count/test_consumption_public.py` | criar | Casos 01 a 16 |

Conferido no código (2026-12-18):
- `services/report.py` já calcula o "consumo real" de um insumo entre o marco da contagem anterior e o desta: janela por número de lançamento (`ledger_marker_end` da rodada anterior, exclusivo, até o desta, inclusivo), somando tudo o que **não** é entrada (`purchase`, `initial_balance`, `production_output`) pela `get_item_ledger_totals` do `inventory` (Stock-Count 18 D1). Um estorno vem com o tipo da linha original e o próprio sinal, então se anula na soma.
- `repository/report.py` `counted_rounds_of_items` lista as rodadas vivas com marco dos insumos contados, em contagens concluídas e **não estornadas** (`reversed_at IS NULL`), ordenadas por insumo e `marked_at`. Hoje só o reexporta o `__init__` (a aba de perdas que o usava saiu na Stock-Count 30).
- `ledger_marker_end` é gravado na validação (`services/validation.py:341`), `marked_at` no primeiro salvamento do insumo (`services/markers.py`).
- O estorno de uma contagem só é aceito se nenhum insumo dela foi contado depois (`CountSupersededError`, Inventory 28): as linhas de estorno sempre ficam antes do marco da contagem seguinte.
- `public.py` é `__all__: list[str] = []`; `tests/test_architecture.py` não confere o `stock_count` hoje.
- Nenhum teste existente quebra: o relatório passa a chamar a mesma função com o mesmo resultado (os testes da Stock-Count 18 e 30 cobrem).

## 4. Contrato público (sem rota HTTP)

```python
@dataclass(frozen=True, slots=True)
class ItemConsumption:
    """What left the stock of an item over its last validated count cycles (Stock-Count 39)."""

    item_id: uuid.UUID
    window_start: datetime  # marked_at of the count that opens the window
    window_end: datetime  # marked_at of the last validated count of the item: the last cut
    days: Decimal  # (window_end - window_start) in days, 4 places
    consumed: Decimal  # base unit, signed: what the ledger took out, entries left out; negative = net surplus
    cycles: int  # cycles in the window (counts - 1), >= 1
    last_execution_id: uuid.UUID
    last_execution_code: str  # "CT-0042"


async def get_item_consumption(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    min_window_days: int,
    item_ids: Collection[uuid.UUID] | None = None,
) -> dict[uuid.UUID, ItemConsumption]:
    """The consumption of each item over its most recent validated cycles adding up to at least
    min_window_days (all of them when the history is shorter). None = every item of the company with
    a cycle. Items without a cycle (never counted, or counted once) are absent. Reads only: no lock,
    no commit. A fixed number of queries, whatever the number of items."""
```

`public.py`:

```python
"""Public contract of the stock_count module. Used by the purchasing module (Stock-Count 39)."""

# Consumption, for the purchasing module (Stock-Count 39, purchasing decisions 4 and 19)
from src.modules.stock_count.services.consumption import ItemConsumption, get_item_consumption

__all__ = ["ItemConsumption", "get_item_consumption"]
```

## 5. Schemas

Nenhum schema Pydantic: o contrato é um dataclass (`backend-architecture.md` §4.2).

## 6. Especificação técnica

### 6.1. Regras

1. **Contagem que vale:** execução `completed`, **não estornada**, de qualquer tipo (`closing`, `regular`, `late`) e de qualquer completude, em que o insumo ficou `counted` e cuja rodada viva tem `marked_at` e `ledger_marker_end`. Insumo excluído da contagem (`excluded`) não abre nem fecha ciclo.
2. **Ciclo de um insumo:** o intervalo entre duas contagens que valem, consecutivas **para esse insumo**. Uma contagem parcial é corte para os insumos que contou e não existe para os outros: o ciclo é por insumo, não da empresa.
3. **Contagem estornada:** não é corte. O ciclo vai da anterior à seguinte; as linhas dela e o estorno delas caem dentro da janela e se anulam (§3, `CountSupersededError`).
4. **Sem base:** insumo nunca contado, ou contado uma vez só, fica **fora** do resultado (não há ciclo).
5. **Janela:** termina na última contagem que vale (`window_end`) e começa na contagem mais recente com `marked_at <= window_end - min_window_days`. Se nenhuma for tão antiga, começa na **mais antiga** que vale (histórico curto, Q2 A). Janela com menos de **1 dia** fica fora (duas contagens no mesmo turno não medem consumo).
6. **Consumo (Q1 C):** o "consumo real" do relatório (Stock-Count 18 D1) **sem as perdas**, na janela inteira: menos a soma das linhas com número de lançamento em `(ledger_marker_end` do início, `ledger_marker_end` do fim`]`, tirando os tipos de entrada (`purchase`, `initial_balance`, `production_output`), as linhas `waste` (perda manual, do lote, do cozinheiro, descarte e "Descartada" da validação) e os estornos de todas elas. Entra a baixa da contagem, a sobra (positiva, reduz), a Saída e o Ajuste manuais (Inventory 40), a leitura de etiqueta e os estornos dessas linhas. A perda que ninguém declarou continua dentro da baixa da contagem: não há como separá-la. Pode dar zero ou negativo (sobra líquida): quem lê decide (o `purchasing` trata como "sem consumo").
7. **Dias:** `(window_end - window_start).total_seconds() / 86400`, `Decimal` com 4 casas (`ROUND_HALF_UP`). Instantes em UTC; nenhuma data local entra no cálculo, então o fuso da empresa e o da sessão do banco não mudam o resultado.
8. Semi-preparado também é devolvido (a regra é do livro); quem lê filtra pelo tipo do insumo.

### 6.2. `services/consumption.py`

```python
# What enters the stock: never a consumption (count decision 85). Moved from report.py
ENTRY_TYPES = frozenset({MovementType.PURCHASE, MovementType.INITIAL_BALANCE, MovementType.PRODUCTION_OUTPUT})


def consumed_quantity(lines: Iterable[LedgerTotal], *, without_losses: bool = False) -> Decimal:
    """Base quantity the ledger took out, entries left out; reversals carry the original type.
    without_losses also leaves the waste lines out: the consumption the purchasing reads (Q1 C)."""


def consumed_value(lines: Iterable[LedgerTotal]) -> Decimal:
    """The same in R$ (the report shows both)."""


async def get_item_consumption(session, ctx, *, min_window_days, item_ids=None) -> dict[uuid.UUID, ItemConsumption]:
    """1. repository.consumption_windows (start and end round of each item, §6.3);
    2. inventory.get_item_ledger_totals with EntryWindow(after=start.ledger_marker_end, until=end.ledger_marker_end);
    3. consumed_quantity(lines, without_losses=True) per item; days per §6.1 (7); items under 1 day dropped."""
```

- `report.py` troca `_consumed(lines)` por `(consumed_quantity(lines), consumed_value(lines))`; o resto do relatório não muda.
- Log de nível `debug` só com contagens (insumos lidos, insumos com janela); nunca quantidades.

### 6.3. `repository/report.py` — `consumption_windows`

```python
@dataclass(frozen=True, slots=True)
class ConsumptionWindow:
    item_id: uuid.UUID
    start_marked_at: datetime
    start_ledger_marker: int
    end_marked_at: datetime
    end_ledger_marker: int
    end_execution_id: uuid.UUID
    end_code_number: int
    rounds: int  # counts in the window, start and end included


async def consumption_windows(
    session, *, company_id, min_window_days: int, item_ids: Collection[uuid.UUID] | None
) -> list[ConsumptionWindow]:
    """One query: the rounds that count (§6.1, 1) numbered per item by marked_at (window functions),
    the end = the latest, the start = the latest at or before end - min_window_days, or the oldest.
    Items with a single round are left out."""
```

- Uma consulta com `row_number()`/`first_value()` por insumo sobre a mesma junção de `counted_rounds_of_items` (filtros de empresa, situação, estorno e rodada viva). `item_ids=None` lê a empresa inteira.
- Com o `get_item_ledger_totals` (uma consulta do `inventory`), a leitura inteira faz **duas** consultas, para 1 ou 500 insumos (caso 14).

### 6.4. Desempenho

- Sem índice novo: a junção usa os índices de hoje (`stock_count_items.item_id`, `stock_count_items.execution_id`, `ix_stock_count_executions_company_status`, `uq_stock_count_rounds_live_per_item`) e a do livro usa `ix_stock_movements_item_entry`.
- A leitura não trava nada e não escreve: pode rodar a cada abertura de "Nova compra".

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Consumo = tudo o que saiu, menos entradas **e perdas** (`waste`) | **Q1 C (usuário, 2026-12-18):** perda não é consumo que pede reposição. A Saída e o Ajuste manuais entram (desde a Inventory 40); a soma parte da mesma função do relatório, que segue sem tirar as perdas |
| D2 | Ciclo por insumo, entre contagens que valem consecutivas para ele, de qualquer tipo e completude | Decisão 19 ("ciclo validado") e o pendente do acordo §6 (parcial e estornado). A contagem parcial corta o insumo que contou |
| D3 | Contagem estornada não é corte; as linhas se anulam dentro da janela | Write-off 56: a contagem estornada continua `completed`, mas o livro desfez a baixa |
| D4 | Insumo com uma contagem só fica fora | Sem ciclo não há dias; o `purchasing` trata como "sem base" (decisão 19: "nunca contado" fica de fora) |
| D5 | Janela pelo `marked_at` e pelos números de lançamento da rodada | É a janela do relatório (Stock-Count 18 D1): o consumo do "Insumos importantes" bate com o relatório da contagem |
| D6 | `min_window_days` é parâmetro; o valor (14) é do `purchasing` | A regra de negócio é da compra (decisão 19); a contagem só sabe ciclos |
| D7 | Janela de menos de 1 dia fica fora | Duas contagens no mesmo turno dariam consumo diário enorme |
| D8 | Histórico mais curto que `min_window_days` usa o que houver (pelo menos um ciclo de 1 dia) | **Q2 A (usuário, 2026-12-18)** |

> **Revisão 2 (2026-12-18) — implementação:** (1) fora do §3, arquivos de apoio: `tests/modules/stock_count/test_stock_count_foundation.py` (o caso 17 deixou de afirmar `public.__all__ == []`). (2) O contrato recebe `SecurityContext` (o tipo que o `report.py` e o `inventory` já usam), não `TenantContext`. (3) O caso 15 ficou como teste puro das somas (`consumed_quantity`/`consumed_value`); o relatório inteiro segue coberto pelas suítes das Stock-Count 18 e 30, verdes.

## 8. Ajustes em outras specs e docs (ao concluir)

- [Stock-Count 18](./SPEC-18-REPORT-WEEK-CMV-STOCK-COUNT.md): revisão — o "consumo real" passa a vir de `services/consumption.py` (sem mudança de resultado).
- `rules/backend-architecture.md` §4: contrato do `stock_count` (primeiro consumidor: `purchasing`).
- `docs/stock-count/SUMMARY.md` e `CHANGELOG.md`.

## 9. Critérios de aceite

- [x] `get_item_consumption` devolve janela, dias, consumo e ciclos pelas regras do §6.1 (casos 01 a 11).
- [x] Isolamento: só insumos e contagens da empresa do contexto (caso 12).
- [x] Datas independentes do fuso (caso 13); número fixo de consultas (caso 14).
- [x] O relatório da contagem devolve o mesmo "real" de antes (caso 15; suíte da Stock-Count 18 e 30 verde).
- [x] `tests/test_architecture.py` com `STOCK_COUNT_PUBLIC_API`; suíte completa do backend verde.

## 10. Casos de teste

### `test_consumption_public.py`

Montagem: insumo bruto, Entradas pela rota de movimentações, contagens validadas pelo fluxo real (as fixtures do módulo).

| # | Caso | Esperado |
|---|------|----------|
| 01 | Insumo nunca contado | Ausente |
| 02 | Insumo contado uma vez | Ausente |
| 03 | Duas contagens a 7 dias, baixa de 3,5 kg, sem outras linhas | `consumed=3500` (g), `days=7.0000`, `cycles=1`, `window_end` = `marked_at` da segunda, código `CT-...` da segunda |
| 04 | Três contagens a 7 dias, `min_window_days=14` | Janela da primeira à terceira, `cycles=2`, consumo das duas baixas |
| 05 | Cinco contagens semanais, `min_window_days=14` | Janela das três últimas (início = a mais recente com `marked_at <= fim - 14 dias`) |
| 06 | Compra entre as contagens | Compra e o estorno dela fora do consumo |
| 07 | Saída manual (Inventory 40) e Perda no ciclo, e o estorno de uma Perda | A Saída soma ao consumo; a Perda e o estorno dela ficam fora (Q1 C) |
| 08 | Sobra na contagem (`count_surplus`) maior que as saídas | `consumed` negativo |
| 09 | Contagem parcial que contou o insumo A e não o B | Corte para A; para B o ciclo atravessa a parcial |
| 10 | Insumo `excluded` na contagem do meio | A contagem do meio não é corte para ele |
| 11 | Contagem do meio estornada | Não é corte; consumo = baixa líquida da janela (linhas e estorno se anulam); última estornada → o fim é a anterior |
| 12 | Contagens e insumos de outra empresa; `item_ids` com id da empresa B | Ausentes |
| 13 | Mesmo cenário do 03 com a sessão do banco em `America/Sao_Paulo` e contagens perto da meia-noite local | `days` igual ao do 03 (cálculo em instantes) |
| 14 | 3 insumos e 30 insumos com histórico | Mesmo número de consultas (2) |
| 15 | Relatório da contagem (Stock-Count 18) antes e depois da troca | Mesmo `real` e `real_value` |
| 16 | Duas contagens com menos de 1 dia entre elas, sem outra | Ausente |
