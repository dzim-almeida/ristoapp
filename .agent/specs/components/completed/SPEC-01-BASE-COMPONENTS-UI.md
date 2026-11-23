# Spec UI-01 — Componentes Primitivos

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 7 (2026-10-02)           |
| Camada       | Frontend (Vue 3 + TypeScript + Tailwind 4)                |
| Dependências | Spec 09 (ferramentas de teste)                            |
| Bloqueia     | Specs 10 (login), 11 (cadastro), 12 (inicialização) e todas as telas futuras |
| Referência   | `.agent/docs/auth/figma/` — "Login Administrativo (Light)" e "Cadastro de Restaurante (Light)" |

> **Revisão 8 (2026-10-08) — X de limpar no `BaseInput` (decisão do usuário, Inventory 05 Revisão 3):** props `clearable` e `clearLabel` e evento `clear`. Com texto, e fora de `disabled`/`readonly`, aparece um botão X de 36 px no fim do campo, no visual dos botões de ícone (`text-text-muted`, hover `bg-surface-subtle`); ele limpa o texto, emite `clear` e devolve o foco ao campo. O X nativo do navegador (`::-webkit-search-cancel-button`, azul) some nos campos `type="search"`. O espaço à direita segue `trailingSpace`. Teste em `BaseInput.test.ts`.

> **Revisão 7 (2026-10-02) — espaço do slot `trailing` do `BaseInput` (pedido do usuário na [Team 04](../../team/completed/SPEC-04-FRONT-LIST-TEAM.md)):** a prop `trailingSpace` (`'icon'`, padrão, 48 px; `'wide'`, 112 px) reserva à direita o espaço do que fica no slot. Com um selo ("Filtro ativo"), o texto digitado passava por baixo dele, porque o campo só reservava os 48 px do ícone do `BasePasswordInput`. Teste em `BaseInput.test.ts`.

> **Revisão 6 (2026-09-29) — símbolo do logotipo (pedido da Spec UI-03, D11):** o design entregou o símbolo do prato com a colher em SVG 100% vetorial (32 × 32, 2,5 KB, sem fundo e sem imagem embutida). (1) O `BrandLogo` ganha a variante `mark`, quadrada, usada na sidebar recolhida (UI-03). (2) Novo arquivo `shared/assets/brand/logo-mark.svg`, cópia fiel do original, sem alterações no desenho. (3) O favicon e os ícones do navegador derivam deste símbolo e estão especificados na UI-03 (§10.14). (4) Pendência registrada para o tema escuro: o brilho da colher é preto puro (`fill="black"`), como o "App" do logotipo original (L3); a versão para fundo escuro será pedida junto com o tema escuro. (5) **Metadados (decisão do usuário na Etapa 0):** a cópia em `shared/assets/brand/logo-mark.svg` tinha 10 KB, e não 2,5 KB, por causa de um bloco `<metadata>` com um manifesto C2PA (~7,8 KB) acrescentado na cópia, que seria baixado por todo usuário. O bloco (e o `xmlns:c2pa`) é removido do `logo-mark.svg` e do `favicon.svg` (UI-03 §10.14). Conferido: sem ele, o `logo-mark.svg` fica idêntico, byte a byte, ao original `.agent/docs/auth/figma/logo/RistoAppIcon.svg` (2.570 bytes). (6) **Implementação:** com 2,5 KB, o `logo-mark.svg` fica abaixo do limite de 4 KB do Vite e é embutido no JavaScript como `data:` (uma requisição a menos na sidebar). Por isso o caso 28 compara o `src` com a URL importada do próprio arquivo, e não com o nome do arquivo. Story `MarkSizes` com os três tamanhos; axe sem violações no `#storybook-root`.
>
> **Revisão 5 (2026-09-24) — fidelidade da tela de login (Spec 10, aprovado pelo usuário):** medidas do Figma comparadas numericamente em 1280×1024. (1) `BaseCard` `md`: padding de 28 px na horizontal e 24 px na vertical (era 24/20), e divisórias do cabeçalho e do rodapé no token novo `divider` (`#F1F5F9`), como no Figma. (2) `BaseBadge` ganha `size`: `sm` (padrão, 21 px, texto de 11 px, token novo `text-2xs`, raio 6 px) e `md` (30 px, `px-3 py-1.5`, raio 8 px, o selo do painel escuro). (3) O tom `neutral` do `BaseBadge` fica sem borda visível. (4) Tela de cadastro (Spec 11): `BaseCard` `lg` com padding de 32 px (`p-8`) e `BaseSectionHeader` com o texto alinhado ao topo do ícone, divisória no token `divider` e 10 px abaixo do texto (`items-start pb-2.5`).
>
> **Revisão 4 (2026-09-24) — implementação:** (1) **Cores (decisão do usuário):** o projeto usa **Tailwind 4**, cuja paleta foi redefinida em OKLCH (`red-600` virou `#E7000B`). Os tokens `--rs-*` da §7 passam a receber o **hex exato do Figma** (paleta do Tailwind 3: `#DC2626`, `#64748B`...) em vez de `var(--color-*)`. (2) **Tokens a mais**, pela regra do critério de aceite (cor usada em mais de um componente vira token): `focus-border` e `focus-ring` (foco de todos os interativos), `border-control` (borda do checkbox, D6), `danger-border`/`danger-text`/`danger-ring` e `success-soft`/`success-border`/`success-text` (BaseBadge e BaseAlert), `inverse-*` (selo sobre o painel escuro) e `text-caption` (13 px do `BaseLink` `sm`, fora da escala padrão). (3) **BaseButton carregando:** o spinner ocupa o lugar do `leadingIcon`; sem ele, o do `trailingIcon`; sem ícones, fica sobreposto ao conteúdo invisível. Assim a largura nunca muda (conferido no navegador). (4) **BaseLink:** props com default desestruturado (`withDefaults` desfazia a união discriminada `to`/`href`, e passar os dois deixava de ser erro de tipo; conferido com `vue-tsc`). (5) **Selo `brand`:** texto em `primary-hover`, porque `#DC2626` sobre `#FFF1F2` fica abaixo de 4,5:1 em 12 px (ver D13). (6) As histórias de composição ficam em `shared/components/Compositions.stories.ts`. (7) Caso 18: o jsdom não simula o espaço num checkbox nativo; o teste confere o checkbox nativo e focável, e o espaço foi verificado no navegador (Storybook). (8) `index.test.ts` garante que os 13 componentes têm um único elemento raiz (as classes de posicionamento chegam a ele). O marcador `shared/components/Component.vue` não existia.
>
> **Revisão 3 (2026-09-24) — decisões do usuário na ativação:** (1) **Logotipo:** o repositório já tinha o logotipo **vetorial** (166×40, sem fundo e sem PNG embutido) em `shared/assets/brand/RistoApp-Logo-Light.svg` e `RistoApp-Logo-Dark.svg`. Eles foram renomeados para os nomes desta spec (`logo.svg` e `logo-on-dark.svg`, este com "App" em branco), e os problemas L1–L4 da §10.13 ficam resolvidos: não há cópia provisória. (2) **Storybook:** o projeto não tinha configuração; entram `.storybook/main.ts`, `.storybook/preview.ts` e o script `storybook` no `package.json`.
>
> **Revisão 2:** fontes definidas pelo time (Plus Jakarta Sans nos títulos, Inter nos textos, Playfair Display na citação do login). Logotipo oficial recebido e analisado (seção 10.13), com versões provisórias para uso até a exportação vetorial.

