# O histórico precisa da unidade base da época, e a ordem dentro de uma transação não é confiável

- **Data:** 2026-10-08
- **Módulo:** inventory
- **Spec relacionada:** Inventory 08 (histórico), achado na verificação ponta a ponta
- **Tipo:** armadilha

## Contexto
Depois de trocar a base de um insumo de g para un, o histórico mostrou "Embalagem Saco cadastrada · Contém 5.000 un" para uma embalagem cadastrada em gramas. O `factor` e o `min_stock`/`max_stock` da auditoria ficam na base de quando foram gravados, e a tela formatava todos com a base atual do insumo.

## Aprendizado
- A base de cada entrada é a do momento dela. Uma entrada **mais antiga** que uma troca de base usa o `changes.base_unit.from` dessa troca. A própria entrada da troca já traz `from` e `to`.
- Percorrer a lista em ordem não resolve: `GET /items/{id}/history` ordena por `created_at desc, id desc`, e todas as entradas de uma transação têm o mesmo `created_at` (`now()` é o início da transação). O desempate por `id` (UUID aleatório) mistura as embalagens novas, as excluídas e a própria troca.
- Comparar pelo tempo funciona: estritamente mais antiga que a troca → base antiga; mesmo instante → base nova (as embalagens criadas na troca já estão nela, e as excluídas ou inativadas não mostram quantidade).

## Como aplicar
Use `historyBaseUnits(entries, currentBase)` (`features/inventory/history.ts`) antes de `describeHistoryEntry`. A regra só enxerga a página na tela; se o histórico precisar ser exato entre páginas, o backend deve gravar a base no `changes` de cada entrada com quantidade.
