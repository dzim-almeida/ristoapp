# Spec 20 — Tela "Alterar senha" (usuário logado)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12), com a verificação no navegador pendente para o fim da série |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Auth 18 (API `POST /auth/me/password`), Spec 15 (formulário de senha nova, medidor), Operational 07 (menu "Minha conta" e "Meu PIN"), UI-03 (menu do usuário) |
| Bloqueia     | Auth 21 (reaproveita a regra de confirmação extraída aqui, §5.1) |
| Referência   | [acordo](../../../docs/auth/ACORDO.md) decisões 2.4, 3.3, 4.2 e 4.4, leves L8 e L9, "Telas e estados"; [Auth 18](./SPEC-18-OWN-PASSWORD-CHANGE-AUTH.md) §4 |

> **Revisão 1 (2026-12-12) — implementação:** sem desvios do contrato. Fora da lista (arquivos de apoio): `service.test.ts` (caso 09), `README.md` da feature `auth` e as notas de revisão da Operational 07 (Revisão 4) e da Spec 15 (Revisão 3), pedidas na §11. O teste do caso 16 espera o `gcTime: 0` esvaziar o cache de mutações (`vi.waitFor`) em vez de olhar o cache no mesmo tick. `passwordsMatch` (§5.1) ganhou um tipo de tupla explícito em vez de `as const`: o `path` `readonly` não passa no `refine` do zod (`vue-tsc`); o comportamento é o mesmo. Casos 24 a 28 ficaram juntos no `OwnPasswordView.test.ts`, com o menu do usuário montado como no `MyPinView.test.ts`.

---

## 1. Objetivo

Dar a todo usuário logado (admin, estoquista, cozinheiro) uma página **"Alterar senha"** em "Minha conta", no menu do usuário:

1. O usuário informa a senha atual, a nova senha e a confirmação.
2. Ao salvar, a senha muda, **esta sessão continua aberta** e as sessões de outros aparelhos são encerradas (acordo 2.4).
3. A página mostra a confirmação e limpa o formulário.

## 2. Escopo

**Dentro do escopo**
- Rota `/minha-conta/senha` para qualquer papel, no menu do usuário acima de "Meu PIN".
- A rota-mãe `minha-conta` passa a ser montada no `router.ts`, com as páginas do `auth` e do `operational` como filhas (§6.1).
- `authService.changeOwnPassword`, composable `useOwnPasswordChange`, formulário `OwnPasswordForm` e tela `OwnPasswordView`.
- Regra de confirmação da senha extraída para `password.schema.ts`, para as três telas que criam senha (§5.1).

**Fora do escopo**
- Figma (acordo 4.4): a tela segue o padrão da página "Meu PIN" (Operational 07) e os componentes existentes. Se o Figma surgir, entra como revisão.
- Recuperação de senha por e-mail: Auth 21.
- Lista das sessões abertas, ou encerrar uma por uma (acordo, "Fora do escopo").
- Exibir que o admin recebe um aviso por e-mail: o aviso é do backend (L10) e não muda nada na tela.

---

## 3. Estrutura de arquivos

```
frontend/src/
├── router.ts                                   # ALTERAR — monta a rota-mãe "minha-conta" (§6.1)
├── features/auth/
│   ├── components/
│   │   └── OwnPasswordForm.vue                 # CRIAR
│   ├── composables/
│   │   └── useOwnPasswordChange.ts             # CRIAR
│   ├── schemas/
│   │   ├── change-password.schema.ts           # ALTERAR — usa a regra de confirmação extraída (§5.1)
│   │   ├── own-password.schema.ts              # CRIAR
│   │   └── password.schema.ts                  # ALTERAR — confirmPasswordSchema e passwordsMatch (§5.1)
│   ├── views/
│   │   └── OwnPasswordView.vue                 # CRIAR
│   ├── constants.ts                            # ALTERAR — ACCOUNT_PASSWORD_ROUTE_NAME
│   ├── route.ts                                # ALTERAR — authAccountRoutes
│   ├── service.ts                              # ALTERAR — changeOwnPassword
│   ├── types.ts                                # ALTERAR — ChangeOwnPasswordPayload
│   └── README.md                               # ALTERAR — tabela de arquivos (views, components, composables)
└── features/operational/
    └── route.ts                                # ALTERAR — operationalAccountRoutes exporta só a página "meu-pin" (§6.1)
```

O `README.md` do `operational` só cita o nome `operationalAccountRoutes`, que não muda.

