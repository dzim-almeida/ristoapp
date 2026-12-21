# Spec 11 — Tela de Cadastro de Restaurante

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 6                        |
| Camada       | Frontend (Vue 3 + TypeScript)                             |
| Dependências | Spec 04 (API de cadastro), Spec 09 (sessão), Spec 10 (padrões de formulário), UI-01 (componentes) |
| Bloqueia     | Spec 12 (rotas e guardas)                                 |
| Referência   | Frame "Cadastro de Restaurante (Light)" do Figma. O SVG que ficava em `.agent/docs/auth/figma/` foi removido do repositório; ver [`figma/README.md`](../../../docs/auth/figma/README.md) |

> **Revisão 6 (2026-10-02) — exemplos sem dados pessoais (pedido do usuário, branch `feat/auth`):** os placeholders do nome e do e-mail usavam o nome do usuário; passam a `Ex: Helena Martins` e `helena@seurestaurante.com` (dona fictícia do restaurante de exemplo do cadastro de membro, Team 05 R3, `@seurestaurante.com`). O e-mail usa só o primeiro nome porque divide a linha com o telefone (`nome.sobrenome` não caberia: 298 px de texto em 239 px livres a 1280 px). Dados de teste e stories que repetiam nome e e-mail foram trocados. As R4 e R5 vieram do `feat/team` (Auth 15 e Team 04).
>
> **Revisão 5 (2026-10-01) — [Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md):** `PHONE_MASK` passa para `shared/utils/phone.ts` (com `formatPhone`); o `constants.ts` do `auth` reexporta, sem mudança no cadastro.
>
> **Revisão 4 (2026-10-01) — reuso ([Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md)):** a regra de senha vai para `password.schema.ts` e o rótulo dos termos para `TermsConsentLabel.vue`, sem mudança visível.
>
> **Revisão 3 (2026-09-25) — validação do formulário:** mesma correção da Spec 10 R3 (`onChange` + `onSubmit`, erro exibido após sair do campo ou tentar enviar). Aqui era mais grave: o checkbox dos termos não chama `handleBlur`, então o erro gravado enquanto desmarcado nunca saía e "Concluir cadastro" não enviava mais, mesmo com a caixa marcada.
>
> **Revisão 2 (2026-09-24) — implementação:** (1) `RegisterFeedback` ganha `code` (código da API): o atalho "Fazer login" aparece só em `EMAIL_ALREADY_REGISTERED`, sem depender do texto da mensagem. (2) `PHONE_MASK` vai como opções do `maska` (`{ mask: [...] }`; a diretiva não aceita array direto). (3) **Medidas do Figma** (1280×1171): cartão `lg` com padding 32 px, cabeçalho de seção com texto alinhado ao topo do ícone e divisória 10 px abaixo (`BaseSectionHeader`, token `divider`), 20 px entre a divisória e o primeiro rótulo, 16 px entre campos, 44 px entre seções, nome fantasia e CNPJ em 10:7; checkbox com margens negativas, como no login. Topo do cartão, ícone da seção e primeiro campo coincidem com o Figma (Δ ≤ 1 px); o desvio restante (até +18 px no botão) vem dos campos de 44 px (UI-01 D1, +3 px por linha) e do quadro de ambiente, 5 px mais alto (texto aprovado diferente, 14 px). (4) A tela é montada na story `Auth/RegisterView` (a rota vem na Spec 12).
>
> **Revisão 1 (2026-09-24) — decisões do usuário na implementação:** (1) **Quadro de ambiente:** texto proposto na §10 aprovado ("Ambiente exclusivo do seu restaurante", selo `ISOLADO`). (2) **Textos transcritos do Figma** e aprovados: placeholders (`Ex: Carlos André Silveira`, `carlos@seurestaurante.com`, `(11) 98765-4321`, `Ex: Bistrô & Trattoria Bella`, `00.000.000/0001-00`; nome e e-mail trocados pela R6) e o rótulo do aceite ("Eu aceito expressamente os Termos de uso e a Política de privacidade do RistoApp."). (3) **Tokens** novos no `style.css`: `strength-weak` (`#EF4444`), `strength-fair` (`#F59E0B`) e `glow` (`#E11D48`, degradê do fundo); o nível forte usa `success`. Sem `VITE_TERMS_URL`/`VITE_PRIVACY_URL` (dev e testes) os nomes dos documentos aparecem como texto, sem link; o build de produção falha sem elas (`vite.config.ts`, §9). As constantes de máscara e o mapa de campos da API ficam em `constants.ts`.

