# `frontend/src/features/auth/` — Login, cadastro e sessão

> Telas de entrada, troca de senha e a sessão do usuário.

## Propósito

Dona da sessão: a store guarda o usuário, a empresa e o papel, e liga o cliente HTTP de `shared/api` por uma ponte (`shared/api/session.ts`). O guard de autenticação das rotas também vive aqui. É a única feature que as outras podem ler, e só pela store e pelos tipos.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | Rotas públicas e `installAuthGuard`, o guard de autenticação |
| `views/` | `LoginView`, `RegisterView`, `ChangePasswordView`, `ForbiddenView` e as páginas de Minha Conta (`MyProfileView`, `PasswordSecurityView`, `ActiveSessionsView`, `TermsPrivacyView`), com o apoio de testes e stories |
| `components/` | Formulários de login, cadastro e troca de senha, medidor de força da senha, painel de marca, aviso de sessão offline, tela de carregamento da sessão e os blocos de Minha Conta (perfil, vínculo, senha, esqueci a senha, sessões) |
| `composables/` | `useLogin`, `useRegister` (cadastro com razão social e endereço da busca), `useCnpjLookup` (busca pelo CNPJ no cadastro) `useChangePassword`, e os de Minha Conta (`useMyAccount`, `useUpdateMyProfile`, `useChangeMyPassword`, `useMySessions`, `useAccountNotice`) |
| `store.ts` | `useAuthStore`: sessão, desafio de senha e papel do usuário |
| `service.ts` | `authService`: chamadas da API de autenticação |
| `schemas/` | Schemas zod de login, cadastro, busca pelo CNPJ, senha, sessão e redirecionamento |
| `types.ts` | `Role`, `AuthUser`, `AuthCompany`, `LoginResponse`... |
| `constants.ts` | Limites de senha, links de suporte e textos do painel do login |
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
