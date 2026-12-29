# Spec 10 — Tela de Login

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 3; um critério aguarda conferência manual |
| Camada       | Frontend (Vue 3 + TypeScript)                             |
| Dependências | Spec 05 (API de login), Spec 09 (sessão), UI-01 (componentes) |
| Bloqueia     | Spec 12 (rotas e guardas)                                 |
| Referência   | Frame "Login Administrativo (Light)" do Figma. O SVG que ficava em `.agent/docs/auth/figma/` foi removido do repositório; ver [`figma/README.md`](../../../docs/auth/figma/README.md) |

> **Revisão 6 (2026-12-12) — Auth 21:** "Esqueci minha senha" leva sempre a `/recuperar-senha`; `VITE_PASSWORD_HELP_URL` e `PASSWORD_HELP_URL` saem (a Revisão 1, item 2, fica superada) e o caso 33 passa a ser o caso 40 da [Auth 21](./SPEC-21-FRONT-PASSWORD-RESET-AUTH.md). O aviso do histórico aceita `noticeTone` (`neutral` ou `success`).
>
> **Revisão 5 (2026-12-12) — recuperação de senha ([Auth 19](./SPEC-19-PASSWORD-RESET-AUTH.md)):** o backend da recuperação por código (só admins) existe. O link "Esqueci minha senha" continua levando ao suporte até a [Auth 21](./SPEC-21-FRONT-PASSWORD-RESET-AUTH.md), que o troca por `/recuperar-senha` e retira o `VITE_PASSWORD_HELP_URL`.
>
> **Revisão 4 (2026-10-01) — troca de senha ([Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md)):** `useLogin` leva à rota `change-password` quando `next_step = "change_password"`; `toFeedback` trata `TEMPORARY_PASSWORD_EXPIRED`; `readLoginPrefill` passa a devolver `{ email, notice }` (o `notice` é exibido como alerta e lido uma vez); `/nova-senha` entra no `FALLBACK_PATHS`.
>
> **Revisão 3 (2026-09-25) — validação do formulário (bug do teste ponta a ponta da Spec 12; correção aprovada):** com `validators: { onBlur, onSubmit }` no nível do formulário, sair de um campo valida o formulário inteiro e grava erro em **todos** os campos (ex.: "Informe sua senha." com a senha ainda vazia); o erro só sai quando o campo perde o foco de novo e o TanStack Form bloqueia o envio (`canSubmit`) enquanto houver erro, então no fluxo e-mail → Tab → senha → Enter o login não enviava. **Agora:** `validators: { onChange, onSubmit }` (erros sempre atualizados) e a mensagem só aparece depois que o campo perdeu o foco (`isBlurred`) ou houve tentativa de envio. O comportamento visto é o descrito abaixo; muda só o mecanismo. Os testes de componente passaram a simular o preenchimento real (com `blur`).
>
> **Revisão 2 (2026-09-24) — fidelidade e textos:** (1) textos que a spec não trazia, transcritos do Figma e aprovados: citação, texto de apoio e rodapé de suporte (em `constants.ts`); (2) foto servida por `<picture>` com `<source media="(min-width: 1024px)">` (o `loading="lazy"` dentro de `display:none` ainda baixava a foto no Chrome, conferido pela Performance API); (3) medidas do Figma (comparação numérica em 1280×1024): subtítulo da página 16 px, título do cartão 18 px semibold, subtítulo do cartão 14 px, rodapé de suporte 12 px; o checkbox recebe margens negativas para voltar ao espaçamento do Figma sem reduzir a área de toque de 44 px; estrela do selo preenchida; (4) ajustes nos componentes base aprovados (UI-01, R5): padding do `BaseCard` md, divisória do cabeçalho em `slate-100`, `BaseBadge` com `size` (`sm`/`md`) e selo neutro sem borda. Diferenças restantes (cartão 6 px mais baixo, checkbox e botão 4 px acima) vêm dos campos de 44 px (UI-01 D1).
>
> **Revisão 1 (2026-09-24) — decisões do usuário na implementação:** (1) **Foto do painel:** o usuário forneceu o original (`shared/assets/brand/login-panel.svg`, SVG de 18 MB com PNG 3948×2151); o `login-panel.webp` foi gerado dele (faixa central do Figma, *cover*, 33%–67% da largura, 1280×2048, WebP q0,8, 96 KB); o original não é importado pelo código; licença de uso pendente (§7). (2) **"Esqueci minha senha":** nova variável opcional `VITE_PASSWORD_HELP_URL` (link completo com a mensagem pronta); sem ela usa `VITE_SUPPORT_URL`; sem as duas o link some. (3) **Storybook:** o router do `.storybook/preview.ts` ganha rotas vazias `login`, `register` e `home`. Além disso: o preenchimento do e-mail pelo estado do histórico (Spec 12 §9.2, citado no §4.1.1) é implementado aqui; as mensagens do `redirectSchema` (nunca exibidas) passam para inglês (`AGENT.md` §7); os campos recebem `name="email"` e `name="password"` (levam o foco ao campo com erro); a interface `BrandStat` fica em `types.ts` (o `constants.ts` a usa e não pode importar de componente, regra de frontend §3).

