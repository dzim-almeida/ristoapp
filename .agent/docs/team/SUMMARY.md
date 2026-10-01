# Team — Resumo da implementação

_Última atualização: 2026-10-01 (Team 01)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Módulo `src/modules/team/` (`router.py`, `schema.py`, `service.py`), sem tabelas próprias: os membros vêm do contrato do `auth` (Spec 13) | Team 01 |
| Backend | `GET /api/v1/team/members`: lista paginada com filtros `role`, `status` (`active`/`pending`/`inactive`) e busca literal por nome ou e-mail; ativos primeiro, depois `joined_at` | Team 01 |
| Backend | `GET /api/v1/team/members/summary`: ativos (pendentes incluídos) por cargo e total | Team 01 |
| Backend | `Cache-Control: no-store` em `/api/v1/team/*` (`NO_STORE_PREFIXES` no `main.py`) | Team 01 |

## Arquivos principais
- `backend/src/modules/team/service.py`: casos de uso e `to_member_out` (status derivado)
- `backend/src/modules/team/router.py`: rotas `/api/v1/team/*`, todas com `AdminContext`
- `backend/src/modules/team/schema.py`: `ListMembersQuery`, `TeamMemberOut`, `TeamSummaryOut`, `MemberStatus`
- `backend/tests/modules/team/conftest.py`: fábricas de empresa e membro, `bearer`, admin A

## Como usar / integrar
- O `team` importa do `auth` só o `public.py` (`from src.modules.auth import public as auth`). O `company_id` vem sempre do `SecurityContext`.
- Status na API: `inactive` vence `pending` (vínculo desativado), `pending` = vínculo ativo com `must_change_password`.
- Rotas novas com caminho fixo (`/members/summary`, `/members/check-email`) ficam antes das rotas com `{member_id}`.

## Pendências conhecidas
- Cadastro e `check-email` (Team 02), ciclo de vida (Team 03), telas (Team 04 e 05).
- O `core/logging.py` não registra o logger `src.modules.team`: eventos `info` do módulo não aparecem até alguém registrá-lo (logs de `warning` sobem pelo raiz).
- O `docs/team/README.md` (do time) ainda descreve o modelo multiempresa nas seções que a ADR-001 substituiu: proposta de revisão pendente com o usuário.
