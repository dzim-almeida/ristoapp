# Inventory 18 — Separação e devolução

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 17 |
| Bloqueia     | Transactions 13, Production 07, Inventory 19, Production 09 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 59 a 64, 69, 70, 73, 80, V1 e V2; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 4; previews do grupo 1 em [`previews/`](../../../docs/production/previews/README.md) |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 29](./SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md) tira as ações manuais, e com elas as recusas por separado e vencido.

---

> **Revisão 1 (2026-11-05) — implementação:** (1) **Lote inteiro (decisão 93 D):** separado por quantidade, várias vezes (só o guardado é conferido); a etiqueta do pote fica Separada; a leitura da etiqueta do lote inteiro (ou da sobra dele) separa todo o guardado; na devolução em parte, a sobra é o devolvido mais o guardado do pote ("Sobra do Lote inteiro"). Lote porcionado por quantidade → `422 PORTIONS_REQUIRED` (**código novo**, campo `portion_numbers`). (2) `PORTION_ALREADY_SEPARATED`: a mensagem traz a porção e quem separou ("Porção 2 de 4 já separada por Ana Souza."); a data vai em `details` (`separated_at`, ISO em UTC) para a tela mostrar no fuso do aparelho (decisão 41). (3) Devolução: a soma conferida é a das porções declaradas contra o que resta separado delas; depois de um consumo, a lista tem de cobrir todas as porções separadas do lote. Devolução e perda por validade de lote sem nada separado → `409 NOTHING_SEPARATED` (**código novo**). Devolução do "Sem lote" acima do separado → `RETURN_TOTAL_MISMATCH`. (4) Separação fechada zera `remaining` (`CHECK closed_without_remaining`). (5) `SeparatedStockInsufficientError` mora em `services/production_ledger.py` (quem a lança). (6) A separação sem lote e a do lote inteiro aceitam `separation_ids` com uma linha; o rótulo de sobra de porção é "Sobra da Porção 2" (sem "de 4"). (7) Lista: grupos dos semi-preparados com separação ativa ou reserva ativa (insumo só pedido aparece com `missing`), paginados depois do filtro; `use_first` na primeira entrada não vencida (o "Sem lote" é consumido primeiro). Fora da lista: `make_separation` no `conftest.py`; `test_items_create.py` ganhou `separated_quantity`.

> **Revisão 2 (2026-11-05) — concorrência provada:** caso 43 falha só com as três travas desligadas (insumo, lote, porções) — qualquer uma sozinha segura; caso 44 falha sem as travas (as duas OPs consomem o mesmo separado) e, sem só a do insumo, as travas secundárias recusam com erro interno. Corridas de devolução e de perda por validade em `test_lots_races.py`.

> **Revisão 4 (2026-12-04) — Stock-Count 22:** a separação foi removida (decisão 101 do acordo da contagem): saem `stock_separations`, as rotas `/inventory/separations`, o estado `separated` das etiquetas (as antigas voltam para `stored`), o `ItemOut.separated_quantity` e `unlotted_stored_quantity`, e o `separated_quantity` e `stored_quantity` do lote.

## 1. Objetivo

Dividir o saldo de cada lote em **guardado** (na geladeira) e **separado** (lido e pronto para a produção), para o sistema saber qual pote foi para cada OP (decisão 59):

1. separar porções de um lote (QR ou código), uma quantidade de lote inteiro ou do "Sem lote" (decisões 60 e 63);
2. devolver ao guardado, com a sobra de porção usada em parte ganhando etiqueta nova (decisão 80);
3. declarar a perda por validade do separado vencido (decisão 64) e descartar o lote inteiro (decisão 69, completando a Inventory 17);
4. barrar Saída, Ajuste e Perda manuais sobre o separado (decisão 62);
5. entregar à produção a cobertura e o consumo do separado pelo PVPS (decisões 59 e 73).

## 2. Escopo

**Dentro do escopo**
- Tabela `stock_separations`, model, migração, repositório, schemas, serviço, rotas e erros.
- Situação das porções: `separated`, `used`, `replaced`, `label_pending` (decisões 61 e 80).
- Regra do guardado em `create_movement` e o saldo livre da Saída (decisão 62).
- `separated_quantity` e `stored_quantity` em `ItemOut` e `LotOut`.
- Contrato: `get_separation_coverage`, `suggest_lots_to_separate`, `use_separated` nas postagens da OP, `SeparatedStockInsufficientError`.

