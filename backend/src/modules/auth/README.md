# `backend/src/modules/auth/` — Autenticação, sessão e papéis

> Login com limite de tentativas, cadastro, sessão com refresh e o `SecurityContext` que isola cada empresa.

## Propósito

Dono das tabelas de usuário, empresa, vínculo, refresh token, código de recuperação e contador de tentativas. Entrega aos outros módulos o `SecurityContext` (usuário, `company_id` e papel), a regra `require_roles` e as funções de membros que o `team` usa. Cada usuário pertence a uma única empresa (ADR-001 do `team`).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público do módulo: o único ponto de import para os outros módulos |
| `router.py` | Rotas `register`, `login`, `change_password`, `refresh`, `logout`, `me/password` e `password-reset/{request,verify,confirm}` |
| `schema.py` | Corpos de entrada e saída (`RegisterRequest`, `LoginRequest`, `AuthResponse`...) |
| `service.py` | Casos de uso: abrir sessão, cadastrar, entrar, trocar senha, renovar e sair |
| `dependencies.py` | `SecurityContext`, `get_security_context`, `require_roles` e `verify_origin` |
| `credentials.py` | `verify_user_password`: confere a senha de quem está logado, para ações que pedem a senha de novo |
| `emails.py` | E-mails do módulo (aviso de senha alterada e código de recuperação) e o envio em background que só registra a falha no log |
| `members.py` | Funções de membros do contrato público, usadas pelo `team` |
| `throttle.py` | Limite de tentativas do login: conta antes da senha, em sessão própria; zera na senha certa e na senha nova |
| `constants.py` | `LoginStep`: etapas do login |
| `errors.py` | Fábricas dos erros do módulo (`invalid_credentials`, `session_invalid`...) |
| `security/` | `password.py` (Argon2id), `tokens.py` (tokens de acesso, de refresh e de etapa), `reset_codes.py` (código de recuperação em HMAC), `throttle_keys.py` (chaves HMAC do contador) e `cookies.py` (cookie de refresh) |
| `database/` | Models `User`, `Company`, `CompanyMember`, `RefreshToken`, `PasswordResetCode`, `LoginThrottle` e o repository |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Não depende de nenhum outro módulo.
- Quem usa: `team`, `inventory`, `recipes`, `production` e `operational`, sempre por `public.py`.

## Testes

`backend/tests/modules/auth/`. Rodar: `cd backend && uv run pytest tests/modules/auth`.

## Docs e specs

- [`auth/SUMMARY.md`](../../../../.agent/docs/auth/SUMMARY.md): estado atual do que está pronto
- [`specs/auth/`](../../../../.agent/specs/auth/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