## 1. Objetivo

Tela de login do Figma: formulário com e-mail, senha e "Lembrar de mim", validação com zod, envio pelo `authService` (Spec 09), tratamento de todos os erros da API (Spec 05) e redirecionamento ao entrar.

## 2. Escopo

**Dentro:** schema zod do formulário; schema zod do parâmetro `redirect` da URL (reaproveitado pela Spec 12); composable `useLogin`; componentes `LoginForm` e `AuthBrandPanel`; layout `AuthSplitLayout`; `LoginView`; destino dos links "Esqueci minha senha", "Cadastre seu restaurante" e "Fale com o suporte".

**Fora:** rotas, guardas e restauração da sessão no F5 (Spec 12; esta spec supõe as rotas com nome `login`, `register` e `home`); tela de cadastro (Spec 11); recuperação de senha (pós-MVP); testes ponta a ponta no navegador (§11).

## 3. Estrutura de arquivos

| Arquivo | Ação |
|---------|------|
| `frontend/src/env.d.ts` | alterar (`VITE_SUPPORT_URL`, `VITE_PASSWORD_HELP_URL`, R1) |
| `frontend/src/shared/assets/login-panel.webp` | criar (foto do painel, do Figma) |
| `frontend/src/shared/layout/AuthSplitLayout.vue` | criar (pasta `layout/`: este + `PublicLayout` da Spec 11) |
| `frontend/src/features/auth/components/AuthBrandPanel.vue`, `LoginForm.vue` | criar |
| `frontend/src/features/auth/composables/useLogin.ts` | criar (pasta: `useLogin` + `useRegister` da Spec 11) |
| `frontend/src/features/auth/schemas/login.schema.ts`, `redirect.schema.ts` | criar (junto de `session.schema.ts`, Spec 09) |
| `frontend/src/features/auth/constants.ts` | criar (links de suporte e textos de marketing) |
| `frontend/src/features/auth/views/LoginView.vue` | criar (pasta: `LoginView` + `RegisterView` da Spec 11) |

| Arquivo | Faz | Não faz |
|---------|-----|---------|
| `LoginView.vue` | Monta layout, painel e formulário | Lógica de formulário ou de API |
| `LoginForm.vue` | Campos, validação, exibição de erros, foco | Chamar API, navegar |
| `useLogin.ts` | Chama o serviço, grava a sessão, navega, traduz erros da API | Renderizar |
| `login.schema.ts` | Regras de validação do formulário | — |
| `AuthBrandPanel.vue` | Painel escuro com foto, citação e estatísticas | — |
| `AuthSplitLayout.vue` | Duas colunas no desktop, uma no celular | Conteúdo |

## 4. Schemas

### 4.1. Formulário — `schemas/login.schema.ts`

`loginFormSchema`: `email` `string.trim().min(1, 'Informe seu e-mail.').regex(/^[^\s@]+@[^\s@]+$/, 'Informe um e-mail válido.')`; `password` `string.min(1, 'Informe sua senha.').max(128, 'A senha pode ter no máximo 128 caracteres.')`; `rememberMe: boolean`. `LoginFormValues = z.infer<...>`; `loginFormDefaults = { email: '', password: '', rememberMe: false }`.

