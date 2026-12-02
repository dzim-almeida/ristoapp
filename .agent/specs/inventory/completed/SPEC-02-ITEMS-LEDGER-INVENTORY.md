# Inventory 02 — Insumos, embalagens e livro-razão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 01 |
| Bloqueia     | Inventory 03, Inventory 04, Inventory 06, Inventory 07 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 1, 3, 4, 5, 9, 10, 11, 12, 14, 15, 16, 18, 20, 23; plano do time ([`README.md`](../../../docs/inventory/README.md)) §3 a §6 e §9 |

> **Revisão 1 (2026-10-07) — auditoria e `is_newly_created` (Inventory 04 §8, aprovada pelo usuário):** (1) o `create_item` (§6.7.1, passo 8) passa `item_id` e `entity_name` ao `audit.record` (revisão 2 da Inventory 01): no registro do insumo, `item_id` = id do insumo e `entity_name` = nome do insumo; em cada embalagem, `item_id` = id do insumo e `entity_name` = nome da embalagem. O caso 30 confere os dois campos. (2) Os casos 28 e 49 passam a esperar o campo `is_newly_created` no `ItemOut`, acrescentado pela Inventory 04 (implementada depois desta; até lá, os casos seguem sem o campo).

> **Revisão 2 (2026-10-07) — implementação:** (1) **Caso 55:** o insumo inativo passa a ser "Muzzarela". Pelos limites calibrados do §6.7.4, "Muçarela" × "Mussarela Búfala" dá `similarity` 0,32 e `word_similarity` 0,46 e não avisa; os limites ficam como estão (aprovado pelo usuário). (2) **Caso 28:** as embalagens vêm em ordem de nome normalizado (§4.3 e caso 54), então "Caixa" antes de "Lata"; o JSON de exemplo do §4.3 só ilustra os campos. (3) As regras entre campos do `CreateItemRequest` saem com o `field` do campo (`max_stock`, `packages`, `initial_stock.package_index`, `initial_cost`) por um `ValidationError` lançado no `model_validator`. (4) Os `422` de negócio (`CATEGORY_INACTIVE`, `UNIT_NOT_ALLOWED`, `INITIAL_COST_REQUIRED`) usam `AppError` com status 422, como o `password_reused` do `auth`, sem classe nova no `core`. (5) `InventoryItem` ganha os relacionamentos `category` e `packages` (`lazy="raise"`), usados pelo `selectinload` do `get_item`; nada muda no banco.

> **Revisão 3 (2026-10-13) — ADR-001 (Inventory 09):** `valuation_method` saiu do cadastro e do `ItemOut`; `current_cost` virou `average_cost`; entrou `last_purchase_cost`. O cadastro ainda aceita e ignora `valuation_method` até a Inventory 10 estar em produção.

> **Revisão 4 (2026-10-13) — Transactions 01:** linhas do livro-razão ganham `reason`, `notes`, `actor_name` e `balance_after` (migração `04a352bde6ae`); toda gravação passa por `ledger.append`; o saldo é lido da última linha (`balance_after`), não mais por `SUM`.

> **Revisão 5 (2026-10-22) — Fichas técnicas (Inventory 11):** `ItemOut` ganhou `kind` (`raw` · `semi_prepared`) e `correction_factor` (2 casas, de 1,00 a 99,99, visíveis para todos os papéis); `POST /items` aceita `correction_factor` (padrão `1.00`) e recusa `kind` com `422`; a auditoria de criação registra os dois campos (migração `b22cac0d0741`).

> **Revisão 6 (2026-11-19) — Insumo de revenda (Inventory 24):** `is_resale` no cadastro, na edição e na lista (com filtro); semi-preparado nunca (`CHECK resale_only_raw` e `422 RESALE_NOT_ALLOWED`).

> **Revisão 7 (2026-12-02):** [Inventory 27](./SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md): o nível "crítico" do estoque e o "vence em breve" dos lotes vêm dos parâmetros vigentes da empresa (`settings.public.get_parameters`, lidos uma vez por caso de uso). As constantes `CRITICAL_RATIO` e `EXPIRING_SOON_HOURS` saíram; sem parâmetros confirmados, os valores são os de antes (50% do mínimo e 24 h).

---

## 1. Objetivo

Criar as três tabelas que sustentam o estoque da fase 1 e o cadastro de insumo:

- **`inventory_items`:** o insumo, com unidade base e de exibição, SKU, faixa de estoque e regra de valoração;
- **`inventory_item_packages`:** as embalagens do insumo, com fator na unidade base;
- **`stock_movements`:** o livro-razão. O saldo de um insumo é sempre a soma dos lançamentos dele, nunca um campo editável. Cada lançamento guarda o custo médio após ele (decisão 4).

Rotas desta spec:
- `POST /items`: cadastra o insumo, as embalagens e o saldo inicial numa transação só;
- `GET /items/{item_id}`: detalhe;
- `GET /items/similar`: aviso de nome parecido.

O cozinheiro vê tudo sem valores em R$ (decisão 16).

## 2. Escopo

**Dentro do escopo**
- Models, migração (com `pg_trgm`) e triggers do livro-razão (decisão 3).
- Conversão de unidades e embalagens (decisão 9), arredondamentos (decisão 10), custo médio móvel e última compra (decisão 4), faixa de nível (decisão 11).
- Tipo `DecimalText` no `core` e a regra de decimais da `api-contract` (decisão 18).
- Categorias: `item_count` e bloqueio da exclusão com insumos (`CATEGORY_IN_USE`), como previsto na Inventory 01 §8.
- `router.py` e `schema.py` viram pastas `routers/` e `schemas/` (Inventory 01 D9).

**Fora do escopo**
- `GET /items` (lista) e `GET /items/summary`: Inventory 03.
- Edição, troca de regra, status, troca de unidade base, exclusão, rotas de embalagem e histórico: Inventory 04.
- Lançamentos além do saldo inicial (`purchase`, saídas, ajustes): motor transacional. Os tipos já existem no `CHECK` para não exigir migração.
- Telas: Inventory 05 a 08.

---

## 3. Arquivos afetados

```
backend/
├── alembic/versions/<rev>_inventory_create_items_packages_and_stock_movements.py  # CRIAR (§6.4)
├── src/
│   ├── main.py                                    # ALTERAR — dois routers do inventory (§6.11)
│   ├── core/validators/
│   │   ├── decimal.py                             # CRIAR — parse_decimal_text (§6.1)
│   │   ├── types.py                               # ALTERAR — DecimalText
│   │   └── __init__.py                            # ALTERAR — exporta DecimalText
│   └── modules/inventory/
│       ├── constants.py                           # ALTERAR — limites, casas, similaridade (§6.2)
│       ├── units.py                               # CRIAR — unidades e conversão (§6.3)
│       ├── valuation.py                           # CRIAR — arredondamento, custo, faixa (§6.6)
│       ├── dependencies.py                        # CRIAR — InventoryWriterContext (§6.10)
│       ├── errors.py                              # ALTERAR — códigos novos (§4.5)
│       ├── schema.py → schemas/categories.py      # MOVER (git mv) e ALTERAR — item_count
│       ├── schemas/items.py                       # CRIAR (§5)
│       ├── router.py → routers/categories.py      # MOVER (git mv), sem mudança de rota
│       ├── routers/items.py                       # CRIAR (§6.9)
│       ├── services/categories.py                 # ALTERAR — item_count e CATEGORY_IN_USE (§6.8)
│       ├── services/items.py                      # CRIAR (§6.7)
│       └── database/
│           ├── model.py                           # ALTERAR — três models (§6.5)
│           └── repository.py                      # ALTERAR — funções novas (§6.5)
└── tests/
    ├── core/validators/test_decimal.py            # CRIAR
    └── modules/inventory/
        ├── conftest.py                            # ALTERAR — fábricas de insumo e lançamento
        ├── test_units.py                          # CRIAR
        ├── test_valuation.py                      # CRIAR
        ├── test_item_models.py                    # CRIAR — constraints e triggers
        ├── test_items_create.py                   # CRIAR — POST /items
        ├── test_items_read.py                     # CRIAR — GET /items/{id} e /items/similar
        └── test_categories.py                     # ALTERAR — item_count e CATEGORY_IN_USE (§9.7)
.agent/rules/api-contract.md                       # ALTERAR — decimais (§6.12)
```

