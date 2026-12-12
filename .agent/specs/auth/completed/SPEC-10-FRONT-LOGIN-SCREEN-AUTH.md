# Spec 10 — Tela de Login

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 3; um critério aguarda conferência manual |
| Camada       | Frontend (Vue 3 + TypeScript)                             |
| Dependências | Spec 05 (API de login), Spec 09 (sessão), UI-01 (componentes) |
| Bloqueia     | Spec 12 (rotas e guardas)                                 |
| Referência   | `.agent/docs/auth/figma/Login Administrativo (Light).svg` |

> **Revisão 6 (2026-12-12) — Auth 21:** "Esqueci minha senha" leva sempre a `/recuperar-senha`; `VITE_PASSWORD_HELP_URL` e `PASSWORD_HELP_URL` saem (a Revisão 1, item 2, fica superada) e o caso 33 passa a ser o caso 40 da [Auth 21](./SPEC-21-FRONT-PASSWORD-RESET-AUTH.md). O aviso do histórico aceita `noticeTone` (`neutral` ou `success`).

> **Revisão 5 (2026-12-12) — recuperação de senha ([Auth 19](./SPEC-19-PASSWORD-RESET-AUTH.md)):** o backend da recuperação por código (só admins) existe. O link "Esqueci minha senha" continua levando ao suporte até a [Auth 21](./SPEC-21-FRONT-PASSWORD-RESET-AUTH.md), que o troca por `/recuperar-senha` e retira o `VITE_PASSWORD_HELP_URL`.

> **Revisão 4 (2026-10-01) — etapa de troca de senha ([Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md)):** `useLogin` leva à rota `change-password` quando `next_step = "change_password"`; `toFeedback` trata `TEMPORARY_PASSWORD_EXPIRED`; `readLoginPrefill` passa a devolver `{ email, notice }`, e o `notice` é exibido como alerta e lido uma vez; `/nova-senha` entra no `FALLBACK_PATHS`.

> **Revisão 3 (2026-09-25) — validação do formulário (bug encontrado no teste de ponta a ponta da Spec 12, correção aprovada pelo usuário):** com `validators: { onBlur, onSubmit }` no nível do formulário, sair de um campo valida o formulário inteiro e grava erro em **todos** os campos (ex.: "Informe sua senha." enquanto a senha ainda está vazia). O erro não sai quando o campo é corrigido, só quando ele perde o foco de novo, e o TanStack Form bloqueia o envio (`canSubmit`) enquanto houver erro. No fluxo mais comum (e-mail, Tab, senha, Enter), o login não enviava. **Agora:** `validators: { onChange, onSubmit }` (os erros estão sempre atualizados) e a mensagem só aparece depois que o campo perdeu o foco (`isBlurred`) ou houve tentativa de envio. O comportamento visto pelo usuário é o descrito abaixo; muda só o mecanismo. Os testes de componente passaram a simular o preenchimento real (com `blur`), que é o que revelou o problema.
>
> **Revisão 2 (2026-09-24) — fidelidade e textos:** (1) **Textos** que a spec não trazia, transcritos do Figma e aprovados pelo usuário: citação, texto de apoio e rodapé de suporte (em `constants.ts`). (2) **Foto:** servida por `<picture>` com `<source media="(min-width: 1024px)">`; o `loading="lazy"` dentro de `display:none` ainda baixava a foto no Chrome (conferido pela Performance API). (3) **Medidas do Figma** (comparação numérica em 1280×1024): subtítulo da página em 16 px, título do cartão em 18 px semibold, subtítulo do cartão em 14 px, rodapé de suporte em 12 px; o checkbox recebe margens negativas para voltar ao espaçamento do Figma sem reduzir a área de toque de 44 px; estrela do selo preenchida. (4) Ajustes nos componentes base aprovados pelo usuário (UI-01, Revisão 5): padding do `BaseCard` md, divisória do cabeçalho em `slate-100`, `BaseBadge` com `size` (`sm`/`md`) e selo neutro sem borda. As diferenças restantes (cartão 6 px mais baixo, checkbox e botão 4 px acima) vêm dos campos de 44 px (UI-01 D1).
>
> **Revisão 1 (2026-09-24) — decisões do usuário na implementação:** (1) **Foto do painel:** o usuário forneceu o original (`shared/assets/brand/login-panel.svg`, um SVG de 18 MB com um PNG de 3948×2151 dentro). O `login-panel.webp` foi gerado a partir dele: recorte da faixa central que o Figma mostra no painel (*cover*, 33%–67% da largura), em 1280×2048, WebP qualidade 0,8 (96 KB). O original não é importado pelo código. A licença de uso continua pendente (§7). (2) **"Esqueci minha senha":** nova variável opcional `VITE_PASSWORD_HELP_URL`, com o link completo já com a mensagem pronta. Sem ela, usa o `VITE_SUPPORT_URL`; sem as duas, o link some. (3) **Storybook:** o router do `.storybook/preview.ts` ganha rotas vazias com os nomes `login`, `register` e `home`, para as stories da tela renderizarem os links. Além disso: o preenchimento do e-mail pelo estado do histórico (Spec 12 §9.2, citado no §4.1.1) é implementado nesta spec; as mensagens do `redirectSchema` (nunca exibidas) passam para inglês (`AGENT.md` §7); os campos recebem `name="email"` e `name="password"`, usados para levar o foco ao campo com erro; a interface `BrandStat` fica em `types.ts` (e não no `AuthBrandPanel.vue`), porque o `constants.ts` a usa e não pode importar de um componente (regra de frontend §3).

