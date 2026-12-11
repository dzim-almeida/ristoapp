# Sales 05 — Conferência do lançamento (prévia, sem gravar)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 03, Sales 04, Inventory 23 |
| Bloqueia     | Sales 06 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 10 a 16, 24, 25 e 34; Figma "Conferência" (`653:327`); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a conferência deixa de mostrar saldo, falta e lotes; fica o esperado pelas fichas (Sales 20).

> **Revisão 1 (2026-11-18) — colunas da conferência (Sales 14):** `PreviewItemOut` ganha `category: str` (nome da categoria do insumo) e `min_stock: Decimal` (mínimo, unidade de exibição, 3 casas), para a linha "Proteínas" e o "mínimo 2 L" do frame `653:327`; ambos de `get_stock_items`/`StockItemInfo` (o `min_stock` entra no contrato do estoque como `StockItemInfo.min_stock`, Inventory 24, revisão 3).

> **Revisão 2 (2026-11-19) — implementação:** (1) A `category` não existia no `StockItemInfo`; o usuário decidiu em 2026-11-19 acrescentá-la ao contrato do estoque (Inventory 24, revisão 5), feito nesta spec. (2) Item de revenda cuja base deixou de ser `un` depois do vínculo responde `LINK_TARGET_INVALID` com `field` `rows.N.code` (arquivo) ou `lines.N.item_id` (manual), pelo D4. (3) `pairing.check_recipe_target`/`check_item_target` ganharam o parâmetro `field`, e a cobertura virou `pairing.coverage_of`, reaproveitada por `planning.compute_coverage`. (4) O caso 25 aqui confere que a prévia passa pelo `build_plan` (espião); a igualdade prévia × confirmação fica na Sales 06, onde a confirmação existe. (5) O caso 36 conta as consultas com `before_cursor_execute` e confere que a contagem é maior que zero. (6) Os testes foram escritos antes do código da rota, mas passaram na primeira rodada. (7) Fora da lista: `inventory/services/stock_items.py`, `inventory/database/repository.py` (decisão do usuário), `sales/services/pairing.py` (refatoração), `tests/modules/sales/conftest.py` (cenário `kitchen` e helpers de corpo).

---

## 1. Objetivo

`POST /api/v1/sales/postings/preview`: calcula, **sem gravar nada**, o que o lançamento baixaria do estoque, para a tela de conferência (decisão 34):

1. a **fórmula** da ficha (decisão 11): `quantidade vendida × gross_base ÷ yield_base`, somada por insumo no lançamento inteiro;
2. o **corpo comum** do lançamento (`PostingRequest`), igual para arquivo e para o registro manual, que a confirmação (Sales 06) reaproveita;
3. um **plano único** (`services/planning.py`) usado pela prévia e pela confirmação: o número da conferência é o que a baixa grava (decisão 15);
4. o resumo (período, sobreposição, cobertura, consumo, custo, divergências e insumos abaixo do mínimo) e a tabela por insumo, com os problemas primeiro e o lote dos semi-preparados.

## 2. Escopo

**Dentro do escopo**
- `PostingRequest` e a validação; `planning` (fórmula, destinos, cobertura); a rota de prévia e a resposta.

