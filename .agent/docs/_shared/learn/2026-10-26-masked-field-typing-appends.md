# No navegador do agente, digitar num campo com máscara já preenchido anexa ao texto

- **Data:** 2026-10-26
- **Módulo:** _shared
- **Spec relacionada:** Tech-spec 08 (verificação final da série)
- **Tipo:** armadilha

## Contexto
Na verificação final, a líquida da cebola ficou "0,299" depois de digitar "0,3". O campo já mostrava "0,299" (calculado pelo FC padrão), e o foco por `element.focus()` põe o cursor no fim.

## Aprendizado
`focus()` seguido de `computer` `type` acrescenta ao texto do campo. Nos `BaseDecimalInput` a máscara descarta o excesso de casas e o valor parece não ter mudado, o que se confunde com um bug da tela.

## Como aplicar
Antes de digitar num campo que pode ter valor, chame `select()` no mesmo script do `focus()` (`const i = document.querySelector(...); i.focus(); i.select()`). Confira o valor com `input.value` depois do `blur`.
