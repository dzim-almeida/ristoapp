# Spec 02 — Modelagem e Migrações

| Campo        | Valor                                      |
|--------------|--------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 5         |
| Camada       | Backend (SQLAlchemy 2.0 / Alembic)         |
| Dependências | Spec 01                                    |
| Bloqueia     | Specs 03 a 08                              |
| Referência   | RFC — Seção 2 (Modelagem Relacional)       |

> **Revisão 8 (2027-01-02), teto da sessão ([Auth 24](./SPEC-24-SESSION-END-AUTH.md)):** `refresh_tokens.session_started_at` (`timestamptz NOT NULL`, default `now()`), migração `97bfa26ed333`, preenchida com o `created_at` nas linhas que já existiam.

> **Revisão 7 (2026-12-12) — recuperação de senha ([Auth 19](./SPEC-19-PASSWORD-RESET-AUTH.md)):** a "tabela de tokens de verificação" prevista no §2 (fora do escopo) nasceu como `password_reset_codes` (código de 6 dígitos em HMAC, sem `company_id`), migração `1af3ac05cf25`. A confirmação de e-mail (`users.email_verified_at`) continua fora do escopo.
>
> **Revisão 6 (2026-10-01) — um vínculo por usuário ([Spec 13](./SPEC-13-MEMBERS-CONTRACT-AUTH.md), [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)):** `company_members` ganha `UNIQUE(user_id)` (`uq_company_members_user_id`). O caso 10 (mesmo usuário em duas empresas, aceito) passa a ser o caso 05 da Spec 13 (rejeitado). A constraint composta `uq_company_members_user_company` continua. Decisão do usuário.
>
> **Revisão 5 (2026-09-24) — implementação:** a migração é a `337a542d3fe4` (`auth: create auth schema`), que revisa a `4622fa727f96` (`users` com `id`, `email`, `created_at`). Ajustes manuais sobre o autogenerate: (1) os três `CHECK` de `users` e o `server_default gen_random_uuid()` de `users.id`; (2) a PK de `users` é renomeada para `pk_users` **só se** ainda se chamar `users_pkey` (o downgrade mantém `pk_users`); (3) `name` e `password_hash` entram direto como `NOT NULL` (o usuário confirmou que `users` não tem dados em nenhum ambiente). A linha `sqlalchemy.url` do `alembic.ini` ficou vazia. O schema de testes é criado por `alembic upgrade head` no `tests/conftest.py` (R5 da Spec 01). Os casos 14, 14a e 14b gravam timestamps no passado (dentro da transação do teste o `now()` é constante).
>
> **Revisão 4:** todos os models têm `created_at` e `updated_at` pelo `TimestampMixin`, inclusive `company_members` e `refresh_tokens`; em `company_members`, `joined_at` fica como data de admissão.
>
> **Revisão 3 (Figma):** `users` ganha `phone`, `terms_accepted_at`, `terms_version`; `refresh_tokens` ganha `is_persistent` ("Lembrar de mim"); o `CHECK` de `document` aceita o **CNPJ alfanumérico** (emitido desde julho de 2026).
>
> **Revisão 2:** `Base` em `src/core/database/base.py`; os quatro models em um único `src/modules/auth/database/model.py`; tipos no estilo Python 3.14; `env.py` do Alembic **síncrono** (psycopg3 permite); `DATABASE_URL_MIGRATIONS` ficou na Spec 01.

## 1. Objetivo

Models SQLAlchemy 2.0 e migração Alembic das quatro tabelas do `auth`: `users`, `companies`, `company_members` e `refresh_tokens`. `alembic upgrade head` cria o schema completo (chaves, constraints, índices) e `alembic downgrade` remove tudo.

## 2. Escopo

**Dentro:** `Base` declarativa com convenção de nomes e mixins; enum `CompanyRole`; os quatro models com relacionamentos; ajuste do `alembic/env.py`; migração do schema.

**Fora:** `repository.py` (Specs 04–07); seed da primeira empresa e admin (Spec 03); limpeza de refresh tokens expirados (futuro); tabelas do `inventory` e auditoria (padrão na Spec 08); recuperação de senha e confirmação de e-mail (pós-MVP; virão em migração própria, com tabela de tokens de verificação e, se preciso, `users.email_verified_at`).

