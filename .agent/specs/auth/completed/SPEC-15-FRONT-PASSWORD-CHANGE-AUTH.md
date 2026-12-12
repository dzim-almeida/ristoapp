# Spec 15 — Tela de troca de senha no primeiro acesso

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 2 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Spec 14 (API da etapa), Specs 09 a 12 (sessão, login, cadastro, rotas), UI-01 (componentes) |
| Bloqueia     | Team 05 (o membro criado precisa conseguir entrar) |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 5, 16, 17, 19 e 25; Spec 14 §4 e §6.6 |

> **Revisão 1 (2026-10-01) — alinhamento com a NAV-01 e a UI-01 (encontrado ao escrever a Team 04):** (1) o destino padrão é o Painel, pelo `HOME_ROUTE_NAME` (NAV-01 §10.6), e não a rota `home`, que deixou de existir; (2) o título da aba segue o formato da NAV-01 ("Crie sua senha · RistoApp"); (3) o `BaseAlert` não tem tom `warning` (UI-01 §10.12): o aviso vindo do histórico e o aviso de vencimento usam `tone="neutral"` com o ícone `Clock`.

> **Revisão 2 (2026-10-01) — implementação:** (1) o `password.schema.ts` reaproveita `PASSWORD_MIN_LENGTH`/`PASSWORD_MAX_LENGTH` do `constants.ts` (o login também os usa) e expõe `PASSWORD_MIN`/`PASSWORD_MAX`, que o `register.schema.ts` reexporta; (2) o `BasePasswordInput` já traz o cadeado, então os campos não recebem `leadingIcon`; (3) no formulário de troca, o erro do servidor aparece antes do erro local até o campo ser editado: depois de `PASSWORD_REUSED` os dois campos ficam vazios, e o "mínimo de 8" do campo vazio esconderia o motivo; (4) o campo oculto de usuário tem `name="username"`; (5) a §10 não pede mapa de telas no `specs/auth/README.md`, e ele não existe: nada a acrescentar ali; (6) no teste de rota, a rota real (com o `beforeEnter`) usa um componente vazio, porque carregar a view sob demanda estourava o tempo do teste.

> **Revisão 3 (2026-12-12) — Auth 20:** a confirmação da senha (`confirmPasswordSchema`, `passwordsMatch`) foi para `password.schema.ts`, usada também por "Alterar senha" e pela recuperação. Sem mudança visível: os casos 06 a 10 passam sem edição.

> **Revisão 4 (2026-12-12) — Auth 21:** `readLoginPrefill` devolve também `noticeTone` (padrão `neutral`, o visual desta spec); `/recuperar-senha` entra no `FALLBACK_PATHS`. Os testes de `readLoginPrefill` passaram a esperar o campo novo.

---

## 1. Objetivo

Completar no frontend a etapa de troca de senha criada na Spec 14:

1. O login passa a entender as duas respostas (`next_step = "session"` ou `"change_password"`).
2. Com `change_password`, o usuário vai para a tela **"Crie sua senha"**, que pede a nova senha, a confirmação e o aceite dos termos.
3. Ao salvar, a sessão é aberta e o usuário segue para onde ia, como num login normal.

Quem não tem pendência não percebe nenhuma diferença.

## 2. Escopo

**Dentro do escopo**
- Schema zod da resposta do login (união por `next_step`) e do formulário de troca.
- `authService.login` com a nova resposta e `authService.changePassword`.
- Token de etapa guardado **só em memória**, na store.
- Rota `change-password` (`/nova-senha`) com guarda própria.
- Composable `useChangePassword`, componente `ChangePasswordForm` e tela `ChangePasswordView`.
- Aviso no login quando a etapa termina sem sucesso (etapa vencida, senha provisória vencida, conta desativada).
- Extração do schema de senha e do rótulo dos termos, hoje dentro do cadastro, para reuso.

**Fora do escopo**
- Figma da tela (acordo, decisão 25): usa o `AuthSplitLayout` e componentes existentes. Se o Figma surgir, entra como revisão desta spec.
- Troca de senha voluntária pelo usuário logado ("Alterar minha senha"): não existe no MVP.
- Recuperação de senha por e-mail (o funcionário pede ao admin, acordo decisão 15).

---

## 3. Estrutura de arquivos