**Fora do escopo**
- Confirmar e gravar: Sales 06. Resolver divergência: Sales 07.
- Tela: Sales 14.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/constants.py` | alterar | `PRODUCTS_MAX`, textos de aviso (§6.1) |
| `backend/src/modules/sales/errors.py` | alterar | `product_not_linked`, `nothing_to_post`, `duplicated_line` (§6.2) |
| `backend/src/modules/sales/schemas/postings.py` | alterar | `FileInfoIn`, `PostingRequest`, `PreviewOut` e filhos (§5) |
| `backend/src/modules/sales/services/planning.py` | criar | `build_plan`, `compute_coverage` (§6.3) |
| `backend/src/modules/sales/services/review.py` | criar | `preview_posting` (§6.4) |
| `backend/src/modules/sales/router.py` | alterar | `POST /postings/preview` (§4) |
| `backend/tests/modules/sales/test_sales_review_plan.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/sales/test_sales_review_api.py` | criar | Casos 15 a 36 |

Conferido no código (2026-11-18):
- `recipes.get_production_recipes(ids)` devolve `gross_base` (quantidade **bruta**, base, 4 casas) por linha e `yield_base`; de qualquer tipo e status; o semi-preparado entra como insumo, sem descer (`services/production_recipes.py:30-60`). O prato final tem rendimento fixo de 1 un (`recipes/constants.py:31`), mas fichas antigas podem ter outro: a fórmula divide por `yield_base`.
- `inventory.preview_sale_consumption` (Inventory 23) soma, arredonda **uma vez** e devolve `requested`, `posted`, `shortfall`, `reason`, `total_value`, `unit_cost`, `balance_after`, `level_after`, `below_minimum_after` e as `allocations` por insumo; `inventory.get_stock_items` dá nome, unidade de exibição, tipo e atividade; `inventory.to_display` converte base em exibição.
- Os vínculos e a regra de destino vêm da Sales 03 (`links_by_keys`; ficha ativa de prato final, revenda ativa em `un`, ou ignorar); o período e a sobreposição, da Sales 04 (`validate_period`, `find_overlaps`); o hash e o aviso de arquivo estornado, da Sales 02 (`postings_by_hash`).
- O código da conferência e o da confirmação **não** podem divergir: por isso `planning.build_plan` é uma só função, chamada pelas duas rotas.

## 4. Contrato da API

`POST /api/v1/sales/postings/preview`, só admin, `no-store`, corpo `PostingRequest`, resposta `200` `SuccessResponse[PreviewOut]`. Nada é gravado (nem o perfil, nem vínculo).

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `PERIOD_INVALID`, `PERIOD_TOO_LONG` | 422 | Sales 04 §4 | Idem |
| `FILE_ALREADY_POSTED` | 409 | Hash de arquivo já lançado e não estornado | Sales 02 §4 |
| `PRODUCT_NOT_LINKED` | 409 | Arquivo com produto sem vínculo; `details` com os 20 primeiros códigos | "Há produtos sem vínculo. Volte ao pareamento." |
| `NOTHING_TO_POST` | 422 | Todos os produtos em "Ignorar" ou nenhum consumo para baixar | "Nada para lançar: todos os produtos estão em Ignorar." |
| `LINK_TARGET_INVALID` | 422 | Registro manual com ficha inexistente, inativa ou que não é prato final, ou insumo fora de `un`/inativo/não de revenda (`field` `lines.N.recipe_id` ou `lines.N.item_id`) | Mensagens da Sales 03 §4 |
| `DUPLICATED_LINE` | 422 | Registro manual com o mesmo destino em duas linhas (`field` `lines.N`) | "Este item já foi adicionado." |
| `VALIDATION_ERROR` | 422 | Corpo fora do formato do §5 | — |

## 5. Schemas

```python
class FileInfoIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=IMPORT_FILE_NAME_MAX_LENGTH)]
    size: int  # > 0, <= 5 MB
    sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    uploaded_at: AwareDatetime  # the server's, returned by the import (ADR-002); not verified


class PostingRequest(BaseModel):
    """Preview and confirmation share it (decision 10)."""

    source: Literal["file", "manual"]
    period_start: date
    period_end: date
    file: FileInfoIn | None = None
    rows: list[ProductRowIn] = []  # file: 1 to 5,000 (Sales 03)
    lines: list[ManualLineIn] = []  # manual: 1 to 200 (Sales 04)
    # validator: file -> file and rows, no lines; manual -> lines, no file and no rows


class PreviewPeriodOut(BaseModel):
    start: date; end: date; days: int  # both ends counted


class PreviewSummaryOut(BaseModel):
    products: int  # lines read (file) or added (manual)
    posted_products: int  # with a recipe or a resale item
    ignored_products: int
    items: int  # items that have a requirement
    consumption_value: Decimal  # 2 places: what would be written off, at the average cost of the moment
    items_with_shortfall: int
    items_below_minimum: int  # below_minimum_after


class PreviewLotOut(BaseModel):
    lot_id: uuid.UUID | None  # None = "Sem lote"
    code: str | None
    expires_at: datetime | None
    quantity: Decimal  # item display unit, 3 places


class PreviewItemOut(BaseModel):
    item_id: uuid.UUID
    name: str
    category: str  # the item's category name
    unit: Unit  # display unit; every quantity below is in it
    kind: ItemKind
    min_stock: Decimal  # display unit, 3 places
    requested: Decimal
    posted: Decimal
    shortfall: Decimal
    reason: Literal["NO_STOCK", "ONLY_EXPIRED"] | None
    total_value: Decimal  # 2 places
    unit_cost: Decimal | None  # per display unit, 4 places
    balance_after: Decimal
    level_after: StockLevel
    below_minimum_after: bool
    lots: list[PreviewLotOut]  # semi-prepared: where it would come from, in the order of the Saída


