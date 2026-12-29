# Auth 18 — Trocar a própria senha (logado)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12) |
| Camada       | Backend (FastAPI) |
| Dependências | CORE-03 (envio de e-mail), Auth 16 (`verify_user_password`), Auth 06 (`verify_origin`), Auth 08 (`CurrentContext`) |
| Bloqueia     | Auth 19 (invalida os códigos de recuperação nesta rota), Auth 20 (tela) |
| Referência   | [acordo do `auth`](../../../docs/auth/ACORDO.md) decisões 2.4 e 3.3; L8, L9, L10, L14 e L15 |

> **Revisão 4 (2026-12-28) — [CORE-04](../../core/completed/SPEC-04-EMAIL-LAYOUT-CORE.md):** `password_changed_email` usa `compose_email`; 'Não responda' sai do corpo e vai para o rodapé do layout.

> **Revisão 3 (2026-12-12) — sessões apagadas, não revogadas (decisão do usuário, achado na verificação no navegador):** `revoke_user_tokens_except` (§6.2) virou `delete_user_tokens_except(session, user_id, keep_token_hash | None)`: as outras sessões são **apagadas**, e sem cookie (L8) todas são. Com `revoked_at`, o refresh do outro aparelho depois de 30 s era lido como roubo (Spec 06, `refresh_token_reuse_detected`) e derrubava todas as sessões do usuário, a que devia continuar aberta inclusive. Token apagado = sessão desconhecida (`SESSION_INVALID`), sem alarme. Casos 02 e 03 esperam as linhas apagadas (a que fica, com `revoked_at` nulo); teste novo: o outro aparelho renova (`401`) e a sessão mantida continua renovando (`200`). Aprendizado: [revoked-session-reuse](../../../docs/auth/learn/2026-12-12-revoked-session-reuse-kills-kept-session.md).

> **Revisão 2 (2026-12-12) — Auth 19 (L6):** `service.change_own_password` ganhou `repository.revoke_open_reset_codes` no passo 5, depois de trocar o hash, para invalidar os códigos de recuperação abertos. Caso 40 da Auth 19 em `test_own_password_change.py`.

> **Revisão 1 (2026-12-12) — implementação:** sem desvios do contrato. Fora da lista (arquivos de apoio): o teste do caso 13 e o do 16 conferem o `user_id` pelo atributo do registro de log (`record.user_id`), não pelo texto formatado, porque o `extra` não entra no `caplog.text`; um teste a mais cobre o cookie de outro usuário (§6.2: o filtro por `user_id` o torna inofensivo). Os helpers `create_company`, `create_member`, `bearer` e `issue_refresh_token` vêm de `tests/modules/team/conftest.py` por `from tests.modules.team.conftest import ...`, como nos testes do `sales`.

---

## 1. Objetivo

Permitir que qualquer usuário logado troque a própria senha informando a senha atual. A sessão em uso continua aberta e todas as outras são encerradas (2.4). Se o usuário for admin, recebe por e-mail o aviso "Sua senha foi alterada" (L10).

## 2. Escopo

**Dentro do escopo**
- `POST /api/v1/auth/me/password`.
- Caso de uso `change_own_password`, consulta que revoga as sessões menos a atual e os erros novos.
- Módulo `auth/emails.py` com o aviso de senha alterada e o envio em background com log de falha.