```
frontend/src/features/auth/
├── components/
│   ├── ChangePasswordForm.vue        # CRIAR
│   ├── LoginForm.vue                 # ALTERAR — mostra o aviso vindo do histórico (§7.3)
│   ├── RegisterForm.vue              # ALTERAR — usa TermsConsentLabel (§8.3)
│   └── TermsConsentLabel.vue         # CRIAR — rótulo do aceite com os dois links (extraído do cadastro)
├── composables/
│   ├── useChangePassword.ts          # CRIAR
│   └── useLogin.ts                   # ALTERAR — ramo change_password, novo erro (§7)
├── schemas/
│   ├── change-password.schema.ts     # CRIAR
│   ├── login.schema.ts               # ALTERAR — aviso vindo do histórico (§7.3)
│   ├── password.schema.ts            # CRIAR — regra de senha nova (extraída do cadastro)
│   ├── redirect.schema.ts            # ALTERAR — recusa /nova-senha
│   ├── register.schema.ts            # ALTERAR — importa password.schema
│   └── session.schema.ts             # ALTERAR — loginResponseSchema
├── constants.ts                      # ALTERAR — tempos da etapa
├── route.ts                          # ALTERAR — rota change-password
├── service.ts                        # ALTERAR — login e changePassword
├── store.ts                          # ALTERAR — passwordChallenge
├── types.ts                          # ALTERAR — LoginResponse, ChangePasswordPayload
└── views/
    └── ChangePasswordView.vue        # CRIAR
```

Nada muda em `shared/`.

---

## 4. Contrato consumido (Spec 14 §4)

| Rota | Resposta `200` | Erros tratados aqui |
|------|----------------|---------------------|
| `POST /auth/login` | `{ next_step: "session", ...AuthResponse }` com cookie, ou `{ next_step: "change_password", challenge_token, expires_in }` sem cookie | Os da Spec 10, mais `403 TEMPORARY_PASSWORD_EXPIRED` |
| `POST /auth/change-password` | `{ next_step: "session", ...AuthResponse }` com cookie | `401 STEP_TOKEN_INVALID`, `403 TEMPORARY_PASSWORD_EXPIRED`, `403 ACCOUNT_DISABLED`, `403 NO_ACTIVE_COMPANY`, `422 PASSWORD_REUSED`, `422 VALIDATION_ERROR` |

`/auth/register` e `/auth/refresh` **não** mudam: continuam devolvendo o `AuthResponse` sem `next_step`.

---

## 5. Schemas

### 5.1. Resposta do login — `schemas/session.schema.ts` (complemento)

```ts
export const sessionStepSchema = authResponseSchema.extend({
  next_step: z.literal('session'),
})

export const changePasswordStepSchema = z.object({
  next_step: z.literal('change_password'),
  challenge_token: z.string().min(1).max(2048),
  expires_in: z.number().int().positive().max(3600),
})

export const loginResponseSchema = z.discriminatedUnion('next_step', [
  sessionStepSchema,
  changePasswordStepSchema,
])
```

```ts
// types.ts — complemento
export type SessionStep = z.infer<typeof sessionStepSchema>
export type ChangePasswordStep = z.infer<typeof changePasswordStepSchema>
export type LoginResponse = z.infer<typeof loginResponseSchema>

export interface ChangePasswordPayload {
  challenge_token: string
  new_password: string
  accept_terms: true
}
```

- **`max(3600)` no `expires_in`:** o backend usa 600. Um valor absurdo (resposta fora do contrato) vira `INVALID_RESPONSE`, em vez de deixar um token "valendo" por dias na memória.
- `SessionStep` é compatível com `AuthResponse` (só tem um campo a mais), então segue direto para `auth.setSession`.

### 5.2. Regra de senha nova — `schemas/password.schema.ts`

A regra que hoje está no campo `password` do cadastro (Spec 11 §5) vira um schema próprio, usado pelo cadastro e pela troca:

```ts
export const PASSWORD_MIN = 8
export const PASSWORD_MAX = 128

export const newPasswordSchema = z
  .string()
  .min(PASSWORD_MIN, `A senha precisa ter pelo menos ${PASSWORD_MIN} caracteres.`)
  .max(PASSWORD_MAX, `A senha pode ter no máximo ${PASSWORD_MAX} caracteres.`)
  .refine((v) => v.trim().length > 0, 'A senha não pode ser composta só de espaços.')
```

O `register.schema.ts` passa a usar `password: newPasswordSchema` e reexporta `PASSWORD_MIN`/`PASSWORD_MAX`. Nenhuma mensagem muda.

### 5.3. Formulário — `schemas/change-password.schema.ts`

