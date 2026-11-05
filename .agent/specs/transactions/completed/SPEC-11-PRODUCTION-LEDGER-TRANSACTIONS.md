# Transactions 11 — Lançamentos de produção no livro-razão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 14, Transactions 04 |
| Bloqueia     | Production 02, Transactions 12 |
| Referência   | [Acordo do `production`](../../../docs/production/process/ACORDO.md) decisões 6, 14, 16, 20, 21, 23, 24, 25, 27 e P5; documento de visão §2.2, §2.3, §4.2 e §4.3; [Inventory 14](../../inventory/completed/SPEC-14-STOCK-RESERVATIONS-INVENTORY.md) |

> **Revisão 1 (2026-10-29) — implementação:** (1) Ao consumir as reservas, o contrato confere que o `UPDATE` atingiu todas as reservas lidas no passo 1; se outra transação as fechou no meio, levanta `InventoryContractError` em vez de lançar duas vezes (o `production` já serializa pela trava da OP, Production 02 D2; isto é só a última defesa). (2) O `CHECK` `movement_type_valid` é recriado com `op.f(...)` no `drop_constraint`, como manda o [aprendizado do `alembic`](../../../docs/_shared/learn/2026-10-13-alembic-chain-hides-failed-upgrade.md); o `downgrade` recusa com `RAISE EXCEPTION` quando há linha de produção. (3) Fora da lista: `tests/modules/inventory/conftest.py` ganhou `with_cost` (saldo inicial com custo na base) e `production_scenario` (§10: Tomate, Cebola, Molho Rústico e as reservas da OP-2026-084), usados pelos dois arquivos de teste. (4) `docs/transactions/README.md` §3 ganhou a linha do `production_output` (pedido do §8).

> **Revisão 2 (2026-11-05) — Inventory 17:** as linhas da OP de insumo semi-preparado alocam nos lotes (Saída: "Sem lote" e lotes válidos pelo PVPS, nunca vencido; perda: vencidos primeiro). A falta da Saída de semi-preparado conta o disponível sem o vencido. `post_production_completion` aceita `lot: LotRequest` (cria o lote na Entrada de produção; sem ele, a Entrada vai para o "Sem lote"); `PostedLine.allocations` e `ProductionPosting.lot`.

---

## 1. Objetivo

Deixar o livro-razão receber os lançamentos de uma ordem de produção, escritos só pelo `inventory/public.py`:

1. **conclusão**: uma Saída (`production_use`) por insumo reservado, pelo custo médio do momento, e uma **Entrada de produção** (`production_output`, tipo novo) do insumo semi-preparado, pelo custo real; tudo numa transação, consumindo as reservas;
2. **perda**: uma Perda (`waste`) por insumo reservado, consumindo as reservas;
3. cada linha carrega a **origem** e a **referência** da OP (código e id), visíveis e pesquisáveis no histórico, com o filtro "Origem: Produção";
4. linha gerada por OP **não pode ser estornada**.

## 2. Escopo

**Dentro do escopo**
- `MovementType.PRODUCTION_OUTPUT`; colunas `origin`, `reference_id` e `reference_code` no `stock_movements`; migração.
- Contrato público: `PostedLine`, `ProductionPosting`, `InsufficientStockError`, `post_production_completion`, `post_production_loss`.
- `MovementOut` com `origin` e `reference`; `GET /movements?origin=` e busca pelo código da OP.
- Estorno de linha com origem → `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE`.