**Fora do escopo**
- Invalidar os códigos de recuperação abertos (L6): a tabela nasce na Auth 19, que acrescenta isso a esta rota.
- Limite de tentativas da senha atual (acordo §7).
- Tela: Auth 20.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/router.py` | alterar | Rota `POST /me/password` (§6.5) |
| `backend/src/modules/auth/service.py` | alterar | `change_own_password` e `OwnPasswordChanged` (§6.3) |
| `backend/src/modules/auth/database/repository.py` | alterar | `revoke_user_tokens_except` (§6.2) |
| `backend/src/modules/auth/schema.py` | alterar | `ChangeOwnPasswordRequest` (§5) |
| `backend/src/modules/auth/errors.py` | alterar | `invalid_current_password`, `password_same_as_current` (§6.1) |
| `backend/src/modules/auth/emails.py` | criar | `password_changed_email`, `send_auth_email` (§6.4) |
| `backend/src/modules/auth/README.md` | alterar | Linha `emails.py` na tabela |
| `backend/tests/modules/auth/test_own_password_change.py` | criar | Casos 01 a 16 |
| `backend/tests/modules/auth/test_auth_emails.py` | criar | Casos 17 a 20 |

Conferido no código: `credentials.py` (`verify_user_password` recusa sessão inválida com o tempo de uma senha errada), `repository.get_user_for_update` (com `populate_existing`), `repository.revoke_all_user_tokens`, `security/tokens.hash_refresh_token`, `security/cookies.read_refresh_cookie`, `dependencies.verify_origin` e `CurrentContext`, `errors.password_reused` (mensagem da senha **provisória**: continua só na Spec 14). Nenhum símbolo existente muda; nenhum teste existente quebra. `public.py` não muda (`tests/test_architecture.py` confere a lista).

## 4. Contrato da API

### `POST /api/v1/auth/me/password`

| Item | Valor |
|------|-------|
| Autenticação | `Authorization: Bearer <access_token>` (`CurrentContext`, qualquer papel) **e** `verify_origin` (a rota lê o cookie do refresh, L14) |
| Cookie | `refresh_token` (opcional): identifica a sessão que fica aberta |
| Corpo | `{ "current_password": "...", "new_password": "..." }` |
| Sucesso | `204`, sem corpo. A sessão atual continua; o access token atual continua válido |

| Situação | Status | `code` | `field` | Mensagem |
|----------|--------|--------|---------|----------|
| Senha atual errada, ou a sessão já não vale (usuário, vínculo ou empresa desativados, senha provisória pendente) | 422 | `INVALID_PASSWORD` | `current_password` | "Senha atual incorreta." |
| Senha nova igual à atual | 422 | `PASSWORD_REUSED` | `new_password` | "A nova senha precisa ser diferente da senha atual." |
| Senha nova fora da política, campo faltando ou extra | 422 | `VALIDATION_ERROR` | por campo | do `Password` (CORE e Spec 03) |
| Sem Bearer ou Bearer inválido | 401 | `ACCESS_TOKEN_INVALID` | — | — |
| `Origin` fora de `CORS_ORIGINS` | 403 | `ORIGIN_NOT_ALLOWED` | — | — |

- `422` e não `401` na senha errada: um `401` com outro código não renova a sessão no cliente, mas a regra do contrato reserva `401` para autenticação; aqui é regra de um campo (`api-contract.md` §5.3), como o `INVALID_PASSWORD` do estorno.
- Sessões: com o cookie, revoga todos os refresh tokens do usuário **menos** o do cookie; sem o cookie, revoga todos (L8). Outros aparelhos caem no próximo refresh, em até 15 min (F7).

## 5. Schemas

```python
class ChangeOwnPasswordRequest(BaseModel):
    """The current password is only compared (like the login): no creation policy on it."""

    model_config = ConfigDict(extra="forbid")

    current_password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)]
    new_password: Password
```

Nome com `Request` (regra `api-contract.md` §3). Sem schema de saída (`204`).

## 6. Especificação técnica

### 6.1. `errors.py`

```python
# --- own password change (Auth 18) -----------------------------------------------------------


def invalid_current_password() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="INVALID_PASSWORD",
        message="Senha atual incorreta.",
        field="current_password",
    )


def password_same_as_current() -> AppError:
    # Same code as the first access (Spec 14); the message names the current password
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="PASSWORD_REUSED",
        message="A nova senha precisa ser diferente da senha atual.",
        field="new_password",
    )
```

### 6.2. `repository.py`

```python
async def revoke_user_tokens_except(
    session: AsyncSession, user_id: uuid.UUID, keep_token_hash: str
) -> None:
    """Every open session of the user but the one of this cookie (Auth 18)."""
    await session.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.token_hash != keep_token_hash,
        )
        .values(revoked_at=func.now(), updated_at=func.now())
    )
```

O filtro por `user_id` torna inofensivo um cookie de outro usuário: ele simplesmente não está entre os tokens revogados.

### 6.3. `service.py`

```python
@dataclass(frozen=True, slots=True)
class OwnPasswordChanged:
    """What the router needs for the notice e-mail, sent after the commit (L10)."""

    user_id: uuid.UUID
    name: str
    email: str
    changed_at: datetime
    notify: bool


