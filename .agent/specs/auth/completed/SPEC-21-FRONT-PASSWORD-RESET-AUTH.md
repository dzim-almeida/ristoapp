# Spec 21 — Tela de recuperação de senha (`/recuperar-senha`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12), com a verificação no navegador pendente para o fim da série |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Auth 19 (API `/auth/password-reset/*`), Auth 20 (regra de confirmação em `password.schema.ts`), Spec 15 (prazo da etapa, aviso no login), Spec 10 (tela de login) |
| Bloqueia     | — (última spec da série) |
| Referência   | [acordo](../../../docs/auth/ACORDO.md) decisões 1.1, 2.3, 3.1, 3.2, 3.5, 4.1, 4.3 e 4.4, leves L2, L4, L7, L9 e L17, "Telas e estados"; [Auth 19](./SPEC-19-PASSWORD-RESET-AUTH.md) §4 |

> **Revisão 2 (2026-12-12) — colar o código (achado na verificação no navegador):** o campo do código ganhou um tratamento de `paste` (`onCodePaste`, §8.2): o texto colado inteiro passa pelo filtro de dígitos. Só com o filtro, o `maxlength="6"` cortava "482 913" em "482 91" antes dele. Caso 35 ganhou o teste com o evento `paste`. Aprendizado: [code-field-maxlength](../../../docs/auth/learn/2026-12-12-code-field-maxlength-cuts-paste.md).

> **Revisão 1 (2026-12-12) — implementação:** sem desvios do contrato. Fora da lista (arquivos de apoio): testes de componente e de tela além dos casos da §13 (e-mail inválido, código curto, caminho completo dos três passos na tela e token fora de storage, URL e histórico), os testes existentes de `readLoginPrefill` ajustados para o campo `noticeTone`, e o `.storybook/preview.ts` com a rota `recover-password`. O teste do caso 31 confere que nenhum prazo dispara depois de desmontar (o contador de timers do vitest inclui os do vue-query). O botão de código usa `monospace` e o placeholder `000000`. Notas de revisão nas Specs 10 (Revisão 6), 12 (Revisão 5) e 15 (Revisão 4).

---

## 1. Objetivo

Deixar o **admin** que esqueceu a senha criar uma nova sozinho, sem suporte, numa única rota com três passos:

1. **E-mail:** informa o e-mail da conta. A resposta é sempre a mesma, exista ou não a conta (L2).
2. **Código:** digita o código de 6 números recebido por e-mail. Pode reenviar (a cada 60 s) ou trocar o e-mail (L7).
3. **Senha nova:** cria a senha nova e a confirma. Ao salvar, todas as sessões da conta caem e ele volta ao login com o e-mail preenchido e o aviso "Senha redefinida. Entre com a nova senha." (acordo 2.3).

O funcionário continua pedindo ao admin uma senha provisória: a tela diz isso no passo 1 (acordo 1.1, L2). "Esqueci minha senha", no login, passa a levar sempre a esta rota (L17).

## 2. Escopo

**Dentro do escopo**
- Rota `/recuperar-senha` (`guestOnly`), com os três passos em memória: F5 volta ao passo 1 (acordo 4.1).
- Três funções no `authService`, schemas das respostas e dos formulários.
- Composable `usePasswordReset`, três formulários (um por passo) e a tela `PasswordResetView`.
- Link "Esqueci minha senha" do login apontando para a rota; saída do `VITE_PASSWORD_HELP_URL`.
- Aviso de sucesso no login com tom de sucesso (§6.6).

**Fora do escopo**
- Figma (acordo 4.4): a tela usa o `AuthSplitLayout`, o painel do login e os componentes existentes.
- Recuperação pelo funcionário (acordo 1.1).
- Envio automático do código ao completar 6 dígitos: o usuário clica em "Continuar" (D6).
- Levar o `redirect` do login para dentro da recuperação: depois de redefinir, o login abre o Painel (D7).

---

## 3. Estrutura de arquivos

```
frontend/
├── .env.example                                 # ALTERAR — remove VITE_PASSWORD_HELP_URL (§6.7)
├── .storybook/preview.ts                        # ALTERAR — rota vazia "recover-password" para as stories do login
└── src/
    ├── env.d.ts                                 # ALTERAR — remove VITE_PASSWORD_HELP_URL
    └── features/auth/
        ├── components/
        │   ├── LoginForm.vue                    # ALTERAR — link fixo para a rota; tom do aviso (§6.6)
        │   ├── PasswordResetCodeForm.vue        # CRIAR — passo 2
        │   ├── PasswordResetEmailForm.vue       # CRIAR — passo 1
        │   └── PasswordResetPasswordForm.vue    # CRIAR — passo 3
        ├── composables/
        │   └── usePasswordReset.ts              # CRIAR
        ├── schemas/
        │   ├── login.schema.ts                  # ALTERAR — noticeTone no estado do histórico (§6.6)
        │   ├── password-reset.schema.ts         # CRIAR — respostas da API e formulários dos três passos
        │   └── redirect.schema.ts               # ALTERAR — recusa /recuperar-senha
        ├── views/
        │   └── PasswordResetView.vue            # CRIAR
        ├── constants.ts                         # ALTERAR — remove PASSWORD_HELP_URL; constantes da recuperação
        ├── route.ts                             # ALTERAR — rota recover-password
        ├── service.ts                           # ALTERAR — requestPasswordReset, verifyPasswordReset, confirmPasswordReset
        ├── types.ts                             # ALTERAR — payloads e respostas
        └── README.md                            # ALTERAR — tabela de arquivos (views, components, composables)
```

