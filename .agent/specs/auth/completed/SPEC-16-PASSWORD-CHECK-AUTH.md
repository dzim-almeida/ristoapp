# Auth 16 — Conferir a senha do usuário logado (reautenticação)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 08 (`SecurityContext`), Auth 13 (contrato público de membros) |
| Bloqueia     | Transactions 04 |
| Referência   | [acordo do `transactions`](../../../docs/transactions/ACORDO.md) decisões 8, 9 e 10; [roteiro](../../transactions/ROTEIRO-IMPLEMENTACAO.md) passo 1 |

---

## 1. Objetivo

Dar ao contrato público do `auth` uma função que confere a senha do usuário que está logado. O estorno de movimentações (Transactions 04) exige que o administrador digite a própria senha a cada estorno (decisão 9). Hoje `verify_password` é interno ao `auth` e o `SecurityContext` vem só do JWT, sem consulta ao banco.

## 2. Escopo

**Dentro do escopo**
- `verify_user_password` em arquivo novo do `auth`, exportada pelo `public.py`.
- Testes da função.

**Fora do escopo**
- Limite de tentativas (decisão 10, risco aceito; acordo §7).
- Rota HTTP de reautenticação ou liberação temporária (decisão 9, descartada; acordo §7).
- Qualquer uso no `inventory`: Transactions 04.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/credentials.py` | criar | `verify_user_password` (§6.1) |
| `backend/src/modules/auth/public.py` | alterar | Importa e exporta `verify_user_password` em `__all__`, num bloco "Reauthentication (Auth 16)" |
| `backend/tests/modules/auth/test_password_check.py` | criar | Casos da §10. Nome único em `tests/` (aprendizado `_shared` de 2026-10-07) |

Conferido no código: `security/password.py` (`verify_password`, `verify_dummy_password`), `database/repository.py` (`get_session_context`), `members.py` (padrão do contrato: DTOs, sem `commit`). Nenhum símbolo existente muda de nome; nenhum teste existente quebra.

## 4. Contrato público

```python
async def verify_user_password(
    session: AsyncSession, *, user_id: uuid.UUID, company_id: uuid.UUID, password: str
) -> bool:
    """True only when the password is right and the session is still valid for this company."""
```

| Situação | Retorno |
|----------|---------|
| Senha certa; usuário ativo, sem senha provisória pendente, vínculo ativo com a empresa e empresa ativa | `True` |
| Senha errada | `False` |
| Usuário, vínculo ou empresa inativos, vínculo com outra empresa, senha provisória pendente, usuário inexistente | `False` (tempo de uma verificação real) |
| Senha vazia ou com mais de `PASSWORD_MAX_LENGTH` (128) caracteres | `False`, sem rodar o Argon2 |

Regras do contrato (as mesmas do `members.py`):
- **Nunca faz `commit`.** O caso de uso de quem chama é dono da transação.
- **Nunca registra a senha** em log, exceção ou `repr`. A função não loga nada; quem chama decide o evento (Transactions 04 registra a recusa sem a senha).
- Não devolve o motivo da recusa: o chamador só sabe "confere" ou "não confere".

## 5. Schemas

Nenhum. A validação do corpo (`password` de 1 a 128 caracteres) fica no schema de quem expõe a rota (Transactions 04).

## 6. Especificação técnica

### 6.1. `credentials.py`

```python
"""Password check of the signed-in user, for actions that ask for the password again
(Auth 16). Rules of the public contract: nothing here commits, no password is logged."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.auth.database import repository
from src.modules.auth.security.password import verify_dummy_password, verify_password


async def verify_user_password(
    session: AsyncSession, *, user_id: uuid.UUID, company_id: uuid.UUID, password: str
) -> bool:
    """True only when the password is right and the session is still valid for this company
    (active user, active membership, active company, no pending temporary password)."""
    if not password or len(password) > PASSWORD_MAX_LENGTH:
        return False  # the length is not a secret: no need to spend a hash
    row = await repository.get_session_context(session, user_id, company_id)
    if row is None:
        # Same time as a real check: the answer does not reveal the account state
        await verify_dummy_password(password)
        return False
    user = row[0]
    ok, new_hash = await verify_password(password, user.password_hash)
    if ok and new_hash:
        user.password_hash = new_hash  # transparent rehash, saved by the caller's commit
    return ok
```

- `get_session_context` já aplica os filtros de usuário, vínculo, empresa e senha provisória (Spec 06 revisão 5); a função não repete a regra.
- O rehash entra na transação de quem chama: se o estorno falhar depois, o rehash se perde junto, sem prejuízo (acontece no próximo login).

### 6.2. `public.py`

```python
from src.modules.auth.credentials import verify_user_password
...
__all__ = [
    ...
    # Reauthentication (Auth 16)
    "verify_user_password",
]
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Arquivo novo `credentials.py`, não `members.py` | O `members.py` é o contrato de membros para o `team`; a reautenticação é outro assunto e serve a qualquer módulo |
| D2 | Recusa pelo `get_session_context`, não só pela senha | Um usuário desativado com um access token ainda válido (até 15 min) não consegue estornar digitando a senha certa |
| D3 | `verify_dummy_password` quando a sessão não vale | Mesmo tempo de resposta da senha errada, como no login (Spec 05) |
| D4 | Sem log dentro da função | O evento e o contexto (qual ação pediu a senha) são de quem chama |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] `from src.modules.auth.public import verify_user_password` funciona e o nome está em `__all__`.
- [x] A função não chama `commit` (caso 08).
- [x] Nenhuma ocorrência da senha nos logs capturados durante os testes (caso 10).
- [x] Casos da §10 passando; suíte do `auth` verde.

## 10. Casos de teste

`backend/tests/modules/auth/test_password_check.py` (usa `create_company` e `create_member` de `tests/modules/team/conftest.py`, com `password_hash=await hash_password("Senha@2026")`):

| # | Caso | Esperado |
|---|------|----------|
| 01 | Senha certa, tudo ativo | `True` |
| 02 | Senha errada | `False` |
| 03 | `company_id` de outra empresa | `False` |
| 04 | Usuário inativo (`users.is_active = false`) | `False` |
| 05 | Vínculo inativo | `False` |
| 06 | Senha provisória pendente (`pending=True`) | `False` |
| 07 | `user_id` inexistente | `False`, e `verify_dummy_password` é chamada (monkeypatch conta a chamada) |
| 08 | Depois de `True`, `session.in_transaction()` continua aberta e um `rollback` desfaz o rehash (nada foi commitado) | Hash volta ao original após o rollback |
| 09 | Hash gerado com parâmetros antigos do Argon2 (hasher com custo menor) | `True` e `users.password_hash` trocado na sessão |
| 10 | Senha vazia e senha com 129 caracteres | `False`, sem chamar `verify_password` (monkeypatch); `caplog` não contém a senha em nenhum caso do arquivo |
