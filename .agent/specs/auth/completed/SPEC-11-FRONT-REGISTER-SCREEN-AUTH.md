# Spec 11 — Tela de Cadastro de Restaurante

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 6                        |
| Camada       | Frontend (Vue 3 + TypeScript)                             |
| Dependências | Spec 04 (API de cadastro), Spec 09 (sessão), Spec 10 (padrões de formulário), UI-01 (componentes) |
| Bloqueia     | Spec 12 (rotas e guardas)                                 |
| Referência   | `.agent/docs/auth/figma/Cadastro de Restaurante (Light).svg` |

> **Revisão 6 (2026-10-02) — exemplos sem dados pessoais (pedido do usuário, branch `feat/auth`):** os placeholders do nome e do e-mail usavam o nome do usuário (`Ex: Carlos Almeida`, `carlos@seurestaurante.com`). Passam a `Ex: Helena Martins` e `helena@seurestaurante.com`, dona fictícia do mesmo restaurante de exemplo do cadastro de membro (Team 05, Revisão 3, `@seurestaurante.com`). O e-mail usa só o primeiro nome porque divide a linha com o telefone: `nome.sobrenome` não caberia (298 px de texto em 239 px livres a 1280 px). Os dados de teste e as stories que repetiam o nome e o e-mail foram trocados também. As revisões 4 e 5 vieram do `feat/team` (Auth 15 e Team 04).

> **Revisão 5 (2026-10-01) — [Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md):** `PHONE_MASK` passa para `shared/utils/phone.ts` (com `formatPhone`); o `constants.ts` do `auth` reexporta, sem mudança no cadastro.

> **Revisão 4 (2026-10-01) — reuso ([Spec 15](./SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md)):** a regra de senha vai para `password.schema.ts` e o rótulo dos termos para `TermsConsentLabel.vue`, sem mudança visível.

> **Revisão 3 (2026-09-25) — validação do formulário:** mesma correção da Spec 10, Revisão 3 (`onChange` + `onSubmit`, erro exibido após sair do campo ou tentar enviar). No cadastro, o efeito era mais grave: o checkbox dos termos não chama `handleBlur`, então o erro gravado enquanto ele estava desmarcado nunca saía, e o botão "Concluir cadastro" não enviava mais, mesmo com a caixa marcada.
>
> **Revisão 2 (2026-09-24) — implementação:** (1) `RegisterFeedback` ganha o campo `code` (código da API): o formulário mostra o atalho "Fazer login" só em `EMAIL_ALREADY_REGISTERED`, sem depender do texto da mensagem. (2) `PHONE_MASK` vai como opções do `maska` (`{ mask: [...] }`): a diretiva não aceita um array direto. (3) **Medidas do Figma** (1280×1171, comparação numérica): cartão `lg` com padding de 32 px, cabeçalho de seção com o texto alinhado ao topo do ícone e divisória 10 px abaixo (`BaseSectionHeader`, token `divider`), 20 px entre a divisória e o primeiro rótulo, 16 px entre os campos, 44 px entre as seções, nome fantasia e CNPJ em 10:7; o checkbox recebe margens negativas, como no login. Com isso, o topo do cartão, o ícone da seção e o primeiro campo coincidem com o Figma (Δ ≤ 1 px); o desvio restante (até +18 px no botão) vem dos campos de 44 px (UI-01 D1, +3 px por linha) e do quadro de ambiente, 5 px mais alto porque o texto aprovado é outro e usa 14 px. (4) A tela é montada na story `Auth/RegisterView` (a rota vem na Spec 12).
>
> **Revisão 1 (2026-09-24) — decisões do usuário na implementação:** (1) **Quadro de ambiente:** texto proposto na §10 aprovado ("Ambiente exclusivo do seu restaurante", selo `ISOLADO`). (2) **Textos transcritos do Figma** e aprovados: placeholders (`Ex: Carlos André Silveira`, `carlos@seurestaurante.com`, `(11) 98765-4321`, `Ex: Bistrô & Trattoria Bella`, `00.000.000/0001-00`) e o rótulo do aceite ("Eu aceito expressamente os Termos de uso e a Política de privacidade do RistoApp."). (3) **Tokens** novos no `style.css`: `strength-weak` (`#EF4444`), `strength-fair` (`#F59E0B`) e `glow` (`#E11D48`, degradê do fundo); o nível forte usa `success`. Além disso: sem `VITE_TERMS_URL`/`VITE_PRIVACY_URL` (desenvolvimento e testes), os nomes dos documentos aparecem como texto, sem link; o build de produção falha sem elas (`vite.config.ts`, previsto na §9). As constantes de máscara e o mapa de campos da API ficam em `constants.ts`.

