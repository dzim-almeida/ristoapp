# Spec 01 — Configuração e Estrutura Base

| Campo        | Valor                                      |
|--------------|--------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 5         |
| Camada       | Backend (FastAPI)                          |
| Dependências | Nenhuma                                    |
| Bloqueia     | Specs 02 a 08                              |
| Referência   | RFC de Autenticação e Multi-Tenancy (N:N)  |

**Ambiente:** Python 3.14+, `uv`, FastAPI (`fastapi[standard]`), SQLAlchemy 2.0 async + Alembic, psycopg3 (`psycopg[binary,pool]`), PostgreSQL 16 (Docker local / Neon em produção), pytest. Execução local: Docker Compose ou `fastapi dev ./src/main.py`.

> **Revisão 7 (2027-01-02), teto da sessão ([Auth 24](./SPEC-24-SESSION-END-AUTH.md)):** nova variável `SESSION_ABSOLUTE_DAYS` (padrão `90`, de 30 a 365).

> **Revisão 6 (2026-12-12) — e-mail em produção (CORE-03):** a fixture `production_app` (caso 16, `tests/core/test_app.py`) ganhou `EMAIL_BACKEND=resend`, `RESEND_API_KEY` e um `EMAIL_FROM` fora de `.invalid`, porque o `Settings` de produção passou a exigir o envio por Resend.

> **Revisão 5 (2026-09-24) — banco de testes (decisão do usuário):** a suíte roda em dois modos, escolhidos pela variável `TEST_DB`: `neon` (padrão, uma branch efêmera `schema-only` por sessão, via `.env.test`) e `local` (banco `ristoapp_test` no Postgres do Docker Compose, criado pelo conftest se não existir). O `tests/conftest.py` passa a: (1) fixar as variáveis de ambiente de teste antes de importar `src`, para o `backend/.env` nunca influenciar os testes; (2) carregar o `.env.test` só no modo `neon`; (3) oferecer a `AsyncSession` de teste e sobrescrever o `get_db` do app. No modo `neon`, o schema `public` da branch efêmera (e só dela) é recriado antes do `alembic upgrade head` (Spec 02), porque a branch `schema-only` herda as tabelas da pai sem a linha do `alembic_version`. Fluxo combinado: `TEST_DB=local` nos ciclos de TDD e suíte completa no modo `neon` ao concluir cada spec. O `tests/test_db_manager.py` entra na lista (ajuste para o modo `neon`), e o `tests/modules/auth/test_user.py` (model antigo, engine síncrona) foi removido com aprovação do usuário. O alias global `settings` do `config.py` antigo **não** foi mantido (§6.1): seus dois únicos usos (`session.py` e `alembic/env.py`) foram migrados para `get_settings()` nesta spec, e o alias instanciaria o `Settings` na importação.
>
> **Revisão 4 (2026-09-24):** ajustes a partir do eval 05. Mensagens de erro e docstrings dos exemplos passaram para inglês (só texto exibido ao usuário final fica em PT-BR, `AGENT.md` §7). Entraram na lista de arquivos dois arquivos que quebram sem esta spec: `alembic/env.py` (lia `DATABASE_URL_DEVELOP`) e `docker-compose.yml` (o backend não sobe sem `SECRET_KEY` e `CORS_ORIGINS`). O `src/__init__.py`, que o `fastapi dev` exige para os imports `from src...`, já foi criado pela [CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md). A engine ganhou `connect_timeout`, para que o `/health` falhe rápido sem banco em vez de travar. O critério de aceite do `fastapi dev` fora do Docker vira N/A em host Windows sem WSL. Os testes de app passam a usar `httpx.AsyncClient` em vez do `TestClient` (alinhado à regra de backend e à skill `tdd`), e o `tests/conftest.py` entra na lista para ajustar o `anyio_backend` no Windows. O `docker-compose.yml` não tem mais `container_name`, e as portas do host são configuráveis.
>
> **Revisão 3:** adicionada `REFRESH_TOKEN_REMEMBER_DAYS`, usada pela opção "Lembrar de mim neste dispositivo" da tela de login.
>
> **Mudanças da revisão 2 em relação à revisão 1:** driver trocado de `asyncpg` para `psycopg3`, Python 3.9 → 3.14, caminhos ajustados para `src/core/...`, nomes de variáveis alinhados ao `.env` existente (`ENVIRONMENT`, `SECRET_KEY`) e `DATABASE_URL_MIGRATIONS` incorporada aqui (antes estava na Spec 02).

