# Transactions 03 — Histórico de movimentações e cards (`GET /movements`, `GET /movements/summary`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 02 |
| Bloqueia     | Transactions 05 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 1, 26, 27, 29 e 32; [documento do módulo](../../../docs/transactions/README.md) §8 e §9.1 |

> **Revisão 1 (2026-10-13) — busca sem índice (análise pré-aprovação, decisão do usuário):** a Transactions 01 não cria mais o índice de prefixo do código, que esta consulta nunca usaria (o `OR` com buscas "contém"). Sai o critério do `EXPLAIN`; D7 nova com `pg_trgm` como melhoria futura (acordo, decisão 29 revisada).

> **Revisão 2 (2026-10-13) — implementação:** (1) O critério "número fixo de consultas" ganhou um teste fora da tabela (`test_a_page_costs_a_fixed_number_of_queries`: 2 e 20 linhas, com um par estornado nas duas páginas, mesmo número de comandos SQL). (2) O builder em lote e as consultas de vínculo já vieram da Transactions 02 (revisão 2 de lá); esta spec acrescenta `list_ledger` e `summary_totals`. (3) `MOVEMENT_HISTORY_SEARCH_MAX_LENGTH = 120` em `constants.py`. (4) O card com soma zero sai `"0.00"`, nunca `"-0.00"`.

> **Revisão 3 (2026-10-29) — Produção (Transactions 11):** `MovementOut` ganha `origin` e `reference`; filtro `origin` e busca pelo código da OP no histórico; Entrada de produção (`production_output`) fora dos cards.

> **Revisão 4 (2026-12-04) — F18 da verificação ponta a ponta, aprovada pelo usuário:** `reversals_count` conta **estornos, não linhas**. O estorno feito à mão conta 1 por linha; o estorno de um documento (contagem, lançamento de vendas), que grava uma linha por linha desfeita, conta 1 por documento (`origin` + `reference_id`). A troca de unidade base segue fora (D4).


> **Revisão 5 (2026-12-05) — Inventory 40:** o período (`created_from`, `created_to`) de `GET /inventory/movements` e de `GET /inventory/movements/summary` filtra pela data do fato (`effective_at`), não pela do lançamento. Os nomes dos parâmetros não mudam. A lista ganha `include_reversals` (com `movement_type`, traz também os estornos de linhas daquele tipo). O caso 19 passa a contar o estorno na data do fato da original (D3 da Inventory 40).
---

## 1. Objetivo

Ler o livro-razão: histórico paginado e filtrável de todos os lançamentos da empresa e os números dos quatro cards da página de Movimentações, só para admin e estoquista.

## 2. Escopo

**Dentro do escopo**
- `GET /api/v1/inventory/movements` (filtros, busca por código, paginação, mais recente primeiro).
- `GET /api/v1/inventory/movements/summary` (cards do período, líquidos de estorno).
- `build_movement_out` em lote (Transactions 02 §6.3) sem uma consulta por linha.

**Fora do escopo**
- Índices: os da série estão na Transactions 01 (D4 de lá); a busca não tem índice próprio (D7).
- Comparação "vs. ontem", ajustes nos cards, quantidade somada (decisões 1 e 27; acordo §7).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `ListMovementsQuery`, `MovementsSummaryQuery`, `MovementsSummaryOut` (§5) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `list_movements`, `get_summary`, `build_movement_outs` (lote) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `list_ledger`, `reversal_links`, `summary_totals` (§6) |
| `backend/src/modules/inventory/routers/movements.py` | alterar | As duas rotas `GET` (rota fixa `/movements/summary` antes de qualquer rota com `{movement_id}`) |
| `backend/tests/modules/inventory/test_movements_list.py` | criar | Casos 01 a 16 |
| `backend/tests/modules/inventory/test_movements_summary.py` | criar | Casos 17 a 23 |

Conferido no código: `escape_like` e `normalize_name` já existem (`repository.py`, `normalization.py`) e são usados na busca da lista de insumos; `PaginationParams`/`PaginatedResponse.build` em `core/schemas.py`; um só query model por rota (`api-contract` §4). Nenhum teste existente quebra.

