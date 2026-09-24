# Spec 01 — Configuração e Estrutura Base

| Campo        | Valor                                      |
|--------------|--------------------------------------------|
| Status       | Rascunho (revisão 3 — "lembrar de mim")    |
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

**Fora do escopo**
- `src/core/database/base.py` e os models (Spec 02).
- `src/core/logging.py` (não muda).
- Hash de senha, JWT e escrita do cookie (Spec 03).
- Qualquer endpoint `/auth/*` (Specs 04 a 07).
- Módulo `inventory`.

---

## 3. Arquivos afetados

```
backend/
├── src/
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
        """Parâmetros usados pela Spec 03 para gravar e apagar o cookie."""
        return {
            "key": self.REFRESH_COOKIE_NAME,
            "path": self.REFRESH_COOKIE_PATH,
            "secure": self.REFRESH_COOKIE_SECURE,
            "httponly": True,  # fixo, nunca configurável
            "samesite": self.REFRESH_COOKIE_SAMESITE,
            "domain": self.REFRESH_COOKIE_DOMAIN or None,
        }

    @model_validator(mode="after")
    def validate_security(self) -> "Settings":
        self.REFRESH_COOKIE_SAMESITE = self.REFRESH_COOKIE_SAMESITE.lower()

        if not self.DATABASE_URL.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL deve usar o driver psycopg (postgresql+psycopg://).")

        if self.REFRESH_COOKIE_SAMESITE not in ("lax", "strict", "none"):
            raise ValueError("REFRESH_COOKIE_SAMESITE deve ser lax, strict ou none.")

        if self.REFRESH_COOKIE_SAMESITE == "none" and not self.REFRESH_COOKIE_SECURE:
            raise ValueError("SameSite=None exige REFRESH_COOKIE_SECURE=true.")

        if self.REFRESH_TOKEN_REMEMBER_DAYS < self.REFRESH_TOKEN_EXPIRE_DAYS:
            raise ValueError("REFRESH_TOKEN_REMEMBER_DAYS não pode ser menor que REFRESH_TOKEN_EXPIRE_DAYS.")

        if "*" in self.cors_origins_list:
            raise ValueError("CORS_ORIGINS não pode ser '*' quando há envio de credenciais.")

        if self.is_production:
            if len(self.SECRET_KEY) < 32:
                raise ValueError("SECRET_KEY precisa ter no mínimo 32 caracteres em produção.")
            if not self.REFRESH_COOKIE_SECURE:
                raise ValueError("REFRESH_COOKIE_SECURE deve ser true em produção.")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

**Regras:**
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
    connect_args={"prepare_threshold": None},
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

- [ ] `docker compose up --build` sobe o backend e `GET http://localhost:8000/health` retorna `200 {"status": "ok"}`.
- [ ] `fastapi dev ./src/main.py` (fora do Docker, em Linux/macOS/WSL) também sobe e responde ao `/health`.
- [ ] A aplicação **não sobe** e mostra mensagem clara quando:
  - [ ] `DATABASE_URL`, `SECRET_KEY` ou `CORS_ORIGINS` está ausente;
  - [ ] `DATABASE_URL` não usa o prefixo `postgresql+psycopg://`;
  - [ ] `ENVIRONMENT` tem valor diferente de `development`, `test` ou `production`;
  - [ ] `ACCESS_TOKEN_EXPIRE_MINUTES` está fora de 15–30;
  - [ ] `REFRESH_TOKEN_EXPIRE_DAYS` ou `REFRESH_TOKEN_REMEMBER_DAYS` está fora de 7–30;
  - [ ] `REFRESH_TOKEN_REMEMBER_DAYS` é menor que `REFRESH_TOKEN_EXPIRE_DAYS`;
  - [ ] `SAMESITE=none` com `SECURE=false`;
  - [ ] `CORS_ORIGINS` contém `*`;
  - [ ] em produção, a chave tem menos de 32 caracteres ou `SECURE=false`.
- [ ] Preflight (`OPTIONS`) de uma origem permitida retorna `Access-Control-Allow-Credentials: true` e a origem em `Access-Control-Allow-Origin`.
- [ ] Preflight de uma origem não permitida **não** retorna `Access-Control-Allow-Origin`.
- [ ] `/docs` e `/openapi.json` retornam `404` com `ENVIRONMENT=production`.
- [ ] Nenhum arquivo fora de `src/core/config.py` lê `os.environ`.
- [ ] `backend/.env` está no `.gitignore` e `backend/.env.example` está versionado.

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
- O teste 16 precisa recriar o app depois de mudar o ambiente, porque `docs_url` é definido na criação do `FastAPI`. Uma saída simples é mover a criação do app para uma função `create_app()` no `main.py` e manter `app = create_app()` no final do arquivo.
- Os testes 13 a 16 usam o `TestClient` do FastAPI, que já vem no `fastapi[standard]`.