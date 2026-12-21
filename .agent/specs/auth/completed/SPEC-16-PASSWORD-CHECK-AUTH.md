# Auth 16 — Conferir a senha do usuário logado (reautenticação)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 08 (`SecurityContext`), Auth 13 (contrato público de membros) |
| Bloqueia     | Transactions 04 |
| Referência   | [acordo do `transactions`](../../../docs/transactions/ACORDO.md) decisões 8, 9 e 10; [roteiro](../../transactions/ROTEIRO-IMPLEMENTACAO.md) passo 1 |

## 1. Objetivo

Dar ao contrato público do `auth` uma função que confere a senha do usuário logado. O estorno de movimentações (Transactions 04) exige que o administrador digite a própria senha a cada estorno (decisão 9). `verify_password` é interno ao `auth` e o `SecurityContext` vem só do JWT, sem consulta ao banco.

## 2. Escopo

**Dentro:** `verify_user_password` em arquivo novo do `auth`, exportada pelo `public.py`; testes da função.

**Fora:** limite de tentativas (decisão 10, risco aceito; acordo §7); rota HTTP de reautenticação ou liberação temporária (decisão 9, descartada; acordo §7); qualquer uso no `inventory` (Transactions 04).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/credentials.py` | criar | `verify_user_password` (§6.1) |
| `backend/src/modules/auth/public.py` | alterar | Importa e exporta `verify_user_password` em `__all__`, num bloco "Reauthentication (Auth 16)" |
| `backend/tests/modules/auth/test_password_check.py` | criar | Casos da §10; nome único em `tests/` (aprendizado `_shared` de 2026-10-07) |

Conferido no código: `security/password.py` (`verify_password`, `verify_dummy_password`), `database/repository.py` (`get_session_context`), `members.py` (padrão do contrato: DTOs, sem `commit`). Nenhum símbolo existente muda de nome; nenhum teste existente quebra.

## 4. Contrato público

`async def verify_user_password(session: AsyncSession, *, user_id: uuid.UUID, company_id: uuid.UUID, password: str) -> bool` — `True` só quando a senha confere e a sessão ainda vale para a empresa.

| Situação | Retorno |
|----------|---------|
| Senha certa; usuário ativo, sem senha provisória pendente, vínculo ativo com a empresa e empresa ativa | `True` |
| Senha errada | `False` |
| Usuário, vínculo ou empresa inativos, vínculo com outra empresa, senha provisória pendente, usuário inexistente | `False` (tempo de uma verificação real) |
| Senha vazia ou com mais de `PASSWORD_MAX_LENGTH` (128) caracteres | `False`, sem rodar o Argon2 |

Regras do contrato (as do `members.py`): **nunca faz `commit`** (o caso de uso de quem chama é dono da transação); **nunca registra a senha** em log, exceção ou `repr` (a função não loga nada; quem chama decide o evento, e Transactions 04 registra a recusa sem a senha); não devolve o motivo da recusa (só "confere" ou "não confere").

## 5. Schemas

Nenhum. A validação do corpo (`password` de 1 a 128 caracteres) fica no schema de quem expõe a rota (Transactions 04).

## 6. Especificação técnica

### 6.1. `credentials.py`

Docstring do módulo (inglês): password check of the signed-in user, for actions that ask for the password again (Auth 16); nothing commits, no password is logged. Imports: `PASSWORD_MAX_LENGTH` (`core/validators/password.py`), `repository`, `verify_dummy_password`, `verify_password`. Fluxo de `verify_user_password`:
1. Senha vazia ou com mais de `PASSWORD_MAX_LENGTH` → `False` (o tamanho não é segredo: não gasta hash).
2. `row = repository.get_session_context(session, user_id, company_id)`; `None` → `verify_dummy_password(password)` (mesmo tempo de uma verificação real: a resposta não revela o estado da conta) e `False`.
3. `ok, new_hash = verify_password(password, row[0].password_hash)`; `ok and new_hash` → `user.password_hash = new_hash` (rehash transparente, gravado pelo commit de quem chama); devolve `ok`.

- `get_session_context` já aplica os filtros de usuário, vínculo, empresa e senha provisória (Spec 06 R5); a função não repete a regra.
- O rehash entra na transação de quem chama: se o estorno falhar depois, o rehash se perde junto, sem prejuízo (acontece no próximo login).

### 6.2. `public.py`

`from src.modules.auth.credentials import verify_user_password` e `"verify_user_password"` no `__all__`, sob o comentário "Reauthentication (Auth 16)".

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Arquivo novo `credentials.py`, não `members.py` | O `members.py` é o contrato de membros para o `team`; a reautenticação é outro assunto e serve a qualquer módulo |
| D2 | Recusa pelo `get_session_context`, não só pela senha | Usuário desativado com access token ainda válido (até 15 min) não consegue estornar digitando a senha certa |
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
