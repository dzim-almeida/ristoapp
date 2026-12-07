# Stock-Count 27 — Perdas declaradas vistas pela contagem

> **Revisão final (2026-12-07):** removida pela decisão 164 ([Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) §6.8): rotas, service, schemas e testes da aba saíram.

> **Revisão 2 (2026-12-06) — remoção planejada pela ADR-003:** a aba "Perdas declaradas" sai (decisão 164), e as rotas desta spec são removidas pela [Stock-Count 30](./SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) §6.8 (backlog). O status continua "Concluída" porque o código implementado ainda é o desta spec.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 35, Stock-Count 16, Stock-Count 17, Stock-Count 18 |
| Bloqueia     | Transactions 20 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 105 a 107, 116 e 138; Figma H01, H02, H05 e H06 ([links](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md), rodada 3, seção H); decisão do usuário de 2026-12-03 (spec de backend sem histórico) |

---

> **Revisão 1 (2026-12-03) — implementação:** (1) `reference` e `count` reusam o `CodeRefOut(id, code)` de `schemas/common.py` no lugar de um `LossCountRefOut` novo: é o mesmo par. (2) `search` reusa o `SearchText` do módulo (120 caracteres). (3) Em `report.py`, além de `consumption_and_losses`, saem `_ledger_and_losses` (as duas leituras por janela), `_consumed` e `_lost`: `_items` usa as mesmas leituras e as mesmas somas, sem consulta a mais, e calcula `real_value` junto. (4) O repositório ganha a dataclass `CountedRound`. (5) O caso 08 ganhou um teste para `reference` (OP cancelada com perda, pelo `declare_losses` do contrato); os casos 03, 11, 12 e 15 foram reforçados para matar mutações (janela que começa na contagem anterior, no livro e nas perdas; desempate; janela do resumo com contagem anterior; `open_value` vazio em `"0.00"`). Provas por mutação: 14, 13 mortas; sobrevive só `occurred_at > since` trocado por verdadeiro, equivalente fora do instante exato do corte, porque a leitura já filtra por `occurred_from` inclusivo.

> **Revisão 2 (2026-12-05) — Stock-Count 31:** a semana em aberto começa na última contagem **completa** (uma parcial não a reinicia; sem completa, `since` e `last_count` nulos); o "excede" usa a janela do relatório (`report.item_windows`): numa completa, desde a completa anterior.

## 1. Objetivo

Servir a aba "Perdas declaradas" de Movimentações: a lista com a **situação** de cada perda na contagem (Em aberto, Na contagem CT-0041, Maior que a saída, Cancelada) e os quatro cartões do topo. A situação e o alerta da decisão 107 são fatos da contagem, por isso as rotas ficam neste módulo, lendo o `inventory` pelo contrato da Inventory 35.

## 2. Escopo

**Dentro do escopo**
- `GET /stock-count/declared-losses`: lista paginada com as canceladas, filtros e situação.
- `GET /stock-count/declared-losses/summary`: cartões e a lista de pessoas do filtro.
- Extrair do relatório (Stock-Count 18) o cálculo de consumo real e perda declarada por insumo e janela, para a lista e o resumo usarem a mesma regra.

