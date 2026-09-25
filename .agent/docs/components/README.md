# 🧩 Componentes base — RistoApp

Série **UI** (`@/specs/components/`): os componentes primitivos `Base*` de `frontend/src/shared/components/` e os tokens de design de `shared/assets/style.css`. Servem o sistema inteiro, não só a autenticação.

> Rascunho criado pelo agente ao concluir a UI-01 (módulo novo pede `README.md`, ver `@/docs/README.md`). O time pode reescrevê-lo.

## Princípios (UI-01 §4)
- **Tokens antes de componentes:** cor, fonte, raio e sombra vêm de tokens semânticos (`bg-primary`, `text-text-muted`), nunca da paleta crua.
- **Acessibilidade no componente:** rótulo ligado ao campo, `aria-*` de estado, foco visível só no teclado, área de toque de 44 px.
- **Independentes de biblioteca de formulário:** `v-model` + `error`; a ligação com o TanStack Form fica nas telas.
- **Variantes por props:** quem usa só passa classes de posicionamento (`w-full`, `mt-4`).
- **Storybook como vitrine**, com o `@storybook/addon-a11y` em todas as histórias.
