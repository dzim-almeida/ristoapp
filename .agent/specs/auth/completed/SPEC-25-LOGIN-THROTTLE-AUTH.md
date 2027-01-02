# Auth 25 — Limite de tentativas no login

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2027-01-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 05, Auth 23 (campos no log), Auth 24 (ordem das migrações) |
| Bloqueia     | Auth 26, Auth 27, Auth 28, Auth 29 |
| Referência   | [roteiro](../ROADMAP-LOGIN-SECURITY-OWNER.md), melhoria 1 e correção (c); `api-contract.md` §5.3 (`423`) |

> **Revisão 1 (2027-01-02), da implementação:**
> - **§5.4, passo 5** (aprovado pela coordenadora do lote): hash diferente do conferido também é o que o rehash de outro login do mesmo usuário deixa (parâmetros novos do Argon2), e o texto literal responderia `401` à senha certa. Nesse caso o login confere **uma** vez a senha contra o hash atual:
>   1. sem laço: se na segunda trava o hash mudou outra vez, `401 INVALID_CREDENTIALS`;
>   2. sem novo `reserve` (é a senha do mesmo pedido, não um palpite novo), com a trava e a conexão soltas durante o Argon2;
>   3. depois da segunda trava, `is_active`, `must_change_password`, validade da senha provisória e vínculo vêm do usuário relido;
>   4. o hash novo gravado é o da conferência que valeu: se outro login já fez o rehash, nada é regravado.
>
>   Senha de fato trocada → a segunda conferência falha → `401`. Custa um Argon2 a mais, só nessa corrida.
> - **§5.2:** `lock_level` para no último degrau, para o `SmallInteger` não estourar num ataque longo. O bloqueio não muda. `purge_stale` roda logo depois da senha aceita, antes da trava, sem sessão criada pela metade se ele falhar.
> - **Fora da lista da §3:** `router.py` (passa o `client_ip`, pedido pela §5.4).

## 1. Objetivo

Limitar a adivinhação de senha no `POST /auth/login`, sem revelar quais e-mails existem, e parar de segurar a conexão do banco durante o Argon2.

## 2. Escopo

**Dentro:** tabela `login_throttles`, `throttle.py`, login com limite, conexão liberada, limpeza das linhas velhas, zerar ao trocar a senha.
**Fora:** reautenticação (Auth 26), aparelho confiável (Auth 27), recuperação (Auth 28), limite por IP no login (segunda fase: o `X-Forwarded-For` é falsificável hoje).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/database/model.py` | alterar | `LoginThrottle` |
| `backend/alembic/versions/<rev>_auth_add_login_throttles.py` | criar | tabela |
| `backend/src/modules/auth/database/repository.py` | alterar | consultas da §5.2 |
| `backend/src/modules/auth/security/throttle_keys.py` | criar | chaves HMAC |
| `backend/src/modules/auth/throttle.py` | criar | políticas, `reserve`, `release`, `clear_account`, `purge_stale` |
| `backend/src/modules/auth/service.py` | alterar | `login`; zerar em `change_password`, `change_own_password` e `confirm_password_reset` |
| `backend/src/modules/auth/members.py` | alterar | zerar em `reset_temporary_password` |
| `backend/src/modules/auth/errors.py`, `constants.py` | alterar | `login_blocked`; limites |
| `backend/src/modules/auth/README.md` | alterar | dois arquivos novos |
| `backend/tests/conftest.py` | alterar | sessão do contador ligada ao banco de testes (§5.5) |
| `backend/tests/modules/auth/test_login_throttle.py`, `test_login.py` | criar, alterar | casos da §8 |

## 4. Contrato da API

`POST /auth/login` ganha `423 LOGIN_BLOCKED`:

```json
{ "success": false, "error": { "code": "LOGIN_BLOCKED", "message": "Muitas tentativas com senha incorreta. Tente de novo em 5 minutos.", "field": null,
  "details": [{ "field": "locked_until", "message": "2027-01-02T12:05:00+00:00" }] } }