## 3. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `backend/alembic/env.py` | alterar (metadata, URL, import dos models) |
| `backend/alembic/versions/xxxx_auth_schema.py` | criar (autogenerate) |
| `backend/src/core/database/base.py` | alterar (`Base`, convenção de nomes, mixins) |
| `backend/src/modules/auth/database/model.py` | alterar (`CompanyRole` + 4 models) |

Um model já existente no `model.py` (ex.: `User` inicial) é substituído. Com migração já aplicada em `alembic/versions`, a desta spec entra como a próxima revisão; conferir se o autogenerate altera tabelas existentes em vez de recriá-las.

## 4. Decisões de modelagem

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `role` como `VARCHAR(20)` + `CHECK`, não `ENUM` nativo | Segue a RFC; novo papel = migração de `CHECK`, sem `ALTER TYPE` |
| D2 | E-mail em minúsculas, garantido por `CHECK (email = lower(email))` | Evita duas contas para `Carlos@x.com` e `carlos@x.com`; a aplicação normaliza e o banco rejeita o que escapar |
| D3 | `document` (CNPJ) sem pontuação e em maiúsculas: 12 caracteres `0-9A-Z` + 2 dígitos verificadores | Evita duplicidade por formatação; aceita o CNPJ alfanumérico (IN RFB nº 2.229/2024); CNPJs numéricos antigos passam no mesmo `CHECK` |
| D4 | Índice em `token_hash` **único** | SHA-256 de valor aleatório: único não tem custo |
| D5 | Índices extras em `company_members.company_id` e `refresh_tokens.user_id` | O `UNIQUE(user_id, company_id)` só acelera `user_id`; a revogação em massa do RTR (Spec 06) filtra por `user_id` |
| D6 | UUID gerado no Python (`uuid4`) **e** no banco (`gen_random_uuid()`) | O ORM conhece o id antes do `INSERT` e SQL direto também funciona |
| D7 | `updated_at` atualizado pelo ORM (`onupdate`) | Suficiente enquanto toda escrita passar pelo SQLAlchemy |
| D8 | Relacionamentos com `lazy="raise"` | Em async, lazy load gera erro difícil de rastrear; obriga `selectinload` |
| D9 | Os 4 models no mesmo `model.py` | Estrutura existente; se crescer, pode virar pacote `model/` sem mudar imports externos |
| D10 | `users.phone` opcional, só dígitos, 10 ou 11 (DDD + número) | Usuários adicionados depois pelo admin podem não ter; a obrigatoriedade fica no schema do cadastro (Spec 04) |
| D11 | `users.terms_accepted_at` e `users.terms_version` | Prova de consentimento (LGPD); a versão permite novo aceite quando os termos mudarem |
| D12 | `refresh_tokens.is_persistent` | Guarda se a sessão abriu com "Lembrar de mim"; na rotação (Spec 06) o token novo herda o valor |
| D13 | Todos os models herdam `TimestampMixin` | Padrão único de auditoria; complementa a RFC (não previa em `company_members` e `refresh_tokens`) |
| D14 | `company_members.joined_at` mantido além do `created_at` | `joined_at` é a data de admissão (dado de negócio, ajustável); `created_at` é a gravação |

## 5. Especificação técnica

### 5.1. `src/core/database/base.py`

- `NAMING_CONVENTION`: `ix_%(table_name)s_%(column_0_name)s`, `uq_%(table_name)s_%(column_0_name)s`, `ck_%(table_name)s_%(constraint_name)s`, `fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s`, `pk_%(table_name)s`. `Base(DeclarativeBase)` com `MetaData(naming_convention=...)`.
- `UUIDPrimaryKeyMixin`: `id` `UUID(as_uuid=True)`, PK, `default=uuid.uuid4`, `server_default=text("gen_random_uuid()")`.
- `TimestampMixin`: `created_at` e `updated_at` `DateTime(timezone=True)`, `server_default=func.now()`, `nullable=False`; `updated_at` com `onupdate=func.now()`.
- A convenção é obrigatória (sem ela o Postgres gera nomes automáticos e o Alembic não altera as constraints depois). `Base` e mixins ficam em `core` porque o `inventory` também os usa. Com tabelas criadas pela `Base` antiga (sem convenção), o autogenerate pode sugerir renomeações: revisar antes de aplicar.