```ts
export const changePasswordFormSchema = z
  .object({
    newPassword: newPasswordSchema,
    confirmPassword: z.string().min(1, 'Repita a nova senha.'),
    acceptTerms: z
      .boolean()
      .refine((v) => v, 'Para continuar, aceite os Termos de uso e a Política de privacidade.'),
  })
  .refine((v) => v.confirmPassword.length === 0 || v.confirmPassword === v.newPassword, {
    path: ['confirmPassword'],
    message: 'As senhas não conferem.',
  })

export type ChangePasswordFormValues = z.infer<typeof changePasswordFormSchema>

export const changePasswordFormDefaults: ChangePasswordFormValues = {
  newPassword: '',
  confirmPassword: '',
  acceptTerms: false,
}
```

- **Confirmação** existe aqui e não no cadastro: no cadastro o dono acabou de escolher a senha e o navegador costuma sugerir uma; aqui é muitas vezes um celular compartilhado na cozinha, e errar a senha nova significa pedir outra senha provisória ao admin.
- O `refine` só compara quando a confirmação foi preenchida, para não mostrar "não conferem" junto de "Repita a nova senha."
- **"Igual à provisória" não é conferido no frontend:** a senha provisória não é guardada em lugar nenhum depois do login (§6). Quem confere é o backend (`422 PASSWORD_REUSED`).

---

## 6. Token de etapa — `store.ts`

Complemento da store da Spec 09.

```ts
interface PasswordChallenge {
  token: string
  /** E-mail digitado no login: exibido na tela e usado pelo gerenciador de senhas. */
  email: string
  /** Instante (Date.now()) em que o backend deixa de aceitar o token. */
  expiresAt: number
}

const passwordChallenge = shallowRef<PasswordChallenge | null>(null)

function startPasswordChallenge(step: ChangePasswordStep, email: string): void {
  passwordChallenge.value = {
    token: step.challenge_token,
    email,
    expiresAt: Date.now() + step.expires_in * 1000,
  }
}

function clearPasswordChallenge(): void {
  passwordChallenge.value = null
}

/** Etapa existente e ainda dentro da validade, com margem para a requisição chegar. */
function hasValidPasswordChallenge(now = Date.now()): boolean {
  const c = passwordChallenge.value
  return c !== null && now < c.expiresAt - CHALLENGE_SAFETY_MARGIN_MS
}
```

- `setSession` e `clearSession` também chamam `clearPasswordChallenge()`: abrir ou encerrar uma sessão encerra qualquer etapa pendente.
- **Só memória**, como o access token (Spec 09): nada em `localStorage`, `sessionStorage`, URL ou estado do histórico. Um F5 no meio da etapa perde o token e volta ao login (acordo, decisão 5). O usuário digita a senha provisória de novo, que continua valendo.
- `CHALLENGE_SAFETY_MARGIN_MS = 5_000` fica em `constants.ts`. A validade é contada pelo relógio do navegador a partir do `expires_in`, e não pelo `exp` do JWT, porque o relógio do aparelho pode estar errado. O que vale, no fim, é o backend: um token que ainda parecia válido aqui e venceu lá vira `401 STEP_TOKEN_INVALID`, tratado na §8.2.
- A store **não** guarda a senha provisória nem a nova senha.

---

## 7. Login — o que muda

### 7.1. Serviço — `service.ts`

```ts
export const authService = {
  async login(payload: LoginPayload): Promise<LoginResponse> {
    const { data } = await http.post<unknown>('/auth/login', payload, AUTH)
    return loginResponseSchema.parse(data)
  },

  async changePassword(payload: ChangePasswordPayload): Promise<SessionStep> {
    const { data } = await http.post<unknown>('/auth/change-password', payload, AUTH)
    return sessionStepSchema.parse(data)
  },

  // register, refresh e logout: sem mudança
}
```

**`AUTH` (`skipAuthRefresh: true`) no `changePassword`** atende a Spec 14 §6.6: o `401 STEP_TOKEN_INVALID` não é access token vencido e não pode disparar o refresh. Na Spec 09 a exclusão é feita por requisição, com essa opção, e não por uma lista de rotas; não há lista para atualizar. O token de etapa vai no corpo, então o interceptor também não acrescenta nem lê nenhum `Authorization` com ele.

### 7.2. `useLogin` — `composables/useLogin.ts`

```ts
async function submit(values: LoginFormValues): Promise<LoginFeedback | null> {
  try {
    const payload = toPayload(values)
    const response = await mutation.mutateAsync(payload)

    if (response.next_step === 'change_password') {
      auth.startPasswordChallenge(response, payload.email)
      const redirect = parseRedirect(route.query.redirect)
      await router.replace({ name: 'change-password', query: redirect ? { redirect } : {} })
      return null
    }

    auth.setSession(response)
    await router.replace(parseRedirect(route.query.redirect) ?? { name: HOME_ROUTE_NAME })
    return null
  } catch (error) {
    return toFeedback(toApiError(error))
  } finally {
    mutation.reset()
  }
}
```

