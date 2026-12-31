# `frontend/src/features/auth/` — Login, cadastro e sessão

> Telas de entrada, troca de senha e a sessão do usuário.

## Propósito

Dona da sessão: a store guarda o usuário, a empresa e o papel, e liga o cliente HTTP de `shared/api` por uma ponte (`shared/api/session.ts`). O guard de autenticação das rotas também vive aqui. É a única feature que as outras podem ler, e só pela store e pelos tipos.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | Rotas públicas (inclui `/recuperar-senha`), `authAccountRoutes` ("Minha conta › Alterar senha") e `installAuthGuard`, o guard de autenticação |
| `views/` | `LoginView`, `RegisterView`, `ChangePasswordView`, `OwnPasswordView`, `PasswordResetView` (recuperação em três passos) e `ForbiddenView` |
| `components/` | Formulários de login, cadastro, troca de senha do primeiro acesso e troca da própria senha (`OwnPasswordForm`), os três formulários da recuperação (`PasswordResetEmailForm`, `PasswordResetCodeForm` e `PasswordResetPasswordForm`), medidor de força da senha, painel de marca, aviso de sessão offline e tela de carregamento da sessão |
| `composables/` | `useLogin`, `useRegister`, `useChangePassword`, `useOwnPasswordChange` e `usePasswordReset` |
| `store.ts` | `useAuthStore`: sessão, desafio de senha e papel do usuário |
| `service.ts` | `authService`: chamadas da API de autenticação |
| `schemas/` | Schemas zod de login, cadastro, senha, sessão e redirecionamento |
| `types.ts` | `Role`, `AuthUser`, `AuthCompany`, `LoginResponse`... |
| `constants.ts` | Limites de senha, link de suporte, página inicial de cada perfil (`HOME_BY_ROLE`), textos do painel do login e constantes da recuperação |
| `utils.ts` | `passwordStrength`: dica visual da força da senha (não bloqueia nada) |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Outras features leem daqui `store.ts` e `types.ts`; nada além disso.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/auth`.

## Docs e specs

- [`auth/SUMMARY.md`](../../../../.agent/docs/auth/SUMMARY.md): estado atual
- [`specs/auth/`](../../../../.agent/specs/auth/README.md): índice e ordem das specs