Nada muda em `shared/`: o menu do usuário já monta os itens a partir de `meta.accountMenu` (`AppUserMenu.vue`).

---

## 4. Contrato consumido (Auth 18 §4)

`POST /api/v1/auth/me/password`, com Bearer. **Sem** `skipAuthRefresh`: é uma rota autenticada como as outras, e um `401 ACCESS_TOKEN_INVALID` deve renovar o access token e repetir o pedido (cliente de `shared/api`). O `withCredentials` do cliente já manda o cookie do refresh, que diz ao backend qual sessão fica aberta.

| Corpo | Resposta |
|-------|----------|
| `{ "current_password": "...", "new_password": "..." }` | `204`, sem corpo |

| Situação | Status | `code` | `field` | Na tela |
|----------|--------|--------|---------|---------|
| Senha atual errada | 422 | `INVALID_PASSWORD` | `current_password` | Abaixo de "Senha atual": "Senha atual incorreta." (mensagem da API). Só a senha atual é apagada; foco nela |
| Nova senha igual à atual | 422 | `PASSWORD_REUSED` | `new_password` | Abaixo de "Nova senha": mensagem da API. Nova senha e confirmação apagadas; foco em "Nova senha" |
| Política da senha, corpo inválido | 422 | `VALIDATION_ERROR` | por campo | Mensagem abaixo do campo correspondente; sem campo conhecido, alerta |
| Origem recusada | 403 | `ORIGIN_NOT_ALLOWED` | — | Alerta com a mensagem da API |
| Sem conexão, erro do servidor | — | `NETWORK_ERROR`, `INTERNAL_ERROR`... | — | Alerta com a mensagem do `toApiError`; nada é apagado |

`401` com sessão morta: o cliente tenta o refresh; se ele falha, a sessão cai e o guard leva ao login (Spec 12). A tela não trata.

---

## 5. Schemas

### 5.1. Regra de confirmação — `schemas/password.schema.ts` (complemento)

A Spec 15 escreveu a confirmação dentro do `change-password.schema.ts`. Três formulários passam a usá-la (primeiro acesso, esta tela e a Auth 21), então ela vai para o arquivo da regra de senha:

```ts
/** Confirmation of a new password. Compared only once filled (Spec 15 §5.3). */
export const confirmPasswordSchema = z.string().min(1, 'Repita a nova senha.')

/** Refinement shared by every form with `newPassword` + `confirmPassword`. */
export const passwordsMatch = [
  (v: { newPassword: string; confirmPassword: string }) =>
    v.confirmPassword.length === 0 || v.confirmPassword === v.newPassword,
  { path: ['confirmPassword'], message: 'As senhas não conferem.' },
] as const
```

O `change-password.schema.ts` passa a usar `confirmPassword: confirmPasswordSchema` e `.refine(...passwordsMatch)`, sem mudança de comportamento: os casos de teste da Spec 15 (06 a 10) continuam passando sem edição.

### 5.2. Formulário — `schemas/own-password.schema.ts`

```ts
// Form of the signed-in password change (Auth 20 §5.2).
import { z } from 'zod'

import { PASSWORD_MAX_LENGTH } from '../constants'
import { confirmPasswordSchema, newPasswordSchema, passwordsMatch } from './password.schema'

export const ownPasswordFormSchema = z
  .object({
    // Only compared by the backend: an old password may break today's rule (as in the login)
    currentPassword: z
      .string()
      .min(1, 'Informe sua senha atual.')
      .max(PASSWORD_MAX_LENGTH, `A senha pode ter no máximo ${PASSWORD_MAX_LENGTH} caracteres.`),
    newPassword: newPasswordSchema,
    confirmPassword: confirmPasswordSchema,
  })
  .refine(...passwordsMatch)
  // Caught here to spare a request; the backend checks it too (PASSWORD_REUSED)
  .refine((v) => v.currentPassword.length === 0 || v.newPassword !== v.currentPassword, {
    path: ['newPassword'],
    message: 'A nova senha precisa ser diferente da senha atual.',
  })

export type OwnPasswordFormValues = z.infer<typeof ownPasswordFormSchema>

export const ownPasswordFormDefaults: OwnPasswordFormValues = {
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
}
```

### 5.3. Tipo — `types.ts`

```ts
export interface ChangeOwnPasswordPayload {
  current_password: string
  new_password: string
}
```

---

## 6. Rota e navegação

### 6.1. Rota-mãe "Minha conta" — `router.ts`