## 1. Objetivo

Tela "Comece sua jornada digital": cadastro do responsável e do restaurante em um formulário, com máscaras de telefone e CNPJ (inclusive alfanumérico), medidor de força da senha, aceite dos termos e entrada automática no sistema ao concluir.

## 2. Escopo

**Dentro:** schema zod do formulário (espelha as regras do backend, Spec 03); validação de CNPJ e telefone no frontend (`shared/utils/`); `useRegister`; `RegisterForm` e `PasswordStrengthMeter`; `PublicLayout`; `RegisterView`; novo texto do quadro "Ambiente Multi-tenant Dedicado".

**Fora:** rotas e guardas (Spec 12; supõe as rotas `login`, `register` e `home`); conteúdo dos Termos e da Política de Privacidade (documentos jurídicos, §9); confirmação de e-mail (pós-MVP).

## 3. Estrutura de arquivos

| Arquivo | Ação |
|---------|------|
| `frontend/vite.config.ts` | alterar (build de produção falha sem os links dos termos, §9) |
| `frontend/src/env.d.ts` | alterar (`VITE_TERMS_URL`, `VITE_PRIVACY_URL`) |
| `frontend/src/shared/layout/PublicLayout.vue` | criar (`AuthSplitLayout.vue` já existe, Spec 10) |
| `frontend/src/shared/assets/style.css` | alterar (tokens do medidor e do degradê, R1) |
| `frontend/src/shared/utils/cnpj.ts`, `phone.ts` | criar (o marcador `shared/utils.ts` vira a pasta `utils/`) |
| `frontend/src/features/auth/components/PasswordStrengthMeter.vue`, `RegisterForm.vue` | criar |
| `frontend/src/features/auth/composables/useRegister.ts` | criar |
| `frontend/src/features/auth/schemas/register.schema.ts` | criar |
| `frontend/src/features/auth/constants.ts` | alterar (links dos termos) |
| `frontend/src/features/auth/utils.ts` | criar (cálculo da força da senha; arquivo único) |
| `frontend/src/features/auth/views/RegisterView.vue` | criar |

## 4. Validação de CNPJ e telefone — `shared/utils/`

Mesmas regras do backend (Spec 03 §8) em TypeScript: o usuário vê o erro ao sair do campo e frontend e backend nunca discordam. Funções puras, sem zod (política da Spec 09); os schemas as chamam. Ficam em `shared` (cadastro de fornecedores etc. também usarão).

### 4.1. `cnpj.ts`

`FORMAT = /^[0-9A-Z]{12}[0-9]{2}$/`; pesos `W1 = [5,4,3,2,9,8,7,6,5,4,3,2]`, `W2 = [6, ...W1]`. `normalizeCnpj(value)`: remove `[.\-/\s]` e põe em maiúsculas. `dv(base, weights)`: soma de `(charCode − 48) × peso`; resto por 11: `< 2` → `'0'`, senão `11 − resto`. `isValidCnpj(value)` (espera valor normalizado): formato inválido ou todos os caracteres iguais → `false`; confere os dois DVs (o 2º calculado sobre os 12 caracteres + 1º DV). Aceita numérico e alfanumérico.

**Não usar o `cpf-cnpj-validator`** (já no `package.json`) para CNPJ: não há garantia de que a versão valide o formato alfanumérico (em uso desde julho de 2026), e recusar CNPJ válido impede o cadastro. Se o pacote não for usado em outro lugar, pode ser removido.

### 4.2. `phone.ts`

`normalizePhone(value)`: só dígitos; com 12 ou 13 dígitos começando em `55`, remove o `55`. `isValidPhone(value)` (espera valor normalizado): 10 ou 11 dígitos; DDD sem o dígito `0`; número de 9 dígitos começa com `9`; número de 8 dígitos começa com `2`, `3`, `4` ou `5`.

