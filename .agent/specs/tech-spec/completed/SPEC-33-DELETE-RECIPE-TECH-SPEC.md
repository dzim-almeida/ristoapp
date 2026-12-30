# Tech-spec 33 — Excluir ficha que nunca foi usada (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Inventory 69](../../inventory/completed/SPEC-69-DELETE-SEMI-PREPARED-INVENTORY.md), [Tech-spec 32](../SPEC-32-RECIPE-HISTORY-TECH-SPEC.md) |
| Bloqueia     | Tech-spec 38 |
| Referência   | [Acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) R9 a R12, que revisam a decisão 6 do [acordo](../../../docs/tech-spec/ACORDO.md) |

> **Revisão 1 (2026-12-30), implementação:** (1) Casos 14 e 15 rodam nas duas ordens, cada uma com o primeiro lado parado depois da trava; sem `claim_item_references`, o caso 14 responde `500` (conferido). (2) O caso 7 monta a ordem concluída e cancelada direto no banco, a partir de uma ordem aberta pela rota. (3) `errors.py` passa a importar `RecipeType` do model.

---

## 1. Objetivo

Deixar o admin apagar uma ficha cadastrada errada, desde que ela nunca tenha sido usada, e liberar o nome.

## 2. Escopo

**Dentro do escopo:** `DELETE` da ficha e do insumo produzido, com o motivo da recusa.

**Fora do escopo:** exclusão em lote; excluir pelo Estoque; exclusão no aparelho; a tela.

**Confirmado no código:** não precisa de migração. `recipe_items`, `recipe_steps` e `recipe_shelf_lives` já são `CASCADE`; `production_orders`, `sale_posting_products` e `sale_product_links` já são `RESTRICT`; o contador `recipe_code_counters` é por empresa e não volta.

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/services/deletion.py` | criar | §6 |
| `src/modules/recipes/database/repository.py` | alterar | `recipes_using_item`, `delete_recipe` |
| `src/modules/recipes/errors.py` | alterar | Três códigos (§4) |
| `src/modules/recipes/routers/recipes.py` | alterar | Rota, com `AdminContext` |
| `src/modules/recipes/README.md` | alterar | `services/` |
| `tests/modules/recipes/test_recipes_delete.py` | criar | Casos 1 a 13 |
| `tests/modules/recipes/test_recipes_concurrency.py` | alterar | Casos 14 e 15, com commits reais |

## 4. Contrato da API

`DELETE /api/v1/recipes/recipes/{recipe_id}` · só admin · `204` sem corpo.

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `RECIPE_NOT_FOUND` | `404` | Não existe ou é de outra empresa | (existente) |
| `FORBIDDEN_ROLE` | `403` | Estoquista ou cozinheiro | (existente) |
| `RECIPE_USED_IN_COMPOSITION` | `409` | Preparo na composição de outra ficha, ativa ou não | Este preparo está na composição de {fichas} e não pode ser excluído. Tire-o dessas fichas ou inative-o. |
| `RECIPE_IN_USE` | `409` | Ordem de produção, em qualquer situação | Este preparo já teve ordem de produção e não pode ser excluído. Inative-o. |
| `RECIPE_IN_USE` | `409` | Venda lançada ou produto do caixa ligado | Este prato já entrou em vendas ou está ligado a um produto do caixa e não pode ser excluído. Inative-o. |
| `RECIPE_ITEM_IN_USE` | `409` | O insumo produzido tem outro lançamento, lote ou contagem | O insumo deste preparo já tem movimentação, lote ou contagem no Estoque. A ficha não pode ser excluída. Inative-a. |
| `UNIT_CHANGE_BUSY` | `409` | Outra gravação segura a trava por mais de 5 s | (existente) |

{fichas}: até 3 nomes em ordem alfabética ("A, B e C"); acima disso, "A, B, C e mais 2".

## 6. Especificação técnica

`deletion.py`:

```python
async def delete_recipe(session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID) -> None:
    """Only a recipe nobody ever used (review R9). One transaction with its item."""
    await inventory_public.claim_item_references(session, ctx)  # exclusive, before any other lock
    await repository.lock_company_recipes(session, company_id=ctx.company_id)
    ...
