# Spec 01 — Configuração e Estrutura Base

| Campo        | Valor                                      |
|--------------|--------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 5         |
| Camada       | Backend (FastAPI)                          |
| Dependências | Nenhuma                                    |
| Bloqueia     | Specs 02 a 08                              |
| Referência   | RFC de Autenticação e Multi-Tenancy (N:N)  |

### Ambiente considerado

| Item            | Versão / Ferramenta                              |
|-----------------|--------------------------------------------------|
| Python          | 3.14+                                            |
| Gerenciador     | `uv` (`pyproject.toml`)                          |
| Framework       | FastAPI (`fastapi[standard]`)                    |
| ORM / Migrações | SQLAlchemy 2.0 (async) + Alembic                 |
| Driver          | psycopg3 (`psycopg[binary,pool]`)                |
| Banco           | PostgreSQL 16 (Docker local / Neon em produção)  |
| Testes          | pytest                                           |
| Execução local  | Docker Compose ou `fastapi dev ./src/main.py`    |

> **Revisão 6 (2026-12-12) — e-mail em produção (CORE-03):** a fixture `production_app` (caso 16, `tests/core/test_app.py`) ganhou `EMAIL_BACKEND=resend`, `RESEND_API_KEY` e um `EMAIL_FROM` fora de `.invalid`, porque o `Settings` de produção passou a exigir o envio por Resend.

> **Revisão 5 (2026-09-24) — banco de testes (decisão do usuário):** a suíte roda em dois modos, escolhidos pela variável `TEST_DB`: `neon` (padrão, uma branch efêmera `schema-only` por sessão, via `.env.test`) e `local` (banco `ristoapp_test` no Postgres do Docker Compose, criado pelo conftest se não existir). O `tests/conftest.py` passa a: (1) fixar as variáveis de ambiente de teste antes de importar `src`, para o `backend/.env` nunca influenciar os testes; (2) carregar o `.env.test` só no modo `neon`; (3) oferecer a `AsyncSession` de teste e sobrescrever o `get_db` do app. No modo `neon`, o schema `public` da branch efêmera (e só dela) é recriado antes do `alembic upgrade head` (Spec 02), porque a branch `schema-only` herda as tabelas da pai sem a linha do `alembic_version`. Fluxo combinado: `TEST_DB=local` nos ciclos de TDD e suíte completa no modo `neon` ao concluir cada spec. O `tests/test_db_manager.py` entra na lista (ajuste para o modo `neon`), e o `tests/modules/auth/test_user.py` (model antigo, engine síncrona) foi removido com aprovação do usuário. O alias global `settings` do `config.py` antigo **não** foi mantido (§6.1): seus dois únicos usos (`session.py` e `alembic/env.py`) foram migrados para `get_settings()` nesta spec, e o alias instanciaria o `Settings` na importação.
>
> **Revisão 4 (2026-09-24):** ajustes a partir do eval 05. Mensagens de erro e docstrings dos exemplos passaram para inglês (só texto exibido ao usuário final fica em PT-BR, `AGENT.md` §7). Entraram na lista de arquivos dois arquivos que quebram sem esta spec: `alembic/env.py` (lia `DATABASE_URL_DEVELOP`) e `docker-compose.yml` (o backend não sobe sem `SECRET_KEY` e `CORS_ORIGINS`). O `src/__init__.py`, que o `fastapi dev` exige para os imports `from src...`, já foi criado pela [CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md). A engine ganhou `connect_timeout`, para que o `/health` falhe rápido sem banco em vez de travar. O critério de aceite do `fastapi dev` fora do Docker vira N/A em host Windows sem WSL. Os testes de app passam a usar `httpx.AsyncClient` em vez do `TestClient` (alinhado à regra de backend e à skill `tdd`), e o `tests/conftest.py` entra na lista para ajustar o `anyio_backend` no Windows. O `docker-compose.yml` não tem mais `container_name`, e as portas do host são configuráveis.
>
> **Revisão 3:** adicionada `REFRESH_TOKEN_REMEMBER_DAYS`, usada pela opção "Lembrar de mim neste dispositivo" da tela de login.
>
> **Mudanças da revisão 2 em relação à revisão 1:** driver trocado de `asyncpg` para `psycopg3`, Python 3.9 → 3.14, caminhos ajustados para `src/core/...`, nomes de variáveis alinhados ao `.env` existente (`ENVIRONMENT`, `SECRET_KEY`) e `DATABASE_URL_MIGRATIONS` incorporada aqui (antes estava na Spec 02).

