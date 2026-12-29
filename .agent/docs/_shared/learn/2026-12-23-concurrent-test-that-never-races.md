# Teste de corrida que dispara tudo junto pode nunca ter a corrida

- **Data:** 2026-12-23
- **Módulo:** _shared
- **Spec relacionada:** Inventory 63
- **Tipo:** armadilha

## Contexto
O estresse da troca de unidade fazia 40 trocas com 20 a 30 pedidos paralelos cada. Passava, mas nenhum pedido chegava a encontrar o insumo já trocado: a troca espera a trava exclusiva, e os outros pedidos terminavam antes dela.

## Aprendizado
`asyncio.gather` com tudo ao mesmo tempo não garante sobreposição. Um lado que espera uma trava roda sempre depois, e o teste passa sem exercitar o caso que deveria provar.

## Como aplicar
- Distribua os pedidos no tempo em volta do evento: parte antes, parte durante, parte logo depois (`WRITES_AFTER` em `tests/test_unit_change_stress.py`).
- Conte e confira as recusas esperadas (`ITEM_REPLACED` > 0) e quantas vezes o evento caiu no meio dos pedidos. Zero recusas é falha do teste, não sucesso.
- Repita com a trava desligada: o teste tem de falhar.
