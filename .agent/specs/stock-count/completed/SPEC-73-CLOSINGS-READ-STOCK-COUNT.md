# Stock-Count 73 — Contagens completas no contrato público (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração e sem rota |
| Dependências | [Stock-Count 60](./SPEC-60-SALES-IN-CMV-REPORT-STOCK-COUNT.md) |
| Bloqueia     | [Stock-Count 74](./SPEC-74-CMV-READING-STOCK-COUNT.md), [Dashboard 01](../../dashboard/completed/SPEC-01-FOUNDATION-PERIODS-DASHBOARD.md) |
| Referência   | [Especificação do Painel](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §2; [visão](../../../docs/dashboard/VISAO-DE-NEGOCIO.md) decisões 2, 4 e 22 |

> **Numeração (2027-01-01):** era a Stock-Count 70. Mudou na união com a `develop`, que já usava esse número.

---

## 1. Objetivo

O Painel precisa saber quais contagens completas existem, quais ficaram sem medir algum insumo, em que grupo cada insumo estava e de que dias são as vendas de cada ciclo. São leituras leves, sem o livro-razão: quatro das rotas do Painel só precisam delas.

## 2. Escopo

**Dentro do escopo:** as leituras da §5 no `public.py`.
**Fora do escopo:** valores em R$ (Stock-Count 74); agrupar por mês e escolher ciclos (Dashboard 01); mudar telas ou rotas da Contagem.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/cycle_reads.py` | criar | §5 e §6 |
| `backend/src/modules/stock_count/services/cycle_sales.py` | alterar | `cycle_window` passa a chamar `window_between` (§6.3) |
| `backend/src/modules/stock_count/database/repository/report.py`, `__init__.py` | alterar | `closing_item_groups` |
| `backend/src/modules/stock_count/public.py`, `README.md` | alterar | Exporta os nomes da §5; índice |
| `backend/tests/test_architecture.py` | alterar | `STOCK_COUNT_PUBLIC_API` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `stock_count` |
| `backend/tests/modules/stock_count/cycle_world.py` | alterar | `switch_sales(monkeypatch, on)` (§6.4) |
| `backend/tests/modules/stock_count/test_closings_public.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota.

## 5. Tipos e funções públicas

```python
@dataclass(frozen=True, slots=True)
class ClosingRef:
    """A completed complete count, reversed ones too: an end of a cycle."""

    execution_id: uuid.UUID
    code: str  # "CT-0021"
    cut_at: datetime
    day: date  # operational day of the cut (4 a.m.)
    complete: bool  # every item it required was measured
    missing_items: int  # required and not measured; 0 when complete
    last_sales_day: date | None  # confirmed by the admin


@dataclass(frozen=True, slots=True)
class RecordedGroup:
    """The item group of an item as a complete count froze it."""

    id: uuid.UUID
    name: str  # the name at that time


async def get_closings(session: AsyncSession, ctx: TenantContext) -> list[ClosingRef]: ...
async def get_closing_items(
    session: AsyncSession, ctx: TenantContext, closing_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, dict[uuid.UUID, RecordedGroup | None]]: ...
def sales_window(start: ClosingRef, end: ClosingRef) -> SalesWindow | None: ...
def open_sales_window(start: ClosingRef, until: date) -> SalesWindow | None: ...
def sales_comparison_on() -> bool: ...
def operational_day(moment: datetime) -> date: ...  # already in sales_day.py, only exported
```

## 6. Especificação técnica

### 6.1. `get_closings`

`repository.completed_closings`, na ordem do corte. `missing_items` vem de `repository.unmeasured_items` das incompletas, juntando as unidades trocadas (`merge_scope`), como `get_cmv` faz. Até três consultas (contagens, insumos sem medição e trocas de unidade); as duas últimas só quando há contagem incompleta.

`ctx` é `TenantContext`; o repositório já recebe só o `company_id`.

### 6.2. `get_closing_items`

Para cada contagem, os insumos que ela exigiu (`stock_count_closing_items`), pelo id mais novo da família, e o grupo congelado: `closing_items.count_item_id` → `execution_group_items` → `execution_groups` com `inventory_group_id` preenchido.

- Antes da Stock-Count 38, a contagem completa não era dividida por grupo de insumo: vem `None`, e quem chama usa o grupo atual (visão, decisão 22).
- O insumo medido por uma contagem tardia continua com o grupo da contagem completa: o vínculo é o `count_item_id` dela.
- Id de outra empresa ou desconhecido fica ausente. Lista vazia: nenhuma consulta. Senão, duas.

### 6.3. Dias das vendas

- `window_between(opening: date | None, final: date | None)` em `cycle_sales.py`: do dia seguinte ao primeiro até o segundo; `None` sem um dos dois. `cycle_window` e `sales_window` chamam essa função: uma regra só (decisão 206 de vendas).
- `open_sales_window(start, until)`: do dia seguinte ao último dia de vendas da contagem até `until`. É o ciclo em aberto.
- `sales_comparison_on()` devolve `SALES_COMPARISON_ENABLED`. É o único jeito de o Painel saber se a leitura das vendas está ligada: ninguém fora do módulo lê a constante.

### 6.4. A chave das vendas nos testes

A [Stock-Count 62](./SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) liga `SALES_COMPARISON_ENABLED` no fim do lote. Por isso, **todo teste novo do lote que dependa das vendas fixa a chave**, ligada ou desligada, com `switch_sales`, que troca o valor nos módulos que importam a constante. Assim nada quebra quando ela mudar, e o caminho de volta continua provado. O código novo do lote pergunta por `sales_comparison_on()`, sem importar a constante em mais nenhum arquivo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Contagem estornada aparece, incompleta | Ela continua sendo a divisa entre dois ciclos (Stock-Count 30 D3) |
| D2 | Leitura separada da dos valores | O filtro, os pratos e as compras não precisam do livro inteiro |
| D3 | O grupo é o da contagem, com o id e o nome gravados | Contagens antigas gravaram "Produção" e as novas gravam "Preparos", com o mesmo id: quem chama agrupa pelo id |

## 8. Ajustes em outras specs

Nenhum. Nenhum teste existente muda: `cycle_window` responde o mesmo.

## 9. Critérios de aceite

- [x] Casos da §10 verdes, e `test_cycle_sales_api.py` e `test_architecture.py` verdes (só os arquivos tocados; a suíte completa roda no fim do lote).
- [x] Mesmo número de consultas com 1 e com 7 contagens, nenhuma com trava.
- [x] `grep -rn "SALES_COMPARISON_ENABLED" backend/src` só acha o módulo `stock_count`.

## 10. Casos de teste

`test_closings_public.py`, com o mundo de `cycle_world.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Duas completas e uma parcial entre elas | As duas completas, na ordem do corte; a parcial fora |
| 2 | Completa com 2 insumos sem medição | `complete` falso, `missing_items` 2 |
| 3 | A contagem tardia mede os dois | `complete` verdadeiro, 0 |
| 4 | Completa estornada | Continua na lista, incompleta |
| 5 | Corte às 2 h da manhã | `day` é o dia anterior |
| 6 | Contagem completa em andamento e cancelada | Fora |
| 7 | Insumo sem medição que trocou de unidade | Conta uma vez |
| 8 | `get_closing_items` com dois grupos | Cada insumo com id e nome do grupo daquela contagem |
| 9 | Insumo muda de grupo depois da contagem | A contagem antiga mantém o grupo dela |
| 10 | Grupo gravado como "Produção" e hoje "Preparos" | Mesmo id; nome gravado "Produção" |
| 11 | Contagem com grupos de contagem antigos (sem `inventory_group_id`) | `None` no grupo |
| 12 | Insumo trocado de unidade depois da contagem | Aparece pelo id novo |
| 13 | `sales_window` com os dois dias, com um só e com nenhum | Dia seguinte até o final; `None`; `None` |
| 14 | `open_sales_window` até um dia anterior ao começo | Janela com fim antes do início |
| 15 | Contagens da empresa B | Nada aparece para A, nem pelo id |
| 16 | 1 e 7 contagens, nas duas leituras | Mesmo número de consultas, sem `FOR UPDATE` |
| 17 | `sales_comparison_on()` com a chave ligada e desligada | Verdadeiro; falso |
