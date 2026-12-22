# Inventory 27 — Leituras para contagens: marcador do livro-razão, fardos e insumos ativos

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Backend (FastAPI) |
| Dependências | — (Inventory 01 a 26 concluídas) |
| Bloqueia     | Stock-Count 02, Stock-Count 04, Stock-Count 05, Stock-Count 06 |
| Referência   | [Acordo do `stock-count`](../../../docs/stock-count/ACORDO.md) decisões 5, 6, 16, 22 e 28 e fato F4; [roteiro de ordem](../../stock-count/README.md) |

> **Revisão 1 (2026-11-25) — implementação:** (1) `get_stock_markers` **não** pesquisa os insumos antes (o §6.2 dizia "pesquisam primeiro os insumos da empresa"): a própria consulta de `get_latest_markers` parte de `inventory_items` filtrado pela empresa e pelos ids, então decide quem é ausente e lê os três valores numa instrução só, como pedem o D2 e o caso 06. `get_item_packages` mantém a pesquisa prévia (precisa do `[]` dos insumos sem fardo). (2) Nos casos 01 e 03, a entrada e a saída são linhas `stock_adjustment` (positiva e negativa) inseridas pela fixture `add_movement`; o que o caso prova é o `entry_number` maior com o mesmo saldo. (3) Nenhum teste existente monta `StockItemInfo` à mão (conferido com `grep`), então nenhum precisou de `sku=None`.

> **Revisão 2 (2026-12-22) — Ajuste de custo (Inventory 60 §6.4):** o `entry_number` do marcador passa a ser o da última linha que **não** é `cost_adjustment`; saldo e custo médio seguem vindo da última linha de todas, na mesma instrução. `get_lines_since` deixa de fora as linhas `cost_adjustment`. Assim, ajustar o custo não força recontagem numa contagem aberta, e a baixa usa o custo ajustado.

---

## 1. Objetivo

O módulo `stock_count` só lê o estoque (decisão 1 do acordo) e precisa de quatro leituras que o `inventory/public.py` ainda não dá:

1. o **marcador do livro-razão** de cada insumo (`entry_number` da última linha) junto do saldo e do custo médio **da mesma linha**, para detectar "movimento durante a contagem" (decisão 6, cenário T21: uma entrada seguida de uma saída deixa o mesmo saldo e um marcador diferente);
2. as **fardos** de cada insumo (nome, fator, situação), para converter a medição digitada (decisão 5);
3. os ids dos **insumos ativos** da empresa, por categoria, na ordem em que a contagem os congela (decisão 22);
4. o **SKU** no `StockItemInfo`, que o snapshot do item da contagem guarda.

Tudo só leitura: sem trava, sem `commit`, sem escrita no livro-razão.

## 2. Escopo

**Dentro do escopo**
- `StockMarker` e `get_stock_markers`; `ItemPackageInfo` e `get_item_packages`; `list_active_item_ids`; campo `sku` em `StockItemInfo`; funções de repositório; reexportação no `public.py`; teste de arquitetura; linha no contrato da regra `backend-architecture.md` §4.

**Fora do escopo**
- Coluna de versão no insumo e qualquer escrita (o acordo adiou a barreira por versão, decisão 2). Leitura de lotes (o `list_lots` e o `get_lots` já são públicos). Filtro por categoria **de nome** (a seleção por categoria usa ids, que a tela já tem de `list_category_options`). Migração: nenhuma.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/count_reads.py` | criar | `StockMarker`, `ItemPackageInfo` e as três funções (§6.2) |
| `backend/src/modules/inventory/services/stock_items.py` | alterar | `sku` em `StockItemInfo` e em `get_stock_items` (§6.3) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `get_latest_markers`, `get_packages_of_items`, `list_active_item_ids` (§6.1) |
| `backend/src/modules/inventory/public.py` | alterar | Reexporta os nomes novos e os soma ao `__all__` (§6.4) |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` ganha os cinco nomes (§6.4) |
| `backend/tests/modules/inventory/test_count_reads.py` | criar | Casos 01 a 12 |
| `.agent/rules/backend-architecture.md` | alterar | Linha do contrato do `inventory` em §4 (§8) |