## 5. Schema — `schemas/register.schema.ts`

`PASSWORD_MIN = 8`, `PASSWORD_MAX = 128`. `registerFormSchema`:
- `name`: `trim`, min 3 ("Informe seu nome completo."), max 150 ("O nome pode ter no máximo 150 caracteres.").
- `email`: `trim`, min 1 ("Informe seu e-mail."), max 255 ("O e-mail pode ter no máximo 255 caracteres."), `.pipe(z.email({ pattern: z.regexes.unicodeEmail, error: 'Informe um e-mail válido.' }))`.
- `phone`: min 1 ("Informe o telefone do responsável."); `refine(isValidPhone(normalizePhone(v)))` ("Telefone inválido. Informe DDD e número.").
- `password`: min 8 ("A senha precisa ter pelo menos 8 caracteres."), max 128 ("A senha pode ter no máximo 128 caracteres."), `refine(v.trim().length > 0)` ("A senha não pode ser composta só de espaços.") (R4: movida para `password.schema.ts`).
- `tradeName`: `trim`, min 2 ("Informe o nome fantasia do restaurante."), max 150 ("O nome fantasia pode ter no máximo 150 caracteres.").
- `cnpj`: min 1 ("Informe o CNPJ."); `refine(isValidCnpj(normalizeCnpj(v)))` ("CNPJ inválido.").
- `acceptTerms`: `boolean().refine(v => v)` ("Para continuar, aceite os Termos de uso e a Política de privacidade.").

`RegisterFormValues = z.infer<...>`; `registerFormDefaults`: strings vazias e `acceptTerms: false`.

**Paridade com o backend:**

| Campo | Frontend | Backend (Spec 03) |
|-------|----------|-------------------|
| Nome | 3–150, sem espaços nas pontas | `PersonName`: 3–150 |
| E-mail | Formato com suporte a acentos, até 255 | `EmailStr` + minúsculas, `VARCHAR(255)` |
| Telefone | Mesmas regras de DDD e dígitos | `BRPhone` |
| Senha | 8–128, não só espaços | `Password`: 8–128, não só espaços |
| Nome fantasia | 2–150 | `TradeName`: 2–150 |
| CNPJ | Mesmo algoritmo, numérico e alfanumérico | `CNPJ` |
| Termos | Precisa ser `true` | `Literal[True]` |

- **E-mail com `z.regexes.unicodeEmail`:** o `z.email()` padrão recusa e-mails com acento que o backend aceita; como no login (Spec 10), o frontend não pode ser mais restritivo que o backend.
- Mudou uma regra no backend, muda aqui também; o backend é a fonte da verdade (divergência que escape vira `422`, §6).

## 6. Composable — `composables/useRegister.ts`

Mesmo desenho do `useLogin` (Spec 10 §5).
- `API_TO_FORM`: `name`→`name`, `email`→`email`, `phone`→`phone`, `password`→`password`, `trade_name`→`tradeName`, `cnpj`→`cnpj`, `accept_terms`→`acceptTerms`. `FIELD_ORDER` = ordem dos campos na tela (`name, email, phone, password, tradeName, cnpj, acceptTerms`), usada para focar o primeiro campo com erro.
- `toPayload(values)`: `name` e `email` com `trim`; `phone: normalizePhone(...)`; `password`; `trade_name` com `trim`; `cnpj: normalizeCnpj(...)`; `accept_terms: true`.
- `toFeedback(error)`: converte `error.fields` pelo `API_TO_FORM`; `alert = error.message` se não houver campo mapeado, senão `null`; `focus` = primeiro de `FIELD_ORDER` com erro; R2: `RegisterFeedback.code` (código da API).
- `useRegister()`: `useMutation({ mutationFn: authService.register, gcTime: 0 })`; `submit(values)`: `setSession(await mutateAsync(toPayload(values)))` → `router.replace({ name: 'home' })` → `null`; erro → `toFeedback(toApiError(error))`; `finally` → `mutation.reset()` (mesma proteção da Spec 10 contra a senha no cache do vue-query).