Nada muda em `shared/` nem na store: a recuperação não abre sessão, e o token da etapa vive só no composable (D1).

---

## 4. Contrato consumido (Auth 19 §4)

Todas com `skipAuthRefresh`: nenhuma usa Bearer, e um `401` aqui é a etapa vencida, nunca um access token a renovar (mesmo motivo do `AUTH` do `service.ts`).

| Rota | Corpo | Resposta `200` (`data`) |
|------|-------|-------------------------|
| `POST /auth/password-reset/request` | `{ "email": "helena@seurestaurante.com" }` | `{ "expires_in": 900 }`, **sempre** |
| `POST /auth/password-reset/verify` | `{ "email": "helena@seurestaurante.com", "code": "482913" }` | `{ "challenge_token": "eyJ...", "expires_in": 600 }` |
| `POST /auth/password-reset/confirm` | `{ "challenge_token": "eyJ...", "new_password": "..." }` | `{ "email": "helena@seurestaurante.com" }` |

| Rota | Situação | Status | `code` | Na tela |
|------|----------|--------|--------|---------|
| `request` | Corpo inválido | 422 | `VALIDATION_ERROR` (`email`) | Abaixo de "E-mail" |
| `verify` | Código errado, vencido, esgotado ou sem código aberto | 422 | `RESET_CODE_INVALID` (`code`) | Abaixo de "Código": "Código inválido ou vencido. Peça um novo código." (mensagem da API); código apagado; foco nele |
| `verify` | Formato inválido | 422 | `VALIDATION_ERROR` (`code`) | Abaixo de "Código" |
| `confirm` | Etapa vencida, inválida ou já usada | 401 | `STEP_TOKEN_INVALID` | Volta ao passo 1, e-mail preenchido, aviso com a mensagem da API ("O prazo para criar a nova senha terminou. Peça um novo código.") |
| `confirm` | Senha nova igual à atual | 422 | `PASSWORD_REUSED` (`new_password`) | Abaixo de "Nova senha"; nova e confirmação apagadas |
| `confirm` | Política da senha | 422 | `VALIDATION_ERROR` (`new_password`) | Abaixo de "Nova senha" |
| Todas | Rede ou servidor | — | `NETWORK_ERROR`, `INTERNAL_ERROR`... | Alerta vermelho com a mensagem do `toApiError`; nada apagado; continua no mesmo passo |

---

## 5. Schemas — `schemas/password-reset.schema.ts`

```ts
// Password recovery by e-mail code (Auth 21): API responses and the forms of the three steps.
import { z } from 'zod'

import { RESET_CODE_LENGTH } from '../constants'
import { loginFormSchema } from './login.schema'
import { confirmPasswordSchema, newPasswordSchema, passwordsMatch } from './password.schema'

// --- API responses (Auth 19 §4) -----------------------------------------------------------

export const resetRequestedSchema = z.object({
  // The backend sends 900; anything absurd is outside the contract
  expires_in: z.number().int().positive().max(3600),
})

export const resetStepSchema = z.object({
  challenge_token: z.string().min(1).max(2048),
  expires_in: z.number().int().positive().max(3600),
})

export const resetDoneSchema = z.object({
  email: z.string().min(1),
})

// --- Forms ---------------------------------------------------------------------------------

/** Step 1. Same e-mail rule as the login: the backend decides the rest. */
export const resetEmailFormSchema = z.object({
  email: loginFormSchema.shape.email,
})

const CODE_SHAPE = new RegExp(`^\\d{${RESET_CODE_LENGTH}}$`)

/** Step 2. The input keeps digits only (§8.3); the regex guards the rest. */
export const resetCodeFormSchema = z.object({
  code: z
    .string()
    .min(1, { message: 'Informe o código.', abort: true })
    .regex(CODE_SHAPE, `O código tem ${RESET_CODE_LENGTH} números.`),
})

/** Step 3. Same rule and confirmation as the other new-password forms (Auth 20 §5.1). */
export const resetPasswordFormSchema = z
  .object({
    newPassword: newPasswordSchema,
    confirmPassword: confirmPasswordSchema,
  })
  .refine(...passwordsMatch)

export type ResetEmailFormValues = z.infer<typeof resetEmailFormSchema>
export type ResetCodeFormValues = z.infer<typeof resetCodeFormSchema>
export type ResetPasswordFormValues = z.infer<typeof resetPasswordFormSchema>
```

