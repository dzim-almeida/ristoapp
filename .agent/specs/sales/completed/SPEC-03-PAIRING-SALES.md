# Sales 03 — Pareamento: vínculos, sugestões e cobertura

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 02, Inventory 24 |
| Bloqueia     | Sales 05 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 2, 12, 20, 25 a 28 e fato F16; Figma "Pareamento" (`649:2`); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão 1 (2026-11-18) — só unidades (Sales 05):** o insumo de revenda precisa ter **base `un`** ("1 vendido = 1 baixado" não tem conversão em g ou ml). `LINK_TARGET_INVALID` ganha a mensagem "O item de revenda precisa estar em unidades (un)." (`field` `item_id`) e o caso 37.

> **Revisão 3 (2026-11-20) — ignorar em lote:** a rota `POST /links/ignore` (ignorar vários códigos, tudo ou nada) entrou pela [Sales 16](./SPEC-16-IGNORE-PRODUCTS-SALES.md); as rotas desta spec não mudam. Os produtos ligados continuam sem `suggestion` (§5): a tela pede a sugestão de novo ao desfazer (Sales 17).

> **Revisão 2 (2026-11-19) — implementação:** (1) Os valores de similaridade da spec (casos 01 e 13) foram conferidos contra a implementação antes dos testes: os oito batem. (2) `save_link` e `accept_suggestions` gravam dentro de `begin_nested()`: uma falha depois do `mark_resale` ou no meio das sugestões desfaz a marcação e os vínculos (casos 20 e 29), provado tirando o savepoint. (3) O `upsert_link` usa `ON CONFLICT` na constraint do vínculo, e o caso 34 (dois `POST` simultâneos) termina com um registro. (4) A validação de destino ficou em `pairing.check_recipe_target`/`check_item_target`, reaproveitada pela Sales 05. (5) O corpo usa `DecimalText` (números como texto), como as outras rotas do projeto. (6) Os testes foram escritos antes, mas o código também foi escrito inteiro antes da primeira rodada. (7) Fora da lista: nenhum arquivo de produção.

---

## 1. Objetivo

Ligar cada produto do relatório do caixa (pelo **código**) a um destino, por empresa, e mostrar o quanto das vendas já gera baixa:

1. **Destino** do produto: ficha de prato final ativa, insumo de revenda ou **Ignorar** (decisão 25). O vínculo é salvo na hora, mesmo sem confirmar o lançamento.
2. **Resolver** as linhas de um arquivo: vínculo existente, sugestão (nome idêntico ou parecido; marcador a ignorar), cobertura por receita e por unidades e a **ordem** do pareamento (os mais vendidos primeiro, as linhas sem valor agrupadas no topo).
3. **Aceitar as sugestões de alta confiança** de uma vez.
4. Marcar um insumo como item de revenda **na hora**, ao ligá-lo (decisão 28, `mark_resale` da Inventory 24).

## 2. Escopo

**Dentro do escopo**
- Quatro rotas (`resolve`, `POST`/`DELETE` de vínculo, `accept-suggestions`), regras de validação do destino, sugestão por similaridade de nome, cobertura e ordem.