## 1. Objetivo

Base de configuração do backend para o módulo `auth`: leitura e validação das variáveis de ambiente, conexão assíncrona com o PostgreSQL, parâmetros centralizados do cookie do refresh token e CORS Vercel ↔ Render. Ao final a aplicação sobe, conecta no banco e aceita requisições com credenciais, ainda sem rota de autenticação.

## 2. Escopo

**Dentro:** `src/core/config.py` (variáveis e validações); `src/core/database/session.py` (engine async e `get_db`); `backend/.env.example`; CORS em `src/main.py`; `GET /health`; `alembic/env.py` lendo `get_settings().migrations_database_url`; variáveis de desenvolvimento no serviço `backend` do `docker-compose.yml`.

**Fora:** `base.py` e models (Spec 02); `logging.py`; hash, JWT e escrita do cookie (Spec 03); rotas `/auth/*` (Specs 04–07); módulo `inventory`.

## 3. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `docker-compose.yml` | alterar (variáveis obrigatórias do backend, dev) |
| `backend/alembic/env.py` | alterar (usar `migrations_database_url`) |
| `backend/src/main.py` | alterar (CORS, docs desligadas em produção, router `/health`) |
| `backend/src/core/config.py` | alterar (`Settings` completo) |
| `backend/src/core/health.py` | criar (`GET /health`) |
| `backend/src/core/database/session.py` | alterar (engine async e `get_db`) |
| `backend/tests/conftest.py` | alterar (`anyio_backend` com `SelectorEventLoop` no Windows; modos `neon`/`local`, Revisão 5) |
| `backend/tests/test_db_manager.py` | alterar (só no modo `neon`, Revisão 5) |
| `backend/tests/core/test_config.py`, `test_app.py` | criar |
| `backend/.env.example` | alterar |

Sem mudança: `src/__init__.py` (criado pela CORE-01; não apagar), `logging.py`, `base.py`, `modules/auth/`. Imports absolutos a partir de `src` (`pythonpath = ["."]`, raiz `backend/`).

## 4. Dependências

Nenhuma dependência nova (`fastapi[standard]`, `pydantic-settings`, `sqlalchemy`, `psycopg[binary,pool]` já estão no `pyproject.toml`). Tipos com sintaxe moderna (`str | None`).

## 5. Variáveis de ambiente

| Variável | Obrig. | Padrão | Descrição |
|----------|--------|--------|-----------|
| `ENVIRONMENT` | Não | `development` | `development`, `test` ou `production` |
| `DATABASE_URL` | Sim | — | `postgresql+psycopg://...` |
| `DATABASE_URL_MIGRATIONS` | Não | `DATABASE_URL` | URL **sem pooler** do Neon, só para o Alembic |
| `SECRET_KEY` | Sim | — | Assinatura do access token |
| `JWT_ALGORITHM` | Não | `HS256` | |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Não | `15` | 15–30 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Não | `7` | 7–30; sessão **sem** "lembrar de mim" |
| `REFRESH_TOKEN_REMEMBER_DAYS` | Não | `30` | 7–30; sessão **com** "lembrar de mim" |
| `CORS_ORIGINS` | Sim | — | Origens separadas por vírgula |
| `REFRESH_COOKIE_NAME` | Não | `refresh_token` | |
| `REFRESH_COOKIE_PATH` | Não | `/api/v1/auth` | |
| `REFRESH_COOKIE_SECURE` | Não | `true` | Atributo `Secure` |
| `REFRESH_COOKIE_SAMESITE` | Não | `none` | `lax`, `strict` ou `none` |
| `REFRESH_COOKIE_DOMAIN` | Não | vazio | Vazio = só o host do backend |