**Por que validar pouco** (motivos da Spec 05 §5; o login só compara credenciais): e-mail só confere `@` com algo antes e depois (`z.email()` recusaria e-mails que o backend aceita no cadastro); senha só não-vazia e limite de 128 como o backend (o mínimo de 8 travaria contas antigas se a política mudar). Campos em padrão TypeScript (`rememberMe`); a conversão para a API (`remember_me`) é do `useLogin`.

### 4.1.1. E-mail preenchido vindo do cadastro

Quando o cadastro detecta e-mail já existente, leva ao login com o e-mail preenchido pelo **estado do histórico** (não pela URL). O `login.schema.ts` ganha `loginPrefillSchema` e `readLoginPrefill`; o `LoginForm` usa o valor como padrão do e-mail e foca a senha. Detalhes na Spec 12 §9.2.

### 4.2. Parâmetro de URL — `schemas/redirect.schema.ts`

Com a sessão caída o usuário vai a `/login?redirect=/estoque/insumos` (Spec 09 §8) e volta depois de entrar. O valor vem da URL: sem validação haveria **redirecionamento aberto** (link legítimo do RistoApp que leva a um site falso após o login).

`redirectSchema` (`string.max(2048)`, três `refine`): começa com `/` ("Destino deve ser um caminho interno."); não começa com `//` nem contém `\` ("Destino externo."); não começa com nenhum de `FALLBACK_PATHS = ['/login', '/cadastro']` (R4 acrescenta `/nova-senha`) ("Destino inválido."). `parseRedirect(raw: unknown): string | null` aceita o formato bruto de `route.query` (array → primeiro item) e devolve o caminho ou `null`.

| Valor de `redirect` | Resultado | Motivo |
|---------------------|-----------|--------|
| `/estoque/insumos?aba=2` | Aceito | Caminho interno |
| `https://site-falso.com` | Recusado | Não começa com `/` |
| `//site-falso.com` | Recusado | O navegador interpreta `//` como outro domínio |
| `/\site-falso.com` | Recusado | Alguns navegadores tratam `\` como `/` |
| `/login` | Recusado | Voltaria à própria tela |
| Ausente ou vazio | `null` | Vai para a página inicial |

## 5. Composable — `composables/useLogin.ts`

`LoginFeedback`: `alert: string | null` (BaseAlert acima dos campos), `fields: Partial<Record<keyof LoginFormValues, string>>` (por campo), `focus: keyof LoginFormValues | null`, `clearPassword: boolean`. `toPayload(values)` → `{ email: values.email.trim(), password, remember_me: rememberMe }`.

`toFeedback(error: ApiError)`:
- `INVALID_CREDENTIALS` → `alert = error.message`, `focus: 'password'`, `clearPassword: true`;
- `ACCOUNT_DISABLED` e `NO_ACTIVE_COMPANY` → `alert = error.message`, `focus: null`, `clearPassword: true`;
- `VALIDATION_ERROR` → `alert: null`, `fields: { email, password }` de `error.fields`, `focus` = `'email'` se há erro de e-mail senão `'password'`, `clearPassword: false`;
- demais → `alert = error.message`, `focus: null`, `clearPassword: false`.

`useLogin()`: `useMutation({ mutationFn: authService.login, gcTime: 0 })`; `submit(values)`: `mutateAsync(toPayload(values))` → `auth.setSession(response)` → `router.replace(parseRedirect(route.query.redirect) ?? { name: 'home' })` → `null`; erro → `toFeedback(toApiError(error))`; `finally` → `mutation.reset()`. Devolve `{ submit, isPending }`.

| # | Decisão | Motivo |
|---|---------|--------|
| C1 | `gcTime: 0` e `mutation.reset()` ao final | O vue-query guarda as `variables` (payload, **com a senha**) no cache e nas DevTools; assim a senha não fica em memória após o envio |
| C2 | Devolve um `LoginFeedback`, não o erro bruto | A tradução "qual erro vai onde" fica num ponto, testável sem montar componente; o `LoginForm` só exibe |
| C3 | Senha apagada após `INVALID_CREDENTIALS`, `ACCOUNT_DISABLED` e `NO_ACTIVE_COMPANY` | Evita reenviar a senha errada e não a deixa no campo em computador compartilhado; o e-mail é mantido |
| C4 | Erro de rede, `INVALID_RESPONSE` e `5xx` mantêm a senha | Não foi erro do usuário: basta clicar de novo |
| C5 | `router.replace`, não `push` | "Voltar" do navegador não deve levar de volta ao login |
| C6 | E-mail enviado só com `trim()` | O backend já converte para minúsculas (Spec 05) |

## 6. Formulário — `components/LoginForm.vue`

### 6.1. Integração com o TanStack Form

Props (só TypeScript, política do zod da Spec 09): `isPending: boolean`; `submit: (values) => Promise<LoginFeedback | null>`. Estado local: `alert`, `serverErrors`. `useForm({ defaultValues: loginFormDefaults, validators: { onChange: loginFormSchema, onSubmit: loginFormSchema } /* R3 */, onSubmit, onSubmitInvalid })`: no envio limpa `alert` e `serverErrors`, oculta a senha (`passwordInput.hide()`), chama `props.submit(value)`; com `feedback` aplica `alert` e `serverErrors`, apaga a senha se `clearPassword` e foca o campo de `feedback.focus`; `onSubmitInvalid` foca o primeiro campo inválido.
- O TanStack Form aceita o schema zod 4 direto (*Standard Schema*), sem adaptador.
- **Quando os erros aparecem:** a validação roda a cada mudança e no envio, mas a mensagem só aparece depois que o campo perdeu o foco ou já houve tentativa de envio (R3); a tela não abre cheia de erros e o erro some assim que o valor fica válido.
- **Erros do servidor por campo** (`serverErrors`) somem assim que o usuário edita aquele campo.

### 6.2. Estrutura

`<form novalidate aria-labelledby="login-title" @submit.prevent="form.handleSubmit()">` com `BaseCard size="md"`:
- **Cabeçalho:** `h2#login-title` "Login Administrativo", subtítulo "Informe suas credenciais para continuar." e `BaseBadge` "Acesso Seguro".
- `BaseAlert v-if="alert" tone="danger" live`.
- **E-mail:** `BaseField label="E-mail" required` + `BaseInput` (`type="email"`, `inputmode="email"`, `autocomplete="username"`, `autocapitalize="none"`, `spellcheck="false"`, `placeholder="nome@exemplo.com"`, `leading-icon=Mail`, `name="email"`).
- **Senha:** `BaseField label="Senha" required`, slot `action` com `BaseLink` "Esqueci minha senha" (`PASSWORD_HELP_URL`; só se houver URL de suporte, R1) + `BasePasswordInput` (`autocomplete="current-password"`, `name="password"`).
- **Lembrar:** `BaseCheckbox` "Lembrar de mim neste dispositivo".
- **Botão:** `BaseButton type="submit" size="lg" block :loading="isPending" :trailing-icon=ArrowRight` "Entrar no sistema".
- **Rodapé:** "Ainda não tem uma conta? **Cadastre seu restaurante**" (`BaseLink :to="{ name: 'register' }"`).

