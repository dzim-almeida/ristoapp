# Spec 06 — Refresh com Rotação (RTR)

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 5                        |
| Camada       | Backend (FastAPI)                                         |
| Dependências | Specs 01 a 05                                             |
| Bloqueia     | Specs 07, 09, 12                                          |
| Referência   | RFC — Seções 3.2 (RTR), 4 (`POST /auth/refresh`), 7 (F5 e concorrência) |

> **Revisão 1 (2026-09-24) — envelope de respostas ([Spec CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** o `POST /refresh` usa `response_model=SuccessResponse[AuthResponse]` e devolve `SuccessResponse(data=...)`. Os erros (`SESSION_INVALID`, `REFRESH_RACE`, `ORIGIN_NOT_ALLOWED`) saem no envelope `{"success": false, "error": {...}}`. A chamada direta a `app_error_handler(request, exc)` da seção 6.8 continua válida (mesmo nome e assinatura em `src/core/errors.py`). Nos testes, ler `body["data"]` e `body["error"]["code"]`.

> **Revisão 2 (2026-09-24) — cookies no router (decisão do usuário):** para cumprir a regra de backend §2, o service **não** recebe `Request` nem `Response`. O router lê o cookie (`read_refresh_cookie`) e passa o valor cru ao service; o service devolve um `IssuedSession` (`auth: AuthResponse`, `refresh_token`, `refresh_expires_at`, `persistent`), e o router grava o cookie (`set_refresh_cookie`) ou o apaga (`clear_refresh_cookie`). O contrato HTTP não muda. Os trechos de código desta spec que passam `request`/`response` ao service valem como referência de comportamento, não de assinatura.


> **Revisão 3 (2026-09-24) — implementação:** consequências da Revisão 2: o service recebe o token cru e o `client_ip` (o router lê `X-Forwarded-For` ou o IP da conexão) e devolve `IssuedSession`; o router captura o `AppError`, monta a resposta de erro com `app_error_handler` e apaga o cookie em `SESSION_INVALID`. Os `Cache-Control` manuais da §6.8 não foram escritos: o middleware antecipado na Spec 04 já cobre `/api/v1/auth/*`. O caso 16 usa sessões reais (com commit) no banco de testes, porque a conexão única com rollback não permite exercitar o `FOR UPDATE` entre duas requisições; os registros criados são removidos ao final.

> **Revisão 4 (2026-10-01) — acesso encerrado não é corrida nem roubo ([Team 03](../../team/completed/SPEC-03-MEMBER-LIFECYCLE-TEAM.md), decisão do usuário):** quando o token apresentado já está revogado, o refresh confere antes o contexto da sessão (`get_session_context`). Se o usuário, o vínculo ou a empresa não estão mais ativos, responde `401 SESSION_INVALID` direto, sem `REFRESH_RACE` e sem o tratamento de reuso. Motivo: a desativação de um membro (Team 03) revoga as sessões dele de propósito.
---

> **Revisão 5 (2026-10-01) — nova senha provisória encerra a sessão ([Team 05](../../team/completed/SPEC-05-FRONT-ADD-MEMBER-TEAM.md), verificação ponta a ponta; decisão do usuário):** depois de `POST /team/members/{id}/temporary-password`, o refresh do funcionário respondia `409 REFRESH_RACE` por 30 s e, depois, `401` com o alarme `refresh_token_reuse_detected`, falso: o vínculo continuava ativo, e a Revisão 4 não se aplicava. O `get_session_context` passa a exigir `users.must_change_password = false`: quem espera trocar a senha provisória não tem sessão (o login só dá a etapa de troca, Spec 14). Efeito nos dois caminhos do refresh: token revogado → `401 SESSION_INVALID` sem alarme; token ainda válido → revogado e `401`. Testes em `test_refresh.py`.

> **Revisão 6 (2026-12-02):** [Auth 21](./SPEC-21-PASSWORD-SESSIONS-AUTH.md) D1: `refresh_tokens.revoke_reason` registra o motivo de cada revogação, e a detecção de reuso só vale para token girado (`rotated`) ou revogado antes da coluna (nulo). Revogação intencional (logout, encerrada pelo usuário, senha trocada, acesso tirado) responde `401 SESSION_INVALID` sem derrubar as outras sessões.

## 1. Objetivo

Criar o endpoint `POST /api/v1/auth/refresh`, usado em duas situações:

1. **Access token expirado:** o interceptor do frontend recebe `401` e pede um token novo.
2. **Recarregar a página (F5):** o access token some da memória e o frontend restaura a sessão a partir do cookie.

A cada uso, o refresh token atual é revogado e um novo é emitido (*Refresh Token Rotation*). Se um token já revogado for reapresentado, todas as sessões do usuário são encerradas.

## 2. Decisão: `/auth/refresh` devolve o `AuthResponse` completo

A RFC previa que o refresh devolvesse só o `access_token`. Esta spec muda o contrato: o refresh devolve o **mesmo `AuthResponse`** do login e do cadastro, com `user` e `company`.

**Motivo:** depois de um F5, o frontend perde tudo o que estava na memória, não só o token. Sem `user` e `company`, ele não teria como mostrar o nome do usuário, o nome do restaurante nem aplicar as permissões do `role`. A alternativa seria um endpoint `GET /auth/me`, o que custaria uma requisição a mais em todo F5.

**Efeito colateral positivo:** o `role` é relido do banco a cada refresh. Se o admin mudar o papel de um funcionário, a mudança vale no próximo refresh (no máximo 15 a 30 minutos), sem exigir novo login.

## 3. Escopo

**Dentro do escopo**
- Rotação do refresh token.
- Detecção de reuso com revogação de todas as sessões do usuário.
- Tolerância a refresh simultâneo em várias abas.
- Revalidação de usuário, vínculo e empresa a cada refresh.
- Verificação de `Origin` nas rotas que usam o cookie.
- Remoção do cookie nas respostas de sessão inválida.

**Fora do escopo**
- Logout (Spec 07).
- Interceptor e fila de refresh no frontend (Spec 09).
- Inicialização da aplicação no F5 (Spec 12).
- Tela de "sessões ativas" para o usuário encerrar dispositivos (futuro).

---

## 4. Arquivos afetados

```
backend/src/modules/auth/
├── constants.py                 # ALTERAR — REFRESH_REUSE_GRACE_SECONDS
├── errors.py                    # ALTERAR — session_invalid, refresh_race, origin_not_allowed
├── dependencies.py              # CRIAR — verify_origin
├── router.py                    # ALTERAR — POST /refresh
├── service.py                   # ALTERAR — refresh()
└── database/
    └── repository.py            # ALTERAR — consultas com lock e revogação em massa
```

---

## 5. Contrato da API

### `POST /api/v1/auth/refresh`

**Request:** sem corpo. O refresh token vai no cookie `HttpOnly`, enviado automaticamente pelo navegador.

**Response `200 OK`:** `AuthResponse` (mesmo formato do login), mais `Set-Cookie` com o **novo** refresh token.

**Erros**

| Status | `code` | Quando | Cookie |
|--------|--------|--------|--------|
| `401` | `SESSION_INVALID` | Sem cookie, token desconhecido, expirado, reutilizado, ou usuário/vínculo/empresa desativados | **Removido** |
| `409` | `REFRESH_RACE` | Token rotacionado há poucos segundos por outra aba | **Mantido** |
| `403` | `ORIGIN_NOT_ALLOWED` | Header `Origin` presente e fora de `CORS_ORIGINS` | Mantido |

Todas as respostas (sucesso e erro) levam `Cache-Control: no-store`, para que nenhum proxy ou cache do navegador guarde tokens.

**O frontend trata assim:**
- `200` → atualiza token, usuário e empresa na store.
- `401 SESSION_INVALID` → limpa a store e vai para `/login`.
- `409 REFRESH_RACE` → espera um instante e tenta o refresh **uma vez** de novo (detalhes na Spec 09).

---

## 6. Especificação técnica

### 6.1. Fluxo do `service.refresh()`

```python
async def refresh(
    session: AsyncSession,
    request: Request,
    response: Response,
    device_info: str | None,
) -> AuthResponse:
    raw = read_refresh_cookie(request)
    if not raw:
        raise session_invalid()

    # 1. Busca com lock de linha: requisições simultâneas com o mesmo token
    #    esperam a primeira terminar, em vez de rotacionarem em paralelo.
    token = await repository.get_refresh_token_for_update(session, hash_refresh_token(raw))
    if token is None:
        raise session_invalid()

    now = datetime.now(UTC)

    # 2. Token já revogado.
    if token.revoked_at is not None:
        if now - token.revoked_at <= timedelta(seconds=REFRESH_REUSE_GRACE_SECONDS):
            raise refresh_race()
        await _handle_reuse(session, request, token)
        raise session_invalid()

    # 3. Token expirado.
    if token.expires_at <= now:
        raise session_invalid()

    # 4. Revalida usuário, vínculo e empresa da sessão.
    context = await repository.get_session_context(session, token.user_id, token.company_id)
    if context is None:
        token.revoked_at = now
        await session.commit()
        raise session_invalid()
    user, member, company = context

    # 5. Rotação: revoga o atual e emite um novo, herdando is_persistent.
    token.revoked_at = now
    result = await start_session(
        session, response,
        user=user, company=company, role=CompanyRole(member.role),
        persistent=token.is_persistent, device_info=device_info,
    )
    await session.commit()
    return result
```

### 6.2. Lock de linha

```python
async def get_refresh_token_for_update(
    session: AsyncSession, token_hash: str
) -> RefreshToken | None:
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
    return await session.scalar(stmt)
```

Sem o `FOR UPDATE`, duas requisições com o mesmo token poderiam ler "não revogado" ao mesmo tempo e **as duas** emitiriam um token novo. O usuário ficaria com duas sessões válidas saindo de uma só, o que anula a rotação. Com o lock, a segunda requisição espera o commit da primeira e então enxerga o token já revogado.

### 6.3. Várias abas abertas (`REFRESH_RACE`)

A fila de refresh do frontend (RFC, seção 7.2) resolve o problema **dentro de uma aba**. Mas o cookie é compartilhado entre todas as abas do navegador. Com duas abas abertas, os access tokens das duas expiram juntos, e as duas pedem refresh quase no mesmo instante, com o mesmo cookie.

Sem tratamento, a segunda aba seria confundida com um ataque de reuso, e **todas as sessões do usuário seriam derrubadas**. Na cozinha, com o painel aberto em mais de uma aba ou janela, isso aconteceria com frequência.

**Solução:** uma janela de tolerância.

```python
# constants.py
REFRESH_REUSE_GRACE_SECONDS = 30
```

| Token revogado há... | Interpretação | Resposta |
|----------------------|---------------|----------|
| Até 30 segundos | Outra aba acabou de rotacionar | `409 REFRESH_RACE`, cookie **mantido** |
| Mais de 30 segundos | Reuso suspeito (possível roubo) | Revoga tudo, `401 SESSION_INVALID`, cookie removido |

**Por que isso funciona:** quando a aba A rotaciona, a resposta dela grava o cookie novo no navegador. A aba B recebe `409`, espera um instante e tenta de novo. Na segunda tentativa, o navegador já envia o cookie novo gravado pela aba A, e o refresh funciona.

**Por que o cookie não é removido no `409`:** nesse momento, o cookie no navegador provavelmente já é o novo, gravado pela aba A. Removê-lo derrubaria a sessão que acabou de ser renovada.

**Por que a janela não abre brecha:** dentro dos 30 segundos, o token revogado não gera token novo, só o `409`. Um atacante com um token roubado não ganha nada nesse intervalo, e depois dele o reuso é detectado normalmente.

### 6.4. Reuso detectado

```python
async def _handle_reuse(session: AsyncSession, request: Request, token: RefreshToken) -> None:
    await repository.revoke_all_user_tokens(session, token.user_id)
    await session.commit()
    logger.warning(
        "refresh_token_reuse_detected",
        extra={
            "user_id": str(token.user_id),
            "token_id": str(token.id),
            "device_info": token.device_info,
            "client_ip": request.headers.get("x-forwarded-for", request.client.host if request.client else None),
        },
    )
```

```python
async def revoke_all_user_tokens(session: AsyncSession, user_id: uuid.UUID) -> None:
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=func.now(), updated_at=func.now())
    )
```

- **Encerra todas as sessões do usuário, em todos os dispositivos e empresas.** É a leitura da RFC para "invalidar toda a árvore de tokens". Não há rastreamento de "família" de tokens por sessão, então a medida atinge o usuário inteiro. É mais drástica, mas mais simples e mais segura.
- **O `commit` acontece antes de lançar o erro.** Sem ele, a revogação seria desfeita junto com a transação quando a exceção subisse.
- **`updated_at` é atualizado explicitamente.** O `onupdate` do `TimestampMixin` só age quando o ORM atualiza um objeto carregado, não em um `UPDATE` em massa como este (Spec 02, decisão D7).
- **O log registra o evento, nunca o token.** É o único sinal de que um token pode ter sido roubado, e deve ser fácil de achar nos logs do Render.

### 6.5. Revalidação da sessão

```python
async def get_session_context(
    session: AsyncSession, user_id: uuid.UUID, company_id: uuid.UUID
) -> tuple[User, CompanyMember, Company] | None:
    stmt = (
        select(User, CompanyMember, Company)
        .join(CompanyMember, CompanyMember.user_id == User.id)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            User.id == user_id,
            Company.id == company_id,
            User.is_active.is_(True),
            CompanyMember.is_active.is_(True),
            Company.is_active.is_(True),
        )
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1], row[2]) if row else None
```

A sessão continua na **mesma empresa** gravada no token (`refresh_tokens.company_id`), e não na "primeira empresa" do login. Assim, quando existir a troca de empresa, o refresh não joga o usuário de volta para a empresa inicial.

| Mudança feita pelo admin | Efeito no próximo refresh |
|--------------------------|---------------------------|
| Troca o `role` do funcionário | Novo `role` no token e na resposta |
| Desativa o vínculo do funcionário | `401`, funcionário vai para o login e vê `NO_ACTIVE_COMPANY` |
| Desativa a empresa | `401` para todos os usuários da empresa |
| Desativa a conta do usuário | `401`, e o login mostra `ACCOUNT_DISABLED` |

O refresh responde sempre `401 SESSION_INVALID` nesses casos, sem detalhar o motivo. O frontend manda para o login, e é lá que a mensagem específica aparece.

### 6.6. Duração da sessão

O token novo recebe um prazo **completo** a partir do refresh (sessão deslizante):

| `is_persistent` | Novo `expires_at` | Efeito |
|-----------------|-------------------|--------|
| `true` | Agora + 30 dias | Quem usa o sistema ao menos uma vez a cada 30 dias não precisa fazer login de novo |
| `false` | Agora + 7 dias | Cookie continua de sessão |

**Alternativa não adotada:** manter o `expires_at` original do login, forçando novo login a cada 7 ou 30 dias mesmo para quem usa todo dia. É mais restritivo, mas atrapalharia a rotina de cozinha. Se a política mudar, basta passar o `expires_at` do token atual para o `start_session` em vez de recalcular.

### 6.7. Verificação de `Origin` — `src/modules/auth/dependencies.py`

As rotas que dependem só do cookie (`/refresh` e `/logout`) ficam expostas a requisições disparadas por outros sites (CSRF), principalmente com `SameSite=None` (Spec 01, opção A). O CORS impede que o outro site **leia** a resposta, mas não impede que a requisição chegue ao servidor e rotacione o token.

```python
async def verify_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin is not None and origin not in get_settings().cors_origins_list:
        raise origin_not_allowed()
```

- Navegadores atuais sempre enviam `Origin` em `POST`. Se ele existe e não é uma origem permitida, a requisição é recusada.
- Requisições **sem** `Origin` são aceitas. Vêm de ferramentas como `curl`, testes automatizados e o Swagger local, que não carregam cookies de outro site.
- Aplicado em `/refresh` (esta spec) e `/logout` (Spec 07). Login e cadastro não precisam: eles não usam o cookie para autenticar.

### 6.8. Router

A remoção do cookie precisa ir **na resposta de erro**. O handler de `AppError` (Spec 04) cria uma resposta nova, então o cookie apagado no `response` injetado se perderia. Por isso o `/refresh` monta a resposta de erro ele mesmo:

```python
@router.post("/refresh", response_model=AuthResponse, dependencies=[Depends(verify_origin)])
async def refresh(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    try:
        return await service.refresh(session, request, response, get_device_info(request))
    except AppError as exc:
        error_response = await app_error_handler(request, exc)
        error_response.headers["Cache-Control"] = "no-store"
        if exc.code == "SESSION_INVALID":
            clear_refresh_cookie(error_response)
        return error_response
```

### 6.9. Erros — `src/modules/auth/errors.py`

```python
def session_invalid() -> AppError:
    return AppError(
        status.HTTP_401_UNAUTHORIZED,
        "SESSION_INVALID",
        "Sua sessão expirou. Faça login novamente.",
    )


def refresh_race() -> AppError:
    return AppError(
        status.HTTP_409_CONFLICT,
        "REFRESH_RACE",
        "A sessão foi renovada em outra aba. Tente novamente.",
    )


def origin_not_allowed() -> AppError:
    return AppError(
        status.HTTP_403_FORBIDDEN,
        "ORIGIN_NOT_ALLOWED",
        "Origem da requisição não permitida.",
    )
```

---

## 7. Critérios de aceite

- [x] Refresh com cookie válido retorna `200`, `AuthResponse` completo e `Set-Cookie` com um token **diferente** do enviado.
- [x] Depois do refresh, o token antigo tem `revoked_at` preenchido e o novo existe no banco.
- [x] O token novo herda `is_persistent` e `company_id` do antigo.
- [x] Com `is_persistent = true`, o cookie novo tem `Max-Age`; com `false`, continua sem `Max-Age`.
- [x] O `role` retornado é o atual do banco, mesmo que tenha mudado depois do login.
- [x] Sem cookie, com token desconhecido ou expirado: `401 SESSION_INVALID` e cookie removido.
- [x] Token revogado há até 30 segundos: `409 REFRESH_RACE`, cookie mantido, nenhuma sessão revogada.
- [x] Token revogado há mais de 30 segundos: todas as sessões do usuário revogadas, `401 SESSION_INVALID`, cookie removido e evento registrado no log.
- [x] Usuário, vínculo ou empresa desativados: token revogado, `401 SESSION_INVALID`, cookie removido.
- [x] Duas requisições simultâneas com o mesmo token resultam em um `200` e um `409`, nunca em dois `200`.
- [x] `Origin` fora da lista: `403 ORIGIN_NOT_ALLOWED`, nada alterado no banco.
- [x] Todas as respostas têm `Cache-Control: no-store`.
- [x] Nenhum log contém o refresh token em texto ou o hash dele.

## 8. Casos de teste

Arquivo: `tests/modules/auth/test_refresh.py`. Mesmo setup das Specs 04 e 05. Para simular o tempo, gravar `revoked_at` e `expires_at` diretamente no banco com valores no passado.

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Cookie válido | `200`, `AuthResponse`, novo `Set-Cookie` |
| 02 | Conferir banco após o caso 01 | Token antigo revogado, novo token com mesmo `company_id` |
| 03 | Token original com `is_persistent = true` | Novo token `is_persistent = true`, cookie com `Max-Age` |
| 04 | Token original com `is_persistent = false` | Novo token `is_persistent = false`, cookie sem `Max-Age` |
| 05 | `role` alterado no banco após o login | Resposta e JWT com o novo `role` |
| 06 | Sem cookie | `401 SESSION_INVALID`, cookie removido |
| 07 | Cookie com valor aleatório | `401 SESSION_INVALID`, cookie removido |
| 08 | Token com `expires_at` no passado | `401 SESSION_INVALID` |
| 09 | Token revogado há 5 segundos | `409 REFRESH_RACE`, sem `Set-Cookie`, outras sessões intactas |
| 10 | Token revogado há 5 minutos | `401`, todas as sessões do usuário revogadas |
| 11 | Caso 10 — conferir log | Evento `refresh_token_reuse_detected` com `user_id`, sem o token |
| 12 | Caso 10 — sessões de outro usuário | Intactas |
| 13 | Usuário desativado | `401`, token revogado |
| 14 | Vínculo desativado | `401`, token revogado |
| 15 | Empresa desativada | `401`, token revogado |
| 16 | Duas requisições simultâneas com o mesmo cookie | Uma `200`, outra `409` |
| 17 | Refresh em sequência: token A → B → C | Cada refresh funciona com o cookie devolvido pelo anterior |
| 18 | Reapresentar A depois de 1 minuto (após A → B → C) | `401`, B e C também revogados |
| 19 | `Origin: https://site-malicioso.com` | `403 ORIGIN_NOT_ALLOWED`, token não rotacionado |
| 20 | `Origin` igual a uma das `CORS_ORIGINS` | `200` |
| 21 | Sem header `Origin` | `200` |
| 22 | Qualquer resposta | `Cache-Control: no-store` |