`types.ts`:

```ts
export type ResetRequested = z.infer<typeof resetRequestedSchema>
export type ResetStep = z.infer<typeof resetStepSchema>
export type ResetDone = z.infer<typeof resetDoneSchema>

export interface VerifyResetCodePayload {
  email: string
  code: string
}

export interface ConfirmPasswordResetPayload {
  challenge_token: string
  new_password: string
}
```

---

## 6. Rota, constantes, dados e login

### 6.1. Constantes — `constants.ts`

```ts
// --- Password recovery (Auth 21) ----------------------------------------------------------

/** Same length as the backend (Auth 19, PASSWORD_RESET_CODE_LENGTH). */
export const RESET_CODE_LENGTH = 6
/** "Reenviar código" stays disabled this long after each send (L7). */
export const RESET_RESEND_COOLDOWN_MS = 60_000
/** Same text as the backend's STEP_TOKEN_INVALID on /password-reset/confirm (Auth 19 §4.3). */
export const RESET_STEP_EXPIRED_MESSAGE = 'O prazo para criar a nova senha terminou. Peça um novo código.'
/** Login notice after a successful recovery (agreement, "Telas e estados"). */
export const RESET_DONE_NOTICE = 'Senha redefinida. Entre com a nova senha.'
```

`PASSWORD_HELP_URL` e o comentário dele saem (§6.7). O prazo do passo 3 reaproveita `CHALLENGE_SAFETY_MARGIN_MS` e `CHALLENGE_WARNING_MS` (Spec 15).

### 6.2. Rota — `route.ts`

```ts
{
  // Admin only, by e-mail code; members ask the admin (Auth 21). The three steps live in
  // memory: F5 starts over (agreement 4.1)
  path: '/recuperar-senha',
  name: 'recover-password',
  component: () => import('./views/PasswordResetView.vue'),
  meta: { guestOnly: true, title: 'Recuperar senha' },
},
```

Entra depois de `change-password`. Com sessão aberta, o guard leva ao Painel (`guestOnly`). Título da aba "Recuperar senha · RistoApp".

### 6.3. Redirecionamento — `schemas/redirect.schema.ts`

`FALLBACK_PATHS` ganha `'/recuperar-senha'`: um `?redirect=/recuperar-senha` depois do login voltaria a uma tela de entrada.

### 6.4. Serviço — `service.ts`

```ts
const resetRequestedEnvelope = successEnvelope(resetRequestedSchema)
const resetStepEnvelope = successEnvelope(resetStepSchema)
const resetDoneEnvelope = successEnvelope(resetDoneSchema)

/** Always 200, whether or not the account exists (Auth 19 §4.1). */
async requestPasswordReset(email: string): Promise<ResetRequested> {
  const { data } = await http.post<unknown>('/auth/password-reset/request', { email }, AUTH)
  return resetRequestedEnvelope.parse(data).data
},

/** A valid code becomes a step token, kept only in memory (Auth 19 §4.2). */
async verifyPasswordReset(payload: VerifyResetCodePayload): Promise<ResetStep> {
  const { data } = await http.post<unknown>('/auth/password-reset/verify', payload, AUTH)
  return resetStepEnvelope.parse(data).data
},

/** New password. No session: the caller goes to the login (Auth 19 §4.3). */
async confirmPasswordReset(payload: ConfirmPasswordResetPayload): Promise<ResetDone> {
  const { data } = await http.post<unknown>('/auth/password-reset/confirm', payload, AUTH)
  return resetDoneEnvelope.parse(data).data
},
```

### 6.5. Link do login — `components/LoginForm.vue`

O `#action` de "Senha" deixa de depender de variável de ambiente:

```vue
<template #action>
  <BaseLink :to="{ name: 'recover-password' }" size="sm">Esqueci minha senha</BaseLink>
</template>
```

O import de `PASSWORD_HELP_URL` sai.

### 6.6. Aviso de sucesso no login — `schemas/login.schema.ts` e `LoginForm.vue`

O aviso que chega pelo histórico hoje é sempre um fim de etapa (`tone="neutral"` com o ícone `Clock`, Spec 15 rev. 1). "Senha redefinida" é uma boa notícia e não combina com o relógio. O estado do histórico ganha um campo opcional `noticeTone`:

```ts
export const loginPrefillSchema = z.object({
  email: z.string().trim().max(255).regex(EMAIL_SHAPE).optional().catch(undefined),
  notice: z.string().trim().min(1).max(300).optional().catch(undefined),
  // Absent or unknown: the end-of-step look (Spec 15)
  noticeTone: z.enum(['neutral', 'success']).optional().catch(undefined),
})

export interface LoginPrefill {
  email: string | null
  notice: string | null
  noticeTone: 'neutral' | 'success'
}
```