| Atributo | Motivo |
|----------|--------|
| `novalidate` no `<form>` | Desliga os balões nativos (aparência e idioma diferentes do sistema) |
| `autocomplete="username"` no e-mail | Valor que os gerenciadores de senha usam para associar e-mail e senha (`"email"` também funciona; `"username"` é o recomendado quando o e-mail é o login) |
| `autocomplete="current-password"` | O navegador oferece a senha salva, em vez de sugerir uma nova |
| `autocapitalize="none"` e `spellcheck="false"` | Teclado do celular não capitaliza nem sublinha o e-mail |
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

O alerta usa `live` (`role="alert"`): leitores de tela anunciam o erro mesmo sem mover o foco.

## 7. Painel da marca — `components/AuthBrandPanel.vue`

Painel escuro à esquerda: logo, selo, citação, texto de apoio e estatísticas. Props: `stats?: BrandStat[]` (`BrandStat { value, label }`, em `types.ts`, R1).

| Elemento | Implementação |
|----------|---------------|
| Fundo | `login-panel.webp` com `mix-blend-mode: luminosity` a 40%, sobre `slate-950`, com o degradê e os dois círculos desfocados do Figma; foto decorativa, `alt=""` |
| Logo | `BrandLogo variant="on-dark"` |
| Selo | `BaseBadge tone="inverse" uppercase :icon="Star"` — "Alto padrão de mercado" |
| Citação | `<blockquote>` em `font-display` (Playfair Display), branco |
| Texto de apoio | `text-slate-400` sobre `slate-950` (contraste 7,9:1) |
| Estatísticas | `<dl>` com `<dt>`/`<dd>`, só renderizada se `stats` tiver itens |

