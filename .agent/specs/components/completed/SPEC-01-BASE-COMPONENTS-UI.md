# Spec UI-01 — Componentes Primitivos

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-09-24) — revisão 7 (2026-10-02) |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4) |
| Dependências | Spec 09 (ferramentas de teste) |
| Bloqueia     | Specs 10 (login), 11 (cadastro), 12 (inicialização) e todas as telas futuras |
| Referência   | `.agent/docs/auth/figma/` — "Login Administrativo (Light)" e "Cadastro de Restaurante (Light)" |

**Revisões** (a série UI é separada da de autenticação; Select, Modal, Toast e Tabela entraram como UI-02 em diante):

- **Rev. 2:** fontes definidas pelo time (Plus Jakarta Sans nos títulos, Inter nos textos, Playfair Display na citação do login); logotipo analisado (§10.13).
- **Rev. 3 (ativação):** o logotipo vetorial do repositório (`RistoApp-Logo-Light.svg` e `-Dark.svg`) foi renomeado para `logo.svg` e `logo-on-dark.svg` (com "App" em branco), resolvendo L1–L4; entram `.storybook/main.ts`, `.storybook/preview.ts` e o script `storybook`.
- **Rev. 4 (implementação):**
  - Os tokens `--rs-*` recebem o **hex exato do Figma** (paleta do Tailwind 3), porque o Tailwind 4 redefiniu a paleta em OKLCH.
  - Tokens a mais, pela regra "cor usada em mais de um componente vira token": `focus-border`, `focus-ring`, `border-control` (checkbox, D6), `danger-border`/`danger-text`/`danger-ring`, `success-soft`/`success-border`/`success-text`, `inverse-*` e `text-caption` (13 px do `BaseLink` `sm`).
  - `BaseButton` carregando: o spinner ocupa o lugar do `leadingIcon`; sem ele, o do `trailingIcon`; sem ícones, fica sobreposto ao conteúdo invisível (largura nunca muda).
  - `BaseLink`: props com default desestruturado (`withDefaults` desfazia a união discriminada `to`/`href`).
  - Selo `brand` com texto em `primary-hover` (D13).
  - Histórias de composição em `shared/components/Compositions.stories.ts`.
  - Caso 18: o jsdom não simula o espaço num checkbox nativo; o teste confere o checkbox nativo e focável, e o espaço foi verificado no navegador.
  - `index.test.ts` garante um único elemento raiz nos 13 componentes.
- **Rev. 5 (fidelidade do login, Spec 10):**
  - `BaseCard` `md` com padding 28 px na horizontal e 24 px na vertical; divisórias do cabeçalho e do rodapé no token novo `divider` (`#F1F5F9`).
  - `BaseBadge` ganha `size`: `sm` (padrão, 21 px, texto 11 px, token novo `text-2xs`, raio 6 px) e `md` (30 px, `px-3 py-1.5`, raio 8 px). O tom `neutral` fica sem borda visível.
  - Cadastro (Spec 11): `BaseCard` `lg` com `p-8`; `BaseSectionHeader` com `items-start pb-2.5`, divisória no token `divider`.
- **Rev. 6 (símbolo, UI-03 D11):**
  - `BrandLogo` ganha a variante `mark` (quadrada, usada na sidebar recolhida); novo `shared/assets/brand/logo-mark.svg`, cópia fiel do original; favicon e ícones do navegador derivam dele (UI-03 §10.14).
  - Pendência do tema escuro: o brilho da colher é `fill="black"`; a versão para fundo escuro será pedida junto com o tema escuro (L3).
  - O bloco `<metadata>` C2PA (~7,8 KB) foi removido de `logo-mark.svg` e `favicon.svg`; sem ele o arquivo fica idêntico, byte a byte, a `.agent/docs/auth/figma/logo/RistoAppIcon.svg` (2.570 bytes).
  - Com 2,5 KB, o arquivo é embutido no JS como `data:` (limite de 4 KB do Vite); por isso o caso 28 compara o `src` com a URL importada. Story `MarkSizes` com os três tamanhos; axe sem violações.