**Fora do escopo**
- Exigir o separado na conclusão e mostrar a cobertura na OP: Production 07 (aqui o contrato oferece; a OP decide usar).
- Imprimir a etiqueta da sobra (sai de "Etiqueta pendente"): Inventory 19.
- Lote informado na Saída: Transactions 13.
- Telas: Production 09.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `SeparationStatus`, `StockSeparation` (§6.1) |
| `backend/alembic/versions/<rev>_inventory_create_stock_separations.py` | criar | Tabela e índices (§6.2) |
| `backend/src/modules/inventory/database/repository.py` | alterar | Consultas da §6.3 |
| `backend/src/modules/inventory/services/separations.py` | criar | Separar, devolver, perda por validade, cobertura, consumo (§6.4 a §6.8) |
| `backend/src/modules/inventory/services/lots.py` | alterar | Guardado e separado por lote; ordem de alocação só sobre o guardado nas movimentações manuais; descarte fecha o separado |
| `backend/src/modules/inventory/services/movements.py` | alterar | `SEPARATED_STOCK_LOCKED` e o livre da decisão 62 (§6.6) |
| `backend/src/modules/inventory/services/production_ledger.py` | alterar | `use_separated` em `post_production_completion` e `post_production_loss` (§6.8) |
| `backend/src/modules/inventory/services/items.py` | alterar | `build_item_out` com `separated_quantity` |
| `backend/src/modules/inventory/schemas/separations.py` | criar | Schemas da §5 |
| `backend/src/modules/inventory/schemas/lots.py` | alterar | `LotOut` e `LotListOut` com `separated_quantity` e `stored_quantity` |
| `backend/src/modules/inventory/schemas/items.py` | alterar | `ItemOut.separated_quantity` |
| `backend/src/modules/inventory/routers/separations.py` | criar | Rotas da §4 |
| `backend/src/modules/inventory/errors.py` | alterar | Fábricas da §4.3 |
| `backend/src/modules/inventory/public.py` | alterar | `SeparationCoverage`, `SeparationSuggestion`, `SeparatedStockInsufficientError`, `get_separation_coverage`, `suggest_lots_to_separate` |
| `backend/src/main.py` | alterar | `include_router` do router de separação |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` |
| `backend/tests/modules/inventory/conftest.py` | alterar | `make_separation` |
| `backend/tests/modules/inventory/test_separations_api.py` | criar | Casos 01 a 28 |
| `backend/tests/modules/inventory/test_separations_movements.py` | criar | Casos 29 a 35 |
| `backend/tests/modules/inventory/test_separations_public.py` | criar | Casos 36 a 42 |
| `backend/tests/modules/inventory/test_separations_concurrency.py` | criar | Casos 43 e 44 |

Conferido no código:
- `lock_item` (`services/items.py`) é a trava de toda escrita do insumo; separar, devolver e consumir travam o mesmo insumo, então ficam em série com as movimentações e a conclusão da OP.
- A leitura usa `CurrentContext` (todos os papéis), como as rotas de lote da Inventory 17; aqui a **escrita** também é de todos (decisão 64), primeira escrita de estoque do cozinheiro fora da OP.
- `post_production_completion` e `post_production_loss` só são chamados por `production/services/closing.py`; o parâmetro novo nasce `use_separated=False`, então a Production 02 continua igual até a Production 07 ligar.
- **Testes que mudam:** nenhum. Sem separação, o guardado é todo o saldo e as regras da decisão 62 não recusam nada que hoje passa.

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todos os papéis em todas as rotas (decisão 64).

### 4.1. Rotas

| Método e rota | Sucesso | Corpo |
|---------------|---------|-------|
| `GET /separations` | `200` | `PaginatedResponse[SeparationGroupOut]` (um grupo por insumo, V2); `ListSeparationsQuery` |
| `GET /separations/summary` | `200` | `SuccessResponse[SeparationsSummaryOut]` |
| `POST /separations` | `201` | `SuccessResponse[SeparationResultOut]`; corpo `SeparateRequest` |
| `POST /separations/returns` | `201` | `SuccessResponse[ReturnResultOut]`; corpo `ReturnRequest` |
| `POST /separations/expired-losses` | `201` | `SuccessResponse[LotOut]`; corpo `ExpiredLossRequest` |

### 4.2. Regras

**Separar**
- Porções de lote porcionado (`portion_numbers`): cada porção precisa estar **Guardada**. Separada → `PORTION_ALREADY_SEPARATED`; Usada → `PORTION_USED`; Substituída → `PORTION_REPLACED`; Etiqueta pendente → `PORTION_LABEL_PENDING`. Cada leitura do QR é uma chamada (V1).
- Lote inteiro: `quantity` ≤ guardado do lote; a porção única fica Separada.
- "Sem lote": `item_id` e `quantity` ≤ "Sem lote" guardado (decisão 63).
- Lote vencido → `LOT_EXPIRED`; esgotado → `LOT_DEPLETED`; quantidade acima do guardado → `INSUFFICIENT_STORED_STOCK`; insumo bruto → `ITEM_NOT_SEMI_PREPARED`.

**Devolver** (decisão 80)
- Um lote por chamada (ou o "Sem lote" de um insumo).
- Enquanto nenhuma OP consumiu do separado do lote, dá para devolver porções intactas uma a uma ("Desfazer", V1).
- Depois de um consumo, a devolução fecha o separado do lote inteiro: cada porção separada é declarada `intact`, `partial` (com `quantity`) ou `used`, e a soma de `intact` e `partial` precisa ser o separado restante → senão `RETURN_TOTAL_MISMATCH`.
- `intact` → Guardada. `partial` → a porção fica Substituída e nasce uma sobra (`leftover`, mesma validade) em Etiqueta pendente. `used` → Usada.
- Separado vencido → `SEPARATED_EXPIRED_NOT_RETURNABLE`.

**Perda por validade** (decisão 64): só do separado vencido de um lote → Perda "Validade vencida" alocada no lote; separações perdidas; porções separadas → Usadas. Separado válido → `SEPARATED_NOT_EXPIRED`.

### 4.3. Erros

| Código | Status | Campo | Mensagem |
|--------|--------|-------|----------|
| `PORTION_NOT_FOUND` | 404 | — | "Porção não encontrada neste lote." |
| `PORTION_ALREADY_SEPARATED` | 409 | — | "Porção 2 de 4 já separada em 04/11 10:12 por Ana Souza." |
| `PORTION_USED` | 409 | — | "Esta porção já foi usada." |
| `PORTION_REPLACED` | 409 | — | "Etiqueta substituída: use a etiqueta da sobra." |
| `PORTION_LABEL_PENDING` | 409 | — | "Imprima a etiqueta da sobra antes de separar." |
| `INSUFFICIENT_STORED_STOCK` | 409 | `quantity` | "Só 3,5 L guardados neste lote." |
| `ITEM_NOT_SEMI_PREPARED` | 422 | `item_id` | "Só insumo semi-preparado é separado." |
| `RETURN_TOTAL_MISMATCH` | 422 | `portions` | "A devolução soma 2 L, mas há 2,5 L separados deste lote." |
| `SEPARATED_EXPIRED_NOT_RETURNABLE` | 409 | — | "Separado vencido não volta ao estoque: registre a perda." |
| `SEPARATED_NOT_EXPIRED` | 409 | — | "Este separado ainda está na validade." |
| `SEPARATED_STOCK_LOCKED` | 409 | `quantity` | "2 L separados. Devolva ou registre a perda na tela de Separação." |

`LOT_NOT_FOUND`, `LOT_EXPIRED` e `LOT_DEPLETED` são os da Inventory 17 (este é o primeiro uso de `LOT_EXPIRED`: "Lote vencido: não pode ser separado.").

## 5. Schemas

```python
class SeparationStatus(StrEnum):
    ACTIVE = "active"
    RETURNED = "returned"
    CONSUMED = "consumed"  # used by orders
    LOST = "lost"  # expired loss or discard