> **Revisão (2026-12-02) — Auth 22:** o bloco "Dados da empresa" começa pelo CNPJ, com a busca na Receita (Auth 19) que preenche a "Razão social" (obrigatória) e o "Nome fantasia (opcional)"; o endereço encontrado vai junto no cadastro, só como texto. O corpo do `POST /auth/register` passa a ter `corporate_name`, `trade_name` (ou `null`) e `address`. Ver [Auth 22](./SPEC-22-FRONT-REGISTER-COMPANY-AUTH.md).

---

## 1. Objetivo

Implementar a tela "Comece sua jornada digital": cadastro do responsável e do restaurante em um único formulário, com máscaras de telefone e CNPJ (incluindo o CNPJ alfanumérico), medidor de força da senha, aceite dos termos e entrada automática no sistema ao concluir.

## 2. Escopo

**Dentro do escopo**
- Schema zod do formulário de cadastro, espelhando as regras do backend (Spec 03).
- Validação de CNPJ e telefone no frontend (`shared/utils/`).
- Composable `useRegister`.
- Componentes `RegisterForm` e `PasswordStrengthMeter`.
- Layout `PublicLayout`.
- `RegisterView`.
- Novo texto do quadro "Ambiente Multi-tenant Dedicado".

**Fora do escopo**
- Rotas e guardas (Spec 12). Esta spec supõe as rotas `login`, `register` e `home`.
- Conteúdo dos Termos de Uso e da Política de Privacidade (documentos jurídicos; ver seção 9).
- Confirmação de e-mail (pós-MVP).

---

## 3. Estrutura de arquivos

```
frontend/src/
├── vite.config.ts                         # ALTERAR — build de produção falha sem os links dos termos (§9)
├── env.d.ts                               # ALTERAR — VITE_TERMS_URL, VITE_PRIVACY_URL
├── shared/
│   ├── layout/
│   │   ├── AuthSplitLayout.vue            # existente (Spec 10)
│   │   └── PublicLayout.vue               # CRIAR
│   ├── assets/style.css                   # ALTERAR — tokens do medidor e do degradê (Revisão 1)
│   └── utils/                             # pasta: substitui o marcador utils.ts
│       ├── cnpj.ts                        # CRIAR
│       └── phone.ts                       # CRIAR
└── features/
    └── auth/
        ├── components/
        │   ├── AuthBrandPanel.vue         # existente
        │   ├── LoginForm.vue              # existente
        │   ├── PasswordStrengthMeter.vue  # CRIAR
        │   └── RegisterForm.vue           # CRIAR
        ├── composables/
        │   ├── useLogin.ts                # existente
        │   └── useRegister.ts             # CRIAR
        ├── schemas/
        │   ├── login.schema.ts            # existente
        │   ├── redirect.schema.ts         # existente
        │   ├── register.schema.ts         # CRIAR
        │   └── session.schema.ts          # existente
        ├── constants.ts                   # ALTERAR — links dos termos
        ├── utils.ts                       # CRIAR — cálculo da força da senha
        └── views/
            ├── LoginView.vue              # existente
            └── RegisterView.vue           # CRIAR
```

