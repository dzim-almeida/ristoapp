# Spec 07 — Logout

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 2                        |
| Camada       | Backend (FastAPI)                                         |
| Dependências | Specs 01 a 06                                             |
| Bloqueia     | Spec 09                                                   |
| Referência   | RFC — Seção 4 (`POST /auth/logout`)                       |

> **Revisão 1 (2026-09-24) — envelope de respostas ([Spec CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** o `204` continua sem corpo. Erros (ex.: `ORIGIN_NOT_ALLOWED`) saem no envelope `{"success": false, "error": {...}}`; nos testes, ler `body["error"]["code"]`.

> **Revisão 2 (2026-09-24) — cookies no router (decisão do usuário):** para cumprir a regra de backend §2, o service **não** recebe `Request` nem `Response`. O router lê o cookie (`read_refresh_cookie`) e passa o valor cru ao service; o service devolve um `IssuedSession` (`auth: AuthResponse`, `refresh_token`, `refresh_expires_at`, `persistent`), e o router grava o cookie (`set_refresh_cookie`) ou o apaga (`clear_refresh_cookie`). O contrato HTTP não muda. O critério "`/refresh` com o cookie antigo retorna `401`" vale depois da janela de 30 s; logo após o logout a resposta é `409 REFRESH_RACE`, como o caso 07 já prevê. O teste cobre os dois momentos. Os trechos de código desta spec que passam `request`/`response` ao service valem como referência de comportamento, não de assinatura.

> **Revisão 3 (2026-12-02):** [Auth 21](./SPEC-21-PASSWORD-SESSIONS-AUTH.md): o logout grava `revoke_reason = logout`, e o refresh com o cookie de quem saiu responde `401 SESSION_INVALID` na hora (antes, `409 REFRESH_RACE` nos primeiros 30 s; caso 07 ajustado). "Sair de todos os dispositivos", fora do MVP aqui, passa a ser coberto por "Encerrar todas as demais" (`POST /auth/sessions/end-others`).

---

## 1. Objetivo

Criar o endpoint `POST /api/v1/auth/logout`, que encerra a sessão **do dispositivo atual**: revoga o refresh token do cookie e remove o cookie do navegador.

## 2. Escopo

**Dentro do escopo**
- Revogação do refresh token do dispositivo.
- Remoção do cookie.
- Comportamento idempotente (logout repetido ou sem sessão não gera erro).

**Fora do escopo**
- "Sair de todos os dispositivos" (futuro; ver seção 6).
- Limpeza do estado no frontend e aviso às outras abas (Spec 09).

---

## 3. Arquivos afetados

```
backend/src/modules/auth/
├── router.py                    # ALTERAR — POST /logout
├── service.py                   # ALTERAR — logout()
└── database/
    └── repository.py            # CONFERIR — revoke_refresh_token_by_hash (criada na Spec 05)
```

---

## 4. Contrato da API

### `POST /api/v1/auth/logout`

**Request:** sem corpo e **sem** header `Authorization`. O refresh token vai no cookie.

**Response `204 No Content`**, sempre que a origem for permitida, com:
- `Set-Cookie` removendo o refresh token (`Max-Age=0`);
- `Cache-Control: no-store`.

**Erros**

| Status | `code` | Quando |
|--------|--------|--------|
| `403` | `ORIGIN_NOT_ALLOWED` | Header `Origin` presente e fora de `CORS_ORIGINS` (Spec 06, seção 6.7) |

**Por que o logout não exige o access token:** o usuário pode clicar em "Sair" com o access token já expirado. Exigir o token obrigaria o frontend a fazer um refresh só para poder sair, o que rotacionaria o cookie à toa. A identificação da sessão vem do próprio cookie.

---

## 5. Especificação técnica

### 5.1. `service.logout()`

```python
async def logout(session: AsyncSession, request: Request) -> None:
    raw = read_refresh_cookie(request)
    if not raw:
        return
    await repository.revoke_refresh_token_by_hash(session, hash_refresh_token(raw))
    await session.commit()
```

### 5.2. `repository.revoke_refresh_token_by_hash()`

Criada na Spec 05. Esta spec fixa o comportamento esperado:

```python
async def revoke_refresh_token_by_hash(session: AsyncSession, token_hash: str) -> None:
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == token_hash, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=func.now(), updated_at=func.now())
    )
```

- **Só atualiza tokens ainda não revogados.** Se o token já estava revogado, o `revoked_at` original é preservado. Sobrescrevê-lo mudaria o horário que a Spec 06 usa para decidir entre `REFRESH_RACE` e reuso suspeito.
- **Não verifica validade nem dono.** Revogar um token expirado ou de outro usuário não causa dano: o objetivo é garantir que aquele token não sirva mais para nada.

### 5.3. Router

```python
@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_origin)],
)
async def logout(request: Request, session: AsyncSession = Depends(get_db)) -> Response:
    await service.logout(session, request)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_refresh_cookie(response)
    response.headers["Cache-Control"] = "no-store"
    return response
```

A resposta é criada no próprio router e devolvida diretamente, para garantir que o `Set-Cookie` de remoção esteja nela.

### 5.4. Idempotência

| Situação | Banco | Resposta |
|----------|-------|----------|
| Cookie com token válido | Token revogado | `204`, cookie removido |
| Cookie com token já revogado | Nada muda | `204`, cookie removido |
| Cookie com token expirado ou desconhecido | Nada muda | `204`, cookie removido |
| Sem cookie | Nada muda | `204`, cookie removido |

O logout **nunca** dispara a detecção de reuso da Spec 06, mesmo recebendo um token revogado. Quem apresenta um token no logout está tentando encerrar uma sessão, não obter acesso.

**O caminho inverso dispara, de propósito.** Se o token revogado pelo logout aparecer depois no `/refresh`, a Spec 06 o trata como qualquer token revogado: até 30 segundos, `409 REFRESH_RACE`; depois disso, reuso suspeito, com todas as sessões do usuário encerradas. Um cliente legítimo nunca faz isso, porque o cookie foi removido no logout. Se acontecer, alguém copiou o token antes, e encerrar tudo é a resposta correta.

**Falha de banco:** se a revogação falhar (ex.: banco indisponível), o erro sobe como `500` e aparece nos logs. O frontend limpa o estado local mesmo assim (Spec 09), então o usuário sai da tela de qualquer forma. O token continua válido no banco até expirar, mas sem o cookie no navegador ninguém o tem para usar.

---

## 6. Limitações conhecidas

**O access token continua válido até expirar.** O JWT não é consultado no banco a cada requisição, então não há como revogá-lo. Depois do logout, um access token já emitido funciona por até 15 a 30 minutos (`ACCESS_TOKEN_EXPIRE_MINUTES`). Na prática:
- **na aba onde o usuário saiu**, o frontend apaga o token da memória, então ele deixa de ser usado imediatamente;
- **em outras abas abertas**, o token em memória continua funcionando até expirar. Depois disso, o refresh falha (o cookie foi removido) e a aba vai para o login. A Spec 09 resolve isso avisando as outras abas no momento do logout.

**"Sair de todos os dispositivos" não faz parte do MVP.** Quando entrar, será um endpoint separado (ex.: `POST /auth/logout-all`) que **exige** o access token e usa o `revoke_all_user_tokens` da Spec 06. Ele é útil, por exemplo, quando um funcionário esquece a sessão aberta em um tablet da cozinha.

---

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