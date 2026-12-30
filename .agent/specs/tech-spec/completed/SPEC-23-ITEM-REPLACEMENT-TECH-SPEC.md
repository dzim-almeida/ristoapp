# Tech-spec 23 — Fichas na troca de unidade do insumo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) |
| Bloqueia     | [Inventory 63](../../inventory/completed/SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 32, 33 e 38 |

> **Revisão 1 (2026-12-23) — implementação:** (1) o desvio sai das **quantidades** (convertida exata × arredondada), não dos custos em R$ com 2 casas: numa linha de poucos centavos, o arredondamento do dinheiro mostraria um salto que não existe. O número é o mesmo da decisão D2. (2) O `updated_at` das fichas é um valor único por troca, para o banco gravar tudo num lote só: com 1.000 fichas, 65 consultas em vez de 1.064. (3) Os testes de custo e de importação que contam consultas passaram a incluir um insumo nunca comprado, porque só ele lê a cadeia de trocas.

> **Revisão de 2026-12-30, [Tech-spec 32](../SPEC-32-RECIPE-HISTORY-TECH-SPEC.md):** a troca de unidade grava, para cada ficha que usa o insumo, uma entrada `unit_change` no histórico, do insumo antigo para o novo.

---

## 1. Objetivo

Passar todas as fichas (ativas e inativas) que usam o insumo antigo para o novo, com a quantidade convertida, e montar a conferência que a pessoa vê antes de confirmar.

## 2. Escopo

**Dentro do escopo:** `plan` e `apply` das fichas; trava de vínculos nas escritas de ficha.
**Fora do escopo:** tela (Inventory 64); histórico de versões de ficha (não existe hoje).

## 3. Arquivos afetados

Em `backend/src/modules/recipes/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `services/item_replacement.py` | criar | O `ReplacementHandler` das fichas |
| `services/recipes.py`, `services/imports.py` | alterar | `hold_item_references` antes de `lock_company_recipes` (3 pontos: `_get_locked`, `stage_recipe`, importação) |
| `database/repository.py` | alterar | `lines_using_item` (linha e ficha, por nome) |
| `public.py`, `README.md` | alterar | Exporta o handler |
| `backend/src/main.py` | alterar | Registro |
| `backend/tests/modules/recipes/test_item_replacement_recipes.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota. `RecipeChange` (abaixo) é o que a Inventory 63 põe na prévia.

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class RecipeChange:
    recipe_id: uuid.UUID
    code: str                   # "FT-0012"
    name: str
    is_active: bool
    old_quantity: Decimal       # gross, as typed
    old_unit: Unit
    new_quantity: Decimal       # gross, new base unit
    new_unit: Unit
    old_line_cost: Decimal | None   # R$, 2 places
    new_line_cost: Decimal | None   # with the rounded quantity
    deviation_percent: Decimal | None  # new over old line cost, signed, 1 place
    is_zero: bool               # rounds to zero: the person has to correct it
```

## 6. Especificação técnica

### 6.1. Conversão da linha

- Bruta nova = `conversion.quantity(gross_base)`, na **unidade-base nova** (`un`, `g` ou `ml`). kg e L com 3 casas não guardariam 5 ml sem zeros à esquerda; g e ml são inteiros e un tem 3 casas.
- FC não muda. Líquida = `net_from_factor(bruta, FC)`, a mesma conta de `validate_lines`. Líquida que zeraria com bruta positiva recebe o menor passo da unidade.
- Bruta zero → `is_zero = true`; `new_line_cost` é nulo.

### 6.2. `plan`

- Fichas ordenadas por: `is_zero` primeiro, depois maior desvio em módulo, depois nome.
- Custos pelo custo médio do insumo: antigo × `gross_base` e novo × quantidade nova. O custo novo sai de `conversion.unit_cost`.
- `moved["recipes"]` = número de fichas.
- `fingerprint`: id da ficha, `updated_at` da ficha e quantidades da linha, em ordem de id.

### 6.3. `apply`

- `choices.recipe_quantities` traz a bruta corrigida de cada ficha que a pessoa mudou, na unidade-base nova. Ficha que não usa o insumo → `422 UNIT_CHANGE_RECIPE_INVALID`. Quantidade fora do passo da unidade ou ≤ 0 → `422 VALIDATION_ERROR` no caminho `recipes.{i}.quantity`.
- Ficha com `is_zero` sem correção → `409 UNIT_CHANGE_ZERO_QUANTITY`, com os nomes: "A quantidade ficou zerada em: {fichas}. Informe a quantidade nova."
- Atualiza a linha no lugar (`inventory_item_id`, `input_unit`, bruta, líquida, `gross_base`), mantém `position` e toca o `updated_at` da ficha.
- Uma ficha tem no máximo uma linha por insumo, e o novo acabou de nascer: não há conflito de unicidade.

### 6.4. Ficha aberta em outra tela

Quem salva depois da troca uma ficha carregada antes manda o insumo antigo, que está inativo e fora da ficha: `COMPOSITION_ITEM_INACTIVE`, como hoje. Nada a mudar.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Fichas inativas também passam | Reativada, ela voltaria com um insumo travado |
| D2 | O desvio compara o custo da linha | É o que muda para o dono: 7 g numa caixa de 5 kg viram 0,001 cx, ou 5 g |
| D3 | Unidade-base na linha nova | §6.1 |

## 8. Ajustes em outras specs

Nota de revisão na [Tech-spec 03](./SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md): a trava de vínculos vem antes da trava das fichas.

## 9. Critérios de aceite

- [x] O custo das fichas depois da troca é o de antes, salvo o desvio mostrado.
- [x] As 4 fichas do teste que hoje vão de R$ 25,90 para R$ 24.900,00 continuam em R$ 25,90 (com o desvio de arredondamento de cada linha).
- [x] `TEST_DB=local uv run pytest tests/modules/recipes` verde.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 1 | 1 kg em 10 kg = 50 un | 5 un; custo igual; desvio 0,0 |
| 2 | 7 g em caixa de 5 kg | 0,001 un; desvio −28,6 |
| 3 | 3 g em caixa de 5 kg | 0,001 un; desvio +66,7 |
| 4 | 1 g em caixa de 5 kg | `is_zero`; `apply` sem correção recusa e nomeia a ficha |
| 5 | Correção da pessoa | Grava a corrigida; líquida pelo FC |
| 6 | FC 1,25 | FC mantido; líquida ≤ bruta e maior que zero |
| 7 | L → kg | Linha em `g`, inteira |
| 8 | Ficha inativa e sub-receita | Convertidas |
| 9 | Correção de ficha que não usa o insumo, e de outra empresa | `UNIT_CHANGE_RECIPE_INVALID` |
| 10 | Ficha de outra empresa | Fora do plano; não muda |
| 11 | Ficha editada entre dois planos | `fingerprint` diferente |
| 12 | Criar, editar, mudar situação e importar ficha | Pegam a trava compartilhada antes de ler insumo |
| 13 | Insumo sem custo | Custos e desvio nulos; quantidade convertida |
