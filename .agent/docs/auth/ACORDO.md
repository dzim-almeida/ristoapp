# Acordo — `auth` (recuperação e troca de senha)

_Última atualização: 2026-12-11 · Status: **fechado** (revisão 1). Specs de backend aprovadas em 2026-12-11 (CORE-03, Auth 18 e Auth 19, com as decisões D2 e D3 da Auth 19); specs de frontend (Auth 20 e Auth 21) aprovadas em 2026-12-12. Sem sessão de design (decisão 4.4)._

Planeja duas funcionalidades do `auth`: **trocar a senha logado** ("Minha conta › Alterar senha", Parte A) e **recuperar a senha por código enviado por e-mail** (Parte B, só para administradores). As specs citam as decisões pelo número (`1.1`, `2.3`...) e as decisões leves pela letra **L** (`L7`).

> **Revisão 1 (2026-12-11) — código no lugar do link (decisão 3.1):** a recuperação usa um código de 6 dígitos enviado por e-mail, digitado na tela, em vez de um link. Mudou: a 2.1 (o código é guardado com HMAC-SHA256 e a `SECRET_KEY`, a tabela ganha `failed_attempts`, validade de 15 min, nome `password_reset_codes`), a 3.2 foi refeita (o `verify` troca e-mail + código por um token de etapa) e entrou a 3.5 (formato do código e limite de tentativas). As demais decisões foram revistas e mantidas.

> **Revisão 2 (2027-01-02) — acesso por link de e-mail ([ADR-001](./adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md)):** o cadastro de empresa e a criação de senha do funcionário passam a usar um link de uso único. Isso revê a 1.2 (o e-mail passa a ser confirmado), a 3.1 só para esse fluxo (o token vai no fragmento da URL, nunca em path ou query), a L2 (o funcionário pede um link, não uma senha provisória), a L5 (vale até a Auth 36) e o item de confirmação de e-mail do §7. **Não mudam:** a recuperação do admin por código de 6 dígitos e a regra 1.1 (funcionário não recupera a senha sozinho).

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| [`README.md`](./README.md) e [`SUMMARY.md`](./SUMMARY.md) | Sessão com duplo token, RTR, senha provisória, reautenticação (Auth 16) |
| [`../../specs/auth/README.md`](../../specs/auth/README.md) §9 | Recuperação de senha registrada como pós-MVP |
| Specs 02 §2, 05, 10 §9, 13, 14, 15 e 16 | Tabela de tokens prevista, login sem enumeração, "Esqueci minha senha" levando ao suporte, senha provisória, token de etapa, tela "Crie sua senha", `verify_user_password` |
| [Acordo do `team`](../team/claude/MEMORY.md) decisões 5, 15 e 25 | Token de etapa, nova senha provisória pelo admin, tela sem Figma |
| [Acordo do `operational`](./../operational/ACORDO.md) decisão 4 e Operational 07 | Código guardado em HMAC, menu "Minha conta" por `meta.accountMenu` |
| `rules/api-contract.md`, `rules/backend-architecture.md` | Token nunca em path ou query (§1.5), `POST` para ação, códigos de erro, `core` sem módulos |
| Código | `auth/{service,router,errors,schema,constants,credentials,members}.py`, `auth/security/tokens.py`, `auth/database/{model,repository}.py`, `team/service.py`, `core/config.py`, `core/database/session.py`, `core/logging.py`, `tests/conftest.py`, `frontend/src/features/auth/constants.ts`, `shared/layout/MainLayout/AppUserMenu.vue`, `shared/components/PinInput/` |