- O `alembic/env.py` não muda: os models novos ficam no mesmo `database/model.py` já registrado.
- Testes que importam `src.modules.inventory.schema` ou `.router` passam a importar dos caminhos novos. Na Inventory 01 só os testes de rota tocam esses arquivos, e pelo `client`, então a expectativa é nenhuma mudança de import. Conferir com `grep` ao mover.
- **Teste existente que muda:** caso 18 de `test_categories.py` (Inventory 01). A lista de campos ganha `item_count`.

---

## 4. Contrato da API

Prefixo `/api/v1/inventory`, `Authorization: Bearer` obrigatório, `Cache-Control: no-store` (Inventory 01).

### 4.1. Unidades, decimais e valores

| Conceito | Valores e formato |
|----------|-------------------|
| Unidade de medida (`unit`) | `kg`, `g`, `l`, `ml`, `un`. Escolhida no cadastro; vira a unidade de **exibição** do insumo. A tela mostra "L" para `l` |
| Unidade base (`base_unit`) | `g` (de `kg`/`g`), `ml` (de `l`/`ml`), `un`. Derivada, nunca enviada |
| Regra de valoração (`valuation_method`) | `moving_average` ("Custo médio", padrão) ou `last_purchase` ("Última compra") |
| Faixa (`stock_level`) | `out_of_stock`, `critical`, `low`, `ideal`, `excess` (decisão 11) |
| Decimais | **String** em ponto fixo nos dois sentidos (`"12.500"`), sem expoente e sem separador de milhar. Número JSON é recusado (§6.1) |

Casas decimais nas respostas, sempre fixas:

| Valor | Casas | Exemplo |
|-------|-------|---------|
| Quantidades na unidade de exibição (`stock`, `min_stock`, `max_stock`, `factor_display`) | 3 | `"12.000"` |
| Fator da embalagem na unidade base (`factor`) | 4 | `"1200.0000"` |
| Dinheiro (`stock_value`) | 2 | `"129.00"` |
| Custo por unidade de exibição (`current_cost`) | 4 | `"10.7500"` |

### 4.2. `POST /items` — admin e estoquista

```json
{
  "name": "Milho em conserva",
  "sku": "PRD-00124",
  "category_id": "7c0e…",
  "description": "Peso drenado. Marca preferida: Exemplo.",
  "unit": "kg",
  "valuation_method": "moving_average",
  "min_stock": "5",
  "max_stock": "30",
  "packages": [
    { "name": "Lata", "factor": { "quantity": "1.2", "unit": "kg" } },
    { "name": "Caixa", "factor": { "quantity": "14.4", "unit": "kg" } }
  ],
  "initial_stock": { "quantity": "10", "package_index": 0 },
  "initial_cost": { "total_value": "129.00" }
}
```

| Campo | Obrigatório | Regra |
|-------|-------------|-------|
| `name` | Sim | `clean_name` (Inventory 01 §6.2); de 2 a 120 caracteres |
| `sku` | Não | Espaços nas pontas saem; vazio vira `null`. Até 40 caracteres de `A–Z a–z 0–9 . _ / -` e espaço |
| `category_id` | Sim | Categoria da empresa, ativa |
| `description` | Não | Espaços nas pontas saem; vazio vira `null`; até 1000 caracteres |
| `unit` | Sim | Um dos cinco (§4.1) |
| `valuation_method` | Sim | `moving_average` ou `last_purchase`. O estoquista também escolhe (decisão 23) |
| `min_stock`, `max_stock` | Sim | Decimais na unidade `unit`, até 3 casas, de 0 a 999999.999; `max_stock > min_stock` |
| `packages` | Não (padrão `[]`) | Até 20. `name` com `clean_name`, de 1 a 60 caracteres, único na lista sem diferenciar maiúsculas e acentos. `factor.quantity` > 0, até 3 casas, até 99999.999; `factor.unit` da mesma grandeza da unidade base (`un` só com `un`) |
| `initial_stock` | Sim | `quantity` de 0 a 999999.999, até 3 casas, e **exatamente um** entre `unit` (da mesma grandeza) e `package_index` (posição em `packages`) |
| `initial_cost` | Sim se `initial_stock.quantity > 0`; proibido se `= 0` | **Exatamente um** entre `total_value` (> 0, até 2 casas, até 99999999.99) e `unit_price` (> 0, até 4 casas, até 99999.9999, preço por unidade de `initial_stock`: por kg, por lata) |

Resposta `201`: `SuccessResponse[ItemOut]` (§4.3), com o saldo já lançado.

Exemplo do corpo acima:
- 10 latas × 1.200 g = 12.000 g, valor R$ 129,00;
- custo de R$ 0,01075000 por grama, ou seja, `"current_cost": "10.7500"` por kg;
- `"stock": "12.000"` (kg) e `"stock_value": "129.00"`;
- `stock_level` `ideal` (12 kg entre 5 e 30 kg).

### 4.3. `GET /items/{item_id}` — todos os papéis

Resposta `200`: `SuccessResponse[ItemOut]`:

```json
{
  "id": "…",
  "name": "Milho em conserva",
  "sku": "PRD-00124",
  "description": "Peso drenado. Marca preferida: Exemplo.",
  "category": { "id": "7c0e…", "name": "Secos", "is_active": true },
  "unit": "kg",
  "base_unit": "g",
  "valuation_method": "moving_average",
  "min_stock": "5.000",
  "max_stock": "30.000",
  "stock": "12.000",
  "stock_level": "ideal",
  "current_cost": "10.7500",
  "stock_value": "129.00",
  "is_active": true,
  "packages": [
    { "id": "…", "name": "Lata", "factor": "1200.0000", "factor_display": "1.200", "is_active": true, "in_use": true },
    { "id": "…", "name": "Caixa", "factor": "14400.0000", "factor_display": "14.400", "is_active": true, "in_use": false }
  ],
  "created_at": "…",
  "updated_at": "…"
}
```

- `current_cost` e `stock_value` são `null` para o **cozinheiro** (decisão 16). Para os outros papéis:
  - `current_cost` é `null` só quando não há custo conhecido (insumo sem lançamento);
  - `stock_value` é `"0.00"` com saldo zero.
- `packages` vem em ordem de nome normalizado, ativas e inativas. `in_use` diz se algum lançamento usa a embalagem, o que serve à tela de detalhe (Inventory 08).
- Insumo inexistente ou de outra empresa: `404 ITEM_NOT_FOUND`. Insumo inativo é lido normalmente.

### 4.4. `GET /items/similar` — todos os papéis

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `name` | `str` | Obrigatório, de 1 a 120 caracteres depois de `clean_name` |
| `exclude_item_id` | `uuid` | Opcional; tira o próprio insumo da resposta (edição, Inventory 08) |