- **Rev. 7 (Team 04):** prop `trailingSpace` do `BaseInput` (`'icon'`, padrão, 48 px; `'wide'`, 112 px) reserva à direita o espaço do slot `trailing` (selo "Filtro ativo"). Teste em `BaseInput.test.ts`.
- **Rev. 8 (Inventory 05 R3):** `BaseInput` ganha `clearable`, `clearLabel` e o evento `clear`. Com texto, e fora de `disabled`/`readonly`, aparece um X de 36 px no fim do campo (`text-text-muted`, hover `bg-surface-subtle`) que limpa o texto, emite `clear` e devolve o foco ao campo. O X nativo (`::-webkit-search-cancel-button`) some nos `type="search"`. O espaço à direita segue `trailingSpace`. Teste em `BaseInput.test.ts`.
- **Rev. 9 (2026-11-20):** `BaseCheckbox` ganha `hint`: ajuda sob o rótulo, ligada à caixa por `aria-describedby` (antes do erro). Pedida pelo "Item de revenda" (Inventory 25).

---

## 1. Objetivo

Criar os componentes base em `shared/components/` a partir das telas de login e cadastro, junto com os **tokens de design** que eles consomem. As telas das Specs 10 e 11 passam a ser montadas só combinando componentes prontos.

## 2. Escopo

**Dentro:** tokens no `style.css` (cores, fontes, raios, sombras); fontes auto-hospedadas; 13 componentes base; stories e testes unitários de cada um; divergências do Figma (§9).

**Fora:** componentes específicos da autenticação (medidor de senha, painel escuro, blocos de estatística: Specs 10 e 11, `features/auth/components/`); layouts das telas públicas (Specs 10 e 11, `shared/layout/`); Select, Textarea, Modal, Toast, Tabela, Tooltip (specs UI futuras); tema escuro (tokens ficam preparados).

## 3. Inventário: o que as telas usam

Botão ("Entrar no sistema", "Concluir cadastro") `BaseButton`; rótulo + campo + dica `BaseField`; campo com ícone `BaseInput` (com `mask` para telefone e CNPJ); senha com olho `BasePasswordInput`; "Lembrar de mim" e aceite dos termos `BaseCheckbox`; links ("Esqueci minha senha", "Termos de uso") `BaseLink`; "Acesso Seguro", "Fiscal", "ISOLADO" `BaseBadge`; cartão `BaseCard`; quadro "Ambiente Multi-tenant Dedicado" `BaseAlert`; quadrado com ícone `BaseIconTile`; ícone + título + subtítulo + selo + divisória `BaseSectionHeader`; logotipo `BrandLogo`; carregamento do botão `BaseSpinner`.

## 4. Recomendações (R1–R10)

- **R1** Tokens semânticos (`primary`, `surface`, `border`, `text-muted`) antes dos componentes; os componentes usam `bg-primary`, nunca `bg-red-600`.
- **R2** Preparar o tema escuro sem implementá-lo: tokens apontam para variáveis CSS em `:root`; o tema escuro será um bloco `.dark { ... }`.
- **R3** Só o que as duas telas usam, com todos os estados.
- **R4** Estados que o Figma não mostra (foco, erro, desabilitado, carregando, hover) são definidos na §10 e validados com o design (§9).
- **R5** Acessibilidade no componente: rótulo ligado ao campo, `aria-invalid`, `aria-describedby`, foco visível, área de toque de 44 px.
- **R6** Independentes de biblioteca de formulário: `BaseInput` recebe `v-model` e `error`; não conhece o TanStack Form.
- **R7** Variantes por props; classes de fora só de posicionamento (`w-full`, `mt-4`), nunca de cor ou tamanho.
- **R8** Storybook como vitrine: uma story por componente com todos os estados.
- **R9** Prefixo `Base` (guia de estilo do Vue).
- **R10** Props tipadas só com TypeScript, sem validação em tempo de execução (política do zod, Spec 09 §4).

## 5. Dependências novas

```bash
npm install @lucide/vue @fontsource-variable/inter @fontsource-variable/plus-jakarta-sans @fontsource-variable/playfair-display
npm install -D @storybook/addon-a11y
```

