# Tech-spec 10 — Validade na ficha técnica

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 16, Tech-spec 09 |
| Bloqueia     | Production 07, Tech-spec 11 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 39, 52, 53, 55, 56, 90; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 2; preview `Ficha Técnica - Validade (Light).svg` |

> **Revisão 1 (2026-11-05), implementação:** (1) `CreateSubRecipeRequest.shelf_lives` é opcional no schema para a ausência responder `422 SHELF_LIFE_REQUIRED` (caso 2); lista vazia continua `VALIDATION_ERROR` (caso 3). (2) A recusa de edição sem validade é conferida antes de qualquer escrita do `update_recipe`. (3) O `public.py` exporta também `conservation_mode_usage` (o `main.py` a registra no `inventory`). (4) `has_shelf_life` sai de uma consulta por página (`has_shelf_life` em `services/shelf_lives.py`). Fora da lista: `tests/modules/recipes/test_recipes_list.py` (`FIELDS` com `has_shelf_life`), `tests/modules/inventory/conftest.py` (`purge_company` apaga os modos), `ingredients` com o modo dos corpos, `tests/modules/production/conftest.py` (importa `make_conservation_mode`, usado pelo `make_recipe`).

---

## 1. Objetivo

Dar à sub-receita o bloco **Validade**: um ou mais modos de conservação, cada um com o seu prazo (decisão 53), e: (1) exigir pelo menos um modo em sub-receita nova ou editada (decisão 56); (2) recusar prazo acima do teto do modo (decisão 52); (3) marcar na lista as sub-receitas antigas sem validade (`has_shelf_life`); (4) entregar os prazos à OP pelo `recipes/public.py`; (5) informar ao `inventory` o uso dos modos, para a contagem e a recusa de teto (Inventory 16 §6.6).

## 2. Escopo

**Dentro:** tabela `recipe_shelf_lives`, model, migração, schemas de entrada e saída, validação, contrato público; `POST /recipes` e `PATCH /recipes/{recipe_id}` com `shelf_lives`; `RecipeOut.shelf_lives`; `RecipeListOut.has_shelf_life`; registro da consulta de uso dos modos no `inventory` (`register_usage_check`).