---

## 1. Objetivo

Implementar a tela de login do Figma: formulário com e-mail, senha e "Lembrar de mim", validação com zod, envio pelo `authService` (Spec 09), tratamento de todos os erros da API (Spec 05) e redirecionamento ao entrar.

## 2. Escopo

**Dentro do escopo**
- Schema zod do formulário de login.
- Schema zod do parâmetro `redirect` da URL (reaproveitado pela Spec 12).
- Composable `useLogin`.
- Componentes `LoginForm` e `AuthBrandPanel`.
- Layout `AuthSplitLayout`.
- `LoginView`.
- Destino dos links "Esqueci minha senha", "Cadastre seu restaurante" e "Fale com o suporte".

**Fora do escopo**
- Definição das rotas, guardas e restauração da sessão no F5 (Spec 12). Esta spec supõe que existem as rotas com nome `login`, `register` e `home`.
- Tela de cadastro (Spec 11).
- Recuperação de senha (pós-MVP).
- Testes ponta a ponta no navegador (ver seção 11).

---

## 3. Estrutura de arquivos

Regra do projeto: camada com um arquivo vira arquivo; com mais de um, vira pasta. As pastas abaixo já nascem com mais de um arquivo ou recebem o segundo na Spec 11.

```
frontend/src/
├── env.d.ts                               # ALTERAR — VITE_SUPPORT_URL, VITE_PASSWORD_HELP_URL (Revisão 1)
├── shared/
│   ├── assets/
│   │   └── login-panel.webp               # CRIAR — foto do painel, exportada do Figma
│   └── layout/                            # pasta: AuthSplitLayout (aqui) + PublicLayout (Spec 11)
│       └── AuthSplitLayout.vue            # CRIAR
└── features/
    └── auth/
        ├── components/                    # pasta
        │   ├── AuthBrandPanel.vue         # CRIAR
        │   └── LoginForm.vue              # CRIAR
        ├── composables/                   # pasta: useLogin (aqui) + useRegister (Spec 11)
        │   └── useLogin.ts                # CRIAR
        ├── schemas/                       # pasta (Spec 09)
        │   ├── session.schema.ts          # existente
        │   ├── login.schema.ts            # CRIAR
        │   └── redirect.schema.ts         # CRIAR
        ├── constants.ts                   # CRIAR — links de suporte e textos de marketing
        └── views/                         # pasta: LoginView (aqui) + RegisterView (Spec 11)
            └── LoginView.vue              # CRIAR
```

**Responsabilidade de cada camada nesta tela:**

| Arquivo | Faz | Não faz |
|---------|-----|---------|
| `LoginView.vue` | Monta o layout, o painel e o formulário | Lógica de formulário ou de API |
| `LoginForm.vue` | Campos, validação, exibição de erros, foco | Chamar API, navegar |
| `useLogin.ts` | Chama o serviço, grava a sessão, navega, traduz erros da API | Renderizar |
| `login.schema.ts` | Regras de validação do formulário | — |
| `AuthBrandPanel.vue` | Painel escuro com foto, citação e estatísticas | — |
| `AuthSplitLayout.vue` | Duas colunas no desktop, uma no celular | Conteúdo |