Hoje a rota-mãe `minha-conta` vive em `features/operational/route.ts` e redireciona para "Meu PIN", que é só do cozinheiro. Com uma página para todos os papéis, o redirecionamento passa a ser "Alterar senha", e a rota-mãe junta páginas de duas features. Quem junta rotas de features é o `router.ts` (NAV-01 R2), como já faz com `createSettingsRoutes`:

```ts
import { ACCOUNT_PASSWORD_ROUTE_NAME } from '@/features/auth/constants'
import { authAccountRoutes, authRoutes } from '@/features/auth/route'

/** "Minha conta", in the user menu: each feature adds its pages (Auth 20 §6.1). */
const accountRoute: RouteRecordRaw = {
  path: 'minha-conta',
  meta: { title: 'Minha conta' },
  // Every role has the password page; "Meu PIN" is only for cooks
  redirect: { name: ACCOUNT_PASSWORD_ROUTE_NAME },
  children: [...authAccountRoutes, ...operationalAccountRoutes],
}
```

No `appShellRoute`, `...operationalAccountRoutes` dá lugar a `accountRoute`.

`features/operational/route.ts`: `operationalAccountRoutes` passa a exportar só a página, sem a rota-mãe e sem o `redirect`:

```ts
/** "Minha conta › Meu PIN", only for cooks, in the user menu (Operational 07). The parent lives in router.ts (Auth 20). */
export const operationalAccountRoutes: RouteRecordRaw[] = [
  {
    path: 'meu-pin',
    name: MY_PIN_ROUTE_NAME,
    component: () => import('./views/MyPinView.vue'),
    meta: { title: 'Meu PIN', roles: ['cook'], accountMenu: { icon: KeyRound, order: 10 } },
  },
]
```

O caminho `/minha-conta/meu-pin`, o nome e os papéis não mudam: os testes do `MyPinView.test.ts` (Operational 07, casos 1 e do menu) seguem sem edição.

### 6.2. Página — `features/auth/route.ts` e `constants.ts`

```ts
// constants.ts
/** "Minha conta › Alterar senha" (Auth 20). Portuguese, like the other signed-in routes. */
export const ACCOUNT_PASSWORD_ROUTE_NAME = 'minha-senha'
```

```ts
// route.ts
import { LockKeyhole } from '@lucide/vue'

/** Pages of "Minha conta" owned by auth; router.ts mounts the parent (Auth 20 §6.1). */
export const authAccountRoutes: RouteRecordRaw[] = [
  {
    path: 'senha',
    name: ACCOUNT_PASSWORD_ROUTE_NAME,
    component: () => import('./views/OwnPasswordView.vue'),
    // No roles: every signed-in user changes their own password (agreement 4.2)
    meta: { title: 'Alterar senha', accountMenu: { icon: LockKeyhole, order: 5 } },
  },
]
```

- Caminho `/minha-conta/senha`; título da aba "Alterar senha · RistoApp"; breadcrumb "Minha conta › Alterar senha".
- Menu do usuário: "Alterar senha" para os três papéis; o cozinheiro vê "Alterar senha" e, abaixo, "Meu PIN" (ordem 5 antes de 10).
- `/minha-conta` leva a `/minha-conta/senha` para qualquer papel (antes, o admin caía em "Acesso negado").
- Protegida pelo guard como toda rota sem `public`/`guestOnly`.

---

## 7. Dados — `service.ts`

```ts
/**
 * Signed-in password change (Auth 18 §4). A Bearer route: no skipAuthRefresh, an expired
 * access token is renewed and the request repeated. 204 without body: nothing to validate.
 */
async changeOwnPassword(payload: ChangeOwnPasswordPayload): Promise<void> {
  await http.post('/auth/me/password', payload)
},
```

Nenhuma query do vue-query é invalidada: a sessão atual, o usuário e a empresa não mudam.

---

## 8. Componentes

### 8.1. Composable — `composables/useOwnPasswordChange.ts`

