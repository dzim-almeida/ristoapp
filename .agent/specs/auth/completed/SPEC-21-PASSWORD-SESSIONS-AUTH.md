# Auth 21 — Troca de senha logado e gestão das sessões

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 05–07 (sessão, refresh com rotação e detecção de reuso, logout), Auth 14 (`PASSWORD_REUSED`), Auth 20 (`/me`) |
| Bloqueia     | Telas Senha e Segurança e Sessões Ativas (frontend) |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 33 e 35; documento de origem RN-CFG-38–47, UC-CFG-10/11; Figma "02 · Senha e Segurança" (`1433:2531`) e "03 · Sessões Ativas" (`1433:2775`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02) — implementação:** (1) O caso 07 do `test_logout.py` (Auth 07) mudou de expectativa: com a D1, o refresh logo depois do logout responde `401 SESSION_INVALID`, não mais `409 REFRESH_RACE` (revisão na Auth 07). (2) Achado da revisão, corrigido: um cookie expirado não conta como sessão atual na troca de senha (teste a mais em `test_my_password.py`, provado falhando sem a correção). (3) A troca de senha confere a senha atual e gera o hash novo antes da trava; se o hash mudou entre a conferência e a trava (outra aba trocou antes), responde `CURRENT_PASSWORD_INVALID`. (4) Mensagens dos erros novos: `SESSION_NOT_FOUND` "Sessão não encontrada." e `CANNOT_END_CURRENT_SESSION` "Esta é a sessão atual. Para encerrá-la, use Sair." (a spec não fixava o texto). (5) **Não verificado — bloqueado pelo classificador:** o `alembic downgrade -1` da migração `94508acac7a3`; `upgrade head` e `alembic check` conferidos no banco local. (6) Limite de tentativas da senha atual segue fora (risco aceito, a registrar no `SUMMARY` do `auth` no fim da série).

> **Revisão 2 (2026-12-02):** Sobe-e-desce validado pela coordenadora em 2026-12-02 no banco local (`ristoapp_dev`, Postgres 16 do sistema, nunca o Neon), sobre `origin/feat/settings` em `e3d1eb5`: `upgrade` até o head, `alembic check` limpo, `downgrade -1` passo a passo pelas cinco migrações da série (com a recusa do caso 29 da Auth 18 sem alterar nada) e `upgrade head` de novo. Fecha o "não verificado" do `downgrade` registrado na implementação.

---

## 1. Objetivo

Permitir que o usuário logado troque a própria senha, mantendo a sessão atual e encerrando as demais, e que veja e encerre as sessões abertas em outros aparelhos (decisão 33). Isso inclui corrigir a detecção de reuso do refresh token. Hoje, um token revogado que volta é tratado como roubo e **encerra todas as sessões do usuário** (Auth 06). Com o encerramento remoto, o aparelho encerrado tentaria renovar e derrubaria também quem o encerrou.

## 2. Escopo

**Dentro do escopo**
- `POST /api/v1/auth/me/password`.
- `GET /api/v1/auth/sessions`, `DELETE /api/v1/auth/sessions/{session_id}` e `POST /api/v1/auth/sessions/end-others`.
- Coluna `refresh_tokens.revoke_reason` e detecção de reuso só para token **girado** (D1).
- Nome legível do aparelho a partir do `device_info` (user agent), sem dependência nova.