---

## 4. Schemas

### 4.1. Formulário — `schemas/login.schema.ts`

```ts
import { z } from 'zod'

export const loginFormSchema = z.object({
  email: z
    .string()
    .trim()
    .min(1, 'Informe seu e-mail.')
    .regex(/^[^\s@]+@[^\s@]+$/, 'Informe um e-mail válido.'),
  password: z
    .string()
    .min(1, 'Informe sua senha.')
    .max(128, 'A senha pode ter no máximo 128 caracteres.'),
  rememberMe: z.boolean(),
})

export type LoginFormValues = z.infer<typeof loginFormSchema>

export const loginFormDefaults: LoginFormValues = {
  email: '',
  password: '',
  rememberMe: false,
}
```

**Por que validar pouco:** o login só compara credenciais. Regras de criação (mínimo de 8 caracteres, formato estrito de e-mail) ficam no cadastro, pelos motivos da Spec 05 (seção 5):
- **E-mail:** só confere que tem `@` com algo antes e depois. O `z.email()` recusaria e-mails que o backend aceita no cadastro, e o usuário não conseguiria entrar.
- **Senha:** só confere que não está vazia e o limite de 128, igual ao backend. Aplicar o mínimo de 8 aqui travaria contas antigas se a política mudar.

Os nomes dos campos do formulário seguem o padrão do TypeScript (`rememberMe`). A conversão para o formato da API (`remember_me`) acontece no `useLogin`.

### 4.1.1. E-mail preenchido vindo do cadastro

Quando o cadastro detecta um e-mail já existente, ele leva o usuário ao login com o e-mail preenchido, pelo **estado do histórico** (não pela URL). O `login.schema.ts` ganha o `loginPrefillSchema` e a função `readLoginPrefill`, e o `LoginForm` usa o valor como padrão do campo de e-mail, focando a senha. Detalhes na Spec 12, seção 9.2.

### 4.2. Parâmetro de URL — `schemas/redirect.schema.ts`

Quando a sessão cai, o usuário vai para `/login?redirect=/estoque/insumos` (Spec 09, seção 8) e deve voltar para lá depois de entrar. Como o valor vem da URL, qualquer pessoa pode montar um link com outro destino. Sem validação, isso permite um **redirecionamento aberto**: um link legítimo do RistoApp que, depois do login, leva a um site falso.

```ts
import { z } from 'zod'

const FALLBACK_PATHS = ['/login', '/cadastro']

export const redirectSchema = z
  .string()
  .max(2048)
  .refine((value) => value.startsWith('/'), 'Destino deve ser um caminho interno.')
  .refine((value) => !value.startsWith('//') && !value.includes('\\'), 'Destino externo.')
  .refine((value) => !FALLBACK_PATHS.some((path) => value.startsWith(path)), 'Destino inválido.')

/** Devolve um caminho interno seguro, ou null. Aceita o formato bruto de route.query. */
export function parseRedirect(raw: unknown): string | null {
  const value = Array.isArray(raw) ? raw[0] : raw
  const parsed = redirectSchema.safeParse(value)
  return parsed.success ? parsed.data : null
}
```

| Valor de `redirect` | Resultado | Motivo |
|---------------------|-----------|--------|
| `/estoque/insumos?aba=2` | Aceito | Caminho interno |
| `https://site-falso.com` | Recusado | Não começa com `/` |
| `//site-falso.com` | Recusado | O navegador interpreta `//` como outro domínio |
| `/\site-falso.com` | Recusado | Alguns navegadores tratam `\` como `/` |
| `/login` | Recusado | Voltaria para a própria tela de login |
| Ausente ou vazio | `null` | Vai para a página inicial |

---

## 5. Composable — `composables/useLogin.ts`

```ts
import { useMutation } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { toApiError, type ApiError } from '@/shared/api/errors'

import type { LoginFormValues } from '../schemas/login.schema'
import { parseRedirect } from '../schemas/redirect.schema'
import { authService } from '../service'
import { useAuthStore } from '../store'
import type { LoginPayload } from '../types'