class PreviewWarningOut(BaseModel):
    code: Literal["RECIPE_INACTIVE", "ITEM_INACTIVE", "ITEM_NOT_RESALE"]
    name: str  # the recipe or the item


class PreviewOut(BaseModel):
    period: PreviewPeriodOut
    overlaps: list[OverlapOut]  # warning only (decision 24)
    reversed_postings: list[PostingNoticeOut]  # same file, posted and reversed (decision 23)
    coverage: CoverageOut  # Sales 03 §5
    summary: PreviewSummaryOut
    warnings: list[PreviewWarningOut]  # decision 12: inactive recipes still count
    items: list[PreviewItemOut]  # problems first (§6.4)
```

## 6. Especificação técnica

### 6.1. `constants.py`

`PRODUCTS_MAX = 5_000` (igual a `IMPORT_MAX_ROWS`). Sem textos de tela novos além dos erros.

### 6.2. `errors.py`

`product_not_linked(codes)` (`ConflictError`, `409`, `details` = os 20 primeiros códigos), `nothing_to_post()` (`422`, sem campo), `duplicated_line(index)` (`422`, `field` `lines.{index}`).

### 6.3. `services/planning.py` — o plano compartilhado

```python
@dataclass(frozen=True, slots=True)
class PlanProduct:
    position: int
    code: str | None; key: str | None  # None in manual entry
    name: str
    quantity: Decimal; unit_price: Decimal | None; revenue: Decimal | None
    target_kind: LinkTarget
    recipe_id: uuid.UUID | None; item_id: uuid.UUID | None
    recipe_code: str | None; recipe_name: str | None  # copies for the history


@dataclass(frozen=True, slots=True)
class Plan:
    products: list[PlanProduct]
    requests: list[SaleConsumptionRequest]  # one per item, sorted by id, quantities unrounded (Inventory 23 D1)
    coverage: CoverageOut
    warnings: list[PreviewWarningOut]


