# Spec 15 — Tela de troca de senha no primeiro acesso

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 2 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Spec 14 (API da etapa), Specs 09 a 12 (sessão, login, cadastro, rotas), UI-01 (componentes) |
| Bloqueia     | Team 05 (o membro criado precisa conseguir entrar) |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 5, 16, 17, 19 e 25; Spec 14 §4 e §6.6 |

> **Revisão 1 (2026-10-01) — alinhamento com a NAV-01 e a UI-01 (achado ao escrever a Team 04):** (1) o destino padrão é o Painel, pelo `HOME_ROUTE_NAME` (NAV-01 §10.6), e não a rota `home`, que deixou de existir; (2) o título da aba segue o formato da NAV-01 ("Crie sua senha · RistoApp"); (3) o `BaseAlert` não tem tom `warning` (UI-01 §10.12): o aviso vindo do histórico e o de vencimento usam `tone="neutral"` com o ícone `Clock`.
>
> **Revisão 2 (2026-10-01) — implementação:** (1) o `password.schema.ts` reaproveita `PASSWORD_MIN_LENGTH`/`PASSWORD_MAX_LENGTH` do `constants.ts` (o login também os usa) e expõe `PASSWORD_MIN`/`PASSWORD_MAX`, que o `register.schema.ts` reexporta; (2) o `BasePasswordInput` já traz o cadeado, então os campos não recebem `leadingIcon`; (3) no formulário de troca o erro do servidor aparece antes do erro local até o campo ser editado (depois de `PASSWORD_REUSED` os dois campos ficam vazios e o "mínimo de 8" do campo vazio esconderia o motivo); (4) o campo oculto de usuário tem `name="username"`; (5) a §10 não pede mapa de telas no `specs/auth/README.md` e ele não existe: nada a acrescentar; (6) no teste de rota, a rota real (com o `beforeEnter`) usa componente vazio (carregar a view sob demanda estourava o tempo do teste).
>
> **Revisão 3 (2026-12-12) — Auth 20:** a confirmação da senha (`confirmPasswordSchema`, `passwordsMatch`) foi para `password.schema.ts`, usada também por "Alterar senha" e pela recuperação. Sem mudança visível: os casos 06 a 10 passam sem edição.
>
> **Revisão 4 (2026-12-12) — Auth 21:** `readLoginPrefill` devolve também `noticeTone` (padrão `neutral`, o visual desta spec); `/recuperar-senha` entra no `FALLBACK_PATHS`. Os testes de `readLoginPrefill` passaram a esperar o campo novo.

## 1. Objetivo

Completar no frontend a etapa de troca de senha da Spec 14: (1) o login entende as duas respostas (`next_step = "session"` ou `"change_password"`); (2) com `change_password`, o usuário vai à tela **"Crie sua senha"** (nova senha, confirmação e aceite dos termos); (3) ao salvar, a sessão abre e o usuário segue para onde ia, como num login normal. Quem não tem pendência não percebe diferença.

## 2. Escopo

**Dentro:** schema zod da resposta do login (união por `next_step`) e do formulário de troca; `authService.login` com a nova resposta e `authService.changePassword`; token de etapa guardado **só em memória**, na store; rota `change-password` (`/nova-senha`) com guarda própria; `useChangePassword`, `ChangePasswordForm` e `ChangePasswordView`; aviso no login quando a etapa termina sem sucesso (etapa vencida, senha provisória vencida, conta desativada); extração do schema de senha e do rótulo dos termos do cadastro para reuso.

**Fora:** Figma da tela (acordo, decisão 25: usa `AuthSplitLayout` e componentes existentes; se o Figma surgir, entra como revisão); troca voluntária de senha por usuário logado ("Alterar minha senha": não existe no MVP); recuperação por e-mail (o funcionário pede ao admin, decisão 15).

## 3. Estrutura de arquivos

Em `frontend/src/features/auth/`:

