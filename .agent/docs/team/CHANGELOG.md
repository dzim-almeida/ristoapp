# Team — Histórico de alterações

## 2027-01-02 — Team 07 Dono na tela de equipe
**Módulos afetados:** team, auth (frontend)
### Adicionado
- Selo "Dono" na linha do dono do restaurante; `is_owner` na sessão (`company.is_owner`) e nos membros (ausente vale `false`, para a janela de deploy).
### Alterado
- A tela não oferece o que a API recusa: cadeado no dono e, para quem não é o dono, nos outros admins; o cargo "Administrador" só aparece para o dono, no menu de cargos e no cadastro.
- `OWNER_PROTECTED` e `OWNER_ONLY_ACTION` (lista velha na tela) mostram a mensagem da API e recarregam a lista.
### Corrigido
- Um erro em "Reativar acesso" (que não abre diálogo) não aparecia em lugar nenhum. Agora vira um aviso de erro na tela.

## 2027-01-02 — Team 06 Proteção do dono e do admin
**Módulos afetados:** team, auth (backend)

**Integração:** a Auth 22 e a Team 06 só podem ser integradas juntas. Com a Auth 22 sozinha, rebaixar ou desativar o dono bate no `CHECK` do banco e responde `500`.
### Corrigido
- Um admin convidado podia rebaixar o dono ou gerar uma senha provisória para ele e ficar com o restaurante. Agora ninguém além do próprio dono altera o dono (`403 OWNER_PROTECTED`), e só o dono cadastra, promove ou altera um admin (`403 OWNER_ONLY_ACTION`).
- Admin rebaixado, desativado ou com senha provisória pendente ainda escrevia na equipe por até 15 minutos. Toda escrita confere no banco quem chama (`403 FORBIDDEN_ROLE`).
- Admin pendente ou com a conta desativada não conta mais na regra do último admin.
### Adicionado
- `is_owner` nos membros da API (`TeamMemberOut`) e o log `team_member_change_refused` (só ids).
### Pendente
- Empresa sem dono: ninguém cadastra, promove nem altera admin até o [runbook](./RUNBOOK-OWNER.md).

## 2026-12-25 — Nova senha provisória não reabre a exclusão (correção)
**Módulos afetados:** team, auth (backend)
### Corrigido
- Quem já tinha feito o primeiro acesso voltava a ser excluível depois de receber nova senha provisória: era apagado de vez ou, com registros de negócio, o `DELETE` respondia `500`. Agora responde `409 MEMBER_ALREADY_VERIFIED` (`delete_pending_member` também olha `terms_accepted_at`).
### Pendente
- A tela ainda mostra "Excluir" para esse membro (status `pending`); ao confirmar, aparece a mensagem do `409`. Escondê-la exige um campo novo na API.

## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** team (frontend), components
### Alterado
- Equipe: a barra usa o `BaseFilterBar` e o contador saiu dela; o rodapé mostra "Exibindo 1 a 6 de 6 membros".

## 2026-10-12 — Plano original arquivado (Harness, `chore/agent`)
**Módulos afetados:** team (docs)
### Alterado
- O plano original do time (RFC de 1.396 linhas) saiu de `README.md` para `archive/PLANO-ORIGINAL.md`, com os links internos corrigidos. O novo `README.md` resume o que vale hoje e aponta para o resto (pedido do usuário: leitura sob demanda, skill `doc` §2).
- Referências ao plano no ADR-001, no acordo, no `SUMMARY.md`, no roteiro e nas Specs 01 (team) e 14 (auth) apontam para o arquivo novo.

## 2026-10-08 — Team 04 Revisão 5 (filtros)
**Módulos afetados:** team, components (`BaseSelect`, `BaseInput`), inventory (mesma mudança)
### Alterado
- Sem o selo "Filtro ativo": os seletores de cargo e de status em uso ficam com borda e texto vermelhos.
- Busca com o X do design no lugar do X azul do navegador; limpar aplica na hora.

## 2026-10-02 — Ajustes de tela pedidos pelo usuário
**Módulos afetados:** team (frontend), components (`BaseInput`)
### Alterado
- Busca da lista mais larga (392 px a 1280 px), com espaço para o selo "Filtro ativo" (Team 04, Revisão 4).
- Placeholders fictícios no cadastro de membro: `rafael.souza@seurestaurante.com`, `Ex: Rafael Souza`, `(11) 91234-5678` (Team 05, Revisão 3).

## 2026-10-01 — Decisões pendentes da série e documentação
**Módulos afetados:** team, auth (refresh), components (`BaseTable`), nav (testes), core (logging)
### Alterado
- Refresh depois de nova senha provisória: `401` na hora, sem alarme falso (Spec 06, Revisão 5; Team 05, Revisão 2).
- Tabela sem rolagem horizontal a partir de 1280 px com a sidebar aberta (UI-04, Revisão 2; Team 04, Revisão 3).
- Logger `src.modules.team` registrado no `core/logging.py` (`logs/team.log`).
### Documentação
- `docs/team/README.md` (plano do time) ganha o bloco de estado com o que vale hoje depois da ADR-001, e avisos nas seções substituídas (pedido do usuário).
- ADR-001 e acordo: nota de que o `archive/MEMORY-2026-09-30.md` nunca foi versionado.
- `AGENT.md` §1: módulos `nav` e `team` e o modelo de empresa única.

