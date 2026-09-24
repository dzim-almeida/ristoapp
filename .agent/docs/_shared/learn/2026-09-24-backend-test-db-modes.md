# Testes do backend: Neon por padrão, `TEST_DB=local` para ciclos rápidos

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** SPEC-01 (auth), Revisão 5
- **Tipo:** padrão validado

## Contexto
O usuário quis manter a branch efêmera do Neon nos testes e também poder rodar localmente. O `conftest.py` fixa todas as variáveis do `Settings` antes de importar `src`, e o `backend/.env` nunca é lido pelos testes.

## Aprendizado
- `uv run pytest` usa o Neon (precisa do `.env.test` e de internet, cerca de 10 s a mais). `TEST_DB=local` usa o banco `ristoapp_test` do compose, criado sozinho se não existir.
- Se a 5432 estiver ocupada (ex.: banco de um worktree de eval), suba com `DB_PORT=5433 docker compose up -d db` e rode com `TEST_DATABASE_URL=postgresql+psycopg://ristoapp:ristoapp_dev_password@localhost:5433/ristoapp_test`.
- O `anyio_backend` precisa ser `scope="session"`: a engine async de teste é de sessão, e o anyio exige que o backend tenha escopo igual ou maior.

## Como aplicar
Nos ciclos de TDD, use `TEST_DB=local`. Ao concluir cada spec, rode a suíte completa sem `TEST_DB` (modo Neon).
