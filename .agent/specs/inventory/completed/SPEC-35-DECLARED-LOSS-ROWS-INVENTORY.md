# Inventory 35 — Leitura das perdas declaradas para a aba de Movimentações

> **Revisão final (2026-12-07):** removida pela decisão 164 ([Stock-Count 30](../../stock-count/completed/SPEC-30-CYCLE-CMV-REPORT-STOCK-COUNT.md) §6.8): `get_declared_losses`, `list_declared_loss_rows`, `list_declared_loss_actors` e os tipos só deles saíram do `public.py`.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 29 |
| Bloqueia     | Stock-Count 27, Transactions 20 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 105, 106 e 138; Figma H01, H02 e H05 ([links](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md), rodada 3, seção H); decisão do usuário de 2026-12-03 (spec de backend sem histórico) |

---

> **Revisão 1 (2026-12-03) — implementação:** aprovada pelo usuário em 2026-12-03, com as duas recomendações ("Aparelho" ou "App" no lugar do nome do aparelho; semana aberta desde a última contagem validada, na Stock-Count 27). `_averages`, `_estimated` e `_can_edit` saíram de `_outs` e servem às duas leituras; `_outs` responde igual. Fora da lista: nada. Sem `ruff` no projeto (o CI do backend roda só o pytest).

## 1. Objetivo

Dar ao módulo da contagem uma leitura das perdas declaradas com tudo o que a aba "Perdas declaradas" mostra e que a rota da Inventory 29 não traz: as canceladas, a categoria do insumo, de onde veio (aparelho ou app), o filtro por causa e a busca pelo nome do insumo.

## 2. Escopo

**Dentro do escopo**
- Função pública `list_declared_loss_rows`: filtros, paginação opcional, canceladas opcionais e o valor estimado calculado.
- Função pública `list_declared_loss_actors`: quem já declarou, para o filtro "Todas as pessoas".