> **Revisão 9 (2026-11-20) — sugestões da revisão aplicadas:** o `BaseCheckbox` ganhou a prop `hint`: a ajuda sob o rótulo, ligada à caixa por `aria-describedby` (antes do erro). Pedida pelo "Item de revenda" (Inventory 25), cuja ajuda não era lida com a caixa.
>
> **Numeração:** esta spec abre a série **UI**, separada da série de autenticação. Os componentes servem o sistema inteiro, não só o login. Futuros componentes (Select, Modal, Toast, Tabela) entram como UI-02, UI-03 etc. As specs de autenticação mantêm a numeração atual.

---

## 1. Objetivo

Criar os componentes base do RistoApp em `shared/components/`, a partir do que aparece nas telas de login e cadastro, junto com os **tokens de design** que eles consomem. Depois desta spec, as telas das Specs 10 e 11 são montadas só combinando componentes prontos, sem estilizar `<input>` e `<button>` na mão.

## 2. Escopo

**Dentro do escopo**
- Tokens de design no `style.css` (cores, fontes, raios, sombras).
- Fontes auto-hospedadas.
- 13 componentes base (seção 5).
- Stories no Storybook e testes unitários de cada componente.
- Lista de divergências do Figma a validar com o design (seção 9).

**Fora do escopo**
- Componentes específicos da autenticação: medidor de força de senha, painel escuro da marca, blocos de estatística (Specs 10 e 11, em `features/auth/components/`).
- Layouts das telas públicas (Specs 10 e 11, em `shared/layout/`).
- Select, Textarea, Modal, Toast, Tabela, Tooltip (specs UI futuras, conforme o módulo `inventory` precisar).
- Tema escuro (os tokens ficam preparados; ver R2).

---

## 3. Inventário: o que as telas usam

| Elemento no Figma | Onde aparece | Componente |
|-------------------|--------------|------------|
| Botão vermelho com seta ("Entrar no sistema", "Concluir cadastro") | Login, cadastro | `BaseButton` |
| Rótulo em maiúsculas + campo + texto à direita ("Mínimo de 8 caracteres") | Login, cadastro | `BaseField` |
| Campo com ícone à esquerda | Todos os campos | `BaseInput` |
| Campo de senha com olho | Login, cadastro | `BasePasswordInput` |
| Campo com máscara (telefone, CNPJ) | Cadastro | `BaseInput` com `mask` |
| Caixa "Lembrar de mim", aceite dos termos | Login, cadastro | `BaseCheckbox` |
| "Esqueci minha senha", "Cadastre seu restaurante", "Termos de uso", "Fale com o suporte" | Login, cadastro | `BaseLink` |
| "Acesso Seguro", "Fiscal", "ISOLADO", "ALTO PADRÃO DE MERCADO" | Login, cadastro | `BaseBadge` |
| Cartão branco com borda e sombra | Login, cadastro | `BaseCard` |
| Quadro "Ambiente Multi-tenant Dedicado" | Cadastro | `BaseAlert` |
| Quadrado rosado com ícone (usuário, loja); quadrado branco com escudo | Cadastro | `BaseIconTile` |
| Ícone + título + subtítulo + selo + linha divisória ("Dados do responsável") | Cadastro | `BaseSectionHeader` |
| Logotipo "RistoApp" (claro e sobre fundo escuro) | Login, cadastro | `BrandLogo` |
| — (não aparece, mas o botão precisa em carregamento) | — | `BaseSpinner` |

---

## 4. Recomendações para esta produção inicial

