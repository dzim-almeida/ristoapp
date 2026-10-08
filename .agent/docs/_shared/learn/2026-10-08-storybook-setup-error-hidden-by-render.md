# Story com "Cannot read properties of undefined" no render: o erro real é do setup

- **Data:** 2026-10-08
- **Módulo:** _shared
- **Spec relacionada:** NAV-01 (story "Layout/AppShell"), Inventory 05
- **Tipo:** armadilha

## Contexto
A story "Layout/AppShell" passou a mostrar `Cannot read properties of undefined (reading 'notice')` em `InventoryView.vue` depois que o Estoque ganhou a tela real. O stack aponta para o render, o que leva a procurar o defeito no template.

## Aprendizado
Quando o `setup` de um `<script setup>` lança um erro, o Vue registra o erro e renderiza mesmo assim, com o estado vazio. A primeira expressão do template que usa uma variável do setup quebra, e é esse segundo erro que o Storybook mostra na tela. O erro real é o **primeiro** do console. Aqui era `getActivePinia()` sem Pinia, porque o `.storybook/preview.ts` só instala o router: Pinia, `QueryClient` e `configureSession` ficam a cargo de cada story.

## Como aplicar
- Erro de render "reading X of undefined" numa story: leia o console do iframe (`read_console_messages`) e procure o primeiro erro, que vem do `setup`.
- Uma story que monta views reais (rotas reais ou composição) precisa do contexto que elas usam: `createPinia` + `setActivePinia` com sessão e `provide(VUE_QUERY_CLIENT, ...)`, como em `InventoryView.stories.ts` e `src/AppShell.stories.ts`. Não instale Pinia com `app.use` no `preview.ts`: o componente injetaria essa instância, e não a sessão que a story ativa com `setActivePinia`.
