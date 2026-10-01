# Team — Histórico de alterações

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
