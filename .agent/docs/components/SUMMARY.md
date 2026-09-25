# Componentes — Resumo da implementação

_Última atualização: 2026-09-24 (UI-01, revisão 5)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Tokens | `style.css`: cores com o hex exato do Figma, fontes (Inter, Plus Jakarta Sans, Playfair Display, auto-hospedadas), sombras e `text-caption` | UI-01 |
| Componentes | `BaseAlert`, `BaseBadge`, `BaseButton`, `BaseCard`, `BaseCheckbox`, `BaseField`, `BaseIconTile`, `BaseInput`, `BaseLink`, `BasePasswordInput`, `BaseSectionHeader`, `BaseSpinner`, `BrandLogo` | UI-01 |
| Storybook | `.storybook/` (fontes, tokens, router em memória, addon a11y), 55 histórias, incluindo as composições "Formulário de login" e "Seção de cadastro" | UI-01 |
| Testes | 68 testes de componente, incluindo a guarda de elemento raiz único (`index.test.ts`) | UI-01 |

## Arquivos principais
- `frontend/src/shared/assets/style.css`: tokens
- `frontend/src/shared/components/index.ts`: barril de exportação
- `frontend/src/shared/components/Base*/`: componente, teste e história por pasta
- `frontend/src/shared/assets/brand/logo.svg` e `logo-on-dark.svg`: logotipo vetorial
- `frontend/.storybook/`: configuração do Storybook

## Como usar / integrar
- `import { BaseButton, BaseField, BaseInput } from '@/shared/components'`.
- Campo de formulário: `<BaseField label error hint><BaseInput v-model ... /></BaseField>`. O `BaseField` liga rótulo, dica e erro ao campo sozinho.
- Botão de envio: `type="submit"` explícito (o padrão é `button`) e `:loading` durante a requisição.
- Storybook: `npm run storybook` (porta 6006).
- Selo: `size="sm"` (padrão, 21 px) ou `size="md"` (30 px, painel escuro).

## Pendências conhecidas
- Validar com o design as divergências D1–D13 da UI-01 §9 (placeholder D5 e borda do checkbox D6 em meio-termo de contraste).
- Estados de hover/foco nas histórias dependem de interação: o addon `pseudo-states` não está instalado.
- Texto do quadro "Ambiente Multi-tenant Dedicado" em revisão (UI-01 §10.12, Spec 11 §10).