**Fora do escopo**
- Reservar e liberar: Inventory 14.
- Regras da OP (quem conclui, rendimento, Δ%, texto do motivo, categoria da perda): Production 02. Este contrato recebe o motivo pronto.
- Telas: Transactions 12. Até lá o frontend não conhece o tipo `production_output`; nenhuma linha dele existe antes da Production 02, e a série vai num PR só (acordo, decisão 36).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `MovementType.PRODUCTION_OUTPUT`; colunas e constraints da origem no `StockMovement` (§6.1) |
| `backend/alembic/versions/<rev>_inventory_add_production_ledger_lines.py` | criar | Tipo novo no `CHECK`, colunas, constraints e índice (§6.2) |
| `backend/src/modules/inventory/database/repository.py` | alterar | Filtro `origin` e busca pelo código em `list_ledger`; `reservations_of(reference_id)` para travar e lançar (§6.3) |
| `backend/src/modules/inventory/services/production_ledger.py` | criar | DTOs, exceção e os dois casos de uso do contrato (§6.4) |
| `backend/src/modules/inventory/public.py` | alterar | Reexporta o §6.4 (§6.5) |
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `MovementReferenceOut`; `MovementOut.origin` e `.reference`; `ListMovementsQuery.origin` (§5) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `build_movement_outs` com a referência e `is_reversible`; `reverse_movement` recusa linha com origem (§6.6) |
| `backend/src/modules/inventory/errors.py` | alterar | `production_movement_not_reversible` (§6.7) |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os nomes novos (caso 19) |
| `backend/tests/modules/inventory/test_production_ledger_public.py` | criar | Casos 01 a 11 |
| `backend/tests/modules/inventory/test_production_ledger_api.py` | criar | Casos 12 a 18 |

Conferido no código:
- O `CHECK` do tipo se chama `ck_stock_movements_movement_type_valid` (migração `405ad29d39af`); a migração nova o recria com o tipo novo.
- `REVERSIBLE_TYPES` (`constants.py`) não ganha o tipo novo; `_CARD_TYPES` (`repository.py`) também não: a Entrada de produção fica fora dos cards (P5, D4). `_COST_ENTRIES` também não: ela não é "última compra" (D5).
- `replay_average` (`valuation.py`) trata qualquer linha positiva com valor como entrada com custo: a Entrada de produção entra no recálculo de um estorno posterior sem mudança.
- `ledger.append` não muda: preenche empresa, autor, nome e saldo depois de qualquer linha.
- Testes existentes não comparam as chaves do `MovementOut` (só `reversal_of`/`reversed_by`); nenhum muda. Os triggers que barram `UPDATE` no livro-razão não atrapalham `ADD COLUMN`.

## 4. Contrato da API

Prefixo `/api/v1/inventory`; papéis como hoje (admin e estoquista; estorno só admin).

| Rota | Mudança |
|------|---------|
| `GET /movements`, `POST /movements`, `POST /movements/{id}/reversal` | `MovementOut` ganha `origin` e `reference` (§5); linha com origem tem `is_reversible = false` |
| `GET /movements` | Filtro `origin=production`; `movement_type=production_output` aceito; a busca acha pelo código da OP (contém, sem diferenciar maiúsculas: "OP-2026-084", "2026-084") |
| `GET /movements/summary` | Sem mudança de schema. A Saída da OP entra em `production_use_value`, a perda em `waste_value`; a Entrada de produção não entra em card nenhum (P5) |
| `POST /movements/{movement_id}/reversal` | Linha com origem → `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE`, depois da senha e antes das outras regras |
| `POST /movements` | `movement_type = "production_output"` continua recusado pelo corpo discriminado (`422`): só o contrato grava esse tipo |

| Código | Mensagem |
|--------|----------|
| `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` | "Lançamentos de ordens de produção não podem ser estornados. Corrija o saldo com um Ajuste." |

## 5. Schemas

```python
class MovementReferenceOut(BaseModel):
    id: uuid.UUID  # the production order: the screen links to it (Transactions 12)
    code: str  # "OP-2026-084"


class MovementOut(BaseModel):
    ...  # unchanged fields
    origin: StockOrigin | None  # "production" for lines of a production order; null for manual lines
    reference: MovementReferenceOut | None
    is_reversible: bool  # now also false when origin is set (decision 25)


class ListMovementsQuery(PaginationParams, MovementPeriod):
    ...  # unchanged filters
    origin: StockOrigin | None = None
```