`toFeedback` ganha um caso:

| Erro | `alert` | `focus` | `clearPassword` |
|------|---------|---------|-----------------|
| `403 TEMPORARY_PASSWORD_EXPIRED` | Mensagem da API ("Sua senha provisória expirou. Peça uma nova ao administrador do restaurante.") | `null` | `true` |

- O `redirect` validado acompanha o usuário até a tela de troca e é usado no fim dela. Um funcionário que abriu um link do estoque e caiu no login chega ao estoque depois de criar a senha.
- `router.replace`, como na Spec 10 (C5): o "Voltar" do navegador não volta para o login preenchido.

### 7.3. Aviso no login vindo do histórico — `schemas/login.schema.ts`

Quando a etapa termina sem sucesso (§8.2), a tela de troca devolve o usuário ao login com o e-mail preenchido e um aviso, pelo **estado do histórico**, como o e-mail vindo do cadastro (Spec 12 §9.2). O schema daquela seção ganha o aviso:

```ts
export const loginPrefillSchema = z.object({
  email: z.string().trim().max(255).regex(/^[^\s@]+@[^\s@]+$/).optional().catch(undefined),
  notice: z.string().trim().min(1).max(300).optional().catch(undefined),
})

export function readLoginPrefill(state: unknown): { email: string | null; notice: string | null } {
  const parsed = loginPrefillSchema.safeParse(state ?? {})
  return {
    email: parsed.success ? (parsed.data.email ?? null) : null,
    notice: parsed.success ? (parsed.data.notice ?? null) : null,
  }
}
```

- Cada campo é validado sozinho (`.catch(undefined)`): um aviso inválido não descarta o e-mail, e vice-versa.
- O `LoginForm` mostra o `notice` no `BaseAlert` de cima, com `tone="neutral"` e o ícone `Clock`, até o primeiro envio. O texto é exibido por interpolação do Vue (nunca `v-html`).
- **O aviso é lido uma vez.** Depois de lido, o `LoginForm` remove o `notice` do estado do histórico (`history.replaceState({ ...history.state, notice: undefined }, '')`, preservando as chaves do Vue Router). Sem isso, um F5 no login mostraria o aviso de novo. O e-mail continua, como hoje.
- Os chamadores atuais de `readLoginPrefill` passam a ler `.email`.

---

## 8. Tela de troca

### 8.1. Rota — `route.ts`

```ts
{
  path: '/nova-senha',
  name: 'change-password',
  component: () => import('./views/ChangePasswordView.vue'),
  meta: { guestOnly: true, title: 'Crie sua senha' },
  beforeEnter: (to) => {
    const auth = useAuthStore()
    if (auth.hasValidPasswordChallenge()) return true
    auth.clearPasswordChallenge()
    return { name: 'login', query: to.query.redirect ? { redirect: to.query.redirect } : {} }
  },
},
```

- **`guestOnly`:** quem já está logado vai para o Painel pela guarda global (Spec 12 §7), antes do `beforeEnter`. Como a rota é pública, o `watch` da guarda também não reage a ela.
- **Sem etapa válida** (F5, link colado, etapa vencida, botão "Avançar" depois de sair): login, sem aviso. O `redirect` é repassado cru; quem o valida é o login (`parseRedirect`).
- `/nova-senha` entra no `FALLBACK_PATHS` do `redirect.schema.ts` (Spec 10 §4.2), para nunca ser destino de volta.
- O caminho é `/nova-senha`, e não `/primeiro-acesso`, porque a mesma tela aparece depois de o admin gerar uma nova senha provisória (acordo, decisão 15).

### 8.2. Composable — `composables/useChangePassword.ts`

