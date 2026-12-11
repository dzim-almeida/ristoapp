# Production 07 — OP com validade, separação e lote

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Tech-spec 10, Inventory 18 |
| Bloqueia     | Inventory 19, Production 10 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 43, 46, 54 a 57, 59, 60, 73, V3, V4, V6; [roteiro](../ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 6; frame `536-2` e previews do grupo 2 |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Production 20](./SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md) tira a separação: a validade vem das etiquetas lidas na OP.

---

> **Revisão 1 (2026-11-05) — implementação:** (1) **Uso dos modos (decisão 93 A):** `services/shelf_lives.py:conservation_mode_usage` informa ao `inventory` que um modo copiado ou escolhido por OP está em uso; o `main.py` a registra importando o serviço direto (composição), e o `production/public.py` continua vazio (decisão 1). (2) A OP da virada lê os prazos atuais da ficha antes de postar e grava as cópias só depois da postagem, para uma recusa não deixar linhas. (3) A conclusão usa um instante só (`now`) para `closed_at` e `produced_at` do lote. (4) Porção não inteira em g ou ml → `422 VALIDATION_ERROR` no validador do corpo; porções que fecham o rendimento não geram "Restante" (`remainder_quantity` nulo). (5) Leitura pelo contrato da Inventory 17 (`get_lots`, `get_reference_allocations`) e da 18 (`get_separation_coverage`, `suggest_lots_to_separate`); `planned_lots` usa as entradas da cobertura com `portions_label`. (6) Colunas novas de `production_orders` com `CHECK portioning_valid` além dos dois da §6.2; FK `lot_id` para `stock_lots` (padrão `NO ACTION`). **Testes que mudaram:** `tests/modules/production/conftest.py` — a cozinha com commit real (`seed_committed_molho`) grava modo e prazo na ficha (o §3 dizia nenhum; a ficha criada direto ficaria "Sem validade" e a abertura seria recusada); fixtures novas `kitchen_semi`, `risoto` e `separate_for`. Fora da lista: `services/lots.py` (montagem do `OrderLotOut`) e `services/shelf_lives.py`.

> **Revisão 2 (2026-11-05) — concorrência provada:** o caso 34 falha sem as travas (`[200, 200]`, o mesmo separado em duas OPs). Novo teste no mesmo arquivo: conclusão × devolução do mesmo separado — exatamente uma das duas fica com ele; também falha sem as travas.

## 1. Objetivo

Ligar a ordem de produção aos lotes:

1. a abertura recusa ficha sem validade e copia os prazos por modo (decisões 55 e 56);
2. a conclusão escolhe o modo e o porcionamento, exige o separado dos semi-preparados e cria o lote com a validade pelo menor prazo (decisões 46, 54 e 59);
3. as OPs pendentes da virada copiam os prazos na conclusão (decisão 57);
4. a perda culposa tira do separado primeiro (decisão 73);
5. lista, prévia e detalhe mostram separação, cobertura, lote e lotes consumidos (V3, V4, V6).

## 2. Escopo

**Dentro do escopo**
- Tabela `production_order_shelf_lives`; colunas novas em `production_orders`.
- Mudanças em `POST /orders/preview`, `POST /orders`, `GET /orders`, `GET /orders/{order_id}`, `POST /orders/{order_id}/completion` e `.../cancellation`.