| # | Recomendação | Motivo |
|---|--------------|--------|
| R1 | **Tokens antes de componentes.** Cores, fontes, raios e sombras entram primeiro no `style.css`, com nomes semânticos (`primary`, `surface`, `border`, `text-muted`) | Os componentes usam `bg-primary`, e não `bg-red-600`. Trocar a cor da marca vira uma linha no `style.css`, em vez de uma busca em todo o código |
| R2 | **Preparar para o tema escuro, sem implementá-lo.** Os tokens semânticos apontam para variáveis CSS em `:root` | Os arquivos do Figma se chamam "(Light)", o que indica que há uma versão "(Dark)" planejada. Com os tokens como variáveis, o tema escuro será só um bloco `.dark { ... }` redefinindo as variáveis |
| R3 | **Poucos componentes, bem feitos.** Só o que as duas telas usam, com todos os estados | Componente criado "para o futuro" costuma ser redesenhado quando o uso real aparece. O `inventory` vai pedir Select e Tabela; eles entram quando houver tela para validar |
| R4 | **Definir os estados que o Figma não mostra.** Foco, erro, desabilitado, carregando e hover | O Figma só mostra o estado padrão. Sem definição, cada tela inventaria o seu. A seção 5 propõe valores, que o design deve validar (seção 9) |
| R5 | **Acessibilidade no componente, não na tela.** Rótulo ligado ao campo, `aria-invalid`, `aria-describedby`, foco visível, área de toque de 44 px | Se o componente já faz certo, nenhuma tela precisa lembrar. A área de 44 px importa em particular para tablets na cozinha, usados com pressa e às vezes com luva |
| R6 | **Componentes independentes de biblioteca de formulário.** `BaseInput` recebe `v-model` e `error`; não conhece o TanStack Form | Os mesmos componentes servem para formulários, filtros de tabela e buscas. A ligação com o TanStack Form fica nas telas |
| R7 | **Variantes por props, sem sobrescrita de classes visuais.** Quem usa pode passar classes de posicionamento (`w-full`, `mt-4`), mas não de cor ou tamanho | Se cada tela ajusta a cor do botão, o sistema perde a consistência que os componentes deveriam garantir. Isso também dispensa bibliotecas de mesclagem de classes |
| R8 | **Storybook como vitrine.** Cada componente tem uma story com todos os estados | O Storybook já está nas dependências. Ele permite revisar os componentes com o design antes de qualquer tela existir |
| R9 | **Prefixo `Base`** em todos os componentes base | É a convenção do guia de estilo oficial do Vue para componentes de base. Ajuda a distinguir `BaseButton` (shared) de `LoginForm` (feature) na leitura |
| R10 | **Props tipadas só com TypeScript** | Segue a política do zod (Spec 09, seção 4): props de componente não passam por validação em tempo de execução |

---

## 5. Dependências novas

```bash
npm install @lucide/vue @fontsource-variable/inter @fontsource-variable/plus-jakarta-sans @fontsource-variable/playfair-display
npm install -D @storybook/addon-a11y
```

| Pacote | Uso | Observação |
|--------|-----|------------|
| `@lucide/vue` | Ícones | Os ícones do Figma são do Lucide (envelope, cadeado, olho, telefone, talheres, loja, escudo, seta). É o pacote oficial atual para Vue 3. **Não usar `lucide-vue-next`**: ele foi descontinuado em março de 2026 e o próprio npm indica o `@lucide/vue` como substituto |
| `@fontsource-variable/inter` | Fonte dos textos | Rótulos, campos, botões, links, selos, descrições |
| `@fontsource-variable/plus-jakarta-sans` | Fonte dos títulos | Títulos de página, de cartão e de seção |
| `@fontsource-variable/playfair-display` | Fonte de destaque | Só a citação do painel escuro do login |
| `@storybook/addon-a11y` | Verificação automática de acessibilidade nas stories | Roda o axe em cada story e aponta contraste insuficiente, rótulos ausentes etc. |

**Fontes auto-hospedadas, e não pelo Google Fonts:** carregam do próprio domínio (sem uma conexão a mais para outro servidor) e não enviam o IP dos usuários ao Google, o que evita uma discussão de LGPD sobre transferência de dados.

---

## 6. Estrutura de arquivos

Cada componente tem três arquivos (componente, story, teste), então cada um vira pasta, seguindo a regra do projeto.

```
frontend/src/
├── main.ts                               # ALTERAR — importar as fontes
└── shared/
    ├── assets/
    │   ├── style.css                     # ALTERAR — tokens de design
    │   └── brand/
    │       ├── logo.svg                  # CRIAR — cópia otimizada (ver 10.13)
    │       ├── logo-on-dark.svg          # CRIAR — cópia otimizada (ver 10.13)
    │       └── logo-mark.svg             # CRIAR — símbolo, revisão 6 (ver 10.13)
    └── components/
        ├── index.ts                      # CRIAR — exporta todos os componentes
        ├── BaseAlert/
        │   ├── BaseAlert.vue
        │   ├── BaseAlert.stories.ts
        │   └── BaseAlert.test.ts
        ├── BaseBadge/
        ├── BaseButton/
        ├── BaseCard/
        ├── BaseCheckbox/
        ├── BaseField/
        │   ├── BaseField.vue
        │   ├── field-context.ts          # provide/inject entre Field e campos
        │   ├── BaseField.stories.ts
        │   └── BaseField.test.ts
        ├── BaseIconTile/
        ├── BaseInput/
        ├── BaseLink/
        ├── BasePasswordInput/
        ├── BaseSectionHeader/
        ├── BaseSpinner/
        └── BrandLogo/
```

O marcador `shared/components/Component.vue` é removido. As telas importam de `@/shared/components`:

```ts
import { BaseButton, BaseField, BaseInput } from '@/shared/components'
```

---

## 7. Tokens de design — `shared/assets/style.css`

Valores extraídos dos SVGs do Figma. As cores do design são quase todas da paleta padrão do Tailwind (família `slate` para neutros, `red` para a marca), o que simplifica os tokens.

