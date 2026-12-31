# Auth 19 — Recuperar a senha por código (admin)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12) |
| Camada       | Backend (FastAPI) |
| Dependências | CORE-03 (envio de e-mail), Auth 18 (`emails.py`, `password_same_as_current`, `change_own_password`), Auth 14 (token de etapa) |
| Bloqueia     | Auth 21 (tela) |
| Referência   | [acordo do `auth`](../../../docs/auth/ACORDO.md) decisões 1.1, 1.2, 2.1 (revisão 1), 2.2, 2.3, 3.1, 3.2, 3.4 e 3.5; L1 a L7, L10, L11, L14 a L16 |

> **Revisão 3 (2026-12-28) — [CORE-04](../../core/completed/SPEC-04-EMAIL-LAYOUT-CORE.md):** `password_reset_code_email` usa `compose_email`, com o código num `Highlight` e um pré-cabeçalho sem o código (L11).

> **Revisão 2 (2026-12-12) — sessões apagadas (mesma causa da [Auth 18](./SPEC-18-OWN-PASSWORD-CHANGE-AUTH.md), Revisão 3):** o passo 6 do `confirm_password_reset` (§6.7) apaga as sessões (`delete_user_tokens_except(..., None)`) em vez de `revoke_all_user_tokens`, para o aparelho antigo, ao renovar depois do login com a senha nova, não ser lido como roubo e derrubar a sessão nova. O caso 21 espera as linhas apagadas. Mudança de uma linha no mesmo código desta spec, junto da decisão do usuário para a Auth 18.

> **Revisão 1 (2026-12-12) — implementação:** sem desvios do contrato. Migração `1af3ac05cf25`, gerada pelo autogenerate e revisada (só a tabela nova, os dois `CHECK` nomeados, o `server_default` do contador e o índice; `downgrade` na ordem inversa). Fora da lista (arquivos de apoio): testes extras para o `request` com e-mail vazio (`VALIDATION_ERROR`), o token com `purpose` do primeiro acesso mas com `rid` (recusado) e o padrão do `test_models` (valores padrão e `CASCADE` com o usuário); nos testes de `verify` e `request`, as linhas criadas na mesma transação do teste compartilham o `now()`, então o teste do caso 07 distingue as linhas pelo estado, não pela ordem. Notas de revisão registradas na [Auth 18](./SPEC-18-OWN-PASSWORD-CHANGE-AUTH.md) (Revisão 2), na [Spec 02](./SPEC-02-MODELS-AUTH.md) (Revisão 7) e na [Spec 10](./SPEC-10-FRONT-LOGIN-SCREEN-AUTH.md) (Revisão 5).

---

## 1. Objetivo

Dar ao admin que esqueceu a senha um caminho sem suporte: ele informa o e-mail, recebe um código de 6 dígitos, confirma o código e escolhe uma senha nova. Todas as sessões dele são encerradas e ele volta ao login (2.3). Membros continuam pedindo ao admin uma senha provisória nova (1.1).

## 2. Escopo

**Dentro do escopo**
- Tabela `password_reset_codes` e migração.
- Código (geração e HMAC) e token de etapa `purpose = reset_password`.
- `POST /api/v1/auth/password-reset/request`, `/verify` e `/confirm`.
- E-mail do código (L11) e aviso de senha alterada ao concluir (L10, função da Auth 18).
- Invalidar os códigos abertos quando o usuário troca a senha logado (L6, rota da Auth 18).

