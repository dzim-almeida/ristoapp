# Core — Histórico de alterações

## 2027-01-02 — CORE-06 URL pública do app e botão no e-mail
**Módulos afetados:** core, infraestrutura (`.env.example`, `docker-compose.yml`)
### Adicionado
- `Settings.APP_BASE_URL` (padrão `http://localhost:5173`, linha vazia vale o padrão, sem espaços nas pontas nem barra no fim): só esquema e host; recusa usuário, senha, caminho, query, fragmento, porta inválida e espaço no meio. Em produção exige `https` e recusa `localhost`, `127.0.0.1` e `[::1]`.
- `app_url(path, fragment=...)` em `core/email`: endereço absoluto de uma tela. Segredo só no fragmento (ADR-001 do auth).
- Bloco `Button(label, url)` no layout: link em botão, o endereço em texto abaixo e, na versão em texto, sozinho numa linha. Só `http` e `https`, e a recusa não repete o endereço, que pode levar um token.
- Casos 01 a 11 em `tests/core/test_config.py` e `test_email_layout.py`.
### Alterado
- `tests/conftest.py` fixa `APP_BASE_URL`; as configurações de produção dos testes (`test_config.py`, `test_app.py`, `test_tenant_context.py`, `test_seed.py`) ganham um endereço `https`.
### Decisões
- **Produção não sobe sem `APP_BASE_URL`**: a variável precisa estar no Render antes do deploy. Nenhum e-mail atual mudou (saída igual byte a byte).

## 2026-12-29 — CORE-05 Rota `/ping`
**Módulos afetados:** core, regras (`api-contract` §1.1, `backend-architecture`)
### Adicionado
- `GET /ping` em `src/core/health.py`: pública, fora do envelope, responde `{"status": "ok"}` sem consultar o banco. Serve ao agendador externo que mantém a API acordada no plano grátis do Render.
- Casos 1 a 4 em `tests/core/test_app.py`, com um `get_db` que sempre falha para provar que a rota não usa o banco.
- Seção "Manter a API acordada" no `README.md` do módulo.
### Decisões
- O `/ping` não substitui o `/health`, que não mudou e segue como Health Check Path do Render (usuário, Revisão 1). Consequência conhecida: a checagem do Render mantém o Neon ativo enquanto a API estiver acordada.

## 2026-12-28 — CORE-04 Layout dos e-mails e endereço de resposta
**Módulos afetados:** core, auth (os dois e-mails passam ao layout), frontend (arquivo estático `public/email/logo.png`), infraestrutura (`.env.example`)
### Adicionado
- `src/core/email/layout.py`: blocos de texto puro `Paragraph` (com `muted`) e `Highlight`, `EmailBrand`, `get_email_brand()` (lido do `Settings`, uma vez por processo) e `compose_email`, que gera juntas a versão HTML e a de texto. HTML em tabelas com CSS dentro das tags: pré-cabeçalho escondido, cabeçalho com o logo (ou "RistoApp" em texto, sem imagem quebrada) e faixa vermelha, corpo, rodapé, `lang="pt-BR"` e esquema de cores claro. Tudo o que vem de fora é escapado, o `Highlight` incluído.
- `EmailMessage.reply_to`: a Resend recebe `reply_to` (lista) só quando a mensagem tem um; o motor `console` mostra `reply_to=` no log.
- `Settings.EMAIL_REPLY_TO` (precisa ter um endereço; em produção, fora de `.invalid`) e `EMAIL_LOGO_URL` (só `https://`), opcionais também em produção; linha vazia no `.env` vira `None`.
- `frontend/public/email/logo.png`: o `logo.svg` em 332×80 (2x), fundo transparente, gerado com o Chromium.
- Testes: `tests/core/test_email_layout.py` (casos 01 a 15), casos 16 a 18 em `test_email.py`, 19 a 23 em `test_config.py`.
### Alterado
- Rodapé: com `EMAIL_REPLY_TO`, "Precisa de ajuda? Responda este e-mail ou escreva para ..."; sem ele, "Este é um e-mail automático. Não responda.". As duas variáveis no `backend/.env.example`, vazias; `tests/conftest.py` as fixa vazias.
### Decisões
- Spec aprovada pelo usuário em 2026-12-28 com todas as recomendações (D1 a D8). Entrega real no Gmail e no Outlook não verificada: depende do domínio (pendência P4 do acordo do `auth`).