```css
@import 'tailwindcss';

/* ---------------------------------------------------------------------------
 * Valores do tema claro. O tema escuro, quando existir, redefine estas
 * variáveis em um bloco .dark { ... }.
 * ------------------------------------------------------------------------- */
:root {
  --rs-brand: #d40505;                         /* vermelho do logotipo */

  --rs-primary: var(--color-red-600);          /* #DC2626 — botões, links */
  --rs-primary-hover: var(--color-red-700);
  --rs-primary-active: var(--color-red-800);
  --rs-primary-soft: var(--color-rose-50);     /* fundo do IconTile */
  --rs-primary-soft-border: var(--color-rose-100);

  --rs-surface: #ffffff;                       /* cartões */
  --rs-surface-muted: var(--color-slate-50);   /* fundo de campos e quadros */
  --rs-surface-subtle: var(--color-slate-100); /* fundo de selos */
  --rs-background: var(--color-slate-50);      /* fundo da página */

  --rs-border: var(--color-slate-200);
  --rs-border-strong: var(--color-slate-300);

  --rs-text: var(--color-slate-900);           /* títulos, valores digitados */
  --rs-text-body: var(--color-slate-600);      /* rótulos, textos de apoio */
  --rs-text-muted: var(--color-slate-500);     /* dicas, legendas (ver seção 9) */
  --rs-placeholder: var(--color-slate-400);    /* ver seção 9 */

  --rs-danger: var(--color-red-600);
  --rs-danger-soft: var(--color-red-50);
  --rs-success: var(--color-emerald-500);
  --rs-focus-ring: rgb(15 23 42 / 0.12);       /* slate-900 a 12% — ver D7 */
}

/* ---------------------------------------------------------------------------
 * Tokens expostos ao Tailwind: geram bg-primary, text-muted, border-border etc.
 * ------------------------------------------------------------------------- */
@theme inline {
  --color-brand: var(--rs-brand);
  --color-primary: var(--rs-primary);
  --color-primary-hover: var(--rs-primary-hover);
  --color-primary-active: var(--rs-primary-active);
  --color-primary-soft: var(--rs-primary-soft);
  --color-primary-soft-border: var(--rs-primary-soft-border);
  --color-surface: var(--rs-surface);
  --color-surface-muted: var(--rs-surface-muted);
  --color-surface-subtle: var(--rs-surface-subtle);
  --color-background: var(--rs-background);
  --color-border: var(--rs-border);
  --color-border-strong: var(--rs-border-strong);
  --color-text: var(--rs-text);
  --color-text-body: var(--rs-text-body);
  --color-text-muted: var(--rs-text-muted);
  --color-placeholder: var(--rs-placeholder);
  --color-danger: var(--rs-danger);
  --color-danger-soft: var(--rs-danger-soft);
  --color-success: var(--rs-success);
}

@theme {
  --font-sans: 'Inter Variable', ui-sans-serif, system-ui, sans-serif;               /* textos */
  --font-heading: 'Plus Jakarta Sans Variable', ui-sans-serif, system-ui, sans-serif; /* títulos */
  --font-display: 'Playfair Display Variable', ui-serif, Georgia, serif;             /* citação do login */

  /* Sombras medidas no Figma, unificadas (ver D2) */
  --shadow-field: 0 1px 2px rgb(15 23 42 / 0.05);
  --shadow-card: 0 10px 25px -4px rgb(15 23 42 / 0.05), 0 1px 3px rgb(15 23 42 / 0.03);
  --shadow-primary: 0 8px 24px -6px rgb(220 38 38 / 0.35);
}

body {
  @apply bg-background font-sans text-text antialiased;
}

h1, h2, h3, h4 {
  @apply font-heading;
}
```

**Raios:** os padrões do Tailwind 4 já batem com o Figma, então não há token novo.

| Uso | Figma | Classe |
|-----|-------|--------|
| Campos, botões, IconTile | 12 px | `rounded-xl` |
| Cartão do login, quadro de aviso | 16 px | `rounded-2xl` |
| Cartão do cadastro | 24 px | `rounded-3xl` |
| Selos ("Acesso Seguro"), checkbox | 4–6 px | `rounded-md` / `rounded` |
| Selo em pílula ("Fiscal") | 9,5 px | `rounded-full` |

**Nomes com prefixo `--rs-`:** evita colisão com as variáveis do próprio Tailwind (`--color-*`) e deixa claro o que é do RistoApp.

---

## 8. Convenções comuns a todos os componentes

**API**
- `<script setup lang="ts">`, props declaradas com `interface` e `withDefaults`.
- `v-model` com `defineModel()` (Vue 3.4+).
- Ícones recebidos como componente (`:leading-icon="Mail"`), nunca como string. Assim, só os ícones usados entram no pacote final.
- Tipos de variante exportados do próprio componente (`export type ButtonVariant = ...`), para as telas tiparem props dinâmicas.

**Acessibilidade**
- Ids gerados com `useId()` (Vue 3.5+), estáveis e únicos.
- **Rótulos escritos normalmente no código** ("E-mail") e transformados em maiúsculas por CSS (`uppercase`). Um leitor de tela lê "E-mail", e não letra por letra.
- Foco visível em todo elemento interativo, só com teclado (`focus-visible:`).
- Área clicável de no mínimo 44 × 44 px, mesmo quando o elemento visual é menor (caso do checkbox de 16 px).

**Tipografia**

| Família | Classe | Onde |
|---------|--------|------|
| Plus Jakarta Sans | `font-heading` | Títulos: `h1` a `h4` (aplicado automaticamente pelo `style.css`), título do `BaseSectionHeader`, título do `BaseAlert` e títulos de cartão |
| Inter | `font-sans` (padrão) | Todo o resto: rótulos, campos, botões, links, selos, descrições, mensagens de erro |
| Playfair Display | `font-display` | Só a citação do painel escuro do login (Spec 10) |

Como o Inter é o padrão do `body`, os componentes não precisam declarar a fonte, exceto onde há título.

- **Texto digitado em 16 px (`text-base`)**, mesmo que o Figma mostre cerca de 15 px. No Safari do iPhone e do iPad, campos com fonte menor que 16 px fazem a página dar zoom ao receber o foco, o que desmonta o layout no tablet da cozinha.

**Estilo**
- Só tokens semânticos (`bg-primary`, `text-muted`), nunca cores cruas (`bg-red-600`), exceto dentro do `style.css`.
- Classes recebidas de fora servem só para posicionamento (R7).

---

## 9. Divergências do Figma a validar com o design

Encontradas comparando as duas telas e medindo contraste. A spec já adota uma decisão para cada uma, mas todas devem ser confirmadas por quem desenhou.