```

- Mesmo corpo para e-mail existente e inexistente. Os minutos são arredondados para cima ("1 minuto" no singular).
- O erro que atinge o limite já responde `423`, com o bloqueio que acabou de começar. Antes dele, `401 INVALID_CREDENTIALS`, sem contagem de tentativas restantes (ela ajudaria o atacante).
- Bloqueado, a API não confere a senha: a senha certa também recebe `423`.

## 5. Especificação técnica

### 5.1. Tabela `login_throttles`

`UUIDPrimaryKeyMixin`, `TimestampMixin`. **Sem `company_id` e sem chave estrangeira**: o e-mail pode não existir, e uma FK para `users` faria o contador esperar a trava que o próprio pedido segura (`change_own_password` trava o usuário).

| Coluna | Tipo | Uso |
|--------|------|-----|
| `scope` | `String(20)` | política (`login`; outras nas próximas specs). Sem CHECK, para não pedir migração a cada uma |
| `key_hash` | `String(64)`, único | HMAC do balde |
| `subject_hash` | `String(64)`, indexado | HMAC da conta: zera todos os baldes dela |
| `attempts` | `Integer`, CHECK `>= 0` | tentativas da janela |
| `window_started_at`, `last_attempt_at` | `timestamptz` | janela e limpeza (índice em `last_attempt_at`) |
| `lock_level` | `SmallInteger`, CHECK `>= 0` | degrau do bloqueio |
| `locked_until` | `timestamptz`, nulo | fim do bloqueio |

Nenhum e-mail, IP ou senha em claro.

### 5.2. `throttle.py`

```python
@dataclass(frozen=True, slots=True)
class ThrottlePolicy:
    scope: str
    limit: int
    window: timedelta
    blocks: tuple[timedelta, ...]  # one per lock level; the last one repeats

LOGIN = ThrottlePolicy("login", 10, timedelta(minutes=15), (1, 5, 15 and 60 minutes))

@dataclass(frozen=True, slots=True)
class Reservation:
    key_hash: str
    allowed: bool
    attempts: int
    locked_until: datetime | None