export interface LoginFeedback {
  /** Mensagem geral, exibida no BaseAlert acima dos campos. */
  alert: string | null
  /** Mensagens por campo, exibidas em cada BaseField. */
  fields: Partial<Record<keyof LoginFormValues, string>>
  /** Campo que deve receber o foco após o erro. */
  focus: keyof LoginFormValues | null
  /** A senha deve ser apagada do campo. */
  clearPassword: boolean
}

function toPayload(values: LoginFormValues): LoginPayload {
  return { email: values.email.trim(), password: values.password, remember_me: values.rememberMe }
}

function toFeedback(error: ApiError): LoginFeedback {
  switch (error.code) {
    case 'INVALID_CREDENTIALS':
      return { alert: error.message, fields: {}, focus: 'password', clearPassword: true }
    case 'ACCOUNT_DISABLED':
    case 'NO_ACTIVE_COMPANY':
      return { alert: error.message, fields: {}, focus: null, clearPassword: true }
    case 'VALIDATION_ERROR':
      return {
        alert: null,
        fields: { email: error.fields.email, password: error.fields.password },
        focus: error.fields.email ? 'email' : 'password',
        clearPassword: false,
      }
    default:
      return { alert: error.message, fields: {}, focus: null, clearPassword: false }
  }
}

export function useLogin() {
  const auth = useAuthStore()
  const router = useRouter()
  const route = useRoute()

  const mutation = useMutation({
    mutationFn: authService.login,
    gcTime: 0,
  })

  async function submit(values: LoginFormValues): Promise<LoginFeedback | null> {
    try {
      const response = await mutation.mutateAsync(toPayload(values))
      auth.setSession(response)
      await router.replace(parseRedirect(route.query.redirect) ?? { name: 'home' })
      return null
    } catch (error) {
      return toFeedback(toApiError(error))
    } finally {
      mutation.reset()
    }
  }

  return { submit, isPending: computed(() => mutation.isPending.value) }
}
```

**Decisões:**

| # | Decisão | Motivo |
|---|---------|--------|
| C1 | `gcTime: 0` e `mutation.reset()` ao final | O vue-query guarda as `variables` da mutation (o payload, **incluindo a senha**) no cache e as mostra nas DevTools. Com `gcTime: 0` e `reset()`, a senha não fica em memória depois do envio |
| C2 | O composable devolve um `LoginFeedback`, e não o erro bruto | A tradução "qual erro vai em qual lugar" fica num só ponto, testável sem montar componente. O `LoginForm` só exibe |
| C3 | Senha apagada após `INVALID_CREDENTIALS`, `ACCOUNT_DISABLED` e `NO_ACTIVE_COMPANY` | Evita reenviar a mesma senha errada e não deixa a senha no campo em um computador compartilhado. O e-mail é mantido, para o usuário corrigir só a senha |
| C4 | Erro de rede, `INVALID_RESPONSE` e `5xx` mantêm a senha | Não foi erro do usuário: ele só precisa clicar de novo |
| C5 | `router.replace`, e não `push` | O botão "Voltar" do navegador não deve levar de volta à tela de login depois de entrar |
| C6 | O e-mail é enviado só com `trim()` | O backend já converte para minúsculas (Spec 05). Converter também aqui não faz mal, mas não é necessário |

---

## 6. Formulário — `components/LoginForm.vue`

### 6.1. Integração com o TanStack Form

```ts
const props = defineProps<{
  isPending: boolean
  submit: (values: LoginFormValues) => Promise<LoginFeedback | null>
}>()

const alert = ref<string | null>(null)
const serverErrors = ref<LoginFeedback['fields']>({})