---

## 1. Objetivo

Deixar a base de configuração do backend pronta para o módulo de autenticação: leitura e validação das variáveis de ambiente, conexão assíncrona com o PostgreSQL, parâmetros centralizados do cookie do refresh token e middleware CORS para a comunicação Vercel ↔ Render.

Ao final desta spec, a aplicação sobe, conecta no banco e aceita requisições com credenciais vindas do frontend, mas ainda não tem nenhuma rota de autenticação.

## 2. Escopo

**Dentro do escopo**
- Atualizar `src/core/config.py` com as novas variáveis e validações.
- Atualizar `src/core/database/session.py` com a engine assíncrona e a dependência `get_db`.
- Atualizar `backend/.env.example`.
- Registrar o middleware CORS em `src/main.py`.
- Endpoint `GET /health`.
- Ajustar `alembic/env.py` para ler `get_settings().migrations_database_url`.
- Adicionar ao serviço `backend` do `docker-compose.yml` os valores de desenvolvimento das variáveis obrigatórias (§5).

**Fora do escopo**
- `src/core/database/base.py` e os models (Spec 02).
- `src/core/logging.py` (não muda).
- Hash de senha, JWT e escrita do cookie (Spec 03).
- Qualquer endpoint `/auth/*` (Specs 04 a 07).
- Módulo `inventory`.

---

## 3. Arquivos afetados

```
docker-compose.yml                 # ALTERAR — variáveis obrigatórias do backend (dev)
backend/
├── alembic/
│   └── env.py                     # ALTERAR — usar migrations_database_url
├── src/
│   ├── __init__.py                # sem mudança (já criado pela CORE-01; não apagar)
│   ├── main.py                    # ALTERAR — CORS, docs em produção, router /health
│   ├── core/
│   │   ├── config.py              # ALTERAR — Settings completo
│   │   ├── logging.py             # sem mudança
│   │   ├── health.py              # CRIAR — GET /health
│   │   └── database/
│   │       ├── base.py            # sem mudança nesta spec (Spec 02)
│   │       └── session.py         # ALTERAR — engine async e get_db
│   └── modules/
│       └── auth/                  # sem mudança nesta spec
├── tests/
│   ├── conftest.py                # ALTERAR — anyio_backend com SelectorEventLoop no Windows; modos neon/local (Revisão 5)
│   ├── test_db_manager.py         # ALTERAR — usado só no modo neon (Revisão 5)
│   └── core/
│       ├── test_config.py         # CRIAR
│       └── test_app.py            # CRIAR
└── .env.example                   # ALTERAR
```

**Padrão de import:** absoluto a partir de `src` (`from src.core.config import get_settings`). É o que o `pythonpath = ["."]` do pytest já espera, com `backend/` como raiz.

## 4. Dependências

Nenhuma dependência nova. Tudo o que esta spec usa já está no `pyproject.toml`: `fastapi[standard]`, `pydantic-settings`, `sqlalchemy`, `psycopg[binary,pool]`.

Como o projeto roda em Python 3.14, os tipos usam a sintaxe moderna: `str | None`, `list[str]`. Não é preciso importar `Optional` nem `List`.

---

## 5. Variáveis de ambiente

Os nomes `ENVIRONMENT`, `DATABASE_URL` e `SECRET_KEY` já existem no projeto e foram mantidos.

