# Componentes — Resumo da implementação

_Última atualização: 2026-09-29 (UI-01, revisão 6)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Tokens | `style.css`: cores com o hex exato do Figma, fontes (Inter, Plus Jakarta Sans, Playfair Display, auto-hospedadas), sombras e `text-caption` | UI-01 |
| Componentes | `BaseAlert`, `BaseBadge`, `BaseButton`, `BaseCard`, `BaseCheckbox`, `BaseField`, `BaseIconTile`, `BaseInput`, `BaseLink`, `BasePasswordInput`, `BaseSectionHeader`, `BaseSpinner`, `BrandLogo` | UI-01 |
| Storybook | `.storybook/` (fontes, tokens, router em memória, addon a11y), 55 histórias, incluindo as composições "Formulário de login" e "Seção de cadastro" | UI-01 |
| Marca | `BrandLogo variant="mark"` (símbolo quadrado, 24/32/40 px) a partir de `logo-mark.svg` | UI-01 rev. 6 |
| Ícones do navegador | `favicon.svg`, `favicon.ico` (16/32/48) e `apple-touch-icon.png` (180) em `frontend/public/`, ligados no `index.html` | UI-03 §10.14 |
| Testes | 69 testes de componente, incluindo a guarda de elemento raiz único (`index.test.ts`), e o teste do `index.html` (`shared/layout/MainLayout/MainLayout.test.ts`) | UI-01, UI-03 |

## Arquivos principais
- `frontend/src/shared/assets/style.css`: tokens
- `frontend/src/shared/components/index.ts`: barril de exportação
- `frontend/src/shared/components/Base*/`: componente, teste e história por pasta
- `frontend/src/shared/assets/brand/logo.svg` e `logo-on-dark.svg`: logotipo vetorial; `logo-mark.svg`: símbolo (idêntico a `.agent/docs/auth/figma/logo/RistoAppIcon.svg`)
- `frontend/public/favicon.*`, `apple-touch-icon.png`: ícones do navegador (o `favicon.svg` tem disco branco atrás do desenho)
- `frontend/.storybook/`: configuração do Storybook

## Como usar / integrar
- `import { BaseButton, BaseField, BaseInput } from '@/shared/components'`.
- Campo de formulário: `<BaseField label error hint><BaseInput v-model ... /></BaseField>`. O `BaseField` liga rótulo, dica e erro ao campo sozinho.
- Botão de envio: `type="submit"` explícito (o padrão é `button`) e `:loading` durante a requisição.
- Storybook: `npm run storybook` (porta 6006).
- Símbolo: `<BrandLogo variant="mark" />` só sobre fundo claro (ainda não há versão para fundo escuro).
- Selo: `size="sm"` (padrão, 21 px) ou `size="md"` (30 px, painel escuro).

## Pendências conhecidas
- Versão do símbolo e do logotipo para fundo escuro (pedir ao design junto com o tema escuro).
- Conferir o favicon em abas claras e escuras (Chrome, Firefox, Safari) e o atalho no iPad real (roteiro da Etapa 5 do plano).
- Validar com o design as divergências D1–D13 da UI-01 §9 (placeholder D5 e borda do checkbox D6 em meio-termo de contraste).
- Estados de hover/foco nas histórias dependem de interação: o addon `pseudo-states` não está instalado.
- Texto do quadro "Ambiente Multi-tenant Dedicado" em revisão (UI-01 §10.12, Spec 11 §10).