```ts
/** What the form shows after a failed change; the form only displays it. */
export interface OwnPasswordFeedback {
  alert: string | null
  fields: Partial<Record<keyof OwnPasswordFormValues, string>>
  focus: keyof OwnPasswordFormValues | null
  /** Fields to erase. */
  clear: (keyof OwnPasswordFormValues)[]
}

export function useOwnPasswordChange() {
  // gcTime 0 + reset(): the passwords never stay in the vue-query cache (Spec 15, Operational 07)
  const mutation = useMutation({
    mutationFn: (payload: ChangeOwnPasswordPayload) => authService.changeOwnPassword(payload),
    gcTime: 0,
  })
  /** true after a saved password, until the next submit. */
  const saved = ref(false)

  /** null when the password was changed: the form clears itself. */
  async function submit(values: OwnPasswordFormValues): Promise<OwnPasswordFeedback | null> {
    saved.value = false
    try {
      await mutation.mutateAsync({ current_password: values.currentPassword, new_password: values.newPassword })
      saved.value = true
      return null
    } catch (error) {
      return toFeedback(toApiError(error))
    } finally {
      mutation.reset()
    }
  }

  return { submit, saved, isPending: computed(() => mutation.isPending.value) }
}
```

`toFeedback`:

| `code` | `alert` | `fields` | `focus` | `clear` |
|--------|---------|----------|---------|---------|
| `INVALID_PASSWORD` | `null` | `currentPassword` = mensagem da API | `currentPassword` | `['currentPassword']` |
| `PASSWORD_REUSED` | `null` | `newPassword` = mensagem da API | `newPassword` | `['newPassword', 'confirmPassword']` |
| Outro, com campos (`current_password` → `currentPassword`, `new_password` → `newPassword`) | `null` | os campos mapeados | o primeiro campo, na ordem do formulário | `[]` |
| Outro, sem campo conhecido (rede, servidor, origem) | mensagem da API | `{}` | `null` | `[]` |

### 8.2. Formulário — `components/OwnPasswordForm.vue`

Mesmo padrão do `ChangePasswordForm` (Spec 15 §8.3): `useForm` com `onChange` + `onSubmit` no schema, erro do servidor exibido até o campo ser editado (`fieldError`/`onFieldInput`), foco no primeiro campo inválido.

```ts
const props = defineProps<{
  /** Account e-mail: given to the password manager in a hidden field (Spec 15 D5). */
  email: string
  isPending: boolean
  submit: (values: OwnPasswordFormValues) => Promise<OwnPasswordFeedback | null>
}>()
```

- **Sem** `BaseCard` próprio: a tela embrulha o formulário (§8.3), como "Meu PIN".
- Campo oculto `type="email" name="username" autocomplete="username"` com o e-mail, `readonly`, `tabindex="-1"`, `aria-hidden="true"`, `class="sr-only"`.
- "Senha atual": `BasePasswordInput name="currentPassword" autocomplete="current-password"`.
- "Nova senha": `BasePasswordInput name="newPassword" autocomplete="new-password"`, dica `Mínimo de ${PASSWORD_MIN} caracteres`, `PasswordStrengthMeter` com o contexto `[parte local do e-mail]` (Spec 11 §7).
- "Confirme a nova senha": `BasePasswordInput name="confirmPassword" autocomplete="new-password"`.
- Alerta `danger` (`live`) com `feedback.alert`, acima dos campos.
- Botão `type="submit"` "Salvar nova senha", `:loading="isPending"`, alinhado à direita (`sm:self-end`), como "Meu PIN".
- Ao enviar: limpa alerta e erros do servidor. Resposta `null` → `form.reset({ ...ownPasswordFormDefaults })` e o contador de tentativas zera (nenhum erro "Informe..." aparece no formulário limpo). Com `feedback`: aplica `alert`, `fields`, apaga os campos de `clear` e leva o foco a `focus`.
- Nenhum foco automático ao abrir: a página é aberta pelo menu, e o foco no meio do formulário esconderia o cabeçalho num celular.

### 8.3. Tela — `views/OwnPasswordView.vue`

Padrão do `MyPinView` (Operational 07):

```vue
<section aria-labelledby="own-password-title" class="mx-auto flex w-full max-w-xl flex-col gap-6">
  <header class="flex items-start gap-4">
    <BaseIconTile :icon="LockKeyhole" tone="brand" />
    <div>
      <h1 id="own-password-title" class="text-2xl font-bold tracking-tight text-text">Alterar senha</h1>
      <p class="mt-1 text-sm text-text-muted">
        Para trocar, confirme a senha atual. Depois de salvar, os outros aparelhos conectados à sua conta precisam entrar de novo.
      </p>
    </div>
  </header>

  <BaseAlert v-if="saved" tone="success" live>
    Senha alterada. As sessões em outros aparelhos foram encerradas.
  </BaseAlert>

  <BaseCard>
    <OwnPasswordForm :email="email" :is-pending="isPending" :submit="submit" />
  </BaseCard>
</section>
```

`email` vem de `useAuthStore().user?.email ?? ''`.

---