- `@lucide/vue`: ícones (pacote oficial atual para Vue 3). **Não usar `lucide-vue-next`** (descontinuado em março de 2026).
- Inter (textos), Plus Jakarta Sans (títulos), Playfair Display (só a citação do painel escuro do login).
- `@storybook/addon-a11y`: roda o axe em cada story.
- Fontes **auto-hospedadas**, não pelo Google Fonts: sem conexão extra e sem enviar o IP dos usuários ao Google (LGPD).

## 6. Estrutura de arquivos (arquivos afetados)

```
frontend/src/
├── main.ts                               # ALTERAR — importar as fontes
└── shared/
    ├── assets/
    │   ├── style.css                     # ALTERAR — tokens de design
    │   └── brand/{logo.svg, logo-on-dark.svg, logo-mark.svg}   # CRIAR (§10.13)
    └── components/
        ├── index.ts                      # CRIAR — exporta todos os componentes
        └── Base{Alert,Badge,Button,Card,Checkbox,Field,IconTile,Input,Link,PasswordInput,SectionHeader,Spinner}/ e BrandLogo/
            # cada pasta: Componente.vue, .stories.ts, .test.ts (BaseField também tem field-context.ts)
.storybook/{main.ts,preview.ts}           # CRIAR (Rev. 3)
```

O marcador `shared/components/Component.vue` é removido. As telas importam de `@/shared/components`.

## 7. Tokens de design — `shared/assets/style.css`

Variáveis `--rs-*` em `:root` (evitam colisão com `--color-*` do Tailwind), expostas ao Tailwind por `@theme inline` (`bg-primary`, `text-muted`, `border-border`...). Hex do Figma (Rev. 4).

| Grupo | Tokens (valor-base do Figma) |
|-------|------------------------------|
| Marca | `brand` `#D40505` (só o logotipo, D10); `primary` `#DC2626`, `primary-hover` (red-700), `primary-active` (red-800), `primary-soft` (rose-50), `primary-soft-border` (rose-100) |
| Superfícies | `surface` `#FFFFFF`; `surface-muted` (slate-50, campos e quadros); `surface-subtle` (slate-100, selos); `background` (slate-50, página) |
| Bordas | `border` (slate-200); `border-strong` (slate-300); `border-control` (checkbox); `divider` `#F1F5F9` |
| Textos | `text` (slate-900); `text-body` (slate-600); `text-muted` (slate-500); `placeholder` (slate-400); `text-caption` (13 px); `text-2xs` (11 px) |
| Estados | `danger` (red-600), `danger-soft` (red-50), `danger-border`, `danger-text`, `danger-ring`; `success` (emerald-500), `success-soft`, `success-border`, `success-text`; `inverse-*`; `focus-border` (slate-400), `focus-ring` (slate-900 a 12%) |

Fontes (`@theme`): `--font-sans` Inter Variable; `--font-heading` Plus Jakarta Sans Variable; `--font-display` Playfair Display Variable. Sombras: `--shadow-field: 0 1px 2px rgb(15 23 42 / 0.05)`; `--shadow-card: 0 10px 25px -4px rgb(15 23 42 / 0.05), 0 1px 3px rgb(15 23 42 / 0.03)`; `--shadow-primary: 0 8px 24px -6px rgb(220 38 38 / 0.35)`. `body` usa `bg-background font-sans text-text antialiased`; `h1`–`h4` usam `font-heading`.

**Raios** (padrões do Tailwind 4, sem token novo): campos, botões e IconTile `rounded-xl` (12 px); cartão do login e quadro de aviso `rounded-2xl` (16 px); cartão do cadastro `rounded-3xl` (24 px); selos e checkbox `rounded-md`/`rounded`; selo em pílula `rounded-full`.

## 8. Convenções comuns a todos os componentes

