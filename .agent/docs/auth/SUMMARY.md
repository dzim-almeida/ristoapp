# Auth — Resumo da implementação

_Última atualização: 2026-09-24 (SPEC-01)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | `Settings` validado (`get_settings()`), com propriedades `migrations_database_url`, `cors_origins_list` e `refresh_cookie_params` | 01 |
| Backend | Engine async (psycopg3, `connect_timeout`, sem prepared statements) e dependência `get_db` | 01 |
| Backend | `GET /health` (fora do envelope), CORS com credenciais, `/docs` desligado em produção, `create_app()` | 01 |
| Testes | Suíte em dois modos (`TEST_DB=neon` padrão / `local`), fixtures `db_session` (rollback por teste) e `client` (`get_db` sobrescrito) | 01 (Revisão 5) |

## Arquivos principais
- `backend/src/core/config.py`: `Settings` e `get_settings()`
- `backend/src/core/database/session.py`: `engine`, `AsyncSessionLocal`, `get_db`
- `backend/src/core/health.py`: `GET /health`
- `backend/src/main.py`: `create_app()`, CORS, handlers e routers
- `backend/tests/conftest.py`: variáveis de teste, modos de banco e fixtures compartilhadas

## Como usar / integrar
- Configuração: sempre `get_settings()`; nunca `os.environ`.
- Banco numa rota: `db: AsyncSession = Depends(get_db)`.
- Testes de API: fixture `client` (`httpx.AsyncClient`) + `@pytest.mark.anyio`. Testes de banco: fixture `db_session`.

## Pendências conhecidas
- O `backend/.env` de cada desenvolvedor precisa de `DATABASE_URL`, `SECRET_KEY` e `CORS_ORIGINS` (ver `.env.example`). O `DATABASE_URL_DEVELOP*` antigo não é mais lido.
- Modelo de domínio em produção (01 §7): decisão pendente antes do deploy.
- `alembic/env.py` ainda é async e usa `from .models import Base` (import relativo quebrado): Spec 02.
