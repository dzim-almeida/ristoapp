# Auth 17 — Contrato público para o Modo Operacional

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 13, Auth 16 |
| Bloqueia     | Operational 01, Operational 02 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 16, 20, 23, 38; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 1 (2026-11-13):** implementação.
> - `get_active_member_by_user` não olha `must_change_password`: o PIN sobrevive à senha provisória (acordo, decisão 21), então um cozinheiro com senha provisória continua apto no aparelho.
> - Fora da lista: `tests/test_architecture.py`, que conferia `hash_password` e `verify_password` fora do contrato (acordo do `team`, decisão 2). Passa a conferir os quatro nomes novos, e só `generate_temporary_password` continua proibido. A regra `rules/backend-architecture.md` §4 foi atualizada com o contrato novo. A suíte do `auth` passou sem mudança de teste.

## 1. Objetivo

Expor no `auth/public.py` o que o módulo `operational` precisa: a checagem de origem das rotas com cookie, o hash de senha (reaproveitado no PIN) e a consulta de um membro apto a operar, que confere usuário ativo, vínculo ativo e empresa ativa no banco. A lógica do `auth` não muda.

## 2. Escopo

**Dentro do escopo**
- Reexportar `verify_origin`, `hash_password` e `verify_password`.
- Função nova `get_active_member_by_user(session, *, company_id, user_id) -> MemberInfo | None`.

**Fora do escopo**
- `SecurityContext` e `get_security_context` (decisão 29: não mudam).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/public.py` | alterar | Reexportações e a função nova no `__all__` |
| `backend/src/modules/auth/members.py` | alterar | `get_active_member_by_user` |
| `backend/src/modules/auth/database/repository.py` | alterar | Consulta por `user_id` com empresa e usuário ativos |
| `backend/tests/modules/auth/test_auth_operational_contract.py` | criar | Testes desta spec |

## 4. Contrato

- `get_active_member_by_user`: devolve o `MemberInfo` só quando o usuário está ativo, o vínculo com a empresa está ativo e a empresa está ativa. Caso contrário, devolve `None`. Não diferencia o motivo, para não vazar dado de outra empresa.
- `hash_password` e `verify_password` continuam assíncronos e fora do loop de eventos, como hoje.

## 7. Decisões desta spec

1. Função nova em vez de mudar `get_member` (motivo: `get_member` busca por `member_id` e não confere a empresa ativa; o time usa o contrato atual).

## 9. Critérios de aceite

- [x] Os três nomes reexportados e a função nova estão no `__all__`.
- [x] Usuário inativo, vínculo inativo, empresa inativa ou membro de outra empresa devolvem `None`.
- [x] A suíte atual do `auth` passa sem mudança de teste.

## 10. Casos de teste

1. Membro ativo de empresa ativa devolve `MemberInfo` com o papel.
2. Usuário desativado devolve `None`.
3. Vínculo desativado devolve `None`.
4. Empresa inativa devolve `None`.
5. `company_id` de outra empresa devolve `None`.
6. `verify_origin`, `hash_password` e `verify_password` importáveis pelo `auth.public`.