### 1.2. Fatos do sistema que moldaram as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | "Esqueci minha senha" leva ao suporte (`VITE_PASSWORD_HELP_URL`); recuperação ficou pós-MVP | Spec 10 §9 · Spec 02 §2 |
| F2 | O admin gera senha provisória nova para qualquer membro, menos ele mesmo; o membro volta à etapa "Crie sua senha" e perde as sessões | Acordo do `team`, decisão 15 · `team/service.py` (`_forbid_self`) |
| F3 | O admin dono do restaurante não tem a quem pedir: só o suporte | F2 |
| F4 | Não existe troca voluntária de senha. Existem `verify_user_password` (Auth 16), `newPasswordSchema` e `PasswordStrengthMeter` (Spec 15) e o menu "Minha conta" por `meta.accountMenu` (Operational 07) | `auth/credentials.py`, `features/auth/schemas/password.schema.ts`, `AppUserMenu.vue` |
| F5 | O backend não envia e-mail: nenhum provedor, variável ou dependência | `grep` em `backend/` |
| F6 | Nenhuma rota tem limite de tentativas; o `operational` usa `423` com `locked_until` | Spec 03 §9 · `api-contract.md` §5.3 |
| F7 | Revogar sessões derruba o refresh na hora; o access token vale até 15 min | Spec 08 §4.1 · Spec 07 §6 |
| F8 | Um vínculo por usuário e e-mail único; nenhum e-mail foi confirmado (`email_verified_at` não existe) | ADR-001 · Spec 02 §2 |
| F9 | O token de etapa é um JWT `type: challenge` com `purpose`; hoje só `change_password`, com as claims `rm` e `tpi` obrigatórias | `auth/security/tokens.py` |
| F10 | O cookie do refresh vai para `/api/v1/auth`: uma rota sob esse prefixo sabe qual é a sessão atual | `core/config.py` (`REFRESH_COOKIE_PATH`) |
| F11 | O plano gratuito do Render bloqueia SMTP de saída (25, 465, 587); HTTPS funciona | Changelog do Render, set. 2025 |
| F12 | Não há domínio próprio: produção na opção C (proxy da Vercel). O Resend só entrega para qualquer destinatário a partir de um domínio verificado | `docs/auth/SUMMARY.md` (pendências) · documentação do Resend |
| F13 | `httpx` já está instalado (dependência do `fastapi[standard]`) | `backend/uv.lock` |

---

## 2. Decisões

### Papel e escopo (lote 1)

| # | Decisão |
|---|---------|
| 1.1 | **Só o admin recupera a senha sozinho, por e-mail.** Membros (`stockist`, `cook`) continuam pedindo ao admin uma senha provisória nova (decisão 15 do `team`). A tela "Esqueci minha senha" orienta o membro a falar com o administrador |
| 1.2 | **Sem confirmação prévia de e-mail.** O código vai para o e-mail cadastrado; recebê-lo prova o acesso à caixa. A confirmação de e-mail fica fora do escopo (§7) |
| 1.3 | **Envio por `core/email`, com motores trocáveis:** provedor por API HTTP (**Resend**) em produção; `console` e `memory` em desenvolvimento e testes. A feature não conhece o provedor |

### Dados e regras de negócio (lote 2)

| # | Decisão |
|---|---------|
| 2.1 | **Tabela `password_reset_codes`** (revisão 1): `user_id`, `code_hash` (HMAC-SHA256 com a `SECRET_KEY`, porque um código de 6 dígitos em SHA-256 puro seria revertido em segundos), `expires_at` (**15 min**), `failed_attempts`, `verified_at`, `used_at`, `revoked_at`. Um pedido novo invalida os códigos anteriores ainda abertos |
| 2.2 | **No máximo 3 códigos por conta por hora**, contados na tabela da 2.1. Acima disso o pedido é ignorado em silêncio. A resposta do pedido é sempre a mesma. Sem limite por IP (fica com a pendência do login, Spec 03 §9) |
| 2.3 | **Depois de redefinir:** revoga **todas** as sessões do usuário e volta ao login com o e-mail preenchido e o aviso "Senha redefinida". Não abre sessão |
| 2.4 | **Troca logado (Parte A):** exige a senha atual; mantém a sessão atual (pelo cookie) e revoga **todas as outras** |

### Fluxos e contrato da API (lote 3)

