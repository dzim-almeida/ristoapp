# Spec 07 — Logout

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 2                        |
| Camada       | Backend (FastAPI)                                         |
| Dependências | Specs 01 a 06                                             |
| Bloqueia     | Spec 09                                                   |
| Referência   | RFC — Seção 4 (`POST /auth/logout`)                       |

> **Revisão 1 (2026-09-24) — envelope ([CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** o `204` continua sem corpo. Erros (ex.: `ORIGIN_NOT_ALLOWED`) saem em `{"success": false, "error": {...}}`; nos testes, ler `body["error"]["code"]`.
>
> **Revisão 2 (2026-09-24) — cookies no router (decisão do usuário):** o service **não** recebe `Request` nem `Response` (regra de backend §2). O router lê o cookie (`read_refresh_cookie`) e passa o valor cru; o service devolve um `IssuedSession` (`auth: AuthResponse`, `refresh_token`, `refresh_expires_at`, `persistent`) e o router grava (`set_refresh_cookie`) ou apaga (`clear_refresh_cookie`) o cookie. O contrato HTTP não muda. O critério "`/refresh` com o cookie antigo retorna `401`" vale depois da janela de 30 s; logo após o logout a resposta é `409 REFRESH_RACE`, como o caso 07 prevê; o teste cobre os dois momentos. Trechos que passam `request`/`response` ao service valem como comportamento, não assinatura.

## 1. Objetivo

`POST /api/v1/auth/logout`: encerra a sessão **do dispositivo atual** (revoga o refresh token do cookie e remove o cookie do navegador).

## 2. Escopo

**Dentro:** revogação do refresh token do dispositivo; remoção do cookie; idempotência (logout repetido ou sem sessão não gera erro).

**Fora:** "Sair de todos os dispositivos" (futuro, §6); limpeza do estado no frontend e aviso às outras abas (Spec 09).

## 3. Arquivos afetados

`backend/src/modules/auth/`: `router.py` (`POST /logout`), `service.py` (`logout()`), `database/repository.py` (conferir `revoke_refresh_token_by_hash`, criada na Spec 05).

## 4. Contrato da API

### `POST /api/v1/auth/logout`

**Request:** sem corpo e **sem** `Authorization`; o refresh token vai no cookie. **Response `204 No Content`**, sempre que a origem for permitida, com `Set-Cookie` removendo o refresh token (`Max-Age=0`) e `Cache-Control: no-store`.

| Status | `code` | Quando |
|--------|--------|--------|
| `403` | `ORIGIN_NOT_ALLOWED` | `Origin` presente e fora de `CORS_ORIGINS` (Spec 06 §6.7) |

**Não exige o access token:** o usuário pode clicar em "Sair" com o access token expirado; exigir o token forçaria um refresh só para sair (rotacionando o cookie à toa). A sessão é identificada pelo cookie.

## 5. Especificação técnica

### 5.1. `service.logout()`

Lê o cookie (`read_refresh_cookie`); sem cookie, retorna; senão `revoke_refresh_token_by_hash(session, hash_refresh_token(raw))` e `commit`.

### 5.2. `repository.revoke_refresh_token_by_hash()`

`UPDATE refresh_tokens SET revoked_at = now(), updated_at = now() WHERE token_hash = :hash AND revoked_at IS NULL`.
- **Só tokens ainda não revogados:** um token já revogado mantém o `revoked_at` original (sobrescrever mudaria o horário que a Spec 06 usa para decidir entre `REFRESH_RACE` e reuso).
- **Não verifica validade nem dono:** revogar token expirado ou de outro usuário não causa dano (o objetivo é o token não servir mais).

### 5.3. Router

`POST /logout`, `status_code=204`, `dependencies=[Depends(verify_origin)]`; após `service.logout`, cria a `Response(status_code=204)` no próprio router (garante o `Set-Cookie` de remoção nela), aplica `clear_refresh_cookie` e `Cache-Control: no-store`.

### 5.4. Idempotência

| Situação | Banco | Resposta |
|----------|-------|----------|
| Cookie com token válido | Token revogado | `204`, cookie removido |
| Cookie com token já revogado | Nada muda | `204`, cookie removido |
| Cookie com token expirado ou desconhecido | Nada muda | `204`, cookie removido |
| Sem cookie | Nada muda | `204`, cookie removido |

- O logout **nunca** dispara a detecção de reuso da Spec 06, mesmo com token revogado (quem apresenta um token no logout quer encerrar a sessão, não obter acesso).
- **O caminho inverso dispara, de propósito:** token revogado pelo logout que aparece depois no `/refresh` é tratado como qualquer revogado (≤ 30 s `409 REFRESH_RACE`; depois, reuso suspeito, com todas as sessões do usuário encerradas). Cliente legítimo nunca faz isso (o cookie foi removido); se acontecer, alguém copiou o token antes.
- **Falha de banco:** a revogação que falha (ex.: banco fora) sobe como `500` e aparece nos logs; o frontend limpa o estado local mesmo assim (Spec 09). O token segue válido no banco até expirar, mas sem o cookie ninguém o tem.

## 6. Limitações conhecidas

- **O access token continua válido até expirar** (o JWT não é consultado no banco): até 15–30 min (`ACCESS_TOKEN_EXPIRE_MINUTES`). Na aba que saiu, o frontend apaga o token da memória (deixa de ser usado de imediato); em outras abas o token em memória funciona até expirar, e o refresh falha (cookie removido) e vai ao login. A Spec 09 avisa as outras abas no logout.
- **"Sair de todos os dispositivos" não é MVP.** Será endpoint separado (ex.: `POST /auth/logout-all`) que **exige** o access token e usa `revoke_all_user_tokens` (Spec 06); útil, por ex., para o tablet da cozinha esquecido aberto.

## 7. Critérios de aceite

- [x] Logout com cookie válido retorna `204` e o token fica com `revoked_at` preenchido.
- [x] A resposta sempre traz `Set-Cookie` com `Max-Age=0` e os mesmos `Path`, `Domain`, `Secure` e `SameSite` da gravação.
- [x] Logout sem cookie, com token desconhecido, expirado ou já revogado retorna `204` sem erro.
- [x] Um token já revogado mantém o `revoked_at` original.
- [x] O logout não revoga outras sessões do mesmo usuário.
- [x] Depois do logout, um `/refresh` com o cookie antigo retorna `401`.
- [x] `Origin` não permitido retorna `403 ORIGIN_NOT_ALLOWED` e nada é revogado.
- [x] O endpoint funciona sem header `Authorization`.
- [x] A resposta tem `Cache-Control: no-store`.

## 8. Casos de teste

Arquivo: `tests/modules/auth/test_logout.py`. Mesmo setup das specs anteriores.

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Cookie com token válido | `204`, token revogado, `Set-Cookie` com `Max-Age=0` |
| 02 | Sem cookie | `204`, `Set-Cookie` com `Max-Age=0` |
| 03 | Cookie com valor aleatório | `204` |
| 04 | Token já revogado há 1 hora | `204`, `revoked_at` inalterado, outras sessões intactas |
| 05 | Token expirado | `204` |
| 06 | Usuário com 2 sessões, logout em uma | Só a sessão do cookie é revogada |
| 07 | `/refresh` com o cookie antigo após o logout | `401 SESSION_INVALID` (reuso: revogado há mais de 30 s) ou `409 REFRESH_RACE` (menos de 30 s) |
| 08 | Logout duas vezes seguidas | Ambos `204` |
| 09 | `Origin: https://site-malicioso.com` | `403`, token não revogado |
| 10 | Sem header `Authorization` | `204` |
| 11 | Conferir header | `Cache-Control: no-store` |