### 5.2. `src/modules/auth/database/model.py`

Todos os models: `class X(UUIDPrimaryKeyMixin, TimestampMixin, Base)` (mixins antes de `Base`).

**`CompanyRole(str, enum.Enum)`:** `ADMIN="admin"`, `STOCKIST="stockist"`, `COOK="cook"`. Herda de `str` para comparar com o valor do JWT e serializar sem conversão. `ROLE_VALUES` = valores entre aspas separados por vírgula, usado no `CHECK`.

**`users`** — identidade global

| Coluna | Tipo | Regra |
|--------|------|-------|
| `name` | `String(150)` | NOT NULL |
| `email` | `String(255)` | NOT NULL, `unique` (`uq_users_email`) |
| `password_hash` | `String(255)` | NOT NULL |
| `phone` | `String(20)` | NULL |
| `terms_accepted_at` | `DateTime(tz)` | NULL |
| `terms_version` | `String(20)` | NULL |
| `is_active` | `Boolean` | NOT NULL, default `True`, `server_default=true()` |

`CHECK`: `email_lowercase` (`email = lower(email)`); `phone_digits` (`phone ~ '^[0-9]{10,11}$'`); `terms_consistency` (`(terms_accepted_at IS NULL) = (terms_version IS NULL)`: data e versão gravadas juntas). Relação `memberships` (`back_populates="user"`, `lazy="raise"`, `passive_deletes=True`).

**`companies`** — estabelecimentos

| Coluna | Tipo | Regra |
|--------|------|-------|
| `trade_name` | `String(150)` | NOT NULL |
| `corporate_name` | `String(200)` | NULL |
| `document` | `String(20)` | NULL, `unique` (`uq_companies_document`) |
| `is_active` | `Boolean` | NOT NULL, default `True` |

`CHECK` `document_format`: `document ~ '^[0-9A-Z]{12}[0-9]{2}$'`. `document` pode ser `NULL` em várias empresas (UNIQUE não compara nulos; o CHECK só avalia valor não nulo). O banco valida só o **formato**; o dígito verificador (módulo 11 com valores ASCII) é validado na aplicação (Spec 03). Relação `members` (`lazy="raise"`, `passive_deletes=True`).

**`company_members`** — vínculo com papel

| Coluna | Tipo | Regra |
|--------|------|-------|
| `user_id` | UUID | FK `users.id` ON DELETE CASCADE, NOT NULL |
| `company_id` | UUID | FK `companies.id` ON DELETE CASCADE, NOT NULL, `index=True` |
| `role` | `String(20)` | NOT NULL |
| `is_active` | `Boolean` | NOT NULL, default `True` |
| `joined_at` | `DateTime(tz)` | NOT NULL, `server_default=func.now()` |

`UniqueConstraint("user_id","company_id", name="uq_company_members_user_company")` (nome explícito: a convenção usaria só a primeira coluna); `CHECK` `role_valid` (`role IN (...)`). Relações `user` e `company` com `lazy="raise"`.

**`refresh_tokens`** — sessões ativas

| Coluna | Tipo | Regra |
|--------|------|-------|
| `user_id` | UUID | FK `users.id` ON DELETE CASCADE, NOT NULL, `index=True` |
| `company_id` | UUID | FK `companies.id` ON DELETE CASCADE, NOT NULL |
| `token_hash` | `String(255)` | NOT NULL, `unique` (`uq_refresh_tokens_token_hash`) |
| `device_info` | `String(255)` | NULL |
| `expires_at` | `DateTime(tz)` | NOT NULL |
| `revoked_at` | `DateTime(tz)` | NULL |
| `is_persistent` | `Boolean` | NOT NULL, default `False`, `server_default=false()` |

Propriedade `is_revoked` (`revoked_at is not None`). Sem relacionamentos ORM (o refresh sempre busca por `token_hash`). `updated_at` muda quando o token é revogado (logout ou rotação). `device_info` tem 255: um `User-Agent` pode passar, e as Specs 04 e 05 truncam antes de gravar.