const form = useForm({
  defaultValues: loginFormDefaults,
  validators: { onChange: loginFormSchema, onSubmit: loginFormSchema }, // Revisão 3
  onSubmit: async ({ value }) => {
    alert.value = null
    serverErrors.value = {}
    passwordInput.value?.hide()

    const feedback = await props.submit(value)
    if (!feedback) return

    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    if (feedback.clearPassword) form.setFieldValue('password', '')
    if (feedback.focus) focusField(feedback.focus)
  },
  onSubmitInvalid: () => focusFirstInvalidField(),
})
```

- O TanStack Form aceita o schema zod 4 diretamente (padrão *Standard Schema*), sem adaptador.
- **Quando os erros aparecem:** a validação roda a cada mudança e no envio, mas a mensagem só é exibida depois que o campo perdeu o foco ou se já houve tentativa de envio (Revisão 3). Assim, a tela não abre cheia de erros, o erro não aparece enquanto o usuário digita pela primeira vez e some assim que o valor fica válido.
- **Erros do servidor por campo** (`serverErrors`) somem assim que o usuário edita aquele campo.
- As props do componente são tipadas só com TypeScript (política do zod, Spec 09).

### 6.2. Estrutura

```vue
<form novalidate aria-labelledby="login-title" @submit.prevent="form.handleSubmit()">
  <BaseCard size="md">
    <template #header>
      <div class="flex items-start justify-between">
        <div>
          <h2 id="login-title">Login Administrativo</h2>
          <p>Informe suas credenciais para continuar.</p>
        </div>
        <BaseBadge>Acesso Seguro</BaseBadge>
      </div>
    </template>

    <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

    <form.Field name="email" v-slot="{ field }">
      <BaseField label="E-mail" :error="fieldError(field, 'email')" required>
        <BaseInput
          ref="emailInput"
          :model-value="field.state.value"
          type="email"
          inputmode="email"
          autocomplete="username"
          autocapitalize="none"
          spellcheck="false"
          placeholder="nome@exemplo.com"
          :leading-icon="Mail"
          @update:model-value="onFieldInput(field, 'email', $event)"
          @blur="field.handleBlur"
        />
      </BaseField>
    </form.Field>

    <form.Field name="password" v-slot="{ field }">
      <BaseField label="Senha" :error="fieldError(field, 'password')" required>
        <template #action>
          <BaseLink v-if="SUPPORT_URL" :href="PASSWORD_HELP_URL" size="sm">
            Esqueci minha senha
          </BaseLink>
        </template>
        <BasePasswordInput
          ref="passwordInput"
          :model-value="field.state.value"
          autocomplete="current-password"
          @update:model-value="onFieldInput(field, 'password', $event)"
          @blur="field.handleBlur"
        />
      </BaseField>
    </form.Field>

    <form.Field name="rememberMe" v-slot="{ field }">
      <BaseCheckbox :model-value="field.state.value" @update:model-value="field.handleChange">
        Lembrar de mim neste dispositivo
      </BaseCheckbox>
    </form.Field>

    <BaseButton type="submit" size="lg" block :loading="isPending" :trailing-icon="ArrowRight">
      Entrar no sistema
    </BaseButton>

    <template #footer>
      <p>
        Ainda não tem uma conta?
        <BaseLink :to="{ name: 'register' }">Cadastre seu restaurante</BaseLink>
      </p>
    </template>
  </BaseCard>
</form>
```

**Detalhes que importam:**

| Atributo | Motivo |
|----------|--------|
| `novalidate` no `<form>` | Desliga os balões de erro nativos do navegador, que têm aparência e idioma diferentes das mensagens do sistema |
| `autocomplete="username"` no e-mail | É o valor que os gerenciadores de senha usam para associar o e-mail à senha salva. `"email"` também funciona, mas `"username"` é o recomendado quando o e-mail é o login |
| `autocomplete="current-password"` | Faz o navegador oferecer a senha salva, e não sugerir uma nova |
| `autocapitalize="none"` e `spellcheck="false"` | Evita que o teclado do celular ou tablet coloque a primeira letra do e-mail em maiúscula ou sublinhe o e-mail como erro de ortografia |
| `type="email"` + `inputmode="email"` | Teclado com `@` e `.com` no celular |
| Checkbox fora da validação de erro | "Lembrar de mim" não tem estado inválido |

### 6.3. Estados da tela

| Situação | O que o usuário vê | Foco |
|----------|--------------------|------|
| Campos vazios e clique em "Entrar" | Erro abaixo de cada campo vazio | Primeiro campo com erro |
| E-mail sem `@` ao sair do campo | "Informe um e-mail válido." | Permanece onde o usuário clicou |
| Enviando | Botão com spinner, largura fixa; cliques ignorados | Não muda |
| `401 INVALID_CREDENTIALS` | Alerta vermelho "E-mail ou senha incorretos."; senha apagada | Campo de senha |
| `403 ACCOUNT_DISABLED` | Alerta com a mensagem da API; senha apagada | Não muda (o alerta é anunciado) |
| `403 NO_ACTIVE_COMPANY` | Alerta com a mensagem da API; senha apagada | Não muda |
| Sem conexão | Alerta "Não foi possível conectar ao servidor. Verifique sua conexão."; senha mantida | Não muda |
| `5xx` ou resposta fora do contrato | Alerta com mensagem genérica; senha mantida | Não muda |
| Sucesso | Navega para o `redirect` validado ou para a página inicial | — |

O alerta usa `live` (`role="alert"`), então leitores de tela anunciam o erro mesmo quando o foco não se move.

---

## 7. Painel da marca — `components/AuthBrandPanel.vue`

Painel escuro à esquerda: logo, selo, citação, texto de apoio e estatísticas.

```ts
export interface BrandStat {
  value: string
  label: string
}

