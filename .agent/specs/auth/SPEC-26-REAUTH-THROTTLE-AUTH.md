# Auth 26 — Limite de tentativas na reautenticação

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 25, Auth 16 |
| Bloqueia     | Auth 29 |
| Referência   | [roteiro](./ROADMAP-LOGIN-SECURITY-OWNER.md), melhoria 1 |

## 1. Objetivo

Quem acha um aparelho com a sessão aberta pode hoje adivinhar a senha sem limite nas telas que a pedem de novo (estornos, validação da contagem, recebimentos, troca de unidade, PIN, troca da própria senha). Passa a haver um limite por usuário, somando todas as rotas.

## 2. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/credentials.py` | alterar | `verify_user_password` com reserva |
| `backend/src/modules/auth/throttle.py`, `constants.py`, `errors.py`, `security/throttle_keys.py` | alterar | política `REAUTH`, `reauth_blocked`, prefixo `throttle:reauth` |
| `backend/tests/modules/auth/test_password_check.py`, `test_reauth_throttle.py` | alterar, criar | casos da §6 |

**Nenhum arquivo de outro módulo muda**: todos passam por `auth.public.verify_user_password`.

## 3. Contrato da API

Toda rota que pede a senha de novo ganha `423 REAUTH_BLOCKED`, com a mesma mensagem da Auth 25 ("Muitas tentativas com senha incorreta. Tente de novo em N minutos.") e `details.locked_until`. Rotas: `POST /auth/me/password`, `PUT /operational/me/pin`, estornos de movimentação, leitura, contagem e recebimento, validação da contagem e troca de unidade.

## 4. Especificação técnica

`verify_user_password` mantém a assinatura. Senha vazia ou longa demais → `False`, sem contar (hoje já não gasta Argon2).

1. `reserve(REAUTH, ...)`: 5 erros em 15 min, mesmos degraus; `subject_hash` da conta pelo `user_id`, para `clear_account` zerar também este balde;
2. recusado → log `reauth_blocked` e `raise reauth_blocked(locked_until)`, sem Argon2;
3. confere como hoje; certa → `release` e `True`;
4. errada → log `reauth_failed`; no quinto erro, `raise reauth_blocked`; antes, `False` (quem chama responde o `INVALID_PASSWORD` dele).

A reserva usa a sessão própria da Auth 25: quem chama pode ter travas abertas e fazer rollback. Não há linha em comum entre as duas transações, logo não há deadlock. Custo aceito: por um instante o pedido usa duas conexões do pool, como o PIN do `operational`.

## 5. Critérios de aceite

- [ ] Erros em rotas diferentes somam no mesmo limite; usuários diferentes não se afetam.
- [ ] O contador sobrevive ao rollback da rota.
- [ ] O bloqueio da reautenticação não bloqueia o login, nem o contrário.
- [ ] O `INVALID_PASSWORD` de cada rota continua igual antes do limite.

## 6. Casos de teste

`test_reauth_throttle.py`: **01** quatro erros → `False`, o quinto levanta `REAUTH_BLOCKED`; **02** bloqueado, a senha certa também é recusada, sem Argon2; **03** acerto zera; **04** senha vazia ou de 129 caracteres não conta; **05** a sessão de quem chamou é desfeita e a contagem fica; **06** outro usuário da mesma empresa não é afetado; **07** login liberado com a reautenticação bloqueada, e o contrário; **08** trocar a própria senha zera; nova senha provisória zera; **09** logs só com `user_id` e `attempts`; **10** usuário sem acesso conta como erro, com a mesma resposta.
Pela API: **11** dois erros no estorno de movimentação, dois em `/auth/me/password` e um no PIN → o quinto responde `423`; **12** corpo do erro com `locked_until`.
Sessões reais: **13** 20 conferências simultâneas erradas → no máximo 5 chamadas de Argon2.