## 9. Ações e erros (resumo)

| Ação | Resultado na tela |
|------|-------------------|
| Salvar com campos vazios | Erros "Informe sua senha atual.", regra da nova senha, "Repita a nova senha."; nada é enviado; foco no primeiro |
| Confirmação diferente | "As senhas não conferem."; nada é enviado |
| Nova igual à atual (digitada) | "A nova senha precisa ser diferente da senha atual." abaixo de "Nova senha"; nada é enviado |
| `204` | Alerta de sucesso; formulário limpo; continua logado na mesma página |
| `INVALID_PASSWORD` | Erro em "Senha atual", senha atual apagada, foco nela; as outras ficam |
| `PASSWORD_REUSED` | Erro em "Nova senha", nova e confirmação apagadas |
| Rede ou servidor | Alerta vermelho; nada apagado |

---

## 10. Decisões desta spec

Todas aprovadas pelo usuário em 2026-12-12, inclusive D1 (rota-mãe no `router.ts`, que altera o `operational/route.ts`) e D6.

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rota-mãe "Minha conta" montada no `router.ts`, redirecionando para "Alterar senha" | Junta páginas de duas features; com o redirect para "Meu PIN", o admin que abrisse `/minha-conta` cairia em "Acesso negado" |
| D2 | Nome da rota `minha-senha`, em português | As rotas da área logada usam nomes em português (`meu-pin`, `painel`, `nao-encontrada`); as do `auth` em inglês são as telas de entrada |
| D3 | Sem `skipAuthRefresh` | Rota com Bearer: o `401` aqui é access token vencido, não credencial errada (a senha errada é `422`, Auth 18 §4) |
| D4 | Igualdade nova = atual checada também no cliente | Erro na hora, sem pedido; o backend continua sendo a regra |
| D5 | Sucesso fica na mesma página, com alerta e formulário limpo | Acordo 2.4: a sessão atual continua; nada a redirecionar |
| D6 | Regra de confirmação extraída para `password.schema.ts` | Três formulários com a mesma regra e o mesmo texto |
| D7 | Campo oculto `username` com o e-mail | O gerenciador de senhas atualiza a senha salva da conta certa (Spec 15 D5) |

---

## 11. Ajustes em outras specs

Notas de revisão a acrescentar quando esta spec for implementada:

- **Operational 07** — "> **Revisão (data) — Auth 20:** a rota-mãe `minha-conta` sai de `operational/route.ts` e passa ao `router.ts`, com redirect para "Alterar senha" (`/minha-conta/senha`); `operationalAccountRoutes` exporta só a página `meu-pin`. Caminho, nome e papéis de "Meu PIN" iguais."
- **Spec 15** — "> **Revisão (data) — Auth 20:** a confirmação da senha (`confirmPasswordSchema`, `passwordsMatch`) foi para `password.schema.ts`, usada também por "Alterar senha" e pela recuperação. Sem mudança visível."

---

## 12. Critérios de aceite

- [x] Os três papéis veem "Alterar senha" no menu do usuário; o cozinheiro vê "Alterar senha" acima de "Meu PIN".
- [x] `/minha-conta` leva a `/minha-conta/senha` para admin, estoquista e cozinheiro.
- [x] `/minha-conta/meu-pin` continua só do cozinheiro (testes da Operational 07 passando sem edição).
- [x] Trocar a senha mostra o alerta de sucesso, limpa o formulário e mantém o usuário logado na mesma página (casos 19 e 27).
- [ ] Recarregar a página continua logado. _(Não verificado: o registro da verificação no navegador de 2026-12-12 (`CHANGELOG.md`) diz "sessão mantida", sem citar o recarregar da página. No backend, a sessão mantida continua renovando (`200`) no teste da Auth 18, Revisão 3.)_
- [x] Outro aparelho logado na mesma conta cai para o login no próximo refresh (skill `verify`, com duas janelas: anônima e normal). _(Verificado no navegador em 2026-12-12, local, depois da correção do `c890f15` (sessões apagadas): "sessão mantida e outras derrubadas" no `CHANGELOG.md`. No backend, teste da Auth 18, Revisão 3.)_
- [ ] Entrar com a senha nova funciona; com a antiga, não (skill `verify`). _(Não verificado: o registro da verificação no navegador de 2026-12-12 cita a troca da própria senha, mas não o login depois dela com a senha nova e a antiga.)_
- [x] Senha atual errada: erro abaixo de "Senha atual", só ela apagada.
- [x] Nova igual à atual: erro abaixo de "Nova senha" sem pedido à API (digitada) e com o `422` da API (caso do servidor).
- [x] Confirmação diferente: "As senhas não conferem." e nada é enviado.
- [x] Access token vencido no momento de salvar: o cliente renova e o pedido é repetido sem erro na tela. _(A rota não leva `skipAuthRefresh` (caso 09); a renovação e a repetição são do cliente de `shared/api`, coberto em `client.test.ts`.)_
- [x] Nenhuma senha fica no cache do vue-query depois do envio.
- [ ] O navegador oferece atualizar a senha salva da conta (conferência manual). _(Não verificado: pede o gerenciador de senhas num aparelho real, pendente no `SUMMARY.md`.)_
- [x] Testes da Spec 15 (schema e formulário de primeiro acesso) passando sem edição depois da extração.

