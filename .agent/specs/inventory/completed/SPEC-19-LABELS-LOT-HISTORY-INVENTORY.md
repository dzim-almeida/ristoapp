# Inventory 19 — Etiquetas, impressões e histórico do lote

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 18, Production 07 |
| Bloqueia     | Production 08, Production 10 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 65, 72, 74, 76, 77, 79, 80, 91; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 7; frames `535-2` e `537-2`; preview `Etiqueta da Sobra (Light).svg` |

> **Revisão 4 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 33](./SPEC-33-COOK-READS-MOVEMENTS-INVENTORY.md) fecha o histórico do lote ao cozinheiro.

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 31](./SPEC-31-PRODUCTION-OUTPUT-INVENTORY.md) soma os insumos do lote por insumo e lote, descontadas as devoluções das etiquetas lidas na OP.

> **Revisão 2 (2026-12-01) — série da contagem e da etiqueta:** `LabelOut` traz `label_code` ("OP-2026-084-3") e `PORTION_LABEL_PENDING` diz "Imprima a etiqueta antes de usar." (Inventory 30).

---

> **Revisão 1 (2026-11-05) — implementação:** (1) `LotInputOut.lots` usa `LotSourceOut` (lote ou "Sem lote" e quantidade), schema do próprio `inventory`: o `ConsumedLotOut` da Production 07 é do `production`, que o `inventory` não importa. (2) O histórico soma o saldo corrido na ordem do livro-razão (`entry_number`), não por `created_at`, que empata dentro de uma transação; os rótulos ficam em `services/labels.py` ("Consumo em OP" para `production_use` com origem de produção). (3) A impressão trava insumo, lote e porções nessa ordem, como a separação, e ignora `portion_id` repetido no mesmo pedido. (4) `stock_lot_label_prints` sem gatilho de somente-inserção: a aplicação só insere (a spec não pediu gatilho). Serviço em `services/labels.py` (a §3 listava `services/lots.py` para o histórico).

## 1. Objetivo

Entregar à tela tudo o que a etiqueta e a página do lote precisam:

1. os dados de cada etiqueta do lote (decisão 74), com a situação de cada porção e o histórico de impressão;
2. o registro de cada pedido de impressão, com os bloqueios de vencido, esgotado e porção usada ou substituída (decisão 77);
3. imprimir a sobra tira a porção de "Etiqueta pendente" (decisão 80);
4. o histórico do lote (para onde foi, com o rótulo "Consumo em OP", decisão 72) e a origem (insumos usados e de quais lotes vieram).

## 2. Escopo

**Dentro do escopo**
- Tabela `stock_lot_label_prints`.
- `GET /lots/{lot_id}/labels`, `POST /lots/{lot_id}/label-prints`, `GET /lots/{lot_id}/movements`, `GET /lots/{lot_id}/inputs`.

**Fora do escopo**
- O nome da empresa na etiqueta: vem da sessão no frontend (decisão 91).
- O link do QR: montado pelo frontend com o `id` do lote e o número da porção (D1, decisão 79).
- Desenho e impressão: UI 09 e Production 08 e 10.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `StockLotLabelPrint` (§6.1) |
| `backend/alembic/versions/<rev>_inventory_create_lot_label_prints.py` | criar | Tabela e índice |
| `backend/src/modules/inventory/database/repository.py` | alterar | `label_prints_summary`, `add_label_prints`, `lot_movements` (com saldo corrido), `lot_inputs` |
| `backend/src/modules/inventory/services/labels.py` | criar | Dados, bloqueios e registro (§6.2, §6.3) |
| `backend/src/modules/inventory/services/lots.py` | alterar | Histórico e origem (§6.4, §6.5) |
| `backend/src/modules/inventory/schemas/labels.py` | criar | Schemas da §5 |
| `backend/src/modules/inventory/routers/lots.py` | alterar | Rotas da §4 |
| `backend/src/modules/inventory/errors.py` | alterar | `portion_not_printable` |
| `backend/tests/modules/inventory/test_lot_labels.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/inventory/test_lot_history.py` | criar | Casos 15 a 22 |