```

1. Trava exclusiva, trava das fichas da empresa e leitura da ficha com `for_update`.
2. Preparo: `recipes_using_item(inventory_item_id)`, uso direto, ativas e inativas → `RECIPE_USED_IN_COMPOSITION`.
3. Retrato da ficha para o histórico (Tech-spec 32), com itens, passos e validades: `changes` traz `{"from": valor, "to": null}` por campo e `items.removed` com todas as linhas.
4. Num savepoint: grava a entrada `delete`, apaga a ficha (`DELETE` direto, como `inventory.repository.delete_item`) e, no preparo, chama `delete_semi_prepared`.
5. Violação de FK (`23503`) ao apagar a ficha → `RECIPE_IN_USE`, com a mensagem do tipo. `SemiPreparedInUseError` → `RECIPE_ITEM_IN_USE`.
6. `commit` e log `recipes_recipe_deleted` com o tipo, sem nomes.

A ficha sai antes do insumo porque `recipes.inventory_item_id` é `RESTRICT`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A mensagem de `RECIPE_IN_USE` vem do **tipo** da ficha | Só preparo abre ordem e só prato entra em venda. Assim o `recipes` diz o motivo sem conhecer os outros módulos |
| D2 | Sem rota que pergunta antes se pode excluir | A resposta poderia mudar até o clique; o `409` já traz o motivo |
| D3 | Ordem cancelada e venda estornada também bloqueiam | O documento continua existindo e aponta para a ficha |
| D4 | Produto do caixa ligado bloqueia, mesmo sem venda | Apagar o vínculo por conta própria mudaria Vendas sem a pessoa pedir |
| D5 | Trava exclusiva | Sem ela, uma ordem aberta no mesmo instante falharia na FK com `500` |

## 8. Ajustes em outras specs

Nota de revisão na [Tech-spec 03](./SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md). Ao concluir: `docs/tech-spec/README.md` §2 ("nunca é apagada") e a tabela de endpoints do índice.

## 9. Critérios de aceite

- [x] Depois de excluir, o mesmo nome pode ser cadastrado, com código novo, também como o outro tipo.
- [x] Nenhuma recusa altera ficha, insumo, saldo ou histórico.
- [x] Nenhum caminho concorrente devolve `500`.
- [x] `alembic check` sem diferença.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

1. Prato novo: `204`; itens, passos e a ficha somem; os insumos comprados ficam.
2. Preparo novo com saldo inicial: ficha, insumo e lançamento somem.
3. Recriar com o mesmo nome: `REC` seguinte, nunca o antigo.
4. Preparo em ficha ativa: `409` com o nome; em ficha inativa: idem.
5. Preparo em cinco fichas: três nomes "e mais 2".
6. Preparo usado só por outro preparo: `409`.
7. Ordem pendente, concluída e cancelada: `RECIPE_IN_USE`, cada uma.
8. Prato com venda lançada, com venda estornada e só com produto ligado: `RECIPE_IN_USE`, com o texto de vendas.
9. Insumo do preparo com ajuste, em contagem e em grupo de contagem: `RECIPE_ITEM_IN_USE`.
10. Ficha inativa sem uso: exclui.
11. Estoquista e cozinheiro: `403`. Ficha da empresa B: `404`.
12. O histórico guarda a entrada `delete` com quem excluiu e a composição.
13. Excluir duas vezes: a segunda dá `404`.
14. Excluir e abrir ordem ao mesmo tempo, nas duas ordens: ou `204` e a ordem recebe "Ficha técnica não encontrada", ou a ordem abre e a exclusão recebe `409`.
15. Excluir o preparo e salvar uma ficha que o usa ao mesmo tempo: um dos dois é recusado, sem `500`.
