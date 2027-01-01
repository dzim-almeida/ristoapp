# Tech-spec 13 — Rendimento do prato final (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Tech-spec 01–04, Tech-spec 09 (concluídas) |
| Bloqueia     | Tech-spec 14 |
| Referência   | [acordo da revisão](../../../docs/production/ACORDO-REVISAO.md) decisões R7 e P3 · PDF `ESTOQUE_onlinenotepad.io.pdf` (removido do repositório) seção "Fichas técnicas · detalhes · 1" |

> **Pendente antes de implementar (P3b):** o que fazer com pratos **já cadastrados** com rendimento diferente de 1 prato. Essa escolha muda o custo unitário desses pratos. A spec não altera dados existentes até o usuário responder (§7, decisão 4).

> **Revisão 2 (2026-12-27), [Sales 24](../../sales/completed/SPEC-24-ONE-SALE-ONE-PORTION-SALES.md):** o rendimento antigo de um prato também sai do consumo esperado das vendas, que ainda dividia por ele. Agora ele não entra em nenhuma conta.
>
> **Revisão 1 (2026-11-10), implementação:** o rendimento do prato final **não entra em nenhum custo** (o custo divide pelas porções); é só um registro. Por isso: (1) a recusa é do serviço, com o código `FINAL_DISH_YIELD_FIXED` e o campo (`yield_quantity` ou `yield_unit`), no `POST` e no `PATCH` (a edição é `PATCH`, não `PUT`); no schema os dois campos só ganharam o padrão 1 `un`. (2) `listing.py` não mudou. (3) **P3b respondida (manter com aviso):** prato salvo antes da regra mantém o rendimento antigo até alguém enviar um novo; o aviso é da tela (Tech-spec 14) e diz que o valor antigo é só registro, porque não muda o custo (o texto proposto ao usuário dizia o contrário e foi corrigido). (4) "Nº de porções" do prato não mudou. Testes em `tests/modules/recipes/test_recipes_final_dish_yield.py` (7 casos); o `pizza_body` das fixtures deixou de enviar rendimento.

## 1. Objetivo

Prato final não tem rendimento: ele é único; o esperado é sempre **1 prato**. A ficha deixa de pedir quantidade e unidade de rendimento para o prato final e grava o rendimento fixo, o que simplifica a tela (Tech-spec 14) e impede o cálculo de custo por "rendimento" que não existe (R7).

## 2. Escopo

**Dentro:** ficha `final_dish` grava `yield_quantity = 1` e `yield_unit = 'un'` (`yield_base = 1`); entrada de `yield_quantity` e `yield_unit` só com os valores fixos (outro valor recusado com erro de validação); leitura (detalhe e listagem) mostra o rendimento como 1 prato; o custo por prato é o custo dos ingredientes da ficha, sem divisão por rendimento (rendimento 1).