```ts
export interface ChangePasswordFeedback {
  alert: string | null
  fields: Partial<Record<keyof ChangePasswordFormValues, string>>
  focus: keyof ChangePasswordFormValues | null
  /** Apaga a nova senha e a confirmação. */
  clearPasswords: boolean
}

/** Erros que encerram a etapa: o token não serve mais, só um novo login resolve. */
const STEP_ENDING_CODES = new Set([
  'STEP_TOKEN_INVALID',
  'TEMPORARY_PASSWORD_EXPIRED',
  'ACCOUNT_DISABLED',
  'NO_ACTIVE_COMPANY',
])

const API_TO_FORM: Record<string, keyof ChangePasswordFormValues> = {
  new_password: 'newPassword',
  accept_terms: 'acceptTerms',
}

function toFeedback(error: ApiError): ChangePasswordFeedback {
  if (error.code === 'PASSWORD_REUSED') {
    return { alert: null, fields: { newPassword: error.message }, focus: 'newPassword', clearPasswords: true }
  }
  const fields: ChangePasswordFeedback['fields'] = {}
  for (const [apiField, message] of Object.entries(error.fields)) {
    const formField = API_TO_FORM[apiField]
    if (formField) fields[formField] = message
  }
  const hasFields = Object.keys(fields).length > 0
  return {
    alert: hasFields ? null : error.message,
    fields,
    focus: fields.newPassword ? 'newPassword' : fields.acceptTerms ? 'acceptTerms' : null,
    clearPasswords: false,
  }
}

export function useChangePassword() {
  const auth = useAuthStore()
  const router = useRouter()
  const route = useRoute()
  const mutation = useMutation({ mutationFn: authService.changePassword, gcTime: 0 })

  const email = auth.passwordChallenge?.email ?? ''
  const expiresSoon = ref(false)

  async function endStep(notice: string | null): Promise<void> {
    auth.clearPasswordChallenge()
    const redirect = parseRedirect(route.query.redirect)
    await router.replace({
      name: 'login',
      query: redirect ? { redirect } : {},
      state: { email, ...(notice ? { notice } : {}) },
    })
  }

  async function submit(values: ChangePasswordFormValues): Promise<ChangePasswordFeedback | null> {
    const challenge = auth.passwordChallenge
    if (!challenge || !auth.hasValidPasswordChallenge()) {
      await endStep(STEP_EXPIRED_MESSAGE)
      return null
    }
    try {
      const session = await mutation.mutateAsync({
        challenge_token: challenge.token,
        new_password: values.newPassword,
        accept_terms: true,
      })
      auth.setSession(session)
      await router.replace(parseRedirect(route.query.redirect) ?? { name: HOME_ROUTE_NAME })
      return null
    } catch (error) {
      const apiError = toApiError(error)
      if (STEP_ENDING_CODES.has(apiError.code)) {
        await endStep(apiError.message)
        return null
      }
      return toFeedback(apiError)
    } finally {
      mutation.reset()
    }
  }

  // Vencimento da etapa com a tela aberta (§8.4)
  // ...timers com setTimeout, cancelados em onScopeDispose

  return { email, expiresSoon, submit, cancel: () => endStep(null), isPending: computed(() => mutation.isPending.value) }
}
```

**Como cada erro aparece:**

| Erro da API | Onde aparece | Senhas |
|-------------|--------------|--------|
| `422 PASSWORD_REUSED` | Abaixo de "Nova senha" | Apagadas as duas, foco em "Nova senha" |
| `422 VALIDATION_ERROR` com campos | Abaixo de cada campo (`new_password` → `newPassword`, `accept_terms` → `acceptTerms`) | Mantidas |
| `401 STEP_TOKEN_INVALID` | Login, com o e-mail preenchido e a mensagem da API como aviso | — |
| `403 TEMPORARY_PASSWORD_EXPIRED` | Idem | — |
| `403 ACCOUNT_DISABLED`, `403 NO_ACTIVE_COMPANY` | Idem | — |
| Rede, `5xx`, `INVALID_RESPONSE` | Alerta acima do formulário | Mantidas |

- **Erros que encerram a etapa voltam ao login** porque ali é o único lugar onde o usuário pode fazer algo: digitar a senha de novo (etapa vencida) ou ler o motivo e procurar o admin (senha vencida, conta desativada). A mensagem da API vai como aviso (§7.3).
- **Rede caiu depois de o backend gravar:** a nova senha já vale e o token já foi gasto. O próximo envio responde `401 STEP_TOKEN_INVALID`, o usuário volta ao login e entra com a senha nova. O mesmo vale para um `INVALID_RESPONSE` num `200`. Nenhum caso deixa a conta presa.
- **`gcTime: 0` e `reset()`**, como no login e no cadastro: a senha não fica no cache do vue-query.
- `STEP_EXPIRED_MESSAGE` fica em `constants.ts`, com o mesmo texto do backend: "Sua etapa de acesso expirou. Entre novamente."

### 8.3. Formulário — `components/ChangePasswordForm.vue`

Mesma integração com o TanStack Form da Spec 10 §6.1 (Revisão 3): `validators: { onChange, onSubmit }`, mensagem exibida depois de sair do campo ou tentar enviar, erros do servidor que somem ao editar o campo.

