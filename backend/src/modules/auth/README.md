# `backend/src/modules/auth/` — Autenticação, sessão e papéis

> Login, cadastro, sessão com refresh e o `SecurityContext` que isola cada empresa.

## Propósito

Dono das tabelas de usuário, empresa, vínculo e refresh token. Entrega aos outros módulos o `SecurityContext` (usuário, `company_id` e papel), a regra `require_roles` e as funções de membros que o `team` usa. Cada usuário pertence a uma única empresa (ADR-001 do `team`).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público do módulo: o único ponto de import para os outros módulos |
| `router.py` | Rotas `register`, `cnpj-lookup`, `login`, `change_password`, `refresh`, `logout`, `me`, `me/password` e `sessions` |
| `schema.py` | Corpos de entrada e saída (`RegisterRequest`, `LoginRequest`, `AuthResponse`...) |
| `service.py` | Casos de uso: abrir sessão, cadastrar, entrar, trocar senha, renovar e sair |
| `dependencies.py` | `SecurityContext`, `get_security_context`, `require_roles` e `verify_origin` |
| `credentials.py` | `verify_user_password`: confere a senha de quem está logado, para ações que pedem a senha de novo |
| `members.py` | Funções de membros do contrato público, usadas pelo `team` |
| `company.py` | Dados da empresa do contrato público (`get_company`, `update_company`), usados pelo `settings` |
| `cnpj_lookup.py` | Busca pública dos dados da empresa pelo CNPJ na BrasilAPI, com limite de consultas por IP e global |
| `account.py` | Minha conta: o usuário logado lê e edita o próprio perfil (`GET`/`PATCH /me`) |
| `sessions.py` | Troca de senha de quem está logado e sessões ativas (listar, encerrar uma, encerrar as demais) |
| `constants.py` | `LoginStep`: etapas do login |
| `errors.py` | Fábricas dos erros do módulo (`invalid_credentials`, `session_invalid`...) |
| `security/` | `password.py` (Argon2id), `tokens.py` (tokens de acesso e de refresh) e `cookies.py` (cookie de refresh) |
| `database/` | Models `User`, `Company`, `CompanyMember`, `RefreshToken` e o repository |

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