**Fora do escopo**
- Busca do registro manual e do pareamento por texto (`GET /options/products`): Sales 04.
- Conferência (a fórmula da ficha) e confirmação: Sales 05 e 06.
- Tela: Sales 12.
- Alterar `recipes` ou `inventory`: o `sales` só lê pelo `public.py` (decisão 26); a única escrita é `mark_resale`.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/constants.py` | alterar | Limiares e tetos do pareamento (§6.2) |
| `backend/src/modules/sales/errors.py` | alterar | `link_target_invalid`, `link_not_found`, `import_duplicated_codes` reaproveitado (§6.3) |
| `backend/src/modules/sales/schemas/links.py` | criar | Corpos de entrada e saída (§5) |
| `backend/src/modules/sales/services/similarity.py` | criar | `trigram_similarity` e a sugestão de ficha (§6.4) |
| `backend/src/modules/sales/services/pairing.py` | criar | `resolve_products`, `ordering`, `coverage`, sugestão de "Ignorar" (§6.5) |
| `backend/src/modules/sales/services/links.py` | criar | `save_link`, `delete_link`, `accept_suggestions` (§6.6) |
| `backend/src/modules/sales/database/repository.py` | alterar | Vínculos por chave, upsert e remoção (§6.7) |
| `backend/src/modules/sales/router.py` | alterar | Quatro rotas (§4) |
| `backend/tests/modules/sales/test_sales_pairing_rules.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/sales/test_sales_pairing_api.py` | criar | Casos 15 a 36 |

Conferido no código (2026-11-18):
- `recipes.public` exporta `list_recipes` (paginado, `page_size` até 100, `PaginationParams` em `core/schemas.py:32-34`), `ListRecipesQuery` (filtros `recipe_type=final_dish` e `status=active`, `schemas/recipes.py:432-455`), `RecipeListOut` (`id`, `code`, `name`, `is_active`) e `get_production_recipes(ids)`, que devolve **qualquer tipo e status** com `code`, `name`, `recipe_type`, `is_active` (`services/production_recipes.py:73-110`). `list_recipes` calcula o custo de cada página (`compute_costs`, `listing.py:92-96`): a sugestão a usa uma vez por chamada e limita o número de páginas (§6.2).
- `inventory.public.get_stock_items` devolve `kind`, `is_active` e, depois da revisão 1 da Inventory 24, `is_resale` (`services/stock_items.py`). `inventory.public.mark_resale` é da Inventory 24.
- `normalize_name` (`inventory/normalization.py:16-20`, exportada) tira acento, caixa e espaços duplos: o mesmo normalizador do estoque para comparar nomes.
- **Similaridade:** o `pg_trgm` do estoque (`repository.list_items` usa `ilike`, não trigram; o Postgres tem `pg_trgm` só se a extensão estiver ativa). A spec **não depende do banco**: implementa a fórmula do `pg_trgm` em Python (palavras alfanuméricas, cada uma com dois espaços antes e um depois, conjunto de trigramas, `compartilhados ÷ (|A| + |B| − compartilhados)`) e o teste descartável de 2026-11-18 deu: "PIZZA GRANDE" × "Pizza Grande" 1,000; "Parmegiana Frango" × "Parmegiana de Frango" 0,857; "Risoto camarao" × "Risotto de Camarão" 0,700; "CALABRESA G" × "Calabresa Grande" 0,611; "Lasanha" × "Lasanha Bolonhesa" 0,444; "COCA COLA LATA" × "Pizza Grande" 0,000.
- Amostra do caixa (conferida em 2026-11-18): 17 linhas sem `valor`, das quais **15 também sem `total`** (as que têm `no_value`); 5 com `valor` 0.01 ("PIZZA GRANDE 2 SABORES", "MORANGO", "AO PONTO", "BEM PASSADO", "MAL PASSADO"); 3 nomes entre parênteses; **nenhum produto nos dois grupos** (`anexos/`, A5).
- Vínculos e produtos têm `FK RESTRICT` para fichas e insumos (Sales 01 §6.1): excluir um insumo vinculado cai em `ITEM_IN_USE`, cujo texto fala só de fichas (F16, `inventory/errors.py:238`); anotado em §8.

## 4. Contrato da API

Prefixo `/api/v1/sales`, só admin, `no-store`. Todas respondem no envelope padrão (`SuccessResponse`).

| Rota | Corpo | Resposta |
|------|-------|----------|
| `POST /links/resolve` | `{ rows: ProductRowIn[] }` (1 a 5.000) | `200` `ResolveOut` |
| `POST /links` | `LinkIn` | `200` `LinkOut` (cria ou troca o vínculo do código) |
| `DELETE /links/{link_id}` | — | `204` |
| `POST /links/accept-suggestions` | `{ rows: ProductRowIn[] }` | `200` `AcceptedOut` (o resultado de `resolve` já com os vínculos novos) |

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `LINK_TARGET_INVALID` | 422 | Ficha que não existe, está inativa ou não é prato final (`field` `recipe_id`); insumo inexistente, inativo, semi-preparado, **fora de `un`** ou **não de revenda sem `mark_as_resale`** (`field` `item_id`) | "Escolha uma ficha ativa de prato final." · "Escolha um insumo bruto ativo." · "O item de revenda precisa estar em unidades (un)." · "Este insumo não é um item de revenda." |
| `LINK_NOT_FOUND` | 404 | `DELETE` de vínculo inexistente ou de outra empresa | "Vínculo não encontrado." |
| `IMPORT_DUPLICATED_CODES` | 422 | `rows` com a mesma chave depois de normalizar | Mesma da Sales 02 |

## 5. Schemas

```python
class ProductRowIn(BaseModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=PRODUCT_CODE_MAX_LENGTH)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=PRODUCT_NAME_MAX_LENGTH)]
    quantity: Decimal  # > 0, 3 places
    unit_price: Decimal | None = None  # 2 places
    revenue: Decimal | None = None  # 2 places; None = no value (decision 25)