Resposta `200`: `SuccessResponse[list[SimilarItemOut]]`, **até 5**, sem paginação (limite fixo, `api-contract` §4.7):

```json
{ "success": true, "data": [ { "id": "…", "name": "Mussarela", "is_active": true, "is_exact": false } ] }
```

- `is_exact`: o nome normalizado é idêntico. O cadastro com esse nome é bloqueado (`409 ITEM_ALREADY_EXISTS`).
- Entram ativos e **inativos** (decisão 14): a tela sugere reativar.
- Critério e ordem no §6.7.4. Nome normalizado com menos de 3 caracteres devolve `[]`.

### 4.5. Códigos de erro novos — `inventory/errors.py`

| Código | Status | Mensagem (tela) | `field` | Onde |
|--------|--------|-----------------|---------|------|
| `ITEM_NOT_FOUND` | `404` | "Insumo não encontrado." | — | `GET /items/{item_id}` |
| `ITEM_ALREADY_EXISTS` | `409` | Ativo: "Já existe um insumo com este nome." · Inativo: "Já existe um insumo inativo com este nome. Reative-o em vez de cadastrar outro." | `name` | `POST /items` |
| `SKU_ALREADY_EXISTS` | `409` | "Este SKU já está em uso em outro insumo." | `sku` | `POST /items` |
| `CATEGORY_NOT_FOUND` | `404` | "Categoria não encontrada." (já existe) | `category_id` | `POST /items` com categoria inexistente ou de outra empresa |
| `CATEGORY_INACTIVE` | `422` | "Esta categoria está inativa. Escolha outra ou reative-a." | `category_id` | `POST /items` |
| `UNIT_NOT_ALLOWED` | `422` | "Esta unidade não combina com a unidade de medida do insumo." | `initial_stock.unit` ou `packages.{i}.factor.unit` | `POST /items` |
| `INITIAL_COST_REQUIRED` | `422` | "Informe o custo do estoque inicial." | `initial_cost` | `POST /items` |
| `CATEGORY_IN_USE` | `409` | "Esta categoria tem insumos vinculados e não pode ser excluída. Inative-a." | — | `DELETE /categories/{category_id}` |

Validações de formato (tipos, casas, limites, mínimo ≥ máximo, embalagem repetida no corpo, `initial_cost` com estoque zero, `package_index` fora da lista) são `422 VALIDATION_ERROR` do schema, com o campo em `details`.

### 4.6. Mudanças nas rotas de categoria (Inventory 01)

- `CategoryOut` ganha `item_count`: número de insumos da categoria, ativos e inativos. Vale para todas as rotas que devolvem `CategoryOut`, inclusive `created` das sugeridas, onde é sempre `0`.
- `DELETE /categories/{category_id}` com insumos: `409 CATEGORY_IN_USE`, nada apagado e nenhuma auditoria.

---

## 5. Schemas — `inventory/schemas/items.py`

```python
Quantity = Annotated[Decimal, DecimalText, Field(ge=0, le=Decimal("999999.999"), decimal_places=3)]
PositiveFactor = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999.999"), decimal_places=3)]
Money = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999999.99"), decimal_places=2)]
UnitPrice = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999.9999"), decimal_places=4)]
ItemName = Annotated[str, BeforeValidator(clean_name), StringConstraints(min_length=2, max_length=120)]
PackageName = Annotated[str, BeforeValidator(clean_name), StringConstraints(min_length=1, max_length=60)]


class Unit(StrEnum):
    KG = "kg"
    G = "g"
    L = "l"
    ML = "ml"
    UN = "un"


class BaseUnit(StrEnum):
    G = "g"
    ML = "ml"
    UN = "un"


class ValuationMethod(StrEnum):
    MOVING_AVERAGE = "moving_average"
    LAST_PURCHASE = "last_purchase"


class StockLevel(StrEnum):
    OUT_OF_STOCK = "out_of_stock"
    CRITICAL = "critical"
    LOW = "low"
    IDEAL = "ideal"
    EXCESS = "excess"


class UnitQuantity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: PositiveFactor
    unit: Unit


class PackageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PackageName
    factor: UnitQuantity


class InitialStockRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: Quantity
    unit: Unit | None = None
    package_index: Annotated[int, Field(ge=0)] | None = None

    @model_validator(mode="after")
    def exactly_one_unit(self) -> Self:
        if (self.unit is None) == (self.package_index is None):
            raise ValueError("Informe a unidade ou a embalagem do estoque inicial.")
        return self


class InitialCostRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_value: Money | None = None
    unit_price: UnitPrice | None = None

    @model_validator(mode="after")
    def exactly_one_value(self) -> Self:
        if (self.total_value is None) == (self.unit_price is None):
            raise ValueError("Informe o valor total ou o preço por unidade.")
        return self


class CreateItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ItemName
    sku: Annotated[str | None, BeforeValidator(blank_to_none), StringConstraints(max_length=40, pattern=SKU_PATTERN)] = None
    category_id: uuid.UUID
    description: Annotated[str | None, BeforeValidator(blank_to_none), StringConstraints(max_length=1000)] = None
    unit: Unit
    valuation_method: ValuationMethod
    min_stock: Quantity
    max_stock: Quantity
    packages: Annotated[list[PackageRequest], Field(max_length=20)] = []
    initial_stock: InitialStockRequest
    initial_cost: InitialCostRequest | None = None

    # model validators: max_stock > min_stock (field max_stock); package names unique by
    # normalize_name (field packages); package_index < len(packages) (field initial_stock.package_index);
    # initial_cost absent when initial_stock.quantity == 0 (field initial_cost)


class CategoryRefOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool


class PackageOut(BaseModel):
    id: uuid.UUID
    name: str
    factor: Decimal          # base unit, 4 places
    factor_display: Decimal  # item display unit, 3 places
    is_active: bool
    in_use: bool


class ItemOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    description: str | None
    category: CategoryRefOut
    unit: Unit
    base_unit: BaseUnit
    valuation_method: ValuationMethod
    min_stock: Decimal
    max_stock: Decimal
    stock: Decimal
    stock_level: StockLevel
    current_cost: Decimal | None
    stock_value: Decimal | None
    is_active: bool
    packages: list[PackageOut]
    created_at: datetime
    updated_at: datetime


class SimilarItemsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, BeforeValidator(clean_name), StringConstraints(min_length=1, max_length=ITEM_NAME_MAX_LENGTH)]
    exclude_item_id: uuid.UUID | None = None


class SimilarItemOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool
    is_exact: bool
```

- `DecimalText` (§6.1) roda antes da validação de `Decimal`, então `Field(decimal_places=...)` e os limites valem normalmente: `"1.2345"` com 3 casas é `422` (conferido).
- Mensagens dos `model_validator` aparecem na tela (`details`), por isso em PT-BR, como os validadores do `core`.
- O `ItemOut` é montado pelo service com os decimais já em casas fixas (`valuation.py`). O Pydantic serializa `Decimal` como string e mantém as casas (`Decimal("1.20")` → `"1.20"`, conferido).
- `CategoryOut` (`schemas/categories.py`) ganha `item_count: int`.

---

## 6. Especificação técnica

### 6.1. `core/validators/decimal.py` e `DecimalText`

**Conferido** com script descartável (Pydantic 2.13.5, 2026-10-07):
- número JSON grande passa por `float` e perde precisão (`12345678901234567.123` → `12345678901234568`), mesmo com `strict=True`;
- `"1e3"` é aceito como `Decimal('1E+3')`;
- `"1,5"` dá `decimal_parsing`;
- `"NaN"` e `"Infinity"` dão `finite_number`.