- **API:** `<script setup lang="ts">`, props por `interface` e `withDefaults`; `v-model` com `defineModel()`; ícones recebidos como componente (`:leading-icon="Mail"`), nunca string; tipos de variante exportados do componente.
- **Acessibilidade:** ids por `useId()`; rótulos escritos normalmente ("E-mail") e em maiúsculas por CSS (`uppercase`); foco visível só com teclado (`focus-visible:`); área clicável mínima de 44 × 44 px.
- **Tipografia:** títulos (`h1`–`h4`, título do `BaseSectionHeader`, do `BaseAlert` e de cartão) em `font-heading`; o resto em Inter (padrão do `body`); `font-display` só na citação do login (Spec 10).
- **Texto digitado em 16 px (`text-base`)**, mesmo com ~15 px no Figma: no Safari do iPhone e do iPad, fonte menor dá zoom ao receber foco.
- **Estilo:** só tokens semânticos, nunca cores cruas (exceto dentro do `style.css`); classes de fora só de posicionamento (R7).

## 9. Divergências do Figma e decisões

| # | Divergência | Decisão adotada |
|---|-------------|-----------------|
| D1 | Altura dos campos: login 46 px, cadastro 42 px | **44 px** (`h-11`), também a área de toque mínima |
| D2 | Sombra do botão: login `red-600` 35%, cadastro `rose-600` 28% | Uma só, `red-600` (`--shadow-primary`) |
| D3 | Ícone da senha: cadeado aberto (login), fechado (cadastro) | Cadeado **fechado** (`Lock`) |
| D4 | Textos de apoio `slate-400` sobre branco: 2,56:1 (mínimo AA 4,5:1) | Dicas e legendas em **`slate-500`** (4,76:1) |
| D5 | Placeholder `slate-400` sobre `slate-50`: 2,45:1 | Mantido em `slate-400` (todo campo tem rótulo visível). **Decisão do design pendente:** `slate-500` (4,55:1) atende o WCAG |
| D6 | Borda do checkbox `slate-300`: 1,48:1 (mínimo 3:1) | **`slate-400`** (2,56:1). **Decisão do design pendente:** `slate-500` (4,76:1) |
| D7 | Cor do foco não definida | Foco **neutro**: borda `slate-400` + anel `slate-900` a 12% (foco vermelho se confundiria com erro) |
| D8 | Erro, desabilitado, hover e carregando não desenhados | Propostos na §10 de cada componente |
| D9 | Vermelho da marca é também o de perigo | Ações destrutivas usam **confirmação em diálogo**, não outra cor (spec do Modal) |
| D10 | Dois vermelhos: logotipo `#D40505`, interface `#DC2626` | Separados: `brand` só no logotipo, `primary` na interface |
| D11 | Raio do cartão: login 16 px, cadastro 24 px | Os dois, como `md` e `lg` do `BaseCard` |
| D12 | Placeholder do CNPJ em fonte monoespaçada | `font-mono` do sistema, via prop `monospace` do `BaseInput` |
| D13 | Selo `brand`: `#DC2626` sobre `#FFF1F2` abaixo de 4,5:1 em 12 px | Texto em `primary-hover` (`#B91C1C`) |

## 10. Especificação dos componentes

Ordem de implementação: `BaseSpinner` → `BaseButton` → `BaseField` → `BaseInput` → `BasePasswordInput` → `BaseCheckbox` → `BaseLink` → `BaseBadge` → `BaseIconTile` → `BaseCard` → `BaseSectionHeader` → `BaseAlert` → `BrandLogo`.

### 10.1. `BaseSpinner`

Props: `size` (`sm`|`md`|`lg`, padrão `md`; 16, 20 e 32 px); `label` (padrão `'Carregando'`, texto para leitores de tela). `role="status"` com o `label` em `sr-only`; herda `currentColor`; com `prefers-reduced-motion`, a animação fica mais lenta (`motion-reduce:animate-[spin_1.5s_linear_infinite]`).

### 10.2. `BaseButton`

Props: `variant` (`primary`|`secondary`|`ghost`, padrão `primary`); `size` (`sm`|`md`|`lg`, padrão `md`; 36, 44 e 48 px); `type` (padrão **`'button'`**); `block`; `loading`; `disabled`; `leadingIcon`; `trailingIcon`.