DTOs do contrato:

```python
@dataclass(frozen=True, slots=True)
class PostedLine:
    """An outgoing line written for a production order. Base unit; values positive."""

    item_id: uuid.UUID
    quantity: Decimal  # base unit
    total_value: Decimal  # 2 places
    unit_cost: Decimal  # average cost of the moment, per base unit, 8 places


@dataclass(frozen=True, slots=True)
class ProductionPosting:
    lines: list[PostedLine]  # one per reserved item, ordered by item id
    total_value: Decimal  # sum of the lines, 2 places
    output_unit_cost: Decimal | None  # per base unit of the output, 8 places; None for a loss


class InsufficientStockError(InventoryContractError):
    """The physical balance does not cover a reserved quantity (production decision 14)."""

    def __init__(self, shortages: list[StockShortage]) -> None:  # available = physical balance
        super().__init__("stock is not enough for the posting")
        self.shortages = shortages
```

## 6. Especificação técnica

### 6.1. Model

```python
class MovementType(StrEnum):
    ...  # unchanged
    PRODUCTION_OUTPUT = "production_output"  # output of a production order (production decision 23)


class StockMovement(...):
    __table_args__ = (
        ...,  # unchanged
        CheckConstraint(f"origin IS NULL OR origin IN ({_values(StockOrigin)})", name="origin_valid"),
        CheckConstraint(
            "(origin IS NULL) = (reference_id IS NULL) AND (origin IS NULL) = (reference_code IS NULL)",
            name="origin_with_reference",
        ),
        # Only the contract writes this type, always with its order (decision 24)
        CheckConstraint("movement_type <> 'production_output' OR origin IS NOT NULL", name="output_has_origin"),
        Index(
            "ix_stock_movements_company_reference",
            "company_id",
            "reference_id",
            postgresql_where=text("reference_id IS NOT NULL"),
        ),
    )

    # Production decision 24: the inventory stores the reference, never reads the document
    origin: Mapped[str | None] = mapped_column(String(20))
    reference_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reference_code: Mapped[str | None] = mapped_column(String(REFERENCE_CODE_MAX_LENGTH))
```

`StockOrigin` e `REFERENCE_CODE_MAX_LENGTH` vêm da Inventory 14.

### 6.2. Migração

Skill `migration`. `upgrade`: troca o `ck_stock_movements_movement_type_valid` pelo mesmo `CHECK` com `production_output`; adiciona as três colunas (nulas, sem preenchimento: as linhas antigas são manuais); cria os três `CHECK` e o índice parcial do §6.1. `downgrade`: falha com mensagem clara se existir linha `production_output` ou com origem (o histórico não pode ser apagado, `AGENT.md` §6.3); senão desfaz na ordem inversa. Validar `upgrade` → `downgrade -1` (com confirmação) → `upgrade` no banco local e `alembic check` limpo.

### 6.3. Repositório

- `reservations_of(session, *, company_id, reference_id) -> list[StockReservation]`: reservas `active` do documento, por `item_id`.
- `list_ledger`: `query.origin` → `StockMovement.origin == query.origin`; com busca, mais uma condição no `or_`: `StockMovement.reference_code.ilike(f"%{escape_like(query.search)}%", escape="\\")` (sem índice, como as outras buscas de texto, Transactions 03 D7).

### 6.4. `services/production_ledger.py`

Nenhuma função faz `commit`. Erros do contrato, nunca da API.

**`post_production_completion(session, ctx, reference: StockReference, *, output_item_id: uuid.UUID, output_quantity: Decimal, reason: str | None) -> ProductionPosting`**