## 4. Contrato da API

Admin e estoquista (`InventoryWriterContext`); cozinheiro: `403 FORBIDDEN_ROLE` nas duas rotas (decisão 32).

### 4.1. `GET /movements`

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `page`, `page_size` | int | `PaginationParams` (padrão 1 e 20; até 100) |
| `search` | string até 120 | Sem espaços nas pontas; vazio = sem filtro. Procura (por `OR`) no nome do insumo (sem acento e sem maiúsculas, como a lista de insumos), no SKU, no nome de quem lançou (`actor_name`, sem diferenciar maiúsculas) e no **código**: se o termo, sem um `MV-` inicial opcional, tiver de 4 a 8 caracteres hexadecimais, também casa com o começo do id (decisão 29) |
| `movement_type` | um dos 6 tipos | `purchase`, `production_use`, `waste`, `stock_adjustment`, `reversal`, `initial_balance` |
| `category_id` | UUID | Categoria do insumo (a "classificação" do requisito) |
| `item_id` | UUID | Um insumo |
| `created_from` | data e hora **com fuso** | Inclusive |
| `created_to` | data e hora **com fuso** | **Exclusive** (a tela manda 00:00 do dia seguinte) |

- Data sem fuso, `created_from >= created_to` ou parâmetro desconhecido: `422 VALIDATION_ERROR`.
- `category_id` ou `item_id` de outra empresa: lista vazia (nada é revelado).
- Ordem fixa: `entry_number` decrescente (mais recente primeiro).
- Resposta: `PaginatedResponse[MovementOut]` (Transactions 02 §5.2).

### 4.2. `GET /movements/summary`

Parâmetros: `created_from` e `created_to`, **obrigatórios**, mesmas regras da §4.1. Os outros filtros não existem nesta rota (decisão 27).

```json
{
  "success": true,
  "data": {
    "purchases_value": "2450.80",
    "production_use_value": "4821.30",
    "waste_value": "342.15",
    "reversals_count": 12
  }
}
```

| Campo | Cálculo, no período |
|-------|---------------------|
| `purchases_value` | Soma de `total_value` das Entradas **mais** os estornos de Entradas lançados no período (que têm valor negativo) |
| `production_use_value` | Mesma conta para Saídas, com o sinal invertido (resultado positivo) |
| `waste_value` | Mesma conta para Perdas, com o sinal invertido |
| `reversals_count` | Quantidade de estornos lançados no período cujo original **não** é saldo inicial (os estornos da troca de unidade base não contam) |

- Um estorno conta **na data do estorno** e **no tipo do original** (decisão 27). Por isso um card pode ficar negativo: estorno hoje de uma Entrada de ontem, sem Entradas hoje. O valor sai como está.
- Ajustes e saldos iniciais não entram nos cards.
- Período sem lançamentos: `"0.00"` e `0`.

## 5. Schemas

```python
class MovementPeriod(BaseModel):
    """created_from inclusive, created_to exclusive, both with a time zone (decision 26)."""

    model_config = ConfigDict(extra="forbid")

    created_from: AwareDatetime | None = None
    created_to: AwareDatetime | None = None

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.created_from and self.created_to and self.created_from >= self.created_to:
            raise field_error(type(self).__name__, ("created_to",), "O fim do período deve ser depois do início.", None)
        return self


class ListMovementsQuery(PaginationParams, MovementPeriod):
    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=120)] = None
    movement_type: MovementType | None = None
    category_id: uuid.UUID | None = None
    item_id: uuid.UUID | None = None


class MovementsSummaryQuery(MovementPeriod):
    created_from: AwareDatetime
    created_to: AwareDatetime


class MovementsSummaryOut(BaseModel):
    purchases_value: Decimal
    production_use_value: Decimal
    waste_value: Decimal
    reversals_count: int
```

`search` vazio vira `None` (validador igual ao de `ListItemsQuery`). `MovementType` vem do `model.py`.

## 6. Especificação técnica

### 6.1. `repository.list_ledger`

