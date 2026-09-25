# Vue: comentário antes da raiz vira fragmento; `withDefaults` desfaz união de props

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** UI-01 (components)
- **Tipo:** armadilha

## Contexto
Dois bugs silenciosos nos `Base*`: classes do pai (`class="mt-4"`) sumindo, e `<BaseLink to href>` compilando sem erro de tipo.

## Aprendizado
- Um `<!-- comentário -->` antes do elemento raiz do `<template>` é mantido em dev: o componente vira fragmento e os atributos do pai deixam de cair na raiz.
- `withDefaults(defineProps<A | B>())` reconstrói o tipo e desfaz a união discriminada. Com defaults na desestruturação (`const { x = 1 } = defineProps<...>()`), a união vale no `vue-tsc`.
- Prop booleana ausente vira `false` (casting do Vue), a menos que tenha `default` declarado. Para um "automático" (`undefined`), declare `x = undefined`.

## Como aplicar
Comentários sempre dentro da raiz. Props em união: default por desestruturação. O `shared/components/index.test.ts` pega regressão de raiz única.