**Foto:** exportar em **WebP, 1280 px de largura** (cobre o painel de 640 px em alta densidade), meta < 150 KB; **confirmar a licença de uso** antes de publicar (se veio de banco de imagens); como o painel só aparece em telas largas (§8), a foto não é baixada no celular se aplicada por CSS em `@media (min-width: 1024px)` ou `<img loading="lazy">` em `hidden lg:block` (R2: na prática `<picture>` com `<source media>`).

**Estatísticas ("+1.200 restaurantes ativos", "99.9% sincronização"):** ficam em `constants.ts` e **só aparecem depois que o negócio confirmar que são verdadeiras** (número inventado em login é publicidade enganosa pelo CDC). Até lá `LOGIN_STATS` é lista vazia e o bloco não aparece.

## 8. Layout — `shared/layout/AuthSplitLayout.vue`

`<div class="min-h-dvh lg:grid lg:grid-cols-2">` com `<aside class="hidden lg:block">` (slot `aside`) e `<main class="flex min-h-dvh flex-col items-center justify-center bg-background px-4 py-10 sm:px-6">` (slot padrão).

| Largura | Comportamento |
|---------|---------------|
| ≥ 1024 px (`lg`) | Duas colunas, como no Figma |
| < 1024 px | Só o formulário, com o `BrandLogo` padrão acima do título |

O corte em 1024 px mantém duas colunas em tablets na horizontal e só o formulário em tablets na vertical e celulares. `min-h-dvh`, não `min-h-screen` (no celular `100vh` inclui a barra de endereço e empurra o botão para fora). O layout fica em `shared` (não sabe de autenticação; recebe painel e conteúdo por slots; serve a outras telas públicas).

## 9. Links da tela

| Link | Destino |
|------|---------|
| "Cadastre seu restaurante" | Rota `register` (Spec 11) |
| "Esqueci minha senha" | Canal de suporte, com mensagem pronta pedindo redefinição |
| "Fale com o suporte" (rodapé) | Canal de suporte |

"Esqueci minha senha" no MVP: a recuperação por e-mail ficou para depois; das duas opções (esconder ou levar ao suporte) esta spec **leva ao suporte** (esconder deixaria o usuário sem saída); a redefinição é manual pelo suporte. O endereço vem de variável de ambiente (o canal pode mudar sem nova versão): `env.d.ts` ganha `readonly VITE_SUPPORT_URL?: string` (e `VITE_PASSWORD_HELP_URL`, R1); `features/auth/constants.ts`: `SUPPORT_URL = import.meta.env.VITE_SUPPORT_URL || null` e `LOGIN_STATS: BrandStat[] = []` (só números confirmados, §7). **Sem `VITE_SUPPORT_URL`, os dois links de suporte não aparecem** (melhor sem link que com link quebrado).

## 10. Tela — `views/LoginView.vue`

`AuthSplitLayout` com `#aside` = `AuthBrandPanel :stats="LOGIN_STATS"`; conteúdo em `div.w-full.max-w-md`: `BrandLogo class="mb-8"` (aparece nas duas larguras, como no Figma; no desktop também no painel), `h1` "Bem-vindo de volta!", "Acesse sua conta para gerenciar seu restaurante.", `LoginForm :submit :is-pending` (de `useLogin()`) e rodapé de suporte (só com `SUPPORT_URL`). Título da página `document.title = 'Entrar | RistoApp'` pela rota (`meta.title`, Spec 12). Hierarquia: `h1` na página, `h2` "Login Administrativo" no cartão.

### 10.1. Textos a revisar

| Texto atual | Observação |
|-------------|------------|
| "Login Administrativo" | Estoquistas e cozinheiros também entram aqui e podem achar que estão no lugar errado. Sugestão: "Acesso ao sistema" |
| Estatísticas do painel | Ver §7 |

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