- `primary`: fundo `primary`, texto branco, `shadow-primary`, hover `primary-hover`, pressionado `primary-active`. `secondary`: fundo branco, borda `border`, texto `text`. `ghost`: sem fundo nem borda, texto `text-body`, hover `surface-subtle`.
- `type="button"` por padrão (o `submit` do HTML enviaria qualquer botão dentro de `<form>`); o botão de envio declara `type="submit"`.
- **Carregando:** spinner no lugar do ícone (Rev. 4), `aria-busy="true"`, ignora cliques; a largura não muda.
- **Desabilitado:** `disabled` nativo, opacidade 60%, `cursor-not-allowed`, sem sombra.
- `lg` (48 px) é o do botão de envio no Figma; `md` (44 px) é o padrão do sistema.

### 10.3. `BaseField`

Moldura de um campo (rótulo, dica, campo, erro); não renderiza o `<input>`, recebe-o pelo slot. Props: `label` (obrigatório); `hint` (texto à direita do rótulo); `error` (põe o campo em erro); `required` (para leitores de tela). Slots: `default` (o campo); `action` (substitui o `hint` por elemento interativo, ex.: "Esqueci minha senha").

- `field-context.ts`: `FIELD_CONTEXT: InjectionKey<FieldContext>` com `inputId: string`, `describedBy: ComputedRef<string | undefined>` (ids da dica e do erro), `invalid`, `required` (`ComputedRef<boolean>`). O `BaseField` gera os ids e fornece por `provide`; o campo recebe por `inject`.
- Visual: rótulo `text-xs font-semibold uppercase tracking-wider text-body`; dica `text-xs text-muted`; erro abaixo do campo, `text-sm text-danger`, com ícone `CircleAlert` de 16 px (não depende só da cor).
- A11y: `<label for="inputId">`; dica e erro com ids próprios no `aria-describedby` do campo. O erro **não** usa `role="alert"` (cinco erros seriam lidos juntos); a tela leva o foco ao primeiro campo com erro (Specs 10 e 11).

### 10.4. `BaseInput`

Props: `v-model` (`string`); `type` (`text`|`email`|`tel`|`password`|`search`|`url`|`number`, padrão `text`); `leadingIcon`; `mask` (`string | MaskInputOptions`, do `maska`); `monospace` (D12); `invalid` (força o erro fora de um `BaseField`); `disabled`, `readonly`; `trailingSpace` e `clearable`/`clearLabel`/`clear` (Rev. 7, Rev. 8). Slot `trailing` (elemento à direita dentro do campo, usado pelo `BasePasswordInput`).

- `inheritAttrs: false`: `$attrs` (`placeholder`, `autocomplete`, `inputmode`, `name`, `maxlength`, `autofocus`...) vai para o `<input>`, não para a `<div>` que o envolve.
- A máscara é prop porque diretivas aplicadas ao componente vão para a raiz (`<div>`); o `BaseInput` aplica o `vMaska` (`maska/vue`) ao `<input>`.
- Estados: padrão (44 px, `rounded-xl`, fundo `surface-muted`, borda `border`, `shadow-field`, ícone `text-placeholder`); hover (borda `border-strong`); foco (fundo `surface`, borda `slate-400`, anel de 4 px `--rs-focus-ring`); erro (borda `danger`, ícone `text-danger`, anel vermelho a 15% no foco); desabilitado (fundo `surface-subtle`, texto `text-muted`, `cursor-not-allowed`).
- A11y: dentro de um `BaseField`, recebe `id`, `aria-describedby`, `aria-invalid` e `aria-required` do contexto; ícone à esquerda `aria-hidden="true"`.

### 10.5. `BasePasswordInput`

`BaseInput` com o botão de mostrar e ocultar a senha no slot `trailing`. Props: `v-model` e as do `BaseInput`, exceto `type`, `mask` e `leadingIcon` (fixo em `Lock`, D3).

