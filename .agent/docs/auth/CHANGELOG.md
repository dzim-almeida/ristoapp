# Auth — Histórico de alterações

## 2026-09-24 — SPEC-01 Configuração e estrutura base
**Módulos afetados:** core, auth
### Adicionado
- `src/core/health.py` (`GET /health`).
- `tests/core/test_config.py` (casos 01–12 e 17, mais obrigatórias e cache) e `tests/core/test_app.py` (casos 13–16).
- Fixtures `db_session` e `client` em `tests/conftest.py`.
### Alterado
- `src/core/config.py`: `Settings` completo com validações de segurança; `get_settings()` com cache.
- `src/core/database/session.py`: engine async a partir de `DATABASE_URL`, `get_db` (substitui `get_async_session`).
- `src/main.py`: `create_app()`, CORS com credenciais, docs desligados em produção, router `/health`.
- `alembic/env.py`: URL via `get_settings().migrations_database_url`.
- `docker-compose.yml`: `SECRET_KEY`, `CORS_ORIGINS` e cookie de desenvolvimento no serviço `backend`.
- `.env.example` com as variáveis novas.
- `tests/conftest.py`: variáveis de teste fixas, modos `neon`/`local`, `anyio_backend` de sessão com `SelectorEventLoop` no Windows.
- `tests/test_db_manager.py`: sem `TestSettings()` na importação (o `.env.test` só é exigido no modo `neon`).
### Removido
- `tests/modules/auth/test_user.py` (model antigo; aprovado pelo usuário).
### Decisões
- Testes em dois modos, Neon como padrão e `local` para os ciclos de TDD; recriação do schema só na branch efêmera (usuário, Revisão 5).
- Alias global `settings` não mantido: seus usos foram migrados para `get_settings()`.