```python
_FIXED_POINT = re.compile(r"-?\d+(\.\d+)?")


def parse_decimal_text(value: object) -> Decimal:
    """Decimal from a fixed-point JSON string; JSON numbers are refused (float precision)."""
    if not isinstance(value, str):
        raise ValueError("Envie o número como texto, por exemplo \"12.5\".")
    text = value.strip()
    if not _FIXED_POINT.fullmatch(text):
        raise ValueError("Use apenas dígitos e ponto decimal, por exemplo \"12.5\".")
    return Decimal(text)
```

```python
# core/validators/types.py
DecimalText = BeforeValidator(parse_decimal_text)
```

Uso: `Annotated[Decimal, DecimalText, Field(...)]`. É genérico, e por isso fica no `core` (não importa nada de `modules/`).

### 6.2. `inventory/constants.py` (acréscimos)

```python
ITEM_NAME_MAX_LENGTH = 120
SKU_MAX_LENGTH = 40
SKU_PATTERN = r"^[A-Za-z0-9 ._/-]+$"
DESCRIPTION_MAX_LENGTH = 1000
PACKAGE_NAME_MAX_LENGTH = 60
PACKAGES_PER_ITEM_MAX = 20

QUANTITY_PLACES = Decimal("0.001")      # typed and displayed quantities
BASE_PLACES = Decimal("0.0001")         # stored base quantities and factors
MONEY_PLACES = Decimal("0.01")
UNIT_COST_PLACES = Decimal("0.00000001")  # cost per base unit (plan §5)
DISPLAY_COST_PLACES = Decimal("0.0001")   # cost per display unit in responses

CRITICAL_RATIO = Decimal("0.5")         # decision 11

SIMILARITY_MIN = 0.4                    # §6.7.4, calibrated on 2026-10-07
WORD_SIMILARITY_MIN = 0.8
SIMILAR_ITEMS_LIMIT = 5
SIMILAR_MIN_NORMALIZED_LENGTH = 3
```

### 6.3. `inventory/units.py`

```python
# unit -> (base unit, factor to the base)
UNIT_TO_BASE: dict[Unit, tuple[BaseUnit, Decimal]] = {
    Unit.KG: (BaseUnit.G, Decimal(1000)),
    Unit.G: (BaseUnit.G, Decimal(1)),
    Unit.L: (BaseUnit.ML, Decimal(1000)),
    Unit.ML: (BaseUnit.ML, Decimal(1)),
    Unit.UN: (BaseUnit.UN, Decimal(1)),
}


def base_unit_of(unit: Unit) -> BaseUnit: ...
def is_compatible(unit: Unit, base: BaseUnit) -> bool: ...
def factor_to_base(unit: Unit) -> Decimal: ...
def to_base(quantity: Decimal, factor: Decimal) -> Decimal:
    """quantity × factor, rounded half up to 4 places (decision 10)."""
def to_display(base_quantity: Decimal, unit: Unit) -> Decimal:
    """base ÷ unit factor, rounded half up to 3 places."""
```

Conversão entre grandezas não existe (plano §4): `kg` num insumo de base `un` é `UNIT_NOT_ALLOWED`. Isso inclui o fator da embalagem: "Caixa contém 12 un" é válida para base `un`; "Saco contém 5 kg" não é.

### 6.4. Migração — `<rev>_inventory_create_items_packages_and_stock_movements.py`

Autogenerate (`-m "inventory: create items, packages and stock movements"`) revisado pela skill `migration`, mais as partes à mão:

```python
def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    # ... create_table inventory_items, inventory_item_packages, stock_movements (autogenerate) ...
    op.execute(LEDGER_DELETE_GUARD_FUNCTION)
    op.execute(
        "CREATE TRIGGER stock_movements_no_update BEFORE UPDATE ON stock_movements "
        "FOR EACH ROW EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER stock_movements_no_truncate BEFORE TRUNCATE ON stock_movements "
        "FOR EACH STATEMENT EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER stock_movements_delete_only_by_item_cascade BEFORE DELETE ON stock_movements "
        "FOR EACH ROW EXECUTE FUNCTION stock_movements_guard_delete()"
    )


LEDGER_DELETE_GUARD_FUNCTION = """
CREATE FUNCTION stock_movements_guard_delete() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  -- Only the cascade from deleting the item reaches here with the item already gone
  -- (newly created item, plan §7). Any other DELETE is refused.
  IF EXISTS (SELECT 1 FROM inventory_items WHERE id = OLD.item_id) THEN
    RAISE EXCEPTION 'DELETE on stock_movements is not allowed: append-only table';
  END IF;
  RETURN OLD;
END
$$;
"""
```

- `inventory_block_mutation()` é a função da Inventory 01.
- O `downgrade()` desfaz tudo na ordem inversa: os triggers, a função, as tabelas e, por fim, `DROP EXTENSION IF EXISTS pg_trgm`. A extensão nasce nesta migração e só ela a usa.
- **Comportamento conferido** com teste descartável no Postgres 16 local (2026-10-07), numa transação revertida:
  - o `DELETE` em cascata do insumo passa pelo trigger e apaga também um estorno junto com o lançamento original (FK para a própria tabela);
  - a FK `package_id` sem `ON DELETE` (`NO ACTION`) não atrapalha o cascade e barra a exclusão direta de embalagem usada;
  - dois lançamentos da mesma transação têm o **mesmo** `created_at` (`now()` é o início da transação), por isso a ordem vem de `entry_number` (§6.5).
- `CREATE EXTENSION` no Neon: a extensão está na lista suportada. A suíte completa sem `TEST_DB` roda as migrações numa branch do Neon e confirma (critério de aceite).

### 6.5. `inventory/database/model.py` e `repository.py`