`readLoginPrefill` devolve `noticeTone: parsed.data.noticeTone ?? 'neutral'` (e `'neutral'` quando o parse falha). No `LoginForm`:

```vue
<BaseAlert
  v-if="notice"
  data-part="notice"
  :tone="noticeTone"
  :icon="noticeTone === 'neutral' ? Clock : undefined"
  live
>{{ notice }}</BaseAlert>
```

Com `success`, o `BaseAlert` usa o ícone padrão do tom (`CircleCheck`, UI-01). O `history.replaceState` que apaga o `notice` apaga também o `noticeTone`. Quem já manda só `{ email, notice }` (Spec 15) continua igual.

### 6.7. `VITE_PASSWORD_HELP_URL` sai

- `constants.ts`: remove `PASSWORD_HELP_URL`.
- `env.d.ts`: remove `readonly VITE_PASSWORD_HELP_URL?: string`.
- `frontend/.env.example`: remove a linha e ajusta o comentário para "Optional. Without it the support footer disappears."
- Vercel: a variável, se existir lá, fica sem efeito; o usuário pode apagá-la (nada quebra se ficar).

---

## 7. Composable — `composables/usePasswordReset.ts`

Estado em memória, só deste composable (D1):

```ts
export type ResetStepName = 'email' | 'code' | 'password'

/** What a step form shows after a failed submit; the form only displays it. */
export interface ResetFeedback<F extends string> {
  alert: string | null
  fields: Partial<Record<F, string>>
  focus: F | null
  /** Fields to erase. */
  clear: F[]
}

interface ResetChallenge {
  token: string
  /** Date.now() + expires_in, like the first-access step (Spec 15 D2). */
  expiresAt: number
}
```

Retorno:

| Item | Tipo | O quê |
|------|------|-------|
| `step` | `Ref<ResetStepName>` | Começa em `'email'` |
| `email` | `Ref<string>` | E-mail confirmado no passo 1, já sem espaços |
| `codeMinutes` | `Ref<number>` | `Math.round(expires_in / 60)` da última resposta do `request` (15) |
| `notice` | `Ref<string \| null>` | Aviso do passo 1 quando a etapa termina (passo 3 vencido ou `STEP_TOKEN_INVALID`) |
| `resent` | `Ref<boolean>` | Reenvio feito, até a próxima ação |
| `resendIn` | `Ref<number>` | Segundos até "Reenviar código" liberar (0 = liberado) |
| `expiresSoon` | `Ref<boolean>` | Menos de 1 minuto no passo 3 |
| `isPending` | `ComputedRef<boolean>` | Algum pedido em andamento |
| `requestCode(values)` | `Promise<ResetFeedback<'email'> \| null>` | Passo 1 |
| `resendCode()` | `Promise<string \| null>` | Passo 2; devolve a mensagem de erro, ou `null` |
| `verifyCode(values)` | `Promise<ResetFeedback<'code'> \| null>` | Passo 2 |
| `confirm(values)` | `Promise<ResetFeedback<'newPassword' \| 'confirmPassword'> \| null>` | Passo 3 |
| `useAnotherEmail()` | `void` | Passo 2 → passo 1, e-mail mantido no campo |
| `restart()` | `void` | Passo 3 → passo 1 ("Voltar"), e-mail mantido |

Pedidos: uma mutação só, `useMutation({ mutationFn: (run: () => Promise<void>) => run(), gcTime: 0 })` com `reset()` no `finally`, como `useMyPin` (Operational 07): senha e código nunca ficam no cache do vue-query.

### 7.1. Passo 1 — `requestCode`

1. `requestPasswordReset(values.email)` (o schema já tirou os espaços).
2. Sucesso: `email = values.email`, `codeMinutes`, `notice = null`, `resent = false`, inicia a espera do reenvio (§7.5), `step = 'code'`. Devolve `null`.
3. Erro: `VALIDATION_ERROR` com `email` → `fields.email`, `focus: 'email'`; outro → `alert`. `clear: []`.

### 7.2. Passo 2 — `resendCode` e `useAnotherEmail`

- `resendCode()`: ignora a chamada se `resendIn > 0` ou se há pedido em andamento. Chama `requestPasswordReset(email)`. Sucesso: `resent = true`, `codeMinutes` atualizado, reinicia a espera. Erro: devolve `apiError.message` e a espera não reinicia.
- `useAnotherEmail()`: para a espera, `resent = false`, `step = 'email'`. O campo do passo 1 abre com o e-mail anterior, para corrigir um erro de digitação.

### 7.3. Passo 2 — `verifyCode`

