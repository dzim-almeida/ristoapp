# Sessão na nuvem sem Docker: usar o Postgres 16 do sistema como banco local

- **Data:** 2026-10-22
- **Módulo:** _shared
- **Spec relacionada:** Inventory 11
- **Tipo:** ambiente

## Contexto
Na sessão do agente na nuvem não há Docker. A suíte com `TEST_DB=local` e a validação de migração (`upgrade` → `downgrade -1` → `upgrade`) precisam de um Postgres em `localhost:5432`.

## Aprendizado
O container traz um cluster Postgres 16 do sistema, parado. Ligado e com o mesmo usuário do `docker-compose.yml`, ele substitui o serviço `db`:
- `pg_ctlcluster 16 main start`;
- como `postgres`, criar o papel `ristoapp` (com `SUPERUSER`, como na imagem do compose) e a senha do `docker-compose.yml`; criar os bancos `ristoapp_test` (suíte) e um banco só para o Alembic (ex.: `ristoapp_dev`).
- O Alembic lê o `backend/.env`, que aponta para o Neon ([aprendizado](./2026-10-08-host-alembic-uses-neon.md)). Exporte `DATABASE_URL` e `DATABASE_URL_MIGRATIONS` para o banco local no mesmo comando do `alembic`, a partir de um arquivo no scratchpad, sem abrir o `.env`.

## Como aplicar
No começo de uma sessão na nuvem que roda testes do backend ou valida migração: ligue o cluster, confira os bancos e rode `TEST_DB=local uv run pytest`. O cluster para quando o container é reciclado: rode `pg_ctlcluster 16 main status` antes e ligue de novo se precisar.

> **Atualização (2026-11-05):** o `alembic` carrega o `Settings` inteiro, não só as URLs: sem o `.env`, ele recusa por falta de `SECRET_KEY` e `CORS_ORIGINS` (e lê `ENVIRONMENT`, `JWT_*`, `REFRESH_*`). O arquivo no scratchpad exporta também esses valores, copiados dos que o `tests/conftest.py` fixa. A role `ristoapp` e os bancos não existem num container novo: criar com `su postgres -c "psql ..."`.