**Fora:** migração de dados de pratos existentes (depende de P3b, §7 decisão 4); rendimento de sub-receita (continua em kg, l ou un); telas (Tech-spec 14).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/schemas/recipes.py` | alterar | `CreateFinalDishRequest` e `UpdateRecipeRequest`: validam `yield_quantity == 1` e `yield_unit == 'un'` para `final_dish`; `FINAL_DISH_ONLY` continua |
| `backend/src/modules/recipes/services/recipes.py` | alterar | Criação e atualização de `final_dish` gravam `yield_quantity=1`, `yield_unit='un'`, `yield_base=1` |
| `backend/src/modules/recipes/services/listing.py` | alterar | Listagem de prato final expõe a unidade `un` |
| `backend/src/modules/recipes/errors.py` | alterar | Novo erro `final_dish_yield_fixed` |
| `backend/src/modules/recipes/constants.py` | alterar | `FINAL_DISH_YIELD_QUANTITY = 1` e `FINAL_DISH_YIELD_UNIT = "un"` |
| `backend/tests/modules/recipes/` | alterar/criar | Casos de §10 |

Sem migração: as colunas existem e continuam `NOT NULL`; o `CheckConstraint` `yield_positive` segue válido (1 > 0).

## 4. Contrato da API

Rotas existentes (`POST /api/v1/recipes`, `PATCH /api/v1/recipes/{recipe_id}`); sem rota nova. Para `recipe_type = "final_dish"`:

| Campo | Entrada aceita | Erro |
|-------|----------------|------|
| `yield_quantity` | omitido ou `1` | `422` `final_dish_yield_fixed` se outro valor |
| `yield_unit` | omitido ou `"un"` | `422` `final_dish_yield_fixed` se outro valor |

Mensagem (pt-BR, ao usuário): "Prato final rende sempre 1 prato." Código e campos do erro em inglês (`AGENT.md` §7). Para `sub_recipe`: sem mudança.

## 5. Schemas

`FINAL_DISH_YIELD_QUANTITY = Decimal(1)` e `FINAL_DISH_YIELD_UNIT = "un"` (identificadores e comentários em inglês). `CreateFinalDishRequest.yield_quantity` e `yield_unit` ficam opcionais com default `1` e `"un"`; `model_validator(mode="after")` recusa outro valor.

## 6. Especificação técnica

- **6.1. Criação e atualização:** em `services/recipes.py`, com `recipe_type == "final_dish"`, o rendimento é gravado com as constantes da §5, não com o valor recebido (já validado como igual); `yield_base = 1`.
- **6.2. Custo:** o custo de um prato final é o somatório dos ingredientes da ficha. `services/costing.py` já trata rendimento de sub-receita; para prato final o rendimento é 1 e o caminho não muda (conferir com o caso 6 da §10).
- **6.3. Leitura:** `listing.py` e o detalhe devolvem `yield_unit = "un"` e `yield_quantity = "1"` para prato final, sem campo de rendimento editável na resposta de edição.

## 7. Decisões desta spec

1. Rendimento de prato final é fixo em 1 prato (R7, P3): "pratos são únicos" (PDF).
2. Valor fixo validado no schema (resposta 422), não trocado em silêncio: quem enviar outro valor precisa saber que foi recusado.
3. Sem migração de dados (a coluna não é removida e o tipo não muda).
4. **Pendente (P3b):** pratos já cadastrados com rendimento ≠ 1. Opções: (a) **não alterar** (o custo continua dividido pelo rendimento antigo até o prato ser editado); (b) normalizar para 1 e recalcular custo (muda o custo exibido). Recomendação: (a), com aviso no detalhe do prato. **Sem resposta, a spec não é implementada.**

## 8. Ajustes em outras specs

- Tech-spec 14 consome o contrato da §4 (o campo de rendimento some para prato final).
- Tech-spec 09 (`recipes/public.py`, ficha para a OP): confirmar que o rendimento usado pela produção continua correto para prato final; se a OP usa prato final, `yield_base = 1` precisa cair na conta da OP (teste de regressão na §10).


## 9. Critérios de aceite

- [ ] Criar prato final sem rendimento grava `yield_quantity = 1` e `yield_unit = "un"`.
- [ ] Criar prato final com `yield_quantity = 2` retorna 422 `final_dish_yield_fixed`.
- [ ] Atualizar prato final com `yield_unit = "kg"` retorna 422.
- [ ] Sub-receita continua aceitando kg, l e un.
- [ ] Custo do prato final não muda com a regra nova para pratos já com rendimento 1.
- [ ] Testes de §10 passam; `uv run pytest` do módulo `recipes` e `production` limpo ao fim da rodada.

## 10. Casos de teste

`tests/modules/recipes/test_final_dish_yield.py`
1. Criar prato final sem rendimento: `yield_quantity == 1`, `yield_unit == "un"`.
2. Criar prato final com `yield_quantity = 2`: 422, código `final_dish_yield_fixed`.
3. Criar prato final com `yield_unit = "kg"`: 422.
4. Atualizar prato final com rendimento fixo: 200, valores de criação.
5. Atualizar prato final com rendimento ≠ 1: 422, nada gravado (conferir linha no banco).
6. Custo de prato final com 3 ingredientes: soma sem divisão.
7. Sub-receita aceita `kg`, `l` e `un` (regressão).
8. Isolamento: prato de outra empresa não é alterado (`company_id`).

**Testes existentes a revisar:** fixtures de prato final em `tests/` que usam rendimento diferente de 1 (grep `final_dish` e `yield_quantity`). Ajustar só o que a regra nova quebra, e registrar cada um na nota de revisão.

> **Revisão (2026-12-30) — [Tech-spec 28](./SPEC-28-SINGLE-DISH-CONVERSION-TECH-SPEC.md):** o rendimento antigo do prato não muda o custo, mas **divide o consumo esperado das vendas** (`sales/services/planning.py` divide por `yield_base`). Ele não é só um registro. Um prato com mais de 1 porção passa a 1 `un` quando é convertido para ficha de 1 prato.
