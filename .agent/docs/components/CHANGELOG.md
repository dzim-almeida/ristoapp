# Componentes — Histórico de alterações

## 2026-09-24 — UI-01 Revisão 5 (fidelidade do login)
**Módulos afetados:** components, auth
### Alterado
- `BaseCard` `md`: padding 28/24 px; divisórias com o token `divider`.
- `BaseBadge`: prop `size` (`sm`/`md`); tom `neutral` sem borda.
- `style.css`: tokens `divider` e `text-2xs` (11 px); `strength-weak`, `strength-fair` e `glow` (Spec 11).
- `BaseCard` `lg`: padding 32 px. `BaseSectionHeader`: texto no topo do ícone, divisória `divider` com 10 px (Spec 11).
### Decisões
- Ajustes aprovados pelo usuário para reproduzir o Figma da tela de login (Spec 10).

## 2026-09-24 — UI-01 Componentes primitivos
**Módulos afetados:** components, auth (logotipo em `shared/assets/brand/`)
### Adicionado
- 13 componentes `Base*` com teste e história; `index.ts`; composições de login e cadastro.
- Tokens de design em `style.css`; fontes auto-hospedadas importadas no `main.ts` e no Storybook.
- `.storybook/main.ts`, `.storybook/preview.ts`, script `storybook`.
- Dependências: `@lucide/vue`, `@fontsource-variable/{inter,plus-jakarta-sans,playfair-display}`, `@storybook/addon-a11y`.
### Alterado
- Logotipo: `RistoApp-Logo-Light.svg` → `logo.svg` e `RistoApp-Logo-Dark.svg` → `logo-on-dark.svg` (usuário).
### Decisões
- Hex exato do Figma nos tokens, porque a paleta do Tailwind 4 difere da do Tailwind 3 (usuário).
- Configuração do Storybook incluída na spec (usuário).
- Tokens a mais (foco, controle, tons de sucesso e perigo, inverso, `text-caption`) e selo `brand` com texto mais escuro por contraste (Revisão 4).
