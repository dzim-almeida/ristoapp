# Spec 02 — Modelagem e Migrações

| Campo        | Valor                                      |
|--------------|--------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 5         |
| Camada       | Backend (SQLAlchemy 2.0 / Alembic)         |
| Dependências | Spec 01                                    |
| Bloqueia     | Specs 03 a 08                              |
| Referência   | RFC — Seção 2 (Modelagem Relacional)       |

> **Revisão 7 (2026-12-01):** [Auth 18](./SPEC-18-COMPANY-PROFILE-AUTH.md) inverte a obrigatoriedade dos nomes da empresa: `corporate_name` passa a `NOT NULL` e `trade_name` a anulável, e a `companies` ganha `phone` e sete colunas `address_*`, com as constraints `ck_companies_phone_digits`, `ck_companies_address_zip_code_digits`, `ck_companies_address_state_valid` e `ck_companies_address_complete` (migração `8ce04bd30f32`, que preenche a razão social com o nome fantasia).

> **Revisão 6 (2026-10-01) — um vínculo por usuário ([Spec 13](./SPEC-13-MEMBERS-CONTRACT-AUTH.md), [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)):** `company_members` ganha `UNIQUE(user_id)` (`uq_company_members_user_id`). O caso 10 (mesmo usuário em duas empresas, aceito) passa a ser o caso 05 da Spec 13 (rejeitado com `uq_company_members_user_id`). A constraint composta `uq_company_members_user_company` continua. Decisão do usuário.

> **Revisão 5 (2026-09-24) — implementação sobre a migração existente:** a migração desta spec é a `337a542d3fe4` (`auth: create auth schema`), que revisa a `4622fa727f96` (`users` com `id`, `email` e `created_at`). Ajustes manuais sobre o autogenerate: (1) os três `CHECK` de `users` e o `server_default gen_random_uuid()` de `users.id`, que o autogenerate não detecta em tabela existente; (2) a PK de `users` é renomeada para `pk_users` **só se** ainda se chamar `users_pkey`, porque a `4622fa727f96` não nomeia a PK e, rodada hoje, já recebe o nome da convenção; o downgrade mantém `pk_users`; (3) `name` e `password_hash` entram direto como `NOT NULL`: o usuário confirmou que `users` não tem dados em nenhum ambiente. A linha `sqlalchemy.url` do `alembic.ini` ficou vazia (§6.2). O schema de testes é criado por `alembic upgrade head` no `tests/conftest.py` (Revisão 5 da Spec 01). Os casos 14, 14a e 14b gravam os timestamps no passado, porque dentro da transação do teste o `now()` é constante.
>
> **Revisão 4:** todos os models passam a ter `created_at` e `updated_at` pelo `TimestampMixin`, incluindo `company_members` e `refresh_tokens`. Em `company_members`, o `joined_at` da RFC foi mantido como data de admissão.
>
> **Revisão 3 (designs do Figma):** `users` ganha `phone`, `terms_accepted_at` e `terms_version` (tela de cadastro); `refresh_tokens` ganha `is_persistent` (opção "Lembrar de mim"); o `CHECK` de `document` passa a aceitar o **CNPJ alfanumérico**, emitido pela Receita desde julho de 2026.
>
> **Mudanças da revisão 2 em relação à revisão 1:** `Base` em `src/core/database/base.py`, os quatro models em um único arquivo `src/modules/auth/database/model.py`, tipos no estilo Python 3.14, `env.py` do Alembic **síncrono** (o psycopg3 permite) e `DATABASE_URL_MIGRATIONS` removida daqui, pois já está na Spec 01.

---

## 1. Objetivo

Criar os models SQLAlchemy 2.0 e a migração Alembic com as quatro tabelas do módulo de autenticação: `users`, `companies`, `company_members` e `refresh_tokens`.

Ao final desta spec, `alembic upgrade head` cria o schema completo, com todas as chaves, constraints e índices, e `alembic downgrade` remove tudo.

## 2. Escopo