Conferido no código (2026-11-24):
- O último lançamento de cada insumo sai de `_latest_of_each_item` (`repository.py:316-327`), um `LATERAL` que seleciona só `balance_after` e `average_cost_after`; `get_stock_snapshots` (`:328`) e a lista de insumos dependem desses nomes de coluna. A spec **não altera** esse lateral: cria uma consulta própria que também lê `entry_number` (D1).
- `StockMovement.entry_number` é `BigInteger Identity(always=True)`, único, e o índice `ix_stock_movements_item_entry` está em `(item_id, entry_number)` (`model.py:214, 251`).
- `InventoryItemPackage` tem `name`, `factor` `Numeric(14,4)` e `is_active` (`model.py:163-176`); os fardos já vêm por `selectinload` em `get_items_by_ids(...)` (`repository.py:228`).
- `StockItemInfo` (`stock_items.py:18-38`) não traz `sku`; o model tem `sku: String(40) | None` e `category_id` (`model.py`, `InventoryItem`).
- O contrato público é conferido por `tests/test_architecture.py:252-260` (`INVENTORY_PUBLIC_API`), que exige igualdade exata do `__all__`.
- Os leitores atuais de `StockItemInfo` (`recipes`, `production`, `sales`) constroem o DTO só pela função `get_stock_items`; acrescentar um campo no fim não os quebra (mesmo caminho da Inventory 24, revisão 1).

## 4. Contrato

Nenhuma rota. Só o `public.py` (§6.4), com a regra de sempre: funções expostas **não fazem `commit`** e nunca devolvem model do ORM.

## 5. Schemas (DTOs, `dataclass(frozen=True, slots=True)`)

| DTO | Campos |
|-----|--------|
| `StockMarker` | `item_id`, `entry_number: int` (0 sem lançamentos), `balance: Decimal` (base), `average_cost: Decimal \| None` (por unidade base, 8 casas) |
| `ItemPackageInfo` | `id`, `item_id`, `name`, `factor: Decimal` (unidades base por fardo, 4 casas), `is_active: bool` |
| `StockItemInfo` | ganha `sku: str \| None` (no fim do dataclass) |

## 6. Especificação técnica

### 6.1. `database/repository.py`

```python
async def get_latest_markers(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, Decimal, Decimal | None]]:
    """(entry_number, balance_after, average_cost_after) of the last ledger line of each item,
    read in ONE statement so the three values belong to the same line. Items of the company
    without lines map to (0, 0, None); ids of other companies are absent."""
```

`LATERAL` próprio (o do `get_stock_snapshots` fica intacto) que ordena por `entry_number DESC LIMIT 1` e seleciona `entry_number`, `balance_after`, `average_cost_after`, com `outerjoin(latest, true())` sobre `InventoryItem` filtrado por `company_id` e `id IN :ids`.

`get_packages_of_items(session, *, company_id, item_ids) -> list[InventoryItemPackage]`: fardos do conjunto, `company_id` filtrado, ordenadas por `(item_id, normalized_name)`.

`list_active_item_ids(session, *, company_id, category_ids: list[UUID] | None, limit: int) -> list[UUID]`: `InventoryItem.is_active` na empresa, com `join` em `inventory_categories` quando há `category_ids` (`category_id IN :ids`), ordenado por `inventory_categories.normalized_name` (a categoria tem a coluna, `model.py:76-86`), depois `InventoryItem.normalized_name` e por fim `InventoryItem.id`; `LIMIT :limit`. O `join` com a categoria é sempre feito (a ordem depende dela), e a empresa é filtrada nos dois lados.

### 6.2. `services/count_reads.py`

```python
async def get_stock_markers(session, ctx: TenantContext, item_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, StockMarker]:
    """The ledger marker of each item with its balance and average cost, from the same line. Reads
    only (no lock, no commit). A reader that needs consistency compares markers: a changed
    `entry_number` means a line was written, even if the balance came back to the same value."""

async def get_item_packages(session, ctx: TenantContext, item_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, list[ItemPackageInfo]]:
    """Packages of each item, active or not, by name. Items of the company without packages map to [];
    ids of other companies are absent."""

async def list_active_item_ids(session, ctx: TenantContext, *, category_ids: Collection[uuid.UUID] | None = None, limit: int = 1000) -> list[uuid.UUID]:
    """Ids of the company's active items (any kind), optionally in the given categories, by category
    name then item name. `limit` bounds the answer: a caller that must refuse an oversized selection
    asks for its maximum plus one."""
```

As funções filtram por `ctx.company_id` (ids de outra empresa ficam de fora). `get_stock_markers` e `get_item_packages` pesquisam primeiro os insumos da empresa (`get_items_by_ids` sem categoria) para decidir quem é "ausente"; `get_stock_markers` devolve inativos também (a contagem pode ter congelado um insumo que depois foi inativado).

### 6.3. `services/stock_items.py`

`StockItemInfo` ganha `sku: str | None` **no fim** do dataclass; `get_stock_items` preenche com `item.sku`.

