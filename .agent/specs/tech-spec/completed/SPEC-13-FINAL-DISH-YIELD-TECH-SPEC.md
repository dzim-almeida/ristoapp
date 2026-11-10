# Tech-spec 13 — Rendimento do prato final (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Tech-spec 01–04, Tech-spec 09 (concluídas) |
| Bloqueia     | Tech-spec 14 |
| Referência   | [acordo da revisão](../../../docs/production/revisao/ACORDO.md) decisões R7 e P3 · [PDF](../../../docs/production/revisao/ESTOQUE_onlinenotepad.io.pdf) seção "Fichas técnicas · detalhes · 1" |

> **Pendente antes de implementar (P3b):** o que fazer com pratos **já cadastrados** com rendimento diferente de 1 prato. Essa escolha muda o custo unitário desses pratos. A spec não altera dados existentes até o usuário responder (§7, decisão 4).

> **Revisão 1 (2026-11-10) — implementação:** lendo o código, o rendimento do prato final **não entra em nenhum custo** (o custo divide pelas porções); é só um registro. Por isso: (1) a recusa é do serviço, com o código `FINAL_DISH_YIELD_FIXED` e o campo (`yield_quantity` ou `yield_unit`), no `POST` e no `PATCH` (a rota de edição é `PATCH`, não `PUT`); no schema os dois campos só ganharam o padrão 1 `un`. (2) `listing.py` não mudou. (3) **P3b respondida (manter com aviso):** prato salvo antes da regra continua com o rendimento antigo até alguém enviar um novo; o aviso é da tela (Tech-spec 14) e diz que o valor antigo é só registro, porque ele não muda o custo (o texto proposto ao usuário dizia o contrário e foi corrigido). (4) As "Nº de porções" do prato não mudaram. Testes em `tests/modules/recipes/test_recipes_final_dish_yield.py` (7 casos); o `pizza_body` das fixtures deixou de enviar rendimento.

## 1. Objetivo

Prato final não tem rendimento: ele é único. O rendimento esperado de um prato final é sempre **1 prato**. A ficha deixa de pedir quantidade e unidade de rendimento para o prato final e grava o rendimento fixo, o que simplifica a tela (Tech-spec 14) e impede o cálculo de custo por "rendimento" que não existe (R7).

## 2. Escopo

**Dentro do escopo**
- Ficha `final_dish` grava `yield_quantity = 1` e `yield_unit = 'un'` (`yield_base = 1`).
- Entrada: `yield_quantity` e `yield_unit` de prato final são aceitos só com os valores fixos; outro valor é recusado com erro de validação.
- Leitura: o detalhe e a listagem de prato final mostram o rendimento como 1 prato.
- Custo: o custo por prato é o custo dos ingredientes da ficha, sem divisão por rendimento (rendimento 1).

**Fora do escopo**
- Migração de dados de pratos existentes (depende de P3b, §7 decisão 4).
- Rendimento de sub-receita: não muda (continua em kg, l ou un).
- Telas: Tech-spec 14.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/schemas/recipes.py` | alterar | `CreateFinalDishRequest` e `UpdateRecipeRequest`: validam `yield_quantity == 1` e `yield_unit == 'un'` para `final_dish`; `FINAL_DISH_ONLY` continua |
| `backend/src/modules/recipes/services/recipes.py` | alterar | Criação e atualização de `final_dish` gravam `yield_quantity=1`, `yield_unit='un'`, `yield_base=1` |
| `backend/src/modules/recipes/services/listing.py` | alterar | Listagem de prato final expõe a unidade `un` |
| `backend/src/modules/recipes/errors.py` | alterar | Novo erro `final_dish_yield_fixed` |
| `backend/src/modules/recipes/constants.py` | alterar | Constantes `FINAL_DISH_YIELD_QUANTITY = 1` e `FINAL_DISH_YIELD_UNIT = "un"` |
| `backend/tests/modules/recipes/` | alterar/criar | Casos de §10 |

Não há migração: as colunas existem e continuam `NOT NULL`. O `CheckConstraint` `yield_positive` continua válido (1 > 0).

## 4. Contrato da API

Rotas existentes (`POST /api/v1/recipes`, `PATCH /api/v1/recipes/{recipe_id}`). Sem rota nova.

Para `recipe_type = "final_dish"`:

| Campo | Entrada aceita | Erro |
|-------|----------------|------|
| `yield_quantity` | omitido ou `1` | `422` `final_dish_yield_fixed` se outro valor |
| `yield_unit` | omitido ou `"un"` | `422` `final_dish_yield_fixed` se outro valor |

Mensagem de erro (pt-BR, exibida ao usuário): "Prato final rende sempre 1 prato." Código e campos do erro em inglês (`AGENT.md` §7).

Para `sub_recipe`: sem mudança.

## 5. Schemas

```python
# English identifiers and comments; the message shown is pt-BR (AGENT.md §7)
FINAL_DISH_YIELD_QUANTITY = Decimal(1)
FINAL_DISH_YIELD_UNIT = "un"
```

`CreateFinalDishRequest.yield_quantity` e `yield_unit` ficam opcionais com default `1` e `"un"`. Validador `model_validator(mode="after")` recusa outro valor.

## 6. Especificação técnica

### 6.1. Criação e atualização

No `services/recipes.py`, quando `recipe_type == "final_dish"`, o rendimento é gravado com as constantes da §5, não com o valor recebido (que já foi validado como igual). `yield_base = 1`.

### 6.2. Custo

O custo de um prato final é o somatório dos ingredientes da ficha. `services/costing.py` já trata rendimento de sub-receita; para prato final, o rendimento é 1 e o caminho não muda. Conferir com teste (§10, caso 6).

### 6.3. Leitura

`listing.py` e o detalhe devolvem `yield_unit = "un"` e `yield_quantity = "1"` para prato final, sem campo de rendimento editável na resposta de edição.

## 7. Decisões desta spec

1. Rendimento de prato final é fixo em 1 prato (R7, P3). Motivo: "pratos são únicos" (PDF).
2. Valor fixo é validado no schema (resposta 422), não silenciosamente trocado. Motivo: quem enviar outro valor precisa saber que foi recusado.
3. Não há migração de dados (colunas continuam). Motivo: a coluna não é removida, e o schema não muda o tipo.
4. **Pendente (P3b):** pratos já cadastrados com rendimento ≠ 1. Opções: (a) **não alterar**, e o custo continua dividido pelo rendimento antigo até o prato ser editado; (b) normalizar para 1 e recalcular custo (muda o custo exibido). Recomendação: (a), com aviso no detalhe do prato. **Sem resposta, a spec não é implementada.**

## 8. Ajustes em outras specs

- Tech-spec 14 consome o contrato de §4 (campo de rendimento some para prato final).
- Tech-spec 09 (`recipes/public.py`, ficha para a OP): confirmar que o rendimento usado pela produção continua correto para prato final. Se a OP usa prato final, o `yield_base = 1` precisa cair na conta da OP; teste de regressão em §10.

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
