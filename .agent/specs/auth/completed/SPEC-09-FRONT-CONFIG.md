# Spec 09 — Base do Frontend: Cliente HTTP, Sessão e Interceptor

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 4                        |
| Camada       | Frontend (Vue 3 + TypeScript)                             |
| Dependências | Specs 04 a 08 (contratos da API)                          |
| Bloqueia     | Specs 10, 11, 12                                          |
| Referência   | RFC — Seções 3.1 (access token em memória), 6 (checklist do frontend), 7.2 (fila de refresh) |

> **Revisão 2:** respostas da API e corpos de erro passam a ser validados com zod antes de entrar no estado; os tipos de resposta são derivados dos schemas (`z.infer`); criada a camada `features/auth/schemas/`; nova §4 com a política de uso do zod.
>
> **Revisão 3 (2026-09-24) — envelope ([CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** (1) §6.2: o `appErrorBodySchema` valida `{ success: false, error: { code, message, field: string | null, details: { field: string | null, message }[] } }` e `readErrorCode` lê `error.code`; (2) o `validationErrorBodySchema` (formato `loc`/`msg` do FastAPI) **sai**: o `422` chega no mesmo envelope com `code = VALIDATION_ERROR` e o `toApiError` monta `fields` a partir de `error.details` (o backend já remove o prefixo `"Value error, "`, então o `replace` também sai); (3) §7.1/§7.3: respostas de sucesso validadas com o helper `successEnvelope(schema)` em `shared/api/` (`z.object({ success: z.literal(true), data: schema })`) e o service devolve só o `data`; listas paginadas usam `paginatedEnvelope(schema)` (com `meta`); (4) os casos 12 e 14 usam `error.code` no lugar de `detail.code`.
>
> **Revisão 4 (2026-09-24) — implementação (decisões do usuário):** (1) `successEnvelope` e `paginatedEnvelope` ficam em `shared/api/envelope.ts` (arquivo novo, com teste); (2) `vite.config.ts` ganha `test: { environment: 'jsdom' }`; (3) mensagens internas em inglês (erro do `getSessionHandlers()`, log de resposta fora do contrato); as mensagens do `ApiError` exibidas na tela continuam em PT-BR; (4) o `installAuthGuard` do §8 fica para a Spec 12 e o `router.ts` mantém o export nomeado atual até lá; no `422`, `fields` recebe o primeiro erro de cada campo de `error.details`, e em qualquer outro erro, `field` + `message` do envelope; (5) o `ApiError` declara os campos explicitamente (o `tsconfig` usa `erasableSyntaxOnly`, sem *parameter properties*); (6) o `frontend/index.html` apontava para `/src/app/main.ts` (inexistente); corrigido para `/src/main.ts` com aprovação, para o build e o `npm run dev` voltarem a funcionar.
>
> **Revisão 5 (2026-10-01) — troca de senha ([Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md)):** `authService.login` devolve `LoginResponse` (união por `next_step`); novo `authService.changePassword`, com `skipAuthRefresh`; a store ganha `passwordChallenge`, limpo por `setSession` e `clearSession`.

## 1. Objetivo

Base que todas as telas usam para falar com o backend: cliente Axios com `withCredentials` e `Authorization`; interceptor que renova a sessão de forma transparente quando o access token expira, com **uma única** chamada de refresh mesmo com várias requisições falhando juntas; validação das respostas da API com zod antes de gravar na store; store Pinia com a sessão **em memória**; serviço HTTP da autenticação; tratamento padronizado dos erros; configuração do vue-query (com limpeza do cache ao sair); sincronização de logout entre abas. Nenhuma tela aqui.

## 2. Escopo

**Dentro:** `shared/api/` (cliente, ponte de sessão, erros, `QueryClient`); `features/auth/schemas/session.schema.ts`, `types.ts`, `service.ts`, `store.ts`; registro no `main.ts`; ferramentas de teste do frontend.

**Fora:** schemas e telas de login e cadastro (Specs 10 e 11); validação de parâmetros de URL como o `redirect` (Spec 12); restauração da sessão no F5 e guardas de rota (Spec 12).

## 3. Estrutura de arquivos

Regra do projeto: **camada com um arquivo só vira arquivo; com mais de um vira pasta.**

| Arquivo | Ação |
|---------|------|
| `frontend/src/main.ts` | alterar (composição: Pinia, vue-query, ponte de sessão) |
| `frontend/src/env.d.ts` | criar (tipagem de `import.meta.env`) |
| `frontend/src/shared/api/client.ts` | criar (instância Axios e interceptors) |
| `frontend/src/shared/api/session.ts` | criar (ponte entre o cliente e a feature `auth`) |
| `frontend/src/shared/api/errors.ts` | criar (`ApiError`, schemas dos corpos de erro, conversão) |
| `frontend/src/shared/api/query-client.ts` | criar (`QueryClient`) |
| `frontend/src/shared/api/envelope.ts` | criar (R4: `successEnvelope`, `paginatedEnvelope`) |
| `frontend/src/features/auth/schemas/session.schema.ts` | criar (respostas da API de autenticação) |
| `frontend/src/features/auth/types.ts`, `service.ts`, `store.ts` | criar |

O marcador `shared/api.ts` vira a pasta `shared/api/`; o marcador `features/auth/schemas.ts` vira a pasta `schemas/` (`session.schema.ts`, `login.schema.ts` da Spec 10, `register.schema.ts` da Spec 11). Schemas usam o sufixo `.schema.ts`. O alias `@/` precisa estar no `vite.config.ts` e no `tsconfig.app.json` (`"paths": { "@/*": ["./src/*"] }`); esta spec o adiciona se faltar.

### 3.1. Regra de dependência entre camadas

`views → components / composables → store / service → schemas / types → shared/api`. Camada nunca importa de cima; **`shared` nunca importa `features`**. O interceptor (em `shared/api`) precisa ler o token e renovar a sessão, que estão em `features/auth`: a solução é uma **ponte** (`shared/api/session.ts`); o `shared` declara o que precisa, a feature `auth` fornece a implementação no `main.ts` (único arquivo que conhece as duas partes).

## 4. Política de uso do zod

Regra do projeto, para esta e as próximas specs do frontend.

**Usar zod em fronteiras de entrada (I/O):**

| Onde | Exemplo | Spec |
|------|---------|------|
| Entrada do usuário (formulários) | Login e cadastro | 10 e 11 |
| Respostas da API | `AuthResponse` antes de entrar na store; corpos de erro antes de virar `ApiError` | 09 |
| Parâmetros de URL | `redirect` da tela de login | 12 |
| Mensagens entre abas (`BroadcastChannel`) | Aviso de logout (dado que chega de fora do código da aba; schema mínimo) | 09 |

**Não usar zod (só TypeScript):** props de componentes Vue (`interface`/`type`); estados internos previsíveis (`SessionStatus`, flags, visibilidade de senha); modelos internos sem I/O (`LoginPayload`, `RegisterPayload`, helpers de formatação).

**Tipos:** tudo validado com zod tem o tipo **derivado do schema** (`z.infer`); o resto fica como `interface`/`type` em `types.ts`.

### 4.1. Schemas de resposta: tolerantes no que não importa

- **Não repetir validações de formato do backend:** e-mail do usuário é `z.string().min(1)`, não `z.email()` (o backend aceita e-mails, como domínios com acentos, que o zod poderia recusar; com `z.email()` o usuário se cadastraria mas nunca entraria).
- **Validar o que o frontend usa para decidir algo:** `role` usa `z.enum(...)` (guardas de rota dependem dele; papel desconhecido deve falhar, não liberar ou bloquear telas por acaso).
- **Campos extras são ignorados** (padrão do `z.object`): o backend pode acrescentar campos sem quebrar o frontend.

## 5. Variáveis de ambiente — `src/env.d.ts`

`ImportMetaEnv` com `readonly VITE_API_BASE_URL: string` (+ `ImportMeta.env`; `/// <reference types="vite/client" />`). O `.env` existente (`VITE_API_BASE_URL=http://localhost:8000`) continua; o prefixo `/api/v1` é acrescentado pelo cliente. Com o proxy da Vercel (Spec 01, opção C) a variável fica **vazia** e as chamadas saem para `/api/v1/...` no domínio do frontend.

## 6. `shared/api/`

### 6.1. Ponte de sessão — `session.ts`

`SessionHandlers`: `getAccessToken: () => string | null`; `refreshSession: () => Promise<string>` (renova e devolve o novo token; rejeita se não puder); `onSessionExpired: () => void` (sessão caiu de vez). `configureSession(value)` guarda os handlers; `getSessionHandlers()` lança erro (em inglês) se `configureSession()` não foi chamado no `main.ts`.

### 6.2. Erros — `errors.ts`

Corpos de erro passam por zod (`safeParse`) antes de serem lidos; nenhum outro arquivo lê `error.response.data`.

- `appErrorBodySchema`: formato do envelope (R3): `{ success: false, error: { code: string.min(1), message, field: string | null, details: { field: string | null, message }[] } }`. *(O trecho original da spec, `{ detail: { code, message, field } }`, e o `validationErrorBodySchema` `loc`/`msg` do FastAPI foram superados pela R3.)*
- `ApiError extends Error`: `status: number`, `code: string`, `message`, `fields: Record<string, string> = {}` (erros por campo, ex.: `{ email: 'Este e-mail já está cadastrado.' }`); `name = 'ApiError'`; campos declarados explicitamente (R4).
- `readErrorCode(data) -> string | null`: `error.code` se o corpo é válido, senão `null` (usado pelo interceptor).
- `toApiError(error) -> ApiError`: `ApiError` → ele mesmo; `ZodError` → `INVALID_RESPONSE`, status `0`, "O servidor respondeu em um formato inesperado." (detalhes no console só em `DEV`); não-Axios → `UNKNOWN`, status `0`, "Ocorreu um erro inesperado."; sem `response` → `NETWORK_ERROR`, status `0`, "Não foi possível conectar ao servidor. Verifique sua conexão."; corpo `AppError` válido → `ApiError(status, code, message, field ? {[field]: message} : {})`; `422` (R3/R4) → `VALIDATION_ERROR`, "Verifique os campos destacados.", `fields` = primeiro erro de cada campo de `error.details`; demais → `UNKNOWN`, "Ocorreu um erro inesperado. Tente novamente.".
- `safeParse` e não `parse`: corpo inesperado (ex.: HTML de erro do proxy do Render) não pode gerar segunda exceção no tratamento de erro. `INVALID_RESPONSE` = backend respondeu com sucesso, mas fora do contrato (frontend e backend em versões diferentes).

### 6.3. Cliente e interceptors — `client.ts`

- Extensão de `AxiosRequestConfig`: `skipAuthRefresh?: boolean` (não tentar refresh no `401`; rotas de auth) e `_retried?: boolean` (marcação interna).
- `http = axios.create({ baseURL: `${VITE_API_BASE_URL ?? ''}/api/v1`, withCredentials: true, timeout: 15_000, headers: { 'Content-Type': 'application/json' } })`.
- **Request:** anexa `Authorization: Bearer <token>` se `getAccessToken()` devolve token.
- **Response:** `refreshOnce()` guarda **uma única promessa compartilhada** (`refreshInFlight ??= refreshSession().finally(() => refreshInFlight = null)`). `isExpiredAccessToken`: status `401` **e** `readErrorCode(...) === 'ACCESS_TOKEN_INVALID'`. Se há `config`, não é `skipAuthRefresh`, não é `_retried` e é token expirado: `await refreshOnce()`, marca `_retried`, troca o header e repete `http(original)`; se o refresh falhar, `onSessionExpired()` e relança o erro original. Senão relança o erro.

**Fila de refresh (RFC §7.2; forma equivalente à flag `isRefreshing` + fila):** 4 requisições voltam com `401` → a primeira cria a promessa → as outras 3 recebem a **mesma** promessa → ao terminar, as 4 são repetidas com o token novo → o `finally` libera para o próximo ciclo.

| Quando o interceptor *não* tenta refresh | Motivo |
|------------------------------------------|--------|
| Status diferente de `401` | `403 FORBIDDEN_ROLE`, `409`, `422`, `500` não se resolvem renovando token |
| `401` com código diferente de `ACCESS_TOKEN_INVALID` | Ex.: `INVALID_CREDENTIALS` do login = senha errada (Spec 05 §6.6) |
| `401` com corpo fora do contrato | `readErrorCode` devolve `null`; na dúvida, não renova |
| Requisição com `skipAuthRefresh` | As próprias rotas de auth (login, cadastro, refresh, logout) |
| Requisição já repetida (`_retried`) | Evita loop |

### 6.4. vue-query — `query-client.ts`

`QueryClient` com `queries: { retry: shouldRetry, staleTime: 30_000, refetchOnWindowFocus: true }` e `mutations: { retry: false }`. `shouldRetry(failureCount, error)`: repete só se `code === 'NETWORK_ERROR'` ou `status >= 500`, e `failureCount < 2` (`4xx` e `INVALID_RESPONSE` não mudam repetindo). **Mutations nunca são repetidas** (repetir cadastro ou baixa de estoque gravaria em dobro). O `QueryClient` fica em `shared` e a store o importa para a limpeza no logout (§7.4).

## 7. `features/auth/`

### 7.1. Schemas de resposta — `schemas/session.schema.ts`

`roleSchema = z.enum(['admin','stockist','cook'])`; `authUserSchema = { id: z.uuid(), name: z.string().min(1), email: z.string().min(1) }`; `authCompanySchema = { id: z.uuid(), trade_name: z.string().min(1), role: roleSchema }`; `authResponseSchema = { access_token: z.string().min(1), token_type: z.literal('bearer'), user, company }`. `z.uuid()` é a forma do zod 4 (a `z.string().uuid()` está depreciada); `email` pelo motivo de §4.1; o conteúdo do `access_token` não é inspecionado (o backend valida o JWT).

### 7.2. Tipos — `types.ts`

Derivados dos schemas (`z.infer`): `Role`, `AuthUser`, `AuthCompany`, `AuthResponse`. Só TypeScript: `LoginPayload { email, password, remember_me: boolean }`; `RegisterPayload { name, email, phone, password, trade_name, cnpj, accept_terms: true }`; `SessionStatus = 'unknown' | 'authenticated' | 'anonymous'`. Payloads de envio não passam por zod aqui (montados a partir de formulários já validados pelas Specs 10 e 11: "modelo interno sem I/O"). Campos em `snake_case`, como na API.

### 7.3. Serviço — `service.ts`

Sem estado e sem navegação; todas as chamadas com `{ skipAuthRefresh: true }`; resposta tipada como `unknown` e validada: `login(payload)` → `POST /auth/login`; `register(payload)` → `POST /auth/register`; `refresh()` → `POST /auth/refresh` (sem corpo); os três devolvem `authResponseSchema.parse(data)` (R3: via `successEnvelope`, devolvendo o `data`); `logout()` → `POST /auth/logout` (`204`, sem validar corpo). `http.post<unknown>` (e não `<AuthResponse>`) para que o único jeito de obter um `AuthResponse` seja o `parse`; `parse` (não `safeParse`): resposta de sucesso fora do contrato é falha real, o `ZodError` sobe e o `toApiError` o converte em `INVALID_RESPONSE`. Nada fora do contrato chega à store.

### 7.4. Store — `store.ts`

`useAuthStore = defineStore('auth', ...)` (setup store). Constantes: canal `'ristoapp-auth'`, lock `'ristoapp-refresh'`, `RACE_RETRY_DELAY_MS = 400`; `channelMessageSchema = z.object({ type: z.literal('logout') })`.
- **Estado (só memória):** `accessToken`, `user`, `company`, `status: SessionStatus` (começa `'unknown'`).
- **Derivados:** `isAuthenticated` (`status === 'authenticated'`), `role` (`company.role` ou `null`), `hasRole(...roles)`.
- **Ações:** `setSession(response)` (grava token, usuário, empresa e `status = 'authenticated'`; só recebe dados já validados); `clearSession()` (zera tudo, `status = 'anonymous'`, `queryClient.clear()`); `refresh(): Promise<string>` (executa `requestRefresh` dentro de `navigator.locks.request(REFRESH_LOCK, ...)` quando disponível; sucesso → `setSession` e devolve o token; erro → `clearSession()` e relança); `requestRefresh` (chama `authService.refresh()`; em `REFRESH_RACE` espera `400 + random(0–200)` ms e tenta **uma vez** de novo); `logout()` (`authService.logout()`, ignorando falha; no `finally`: `clearSession()` e `channel.postMessage({ type: 'logout' })`).
- **Canal:** `BroadcastChannel('ristoapp-auth')` quando disponível; mensagem válida pelo `channelMessageSchema` → `clearSession()`; as demais são ignoradas.
- Expõe: `accessToken, user, company, status, isAuthenticated, role, hasRole, setSession, clearSession, refresh, logout` (R5: `passwordChallenge`).

| # | Regra | Motivo |
|---|-------|--------|
| F1 | Token **só em memória**; proibido `localStorage`, `sessionStorage` e plugins de persistência do Pinia | RFC §3.1: script injetado (XSS) leria token salvo no navegador |
| F2 | `status` começa `'unknown'` | Após F5 a aplicação não sabe se há sessão; a Spec 12 usa o estado para mostrar carregamento em vez de mandar ao login antes da hora |
| F3 | `clearSession()` limpa o cache do vue-query | Dados do restaurante anterior poderiam aparecer ao próximo usuário do navegador (isolamento, não só memória) |
| F4 | Refresh protegido por `navigator.locks` | Serializa o refresh **entre abas**; complementa a fila da §6.3 (só dentro de uma aba) |
| F5 | `409 REFRESH_RACE` repetido **uma vez**, espera de 400–600 ms | Se o lock falhar, o backend ainda tolera a disputa (Spec 06 §6.3); a espera aleatória evita retry simultâneo |
| F6 | Logout avisa as outras abas por `BroadcastChannel` | Resolve a limitação da Spec 07: as outras abas limpam o token na hora, em vez de usá-lo por até 30 min |
| F7 | Mensagens do canal validadas com zod | Entrada de fora da aba (§4); desconhecidas são ignoradas |
| F8 | `setSession` só recebe dados validados | O tipo `AuthResponse` só vem do `parse` do serviço; a store não revalida |
| F9 | A store não navega | Redirecionar ao `/login` é da camada de rotas (Spec 12) e do `onSessionExpired` no `main.ts`; a store testa sem router |

## 8. Composição — `main.ts`

`createApp(App)`; `app.use(createPinia())`; `app.use(VueQueryPlugin, { queryClient })`; `useAuthStore(pinia)`; `configureSession({ getAccessToken: () => auth.accessToken, refreshSession: () => auth.refresh(), onSessionExpired: () => auth.clearSession() })`; `installAuthGuard(router)` (Spec 12); `app.use(router)`; `app.mount('#app')`; importa `./shared/assets/style.css`. `configureSession` roda **antes** de `app.use(router)`: a Spec 12 faz um refresh na primeira navegação, que passa pelo cliente HTTP. **Atualizado pela Spec 12:** a navegação ao login quando a sessão cai é feita pela guarda (`installAuthGuard`), com o `redirect` da tela atual validado com zod (Spec 10 §4.2), e não aqui.

## 9. Testes

O `package.json` atual não tem ferramenta de testes. Esta spec propõe adicionar:

```bash
npm install -D vitest @vue/test-utils jsdom axios-mock-adapter
```

| Pacote | Uso |
|--------|-----|
| `vitest` | Executor de testes, integrado ao Vite |
| `@vue/test-utils` | Montar componentes nas Specs 10 e 11 |
| `jsdom` | Ambiente de navegador simulado |
| `axios-mock-adapter` | Simular respostas da API no cliente Axios |

E o script `"test": "vitest"` no `package.json`.

---

## 10. Critérios de aceite

- [x] Toda requisição do `http` sai com `withCredentials` e, havendo sessão, com `Authorization: Bearer <token>`.
- [x] Um `401 ACCESS_TOKEN_INVALID` dispara refresh e repete a requisição original com o token novo.
- [x] Várias requisições com `401` ao mesmo tempo geram **uma única** chamada a `/auth/refresh`.
- [x] `401 INVALID_CREDENTIALS`, `401` com corpo fora do contrato, `403`, `409`, `422` e `5xx` **não** disparam refresh.
- [x] Requisições com `skipAuthRefresh` não disparam refresh.
- [x] Uma requisição repetida que volta a receber `401` não gera novo refresh (sem loop).
- [x] Refresh que falha limpa a sessão, chama `onSessionExpired` e rejeita todas as requisições que aguardavam.
- [x] `409 REFRESH_RACE` no refresh é repetido uma vez; um segundo `409` encerra a sessão.
- [x] Toda resposta de `login`, `register` e `refresh` passa por `authResponseSchema.parse` antes de chegar à store.
- [x] Resposta de sucesso fora do contrato vira `ApiError` com `code = INVALID_RESPONSE` e **não** altera a store.
- [x] Corpos de erro são lidos só via schemas, em `errors.ts`.
- [x] `toApiError` converte `AppError`, erros `422` do FastAPI, `ZodError`, erros de rede e respostas inesperadas.
- [x] Os tipos `Role`, `AuthUser`, `AuthCompany` e `AuthResponse` são derivados dos schemas (`z.infer`), sem `interface` duplicada.
- [x] Nenhum dado de sessão é gravado em `localStorage`, `sessionStorage` ou cookie acessível por JavaScript.
- [x] `clearSession()` zera a store e limpa o cache do vue-query.
- [x] Logout em uma aba limpa a sessão das outras abas abertas; mensagens desconhecidas no canal são ignoradas.
- [x] Nenhum arquivo em `shared/` importa de `features/`.

## 11. Casos de teste

### `shared/api/client.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Requisição com token na ponte | Header `Authorization: Bearer <token>` |
| 02 | Requisição sem token | Sem header `Authorization` |
| 03 | `401 ACCESS_TOKEN_INVALID`, refresh com sucesso | Requisição repetida com o novo token, resolve com a resposta |
| 04 | 4 requisições com `401` simultâneos | `refreshSession` chamado 1 vez, as 4 repetidas |
| 05 | `401 INVALID_CREDENTIALS` | Erro repassado, sem refresh |
| 06 | `401` com corpo HTML | Erro repassado, sem refresh |
| 07 | `403 FORBIDDEN_ROLE` | Erro repassado, sem refresh |
| 08 | `401` em requisição com `skipAuthRefresh` | Erro repassado, sem refresh |
| 09 | Requisição repetida volta com `401` | Erro repassado, sem segundo refresh |
| 10 | Refresh rejeitado | `onSessionExpired` chamado, as requisições pendentes rejeitadas |
| 11 | Novo `401` depois de um ciclo concluído | Novo refresh (a promessa foi liberada) |

### `shared/api/errors.ts`

| #  | Entrada | Resultado esperado |
|----|---------|--------------------|
| 12 | `409` com `detail.code = EMAIL_ALREADY_REGISTERED`, `field = email` | `ApiError` com `code` e `fields.email` |
| 13 | `422` com `loc: ["body", "cnpj"]`, `msg: "Value error, CNPJ inválido."` | `fields.cnpj = "CNPJ inválido."` |
| 14 | `409` com `detail.code` numérico (fora do contrato) | `code = UNKNOWN`, sem exceção |
| 15 | Erro sem resposta (rede) | `code = NETWORK_ERROR` |
| 16 | `500` com corpo HTML | `code = UNKNOWN` |
| 17 | `ZodError` | `code = INVALID_RESPONSE`, `status = 0` |
| 18 | Erro que não é do Axios nem do zod | `code = UNKNOWN`, `status = 0` |
| 19 | `readErrorCode` com corpo válido / inválido | Código / `null` |

### `shared/api/query-client.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 20 | Query com erro de rede | Repetida até 2 vezes |
| 21 | Query com `503` | Repetida até 2 vezes |
| 22 | Query com `404` ou `INVALID_RESPONSE` | Não repetida |

### `features/auth/schemas/session.schema.ts`

| #  | Entrada | Resultado esperado |
|----|---------|--------------------|
| 23 | Resposta válida do login | Aceita |
| 24 | Resposta com campo extra (`user.phone`) | Aceita, campo extra descartado |
| 25 | `company.role = "manager"` | Rejeitada |
| 26 | `user.id` que não é UUID | Rejeitada |
| 27 | `user.email = "joão@restaurante.com.br"` | Aceita |
| 28 | Sem `access_token` | Rejeitada |

### `features/auth/service.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 29 | `login` com resposta válida | Devolve `AuthResponse` validado |
| 30 | `login` com `200` fora do contrato | Rejeita com `ZodError` (convertido em `INVALID_RESPONSE` por `toApiError`) |
| 31 | `logout` com `204` | Resolve sem validar corpo |

### `features/auth/store.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 32 | Estado inicial | `status = 'unknown'`, tudo `null` |
| 33 | `setSession(response)` | Token, usuário e empresa preenchidos, `status = 'authenticated'` |
| 34 | `hasRole('admin', 'stockist')` com `role = 'cook'` | `false` |
| 35 | `clearSession()` | Tudo `null`, `status = 'anonymous'`, `queryClient.clear` chamado |
| 36 | `refresh()` com sucesso | Sessão atualizada, devolve o novo token |
| 37 | `refresh()` com `409` e depois `200` | 2 chamadas ao serviço, sessão atualizada |
| 38 | `refresh()` com `409` duas vezes | Sessão limpa, promessa rejeitada |
| 39 | `refresh()` com `401 SESSION_INVALID` | Sessão limpa, promessa rejeitada |
| 40 | `refresh()` com resposta fora do contrato | Sessão limpa, promessa rejeitada, store sem dados parciais |
| 41 | `logout()` com servidor fora do ar | Sessão limpa mesmo assim, mensagem enviada no canal |
| 42 | Mensagem `{ type: 'logout' }` no canal | Sessão limpa |
| 43 | Mensagem `{ type: 'outra' }` ou `"texto"` no canal | Ignorada |
| 44 | Após qualquer operação | `localStorage` e `sessionStorage` vazios |