| # | Divergência | Medida | Decisão adotada |
|---|-------------|--------|-----------------|
| D1 | Altura dos campos diferente entre as telas | Login: 46 px. Cadastro: 42 px | **44 px** (`h-11`) nas duas. É também a área de toque mínima recomendada |
| D2 | Sombra do botão diferente | Login: vermelho `red-600` a 35%. Cadastro: rosa `rose-600` a 28% | **Uma só**, em `red-600` (`--shadow-primary`) |
| D3 | Ícone do campo de senha | Login: cadeado **aberto**. Cadastro: cadeado **fechado** | Cadeado **fechado** (`Lock`). Cadeado aberto costuma sugerir "desbloqueado" ou "inseguro" |
| D4 | Textos de apoio com contraste insuficiente | `slate-400` sobre branco: **2,56:1**. O mínimo (WCAG AA) é 4,5:1 | Dicas e legendas ("Mínimo de 8 caracteres", "Precisa de suporte...") em **`slate-500` (4,76:1)** |
| D5 | Placeholder com contraste insuficiente | `slate-400` sobre `slate-50`: **2,45:1** | Mantido em `slate-400` por ora, porque todo campo tem rótulo visível. **Decisão do design:** subir para `slate-500` (4,55:1) atende o WCAG sem confundir com o texto digitado (`slate-900`) |
| D6 | Borda do checkbox pouco visível | `slate-300` sobre branco: **1,48:1**. O mínimo para contorno de controle é 3:1 | Borda em **`slate-400`** (2,56:1) como meio-termo. **Decisão do design:** `slate-500` (4,76:1) atende plenamente |
| D7 | Cor do foco não definida | — | **Foco neutro** (borda `slate-400` + anel `slate-900` a 12%). Foco vermelho se confundiria com o estado de erro, que também é vermelho |
| D8 | Estados de erro, desabilitado, hover e carregando não desenhados | — | Propostos na seção 10 de cada componente |
| D9 | Vermelho da marca é também a cor de perigo | Botão principal e erro usam `red-600` | Ações destrutivas (excluir, estornar) usam **confirmação em diálogo**, não uma cor diferente. Registrado para a spec do Modal |
| D10 | Dois vermelhos | Logotipo `#D40505`; interface `#DC2626` | Mantidos separados: `brand` só no logotipo, `primary` na interface |
| D11 | Raio do cartão | Login: 16 px. Cadastro: 24 px | Mantidos os dois, como tamanhos `md` e `lg` do `BaseCard` |
| D12 | Fonte do CNPJ | O placeholder do CNPJ usa fonte monoespaçada | `font-mono` do sistema (sem fonte nova), aplicada pela tela de cadastro via prop do `BaseInput` |
| D13 | Contraste do selo `brand` (não usado no Figma) | `#DC2626` sobre `#FFF1F2`: abaixo de 4,5:1 em 12 px (axe) | Texto em `primary-hover` (`#B91C1C`) |

---

## 10. Especificação dos componentes

Ordem sugerida de implementação: `BaseSpinner` → `BaseButton` → `BaseField` → `BaseInput` → `BasePasswordInput` → `BaseCheckbox` → `BaseLink` → `BaseBadge` → `BaseIconTile` → `BaseCard` → `BaseSectionHeader` → `BaseAlert` → `BrandLogo`.

### 10.1. `BaseSpinner`

Indicador de carregamento. Usado dentro do botão e na tela de inicialização (Spec 12).

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | 16, 20 e 32 px |
| `label` | `string` | `'Carregando'` | Texto para leitores de tela |

- `role="status"` com o `label` em texto visualmente oculto (`sr-only`).
- Herda a cor do texto (`currentColor`), para funcionar sobre fundo vermelho ou branco.
- Respeita `prefers-reduced-motion`: com a preferência ativa, a animação fica mais lenta (`motion-reduce:animate-[spin_1.5s_linear_infinite]`).

### 10.2. `BaseButton`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `variant` | `'primary' \| 'secondary' \| 'ghost'` | `'primary'` | Ver tabela abaixo |
| `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | 36, 44 e 48 px de altura |
| `type` | `'button' \| 'submit' \| 'reset'` | **`'button'`** | Tipo nativo |
| `block` | `boolean` | `false` | Ocupa toda a largura |
| `loading` | `boolean` | `false` | Mostra o spinner e bloqueia cliques |
| `disabled` | `boolean` | `false` | Desabilitado |
| `leadingIcon` | `Component` | — | Ícone antes do texto |
| `trailingIcon` | `Component` | — | Ícone depois do texto (ex.: `ArrowRight`) |

| Variante | Visual | Uso |
|----------|--------|-----|
| `primary` | Fundo `primary`, texto branco, `shadow-primary`. Hover `primary-hover`, pressionado `primary-active` | Ação principal da tela ("Entrar no sistema") |
| `secondary` | Fundo branco, borda `border`, texto `text` | Ação secundária ("Cancelar") |
| `ghost` | Sem fundo nem borda, texto `text-body`, hover `surface-subtle` | Ações discretas em barras e tabelas |

`secondary` e `ghost` não aparecem nas telas enviadas, mas qualquer formulário do `inventory` vai precisar de um botão "Cancelar". Entram agora para o `primary` não ser usado como único botão.

**Regras:**
- **`type="button"` por padrão.** O padrão do HTML é `submit`, o que faz qualquer botão dentro de um `<form>` enviar o formulário. O botão de envio declara `type="submit"` explicitamente.
- **Carregando:** o spinner substitui o `leadingIcon` (ou entra no lugar do texto em botões só de ícone), o botão ganha `aria-busy="true"` e ignora cliques. A **largura não muda**, para o layout não pular.
- **Desabilitado:** `disabled` nativo, opacidade 60%, cursor `not-allowed`, sem sombra.
- Tamanho `lg` (48 px) é o do Figma para o botão de envio. `md` (44 px) é o padrão do sistema.

```vue
<BaseButton type="submit" size="lg" block :loading="isPending" :trailing-icon="ArrowRight">
  Entrar no sistema