| Rótulo | Componente | Atributos |
|--------|------------|-----------|
| (oculto) E-mail | `<input>` | `type="email"`, `autocomplete="username"`, `:value="email"`, `readonly`, classe `sr-only`, `tabindex="-1"`, `aria-hidden="true"` |
| Nova senha | `BasePasswordInput` + `PasswordStrengthMeter` | `autocomplete="new-password"`, `hint="Mínimo de 8 caracteres"`, ícone `Lock` |
| Confirme a nova senha | `BasePasswordInput` | `autocomplete="new-password"`, ícone `Lock` |
| Aceite dos termos | `BaseCheckbox` com `TermsConsentLabel` | — |

- **Campo de e-mail oculto:** sem ele, o gerenciador de senhas do navegador salva a nova senha sem usuário, ou ligada ao campo errado. É a forma recomendada pelos navegadores para telas de troca de senha.
- **Medidor de força** (Spec 11 §7) com `context = [parte do e-mail antes do @]`.
- **`TermsConsentLabel`**: o rótulo do aceite com os links de Termos e Privacidade (Spec 11 §9, Revisão 1), extraído do `RegisterForm` sem mudar texto nem comportamento. Os links abrem em nova aba e somem sem `VITE_TERMS_URL`/`VITE_PRIVACY_URL` fora de produção, como hoje.

**Estrutura:**

```
<form novalidate aria-labelledby="change-password-title">
  BaseCard size="md"
    #header
      h2#change-password-title "Nova senha"
      p "Entrando como {email}"
      BaseBadge "Acesso Seguro"
    BaseAlert tone="neutral" :icon="Clock" live  ← só com expiresSoon (§8.4)
    BaseAlert tone="danger" live       ← só com erro geral
    e-mail oculto
    Nova senha + medidor
    Confirme a nova senha
    BaseCheckbox aceite dos termos
    BaseButton type="submit" size="lg" block :loading="isPending" "Salvar e entrar"
    BaseButton variant="ghost" block "Voltar ao login"   ← chama cancel()
```

- **"Voltar ao login"** encerra a etapa sem aviso, com o e-mail preenchido. Serve a quem percebe que entrou com a conta errada num aparelho compartilhado.
- O botão de envio fica desabilitado só durante o envio, como no login.

### 8.4. Vencimento com a tela aberta

O token vale 10 minutos (Spec 14). Um funcionário que larga o celular no meio da troca não pode ficar preso numa tela que só vai falhar.

| Momento | O que acontece |
|---------|----------------|
| 60 s antes do fim da validade | `expiresSoon = true`: alerta "Sua etapa de acesso expira em menos de 1 minuto. Salve a nova senha para continuar." |
| Fim da validade (com a margem da §6) | `endStep(STEP_EXPIRED_MESSAGE)`: volta ao login com o aviso |
| Envio em andamento nesse instante | Não interrompe: espera a resposta, e o backend decide |

- Os prazos vêm do `expiresAt` da store e são agendados com `setTimeout` ao montar a tela, cancelados em `onScopeDispose`. `CHALLENGE_WARNING_MS = 60_000` fica em `constants.ts`.
- **Aba em segundo plano:** o navegador pode atrasar timers. Por isso o `submit` confere a validade de novo antes de enviar (§8.2), e o evento `visibilitychange` reavalia o prazo quando a aba volta.
- Sem contagem regressiva visível: um relógio correndo na tela gera pressa, e 10 minutos sobram para digitar duas senhas.

### 8.5. Tela — `views/ChangePasswordView.vue`

```vue
<template>
  <AuthSplitLayout>
    <template #aside><AuthBrandPanel :stats="LOGIN_STATS" /></template>

    <div class="w-full max-w-md">
      <BrandLogo class="mb-8" />
      <h1>Crie sua senha</h1>
      <p>Por segurança, troque a senha provisória que você recebeu antes de entrar.</p>
      <ChangePasswordForm
        :email="email"
        :expires-soon="expiresSoon"
        :submit="submit"
        :cancel="cancel"
        :is-pending="isPending"
      />
      <p><!-- rodapé de suporte, só se SUPPORT_URL existir (Spec 10 §9) --></p>
    </div>
  </AuthSplitLayout>
</template>
```

- Mesmo layout e painel do login (acordo, decisão 25): o usuário sente que continua no mesmo fluxo.
- Hierarquia: `h1` "Crie sua senha" na página, `h2` "Nova senha" no cartão. Título da aba "Crie sua senha · RistoApp" (`meta.title`).
- Foco inicial em "Nova senha".