```python
class InventoryItem(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "inventory_items"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name="uq_inventory_items_company_normalized_name"),
        UniqueConstraint("company_id", "normalized_sku", name="uq_inventory_items_company_normalized_sku"),
        CheckConstraint("base_unit IN ('g', 'ml', 'un')", name="base_unit_valid"),
        CheckConstraint(
            "(base_unit = 'g' AND unit IN ('kg', 'g')) OR (base_unit = 'ml' AND unit IN ('l', 'ml'))"
            " OR (base_unit = 'un' AND unit = 'un')",
            name="unit_matches_base",
        ),
        CheckConstraint("valuation_method IN ('moving_average', 'last_purchase')", name="valuation_method_valid"),
        CheckConstraint("min_stock >= 0", name="min_stock_not_negative"),
        CheckConstraint("max_stock > min_stock", name="max_stock_above_min"),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)
    sku: Mapped[str | None] = mapped_column(String(SKU_MAX_LENGTH))
    normalized_sku: Mapped[str | None] = mapped_column(String(SKU_MAX_LENGTH))  # casefold
    description: Mapped[str | None] = mapped_column(Text)
    base_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    unit: Mapped[str] = mapped_column(String(2), nullable=False)  # display unit (decision 9)
    valuation_method: Mapped[str] = mapped_column(String(20), nullable=False)
    min_stock: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # base unit
    max_stock: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # base unit
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class InventoryItemPackage(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "inventory_item_packages"
    __table_args__ = (
        UniqueConstraint("item_id", "normalized_name", name="uq_inventory_item_packages_item_normalized_name"),
        CheckConstraint("factor > 0", name="factor_positive"),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(PACKAGE_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(PACKAGE_NAME_MAX_LENGTH), nullable=False)
    factor: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # base unit per package
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class MovementType(StrEnum):
    INITIAL_BALANCE = "initial_balance"
    REVERSAL = "reversal"
    PURCHASE = "purchase"
    PRODUCTION_USE = "production_use"
    WASTE = "waste"
    STOCK_ADJUSTMENT = "stock_adjustment"


class StockMovement(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Ledger line. Append-only: UPDATE, TRUNCATE and direct DELETE are refused by triggers."""

    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint(f"movement_type IN ({_values(MovementType)})", name="movement_type_valid"),
        CheckConstraint("quantity <> 0", name="quantity_not_zero"),
        CheckConstraint("applied_factor > 0", name="applied_factor_positive"),
        CheckConstraint("(input_unit IS NULL) <> (package_id IS NULL)", name="unit_or_package"),
        CheckConstraint("input_unit IS NULL OR input_unit IN ('kg', 'g', 'l', 'ml', 'un')", name="input_unit_valid"),
        Index("ix_stock_movements_item_entry", "item_id", "entry_number"),
    )

    entry_number: Mapped[int] = mapped_column(BigInteger, Identity(always=True), nullable=False, unique=True)
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False)
    movement_type: Mapped[str] = mapped_column(String(30), nullable=False)
    reversal_of_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_movements.id"))
    input_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed, signed
    input_unit: Mapped[str | None] = mapped_column(String(2))
    package_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("inventory_item_packages.id"))  # NO ACTION
    applied_factor: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # snapshot (plan §4)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, signed
    total_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))  # signed like quantity
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # total_value / quantity
    average_cost_after: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # decision 4
    lot_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # transactional engine
    device_id: Mapped[str | None] = mapped_column(String(100))  # decision 15: empty in phase 1
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
```

**Precisões.** O plano (§9) usa `NUMERIC(14,4)` como exemplo. Aqui as colunas acompanham os limites de entrada do §4.2, para nenhuma conta estourar:
- até 999999,999 unidades de entrada × fator de embalagem de até 99.999,999 kg = 10¹⁴ g, daí `quantity` com `NUMERIC(20,4)`;
- custo por unidade base com 8 casas e folga de 12 dígitos inteiros (`NUMERIC(20,8)`).

**`entry_number`.** Coluna `BIGINT GENERATED ALWAYS AS IDENTITY` que dá a ordem do livro-razão. O `created_at` não serve para isso, porque empata dentro da mesma transação (§6.4).

Repository (todas filtram por `company_id`; nenhuma faz `commit`):

| Função | O que faz |
|--------|-----------|
| `get_category` (Inventory 01) | Ganha `for_share=False`, que aplica `FOR SHARE` (§6.7.1) |
| `get_item(session, *, company_id, item_id, for_update=False)` | Por id e empresa, `selectinload` das embalagens e da categoria |
| `find_item_by_normalized_name(...)`, `find_item_by_normalized_sku(...)` | Mensagem do `409` |
| `add_item`, `add_package`, `add_movement` | `add` + `flush` |
| `get_stock_snapshots(session, *, company_id, item_ids) -> dict[uuid.UUID, StockSnapshot]` | Por insumo: `balance` (`SUM(quantity)`), `average_cost` (`average_cost_after` do maior `entry_number`) e `last_purchase_cost` (`unit_cost` do maior `entry_number` entre `initial_balance`/`purchase` **sem estorno** apontando para ele). Em lote, para a Inventory 03 reaproveitar |
| `packages_in_use(session, *, company_id, package_ids) -> set[uuid.UUID]` | Embalagens citadas em algum lançamento |
| `find_similar_items(session, *, company_id, normalized_name, exclude_item_id, limit)` | §6.7.4 |
| `count_items_by_category(session, *, company_id, category_ids) -> dict[uuid.UUID, int]` | Para o `item_count` |

`StockSnapshot` é um `dataclass(frozen=True)` de `balance: Decimal`, `average_cost: Decimal | None` e `last_purchase_cost: Decimal | None`, todos na unidade base.

### 6.6. `inventory/valuation.py`

Funções puras, sem banco:

```python
def round_half_up(value: Decimal, places: Decimal) -> Decimal:
    return value.quantize(places, rounding=ROUND_HALF_UP)


def entry_total(cost: InitialCostRequest, input_quantity: Decimal) -> Decimal:
    """total_value as typed, or unit_price × typed quantity, to 2 places (decision 10)."""


def unit_cost(total_value: Decimal, base_quantity: Decimal) -> Decimal:
    return round_half_up(total_value / base_quantity, UNIT_COST_PLACES)


def moving_average_after(
    balance: Decimal, average: Decimal | None, quantity: Decimal, total_value: Decimal
) -> Decimal:
    """Average cost after an entry with cost (decision 4). With no stock left, the entry sets it."""
    if balance <= 0 or average is None:
        return unit_cost(total_value, quantity)
    return round_half_up((balance * average + total_value) / (balance + quantity), UNIT_COST_PLACES)


def current_cost(method: ValuationMethod, snapshot: StockSnapshot) -> Decimal | None:
    return snapshot.average_cost if method is ValuationMethod.MOVING_AVERAGE else snapshot.last_purchase_cost


def stock_value(balance: Decimal, cost: Decimal | None) -> Decimal:
    if balance <= 0 or cost is None:
        return Decimal("0.00")
    return round_half_up(balance * cost, MONEY_PLACES)


def stock_level(balance: Decimal, minimum: Decimal, maximum: Decimal) -> StockLevel:
    """Decision 11, evaluated in this order."""
    if balance <= 0:
        return StockLevel.OUT_OF_STOCK
    if balance <= minimum * CRITICAL_RATIO:
        return StockLevel.CRITICAL
    if balance < minimum:
        return StockLevel.LOW
    if balance > maximum:
        return StockLevel.EXCESS
    return StockLevel.IDEAL
```

- No exemplo do plano (§5), o custo médio móvel dá o resultado já documentado no acordo (decisão 4), coberto pelo caso 08:
  - saldo inicial de 20.000 g por R$ 900,00 (R$ 0,04500000/g);
  - saída de 9.000 g, deixando 11.000 g;
  - entrada de 4.000 g por R$ 200,00;
  - resultado: (11.000 × 0,045 + 200) ÷ 15.000 = R$ 0,04633333/g, e o estoque vale R$ 695,00.
- Na fase 1 só existe o saldo inicial, então `average_cost_after = unit_cost`. A função geral já fica pronta e testada para o motor transacional.
- O arredondamento do custo em 8 casas pode deixar diferenças de centavo no valor do estoque (R$ 687,49995 vira R$ 687,50). É aceito e documentado.

### 6.7. `inventory/services/items.py`

#### 6.7.1. `create_item(session, ctx, payload) -> ItemOut`

Uma transação; `commit` só no fim.

1. **Unidades.** `base = base_unit_of(payload.unit)`. Cada `packages[i].factor.unit` e o `initial_stock.unit` (se houver) precisam ser compatíveis com `base`, senão `UNIT_NOT_ALLOWED` com o `field` do item.
2. **Custo.** `initial_stock.quantity > 0` sem `initial_cost` dá `INITIAL_COST_REQUIRED`. O caso contrário (custo com estoque zero) já foi barrado pelo schema.
3. **Categoria.** `get_category(company_id=ctx.company_id, category_id=...)` com `FOR SHARE`, para a categoria não sumir até o `commit`.
   - Ausente: `CATEGORY_NOT_FOUND` (`field: "category_id"`).
   - Inativa: `CATEGORY_INACTIVE`.