| Erro da API | Onde aparece | Senha |
|-------------|--------------|-------|
| `409 EMAIL_ALREADY_REGISTERED` | Abaixo do campo de e-mail | Mantida |
| `409 CNPJ_ALREADY_REGISTERED` | Abaixo do campo de CNPJ (a mensagem já orienta falar com o suporte) | Mantida |
| `422` com campos | Abaixo de cada campo, nomes convertidos (`trade_name` → `tradeName`) | Mantida |
| Rede, `5xx`, resposta fora do contrato | Alerta acima do formulário | Mantida |

**A senha é mantida em todos os casos** (ao contrário do login): nenhum erro aqui é "senha errada"; redigitar seria só atrito. **`409 EMAIL_ALREADY_REGISTERED` ganha atalho:** abaixo da mensagem do campo, o link "Fazer login" leva ao login com o e-mail preenchido pelo **estado do histórico** (`router.push({ name: 'login', state: { email } })`), não pela URL (não fica no histórico nem nos logs de acesso); o login o valida com zod antes de preencher (Spec 12 §9.2).

## 7. Medidor de força — `components/PasswordStrengthMeter.vue`

### 7.1. Cálculo — `features/auth/utils.ts`

Sem biblioteca (o `zxcvbn` pesa ~800 KB, desproporcional para uma indicação visual). `StrengthLevel = 0|1|2|3|4`; `passwordStrength(password, context: string[] = [])`: vazia → 0; < 8 caracteres → 1; contém palavra de `COMMON = ['123456','12345678','senha','password','qwerty','abc123','ristoapp','restaurante']` ou um item de `context` (trim, minúsculo, ≥ 3 caracteres) → 1; senão `classes` = quantas de `[a-z]`, `[A-Z]`, `\d`, `[^A-Za-z0-9]` ocorrem; `score = 1`, `+1` se ≥ 12 caracteres, `+1` se `classes ≥ 2`, `+1` se `classes ≥ 3` ou ≥ 16 caracteres; máximo 4.
- `context` recebe o nome, a parte do e-mail antes do `@` e o nome fantasia (senha com esses dados = fraca).
- A heurística **não bloqueia** nada (senha "fraca" de 8 caracteres é aceita pelo backend); o bloqueio é só o do schema (§5). Frases longas são valorizadas (16+ sobem de nível sem símbolos), na lógica do NIST da Spec 03.

### 7.2. Exibição

| Nível | Barras | Cor | Texto |
|-------|--------|-----|-------|
| 0 (vazio) | 0 | — | (sem texto) |
| 1 | 1 | `red-500` | Fraca |
| 2 | 2 | `amber-500` | Média |
| 3 | 3 | `emerald-500` | Forte |
| 4 | 4 | `emerald-500` | Muito forte |

O Figma mostra 3 barras verdes e "Forte" (nível 3). Props: `password: string`, `context?: string[]`.

**Acessibilidade:** barras decorativas (`aria-hidden="true"`); a informação está no **texto**, que não depende de cor, em região `aria-live="polite"` com "Força da senha: Forte" (muda só quando o **nível** muda, não a cada tecla); texto em `slate-500` ou mais escuro (UI-01 D4); o verde `emerald-500` tem contraste 2,5:1 com o branco, aceitável porque as barras não são a única forma de informar.

## 8. Formulário — `components/RegisterForm.vue`

Mesma integração com o TanStack Form da Spec 10 §6.1: validação ao mudar e no envio (R3), erros exibidos só depois de tocar o campo ou tentar enviar, erros do servidor somem ao editar o campo.

### 8.1. Campos

