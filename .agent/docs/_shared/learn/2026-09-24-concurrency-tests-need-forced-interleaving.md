# Testes de concorrência precisam forçar a sobreposição das requisições

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** SPEC-06 (auth), caso 16
- **Tipo:** armadilha

## Contexto
Duas requisições disparadas com `asyncio.gather` pelo `ASGITransport` passavam mesmo sem o `SELECT ... FOR UPDATE`. A primeira terminava e fazia commit antes de a segunda ler o token.

## Aprendizado
Um `gather` não garante que as transações se sobreponham. Além disso, a sessão de teste compartilhada (conexão única com rollback) nunca mostra lock entre requisições.

## Como aplicar
- Use sessões reais (fixture com `async_sessionmaker(db_engine)` e limpeza por `DELETE` direcionado) e um wrapper no repository com `await asyncio.sleep(...)` logo após a leitura crítica.
- Prove o teste: remova a proteção (lock, constraint) e confirme que ele falha.