| # | Decisão |
|---|---------|
| 3.1 | **Código, não link** (revisão 1): o e-mail traz um código de 6 dígitos que o admin digita na tela. Nenhum token em URL (`api-contract.md` §1.5) |
| 3.2 | **Três passos, três rotas** (refeita na revisão 1): `request` (`{ email }`, sempre `200` igual) → `verify` (`{ email, code }` → token de etapa `purpose = reset_password`, 10 min, amarrado à linha do código; ou `422 RESET_CODE_INVALID`) → `confirm` (`{ challenge_token, new_password }`; `401 STEP_TOKEN_INVALID`, `422 PASSWORD_REUSED`). Tentativas contadas só no `verify` |
| 3.3 | **Troca logado em `POST /api/v1/auth/me/password`** com `{ current_password, new_password }`, Bearer + `verify_origin`, `204`. Senha atual errada: `422 INVALID_PASSWORD` no campo `current_password`; igual à atual: `422 PASSWORD_REUSED` |
| 3.4 | **E-mail em background** (`BackgroundTasks`), depois do commit. Falha do provedor vai para o log (`password_reset_email_failed`) e não vira erro para quem pediu |
| 3.5 | **Código de 6 dígitos, 15 min, 5 erros invalidam o código.** Sempre `422 RESET_CODE_INVALID` ("Código inválido ou vencido. Peça um novo código."), igual para e-mail inexistente, código errado, vencido ou esgotado. Sem `423` (revelaria a conta e permitiria travar o dono) |

### Telas e navegação (lote 4)

| # | Decisão |
|---|---------|
| 4.1 | **Uma rota `/recuperar-senha`** (`guestOnly`, `AuthSplitLayout`) com os três passos na mesma tela e o estado em memória. F5 volta ao passo 1. Botão "Voltar" em cada passo. No fim, login com e-mail preenchido e aviso |
| 4.2 | **Página `/minha-conta/senha`** ("Alterar senha"), no menu do usuário por `accountMenu`, **para todos os papéis**, acima do "Meu PIN". Campos: senha atual, senha nova (com medidor de força) e confirmação |
| 4.3 | **Campo do código:** `BaseInput` com `inputmode="numeric"`, `autocomplete="one-time-code"`, 6 dígitos. Sem componente novo |
| 4.4 | **Sem Figma:** `AuthSplitLayout`, layouts e componentes existentes, como a decisão 25 do `team`. A spec de frontend fixa textos e estados; a skill `verify` substitui a aprovação de frames |

### Regras de detalhe (decisões leves, aceitas em bloco em 2026-12-11)

| # | Decisão |
|---|---------|
| L1 | Recebe código: usuário ativo, com vínculo ativo de `admin`, em empresa ativa. Qualquer outro caso: nada enviado, mesma resposta |
| L2 | Resposta do `request`: sempre `200` com `{ "expires_in": 900 }`. A tela diz "Se este e-mail for de um administrador, enviaremos um código" e "Funcionário? Peça ao administrador uma nova senha provisória" |
| L3 | Resposta do `verify`: `{ "challenge_token", "expires_in": 600 }`, sem cookie e sem sessão. O token leva o id da linha do código (`rid`); o `confirm` marca `used_at` |
| L4 | Senha nova igual à atual é recusada também na recuperação (`422 PASSWORD_REUSED`) |
| L5 | Admin com senha provisória pendente: a recuperação limpa `must_change_password` e `temporary_password_expires_at` |
| L6 | Ao concluir a recuperação ou a troca logado, todos os códigos abertos do usuário são invalidados |
| L7 | O limite de 3 por hora conta todos os códigos emitidos, inclusive os invalidados. "Reenviar código" fica bloqueado por 60 s; há "Usar outro e-mail" |
| L8 | Troca logado sem o cookie do refresh: revoga todas as sessões (não dá para saber qual é a atual) |
| L9 | Política da senha nova igual à atual (8 a 128, `newPasswordSchema`, medidor, confirmação) |
| L10 | Aviso "Sua senha foi alterada" (data, hora, "se não foi você, fale com o suporte"), em background, **só para admins**, depois da recuperação e da troca logado |
| L11 | E-mail do código em texto simples + HTML mínimo, PT-BR. O assunto **não** traz o código |
| L12 | Configuração `EMAIL_BACKEND` (`console`, `memory`, `resend`), `EMAIL_FROM`, `RESEND_API_KEY` (segredo, só no `.env`). **Em produção o `Settings` falha sem `resend`** (mantida pelo usuário depois de ver as consequências: o deploy desta série espera o domínio) |
| L13 | Cliente HTTP do provedor: `httpx` (já instalado, F13) |
| L14 | `/password-reset/*` sem `verify_origin` (não lêem cookie); `/me/password` com `verify_origin`. `no-store` já vale para `/api/v1/auth/*` |
| L15 | Logs: `password_reset_requested`, `password_reset_code_failed`, `password_reset_completed`, `password_changed`, `password_reset_email_failed`. Só `user_id`; nunca e-mail em claro nem o código |
| L16 | `password_reset_codes` sem `company_id` (identidade global, como `refresh_tokens`). Limpeza de linhas antigas fora do escopo |
| L17 | "Esqueci minha senha" no login leva sempre a `/recuperar-senha`; `VITE_PASSWORD_HELP_URL` sai; o link do suporte fica no rodapé do fluxo |

