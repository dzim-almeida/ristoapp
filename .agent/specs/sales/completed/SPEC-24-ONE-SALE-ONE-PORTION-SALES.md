# Sales 24 — Uma venda é uma porção (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-27) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Tech-spec 24](../../tech-spec/completed/SPEC-24-DISH-FINANCIALS-CONTRACT-TECH-SPEC.md), [Sales 23](./SPEC-23-DISH-COST-ON-SALE-SALES.md) |
| Bloqueia     | Comparação com vendas no Painel e na Contagem, quando for religada |
| Referência   | Decisão do usuário em 2026-12-27 ("Corrija o erro e aprovo o lote 1", contando cada venda como uma porção); [acordo](../../../docs/sales/ACORDO.md) decisão 11 (revista aqui) |

---

## 1. Objetivo

O consumo esperado de um prato vendido passa a ser o de **uma porção**, como a ficha calcula custo e preço. Hoje a conta usa a receita inteira: num prato importado com 4 porções, vender 1 espera os insumos das 4.

## 2. Escopo

**Dentro do escopo:** a conta do consumo esperado, na conferência e na confirmação; `portions` no contrato do `recipes`.
**Fora do escopo:** recalcular lançamentos gravados (sem migração de dados); revenda (1 vendido = 1 unidade, não muda); a OP, que segue dividindo pelo rendimento; religar a comparação com vendas.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/services/production_recipes.py` | alterar | `ProductionRecipe.portions` |
| `backend/src/modules/sales/services/planning.py` | alterar | `_requirements` divide por `portions` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `recipes` |
| `backend/tests/modules/recipes/test_recipes_public_contract.py` | alterar | §10, casos 1 e 2 |
| `backend/tests/modules/sales/conftest.py` | alterar | Descrição da "Pizza antiga" |
| `backend/tests/modules/sales/test_sales_review_plan.py` | alterar | Caso 04 da Sales 05, com o valor novo (§6.3) |
| `backend/tests/modules/sales/test_sales_portions.py` | criar | §10, casos 3 a 9 |

Conferido no código:

- `ProductionRecipe` só é construído em `get_production_recipes`, com argumentos nomeados, e ninguém compara o objeto inteiro. Quem o lê: `sales` (`pairing`, `links`, `planning`) e `production` (`opening`, `closing`). O campo novo não muda nada para eles.
- `_requirements` é o **único** ponto que calcula consumo por venda. A conferência e a confirmação passam pelo mesmo `build_plan`. O `get_expected_consumption` e o `get_sales_period`, lidos pela Contagem, somam o que foi gravado. O frontend não calcula consumo.

## 4. Contrato da API

Nenhuma rota nem campo muda. Mudam os valores de `requested` e `total_value` dos pratos cujo `portions` ou `yield_base` não é 1.

## 5. Schemas

```python
portions: int  # what the recipe serves: portions of a dish, doses of a sub-recipe
```

## 6. Especificação técnica

### 6.1. A conta

`vendido × gross_base ÷ portions`, por linha da ficha, sem arredondar; o arredondamento continua único, por insumo, em `expected_lines`. É a divisão do `cost_per_portion` da ficha.

### 6.2. O rendimento do prato sai da conta

O `yield_base` de um prato é só registro e não entra em nenhum custo da ficha (Tech-spec 13, revisão 1). Dividir por ele fazia o consumo discordar do custo. Agora ele é ignorado, seja qual for o valor.

| Prato | Vender 1 esperava | Vender 1 espera | Ficha |
|-------|-------------------|-----------------|-------|
| 1 porção, rendimento 1 (o comum) | 1 receita | 1 receita | 1 receita |
| 4 porções, rendimento 1 (importado) | 1 receita | 1/4 | 1/4 |
| 1 porção, rendimento 2 (antigo) | 1/2 receita | 1 receita | 1 receita |
| 4 porções, rendimento 2 (antigo) | 1/2 receita | 1/4 | 1/4 |

### 6.3. Teste existente com valor novo

`test_sales_review_plan.py`, caso 04: 3 × "Pizza antiga" (Farinha 600 g, rendimento 2, 1 porção) passa de **900 g para 1800 g**. O valor antigo contava meia receita por venda, enquanto a ficha cobra os 600 g inteiros em cada pizza.

### 6.4. Lançamentos gravados

Ficam como estão: o consumo gravado é o da conta da época. Quem quiser a conta nova num lançamento antigo cancela e lança de novo. Numa janela que mistura os dois, o esperado soma contas diferentes, só para pratos com `portions` ou `yield_base` diferente de 1.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma venda é uma porção (usuário, 2026-12-27) | É como a ficha conta custo e preço |
| D2 | `yield_base` do prato fora da conta | Com ele, o consumo não fecha com o custo da ficha |
| D3 | Sem recálculo nem migração de dados | O lançamento guarda a ficha do dia (decisão 60) |

## 8. Ajustes em outras specs

Notas de revisão na [Sales 05](./SPEC-05-REVIEW-SALES.md), na [Tech-spec 13](../../tech-spec/completed/SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md), na [Tech-spec 24](../../tech-spec/completed/SPEC-24-DISH-FINANCIALS-CONTRACT-TECH-SPEC.md) (§2 e §6.3) e na [Sales 23](./SPEC-23-DISH-COST-ON-SALE-SALES.md) (§2), e na decisão 11 do acordo.

## 9. Critérios de aceite

- [x] Para um prato só com insumos comprados, o valor esperado de 1 vendido é igual ao custo de uma porção da ficha, com qualquer `portions` e `yield_base`, fora o arredondamento (o estoque arredonda em g ou ml; a ficha, em centavos) (caso 4).
- [x] Conferência e confirmação dão o mesmo número (caso 5).
- [x] Prato de 1 porção e rendimento 1, e revenda: valores iguais aos de antes (casos existentes da Sales 05 e 06 verdes sem mudança, fora o do §6.3).
- [x] Lançamento já gravado não muda (caso 8).
- [ ] `TEST_DB=local uv run pytest` verde. Pendente: roda uma vez, no fim do lote.

## 10. Casos de teste

`test_recipes_public_contract.py`:

| # | Caso | Esperado |
|---|------|----------|
| 1 | Sub-receita de 10 doses | `portions` 10 |
| 2 | Prato de 4 porções | `portions` 4 |

`test_sales_portions.py`:

| # | Caso | Esperado |
|---|------|----------|
| 3 | 1 vendido de cada linha da tabela do §6.2, com 1200 g de Farinha | 1200, 300, 1200 e 300 g |
| 4 | Os mesmos pratos | `total_value` igual ao `unit_cost` de `get_dish_financials` e ao custo gravado no produto |
| 5 | 3 vendidos do prato de 4 porções: conferência e confirmação | Os dois com 900 g e o mesmo valor |
| 6 | 3 porções, 100 g, 1 vendido; depois 3 vendidos | 33 g e 100 g: arredonda uma vez |
| 7 | Prato de 4 porções com preparo na composição | O preparo também dividido por 4, sem descer aos insumos |
| 8 | Lançamento confirmado; depois `portions` da ficha muda | Linhas gravadas iguais, no detalhe e no esperado da Contagem |
| 9 | Prato de 4 porções e revenda no mesmo lançamento | Revenda: 1 vendido = 1 unidade |