- O marcador `shared/utils.ts` vira a pasta `shared/utils/`, porque passa a ter dois arquivos.
- `features/auth/utils.ts` é arquivo único: por enquanto só tem o cálculo de força da senha.

---

## 4. Validação de CNPJ e telefone — `shared/utils/`

As regras são **as mesmas do backend** (Spec 03, seção 8), reescritas em TypeScript. Assim, o usuário vê o erro ao sair do campo, sem esperar o envio, e frontend e backend nunca discordam sobre o que é válido.

### 4.1. `cnpj.ts`

```ts
const FORMAT = /^[0-9A-Z]{12}[0-9]{2}$/
const W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
const W2 = [6, ...W1]

export function normalizeCnpj(value: string): string {
  return value.replace(/[.\-/\s]/g, '').toUpperCase()
}

function dv(base: string, weights: number[]): string {
  const sum = [...base].reduce((acc, char, i) => acc + (char.charCodeAt(0) - 48) * weights[i], 0)
  const remainder = sum % 11
  return remainder < 2 ? '0' : String(11 - remainder)
}

/** Espera o valor já normalizado. Aceita CNPJ numérico e alfanumérico. */
export function isValidCnpj(value: string): boolean {
  if (!FORMAT.test(value) || new Set(value).size === 1) return false
  const first = dv(value.slice(0, 12), W1)
  const second = dv(value.slice(0, 12) + first, W2)
  return value.slice(12) === first + second
}
```

**Sobre o `cpf-cnpj-validator`**, que já está no `package.json`: não usar para CNPJ. Não há garantia de que a versão instalada valide o formato alfanumérico, em uso desde julho de 2026, e uma validação que recusa CNPJ válido impede o restaurante de se cadastrar. Com a função acima, o algoritmo é idêntico ao do backend. Se o pacote não for usado em outro lugar, pode ser removido.

### 4.2. `phone.ts`

```ts
export function normalizePhone(value: string): string {
  let digits = value.replace(/\D/g, '')
  if ((digits.length === 12 || digits.length === 13) && digits.startsWith('55')) digits = digits.slice(2)
  return digits
}

/** Espera o valor já normalizado. DDD + 8 dígitos (fixo) ou DDD + 9 dígitos (celular). */
export function isValidPhone(value: string): boolean {
  if (value.length !== 10 && value.length !== 11) return false
  const ddd = value.slice(0, 2)
  const number = value.slice(2)
  if (ddd.includes('0')) return false
  return number.length === 9 ? number[0] === '9' : '2345'.includes(number[0])
}
```

Ficam em `shared` porque CNPJ e telefone vão aparecer em outros módulos (cadastro de fornecedores, por exemplo). São funções puras: não usam zod (política da Spec 09); os schemas as chamam.

---

## 5. Schema — `schemas/register.schema.ts`

```ts
import { z } from 'zod'

import { isValidCnpj, normalizeCnpj } from '@/shared/utils/cnpj'
import { isValidPhone, normalizePhone } from '@/shared/utils/phone'

export const PASSWORD_MIN = 8
export const PASSWORD_MAX = 128

export const registerFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(3, 'Informe seu nome completo.')
    .max(150, 'O nome pode ter no máximo 150 caracteres.'),
  email: z
    .string()
    .trim()
    .min(1, 'Informe seu e-mail.')
    .max(255, 'O e-mail pode ter no máximo 255 caracteres.')
    .pipe(z.email({ pattern: z.regexes.unicodeEmail, error: 'Informe um e-mail válido.' })),
  phone: z
    .string()
    .min(1, 'Informe o telefone do responsável.')
    .refine((v) => isValidPhone(normalizePhone(v)), 'Telefone inválido. Informe DDD e número.'),
  password: z
    .string()
    .min(PASSWORD_MIN, `A senha precisa ter pelo menos ${PASSWORD_MIN} caracteres.`)
    .max(PASSWORD_MAX, `A senha pode ter no máximo ${PASSWORD_MAX} caracteres.`)
    .refine((v) => v.trim().length > 0, 'A senha não pode ser composta só de espaços.'),
  tradeName: z
    .string()
    .trim()
    .min(2, 'Informe o nome fantasia do restaurante.')
    .max(150, 'O nome fantasia pode ter no máximo 150 caracteres.'),
  cnpj: z
    .string()
    .min(1, 'Informe o CNPJ.')
    .refine((v) => isValidCnpj(normalizeCnpj(v)), 'CNPJ inválido.'),
  acceptTerms: z
    .boolean()
    .refine((v) => v, 'Para continuar, aceite os Termos de uso e a Política de privacidade.'),
})

export type RegisterFormValues = z.infer<typeof registerFormSchema>

export const registerFormDefaults: RegisterFormValues = {
  name: '',
  email: '',
  phone: '',
  password: '',
  tradeName: '',
  cnpj: '',
  acceptTerms: false,
}
```