**Fora:** bloqueio da abertura da OP (Production 07); tela (Tech-spec 11); prato final (não tem validade, só sub-receita gera lote; decisão 43).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/database/model.py` | alterar | `RecipeShelfLife` e o relacionamento em `Recipe` (§6.1) |
| `alembic/versions/<rev>_recipes_create_recipe_shelf_lives.py` | criar | Tabela e constraints (§6.2) |
| `src/modules/recipes/constants.py` | alterar | `SHELF_LIVES_PER_RECIPE_MAX = 10` (o limite de modos ativos da empresa) |
| `src/modules/recipes/schemas/recipes.py` | alterar | `ShelfLifeLineRequest`, `ShelfLifeLineOut`; campos novos (§5) |
| `src/modules/recipes/services/shelf_lives.py` | criar | Validação, gravação e leitura dos prazos; consulta de uso (§6.3, §6.5) |
| `src/modules/recipes/services/recipes.py` | alterar | `create_recipe` e `update_recipe` chamam a validação; `get_recipe_out` lê os prazos |
| `src/modules/recipes/services/listing.py` | alterar | `has_shelf_life` na lista |
| `src/modules/recipes/services/production_recipes.py` | alterar | `ProductionRecipe.shelf_lives` (§6.4) |
| `src/modules/recipes/public.py` | alterar | Reexporta `ProductionShelfLife` |
| `src/modules/recipes/errors.py` | alterar | Fábricas da §4.2 |
| `src/main.py` | alterar | Na inicialização, `inventory_public.register_usage_check(recipes_public.conservation_mode_usage)` (§6.5) |
| `tests/test_architecture.py` | alterar | `RECIPES_PUBLIC_API` com os nomes novos |
| `tests/modules/recipes/conftest.py` | alterar | `sauce_body` com `shelf_lives`; `make_recipe` de sub-receita grava um prazo padrão (`with_shelf_life=True`) |
| `tests/modules/recipes/test_recipe_shelf_lives.py` | criar | Casos 01 a 20 |
| `tests/modules/recipes/test_recipes_public_contract.py` | alterar | Casos 21 e 22 |

Conferido: `CreateSubRecipeRequest` e `UpdateRecipeRequest` têm `extra="forbid"`; `UpdateRecipeRequest` troca listas inteiras (`items`, `steps`) e o campo novo segue igual (D2); `update_recipe` já recusa campos do outro tipo com `FINAL_DISH_ONLY` e `SUB_RECIPE_ONLY` (`shelf_lives` entra em `SUB_RECIPE_ONLY`); o `recipes` já tem FK para tabela do `inventory` (`inventory_item_id`), então `conservation_mode_id` com FK para `conservation_modes` segue o padrão.

**Testes que mudam:** `sauce_body` monta o corpo de sub-receita de `test_recipes_create.py` (7 usos) e do `created_sauce`, e ganha `shelf_lives`. Os testes de edição de sub-receita (`test_recipes_update.py`, 17 usos; `test_recipes_concurrency.py`, 4) usam `created_sauce` ou `make_recipe`: com o prazo padrão no `make_recipe`, nenhum caso muda de expectativa. `test_recipes_status.py` não muda (trocar o status não é edição, D3).

## 4. Contrato da API

Prefixo `/api/v1/recipes`. Escrita: admin e estoquista (`RecipeWriterContext`); leitura: todos.

### 4.1. Mudanças

| Rota | Mudança |
|------|---------|
| `POST /recipes` (sub-receita) | `shelf_lives` obrigatório, 1 a 10 linhas |
| `POST /recipes` (prato final) | `shelf_lives` recusado como campo desconhecido |
| `PATCH /recipes/{recipe_id}` (sub-receita) | `shelf_lives` opcional; substitui a lista inteira. Ficha que **não tem** validade e corpo sem `shelf_lives` → `422 SHELF_LIFE_REQUIRED` (decisão 56) |
| `PATCH /recipes/{recipe_id}/status` | Sem mudança: ativar e inativar não exigem validade (D3) |
| `GET /recipes/{recipe_id}` | `RecipeOut.shelf_lives` (lista vazia no prato final e na sub-receita antiga) |
| `GET /recipes` | `RecipeListOut.has_shelf_life` (`null` no prato final) |

Regras de cada linha: modo da empresa, **ativo** ao entrar na ficha (modo que já estava na ficha e foi inativado pode continuar), sem repetir modo, prazo de 1 hora a 365 dias, prazo ≤ teto do modo. A ordem das linhas é a enviada; a primeira é o padrão na conclusão (decisão 53).

### 4.2. Erros

| Código | Status | Campo | Mensagem |
|--------|--------|-------|----------|
| `SHELF_LIFE_REQUIRED` | 422 | `shelf_lives` | "Cadastre pelo menos um modo de conservação." |
| `SHELF_LIFE_ABOVE_MAX` | 422 | `shelf_lives.{i}.value` | "Acima do teto do modo (6 horas)." |
| `CONSERVATION_MODE_NOT_FOUND` | 422 | `shelf_lives.{i}.conservation_mode_id` | "Modo de conservação não encontrado." |
| `CONSERVATION_MODE_INACTIVE` | 422 | `shelf_lives.{i}.conservation_mode_id` | "Este modo de conservação está inativo." |
| `DUPLICATE_CONSERVATION_MODE` | 422 | `shelf_lives.{i}.conservation_mode_id` | "Este modo já está na ficha." |

Modo inexistente no corpo é `422` com campo (valor do formulário), como as linhas de composição tratam insumos.

## 5. Schemas

- `ShelfLifeLineRequest` (`extra="forbid"`): `conservation_mode_id` (UUID), `value` (int ≥ 1), `unit` (`ShelfLifeUnit`: `hours` · `days`, do `inventory/public`).
- `ShelfLives` = lista de `ShelfLifeLineRequest` com 1 a `SHELF_LIVES_PER_RECIPE_MAX` itens. `CreateSubRecipeRequest.shelf_lives: ShelfLives`; `UpdateRecipeRequest.shelf_lives: ShelfLives | None = None` (lista inteira; só sub-receita).
- `ShelfLifeLineOut`: `conservation_mode_id`, `name` (nome atual do modo), `temperature_range`, `is_active` (o modo pode ter sido inativado depois), `shelf_life` (`ShelfLifeOut`: valor, unidade, horas), `max_shelf_life` (`ShelfLifeOut | None`, teto atual do modo, "Teto do modo").
- `RecipeOut.shelf_lives: list[ShelfLifeLineOut]` (por posição; a primeira é o padrão na conclusão). `RecipeListOut.has_shelf_life: bool | None` (`null` no prato final; `false` mostra "Sem validade").

## 6. Especificação técnica

- **6.1. Model `RecipeShelfLife`** (`UUIDPrimaryKeyMixin, TenantMixin, Base`; `recipe_shelf_lives`; quanto tempo a sub-receita dura em um modo, decisão 53 do `production`): `recipe_id` (FK `recipes.id` `CASCADE`, índice), `conservation_mode_id` (FK `conservation_modes.id` `RESTRICT`, índice), `position` (Integer), `shelf_life_hours` (Integer). Únicas `uq_recipe_shelf_lives_mode` (`recipe_id`, `conservation_mode_id`) e `uq_recipe_shelf_lives_position` (`recipe_id`, `position`); check `hours_valid` (`shelf_life_hours BETWEEN 1 AND 8760`).
- **6.2. Migração:** cria a tabela; nenhuma ficha existente ganha linhas (as antigas ficam "Sem validade", decisão 56). Validar `upgrade` → `downgrade -1` → `upgrade` e `alembic check`.
- **6.3. Validação:** `validate_shelf_lives(session, ctx, lines, current_mode_ids)` busca os modos por `inventory_public.get_conservation_modes` e confere existência, atividade (exceto os de `current_mode_ids`), repetição, limite de 365 dias e teto, com erros na ordem das linhas. Grava substituindo a lista inteira, com a ficha travada (`_get_locked`), na transação da criação ou edição.
- **6.4. Contrato para a OP:** `ProductionShelfLife` (`frozen`, `slots`): `conservation_mode_id`, `name`, `temperature_range`, `hours`. `ProductionRecipe.shelf_lives: list[ProductionShelfLife]` (por posição; vazia = sem validade, decisão 56).
- **6.5. Uso dos modos:** `conservation_mode_usage(session, ctx, mode_id, proposed_max_hours)` conta as fichas da empresa com o modo e lista as que têm prazo acima de `proposed_max_hours`. O `main.py` a registra no `inventory` ao montar a aplicação; o `recipes` segue importando só o `inventory/public.py`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Prazo em horas, como a Inventory 16 D1; a saída usa o mesmo `ShelfLifeOut` |
| D2 | `shelf_lives` substitui a lista inteira, como `items` e `steps` |
| D3 | Ativar ou inativar não é edição: não exige validade (inativar uma ficha antiga precisa funcionar) |
| D4 | Modo inativo pode continuar numa ficha que já o tinha; só não entra em ficha nova ou linha nova |

## 8. Ajustes em outras specs

- Tech-spec 09: nota de revisão (`ProductionRecipe` ganha `shelf_lives`).


## 9. Critérios de aceite

- [x] Migração aplica e reverte; `alembic check` limpo.
- [x] Sub-receita nova sem `shelf_lives` recusada; prato final recusa o campo.
- [x] Edição de sub-receita antiga sem validade exige `shelf_lives`; status não exige.
- [x] Teto e modo inativo conferidos; ordem preservada.
- [x] `has_shelf_life` na lista; `shelf_lives` no detalhe e no contrato.
- [x] Inventory 16: contagem de fichas e recusa de teto funcionando com a consulta registrada.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_recipe_shelf_lives.py`**
1. Criar sub-receita com dois modos: ordem preservada; saída em dias e horas.
2. Sem `shelf_lives` → `422 SHELF_LIFE_REQUIRED`.
3. Lista vazia → `422 VALIDATION_ERROR`.
4. Prato final com `shelf_lives` → `422 VALIDATION_ERROR` (campo desconhecido).
5. Modo de outra empresa → `422 CONSERVATION_MODE_NOT_FOUND` no campo da linha.
6. Modo inativo numa ficha nova → `422 CONSERVATION_MODE_INACTIVE`.
7. Modo repetido → `422 DUPLICATE_CONSERVATION_MODE`.
8. Prazo acima do teto → `422 SHELF_LIFE_ABOVE_MAX` com a mensagem do teto.
9. Prazo de 366 dias → `422 VALIDATION_ERROR`.
10. Editar sub-receita antiga sem validade sem mandar `shelf_lives` → `422 SHELF_LIFE_REQUIRED`.
11. Editar sub-receita antiga mandando `shelf_lives`: `200`, lista gravada.
12. Editar sub-receita com validade sem mandar `shelf_lives`: lista intacta.
13. Trocar a lista inteira; mudar a ordem muda o padrão.
14. Modo que já estava na ficha e foi inativado continua aceito na edição (D4).
15. Inativar e reativar a sub-receita antiga sem validade: `200` (D3).
16. Cozinheiro não edita (`403`).
17. Lista: `has_shelf_life` `true`, `false` e `null` (prato final).
18. Detalhe: `shelf_lives` com nome, faixa, teto e `is_active` atuais do modo.
19. Consulta de uso: contagem por modo e fichas acima de um teto proposto.
20. Inventory 16 recusa teto abaixo de uma ficha real (integração com a consulta registrada).

**`test_recipes_public_contract.py`**
21. `get_production_recipes` traz `shelf_lives` na ordem.
22. Sub-receita sem validade volta com lista vazia.
