# Auth 24 — Fim das sessões: apagar em vez de revogar, e teto de 90 dias

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2027-01-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 22 (ordem das migrações), Auth 06, Auth 13, Auth 14, Auth 18 |
| Bloqueia     | Auth 25 (ordem das migrações) |
| Referência   | [roteiro](../ROADMAP-LOGIN-SECURITY-OWNER.md), correções (b) e (e); [aprendizado](../../../docs/auth/learn/2026-12-12-revoked-session-reuse-kills-kept-session.md) |

> **Revisão 1 (2027-01-02), implementação:** (1) no `refresh`, o teto é conferido **antes** da validade do token: como a validade já é cortada pelo teto, a ordem inversa recusaria sem apagar a linha. Um token já revogado segue o caminho de reuso, como antes. (2) `tokens.session_deadline` devolve a data no fuso UTC do Python: o `expires` do cookie recusa o fuso que vem do banco (`500`). (3) Migração `97bfa26ed333`; `alembic downgrade` não executado. (4) Testes de apoio alterados além da §6: `tests/conftest.py` (fixa `SESSION_ABSOLUTE_DAYS`), `test_security.py` (assinatura nova) e `team/test_member_role_status.py` (“sessão intacta” passa a exigir que a linha exista).
>
> **(5) Ordem das travas, pedida pela coordenação na revisão.** Um `refresh` em andamento no encerramento deixava um token válido (reuso, `revoke_member_sessions`) ou causava deadlock com o admin (desativar, nova senha provisória); o mesmo no `login` sobre um cookie. Regra única do `auth`: **`users` antes de `refresh_tokens`**. A trava é `FOR NO KEY UPDATE` (`repository.lock_user`), que não bloqueia inserções com FK para `users`. No `refresh`: lê o dono do token sem trava, trava o usuário, relê o token com `FOR UPDATE` e `populate_existing`, e decide só por essa leitura; token que sumiu no meio é `SESSION_INVALID`, sem alerta. `login` trava antes de escrever tokens, e `revoke_member_sessions` antes do `DELETE`. Testes com sessões reais em `test_session_locks.py`.
>
> | Caminho | Ordem |
> |---------|-------|
> | `register` | insere `users`, depois o token (linhas novas, sem trava) |
> | `login` | `users` (`NO KEY UPDATE`), token do cookie, expirados, insere |
> | `refresh` e reuso | `users` (`NO KEY UPDATE`), `refresh_tokens` |
> | `logout` | só a linha do token; não pede mais nada depois, então não fecha ciclo |
> | `change_password`, `change_own_password`, `confirm_password_reset` | `users` (`FOR UPDATE`), `refresh_tokens` |
> | `set_member_active`, `reset_temporary_password`, `delete_pending_member` | vínculo e `users` (`FOR UPDATE`), `refresh_tokens` |
> | `revoke_member_sessions` | `users` (`NO KEY UPDATE`), `refresh_tokens` |
>
> **Pendências (anteriores a esta spec, medidas, sem correção):** (a) um `login` em andamento numa desativação ou nova senha provisória já leu o vínculo e a senha antes da trava e ainda abre a sessão; ela não funciona enquanto o acesso está encerrado, mas volta a valer na reativação. (b) um `logout` que cruza um `refresh` do mesmo token não encontra o token novo, que continua válido.

## 1. Objetivo

1. Um aparelho antigo, cuja sessão foi encerrada de propósito, não pode derrubar as sessões novas da pessoa. Hoje o `refresh` dele apresenta um token revogado, é lido como roubo e encerra tudo. A Auth 18 corrigiu só a troca da própria senha.
2. Uma sessão renovada para sempre nunca pede a senha de novo. Passa a existir um teto absoluto.