1. `resent = false`. `verifyPasswordReset({ email, code: values.code })`.
2. Sucesso: guarda `{ token, expiresAt: Date.now() + expires_in * 1000 }`, para a espera do reenvio, agenda o prazo (§7.6), `step = 'password'`. Devolve `null`.
3. `RESET_CODE_INVALID` → `fields.code` = mensagem da API, `focus: 'code'`, `clear: ['code']`.
4. `VALIDATION_ERROR` com `code` → `fields.code`, `focus: 'code'`, `clear: []`. Outro → `alert`.

### 7.4. Passo 3 — `confirm`

1. Sem desafio, ou `Date.now() >= expiresAt - CHALLENGE_SAFETY_MARGIN_MS` (um timer de aba em segundo plano pode atrasar): `endStep(RESET_STEP_EXPIRED_MESSAGE)` e devolve `null`, sem pedido.
2. `confirmPasswordReset({ challenge_token, new_password: values.newPassword })`.
3. Sucesso: limpa timers e desafio; `router.replace({ name: 'login', state: { email: data.email, notice: RESET_DONE_NOTICE, noticeTone: 'success' } })`. Devolve `null`.
4. `STEP_TOKEN_INVALID` → `endStep(apiError.message)`, devolve `null`.
5. `PASSWORD_REUSED` → `fields.newPassword`, `focus: 'newPassword'`, `clear: ['newPassword', 'confirmPassword']`.
6. `VALIDATION_ERROR` com `new_password` → `fields.newPassword`, `clear: []`. Outro → `alert`, nada apagado, desafio mantido.

`endStep(notice)`: limpa timers e desafio, `expiresSoon = false`, `notice = notice`, `step = 'email'` (e-mail mantido). `restart()` é `endStep(null)`.

### 7.5. Espera do reenvio (60 s)

`resendAvailableAt = Date.now() + RESET_RESEND_COOLDOWN_MS`; um `useIntervalFn` do `@vueuse/core` (já instalado) de 1 s atualiza `resendIn = Math.max(0, Math.ceil((resendAvailableAt - Date.now()) / 1000))` e se pausa ao chegar a 0. A conta usa o relógio, não o número de ticks: aba em segundo plano não atrasa a liberação.

### 7.6. Prazo do passo 3 (10 min)

Igual à Spec 15 §8.4, com o desafio do composable: aviso em `expiresAt - CHALLENGE_WARNING_MS` (`expiresSoon = true`), fim em `expiresAt - CHALLENGE_SAFETY_MARGIN_MS` → `endStep(RESET_STEP_EXPIRED_MESSAGE)`, salvo envio em andamento (o backend decide). Reagenda no `visibilitychange` quando a aba volta. `onScopeDispose` limpa os timers e o intervalo.

---

## 8. Componentes

Os três formulários seguem o `ChangePasswordForm` (Spec 15 §8.3): `useForm` com `onChange` + `onSubmit` no schema, erro do servidor exibido até o campo ser editado (`fieldError`/`onFieldInput`), foco no primeiro inválido, alerta `danger` `live` com `feedback.alert`, foco no primeiro campo ao montar (a tela só tem o formulário, como o login). Cada um fica num `BaseCard size="md"` sem cabeçalho. Recebem `isPending` e a função do passo como prop; emitem os botões secundários.

### 8.1. Passo 1 — `PasswordResetEmailForm.vue`

Props: `initialEmail: string`, `notice: string | null`, `isPending`, `submit`. Emite `back`.

- `notice`: `BaseAlert tone="neutral" :icon="Clock" live` no topo.
- "E-mail": `BaseInput type="email" name="email" inputmode="email" autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="nome@exemplo.com"` com `:leading-icon="Mail"`, os mesmos atributos do login, valor inicial `initialEmail`.
- `BaseAlert tone="neutral"` (sem `live`): "Funcionário? Peça ao administrador uma nova senha provisória."
- Botão `type="submit"` "Enviar código" (`ArrowRight`, `lg`, `block`, `:loading`).
- `BaseButton variant="ghost" block` "Voltar ao login" → `back`.

### 8.2. Passo 2 — `PasswordResetCodeForm.vue`

Props: `resent: boolean`, `resendIn: number`, `isPending`, `submit`, `resend: () => Promise<string | null>`. Emite `use-another-email`.

- `resent`: `BaseAlert tone="success" live` "Se o e-mail for de um administrador, enviamos um novo código. Use o mais recente."
- "Código": `BaseInput name="code" inputmode="numeric" autocomplete="one-time-code" :maxlength="RESET_CODE_LENGTH"`, dica "Não chegou? Confira a caixa de spam." (acordo 4.3).
- Só dígitos: o `update:modelValue` grava `value.replace(/\D/g, '').slice(0, RESET_CODE_LENGTH)`. Colar "482 913" vira "482913".
- Botão `type="submit"` "Continuar" (`ArrowRight`, `lg`, `block`).
- `BaseButton variant="secondary" block` "Reenviar código", desabilitado com `resendIn > 0` ou `isPending`; com espera, o texto é "Reenviar código em {resendIn} s". O erro devolvido por `resend()` aparece no alerta `danger` do formulário.
- `BaseButton variant="ghost" block` "Usar outro e-mail" → `use-another-email`.

