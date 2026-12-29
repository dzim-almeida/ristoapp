# Script que chama serviços que commitam: o `rollback` expira os objetos e apaga a fixture não commitada

- **Data:** 2026-12-29
- **Módulo:** _shared
- **Spec relacionada:** nenhuma (script `scripts/sheet_correction.py`)
- **Tipo:** armadilha

## Contexto
O script de correção por planilha lê o banco, chama serviços que commitam sozinhos e faz `session.rollback()` depois de cada leitura e de cada passo recusado.

## Aprendizado
- `rollback()` expira todo objeto do ORM, mesmo com `expire_on_commit=False`. Ler `item.id` ou `item.name` depois dispara um carregamento e, na sessão async, `MissingGreenlet`.
- Na `db_session` dos testes (`join_transaction_mode="create_savepoint"`), o `rollback()` do código volta ao savepoint e apaga o que a fixture só fez `flush`.

## Como aplicar
Guarde o que vai usar depois de um `rollback` em valores simples (ids, nomes, `Decimal`). Nos testes, faça `await db_session.commit()` no fim do cenário e guarde ids, não os objetos das fixtures.