- `backend/.env.example` traz todas as variáveis com valores de dev (`REFRESH_COOKIE_SECURE=false`, `REFRESH_COOKIE_SAMESITE=lax`, `CORS_ORIGINS=http://localhost:5173`, `SECRET_KEY` de exemplo ≥ 32 caracteres, `DATABASE_URL_MIGRATIONS` e `REFRESH_COOKIE_DOMAIN` vazios). Chave: `uv run python -c "import secrets; print(secrets.token_urlsafe(64))"`.
- Dentro do container, `localhost` é o próprio container: o compose sobrescreve a `DATABASE_URL` com o host `db` (`${DATABASE_URL:-postgresql+psycopg://ristoapp:ristoapp_dev_password@db:5432/ristoapp}`).
- Serviço `backend` do compose, valores de dev sobrescrevíveis: `DATABASE_URL` (acima), `SECRET_KEY` (`${SECRET_KEY:-dev-only-secret-key-change-me-0123456789}`), `CORS_ORIGINS` (`${CORS_ORIGINS:-http://localhost:${FRONTEND_PORT:-5173}}`), `REFRESH_COOKIE_SECURE` (`false`), `REFRESH_COOKIE_SAMESITE` (`lax`).
- `alembic/env.py`: trocar `settings.DATABASE_URL_DEVELOP` por `get_settings().migrations_database_url`; o resto fica para a Spec 02.

## 6. Especificação técnica

### 6.1. `src/core/config.py`

`Settings(BaseSettings)` com `env_file=".env"`, `extra="ignore"`; `ENVIRONMENT: Literal[...]`; `ACCESS_TOKEN_EXPIRE_MINUTES` com `ge=15, le=30`; `REFRESH_TOKEN_EXPIRE_DAYS` e `REFRESH_TOKEN_REMEMBER_DAYS` com `ge=7, le=30`; demais campos conforme §4. `get_settings()` com `@lru_cache`.

Propriedades:
- `is_production` (`ENVIRONMENT == "production"`);
- `migrations_database_url` (`DATABASE_URL_MIGRATIONS or DATABASE_URL`);
- `cors_origins_list` (split por vírgula, `strip`, sem vazios);
- `refresh_cookie_params`: `key`, `path`, `secure`, `httponly=True` (fixo, nunca configurável), `samesite`, `domain` (`REFRESH_COOKIE_DOMAIN or None`); usado pela Spec 03.

`model_validator(mode="after")` (mensagens em inglês) faz `REFRESH_COOKIE_SAMESITE.lower()` e rejeita (`ValueError`):
- `DATABASE_URL` sem o prefixo `postgresql+psycopg://`;
- `SAMESITE` fora de `lax|strict|none`;
- `SAMESITE=none` com `SECURE=false`;
- `REFRESH_TOKEN_REMEMBER_DAYS` < `REFRESH_TOKEN_EXPIRE_DAYS`;
- `*` em `CORS_ORIGINS`;
- em produção: `SECRET_KEY` com menos de 32 caracteres ou `REFRESH_COOKIE_SECURE=false`.

Regras: a aplicação **não sobe** se uma validação falhar; nenhum outro arquivo lê `os.environ` (tudo via `get_settings()`); se o `config.py` antigo expunha instância global, manter alias de `get_settings()` (a Revisão 5, acima, registra que o alias não foi mantido).

### 6.2. `src/core/database/session.py`

`create_async_engine(settings.DATABASE_URL, pool_pre_ping=True, pool_recycle=300, connect_args={"prepare_threshold": None, "connect_timeout": 5})`; `AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)`; `get_db()` async generator que cede a sessão.

- O prefixo `postgresql+psycopg://` serve para sync e async. A URL do Neon (`?sslmode=require&channel_binding=require`) funciona sem alteração, só trocando `postgresql://` por `postgresql+psycopg://`.
- `prepare_threshold: None` desliga *prepared statements* automáticos (falham no PgBouncer em modo transação do Neon). `connect_timeout: 5` faz o `/health` e o teste 13 falharem rápido sem banco. `pool_pre_ping` e `pool_recycle=300` evitam conexão morta quando o Neon suspende (5 min). O pool do SQLAlchemy convive com o extra `[pool]`.
- Windows fora do Docker: psycopg3 async não roda no `ProactorEventLoop` ("Psycopg cannot use the 'ProactorEventLoop'"); usar Docker Compose ou WSL.
- Se o `session.py` atual for síncrono, é convertido para async; código que o use (ex.: `inventory`) é ajustado junto.