</BaseButton>
```

### 10.3. `BaseField`

Moldura de um campo: rótulo, texto à direita do rótulo, o campo em si, e a mensagem de erro. Não renderiza o `<input>`; recebe o campo pelo slot.

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `label` | `string` | — | Rótulo (obrigatório) |
| `hint` | `string` | — | Texto à direita do rótulo ("Mínimo de 8 caracteres") |
| `error` | `string` | — | Mensagem de erro; quando presente, o campo fica em estado de erro |
| `required` | `boolean` | `false` | Marca o campo como obrigatório para leitores de tela |

| Slot | Uso |
|------|-----|
| `default` | O campo (`BaseInput`, `BasePasswordInput` ou outro futuro) |
| `action` | Substitui o `hint` por um elemento interativo ("Esqueci minha senha") |

**Ligação entre moldura e campo (`field-context.ts`):** o `BaseField` gera os ids e os fornece por `provide`. O campo dentro do slot os recebe por `inject` e se liga ao rótulo, à dica e ao erro automaticamente.

```ts
export interface FieldContext {
  inputId: string
  describedBy: ComputedRef<string | undefined>  // ids da dica e do erro, quando existem
  invalid: ComputedRef<boolean>
  required: ComputedRef<boolean>
}

export const FIELD_CONTEXT: InjectionKey<FieldContext> = Symbol('FieldContext')
```

**Visual:**
- Rótulo: `text-xs font-semibold uppercase tracking-wider text-body`.
- Dica: `text-xs text-muted`, à direita do rótulo.
- Erro: abaixo do campo, `text-sm text-danger`, com ícone `CircleAlert` de 16 px. O ícone evita que o erro dependa só da cor para ser percebido.

**Acessibilidade:**
- `<label for="inputId">`.
- A dica e o erro têm ids próprios e entram no `aria-describedby` do campo. O leitor de tela lê a dica e o erro ao focar o campo.
- O erro **não** usa `role="alert"`. Num envio com cinco erros, cinco alertas seriam lidos ao mesmo tempo. A tela leva o foco ao primeiro campo com erro (Specs 10 e 11), e o leitor anuncia o erro dele.

```vue
<BaseField label="Senha" :error="errors.password">
  <template #action>
    <BaseLink to="/suporte" size="sm">Esqueci minha senha</BaseLink>
  </template>
  <BasePasswordInput v-model="password" autocomplete="current-password" />
</BaseField>
```

### 10.4. `BaseInput`

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model` | `string` | — | Valor |
| `type` | `'text' \| 'email' \| 'tel' \| 'password' \| 'search' \| 'url' \| 'number'` | `'text'` | Tipo nativo |
| `leadingIcon` | `Component` | — | Ícone à esquerda |
| `mask` | `string \| MaskInputOptions` | — | Máscara do `maska` |
| `monospace` | `boolean` | `false` | Fonte monoespaçada (D12) |
| `invalid` | `boolean` | — | Força o estado de erro fora de um `BaseField` |
| `disabled`, `readonly` | `boolean` | `false` | Nativos |

| Slot | Uso |
|------|-----|
| `trailing` | Elemento à direita dentro do campo (usado pelo `BasePasswordInput`) |

**Atributos nativos repassados ao `<input>`:** `placeholder`, `autocomplete`, `inputmode`, `name`, `maxlength`, `autofocus` etc. O componente usa `inheritAttrs: false` e aplica `$attrs` no `<input>`, e não na `<div>` que o envolve. Sem isso, um `autocomplete="email"` iria parar na `<div>` e seria ignorado.

**Por que a máscara é uma prop:** diretivas do Vue (como `v-maska`) aplicadas num componente vão para o elemento raiz, que aqui é a `<div>`. A máscara precisa estar no `<input>`, então o `BaseInput` aplica o `vMaska` (de `maska/vue`) internamente quando recebe a prop.

**Estados:**

| Estado | Visual |
|--------|--------|
| Padrão | Altura 44 px, `rounded-xl`, fundo `surface-muted`, borda `border`, `shadow-field`, ícone `text-placeholder` |
| Hover | Borda `border-strong` |
| Foco | Fundo `surface`, borda `slate-400`, anel de 4 px `--rs-focus-ring` (D7) |
| Erro | Borda `danger`, ícone `text-danger`; no foco, anel vermelho a 15% |
| Desabilitado | Fundo `surface-subtle`, texto `text-muted`, cursor `not-allowed` |

**Acessibilidade:** dentro de um `BaseField`, recebe `id`, `aria-describedby`, `aria-invalid` e `aria-required` do contexto. O ícone à esquerda é decorativo (`aria-hidden="true"`).

```vue
<BaseInput
  v-model="phone"
  type="tel"
  inputmode="tel"
  autocomplete="tel-national"
  :leading-icon="Phone"
  mask="(##) #####-####"
  placeholder="(11) 98765-4321"
/>
```

### 10.5. `BasePasswordInput`

Composição de `BaseInput` com o botão de mostrar e ocultar a senha no slot `trailing`.

| Prop / model | Tipo | Padrão |
|--------------|------|--------|
| `v-model` | `string` | — |
| Demais | Iguais ao `BaseInput`, exceto `type`, `mask` e `leadingIcon` (fixo em `Lock`, ver D3) | — |

- Alterna entre `type="password"` e `type="text"`.
- O botão tem `type="button"`, `aria-label` "Mostrar senha" / "Ocultar senha", `aria-pressed` e `aria-controls` apontando para o campo. Ícones `Eye` e `EyeOff`.
- O botão é alcançável pelo teclado e tem área de toque de 44 px.
- **O `autocomplete` é obrigatório na tela:** `current-password` no login e `new-password` no cadastro. É o que faz os gerenciadores de senha oferecerem a senha salva ou sugerirem uma nova.
- A senha volta a ficar oculta quando o formulário é enviado (responsabilidade da tela, via `ref` exposto: `defineExpose({ hide })`).