```

- `reserve(policy, *, key_hash, subject_hash) -> Reservation`: conta **antes** da conferência, numa sessão própria (`_session_factory`, por padrão `AsyncSessionLocal`), com `commit`. Uma transação:
  1. `INSERT ... ON CONFLICT (key_hash) DO UPDATE SET updated_at = now() RETURNING` a linha: cria ou trava, num comando só;
  2. com a linha travada, calcula em Python: bloqueio em curso → `allowed = False`, sem escrever; janela vencida ou bloqueio já cumprido → a contagem recomeça em 1; senão soma 1; última tentativa há mais de 24 h → `lock_level` volta a 0;
  3. a tentativa de número `limit` é permitida e **já** grava `lock_level + 1` e `locked_until`: quem chega em paralelo depois dela é recusado.
- `release(reservation)`: senha certa → apaga a linha.
- `clear_account(session, *, user_id, email)`: apaga os baldes da conta **na transação de quem chama**, sem `commit`. Regra: depois dela, o mesmo pedido não pode chamar `reserve` (esperaria a própria trava).
- `purge_stale()`: até 100 linhas com `last_attempt_at` de mais de 24 h e sem bloqueio em curso, com `FOR UPDATE SKIP LOCKED`. Roda depois de cada login aceito. Evita que e-mails inventados encham a tabela.
- Falha do banco no contador sobe como `500`: o login não segue sem contar.

### 5.3. `security/throttle_keys.py`

`HMAC-SHA256(SECRET_KEY, "<prefixo>:<valor>")`, um prefixo por uso (`throttle:login`, `throttle:account-email`, `throttle:account-user`), para uma chave nunca valer por outra nem por um código de recuperação.

### 5.4. `service.login`

1. lê o usuário pelo e-mail e faz `await session.commit()` (nada foi escrito; devolve a conexão ao pool antes do Argon2);
2. `reserve`; recusado → log `login_blocked` e `login_blocked(locked_until)`, **sem** Argon2;
3. confere a senha, ou o hash de mentira se o e-mail não existe;
4. errada → log `login_failed`; `login_blocked` se `reservation.locked_until`, senão `invalid_credentials`;
5. certa → `release`; trava e relê o usuário com `SELECT ... FOR NO KEY UPDATE` (`with_for_update(key_share=True)`, `populate_existing`), no lugar do `lock_user` que o login ganhou na Auth 24; se ele sumiu ou o `password_hash` mudou durante a conferência → `invalid_credentials`. Sem isso, uma troca de senha no meio do login deixaria nascer uma sessão com a senha antiga;
6. lê o vínculo e a empresa **depois** da trava, com dado fresco (`populate_existing`), e segue como hoje (conta desativada, sem empresa, etapa da senha provisória, sessão). Fecha a pendência da Auth 24: um login em andamento durante uma desativação já tinha lido o vínculo e abria uma sessão que voltava a valer na reativação. Quem chega depois da desativação é recusado; quem chegou antes tem a sessão apagada por ela.

`FOR NO KEY UPDATE` e não `FOR UPDATE`: o `refresh` segura a linha do token e insere outra com FK para `users` (`KEY SHARE`), e as duas ordens dariam deadlock. A ordem é sempre `users` antes de `refresh_tokens` ([aprendizado](../../../docs/auth/learn/2027-01-02-session-lock-order-users-before-refresh-tokens.md)).

Logs (`info` no erro, `warning` no bloqueio): `user_id` ou nulo, `account` (12 primeiros caracteres do `subject_hash`), `attempts`, `client_ip`. Nunca senha nem e-mail. `login` recebe `client_ip` do router.

`clear_account` entra em `change_password`, `change_own_password`, `confirm_password_reset` e `reset_temporary_password`, na mesma transação da senha nova.

### 5.5. Testes

`db_engine` (sessão) aponta `throttle._session_factory` para um `async_sessionmaker` do banco de testes; `db_session` troca, durante o teste, por uma fábrica de `AsyncSession` na **mesma conexão**, com `join_transaction_mode="create_savepoint"`, e restaura no fim. Assim o contador some no rollback, e nenhum teste usa o `AsyncSessionLocal` do app. Teste com sessões reais usa e-mail próprio e apaga as suas linhas.

## 6. Limites

| Constante | Valor |
|-----------|-------|
| `LOGIN_MAX_ATTEMPTS` | 10 |
| `LOGIN_WINDOW` | 15 min |
| `LOCK_DURATIONS` | 1, 5, 15 e 60 min; o último se repete |
| `LOCK_LEVEL_RESET` | 24 h sem tentativa |

## 7. Critérios de aceite

- [x] E-mail existente e inexistente recebem as mesmas respostas, na mesma ordem, do 1º ao 11º erro.
- [x] Bloqueado, nenhuma função de Argon2 é chamada.
- [x] 30 tentativas simultâneas conferem no máximo 10 senhas.
- [x] Nenhuma conexão do pool fica presa durante o Argon2 do login.
- [x] O contador sobrevive ao erro da requisição.
- [x] Nenhum log tem senha nem e-mail. `uv run alembic check` sem diferença; um só head.

## 8. Casos de teste

`test_login_throttle.py`: **01** nove erros → `401`, o décimo → `423` com `locked_until` a 1 min; **02** mesma sequência para e-mail inexistente, corpos iguais (fora o horário); **03** bloqueado, a senha certa → `423`, e nem `verify_password` nem `verify_dummy_password` são chamadas; **04** acerto antes do limite zera a contagem; **05** janela de 15 min vencida recomeça; **06** degraus 1, 5, 15, 60 e 60 min; **07** 24 h sem tentativa volta ao primeiro degrau; **08** bloqueio vencido: a senha certa entra; **09** a décima tentativa certa entra e zera; **10** e-mail com maiúsculas ou espaços cai no mesmo balde; **11** contas diferentes não se afetam; **12** senha certa de conta desativada não conta erro; **13** senha provisória certa zera; **14–17** cada uma das quatro trocas de senha zera o bloqueio da conta e não o de outra; **18** `purge_stale` apaga só o velho e sem bloqueio; **19** logs `login_failed` e `login_blocked` com os campos da §5.4, sem senha nem e-mail; **20** nenhuma coluna guarda o e-mail; **21** a mensagem usa "1 minuto" e "5 minutos".
Com sessões reais: **22** 30 logins errados simultâneos → no máximo 10 conferências de senha (conte as chamadas), e o teste falha se a reserva vier depois da conferência; **23** com a senha trocada durante o Argon2 (espera no meio da conferência) → `401` e nenhuma sessão criada; **25** login em andamento e desativação do vínculo, nas duas ordens: nenhum token aberto no fim, e reativar não devolve sessão; **24** durante o Argon2 do login, `engine.pool.checkedout()` não conta a conexão do pedido.
