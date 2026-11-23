# As listagens públicas de fichas e insumos têm limites que o `sales` precisa cobrir

- **Data:** 2026-11-19
- **Módulo:** sales
- **Spec relacionada:** Sales 04 (achado na revisão de código do backend)
- **Tipo:** armadilha

## Contexto
O registro manual e a marcação de revenda reaproveitam `recipes.public.list_recipes` e `inventory.public.list_items`. Os testes passaram; a revisão de código achou dois defeitos.

## Aprendizado
- O `search` de `list_recipes` casa nome da ficha, nome da categoria e ingrediente, **nunca o código** (`recipes/database/repository.py`, `list_recipes`). Filtrar o resultado por código depois não adianta: a ficha buscada pelo código nem chega.
- `list_items` é paginada (`page_size` até 100) e busca por "contém": achar um insumo pelo próprio nome na primeira página falha quando mais de 100 nomes parecidos vêm antes dele na ordem alfabética.

## Como aplicar
Busca por código de ficha: leia também sem `search` (com teto de páginas) e filtre localmente (`services/options.py`, `_recipes`). Procurar um item específico numa listagem: percorra as páginas até o id, ou use uma leitura por id (`get_stock_items`, `get_production_recipes`) quando os campos bastarem.
