# Tech-spec 39 — CMV % e selo do prato para o Painel (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração e sem rota |
| Dependências | [Tech-spec 24](./SPEC-24-DISH-FINANCIALS-CONTRACT-TECH-SPEC.md) |
| Bloqueia     | [Dashboard 04](../../dashboard/completed/SPEC-04-DISHES-DASHBOARD.md) |
| Referência   | [Especificação do Painel](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.3 |

---

## 1. Objetivo

Com vendas, o custo e o preço de um prato são a média do que foi vendido no período, e não os da ficha de hoje. O Painel precisa do CMV % e do selo (Lucrativo, Equilibrado, Alerta) desses valores, com o arredondamento e os limites que a ficha já usa, sem copiá-los.

## 2. Escopo

**Dentro do escopo:** `dish_cmv` no `public.py`. **Fora do escopo:** mudar limites ou telas da ficha.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/costing.py` | alterar | `DishCmv` e `dish_cmv`, sobre `percent_of` e `health_of` |
| `backend/src/modules/recipes/public.py`, `README.md` | alterar | Exporta os dois nomes |
| `backend/tests/test_architecture.py` | alterar | `RECIPES_PUBLIC_API` |
| `.agent/rules/backend-architecture.md` | alterar | §4, contrato do `recipes` |
| `backend/tests/modules/recipes/test_dish_cmv.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota.

## 5. Tipos e função pública

```python
@dataclass(frozen=True, slots=True)
class DishCmv:
    percent: Decimal  # cost / price x 100, 1 place
    health: Health


def dish_cmv(cost: Decimal, price: Decimal) -> DishCmv:
    """The CMV % and the band of any cost and price, as the recipe screen gives them. Price above zero."""
```

## 6. Especificação técnica

Função pura. Preço zero ou negativo → `ValueError`: quem chama já separou o que não tem preço.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma função que devolve os dois | O selo é decidido sobre o percentual já arredondado (Tech-spec 02 D2). Separados, alguém poderia arredondar diferente |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Casos da §10 e `test_architecture.py` verdes (só estes; a suíte completa roda no fim do lote).

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 1 | Os cinco pratos do exemplo do Painel (21,50/61,90 · 38,00/97,90 · 27,40/78,90 · 11,20/39,00 · 8,10/34,00) | 34,7 · 38,8 · 34,7 · 28,7 · 23,8; Equilibrado, Alerta, Equilibrado, Equilibrado, Lucrativo |
| 2 | 27,9%, 28,0%, 35,0% e 35,1% | Lucrativo, Equilibrado, Equilibrado, Alerta |
| 3 | Custo e preço de uma ficha | Igual a `get_dish_financials` |
| 4 | Preço zero | `ValueError` |