**Dentro do escopo**
- `Base` declarativa com convenção de nomes e mixins reutilizáveis.
- Enum de papéis (`CompanyRole`).
- Os quatro models, com relacionamentos.
- Ajuste do `alembic/env.py`.
- Migração do schema de autenticação.

**Fora do escopo**
- `src/modules/auth/database/repository.py` (preenchido nas Specs 04 a 07, conforme cada endpoint precisar).
- Script de seed da primeira empresa e do primeiro admin (Spec 03, pois depende do hash de senha).
- Limpeza periódica de refresh tokens expirados (tarefa futura).
- Tabelas do módulo `inventory` e suas colunas de auditoria (padrão definido na Spec 08).
- Recuperação de senha e confirmação de e-mail (pós-MVP). Quando entrarem, virão em uma migração própria, com a tabela de tokens de verificação e, se necessário, a coluna `users.email_verified_at`.

---

## 3. Arquivos afetados

```
backend/
├── alembic/
│   ├── env.py                         # ALTERAR — metadata, URL e import dos models
│   └── versions/
│       └── xxxx_auth_schema.py        # CRIAR — gerada pelo autogenerate
└── src/
    ├── core/
    │   └── database/
    │       └── base.py                # ALTERAR — Base, convenção de nomes e mixins
    └── modules/
        └── auth/
            └── database/
                └── model.py           # ALTERAR — CompanyRole + 4 models
```

**Se o `model.py` já tiver algum model** (ex.: um `User` inicial), ele é substituído pelo desta spec. **Se já existir alguma migração aplicada** em `alembic/versions`, a migração desta spec entra como a próxima revisão, e não como a primeira. Nesse caso, conferir no autogenerate se ele está alterando tabelas existentes em vez de recriá-las.

---

## 4. Decisões de modelagem

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `role` como `VARCHAR(20)` + `CHECK`, não como `ENUM` nativo do Postgres | Segue a RFC. Adicionar um papel novo vira só uma migração de `CHECK`, sem `ALTER TYPE` |
| D2 | E-mail sempre gravado em minúsculas, garantido por `CHECK (email = lower(email))` | Evita duas contas para `Carlos@x.com` e `carlos@x.com`. A aplicação normaliza e o banco rejeita o que escapar |
| D3 | `document` (CNPJ) gravado sem pontuação e em maiúsculas: 12 caracteres `0-9A-Z` + 2 dígitos verificadores | Evita duplicidade por formatação e aceita o CNPJ alfanumérico (IN RFB nº 2.229/2024), emitido desde julho de 2026. CNPJs antigos, só numéricos, continuam passando no mesmo `CHECK` |
| D4 | Índice em `token_hash` é **único** | A RFC pede índice. Sendo um SHA-256 de valor aleatório, ser único não tem custo |
| D5 | Índices extras em `company_members.company_id` e `refresh_tokens.user_id` | O `UNIQUE(user_id, company_id)` só acelera buscas por `user_id`. A revogação em massa do RTR (Spec 06) filtra por `user_id` |
| D6 | UUID gerado no Python (`uuid4`) **e** no banco (`gen_random_uuid()`) | O ORM conhece o id antes do `INSERT`, e inserts por SQL direto também funcionam. `gen_random_uuid()` é nativo no PostgreSQL 16 |
| D7 | `updated_at` atualizado pelo ORM (`onupdate`) | Suficiente enquanto toda escrita passar pelo SQLAlchemy |
| D8 | Relacionamentos com `lazy="raise"` | Em modo async, carregamento preguiçoso gera erro difícil de rastrear. Com `raise`, o erro aparece na hora e obriga o uso de `selectinload` |
| D9 | Os 4 models ficam no mesmo `model.py` | Segue a estrutura existente do módulo. Se o arquivo crescer demais, pode virar um pacote `model/` sem mudar os imports externos |
| D10 | `users.phone` opcional, só dígitos, 10 ou 11 posições (DDD + número) | A tela de cadastro pede o telefone do responsável, mas usuários adicionados depois pelo admin (estoquista, cozinheiro) podem não ter. A obrigatoriedade fica no schema do cadastro (Spec 04), não no banco |
| D11 | `users.terms_accepted_at` e `users.terms_version` | Registram quando e qual versão dos Termos de Uso e da Política de Privacidade o usuário aceitou. É a prova de consentimento exigida pela LGPD. A versão permite pedir novo aceite quando os termos mudarem |
| D12 | `refresh_tokens.is_persistent` | Guarda se a sessão foi aberta com "Lembrar de mim". Na rotação (Spec 06), o token novo herda esse valor, para a sessão continuar com a mesma duração e o mesmo tipo de cookie |
| D13 | Todos os models herdam `TimestampMixin` (`created_at` + `updated_at`) | Padrão único de auditoria em todas as tabelas. Complementa a RFC, que não previa esses campos em `company_members` e `refresh_tokens` |
| D14 | `company_members.joined_at` mantido, além do `created_at` | `created_at` é quando o registro foi gravado. `joined_at` é a data de admissão no restaurante, um dado de negócio que pode ser ajustado depois (ex.: funcionário admitido antes de entrar no sistema) |

