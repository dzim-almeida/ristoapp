# Sales 04 — Registro manual (busca e adiciona) e regras do período

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 01, Inventory 24 |
| Bloqueia     | Sales 05 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 10, 22, 24, 28 e 29; Figma "Registro Manual" (`653:2`); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** o período vai até o dia operacional de hoje, e não mais até amanhã ([Sales 33](../SPEC-33-OPERATIONAL-DAY-SALES.md), 250).

> **Revisão 6 (2026-12-30):** o corpo aceita `revenue`, o total vendido no período, só no registro manual ([Sales 25](./SPEC-25-MANUAL-REVENUE-SALES.md), decisão 219).
>
> **Revisão 1 (2026-11-18) — só unidades (Sales 05):** os dois grupos de insumos usam `ListItemsQuery(base_unit=un)` (Inventory 24, revisão 2) e a marcação recusa insumo fora de `un`; `ITEM_NOT_MARKABLE`: "Só insumos brutos ativos em unidades (un) podem ser itens de revenda.".
>
> **Revisão 2 (2026-11-18) — conferir o período antes da prévia (Sales 11):** entra `GET /sales/periods/check?period_start=&period_end=` (§4, §6.3, casos 31 a 33), que só chama `validate_period` e `find_overlaps`.
>
> **Revisão 3 (2026-11-18) — categoria nas opções (Sales 12 e 13):** `RecipeOptionOut` e `ItemOptionOut` ganham `category: str`; casos 13 e 14 conferem o campo.
>
> **Revisão 4 (2026-11-19) — implementação:** (1) `GET /options/products` recebe a query em modelo próprio (`ProductOptionsQuery`). (2) A resposta de `POST /options/items/{id}/resale` sai de `inventory.list_items` (`StockItemInfo` não traz SKU nem categoria); nenhum contrato novo no `inventory`. (3) O filtro de ingrediente (D1, caso 15) e a exclusão dos estornados (D5, caso 12) foram provados falhando com a regra desligada. (4) Nenhum arquivo de produção fora da lista.
>
> **Revisão 5 (2026-11-19) — revisão de código:** (1) `list_recipes` só casa nome, categoria e ingrediente: texto com dígito ("REC-014", "14") passa a ler também sem o `search` da lista (até as 3 páginas do D2) e aplica o mesmo filtro de nome ou código. (2) A resposta de `POST /options/items/{id}/resale` procurava o insumo só na primeira página de `list_items` (500 com mais de 100 nomes parecidos); agora percorre as páginas. Testes novos em `test_sales_options_api.py`.

## 1. Objetivo

1. **Busca do registro manual e do pareamento** (`GET /sales/options/products?search=`): pratos finais ativos, insumos de revenda ativos e, em grupo à parte, insumos brutos ativos ainda não marcados (decisão 29).
2. **Marcar como revenda na hora** (`POST /sales/options/items/{item_id}/resale`) pela `mark_resale` da Inventory 24 (decisão 28).
3. **Linha manual** (`ManualLineIn`): corpo que a conferência e a confirmação (Sales 05 e 06) recebem na origem `manual`, com validação do destino.
4. **Regras do período** (decisão 22) e **aviso de sobreposição** (decisão 24).

## 2. Escopo

**Dentro:** duas rotas (mais `GET /periods/check`), schemas da linha manual e do período, `services/periods.py` e `services/options.py`.