class SeparateRequest(BaseModel):
    """Exactly one way: portions of a lot, a quantity of a whole lot, or the unlotted balance."""

    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID | None = None
    portion_numbers: list[PortionNumber] | None = None  # from the QR ("p=2") or the chips
    item_id: uuid.UUID | None = None  # with quantity: "Sem lote"
    quantity: MovementQuantity | None = None  # display unit of the item

    @model_validator(mode="after")
    def one_way(self) -> Self: ...


class PortionReturn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    outcome: Literal["intact", "partial", "used"]
    quantity: MovementQuantity | None = None  # required with "partial", display unit


class ReturnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID | None = None
    portions: list[PortionReturn] | None = None  # porcionado or whole lot
    item_id: uuid.UUID | None = None  # "Sem lote"
    quantity: MovementQuantity | None = None


class ExpiredLossRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID


class ListSeparationsQuery(PaginationParams):
    search: SeparationSearch = None  # item name or lot code
    status: Literal["valid", "expiring", "expired", "unlotted"] | None = None


class SeparationEntryOut(BaseModel):
    lot: LotRefOut | None  # null = "Sem lote"
    portions_label: str | None  # "Porções 1 e 2 de 4", "Porção 3 de 5"; null for unlotted or a quantity
    quantity: Decimal  # remaining separated, display unit
    status: LotStatus | None  # valid · expiring · expired; null for unlotted
    use_first: bool  # first by PVPS among the valid ones of the item ("Use primeiro")
    separated_at: datetime  # oldest active separation of the entry ("Separado há")
    created_by_name: str