**Paridade com o backend:**

| Campo | Frontend | Backend (Spec 03) |
|-------|----------|-------------------|
| Nome | 3–150 caracteres, sem espaços nas pontas | `PersonName`: 3–150 |
| E-mail | Formato com suporte a acentos, até 255 | `EmailStr` + minúsculas, `VARCHAR(255)` |
| Telefone | Mesmas regras de DDD e dígitos | `BRPhone` |
| Senha | 8–128, não só espaços | `Password`: 8–128, não só espaços |
| Nome fantasia | 2–150 | `TradeName`: 2–150 |
| CNPJ | Mesmo algoritmo, numérico e alfanumérico | `CNPJ` |
| Termos | Precisa ser `true` | `Literal[True]` |

- **E-mail com `z.regexes.unicodeEmail`:** o padrão do `z.email()` recusa e-mails com acento, que o backend aceita. Como no login (Spec 10), o frontend não pode ser mais restritivo que o backend.
- **Se uma regra mudar no backend, muda aqui também.** O backend continua sendo a fonte da verdade: qualquer divergência que escape vira um `422`, tratado na seção 6.

---

## 6. Composable — `composables/useRegister.ts`

Mesmo desenho do `useLogin` (Spec 10, seção 5).

```ts
const API_TO_FORM: Record<string, keyof RegisterFormValues> = {
  name: 'name',
  email: 'email',
  phone: 'phone',
  password: 'password',
  trade_name: 'tradeName',
  cnpj: 'cnpj',
  accept_terms: 'acceptTerms',
}

function toPayload(values: RegisterFormValues): RegisterPayload {
  return {
    name: values.name.trim(),
    email: values.email.trim(),
    phone: normalizePhone(values.phone),
    password: values.password,
    trade_name: values.tradeName.trim(),
    cnpj: normalizeCnpj(values.cnpj),
    accept_terms: true,
  }
}

function toFeedback(error: ApiError): RegisterFeedback {
  const fields: RegisterFeedback['fields'] = {}
  for (const [apiField, message] of Object.entries(error.fields)) {
    const formField = API_TO_FORM[apiField]
    if (formField) fields[formField] = message
  }
  const hasFields = Object.keys(fields).length > 0
  return {
    alert: hasFields ? null : error.message,
    fields,
    focus: FIELD_ORDER.find((f) => fields[f]) ?? null,
  }
}

export function useRegister() {
  const auth = useAuthStore()
  const router = useRouter()
  const mutation = useMutation({ mutationFn: authService.register, gcTime: 0 })

  async function submit(values: RegisterFormValues): Promise<RegisterFeedback | null> {
    try {
      auth.setSession(await mutation.mutateAsync(toPayload(values)))
      await router.replace({ name: 'home' })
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

`FIELD_ORDER` é a ordem dos campos na tela (`name`, `email`, `phone`, `password`, `tradeName`, `cnpj`, `acceptTerms`), usada para focar o primeiro campo com erro.

**Como cada erro aparece:**

| Erro da API | Onde aparece | Senha |
|-------------|--------------|-------|
| `409 EMAIL_ALREADY_REGISTERED` | Abaixo do campo de e-mail | Mantida |
| `409 CNPJ_ALREADY_REGISTERED` | Abaixo do campo de CNPJ (a mensagem já orienta a falar com o suporte) | Mantida |
| `422` com campos | Abaixo de cada campo, com os nomes da API convertidos (`trade_name` → `tradeName`) | Mantida |
| Rede, `5xx`, resposta fora do contrato | Alerta acima do formulário | Mantida |

**A senha é mantida em todos os casos**, ao contrário do login. Aqui nenhum erro é "senha errada": o usuário corrige o e-mail ou o CNPJ e envia de novo, e redigitar a senha seria só atrito.

**`409 EMAIL_ALREADY_REGISTERED` ganha um atalho:** abaixo da mensagem do campo, o link "Fazer login" leva à tela de login com o e-mail já preenchido. O e-mail vai pelo **estado do histórico** (`router.push({ name: 'login', state: { email } })`), e não pela URL, para não ficar no histórico nem nos logs de acesso. A tela de login o valida com zod antes de preencher o campo (Spec 12, seção 9.2).

Mesma proteção da Spec 10 contra a senha ficar no cache do vue-query: `gcTime: 0` e `reset()` ao final.

---

## 7. Medidor de força — `components/PasswordStrengthMeter.vue`

### 7.1. Cálculo — `features/auth/utils.ts`

Sem biblioteca: o `zxcvbn`, referência na área, pesa cerca de 800 KB, desproporcional para uma indicação visual. A heurística abaixo cobre os casos comuns.

```ts
export type StrengthLevel = 0 | 1 | 2 | 3 | 4

