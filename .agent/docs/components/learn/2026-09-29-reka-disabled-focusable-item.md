# Reka UI: item desabilitado e focável exige `as-child`, sem `data-disabled`

- **Data:** 2026-09-29
- **Módulo:** components
- **Spec relacionada:** UI-02 (D2, revisão 3); vale para o `BaseIconButton` da UI-03
- **Tipo:** padrão validado

## Contexto
A UI-02 quer itens desabilitados alcançáveis pelas setas (WAI-ARIA). Com o `disabled` da Reka, o item some da navegação.

## Aprendizado
- A navegação da Reka pula todo item com `data-disabled` (`Collection` filtra por `dataset.disabled`).
- O `MenuItemImpl` define `aria-disabled` e `data-disabled` depois dos `$attrs`: um `aria-disabled` passado como atributo é sobrescrito por `undefined`.
- Com `as-child`, o `Slot` faz `mergeProps(attrs, props do filho)`: os atributos do **nosso** elemento vencem.
- O `DropdownMenuRadioItem` chama `onValueChange` mesmo com o `select` cancelado.

## Como aplicar
Não passe `disabled` à Reka. Use `as-child` com `:aria-disabled` no próprio elemento, estilize com `aria-disabled:` e cancele o `@select` com `preventDefault()`. Em grupos de opção, o grupo precisa ignorar o valor das opções desabilitadas.