```python
CODE_TERM = re.compile(r"^(?:mv-)?([0-9a-f]{4,8})$", re.IGNORECASE)


async def list_ledger(session, *, company_id, query) -> tuple[list[LedgerRow], int]:
    """Lines of the company with item and category, newest first (entry_number)."""
    stmt = (
        select(StockMovement, InventoryItem, InventoryCategory)
        .join(InventoryItem, and_(InventoryItem.id == StockMovement.item_id, InventoryItem.company_id == company_id))
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
        .where(StockMovement.company_id == company_id)
    )
    if query.search:
        conditions = [
            InventoryItem.normalized_name.ilike(f"%{escape_like(normalize_name(query.search))}%", escape="\\"),
            InventoryItem.normalized_sku.ilike(f"%{escape_like(query.search.casefold())}%", escape="\\"),
            StockMovement.actor_name.ilike(f"%{escape_like(query.search)}%", escape="\\"),
        ]
        if match := CODE_TERM.match(query.search):
            prefix = match.group(1).lower()
            # No index: this branch sits in an OR with contains-searches (D7)
            conditions.append(func.substr(cast(StockMovement.id, Text), 1, 8).like(f"{prefix}%"))
        stmt = stmt.where(or_(*conditions))
    # movement_type, category_id, item_id: equality; created_from <= created_at < created_to
    ...
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(StockMovement.entry_number.desc()).limit(query.page_size).offset(query.offset)
```

- A busca lê as linhas da empresa (filtro por `company_id`) e aplica o `OR` a cada uma. Nenhum índice ajudaria esse `OR` (D7).
- `LedgerRow` = linha, insumo e categoria.

### 6.2. `build_movement_outs` (lote)

Para a página inteira, duas consultas extras, nunca uma por linha:

1. `reversal_links(ids)`: `id` e `reversal_of_id` das linhas cujo `reversal_of_id` está na página → `reversed_by` de cada linha.
2. Tipos dos originais das linhas de estorno da página (`movement_type` de cada `reversal_of_id`) → regra do `balance_after` nulo para os pares de saldo inicial (Transactions 02 §6.3).

`reversal_of.code` sai do próprio `reversal_of_id`, sem consulta. A Transactions 02 passa a chamar o mesmo builder com uma linha.

### 6.3. `repository.summary_totals`

```python
original = aliased(StockMovement)
effective_type = func.coalesce(original.movement_type, StockMovement.movement_type)
stmt = (
    select(effective_type, func.coalesce(func.sum(StockMovement.total_value), 0))
    .outerjoin(original, original.id == StockMovement.reversal_of_id)
    .where(
        StockMovement.company_id == company_id,
        StockMovement.created_at >= created_from,
        StockMovement.created_at < created_to,
        effective_type.in_(("purchase", "production_use", "waste")),
    )
    .group_by(effective_type)
)
```

- `purchases_value` = soma do grupo `purchase`; `production_use_value` e `waste_value` = soma do grupo com o sinal trocado. Grupo ausente = `0.00`.
- `reversals_count`: `count` das linhas `reversal` no período com `original.movement_type != 'initial_balance'`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `created_to` exclusivo | Intervalo semiaberto não perde o último segundo do dia nem conta a meia-noite duas vezes |
| D2 | `movement_type` aceita os seis tipos | O histórico mostra saldos iniciais e estornos; o filtro precisa alcançá-los |
| D3 | Filtro de categoria ou insumo de outra empresa devolve lista vazia, não `404` | É um filtro, não um recurso; nada é revelado |
| D4 | `reversals_count` exclui os estornos da troca de unidade base | O card conta correções de erro; a troca de unidade é outra operação |
| D5 | Card pode ficar negativo | Consequência direta de "líquido na data do estorno" (decisão 27); esconder o sinal falsearia a conta |
| D6 | Busca no `actor_name` sem tirar acento | Não há coluna normalizada nem `unaccent`; nomes de funcionários raramente são buscados sem acento. Registrado no `SUMMARY` como limitação |
| D7 | Busca sem índice próprio (revisão 1) | O Postgres só usa índice num `OR` se todos os ramos usarem; aqui três ramos são `ILIKE '%…%'`, dois deles em `inventory_items`. Separar a busca por código não serve: `cafe`, `beef` e `bead` são hexadecimais e "cafe" deixaria de achar "Café". Ler as linhas da empresa leva milissegundos no volume de um restaurante. Melhoria futura, se ficar lenta: índice de trigramas (`pg_trgm`, GIN) no nome, SKU, `actor_name` e código (acordo §7) |