**Fora do escopo**
- Etiquetas e impressão: Inventory 19 e Production 10.
- Telas: Production 10.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/database/model.py` | alterar | `ProductionOrderShelfLife`; colunas em `ProductionOrder` (§6.1) |
| `backend/alembic/versions/<rev>_production_order_shelf_lives_and_lot.py` | criar | Tabela, colunas e constraints (§6.2) |
| `backend/src/modules/production/constants.py` | alterar | `LABELS_PER_ORDER_MAX = 50` |
| `backend/src/modules/production/schemas/orders.py` | alterar | Schemas da §5 |
| `backend/src/modules/production/services/opening.py` | alterar | Recusa sem validade; cópia dos prazos; `separated_quantity` na prévia (§6.3) |
| `backend/src/modules/production/services/closing.py` | alterar | Modo, porcionamento, cópia da virada, `use_separated`, lote (§6.4, §6.5) |
| `backend/src/modules/production/services/reading.py` | alterar | Separação na lista; cobertura, sugestão, lote e lotes consumidos no detalhe (§6.6) |
| `backend/src/modules/production/database/repository.py` | alterar | Prazos copiados por OP; itens semi-preparados das pendentes |
| `backend/src/modules/production/quantities.py` | alterar | Porção na base e restante (§6.4) |
| `backend/src/modules/production/errors.py` | alterar | Fábricas da §4.2 |
| `backend/tests/modules/production/conftest.py` | alterar | `kitchen_semi` (sub-receita que usa um semi-preparado com lote) e `separate_for(order)` |
| `backend/tests/modules/production/test_orders_shelf_life.py` | criar | Casos 01 a 08 |
| `backend/tests/modules/production/test_orders_lot_completion.py` | criar | Casos 09 a 26 |
| `backend/tests/modules/production/test_orders_lot_reading.py` | criar | Casos 27 a 33 |
| `backend/tests/modules/production/test_orders_lot_concurrency.py` | criar | Caso 34 |

Conferido no código:
- As recusas da seleção usam o campo `lines.{i}.recipe_id` (`production/errors.py`, `_line_field`); a ficha sem validade segue igual.
- `complete_order` (`services/closing.py`) chama `post_production_completion`; passa a mandar `lot` (Inventory 17) e `use_separated=True` (Inventory 18), e traduz `SeparatedStockInsufficientError` como já traduz `InsufficientStockError` (`_shortage_error`).
- `ProductionRecipe.shelf_lives` vem da Tech-spec 10.
- **Testes que mudam:** nenhum de expectativa. O `kitchen` usa só insumo bruto (`conftest.py`), então nenhuma conclusão existente exige separado; `make_recipe` de sub-receita ganha prazo padrão na Tech-spec 10, então a abertura dos testes continua válida; modo e porcionamento são opcionais no corpo (D1). As 8 chamadas a `/completion` (`test_orders_completion.py`, `test_orders_list.py`, `test_orders_cancellation.py`, `test_orders_closing_concurrency.py`, `conftest.py`) continuam com o corpo de hoje.

## 4. Contrato da API

Prefixo `/api/v1/production`. Papéis como hoje (todos).

### 4.1. Mudanças

| Rota | Mudança |
|------|---------|
| `POST /orders/preview` e `POST /orders` | Ficha sem validade → `422 RECIPE_WITHOUT_SHELF_LIFE` no campo da linha. `PreviewItemOut.separated_quantity` (`null` no bruto, V4). `POST /orders` copia os prazos |
| `GET /orders` | `OrderListOut.separation_status` (`separated` · `missing` · `null`) na pendente com semi-preparado (V6); `lot` na concluída |
| `GET /orders/{order_id}` | `shelf_lives` copiados; por item semi-preparado: `separated_quantity`, `missing_quantity`, `suggested_lot` (pendente) e `consumed_lots` (concluída); `lot` na concluída |
| `POST /orders/{order_id}/completion` | Corpo ganha `conservation_mode_id` e `portioning` (opcionais, D1). Exige o separado válido de cada semi-preparado. Resposta ganha `lot` |
| `POST /orders/{order_id}/cancellation` | Perda culposa com `use_separated=True` (decisão 73); corpo igual |

### 4.2. Erros

| Código | Status | Campo | Mensagem |
|--------|--------|-------|----------|
| `RECIPE_WITHOUT_SHELF_LIFE` | 422 | `lines.{i}.recipe_id` | "Cadastre a validade na ficha técnica para abrir esta produção (admin ou estoquista)." |
| `RECIPE_WITHOUT_SHELF_LIFE` | 409 | — | Conclusão de OP antiga cuja ficha não tem validade (decisão 57): "Cadastre a validade na ficha técnica para concluir esta produção." |
| `CONSERVATION_MODE_NOT_ALLOWED` | 422 | `conservation_mode_id` | "Este modo não está na ficha desta ordem." |
| `PORTION_UNIT_NOT_COMPATIBLE` | 422 | `portioning.portion_unit` | "Use uma medida da mesma grandeza (L ou ml)." |
| `PORTIONING_EXCEEDS_YIELD` | 422 | `portioning.portion_count` | "4 porções de 3 L passam do rendimento de 9,5 L." |
| `LABEL_LIMIT_EXCEEDED` | 422 | `portioning.portion_count` | "No máximo 50 etiquetas por produção." |
| `SEPARATED_STOCK_INSUFFICIENT` | 409 | — | "Separe os semi-preparados antes de concluir." (`details`: um por insumo, "Caldo de Frango: faltam 1 L separados") |

`PORTION_UNIT_NOT_COMPATIBLE` é código novo; entra na §4.4 do acordo como revisão.

## 5. Schemas

```python
class PortioningRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: PortioningKind  # "whole" · "portions" (inventory public)
    portion_quantity: OrderQuantity | None = None  # required with "portions"
    portion_unit: Unit | None = None  # same dimension as the order's unit: kg/g, l/ml, un
    portion_count: Annotated[int, Field(ge=1, le=LABELS_PER_ORDER_MAX)] | None = None


class CompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actual_quantity: OrderQuantity
    conservation_mode_id: uuid.UUID | None = None  # default: the first copied mode (decision 53)
    portioning: PortioningRequest | None = None  # default: whole lot


class OrderShelfLifeOut(BaseModel):
    conservation_mode_id: uuid.UUID
    name: str
    temperature_range: str
    shelf_life: ShelfLifeOut


class OrderLotOut(BaseModel):
    id: uuid.UUID
    code: str
    expires_at: datetime
    status: LotStatus
    conservation_mode: LotModeOut
    label_count: int
    balance: Decimal  # display unit
    limited_by: LotRefOut | None
    origin_unlotted: bool


class ConsumedLotOut(BaseModel):
    lot: LotRefOut | None  # null = "Sem lote"
    quantity: Decimal  # display unit
    portions_label: str | None  # planned: "Porção 1 de 6" from the separation (V3); consumed: null


class PreviewItemOut(BaseModel):
    ...  # unchanged fields
    separated_quantity: Decimal | None  # semi-prepared only; display unit (V4)


class OrderListOut(BaseModel):
    ...  # unchanged fields
    separation_status: Literal["separated", "missing"] | None  # pending with semi-prepared items (V6)
    lot: LotRefOut | None  # completed orders


class OrderItemOut(BaseModel):
    ...  # unchanged fields
    separated_quantity: Decimal | None  # pending, semi-prepared
    missing_quantity: Decimal | None
    suggested_lot: LotRefOut | None  # "Leia primeiro" (decision 60)
    planned_lots: list[ConsumedLotOut]  # pending: what PVPS would consume from the separated now (V3)
    consumed_lots: list[ConsumedLotOut]  # completed; empty for raw items (V3)


class OrderOut(OrderListOut):
    ...  # unchanged fields
    shelf_lives: list[OrderShelfLifeOut]  # copied at opening; empty on a legacy pending order
    lot: OrderLotOut | None


class ClosedOrderOut(BaseModel):
    ...  # unchanged fields
    lot: OrderLotOut | None  # completed