defineProps<{
  stats?: BrandStat[]
}>()
```

| Elemento | Implementação |
|----------|---------------|
| Fundo | Foto em `login-panel.webp` com `mix-blend-mode: luminosity` a 40%, sobre `slate-950`, com o degradê e os dois círculos desfocados do Figma. A foto é decorativa: `alt=""` |
| Logo | `BrandLogo variant="on-dark"` |
| Selo | `BaseBadge tone="inverse" uppercase :icon="Star"` — "Alto padrão de mercado" |
| Citação | `<blockquote>` em `font-display` (Playfair Display), branco |
| Texto de apoio | `text-slate-400` sobre `slate-950` (contraste 7,9:1) |
| Estatísticas | Lista `<dl>` com `<dt>`/`<dd>`, só renderizada se `stats` tiver itens |

**Foto do painel:**
- Exportar do Figma em **WebP, 1280 px de largura** (cobre o painel de 640 px em telas de alta densidade). Meta: menos de 150 KB.
- **Confirmar a licença de uso da foto** antes de publicar, se ela veio de um banco de imagens.
- Como o painel só aparece em telas largas (seção 8), a foto não é baixada no celular se for aplicada via CSS dentro de um `@media (min-width: 1024px)`, ou via `<img loading="lazy">` dentro de um elemento com `hidden lg:block`.

**Estatísticas ("+1.200 restaurantes ativos", "99.9% sincronização"):** ficam em `constants.ts` e **só são exibidas depois que o negócio confirmar que são verdadeiras**. Números inventados em página de login são publicidade enganosa pelo Código de Defesa do Consumidor. Até a confirmação, `LOGIN_STATS` é uma lista vazia e o bloco não aparece.

---

## 8. Layout — `shared/layout/AuthSplitLayout.vue`

```vue
<template>
  <div class="min-h-dvh lg:grid lg:grid-cols-2">
    <aside class="hidden lg:block"><slot name="aside" /></aside>
    <main class="flex min-h-dvh flex-col items-center justify-center bg-background px-4 py-10 sm:px-6">
      <slot />
    </main>
  </div>
</template>
```

| Largura | Comportamento |
|---------|---------------|
| A partir de 1024 px (`lg`) | Duas colunas, como no Figma |
| Abaixo de 1024 px | Só o formulário, com o `BrandLogo` padrão acima do título |

- O corte em 1024 px mantém as duas colunas em tablets na horizontal (iPad deitado) e mostra só o formulário em tablets na vertical e celulares.
- `min-h-dvh`, e não `min-h-screen`: no celular, `100vh` inclui a barra de endereço e empurra o botão para fora da tela.
- O layout está em `shared` porque não sabe nada de autenticação: recebe o painel e o conteúdo por slots. Pode servir a outras telas públicas no futuro.

---

## 9. Links da tela

| Link | Destino |
|------|---------|
| "Cadastre seu restaurante" | Rota `register` (Spec 11) |
| "Esqueci minha senha" | Canal de suporte, com mensagem pronta pedindo redefinição de senha |
| "Fale com o suporte" (rodapé) | Canal de suporte |

**"Esqueci minha senha" no MVP:** a recuperação por e-mail ficou para depois do MVP. Das duas opções previstas (esconder o link ou levar ao suporte), esta spec adota **levar ao suporte**: esconder deixaria o usuário sem saída. A redefinição é feita manualmente pelo suporte até a funcionalidade existir.

O endereço vem de uma variável de ambiente, porque o canal (WhatsApp, e-mail, central de ajuda) pode mudar sem nova versão do código:

```ts
// env.d.ts — complemento da Spec 09
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string
  readonly VITE_SUPPORT_URL?: string
}
```

```ts
// features/auth/constants.ts
export const SUPPORT_URL = import.meta.env.VITE_SUPPORT_URL || null