4. **Duplicidade.** `find_item_by_normalized_name` encontra um igual: `ITEM_ALREADY_EXISTS` (mensagem de ativo ou inativo). `sku` informado e `find_item_by_normalized_sku` encontra um igual: `SKU_ALREADY_EXISTS`.
5. **Insumo.** Grava o insumo com mínimo e máximo convertidos para a base (`to_base(min_stock, factor_to_base(unit))`), dentro de um `begin_nested()`. Corrida em `uq_..._normalized_name` vira `ITEM_ALREADY_EXISTS`; em `uq_..._normalized_sku`, `SKU_ALREADY_EXISTS`; na FK da categoria (apagada entre a checagem e o insert), `CATEGORY_NOT_FOUND`.
6. **Embalagens.** Grava cada embalagem com `factor = to_base(factor.quantity, factor_to_base(factor.unit))`.
7. **Saldo inicial.** Só se `initial_stock.quantity > 0`:
   - `applied_factor` é o fator da embalagem indicada ou `factor_to_base(initial_stock.unit)`;
   - `quantity = to_base(initial_stock.quantity, applied_factor)`;
   - `total_value = entry_total(...)`;
   - `unit_cost = unit_cost(total_value, quantity)`;
   - `average_cost_after = moving_average_after(Decimal(0), None, quantity, total_value)`;
   - `movement_type = initial_balance`; grava `input_quantity`, `input_unit` ou `package_id`.

   Não há trava de linha: o insumo acabou de nascer nesta transação e ninguém mais o enxerga (decisão 20 vale a partir da Inventory 04).
8. **Auditoria.**
   - `create` do insumo, com o snapshot de `name`, `sku`, `category_id`, `description`, `base_unit`, `unit`, `valuation_method`, `min_stock`, `max_stock` (base) e `is_active`;
   - um `create` por embalagem, com `item_id`, `name`, `factor` e `is_active`;
   - decimais e UUIDs como string;
   - o saldo inicial vai para o livro-razão, **não** para a auditoria (plano §8).
9. **Fim.** `commit`, log `inventory_item_created company_id=… item_id=… user_id=… packages=N has_initial_balance=…` e devolve `get_item_out(...)`.

#### 6.7.2. `get_item_out(session, ctx, item_id) -> ItemOut`

1. Lê o insumo com `get_item`; ausente dá `ITEM_NOT_FOUND`.
2. Busca `get_stock_snapshots([item_id])` e `packages_in_use(...)`.
3. Monta o `ItemOut`:
   - quantidades com `to_display`;
   - `factor` com 4 casas e `factor_display` com `to_display(factor, unit)`;
   - `stock_level` calculado na base;
   - `current_cost` por unidade de exibição: custo base × `factor_to_base(unit)`, com 4 casas;
   - `stock_value` pela §6.6.
4. Se `ctx.role` for cozinheiro, `current_cost` e `stock_value` saem `None`. A regra fica em `_can_view_costs(ctx)`, reaproveitada pela Inventory 03.

#### 6.7.3. Resposta do cadastro

O `create_item` monta a resposta pelo mesmo `get_item_out`, depois do `commit`. Assim o `POST` e o `GET` nunca divergem.

#### 6.7.4. `find_similar(session, ctx, query) -> list[SimilarItemOut]`

`q = normalize_name(query.name)`. Com menos de 3 caracteres, devolve `[]`. Senão, uma consulta em `inventory_items` da empresa (sem o `exclude_item_id`) filtra por:

```
normalized_name = :q
OR similarity(normalized_name, :q) >= 0.4
OR word_similarity(:q, normalized_name) >= 0.8
OR word_similarity(normalized_name, :q) >= 0.8
```

- **Ordem:** idêntico primeiro, depois o maior dos três índices de forma decrescente, depois `normalized_name`. Limite de 5.
- **Sem índice GIN.** O filtro por `company_id` reduz a busca a algumas centenas de linhas por empresa. Índice trigram fica para quando o volume pedir.

**Limites calibrados** com teste descartável no Postgres 16 local (2026-10-07):

| Consulta × cadastrado | `similarity` | `word_similarity` | Avisa? |
|-----------------------|--------------|-------------------|--------|
| mussarela × mucarela | 0,462 | 0,462 | Sim |
| muzzarela × mussarela | 0,429 | 0,429 | Sim |
| mussarela × queijo mussarela | 0,588 | 1,000 | Sim |
| milho × milho em conserva | 0,333 | 1,000 | Sim (palavra) |
| azeite × azeitona | 0,455 | 0,714 | Sim |
| cebola × cebolinha | 0,417 | 0,714 | Sim |
| carne moida × carne seca | 0,353 | 0,500 | Não |
| file mignon × file de frango | 0,238 | 0,417 | Não |
| tomate × batata | 0,000 | 0,000 | Não |

Avisar em "azeite × azeitona" é aceitável: o aviso não bloqueia (plano §3).

### 6.8. `services/categories.py` (alterações)

- **`item_count`.** Toda resposta com `CategoryOut` preenche o campo com `count_items_by_category`, numa consulta por página, nunca uma por linha.
- **`delete_category`:**
  1. trava a categoria;
  2. com `count_items_by_category > 0`, lança `CATEGORY_IN_USE`, sem auditoria;
  3. senão, segue como na Inventory 01.

  Se um insumo for criado entre a contagem e o `DELETE`, a FK `RESTRICT` levanta `IntegrityError` com `fk_inventory_items_category_id_inventory_categories`, que também vira `CATEGORY_IN_USE`. Em tese isso não acontece: o cadastro trava a categoria com `FOR SHARE` (§6.7.1), e a exclusão espera.

### 6.9. Routers

- **`routers/categories.py`:** o `router.py` da Inventory 01, movido com `git mv`. Mantém `prefix="/api/v1/inventory"` e as mesmas rotas.
- **`routers/items.py`:**

```python
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/items/similar", response_model=SuccessResponse[list[SimilarItemOut]])
async def find_similar_items(ctx: CurrentContext, query: Annotated[SimilarItemsQuery, Query()], db: ...) -> ...: ...


@router.post("/items", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[ItemOut])
async def create_item(payload: CreateItemRequest, ctx: InventoryWriterContext, db: ...) -> ...: ...


@router.get("/items/{item_id}", response_model=SuccessResponse[ItemOut])
async def get_item(item_id: uuid.UUID, ctx: CurrentContext, db: ...) -> ...: ...
```

`/items/similar` é declarada antes de `/items/{item_id}` (`api-contract` §1.4). A Inventory 03 acrescenta `/items` e `/items/summary`, também antes.

### 6.10. `inventory/dependencies.py`

```python
InventoryWriterContext = Annotated[
    SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))
]
```

Fica no `inventory`, como pede o `auth` (aliases de combinação de papéis ficam no módulo que os usa).

### 6.11. `main.py`

Os dois routers são registrados (`inventory_categories_router`, `inventory_items_router`), no lugar do único da Inventory 01. Nada muda no `NO_STORE_PREFIXES`.

### 6.12. Regra `api-contract.md`

- **§3 (Corpo de sucesso)** ganha o item:
  > **Decimais** (quantidade, dinheiro, custo): string em ponto fixo nos dois sentidos (`"1234.500"`), sem expoente nem separador de milhar. A entrada recusa número JSON, porque o Pydantic converte números grandes por `float` e perde precisão (conferido em 2026-10-07). Use `Annotated[Decimal, DecimalText, Field(...)]` (`core/validators`). A saída tem casas fixas por tipo de valor, definidas na spec. O frontend valida com `z.string()` e não faz conta com `Number`.