const COMMON = ['123456', '12345678', 'senha', 'password', 'qwerty', 'abc123', 'ristoapp', 'restaurante']

export function passwordStrength(password: string, context: string[] = []): StrengthLevel {
  if (password.length === 0) return 0
  if (password.length < 8) return 1

  const lower = password.toLowerCase()
  const personal = context.map((c) => c.trim().toLowerCase()).filter((c) => c.length >= 3)
  if (COMMON.some((w) => lower.includes(w)) || personal.some((c) => lower.includes(c))) return 1

  const classes = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].filter((r) => r.test(password)).length

  let score = 1
  if (password.length >= 12) score++
  if (classes >= 2) score++
  if (classes >= 3 || password.length >= 16) score++
  return Math.min(score, 4) as StrengthLevel
}
```

- `context` recebe o nome, a parte do e-mail antes do `@` e o nome fantasia. Senha que contém esses dados é classificada como fraca.
- A heurística **não bloqueia** nada. Uma senha "fraca" com 8 caracteres é aceita pelo backend. A regra de bloqueio é só a do schema (seção 5).
- Frases longas são valorizadas (16+ caracteres sobem de nível mesmo sem símbolos), seguindo a mesma lógica do NIST adotada na Spec 03.

### 7.2. Exibição

| Nível | Barras preenchidas | Cor | Texto |
|-------|--------------------|-----|-------|
| 0 (vazio) | 0 | — | (sem texto) |
| 1 | 1 | `red-500` | Fraca |
| 2 | 2 | `amber-500` | Média |
| 3 | 3 | `emerald-500` | Forte |
| 4 | 4 | `emerald-500` | Muito forte |

O Figma mostra 3 barras verdes com o texto "Forte", o que corresponde ao nível 3.

```ts
defineProps<{
  password: string
  context?: string[]
}>()
```

**Acessibilidade:**
- As barras são decorativas (`aria-hidden="true"`). A informação está no **texto**, que não depende de cor.
- O texto fica em uma região `aria-live="polite"` com o conteúdo "Força da senha: Forte". Como ele só muda quando o **nível** muda, e não a cada tecla, o leitor de tela não repete o anúncio a cada caractere digitado.
- Texto em `slate-500` ou mais escuro (UI-01, D4). O verde `emerald-500` das barras tem contraste de 2,5:1 com o branco, aceitável porque as barras não são a única forma de transmitir a informação.

---

## 8. Formulário — `components/RegisterForm.vue`

Mesma integração com o TanStack Form da Spec 10 (seção 6.1): validação ao sair de cada campo e no envio, erros exibidos só depois de tocar o campo ou tentar enviar, erros do servidor que somem ao editar o campo.

### 8.1. Campos

| Rótulo | Componente | Ícone | Atributos |
|--------|------------|-------|-----------|
| Nome completo | `BaseInput` | `IdCard` | `autocomplete="name"`, `autocapitalize="words"` |
| E-mail de contato | `BaseInput` | `Mail` | `type="email"`, `inputmode="email"`, `autocomplete="email"`, `autocapitalize="none"`, `spellcheck="false"` |
| Telefone do responsável | `BaseInput` | `Phone` | `type="tel"`, `inputmode="tel"`, `autocomplete="tel-national"`, máscara (8.2) |
| Senha de acesso | `BasePasswordInput` + `PasswordStrengthMeter` | `Lock` | `autocomplete="new-password"`, `hint="Mínimo de 8 caracteres"` |
| Nome fantasia do restaurante | `BaseInput` | `Utensils` | `autocomplete="organization"` |
| Número do CNPJ | `BaseInput` | `Landmark` | `monospace`, `inputmode="text"`, `autocapitalize="characters"`, `spellcheck="false"`, máscara (8.2) |
| Aceite dos termos | `BaseCheckbox` | — | Rótulo com os dois links (seção 9) |

- **`autocomplete="new-password"`** faz o navegador sugerir uma senha forte e salvá-la junto com o e-mail. É o oposto do login (`current-password`).
- **Campos em duas colunas** (e-mail/telefone, nome fantasia/CNPJ) viram uma coluna abaixo de 640 px (`sm`).

### 8.2. Máscaras (`maska`)

```ts
export const PHONE_MASK = ['(##) ####-####', '(##) #####-####']

