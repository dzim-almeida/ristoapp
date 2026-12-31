# Sales 18 — Desfazer vários vínculos de uma vez

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-22) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 03, Sales 16 |
| Bloqueia     | Sales 19 |
| Referência   | [Sales 16](./SPEC-16-IGNORE-PRODUCTS-SALES.md); [Sales 03](./SPEC-03-PAIRING-SALES.md) §4 e §6.6; [mockup v2](https://claude.ai/artifact/U8kdhTeoLaUTTi4xAJP4sE) aprovado em 2026-11-22 ("pode seguir com as recomendações e implementar", decisões 1 e 3 do mockup) |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** nenhuma mudança na rota; desfazer a ligação apaga também a marca "vendido sem valor" ([Sales 31](../SPEC-31-INCOMPLETE-REVENUE-SALES.md), 236).

> **Revisão 1 (2026-11-22) — conclusão:** 11 testes em `test_sales_undo_api.py` (caso 05 em três parametrizações), escritos antes do código; suíte do backend com `TEST_DB=local` verde (2120 testes). O alias `IgnoreProductsIn` previsto no §5 não foi mantido (nenhum arquivo usava o nome antigo). A falha forçada do caso 07 usa `link_not_found` (404). `code-review`: sem achados. Nenhum arquivo de produção fora da lista.

## 1. Objetivo

Rota que desfaz vários vínculos (ficha, revenda ou ignorar) numa só chamada, **tudo ou nada**, para o "Desfazer selecionados" das abas Pareados e Ignorados (Sales 19). A resposta traz o pareamento recalculado, com as sugestões dos produtos que voltaram a pendentes.

## 2. Escopo

**Dentro:** `POST /sales/links/undo`. **Fora:** mudanças em `DELETE /links/{link_id}` (continua para uma linha) e nas outras rotas.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/schemas/links.py` | alterar | `IgnoreProductsIn` renomeado para `LinkCodesIn`, usado pelas duas rotas |
| `backend/src/modules/sales/services/links.py` | alterar | `undo_links` |
| `backend/src/modules/sales/router.py` | alterar | Rota `POST /links/undo` |
| `backend/tests/modules/sales/test_sales_undo_api.py` | criar | Casos da §10 |

## 4. Contrato da API

Prefixo `/api/v1/sales`, só admin, `no-store`, envelope padrão.

| Rota | Corpo | Resposta |
|------|-------|----------|
| `POST /links/undo` | `{ rows: ProductRowIn[], codes: string[] }` (1 a 5.000 cada) | `200` `AcceptedOut` (`applied`: vínculos apagados; `result`: o `resolve` sem eles) |

| Código | Status | Quando |
|--------|--------|--------|
| `VALIDATION_ERROR` | 422 | Listas vazias ou acima de 5.000; campos extras |
| `IMPORT_DUPLICATED_CODES` | 422 | Linhas com a mesma chave depois de normalizar |
| `FORBIDDEN_ROLE` / `401` | 403 / 401 | Estoquista, cozinheiro ou sem token |

## 5. Schemas

`IgnoreProductsIn` vira `LinkCodesIn` (mesmos campos `rows` e `codes`), usado pelas duas rotas. Resposta: `AcceptedOut`.

## 6. Especificação técnica

### 6.1. `services/links.py` — `undo_links(session, ctx, rows, codes) -> AcceptedOut`

1. `pairing.resolve_products(session, ctx, rows)` primeiro: recusa chaves repetidas com `IMPORT_DUPLICATED_CODES` antes de apagar qualquer coisa.
2. `keys` = chaves normalizadas dos códigos que estão nas linhas (código fora das linhas é desconsiderado, como na Sales 16 D6).
3. `repository.links_by_keys(company_id=ctx.company_id, keys)` e, em `session.begin_nested()`, `repository.delete_link` para cada um; `commit`.
4. Log `sales_links_undone` (`company_id`, `actor_id`, `count`), sem nomes.
5. `AcceptedOut(applied=<apagados>, result=await pairing.resolve_products(...))`: os desfeitos voltam como `suggested` (com a sugestão) ou `pending`.

### 6.2. `router.py`

`POST /links/undo` ao lado de `/links/ignore`, antes de `POST /links`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Rota em lote, tudo ou nada (aprovado, decisão 1 do mockup v2; como a Sales 16 D1) |
| D2 | Desfaz qualquer tipo de vínculo (ficha, revenda, ignorar): a mesma rota serve às abas Pareados e Ignorados |
| D3 | Código sem vínculo ou fora das linhas é desconsiderado e não conta em `applied` (tela velha; como a Sales 16 D2 e D6) |
| D4 | O corpo leva as linhas e a resposta traz o pareamento recalculado: as sugestões voltam na mesma resposta, sem um `resolve` por linha (Sales 17 D6 continua para o "Desfazer" de uma linha) |

## 8. Ajustes em outras specs

**Sales 16:** nota de revisão (o schema passou a se chamar `LinkCodesIn`). **Índice:** linha da Sales 18 e a rota na tabela de endpoints.

## 9. Critérios de aceite

- [x] `POST /links/undo` apaga os vínculos dos códigos pedidos e devolve `applied` e o pareamento com as sugestões de volta.
- [x] Códigos sem vínculo ou fora das linhas são desconsiderados.
- [x] Tudo ou nada: uma falha no meio não apaga nenhum vínculo.
- [x] Chaves repetidas: `422 IMPORT_DUPLICATED_CODES`, sem apagar nada; listas inválidas: `422 VALIDATION_ERROR`.
- [x] Estoquista e cozinheiro recebem `403`; sem token, `401`; a empresa B não apaga vínculos da A.
- [x] Casos da §10 e a suíte do backend verdes (`TEST_DB=local`).

## 10. Casos de teste

**`test_sales_undo_api.py`** (fixtures `menu` e `four_rows` da Sales 03: "10" ligado à Parmegiana, "20" ignorado, "30" com sugestão alta, "40" pendente)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Desfazer "10" e "20" | `200`; `applied` 2; nenhum vínculo no banco; `result.counts` `linked` 0, `ignored` 0 |
| 02 | Desfazer "10" (ligado à Parmegiana, nome "PARMEGIANA") | O produto volta `suggested`, com a sugestão de ficha |
| 03 | Desfazer "30" e "40" (sem vínculo) e "99" (fora das linhas) | `200`; `applied` 0; os vínculos de "10" e "20" continuam |
| 04 | Código "0020" para a linha "20" | `applied` 1 (mesma chave) |
| 05 | `codes` vazio; `rows` vazio; 5.001 códigos | `422 VALIDATION_ERROR` |
| 06 | Linhas "001577" e "1577" com vínculo em "1577" | `422 IMPORT_DUPLICATED_CODES`; o vínculo continua |
| 07 | Falha forçada no segundo `delete_link` | Erro; os dois vínculos continuam no banco |
| 08 | Estoquista e cozinheiro; sem token | `403 FORBIDDEN_ROLE`; `401` |
| 09 | A empresa B desfaz o código "1577" que só a A ligou | `applied` 0 na B; o vínculo da A continua |