---

## 5. Especificação técnica

### 5.1. `src/core/database/base.py`

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, MetaData, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class UUIDPrimaryKeyMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
```

- A convenção de nomes é obrigatória. Sem ela, o Postgres gera nomes automáticos para as constraints, e o Alembic não consegue alterá-las em migrações futuras.
- A `Base` e os mixins ficam em `core` porque o módulo `inventory` também vai usá-los.
- **Se já existem tabelas criadas com a `Base` antiga** (sem convenção), os nomes das constraints delas vão divergir. O autogenerate pode sugerir renomeações. Revisar antes de aplicar.

### 5.2. `src/modules/auth/database/model.py`

```python
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    false,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


# ---------------------------------------------------------------------------
# Enum
# ---------------------------------------------------------------------------

class CompanyRole(str, enum.Enum):
    ADMIN = "admin"
    STOCKIST = "stockist"
    COOK = "cook"


ROLE_VALUES = ", ".join(f"'{r.value}'" for r in CompanyRole)


# ---------------------------------------------------------------------------
# users — Identidade global
# ---------------------------------------------------------------------------

class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("phone ~ '^[0-9]{10,11}$'", name="phone_digits"),
        CheckConstraint(
            "(terms_accepted_at IS NULL) = (terms_version IS NULL)",
            name="terms_consistency",
        ),
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terms_version: Mapped[str | None] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )

    memberships: Mapped[list[CompanyMember]] = relationship(
        back_populates="user", lazy="raise", passive_deletes=True
    )


# ---------------------------------------------------------------------------
# companies — Estabelecimentos
# ---------------------------------------------------------------------------