export const CNPJ_MASK = {
  mask: 'SS.SSS.SSS/SSSS-##',
  tokens: {
    S: { pattern: /[0-9A-Za-z]/, transform: (char: string) => char.toUpperCase() },
  },
}
```

- **Telefone com duas máscaras:** o `maska` escolhe a que cabe no que foi digitado. Fixo fica `(85) 3412-5678`; celular, `(11) 98765-4321`.
- **CNPJ alfanumérico:** as 12 primeiras posições aceitam letras e números, convertidos para maiúsculas; as duas últimas (dígitos verificadores), só números.
- **`inputmode="text"` no CNPJ, e não `numeric`:** com teclado numérico, o celular não ofereceria letras e o CNPJ alfanumérico não poderia ser digitado.
- O valor com máscara fica no formulário; o `useRegister` remove a máscara antes de enviar.

### 8.3. Estrutura

```
<form novalidate aria-labelledby="register-title">
  BaseCard size="lg" as="section"
    BaseAlert tone="danger" live            ← só com erro geral

    BaseSectionHeader icon=UserRound
      title="Dados do responsável"
      description="Credenciais para login do administrador principal"
    Nome completo
    E-mail de contato | Telefone do responsável
    Senha de acesso + medidor

    BaseSectionHeader icon=Store
      title="Dados da empresa"
      description="Identificação jurídica e comercial da operação"
      #aside: BaseBadge shape="pill" "Fiscal"
    Nome fantasia | CNPJ

    BaseAlert tone="neutral" (quadro de ambiente — seção 10)

    BaseCheckbox aceite dos termos

    BaseButton type="submit" size="lg" block :trailing-icon="ArrowRight"
      "Concluir cadastro"

    Rodapé: "Dúvidas no processo de credenciamento? Falar com o suporte"