**Fora do escopo**
- Corte imediato do access token de quem foi encerrado: vale até expirar, no máximo 15 min (decisão 33; limite conhecido, Auth 08 §4.1).
- Limite de tentativas da senha atual: mesmo risco aceito do Auth 16. Fica registrado no `SUMMARY`.
- "Esqueci minha senha" na área logada: só texto e link de ajuda na tela (RN-CFG-47).
- Telas (spec de frontend de Minha Conta).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/database/model.py` | alterar | `RefreshToken.revoke_reason` e o enum `RevokeReason` |
| `backend/alembic/versions/<rev>_auth_add_refresh_token_revoke_reason.py` | criar | Coluna anulável e constraint de valores (§6.1) |
| `backend/src/modules/auth/database/repository.py` | alterar | Todas as revogações gravam o motivo; `list_active_sessions`, `get_active_session_for_update`, `revoke_other_sessions` |
| `backend/src/modules/auth/service.py` | alterar | `refresh`: reuso só com `revoke_reason` `rotated` ou nulo (D1); rotação grava `rotated` |
| `backend/src/modules/auth/sessions.py` | criar | `change_my_password`, `list_my_sessions`, `end_session`, `end_other_sessions`, `describe_device` |
| `backend/src/modules/auth/members.py` | alterar | `revoke_member_sessions` e a nova senha provisória gravam o motivo (`member_access`, `temporary_password`) |
| `backend/src/modules/auth/schema.py` | alterar | `ChangeMyPasswordRequest`, `SessionOut`, `EndOthersOut` |
| `backend/src/modules/auth/errors.py` | alterar | `current_password_invalid`, `password_same_as_current`, `session_not_found`, `cannot_end_current_session` |
| `backend/src/modules/auth/router.py` | alterar | Rotas do §4; `/sessions/end-others` antes de `/sessions/{session_id}` |
| `backend/src/modules/auth/README.md` | alterar | Linha de `sessions.py` |
| `backend/tests/modules/auth/test_my_password.py` | criar | Casos 1–9 |
| `backend/tests/modules/auth/test_my_sessions.py` | criar | Casos 10–20 |
| `backend/tests/modules/auth/test_refresh.py` | alterar | Casos 21–24 (reuso por motivo) |

## 4. Contrato da API

Todas com `CurrentContext` (qualquer cargo). O refresh token é lido do cookie, que o navegador envia em `/api/v1/auth/*` (`REFRESH_COOKIE_PATH`), e identifica a **sessão atual**.

### 4.1. `POST /api/v1/auth/me/password`

```json
{ "current_password": "********", "new_password": "********" }
```

- `current_password`: até 128 caracteres; confere com Argon2id (`verify_password`).
- `new_password`: tipo `Password` (8 a 128, não só espaços).
- A confirmação ("Confirme a nova senha") é conferida só na tela.

**Sucesso `200`:** `SuccessResponse[AuthResponse]`, com o access token novo, e grava o cookie novo (`_session_response`). Efeitos, numa transação:
1. Grava o hash novo.
2. Revoga **todas** as outras sessões do usuário (`revoke_reason = password_changed`).
3. Gira a sessão atual (`rotated`) e emite outra com o mesmo "Lembrar de mim". Sem cookie válido, emite uma sessão nova não persistente.
4. Log `password_changed`, só com o `user_id`.

**Erros**

| Situação | Resposta |
|----------|----------|
| Senha atual errada | `400 CURRENT_PASSWORD_INVALID`, campo `current_password`, "Senha atual incorreta." |
| Nova senha igual à atual | `422 PASSWORD_REUSED` (mesmo código da Auth 14), campo `new_password`, "A nova senha precisa ser diferente da senha atual." |
| Nova senha fora da regra | `422` no campo `new_password` |
| Conta desativada depois do login | `401 ACCESS_TOKEN_INVALID` (Auth 20 D2) |

### 4.2. `GET /api/v1/auth/sessions`

Lista as sessões ativas do usuário na empresa do contexto (token não revogado e não expirado), da mais recente para a mais antiga, com no máximo 50 itens. Sem paginação: o tamanho é limitado pela validade do token (`api-contract` §4.7).

```json
{
  "success": true,
  "data": [
    {
      "id": "4f1e…",
      "device_label": "Chrome · Windows",
      "last_activity_at": "2026-12-01T11:40:00Z",
      "expires_at": "2026-12-31T11:40:00Z",
      "is_current": true
    }
  ]
}
```

- `last_activity_at` é o `created_at` do token ativo. Cada renovação cria um token novo, então essa é a última renovação.
- `device_label`: §6.4. Sem user agent → "Aparelho desconhecido".
- O `id` é o do token ativo daquela sessão. Ele muda quando a sessão é renovada; a tela recarrega a lista depois de cada ação.

### 4.3. `DELETE /api/v1/auth/sessions/{session_id}`

- `204`: revoga a sessão (`ended_by_user`).
- `404 SESSION_NOT_FOUND`: id de outro usuário, de outra empresa, já revogado ou expirado. Nunca diz qual dos casos.
- `409 CANNOT_END_CURRENT_SESSION`: é a sessão atual. Para sair, a tela usa o logout (Auth 07).

### 4.4. `POST /api/v1/auth/sessions/end-others`

- `200` com `{ "ended": 2 }`: revoga todas as sessões ativas do usuário, menos a atual (`ended_by_user`).
- Sem cookie válido, não há sessão atual: revoga todas e devolve o número. O access token em uso continua valendo até expirar.

## 5. Schemas

```python
class ChangeMyPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)]
    new_password: Password


class SessionOut(BaseModel):
    id: uuid.UUID
    device_label: str
    last_activity_at: datetime
    expires_at: datetime
    is_current: bool


class EndOthersOut(BaseModel):
    ended: int
```

## 6. Especificação técnica

### 6.1. `revoke_reason`

```python
class RevokeReason(StrEnum):
    ROTATED = "rotated"                    # refresh (Spec 06): the only case where a return means reuse
    LOGOUT = "logout"                      # Spec 07
    REPLACED_BY_LOGIN = "replaced_by_login"  # login revokes the previous cookie of the browser (Spec 05)
    INVALID_CONTEXT = "invalid_context"    # refresh found the access gone (Spec 06 rev. 4)
    REUSE = "reuse"                        # _handle_reuse revoked every session
    MEMBER_ACCESS = "member_access"        # team: deactivated member (Team 03)
    TEMPORARY_PASSWORD = "temporary_password"  # team: new temporary password (Team 03)
    PASSWORD_CHANGED = "password_changed"  # Auth 21
    ENDED_BY_USER = "ended_by_user"        # Auth 21
```

- Coluna `revoke_reason: Mapped[str | None] = mapped_column(String(30))`, com `CheckConstraint` `revoke_reason IN (...)` (nome curto `revoke_reason_valid`).
- Migração: coluna anulável, **sem preenchimento**. Linhas antigas revogadas ficam com `NULL` e seguem a regra antiga (D1). O `downgrade` remove a constraint e a coluna.
- **Toda revogação existente passa a gravar o motivo** (as funções do repositório recebem o motivo como parâmetro obrigatório):
  - `service.login` (cookie anterior, linha 216): `replaced_by_login`;
  - `service.change_password` da senha provisória (Auth 14, linha 283): `password_changed`;
  - `service._handle_reuse` (linha 353): `reuse`;
  - `service.logout` (linha 376): `logout`;
  - `service.refresh`: `rotated` e `invalid_context`;
  - `members.set_member_active` e `revoke_member_sessions` (linhas 195 e 257): `member_access`;
  - `members.reset_temporary_password` (linha 231): `temporary_password`.

### 6.2. Detecção de reuso (`service.refresh`)

```python
if token.revoked_at is not None:
    if await repository.get_session_context(session, token.user_id, token.company_id) is None:
        raise session_invalid()
    # Only a rotated token coming back means a copy is in use (D1). A session ended on
    # purpose (logout, ended by the user, password changed) just ends.
    if token.revoke_reason not in (None, RevokeReason.ROTATED):
        raise session_invalid()
    if now - token.revoked_at <= timedelta(seconds=REFRESH_REUSE_GRACE_SECONDS):
        raise refresh_race()
    await _handle_reuse(session, token, client_ip)
    raise session_invalid()
```

### 6.3. `sessions.py`

- `change_my_password(session, ctx, raw_refresh, device_info, data) -> IssuedSession`
  - Carrega o usuário com o vínculo ativo (`repository.get_account(..., for_update=True)`, Auth 20).
  - Confere a senha atual. Errada → `current_password_invalid()`.
  - Nova igual à atual (`verify_password(new, hash)`) → `password_same_as_current()`: mesmo código e status do `password_reused()` (Auth 14), com o texto da senha atual.
  - Gera o hash **antes** de travar a linha, como no cadastro (Argon2 fora da transação, Auth 04). Na prática: confere e gera os hashes, depois abre a transação com `for_update`.
  - Revoga as outras sessões (`password_changed`), gira a atual (`rotated`) se o cookie for válido e do mesmo usuário, e emite outra com `start_session` (persistência da atual, ou `False` sem cookie). Faz o `commit`.
- `list_my_sessions(session, ctx, raw_refresh) -> list[SessionOut]`: `is_current` compara o hash do cookie com o `token_hash`.
- `end_session(session, ctx, raw_refresh, session_id) -> None` e `end_other_sessions(session, ctx, raw_refresh) -> int`: filtram por `user_id` **e** `company_id` do contexto e por token ativo, com `FOR UPDATE`.
- Logs `session_ended` e `other_sessions_ended` (com o `user_id` e o número), sem `device_info`, IP ou token.

### 6.4. `describe_device(user_agent: str | None) -> str`

Heurística por substring, na ordem abaixo. Sem biblioteca nova.

| Navegador (primeiro que bater) | | Sistema (primeiro que bater) | |
|---|---|---|---|
| `Edg/` | Edge | `iPhone` | iPhone |
| `OPR/` | Opera | `iPad` | iPad |
| `Chrome/` | Chrome | `Android` | Android |
| `Firefox/` | Firefox | `Windows` | Windows |
| `Safari/` | Safari | `Mac OS X` | macOS |
| | | `Linux` | Linux |

Resultado: `"Navegador · Sistema"`. Se só um lado for identificado, mostra só esse; se nenhum, "Aparelho desconhecido". O texto é exibido na tela, por isso fica em PT-BR.

## 7. Decisões desta spec

- **D1. Só token girado (`rotated`) que volta conta como reuso.** Revogação intencional (logout, encerrada pelo usuário, senha trocada, acesso tirado) encerra só aquela sessão. Linhas antigas sem motivo seguem a regra de hoje, por segurança.
- **D2. A sessão atual é identificada pelo cookie**, que o navegador já envia para `/api/v1/auth`. Nada novo no token de acesso.
- **D3. Encerrar a sessão atual por aqui é recusado (`409`).** Sair é o logout, que também apaga o cookie.
- **D4. A troca de senha gira a sessão atual**, além de manter o login. O refresh token antigo deixa de valer, como pede o RN-CFG-38–46 ("mantém sessão corrente com rotação").
- **D5. Lista sem paginação, com no máximo 50 itens**, limitada pela validade do token.

## 8. Ajustes em outras specs

- **Auth 06 (concluída):** nota de revisão. A detecção de reuso passa a considerar o `revoke_reason` (D1).
- **Auth 07 (concluída):** nota de revisão. O logout grava `logout`, e o item "Sair de todos os dispositivos fora do MVP" passa a ser coberto pelo "Encerrar todas as demais".
- **Team 03 (concluída):** nota de revisão. As revogações do `team` gravam o motivo, sem mudar o comportamento.

## 9. Critérios de aceite

- [ ] As quatro rotas conforme o §4, com isolamento por usuário e empresa.
- [ ] Depois da troca de senha, a sessão atual continua (cookie novo) e todas as outras recebem `401` no refresh, **sem** derrubar a atual.
- [ ] Um aparelho encerrado que tenta renovar recebe `401 SESSION_INVALID`, e as outras sessões do usuário continuam ativas.
- [ ] A detecção de reuso de token girado continua igual à da Auth 06 (os testes atuais passam).
- [ ] `alembic upgrade head`, `downgrade -1` (com confirmação do usuário) e `alembic check` no banco local.
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`tests/modules/auth/test_my_password.py`**
1. Senha atual certa e nova válida: `200`, grava o hash novo, devolve access token e cookie novos.
2. Depois da troca, o refresh com o cookie novo funciona, e o login com a senha antiga falha.
3. Outra sessão do mesmo usuário (outro aparelho) recebe `401 SESSION_INVALID` no refresh, e a sessão atual continua funcionando depois disso (D1).
4. "Lembrar de mim" é mantido: sessão atual persistente gera cookie persistente.
5. Sem cookie: troca a senha, revoga todas as sessões e emite uma nova não persistente.
6. Senha atual errada: `400 CURRENT_PASSWORD_INVALID` no campo `current_password`, e nada muda.
7. Nova igual à atual: `422 PASSWORD_REUSED` com "A nova senha precisa ser diferente da senha atual.".
8. Nova com 7 caracteres ou só espaços: `422`.
9. O log `password_changed` traz só o `user_id`, sem senha nem hash.

**`tests/modules/auth/test_my_sessions.py`**
10. Lista as sessões ativas do usuário, da mais recente para a mais antiga, com `is_current` só na do cookie.
11. Não lista sessões revogadas, expiradas, de outro usuário ou de outra empresa.
12. Lista no máximo 50 sessões.
13. `describe_device`: Chrome no Windows → "Chrome · Windows"; Safari no iPhone → "Safari · iPhone"; Edge → "Edge · Windows" (não "Chrome"); user agent vazio → "Aparelho desconhecido".
14. `DELETE` de outra sessão: `204`; o refresh dela passa a dar `401 SESSION_INVALID`; a atual continua.
15. `DELETE` da sessão atual: `409 CANNOT_END_CURRENT_SESSION`.
16. `DELETE` de sessão de outro usuário, já revogada ou de id inexistente: `404 SESSION_NOT_FOUND`, sem revogar nada.
17. `end-others`: revoga todas menos a atual e devolve `ended` com o número certo.
18. `end-others` sem outras sessões: `{ "ended": 0 }`.
19. `end-others` sem cookie: revoga todas.
20. Sem token de acesso: `401 ACCESS_TOKEN_INVALID` nas quatro rotas.

**`tests/modules/auth/test_refresh.py`**
21. Token girado (`rotated`) reapresentado depois da tolerância: continua revogando todas as sessões (Auth 06).
22. Token com `revoke_reason` `ended_by_user`, `password_changed` ou `logout`: `401 SESSION_INVALID`, sem revogar as outras sessões e sem o log `refresh_token_reuse_detected`.
23. Token revogado antes desta spec (`revoke_reason` nulo): comportamento antigo (reuso).
24. A rotação grava `rotated`, e o logout grava `logout`.