### 6.3. `src/core/health.py`

`APIRouter(tags=["health"])`; `GET /health` executa `SELECT 1` com `get_db` e devolve `{"status": "ok"}`. Usado como *Health Check Path* no Render e `healthcheck` do compose.

### 6.4. `src/main.py`

`FastAPI(title="RistoApp API")` com `docs_url`, `redoc_url` e `openapi_url` = `None` em produção (`/docs`, `/redoc`, `/openapi.json` em dev); `CORSMiddleware` com `allow_origins=cors_origins_list`, `allow_credentials=True`, `allow_methods=["GET","POST","PUT","PATCH","DELETE","OPTIONS"]`, `allow_headers=["Authorization","Content-Type"]`; `include_router(health_router)`. Com credenciais, as origens são explícitas (nada de `*`). Manter routers e logging existentes.

## 7. Configuração por ambiente

- **Local:** frontend `localhost:5173` e backend `localhost:8000` são o mesmo site (porta não conta para SameSite): `REFRESH_COOKIE_SECURE=false`, `REFRESH_COOKIE_SAMESITE=lax`, `CORS_ORIGINS=http://localhost:5173`; `VITE_API_BASE_URL=http://localhost:8000`. Usar `localhost` nos dois (misturar com `127.0.0.1` quebra o cookie).
- **Produção — decisão pendente antes do deploy** (as specs seguintes funcionam com qualquer opção; só muda o `.env`):
  - **A) `*.vercel.app` ↔ `*.onrender.com`:** `SECURE=true`, `SAMESITE=none`, `CORS_ORIGINS=https://ristoapp.vercel.app`. Cookie de terceiros: Safari bloqueia por padrão, Chrome em aba anônima; o F5 desloga.
  - **B) Domínio próprio (recomendada):** `app.ristoapp.com.br` ↔ `api.ristoapp.com.br`: `SECURE=true`, `SAMESITE=lax`, `CORS_ORIGINS=https://app.ristoapp.com.br`. Cookie primário.
  - **C) Proxy na Vercel:** *rewrite* no `vercel.json` encaminha `/api/*` ao Render; cookie primário, um salto extra de rede.

## 8. Critérios de aceite

- [x] `docker compose up --build` sobe o backend e `GET http://localhost:8000/health` retorna `200 {"status": "ok"}`.
- [x] `fastapi dev ./src/main.py` (fora do Docker, em Linux/macOS/WSL) também sobe e responde ao `/health`. Em host Windows sem WSL, este critério **não se aplica**: o critério anterior (Docker) cobre a subida da aplicação. Registre "N/A (Windows sem WSL)" no resumo da conclusão. **N/A (Windows sem WSL)** na conclusão de 2026-09-24.
- [x] A aplicação **não sobe** e mostra mensagem clara quando:
  - [x] `DATABASE_URL`, `SECRET_KEY` ou `CORS_ORIGINS` está ausente;
  - [x] `DATABASE_URL` não usa o prefixo `postgresql+psycopg://`;
  - [x] `ENVIRONMENT` tem valor diferente de `development`, `test` ou `production`;
  - [x] `ACCESS_TOKEN_EXPIRE_MINUTES` está fora de 15–30;
  - [x] `REFRESH_TOKEN_EXPIRE_DAYS` ou `REFRESH_TOKEN_REMEMBER_DAYS` está fora de 7–30;
  - [x] `REFRESH_TOKEN_REMEMBER_DAYS` é menor que `REFRESH_TOKEN_EXPIRE_DAYS`;
  - [x] `SAMESITE=none` com `SECURE=false`;
  - [x] `CORS_ORIGINS` contém `*`;
  - [x] em produção, a chave tem menos de 32 caracteres ou `SECURE=false`.