## 2. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/database/model.py` | alterar | `RefreshToken.session_started_at` |
| `backend/alembic/versions/<rev>_auth_add_session_started_at.py` | criar | coluna e preenchimento |
| `backend/src/modules/auth/database/repository.py` | alterar | `delete_company_user_tokens` no lugar de `revoke_company_user_tokens`; sai `revoke_all_user_tokens` |
| `backend/src/modules/auth/members.py` | alterar | desativar, nova senha provisória e `revoke_member_sessions` apagam |
| `backend/src/modules/auth/service.py` | alterar | `change_password`, `_handle_reuse`, `refresh`, `start_session` |
| `backend/src/modules/auth/security/tokens.py` | alterar | `refresh_token_expires_at` respeita o teto |
| `backend/src/core/config.py`, `backend/.env.example` | alterar | `SESSION_ABSOLUTE_DAYS` |
| testes de `auth`, `team` e `core` | alterar | casos da §6 e os que esperavam `revoked_at` |

## 3. Especificação técnica

### 3.1. Apagar

| Onde | Hoje | Passa a |
|------|------|---------|
| `set_member_active(False)`, `revoke_member_sessions` | revoga as da empresa | `delete_company_user_tokens` |
| `reset_temporary_password`, `change_password` | revoga todas | `delete_user_tokens_except(..., None)` |
| `_handle_reuse` | revoga todas | `delete_user_tokens_except(..., None)`: todas caem, e outro aparelho com token velho não derruba o login seguinte |
| `refresh` com o acesso encerrado (`context is None`) | revoga o token | apaga o token (`session.delete`) |

Continuam **revogados**, porque a detecção de roubo depende deles: o token trocado na rotação, o do cookie substituído no login e o do logout.

### 3.2. Teto absoluto

- `SESSION_ABSOLUTE_DAYS: int = Field(default=90, ge=30, le=365)`.
- `refresh_tokens.session_started_at` (`timestamptz NOT NULL`, `server_default now()`): início da sessão, herdado na rotação. Migração: coluna nula → `UPDATE refresh_tokens SET session_started_at = created_at` → `NOT NULL` e default.
- `start_session(..., started_at: datetime | None = None)`: login novo usa o instante atual; `refresh` passa `token.session_started_at`.
- `refresh_token_expires_at(*, persistent, session_started_at)` devolve o menor entre a validade deslizante e `session_started_at + SESSION_ABSOLUTE_DAYS`. O cookie persistente já usa esse `expires_at`.
- `refresh`: se `session_started_at + SESSION_ABSOLUTE_DAYS <= now`, apaga o token e responde `SESSION_INVALID` (cobre tokens emitidos antes desta spec ou com o teto reduzido depois).

## 4. Decisões desta spec

1. As sessões que já existem contam o teto a partir do `created_at` do token atual: ninguém é desconectado no deploy.
2. No teto, a pessoa volta ao login com a mensagem de sessão expirada de hoje. Sem código novo.

## 5. Critérios de aceite

- [x] Cada linha da §3.1 tem um teste em que o aparelho antigo renova **depois** de 30 s e a sessão nova continua viva.
- [x] O reuso de um token da rotação continua encerrando todas as sessões e registrando `refresh_token_reuse_detected`.
- [x] Uma sessão com "lembrar de mim" renovada todo dia termina no 90º dia.
- [x] `uv run alembic check` sem diferença; um só head.

## 6. Casos de teste

`test_refresh.py`: **01** admin desativa e reativa; a pessoa entra de novo; o aparelho antigo renova → `401`, sessão nova viva; **02** idem com nova senha provisória e primeiro acesso refeito; **03** reuso apaga todas as sessões do usuário e nenhuma de outro; **04** depois do reuso, login novo sobrevive a outro aparelho antigo; **05** acesso encerrado apaga o token; **06** a rotação herda `session_started_at`; **07** no 89º dia a validade é de 1 dia, não de 30; **08** depois do teto → `SESSION_INVALID` e token apagado; **09** login novo começa um teto novo.
`test_change_password.py`: **10** sessões antigas apagadas. `test_members_contract.py`: **11** desativar apaga só as sessões desta empresa; **12** nova senha provisória apaga todas.
`test_config.py`: **13** limites de `SESSION_ABSOLUTE_DAYS` (29 e 366 recusados).