### 8.3. Passo 3 — `PasswordResetPasswordForm.vue`

Props: `email: string`, `expiresSoon: boolean`, `isPending`, `submit`. Emite `back`.

- `expiresSoon`: `BaseAlert tone="neutral" :icon="Clock" live` "O prazo para criar a nova senha termina em menos de 1 minuto."
- Campo oculto `type="email" name="username" autocomplete="username"` com o e-mail (Spec 15 D5).
- "Nova senha" (`autocomplete="new-password"`, dica `Mínimo de ${PASSWORD_MIN} caracteres`, `PasswordStrengthMeter` com `[parte local do e-mail]`) e "Confirme a nova senha" (`autocomplete="new-password"`).
- Botão `type="submit"` "Salvar nova senha" (`lg`, `block`).
- `BaseButton variant="ghost" block` "Voltar" → `back` (volta ao passo 1: o código já foi usado no `verify`, voltar ao passo 2 não serviria).

### 8.4. Tela — `views/PasswordResetView.vue`

`AuthSplitLayout` com `AuthBrandPanel :stats="LOGIN_STATS"`, `BrandLogo size="lg"`, título e texto por passo, o formulário do passo (`v-if`, um de cada vez) e o rodapé de suporte do `ChangePasswordView` ("Precisa de suporte operacional prioritário?" + "Fale com o suporte", só com `SUPPORT_URL`).

| Passo | `h1` | Texto abaixo |
|-------|------|--------------|
| `email` | "Recuperar senha" | "Informe o e-mail da sua conta. Se ele for de um administrador, enviaremos um código para você criar uma nova senha." |
| `code` | "Digite o código" | "Se **{email}** for de um administrador, enviamos um código de 6 números. Ele vale por {codeMinutes} minutos." |
| `password` | "Crie uma nova senha" | "Escolha a nova senha de **{email}**. Depois, entre com ela." |

"Voltar ao login" do passo 1 faz `router.push({ name: 'login' })`.

---

## 9. Ações e erros (resumo)

| Passo | Ação | Resultado |
|-------|------|-----------|
| 1 | E-mail vazio ou sem `@` | "Informe seu e-mail." / "Informe um e-mail válido."; nada é enviado |
| 1 | `200` (conta existindo ou não) | Passo 2 com o e-mail no texto; "Reenviar código em 60 s" |
| 1 | Rede | Alerta; continua no passo 1 |
| 2 | Código com menos de 6 números | "O código tem 6 números."; nada é enviado |
| 2 | `RESET_CODE_INVALID` | Erro abaixo de "Código"; código apagado; foco nele |
| 2 | "Reenviar código" liberado | Alerta de sucesso; espera de 60 s de novo |
| 2 | "Usar outro e-mail" | Passo 1 com o e-mail anterior no campo |
| 2 | `200` | Passo 3 |
| 3 | Confirmação diferente | "As senhas não conferem."; nada é enviado |
| 3 | `PASSWORD_REUSED` | Erro abaixo de "Nova senha"; senhas apagadas |
| 3 | Prazo vencido (tela aberta, ou `STEP_TOKEN_INVALID`) | Passo 1, e-mail no campo, aviso "O prazo para criar a nova senha terminou. Peça um novo código." |
| 3 | `200` | Login com o e-mail preenchido e o aviso de sucesso "Senha redefinida. Entre com a nova senha." |
| Qualquer | F5 | Passo 1 vazio (acordo 4.1) |

---

## 10. Decisões desta spec

Todas aprovadas pelo usuário em 2026-12-12, inclusive D4, D5, D6 e D7.

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Token da etapa e passo atual só no composable, sem store | Uma tela só usa; F5 volta ao passo 1 (acordo 4.1); nada em `storage`, URL ou `history.state` |
| D2 | Uma mutação genérica com `gcTime: 0` + `reset()` | Senha e código fora do cache do vue-query (padrão do `useMyPin`) |
| D3 | Espera do reenvio contada pelo relógio, intervalo de 1 s | O número na tela fica certo mesmo com a aba em segundo plano |
| D4 | "Voltar" do passo 3 vai ao passo 1 | O código já foi conferido no `verify` (`verified_at`, Auth 19): um segundo `verify` com ele falha |
| D5 | Aviso do login com `noticeTone` no estado do histórico | Sucesso com o tom de sucesso, sem mudar quem já manda só `notice` |
| D6 | Sem envio automático ao completar 6 dígitos | Um envio por ação do usuário evita gastar tentativas (5 por código) com um código colado pela metade |
| D7 | O `redirect` do login não atravessa a recuperação | Fluxo raro; o Painel depois de redefinir é aceitável e evita levar a query por três passos |
| D8 | Formulário do passo 1 abre com o e-mail anterior | "Usar outro e-mail" e "Voltar" servem para corrigir um erro de digitação |