| Arquivo | Ação |
|---------|------|
| `components/ChangePasswordForm.vue` | criar |
| `components/LoginForm.vue` | alterar (mostra o aviso vindo do histórico, §7.3) |
| `components/RegisterForm.vue` | alterar (usa `TermsConsentLabel`, §8.3) |
| `components/TermsConsentLabel.vue` | criar (rótulo do aceite com os dois links, extraído do cadastro) |
| `composables/useChangePassword.ts` | criar |
| `composables/useLogin.ts` | alterar (ramo `change_password`, novo erro, §7) |
| `schemas/change-password.schema.ts`, `password.schema.ts` (regra de senha nova, extraída do cadastro) | criar |
| `schemas/login.schema.ts` | alterar (aviso vindo do histórico, §7.3) |
| `schemas/redirect.schema.ts` | alterar (recusa `/nova-senha`) |
| `schemas/register.schema.ts` | alterar (importa `password.schema`) |
| `schemas/session.schema.ts` | alterar (`loginResponseSchema`) |
| `constants.ts` | alterar (tempos da etapa) |
| `route.ts` | alterar (rota `change-password`) |
| `service.ts` | alterar (`login` e `changePassword`) |
| `store.ts` | alterar (`passwordChallenge`) |
| `types.ts` | alterar (`LoginResponse`, `ChangePasswordPayload`) |
| `views/ChangePasswordView.vue` | criar |

Nada muda em `shared/`.

## 4. Contrato consumido (Spec 14 §4)

| Rota | Resposta `200` | Erros tratados aqui |
|------|----------------|---------------------|
| `POST /auth/login` | `{ next_step: "session", ...AuthResponse }` com cookie, ou `{ next_step: "change_password", challenge_token, expires_in }` sem cookie | Os da Spec 10, mais `403 TEMPORARY_PASSWORD_EXPIRED` |
| `POST /auth/change-password` | `{ next_step: "session", ...AuthResponse }` com cookie | `401 STEP_TOKEN_INVALID`, `403 TEMPORARY_PASSWORD_EXPIRED`, `403 ACCOUNT_DISABLED`, `403 NO_ACTIVE_COMPANY`, `422 PASSWORD_REUSED`, `422 VALIDATION_ERROR` |

`/auth/register` e `/auth/refresh` **não** mudam (continuam devolvendo o `AuthResponse` sem `next_step`).

## 5. Schemas

### 5.1. Resposta do login — `schemas/session.schema.ts` (complemento)

- `sessionStepSchema = authResponseSchema.extend({ next_step: z.literal('session') })`.
- `changePasswordStepSchema = z.object({ next_step: z.literal('change_password'), challenge_token: z.string().min(1).max(2048), expires_in: z.number().int().positive().max(3600) })`.
- `loginResponseSchema = z.discriminatedUnion('next_step', [sessionStepSchema, changePasswordStepSchema])`.
- `types.ts`: `SessionStep`, `ChangePasswordStep`, `LoginResponse` (`z.infer`); `ChangePasswordPayload { challenge_token: string; new_password: string; accept_terms: true }`.
- **`max(3600)` no `expires_in`** (o backend usa 600): valor absurdo (resposta fora do contrato) vira `INVALID_RESPONSE` em vez de deixar um token "valendo" por dias na memória. `SessionStep` é compatível com `AuthResponse` (um campo a mais) e segue direto para `auth.setSession`.

### 5.2. Regra de senha nova — `schemas/password.schema.ts`

A regra que estava no campo `password` do cadastro (Spec 11 §5) vira schema próprio: `PASSWORD_MIN = 8`, `PASSWORD_MAX = 128` (R2: vêm do `constants.ts`); `newPasswordSchema = z.string().min(8, 'A senha precisa ter pelo menos 8 caracteres.').max(128, 'A senha pode ter no máximo 128 caracteres.').refine(v => v.trim().length > 0, 'A senha não pode ser composta só de espaços.')`. O `register.schema.ts` usa `password: newPasswordSchema` e reexporta `PASSWORD_MIN`/`PASSWORD_MAX`. Nenhuma mensagem muda.

### 5.3. Formulário — `schemas/change-password.schema.ts`