class SeparationGroupOut(BaseModel):
    item: LotItemOut
    separated_valid: Decimal  # display unit
    requested: Decimal  # active reservations of the item (pending orders), display unit
    requested_by: list[str]  # reservation codes: "OP-2026-091"
    missing: Decimal  # max(requested − separated_valid, 0)
    entries: list[SeparationEntryOut]  # unlotted first, then by expiry (PVPS)


class SeparationsSummaryOut(BaseModel):
    items_count: int  # items with an active separation
    short_items_count: int  # items with missing > 0
    expired_count: int  # entries with expired separated


class SeparationResultOut(BaseModel):
    separation_ids: list[uuid.UUID]
    lot: LotOut | None
    item_separated_quantity: Decimal


class ReturnResultOut(BaseModel):
    lot: LotOut | None
    leftovers: list[LotPortionOut]  # new portions in "label_pending" (decision 80)
```

`ItemOut.separated_quantity`, `LotOut.separated_quantity`, `LotOut.stored_quantity` e `LotListOut.separated_quantity`: unidade de exibição, só no semi-preparado.

## 6. Especificação técnica

### 6.1. Model

```python
class StockSeparation(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A quantity of a lot (or of the unlotted balance) taken to production (decision 59).
    No ledger line: the balance of the item does not change."""

    __tablename__ = "stock_separations"
    __table_args__ = (
        CheckConstraint("quantity > 0 AND remaining >= 0 AND remaining <= quantity", name="quantities_valid"),
        CheckConstraint(f"status IN ({_values(SeparationStatus)})", name="status_valid"),
        CheckConstraint("(status = 'active') = (closed_at IS NULL)", name="closed_when_not_active"),
        Index("ix_stock_separations_active", "company_id", "item_id", postgresql_where=text("status = 'active'")),
        Index("ix_stock_separations_lot", "lot_id", postgresql_where=text("status = 'active'")),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False)
    lot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"))  # null = unlotted
    portion_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lot_portions.id", ondelete="CASCADE"))
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, separated
    remaining: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, still separated
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'active'"))
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

### 6.2. Migração

Cria a tabela e os índices parciais. `downgrade` recusa se houver separação.

### 6.3. Repositório

`active_separations(item_ids, for_update)`, `separated_by_lot(lot_ids)`, `separated_by_item(item_ids)`, `list_separation_groups` (agrupado por insumo, paginado pelos insumos, com as reservas ativas), `count_separations_summary`, `add_separations`, `close_separations`.

### 6.4. Separar

Trava o insumo; lê lote e porções `FOR UPDATE`; confere a §4.2; grava uma separação por porção (ou uma pela quantidade) e muda a porção para `separated`. Guardado do lote = `balance − Σ remaining` das separações ativas do lote; "Sem lote" guardado = "Sem lote" − Σ das separações ativas sem lote.

### 6.5. Devolver

Trava o insumo; lê as separações ativas do lote. Sem consumo desde a separação (`remaining = quantity` em todas): aceita qualquer subconjunto de porções `intact`. Com consumo: exige a lista completa e confere a soma. Aplica os efeitos da §4.2; a sobra recebe o próximo `number` do lote, `kind = leftover`, `parent_id` da porção antiga e `status = label_pending`.

### 6.6. Movimentações manuais (decisão 62)

Em `create_movement` (semi-preparado), na ordem:
1. físico insuficiente → `INSUFFICIENT_STOCK` (como hoje);
2. Saída, Perda ou Ajuste negativo acima do **guardado** (físico − separado) → `SEPARATED_STOCK_LOCKED`;
3. Saída sem saldo guardado válido suficiente → `EXPIRED_STOCK_ONLY` (Inventory 17);
4. Saída acima do livre = guardado válido − max(reservas − separado válido, 0) → `INSUFFICIENT_FREE_STOCK`.

A alocação da Inventory 17 passa a tirar só do guardado de cada lote e do "Sem lote" guardado.

`get_free_stock` (abertura da OP) não desconta o separado: ele existe para as OPs (decisão 59).

### 6.7. Perda por validade e descarte

- `register_expired_loss(lot_id)`: Perda "Validade vencida" do separado vencido do lote, alocada no lote; separações → `lost`; porções separadas → `used`.
- `discard_lot` (Inventory 17 §6.8) passa a lançar guardado e separado juntos e fechar as separações do lote como `lost`.

### 6.8. Contrato para a produção

```python
@dataclass(frozen=True, slots=True)
class SeparationCoverage:
    item_id: uuid.UUID
    separated_valid: Decimal  # base unit
    separated_expired: Decimal
    entries: list[LotAllocationInfo]  # what PVPS would consume, in order (V3)


@dataclass(frozen=True, slots=True)
class SeparationSuggestion:
    item_id: uuid.UUID
    lot: LotAllocationInfo | None  # first stored valid lot by PVPS ("Leia primeiro")


class SeparatedStockInsufficientError(InventoryContractError):
    def __init__(self, shortages: list[StockShortage]) -> None: ...  # available = separated valid


async def get_separation_coverage(session, ctx, item_ids) -> dict[uuid.UUID, SeparationCoverage]: ...
async def suggest_lots_to_separate(session, ctx, item_ids) -> dict[uuid.UUID, SeparationSuggestion]: ...
```

`post_production_completion(..., use_separated=True)`: cada linha de semi-preparado consome o separado pelo PVPS ("Sem lote" separado, depois lotes válidos por validade; vencido nunca), baixa o `remaining`, marca `consumed` as zeradas e muda para `used` as porções de lote cujo separado zerou (decisão 61). Falta de separado válido → `SeparatedStockInsufficientError` com a lista. `post_production_loss(..., use_separated=True)`: separado primeiro (inclusive vencido), depois o guardado pela ordem de perda (decisão 73).

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Separação não lança no livro-razão; o separado é uma marcação sobre o saldo do lote. |
| D2 | Devolução parcial por porção só antes de qualquer consumo; depois, fecha o lote inteiro, porque o PVPS consome por quantidade e não sabe qual pote foi usado. |
| D3 | `use_separated` nasce desligado para não mudar a Production 02 antes da Production 07. |
| D4 | A sobra é uma porção nova com número próprio, não uma edição da antiga: a antiga fica Substituída e o histórico de impressão continua dela. |

## 8. Ajustes em outras specs

- Inventory 17: nota de revisão — descarte inclui o separado; alocação manual só no guardado.
- Inventory 14: nota de revisão — o livre da Saída é o da decisão 62.

## 9. Critérios de aceite

- [x] Migração aplica e reverte; `alembic check` limpo.
- [x] Separar por porção, por quantidade e do "Sem lote", com todas as recusas da §4.3.
- [x] Devolver intacta, em parte (sobra em Etiqueta pendente) e usada; soma conferida depois de consumo.
- [x] Perda por validade e descarte fecham o separado.
- [x] Saída, Ajuste e Perda manuais recusados acima do guardado; livre da decisão 62.
- [x] Contrato da §6.8 com `use_separated`; Production 02 inalterada com o padrão.
- [x] Leitura simultânea da mesma porção: uma vence, a outra recebe `PORTION_ALREADY_SEPARATED`.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_separations_api.py`**
1. Separar duas porções: Separadas; guardado e separado do lote corretos.
2. Separar uma porção por chamada (leitura do QR, V1).
3. Porção separada de novo → `409 PORTION_ALREADY_SEPARATED` com data e nome.
4. Porção usada → `409 PORTION_USED`.
5. Porção substituída → `409 PORTION_REPLACED`.
6. Sobra em Etiqueta pendente → `409 PORTION_LABEL_PENDING`.
7. Número de porção inexistente → `404 PORTION_NOT_FOUND`.
8. Lote vencido → `409 LOT_EXPIRED`; esgotado → `409 LOT_DEPLETED`.
9. Lote inteiro por quantidade; acima do guardado → `409 INSUFFICIENT_STORED_STOCK`.
10. "Sem lote" por quantidade; acima do disponível → `409 INSUFFICIENT_STORED_STOCK`.
11. Insumo bruto → `422 ITEM_NOT_SEMI_PREPARED`.
12. Corpo com duas formas ou nenhuma → `422 VALIDATION_ERROR`.
13. Cozinheiro separa e devolve.
14. Lote de outra empresa → `404 LOT_NOT_FOUND`.
15. "Desfazer": devolver uma porção intacta antes de consumo.
16. Devolver depois de consumo: intacta + parcial + usada fecham o lote; sobra em Etiqueta pendente com a validade do lote.
17. Soma errada depois de consumo → `422 RETURN_TOTAL_MISMATCH`.
18. Parcial sem quantidade → `422 VALIDATION_ERROR`.
19. Devolver separado vencido → `409 SEPARATED_EXPIRED_NOT_RETURNABLE`.
20. Devolver "Sem lote" por quantidade.
21. Sobra da sobra: nova porção a partir de uma sobra.
22. Perda por validade do separado vencido: Perda "Validade vencida" só do separado; porções Usadas.
23. Perda por validade de separado válido → `409 SEPARATED_NOT_EXPIRED`.
24. Descartar lote com guardado e separado vencidos: uma Perda de tudo; separações perdidas.
25. Lista agrupada por insumo: "Sem lote" primeiro, depois por validade; `use_first` no primeiro válido.
26. Cobertura do grupo: `requested`, `requested_by` com os códigos das reservas ativas, `missing`.
27. Filtros da lista e busca por código do lote.
28. Cards: insumos separados, insumos com falta, vencidos na separação.

**`test_separations_movements.py`**
29. Saída acima do guardado → `409 SEPARATED_STOCK_LOCKED`.
30. Perda acima do guardado → `409 SEPARATED_STOCK_LOCKED`.
31. Ajuste negativo acima do guardado → `409 SEPARATED_STOCK_LOCKED`.
32. Saída dentro do guardado não toca o separado (alocações só no guardado).
33. Livre da Saída: guardado válido − max(reservas − separado válido, 0).
34. `get_free_stock` não desconta o separado.
35. `ItemOut.separated_quantity` e `LotOut.stored_quantity`.

**`test_separations_public.py`**
36. `get_separation_coverage`: separado válido, vencido e a ordem do PVPS.
37. `suggest_lots_to_separate`: primeiro lote guardado válido por validade.
38. Conclusão com `use_separated=True`: consome o separado pelo PVPS e aloca nos mesmos lotes.
39. Separado do lote zerado → porções separadas Usadas.
40. Separado insuficiente → `SeparatedStockInsufficientError` com a falta; nada gravado.
41. Perda culposa com `use_separated=True`: separado primeiro (inclusive vencido), depois guardado.
42. `use_separated=False` (padrão): comportamento da Inventory 17.

**`test_separations_concurrency.py`**
43. Duas leituras simultâneas da mesma porção (`committed_company`): uma separa, a outra recebe `PORTION_ALREADY_SEPARATED`.
44. Duas OPs concluindo com o mesmo separado: a segunda recebe `SeparatedStockInsufficientError`.