### 10.6. `BaseCheckbox`

| Prop / model | Tipo | Padrão | Descrição |
|--------------|------|--------|-----------|
| `v-model` | `boolean` | `false` | Marcado |
| `error` | `string` | — | Mensagem de erro (ex.: termos não aceitos) |
| `disabled` | `boolean` | `false` | Desabilitado |

| Slot | Uso |
|------|-----|
| `default` | Texto do rótulo. Aceita links ("Eu aceito os <BaseLink>Termos de uso</BaseLink>...") |

- **`<input type="checkbox">` nativo**, com aparência customizada (`appearance-none`) e o ícone `Check` sobreposto quando marcado. Nada de `<div>` clicável: o nativo já traz teclado (espaço), leitura correta e envio em formulário.
- Caixa de 16 px, `rounded`, borda `slate-400` (D6), fundo branco. Marcado: fundo `primary`, ícone branco.
- **Área clicável de 44 px de altura** no `<label>` que envolve caixa e texto.
- Com `error`: borda `danger` e mensagem abaixo, ligada por `aria-describedby`.
- Links dentro do rótulo continuam funcionando: clicar no link abre o link e não marca a caixa.

### 10.7. `BaseLink`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `to` | `RouteLocationRaw` | — | Rota interna (usa `RouterLink`) |
| `href` | `string` | — | Endereço externo (usa `<a>`) |
| `variant` | `'primary' \| 'muted' \| 'inline'` | `'primary'` | Ver tabela |
| `size` | `'sm' \| 'md'` | `'md'` | 13 e 14 px |
| `external` | `boolean` | automático | Abre em nova aba |

| Variante | Visual | Exemplo no Figma |
|----------|--------|------------------|
| `primary` | Texto `primary`, semibold, sublinhado no hover | "Cadastre seu restaurante", "Esqueci minha senha", "Fazer login" |
| `muted` | Texto `text-body`, sublinhado sempre | "Fale com o suporte" |
| `inline` | Texto `primary`, sublinhado sempre | "Termos de uso" dentro de uma frase |

- **Exatamente uma** entre `to` e `href` (erro de tipo se vierem as duas, via tipos TypeScript discriminados).
- `href` para outro domínio: `target="_blank"`, `rel="noopener noreferrer"` e o texto oculto "(abre em nova aba)" para leitores de tela.
- Links dentro de texto corrido usam `inline`, sempre sublinhado: link que só se distingue pela cor não é percebido por quem não enxerga vermelho.

### 10.8. `BaseBadge`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `tone` | `'neutral' \| 'brand' \| 'success' \| 'danger' \| 'inverse'` | `'neutral'` | Cor |
| `shape` | `'rounded' \| 'pill'` | `'rounded'` | `rounded-md` ou `rounded-full` |
| `uppercase` | `boolean` | `false` | Maiúsculas com espaçamento |
| `icon` | `Component` | — | Ícone à esquerda |

| No Figma | Configuração |
|----------|--------------|
| "Acesso Seguro" | `tone="neutral"` |
| "Fiscal" | `tone="neutral" shape="pill"` |
| "ISOLADO" | `tone="neutral" uppercase` |
| "ALTO PADRÃO DE MERCADO" (fundo escuro) | `tone="inverse" uppercase :icon="Star"` — fundo `red-950` a 60%, borda `red-500` a 30%, texto `red-400` (contraste 5,84:1) |

Selos são texto informativo, não interativo: sem foco, sem `role`.

### 10.9. `BaseIconTile`

Quadrado com ícone, usado nos cabeçalhos de seção e no quadro de aviso.

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `icon` | `Component` | — | Ícone (obrigatório) |
| `tone` | `'brand' \| 'neutral'` | `'brand'` | `brand`: fundo `primary-soft`, borda `primary-soft-border`, ícone `primary`. `neutral`: fundo branco, borda `border`, ícone `text` |
| `size` | `'sm' \| 'md'` | `'md'` | 32 e 40 px |

Decorativo: `aria-hidden="true"`. O significado está no título ao lado.

### 10.10. `BaseCard`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `size` | `'md' \| 'lg'` | `'md'` | Raio 16 px / 24 px e espaçamento interno correspondente (D11) |
| `as` | `string` | `'div'` | Elemento raiz (`section`, `article`, `form`) |

| Slot | Uso |
|------|-----|
| `header` | Cabeçalho, separado do corpo por uma linha (`border-b border-border`) |
| `default` | Corpo |
| `footer` | Rodapé opcional |

Fundo `surface`, borda `border` a 90%, `shadow-card`. A prop `as` permite que o próprio cartão seja o `<form>` na tela de cadastro, sem uma `<div>` a mais.

### 10.11. `BaseSectionHeader`

Cabeçalho de seção de formulário: "Dados do responsável", "Dados da empresa".

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `title` | `string` | — | Título (obrigatório) |
| `description` | `string` | — | Subtítulo |
| `icon` | `Component` | — | Vira um `BaseIconTile` `brand` à esquerda |
| `as` | `'h2' \| 'h3' \| 'h4'` | `'h2'` | Nível do título, para a hierarquia ficar correta na página |

| Slot | Uso |
|------|-----|
| `aside` | Elemento à direita (o selo "Fiscal") |

Termina com a linha divisória (`border-b border-border`) do Figma. Pensado também para os formulários do `inventory`, que terão várias seções.

### 10.12. `BaseAlert`

Quadro de aviso ("Ambiente Multi-tenant Dedicado") e, principalmente, **mensagem de erro geral do formulário**, que o Figma não mostra mas as Specs 10 e 11 precisam (ex.: "E-mail ou senha incorretos.", "Não foi possível conectar ao servidor.").

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `tone` | `'neutral' \| 'danger' \| 'success'` | `'neutral'` | Cor |
| `title` | `string` | — | Título em negrito |
| `icon` | `Component` | por tom | `neutral`: nenhum; `danger`: `CircleAlert`; `success`: `CircleCheck` |
| `live` | `boolean` | `false` | Anuncia o conteúdo ao aparecer |