**Fora do escopo**
- Declarar, corrigir e cancelar: seguem nas rotas da Inventory 29 (`/inventory/declared-losses`).
- Histórico de correções da gaveta H05 e nome do aparelho: pendentes (Inventory 35 §2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/schemas/declared_losses.py` | criar | §5 |
| `backend/src/modules/stock_count/services/declared_losses.py` | criar | Lista, situação e resumo (§6) |
| `backend/src/modules/stock_count/services/report.py` | alterar | Extrair `consumption_and_losses` (§6.3) e usá-la em `_items` |
| `backend/src/modules/stock_count/database/repository.py` | alterar | `counted_rounds_of_items` e `last_completed_execution` (§6.4) |
| `backend/src/modules/stock_count/routers/declared_losses.py` | criar | As duas rotas, com `member_dependency` |
| `backend/src/main.py` | alterar | Montar o router |
| `backend/src/modules/stock_count/README.md` | alterar | Linhas de `routers/`, `schemas/` e `services/` |
| `backend/tests/modules/stock_count/test_declared_losses_view_api.py` | criar | §10 |

Conferido no código (2026-12-03): o relatório calcula `real` (linhas do livro fora de `_ENTRIES`, na faixa `(ledger_marker_end anterior, ledger_marker_end]`) e `lost` (`get_declared_losses` entre o marco anterior e o atual) em `_items`; `previous_rounds` acha a rodada viva da contagem anterior concluída e não estornada; `last_complete_cut` só olha as completas; o código da execução é `format_code(code_number)`; o router das execuções usa `member_dependency` (cozinheiro `403 FORBIDDEN_ROLE`) e `AdminContext` onde só o admin entra.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /api/v1/stock-count/declared-losses?search&item_id&actor_id&cause&occurred_from&occurred_to&page&page_size` | admin, estoquista | `200`, paginada; `DeclaredLossViewAdminOut` para o admin, `DeclaredLossViewOut` para o estoquista. Canceladas incluídas. Mais nova primeiro |
| `GET /api/v1/stock-count/declared-losses/summary` | admin, estoquista | `200`; `LossesSummaryAdminOut` para o admin, `LossesSummaryOut` para o estoquista |

Erros: `422 VALIDATION_ERROR` (período invertido, busca acima de 120 caracteres, causa fora da lista), `403 FORBIDDEN_ROLE` (cozinheiro). Sem cache (`Cache-Control: no-store`, como o resto do módulo).

## 5. Schemas

```python
class LossSituation(StrEnum):
    OPEN = "open"            # the window of the item is still open
    COUNTED = "counted"      # a validated count explained it
    EXCEEDS = "exceeds"      # counted, and the losses of that item in that window are larger than what left (decision 107)
    CANCELLED = "cancelled"


class LossCountRefOut(BaseModel):
    id: uuid.UUID
    code: str  # "CT-0041"


class LossItemViewOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit
    category_name: str


class DeclaredLossViewOut(BaseModel):
    id: uuid.UUID
    item: LossItemViewOut
    quantity: Decimal  # as typed, 3 places
    unit: Unit
    cause: LossCause
    occurred_at: datetime
    notes: str | None
    actor_id: uuid.UUID
    actor_name: str
    from_device: bool
    reference: LossCountRefOut | None  # the order cancelled with a loss
    created_at: datetime
    can_edit: bool
    situation: LossSituation
    count: LossCountRefOut | None  # the count that explained it; None when open or cancelled
    cancelled_at: datetime | None
    cancelled_by_name: str | None


class DeclaredLossViewAdminOut(DeclaredLossViewOut):
    estimated_value: Decimal | None


class LossActorOut(BaseModel):
    id: uuid.UUID
    name: str


class LossesSummaryOut(BaseModel):
    since: datetime | None       # cut of the last validated count, not reversed; None = never counted
    open_count: int              # losses not cancelled after `since`
    open_items: int              # distinct items among them
    top_cause: LossCause | None  # most frequent cause in the current month, local time
    month: str                   # "2026-11": the month of top_cause
    exceeding_count: int         # items of the last validated count whose losses are larger than what left
    last_count: LossCountRefOut | None
    actors: list[LossActorOut]   # the people filter


class LossesSummaryAdminOut(LossesSummaryOut):
    open_value: Decimal          # sum of estimated_value of the open ones, 2 places; a loss without cost counts zero


class ListDeclaredLossesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")
    search: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = None
    item_id: uuid.UUID | None = None
    actor_id: uuid.UUID | None = None
    cause: LossCause | None = None
    occurred_from: AwareDatetime | None = None   # inclusive
    occurred_to: AwareDatetime | None = None     # exclusive; must be after occurred_from
```

`reference` reusa `LossCountRefOut` (id e código), o mesmo par do `MovementReferenceOut`.

## 6. Especificação técnica

### 6.1. Lista

1. `list_declared_loss_rows(filters=..., include_cancelled=True, offset, limit)` da Inventory 35.
2. Situação de cada linha:
   - `cancelled_at` → `cancelled`, `count = None`.
   - Senão, a **contagem que a explicou**: entre as rodadas vivas com marco (`marked_at` e `ledger_marker_end` preenchidos) de execuções `completed`, não estornadas, com o insumo `counted`, a de menor `marked_at` com `marked_at >= occurred_at`. Sem ela → `open`.
   - Com ela → `counted`, ou `exceeds` quando, nessa janela, `lost > real` (§6.3). A janela começa na rodada anterior do mesmo insumo na mesma lista (ou desde sempre).
3. Uma chamada de `consumption_and_losses` por execução distinta da página.
4. `estimated_value` só no schema do admin.

### 6.2. Resumo

- `since`: o corte (`cut_at`, ou `submitted_at` nas antigas) da última execução `completed` não estornada, de qualquer completude (`last_completed_execution`).
- `open_count`, `open_items` e `open_value`: `list_declared_loss_rows` sem paginação, com `occurred_from = since` (exclusivo: filtre `occurred_at > since` no serviço) e sem canceladas.
- `top_cause` e `month`: mês corrente em `DEFAULT_TIMEZONE`, perdas não canceladas; a causa mais frequente; empate pela ordem de `LossCause`. Sem perdas no mês, `None`.
- `exceeding_count` e `last_count`: a mesma execução de `since`. Para os insumos contados nela com marco, `consumption_and_losses`; conta os que têm `lost > 0` e `lost > real`. Sem execução, `0` e `None`.
- `actors`: `list_declared_loss_actors`.

### 6.3. `consumption_and_losses` (em `report.py`)

```python
@dataclass(frozen=True, slots=True)
class ItemWindow:
    start: datetime | None       # marked_at of the previous round; None = since ever
    end: datetime                # marked_at of this round
    ledger_after: int            # ledger_marker_end of the previous round, 0 without one
    ledger_until: int            # ledger_marker_end of this round


async def consumption_and_losses(
    session: AsyncSession, ctx: SecurityContext, windows: Mapping[uuid.UUID, ItemWindow]
) -> dict[uuid.UUID, tuple[Decimal, Decimal]]:
    """(real, lost) by item, in the base unit: what the ledger took out of the item in the window,
    entries left out (_ENTRIES), and what was declared lost in it (count decisions 106 and 116)."""
```

`_items` passa a usá-la para `real` e `lost`, sem mudar o que devolve. `real_value` continua calculado em `_items` a partir dos mesmos totais.

### 6.4. Repositório

- `counted_rounds_of_items(session, *, company_id, item_ids) -> list[CountedRound]`: `(item_id, execution_id, code_number, marked_at, ledger_marker_end)` das rodadas vivas com marco, de itens `counted`, em execuções `completed` e não estornadas; ordem `item_id`, `marked_at`.
- `last_completed_execution(session, *, company_id) -> StockCountExecution | None`: maior corte entre as `completed` não estornadas; empate pelo maior `code_number`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As rotas ficam no `stock_count` | A situação e o alerta da 107 vêm das rodadas e do livro na janela da contagem; o `inventory` não pode ler este módulo |
| D2 | O alerta "Maior que a saída" é por insumo e janela, e aparece em cada perda dele nessa janela | A 107 compara a soma declarada com o consumo real; o frame H01 marca a linha da perda |
| D3 | "Semana aberta" começa no corte da última contagem validada, completa ou parcial | O cartão diz "desde o corte de 29/11"; a última contagem é a que o estoquista conhece |
| D4 | O estoquista vê a situação, inclusive "Maior que a saída", sem valores | O frame H02 mostra a situação; a 138 tira só os R$ |
| D5 | A lista traz as canceladas sempre | O frame mostra "Cancelada" na mesma lista e não tem filtro para escondê-las |
| D6 | `actors` vem no resumo | O filtro "Todas as pessoas" precisa só de id e nome, e o resumo já é lido ao abrir a aba |

## 8. Ajustes em outras specs

- Stock-Count 18 (concluída): nota de revisão sobre a extração de `consumption_and_losses`.

## 9. Critérios de aceite

- [x] As duas rotas respondem conforme o §4, com o schema escolhido pelo papel; nenhum campo de valor para o estoquista.
- [x] Os casos do §10 passam; os casos 04 a 17 da Stock-Count 18 seguem verdes.
- [x] Suíte completa do backend verde, `alembic check` limpo (sem migração).

## 10. Casos de teste

**`tests/modules/stock_count/test_declared_losses_view_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Perda depois da última contagem do insumo | `open`, `count = None` |
| 02 | Perda antes do marco da contagem validada CT-0041 | `counted`, `count.code = "CT-0041"` |
| 03 | Duas contagens validadas do insumo; perda entre as duas | A segunda |
| 04 | Perda na janela de uma contagem estornada | A contagem seguinte não estornada, ou `open` sem ela |
| 05 | 2 kg declarados, consumo real de 1 kg na janela | `exceeds`, nas duas perdas do insumo na janela |
| 06 | Perda cancelada | `cancelled`, com `cancelled_by_name`; `can_edit = False` |
| 07 | Filtros: busca, causa, pessoa e período; período invertido | Só o recorte; `422 VALIDATION_ERROR` |
| 08 | Admin e estoquista | `estimated_value` só para o admin |
| 09 | Resumo sem contagem validada | `since = None`; todas as não canceladas contam; `last_count = None`, `exceeding_count = 0` |
| 10 | Resumo com contagem validada | `since` = corte; `open_count`, `open_items` e `open_value` só depois do corte, sem canceladas |
| 11 | Causa mais comum, com empate | A primeira na ordem de `LossCause`; `month` no fuso local |
| 12 | `exceeding_count` da última contagem | Só os insumos com perda maior que o consumo |
| 13 | `actors` | Pessoas da empresa que declararam, por nome |
| 14 | Cozinheiro | `403 FORBIDDEN_ROLE` nas duas rotas |
| 15 | Outra empresa | Perdas e contagens da outra empresa fora |
| 16 | Página com perdas de duas contagens diferentes | Uma chamada de `consumption_and_losses` por contagem; situação certa nas duas |
| 17 | Perda de OP cancelada (`declare_losses`) | `reference` com id e código da OP |
