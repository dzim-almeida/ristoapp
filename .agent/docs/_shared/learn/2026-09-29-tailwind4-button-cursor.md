# Tailwind 4: botões usam o cursor de seta; o `pointer` volta por uma regra de base

- **Data:** 2026-09-29
- **Módulo:** _shared
- **Spec relacionada:** UI-02 revisão 4
- **Tipo:** decisão

## Contexto
O usuário notou a seta sobre os botões e os itens do menu. O preflight do Tailwind 4 trocou o `cursor: pointer` dos botões por `cursor: default`.

## Aprendizado
O `style.css` tem uma regra em `@layer base` que dá `cursor: pointer` a `button` e `[role='button']` habilitados. Utilitários (`cursor-not-allowed`, `cursor-wait`) vencem a base. Elementos clicáveis que não são botão (itens de menu, `role="menuitem"`) precisam de `cursor-pointer` na classe.

## Como aplicar
Não repita `cursor-pointer` em cada `<button>`. Em elemento clicável que não seja botão nem link, declare `cursor-pointer`, e `cursor-not-allowed` no estado desabilitado.