export const LOGIN_STATS: BrandStat[] = []  // preencher só com números confirmados (seção 7)
```

**Sem `VITE_SUPPORT_URL` configurada, os dois links de suporte não aparecem.** É melhor não ter o link do que ter um link quebrado.

---

## 10. Tela — `views/LoginView.vue`

```vue
<script setup lang="ts">
import AuthSplitLayout from '@/shared/layout/AuthSplitLayout.vue'
import { BrandLogo } from '@/shared/components'

import AuthBrandPanel from '../components/AuthBrandPanel.vue'
import LoginForm from '../components/LoginForm.vue'
import { useLogin } from '../composables/useLogin'
import { LOGIN_STATS } from '../constants'

const { submit, isPending } = useLogin()
</script>

<template>
  <AuthSplitLayout>
    <template #aside><AuthBrandPanel :stats="LOGIN_STATS" /></template>

    <div class="w-full max-w-md">
      <BrandLogo class="mb-8" />
      <h1>Bem-vindo de volta!</h1>
      <p>Acesse sua conta para gerenciar seu restaurante.</p>
      <LoginForm :submit="submit" :is-pending="isPending" />
      <p><!-- rodapé de suporte, só se SUPPORT_URL existir --></p>
    </div>
  </AuthSplitLayout>
</template>
```

- **Título da página:** `document.title = 'Entrar | RistoApp'`, definido pela rota (`meta.title`, Spec 12).
- **Hierarquia de títulos:** `h1` "Bem-vindo de volta!" na página, `h2` "Login Administrativo" no cartão.
- O `BrandLogo` acima do título aparece nas duas larguras, como no Figma (no desktop ele aparece no painel **e** acima do formulário).

### 10.1. Textos a revisar

| Texto atual | Observação |
|-------------|------------|
| "Login Administrativo" | Estoquistas e cozinheiros também entram por esta tela. O título pode fazer um cozinheiro achar que está no lugar errado. Sugestão: "Acesso ao sistema" |
| Estatísticas do painel | Ver seção 7 |

---

## 11. Testes

Com `vitest` e `@vue/test-utils` (Spec 09). O serviço é substituído por um mock, e o router por um router de teste com as rotas `login`, `register` e `home`.

Testes ponta a ponta no navegador real (Playwright) não fazem parte desta spec. Ficam recomendados para quando as Specs 10 a 12 estiverem prontas, cobrindo o fluxo "login → F5 → continua logado → logout".

**Storybook:** stories do `LoginForm` nos estados da seção 6.3 (vazio, com erros de campo, enviando, com cada alerta), e do `AuthBrandPanel` com e sem estatísticas.

---

## 12. Critérios de aceite

- [x] A tela reproduz o Figma em 1280 px, com as correções da UI-01 (altura de campo, contraste, ícone do cadeado).
- [x] Abaixo de 1024 px, só o formulário aparece, sem rolagem horizontal, e a foto do painel não é baixada.
- [x] Clicar em "Entrar" com campos vazios mostra os erros e foca o primeiro campo inválido, sem chamar a API.
- [x] Erros de campo só aparecem depois de o campo ser tocado ou de uma tentativa de envio.
- [x] Enquanto envia, o botão mostra carregamento e um segundo clique não gera outra requisição.
- [x] Cada erro da API aparece como descrito na seção 6.3, com a senha apagada ou mantida conforme a tabela.
- [x] Após sucesso, a sessão é gravada na store e a navegação usa `replace`.
- [x] O `redirect` da URL só é seguido se passar no `redirectSchema`; caso contrário, vai para `home`.
- [x] A senha não permanece no cache do vue-query após o envio (caso 24 lê o `MutationCache` e falha sem o `gcTime: 0` + `reset()`).
- [x] O campo de senha volta a ficar oculto a cada envio.
- [ ] Gerenciadores de senha (Chrome, Safari, Bitwarden) preenchem e salvam e-mail e senha corretamente. **Aguarda conferência manual do usuário:** os atributos (`autocomplete="username"`/`"current-password"`, `name`, `type="email"`) estão testados (caso 34), mas o preenchimento real depende do gerenciador instalado.
- [x] Os links de suporte só aparecem com `VITE_SUPPORT_URL` configurada.
- [x] As estatísticas do painel só aparecem se `LOGIN_STATS` tiver itens.
- [x] O formulário funciona inteiro pelo teclado (Tab, Espaço no checkbox, Enter para enviar).
- [x] `@storybook/addon-a11y` sem violações nas stories do `LoginForm`.

## 13. Casos de teste

### `schemas/login.schema.ts`

| #  | Entrada | Resultado esperado |
|----|---------|--------------------|
| 01 | E-mail e senha preenchidos | Válido |
| 02 | E-mail `"  a@b.com  "` | Válido, com `trim` aplicado |
| 03 | E-mail vazio | "Informe seu e-mail." |
| 04 | E-mail `"carlos"` | "Informe um e-mail válido." |
| 05 | E-mail `"joão@restaurante.com.br"` | Válido |
| 06 | Senha vazia | "Informe sua senha." |
| 07 | Senha com 3 caracteres | Válido (sem mínimo no login) |
| 08 | Senha com 129 caracteres | Erro de tamanho máximo |

### `schemas/redirect.schema.ts`

| #  | Entrada | Resultado esperado |
|----|---------|--------------------|
| 09 | `"/estoque?aba=2"` | `"/estoque?aba=2"` |
| 10 | `"https://site-falso.com"` | `null` |
| 11 | `"//site-falso.com"` | `null` |
| 12 | `"/\\site-falso.com"` | `null` |
| 13 | `"/login?redirect=/x"` | `null` |
| 14 | `["/estoque", "/outro"]` (query repetida) | `"/estoque"` |
| 15 | `undefined` | `null` |

### `composables/useLogin.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 16 | Sucesso sem `redirect` | `setSession` chamado, `router.replace({ name: 'home' })`, retorna `null` |
| 17 | Sucesso com `redirect=/estoque` | `router.replace('/estoque')` |
| 18 | Sucesso com `redirect=//site-falso.com` | `router.replace({ name: 'home' })` |
| 19 | Payload enviado | `{ email, password, remember_me }` com e-mail sem espaços nas pontas |
| 20 | `401 INVALID_CREDENTIALS` | `alert` com a mensagem, `focus: 'password'`, `clearPassword: true` |
| 21 | `403 NO_ACTIVE_COMPANY` | `alert` com a mensagem, `clearPassword: true` |
| 22 | Erro de rede | `alert` de conexão, `clearPassword: false` |
| 23 | `422` com `fields.email` | `fields.email` preenchido, `alert: null`, `focus: 'email'` |
| 24 | Após qualquer envio | `mutation.reset()` chamado (sem `variables` guardadas) |