| Rótulo | Componente | Ícone | Atributos |
|--------|------------|-------|-----------|
| Nome completo | `BaseInput` | `IdCard` | `autocomplete="name"`, `autocapitalize="words"` |
| E-mail de contato | `BaseInput` | `Mail` | `type="email"`, `inputmode="email"`, `autocomplete="email"`, `autocapitalize="none"`, `spellcheck="false"` |
| Telefone do responsável | `BaseInput` | `Phone` | `type="tel"`, `inputmode="tel"`, `autocomplete="tel-national"`, máscara (8.2) |
| Senha de acesso | `BasePasswordInput` + `PasswordStrengthMeter` | `Lock` | `autocomplete="new-password"`, `hint="Mínimo de 8 caracteres"` |
| Nome fantasia do restaurante | `BaseInput` | `Utensils` | `autocomplete="organization"` |
| Número do CNPJ | `BaseInput` | `Landmark` | `monospace`, `inputmode="text"`, `autocapitalize="characters"`, `spellcheck="false"`, máscara (8.2) |
| Aceite dos termos | `BaseCheckbox` | — | Rótulo com os dois links (§9) |

`autocomplete="new-password"` faz o navegador sugerir senha forte e salvá-la com o e-mail (oposto do login). Campos em duas colunas (e-mail/telefone, nome fantasia/CNPJ) viram uma coluna abaixo de 640 px (`sm`).

### 8.2. Máscaras (`maska`)

`PHONE_MASK = ['(##) ####-####', '(##) #####-####']` (o `maska` escolhe a que cabe: fixo `(85) 3412-5678`, celular `(11) 98765-4321`; R2: passada como `{ mask: [...] }`; R5: movida para `shared/utils/phone.ts`). `CNPJ_MASK = { mask: 'SS.SSS.SSS/SSSS-##', tokens: { S: { pattern: /[0-9A-Za-z]/, transform: c => c.toUpperCase() } } }` (12 primeiras posições aceitam letras e números em maiúsculas; os 2 últimos, só números). **`inputmode="text"` no CNPJ, não `numeric`** (teclado numérico não permitiria letras do CNPJ alfanumérico). O valor com máscara fica no formulário; o `useRegister` remove a máscara antes de enviar.

### 8.3. Estrutura

`<form novalidate aria-labelledby="register-title">` com `BaseCard size="lg" as="section"`:
- `BaseAlert tone="danger" live` (só com erro geral);
- `BaseSectionHeader icon=UserRound` "Dados do responsável" / "Credenciais para login do administrador principal": Nome completo; E-mail de contato | Telefone do responsável; Senha de acesso + medidor;
- `BaseSectionHeader icon=Store` "Dados da empresa" / "Identificação jurídica e comercial da operação", `#aside` com `BaseBadge shape="pill"` "Fiscal": Nome fantasia | CNPJ;
- `BaseAlert tone="neutral"` (quadro de ambiente, §10); `BaseCheckbox` do aceite; `BaseButton type="submit" size="lg" block :trailing-icon="ArrowRight"` "Concluir cadastro"; rodapé "Dúvidas no processo de credenciamento? Falar com o suporte" (só com `VITE_SUPPORT_URL`, Spec 10 §9).

Cabeçalhos de seção em `h2`, abaixo do `h1` da página.

## 9. Termos de Uso e Política de Privacidade

O aceite é o consentimento registrado no backend (`terms_accepted_at` e `terms_version`, Spec 04): **só vale se o usuário puder ler o que aceita.** `env.d.ts` ganha `VITE_TERMS_URL: string` e `VITE_PRIVACY_URL: string` (além de `VITE_SUPPORT_URL?`).
- Links abrem em **nova aba** (`BaseLink` com `external`; na mesma aba o usuário perderia o que preencheu).
- **Obrigatórias em produção:** diferente do suporte, estes links não podem sumir (o checkbox pediria aceite de documentos inexistentes); o build de produção falha se vazias (checagem no `vite.config.ts`).
- Os documentos precisam existir e estar publicados antes do lançamento, com versão correspondente ao `TERMS_VERSION` do backend (Spec 04 §6.1).

## 10. Quadro "Ambiente Multi-tenant Dedicado"

O texto do Figma não corresponde ao sistema:

| O Figma diz | O que o sistema faz |
|-------------|---------------------|
| "provisiona um banco de dados independente" | Todos os restaurantes ficam no mesmo banco, separados pelo `company_id` (Spec 08) |
| "criptografia de ponta a ponta" | Criptografia em trânsito (HTTPS), não de ponta a ponta |
| "Dedicado" | Ambiente compartilhado, com isolamento lógico |