---

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Token de etapa só em memória, na store do `auth` | Mesmo tratamento do access token (Spec 09). F5 volta ao login, como o acordo prevê (decisão 5) |
| D2 | Validade contada pelo `expires_in`, não pelo `exp` do JWT | O frontend não interpreta tokens (Spec 09 §7.1) e o relógio do aparelho pode estar errado |
| D3 | Erros que encerram a etapa voltam ao login com aviso pelo estado do histórico | É onde o usuário pode agir; e-mail e mensagem não vão para a URL (Spec 12 §9.2) |
| D4 | Confirmação da nova senha | Errar a senha nova custa um pedido ao admin |
| D5 | Campo oculto `autocomplete="username"` | Gerenciador de senhas salva a senha com o e-mail certo |
| D6 | Rota `/nova-senha` com `guestOnly` e `beforeEnter` | Reaproveita a guarda global e barra a rota sem etapa válida |
| D7 | Aviso 60 s antes e volta automática ao login no vencimento | Ninguém fica preso numa tela que só vai falhar |
| D8 | `newPasswordSchema` e `TermsConsentLabel` extraídos do cadastro | Uma regra e um texto só para as duas telas que criam senha |

---

## 10. Ajustes em outras specs

Notas de revisão a acrescentar quando esta spec for implementada:

- **Spec 09** — "> **Revisão (data) — etapa de troca de senha ([Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md)):** `authService.login` devolve `LoginResponse` (união por `next_step`); novo `authService.changePassword`, com `skipAuthRefresh`; a store ganha `passwordChallenge`, limpo por `setSession` e `clearSession`."
- **Spec 10** — "> **Revisão (data) — etapa de troca de senha (Spec 15):** `useLogin` leva à rota `change-password` quando `next_step = "change_password"`; `toFeedback` trata `TEMPORARY_PASSWORD_EXPIRED`; `readLoginPrefill` passa a ler também o `notice`, exibido como alerta e lido uma vez; `/nova-senha` entra no `FALLBACK_PATHS`."
- **Spec 11** — "> **Revisão (data) — reuso (Spec 15):** a regra de senha vai para `password.schema.ts` e o rótulo dos termos para `TermsConsentLabel.vue`, sem mudança visível."
- **Spec 12** — "> **Revisão (data) — Spec 15:** nova rota `change-password` (`/nova-senha`, `guestOnly`, com `beforeEnter` que exige etapa válida)."
- **`specs/auth/README.md`**: rota `/nova-senha` no mapa de telas do frontend, se houver.

---

## 11. Critérios de aceite

- [x] Login de quem não tem pendência funciona exatamente como antes (mesma navegação, mesmo `redirect`).
- [x] Login de membro pendente leva a `/nova-senha`, sem sessão aberta e sem cookie.
- [x] O token de etapa não aparece em `localStorage`, `sessionStorage`, URL nem `history.state`.
- [x] Criar a senha abre a sessão e leva ao Painel, ou ao `redirect` que veio do login.
- [x] F5 em `/nova-senha` volta ao login; abrir `/nova-senha` direto também.
- [x] Com sessão aberta, `/nova-senha` leva ao Painel.
- [x] Nova senha igual à provisória: erro abaixo de "Nova senha", senhas apagadas.
- [x] Confirmação diferente: "As senhas não conferem." e nada é enviado.
- [x] Sem o aceite dos termos, nada é enviado.
- [x] Etapa vencida no backend, senha provisória vencida ou conta desativada no meio da etapa: volta ao login com o e-mail preenchido e a mensagem certa; um F5 no login não repete o aviso.
- [x] Com a tela aberta, o aviso aparece 60 s antes do fim e, no fim, o usuário volta ao login com o aviso.
- [x] Um `401 STEP_TOKEN_INVALID` não dispara `/auth/refresh`.
- [x] Login com senha provisória vencida mostra o alerta da API e apaga a senha.
- [x] O navegador oferece salvar a nova senha ligada ao e-mail (conferência manual).
- [x] O cadastro continua igual depois da extração do schema de senha e do rótulo dos termos (testes da Spec 11 passando).

## 12. Casos de teste

Com `vitest` e `@vue/test-utils`, o `authService` substituído por mock, router de teste com `createMemoryHistory` e `vi.useFakeTimers()` nos casos de prazo.