- **§4, item 7** (escrito pela Inventory 01) passa a cobrir também resultado com limite fixo pequeno: "... em rota própria (`/{recursos}/options`), **ou resultado com limite fixo declarado na spec** (ex.: até 5 nomes parecidos em `/items/similar`, Inventory 02)."
- **§9:** sai a linha "Números decimais". A seção fica sem pendências (registrar "Nenhuma no momento").
- **Exceção do trigger:** nenhuma mudança na regra; vale a revisão 1 da Inventory 01 (`ProgrammingError`).

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Valores dos enums em minúsculas (`initial_balance`, `moving_average`, `kg`); os nomes do acordo (decisão 1) viram os nomes dos membros Python | Padrão do projeto (`"admin"`, `"active"`); o acordo fixou os conceitos, não a grafia |
| D2 | `DecimalText` recusa número JSON e expoente | Precisão (conferido) e um só formato entre frontend e backend |
| D3 | Precisões maiores que as do plano (`quantity` 20,4; custos 20,8) com limites de entrada | Nenhuma combinação válida de entrada estoura uma coluna |
| D4 | Saldo inicial por embalagem referenciada pela posição (`package_index`) na lista do mesmo corpo | A embalagem ainda não tem id; a posição é inequívoca |
| D5 | Custo inicial maior que zero | Plano §5 ("o estoque nasce valorado"); zero esconderia esquecimento |
| D6 | `initial_cost` com estoque zero é recusado (`422`), não ignorado | Evita a ilusão de que um custo foi gravado |
| D7 | Respostas em unidade de exibição e casas fixas; nenhuma conta no frontend (decisão 24) | O frontend só formata |
| D8 | `entry_number` (identity) ordena o livro-razão | `created_at` empata na mesma transação (conferido) |
| D9 | Similaridade sem índice GIN, com `similarity ≥ 0,4` ou `word_similarity ≥ 0,8` nos dois sentidos | Calibrado (§6.7.4); volume por empresa pequeno |
| D10 | `FOR SHARE` na categoria durante o cadastro | Fecha a corrida com a exclusão da categoria sem bloquear outros cadastros |
| D11 | `GET /items/{item_id}` traz as embalagens com `in_use` | A tela de detalhe precisa disso e evita uma rota a mais |
| D12 | SKU com caracteres restritos e comparação por `casefold` | Código interno legível; "prd-1" e "PRD-1" são o mesmo |

---

## 8. Ajustes em outras specs

- **Inventory 01:** caso 18 passa a incluir `item_count`; o §4.7 deixa de apontar o bloqueio como futuro. Nota de revisão na Inventory 01 ao concluir esta spec: "Revisão N — `item_count` e `CATEGORY_IN_USE` entregues pela Inventory 02".
- **Inventory 03:** reaproveita `get_stock_snapshots`, `_can_view_costs`, `to_display`, `current_cost`, `stock_value` e `stock_level`, sem duplicar a regra.
- **Inventory 04:** o "recém-criado" (decisão 12) é calculado sobre `movement_type IN ('initial_balance', 'reversal')`; o estorno grava `quantity` e `total_value` negativos e `average_cost_after` nulo quando o saldo volta a zero.

---

## 9. Critérios de aceite

- [x] A migração cria a extensão, as três tabelas, a função e os três triggers do livro-razão; `upgrade` → `downgrade -1` → `upgrade` e `alembic check` passam no banco local.
- [x] `UPDATE`, `TRUNCATE` e `DELETE` direto em `stock_movements` falham; apagar o insumo apaga os lançamentos e as embalagens em cascata.
- [x] `POST /items` grava insumo, embalagens, saldo inicial e auditoria numa transação, com as conversões e arredondamentos do §6; qualquer erro não deixa nada gravado.
- [x] Estoquista cadastra; cozinheiro recebe `403`; cozinheiro lê o detalhe com `current_cost` e `stock_value` nulos.
- [x] Nenhuma rota lê, cita ou grava dado de outra empresa (insumo `404`; categoria de outra empresa no cadastro `404`).
- [x] Nome e SKU duplicados geram `409`, inclusive na corrida.
- [x] `GET /items/similar` segue o §6.7.4 nos pares calibrados.
- [x] Decimais entram e saem como string em casas fixas; número JSON é `422`.
- [x] Categoria com insumos não é excluída (`CATEGORY_IN_USE`) e o `item_count` aparece nas respostas de categoria.
- [x] A regra `api-contract.md` foi atualizada (§6.12).
- [x] Suíte completa verde, com a rodada final **sem** `TEST_DB` (migrações e `pg_trgm` no Neon).

## 10. Casos de teste

**Fixtures (`conftest.py`, acréscimos).**
- `make_item(company, category, **overrides)`: insere insumo direto no banco.
- `add_movement(item, **fields)`: insere lançamento direto, para os casos de custo.
- `item_payload(**overrides)`: monta o corpo do §4.2 com uma categoria ativa de A.

Testes que esperam erro do banco usam `begin_nested()` (Inventory 01 §10).

### 10.1. `tests/core/validators/test_decimal.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `"12.500"`, `" 3 "`, `"-1.5"` | `Decimal` exato |
| 02 | `12.5` (float), `12` (int) | `ValueError` com a mensagem de texto |
| 03 | `"1e3"`, `"1,5"`, `"1.2.3"`, `""`, `"NaN"` | `ValueError` |
| 04 | Modelo com `Annotated[Decimal, DecimalText, Field(decimal_places=3)]` e `"1.2345"` | `ValidationError` (`decimal_max_places`) |

### 10.2. `test_units.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 05 | `base_unit_of` dos cinco | `kg`/`g` → `g`; `l`/`ml` → `ml`; `un` → `un` |
| 06 | `is_compatible(kg, ml)`, `is_compatible(un, g)`, `is_compatible(l, ml)` | `False`, `False`, `True` |
| 07 | `to_base(1.2, 1000)`, `to_base(2.333, 1200.5)`, `to_display(45500, kg)`, `to_display(1234.5678, kg)` | `1200.0000`, `2800.7665`, `45.500`, `1.235` |

### 10.3. `test_valuation.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 08 | Exemplo do plano com custo médio móvel (§6.6) | Custo após a entrada `0.04633333`; `stock_value(15000, …)` = `695.00` |
| 09 | `entry_total` com `unit_price 45.00` e `1.537` kg; com `total_value 129.00` | `69.17`; `129.00` |
| 10 | `unit_cost(129.00, 12000)` | `0.01075000` |
| 11 | `moving_average_after` com saldo `0` e com média `None` | Igual ao custo da entrada |
| 12 | `stock_level` com mínimo 5000 e máximo 30000: saldos 0, 1500, 2500, 2501, 4999, 5000, 30000, 30001 | `out_of_stock`, `critical`, `critical`, `low`, `low`, `ideal`, `ideal`, `excess` |
| 13 | `stock_level` com mínimo 0 e saldo 0,5 | `ideal` |
| 14 | `stock_value` com saldo 0 e com custo `None` | `0.00` |