- [x] Preflight (`OPTIONS`) de uma origem permitida retorna `Access-Control-Allow-Credentials: true` e a origem em `Access-Control-Allow-Origin`.
- [x] Preflight de uma origem não permitida **não** retorna `Access-Control-Allow-Origin`.
- [x] `/docs` e `/openapi.json` retornam `404` com `ENVIRONMENT=production`.
- [x] Nenhum arquivo fora de `src/core/config.py` lê `os.environ`.
- [x] `backend/.env` está no `.gitignore` e `backend/.env.example` está versionado.

## 9. Casos de teste

Arquivos: `tests/core/test_config.py` e `tests/core/test_app.py`. Executar com `uv run pytest`.

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Settings com todos os valores válidos | Instância criada |
| 02 | `DATABASE_URL` com `postgresql+asyncpg://` | `ValidationError` |
| 03 | `ENVIRONMENT=staging` | `ValidationError` |
| 04 | `ACCESS_TOKEN_EXPIRE_MINUTES=10` | `ValidationError` |
| 05 | `REFRESH_TOKEN_EXPIRE_DAYS=45` | `ValidationError` |
| 06 | `SAMESITE=none` e `SECURE=false` | `ValidationError` |
| 07 | `SAMESITE=Lax` (maiúscula) | Aceito e normalizado para `lax` |
| 08 | `CORS_ORIGINS=*` | `ValidationError` |
| 09 | `CORS_ORIGINS="http://a.com, http://b.com"` | Lista com as 2 origens, sem espaços |
| 10 | Produção com chave de 20 caracteres | `ValidationError` |
| 11 | `DATABASE_URL_MIGRATIONS` vazia | `migrations_database_url` igual a `DATABASE_URL` |
| 12 | `refresh_cookie_params` | `httponly` sempre `True` |
| 13 | `GET /health` com banco disponível | `200` |
| 14 | `OPTIONS` com `Origin` permitida | Headers CORS presentes com credentials |
| 15 | `OPTIONS` com `Origin` não permitida | Sem `Access-Control-Allow-Origin` |
| 16 | `GET /docs` com `ENVIRONMENT=production` | `404` |
| 17 | `REFRESH_TOKEN_REMEMBER_DAYS=7` e `REFRESH_TOKEN_EXPIRE_DAYS=14` | `ValidationError` |

**Notas para os testes:**
- Nos testes de `Settings`, instanciar com `Settings(_env_file=None, ...)` para ignorar o `.env` local, e chamar `get_settings.cache_clear()` entre os testes por causa do `lru_cache`.
- O teste 13 precisa de um PostgreSQL acessível (`docker compose up -d db`). Sem banco, ele deve **falhar** (graças ao `connect_timeout`), nunca travar. Se falhar por falta de banco, a spec não pode ser concluída (skill `doc` §6).
- O teste 16 precisa recriar o app depois de mudar o ambiente, porque `docs_url` é definido na criação do `FastAPI`. Uma saída simples é mover a criação do app para uma função `create_app()` no `main.py` e manter `app = create_app()` no final do arquivo.
- Os testes 13 a 16 usam `httpx.AsyncClient` + `ASGITransport(app=...)` com `@pytest.mark.anyio`, como pedem `rules/backend-architecture.md` §6 e a skill `tdd`. **Não usar o `TestClient`**: ele roda o app num event loop próprio, numa thread separada, e as fixtures de sessão async das próximas specs (rollback por teste) não podem ser compartilhadas entre loops.
- **Windows:** o psycopg async não roda no `ProactorEventLoop`, o padrão do asyncio no Windows. A fixture `anyio_backend` de `tests/conftest.py` deve devolver `("asyncio", {"loop_factory": asyncio.SelectorEventLoop})` quando `sys.platform == "win32"`, e `"asyncio"` nos outros sistemas.
- O `ASGITransport` não dispara o lifespan do app. Hoje não há lifespan. Se algum for criado, envolva o cliente em `app.router.lifespan_context(app)`.