class Company(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "companies"
    __table_args__ = (
        CheckConstraint("document ~ '^[0-9A-Z]{12}[0-9]{2}$'", name="document_format"),
    )

    trade_name: Mapped[str] = mapped_column(String(150), nullable=False)
    corporate_name: Mapped[str | None] = mapped_column(String(200))
    document: Mapped[str | None] = mapped_column(String(20), unique=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )

    members: Mapped[list[CompanyMember]] = relationship(
        back_populates="company", lazy="raise", passive_deletes=True
    )


# ---------------------------------------------------------------------------
# company_members — Vínculo N:N com papel
# ---------------------------------------------------------------------------

class CompanyMember(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "company_members"
    __table_args__ = (
        UniqueConstraint("user_id", "company_id", name="uq_company_members_user_company"),
        CheckConstraint(f"role IN ({ROLE_VALUES})", name="role_valid"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped[User] = relationship(back_populates="memberships", lazy="raise")
    company: Mapped[Company] = relationship(back_populates="members", lazy="raise")


# ---------------------------------------------------------------------------
# refresh_tokens — Sessões ativas
# ---------------------------------------------------------------------------

class RefreshToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    device_info: Mapped[str | None] = mapped_column(String(255))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_persistent: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None
```

**Notas sobre o código:**
- **Referências entre classes sem aspas.** No Python 3.14, as anotações são avaliadas de forma adiada (PEP 649), então `Mapped[list[CompanyMember]]` funciona mesmo com `CompanyMember` definida mais abaixo no arquivo. Aspas (`"CompanyMember"`) continuam funcionando, se preferirem por clareza.
- **`CompanyRole` herda de `str`.** Isso permite comparar direto com o valor do JWT (`ctx.role == CompanyRole.ADMIN`) e serializar em JSON sem conversão.
- **Todos os models herdam `TimestampMixin`.** A ordem das classes base importa: os mixins vêm antes de `Base` (`class X(UUIDPrimaryKeyMixin, TimestampMixin, Base)`).
- **Em `refresh_tokens`, o `updated_at` muda quando o token é revogado** (logout ou rotação), junto com o `revoked_at`.
- **`company_members` tem `joined_at` além dos timestamps.** Veja a decisão D14.
- **O `UniqueConstraint` composto tem nome explícito**, porque a convenção usaria só a primeira coluna (`uq_company_members_user_id`), o que confunde.
- **`document` pode ser `NULL` em várias empresas.** No Postgres, `UNIQUE` não compara nulos, e o `CHECK` só é avaliado quando o valor não é nulo. O banco valida só o **formato**. O dígito verificador é validado na aplicação (Spec 03), porque o cálculo do módulo 11 com valores ASCII não cabe bem em um `CHECK`.
- **`terms_consistency`** garante que data e versão do aceite são gravadas juntas: ou as duas existem, ou nenhuma.
- **`phone` e `document` ficam em `VARCHAR(20)`**, mesmo que hoje caibam em 11 e 14. Isso dá margem para formatos futuros sem migração de tipo; o tamanho real é garantido pelo `CHECK`.
- **`RefreshToken` não tem relacionamentos ORM.** O fluxo de refresh (Spec 06) sempre busca por `token_hash` e não precisa navegar para `user` ou `company`.
- **`device_info` tem limite de 255 caracteres.** Um `User-Agent` pode passar disso, e as Specs 04 (cadastro) e 05 (login) ficam responsáveis por truncar antes de gravar.

---

## 6. Alembic

### 6.1. `env.py` síncrono

Com `asyncpg`, o Alembic precisava do template async. Com **psycopg3**, o mesmo prefixo `postgresql+psycopg://` funciona em modo síncrono, então o `env.py` pode usar o template padrão (síncrono), que é mais simples. Isso também evita o problema do event loop no Windows ao rodar migrações fora do Docker.

A aplicação continua assíncrona. Só as migrações rodam de forma síncrona.

### 6.2. Ajustes no `alembic/env.py`

```python
from src.core.config import get_settings
from src.core.database.base import Base

# Importar os models de cada módulo para registrá-los no Base.metadata.
# Ao criar models em um novo módulo (ex.: inventory), adicionar o import aqui.
import src.modules.auth.database.model  # noqa: F401

config.set_main_option("sqlalchemy.url", get_settings().migrations_database_url)
target_metadata = Base.metadata
```

E, nas duas funções `run_migrations_offline()` e `run_migrations_online()`, habilitar a comparação de tipos em `context.configure(...)`:

```python
context.configure(
    ...,
    target_metadata=target_metadata,
    compare_type=True,
)
```

**Regras:**
- A URL **não** fica no `alembic.ini`. Remover ou deixar vazia a linha `sqlalchemy.url` de lá, para não versionar credenciais.
- **Todo módulo com models precisa estar importado no `env.py`.** Um módulo esquecido faz o autogenerate achar que as tabelas dele devem ser **removidas**.
- `get_settings().migrations_database_url` usa a `DATABASE_URL_MIGRATIONS` (URL sem pooler do Neon) quando ela existe. Migrações executam DDL em transações longas, o que não combina com o PgBouncer em modo transação.

### 6.3. Gerar a migração

```bash
uv run alembic revision --autogenerate -m "auth schema"
```

Depois de gerar, **revisar o arquivo manualmente** antes de aplicar:

- [ ] As 4 tabelas foram criadas na ordem correta: `users` e `companies` antes de `company_members` e `refresh_tokens`.
- [ ] Os `CHECK` constraints estão presentes (o autogenerate às vezes não os detecta).
- [ ] Os `server_default` de `gen_random_uuid()`, `now()` e `true` estão presentes.
- [ ] O `downgrade()` remove as tabelas na ordem inversa.
- [ ] Nenhuma operação inesperada em tabelas de outros módulos.

### 6.4. Aplicar

**Local (Docker Compose):**
```bash
docker compose exec backend uv run alembic upgrade head
```

**Local (manual):**
```bash
uv run alembic upgrade head
```

**Produção (Render):** configurar o *Pre-Deploy Command* do serviço:
```bash
uv run alembic upgrade head
```
Se a migração falhar, o Render não publica a nova versão.

---

## 7. Schema resultante (referência)

```sql
CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name          VARCHAR(150) NOT NULL,
    email         VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    phone         VARCHAR(20),
    terms_accepted_at TIMESTAMPTZ,
    terms_version VARCHAR(20),
    is_active     BOOLEAN NOT NULL DEFAULT true,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT ck_users_email_lowercase CHECK (email = lower(email)),
    CONSTRAINT ck_users_phone_digits CHECK (phone ~ '^[0-9]{10,11}$'),
    CONSTRAINT ck_users_terms_consistency
        CHECK ((terms_accepted_at IS NULL) = (terms_version IS NULL))
);

CREATE TABLE companies (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trade_name     VARCHAR(150) NOT NULL,
    corporate_name VARCHAR(200),
    document       VARCHAR(20),
    is_active      BOOLEAN NOT NULL DEFAULT true,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_companies_document UNIQUE (document),
    CONSTRAINT ck_companies_document_format CHECK (document ~ '^[0-9A-Z]{12}[0-9]{2}$')
);

CREATE TABLE company_members (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    role       VARCHAR(20) NOT NULL,
    is_active  BOOLEAN NOT NULL DEFAULT true,
    joined_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_company_members_user_company UNIQUE (user_id, company_id),
    CONSTRAINT ck_company_members_role_valid CHECK (role IN ('admin', 'stockist', 'cook'))
);
CREATE INDEX ix_company_members_company_id ON company_members (company_id);

CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id  UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    token_hash  VARCHAR(255) NOT NULL,
    device_info VARCHAR(255),
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ,
    is_persistent BOOLEAN NOT NULL DEFAULT false,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_refresh_tokens_token_hash UNIQUE (token_hash)
);
CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id);
```

Este SQL é só para leitura e revisão. A fonte da verdade é a migração do Alembic.

---

## 8. Critérios de aceite

- [x] `alembic upgrade head` cria as 4 tabelas sem erros, tanto no Postgres do Docker quanto em uma branch do Neon.
- [x] `alembic downgrade -1` remove as tabelas desta migração sem erros.
- [x] Rodar `upgrade → downgrade -1 → upgrade` funciona sem erros.
- [x] Depois do `upgrade`, um novo `alembic revision --autogenerate` gera migração **vazia** (models e banco sincronizados).
- [x] Todas as constraints e índices seguem a convenção de nomes da seção 5.1.
- [x] As 4 tabelas têm `created_at` e `updated_at` do tipo `TIMESTAMPTZ NOT NULL DEFAULT now()`.
- [x] O banco aceita CNPJ numérico (`12345678000195`) e alfanumérico (`12ABC34501DE35`).
- [x] O banco rejeita:
  - [x] e-mail duplicado;
  - [x] e-mail com letras maiúsculas;
  - [x] CNPJ duplicado, com pontuação, com letra minúscula ou com letra nos dígitos verificadores;
  - [x] telefone com pontuação ou fora de 10–11 dígitos;
  - [x] `terms_accepted_at` preenchido sem `terms_version` (ou o contrário);
  - [x] `role` fora de `admin`, `stockist`, `cook`;
  - [x] o mesmo usuário vinculado duas vezes à mesma empresa;
  - [x] `token_hash` duplicado.
- [x] Excluir um usuário remove seus vínculos e refresh tokens (cascade).
- [x] Excluir uma empresa remove seus vínculos e refresh tokens (cascade).
- [x] Acessar `user.memberships` sem `selectinload` lança erro imediato (`lazy="raise"`).
- [x] A URL do banco não aparece no `alembic.ini` nem em nenhum arquivo versionado.

## 9. Casos de teste

Arquivo: `tests/modules/auth/test_models.py`. Executar com `uv run pytest`.

Rodar contra um **PostgreSQL 16 real** (o do Docker Compose, em um banco separado para testes). SQLite não serve, porque não suporta `gen_random_uuid()`, regex em `CHECK` nem `TIMESTAMPTZ` da mesma forma.

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Criar `User` sem informar `id` | `id` preenchido com UUID válido |
| 02 | Criar `User` sem informar `is_active` | `is_active = True` |
| 03 | Dois usuários com o mesmo e-mail | `IntegrityError` (`uq_users_email`) |
| 04 | Usuário com e-mail `Carlos@X.com` | `IntegrityError` (`ck_users_email_lowercase`) |
| 05 | Duas empresas com `document = NULL` | Ambas gravadas |
| 06 | Duas empresas com o mesmo CNPJ | `IntegrityError` (`uq_companies_document`) |
| 07 | Empresa com `document = '12.345.678/0001-90'` | `IntegrityError` (`ck_companies_document_format`) |
| 07a | Empresa com `document = '12ABC34501DE35'` (alfanumérico) | Gravada |
| 07b | Empresa com `document = '12abc34501de35'` (minúsculas) | `IntegrityError` (`ck_companies_document_format`) |
| 07c | Empresa com `document = '12ABC34501DEAB'` (letra no DV) | `IntegrityError` (`ck_companies_document_format`) |
| 08 | Vínculo com `role = 'manager'` | `IntegrityError` (`ck_company_members_role_valid`) |
| 09 | Mesmo usuário vinculado 2x à mesma empresa | `IntegrityError` (`uq_company_members_user_company`) |
| 10 | Mesmo usuário vinculado a 2 empresas diferentes | Ambos gravados (cenário N:N) |
| 11 | Dois refresh tokens com o mesmo `token_hash` | `IntegrityError` (`uq_refresh_tokens_token_hash`) |
| 12 | Excluir usuário com vínculos e tokens | Vínculos e tokens removidos |
| 13 | Excluir empresa com vínculos e tokens | Vínculos e tokens removidos |
| 14 | Atualizar `name` de um usuário | `updated_at` maior que antes, `created_at` inalterado |
| 14a | Alterar `role` de um vínculo em `company_members` | `updated_at` maior que antes, `created_at` e `joined_at` inalterados |
| 14b | Preencher `revoked_at` de um refresh token | `updated_at` maior que antes, `created_at` inalterado |
| 15 | Acessar `user.memberships` sem `selectinload` | Erro lançado |
| 16 | Autogenerate após `upgrade head` | Nenhuma operação detectada |
| 17 | Usuário com `phone = '(11) 98765-4321'` | `IntegrityError` (`ck_users_phone_digits`) |
| 18 | Usuário com `phone = '11987654321'` | Gravado |
| 19 | Usuário com `terms_accepted_at` e sem `terms_version` | `IntegrityError` (`ck_users_terms_consistency`) |
| 20 | Refresh token sem informar `is_persistent` | `is_persistent = False` |

**Notas para os testes:**
- **Testes assíncronos sem dependência nova:** o plugin do `anyio` já vem instalado junto com o FastAPI. Basta marcar os testes com `@pytest.mark.anyio` e criar no `tests/conftest.py` uma fixture `anyio_backend` que retorna `"asyncio"`.
- **Isolamento:** cada teste roda dentro de uma transação que é desfeita (`rollback`) no final, para não deixar dados entre um teste e outro.
- **Schema do banco de testes:** criar via `alembic upgrade head` uma vez por sessão de testes, e não com `Base.metadata.create_all()`. Assim, os testes também validam a migração.