class LinkIn(BaseModel):
    code: str
    name: str  # last seen, for the screen
    target_kind: LinkTarget  # recipe | resale_item | ignore
    recipe_id: uuid.UUID | None = None
    item_id: uuid.UUID | None = None
    mark_as_resale: bool = False  # only with resale_item (decision 28)
    # validator: the ids match the kind (recipe_id only for recipe, item_id only for resale_item,
    # none for ignore); mark_as_resale only with resale_item. Otherwise 422 VALIDATION_ERROR


class RecipeTargetOut(BaseModel):
    id: uuid.UUID; code: str; name: str; is_active: bool

class ItemTargetOut(BaseModel):
    id: uuid.UUID; name: str; unit: Unit; is_active: bool

class LinkOut(BaseModel):
    id: uuid.UUID
    code: str; key: str; name: str
    target_kind: LinkTarget
    recipe: RecipeTargetOut | None
    item: ItemTargetOut | None
    warning: Literal["RECIPE_INACTIVE", "ITEM_INACTIVE", "ITEM_NOT_RESALE"] | None
    # the link keeps working (decision 12); the screen shows the warning


class SuggestionOut(BaseModel):
    kind: Literal["recipe", "ignore"]
    recipe: RecipeTargetOut | None
    similarity: Decimal | None  # 3 places; None for "ignore"
    confidence: Literal["high", "review"]
    reason: Literal["SAME_NAME", "SIMILAR_NAME", "PLACEHOLDER_PRICE", "PLACEHOLDER_NAME"]


class ProductOut(BaseModel):
    code: str; key: str; name: str
    quantity: Decimal; unit_price: Decimal | None; revenue: Decimal | None
    no_value: bool  # no unit_price and no revenue: "sem valor de venda, pode ser brinde ou item de combo"
    status: Literal["linked", "ignored", "suggested", "pending"]
    link: LinkOut | None
    suggestion: SuggestionOut | None  # only when there is no link


class CoverageShare(BaseModel):
    covered: Decimal; total: Decimal; percent: Decimal | None  # 1 place; None when total is 0

class CoverageOut(BaseModel):
    revenue: CoverageShare  # over the rows that have revenue
    units: CoverageShare

class ResolveCountsOut(BaseModel):
    total: int; linked: int; ignored: int; suggested: int; pending: int

class ResolveOut(BaseModel):
    products: list[ProductOut]  # the pairing order (§6.5)
    coverage: CoverageOut
    counts: ResolveCountsOut

class AcceptedOut(BaseModel):
    applied: int  # links created from high-confidence suggestions
    result: ResolveOut
