# O `alembic` rodado do host usa o `backend/.env`, que aponta para o Neon de desenvolvimento

- **Data:** 2026-10-08
- **Módulo:** _shared
- **Spec relacionada:** Inventory 01 e 02 (migrações)
- **Tipo:** armadilha

## Contexto
`uv run alembic upgrade head`, `downgrade -1` e `check`, rodados em `backend/` no host para "validar no banco local", foram parar num banco Neon (`neondb`, de desenvolvimento, confirmado pelo usuário). O Postgres do Docker continuou na revisão anterior, e só se percebeu ao subir o backend para a verificação ponta a ponta.

## Aprendizado
Fora da suíte de testes (que fixa a URL no `tests/conftest.py`), o Alembic do host lê `DATABASE_URL_MIGRATIONS` do `backend/.env`. Nesta máquina ele aponta para o Neon, não para `localhost`. O nome "banco local" nas skills se refere ao Postgres do compose.

## Como aplicar
- Migrações no banco local: `docker compose exec backend alembic upgrade head` (e `downgrade -1`, `check`, `revision --autogenerate`) na raiz do repositório.
- Antes de rodar Alembic do host, confira o destino sem imprimir segredo: `uv run python -c "from sqlalchemy.engine import make_url; from src.core.config import get_settings; u = make_url(get_settings().migrations_database_url); print(u.host in ('localhost', '127.0.0.1', '::1', 'db'), u.database)"`.