## 8. Ajustes em outras specs

- Transactions 02: `get_movement_out` usa `build_movement_outs` com uma linha (nota de revisão ao concluir esta spec, se a 02 já estiver concluída).

## 9. Critérios de aceite

- [x] Filtros, busca e paginação conforme a §4.1; ordem por `entry_number` decrescente.
- [x] Busca por 4 caracteres do código encontra o lançamento.
- [x] Cards conforme a §4.2, líquidos de estorno e sem ajustes.
- [x] Cozinheiro recebe `403` nas duas rotas; empresa B não vê nada da A.
- [x] A lista de 20 linhas faz um número fixo de consultas (não cresce com a página).
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Cenário: empresa A com "Filé mignon" (Carnes) e "Arroz" (Secos), lançamentos pela rota da Transactions 02 em ordem conhecida; para datas, linhas inseridas com `created_at` explícito pelo `add_movement` ou `committed_company` (o `now()` empata dentro do `db_session`).

**`test_movements_list.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Sem filtros | Todas as linhas da empresa, mais recente primeiro, `meta` correto |
| 02 | `page_size=2`, `page=2` | Segunda página com as linhas certas |
| 03 | `movement_type=waste` | Só Perdas |
| 04 | `movement_type=reversal` | Só estornos (inclusive os da troca de unidade base) |
| 05 | `category_id` de Carnes | Só linhas do Filé mignon |
| 06 | `item_id` do Arroz | Só linhas do Arroz |
| 07 | `created_from`/`created_to` de um dia com linhas às 23:59:59 e às 00:00:00 do dia seguinte | A das 23:59:59 entra; a das 00:00:00 do dia seguinte fica fora |
| 08 | `created_to` sem fuso; `created_from` igual a `created_to` | `422 VALIDATION_ERROR` |
| 09 | `search=file` | Linhas do "Filé mignon" (sem acento e sem maiúsculas) |
| 10 | `search` com o SKU em minúsculas | Linhas do insumo do SKU |
| 11 | `search` com parte do nome do estoquista | Linhas lançadas por ele |
| 12 | `search` com os 4 primeiros caracteres do código, com e sem `MV-`, em minúsculas e maiúsculas | A linha do código está no resultado |
| 13 | `search=%` e `search=_` | Tratados como texto (sem curinga) |
| 14 | Linha estornada e o estorno dela | Original com `reversed_by` (id e código do estorno) e `is_reversible` `false`; estorno com `reversal_of` e `is_reversible` `false` |
| 15 | Saldo inicial estornado pela troca de unidade base e o estorno | Os dois com `balance_after` `null`; o novo saldo inicial com `balance_after` preenchido |
| 16 | Cozinheiro; admin da empresa B; `item_id` de um insumo da B com o admin da A | `403`; lista sem linhas da A; lista vazia |

**`test_movements_summary.py`**

| # | Caso | Esperado |
|---|------|----------|
| 17 | Período com Entrada de R$ 1.500,00, Saída de R$ 899,00 e Perda de R$ 50,00 | `purchases_value` `1500.00`, `production_use_value` `899.00`, `waste_value` `50.00`, `reversals_count` `0` |
| 18 | Mais um estorno da Saída no mesmo período | `production_use_value` `0.00`, `reversals_count` `1` |
| 19 | Estorno hoje de uma Entrada de ontem, sem Entradas hoje (período = hoje) | `purchases_value` negativo (`-1500.00`) |
| 20 | Ajustes `increase` e `decrease` no período | Nenhum card muda |
| 21 | Troca de unidade base no período | `reversals_count` não conta o estorno do saldo inicial |
| 22 | Sem `created_from` ou `created_to` | `422 VALIDATION_ERROR` |
| 23 | Cozinheiro; empresa B | `403`; números só da própria empresa |