| Slot | Uso |
|------|-----|
| `default` | Texto |
| `badge` | Selo ao lado do título ("ISOLADO") |

| Tom | Visual |
|-----|--------|
| `neutral` | Fundo `surface-muted`, borda `border`, `rounded-2xl`, ícone em `BaseIconTile` `neutral` (como no Figma) |
| `danger` | Fundo `danger-soft`, borda `red-200`, texto `red-800` |
| `success` | Fundo `emerald-50`, borda `emerald-200`, texto `emerald-800` |

- O título usa `font-heading` (Plus Jakarta Sans). Não é um `h2`–`h4`, porque o quadro não abre uma seção da página.
- Com `live`: `danger` usa `role="alert"` (anúncio imediato); os outros, `role="status"` (anúncio educado). O quadro informativo estático do cadastro fica sem `live`.
- **O texto do quadro "Ambiente Multi-tenant Dedicado" precisa ser revisto antes de ir para a tela** (Spec 11): ele promete banco de dados independente e criptografia de ponta a ponta, o que o sistema não faz. O componente não depende disso, mas a story não deve usar esse texto como exemplo.

### 10.13. `BrandLogo`

| Prop | Tipo | Padrão | Descrição |
|------|------|--------|-----------|
| `variant` | `'default' \| 'on-dark' \| 'mark'` | `'default'` | "App" em preto, "App" em branco, ou só o símbolo (revisão 6) |
| `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | Altura de 24, 32 e 40 px |

- **Variante `mark`:** quadrada (`width` igual a `height`): 24, 32 ou 40 px. O desenho foi feito numa grade de 32 px, então `md` é o tamanho mais nítido e o recomendado. Mesmo `alt="RistoApp"`, porque o símbolo sozinho continua representando a marca.
- **O símbolo tem a colher vazada:** ela mostra a cor do fundo, como no logotipo completo. Sobre fundos claros (`surface`, `sidebar`, `background`) funciona sem ajuste; sobre fundo escuro, não usar até existir a versão `on-dark` (revisão 6, item 4).

- Renderizado como `<img>` com `alt="RistoApp"`, `width` e `height` declarados (evita o salto de layout enquanto a imagem carrega). Quando for o link para a página inicial, quem usa envolve o logo num `BaseLink`.

#### Arquivo de origem e arquivos da aplicação

| Local | Papel |
|-------|-------|
| `.agent/docs/auth/figma/logo/RistoAppLogo.svg` | **Original de referência**, como veio do design. Não é importado pelo código |
| `frontend/src/shared/assets/brand/logo.svg` | Cópia usada pela aplicação, fundo claro |
| `frontend/src/shared/assets/brand/logo-on-dark.svg` | Cópia usada pela aplicação, fundo escuro (painel do login) |
| `.agent/docs/auth/figma/logo/RistoAppIcon.svg` | **Original de referência do símbolo** (revisão 6). Não é importado pelo código |
| `frontend/src/shared/assets/brand/logo-mark.svg` | Cópia usada pela aplicação: símbolo, fundo claro (sidebar recolhida) |

A aplicação não importa direto da pasta `.agent/`: ela fica fora do `src/` do frontend, o Vite não serve arquivos de fora da raiz do projeto sem configuração extra, e a pasta pode nem existir dentro da imagem Docker do frontend.

#### Problemas do arquivo original

| # | Problema | Efeito | Situação |
|---|----------|--------|----------|
| L1 | **Fundo branco embutido** (um retângulo branco do tamanho do logo) | Um quadro branco aparece em volta do logo no fundo `slate-50` do login e no painel escuro | **Corrigido** nas cópias provisórias |
| L2 | **O ícone do prato com a colher é uma imagem PNG** de 768 × 768 px dentro do SVG, e não um desenho vetorial | O arquivo tem **253 KB**, sendo cerca de 180 KB só de PNG. Um logo vetorial desse tipo costuma ter menos de 10 KB. É carregado logo na primeira tela, antes do login | **Reduzido** nas cópias provisórias (38 KB). A solução definitiva é o ícone vetorial |
| L3 | **Não existe versão para fundo escuro**; "App" é preto puro (`#000000`) | Ilegível no painel escuro do login | **Corrigido** nas cópias provisórias: "App" em branco na versão `on-dark` |
| L4 | Arquivo exportado por ferramenta que gera ids aleatórios e filtros desnecessários | Difícil de manter e de otimizar | Pendente, junto com L2 |

#### Cópias provisórias

Entregues junto com esta revisão, para as Specs 10 e 11 não ficarem bloqueadas:

- `logo.svg`: sem o fundo branco, com o PNG do ícone reduzido para 256 px (suficiente para exibir o logo a até 48 px de altura em telas de alta densidade).
- `logo-on-dark.svg`: igual, com "App" em branco.

**Pedido ao design:** exportar o logotipo como **SVG 100% vetorial**, sem fundo e sem imagens embutidas, em duas versões (fundo claro e fundo escuro). Quando chegar, substitui as cópias provisórias sem mudar nenhum código, porque os nomes e o componente continuam os mesmos.

## 11. Storybook

- Uma story por componente, com uma variação por estado relevante: padrão, hover (via `pseudo-states`, se instalado), foco, erro, desabilitado, carregando.
- Uma story de composição por tela: "Formulário de login" e "Seção de cadastro", montadas só com os componentes base e **dados fictícios**, para o design comparar com o Figma lado a lado.
- O `@storybook/addon-a11y` roda em todas as stories. Violação de contraste ou de rótulo aparece na aba "Accessibility".
- As fontes e o `style.css` são importados no `.storybook/preview.ts`, para as stories terem a mesma aparência da aplicação.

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