Conferido no código:
- A Entrada de produção e as Saídas da OP guardam `reference_id` da OP (Transactions 11); a origem do lote sai das Saídas com o `reference_id` do lote e das alocações delas, sem o `inventory` ler o `production`.
- `MovementOut.reference` e `origin` (`schemas/movements.py`) já distinguem a linha da OP; "Consumo em OP" é o rótulo de `production_use` com `origin = production` (decisão 72).
- O responsável da etiqueta é `StockLot.created_by_name` (quem concluiu a OP, Inventory 17).
- **Testes que mudam:** nenhum.

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todos os papéis (PDF §8). Sem valores em R$.

| Método e rota | Sucesso | Corpo |
|---------------|---------|-------|
| `GET /lots/{lot_id}/labels` | `200` | `SuccessResponse[LotLabelsOut]` |
| `POST /lots/{lot_id}/label-prints` | `201` | `SuccessResponse[LotLabelsOut]` (só as etiquetas pedidas); corpo `LabelPrintRequest` |
| `GET /lots/{lot_id}/movements` | `200` | `PaginatedResponse[LotMovementOut]`, mais recente primeiro |
| `GET /lots/{lot_id}/inputs` | `200` | `SuccessResponse[list[LotInputOut]]` |

`GET /lots/{lot_id}/inputs` é rota nova em relação à §4 do acordo: a origem do lote ("Insumos Utilizados" do `535-2`) não cabia em `LotOut` sem pesar a lista (D2).

### 4.1. Regras de impressão (decisão 77)

- Lote vencido → `409 LOT_EXPIRED` ("Lote vencido: não imprime etiqueta nova."); esgotado → `409 LOT_DEPLETED`.
- Porção Usada ou Substituída → `409 PORTION_NOT_PRINTABLE` ("Esta porção não está mais no estoque.").
- Porção Guardada, Separada ou Etiqueta pendente imprime; a Etiqueta pendente vira Guardada.
- Cada pedido grava uma linha por etiqueta (quem, quando). O navegador não informa se a impressora imprimiu: registra-se o pedido.
- As datas são sempre as do lote (reimprimir não renova a validade).

## 5. Schemas

```python
class LabelPrintRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portion_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=60)]


class LabelOut(BaseModel):
    portion_id: uuid.UUID
    portion_number: int  # goes in the QR link (decision 79)
    label: str  # "Porção 2 de 4", "Restante", "Lote inteiro", "Sobra da Porção 3"
    quantity: Decimal  # display unit (title "MOLHO DE TOMATE BASE - 2 L")
    status: PortionStatus
    printable: bool
    not_printable_reason: str | None  # PT-BR, shown on the screen
    last_printed_at: datetime | None
    last_printed_by_name: str | None
    print_count: int


class LotLabelsOut(BaseModel):
    lot_id: uuid.UUID
    code: str
    item_name: str
    unit: Unit  # display unit of the item
    produced_at: datetime
    expires_at: datetime
    conservation_mode_name: str
    temperature_range: str
    responsible_name: str  # who completed the order
    lot_quantity: Decimal  # initial quantity, display unit ("Lote 9,5 L")
    labels: list[LabelOut]  # by number; replaced ones last


class LotMovementOut(BaseModel):
    created_at: datetime
    actor_name: str
    movement_type: MovementType
    label: str  # "Entrada de produção", "Consumo em OP", "Saída", "Perda", "Ajuste", "Estorno"
    movement_code: str  # "MV-7830"
    reference: MovementReferenceOut | None  # the order ("OP-2026-091")
    reason: str | None
    quantity: Decimal  # signed, from this lot, display unit
    lot_balance_after: Decimal  # running balance of the lot, display unit


class LotInputOut(BaseModel):
    item: LotItemOut
    kind: ItemKind
    quantity: Decimal  # display unit
    lots: list[ConsumedLotOut]  # semi-prepared: which lots (or "Sem lote"); raw: empty
```

## 6. Especificação técnica

