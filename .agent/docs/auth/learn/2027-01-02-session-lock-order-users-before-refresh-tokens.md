# Sessões: travar `users` antes de `refresh_tokens`

- **Data:** 2027-01-02
- **Módulo:** auth
- **Spec relacionada:** Auth 24
- **Tipo:** armadilha

## Contexto
Um `refresh` em andamento no momento em que as sessões eram encerradas deixava um token válido ou causava deadlock (`500` na ação do admin). Os testes com a conexão única de `db_session` não viam nada.

## Aprendizado
Em `READ COMMITTED`, o `DELETE` (ou `UPDATE`) só enxerga as linhas que existiam quando começou: o token inserido pela rotação escapa. E quem trava o token e depois insere outro pede `KEY SHARE` em `users` (FK), o que fecha ciclo com quem travou o usuário e quer apagar o token. A ordem única resolve os dois: **`users` antes de `refresh_tokens`**.

## Como aplicar
- Caminho novo que abre, renova ou encerra sessão: `repository.lock_user` antes de tocar nos tokens (ou um `FOR UPDATE` já feito no usuário).
- `FOR NO KEY UPDATE` (`with_for_update(key_share=True)`), para não bloquear inserções com FK para `users`.
- Depois da trava, releia o token (`populate_existing`) e decida só pela segunda leitura.
- Teste com sessões reais, pausando um pedido dentro da transação e exigindo que o outro **espere** (`test_session_locks.py`).