### 10.4. `test_item_models.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 15 | Dois insumos da mesma empresa com o mesmo `normalized_name`; mesmo nome em empresas diferentes | `IntegrityError` (`uq_inventory_items_company_normalized_name`); aceito |
| 16 | Dois insumos com o mesmo `normalized_sku`; dois com `sku` nulo | `IntegrityError` (`uq_inventory_items_company_normalized_sku`); aceito |
| 17 | `base_unit = 'g'` com `unit = 'l'`; `max_stock = min_stock` | `IntegrityError` com `ck_inventory_items_unit_matches_base`; com `ck_inventory_items_max_stock_above_min` |
| 18 | Embalagem com fator 0; duas com o mesmo nome normalizado no mesmo insumo | `ck_inventory_item_packages_factor_positive`; `uq_inventory_item_packages_item_normalized_name` |
| 19 | Lançamento com `input_unit` **e** `package_id`; sem nenhum dos dois; `quantity = 0` | `ck_stock_movements_unit_or_package`; o mesmo; `ck_stock_movements_quantity_not_zero` |
| 20 | `UPDATE stock_movements SET quantity = 1` | `ProgrammingError` "UPDATE on stock_movements is not allowed" |
| 21 | `DELETE FROM stock_movements WHERE id = ...` com o insumo existente | `ProgrammingError` "DELETE on stock_movements is not allowed" |
| 22 | `TRUNCATE stock_movements` | `ProgrammingError` |
| 23 | `DELETE` do insumo com embalagem, saldo inicial e um estorno | Insumo, embalagem e os dois lançamentos apagados |
| 24 | `DELETE` direto de embalagem citada por lançamento | `IntegrityError` (FK de `package_id`) |
| 25 | Dois lançamentos na mesma transação | `entry_number` crescente na ordem do insert |
| 26 | Apagar categoria com insumo direto no banco | `IntegrityError` (FK `RESTRICT`) |

### 10.5. `test_items_create.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 27 | Sem token; cozinheiro | `401`; `403 FORBIDDEN_ROLE` |
| 28 | Admin com o corpo do §4.2 | `201`; resposta igual ao exemplo do §4.3 (valores, casas e `in_use` da Lata `true`, da Caixa `false`) |
| 29 | Banco depois do 28 | Insumo com `base_unit = 'g'`, `unit = 'kg'`, `min_stock = 5000.0000`, `max_stock = 30000.0000`; embalagens com fatores `1200.0000` e `14400.0000`; um lançamento `initial_balance` com `input_quantity = 10.000`, `package_id` da Lata, `applied_factor = 1200.0000`, `quantity = 12000.0000`, `total_value = 129.00`, `unit_cost = average_cost_after = 0.01075000`, `created_by` e `company_id` do token, `device_id` e `lot_id` nulos |
| 30 | Auditoria depois do 28 | Um `create` de insumo e dois `create` de embalagem, com `actor_name` do admin; nenhum registro do saldo inicial |
| 31 | Estoquista cadastra com `valuation_method = last_purchase` | `201` com a regra escolhida (decisão 23) |
| 32 | `initial_stock` `{"quantity": "1.5", "unit": "kg"}` e `initial_cost` `{"unit_price": "45.00"}` em insumo `kg` | `quantity = 1500.0000`, `total_value = 67.50`, `current_cost = "45.0000"` |
| 33 | `unit: "un"`, embalagem "Caixa" com `{"quantity": "12", "unit": "un"}`, estoque de 3 caixas por R$ 36,00 | Saldo `"36.000"`, `current_cost = "1.0000"` |
| 34 | `initial_stock.quantity = "0"` sem `initial_cost` | `201`; nenhum lançamento; `stock = "0.000"`, `stock_level = out_of_stock`, `current_cost = null`, `stock_value = "0.00"` |
| 35 | `initial_stock.quantity = "0"` com `initial_cost` | `422 VALIDATION_ERROR`, campo `initial_cost` |
| 36 | `initial_stock.quantity > 0` sem `initial_cost` | `422 INITIAL_COST_REQUIRED`, `field = "initial_cost"`, nada gravado |
| 37 | `initial_cost` com `total_value` **e** `unit_price`; sem nenhum dos dois | `422 VALIDATION_ERROR` |
| 38 | `initial_stock` com `unit` **e** `package_index`; `package_index = 5` com 2 embalagens | `422 VALIDATION_ERROR` |
| 39 | Insumo `kg` com `initial_stock.unit = "ml"`; embalagem com `factor.unit = "un"` | `422 UNIT_NOT_ALLOWED`, `field` = `initial_stock.unit`; `packages.0.factor.unit` |
| 40 | `max_stock = min_stock`; `min_stock` negativo; `"1.2345"`; número JSON `5` | `422 VALIDATION_ERROR` com o campo |
| 41 | Duas embalagens "Lata" e "LATA"; 21 embalagens | `422 VALIDATION_ERROR` |
| 42 | Nome igual (sem acento e maiúsculas) a um insumo ativo; a um inativo | `409 ITEM_ALREADY_EXISTS`, mensagem de ativo; de inativo |
| 43 | SKU "prd-00124" com "PRD-00124" cadastrado; SKU com `#` | `409 SKU_ALREADY_EXISTS`; `422` |
| 44 | Corrida de nome (checagem prévia contornada por `monkeypatch`) | `409 ITEM_ALREADY_EXISTS`; nada gravado (insumo, embalagens, lançamento, auditoria) |
| 45 | `category_id` de B; inexistente | `404 CATEGORY_NOT_FOUND`, `field = "category_id"` |
| 46 | Categoria inativa de A | `422 CATEGORY_INACTIVE` |
| 47 | Campo extra (`company_id`, `base_unit`, `stock`) | `422` |
| 48 | Mesmo nome de insumo em A e B | `201` nos dois |

### 10.6. `test_items_read.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 49 | `GET /items/{id}` com admin, estoquista e cozinheiro | `200`; `current_cost` e `stock_value` nulos só para o cozinheiro |
| 50 | Insumo de B; id inexistente | `404 ITEM_NOT_FOUND` |
| 51 | Insumo com `last_purchase` e lançamentos diretos: inicial a 0,045/g e compra a 0,050/g | `current_cost` = custo da compra; com `moving_average`, o `average_cost_after` do último lançamento |
| 52 | `last_purchase` com a última compra estornada | Custo da compra anterior não estornada |
| 53 | Insumo inativo | `200`, `is_active = false` |
| 54 | Embalagens na resposta | Ordem por nome; `factor` com 4 casas e `factor_display` com 3 |
| 55 | `GET /items/similar?name=Muçarela` com "Mussarela" (ativa) e "Mussarela Búfala" (inativa) | As duas, `is_exact = false`, a inativa com `is_active = false` |
| 56 | `name=mussarela` com "Mussarela" | Primeiro item com `is_exact = true` |
| 57 | Pares da tabela do §6.7.4 | Avisa e não avisa como na tabela |
| 58 | `exclude_item_id` do próprio insumo | Ele não aparece |
| 59 | 7 insumos parecidos | 5 itens |
| 60 | `name=ab` | `[]` |
| 61 | Parecidos em B | Não aparecem |
| 62 | Sem `name`; `name` com 121 caracteres; parâmetro desconhecido | `422` |

### 10.7. `test_categories.py` (alterações)

| # | Cenário | Esperado |
|---|---------|----------|
| 18 (rev.) | Campos de um item da lista | Acrescenta `item_count` |
| 63 | Categoria com 2 insumos (1 inativo) e outra sem insumos | `item_count` 2 e 0 na lista; 0 no `POST` e nas sugeridas |
| 64 | `DELETE` de categoria com insumo | `409 CATEGORY_IN_USE`; categoria intacta; nenhuma auditoria |
| 65 | Contagem contornada (`monkeypatch` em `count_items_by_category` devolvendo 0) com insumo vinculado | `409 CATEGORY_IN_USE` vindo da FK |