```

## 6. Especificação técnica

### 6.1. Regras de negócio

- **Chave do vínculo** = `normalize_product_code(code)` (Sales 02 §6.4); o original aparece na tela (decisão 20).
- **Destinos aceitos** (decisões 12 e 25, sempre revalidados na gravação): `recipe` = ficha **ativa** de **prato final** da empresa; `resale_item` = insumo `raw` **ativo**, de base `un`, da empresa com `is_resale` verdadeiro (ou marcado na hora); `ignore` = nada.
- **Cobertura** (decisão 25): cobre o que tem vínculo `recipe` ou `resale_item`. `ignore`, sugestão e pendência **não** cobrem. `revenue` considera só as linhas que têm `revenue`; `units` todas. `percent = covered ÷ total × 100`, 1 casa, half up.

### 6.2. `constants.py`

```python
SUGGESTION_HIGH = Decimal("0.8")  # decision 26: same name or >= 0.8 enters "accept all"
SUGGESTION_REVIEW = Decimal("0.4")  # from 0.4 to 0.8: shown as "review"
PLACEHOLDER_PRICE = Decimal("0.01")  # "R$ 0,01" markers (decision 25)
RESOLVE_MAX_ROWS = 5_000  # as the import
RECIPE_PAGES_MAX = 20  # list_recipes pages read for suggestions: 2,000 recipes (page_size 100)
```

### 6.3. `errors.py`

`link_target_invalid(field, message)` (`422`, código `LINK_TARGET_INVALID`) e `link_not_found()` (`NotFoundError`, `404`, "Vínculo não encontrado."). Mensagens do §4.

### 6.4. `services/similarity.py`

```python
def trigrams(text: str) -> set[str]:  # pg_trgm: alphanumeric words, "  word " padding
def trigram_similarity(a: str, b: str) -> Decimal:  # 3 places, half up; 0 when both are empty
def suggest_recipe(name: str, recipes: Sequence[RecipeListOut]) -> tuple[RecipeListOut, Decimal] | None:
    """Best active final dish by similarity of the normalized names (`inventory.normalize_name`);
    ties break by the shorter code, then by id. None below SUGGESTION_REVIEW."""