## 2026-12-12 — CORE-03 Envio de e-mail (`core/email`)
**Módulos afetados:** core, auth (specs 18 e 19 passam a usar o pacote), infraestrutura (`pyproject.toml`, `.env.example`)
### Adicionado
- Pacote `src/core/email/`: `EmailMessage`, `EmailSender` (`Protocol`), `EmailSendError` e `get_email_sender()` (um motor por processo, escolhido pelo `Settings`). Motores `console` (log em INFO, só desenvolvimento), `memory` (caixa de saída dos testes) e `resend` (API HTTP via `httpx`, porta 443; o erro nunca carrega destinatário, assunto nem corpo).
- `Settings.EMAIL_BACKEND` (`console`, `memory`, `resend`), `EMAIL_FROM` (precisa ter um endereço) e `RESEND_API_KEY` (`SecretStr`). Em produção o `Settings` exige `resend`, a chave e um `EMAIL_FROM` fora de `.invalid`.
- `httpx>=0.28.1` como dependência direta (já vinha pelo `fastapi[standard]`).
- Fixture `email_outbox` no `tests/conftest.py`; `tests/core/test_email.py`; casos 11 a 15 em `tests/core/test_config.py`.
### Alterado
- `tests/conftest.py` fixa `EMAIL_BACKEND=memory` e descarta `RESEND_API_KEY` do ambiente; fixtures de produção de `test_app.py`, `test_tenant_context.py` e `test_seed.py` com as variáveis de e-mail; `backend/.env.example` com o bloco de e-mail.
### Decisões
- A `RESEND_API_KEY` só existe no `.env` e no Render; nenhum valor entra em código, testes ou docs.

## 2026-11-13 — CORE-02 Contexto de tenant e configuração do Modo Operacional
**Módulos afetados:** core, infraestrutura (`Dockerfile`, `docker-compose.yml`)
### Adicionado
- `src/core/context.py` com o `Protocol` `TenantContext` (`company_id`, `role: str`), `runtime_checkable`. `SecurityContext` o satisfaz sem mudar.
- `Settings.OPERATIONAL_PAIRING_SECRET` (`SecretStr`, mínimo de 32 caracteres, obrigatório fora de `development`/`test`), a propriedade `operational_pairing_secret` e `operational_cookie_params` (`ristoapp_device`, `Path=/api/v1/operational`, `HttpOnly`, `secure`/`samesite`/`domain` do refresh).
- `tests/core/test_tenant_context.py`.
### Alterado
- Uvicorn com `--proxy-headers --forwarded-allow-ips='*'` no `backend/Dockerfile` e no `docker-compose.yml`, para o IP real do cliente atrás do proxy do Render (`DOCKER_SETUP.md`).
- `backend/.env.example` com `OPERATIONAL_PAIRING_SECRET`; fixture `production_app` de `tests/core/test_app.py` com o segredo.

## 2026-10-01 — Logger do módulo `team`
**Módulos afetados:** core (`logging.py`), team (testes de log)
### Adicionado
- Logger `src.modules.team` com `logs/team.log` (`INFO`, sem propagar, como o `auth`). Antes, os eventos `team_member_*` de nível `info` não chegavam a nenhum handler.
- `tests/core/test_logging.py`; fixture `team_logs` no `conftest.py` do `team`, que liga o `caplog` ao logger do módulo.

## 2026-09-24 — CORE-01 Padrão de respostas da API
**Módulos afetados:** core, auth (specs 04–09 revisadas)
### Adicionado
- `src/core/schemas.py` com `SuccessResponse`, `PaginatedResponse`, `PaginationParams`, `PaginationMeta`, `ErrorResponse`, `ErrorBody`, `ErrorDetail`.
- `src/core/errors.py` com `AppError`, subclasses genéricas e handlers globais (AppError, 422, HTTPException, 500).
- `src/__init__.py`.
- `tests/conftest.py` (`anyio_backend`), `tests/core/test_schemas.py` e `tests/core/test_errors.py`.
### Alterado
- `src/main.py`: imports `src.`, `register_error_handlers(app)`, `responses` 422/500 com `ErrorResponse`.
- `src/core/logging.py`: loggers `src.core`, `src.modules.auth` e `src.modules.inventory`.
- Notas de revisão nas specs de auth 04–09 e no índice de auth; regra de backend (estrutura, respostas, imports); índices de módulos.
### Decisões
- Envelope em toda a API, com o campo `success`, e 422 normalizado (usuário, 2026-09-24).
- Unificação dos imports em `src.` antecipada da Spec 01, via `src/__init__.py`, sem mudar o comando `fastapi dev ./src/main.py` (usuário, 2026-09-24).
- `/health` fica fora do envelope.