`changePasswordFormSchema = z.object({ newPassword: newPasswordSchema, confirmPassword: z.string().min(1, 'Repita a nova senha.'), acceptTerms: z.boolean().refine(v => v, 'Para continuar, aceite os Termos de uso e a Política de privacidade.') }).refine(v => v.confirmPassword.length === 0 || v.confirmPassword === v.newPassword, { path: ['confirmPassword'], message: 'As senhas não conferem.' })`; `ChangePasswordFormValues = z.infer<...>`; `changePasswordFormDefaults = { newPassword: '', confirmPassword: '', acceptTerms: false }`.
- **Confirmação** só aqui (não no cadastro): no cadastro o dono acabou de escolher a senha e o navegador costuma sugerir uma; aqui é muitas vezes um celular compartilhado na cozinha, e errar a senha nova custa outra senha provisória do admin.
- O `refine` só compara com a confirmação preenchida (para não mostrar "não conferem" junto de "Repita a nova senha.").
- **"Igual à provisória" não é conferido no frontend** (a senha provisória não é guardada depois do login, §6): quem confere é o backend (`422 PASSWORD_REUSED`).

## 6. Token de etapa — `store.ts`

Complemento da store da Spec 09. `PasswordChallenge { token: string; email: string (digitado no login: exibido na tela e usado pelo gerenciador de senhas); expiresAt: number (Date.now() em que o backend deixa de aceitar o token) }`; `passwordChallenge = shallowRef<PasswordChallenge | null>(null)`. `startPasswordChallenge(step, email)`: `token = step.challenge_token`, `expiresAt = Date.now() + step.expires_in * 1000`. `clearPasswordChallenge()`. `hasValidPasswordChallenge(now = Date.now())`: existe e `now < expiresAt − CHALLENGE_SAFETY_MARGIN_MS`.
- `setSession` e `clearSession` também chamam `clearPasswordChallenge()` (abrir ou encerrar sessão encerra qualquer etapa pendente).
- **Só memória**, como o access token (Spec 09): nada em `localStorage`, `sessionStorage`, URL ou estado do histórico. F5 no meio da etapa perde o token e volta ao login (decisão 5); o usuário digita a senha provisória de novo, que continua valendo.
- `CHALLENGE_SAFETY_MARGIN_MS = 5_000` em `constants.ts`. A validade conta pelo relógio do navegador a partir do `expires_in`, não pelo `exp` do JWT (o relógio do aparelho pode estar errado); no fim vale o backend: token que parecia válido aqui e venceu lá vira `401 STEP_TOKEN_INVALID` (§8.2).
- A store **não** guarda a senha provisória nem a nova.

## 7. Login — o que muda

### 7.1. Serviço — `service.ts`

`login(payload): Promise<LoginResponse>` → `POST /auth/login` com `AUTH` (`skipAuthRefresh: true`), `loginResponseSchema.parse(data)`. `changePassword(payload): Promise<SessionStep>` → `POST /auth/change-password` com `AUTH`, `sessionStepSchema.parse(data)`. `register`, `refresh`, `logout`: sem mudança. **`AUTH` no `changePassword`** atende a Spec 14 §6.6 (`401 STEP_TOKEN_INVALID` não é access token vencido e não pode disparar refresh); na Spec 09 a exclusão é por requisição, com essa opção, não por lista de rotas (nada a atualizar); o token vai no corpo, então o interceptor também não acrescenta nem lê `Authorization` com ele.

### 7.2. `useLogin` — `composables/useLogin.ts`

`submit(values)`: `payload = toPayload(values)`; `response = await mutateAsync(payload)`; se `response.next_step === 'change_password'`: `auth.startPasswordChallenge(response, payload.email)` e `router.replace({ name: 'change-password', query: redirect ? { redirect } : {} })` (com `redirect = parseRedirect(route.query.redirect)`), retorna `null`; senão `auth.setSession(response)` e `router.replace(parseRedirect(route.query.redirect) ?? { name: HOME_ROUTE_NAME })`; erro → `toFeedback(toApiError(error))`; `finally` → `mutation.reset()`.

`toFeedback` ganha: `403 TEMPORARY_PASSWORD_EXPIRED` → `alert` = mensagem da API ("Sua senha provisória expirou. Peça uma nova ao administrador do restaurante."), `focus: null`, `clearPassword: true`.

O `redirect` validado acompanha o usuário até a tela de troca e é usado no fim (quem abriu um link do estoque e caiu no login chega ao estoque após criar a senha). `router.replace` como na Spec 10 (C5): "Voltar" não retorna ao login preenchido.

### 7.3. Aviso no login vindo do histórico — `schemas/login.schema.ts`