**Notas:** referências entre classes sem aspas (Python 3.14, PEP 649: anotações adiadas); `phone` e `document` em `VARCHAR(20)` para margem futura (o tamanho real vem do `CHECK`).

## 6. Alembic

### 6.1. `env.py` síncrono

Com psycopg3 o prefixo `postgresql+psycopg://` funciona em modo síncrono: `env.py` usa o template padrão (síncrono), mais simples e sem o problema do event loop no Windows. Só as migrações são síncronas; a aplicação continua async.

### 6.2. Ajustes no `alembic/env.py`

- Importar `get_settings` e `Base`; importar os models de cada módulo (`import src.modules.auth.database.model  # noqa: F401`; novo módulo com models, ex.: `inventory`, adiciona o import aqui).
- `config.set_main_option("sqlalchemy.url", get_settings().migrations_database_url)`; `target_metadata = Base.metadata`.
- `compare_type=True` em `context.configure(...)` nas duas funções (`run_migrations_offline` e `run_migrations_online`).
- A URL **não** fica no `alembic.ini` (linha `sqlalchemy.url` removida ou vazia).
- Módulo esquecido no `env.py` faz o autogenerate propor **remover** as tabelas dele.
- `migrations_database_url` usa `DATABASE_URL_MIGRATIONS` (sem pooler do Neon): DDL em transações longas não combina com PgBouncer em modo transação.

### 6.3. Gerar a migração

`uv run alembic revision --autogenerate -m "auth schema"`; revisar o arquivo antes de aplicar:
- [ ] As 4 tabelas na ordem correta (`users` e `companies` antes de `company_members` e `refresh_tokens`).
- [ ] `CHECK` presentes (o autogenerate às vezes não detecta).
- [ ] `server_default` de `gen_random_uuid()`, `now()` e `true` presentes.
- [ ] `downgrade()` remove as tabelas na ordem inversa.
- [ ] Nenhuma operação inesperada em tabelas de outros módulos.

### 6.4. Aplicar

Local (Docker): `docker compose exec backend uv run alembic upgrade head`. Local (manual): `uv run alembic upgrade head`. Produção (Render): *Pre-Deploy Command* `uv run alembic upgrade head` (migração falha = Render não publica).

## 7. Schema resultante (referência)

Só para leitura; a fonte da verdade é a migração. Todas as tabelas têm `id UUID PK DEFAULT gen_random_uuid()`, `created_at` e `updated_at` `TIMESTAMPTZ NOT NULL DEFAULT now()`.

| Tabela | Colunas | Constraints e índices |
|--------|---------|-----------------------|
| `users` | `name VARCHAR(150) NN`, `email VARCHAR(255) NN`, `password_hash VARCHAR(255) NN`, `phone VARCHAR(20)`, `terms_accepted_at TIMESTAMPTZ`, `terms_version VARCHAR(20)`, `is_active BOOLEAN NN DEFAULT true` | `uq_users_email`; `ck_users_email_lowercase`; `ck_users_phone_digits`; `ck_users_terms_consistency` |
| `companies` | `trade_name VARCHAR(150) NN`, `corporate_name VARCHAR(200)`, `document VARCHAR(20)`, `is_active BOOLEAN NN DEFAULT true` | `uq_companies_document`; `ck_companies_document_format` |
| `company_members` | `user_id UUID NN → users ON DELETE CASCADE`, `company_id UUID NN → companies ON DELETE CASCADE`, `role VARCHAR(20) NN`, `is_active BOOLEAN NN DEFAULT true`, `joined_at TIMESTAMPTZ NN DEFAULT now()` | `uq_company_members_user_company (user_id, company_id)`; `ck_company_members_role_valid`; `ix_company_members_company_id` |
| `refresh_tokens` | `user_id UUID NN → users ON DELETE CASCADE`, `company_id UUID NN → companies ON DELETE CASCADE`, `token_hash VARCHAR(255) NN`, `device_info VARCHAR(255)`, `expires_at TIMESTAMPTZ NN`, `revoked_at TIMESTAMPTZ`, `is_persistent BOOLEAN NN DEFAULT false` | `uq_refresh_tokens_token_hash`; `ix_refresh_tokens_user_id` |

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