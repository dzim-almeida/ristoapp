# Sales 03 — Pareamento: vínculos, sugestões e cobertura

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 02, Inventory 24 |
| Bloqueia     | Sales 05 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 2, 12, 20, 25 a 28 e fato F16; Figma "Pareamento" (`649:2`); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** a sugestão inclui itens de revenda e aponta a ficha inativa de mesmo nome ([Sales 34](../SPEC-34-RESALE-SUGGESTIONS-SALES.md), 252 e 253). A cobertura de parte dos produtos deixa de valer como faturamento completo ([Sales 31](../SPEC-31-INCOMPLETE-REVENUE-SALES.md), 234).

> **Revisão 1 (2026-11-18) — só unidades (Sales 05):** o insumo de revenda precisa ter **base `un`**. `LINK_TARGET_INVALID` ganha "O item de revenda precisa estar em unidades (un)." (`field` `item_id`) e o caso 37.
>
> **Revisão 3 (2026-11-20) — ignorar em lote:** `POST /links/ignore` entrou pela [Sales 16](./SPEC-16-IGNORE-PRODUCTS-SALES.md); as rotas desta spec não mudam. Produtos ligados continuam sem `suggestion` (§5): a tela pede a sugestão de novo ao desfazer (Sales 17).
>
> **Revisão 2 (2026-11-19) — implementação:** (1) Os valores de similaridade (casos 01 e 13) batem com a implementação. (2) `save_link` e `accept_suggestions` gravam em `begin_nested()`: falha depois do `mark_resale` ou no meio das sugestões desfaz marcação e vínculos (casos 20 e 29). (3) `upsert_link` usa `ON CONFLICT` na constraint do vínculo (caso 34). (4) A validação de destino ficou em `pairing.check_recipe_target`/`check_item_target`, reaproveitada pela Sales 05. (5) O corpo usa `DecimalText`. (6) Nenhum arquivo de produção fora da lista.

## 1. Objetivo

Ligar cada produto do relatório (pelo **código**) a um destino, por empresa, e mostrar quanto das vendas já gera baixa: (1) **destino**: ficha de prato final ativa, insumo de revenda ou **Ignorar** (decisão 25), salvo na hora mesmo sem confirmar o lançamento; (2) **resolver** as linhas de um arquivo: vínculo, sugestão (nome idêntico ou parecido; marcador a ignorar), cobertura por receita e por unidades e a **ordem** do pareamento (mais vendidos primeiro, linhas sem valor agrupadas no topo); (3) **aceitar as sugestões de alta confiança** de uma vez; (4) marcar um insumo como revenda **ao ligá-lo** (decisão 28, `mark_resale` da Inventory 24).

## 2. Escopo

**Dentro:** quatro rotas (`resolve`, `POST`/`DELETE` de vínculo, `accept-suggestions`), validação do destino, sugestão por similaridade de nome, cobertura e ordem.