Prometer isso pode ser questionado como publicidade enganosa (CDC) e contraria a transparência da LGPD; "Multi-tenant" é termo técnico que o dono de restaurante não precisa conhecer.

**Texto proposto (aprovado na R1):** **"Ambiente exclusivo do seu restaurante"** `ISOLADO` — "Os dados do seu restaurante ficam separados dos demais clientes do RistoApp. Seu login será o de **gestor administrador**, com acesso total ao sistema." "Isolado" continua verdadeiro (isolamento por `company_id` em todas as consultas, Spec 08). O texto final precisa de aprovação de quem responde pelo produto; o componente (`BaseAlert` neutro com `BaseIconTile` de escudo e selo) não muda.

## 11. Layout — `shared/layout/PublicLayout.vue`

Barra superior branca com o logo à esquerda e slot à direita; conteúdo centralizado sobre o fundo `background` com o degradê radial do Figma; largura máxima do conteúdo 672 px.

| Slot | Uso nesta tela |
|------|----------------|
| `header-actions` | "Já gerencia um restaurante? **Fazer login** →" |
| `default` | Título, subtítulo e formulário |

Abaixo de 640 px o texto "Já gerencia um restaurante?" some e fica só "Fazer login". O logo leva ao login (`BaseLink` envolvendo o `BrandLogo`).

## 12. Tela — `views/RegisterView.vue`

`PublicLayout` com `#header-actions` (link para login), `h1` "Comece sua jornada digital", "Configure sua conta administrativa e ative o ambiente do seu restaurante." e `RegisterForm :submit :is-pending` (de `useRegister()`). Título da página `Cadastro | RistoApp` (`meta.title`, Spec 12). Após o sucesso, `home` com `replace` (o "Voltar" não reabre o formulário preenchido).

## 13. Critérios de aceite

- [x] A tela reproduz o Figma em 1280 px, com as correções da UI-01 e o texto novo do quadro de ambiente (após aprovação).
- [x] Abaixo de 640 px, os campos em duas colunas viram uma, sem rolagem horizontal.
- [x] Todas as regras do schema batem com a tabela de paridade da seção 5.
- [x] CNPJ numérico e alfanumérico são aceitos; CNPJ com dígito verificador errado mostra "CNPJ inválido." ao sair do campo.
- [x] A máscara do CNPJ aceita letras nas 12 primeiras posições, converte para maiúsculas e só aceita números nos 2 últimos.
- [x] A máscara do telefone se adapta a fixo e celular.
- [x] O payload enviado tem telefone e CNPJ sem máscara e os nomes de campo da API.
- [x] O medidor mostra o nível e o texto correspondente; senhas com nome, e-mail ou nome fantasia aparecem como "Fraca".
- [x] O medidor anuncia a mudança de nível sem repetir a cada tecla.
- [x] E-mail já cadastrado mostra o erro no campo e o atalho "Fazer login", que leva o e-mail pelo estado do histórico (não pela URL).
- [x] CNPJ já cadastrado mostra o erro no campo.
- [x] Após qualquer erro, o foco vai para o primeiro campo com erro, e a senha é mantida.
- [x] Os links dos termos abrem em nova aba; o build de produção falha sem `VITE_TERMS_URL` e `VITE_PRIVACY_URL`.
- [x] Após sucesso, a sessão é gravada e a navegação vai para `home` com `replace`.
- [x] A senha não permanece no cache do vue-query.
- [x] O `cpf-cnpj-validator` não é usado para validar CNPJ.
- [x] `@storybook/addon-a11y` sem violações nas stories do `RegisterForm` e do `PasswordStrengthMeter`.

## 14. Casos de teste

### `shared/utils/cnpj.ts` e `phone.ts`

Os mesmos casos da Spec 03 (seção 12, casos 23 a 36), para garantir que frontend e backend concordam.

