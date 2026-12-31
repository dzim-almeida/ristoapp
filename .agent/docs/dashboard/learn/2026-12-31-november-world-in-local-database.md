# O restaurante do exemplo vai ao banco local com um teste que confirma a transação

- **Data:** 2026-12-31
- **Módulo:** dashboard
- **Spec relacionada:** Dashboard 15 §7
- **Tipo:** ambiente

## Contexto
Verificar o Painel no navegador pede ciclos, vendas e compras coerentes; montar pela interface levaria horas. O `november_world.py` já faz isso, mas dentro de uma transação que o teste desfaz.

## Aprendizado
Um teste fora do repositório, com a fixture `november`, dá e-mail e senha aos usuários e chama `commit()` na sessão **e** na conexão do driver (`(await (await db_session.connection()).get_raw_connection()).driver_connection`). O erro de savepoint no fim é esperado: os dados já ficaram.

## Como aplicar
- Só num banco local próprio (`ristoapp_verify`), migrado com `alembic upgrade head`; nunca o de testes nem o de produção.
- O `conftest.py` ao lado precisa de `anyio_backend` com escopo de sessão.
- `switch_sales(monkeypatch, True)` liga as vendas. Um banco pode ter várias empresas: completo, sem vendas e com vendas faltando.
- Nesse mundo a posição 1 de cor é de outro grupo: Carnes sai azul, e não vermelha.