async def change_own_password(
    session: AsyncSession,
    ctx: SecurityContext,
    data: ChangeOwnPasswordRequest,
    raw_refresh_token: str | None,
) -> OwnPasswordChanged:
    """New password for the signed-in user. Keeps this session, ends the others (agreement 2.4)."""
    # 1. Hash before any lock (Argon2 is slow).
    new_hash = await hash_password(data.new_password)

    # 2. Lock the user: two changes at once run one after the other, and the second one
    #    then fails on the current password (case 15).
    user = await repository.get_user_for_update(session, ctx.user_id)

    # 3. Current password plus session validity, with the time of a real check (Auth 16).
    valid = user is not None and await verify_user_password(
        session, user_id=ctx.user_id, company_id=ctx.company_id, password=data.current_password
    )
    if not valid:
        raise invalid_current_password()

    # 4. Not the same password again.
    same, _ = await verify_password(data.new_password, user.password_hash)
    if same:
        raise password_same_as_current()

    # 5. Password, then every other session out (L8 without the cookie).
    user.password_hash = new_hash
    if raw_refresh_token:
        await repository.revoke_user_tokens_except(session, user.id, hash_refresh_token(raw_refresh_token))
    else:
        await repository.revoke_all_user_tokens(session, user.id)

    await session.commit()
    logger.info("password_changed", extra={"user_id": str(user.id)})
    return OwnPasswordChanged(
        user_id=user.id,
        name=user.name,
        email=user.email,
        changed_at=datetime.now(UTC),
        notify=ctx.role == CompanyRole.ADMIN,
    )
```

- O papel vem do token (`ctx.role`). Um admin rebaixado há menos de 15 min ainda recebe o aviso: sem prejuízo, porque o e-mail é dele.
- Duas verificações Argon2 com a linha do usuário travada: aceitável para uma ação rara de um único usuário (mesmo critério da Team 03 §6.4).
- `verify_user_password` pode fazer o rehash transparente da senha **atual**; o passo 5 sobrescreve o hash de qualquer jeito.
- Imports novos no `service.py`: `uuid`, `SecurityContext` de `dependencies`, `verify_user_password` de `credentials`, `ChangeOwnPasswordRequest` e os dois erros.

### 6.4. `emails.py`

```python
"""E-mails of the auth module (Auth 18 and 19). Text shown to the user in PT-BR."""

import html
import logging
import uuid
from datetime import datetime, timedelta, timezone

from src.core.email import EmailMessage, EmailSender, EmailSendError

logger = logging.getLogger(__name__)

# Brazil has no daylight saving time since 2019: a fixed offset needs no tz database
BRASILIA = timezone(timedelta(hours=-3))


def _first_name(name: str) -> str:
    return name.split()[0] if name.strip() else name


def password_changed_email(*, to: str, name: str, changed_at: datetime) -> EmailMessage:
    local = changed_at.astimezone(BRASILIA)
    when = f"{local:%d/%m/%Y} às {local:%H:%M}"
    first = _first_name(name)
    lines = [
        f"Olá, {first}.",
        f"A senha da sua conta no RistoApp foi alterada em {when} (horário de Brasília).",
        "Se foi você, não precisa fazer nada.",
        "Se não foi você, fale com o suporte do RistoApp o quanto antes.",
        "Este é um e-mail automático. Não responda.",
    ]
    return EmailMessage(
        to=to,
        subject="Sua senha do RistoApp foi alterada",
        text="\n\n".join(lines),
        html="".join(f"<p>{html.escape(line)}</p>" for line in lines),
    )


async def send_auth_email(
    sender: EmailSender, message: EmailMessage, *, user_id: uuid.UUID, failure_event: str
) -> None:
    """Background task: a provider failure is logged, never raised (agreement 3.4)."""
    try:
        await sender.send(message)
    except EmailSendError as exc:
        logger.warning(failure_event, extra={"user_id": str(user_id), "reason": str(exc)})
