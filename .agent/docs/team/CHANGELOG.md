# Team — Histórico de alterações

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
