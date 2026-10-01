# Team — Resumo da implementação

_Última atualização: 2026-10-01 (Team 05)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Módulo `src/modules/team/` (`router.py`, `schema.py`, `service.py`), sem tabelas próprias: os membros vêm do contrato do `auth` (Spec 13) | Team 01 |
| Backend | `GET /api/v1/team/members`: lista paginada com filtros `role`, `status` (`active`/`pending`/`inactive`) e busca literal por nome ou e-mail; ativos primeiro, depois `joined_at` | Team 01 |
| Backend | `GET /api/v1/team/members/summary`: ativos (pendentes incluídos) por cargo e total | Team 01 |
| Backend | `POST /api/v1/team/members/check-email`: `available`, `already_member` ou `email_in_use`, sem nenhum dado do dono do e-mail | Team 02 |
| Backend | `POST /api/v1/team/members`: cria o funcionário pendente e devolve `member` + `temporary_password` uma única vez; `409 MEMBER_ALREADY_EXISTS` / `EMAIL_ALREADY_REGISTERED` (inclusive em cadastros simultâneos) | Team 02 |
| Backend | Ciclo de vida: `PATCH …/role`, `PATCH …/status` (desativar revoga as sessões na empresa), `PATCH …/{member_id}` (nome e telefone), `POST …/temporary-password` (revoga todas as sessões), `DELETE …/{member_id}` (só pendente) | Team 03 |
| Backend | Proteções: `404 MEMBER_NOT_FOUND` antes de `403 CANNOT_MODIFY_SELF` antes de `409`; regra do último admin com `SELECT … FOR UPDATE` nos admins ativos e depois no membro; ações repetidas não escrevem | Team 03 |
| Backend | `Cache-Control: no-store` em `/api/v1/team/*` (`NO_STORE_PREFIXES` no `main.py`) | Team 01 |
| Frontend | Tela **Gestão de Equipe** em `/configuracoes/equipe` (só admin): indicadores, busca e filtros na URL, tabela com selos de cargo e status, paginação | Team 04 |
| Frontend | Ações da linha: editar nome e telefone, trocar cargo, desativar, reativar (sem confirmação) e excluir pendente; erros da API dentro do diálogo | Team 04 |
| Frontend | Configurações vira rota-mãe (`createSettingsRoutes`) que redireciona para Equipe; a sidebar esconde itens pelo `meta.roles` | Team 04 |
| Frontend | Página **Cadastrar Novo Membro** em `/configuracoes/equipe/novo`: e-mail conferido ao digitar (`check-email`, 400 ms), cargo sem valor inicial, erros da API nos campos | Team 05 |
| Frontend | Diálogo **Senha Provisória Gerada** (sem X, sem `Esc`, foco em "Copiar Senha", senha soletrada para leitor de tela), no cadastro e em "Gerar nova senha provisória" da lista | Team 05 |
| Frontend | A senha só existe enquanto o diálogo está aberto: fora do cache do vue-query, store, armazenamento, URL e histórico; a página não sai com ela na tela (menos para login, logout e acesso negado) | Team 05 |

## Arquivos principais
- `backend/src/modules/team/service.py`: casos de uso e `to_member_out` (status derivado)
- `backend/src/modules/team/router.py`: rotas `/api/v1/team/*`, todas com `AdminContext`
- `backend/src/modules/team/errors.py`: `MEMBER_ALREADY_EXISTS`, `EMAIL_ALREADY_REGISTERED`, `MEMBER_NOT_FOUND`, `CANNOT_MODIFY_SELF`, `LAST_ADMIN_CANNOT_BE_REMOVED`, `MEMBER_ALREADY_VERIFIED`
- `backend/src/modules/team/schema.py`: `ListMembersQuery`, `TeamMemberOut`, `TeamSummaryOut`, `MemberStatus`
- `backend/tests/modules/team/conftest.py`: fábricas de empresa e membro, `bearer`, admin A
- `frontend/src/features/team/views/TeamView.vue`: a tela; `composables/useMemberActions.ts` concentra ações, confirmações e erros
- `frontend/src/features/team/composables/useTeamFilters.ts`: filtros na URL (`busca`, `cargo`, `status`, `pagina`)
- `frontend/src/features/team/service.ts` e `schemas/`: chamadas `/api/v1/team/*` validadas com zod
- `frontend/src/features/team/views/AddMemberView.vue`, `composables/useAddMember.ts` e `useEmailCheck.ts`: cadastro
- `frontend/src/features/team/components/TemporaryPasswordDialog.vue`: diálogo da senha, usado pelo cadastro e pela lista

## Como usar / integrar
- O `team` importa do `auth` só o `public.py` (`from src.modules.auth import public as auth`). O `company_id` vem sempre do `SecurityContext`.
- Status na API: `inactive` vence `pending` (vínculo desativado), `pending` = vínculo ativo com `must_change_password`.
- Rotas novas com caminho fixo (`/members/summary`, `/members/check-email`) ficam antes das rotas com `{member_id}`.
- Frontend: depois de cada ação, invalidar `teamKeys.all` (sem atualização otimista). Página nova dentro de Configurações entra como filha em `createSettingsRoutes(...)` no `router.ts`.
- Ação nova que pode tirar um admin: `_load_target(..., lock_admins=True)` e `_guard_last_admin`, sempre nessa ordem de locks.

## Pendências conhecidas
- Depois de "Gerar nova senha provisória", o refresh do funcionário responde `409 REFRESH_RACE` por 30 s e depois `401` com um alarme `refresh_token_reuse_detected` falso (Team 05, Revisão 1 item 16): proposta ao usuário.
- Entre 1024 e ~1330 px de janela, com a sidebar aberta, a tabela rola ~30 px na horizontal (Team 04, Revisão 1 item 7): proposta ao usuário.
- O corte do access token ao desativar leva até 15 minutos (decisão 3, limitação conhecida).
- O `core/logging.py` não registra o logger `src.modules.team`: o evento `team_member_created` (`info`) não vai para console nem arquivo até alguém registrá-lo (logs de `warning` sobem pelo raiz). Proposta ao usuário no fim da série.
- O `docs/team/README.md` (do time) ainda descreve o modelo multiempresa nas seções que a ADR-001 substituiu: proposta de revisão pendente com o usuário.