Quando a etapa termina sem sucesso (§8.2), a tela de troca devolve o usuário ao login com o e-mail preenchido e um aviso, pelo **estado do histórico** (como o e-mail do cadastro, Spec 12 §9.2). `loginPrefillSchema = z.object({ email: z.string().trim().max(255).regex(/^[^\s@]+@[^\s@]+$/).optional().catch(undefined), notice: z.string().trim().min(1).max(300).optional().catch(undefined) })`; `readLoginPrefill(state): { email: string | null; notice: string | null }` (`safeParse(state ?? {})`).
- Cada campo é validado sozinho (`.catch(undefined)`): aviso inválido não descarta o e-mail, e vice-versa.
- O `LoginForm` mostra o `notice` no `BaseAlert` de cima com `tone="neutral"` e ícone `Clock` até o primeiro envio; texto por interpolação do Vue (nunca `v-html`).
- **O aviso é lido uma vez:** após a leitura o `LoginForm` remove o `notice` do estado do histórico (`history.replaceState({ ...history.state, notice: undefined }, '')`, preservando as chaves do Vue Router), senão um F5 no login o mostraria de novo. O e-mail continua. Os chamadores atuais de `readLoginPrefill` passam a ler `.email`.

## 8. Tela de troca

### 8.1. Rota — `route.ts`

`{ path: '/nova-senha', name: 'change-password', component: () => import('./views/ChangePasswordView.vue'), meta: { guestOnly: true, title: 'Crie sua senha' }, beforeEnter: (to) => { ... } }`: com `auth.hasValidPasswordChallenge()` → `true`; senão `clearPasswordChallenge()` e `{ name: 'login', query: to.query.redirect ? { redirect: to.query.redirect } : {} }`.
- **`guestOnly`:** quem já está logado vai ao Painel pela guarda global (Spec 12 §7) antes do `beforeEnter`; sendo pública, o `watch` da guarda também não reage a ela.
- **Sem etapa válida** (F5, link colado, etapa vencida, "Avançar" depois de sair): login, sem aviso; o `redirect` é repassado cru (quem o valida é o login, `parseRedirect`).
- `/nova-senha` entra no `FALLBACK_PATHS` do `redirect.schema.ts` (Spec 10 §4.2).
- O caminho é `/nova-senha`, não `/primeiro-acesso`, porque a mesma tela aparece depois de o admin gerar nova senha provisória (decisão 15).

### 8.2. Composable — `composables/useChangePassword.ts`

`ChangePasswordFeedback { alert: string | null; fields: Partial<Record<keyof ChangePasswordFormValues, string>>; focus: keyof ChangePasswordFormValues | null; clearPasswords: boolean (apaga nova senha e confirmação) }`.
- `STEP_ENDING_CODES = { STEP_TOKEN_INVALID, TEMPORARY_PASSWORD_EXPIRED, ACCOUNT_DISABLED, NO_ACTIVE_COMPANY }` (o token não serve mais, só um novo login resolve). `API_TO_FORM = { new_password: 'newPassword', accept_terms: 'acceptTerms' }`.
- `toFeedback(error)`: `PASSWORD_REUSED` → `fields.newPassword = error.message`, `focus: 'newPassword'`, `clearPasswords: true`; demais: converte `error.fields` pelo `API_TO_FORM`; `alert = error.message` se não houver campo, senão `null`; `focus` = `newPassword` ou `acceptTerms`; `clearPasswords: false`.
- `useChangePassword()`: `useMutation({ mutationFn: authService.changePassword, gcTime: 0 })`; `email = auth.passwordChallenge?.email ?? ''`; `expiresSoon = ref(false)`. `endStep(notice)`: `clearPasswordChallenge()` e `router.replace({ name: 'login', query: redirect ? { redirect } : {}, state: { email, ...(notice ? { notice } : {}) } })`. `submit(values)`: sem etapa válida (`!challenge || !hasValidPasswordChallenge()`) → `endStep(STEP_EXPIRED_MESSAGE)` e `null` (sem chamar a API); senão `mutateAsync({ challenge_token, new_password, accept_terms: true })` → `auth.setSession(session)` → `router.replace(parseRedirect(route.query.redirect) ?? { name: HOME_ROUTE_NAME })` → `null`; erro: código em `STEP_ENDING_CODES` → `endStep(apiError.message)` e `null`, senão `toFeedback`; `finally` → `mutation.reset()`. Devolve `{ email, expiresSoon, submit, cancel: () => endStep(null), isPending }`. Timers do vencimento com `setTimeout`, cancelados em `onScopeDispose` (§8.4).