### `components/LoginForm.vue`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 25 | Enviar vazio | Erros nos dois campos, `submit` não chamado, foco no e-mail |
| 26 | Sair do e-mail com `"carlos"` | Erro de e-mail visível |
| 27 | Abrir a tela | Nenhum erro visível |
| 28 | `submit` devolve `INVALID_CREDENTIALS` | Alerta visível com `role="alert"`, senha vazia, foco na senha |
| 29 | `submit` devolve `fields.email` | Erro no campo de e-mail; some ao digitar |
| 30 | Marcar "Lembrar de mim" e enviar | `submit` recebe `rememberMe: true` |
| 31 | `isPending = true` | Botão em carregamento |
| 32 | Mostrar a senha e enviar | Senha volta a ficar oculta |
| 33 | Sem `VITE_SUPPORT_URL` | Link "Esqueci minha senha" ausente |
| 34 | Campos com os atributos da seção 6.2 | `autocomplete`, `inputmode`, `autocapitalize` presentes |

### `components/AuthBrandPanel.vue`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 35 | `stats` vazio | Bloco de estatísticas não renderizado |
| 36 | `stats` com 2 itens | `<dl>` com 2 pares `<dt>`/`<dd>` |
| 37 | Foto de fundo | `alt=""` (decorativa) |