1. `reservations = repository.reservations_of(..., reference_id=reference.id)`; vazio → `InventoryContractError` (documento sem reserva ativa: já concluído, cancelado ou de outra empresa). `reference.origin` e `reference.code` iguais aos da reserva, senão `InventoryContractError`.
2. Trava, **em ordem de id**, os insumos das reservas e o `output_item_id` (`repository.get_item(..., for_update=True)`), como a Inventory 14 §6.4 (D7 de lá). Saída do mesmo insumo de uma reserva → `InventoryContractError` (uma sub-receita nunca contém o próprio insumo, regra de ciclo do `tech-spec`).
3. Saída: insumo da empresa, `kind = semi_prepared`; `output_quantity > 0` e `is_exact_in_base`; `reason` com até 500 caracteres. Violação → `InventoryContractError`.
4. Para cada reserva: saldo e custo médio da última linha. Reserva > saldo → falta. Com alguma falta → `InsufficientStockError` com todas, ordenadas por id; nada gravado, reservas intactas.
5. Uma Saída por reserva, por `ledger.append`:

   | Campo | Valor |
   |-------|-------|
   | `movement_type` | `production_use` |
   | `quantity` | `−reserva.quantity` (base) |
   | `input_unit`, `input_quantity`, `applied_factor` | unidade de exibição do insumo, `−to_display(quantity, unit)`, `factor_to_base(unit)` (exato, porque a quantidade é exata na base) |
   | `total_value` | `−round_half_up(quantity × média, 2)` |
   | `unit_cost`, `average_cost_after` | a média do momento (não muda numa saída) |
   | `reason` | o recebido |
   | `origin`, `reference_id`, `reference_code` | os da referência |

   Insumo inativo também é baixado (decisão 20). Saldo positivo sempre tem média; `None` aqui é dado inconsistente (`assert`, como em `_costs`).
6. Uma Entrada de produção do insumo semi-preparado: `movement_type = production_output`, `quantity = output_quantity`, entrada na unidade de exibição como no passo 5, `total_value = Σ` dos valores das Saídas (positivo), `unit_cost = unit_cost(total, quantity)`, `average_cost_after = moving_average_after(saldo, média, quantity, total)` (documento §4.3), mesmo motivo e referência.
7. Reservas do documento → `consumed` (`settle_reservations`).
8. Log `inventory_production_posted` com `company_id`, `actor_id`, `reference_id`, número de linhas e `kind="completion"` (sem valores, como os outros logs do módulo).
9. Devolve `ProductionPosting(lines, total_value, output_unit_cost=unit_cost da Entrada)`.

O custo da OP sai daqui: Σ (quantidade baixada × custo médio do insumo) ÷ rendimento real (decisão 21). A mão de obra da ficha não entra (decisão 22). Insumo semi-preparado da composição sai do próprio saldo, pela própria média (decisão 6).

**`post_production_loss(session, ctx, reference: StockReference, *, reason: str) -> ProductionPosting`**

Passos 1, 2 (sem saída), 4, 5 com `movement_type = waste` e o motivo obrigatório (1 a 500 caracteres; o texto "Perda culposa · <categoria>: <justificativa>" é montado pela Production 02, decisão 23), 7 e 8 com `kind="loss"`. Devolve `output_unit_cost = None`. Sem entrada: nada volta ao estoque (documento §3.3).

### 6.5. `public.py`

Entram no `__all__`: `PostedLine`, `ProductionPosting`, `InsufficientStockError`, `post_production_completion`, `post_production_loss`.

### 6.6. `services/movements.py`

- `build_movement_outs`: `origin=StockOrigin(m.origin) if m.origin else None`, `reference=MovementReferenceOut(id=m.reference_id, code=m.reference_code) if m.origin else None`, `is_reversible = m.movement_type in REVERSIBLE_TYPES and reversal_id is None and m.origin is None`.
- `reverse_movement`: depois de travar o insumo, antes de `REVERSIBLE_TYPES`: `if original.origin is not None: raise errors.production_movement_not_reversible()`.

### 6.7. `errors.py`