## 13. Casos de teste

Com `vitest` e `@vue/test-utils`, o `authService` substituído por mock e router de teste com `createMemoryHistory`.

### Schemas — `schemas/own-password.schema.test.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Atual preenchida, nova com 8+ caracteres, confirmação igual, diferente da atual | Aceito |
| 02 | Atual vazia | Erro em `currentPassword`: "Informe sua senha atual." |
| 03 | Atual com 129 caracteres | Erro de máximo em `currentPassword` |
| 04 | Atual curta (`abc`), nova válida | Aceito (a atual não segue a regra de hoje) |
| 05 | Nova com 7 caracteres ou só espaços | Mensagens do `newPasswordSchema` |
| 06 | Confirmação diferente | Erro em `confirmPassword`: "As senhas não conferem." |
| 07 | Confirmação vazia | Só "Repita a nova senha." |
| 08 | Nova igual à atual | Erro em `newPassword`: "A nova senha precisa ser diferente da senha atual." |

### Serviço — `service.test.ts` (complemento)

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 09 | `changeOwnPassword` | `POST /auth/me/password` com `current_password` e `new_password`, **sem** `skipAuthRefresh`; resolve `undefined` com `204` |

### `useOwnPasswordChange` — `composables/useOwnPasswordChange.test.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 10 | `204` | Payload em snake_case; retorna `null`; `saved = true` |
| 11 | `422 INVALID_PASSWORD` | `fields.currentPassword` = mensagem; `focus: 'currentPassword'`; `clear: ['currentPassword']`; `saved = false` |
| 12 | `422 PASSWORD_REUSED` | `fields.newPassword`; `clear: ['newPassword', 'confirmPassword']` |
| 13 | `422 VALIDATION_ERROR` com `new_password` | `fields.newPassword`, `alert: null`, `clear: []` |
| 14 | Erro de rede | `alert` com a mensagem; `fields` vazio; `clear: []` |
| 15 | Segundo envio depois de um sucesso | `saved` volta a `false` ao enviar |
| 16 | Depois do envio (sucesso ou erro) | Nenhuma mutação no cache do vue-query (`gcTime 0` + `reset()`) |

### Formulário — `components/OwnPasswordForm.test.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 17 | Renderizado | Campo oculto `autocomplete="username"` com o e-mail; "Senha atual" com `current-password`; dois campos `new-password`; medidor de força |
| 18 | Envio vazio | `submit` não chamado; foco em "Senha atual" |
| 19 | Envio válido com resposta `null` | Três campos vazios; nenhum erro visível |
| 20 | Resposta `INVALID_PASSWORD` | Erro abaixo de "Senha atual"; só ela apagada; foco nela |
| 21 | Editar "Senha atual" depois do erro do servidor | Erro do servidor some |
| 22 | Resposta com `alert` | Alerta `role="alert"` com o texto |
| 23 | `isPending` | Botão em carregamento; segundo envio ignorado |

### Rota e tela — `views/OwnPasswordView.test.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 24 | Resolver `ACCOUNT_PASSWORD_ROUTE_NAME` com as `routes` do `router.ts` | Caminho `/minha-conta/senha`; nenhum papel exigido |
| 25 | Resolver `/minha-conta` | Redireciona para `ACCOUNT_PASSWORD_ROUTE_NAME` |
| 26 | Menu do usuário para `admin`, `stockist` e `cook` | Todos contêm "Alterar senha"; só o `cook` contém "Meu PIN", depois de "Alterar senha" |
| 27 | Salvar com sucesso | Alerta "Senha alterada. As sessões em outros aparelhos foram encerradas." |
| 28 | Título da aba | "Alterar senha · RistoApp" |