```

## 6. Especificação técnica

### 6.1. Model

```python
class ProductionOrderShelfLife(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Shelf lives copied from the recipe at opening (decision 55)."""

    __tablename__ = "production_order_shelf_lives"
    __table_args__ = (UniqueConstraint("order_id", "position", name="uq_order_shelf_lives_position"),)

    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    conservation_mode_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conservation_modes.id", ondelete="RESTRICT"), nullable=False)
    conservation_mode_name: Mapped[str] = mapped_column(String(40), nullable=False)
    temperature_range: Mapped[str] = mapped_column(String(40), nullable=False)
    shelf_life_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    copied_at_completion: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))  # decision 57
```

`ProductionOrder` ganha: `conservation_mode_id`, `portioning`, `portion_quantity_base`, `portion_count`, `lot_id` (todas nulas até a conclusão), com o `CHECK` da §6.2 (D3).

### 6.2. Migração

Cria a tabela e as colunas. OPs concluídas antes ficam sem lote (decisão 48): o `CHECK` novo é `(portioning IS NULL) = (lot_id IS NULL)` e `portioning IS NULL OR status = 'completed'`, então só a concluída depois da migração tem porcionamento e lote.

### 6.3. Abertura

`_resolve` recusa `ProductionRecipe.shelf_lives == []` com `RECIPE_WITHOUT_SHELF_LIFE`, depois das recusas de hoje e na mesma ordem das linhas. `open_orders` grava os prazos copiados de cada OP na mesma transação. A prévia lê `get_separation_coverage` dos semi-preparados e preenche `separated_quantity`.

### 6.4. Conclusão

Na ordem, com a OP travada antes dos insumos (Production 02 D2):
1. OP pendente (hoje).
2. Sem prazos copiados (OP da virada): lê a ficha atual; sem validade → `409 RECIPE_WITHOUT_SHELF_LIFE`; com validade, copia com `copied_at_completion = true`.
3. Modo: o informado precisa estar nos copiados (`CONSERVATION_MODE_NOT_ALLOWED`); sem informar, o primeiro.
4. Porcionamento: `whole` por padrão. Em `portions`: unidade da mesma grandeza (`PORTION_UNIT_NOT_COMPATIBLE`), quantidade exata na base (regra da decisão 38), `count × quantity ≤ rendimento real` (`PORTIONING_EXCEEDS_YIELD`), `count + (1 se houver restante) ≤ 50` (`LABEL_LIMIT_EXCEEDED`).
5. `post_production_completion(..., lot=LotRequest(...), use_separated=True)`; `SeparatedStockInsufficientError` → `409 SEPARATED_STOCK_INSUFFICIENT`.
6. Grava modo, porcionamento e `lot_id`; responde com `lot`.

### 6.5. Perda culposa

`post_production_loss(..., use_separated=True)`; sem mudança no corpo nem na resposta.

### 6.6. Leitura

- Lista: para as pendentes da página, uma chamada a `get_separation_coverage` com os semi-preparados delas; `separation_status = separated` se todos cobertos, `missing` se algum falta, `null` sem semi-preparado.
- Detalhe pendente: cobertura (`planned_lots` pelas `entries` de `get_separation_coverage`, cortadas no necessário) e `suggest_lots_to_separate` por item semi-preparado.
- Detalhe concluído: `consumed_lots` pelas alocações das Saídas da OP (`reference_id`), lidas pelo contrato do `inventory`; `lot` pelo `lot_id`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Modo e porcionamento são opcionais na API (padrão: primeiro modo copiado e lote inteiro); a tela sempre manda os dois. Mantém os testes e integrações de hoje. |
| D2 | `PORTION_UNIT_NOT_COMPATIBLE` é código novo, porque a medida da porção pode ser menor que a unidade de controle (2 L ou 500 ml num molho em L). |
| D3 | OPs concluídas antes da migração continuam sem lote; o `CHECK` só exige lote nas concluídas com porcionamento gravado. |
| D4 | A cobertura da lista é calculada por página, numa chamada ao contrato, para não fazer uma consulta por OP. |

## 8. Ajustes em outras specs

- Production 01 e 02: notas de revisão — abertura recusa ficha sem validade e copia prazos; conclusão com modo, porcionamento, separado e lote.
- Acordo §4.4: acrescentar `PORTION_UNIT_NOT_COMPATIBLE`.

## 9. Critérios de aceite

- [x] Migração aplica e reverte; `alembic check` limpo.
- [x] Abertura recusa ficha sem validade e copia os prazos.
- [x] Conclusão cria o lote com modo, porções e validade pelo menor prazo; exige o separado; OP da virada copia os prazos.
- [x] Perda culposa tira do separado primeiro.
- [x] Lista, prévia e detalhe com os campos da §5.
- [x] Duas OPs disputando o mesmo separado: a segunda é recusada.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_orders_shelf_life.py`**
1. Prévia com ficha sem validade → `422 RECIPE_WITHOUT_SHELF_LIFE` em `lines.0.recipe_id`.
2. Abertura com ficha sem validade → mesma recusa; nenhuma OP criada.
3. Abertura copia os prazos na ordem da ficha.
4. Editar a ficha depois não muda os prazos da OP pendente.
5. OP da virada (sem prazos copiados) conclui copiando os prazos atuais; `copied_at_completion`.
6. OP da virada com ficha sem validade → `409 RECIPE_WITHOUT_SHELF_LIFE`.
7. Prévia: `separated_quantity` no semi-preparado; `null` no bruto.
8. Prévia: status continua pelo livre, mesmo com separado zero (V4).

**`test_orders_lot_completion.py`**
9. Concluir sem modo e sem porcionamento: primeiro modo, lote inteiro, uma etiqueta.
10. Concluir com outro modo copiado: validade pelo prazo dele.
11. Modo fora dos copiados → `422 CONSERVATION_MODE_NOT_ALLOWED`.
12. Porcionar 4 × 2 L em 9,5 L: quatro porções e restante de 1,5 L.
13. Porção em ml numa OP em L: aceita e convertida.
14. Porção em kg numa OP em L → `422 PORTION_UNIT_NOT_COMPATIBLE`.
15. Porções acima do rendimento → `422 PORTIONING_EXCEEDS_YIELD`.
16. 50 porções com restante (51 etiquetas) → `422 LABEL_LIMIT_EXCEEDED`.
17. Porção não exata na base (0,0005 L) → `422 VALIDATION_ERROR`.
18. Semi-preparado sem separado → `409 SEPARATED_STOCK_INSUFFICIENT` com a falta; nada gravado.
19. Semi-preparado separado: consumido pelo PVPS; separado zerado; porções Usadas.
20. Menor prazo: lote consumido vence antes; `lot.limited_by` aponta para ele.
21. Separado do "Sem lote": `lot.origin_unlotted`.
22. Lote com o código da OP; `lot_id` gravado na OP.
23. Resposta da conclusão com `lot`.
24. Perda culposa: semi-preparado sai do separado primeiro.
25. Cancelar sem uso não mexe no separado.
26. Insumo bruto continua com `INSUFFICIENT_STOCK` como hoje.

**`test_orders_lot_reading.py`**
27. Lista: `separation_status` `separated`, `missing` e `null`.
28. Lista: `lot` na concluída.
29. Detalhe pendente: `separated_quantity`, `missing_quantity`, `suggested_lot` e `planned_lots` na ordem do PVPS, cortados no necessário.
30. Detalhe concluído: `consumed_lots` com os lotes e o "Sem lote".
31. Detalhe: `shelf_lives` copiados e `lot`.
32. OP concluída antes da migração: `lot = null`, sem erro.
33. Cozinheiro lê tudo, sem valores em R$ (como hoje).

**`test_orders_lot_concurrency.py`**
34. Duas OPs concluindo com o mesmo separado (`committed_production_company`): uma conclui, a outra recebe `409 SEPARATED_STOCK_INSUFFICIENT`.