- Alterna `type="password"`/`"text"`. Botão com `type="button"`, `aria-label` "Mostrar senha"/"Ocultar senha", `aria-pressed`, `aria-controls` para o campo, ícones `Eye`/`EyeOff`, alcançável pelo teclado, área de toque de 44 px.
- `autocomplete` obrigatório na tela: `current-password` no login, `new-password` no cadastro.
- A senha volta a ficar oculta no envio (tela, via `defineExpose({ hide })`).

### 10.6. `BaseCheckbox`

Props: `v-model` (`boolean`, padrão `false`); `error`; `disabled`; `hint` (Rev. 9). Slot `default`: texto do rótulo, aceita links.

- `<input type="checkbox">` nativo com `appearance-none` e ícone `Check` sobreposto (teclado, leitura e envio nativos).
- Caixa de 16 px, `rounded`, borda `slate-400` (D6), fundo branco; marcado: fundo `primary`, ícone branco.
- Área clicável de 44 px de altura no `<label>` que envolve caixa e texto.
- Com `error`: borda `danger` e mensagem abaixo, por `aria-describedby`. Clicar num link do rótulo abre o link e não marca a caixa.

### 10.7. `BaseLink`

Props: `to` (`RouteLocationRaw`, usa `RouterLink`); `href` (usa `<a>`); `variant` (`primary`|`muted`|`inline`, padrão `primary`); `size` (`sm`|`md`, padrão `md`; 13 e 14 px); `external` (automático, nova aba).

- `primary`: texto `primary`, semibold, sublinhado no hover ("Cadastre seu restaurante", "Esqueci minha senha"). `muted`: `text-body`, sempre sublinhado ("Fale com o suporte"). `inline`: `primary`, sempre sublinhado ("Termos de uso" em frase; link só pela cor não é percebido por quem não enxerga vermelho).
- **Exatamente uma** entre `to` e `href` (união discriminada do TypeScript).
- `href` de outro domínio: `target="_blank"`, `rel="noopener noreferrer"` e texto oculto "(abre em nova aba)".

### 10.8. `BaseBadge`

Props: `tone` (`neutral`|`brand`|`success`|`danger`|`inverse`, padrão `neutral`); `shape` (`rounded`|`pill`, padrão `rounded`); `uppercase`; `icon`; `size` (Rev. 5).

- Figma: "Acesso Seguro" `neutral`; "Fiscal" `neutral` + `pill`; "ISOLADO" `neutral` + `uppercase`; "ALTO PADRÃO DE MERCADO" `inverse` + `uppercase` + ícone `Star` (fundo `red-950` a 60%, borda `red-500` a 30%, texto `red-400`, contraste 5,84:1).
- Texto informativo: sem foco e sem `role`.

### 10.9. `BaseIconTile`

Props: `icon` (obrigatório); `tone` (`brand`|`neutral`, padrão `brand`): `brand` fundo `primary-soft`, borda `primary-soft-border`, ícone `primary`; `neutral` fundo branco, borda `border`, ícone `text`; `size` (`sm`|`md`, padrão `md`; 32 e 40 px). Decorativo: `aria-hidden="true"`.

### 10.10. `BaseCard`

Props: `size` (`md`|`lg`, padrão `md`; raio 16/24 px e padding correspondente, D11, Rev. 5); `as` (padrão `div`; `section`, `article`, `form`). Slots: `header` (separado por `border-b border-border`), `default`, `footer`. Fundo `surface`, borda `border` a 90%, `shadow-card`. `as="form"` evita uma `<div>` a mais no cadastro.

### 10.11. `BaseSectionHeader`

Props: `title` (obrigatório); `description`; `icon` (vira `BaseIconTile` `brand` à esquerda); `as` (`h2`|`h3`|`h4`, padrão `h2`). Slot `aside`: elemento à direita (selo "Fiscal"). Termina com a divisória `border-b border-border`.

### 10.12. `BaseAlert`

Quadro de aviso e **mensagem de erro geral do formulário** ("E-mail ou senha incorretos."). Props: `tone` (`neutral`|`danger`|`success`, padrão `neutral`); `title` (negrito); `icon` (padrão por tom: `neutral` nenhum, `danger` `CircleAlert`, `success` `CircleCheck`); `live`. Slots: `default`; `badge` (selo ao lado do título).

