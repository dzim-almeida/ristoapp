# `frontend/src/shared/api/` — Cliente HTTP e contrato da API

> Cliente Axios, envelopes, erros e a ponte com a sessão.

## Propósito

É a base de todo `service.ts`. O cliente envia o cookie de refresh, tenta renovar a sessão de forma transparente num `401` e normaliza qualquer falha em `ApiError`, para as telas decidirem pelo `code`. Como `shared/` nunca importa de `features/`, a sessão chega por uma ponte injetada no `main.ts`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `client.ts` | `http`: instância Axios com credenciais, renovação transparente e `skipAuthRefresh` |
| `envelope.ts` | `successEnvelope` e `paginatedEnvelope`: validação zod dos envelopes da API |
| `errors.ts` | `ApiError`, `readErrorCode` e `toApiError` |
| `query-client.ts` | `queryClient` do TanStack Query |
| `session.ts` | Ponte entre o cliente HTTP e a feature `auth` (`configureSession`, `getSessionHandlers`) |
| `device.ts` | Estado do aparelho pareado deste navegador e o cliente HTTP dele (`deviceHttp`) |
| `operators.ts` | Cozinheiros do aparelho (Operational 10 D2): `operatorSchema`, `Operator`, `OperatorIdentity` e `operatorsService.listOperators()` |

## Dependências

- **Nunca importa de `features/`** (regra 2 das [regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Quem usa: todo `service.ts` das features.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/shared/api`.

## Docs e specs

- [Contrato da API](../../../../.agent/rules/api-contract.md): envelope, status, erros e como o frontend decide
- [`auth/SUMMARY.md`](../../../../.agent/docs/auth/SUMMARY.md): renovação de sessão e ponte