### 6.4. `public.py` e teste de arquitetura

Reexportar `StockMarker`, `ItemPackageInfo`, `get_stock_markers`, `get_item_packages` e `list_active_item_ids` (de `services.count_reads`), com o comentário "Reads for the stock count module (Inventory 27)" e os mesmos nomes no `__all__`. `INVENTORY_PUBLIC_API` em `tests/test_architecture.py` soma os cinco nomes; nenhum model é exportado.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Consulta nova para o marcador, sem mexer no `_latest_of_each_item` | O lateral é compartilhado pela lista, pelo detalhe e pelo resumo (Transactions 01, D3); acrescentar coluna ali custaria nas três sem necessidade |
| D2 | Saldo, custo e marcador na **mesma** linha, numa consulta | Duas consultas em `READ COMMITTED` podem pegar linhas diferentes e esconder a mudança (T21) |
| D3 | Sem coluna de versão e sem trava | A Contagem não escreve (decisão 1); detecção por marcador basta e não toca os escritores do livro-razão |
| D4 | `list_active_item_ids` recebe `limit` | A contagem recusa seleção acima de 1000 itens sem carregar o resto |
| D5 | `sku` no fim do dataclass | Compatível com quem constrói o DTO só por `get_stock_items` |
| D6 | O marcador devolve inativos | O insumo pode ser inativado depois de congelado na execução |

## 8. Ajustes em outras specs e regras

- **Testes existentes:** `test_architecture.py` (`INVENTORY_PUBLIC_API`) muda de propósito; os testes de `recipes`, `production` e `sales` que montam `StockItemInfo` à mão (se houver) precisam do argumento `sku` (procurar com `grep -rn "StockItemInfo(" backend/tests`); o campo novo não tem valor padrão para manter o dataclass honesto, então esses testes passam `sku=None`.
- `rules/backend-architecture.md` §4, contrato do `inventory`: nova linha "Leituras para contagens, para o `stock_count` (Inventory 27): DTOs `StockMarker`, `ItemPackageInfo`; funções `get_stock_markers`, `get_item_packages`, `list_active_item_ids`; `StockItemInfo.sku`. Implementação em `services/count_reads.py`."
- `inventory/README.md` de código: sem mudança (a subpasta `services/` já está indexada).

## 9. Critérios de aceite

- [x] `get_stock_markers` devolve, numa consulta, `entry_number`, saldo e custo médio da última linha de cada insumo; insumo sem lançamentos dá `(0, 0, None)`.
- [x] Uma entrada seguida de uma saída que devolve o saldo ao mesmo valor muda o `entry_number` (T21).
- [x] `get_item_packages` traz ativas e inativas, por nome, `[]` para insumo sem fardo, e deixa de fora ids de outra empresa.
- [x] `list_active_item_ids` respeita ativos, categorias, ordem (categoria, nome) e `limit`.
- [x] `StockItemInfo.sku` preenchido; `recipes`, `production` e `sales` seguem verdes.
- [x] `test_architecture` verde; nenhum model exportado; `check_harness.py` limpo.
- [x] Casos da §10 e a suíte completa do backend (`TEST_DB=local uv run pytest`) verdes.

## 10. Casos de teste

**`test_count_reads.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Insumo com três lançamentos | `entry_number` da última linha; saldo e custo iguais aos de `get_stock_snapshots` |
| 02 | Insumo sem lançamentos | `StockMarker(entry_number=0, balance=0, average_cost=None)` |
| 03 | Entrada de 2 kg e saída de 2 kg depois da leitura | Saldo igual, `entry_number` maior (T21) |
| 04 | Id de outra empresa na lista | Ausente do resultado; o da empresa A presente |
| 05 | Insumo inativo | Presente em `get_stock_markers` |
| 06 | Dez insumos numa chamada | Uma única consulta SQL (contagem de comandos no evento `before_cursor_execute`) |
| 07 | `get_item_packages` com uma ativa e uma inativa | As duas, por nome, com `factor` e `is_active` |
| 08 | Insumo sem fardo; id de outra empresa | `[]` para o primeiro; ausente o segundo |
| 09 | `list_active_item_ids` sem filtro com um inativo | Só os ativos, por categoria e depois nome |
| 10 | Filtro por categoria da empresa A e por categoria da B | Só os da A; a categoria da B não traz nada |
| 11 | `limit=2` com cinco ativos | Dois ids, os primeiros da ordem |
| 12 | `get_stock_items` com e sem SKU | `sku` preenchido; `None` |
