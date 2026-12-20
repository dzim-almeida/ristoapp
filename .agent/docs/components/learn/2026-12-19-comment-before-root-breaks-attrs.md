# Comentário antes do elemento raiz faz o template virar fragmento e os atributos não caem na raiz

- **Data:** 2026-12-19
- **Módulo:** components
- **Spec relacionada:** UI 18 (`BaseActionBar`)
- **Tipo:** armadilha

## Contexto
O `BaseActionBar` tinha um comentário HTML no topo do `<template>`, antes do `<div>` raiz. Os testes de `class` e `data-part` passados de fora falharam (`classes()` vazio, `attributes('data-part')` indefinido), e o teste do barrel `index.test.ts` ("passa classes de posição para o elemento raiz") também.

## Aprendizado
No Vue 3 em desenvolvimento e nos testes, um comentário no nível raiz do template conta como um nó a mais: o componente passa a ter um fragmento (comentário + `div`) e o `inheritAttrs` não sabe em qual elemento aplicar `class` e `data-part`. Em produção os comentários saem do build, então o defeito só aparece em desenvolvimento e nos testes.

## Como aplicar
- Em componente `Base*`, que precisa de uma raiz única (UI-01 R7), não escreva comentário HTML antes do elemento raiz. Comente no `<script>` ou dentro do elemento.
- O teste de barrel que confere `class` na raiz de cada componente pega esse erro; rode-o ao criar um componente novo.
