# Combobox da Reka sem seleção persistente: o campo guarda o texto depois de escolher

- **Data:** 2026-11-20
- **Módulo:** components
- **Spec relacionada:** Sales 13 (busca do registro manual), UI-06 revisão 6
- **Tipo:** armadilha

## Contexto
Na busca do registro manual, escolher um prato devia adicionar a linha e limpar a busca. A linha entrava, o pai emitia `update:search('')`, mas o campo continuava com "ca".

## Aprendizado
O `ComboboxInput` da Reka só reescreve o texto quando o `modelValue` do `ComboboxRoot` muda (o `watch` chama `resetSearchTerm`). Numa busca que age e não guarda escolha, o pai mantém `modelValue` em `null`: nada muda e o texto digitado fica. Sem `modelValue` no próprio `ComboboxInput`, ele é passivo (`useVModel` com `passive`, decidido na montagem) e ignora o termo do pai.

## Como aplicar
- No `BaseCombobox` com `searchOnly`, o `ComboboxInput` recebe `modelValue: search` (controlado pelo termo da tela). No modo de seleção ele continua sem `modelValue`, porque o texto vem do `display-value` (revisão 1 da UI-06).
- Teste de regressão: depois de escolher, conferir o valor do `<input>` e não só o evento `update:search`.