```python
def production_movement_not_reversible() -> AppError:
    """Lines of a production order never change (production decision 25)."""
    return ConflictError(
        code="PRODUCTION_MOVEMENT_NOT_REVERSIBLE",
        message="Lançamentos de ordens de produção não podem ser estornados. Corrija o saldo com um Ajuste.",
    )
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O contrato baixa **as próprias reservas** do documento, sem receber a lista de insumos | A reserva já é a cópia das quantidades da OP; receber outra lista abriria espaço para baixar diferente do que foi reservado |
| D2 | Falta física recusa a conclusão e a perda inteiras, com todas as faltas | Decisão 14; o livro nunca fica negativo (`CHECK balance_after >= 0`) |
| D3 | Linha da OP com motivo recebido pronto | O texto é regra do `production` (decisão 23); o estoque só guarda |
| D4 | Entrada de produção fora dos cards de Movimentações (fecha o P5) | Somar em "Entradas" contaria duas vezes o valor que já saiu dos insumos. A Saída da OP fica no card de uso e a perda no de Perdas, como qualquer saída |
| D5 | Entrada de produção não é "última compra" (`_COST_ENTRIES` sem o tipo novo) | O semi-preparado não é comprado (decisão 28); o detalhe mostra custo médio e teórico (Inventory 13) |
| D6 | Código próprio `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` em vez do `MOVEMENT_NOT_REVERSIBLE` | A mensagem precisa dizer o caminho (Ajuste); vale para a Saída, a Perda e a Entrada da OP |
| D7 | `downgrade` recusa apagar histórico de produção | `AGENT.md` §6.3: o livro-razão não perde linhas |

## 8. Ajustes em outras specs e regras

Notas de revisão a acrescentar ao concluir:
- **Transactions 03:** "Revisão N (data) — `MovementOut` ganha `origin` e `reference`; filtro `origin` e busca pelo código da OP no histórico; Entrada de produção fora dos cards (Transactions 11)."
- **Transactions 04:** "Revisão N — Lançamento de ordem de produção não é estornável: `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` e `is_reversible = false` (Transactions 11)."
- `rules/backend-architecture.md` §4, contrato do `inventory`: acrescentar "**Lançamentos da produção (Transactions 11):** DTOs `PostedLine`, `ProductionPosting`; exceção `InsufficientStockError`; funções `post_production_completion`, `post_production_loss`."
- `docs/transactions/README.md`: o tipo `production_output` na lista dos tipos do livro-razão.

## 9. Critérios de aceite

- [ ] Migração com o tipo novo, as colunas, os `CHECK` e o índice; `alembic check` limpo; `downgrade -1` e `upgrade` validados no banco local.
- [ ] `post_production_completion` grava Saídas e Entrada numa transação, com origem e referência, custo real e média do semi-preparado pela fórmula do §4.3 do documento; consome as reservas; nunca faz `commit`.
- [ ] `post_production_loss` grava Perdas com o motivo e consome as reservas.
- [ ] Falta física → `InsufficientStockError` com todas as faltas, sem gravar nada.
- [ ] Histórico com `origin`, `reference`, filtro e busca pelo código; linha da OP não estornável.
- [ ] Cards sem a Entrada de produção.
- [ ] Casos da §10, teste de arquitetura e suíte completa do backend verdes.

## 10. Casos de teste

Cenário base (empresa A): Tomate (base g, exibição kg) com 50000 g a 0,008/g; Cebola (g/kg) com 8000 g a 0,005/g; Molho Rústico (`semi_prepared`, base ml, exibição L) sem linhas. Reservas da OP-2026-084 (`make_reservation`): Tomate 45000, Cebola 3000. Linhas e reservas inseridas pelas fixtures (`add_movement`, `make_reservation`).

**`test_production_ledger_public.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `post_production_completion` com saída Molho 15000 ml e motivo "Produção OP-2026-084" | Saídas: Tomate `quantity −45000`, `input_quantity −45.000` kg, `total_value −360.00`, `unit_cost` 0.008; Cebola `−3000`, `−15.00`. Entrada: Molho `+15000`, `input_quantity 15.000` L, `total_value 375.00`, `unit_cost` 0.02500000, `average_cost_after` 0.02500000. As três com `origin`, `reference_id`, `reference_code` e o motivo; `balance_after` certos; reservas `consumed`; resultado com as duas linhas, total 375.00 e `output_unit_cost` 0.025; sem `commit` |
| 02 | Molho já com 5000 ml a 0,03/ml | `average_cost_after` da Entrada = (5000 × 0,03 + 375) ÷ 20000 = 0.02625000 |
| 03 | Uma Perda manual deixou o Tomate em 40000 | `InsufficientStockError` com `StockShortage(tomate, required=45000, available=40000)`; nenhuma linha nova; reservas `active` |
| 04 | Tomate e Cebola em falta | As duas faltas, ordenadas por id |
| 05 | Reserva de um insumo semi-preparado (Caldo Base, 2000 ml a 0,02/ml, com 5000 ml) | Saída do Caldo pela média dele (`−40.00`); o total da Entrada inclui o Caldo (decisão 6) |
| 06 | Tomate inativo | Baixado normalmente (decisão 20) |
| 07 | Violações: referência sem reserva ativa (liberada; já consumida; inexistente; de outra empresa); código diferente do da reserva; saída `raw`; saída da empresa B; saída igual a um insumo reservado; `output_quantity` 0; 1,5 ml; motivo com 501 caracteres | `InventoryContractError`; nada gravado |
| 08 | Chamada repetida depois de uma conclusão | `InventoryContractError` (sem reserva ativa) |
| 09 | `post_production_loss` com motivo "Perda culposa · Queima: molho queimou no fundo" | Duas Perdas (`waste`) com valores −360.00 e −15.00, origem e referência, o motivo; nenhuma Entrada; reservas `consumed`; `output_unit_cost` None |
| 10 | `post_production_loss` com o Tomate em 40000; com motivo vazio | `InsufficientStockError`; `InventoryContractError` |
| 11 | Conclusão com quantidades em `un` (Ovo, base un, 12.5 reservados, 30 em saldo a 0,9/un) | Saída `−12.500` un, `−11.25` |