| Erro da API | Onde aparece | Senhas |
|-------------|--------------|--------|
| `422 PASSWORD_REUSED` | Abaixo de "Nova senha" | Apagadas as duas, foco em "Nova senha" |
| `422 VALIDATION_ERROR` com campos | Abaixo de cada campo (`new_password` → `newPassword`, `accept_terms` → `acceptTerms`) | Mantidas |
| `401 STEP_TOKEN_INVALID` | Login, com o e-mail preenchido e a mensagem da API como aviso | — |
| `403 TEMPORARY_PASSWORD_EXPIRED` | Idem | — |
| `403 ACCOUNT_DISABLED`, `403 NO_ACTIVE_COMPANY` | Idem | — |
| Rede, `5xx`, `INVALID_RESPONSE` | Alerta acima do formulário | Mantidas |

- **Erros que encerram a etapa voltam ao login** porque ali o usuário pode agir: digitar a senha de novo (etapa vencida) ou ler o motivo e procurar o admin (senha vencida, conta desativada); a mensagem da API vai como aviso (§7.3).
- **Rede caiu depois de o backend gravar:** a nova senha já vale e o token foi gasto; o próximo envio responde `401 STEP_TOKEN_INVALID`, o usuário volta ao login e entra com a senha nova (idem para `INVALID_RESPONSE` num `200`). Nenhum caso deixa a conta presa.
- **`gcTime: 0` e `reset()`** (como no login e no cadastro): a senha não fica no cache do vue-query.
- `STEP_EXPIRED_MESSAGE` em `constants.ts`, mesmo texto do backend: "Sua etapa de acesso expirou. Entre novamente."

### 8.3. Formulário — `components/ChangePasswordForm.vue`

Mesma integração da Spec 10 §6.1 (R3): `validators: { onChange, onSubmit }`, mensagem após sair do campo ou tentar enviar, erros do servidor somem ao editar o campo (R2: o erro do servidor aparece antes do local até o campo ser editado).

| Rótulo | Componente | Atributos |
|--------|------------|-----------|
| (oculto) E-mail | `<input>` | `type="email"`, `autocomplete="username"`, `name="username"` (R2), `:value="email"`, `readonly`, classe `sr-only`, `tabindex="-1"`, `aria-hidden="true"` |
| Nova senha | `BasePasswordInput` + `PasswordStrengthMeter` | `autocomplete="new-password"`, `hint="Mínimo de 8 caracteres"` (cadeado já vem no componente, R2) |
| Confirme a nova senha | `BasePasswordInput` | `autocomplete="new-password"` |
| Aceite dos termos | `BaseCheckbox` com `TermsConsentLabel` | — |

- **Campo de e-mail oculto:** sem ele o gerenciador de senhas salva a nova senha sem usuário, ou ligada ao campo errado (forma recomendada pelos navegadores).
- **Medidor de força** (Spec 11 §7) com `context = [parte do e-mail antes do @]`.
- **`TermsConsentLabel`:** rótulo do aceite com links de Termos e Privacidade (Spec 11 §9, R1), extraído do `RegisterForm` sem mudar texto nem comportamento (nova aba; sem `VITE_TERMS_URL`/`VITE_PRIVACY_URL` os links somem fora de produção).

**Estrutura:** `<form novalidate aria-labelledby="change-password-title">` com `BaseCard size="md"`: cabeçalho (`h2#change-password-title` "Nova senha", "Entrando como {email}", `BaseBadge` "Acesso Seguro"); `BaseAlert tone="neutral" :icon="Clock" live` só com `expiresSoon` (§8.4); `BaseAlert tone="danger" live` só com erro geral; e-mail oculto; Nova senha + medidor; Confirme a nova senha; aceite dos termos; `BaseButton type="submit" size="lg" block :loading="isPending"` "Salvar e entrar"; `BaseButton variant="ghost" block` "Voltar ao login" (chama `cancel()`).
- **"Voltar ao login"** encerra a etapa sem aviso, com o e-mail preenchido (quem percebe que entrou com a conta errada num aparelho compartilhado). O envio fica desabilitado só durante o envio, como no login.