### 6.1. Model

```python
class StockLotLabelPrint(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """One label sent to print (decision 77). Insert only."""

    __tablename__ = "stock_lot_label_prints"
    __table_args__ = (Index("ix_stock_lot_label_prints_portion", "portion_id", "printed_at"),)

    lot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"), nullable=False)
    portion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lot_portions.id", ondelete="CASCADE"), nullable=False)
    printed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    printed_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
```

### 6.2. Dados das etiquetas

`get_lot_labels(lot_id)`: lote, porções e resumo das impressões numa consulta agregada (`count`, último `printed_at` e nome por porção). `printable` e `not_printable_reason` pela §4.1.

### 6.3. Registro

`register_label_prints(lot_id, portion_ids)`: trava o lote; confere a §4.1 (porção de outro lote → `404 PORTION_NOT_FOUND`); grava as linhas; muda `label_pending` para `stored`; devolve `LotLabelsOut` só com as pedidas, já atualizadas.

### 6.4. Histórico

`lot_movements(lot_id, page)`: alocações do lote com o lançamento, em ordem decrescente, com `lot_balance_after` por soma corrida (`sum(...) over (order by created_at, id)`), usando `ix_stock_lot_allocations_lot`.

### 6.5. Origem

`lot_inputs(lot_id)`: Saídas com `reference_id` = o do lote, agrupadas por insumo, com as alocações dos semi-preparados.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | O link do QR é montado no frontend (`origem/l/{lot_id}?p=2&q=2L`): o backend não conhece o endereço público do app, e o servidor só confia no `id` do lote e no número da porção. |
| D2 | `GET /lots/{lot_id}/inputs` em rota própria (acrescenta à §4 do acordo). |
| D3 | Até 60 etiquetas por pedido: 50 da conclusão mais as sobras. |

## 8. Ajustes em outras specs

- Acordo §4.1: acrescentar `GET /lots/{lot_id}/inputs`.

## 9. Critérios de aceite

- [x] Migração aplica e reverte; `alembic check` limpo.
- [x] Dados da etiqueta conforme a decisão 74 (sem o nome da empresa, decisão 91).
- [x] Bloqueios da §4.1; registro por etiqueta; sobra sai de Etiqueta pendente.
- [x] Histórico com o rótulo "Consumo em OP" e saldo corrido do lote; origem com os lotes consumidos.
- [x] Isolamento por empresa; suíte completa do backend verde.

## 10. Casos de teste

**`test_lot_labels.py`**
1. Etiquetas de lote porcionado: porções, restante, rótulos, quantidades, datas do lote, modo e faixa, responsável.
2. Lote inteiro: uma etiqueta "Lote inteiro".
3. Imprimir duas porções: duas linhas; `print_count` e último impressor.
4. Reimprimir não muda `produced_at` nem `expires_at`.
5. Lote vencido → `409 LOT_EXPIRED`.
6. Lote esgotado → `409 LOT_DEPLETED`.
7. Porção Usada → `409 PORTION_NOT_PRINTABLE`.
8. Porção Substituída → `409 PORTION_NOT_PRINTABLE`.
9. Sobra em Etiqueta pendente: imprime e vira Guardada.
10. Porção Separada imprime.
11. Porção de outro lote → `404 PORTION_NOT_FOUND`.
12. Lote de outra empresa → `404 LOT_NOT_FOUND`.
13. Cozinheiro imprime.
14. `printable` e `not_printable_reason` coerentes com a §4.1 na leitura.

**`test_lot_history.py`**
15. Histórico: Entrada de produção, Consumo em OP, Saída manual e Perda, mais recente primeiro.
16. `lot_balance_after` corrido.
17. "Consumo em OP" só em `production_use` com origem de produção.
18. Paginação do histórico.
19. Origem: insumos brutos sem lotes; semi-preparado com os lotes consumidos e o "Sem lote".
20. Lote sem semi-preparado na origem: só brutos.
21. Histórico e origem de lote de outra empresa → `404`.
22. Nenhuma resposta traz valores em R$.