### Schemas

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | `loginResponseSchema` com `next_step = "session"` e `AuthResponse` completo | Aceito, tipo `SessionStep` |
| 02 | `loginResponseSchema` com `change_password`, token e `expires_in = 600` | Aceito |
| 03 | `change_password` sem `challenge_token` | Recusado |
| 04 | `expires_in = 86400` | Recusado |
| 05 | Sem `next_step` (formato antigo) | Recusado |
| 06 | `changePasswordFormSchema` com senhas iguais, 8+ caracteres e termos aceitos | Aceito |
| 07 | Confirmação diferente | Erro em `confirmPassword`: "As senhas não conferem." |
| 08 | Confirmação vazia | Só "Repita a nova senha." |
| 09 | Nova senha com 7 caracteres ou só espaços | Mesmas mensagens do cadastro |
| 10 | `acceptTerms = false` | Erro em `acceptTerms` |
| 11 | `readLoginPrefill({ email: 'a@b.com', notice: 'Texto' })` | `{ email: 'a@b.com', notice: 'Texto' }` |
| 12 | `readLoginPrefill({ email: 'a@b.com', notice: 'x'.repeat(301) })` | E-mail mantido, `notice: null` |
| 13 | `parseRedirect('/nova-senha')` | `null` |

### Store

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 14 | `startPasswordChallenge` com `expires_in = 600` | `expiresAt = agora + 600 000` |
| 15 | `hasValidPasswordChallenge` a 4 s do fim | `false` (margem de 5 s) |
| 16 | `setSession` com etapa pendente | `passwordChallenge = null` |
| 17 | `clearSession` com etapa pendente | `passwordChallenge = null` |

### `useLogin`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 18 | Resposta `session` | `setSession` chamado, navega para o Painel |
| 19 | Resposta `change_password` | `startPasswordChallenge` com o e-mail, `setSession` **não** chamado, navega para `change-password` |
| 20 | `change_password` com `?redirect=/estoque` | Navega para `change-password` com `redirect=/estoque` |
| 21 | `change_password` com `?redirect=//x.com` | Navega sem `redirect` |
| 22 | `403 TEMPORARY_PASSWORD_EXPIRED` | `alert` com a mensagem, `clearPassword: true` |

### `useChangePassword`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 23 | `200` | `changePassword` chamado com `challenge_token`, `new_password`, `accept_terms: true`; `setSession`; navega para o Painel |
| 24 | `200` com `redirect=/estoque` na rota | Navega para `/estoque` |
| 25 | `422 PASSWORD_REUSED` | `fields.newPassword`, `focus: 'newPassword'`, `clearPasswords: true` |
| 26 | `422 VALIDATION_ERROR` com `accept_terms` | `fields.acceptTerms` |
| 27 | `401 STEP_TOKEN_INVALID` | Etapa limpa; navega para `login` com `state.email` e `state.notice` = mensagem da API |
| 28 | `403 TEMPORARY_PASSWORD_EXPIRED` | Igual ao 27, com a mensagem correspondente |
| 29 | `403 ACCOUNT_DISABLED` | Igual ao 27 |
| 30 | Erro de rede | `alert` de conexão, `clearPasswords: false`, etapa mantida |
| 31 | `submit` com a etapa já vencida | Nenhuma chamada à API; navega para o login com `STEP_EXPIRED_MESSAGE` |
| 32 | `cancel()` | Etapa limpa; navega para o login com o e-mail e sem `notice` |
| 33 | Avançar o relógio até 60 s antes do fim | `expiresSoon = true` |
| 34 | Avançar o relógio até o fim | Navega para o login com `STEP_EXPIRED_MESSAGE` |
| 35 | Fim do prazo com envio em andamento | Nenhuma navegação até a resposta |
| 36 | Componente desmontado antes do prazo | Nenhuma navegação depois (timers cancelados) |

### Rota

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 37 | `/nova-senha` sem etapa | Login |
| 38 | `/nova-senha?redirect=/estoque` sem etapa | Login com `redirect=/estoque` |
| 39 | `/nova-senha` com etapa válida, sem sessão | Permitido; título "Crie sua senha · RistoApp" |
| 40 | `/nova-senha` com sessão | Painel |

### Componentes

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 41 | `ChangePasswordForm` renderizado | Campo oculto com `autocomplete="username"` e o e-mail; dois campos `new-password`; foco em "Nova senha" |
| 42 | Envio com confirmação diferente | `submit` não chamado; erro em "Confirme a nova senha" |
| 43 | Feedback com `clearPasswords` | Os dois campos ficam vazios |
| 44 | `expiresSoon = true` | Alerta de aviso visível, em região `aria-live` |
| 45 | "Voltar ao login" | `cancel` chamado |
| 46 | `LoginForm` com `notice` no estado do histórico | Alerta `neutral` com o texto; `notice` removido de `history.state` |
| 47 | `RegisterForm` depois da extração | Mesmo rótulo e links dos termos (snapshot do texto) |