| #  | Entrada | Resultado esperado |
|----|---------|--------------------|
| 01 | `normalizeCnpj("12.abc.345/01de-35")` | `"12ABC34501DE35"` |
| 02 | `isValidCnpj("12ABC34501DE35")` | `true` |
| 03 | `isValidCnpj("11222333000181")` | `true` |
| 04 | `isValidCnpj("11222333000182")` | `false` |
| 05 | `isValidCnpj("00000000000000")` | `false` |
| 06 | `normalizePhone("+55 85 98765-4321")` | `"85987654321"` |
| 07 | `isValidPhone("8534125678")` | `true` |
| 08 | `isValidPhone("11887654321")` | `false` |
| 09 | `isValidPhone("0198765432")` | `false` |

### `schemas/register.schema.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 10 | Todos os campos válidos | Válido |
| 11 | Nome com 2 caracteres | "Informe seu nome completo." |
| 12 | E-mail `"joão@restaurante.com.br"` | Válido |
| 13 | E-mail `"carlos@"` | "Informe um e-mail válido." |
| 14 | Telefone `"(11) 98765-4321"` | Válido |
| 15 | Telefone `"98765-4321"` | Erro de telefone |
| 16 | Senha com 7 caracteres | Erro de mínimo |
| 17 | Senha com 8 espaços | "A senha não pode ser composta só de espaços." |
| 18 | CNPJ `"12.ABC.345/01DE-35"` | Válido |
| 19 | CNPJ com DV errado | "CNPJ inválido." |
| 20 | `acceptTerms: false` | Mensagem de aceite dos termos |

### `features/auth/utils.ts`

| #  | Senha (contexto: nome "Carlos", e-mail "carlos@x.com", fantasia "Bella") | Nível |
|----|------|-------|
| 21 | `""` | 0 |
| 22 | `"abc"` | 1 |
| 23 | `"senha123"` | 1 (palavra comum) |
| 24 | `"carlos2026!"` | 1 (contém o nome) |
| 25 | `"bella-restaurante"` | 1 (contém a fantasia e palavra comum) |
| 26 | `"mesaazul"` | 1 (8 letras minúsculas: aceita pelo backend, mas fraca) |
| 27 | `"Mesa-Azul-42"` | 4 |
| 27a | `"mesaazul42"` | 2 |
| 28 | `"prato de sopa quente no inverno"` | 4 (frase longa) |

### `composables/useRegister.ts`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 29 | Sucesso | `setSession` chamado, `router.replace({ name: 'home' })` |
| 30 | Payload | `phone` e `cnpj` sem máscara, `trade_name` e `accept_terms: true` |
| 31 | `409 EMAIL_ALREADY_REGISTERED` | `fields.email`, `focus: 'email'`, `alert: null` |
| 32 | `409 CNPJ_ALREADY_REGISTERED` | `fields.cnpj`, `focus: 'cnpj'` |
| 33 | `422` com `trade_name` | `fields.tradeName` |
| 34 | `422` com `phone` e `cnpj` | `focus: 'phone'` (o primeiro na ordem da tela) |
| 35 | Erro de rede | `alert` preenchido, `fields` vazio |
| 36 | Após qualquer envio | `mutation.reset()` chamado |

### Componentes

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 37 | Enviar vazio | Erros em todos os campos obrigatórios, foco no nome, API não chamada |
| 38 | Digitar `12abc34501de35` no CNPJ | Campo mostra `12.ABC.345/01DE-35` |
| 39 | Digitar letra nos 2 últimos caracteres do CNPJ | Letra ignorada |
| 40 | Digitar `11987654321` no telefone | Campo mostra `(11) 98765-4321` |
| 41 | Digitar `8534125678` no telefone | Campo mostra `(85) 3412-5678` |
| 42 | Medidor com senha de nível 3 | 3 barras preenchidas, texto "Forte" |
| 43 | Medidor: digitar 3 caracteres no mesmo nível | Região `aria-live` com o mesmo texto (sem novo anúncio) |
| 44 | Erro `EMAIL_ALREADY_REGISTERED` | Mensagem no campo; o link "Fazer login" navega com `state: { email }`, sem `?email=` na URL |
| 45 | Links dos termos | `target="_blank"` e `rel="noopener noreferrer"` |
| 46 | Atributos `autocomplete` | `name`, `email`, `tel-national`, `new-password`, `organization` |