## 2026-10-01 — Team 05 Cadastro de membro e senha provisória na tela
**Módulos afetados:** team (frontend)
### Adicionado
- `AddMemberView`, `AddMemberForm`, `EmailCheckStatus`, `TemporaryPasswordDialog`, `useEmailCheck`, `useAddMember`, `schemas/add-member.schema.ts`; `checkEmail`, `createMember` e `resetPassword` no service.
- "Adicionar Membro" na lista; "Gerar nova senha provisória" no menu de cada linha.
- Stories `Team/AddMemberView` e `Team/TemporaryPasswordDialog`; 65 testes novos (frontend: 646 no total).
### Alterado
- `teamRoutes`: rota pai `equipe` com as filhas `equipe` e `equipe-novo`.
- `useMemberActions`: ação `reset-password`, aviso vindo do cadastro e mutação com `gcTime: 0`.
### Decisões
- Erro do `check-email` no campo sem validador do TanStack Form, dicas abaixo dos campos (Figma) e bloqueio de saída também na lista (Revisão 1).
### Verificação
- Os oito fluxos do §4 do roteiro, no navegador com `docker compose up` e banco local.

## 2026-10-01 — Team 04 Tela de Gestão de Equipe
**Módulos afetados:** team (frontend), settings, layout (`useNavigation`, `useCurrentUser`), auth (`constants.ts`), `shared/utils/phone.ts`
### Adicionado
- `features/team/` com schemas, service, composables (`useTeamFilters`, `useTeamMembers`, `useTeamSummary`, `useMemberActions`), componentes, `TeamView.vue` e a story `Team/TeamView`.
- `formatPhone` em `shared/utils/phone.ts`; `accessRole` no `CurrentUser`.
- 58 testes (frontend: 581 no total).
### Alterado
- `settingsRoutes` → `createSettingsRoutes(pages)`, rota-mãe com `roles: ['admin']`; a sidebar esconde itens pelo `meta.roles`.
- `PHONE_MASK` sai do `auth` para `shared/utils/phone.ts` (o `auth` reexporta).
### Removido
- `features/settings/views/SettingsView.vue`.
### Decisões
- Nomes reais dos composables, `accessRole` pelo `main.ts`, `refDebounced` do `@vueuse/core` e remoção da `SettingsView` (usuário); largura da tabela registrada como achado (Revisão 1).

## 2026-10-01 — Team 03 Ciclo de vida do membro
**Módulos afetados:** team (backend), auth (refresh)
### Adicionado
- Cinco rotas de ciclo de vida, erros `MEMBER_NOT_FOUND`, `CANNOT_MODIFY_SELF`, `LAST_ADMIN_CANNOT_BE_REMOVED` e `MEMBER_ALREADY_VERIFIED`.
- `test_member_role_status.py`, `test_member_profile.py`, `test_member_password_delete.py` e `test_last_admin_concurrency.py` (46 casos e um a mais para a autoexclusão).
### Alterado
- `auth/service.refresh`: token revogado de quem perdeu o acesso responde `401 SESSION_INVALID` direto (Spec 06, Revisão 4).
- Testes de log das Auth 13 e 14 passam a capturar também o logger `src.modules.auth`, que não propaga para o `caplog`.
### Decisões
- Lock do membro antes do hash na nova senha provisória (§6.4) e refresh depois da desativação (usuário).

## 2026-10-01 — Team 02 Cadastro de membro
**Módulos afetados:** team (backend)
### Adicionado
- `team/errors.py`; `POST /api/v1/team/members/check-email` e `POST /api/v1/team/members`.
- `test_check_email.py` e `test_create_member.py` (28 casos).
### Decisões
- Telefone vazio vira `null` antes do `BRPhone`, como no cadastro de restaurante (Revisão 1).

## 2026-10-01 — Team 01 Estrutura do módulo e listagem
**Módulos afetados:** team (backend), core (`main.py`)
### Adicionado
- `src/modules/team/` com `GET /api/v1/team/members` e `GET /api/v1/team/members/summary`.
- `tests/modules/team/conftest.py` e `test_list_members.py` (26 casos).
- Módulo `team` no índice `specs/README.md`; índice `specs/team/README.md` com as cinco specs.
### Alterado
- `main.py`: router do `team` e `Cache-Control: no-store` também em `/api/v1/team`.
### Decisões
- Um só *query model* (`ListMembersQuery` herda do `PaginationParams`), porque o FastAPI não aceita dois na mesma rota (Revisão 1).