```

- Cabeçalhos de seção em `h2`, abaixo do `h1` da página.
- O rodapé de suporte só aparece com `VITE_SUPPORT_URL` configurada (Spec 10, seção 9).

---

## 9. Termos de Uso e Política de Privacidade

O aceite dos termos é o consentimento registrado no backend (`terms_accepted_at` e `terms_version`, Spec 04). **Um aceite só vale se o usuário puder ler o que está aceitando.**

```ts
// env.d.ts — complemento
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string
  readonly VITE_SUPPORT_URL?: string
  readonly VITE_TERMS_URL: string
  readonly VITE_PRIVACY_URL: string
}
```

- **Os links abrem em nova aba** (`BaseLink` com `external`). Na mesma aba, o usuário perderia tudo o que já preencheu.
- **`VITE_TERMS_URL` e `VITE_PRIVACY_URL` são obrigatórias em produção.** Diferente do suporte, estes links não podem simplesmente sumir: sem eles o checkbox pediria o aceite de documentos inexistentes. O build de produção deve falhar se estiverem vazias (checagem no `vite.config.ts`).
- **Os documentos precisam existir e estar publicados antes do lançamento.** A versão publicada deve corresponder ao `TERMS_VERSION` do backend (Spec 04, seção 6.1).

---

## 10. Quadro "Ambiente Multi-tenant Dedicado"

**O texto do Figma não corresponde ao sistema:**

| O Figma diz | O que o sistema faz |
|-------------|---------------------|
| "provisiona um banco de dados independente" | Todos os restaurantes ficam no mesmo banco, separados pelo `company_id` (Spec 08) |
| "criptografia de ponta a ponta" | Os dados são criptografados em trânsito (HTTPS), mas não de ponta a ponta |
| "Dedicado" | O ambiente é compartilhado, com isolamento lógico |

Prometer isso a um cliente pode ser questionado como publicidade enganosa (Código de Defesa do Consumidor) e contraria o dever de transparência sobre o tratamento de dados (LGPD). Além disso, "Multi-tenant" é um termo técnico que o dono de restaurante não precisa conhecer.

**Texto proposto:**

> **Ambiente exclusivo do seu restaurante** `ISOLADO`
>
> Os dados do seu restaurante ficam separados dos demais clientes do RistoApp. Seu login será o de **gestor administrador**, com acesso total ao sistema.

- "Isolado" continua verdadeiro: o isolamento por `company_id` é aplicado em todas as consultas (Spec 08).
- O texto final precisa ser aprovado por quem responde pelo produto. O componente (`BaseAlert` neutro com `BaseIconTile` de escudo e o selo) não muda.

---

## 11. Layout — `shared/layout/PublicLayout.vue`

Barra superior branca com o logo à esquerda e um slot à direita; conteúdo centralizado abaixo, sobre o fundo `background` com o degradê radial do Figma.

| Slot | Uso nesta tela |
|------|----------------|
| `header-actions` | "Já gerencia um restaurante? **Fazer login** →" |
| `default` | Título, subtítulo e formulário |

- Largura máxima do conteúdo: 672 px (como no Figma).
- Abaixo de 640 px, o texto "Já gerencia um restaurante?" some e fica só o link "Fazer login", para caber na barra.
- O logo leva à tela de login (`BaseLink` envolvendo o `BrandLogo`).

---

## 12. Tela — `views/RegisterView.vue`

```vue
<PublicLayout>
  <template #header-actions>…link para login…</template>

  <h1>Comece sua jornada digital</h1>
  <p>Configure sua conta administrativa e ative o ambiente do seu restaurante.</p>
  <RegisterForm :submit="submit" :is-pending="isPending" />
</PublicLayout>
```

- Título da página: `Cadastro | RistoApp` (via `meta.title`, Spec 12).
- Após o sucesso, a navegação vai para `home` com `replace`: o "Voltar" do navegador não reabre o formulário preenchido.

---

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