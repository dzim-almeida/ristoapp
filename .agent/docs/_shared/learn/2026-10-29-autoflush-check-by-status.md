# `CHECK` por status com autoflush: preencha as colunas de fechamento depois de qualquer leitura

- **Data:** 2026-10-29
- **Módulo:** _shared
- **Spec relacionada:** Production 02
- **Tipo:** armadilha

## Contexto
O cancelamento com perda preenchia `cancel_kind`, `loss_category` e `loss_cost` e depois lia as linhas da OP para gravar os valores lançados. O `CheckViolation` vinha de um `UPDATE` com `status` ainda `pending`.

## Aprendizado
Uma consulta na mesma sessão dispara o autoflush do que já mudou. Com um `CHECK` que amarra colunas ao status (`ck_production_orders_status_columns_consistent`), um objeto "meio fechado" vai para o banco e é recusado, mesmo que o código terminasse de preencher tudo logo depois.

## Como aplicar
Faça as leituras (e as gravações em outras tabelas que dependem delas) antes de mexer nas colunas amarradas ao status, e preencha essas colunas juntas, sem consulta no meio. Outra saída é `with session.no_autoflush:` em volta do trecho.