**Fora:** fórmula, conferência e baixa (Sales 05 e 06); sugestão de período `posted_until` (Sales 09); tela (Sales 13); pesquisa por código do caixa (o manual não usa código).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/constants.py` | alterar | Limites do período, da busca e das linhas manuais (§6.1) |
| `backend/src/modules/sales/errors.py` | alterar | `period_invalid`, `period_too_long`, `item_not_markable`, `item_not_found` (§6.2) |
| `backend/src/modules/sales/schemas/options.py` | criar | Saída da busca (§5) |
| `backend/src/modules/sales/schemas/postings.py` | criar | `PostingPeriodIn`, `ManualLineIn`, `OverlapOut` (§5) |
| `backend/src/modules/sales/services/periods.py` | criar | `validate_period`, `find_overlaps` (§6.3) |
| `backend/src/modules/sales/services/options.py` | criar | `search_products`, `mark_item_as_resale` (§6.4) |
| `backend/src/modules/sales/database/repository.py` | alterar | `overlapping_postings` (§6.5) |
| `backend/src/modules/sales/router.py` | alterar | As rotas (§4) |
| `backend/tests/modules/sales/test_sales_period_rules.py` | criar | Casos 01 a 12 |
| `backend/tests/modules/sales/test_sales_options_api.py` | criar | Casos 13 a 30 |

Fatos conferidos: `inventory.public.list_items` aceita `ListItemsQuery` (`search` por nome ou SKU, `kind`, `status`, `is_resale`; `page_size` até 100) e devolve `ItemListOut`. `recipes.list_recipes` aceita `search`, **que também casa os nomes dos ingredientes**: "tomate" traria todo prato que leva tomate; por isso a busca do `sales` filtra nome e código da ficha depois da leitura (§6.4). Fim do período no máximo "amanhã" por folga de fuso (decisão 22, F10): sem fuso por empresa, usa a data UTC. No manual, `product_code` e `product_key` são nulos (Sales 01, revisão 1).

## 4. Contrato da API

Prefixo `/api/v1/sales`, só admin, `no-store`.

| Rota | O que faz |
|------|-----------|
| `GET /options/products?search=` | Até 20 resultados por grupo, por nome (A–Z). `search` opcional; com 1 caractere ou menos devolve os 20 primeiros de cada grupo. `SuccessResponse[ProductOptionsOut]` |
| `POST /options/items/{item_id}/resale` | Marca o insumo bruto ativo como revenda e devolve o item (`200`); já marcado também é `200` |
| `GET /periods/check?period_start=&period_end=` | Valida o período e devolve `{ "overlaps": OverlapOut[] }` (`SuccessResponse[PeriodCheckOut]`); não grava |

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `ITEM_NOT_FOUND` | 404 | Insumo inexistente ou de outra empresa | "Insumo não encontrado." |
| `ITEM_NOT_MARKABLE` | 422 | Semi-preparado, inativo ou de base `g`/`ml` | "Só insumos brutos ativos em unidades (un) podem ser itens de revenda." |

Erros de período (usados também pelas Sales 05 e 06):

| Código | Status | `field` | Quando | Mensagem |
|--------|--------|---------|--------|----------|
| `PERIOD_INVALID` | 422 | `period_end` ou `period_start` | Início depois do fim (`period_end`); fim depois de amanhã (`period_end`); início depois de amanhã (`period_start`) | "O fim do período deve ser depois do início." · "O fim do período não pode passar de amanhã." · "O início do período não pode passar de amanhã." |
| `PERIOD_TOO_LONG` | 422 | `period_end` | Mais de 92 dias, contando os dois extremos | "O período pode ter no máximo 92 dias." |

## 5. Schemas

| Schema | Campos |
|--------|--------|
| `RecipeOptionOut` | `id`, `code`, `name`, `category` |
| `ItemOptionOut` | `id`, `name`, `sku` (ou `None`), `category`, `unit`, `is_resale` |
| `ProductOptionsOut` | `recipes` (pratos finais ativos), `resale_items` (brutos ativos de revenda), `unmarked_items` (brutos ativos não marcados: "Marcar como revenda e adicionar") |
| `PostingPeriodIn` | `period_start`, `period_end` (`date`; as regras cruzadas são do serviço, pois levam código de negócio) |
| `ManualLineIn` | `target_kind` (`recipe`·`resale_item`), `recipe_id`, `item_id`, `quantity` (> 0 e ≤ 999999.999, até 3 casas; "6,5 pratos" vale, decisão 16). Validador: `recipe_id` só em `recipe`, `item_id` só em `resale_item` |
| `PeriodCheckOut` | `overlaps` (`OverlapOut[]`: confirmados e não estornados, até 10, decisão 24) |
| `OverlapOut` | `posting_id`, `code` ("VD-2026-004"), `period_start`, `period_end`, `confirmed_at`, `created_by_name` |

## 6. Especificação técnica

### 6.1. `constants.py`

`PERIOD_MAX_DAYS = 92` (dois extremos contados, decisão 22); `OPTIONS_PER_GROUP = 20` (decisão 29); `OPTIONS_SEARCH_MIN = 2`; `OPTIONS_RECIPE_PAGES_MAX = 3`; `MANUAL_LINES_MAX = 200`; `MANUAL_QUANTITY_MAX = 999999.999`.

### 6.2. `errors.py`

`period_invalid(field, message)` e `period_too_long()` (`422`, com `field`), `item_not_markable()` (`422`, `field` `item_id`), `item_not_found()` (`404`). Mensagens do §4.

### 6.3. `services/periods.py`

`validate_period(period, *, today=None)`: `today` padrão é a data UTC; o fim máximo é `today + 1`. A primeira regra que falha responde: (1) `period_start > period_end` → `PERIOD_INVALID` em `period_end`; (2) `period_start > amanhã` → `PERIOD_INVALID` em `period_start`; (3) `period_end > amanhã` → `PERIOD_INVALID` em `period_end`; (4) `(period_end − period_start).days + 1 > 92` → `PERIOD_TOO_LONG`. Um dia (início = fim) vale.

`find_overlaps(session, *, company_id, period)`: confirmados **não estornados** com `p.period_start <= fim AND p.period_end >= início`, do mais recente para o mais antigo por `confirmed_at`, no máximo 10; só aviso (decisão 24). `check_period(session, ctx, period)` chama `validate_period` e `find_overlaps`; `GET /periods/check` recebe as datas como query (`PostingPeriodIn` como modelo de query) e responde `422 VALIDATION_ERROR` para data malformada.

### 6.4. `services/options.py`

**`search_products(session, ctx, search) -> ProductOptionsOut`**
- `search` aparado; com menos de `OPTIONS_SEARCH_MIN` caracteres vale como vazio.
- **Fichas:** `recipes.list_recipes(ListRecipesQuery(recipe_type=final_dish, status=active, search=<texto ou None>, page_size=100, page=n))` até `OPTIONS_RECIPE_PAGES_MAX` páginas ou até juntar 20 depois do filtro; com texto, mantém só as fichas cujo **nome ou código normalizado** (`inventory.normalize_name`) contém o texto normalizado; ordena por nome normalizado e id; corta em 20.
- **Insumos:** duas chamadas a `inventory.list_items(ListItemsQuery(search=..., kind=raw, status=active, base_unit=un, is_resale=True|False, page_size=20))`.
- Nunca devolve semi-preparado, inativo ou ficha que não seja prato final ativo.

**`mark_item_as_resale(session, ctx, item_id) -> ItemOptionOut`:** (1) `inventory.get_stock_items(ctx, [item_id])`: ausente → `item_not_found()`; `kind != raw`, inativo ou `base_unit != un` → `item_not_markable()`; (2) `inventory.mark_resale` (idempotente, com auditoria) e `commit`; (3) devolve o `ItemOptionOut` com `is_resale` true. Log `sales_item_marked_resale` (`company_id`, `actor_id`, `item_id`).

### 6.5. `database/repository.py`

`overlapping_postings(session, *, company_id, period_start, period_end, limit=10)` com o índice `ix_sale_postings_company_confirmed`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A busca de fichas filtra nome e código depois da leitura (a busca da lista casa ingredientes) |
| D2 | Até 3 páginas de fichas por busca (`list_recipes` calcula o custo de cada página; com texto o filtro reduz bem) |
| D3 | Marcar na hora é rota própria, não campo da confirmação: a marcação aparece em Movimentações e no estoque assim que o admin escolhe (decisão 28); igual no pareamento (`mark_as_resale`, Sales 03) |
| D4 | Período de um dia vale; 92 dias contam os dois extremos (decisão 22) |
| D5 | Lançamento estornado não entra na sobreposição (o aviso evita baixa em dobro) |
| D6 | Limite superior = data UTC + 1 (decisão 22, F10) |
| D7 | `ManualLineIn` aceita só `recipe` e `resale_item`: "Ignorar" não existe no manual |

## 8. Ajustes em outras specs e regras

**Sales 01, revisão 1** (feita): `product_code` e `product_key` nulos no manual. `rules/backend-architecture.md`: sem mudança. Nenhum teste existente quebra.

## 9. Critérios de aceite

- [x] `GET /options/products` devolve os três grupos, de até 20 itens, sem semi-preparado, inativo ou ficha que não seja prato final; a busca por ingrediente não traz prato que só o leva.
- [x] `POST /options/items/{id}/resale` marca, audita e é idempotente; semi-preparado e inativo → `ITEM_NOT_MARKABLE`.
- [x] `validate_period` aplica as quatro regras na ordem do §6.3; `find_overlaps` ignora estornados e outras empresas.
- [x] Papéis (`403`) e tenant (`404`) como nas outras rotas do módulo.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

`today` fixo em 2026-11-18 nos casos de período.

**`test_sales_period_rules.py`** (funções puras e consulta)

| # | Caso | Esperado |
|---|------|----------|
| 01 | 2026-11-10 a 2026-11-16 | Válido |
| 02 | 2026-11-18 a 2026-11-18 (um dia) | Válido |
| 03 | 2026-11-17 a 2026-11-19 (fim amanhã) | Válido |
| 04 | 2026-11-16 a 2026-11-10 | `PERIOD_INVALID`, `field` `period_end` |
| 05 | 2026-11-10 a 2026-11-20 (fim depois de amanhã) | `PERIOD_INVALID`, `field` `period_end` |
| 06 | 2026-11-20 a 2026-11-20 | `PERIOD_INVALID`, `field` `period_start` |
| 07 | 92 dias exatos (2026-08-19 a 2026-11-18) | Válido |
| 08 | 93 dias (2026-08-18 a 2026-11-18) | `PERIOD_TOO_LONG` |
| 09 | Início depois do fim **e** mais de 92 dias | A primeira regra: `PERIOD_INVALID` |
| 10 | `find_overlaps` com lançamentos confirmados de 01–07/11, 08–14/11 e 15–21/11 (`make_posting`) para 10–16/11 | Os de 15–21 e 08–14 (cruzam), nessa ordem (mais recente primeiro); o de 01–07 não |
| 11 | Período 22–25/11 | Lista vazia; período 14–14/11 traz o de 08–14 e o de 15–21 não |
| 12 | Lançamento estornado e lançamento da empresa B no mesmo período | Não aparecem |

**`test_sales_options_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 13 | `GET /options/products` sem `search`, com 25 fichas finais ativas, 25 insumos de revenda e 25 não marcados | 20 em cada grupo, por nome |
| 14 | `?search=pizza` | Fichas cujo nome contém "pizza"; os insumos de revenda e não marcados que casam; cada opção com `category` (nome da categoria) |
| 15 | `?search=tomate` com uma ficha "Pizza Margherita" que **leva** tomate e outra "Molho de Tomate" | Só "Molho de Tomate" (a busca por ingrediente é descartada) |
| 16 | Busca com acento e caixa ("PARMEGIANA", "Filé") | Casa "Parmegiana de Frango" e "File Mignon" |
| 17 | Ficha inativa, sub-receita, insumo inativo, semi-preparado, insumo em g ou ml | Nunca aparecem |
| 18 | Insumo marcado como revenda aparece só em `resale_items`; o outro só em `unmarked_items` | Sim |
| 19 | `?search=a` (1 caractere) | Tratada como vazia: 20 primeiros de cada grupo |
| 20 | Dados da empresa B | Não aparecem para a A |
| 21 | `POST /options/items/{id}/resale` num bruto ativo | `200`, `is_resale` true; auditoria `update`; o insumo passa a aparecer em `resale_items` |
| 22 | Segunda chamada | `200`, sem auditoria nova |
| 23 | Semi-preparado; insumo inativo; insumo em g ou ml | `422 ITEM_NOT_MARKABLE` |
| 24 | Insumo inexistente; da empresa B | `404 ITEM_NOT_FOUND` |
| 25 | Estoquista e cozinheiro nas duas rotas | `403 FORBIDDEN_ROLE`; sem token `401` |
| 26 | `GET /options/products` | `Cache-Control: no-store` |
| 27 | `ManualLineIn` válido (`recipe` com `recipe_id`; `resale_item` com `item_id`; quantidade 6.5) | Aceito |
| 28 | `recipe` com `item_id`; `resale_item` sem `item_id`; `target_kind: ignore`; quantidade 0, −1, 1000000 e 0,0004 | `VALIDATION_ERROR` em cada um |
| 29 | `PostingPeriodIn` com texto em vez de data | `VALIDATION_ERROR` |
| 31 | `GET /periods/check` com período válido e dois lançamentos cruzando | `200`, `overlaps` com os dois (código, período, `confirmed_at`, autor) |
| 32 | O mesmo com período inválido, longo ou futuro | `422 PERIOD_INVALID` / `PERIOD_TOO_LONG` com o `field` do §4; nada gravado |
| 33 | Data malformada; estoquista e cozinheiro; sem token; empresa B | `VALIDATION_ERROR`; `403`; `401`; sem sobreposição da empresa A |
| 30 | Marcação na hora e depois `POST /links` (Sales 03) para o mesmo insumo sem `mark_as_resale` | O vínculo é aceito (o insumo já é de revenda) |