---

## 3. Consequências

| Área | Consequência |
|------|--------------|
| `core` | Pacote `core/email` (mensagem, interface, motores `console`, `memory`, `resend`) e três variáveis no `Settings`, com a checagem de produção (L12) |
| `auth` (backend) | Tabela e migração `password_reset_codes`; `ChallengePurpose.RESET_PASSWORD` com claim `rid`; rotas `/password-reset/{request,verify,confirm}` e `/me/password`; erros `RESET_CODE_INVALID` e `INVALID_PASSWORD` (campo `current_password`); e-mails do código e do aviso |
| `auth` (frontend) | Rota `/recuperar-senha` com três passos; página `/minha-conta/senha`; link do login; `VITE_PASSWORD_HELP_URL` removido |
| `team` | Nenhuma mudança. A decisão 15 continua sendo a recuperação dos membros |
| `operational` | "Meu PIN" desce uma posição no menu da conta (ordem do `accountMenu`) |
| Banco | Uma tabela nova, sem `company_id` |
| Infra | Domínio próprio, conta no Resend, DNS (SPF, DKIM, DMARC) e três variáveis no Render **antes** do deploy (L12). Ver §6 |
| Testes | Motor `memory` nos testes; casos de enumeração (mesma resposta), limite por hora, 5 erros, uso único, revogação de sessões, aviso só para admin, sessão atual mantida |

---

## 4. Endpoints e erros

Prefixo `/api/v1/auth`. Formatos finais nas specs.

| Método | Rota | Autenticação | Sucesso | Spec |
|--------|------|--------------|---------|------|
| POST | `/me/password` | Bearer + cookie + `Origin` | `204` | Auth 18 |
| POST | `/password-reset/request` | Nenhuma | `200` `{ expires_in }` (sempre) | Auth 19 |
| POST | `/password-reset/verify` | Nenhuma | `200` `{ challenge_token, expires_in }` | Auth 19 |
| POST | `/password-reset/confirm` | Token de etapa no corpo | `200` `{ email }` | Auth 19 |

| Código | Status | Quando | Spec |
|--------|--------|--------|------|
| `INVALID_PASSWORD` | 422 | Senha atual errada (ou sessão que não vale mais), `field = current_password` | Auth 18 |
| `PASSWORD_REUSED` | 422 | Senha nova igual à atual, `field = new_password` (mensagem "diferente da senha atual") | Auth 18 · Auth 19 |
| `RESET_CODE_INVALID` | 422 | E-mail sem código, código errado, vencido, já usado ou esgotado, `field = code` | Auth 19 |
| `STEP_TOKEN_INVALID` | 401 | Token de etapa da recuperação ausente, vencido, de outro propósito ou já usado | Auth 19 |
| `VALIDATION_ERROR` | 422 | Corpo inválido | — |