### 8.4. Vencimento com a tela aberta

O token vale 10 minutos (Spec 14); quem larga o celular no meio da troca não pode ficar preso numa tela que só vai falhar.

| Momento | O que acontece |
|---------|----------------|
| 60 s antes do fim da validade | `expiresSoon = true`: alerta "Sua etapa de acesso expira em menos de 1 minuto. Salve a nova senha para continuar." |
| Fim da validade (com a margem da §6) | `endStep(STEP_EXPIRED_MESSAGE)`: volta ao login com o aviso |
| Envio em andamento nesse instante | Não interrompe: espera a resposta, e o backend decide |

Prazos vêm do `expiresAt` da store, agendados com `setTimeout` ao montar a tela e cancelados em `onScopeDispose`; `CHALLENGE_WARNING_MS = 60_000` em `constants.ts`. **Aba em segundo plano:** o navegador pode atrasar timers, por isso o `submit` reconfere a validade antes de enviar (§8.2) e o evento `visibilitychange` reavalia o prazo quando a aba volta. Sem contagem regressiva visível (gera pressa; 10 minutos sobram).

### 8.5. Tela — `views/ChangePasswordView.vue`

`AuthSplitLayout` com `#aside` = `AuthBrandPanel :stats="LOGIN_STATS"`; `div.w-full.max-w-md`: `BrandLogo class="mb-8"`, `h1` "Crie sua senha", "Por segurança, troque a senha provisória que você recebeu antes de entrar.", `ChangePasswordForm :email :expires-soon :submit :cancel :is-pending` e rodapé de suporte (só com `SUPPORT_URL`, Spec 10 §9). Mesmo layout e painel do login (decisão 25). Hierarquia: `h1` na página, `h2` "Nova senha" no cartão. Título da aba "Crie sua senha · RistoApp" (`meta.title`). Foco inicial em "Nova senha".

## 9. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Token de etapa só em memória, na store do `auth` | Mesmo tratamento do access token (Spec 09); F5 volta ao login (decisão 5) |
| D2 | Validade contada pelo `expires_in`, não pelo `exp` do JWT | O frontend não interpreta tokens (Spec 09 §7.1) e o relógio do aparelho pode estar errado |
| D3 | Erros que encerram a etapa voltam ao login com aviso pelo estado do histórico | É onde o usuário pode agir; e-mail e mensagem não vão para a URL (Spec 12 §9.2) |
| D4 | Confirmação da nova senha | Errar a senha nova custa um pedido ao admin |
| D5 | Campo oculto `autocomplete="username"` | O gerenciador de senhas salva a senha com o e-mail certo |
| D6 | Rota `/nova-senha` com `guestOnly` e `beforeEnter` | Reaproveita a guarda global e barra a rota sem etapa válida |
| D7 | Aviso 60 s antes e volta automática ao login no vencimento | Ninguém fica preso numa tela que só vai falhar |
| D8 | `newPasswordSchema` e `TermsConsentLabel` extraídos do cadastro | Uma regra e um texto para as duas telas que criam senha |

## 10. Ajustes em outras specs

Notas de revisão (já registradas nas specs): **Spec 09** (`authService.login` devolve `LoginResponse`; `authService.changePassword` com `skipAuthRefresh`; `passwordChallenge` na store, limpo por `setSession` e `clearSession`), **Spec 10** (`useLogin` leva a `change-password`; `toFeedback` trata `TEMPORARY_PASSWORD_EXPIRED`; `readLoginPrefill` lê também o `notice`, exibido como alerta e lido uma vez; `/nova-senha` no `FALLBACK_PATHS`), **Spec 11** (regra de senha em `password.schema.ts` e rótulo dos termos em `TermsConsentLabel.vue`, sem mudança visível), **Spec 12** (nova rota `change-password`, `/nova-senha`, `guestOnly`, com `beforeEnter`). `specs/auth/README.md`: rota `/nova-senha` no mapa de telas do frontend, se houver (R2: não há).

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
