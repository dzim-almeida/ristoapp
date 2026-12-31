# Sales 34 — Sugestão de item de revenda e ficha inativa (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Sales 32](./SPEC-32-FRONT-READ-REVENUE-SALES.md) **no ar**: o frontend anterior recusa `kind = "resale_item"` |
| Bloqueia     | [Sales 36](./SPEC-36-FRONT-PRODUCTS-CONSUMPTION-TABLES-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **252, 253**, 269; Vendas 26 e 28 |

> **Revisão 1 (2026-12-31), implementação.** (1) `active_final_dishes` virou `final_dishes(status)`, para ler também as inativas. (2) `ProductOut.inactive_recipe` tem padrão nulo. (3) O nome de uma ficha é único na empresa, ativa ou não: o caso 09 usa uma ficha inativa quase igual (0,81). (4) Sugestões medidas em 0,05 s de CPU (169 × 200 fichas × 50 itens, fora do repositório). (5) Só os testes de pareamento foram rodados; a suíte completa fica para o fim do grupo C.

---

## 1. Objetivo

"COCA COLA LATA" passa a receber a sugestão do item de revenda, e o produto de uma ficha inativa diz por que não tem sugestão.

## 2. Escopo

**Dentro do escopo:** sugestão entre fichas e itens de revenda; aceitar em lote; aviso de ficha inativa; trigramas calculados uma vez. **Fora do escopo:** sugerir insumo ainda não marcado como revenda; reativar a ficha por aqui; gravar o lote num comando só.

## 3. Arquivos afetados

| Arquivo (em `backend/`) | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/services/similarity.py` | alterar | `Candidate` e `best_match` no lugar de `suggest_recipe` |
| `src/modules/sales/services/pairing.py` | alterar | Leitura dos candidatos, sugestão, ficha inativa |
| `src/modules/sales/services/links.py` | alterar | `accept_suggestions` com item |
| `src/modules/sales/schemas/links.py` | alterar | §5 |
| `src/modules/sales/constants.py` | alterar | `RESALE_PAGES_MAX = 5` (500 itens) |
| `tests/modules/sales/test_sales_pairing_rules.py`, `test_sales_pairing_api.py` | alterar | §8 e §10 |

`suggest_recipe` só é usado por `pairing.py` e pelo teste. Leitura dos itens por `inventory.public.list_items` com `kind=RAW`, `status="active"`, `base_unit=UN`, `is_resale=True`, a mesma consulta de `options._items`. Fichas inativas por `recipes.public.list_recipes` com `recipe_type="final_dish"` e `status="inactive"`.

## 4. Contrato da API

`POST /links/resolve`, `/links/accept-suggestions`, `/links/ignore` e `/links/undo`: a mesma resposta, com os campos da §5. Nenhum erro novo: um item que deixou de ser revenda entre a leitura e o aceite responde `422 LINK_TARGET_INVALID`, e nada é gravado.

## 5. Schemas

```python
class SuggestionOut(BaseModel):
    kind: Literal["recipe", "resale_item", "ignore"]
    recipe: RecipeTargetOut | None
    item: ItemTargetOut | None  # only with "resale_item"
    ...


class ProductOut(BaseModel):
    ...
    # An inactive dish with this name: why there is no better suggestion (decision 253)
    inactive_recipe: RecipeTargetOut | None
```

## 6. Especificação técnica

### 6.1. Comparação

```python
@dataclass(frozen=True, slots=True)
class Candidate[T]:
    target: T
    name: str
    trigrams: frozenset[str]
    tie_key: tuple  # recipes before items; then the shorter code or name, then the id


def best_match[T](trigrams: frozenset[str], candidates: Sequence[Candidate[T]]) -> tuple[Candidate[T], Decimal] | None
```

A fórmula e o corte de 0,4 não mudam. Os trigramas de cada candidato são calculados uma vez por chamada: com itens e fichas inativas, a conta dobraria no caminho atual.

### 6.2. Ordem das sugestões

1. Marcador (R$ 0,01 ou nome entre parênteses): "Ignorar", como hoje.
2. O melhor entre fichas ativas e itens de revenda, pelo maior valor. **Empate: a ficha.**
3. Confiança: nome igual ou ≥ 0,8, alta; de 0,4 a 0,8, revisar. `reason` continua `SAME_NAME` ou `SIMILAR_NAME`.

### 6.3. Ficha inativa

Só para produto sem ligação e **sem sugestão de confiança alta**: se uma ficha inativa tem nome igual ou similaridade ≥ 0,8, vai em `inactive_recipe`. As fichas inativas só são lidas se algum produto chegar a esse ponto. O produto continua com a sugestão "revisar", se houver.

### 6.4. Aceitar

`accept_suggestions` liga `resale_item` com o `item_id` e `mark_as_resale=False`. Tudo ou nada, como hoje.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Empate vai para a ficha | A ficha pode conter o item de revenda; o contrário não acontece |
| D2 | Item não marcado não é sugerido | Marcar muda o cadastro do estoque: pede a escolha do admin (Vendas 28) |
| D3 | `inactive_recipe` separado da sugestão | Não é destino válido: ligar a ficha inativa é recusado (Vendas 12) |

## 8. Ajustes em outras specs e testes

Nota já aplicada na [Sales 03](./SPEC-03-PAIRING-SALES.md) e na decisão 26 do acordo de vendas. `test_sales_pairing_rules.py`: os casos de `suggest_recipe` passam a `best_match` com os mesmos números; o caso "COCA COLA LATA sem sugestão" continua valendo sem item de revenda.

## 9. Critérios de aceite

- [x] Toda sugestão de item aponta para insumo da própria empresa, ativo, em `un` e marcado como revenda.
- [x] 169 produtos × 200 fichas × 50 itens em até 0,5 s de CPU no ambiente de testes (hoje 0,5 s só com fichas).
- [x] Suíte inteira verde com `TEST_DB=local`. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | "COCA COLA LATA" com o item "Coca-Cola lata" de revenda | `resale_item`, confiança alta |
| 02 | Item igual, mas não marcado; inativo; em g | Sem sugestão |
| 03 | Ficha e item com o mesmo nome | Ficha |
| 04 | Item com similaridade maior que a ficha | Item |
| 05 | R$ 0,01 com nome igual ao de um item | "Ignorar" |
| 06 | "Aceitar todas" com ficha, item e "revisar" | Liga os dois primeiros; `applied=2` |
| 07 | Item desmarcado entre a leitura e o aceite (outra sessão) | `422 LINK_TARGET_INVALID`; nenhuma ligação gravada |
| 08 | Ficha inativa com nome igual, sem outra sugestão | `pending` com `inactive_recipe` |
| 09 | Ficha inativa igual e ficha ativa igual | Sugestão da ativa; `inactive_recipe` nulo |
| 10 | Produto já ligado | `inactive_recipe` nulo |
| 11 | Item e ficha inativa de outra empresa, com o mesmo nome | Nenhum aparece |
| 12 | Estoquista e cozinheiro | `403` |
| 13 | Contagem de consultas: todos com confiança alta | Nenhuma leitura de fichas inativas |