**Fora:** busca do registro manual (`GET /options/products`, Sales 04); conferência e confirmação (Sales 05 e 06); tela (Sales 12); alterar `recipes` ou `inventory` (o `sales` só lê pelo `public.py`, decisão 26; a única escrita é `mark_resale`).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/constants.py` | alterar | Limiares e tetos (§6.2) |
| `backend/src/modules/sales/errors.py` | alterar | `link_target_invalid`, `link_not_found`; `import_duplicated_codes` reaproveitado (§6.3) |
| `backend/src/modules/sales/schemas/links.py` | criar | Corpos de entrada e saída (§5) |
| `backend/src/modules/sales/services/similarity.py` | criar | `trigram_similarity` e sugestão de ficha (§6.4) |
| `backend/src/modules/sales/services/pairing.py` | criar | `resolve_products`, ordem, cobertura, sugestão de "Ignorar" (§6.5) |
| `backend/src/modules/sales/services/links.py` | criar | `save_link`, `delete_link`, `accept_suggestions` (§6.6) |
| `backend/src/modules/sales/database/repository.py` | alterar | Vínculos por chave, upsert e remoção (§6.7) |
| `backend/src/modules/sales/router.py` | alterar | Quatro rotas (§4) |
| `backend/tests/modules/sales/test_sales_pairing_rules.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/sales/test_sales_pairing_api.py` | criar | Casos 15 a 36 |

Fatos conferidos: `recipes.public` exporta `list_recipes` (paginado, `page_size` até 100; filtros `recipe_type=final_dish`, `status=active`; calcula custo por página), `RecipeListOut` e `get_production_recipes(ids)` (qualquer tipo e status). `inventory.public.get_stock_items` devolve `kind`, `is_active`, `is_resale`; `mark_resale` é da Inventory 24; `normalize_name` (exportada) tira acento, caixa e espaços duplos. **Similaridade:** a spec não depende do banco; implementa em Python a fórmula do `pg_trgm` (palavras alfanuméricas com dois espaços antes e um depois, conjunto de trigramas, `compartilhados ÷ (|A| + |B| − compartilhados)`). Amostra do caixa: 17 linhas sem `valor` (15 também sem `total`, as `no_value`); 5 com `valor` 0.01 ("PIZZA GRANDE 2 SABORES", "MORANGO", "AO PONTO", "BEM PASSADO", "MAL PASSADO"); 3 nomes entre parênteses; nenhum produto nos dois grupos (A5). `FK RESTRICT` de vínculos e produtos: excluir um insumo vinculado cai em `ITEM_IN_USE`, cujo texto só cita fichas (F16; §8).

## 4. Contrato da API

Prefixo `/api/v1/sales`, só admin, `no-store`, envelope `SuccessResponse`.

| Rota | Corpo | Resposta |
|------|-------|----------|
| `POST /links/resolve` | `{ rows: ProductRowIn[] }` (1 a 5.000) | `200` `ResolveOut` |
| `POST /links` | `LinkIn` | `200` `LinkOut` (cria ou troca o vínculo do código) |
| `DELETE /links/{link_id}` | — | `204` |
| `POST /links/accept-suggestions` | `{ rows: ProductRowIn[] }` | `200` `AcceptedOut` (o `resolve` já com os vínculos novos) |

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `LINK_TARGET_INVALID` | 422 | Ficha inexistente, inativa ou não prato final (`field` `recipe_id`); insumo inexistente, inativo, semi-preparado, **fora de `un`** ou **não de revenda sem `mark_as_resale`** (`field` `item_id`) | "Escolha uma ficha ativa de prato final." · "Escolha um insumo bruto ativo." · "O item de revenda precisa estar em unidades (un)." · "Este insumo não é um item de revenda." |
| `LINK_NOT_FOUND` | 404 | `DELETE` de vínculo inexistente ou de outra empresa | "Vínculo não encontrado." |
| `IMPORT_DUPLICATED_CODES` | 422 | `rows` com a mesma chave depois de normalizar | Mesma da Sales 02 |

## 5. Schemas

| Schema | Campos |
|--------|--------|
| `ProductRowIn` | `code` (aparado, 1 a `PRODUCT_CODE_MAX_LENGTH`), `name` (aparado, 1 a `PRODUCT_NAME_MAX_LENGTH`), `quantity` (> 0, 3 casas), `unit_price` (2 casas, opcional), `revenue` (2 casas; `None` = sem valor, decisão 25) |
| `LinkIn` | `code`, `name` (último visto), `target_kind` (`recipe`·`resale_item`·`ignore`), `recipe_id`, `item_id`, `mark_as_resale` (padrão `false`; só com `resale_item`, decisão 28). Validador: os ids batem com o tipo (`recipe_id` só em `recipe`, `item_id` só em `resale_item`, nenhum em `ignore`); senão `422 VALIDATION_ERROR` |
| `RecipeTargetOut` | `id`, `code`, `name`, `is_active` |
| `ItemTargetOut` | `id`, `name`, `unit`, `is_active` |
| `LinkOut` | `id`, `code`, `key`, `name`, `target_kind`, `recipe`, `item`, `warning` (`RECIPE_INACTIVE`·`ITEM_INACTIVE`·`ITEM_NOT_RESALE`·`None`; o vínculo continua valendo, decisão 12) |
| `SuggestionOut` | `kind` (`recipe`·`ignore`), `recipe`, `similarity` (3 casas; `None` em `ignore`), `confidence` (`high`·`review`), `reason` (`SAME_NAME`·`SIMILAR_NAME`·`PLACEHOLDER_PRICE`·`PLACEHOLDER_NAME`) |
| `ProductOut` | `code`, `key`, `name`, `quantity`, `unit_price`, `revenue`, `no_value` (sem `unit_price` e sem `revenue`: "sem valor de venda, pode ser brinde ou item de combo"), `status` (`linked`·`ignored`·`suggested`·`pending`), `link`, `suggestion` (só sem vínculo) |
| `CoverageShare` | `covered`, `total`, `percent` (1 casa; `None` com total 0) |
| `CoverageOut` | `revenue` (sobre as linhas com receita), `units` |
| `ResolveCountsOut` | `total`, `linked`, `ignored`, `suggested`, `pending` |
| `ResolveOut` | `products` (na ordem do §6.5), `coverage`, `counts` |
| `AcceptedOut` | `applied` (vínculos criados), `result` (`ResolveOut`) |

## 6. Especificação técnica

### 6.1. Regras de negócio

- **Chave do vínculo** = `normalize_product_code(code)` (Sales 02 §6.4); o original aparece na tela (decisão 20).
- **Destinos** (decisões 12 e 25, revalidados na gravação): `recipe` = ficha **ativa** de **prato final** da empresa; `resale_item` = insumo `raw` **ativo**, base `un`, da empresa, com `is_resale` (ou marcado na hora); `ignore` = nada.
- **Cobertura** (decisão 25): cobre vínculo `recipe` ou `resale_item`; `ignore`, sugestão e pendência **não** cobrem. `revenue` só sobre as linhas com `revenue`; `units` sobre todas. `percent = covered ÷ total × 100`, 1 casa, half up.

### 6.2. `constants.py`

`SUGGESTION_HIGH = 0.8` (decisão 26: nome igual ou ≥ 0.8 entra no "aceitar todas"); `SUGGESTION_REVIEW = 0.4` (de 0.4 a 0.8: "review"); `PLACEHOLDER_PRICE = 0.01`; `RESOLVE_MAX_ROWS = 5_000`; `RECIPE_PAGES_MAX = 20` (páginas de `list_recipes` lidas para sugestão: 2.000 fichas).

### 6.3. `errors.py`

`link_target_invalid(field, message)` (`422`) e `link_not_found()` (`NotFoundError`, `404`). Mensagens do §4.

### 6.4. `services/similarity.py`

`trigrams(text)` (como o `pg_trgm`); `trigram_similarity(a, b)` (3 casas, half up; 0 com ambos vazios); `suggest_recipe(name, recipes)`: melhor ficha final ativa pela similaridade dos nomes normalizados (`inventory.normalize_name`); empate pelo código mais curto, depois pelo id; `None` abaixo de `SUGGESTION_REVIEW`. Nome normalizado idêntico dá `1.000` e `reason = SAME_NAME`.

### 6.5. `services/pairing.py`

`resolve_products(session, ctx, rows) -> ResolveOut`:
1. Chaves repetidas → `import_duplicated_codes`.
2. Vínculos da empresa pelas chaves (`links_by_keys`, uma consulta); `recipes.get_production_recipes(ids)` e `inventory.get_stock_items(ids)`. `warning`: ficha inativa, insumo inativo ou que deixou de ser de revenda; o vínculo **continua valendo**.
3. **Sugestões** só para linhas sem vínculo. **Ignorar** primeiro (`high`): `unit_price == 0.01` → `PLACEHOLDER_PRICE`; nome que começa com "(" e termina com ")" → `PLACEHOLDER_NAME`. Senão, a ficha: lê as fichas ativas de prato final com `list_recipes(ListRecipesQuery(recipe_type=final_dish, status=active, page_size=100, page=n))` até acabar ou `RECIPE_PAGES_MAX` (só se houver linha sem vínculo e fora de "Ignorar"); similaridade `>= SUGGESTION_HIGH` → `high` (idêntico → `SAME_NAME`, senão `SIMILAR_NAME`); de `SUGGESTION_REVIEW` até abaixo de `SUGGESTION_HIGH` → `review` (`SIMILAR_NAME`); abaixo, sem sugestão.
4. `status`: `linked` (ficha ou insumo), `ignored`, `suggested` (sem vínculo, com sugestão), `pending`. `no_value = unit_price is None and revenue is None`.
5. **Ordem:** linhas `no_value` primeiro; dentro de cada grupo, maior `revenue` (no grupo sem valor, maior `quantity`), depois maior `quantity`, `name` normalizado e `key`; independe do status.
6. Cobertura e contagens do §6.1.

### 6.6. `services/links.py`

- **`save_link(session, ctx, payload) -> LinkOut`:** valida o destino (§6.1). Insumo de revenda não marcado: com `mark_as_resale` chama `inventory.mark_resale` na **mesma transação** (semi-preparado ou inativo recusado antes); sem a marcação, `LINK_TARGET_INVALID`. Upsert por `(company_id, product_key)` (código e nome mais recentes) e `commit`. Log `sales_link_saved` (`company_id`, `actor_id`, `target_kind`, sem nomes).
- **`delete_link`:** `404` se não é da empresa; apaga; `commit`. Não mexe em lançamento confirmado (cópias em `sale_posting_products`).
- **`accept_suggestions(session, ctx, rows) -> AcceptedOut`:** resolve; para cada `suggested` com `confidence = high` cria o vínculo (`ignore` ou ficha) com as regras de `save_link`; **tudo ou nada** numa transação; devolve `applied` e o `resolve` recalculado. Sugestão `review` nunca é aplicada.

### 6.7. `database/repository.py`

`links_by_keys(session, *, company_id, keys) -> dict[str, SaleProductLink]`, `get_link(...)`, `upsert_link(..., key, code, name, kind, recipe_id, item_id)` (`INSERT ... ON CONFLICT (company_id, product_key) DO UPDATE`), `delete_link(session, link)`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Similaridade em Python pela fórmula do `pg_trgm`, sobre o nome normalizado (decisão 26: sem tocar `recipes`; sem extensão do banco; determinística em teste) |
| D2 | A sugestão de "Ignorar" tem confiança alta e entra no "aceitar todas" (marcadores determinísticos, decisão 25; o admin desfaz um por um) |
| D3 | O vínculo cujo destino foi inativado **continua**, com `warning` (decisão 12) |
| D4 | `accept-suggestions` recebe as linhas e não guarda sugestões (sem estado entre os passos, decisão 9) |
| D5 | O vínculo é gravado e confirmado na hora de cada `POST /links` (decisão 25) |
| D6 | `mark_as_resale` usa a transação do vínculo: sem marcação sem vínculo, nem o contrário |
| D7 | Cobertura de receita só sobre as linhas com valor; as sem valor aparecem à parte (`no_value`) |
| D8 | Leitura limitada a 20 páginas de fichas: restaurantes com mais de 2.000 pratos finais perdem sugestão, não o pareamento |

## 8. Ajustes em outras specs e regras

- **Pendência:** excluir um insumo vinculado pelo `sales` devolve `ITEM_IN_USE` com texto que só cita fichas (F16). Sugestão fora da série: "o texto cita fichas e vínculos de vendas" (spec do `inventory`).
- **Inventory 24, revisão 1:** `StockItemInfo.is_resale`. `rules/backend-architecture.md`: sem mudança. Nenhum teste existente quebra.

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