**Fora do escopo**
- Recuperação para membros, confirmação de e-mail, limite por IP, limpeza das linhas antigas e fila de e-mails (acordo §7).
- Telas: Auth 21.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/database/model.py` | alterar | Model `PasswordResetCode` (§6.1) |
| `backend/alembic/versions/<rev>_auth_add_password_reset_codes.py` | criar | Migração gerada (skill `migration`) |
| `backend/src/modules/auth/constants.py` | alterar | Constantes da recuperação (§6.2) |
| `backend/src/modules/auth/security/reset_codes.py` | criar | `generate_reset_code`, `hash_reset_code`, `reset_codes_match` (§6.3) |
| `backend/src/modules/auth/security/tokens.py` | alterar | `ChallengePurpose.RESET_PASSWORD`, `ResetChallengeClaims`, `create_reset_challenge_token`, `decode_reset_challenge_token` (§6.4) |
| `backend/src/modules/auth/database/repository.py` | alterar | Consultas da recuperação (§6.5) |
| `backend/src/modules/auth/schema.py` | alterar | Schemas de entrada e saída (§5) |
| `backend/src/modules/auth/errors.py` | alterar | `reset_code_invalid`, `reset_step_invalid` (§6.6) |
| `backend/src/modules/auth/service.py` | alterar | `request_password_reset`, `verify_password_reset`, `confirm_password_reset`; `change_own_password` passa a invalidar os códigos abertos (§6.7) |
| `backend/src/modules/auth/emails.py` | alterar | `password_reset_code_email` (§6.8) |
| `backend/src/modules/auth/router.py` | alterar | Três rotas (§6.9) |
| `backend/src/modules/auth/README.md` | alterar | Linha `security/` cita `reset_codes.py` |
| `backend/tests/modules/auth/test_password_reset.py` | criar | Casos 01 a 30 |
| `backend/tests/modules/auth/test_reset_codes.py` | criar | Casos 31 a 37 |
| `backend/tests/modules/auth/test_models.py` | alterar | Casos 38 e 39 (constraints da tabela) |
| `backend/tests/modules/auth/test_own_password_change.py` | alterar | Caso 40 (L6) |

Conferido no código: `alembic/env.py` já importa `src.modules.auth.database.model` (o model novo entra no autogenerate sem mudar o `env.py`); `security/tokens.py` (`CHALLENGE_REQUIRED_CLAIMS` exige `rm` e `tpi`, então um token de recuperação **falha** no `decode_challenge_token` e vice-versa, sem mudar a função atual); `repository.get_user_for_update` (com `populate_existing`, aprendizado de 2026-11-05); `test_challenge_token.py` não testa a lista de propósitos, então a constante nova não quebra nenhum caso. `public.py` não muda.

## 4. Contrato da API

Sem `verify_origin` nas três rotas: nenhuma lê cookie (L14). `Cache-Control: no-store` já vale para `/api/v1/auth/*`.

### 4.1. `POST /api/v1/auth/password-reset/request`

| Item | Valor |
|------|-------|
| Corpo | `{ "email": "helena@seurestaurante.com" }` |
| Sucesso | `200` `{ "success": true, "data": { "expires_in": 900 } }` **sempre**, inclusive para e-mail inexistente, de membro, de conta inativa ou acima do limite (L1, L2, 2.2) |
| Erros | Só `422 VALIDATION_ERROR` (corpo inválido: e-mail vazio ou acima de 255 caracteres) |

Quando a conta é elegível e está dentro do limite, um código novo é gravado e o e-mail sai em background, depois do commit (3.4).

### 4.2. `POST /api/v1/auth/password-reset/verify`

| Item | Valor |
|------|-------|
| Corpo | `{ "email": "helena@seurestaurante.com", "code": "482913" }` |
| Sucesso | `200` `{ "success": true, "data": { "challenge_token": "eyJ...", "expires_in": 600 } }` |

| Situação | Status | `code` | `field` | Mensagem |
|----------|--------|--------|---------|----------|
| E-mail sem código aberto, de membro ou inexistente; código errado, vencido, já conferido, invalidado ou esgotado | 422 | `RESET_CODE_INVALID` | `code` | "Código inválido ou vencido. Peça um novo código." |
| `code` fora do formato (6 dígitos) ou corpo inválido | 422 | `VALIDATION_ERROR` | por campo | — |

O quinto erro num mesmo código o invalida (3.5).

### 4.3. `POST /api/v1/auth/password-reset/confirm`

| Item | Valor |
|------|-------|
| Corpo | `{ "challenge_token": "eyJ...", "new_password": "..." }` |
| Sucesso | `200` `{ "success": true, "data": { "email": "helena@seurestaurante.com" } }`. Sem cookie e sem sessão: o frontend leva ao login com o e-mail preenchido (2.3) |

| Situação | Status | `code` | `field` | Mensagem |
|----------|--------|--------|---------|----------|
| Token ausente, inválido, vencido, de outro propósito, já usado, ou a conta deixou de ser elegível | 401 | `STEP_TOKEN_INVALID` | — | "O prazo para criar a nova senha terminou. Peça um novo código." |
| Senha nova igual à atual | 422 | `PASSWORD_REUSED` | `new_password` | "A nova senha precisa ser diferente da senha atual." (Auth 18) |
| Senha fora da política, corpo inválido | 422 | `VALIDATION_ERROR` | por campo | — |

Ao concluir: senha trocada, pendência de senha provisória limpa (L5), código marcado como usado, demais códigos abertos invalidados (L6), **todas** as sessões revogadas (2.3) e aviso de senha alterada em background (L10).

## 5. Schemas

```python
# --- password reset (Auth 19) ------------------------------------------------------------------

LookupEmail = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=255)]


class PasswordResetRequest(BaseModel):
    """Lookup only, like the login: no e-mail format rule that could tell accounts apart."""

    model_config = ConfigDict(extra="forbid")

    email: LookupEmail


class PasswordResetVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: LookupEmail
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\d{6}$")]


class PasswordResetConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challenge_token: Annotated[str, StringConstraints(min_length=1, max_length=2048)]
    new_password: Password


class PasswordResetRequestedOut(BaseModel):
    expires_in: int


class PasswordResetVerifiedOut(BaseModel):
    challenge_token: str
    expires_in: int


class PasswordResetCompletedOut(BaseModel):
    email: str
```

Saídas com sufixo `Out` (regra `api-contract.md` §3; o `*Response` do `auth` fica para os schemas antigos).

## 6. Especificação técnica

### 6.1. Model `PasswordResetCode`

```python
class PasswordResetCode(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Password reset code of an admin (Auth 19). The code itself is never stored, only its HMAC."""

    __tablename__ = "password_reset_codes"
    __table_args__ = (
        CheckConstraint("failed_attempts BETWEEN 0 AND 5", name="failed_attempts_range"),
        CheckConstraint("used_at IS NULL OR verified_at IS NOT NULL", name="used_after_verified"),
        # The hourly limit counts by user and creation time (agreement 2.2)
        Index("ix_password_reset_codes_user_id_created_at", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    failed_attempts: Mapped[int] = mapped_column(
        SmallInteger, default=0, server_default=text("0"), nullable=False
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

- O `5` da constraint é o `PASSWORD_RESET_MAX_FAILED_ATTEMPTS`; se a constante mudar, a constraint muda numa migração.
- Sem `company_id` (L16). `ON DELETE CASCADE`: a linha é do usuário, como o `refresh_tokens`.
- Estados de uma linha: **aberta** (sem `verified_at`, `used_at` e `revoked_at`, dentro do prazo) → **conferida** (`verified_at`) → **usada** (`used_at`); ou **invalidada** (`revoked_at`) por pedido novo, 5 erros ou troca de senha.
- Migração: `uv run alembic revision --autogenerate -m "auth: add password reset codes"`, revisada pela skill `migration` (nomes pela `NAMING_CONVENTION`, `server_default` do contador). Antes de qualquer comando do Alembic, o aprendizado `_shared` de 2026-10-08 (o `alembic` do host usa o Neon de desenvolvimento) e a skill `environment`.

### 6.2. `constants.py`

```python
# Password reset by code, admins only (Auth 19; agreement 2.1, 2.2 and 3.5).
PASSWORD_RESET_CODE_LENGTH = 6
PASSWORD_RESET_CODE_TTL_MINUTES = 15
PASSWORD_RESET_MAX_FAILED_ATTEMPTS = 5  # mirrored by ck_password_reset_codes_failed_attempts_range
PASSWORD_RESET_MAX_CODES_PER_HOUR = 3
```

O token de etapa da recuperação usa o `CHALLENGE_TOKEN_TTL_MINUTES` existente (10 min).

### 6.3. `security/reset_codes.py`

```python
"""Reset codes: 6 random digits, stored as an HMAC (Auth 19; agreement 2.1 revision 1).

A plain SHA-256 of 6 digits is reversed in seconds by trying the million values. The HMAC
needs SECRET_KEY, and the user id in the message ties a code to one account."""

import hashlib
import hmac
import secrets
import uuid

from src.core.config import get_settings
from src.modules.auth.constants import PASSWORD_RESET_CODE_LENGTH


def generate_reset_code() -> str:
    return f"{secrets.randbelow(10**PASSWORD_RESET_CODE_LENGTH):0{PASSWORD_RESET_CODE_LENGTH}d}"


def hash_reset_code(user_id: uuid.UUID, code: str) -> str:
    key = get_settings().SECRET_KEY.encode()
    return hmac.new(key, f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


def reset_codes_match(stored_hash: str, user_id: uuid.UUID, code: str) -> bool:
    return hmac.compare_digest(stored_hash, hash_reset_code(user_id, code))
```

A `SECRET_KEY` e não um segredo próprio (como o `OPERATIONAL_PAIRING_SECRET`): é a revisão 1 da decisão 2.1, confirmada pelo usuário. Trocar a `SECRET_KEY` derruba sessões e códigos ao mesmo tempo, e um código vive 15 min.

### 6.4. `security/tokens.py`

```python
class ChallengePurpose(StrEnum):
    CHANGE_PASSWORD = "change_password"
    RESET_PASSWORD = "reset_password"


RESET_CHALLENGE_REQUIRED_CLAIMS = ["sub", "type", "purpose", "rid", "iat", "exp"]


@dataclass(frozen=True, slots=True)
class ResetChallengeClaims:
    user_id: uuid.UUID
    reset_id: uuid.UUID


def create_reset_challenge_token(*, user_id: uuid.UUID, reset_id: uuid.UUID) -> str:
    """Step token after a confirmed reset code (Auth 19). `rid` ties it to the code row,
    so it works once: the confirmation marks the row as used."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": CHALLENGE_TOKEN_TYPE,
        "purpose": ChallengePurpose.RESET_PASSWORD.value,
        "rid": str(reset_id),
        "iat": now,
        "exp": now + timedelta(minutes=CHALLENGE_TOKEN_TTL_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_reset_challenge_token(token: str) -> ResetChallengeClaims:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": RESET_CHALLENGE_REQUIRED_CLAIMS},
            leeway=10,
        )
    except jwt.InvalidTokenError as exc:
        raise TokenError(str(exc)) from exc

    if payload["type"] != CHALLENGE_TOKEN_TYPE or payload["purpose"] != ChallengePurpose.RESET_PASSWORD.value:
        raise TokenError("Invalid token type.")
    try:
        return ResetChallengeClaims(user_id=uuid.UUID(payload["sub"]), reset_id=uuid.UUID(payload["rid"]))
    except (TypeError, ValueError) as exc:
        raise TokenError("Invalid claims.") from exc
```

Funções próprias em vez de generalizar `create_challenge_token`: as claims são outras (`rid` no lugar de `rm` e `tpi`) e a etapa do primeiro acesso não muda.

### 6.5. `repository.py`

```python
# --- password reset (Auth 19) ------------------------------------------------------------------


async def get_password_reset_candidate(session: AsyncSession, email: str) -> User | None:
    """The user may get a reset code: active, active admin link, active company, terms
    accepted once (L1; Auth 19 D2). Anyone else gets nothing, with the same answer."""
    stmt = (
        select(User)
        .join(CompanyMember, CompanyMember.user_id == User.id)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            User.email == email,
            User.is_active.is_(True),
            User.terms_accepted_at.is_not(None),
            CompanyMember.is_active.is_(True),
            CompanyMember.role == CompanyRole.ADMIN,
            Company.is_active.is_(True),
        )
    )
    return await session.scalar(stmt)


async def count_reset_codes_since(session: AsyncSession, user_id: uuid.UUID, since: datetime) -> int:
    """Every code issued in the window, revoked ones included (L7)."""
    stmt = select(func.count()).select_from(PasswordResetCode).where(
        PasswordResetCode.user_id == user_id, PasswordResetCode.created_at >= since
    )
    return (await session.scalar(stmt)) or 0


async def add_reset_code(session: AsyncSession, row: PasswordResetCode) -> PasswordResetCode:
    session.add(row)
    await session.flush()
    return row


async def revoke_open_reset_codes(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Every code not used yet, confirmed or not (new request, L6)."""
    await session.execute(
        update(PasswordResetCode)
        .where(
            PasswordResetCode.user_id == user_id,
            PasswordResetCode.used_at.is_(None),
            PasswordResetCode.revoked_at.is_(None),
        )
        .values(revoked_at=func.now(), updated_at=func.now())
    )


async def get_open_reset_code_for_update(session: AsyncSession, user_id: uuid.UUID) -> PasswordResetCode | None:
    """The code waiting to be typed. A new request revokes the others, so there is one at most."""
    stmt = (
        select(PasswordResetCode)
        .where(
            PasswordResetCode.user_id == user_id,
            PasswordResetCode.verified_at.is_(None),
            PasswordResetCode.used_at.is_(None),
            PasswordResetCode.revoked_at.is_(None),
            PasswordResetCode.expires_at > func.now(),
        )
        .order_by(PasswordResetCode.created_at.desc())
        .limit(1)
        .with_for_update()
    )
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def get_reset_code_for_update(session: AsyncSession, reset_id: uuid.UUID) -> PasswordResetCode | None:
    stmt = select(PasswordResetCode).where(PasswordResetCode.id == reset_id).with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))
```

### 6.6. `errors.py`

```python
# --- password reset (Auth 19) ------------------------------------------------------------------


def reset_code_invalid() -> AppError:
    # One answer for every reason (no code, wrong, expired, exhausted, not an admin):
    # it must not tell which e-mails belong to an admin (agreement 3.5)
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="RESET_CODE_INVALID",
        message="Código inválido ou vencido. Peça um novo código.",
        field="code",
    )


def reset_step_invalid() -> AppError:
    # Same code as the first-access step (Spec 14); the screen sends the user back to step 1
    return UnauthorizedError(
        code="STEP_TOKEN_INVALID",
        message="O prazo para criar a nova senha terminou. Peça um novo código.",
    )
```

### 6.7. `service.py`

```python
@dataclass(frozen=True, slots=True)
class PasswordResetIssued:
    """A code to send by e-mail after the commit. Never logged, never returned by the API."""

    user_id: uuid.UUID
    name: str
    email: str
    code: str


@dataclass(frozen=True, slots=True)
class PasswordResetCompleted:
    user_id: uuid.UUID
    name: str
    email: str
    changed_at: datetime


async def request_password_reset(
    session: AsyncSession, data: PasswordResetRequest
) -> PasswordResetIssued | None:
    """A new code for an eligible admin within the hourly limit; None in every other case."""
    candidate = await repository.get_password_reset_candidate(session, data.email)
    if candidate is None:
        return None

    # Lock the user: two requests at once count the same window one after the other
    user = await repository.get_user_for_update(session, candidate.id)
    now = datetime.now(UTC)
    issued = await repository.count_reset_codes_since(session, user.id, now - timedelta(hours=1))
    if issued >= PASSWORD_RESET_MAX_CODES_PER_HOUR:
        logger.info("password_reset_rate_limited", extra={"user_id": str(user.id)})
        return None

    await repository.revoke_open_reset_codes(session, user.id)
    code = generate_reset_code()
    await repository.add_reset_code(
        session,
        PasswordResetCode(
            user_id=user.id,
            code_hash=hash_reset_code(user.id, code),
            expires_at=now + timedelta(minutes=PASSWORD_RESET_CODE_TTL_MINUTES),
        ),
    )
    await session.commit()
    logger.info("password_reset_requested", extra={"user_id": str(user.id)})
    return PasswordResetIssued(user_id=user.id, name=user.name, email=user.email, code=code)


async def verify_password_reset(
    session: AsyncSession, data: PasswordResetVerifyRequest
) -> PasswordResetVerifiedOut:
    user = await repository.get_password_reset_candidate(session, data.email)
    if user is None:
        hash_reset_code(uuid.uuid4(), data.code)  # the same HMAC work as a real check
        raise reset_code_invalid()

    row = await repository.get_open_reset_code_for_update(session, user.id)
    if row is None:
        raise reset_code_invalid()

    if not reset_codes_match(row.code_hash, user.id, data.code):
        row.failed_attempts += 1
        if row.failed_attempts >= PASSWORD_RESET_MAX_FAILED_ATTEMPTS:
            row.revoked_at = datetime.now(UTC)
        await session.commit()  # the counter survives the error
        logger.info(
            "password_reset_code_failed",
            extra={"user_id": str(user.id), "attempts": row.failed_attempts},
        )
        raise reset_code_invalid()

    row.verified_at = datetime.now(UTC)
    await session.commit()
    return PasswordResetVerifiedOut(
        challenge_token=create_reset_challenge_token(user_id=user.id, reset_id=row.id),
        expires_in=CHALLENGE_TOKEN_TTL_MINUTES * 60,
    )


async def confirm_password_reset(
    session: AsyncSession, data: PasswordResetConfirmRequest
) -> PasswordResetCompleted:
    # 1. Token first: no database access with an invalid token.
    try:
        claims = decode_reset_challenge_token(data.challenge_token)
    except TokenError:
        raise reset_step_invalid() from None

    # 2. Hash before any lock.
    new_hash = await hash_password(data.new_password)

    # 3. Lock the user and the code row; both must still match the step.
    user = await repository.get_user_for_update(session, claims.user_id)
    row = await repository.get_reset_code_for_update(session, claims.reset_id)
    if (
        user is None
        or row is None
        or row.user_id != user.id
        or row.verified_at is None
        or row.used_at is not None
        or row.revoked_at is not None
        or await repository.get_password_reset_candidate(session, user.email) is None
    ):
        raise reset_step_invalid()

    # 4. Not the same password again (L4).
    same, _ = await verify_password(data.new_password, user.password_hash)
    if same:
        raise password_same_as_current()

    # 5. Password; a pending temporary password is over (L5). issued_at and issued_by stay as history.
    now = datetime.now(UTC)
    user.password_hash = new_hash
    if user.must_change_password:
        user.must_change_password = False
        user.temporary_password_expires_at = None
    row.used_at = now

    # 6. Other codes and every session out (L6, agreement 2.3).
    await repository.revoke_open_reset_codes(session, user.id)
    await repository.revoke_all_user_tokens(session, user.id)
    await session.commit()
    logger.info("password_reset_completed", extra={"user_id": str(user.id)})
    return PasswordResetCompleted(user_id=user.id, name=user.name, email=user.email, changed_at=now)
```

Em `change_own_password` (Auth 18 §6.3), no passo 5, depois de trocar o hash:

```python
    await repository.revoke_open_reset_codes(session, user.id)  # L6 (Auth 19)
```

- O `commit` antes de levantar o `RESET_CODE_INVALID` grava o contador. O handler global não desfaz nada que já foi commitado (nada de `session.rollback()` no service, aprendizado `_shared` de 2026-10-29).
- Os dois campos da senha provisória mudam juntos, antes da próxima consulta: a `ck_users_temporary_password_expiry` nunca vê um estado intermediário no autoflush (aprendizado `_shared` de 2026-10-29).
- Imports novos no `service.py`: `PasswordResetCode`, as constantes, `security.reset_codes`, as funções novas de `tokens`, os schemas e os erros.

### 6.8. `emails.py`

```python
def password_reset_code_email(*, to: str, name: str, code: str) -> EmailMessage:
    """The subject never carries the code: phones show it on the lock screen (L11)."""
    first = _first_name(name)
    before = [
        f"Olá, {first}.",
        "Use este código para redefinir a senha da sua conta no RistoApp:",
    ]
    after = [
        f"Ele vale por {PASSWORD_RESET_CODE_TTL_MINUTES} minutos e só pode ser usado uma vez.",
        "Se você não pediu a redefinição, ignore este e-mail: sua senha continua a mesma.",
        "Este é um e-mail automático. Não responda.",
    ]
    code_html = f'<p style="font-size:28px;font-weight:700;letter-spacing:6px">{code}</p>'
    return EmailMessage(
        to=to,
        subject="Código para redefinir sua senha — RistoApp",
        text="\n\n".join([*before, code, *after]),
        html="".join(
            [*(f"<p>{html.escape(line)}</p>" for line in before), code_html,
             *(f"<p>{html.escape(line)}</p>" for line in after)]
        ),
    )
```

O código só tem dígitos (gerado pelo backend): dispensa escape.

### 6.9. `router.py`

```python
@router.post("/password-reset/request", response_model=SuccessResponse[PasswordResetRequestedOut])
async def request_password_reset(
    data: PasswordResetRequest,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
    sender: EmailSender = Depends(get_email_sender),
) -> SuccessResponse[PasswordResetRequestedOut]:
    """Same answer for every e-mail (agreement 2.2). The code leaves after the commit."""
    issued = await service.request_password_reset(session, data)
    if issued is not None:
        background.add_task(
            emails.send_auth_email,
            sender,
            emails.password_reset_code_email(to=issued.email, name=issued.name, code=issued.code),
            user_id=issued.user_id,
            failure_event="password_reset_email_failed",
        )
    return SuccessResponse(data=PasswordResetRequestedOut(expires_in=PASSWORD_RESET_CODE_TTL_MINUTES * 60))


@router.post("/password-reset/verify", response_model=SuccessResponse[PasswordResetVerifiedOut])
async def verify_password_reset(
    data: PasswordResetVerifyRequest, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PasswordResetVerifiedOut]:
    return SuccessResponse(data=await service.verify_password_reset(session, data))


@router.post("/password-reset/confirm", response_model=SuccessResponse[PasswordResetCompletedOut])
async def confirm_password_reset(
    data: PasswordResetConfirmRequest,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
    sender: EmailSender = Depends(get_email_sender),
) -> SuccessResponse[PasswordResetCompletedOut]:
    completed = await service.confirm_password_reset(session, data)
    background.add_task(
        emails.send_auth_email,
        sender,
        emails.password_changed_email(to=completed.email, name=completed.name, changed_at=completed.changed_at),
        user_id=completed.user_id,
        failure_event="password_changed_notice_failed",
    )
    return SuccessResponse(data=PasswordResetCompletedOut(email=completed.email))
```

O aviso sai sempre na recuperação: só admins chegam aqui (L1, L10).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Tabela `password_reset_codes` (o acordo chamava de `password_reset_tokens` antes da revisão 1) | Guarda códigos, não tokens |
| D2 | **Elegível só quem aceitou os termos alguma vez** (`terms_accepted_at` preenchido). Aprovada pelo usuário em 2026-12-11 | Um admin cadastrado por outro admin que nunca fez o primeiro acesso pularia os termos (Spec 14) ao recuperar a senha. Ele tem a senha provisória para isso |
| D3 | **Tempo de resposta:** o pedido grava no banco só para contas elegíveis; a diferença (algumas idas ao banco) é aceita. Aprovada pelo usuário em 2026-12-11 | Igualar de verdade pede o pedido inteiro em background, com sessão de banco própria e fixture nova nos testes. O envio, que é a parte lenta, já está em background (3.4) |
| D4 | Contador de erros gravado antes de responder (`commit` e depois o erro) | O erro não pode desfazer a tentativa contada |
| D5 | Trava do usuário no pedido | Dois pedidos simultâneos não passam juntos do limite de 3 por hora |
| D6 | Evento `password_reset_rate_limited` | Amplia a L15 (só `user_id`): mostra no log quem está sendo alvo de pedidos em série |
| D7 | O `verify` aceita um código uma vez só (`verified_at`) | Uso único (L3). Um F5 depois do `verify` volta ao passo 1 (decisão 4.1) e pede outro código |

## 8. Ajustes em outras specs

- Auth 18 §6.3: `change_own_password` ganha `revoke_open_reset_codes` (L6). Nota de revisão na Auth 18 ao concluir esta spec.
- Spec 02 §2: a "tabela de tokens de verificação" prevista nasce aqui como `password_reset_codes`. Nota de revisão na Spec 02.
- Spec 10 §9 e `specs/auth/README.md` §9: recuperação de senha sai de "fora do MVP" (admins). O link do login muda na Auth 21.

## 9. Critérios de aceite

- [x] Migração sobe, desce (`downgrade -1`, com confirmação do usuário) e sobe de novo no banco local; `uv run alembic check` sem diferenças. _(Feito no `ristoapp_dev` local, revisão `1af3ac05cf25`, com a confirmação do usuário.)_
- [x] As três rotas no Swagger com os corpos e as respostas da §4.
- [x] Mesma resposta no `request` para admin, membro, e-mail inexistente e conta acima do limite (casos 01 a 05).
- [x] O código nunca aparece em resposta, log, exceção ou no banco em claro (casos 06 e 29).
- [x] Todas as sessões revogadas ao concluir (caso 21) e os códigos abertos invalidados (casos 22 e 40).
- [x] `tests/test_architecture.py` verde (`public.py` inalterado).
- [x] Casos da §10 passando; suíte completa do backend verde. _(Casos 01 a 40 passando em testes parciais: 43 testes novos de recuperação, mais o `test_models`, o `test_own_password_change` e os existentes que a spec toca. A suíte completa roda uma vez no fim da série, a pedido do usuário.)_

## 10. Casos de teste

`backend/tests/modules/auth/test_password_reset.py`. Admin criado com `create_member(..., role="admin", password_hash=await hash_password("Senha@2026"))` e `terms_accepted_at`/`terms_version` preenchidos; e-mails pela fixture `email_outbox`; o código lido da mensagem enviada. Para vencer um código, `expires_at` é ajustado direto no banco.

| # | Caso | Esperado |
|---|------|----------|
| 01 | `request` com e-mail de admin elegível | `200 { expires_in: 900 }`; uma linha aberta; uma mensagem em `email_outbox` com assunto "Código para redefinir sua senha — RistoApp" e 6 dígitos no texto |
| 02 | E-mail inexistente | Mesmo corpo do caso 01; nenhuma linha; `email_outbox` vazio |
| 03 | E-mail de `stockist` e de `cook` | Mesmo corpo; nenhuma linha; nada enviado |
| 04 | Admin inativo, vínculo inativo, empresa inativa e admin sem termos aceitos | Mesmo corpo; nada gravado nem enviado |
| 05 | Quarto pedido na mesma hora | Mesmo corpo; continuam 3 linhas; só 3 mensagens enviadas; log `password_reset_rate_limited` |
| 06 | Linha gravada | `code_hash` com 64 caracteres hexadecimais, diferente do código; `hash_reset_code(user_id, código)` confere |
| 07 | Segundo pedido (dentro do limite) | A linha anterior fica com `revoked_at`; só a nova está aberta |
| 08 | E-mail com maiúsculas e espaços (`"  Helena@SeuRestaurante.com "`) | Encontra o admin (normalizado) |
| 09 | `verify` com o código certo | `200` com `challenge_token` e `expires_in: 600`; `verified_at` preenchido |
| 10 | Código errado | `422 RESET_CODE_INVALID`, `field = code`; `failed_attempts = 1` gravado |
| 11 | Cinco códigos errados | Quinta resposta `422`; linha com `revoked_at`; o código certo depois disso também recebe `422` |
| 12 | Código vencido | `422 RESET_CODE_INVALID` |
| 13 | Código certo usado duas vezes no `verify` | Segunda vez `422 RESET_CODE_INVALID` |
| 14 | Código antigo depois de um pedido novo | `422 RESET_CODE_INVALID` |
| 15 | `verify` com e-mail inexistente ou de membro | `422 RESET_CODE_INVALID`, corpo idêntico ao do código errado |
| 16 | `code` com 5 dígitos ou com letras | `422 VALIDATION_ERROR` |
| 17 | Código do admin A com o e-mail do admin B (outra empresa, também com código aberto) | `422 RESET_CODE_INVALID` (o HMAC amarra o código ao usuário) |
| 18 | `confirm` com token válido e senha nova | `200 { email }`; senha nova confere; `used_at` preenchido |
| 19 | `confirm` repetido com o mesmo token | `401 STEP_TOKEN_INVALID` com a mensagem "Peça um novo código" |
| 20 | Token vencido (`freezegun` não está instalado: token montado com `exp` no passado, como em `test_challenge_token.py`), token adulterado, token da etapa do primeiro acesso e access token | `401 STEP_TOKEN_INVALID` em todos |
| 21 | Admin com três sessões abertas | Depois do `confirm`, todas com `revoked_at` |
| 22 | `confirm` depois de um pedido novo feito entre o `verify` e o `confirm` | `401 STEP_TOKEN_INVALID` (a linha conferida foi invalidada) |
| 23 | Admin desativado entre o `verify` e o `confirm` | `401 STEP_TOKEN_INVALID` |
| 24 | Senha nova igual à atual | `422 PASSWORD_REUSED`, mensagem "diferente da senha atual"; nada muda; linha continua conferida |
| 25 | Senha nova com 7 caracteres | `422 VALIDATION_ERROR` |
| 26 | Admin com senha provisória pendente (gerada por outro admin) e termos já aceitos | `confirm` passa; `must_change_password = false`; `temporary_password_expires_at = null`; `temporary_password_issued_at` mantido |
| 27 | Depois do `confirm` | Uma mensagem de aviso "Sua senha do RistoApp foi alterada" para o admin |
| 28 | `get_email_sender` sobrescrito por motor que falha, no `request` | `200` igual; linha gravada; log `password_reset_email_failed` com `user_id` |
| 29 | `caplog` dos casos 01, 10 e 18 | Eventos `password_reset_requested`, `password_reset_code_failed` (com `attempts`) e `password_reset_completed`; nenhum código, e-mail ou senha no texto capturado |
| 30 | Dois `request` simultâneos do mesmo admin com 2 códigos já emitidos na hora, em duas conexões (padrão do caso 39 de `test_change_password.py`) | Só um código novo gravado (total 3) |

`backend/tests/modules/auth/test_reset_codes.py`:

| # | Caso | Esperado |
|---|------|----------|
| 31 | `generate_reset_code()` 1.000 vezes | Sempre 6 dígitos, inclusive com zeros à esquerda (`"004217"` aceito pelo formato) |
| 32 | `hash_reset_code` do mesmo par duas vezes | Mesmo resultado; com outro `user_id`, resultado diferente |
| 33 | `reset_codes_match` com código errado | `False` |
| 34 | `create_reset_challenge_token` + `decode_reset_challenge_token` | Devolve o `user_id` e o `reset_id` |
| 35 | Token de recuperação no `decode_challenge_token(..., CHANGE_PASSWORD)` | `TokenError` |
| 36 | Token da etapa do primeiro acesso no `decode_reset_challenge_token` | `TokenError` |
| 37 | Access token no `decode_reset_challenge_token` | `TokenError` |

`backend/tests/modules/auth/test_models.py`:

| # | Caso | Esperado |
|---|------|----------|
| 38 | `failed_attempts = 6` | `IntegrityError` (`ck_password_reset_codes_failed_attempts_range`) |
| 39 | `used_at` preenchido sem `verified_at` | `IntegrityError` (`ck_password_reset_codes_used_after_verified`) |

`backend/tests/modules/auth/test_own_password_change.py`:

| # | Caso | Esperado |
|---|------|----------|
| 40 | Admin com código aberto troca a senha logado | Código com `revoked_at`; `verify` com ele devolve `422 RESET_CODE_INVALID` |