| Variável                        | Obrigatória | Padrão          | Descrição |
|---------------------------------|-------------|-----------------|-----------|
| `ENVIRONMENT`                   | Não         | `development`   | `development`, `test` ou `production` |
| `DATABASE_URL`                  | Sim         | —               | Formato `postgresql+psycopg://...` |
| `DATABASE_URL_MIGRATIONS`       | Não         | `DATABASE_URL`  | URL **sem pooler** do Neon, usada só pelo Alembic |
| `SECRET_KEY`                    | Sim         | —               | Chave de assinatura do access token |
| `JWT_ALGORITHM`                 | Não         | `HS256`         | Algoritmo do JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES`   | Não         | `15`            | Entre 15 e 30 (regra da RFC) |
| `REFRESH_TOKEN_EXPIRE_DAYS`     | Não         | `7`             | Entre 7 e 30. Sessão **sem** "lembrar de mim" |
| `REFRESH_TOKEN_REMEMBER_DAYS`   | Não         | `30`            | Entre 7 e 30. Sessão **com** "lembrar de mim" |
| `CORS_ORIGINS`                  | Sim         | —               | Origens permitidas, separadas por vírgula |
| `REFRESH_COOKIE_NAME`           | Não         | `refresh_token` | Nome do cookie |
| `REFRESH_COOKIE_PATH`           | Não         | `/api/v1/auth`  | Path do cookie |
| `REFRESH_COOKIE_SECURE`         | Não         | `true`          | Atributo `Secure` |
| `REFRESH_COOKIE_SAMESITE`       | Não         | `none`          | `lax`, `strict` ou `none` |
| `REFRESH_COOKIE_DOMAIN`         | Não         | vazio           | Vazio = só o host do backend |

### `backend/.env.example`

```ini
ENVIRONMENT=development

# Local (Docker Compose): trocar "localhost" pelo nome do serviço do banco no compose.
DATABASE_URL=postgresql+psycopg://ristoapp:ristoapp_dev_password@localhost:5432/ristoapp
DATABASE_URL_MIGRATIONS=

SECRET_KEY=troque-por-uma-chave-aleatoria-de-no-minimo-32-caracteres
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
REFRESH_TOKEN_REMEMBER_DAYS=30

CORS_ORIGINS=http://localhost:5173

