# Mapa de mensagens com getter: o spread copia o valor e a regra deixa de acompanhar a tela

- **Data:** 2026-12-21
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 58
- **Tipo:** armadilha

## Contexto

`useExecutionAction(run, messages)` lê o mapa `messages` só quando o erro chega. Na recontagem, o texto de `RECOUNT_RESPONSIBLE_INVALID` muda conforme a contagem tem cartões, e a contagem carrega depois de o composable ser criado. A primeira versão repartia o getter em dois mapas com `...invalidResponsible`: o spread chama o getter na hora e copia o valor, então a regra ficava presa ao que valia na criação. O teste com `useRequestRecount(true)` passava mesmo assim.

## Aprendizado

- `{ ...objetoComGetter }` não preserva o getter: ele vira uma propriedade com o valor daquele instante.
- Para o mapa acompanhar uma ref, monte-o com `Object.defineProperty(copia, chave, { enumerable: true, get })` depois da cópia, ou passe uma função em vez de um objeto.
- O teste que pega isso muda a ref **depois** de montar o composable (`loaded.value = true`) e só então provoca o erro. Um teste que já nasce com o valor final não prova nada.

## Como aplicar

Ao dar a um composable uma regra que depende de dado carregado depois (a contagem, o papel), passe `MaybeRefOrGetter` e leia com `toValue` no momento do uso, nunca na criação. Veja `useRequestRecount.ts`.