async def build_plan(session, ctx: TenantContext, request: PostingRequest) -> Plan
```

Passos de `build_plan`:
1. **Destinos.** Arquivo: `links_by_keys` das `rows`; qualquer linha sem vínculo → `product_not_linked(codes)`. Manual: valida cada linha (ficha ativa de prato final por `get_production_recipes`; insumo por `get_stock_items`: bruto, ativo, base `un`, `is_resale` verdadeiro) com `LINK_TARGET_INVALID` em `lines.N.*`; destino repetido → `duplicated_line`. O manual **não** aceita "Ignorar".
2. **Avisos** (decisão 12): ficha inativa → `RECIPE_INACTIVE` (ainda baixa); insumo inativo ou que deixou de ser de revenda → `ITEM_INACTIVE` / `ITEM_NOT_RESALE` (ainda baixa). Um aviso por ficha ou insumo.
3. **Fórmula** (decisão 11), em `Decimal` sem arredondar:
   - ficha: para cada linha `(item_id, gross_base)`: `quantity × gross_base ÷ yield_base`;
   - insumo de revenda: `quantity` (1 vendido = 1 baixado, em `un`);
   - `ignore`: nada. Soma por `item_id` entre **todos** os produtos.
   Itens com soma 0 não entram em `requests`. Sem nenhum item, ou todos em "Ignorar" → `nothing_to_post()`.
4. **Cobertura** (`compute_coverage`, Sales 03 §6.1): cobre `recipe` e `resale_item`. No registro manual, tudo cobre; sem receita (`revenue` nula), `percent` de receita `None`.
5. `PlanProduct` guarda os destinos e as cópias de nome e código da ficha para a Sales 06.

### 6.4. `services/review.py`

**`preview_posting(session, ctx: TenantContext, request) -> PreviewOut`:**
1. `periods.validate_period(...)`.
2. Arquivo: `postings_by_hash`; `confirmed` → `file_already_posted`; os `reversed` vão em `reversed_postings`.
3. `plan = build_plan(...)`.
4. `consumption = inventory.preview_sale_consumption(session, ctx, plan.requests)` (Inventory 23).
5. `find_overlaps` do período.
6. Monta os itens: nome, unidade e tipo por `get_stock_items`; quantidades convertidas com `to_display(valor_base, unit)` (3 casas); `unit_cost` por unidade de exibição (`unit_cost × fator`, 4 casas, half up); `lots` pelas `allocations` do contrato (a ordem da Saída).
7. **Ordem dos itens** (problemas primeiro): (a) com `shortfall > 0`, maior falta (em base) primeiro; (b) `below_minimum_after` sem falta; (c) o resto; dentro de cada grupo, nome normalizado e depois `item_id`.
8. `summary`: `consumption_value` = soma dos `total_value`; `items_with_shortfall` e `items_below_minimum` pelas flags; `ignored_products` e `posted_products` pelos destinos.
9. Nada é gravado: a sessão não recebe `add`/`flush`; o `commit` não é chamado. Log `sales_preview` (`company_id`, `actor_id`, `source`, produtos, itens, itens com falta; sem nomes).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `PostingRequest` único para arquivo e manual, com `rows` ou `lines` | Decisão 10: mesma conferência e mesma confirmação |
| D2 | `build_plan` compartilhado entre prévia e confirmação | Decisão 15: a prévia usa a mesma conta da confirmação |
| D3 | Produto sem vínculo é `409`, não aviso | Decisão 25: sem vínculo impede o lançamento; a tela de pareamento já o resolve |
| D4 | Item de revenda só em `un`, validado aqui também | Revisão da Sales 03: a fórmula 1:1 não tem conversão em g/ml |
| D5 | Quantidades da tabela em unidade de exibição | É o que o resto da API devolve ao usuário; o `inventory` converte |
| D6 | O `uploaded_at` do corpo não é verificado | ADR-002: sem selo assinado; só o admin seria prejudicado |
| D7 | Destino duplicado no manual é `422` | A tela só deixa adicionar uma vez ("Já adicionado"); o servidor garante |
| D8 | Aviso de arquivo estornado repete na prévia | A tela de conferência mostra o aviso mesmo se o admin pulou o envio |

## 8. Ajustes em outras specs e regras

- **Sales 03 e 04:** `LINK_TARGET_INVALID` e a regra de base `un` já revisadas (revisão 1 de cada uma).
- `rules/backend-architecture.md`: sem mudança.
- **Testes existentes:** nenhum quebra.

## 9. Critérios de aceite

- [x] A fórmula usa a quantidade **bruta** dividida pelo rendimento e soma por insumo no lançamento inteiro; arredondamento uma vez (no `inventory`).
- [x] A prévia não grava nada (nem vínculo, perfil, divergência, contador ou linha do livro) e usa o mesmo `build_plan` da confirmação.
- [x] A resposta traz período, sobreposição, cobertura (receita e unidades), consumo, custo, divergências, abaixo do mínimo, avisos e a tabela por insumo com os problemas primeiro e o lote dos semi-preparados.
- [x] Arquivo estornado avisa; arquivo já lançado, produto sem vínculo e "tudo ignorado" respondem como o §4.
- [x] Tenant e papéis como nas outras rotas; casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Cenário (empresa A): ficha "Pizza Grande" (prato final, rendimento 1 un): Farinha 300 g, Queijo 200 g, Molho Base (semi-preparado) 80 ml; ficha "1/2 Pizza Grande": 150 g, 100 g, 40 ml; ficha "Pizza antiga" com `yield_base` 2 e Farinha 600 g; item de revenda "Coca Lata" (`un`). Saldos: Farinha 6000 g a 0,010; Queijo 10000 g a 0,030; Molho 5000 ml, 2000 ml vencidos (lote OP-079) e 3000 ml válidos; Coca 40 un a 4,00. Mínimo 5000 g / 30000 g nos itens em g.

**`test_sales_review_plan.py`** (`build_plan`, sem HTTP)

| # | Caso | Esperado |
|---|------|----------|
| 01 | 24 "Pizza Grande" | Farinha 7200, Queijo 4800, Molho 1920 (sem arredondar) |
| 02 | 6,5 "Pizza Grande" | Farinha 1950; Queijo 1300; Molho 520 |
| 03 | 24 "Pizza Grande" + 10 "1/2 Pizza Grande" (somados por insumo) | Farinha 8700; Queijo 5800; Molho 2320 |
| 04 | "Pizza antiga" (`yield_base` 2) × 3 | Farinha 900 (3 × 600 ÷ 2) |
| 05 | 30 "Coca Lata" | Coca 30 |
| 06 | Quantidades cuja soma não é exata: gross 33,3333 × 3 + outra ficha 0,4 do mesmo insumo | Plano guarda `100.3999`; o arredondamento é do `inventory` (a prévia mostra 100) |
| 07 | Produto em "Ignorar" | Não entra nos `requests`; entra em `ignored_products` |
| 08 | Só produtos em "Ignorar" | `NOTHING_TO_POST` |
| 09 | Produto sem vínculo (arquivo) | `PRODUCT_NOT_LINKED` com o código; 25 produtos sem vínculo: `details` com 20 |
| 10 | Cobertura: 4 produtos (receitas 100, 50, 30, 20; unidades 10, 5, 3, 2), o de 50 em "Ignorar" e o de 20 sem valor | Receita `covered` 130 de 180 (72.2%); unidades `covered` 15 de 20 (75.0%) |
| 11 | Registro manual | Cobertura 100% em unidades; receita `percent` `None`; `code`/`key` nulos |
| 12 | Manual com ficha inativa; com sub-receita; com insumo em `g`; com insumo não de revenda; com a mesma ficha duas vezes | `LINK_TARGET_INVALID` (`lines.N.recipe_id` / `lines.N.item_id`) nos quatro primeiros; `DUPLICATED_LINE` no último |
| 13 | Ficha vinculada inativada; insumo de revenda inativado | Avisos `RECIPE_INACTIVE` e `ITEM_INACTIVE`; ainda no plano |
| 14 | `PostingRequest`: arquivo sem `file`; manual com `rows`; sem produtos | `VALIDATION_ERROR` |

**`test_sales_review_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 15 | Prévia de 24 "Pizza Grande" por arquivo, com os saldos do cenário | `200`; Farinha `requested` 7.2 kg (display), `posted` 6, `shortfall` 1.2, `reason` NO_STOCK; Queijo cobre; `consumption_value` = Σ dos `total_value` |
| 16 | Mesmo pedido: nada gravado | Contagens de `stock_movements`, `sale_postings`, `sale_posting_lines`, `sale_product_links`, `sale_column_profiles` e contador iguais antes e depois |
| 17 | Molho: 1920 ml pedidos com lote vencido de 2000 | `posted` 1920 do guardado válido; `lots` com o lote válido; um pedido de 3500 ml dá `shortfall` 500 e `reason` ONLY_EXPIRED |
| 18 | Ordem dos itens: um com falta, um abaixo do mínimo sem falta, um sem problema | Falta, abaixo do mínimo, resto |
| 19 | `summary`: contagens | `items_with_shortfall` e `items_below_minimum` batem com as flags |
| 20 | Período inválido; 93 dias; fim depois de amanhã | Erros da Sales 04 |
| 21 | Arquivo cujo hash já foi lançado | `409 FILE_ALREADY_POSTED` |
| 22 | Arquivo com hash de lançamento estornado | `200` com `reversed_postings` |
| 23 | Período sobreposto a um lançamento confirmado | `200` com `overlaps` (código, período, autor); estornado não aparece |
| 24 | Registro manual (ficha + revenda) | `200`; `coverage` 100%; sem `reversed_postings` |
| 25 | A prévia igual à confirmação (usa o `build_plan`) | Teste de contrato: o `Plan` de `preview` e de `confirm` (Sales 06) para o mesmo corpo é igual |
| 26 | Produto sem vínculo; tudo ignorado | `409 PRODUCT_NOT_LINKED`; `422 NOTHING_TO_POST` |
| 27 | Ficha inativa vinculada | `200` com `warnings` `RECIPE_INACTIVE` e a baixa calculada |
| 28 | Insumo sem nenhuma linha no livro | `posted` 0, `shortfall` = pedido, `unit_cost` `None`, `total_value` 0.00 |
| 29 | Estoquista e cozinheiro | `403 FORBIDDEN_ROLE`; sem token `401` |
| 30 | Empresa B tenta usar ficha, insumo ou vínculo da A (manual: ids da A) | `LINK_TARGET_INVALID`; o arquivo com código vinculado só na A → `PRODUCT_NOT_LINKED` |
| 31 | Corpo com 5.001 linhas; manual com 201 linhas; `size` 0; hash curto | `VALIDATION_ERROR` |
| 32 | Resposta | `Cache-Control: no-store` |
| 33 | Insumo abaixo do mínimo antes e depois (já estava) | `below_minimum_after` true |
| 34 | Quantidade fracionária ("6,5 pratos") no arquivo e no manual | Aceita; Farinha 1950 g |
| 35 | Duas prévias seguidas do mesmo corpo | Respostas iguais (a resposta não tem campo de hora) |
| 36 | Amostra do caixa com todos os 169 produtos vinculados por teste (fixtures) | `200`; o número de consultas ao banco é o mesmo com 10 e com 169 produtos (nada é consultado por produto; o teste conta as consultas com um `event` do SQLAlchemy) |