```

- `failure_event` desta spec: `password_changed_notice_failed` (amplia a lista da L15, mesma regra: só `user_id` e o motivo, que a CORE-03 garante sem dado pessoal).
- O HTML escapa o nome (`html.escape`): o nome é digitado pelo usuário.

### 6.5. `router.py`

```python
@router.post(
    "/me/password",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_origin)],
)
async def change_own_password(
    data: ChangeOwnPasswordRequest,
    ctx: CurrentContext,
    request: Request,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
    sender: EmailSender = Depends(get_email_sender),
) -> Response:
    """Origin check: the route reads the refresh cookie to keep the current session (L14)."""
    changed = await service.change_own_password(session, ctx, data, read_refresh_cookie(request))
    if changed.notify:
        background.add_task(
            emails.send_auth_email,
            sender,
            emails.password_changed_email(to=changed.email, name=changed.name, changed_at=changed.changed_at),
            user_id=changed.user_id,
            failure_event="password_changed_notice_failed",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

- O FastAPI anexa as `BackgroundTasks` à `Response` devolvida pela rota quando ela não tem `background` próprio. O caso 11 prova que o envio acontece.
- O envio roda depois da resposta e do commit: a demora do provedor não atrasa a tela (3.4).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `422 INVALID_PASSWORD` também quando a sessão já não vale | Mesmo critério da Auth 16 (D3): não revela o estado da conta; o próximo refresh desloga |
| D2 | Trava do usuário antes de conferir a senha atual | Duas trocas simultâneas não passam com a mesma senha atual |
| D3 | `password_same_as_current` como fábrica nova, com o código `PASSWORD_REUSED` | Mesmo significado, mesmo código (`api-contract.md` §5.2); a mensagem da Spec 14 fala da senha provisória |
| D4 | Horário de Brasília por deslocamento fixo | A imagem do backend não traz banco de fusos; o Brasil não tem horário de verão desde 2019 |
| D5 | Evento de falha `password_changed_notice_failed` | Distingue a falha do aviso da falha do código (L15 ampliada) |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Rota no Swagger (`/docs`) com `204` e o corpo `ChangeOwnPasswordRequest`.
- [x] Sessão atual mantida e as outras revogadas (caso 02); sem cookie, todas (caso 03).
- [x] Aviso por e-mail só para admin, depois do commit, sem atrasar a resposta (casos 11, 12 e 16).
- [x] Nenhuma senha nem e-mail em claro nos logs capturados (caso 13).
- [x] `tests/test_architecture.py` verde (`public.py` inalterado).
- [x] Casos da §10 passando; suíte completa do backend verde. _(Casos 01 a 20 passando em testes parciais: 22 testes novos e 62 existentes que a spec toca. A suíte completa roda uma vez no fim da série, a pedido do usuário.)_

## 10. Casos de teste

`backend/tests/modules/auth/test_own_password_change.py`. Usa `create_company`, `create_member`, `bearer` e `issue_refresh_token` de `tests/modules/team/conftest.py`, com `password_hash=await hash_password("Senha@2026")`, `Origin: http://localhost:5173` e o cookie enviado explicitamente (padrão do `test_logout.py`). E-mails pela fixture `email_outbox` (CORE-03).

| # | Caso | Esperado |
|---|------|----------|
| 01 | Admin troca com a senha atual certa | `204`; `verify_password("Nova@2026x", hash)` verdadeiro; a antiga não confere mais |
| 02 | Três sessões abertas (A, B, C), cookie = A | A continua aberta; B e C com `revoked_at` preenchido |
| 03 | Sem cookie | Todas as sessões do usuário revogadas |
| 04 | Senha atual errada | `422 INVALID_PASSWORD`, `field = current_password`; hash e sessões intactos |
| 05 | Senha nova igual à atual | `422 PASSWORD_REUSED`, `field = new_password`, mensagem "diferente da senha atual"; nada muda |
| 06 | Senha nova com 7 caracteres | `422 VALIDATION_ERROR` com erro em `new_password` |
| 07 | Sem Bearer | `401 ACCESS_TOKEN_INVALID` |
| 08 | `Origin: http://evil.com` | `403 ORIGIN_NOT_ALLOWED`; nada muda |
| 09 | Usuário desativado com access token ainda válido | `422 INVALID_PASSWORD`; nada muda |
| 10 | Usuário com senha provisória pendente (`pending=True`) e access token válido | `422 INVALID_PASSWORD`; nada muda |
| 11 | Admin troca a senha | Uma mensagem em `email_outbox`: `to` = e-mail do usuário, assunto "Sua senha do RistoApp foi alterada" |
| 12 | `stockist` e `cook` trocam a senha | `204` e `email_outbox` vazio |
| 13 | `caplog` dos casos 01, 04 e 11 | Evento `password_changed` com `user_id`; nenhuma das senhas e nenhum e-mail no texto capturado |
| 14 | Corpo com campo extra (`"role": "admin"`) | `422 VALIDATION_ERROR` |
| 15 | Duas trocas simultâneas com a mesma senha atual, em duas conexões (padrão do caso 39 de `test_change_password.py`) | Uma `204`, a outra `422 INVALID_PASSWORD`; o hash final é o da que passou |
| 16 | Admin com `get_email_sender` sobrescrito por um motor que levanta `EmailSendError` | `204`; senha trocada; log `password_changed_notice_failed` com `user_id` |

`backend/tests/modules/auth/test_auth_emails.py`:

| # | Caso | Esperado |
|---|------|----------|
| 17 | `password_changed_email` com `changed_at = 2026-12-11T13:05:00Z` | Texto com "11/12/2026 às 10:05 (horário de Brasília)" |
| 18 | Nome "Helena Martins" | Saudação "Olá, Helena." |
| 19 | Nome com `<script>` | HTML escapado (`&lt;script&gt;`); texto sem alteração |
| 20 | `send_auth_email` com motor que falha | Não levanta; log com o `failure_event` informado e `user_id` |