**`test_production_ledger_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 12 | `GET /movements` depois do caso 01 e de uma Entrada manual | Linhas da OP com `origin` "production", `reference` `{id, code: "OP-2026-084"}`, `is_reversible` false; a manual com `origin` e `reference` nulos e `is_reversible` true |
| 13 | Filtros: `origin=production`; `movement_type=production_output`; busca "OP-2026-084", "2026-084" e "op-2026" | Só as três da OP; só a Entrada de produção; as três nos três casos |
| 14 | Estorno (admin, senha certa) da Saída da OP, da Entrada de produção e da Perda do caso 09 | `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` nos três; senha errada antes disso → `INVALID_PASSWORD` (a ordem da Transactions 04 se mantém) |
| 15 | `GET /movements/summary` do dia com a conclusão da OP-2026-084 (caso 01) e a perda de uma OP-2026-085 com as mesmas reservas (saldos repostos antes) | `production_use_value` 375.00, `waste_value` 375.00; a Entrada de produção não aparece em card nenhum |
| 16 | `POST /movements` com `movement_type = "production_output"` | `422` |
| 17 | `CHECK` do banco (`begin_nested`): linha com `origin` sem `reference_id`; `origin = "sales"`; `production_output` sem origem | `IntegrityError` nos três |
| 18 | Isolamento: as linhas do caso 01 pelo admin da empresa B (lista, busca pelo código, estorno) | Fora da lista e da busca; estorno `404 MOVEMENT_NOT_FOUND` |

**`tests/test_architecture.py`**

| # | Caso | Esperado |
|---|------|----------|
| 19 | `src.modules.inventory.public.__all__` | `INVENTORY_PUBLIC_API` com os cinco nomes do §6.5, além dos da Inventory 14 |