- `neutral`: fundo `surface-muted`, borda `border`, `rounded-2xl`, ícone em `BaseIconTile` `neutral`. `danger`: fundo `danger-soft`, borda `red-200`, texto `red-800`. `success`: fundo `emerald-50`, borda `emerald-200`, texto `emerald-800`.
- Título em `font-heading`; não é `h2`–`h4` (o quadro não abre seção).
- Com `live`: `danger` usa `role="alert"`, os demais `role="status"`; o quadro estático do cadastro não tem `live`.
- O texto do quadro "Ambiente Multi-tenant Dedicado" (Spec 11) promete banco independente e criptografia de ponta a ponta, o que o sistema não faz: revisar antes de ir para a tela; a story não deve usá-lo.

### 10.13. `BrandLogo`

Props: `variant` (`default`|`on-dark`|`mark`, padrão `default`); `size` (`sm`|`md`|`lg`, padrão `md`; altura 24, 32 e 40 px).

- `<img alt="RistoApp">` com `width` e `height` declarados (sem salto de layout). Como link para a página inicial, quem usa envolve-o num `BaseLink`.
- `mark`: quadrada (24, 32 ou 40 px; grade de 32 px, `md` é o mais nítido). A colher é vazada (mostra a cor do fundo): sobre fundo escuro, não usar até existir a versão `on-dark` (Rev. 6).
- Arquivos: os originais de referência do logotipo e do símbolo (`RistoAppLogo.svg` e `RistoAppIcon.svg`) não eram importados pelo código (o Vite não serve fora da raiz e a pasta pode não existir na imagem Docker). Eles ficavam em `.agent/docs/auth/figma/logo/` e foram removidos do repositório; ver [`figma/README.md` do `auth`](../../../docs/auth/figma/README.md). A aplicação usa `shared/assets/brand/logo.svg` (fundo claro), `logo-on-dark.svg` (painel do login) e `logo-mark.svg` (sidebar recolhida).
- Problemas do original, todos resolvidos pelas Rev. 3 e 6: L1 fundo branco embutido; L2 ícone PNG de 768 × 768 px (253 KB); L3 sem versão para fundo escuro ("App" em `#000000`); L4 ids aleatórios e filtros desnecessários. Pedido ao design: SVG 100% vetorial, sem fundo e sem imagens, em duas versões; substitui as cópias sem mudar código.

## 11. Storybook

- Uma story por componente, com uma variação por estado relevante (padrão, hover via `pseudo-states` se instalado, foco, erro, desabilitado, carregando).
- Duas stories de composição ("Formulário de login", "Seção de cadastro") só com componentes base e **dados fictícios**, para comparar com o Figma.
- `@storybook/addon-a11y` em todas as stories; fontes e `style.css` importados no `.storybook/preview.ts`.

---

## 12. Critérios de aceite

- [x] `style.css` contém os tokens da seção 7, e os componentes usam os tokens semânticos. As únicas cores cruas permitidas são as citadas nominalmente na seção 10 (foco `slate-400`, tons do `BaseAlert`, selo `inverse`); ao implementar, cada uma vira token no `style.css` se for usada em mais de um componente.
- [x] Fontes carregadas do próprio domínio (nenhuma requisição a `fonts.googleapis.com`).
- [x] Títulos (`h1` a `h4`) em Plus Jakarta Sans; demais textos em Inter; Playfair Display só na citação do login.
- [x] Logotipo usado a partir de `shared/assets/brand/`, nunca da pasta `.agent/`.
- [x] Os 13 componentes existem em `shared/components/`, exportados por `index.ts`.
- [x] Cada componente tem story com todos os estados e teste unitário.
- [x] `@storybook/addon-a11y` sem violações nas stories (exceto D5, se o design mantiver o placeholder atual).
- [x] `BaseButton` tem `type="button"` por padrão e não muda de largura ao entrar em carregamento.
- [x] `BaseField` liga rótulo, dica e erro ao campo (`for`, `aria-describedby`, `aria-invalid`) sem configuração na tela.
- [x] `BaseInput` repassa `autocomplete`, `inputmode`, `name` e `placeholder` ao `<input>`.
- [x] `BaseInput` aplica a máscara no `<input>` quando recebe `mask`.
- [x] Texto digitado nos campos em 16 px.
- [x] `BaseCheckbox` usa `<input type="checkbox">` nativo e tem área clicável de 44 px de altura.
- [x] `BaseLink` externo abre em nova aba com `rel="noopener noreferrer"`.
- [x] Todos os elementos interativos têm foco visível só com teclado.
- [x] Nenhum arquivo em `shared/components/` importa de `features/`.
- [x] O marcador `shared/components/Component.vue` foi removido.
- [x] `BrandLogo` com a variante `mark`, usando `shared/assets/brand/logo-mark.svg` (revisão 6).

