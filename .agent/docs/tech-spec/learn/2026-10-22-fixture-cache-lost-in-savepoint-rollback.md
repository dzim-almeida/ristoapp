# Fixture com cache perde o objeto criado dentro de um savepoint recusado

- **Data:** 2026-10-22
- **Módulo:** tech-spec
- **Spec relacionada:** Tech-spec 02 (caso 36)
- **Tipo:** armadilha

## Contexto
O `make_recipe` (conftest do `recipes`) cria a categoria de ficha na primeira chamada e guarda no cache da fixture. Um teste chamou primeiro o `make_recipe` dentro de `pytest.raises(IntegrityError)` + `begin_nested()`, e as chamadas seguintes falharam com FK de `category_id` inexistente.

## Aprendizado
O rollback do savepoint desfaz tudo o que a chamada criou, inclusive a categoria, mas o objeto continua no cache da fixture, apontando para uma linha que não existe mais. O erro aparece na chamada **seguinte**, longe da causa.

## Como aplicar
Num teste que espera a recusa de uma fábrica com cache (`make_recipe`), faça antes uma chamada que passa (ou crie a categoria fora do savepoint) e deixe a chamada recusada por último.