---

## 5. Specs

Série de 5 specs em 2 módulos. Branch `feat/auth`, um commit por spec concluída e um único PR para `develop` no fim. Sem roteiro de cruzamento entre módulos: a ordem abaixo basta (skill `spec` §2.7 vale quando a série cruza módulos de negócio).

| Passo | Spec | Camada | Escopo | Depende de |
|-------|------|--------|--------|------------|
| 1 | CORE-03 | Backend | `core/email`, motores, `Settings`, dependência `httpx` explícita | — |
| 2 | Auth 18 | Backend | `POST /me/password`, aviso por e-mail ao admin | CORE-03, Auth 16 |
| 3 | Auth 19 | Backend | `password_reset_codes`, `request`/`verify`/`confirm`, e-mail do código, invalidação dos códigos na troca logado | CORE-03, Auth 18 |
| 4 | Auth 20 | Frontend | Página "Alterar senha" (`/minha-conta/senha`) | Auth 18 |
| 5 | Auth 21 | Frontend | Fluxo `/recuperar-senha` e link do login | Auth 19 |

### Telas e estados (insumo das specs de frontend; sem Figma, decisão 4.4)

| Tela | Estados |
|------|---------|
| Recuperar senha — passo 1 (e-mail) | Vazio · e-mail inválido · enviando · enviado (vai ao passo 2) · erro de rede |
| Recuperar senha — passo 2 (código) | Vazio · enviando · código inválido ou vencido · reenviar bloqueado (60 s) · reenviado · usar outro e-mail · erro de rede |
| Recuperar senha — passo 3 (senha nova) | Vazio · força da senha · confirmação diferente · enviando · senha igual à atual · prazo da etapa vencido (volta ao passo 1 com aviso) |
| Login | Aviso "Senha redefinida. Entre com a nova senha." com e-mail preenchido |
| Alterar senha (`/minha-conta/senha`) | Vazio · força da senha · confirmação diferente · enviando · senha atual incorreta · senha igual à atual · sucesso (aviso e formulário limpo) |

---

## 6. Pontos pendentes

| # | Ponto | Responsável | Situação |
|---|-------|-------------|----------|
| P1 | Registrar domínio próprio (ex.: `ristoapp.com.br`) | Usuário | Aberto. Bloqueia o deploy da série em produção (L12) |
| P2 | Conta no Resend, domínio de envio verificado (SPF, DKIM, DMARC) e API key só de envio | Usuário | Aberto |
| P3 | `EMAIL_BACKEND=resend`, `EMAIL_FROM` e `RESEND_API_KEY` no Render | Usuário | Aberto |
| P4 | Testar a entrega no Gmail e no Outlook (spam) | Usuário | Aberto; entra na verificação final como "não verificado: depende do domínio" |
| P5 | Incluir o Resend (operador, transferência internacional) na Política de Privacidade | Jurídico | Aberto; junto da pendência dos termos (Spec 11 §9) |
| P6 | Plano gratuito do Resend: 100 e-mails por dia somando todos os restaurantes; Pro (US$ 20) quando o volume crescer | Usuário | Acompanhar |

---

## 7. Fora do escopo

- **Recuperação por e-mail para membros** (decisão 1.1): seguem pelo admin.
- **Confirmação de e-mail** e a coluna `users.email_verified_at` (decisão 1.2).
- **Limite de tentativas por IP** e no login e cadastro (Spec 03 §9).
- **Limite de tentativas da senha atual** em `/me/password` (mesmo risco aceito na Auth 16, decisão 10 do `transactions`).
- **"Sair de todos os dispositivos"** como ação própria (Spec 07 §6).
- **Fila de e-mails (outbox)** e reenvio automático (decisão 3.4).
- **Limpeza periódica** de `password_reset_codes` (L16).
- **Troca de e-mail** e edição do próprio perfil.
- **Campo de código com caixinhas** (decisão 4.3).