```

Nome normalizado idêntico dá `1.000` e `reason = SAME_NAME`.

### 6.5. `services/pairing.py`

**`resolve_products(session, ctx: TenantContext, rows) -> ResolveOut`:**
1. Chaves repetidas → `import_duplicated_codes`.
2. Vínculos da empresa pelas chaves (`repository.links_by_keys`, uma consulta). Para os com ficha, `recipes.get_production_recipes(ids)`; para os com insumo, `inventory.get_stock_items(ids)`. `warning`: ficha inativa (`RECIPE_INACTIVE`), insumo inativo (`ITEM_INACTIVE`) ou que deixou de ser de revenda (`ITEM_NOT_RESALE`); o vínculo **continua valendo**.
3. **Sugestões** só para as linhas sem vínculo:
   - **Ignorar** primeiro: `unit_price == 0.01` → `PLACEHOLDER_PRICE`; nome que começa com "(" e termina com ")" → `PLACEHOLDER_NAME`. `confidence = "high"`.
   - Senão, a ficha: lê as fichas ativas de prato final com `recipes.list_recipes(ListRecipesQuery(recipe_type=final_dish, status=active, page_size=100, page=n))` até acabar ou `RECIPE_PAGES_MAX` páginas (a leitura só acontece se houver linha sem vínculo e fora de "Ignorar"); `suggest_recipe` por linha: similaridade `>= SUGGESTION_HIGH` → `high` (nome idêntico → `SAME_NAME`, senão `SIMILAR_NAME`); de `SUGGESTION_REVIEW` até abaixo de `SUGGESTION_HIGH` → `review` (`SIMILAR_NAME`); abaixo, sem sugestão.
4. `status`: `linked` (vínculo de ficha ou insumo), `ignored` (vínculo `ignore`), `suggested` (sem vínculo e com sugestão), `pending`.
5. `no_value = unit_price is None and revenue is None`.
6. **Ordem do pareamento**: (a) linhas `no_value` primeiro; (b) dentro de cada grupo, maior `revenue` (ou, no grupo sem valor, maior `quantity`), depois maior `quantity`, depois `name` normalizado, depois `key`. Independe do status.
7. Cobertura e contagens do §6.1.

### 6.6. `services/links.py`

**`save_link(session, ctx: SecurityContext, payload: LinkIn) -> LinkOut`:** valida o destino (§6.1) com `recipes.get_production_recipes` ou `inventory.get_stock_items`. Insumo de revenda não marcado: com `mark_as_resale` chama `inventory.mark_resale` na **mesma transação** (insumo semi-preparado ou inativo é recusado antes); sem a marcação, `LINK_TARGET_INVALID`. Faz o upsert por `(company_id, product_key)` (código e nome mais recentes) e `commit`. Log `sales_link_saved` (`company_id`, `actor_id`, `target_kind`, sem nomes).

**`delete_link(session, ctx, link_id)`:** `404` se não é da empresa; apaga; `commit`. Desligar não mexe em lançamento já confirmado (as cópias ficam em `sale_posting_products`).

**`accept_suggestions(session, ctx, rows) -> AcceptedOut`:** resolve; para cada produto `suggested` com `confidence = high` cria o vínculo (`ignore` ou a ficha) com a regra de `save_link`; **tudo ou nada** numa transação e `commit`; devolve `applied` e o `resolve` recalculado. Sugestão `review` nunca é aplicada.

### 6.7. `database/repository.py`

`links_by_keys(session, *, company_id, keys) -> dict[str, SaleProductLink]`, `get_link(session, *, company_id, link_id)`, `upsert_link(session, *, company_id, actor_id, key, code, name, kind, recipe_id, item_id)` (`INSERT ... ON CONFLICT (company_id, product_key) DO UPDATE`), `delete_link(session, link)`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Similaridade calculada em Python pela fórmula do `pg_trgm`, sobre o nome normalizado | A decisão 26 mandou calcular no `sales` sem tocar `recipes`; Python evita extensão do banco e é determinístico em teste |
| D2 | A sugestão de "Ignorar" tem confiança alta e entra no "aceitar todas" | São marcadores determinísticos (R$ 0,01 e nome entre parênteses, decisão 25); o admin desfaz um por um |
| D3 | O vínculo cujo destino foi inativado **continua**, com `warning` | Decisão 12: ficha inativa continua baixando |
| D4 | `accept-suggestions` recebe as linhas, não guarda sugestões | Sem estado no servidor entre os passos (decisão 9); a sugestão é recalculável |
| D5 | O vínculo é gravado e confirmado na hora de cada `POST /links` | Decisão 25: salvo mesmo sem confirmar o lançamento |
| D6 | `mark_as_resale` usa a transação do vínculo | O insumo não pode ficar marcado sem o vínculo, nem o vínculo sem a marcação |
| D7 | Cobertura de receita só sobre as linhas com valor | Linhas sem valor distorceriam o percentual; elas aparecem à parte (`no_value`) |
| D8 | Leitura limitada a 20 páginas de fichas | Teto de custo da sugestão; restaurantes com mais de 2.000 pratos finais perdem sugestão, não o pareamento |

## 8. Ajustes em outras specs e regras

- **Pendência registrada:** excluir um insumo vinculado pelo `sales` devolve `ITEM_IN_USE` com texto que só cita fichas (F16). Sugestão fora desta série: "o texto cita fichas e vínculos de vendas" (spec do `inventory`, não escrita aqui).
- **Inventory 24, revisão 1:** `StockItemInfo.is_resale` (feita nesta rodada).
- `rules/backend-architecture.md`: sem mudança (usa contratos existentes).
- **Testes existentes:** nenhum quebra.

## 9. Critérios de aceite

- [x] `resolve` devolve vínculos, sugestões, cobertura, contagens e a ordem do §6.5; a amostra do caixa sugere "Ignorar" para os 5 produtos a R$ 0,01 e os 3 nomes entre parênteses, e agrupa no topo as 15 linhas sem valor e sem total.
- [x] `POST /links` valida o destino, marca o insumo de revenda na mesma transação e grava na hora; `DELETE` remove.
- [x] `accept-suggestions` aplica só as de alta confiança, tudo ou nada.
- [x] Empresa B nunca vê nem altera vínculos da A; estoquista e cozinheiro recebem `403`.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Fichas finais ativas da empresa A (`make_recipe`): "Pizza Grande", "Parmegiana de Frango", "Risotto de Camarão", "Lasanha Bolonhesa". Insumos: "Coca Cola Lata" (bruto, revenda), "Guaraná Lata" (bruto, não revenda), "Molho Base" (semi-preparado).

**`test_sales_pairing_rules.py`** (funções puras)

| # | Caso | Esperado |
|---|------|----------|
| 01 | `trigram_similarity`: "PIZZA GRANDE" × "Pizza Grande"; "Parmegiana Frango" × "Parmegiana de Frango"; "Risoto camarao" × "Risotto de Camarão"; "CALABRESA G" × "Calabresa Grande"; "Lasanha" × "Lasanha Bolonhesa"; "COCA COLA LATA" × "Pizza Grande" | 1.000; 0.857; 0.700; 0.611; 0.444; 0.000 |
| 02 | `trigram_similarity("", "")` | 0.000 |
| 03 | `suggest_recipe("PARMEGIANA FRANGO", fichas)` | "Parmegiana de Frango", 0.857 |
| 04 | `suggest_recipe` com duas fichas de mesma similaridade | A de código menor |
| 05 | `suggest_recipe("COCA COLA LATA", fichas)` | `None` |
| 06 | Ordem: duas linhas sem valor (quantidades 5 e 9) e três com valor (receitas 200, 200, 50; quantidades 4, 6, 99) | Sem valor: 9, 5; depois 200 (qtd 6), 200 (qtd 4), 50 |
| 07 | Cobertura: receita 100 + 50 + 50 (só 100 vinculada), unidades 10 + 5 + 5 + 1 (sem valor) com 10 e 1 vinculadas | Receita `covered` 100, `total` 200, `percent` 50.0; unidades `covered` 11, `total` 21, `percent` 52.4 |
| 08 | Cobertura com total 0 | `percent` `None` |
| 09 | Chave de "001577" e "1577" na mesma lista | `IMPORT_DUPLICATED_CODES` |
| 10 | Sugestão de Ignorar: `unit_price` 0.01; nome "(RISOTTO)"; preço 0.02 e nome comum | `PLACEHOLDER_PRICE`; `PLACEHOLDER_NAME`; nenhuma |
| 11 | A amostra do caixa (lida de `anexos/`) sem nenhum vínculo | 5 sugestões `PLACEHOLDER_PRICE` e 3 `PLACEHOLDER_NAME` (nenhuma linha está nos dois grupos); 15 com `no_value` no topo |
| 12 | `high`/`review` nos limiares: similaridade 0.800 e 0.799; 0.400 e 0.399 | `high`; `review`; `review`; sem sugestão |
| 13 | "1/2 PIZZA GRANDE" contra "Pizza Grande" | Similaridade 0.765 (sem regra especial para "1/2"): sugestão `review`, não `high`; "PIZZA GRANDE 2 SABORES" × "Pizza Grande" dá 0.565 (também `review`) |
| 14 | Produto com `unit_price` e `revenue` nulos | `no_value` true; com só `revenue`: false |

**`test_sales_pairing_api.py`** (cliente HTTP)

| # | Caso | Esperado |
|---|------|----------|
| 15 | `POST /links` ficha ativa de prato final | `200`; `LinkOut` com a ficha; `key` "1577" para o código "001577" |
| 16 | O mesmo código com outra ficha | O vínculo é **trocado** (mesmo `id`, um só registro) |
| 17 | Ficha inativa; sub-receita; ficha da empresa B; id inexistente | `422 LINK_TARGET_INVALID`, `field` `recipe_id` |
| 18 | Insumo de revenda ativo | `200` com `item` |
| 19 | Insumo bruto não marcado, sem `mark_as_resale` | `422 LINK_TARGET_INVALID` "Este insumo não é um item de revenda." |
| 20 | O mesmo com `mark_as_resale: true` | `200`; o insumo passa a `is_resale` true e há uma entrada de auditoria; tudo na mesma transação (se o `upsert` falha, a marcação não persiste: teste com falha forçada) |
| 21 | `mark_as_resale` com semi-preparado; com insumo inativo | `422 LINK_TARGET_INVALID`, sem marcação |
| 22 | `target_kind: ignore` | `200`, sem ficha e sem insumo; com `recipe_id` junto: `422 VALIDATION_ERROR` |
| 23 | `DELETE /links/{id}` | `204`; segundo `DELETE`: `404 LINK_NOT_FOUND`; vínculo da empresa B: `404` |
| 24 | `POST /links/resolve` com 4 linhas: uma vinculada a uma ficha, uma ignorada, uma de nome igual a uma ficha, uma sem relação | `status` `linked`, `ignored`, `suggested` (alta, `SAME_NAME`), `pending`; `counts` 1, 1, 1, 1; cobertura só da primeira |
| 25 | Ficha vinculada depois inativada | `status` `linked` com `warning` `RECIPE_INACTIVE` |
| 26 | Insumo vinculado depois desmarcado da revenda; e inativado | `warning` `ITEM_NOT_RESALE`; `ITEM_INACTIVE` |
| 27 | Resolve com a amostra do caixa e sem vínculos | `200`; 169 produtos; ordem: as 15 sem valor primeiro; 8 sugestões de "Ignorar" |
| 28 | `POST /links/accept-suggestions` com o caso 24 | `applied` 1 (a de nome igual); a ignorada já existia; `result` com `linked` 2; a sugestão `review` não é aplicada |
| 29 | `accept-suggestions` com uma sugestão de ficha que ficou inativa entre o resolve e a aceitação | Tudo ou nada: `422 LINK_TARGET_INVALID` e nenhum vínculo novo |
| 30 | Linha sem vínculo e sem sugestão | `suggestion` nulo e `status` `pending` |
| 31 | Mais de 5.000 linhas; lista vazia; `quantity` ≤ 0; código vazio | `422 VALIDATION_ERROR` |
| 32 | Estoquista e cozinheiro nas quatro rotas | `403 FORBIDDEN_ROLE`; sem token: `401` |
| 33 | Empresa B: o vínculo da A para o mesmo código | `resolve` da B devolve `pending`; `POST /links` da B cria o dela sem tocar o da A |
| 34 | Duas requisições simultâneas `POST /links` com o mesmo código (`committed_company`) | Um só vínculo; sem `IntegrityError` |
| 35 | `resolve` sem nenhuma linha sem vínculo | `recipes.list_recipes` não é chamada (espião) |
| 37 | Insumo de revenda com base `g` ou `ml` (com ou sem `mark_as_resale`) | `422 LINK_TARGET_INVALID`, `field` `item_id`, "O item de revenda precisa estar em unidades (un)."; sem marcação |
| 36 | `RECIPE_PAGES_MAX` reduzido para 2 (`monkeypatch`) e 201 fichas finais ativas | Lê 2 páginas (200 fichas) e sugere só entre elas; `resolve` responde `200` |