---

## 11. Ajustes em outras specs

Notas de revisão a acrescentar quando esta spec for implementada:

- **Spec 10** — "> **Revisão (data) — Auth 21:** "Esqueci minha senha" leva sempre a `/recuperar-senha`; `VITE_PASSWORD_HELP_URL` e `PASSWORD_HELP_URL` saem (Revisão 1, item 2, superada). O aviso do histórico aceita `noticeTone` (`neutral` ou `success`)."
- **Spec 15** — "> **Revisão (data) — Auth 21:** `readLoginPrefill` devolve também `noticeTone` (padrão `neutral`, o visual desta spec); `/recuperar-senha` entra no `FALLBACK_PATHS`."
- **Spec 12** — "> **Revisão (data) — Auth 21:** nova rota `recover-password` (`/recuperar-senha`, `guestOnly`)."

---

## 12. Critérios de aceite

- [x] "Esqueci minha senha" aparece sempre no login e leva a `/recuperar-senha`.
- [x] Com sessão aberta, `/recuperar-senha` leva ao Painel.
- [x] Passo 1 com e-mail de admin, de membro e inexistente: mesma tela do passo 2 nos três casos. _(O frontend vai ao passo 2 em qualquer `200` (caso 14); a resposta igual do backend é da Auth 19. Conferência com o backend real no navegador, no fim da série.)_
- [x] Fluxo completo com o backend `console`: o código aparece no log do backend, o passo 2 aceita, o passo 3 salva, o login abre com o e-mail preenchido e o aviso de sucesso; entrar com a senha nova funciona (skill `verify`). _(Verificado no navegador em 2026-12-12, local, backend `console`: "fluxo completo da recuperação" no `CHANGELOG.md`.)_
- [ ] Depois da recuperação, outra sessão aberta da mesma conta cai no próximo refresh (skill `verify`). _(Não verificado no navegador pelo registro: o `CHANGELOG.md` de 2026-12-12 cita "sessão mantida e outras derrubadas" só junto da troca da própria senha. No backend, as sessões apagadas ao concluir são o caso 21 da Auth 19, Revisão 2.)_
- [x] Código errado: erro abaixo de "Código", campo apagado; no quinto erro, até o código certo é recusado. _(A tela: casos 21 e 38. O quinto erro e a recusa do código certo são do backend, caso 11 da Auth 19.)_
- [x] "Reenviar código" fica desabilitado por 60 s, com a contagem, e libera depois.
- [x] "Usar outro e-mail" volta ao passo 1 com o e-mail no campo.
- [ ] O campo do código abre o teclado numérico no celular e aceita colar com espaço (conferência manual). _(Não verificado: o teclado numérico pede um celular real, pendente no `SUMMARY.md`. Colar com espaço: teste do evento `paste` no caso 35, Revisão 2.)_
- [x] Passo 3 com a tela aberta: aviso 60 s antes do fim e, no fim, volta ao passo 1 com o aviso de prazo.
- [x] F5 em qualquer passo volta ao passo 1 vazio. _(Verificado no navegador em 2026-12-12, local: "F5" no `CHANGELOG.md`.)_
- [x] O token da etapa não aparece em `localStorage`, `sessionStorage`, URL nem `history.state`.
- [x] Um `401 STEP_TOKEN_INVALID` não dispara `/auth/refresh`.
- [x] O aviso de fim de etapa da Spec 15 continua com o tom neutro e o relógio.
- [x] `VITE_PASSWORD_HELP_URL` não aparece mais em `frontend/` (`grep`).

## 13. Casos de teste

Com `vitest` e `@vue/test-utils`, o `authService` substituído por mock, router de teste com `createMemoryHistory` e `vi.useFakeTimers()` nos casos de prazo e de espera.

### Schemas — `schemas/password-reset.schema.test.ts` e `login.schema.test.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | `resetRequestedSchema` com `expires_in = 900` | Aceito |
| 02 | `resetStepSchema` sem `challenge_token`, ou com `expires_in = 86400` | Recusado |
| 03 | `resetEmailFormSchema` com `' helena@seurestaurante.com '` | Aceito, sem os espaços |
| 04 | `resetEmailFormSchema` vazio | Só "Informe seu e-mail." |
| 05 | `resetCodeFormSchema` com `'482913'` | Aceito |
| 06 | Código vazio | Só "Informe o código." |
| 07 | Código `'48291'` ou `'48291a'` | "O código tem 6 números." |
| 08 | `resetPasswordFormSchema` com confirmação diferente | "As senhas não conferem." |
| 09 | `readLoginPrefill({ email, notice, noticeTone: 'success' })` | `noticeTone: 'success'` |
| 10 | `readLoginPrefill({ email, notice })` e com `noticeTone: 'x'` | `noticeTone: 'neutral'`, `notice` mantido |
| 11 | `parseRedirect('/recuperar-senha')` | `null` |