**Fora do escopo**
- Rota HTTP nova. A aba lê pelas rotas da [Stock-Count 27](../../stock-count/completed/SPEC-27-DECLARED-LOSSES-VIEW-STOCK-COUNT.md), que somam a situação na contagem. A rota `GET /inventory/declared-losses` da Inventory 29 não muda.
- **Histórico de correções** (gaveta H05): pede tabela de eventos e migração. Fica pendente por decisão do usuário (2026-12-03) e registrado no `SUMMARY.md` do `inventory`.
- **Nome do aparelho** ("Bancada quente"): o `inventory` guarda só o `device_id` e não pode ler o `operational`, que depende dele. A linha diz só se veio de um aparelho (D2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/declared_losses.py` | alterar | `LossRowFilters`, `DeclaredLossRow`, `list_declared_loss_rows`, `list_declared_loss_actors` (§6) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `declared_loss_rows` e `declared_loss_actors` (§6.3) |
| `backend/src/modules/inventory/public.py` | alterar | Exportar as quatro novas entradas |
| `backend/tests/test_architecture.py` | alterar | Aceitar as quatro entradas no contrato do `inventory` |
| `backend/tests/modules/inventory/test_declared_loss_rows.py` | criar | §10 |
| `backend/src/modules/inventory/README.md` | alterar | Linha do contrato, se a tabela de `services/` citar as funções |

Conferido no código (2026-12-03): `list_declared_losses` do repositório filtra item, pessoa e período e esconde as canceladas; `_closed` decide a janela fechada pelo `last_counted_at` do insumo; `_outs` calcula o valor estimado pelo custo médio de `get_latest_markers`; a tabela guarda `cancelled_at`, `cancelled_by_name` e `device_id` (texto). O `InventoryItem` tem `normalized_name`, e a busca das categorias usa `normalize_name` com `escape_like`.

## 4. Contrato da API

Sem rota nova nem mudança de rota. O contrato é o do `public.py` (§6.1).

## 5. Schemas

Sem schema Pydantic novo: as entradas são `dataclass` do serviço, como `DeclaredLossInfo`.

## 6. Especificação técnica

### 6.1. Contrato (`public.py`)

```python
@dataclass(frozen=True, slots=True)
class LossRowFilters:
    search: str | None = None          # part of the item name, accents and case ignored
    item_id: uuid.UUID | None = None
    actor_id: uuid.UUID | None = None
    cause: LossCause | None = None
    occurred_from: datetime | None = None  # inclusive
    occurred_to: datetime | None = None    # exclusive
    include_cancelled: bool = False


@dataclass(frozen=True, slots=True)
class DeclaredLossRow:
    loss_id: uuid.UUID
    item_id: uuid.UUID
    item_name: str
    item_unit: Unit             # display unit of the item
    category_name: str
    quantity: Decimal           # as typed, 3 places
    unit: Unit                  # as typed
    base_quantity: Decimal      # base unit
    cause: LossCause
    occurred_at: datetime
    notes: str | None
    actor_id: uuid.UUID
    actor_name: str
    from_device: bool           # declared on an operational device (Operational 09)
    reference_id: uuid.UUID | None
    reference_code: str | None  # the order cancelled with a loss (decision 92)
    created_at: datetime
    cancelled_at: datetime | None
    cancelled_by_name: str | None
    can_edit: bool              # for who asks, now (decision 106); False once cancelled
    estimated_value: Decimal | None  # at the average cost of now, 2 places; the caller decides who sees it


async def list_declared_loss_rows(
    session: AsyncSession, ctx: SecurityContext, filters: LossRowFilters, *, offset: int | None = None, limit: int | None = None
) -> tuple[list[DeclaredLossRow], int]:
    """Newest first (occurred_at desc, id). Without offset and limit, every matching row: the
    summary of a week or a month. Never commits."""


async def list_declared_loss_actors(session: AsyncSession, ctx: SecurityContext) -> list[tuple[uuid.UUID, str]]:
    """Who declared at least one loss, cancelled ones included, by name. The name is the most
    recent one the person declared with."""
```

### 6.2. Regras

- `can_edit` reaproveita a regra do `_outs` (admin, ou quem declarou com a janela aberta) e vira `False` quando `cancelled_at` existe.
- `estimated_value` reaproveita o cálculo do `_outs` (`get_latest_markers`, `round_half_up` em `MONEY_PLACES`). Extraia o trecho de `_outs` para uma função privada usada pelos dois, sem mudar o que `_outs` devolve.
- `search`: `normalize_name(search)` com `escape_like`, `ilike` em `InventoryItem.normalized_name`, como na busca das categorias. Vazia ou só espaços é ignorada.
- `from_device = device_id is not None`.

### 6.3. Repositório

`declared_loss_rows(session, *, company_id, filters, offset, limit) -> tuple[list[tuple[StockDeclaredLoss, InventoryItem, str]], int]`, com o nome da categoria por `join`. Mesma ordem e mesmos filtros de período de `list_declared_losses`; `include_cancelled=False` mantém `cancelled_at IS NULL`. O total conta com os mesmos filtros.

`declared_loss_actors(session, *, company_id)`: `DISTINCT ON (created_by)` com o `actor_name` da perda de `created_at` mais recente, depois ordenado por nome.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Leitura no contrato, sem rota HTTP nova | A situação na contagem e o alerta "Maior que a saída" são da contagem, que lê o `inventory`. Uma rota só, na Stock-Count 27, evita duas chamadas por página |
| D2 | `from_device` no lugar do nome do aparelho | O nome vive no `operational`, que importa o `inventory`. A tela mostra "Aparelho" ou "App". Guardar o nome na perda pede migração e mudança no aparelho; fica como pendência |
| D3 | O valor estimado sai sempre na `dataclass` | Quem expõe decide pelo papel (decisão 138). Assim o resumo da semana soma sem outra consulta |
| D4 | Sem paginação devolve tudo | O resumo lê uma semana e um mês de perdas, poucas linhas por empresa |

## 8. Ajustes em outras specs

- Inventory 29 (concluída): nota de revisão citando esta leitura no contrato.

## 9. Critérios de aceite

- [x] As quatro entradas exportadas no `public.py` e aceitas no `test_architecture.py`.
- [x] Os casos do §10 passam; a suíte do `inventory` segue verde.
- [x] `GET /inventory/declared-losses` responde igual a antes (casos da Inventory 29 sem mudança).
- [x] Nenhuma migração nova; `alembic check` limpo.

## 10. Casos de teste

**`tests/modules/inventory/test_declared_loss_rows.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Três perdas em datas diferentes | Mais nova primeiro; total 3 |
| 02 | Uma cancelada, sem `include_cancelled` | Fora; com `include_cancelled`, dentro, com `cancelled_at` e `cancelled_by_name` e `can_edit = False` |
| 03 | Filtro por causa | Só a causa pedida |
| 04 | Busca "MUÇA" com o insumo "Queijo muçarela" | Encontrada; busca com `%` não vira curinga |
| 05 | Filtros por insumo, pessoa e período (início incluído, fim excluído) | Só as do recorte |
| 06 | `offset` e `limit` | A página pedida; total de todas |
| 07 | Declarada pelo aparelho e pelo app | `from_device` verdadeiro e falso |
| 08 | Categoria e unidade de exibição | `category_name` e `item_unit` do insumo |
| 09 | Insumo com custo médio e sem custo | `estimated_value` calculado; `None` sem custo |
| 10 | Estoquista que declarou, janela aberta e janela fechada | `can_edit` verdadeiro e falso; admin sempre verdadeiro |
| 11 | `list_declared_loss_actors` com duas pessoas, uma com perda cancelada | As duas, por nome |
| 12 | Outra empresa | Linhas e pessoas da outra empresa fora |