## 13. Casos de teste

Arquivo `*.test.ts` na pasta de cada componente, com `vitest` e `@vue/test-utils` (Spec 09).

| #  | Componente | Cenário | Resultado esperado |
|----|------------|---------|--------------------|
| 01 | `BaseButton` | Sem `type` | `type="button"` |
| 02 | `BaseButton` | `loading` | Spinner visível, `aria-busy="true"`, clique não emite evento |
| 03 | `BaseButton` | `disabled` | Atributo `disabled`, clique não emite evento |
| 04 | `BaseButton` | `trailingIcon` | Ícone depois do texto, com `aria-hidden` |
| 05 | `BaseField` + `BaseInput` | Renderizar juntos | `label[for]` igual ao `id` do input |
| 06 | `BaseField` + `BaseInput` | Com `hint` | `aria-describedby` do input contém o id da dica |
| 07 | `BaseField` + `BaseInput` | Com `error` | `aria-invalid="true"`, `aria-describedby` contém o id do erro, mensagem visível |
| 08 | `BaseField` | Slot `action` | O slot aparece no lugar do `hint` |
| 09 | `BaseField` | Dois campos na mesma tela | Ids diferentes |
| 10 | `BaseInput` | `v-model` | Digitar atualiza o valor; mudar o valor atualiza o campo |
| 11 | `BaseInput` | `autocomplete="email"` | Atributo no `<input>`, não na `<div>` |
| 12 | `BaseInput` | `mask="(##) #####-####"`, digitar `11987654321` | Valor `(11) 98765-4321` |
| 13 | `BaseInput` | Fora de um `BaseField` | Funciona sem erro (contexto opcional) |
| 14 | `BasePasswordInput` | Clicar no olho | `type` alterna entre `password` e `text`; `aria-pressed` e `aria-label` mudam |
| 15 | `BasePasswordInput` | Botão do olho | `type="button"` (não envia o formulário) |
| 16 | `BasePasswordInput` | `hide()` exposto | Volta a `type="password"` |
| 17 | `BaseCheckbox` | Clicar no rótulo | `v-model` alterna |
| 18 | `BaseCheckbox` | Tecla espaço com foco | `v-model` alterna |
| 19 | `BaseCheckbox` | Com `error` | `aria-invalid` e `aria-describedby` apontando para a mensagem |
| 20 | `BaseLink` | Com `to` | Renderiza `RouterLink` |
| 21 | `BaseLink` | `href` externo | `target="_blank"`, `rel="noopener noreferrer"`, texto oculto de nova aba |
| 22 | `BaseAlert` | `tone="danger" live` | `role="alert"` |
| 23 | `BaseAlert` | `tone="neutral"` sem `live` | Sem `role` |
| 24 | `BaseSectionHeader` | `as="h3"` | Título em `<h3>` |
| 25 | `BaseSpinner` | Padrão | `role="status"` e texto "Carregando" oculto visualmente |
| 26 | `BrandLogo` | Padrão | `<img alt="RistoApp">` com `width` e `height` |
| 27 | `BrandLogo` | `variant="on-dark"` | Usa o arquivo `logo-on-dark.svg` |
| 28 | `BrandLogo` | `variant="mark"`, `size="md"` | Usa o arquivo `logo-mark.svg`, com `width` e `height` iguais a 32 e `alt="RistoApp"` (revisão 6) |
