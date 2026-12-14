# `BaseCombobox` fora do modo `search-only` não lista opções sem termo digitado

- **Data:** 2026-12-12
- **Módulo:** _shared
- **Spec relacionada:** Inventory 48 (`LinkCategoryDialog`)
- **Tipo:** armadilha

## Contexto
O diálogo "Vincular existente" precisa mostrar a lista de categorias já ao abrir, sem o usuário digitar. Com o `BaseCombobox` no modo padrão, o painel mostrou só a `hint` e nenhuma opção.

## Aprendizado
Sem termo, o `BaseCombobox` padrão exibe apenas a `hint`; as opções só aparecem depois de digitar. O modo `search-only` lista as opções sem termo, mas não guarda a escolha no campo.

## Como aplicar
Quando a lista tem de abrir sem termo, use `search-only`, guarde a opção escolhida em estado local e copie o rótulo para o texto de busca. Não altere `shared/` para isso sem aprovação (divergência).
