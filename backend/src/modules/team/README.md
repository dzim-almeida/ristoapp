# `backend/src/modules/team/` — Gestão de equipe

> Lista, cadastro e ciclo de vida dos funcionários da empresa.

## Propósito

Não tem tabelas próprias: os membros vivem nas tabelas do `auth` e são lidos e alterados só pelas funções de `auth.public`. O admin cadastra o funcionário com senha provisória (mostrada uma única vez).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `router.py` | Rotas de `/team/members`: lista, resumo, `check-email`, cadastro, papel, status, perfil, senha provisória e exclusão de pendente |
| `schema.py` | Corpos e filtros (`TeamMemberOut`, `CreateMemberRequest`, `ListMembersQuery`...) |
| `service.py` | Casos de uso do módulo, em cima do contrato do `auth` |
| `errors.py` | Fábricas dos erros (`member_not_found`, `cannot_modify_self`, `last_admin_cannot_be_removed`...) |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Depende só de `auth` (via `auth.public`) e de `src/core`.
- Ninguém importa o `team`.

## Testes

`backend/tests/modules/team/`. Rodar: `cd backend && uv run pytest tests/modules/team`.

## Docs e specs

- [`team/SUMMARY.md`](../../../../.agent/docs/team/SUMMARY.md): estado atual do que está pronto
- [`specs/team/`](../../../../.agent/specs/team/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