REFRESH_COOKIE_NAME=refresh_token
REFRESH_COOKIE_PATH=/api/v1/auth
REFRESH_COOKIE_SECURE=false
REFRESH_COOKIE_SAMESITE=lax
REFRESH_COOKIE_DOMAIN=
```

> Para gerar a chave: `uv run python -c "import secrets; print(secrets.token_urlsafe(64))"`

**Atenção ao Docker Compose:** dentro do container do backend, `localhost` aponta para o próprio container, não para o Postgres. Se o compose não sobrescrever a `DATABASE_URL`, o host precisa ser o nome do serviço do banco (ex.: `db`).

### `docker-compose.yml` (serviço `backend`)

Sem as variáveis obrigatórias o container não sobe. Valores só de desenvolvimento, sobrescrevíveis pelo ambiente:

```yaml
    environment:
      DATABASE_URL: ${DATABASE_URL:-postgresql+psycopg://ristoapp:ristoapp_dev_password@db:5432/ristoapp}
      SECRET_KEY: ${SECRET_KEY:-dev-only-secret-key-change-me-0123456789}
      CORS_ORIGINS: ${CORS_ORIGINS:-http://localhost:${FRONTEND_PORT:-5173}}
      REFRESH_COOKIE_SECURE: ${REFRESH_COOKIE_SECURE:-false}
      REFRESH_COOKIE_SAMESITE: ${REFRESH_COOKIE_SAMESITE:-lax}
```

### `alembic/env.py`

Trocar `from src.core.config import settings` / `settings.DATABASE_URL_DEVELOP` por `get_settings().migrations_database_url`. O restante do arquivo fica para a Spec 02.

---

## 6. Especificação técnica

### 6.1. `src/core/config.py`

```python
from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENVIRONMENT: Literal["development", "test", "production"] = "development"

    DATABASE_URL: str
    DATABASE_URL_MIGRATIONS: str | None = None

    SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=15, le=30)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=7, le=30)
    REFRESH_TOKEN_REMEMBER_DAYS: int = Field(default=30, ge=7, le=30)

    CORS_ORIGINS: str

    REFRESH_COOKIE_NAME: str = "refresh_token"
    REFRESH_COOKIE_PATH: str = "/api/v1/auth"
    REFRESH_COOKIE_SECURE: bool = True
    REFRESH_COOKIE_SAMESITE: str = "none"
    REFRESH_COOKIE_DOMAIN: str | None = None

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def migrations_database_url(self) -> str:
        return self.DATABASE_URL_MIGRATIONS or self.DATABASE_URL

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def refresh_cookie_params(self) -> dict:
        """Cookie parameters used by Spec 03 to set and delete the refresh cookie."""
        return {
            "key": self.REFRESH_COOKIE_NAME,
            "path": self.REFRESH_COOKIE_PATH,
            "secure": self.REFRESH_COOKIE_SECURE,
            "httponly": True,  # fixed, never configurable
            "samesite": self.REFRESH_COOKIE_SAMESITE,
            "domain": self.REFRESH_COOKIE_DOMAIN or None,
        }

    @model_validator(mode="after")
    def validate_security(self) -> "Settings":
        self.REFRESH_COOKIE_SAMESITE = self.REFRESH_COOKIE_SAMESITE.lower()

        if not self.DATABASE_URL.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL must use the psycopg driver (postgresql+psycopg://).")

        if self.REFRESH_COOKIE_SAMESITE not in ("lax", "strict", "none"):
            raise ValueError("REFRESH_COOKIE_SAMESITE must be lax, strict or none.")

        if self.REFRESH_COOKIE_SAMESITE == "none" and not self.REFRESH_COOKIE_SECURE:
            raise ValueError("SameSite=None requires REFRESH_COOKIE_SECURE=true.")

        if self.REFRESH_TOKEN_REMEMBER_DAYS < self.REFRESH_TOKEN_EXPIRE_DAYS:
            raise ValueError("REFRESH_TOKEN_REMEMBER_DAYS must not be lower than REFRESH_TOKEN_EXPIRE_DAYS.")

        if "*" in self.cors_origins_list:
            raise ValueError("CORS_ORIGINS must not contain '*' when credentials are allowed.")

        if self.is_production:
            if len(self.SECRET_KEY) < 32:
                raise ValueError("SECRET_KEY must be at least 32 characters long in production.")
            if not self.REFRESH_COOKIE_SECURE:
                raise ValueError("REFRESH_COOKIE_SECURE must be true in production.")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

**Regras:**
- Mensagens de erro em inglês: são para quem configura o ambiente, não para o usuário final.
- A aplicação **não sobe** se alguma validação falhar. É melhor quebrar no deploy do que rodar com configuração insegura.
- `httponly` é fixo em `True` no código. Não existe variável para desligar.
- Nenhum outro módulo lê `os.environ` diretamente. Tudo passa por `get_settings()`.
- Se o `config.py` atual expõe uma instância global (ex.: `settings = Settings()`), manter o nome como alias de `get_settings()` para não quebrar os imports existentes.

### 6.2. `src/core/database/session.py`

```python
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args={"prepare_threshold": None, "connect_timeout": 5},
)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session
```

**Sobre o psycopg3:**
- O mesmo prefixo `postgresql+psycopg://` serve para modo síncrono e assíncrono. O SQLAlchemy usa a versão async do psycopg automaticamente quando a engine é criada com `create_async_engine`.
- A URL que o Neon fornece (`?sslmode=require&channel_binding=require`) funciona **sem alteração** com psycopg3. Só é preciso trocar o prefixo `postgresql://` por `postgresql+psycopg://`.
- `prepare_threshold: None` desliga os *prepared statements* automáticos do psycopg3. Eles podem falhar com o pooler do Neon (PgBouncer em modo transação), porque a conexão física muda entre uma transação e outra.
- `connect_timeout: 5` (segundos) faz a conexão falhar rápido quando o banco está fora do ar. Sem ele, o `/health` e o teste 13 ficam travados esperando.
- `pool_pre_ping` e `pool_recycle=300` evitam erro de conexão morta quando o Neon suspende o banco por inatividade (o padrão do Neon é suspender após 5 minutos).
- O extra `[pool]` do psycopg instala o `psycopg_pool`, mas o SQLAlchemy usa o pool próprio dele. Não há conflito.

**Windows fora do Docker:** o psycopg3 assíncrono não funciona com o `ProactorEventLoop`, que é o padrão do asyncio no Windows. Se aparecer o erro *"Psycopg cannot use the 'ProactorEventLoop'"* rodando `fastapi dev` direto no Windows, rodar pelo Docker Compose ou pelo WSL.

**Se o `session.py` atual for síncrono** (`create_engine` / `Session`), esta spec o converte para async, como a RFC define. Qualquer código que já use a sessão síncrona (ex.: módulo `inventory`) precisa ser ajustado junto.

### 6.3. `src/core/health.py`

```python
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    await db.execute(text("SELECT 1"))
    return {"status": "ok"}
```

Usado como *Health Check Path* no Render e como `healthcheck` do serviço no `docker-compose.yml`.

### 6.4. `src/main.py`

Trecho a adicionar/ajustar (manter o que já existe de routers e logging):

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.core.config import get_settings
from src.core.health import router as health_router

settings = get_settings()

app = FastAPI(
    title="RistoApp API",
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(health_router)
```

- Com `allow_credentials=True`, as origens precisam ser explícitas. Nada de `*`.
- A documentação interativa (`/docs`) continua disponível em desenvolvimento, como o README do projeto descreve, e fica desligada em produção.

---

## 7. Configuração por ambiente

### Local (Docker Compose ou manual)

Frontend em `localhost:5173` e backend em `localhost:8000` são o **mesmo site** para o navegador (porta não conta para SameSite). Funciona com:

```ini
REFRESH_COOKIE_SECURE=false
REFRESH_COOKIE_SAMESITE=lax
CORS_ORIGINS=http://localhost:5173
```

No frontend, o `VITE_API_BASE_URL=http://localhost:8000` já existente continua válido.

> Acessar o frontend por `127.0.0.1:5173` e a API por `localhost:8000` (ou o contrário) quebra o cookie, porque viram sites diferentes. Usar sempre `localhost` nos dois.

### Produção

**Decisão pendente antes do deploy.**

**Opção A — Domínios padrão (`*.vercel.app` ↔ `*.onrender.com`)**

```ini
REFRESH_COOKIE_SECURE=true
REFRESH_COOKIE_SAMESITE=none
CORS_ORIGINS=https://ristoapp.vercel.app
```

Funciona, mas o cookie do refresh token vira **cookie de terceiros**. O Safari bloqueia por padrão, e o Chrome bloqueia em aba anônima ou por configuração do usuário. Nesses casos, o F5 desloga o usuário.

**Opção B — Domínio próprio (recomendada)**

Frontend em `app.ristoapp.com.br`, backend em `api.ristoapp.com.br`:

```ini
REFRESH_COOKIE_SECURE=true
REFRESH_COOKIE_SAMESITE=lax
CORS_ORIGINS=https://app.ristoapp.com.br
```

O cookie passa a ser primário e não é bloqueado.

**Opção C — Proxy na Vercel**

Um *rewrite* no `vercel.json` encaminha `/api/*` para o Render. O navegador só vê o domínio da Vercel e o cookie também é primário. Custa um salto a mais de rede por requisição.

As specs seguintes funcionam com qualquer opção. Só muda o `.env`.

---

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