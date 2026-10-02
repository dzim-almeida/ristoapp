# Spec 09 — Base do Frontend: Cliente HTTP, Sessão e Interceptor

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 4                        |
| Camada       | Frontend (Vue 3 + TypeScript)                             |
| Dependências | Specs 04 a 08 (contratos da API)                          |
| Bloqueia     | Specs 10, 11, 12                                          |
| Referência   | RFC — Seções 3.1 (access token em memória), 6 (checklist do frontend), 7.2 (fila de refresh) |

> **Revisão 2:** respostas da API e corpos de erro passam a ser validados com zod antes de entrar no estado da aplicação. Os tipos de resposta são derivados dos schemas (`z.infer`). Criada a camada `features/auth/schemas/`. Nova seção 4 com a política de uso do zod no frontend.

> **Revisão 3 (2026-09-24) — envelope de respostas ([Spec CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** toda resposta da API passa a vir em envelope. Ajustes nesta spec: (1) §6.2: o `appErrorBodySchema` passa a validar `{ success: false, error: { code, message, field: string | null, details: { field: string | null, message }[] } }`, e `readErrorCode` lê `error.code`; (2) o `validationErrorBodySchema` (formato `loc`/`msg` do FastAPI) **sai**: o `422` chega no mesmo envelope, com `code = VALIDATION_ERROR`, e o `toApiError` monta `fields` a partir de `error.details` (o backend já remove o prefixo `"Value error, "`, então o `replace` também sai); (3) §7.1/§7.3: as respostas de sucesso são validadas com um helper `successEnvelope(schema)` em `shared/api/` (`z.object({ success: z.literal(true), data: schema })`), e o service devolve só o `data`. As listas paginadas usam `paginatedEnvelope(schema)` (com `meta`). Os casos de teste 12 e 14 passam a usar `error.code` no lugar de `detail.code`.

> **Revisão 4 (2026-09-24) — implementação (decisões do usuário):** (1) `successEnvelope` e `paginatedEnvelope` ficam em `shared/api/envelope.ts` (arquivo novo, com teste); (2) o `vite.config.ts` ganha o bloco `test: { environment: 'jsdom' }`; (3) mensagens internas passam para inglês (`AGENT.md` §7): o erro do `getSessionHandlers()` e o log de resposta fora do contrato. As mensagens do `ApiError` exibidas na tela continuam em PT-BR; (4) o `installAuthGuard` do §8 fica para a Spec 12, e o `router.ts` mantém o export nomeado atual até lá. No `422`, `fields` recebe o primeiro erro de cada campo de `error.details`; em qualquer outro erro, `field` + `message` do envelope. (5) O `ApiError` declara os campos explicitamente, em vez de *parameter properties* no construtor: o `tsconfig` usa `erasableSyntaxOnly`. (6) O `frontend/index.html` apontava para `/src/app/main.ts`, que não existe desde a estrutura inicial; corrigido para `/src/main.ts`, com aprovação do usuário, para o build e o `npm run dev` voltarem a funcionar.

> **Revisão 5 (2026-10-01) — etapa de troca de senha ([Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md)):** `authService.login` devolve `LoginResponse` (união por `next_step`); novo `authService.changePassword`, com `skipAuthRefresh`; a store ganha `passwordChallenge`, limpo por `setSession` e `clearSession`.

---

## 1. Objetivo

Criar a base que todas as telas vão usar para falar com o backend:

- cliente Axios com `withCredentials` e o header `Authorization`;
- interceptor que renova a sessão de forma transparente quando o access token expira, com **uma única** chamada de refresh mesmo com várias requisições falhando juntas;
- validação das respostas da API com zod antes de gravá-las na store;
- store Pinia com a sessão **em memória**;
- serviço HTTP da autenticação;
- tratamento padronizado dos erros da API;
- configuração do vue-query, incluindo a limpeza do cache ao sair;
- sincronização de logout entre abas.

Nenhuma tela é criada aqui.

## 2. Escopo

**Dentro do escopo**
- `shared/api/`: cliente, ponte de sessão, erros, `QueryClient`.
- `features/auth/schemas/session.schema.ts`, `types.ts`, `service.ts`, `store.ts`.
- Registro de tudo no `main.ts`.
- Ferramentas de teste do frontend.

**Fora do escopo**
- Schemas e telas de login e cadastro (Specs 10 e 11).
- Validação dos parâmetros de URL, como o `redirect` (Spec 12).
- Restauração da sessão no F5 e guardas de rota (Spec 12).

---

## 3. Estrutura de arquivos

Regra do projeto: **camada com um arquivo só vira arquivo; camada com mais de um arquivo vira pasta.**

```
frontend/src/
├── main.ts                           # ALTERAR — composição: Pinia, vue-query, ponte de sessão
├── env.d.ts                          # CRIAR — tipagem de import.meta.env
├── shared/
│   └── api/                          # pasta: 4 arquivos
│       ├── client.ts                 # CRIAR — instância Axios e interceptors
│       ├── session.ts                # CRIAR — ponte entre o cliente e a feature auth
│       ├── errors.ts                 # CRIAR — ApiError, schemas dos corpos de erro, conversão
│       └── query-client.ts           # CRIAR — QueryClient do vue-query
└── features/
    └── auth/
        ├── schemas/                  # pasta: 3 arquivos ao final das Specs 10 e 11
        │   └── session.schema.ts     # CRIAR — respostas da API de autenticação
        ├── types.ts                  # CRIAR — tipos derivados dos schemas e tipos internos
        ├── service.ts                # CRIAR — chamadas HTTP com validação da resposta
        └── store.ts                  # CRIAR — store Pinia da sessão
```

- O marcador `shared/api.ts` é substituído pela pasta `shared/api/`.
- O marcador `features/auth/schemas.ts` vira a pasta `schemas/`, porque ela terá três arquivos: `session.schema.ts` (esta spec), `login.schema.ts` (Spec 10) e `register.schema.ts` (Spec 11).
- Arquivos de schema usam o sufixo `.schema.ts`, para ficarem fáceis de achar pela busca do editor.

### 3.1. Regra de dependência entre camadas

```
views → components / composables → store / service → schemas / types → shared/api
```

Uma camada nunca importa outra acima dela, e **`shared` nunca importa `features`**.

Isso cria um problema: o interceptor (em `shared/api`) precisa ler o token e renovar a sessão, mas a store e o serviço estão em `features/auth`. A solução é uma **ponte** (`shared/api/session.ts`): o `shared` declara o que precisa, e a feature `auth` fornece a implementação no `main.ts`. O `main.ts` é o único arquivo que conhece as duas partes.

---

## 4. Política de uso do zod

Regra do projeto, aplicada nesta e nas próximas specs do frontend.

**Usar zod em fronteiras de entrada (I/O):**

| Onde | Exemplo nesta feature | Spec |
|------|------------------------|------|
| Entrada do usuário (formulários) | Login e cadastro | 10 e 11 |
| Respostas da API | `AuthResponse` antes de entrar na store; corpos de erro antes de virar `ApiError` | 09 |
| Parâmetros de URL | `redirect` da tela de login | 12 |
| Mensagens entre abas (`BroadcastChannel`) | Aviso de logout | 09 |

A mensagem entre abas entra na lista porque é um dado que chega de fora do código em execução naquela aba, como uma resposta da API. O schema é mínimo e o custo é desprezível.

**Não usar zod (só TypeScript):**

| Onde | Exemplo nesta feature |
|------|------------------------|
| Props de componentes Vue | Props dos componentes das Specs 10 e 11: `interface` ou `type` |
| Estados internos previsíveis | `SessionStatus`, flags de carregamento, visibilidade de senha |
| Modelos internos sem I/O | Payloads de envio (`LoginPayload`, `RegisterPayload`), helpers de formatação |

**Consequência para os tipos:** tudo o que é validado com zod tem o tipo **derivado do schema** (`z.infer`), para que schema e tipo nunca divirjam. O que não passa por zod continua como `interface` ou `type` em `types.ts`.

### 4.1. Schemas de resposta: tolerantes no que não importa

Um schema de resposta rígido demais pode quebrar o sistema por um detalhe. Regras:

- **Não repetir no frontend validações de formato que o backend já fez.** O e-mail do usuário, por exemplo, é validado como `z.string().min(1)`, e não com `z.email()`. O backend aceita e-mails que o validador do zod poderia recusar (domínios com acentos, por exemplo). Com `z.email()`, esse usuário conseguiria se cadastrar, mas nunca entrar no sistema.
- **Validar o que o frontend usa para decidir algo.** O `role` usa `z.enum(...)`, porque as guardas de rota dependem dele. Um papel desconhecido deve falhar na validação, e não liberar ou bloquear telas por acaso.
- **Campos extras são ignorados** (comportamento padrão do `z.object`). O backend pode acrescentar campos sem quebrar o frontend.

---

## 5. Variáveis de ambiente — `src/env.d.ts`

```ts
/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
```

O `.env` existente (`VITE_API_BASE_URL=http://localhost:8000`) continua valendo. O prefixo `/api/v1` é acrescentado pelo cliente.

Se a produção usar o proxy da Vercel (Spec 01, opção C), a variável fica **vazia** e as chamadas saem para `/api/v1/...` no próprio domínio do frontend.

---

## 6. `shared/api/`

### 6.1. Ponte de sessão — `session.ts`

```ts
export interface SessionHandlers {
  /** Token atual em memória, ou null. */
  getAccessToken: () => string | null
  /** Renova a sessão e devolve o novo token. Rejeita se a sessão não puder ser renovada. */
  refreshSession: () => Promise<string>
  /** Chamado quando a sessão caiu de vez (refresh falhou). */
  onSessionExpired: () => void
}

let handlers: SessionHandlers | null = null

export function configureSession(value: SessionHandlers): void {
  handlers = value
}

export function getSessionHandlers(): SessionHandlers {
  if (!handlers) throw new Error('configureSession() não foi chamado no main.ts.')
  return handlers
}
```

### 6.2. Erros — `errors.ts`

Os corpos de erro vêm da API, então passam por zod antes de serem lidos. Nenhum outro arquivo lê `error.response.data` diretamente.

```ts
import { AxiosError } from 'axios'
import { z, ZodError } from 'zod'

// --- Schemas dos corpos de erro da API --------------------------------------

/** AppError do backend (Spec 04, seção 5). */
const appErrorBodySchema = z.object({
  detail: z.object({
    code: z.string().min(1),
    message: z.string(),
    field: z.string().nullable(),
  }),
})

/** Erro de validação do FastAPI (422). */
const validationErrorBodySchema = z.object({
  detail: z.array(
    z.object({
      loc: z.array(z.union([z.string(), z.number()])),
      msg: z.string(),
    }),
  ),
})

// --- Tipo público ------------------------------------------------------------

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    /** Erros por campo: { email: 'Este e-mail já está cadastrado.' } */
    readonly fields: Record<string, string> = {},
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

// --- Leitura do código (usada pelo interceptor) ------------------------------

export function readErrorCode(data: unknown): string | null {
  const parsed = appErrorBodySchema.safeParse(data)
  return parsed.success ? parsed.data.detail.code : null
}

// --- Conversão ---------------------------------------------------------------

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error

  if (error instanceof ZodError) {
    if (import.meta.env.DEV) console.error('Resposta da API fora do contrato:', error.issues)
    return new ApiError(0, 'INVALID_RESPONSE', 'O servidor respondeu em um formato inesperado.')
  }

  if (!(error instanceof AxiosError)) {
    return new ApiError(0, 'UNKNOWN', 'Ocorreu um erro inesperado.')
  }
  if (!error.response) {
    return new ApiError(0, 'NETWORK_ERROR', 'Não foi possível conectar ao servidor. Verifique sua conexão.')
  }

  const { status, data } = error.response

  const app = appErrorBodySchema.safeParse(data)
  if (app.success) {
    const { code, message, field } = app.data.detail
    return new ApiError(status, code, message, field ? { [field]: message } : {})
  }

  const validation = validationErrorBodySchema.safeParse(data)
  if (status === 422 && validation.success) {
    const fields: Record<string, string> = {}
    for (const item of validation.data.detail) {
      const field = String(item.loc.at(-1))
      fields[field] ??= item.msg.replace(/^Value error, /, '')
    }
    return new ApiError(422, 'VALIDATION_ERROR', 'Verifique os campos destacados.', fields)
  }

  return new ApiError(status, 'UNKNOWN', 'Ocorreu um erro inesperado. Tente novamente.')
}
```

- `safeParse` em vez de `parse`: um corpo de erro inesperado (ex.: página HTML de erro do proxy do Render) não pode gerar uma segunda exceção dentro do tratamento de erro.
- **`INVALID_RESPONSE`** indica que o backend respondeu com sucesso, mas fora do contrato. Normalmente significa frontend e backend em versões diferentes. Em desenvolvimento, os detalhes vão para o console.
- O `replace(/^Value error, /, '')` remove o prefixo que o Pydantic acrescenta às mensagens dos validadores da Spec 03, deixando só o texto em português ("CNPJ inválido.").

### 6.3. Cliente e interceptors — `client.ts`

```ts
import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'

import { readErrorCode } from './errors'
import { getSessionHandlers } from './session'

declare module 'axios' {
  interface AxiosRequestConfig {
    /** Não tentar refresh se esta requisição devolver 401 (rotas de autenticação). */
    skipAuthRefresh?: boolean
    /** Marcação interna: requisição já repetida após um refresh. */
    _retried?: boolean
  }
}

export const http = axios.create({
  baseURL: `${import.meta.env.VITE_API_BASE_URL ?? ''}/api/v1`,
  withCredentials: true,
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
})

// --- Request: anexa o access token -----------------------------------------

http.interceptors.request.use((config) => {
  const token = getSessionHandlers().getAccessToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// --- Response: refresh transparente ----------------------------------------

let refreshInFlight: Promise<string> | null = null

function refreshOnce(): Promise<string> {
  refreshInFlight ??= getSessionHandlers()
    .refreshSession()
    .finally(() => {
      refreshInFlight = null
    })
  return refreshInFlight
}

function isExpiredAccessToken(error: AxiosError): boolean {
  return (
    error.response?.status === 401 &&
    readErrorCode(error.response.data) === 'ACCESS_TOKEN_INVALID'
  )
}

http.interceptors.response.use(undefined, async (error: AxiosError) => {
  const original = error.config as InternalAxiosRequestConfig | undefined

  if (!original || original.skipAuthRefresh || original._retried || !isExpiredAccessToken(error)) {
    throw error
  }

  try {
    const token = await refreshOnce()
    original._retried = true
    original.headers.Authorization = `Bearer ${token}`
    return http(original)
  } catch {
    getSessionHandlers().onSessionExpired()
    throw error
  }
})
```

**Como a fila de refresh funciona (RFC, seção 7.2):**

A RFC descreve uma flag `isRefreshing` e uma fila de promessas. Esta spec usa a forma equivalente e mais curta: **uma única promessa compartilhada** (`refreshInFlight`).

1. A tela dispara 4 requisições. O token expirou, e as 4 voltam com `401`.
2. A primeira chama `refreshOnce()`, que cria a promessa de refresh.
3. As outras 3 chamam `refreshOnce()` e recebem **a mesma promessa**, sem disparar novo refresh.
4. Quando o refresh termina, as 4 recebem o token novo e são repetidas.
5. O `finally` libera a promessa para o próximo ciclo de expiração.

**Quando o interceptor *não* tenta refresh:**

| Situação | Motivo |
|----------|--------|
| Status diferente de `401` | `403 FORBIDDEN_ROLE`, `409`, `422`, `500` não se resolvem renovando token |
| `401` com código diferente de `ACCESS_TOKEN_INVALID` | Ex.: `401 INVALID_CREDENTIALS` do login significa senha errada (Spec 05, seção 6.6) |
| `401` com corpo fora do contrato | `readErrorCode` devolve `null`; na dúvida, não renova |
| Requisição com `skipAuthRefresh` | As próprias rotas de auth (login, cadastro, refresh, logout) |
| Requisição já repetida (`_retried`) | Evita loop: se o token novo também falhar, o erro sobe |

### 6.4. vue-query — `query-client.ts`

```ts
import { QueryClient } from '@tanstack/vue-query'

import { toApiError } from './errors'

function shouldRetry(failureCount: number, error: unknown): boolean {
  const { status, code } = toApiError(error)
  const transient = code === 'NETWORK_ERROR' || status >= 500
  return transient && failureCount < 2
}

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: shouldRetry, staleTime: 30_000, refetchOnWindowFocus: true },
    mutations: { retry: false },
  },
})
```

- **Só falhas passageiras são repetidas:** rede e `5xx`, até 2 vezes. `4xx` e `INVALID_RESPONSE` não mudam repetindo.
- **Mutations nunca são repetidas automaticamente.** Repetir um cadastro ou uma baixa de estoque poderia gravar em dobro.
- O `QueryClient` fica em `shared` e é importado pela store para a limpeza no logout (seção 7.4).

---

## 7. `features/auth/`

### 7.1. Schemas de resposta — `schemas/session.schema.ts`

```ts
import { z } from 'zod'

export const roleSchema = z.enum(['admin', 'stockist', 'cook'])

export const authUserSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  email: z.string().min(1),
})

export const authCompanySchema = z.object({
  id: z.uuid(),
  trade_name: z.string().min(1),
  role: roleSchema,
})

export const authResponseSchema = z.object({
  access_token: z.string().min(1),
  token_type: z.literal('bearer'),
  user: authUserSchema,
  company: authCompanySchema,
})
```

- `z.uuid()` é a forma do zod 4 (a antiga `z.string().uuid()` está depreciada). Os UUIDs gerados pelo backend (`uuid4`) passam nessa validação.
- `email` com `z.string().min(1)`, pelo motivo da seção 4.1.
- O conteúdo do `access_token` não é inspecionado: o frontend só o repassa no header. Quem valida o JWT é o backend.

### 7.2. Tipos — `types.ts`

```ts
import type { z } from 'zod'

import type {
  authCompanySchema,
  authResponseSchema,
  authUserSchema,
  roleSchema,
} from './schemas/session.schema'

// --- Derivados dos schemas (dados que chegam da API) --------------------------
export type Role = z.infer<typeof roleSchema>
export type AuthUser = z.infer<typeof authUserSchema>
export type AuthCompany = z.infer<typeof authCompanySchema>
export type AuthResponse = z.infer<typeof authResponseSchema>

// --- Só TypeScript (dados montados pelo próprio frontend) ---------------------
export interface LoginPayload {
  email: string
  password: string
  remember_me: boolean
}

export interface RegisterPayload {
  name: string
  email: string
  phone: string
  password: string
  trade_name: string
  cnpj: string
  accept_terms: true
}

// --- Só TypeScript (estado interno) -------------------------------------------
export type SessionStatus = 'unknown' | 'authenticated' | 'anonymous'
```

- **Payloads de envio não passam por zod aqui.** São montados pelo próprio frontend a partir de formulários que **já foram validados** pelos schemas das Specs 10 e 11. Validá-los de novo seria o caso "modelo interno sem I/O" da seção 4.
- Os campos seguem os nomes da API (`snake_case`), para não haver conversão entre frontend e backend.

### 7.3. Serviço — `service.ts`

Chamadas HTTP com validação da resposta. Sem estado, sem navegação.

```ts
import { http } from '@/shared/api/client'

import { authResponseSchema } from './schemas/session.schema'
import type { AuthResponse, LoginPayload, RegisterPayload } from './types'

const AUTH = { skipAuthRefresh: true } as const

export const authService = {
  async login(payload: LoginPayload): Promise<AuthResponse> {
    const { data } = await http.post<unknown>('/auth/login', payload, AUTH)
    return authResponseSchema.parse(data)
  },

  async register(payload: RegisterPayload): Promise<AuthResponse> {
    const { data } = await http.post<unknown>('/auth/register', payload, AUTH)
    return authResponseSchema.parse(data)
  },

  async refresh(): Promise<AuthResponse> {
    const { data } = await http.post<unknown>('/auth/refresh', undefined, AUTH)
    return authResponseSchema.parse(data)
  },

  async logout(): Promise<void> {
    await http.post('/auth/logout', undefined, AUTH)
  },
}
```

- **`http.post<unknown>`, e não `http.post<AuthResponse>`.** Tipar a resposta como `AuthResponse` antes da validação seria afirmar ao TypeScript algo que ainda não foi conferido. Com `unknown`, o único jeito de obter um `AuthResponse` é passando pelo `parse`.
- **`parse`, e não `safeParse`.** Uma resposta de sucesso fora do contrato é uma falha real: o `ZodError` sobe e o `toApiError` o converte em `INVALID_RESPONSE`. Nada fora do contrato chega à store.
- O `logout` responde `204` sem corpo, então não há o que validar.

> O alias `@/` precisa estar configurado no `vite.config.ts` e no `tsconfig.app.json` (`"paths": { "@/*": ["./src/*"] }`). Se o projeto ainda não tiver, esta spec o adiciona.

### 7.4. Store — `store.ts`

```ts
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { z } from 'zod'

import { toApiError } from '@/shared/api/errors'
import { queryClient } from '@/shared/api/query-client'

import { authService } from './service'
import type { AuthCompany, AuthResponse, AuthUser, Role, SessionStatus } from './types'

const CHANNEL_NAME = 'ristoapp-auth'
const REFRESH_LOCK = 'ristoapp-refresh'
const RACE_RETRY_DELAY_MS = 400

/** Mensagens entre abas chegam de fora desta aba: validadas como qualquer entrada. */
const channelMessageSchema = z.object({ type: z.literal('logout') })

export const useAuthStore = defineStore('auth', () => {
  // --- Estado (somente memória) ---------------------------------------------
  const accessToken = ref<string | null>(null)
  const user = ref<AuthUser | null>(null)
  const company = ref<AuthCompany | null>(null)
  const status = ref<SessionStatus>('unknown')

  // --- Derivados --------------------------------------------------------------
  const isAuthenticated = computed(() => status.value === 'authenticated')
  const role = computed<Role | null>(() => company.value?.role ?? null)
  const hasRole = (...roles: Role[]) => role.value !== null && roles.includes(role.value)

  // --- Mutação de estado ------------------------------------------------------
  /** Recebe apenas dados já validados pelo authService. */
  function setSession(response: AuthResponse): void {
    accessToken.value = response.access_token
    user.value = response.user
    company.value = response.company
    status.value = 'authenticated'
  }

  function clearSession(): void {
    accessToken.value = null
    user.value = null
    company.value = null
    status.value = 'anonymous'
    queryClient.clear()
  }

  // --- Refresh ----------------------------------------------------------------
  async function requestRefresh(): Promise<AuthResponse> {
    try {
      return await authService.refresh()
    } catch (error) {
      if (toApiError(error).code !== 'REFRESH_RACE') throw error
      await new Promise((resolve) => setTimeout(resolve, RACE_RETRY_DELAY_MS + Math.random() * 200))
      return authService.refresh()
    }
  }

  async function refresh(): Promise<string> {
    const run = async () => {
      const response = await requestRefresh()
      setSession(response)
      return response.access_token
    }
    try {
      return navigator.locks ? await navigator.locks.request(REFRESH_LOCK, run) : await run()
    } catch (error) {
      clearSession()
      throw error
    }
  }

  // --- Logout -----------------------------------------------------------------
  const channel = typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel(CHANNEL_NAME) : null

  async function logout(): Promise<void> {
    try {
      await authService.logout()
    } catch {
      // O estado local é limpo mesmo se o servidor falhar (Spec 07, seção 5.4).
    } finally {
      clearSession()
      channel?.postMessage({ type: 'logout' })
    }
  }

  channel?.addEventListener('message', (event: MessageEvent<unknown>) => {
    if (channelMessageSchema.safeParse(event.data).success) clearSession()
  })

  return {
    accessToken, user, company, status,
    isAuthenticated, role, hasRole,
    setSession, clearSession, refresh, logout,
  }
})
```

**Regras e decisões:**

| # | Regra | Motivo |
|---|-------|--------|
| F1 | Token **só em memória**. Proibido `localStorage`, `sessionStorage` e plugins de persistência do Pinia | RFC, seção 3.1. Qualquer script injetado na página (XSS) conseguiria ler um token salvo no navegador |
| F2 | `status` começa como `'unknown'` | Depois de um F5, a aplicação ainda não sabe se há sessão. A Spec 12 usa esse estado para mostrar um carregamento em vez de mandar para o login antes da hora |
| F3 | `clearSession()` limpa o cache do vue-query | Sem isso, dados do restaurante anterior ficariam no cache e poderiam aparecer para o próximo usuário do mesmo navegador, ou depois de uma troca de empresa. É uma questão de isolamento, não só de memória |
| F4 | Refresh protegido por `navigator.locks` | A Web Locks API serializa o refresh **entre abas**: se duas abas precisarem renovar ao mesmo tempo, a segunda espera a primeira. Complementa a fila da seção 6.3, que só vale dentro de uma aba |
| F5 | `409 REFRESH_RACE` repetido **uma vez**, com espera de 400–600 ms | Se o lock não estiver disponível ou falhar, o backend ainda tolera a disputa (Spec 06, seção 6.3). A espera aleatória evita que as abas tentem de novo no mesmo instante |
| F6 | Logout avisa as outras abas por `BroadcastChannel` | Resolve a limitação da Spec 07: as outras abas limpam o token da memória na hora, em vez de continuarem usando-o por até 30 minutos |
| F7 | Mensagens do canal validadas com zod | São entrada vinda de fora da aba (seção 4). Mensagens desconhecidas são ignoradas |
| F8 | `setSession` só recebe dados validados | O tipo `AuthResponse` só é obtido pelo `parse` do serviço. A store não revalida, porque os dados já passaram pela fronteira |
| F9 | A store não navega | Redirecionar para `/login` é papel da camada de rotas (Spec 12) e do `onSessionExpired` no `main.ts`. Assim a store pode ser testada sem router |

---

## 8. Composição — `main.ts`

```ts
import { VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from './App.vue'
import { installAuthGuard } from './features/auth/route'
import { useAuthStore } from './features/auth/store'
import router from './router'
import { queryClient } from './shared/api/query-client'
import { configureSession } from './shared/api/session'
import './shared/assets/style.css'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(VueQueryPlugin, { queryClient })

const auth = useAuthStore(pinia)

configureSession({
  getAccessToken: () => auth.accessToken,
  refreshSession: () => auth.refresh(),
  onSessionExpired: () => auth.clearSession(),
})

installAuthGuard(router)   // Spec 12: navegação para o login e proteção das rotas
app.use(router)
app.mount('#app')
```

- `configureSession` é chamado **antes** de `app.use(router)`, porque a Spec 12 fará um refresh na primeira navegação, e ele passa pelo cliente HTTP.
- **Atualizado pela Spec 12:** a navegação para o login quando a sessão cai é feita pela guarda (`installAuthGuard`), e não aqui. Ela leva o `redirect` da tela atual, que é validado com zod (Spec 10, seção 4.2) antes de ser seguido.

---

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