### Serviço — `service.test.ts` (complemento)

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 12 | As três funções | Rotas e corpos da §4, todas com `skipAuthRefresh: true`; respostas validadas pelo schema |
| 13 | `verifyPasswordReset` com resposta fora do contrato | Rejeita (erro do zod) |

### `usePasswordReset` — `composables/usePasswordReset.test.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 14 | `requestCode` com `200` | `step = 'code'`, `email` guardado, `codeMinutes = 15`, `resendIn = 60`; devolve `null` |
| 15 | `requestCode` com erro de rede | `alert`; `step = 'email'` |
| 16 | Avançar 30 s | `resendIn = 30`; `resendCode()` não chama a API |
| 17 | Avançar 60 s e `resendCode()` com `200` | API chamada com o mesmo e-mail; `resent = true`; `resendIn = 60` |
| 18 | `resendCode()` com erro | Devolve a mensagem; `resendIn` continua 0 |
| 19 | `useAnotherEmail()` | `step = 'email'`, `email` mantido, `resent = false` |
| 20 | `verifyCode` com `200` | Payload `{ email, code }`; `step = 'password'` |
| 21 | `verifyCode` com `RESET_CODE_INVALID` | `fields.code`, `clear: ['code']`, `focus: 'code'`; `step = 'code'` |
| 22 | `confirm` com `200` | Payload com o token; `router.replace` para `login` com `state = { email, notice: RESET_DONE_NOTICE, noticeTone: 'success' }` |
| 23 | `confirm` com `STEP_TOKEN_INVALID` | `step = 'email'`, `notice` = mensagem da API, `email` mantido; devolve `null` |
| 24 | `confirm` com `PASSWORD_REUSED` | `fields.newPassword`, `clear: ['newPassword', 'confirmPassword']`; `step = 'password'` |
| 25 | `confirm` com erro de rede | `alert`; desafio mantido; `step = 'password'` |
| 26 | `confirm` com o desafio a 4 s do fim | Nenhuma chamada à API; passo 1 com `RESET_STEP_EXPIRED_MESSAGE` |
| 27 | Avançar até 60 s antes do fim do passo 3 | `expiresSoon = true` |
| 28 | Avançar até o fim | Passo 1 com `RESET_STEP_EXPIRED_MESSAGE` |
| 29 | Fim do prazo com envio em andamento | Continua no passo 3 até a resposta |
| 30 | `restart()` no passo 3 | Passo 1, `notice = null`, timers cancelados (avançar o relógio não muda nada) |
| 31 | Composable desmontado | Timers e intervalo cancelados |
| 32 | Depois de qualquer pedido | Nenhuma mutação no cache do vue-query |

### Componentes

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 33 | `PasswordResetEmailForm` | Foco em "E-mail"; texto "Funcionário? Peça ao administrador uma nova senha provisória."; `initialEmail` no campo; `notice` num alerta `role="status"` |
| 34 | `PasswordResetCodeForm`, atributos | `inputmode="numeric"`, `autocomplete="one-time-code"`, `maxlength="6"` no `<input>` |
| 35 | Digitar ou colar `'48 29a13'` | Valor `'482913'` |
| 36 | `resendIn = 42` | "Reenviar código em 42 s", botão desabilitado |
| 37 | `resendIn = 0`, clique | `resend` chamado; erro devolvido aparece no alerta |
| 38 | Erro `RESET_CODE_INVALID` e depois editar o campo | Erro aparece, código apagado; some ao editar |
| 39 | `PasswordResetPasswordForm` | Campo oculto `username` com o e-mail; dois `new-password`; medidor; aviso com `expiresSoon` |
| 40 | `LoginForm` | Link "Esqueci minha senha" para `/recuperar-senha`, sem variável de ambiente (substitui o caso 33 da Spec 10, "hides 'Esqueci minha senha' without a support URL") |
| 41 | `LoginForm` com `notice` e `noticeTone: 'success'` no histórico | Alerta de sucesso com o texto; `notice` e `noticeTone` apagados do histórico |
| 42 | `LoginForm` com só `notice` | Tom neutro com o ícone de relógio (caso 46 da Spec 15 passando sem edição) |

### Rota e tela — `views/PasswordResetView.test.ts` e `route.test.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 43 | `/recuperar-senha` sem sessão | Permitido; título "Recuperar senha · RistoApp"; `h1` "Recuperar senha" |
| 44 | `/recuperar-senha` com sessão | Painel |
| 45 | Tela no passo 2 | `h1` "Digite o código" e o e-mail no texto |
| 46 | "Voltar ao login" no passo 1 | Navega para `login` |

Testes existentes que mudam: `LoginForm.test.ts` (o router de teste ganha a rota `recover-password`; o caso 33 da Spec 10 vira o caso 40 desta spec).
