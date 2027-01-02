# `frontend/src/features/team/` — Gestão de equipe

> Lista, cadastro e ações sobre os funcionários da empresa.

## Propósito

Telas do admin em Configurações: tabela com filtros e cartões de resumo, cadastro com verificação de e-mail e o diálogo da senha provisória, que aparece uma única vez.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `teamRoutes`: páginas de Configurações, com o papel exigido |
| `views/` | `TeamView` e `AddMemberView` |
| `components/` | Tabela, filtros, cartões de resumo, formulário de cadastro, verificação de e-mail, menu de ações, diálogos de edição e de senha provisória, selos de papel e status (`role-presentation.ts` guarda os textos e os cargos que cada um pode dar) |
| `composables/` | `useTeamMembers`, `useTeamSummary`, `useTeamFilters`, `useAddMember`, `useEmailCheck` e `useMemberActions` |
| `service.ts` | `teamService`: chamadas de `/team/members` |
| `schemas/` | Schemas zod de cadastro, filtros, membro e perfil |
| `types.ts` | `MemberRole`, `MemberStatus`, `TeamMember`, `TeamSummary`... |
| `constants.ts` | Tamanho de página, debounce, chaves de cache e rótulos de papel e status |
| `utils.ts` | `formatJoinedAt`, `membersNoun` e `memberLockReason` (por que a linha não tem menu de ações) |

## Dependências

- Camadas, em uma direção só: `views → components/composables → store/service → schemas/types → shared/api` ([regras do frontend](../../../../.agent/rules/frontend-architecture.md)).
- Usa `shared/` (componentes `Base*`, cliente HTTP, utilitários).
- Da feature `auth`, só `store.ts` e `types.ts` (a sessão), como a regra 3 permite.
- Nenhuma outra feature importa esta.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/features/team`.

## Docs e specs

- [`team/SUMMARY.md`](../../../../.agent/docs/team/SUMMARY.md): estado atual
- [`specs/team/`](../../../../.agent/specs/team/README.md): índice e ordem das specs
