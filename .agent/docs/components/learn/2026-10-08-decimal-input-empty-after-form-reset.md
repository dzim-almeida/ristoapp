# `BaseDecimalInput` abria vazio quando o formulário se preenchia durante a montagem

- **Data:** 2026-10-08
- **Módulo:** components
- **Spec relacionada:** UI-05 (Revisão 7); Inventory 08 (Revisão 5)
- **Tipo:** armadilha

## Contexto
No detalhe do insumo, Estoque mínimo, Estoque máximo e a Quantidade da embalagem (diálogo de edição) abriam vazios, embora o formulário tivesse os valores salvos. O teste do `BaseDecimalInput` sozinho, montado já com o valor, passava.

## Aprendizado
Três coisas se somavam:
1. O `setValue` do `vue-currency-input` não faz nada enquanto a biblioteca não segura o `<input>`, o que só acontece depois do primeiro render.
2. A tela monta o campo com `null` e o `form.reset(...)` do item salvo chega no mesmo ciclo.
3. O `v-model` do `<input>` no `BaseInput` escreve no gancho `mounted` o texto do **primeiro** render (vazio). Esse gancho roda depois que a biblioteca já formatou "5", e apaga o campo. Como nada mais muda, o campo fica vazio: o `BaseInput` recebe "5" e o `formattedValue` é "5", mas o `input.value` é `""`.

Os sinais enganam: o `model`, o `formattedValue` e a prop do `BaseInput` estão certos, só o DOM não está. Tirar a `v-maska` não muda nada.

## Como aplicar
- O `BaseDecimalInput` aplica o valor de fora num `watch([model, inputRef], …, { flush: 'post' })` e, depois de um `nextTick`, alinha o `<input>` com o `formattedValue` (`showFormatted`, nunca com o campo em foco). Não trocar isso por um `watch(model, { immediate: true })`.
- Para reproduzir um caso parecido, monte o campo com `null` e mude o valor logo em seguida (ou use a tela real), e confira o `input.value` do DOM, não só o `v-model`.
