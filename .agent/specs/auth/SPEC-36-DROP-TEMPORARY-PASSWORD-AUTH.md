# Auth 36 — Limpeza da senha provisória (M3)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog — **não implementar na entrega do acesso por link** |
| Camada       | Backend (FastAPI) e Frontend (Vue 3 + TypeScript) |
| Dependências | Auth 31 a 35, Team 08 e 09 **em produção há pelo menos 7 dias** |
| Bloqueia     | — |
| Referência   | [ADR-001](../../docs/auth/adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md) §3; [roteiro](./ROTEIRO-ACESSO-POR-LINK.md) |

## 1. Objetivo

Remover o fluxo antigo: etapa de senha provisória no login, tela `/nova-senha` e colunas. Sete dias é a validade da última senha provisória emitida antes da virada.

## 2. Antes de começar

Conferir em produção (leitura, feita pelo dono do produto) quantos usuários ainda têm `must_change_password = true`. Eles passam a precisar de um link novo; avisar os restaurantes se forem muitos.

## 3. Migração M3

**Ordem obrigatória, na mesma transação:**

1. Para cada usuário com `must_change_password = true`: `password_hash` = hash Argon2 de um segredo aleatório, um por linha, e `email_verified_at = NULL`. **Sem este passo, apagar a marca transformaria a senha provisória, que o admin conhece, em senha definitiva.**
2. Apagar as sessões desses usuários.
3. Remover os CHECKs `temporary_password_expiry` e `temporary_password_issued` e as colunas `must_change_password`, `temporary_password_expires_at`, `temporary_password_issued_at`, `temporary_password_issued_by`.

O `downgrade` recria as colunas vazias e não recupera as senhas: irreversível na prática. Código e migração vão na mesma release, e o código anterior não funciona com o banco novo: fazer o deploy fora do horário de uso.

## 4. Arquivos afetados

| Arquivo | O quê sai |
|---------|-----------|
| `backend/src/modules/auth/database/{model,repository}.py` | Colunas, CHECKs e filtros por `must_change_password` |
| `backend/src/modules/auth/{service,password_setup,router,schema,errors,constants,members}.py` | `change_password`, `LoginChallengeResponse`, `TEMPORARY_PASSWORD_*`; pendente = não confirmado |
| `backend/src/modules/auth/security/{password,tokens}.py` | `generate_temporary_password`, propósito `change_password` |
| `frontend/src/features/auth/` | `/nova-senha`, `ChangePasswordView`, `ChangePasswordForm`, `useChangePassword`, `passwordChallenge` da store |
| Testes correspondentes | Os do fluxo antigo saem; os de login passam a esperar só sessão |

**Decisão:** `next_step: "session"` continua na resposta do login, com um valor só, para não quebrar abas abertas durante o deploy. O token de etapa da recuperação por código (Auth 19) não muda.

## 5. Critérios de aceite

- [ ] `grep -rn "must_change_password\|temporary_password" backend/src frontend/src` sem resultado.
- [ ] Usuário com senha provisória pendente antes da M3: a senha provisória **não** entra depois, ele aparece como "Aguardando confirmação do e-mail" e entra por um link novo.
- [ ] Usuários normais entram com a mesma senha, e as sessões deles continuam.
- [ ] Suítes completas verdes.

## 6. Casos de teste

1. Migração com os três tipos de usuário (normal, provisória vigente, provisória vencida), conferindo senha, confirmação e sessões de cada um. 2. Login sem etapa. 3. `POST /auth/change-password` → `404`. 4. `/nova-senha` no frontend → página não encontrada. 5. Filtro e exclusão de pendentes só por confirmação.
