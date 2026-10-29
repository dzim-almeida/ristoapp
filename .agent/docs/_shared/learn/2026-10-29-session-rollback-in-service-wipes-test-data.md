# Desfazer parte de um caso de uso com `begin_nested`, nunca com `session.rollback()`

- **Data:** 2026-10-29
- **Módulo:** _shared
- **Spec relacionada:** Production 01
- **Tipo:** armadilha

## Contexto
A abertura de OP precisava devolver o número do contador quando a reserva era recusada. Com `await session.rollback()` antes de levantar o erro, o teste "a próxima abertura recebe 001" falhava com `404 RECIPE_NOT_FOUND` na segunda chamada.

## Aprendizado
A sessão dos testes (`db_session`) usa `join_transaction_mode="create_savepoint"`: o `rollback()` do serviço desfaz o savepoint inteiro da sessão, inclusive as fixtures gravadas antes da requisição. Em produção ele desfaz a transação toda. Nos dois casos, desfaz mais do que o caso de uso escreveu.

## Como aplicar
Para desfazer só um trecho (contador, reserva, linha do livro), envolva o trecho em `async with session.begin_nested():` e deixe a exceção sair do bloco; trate-a fora dele. Não chame `session.rollback()` dentro de um serviço.
