# O padrão de um `defineModel` fica só no filho: o pai lê `undefined` até a primeira edição

- **Data:** 2026-11-10
- **Módulo:** components
- **Spec relacionada:** Production 13 (R16), `BaseLotCodeInput`
- **Tipo:** armadilha

## Contexto
No modal "Separar insumo", digitar o número do lote e clicar em "Buscar" dava "Lote não encontrado". Bastava mexer no campo do prefixo para funcionar. O Enter funcionava sempre.

## Aprendizado
`defineModel('prefix', { default: () => 'OP-2026-' })` mostra o padrão no campo, mas **não emite** `update:prefix`. O pai que liga `v-model:prefix="prefix"` com `ref(undefined)` continua com `undefined` até o usuário editar o prefixo. Quem monta o código no pai (`${prefix ?? ''}${number}`) envia só o número. O Enter funcionava porque o `submit` do filho usa o valor local, com o padrão.

## Como aplicar
- Quando um valor nasce como padrão de um `defineModel`, a ação que usa esse valor fica no filho. No `BaseLotCodeInput`, o slot `append` entrega o `submit` do próprio campo (`#append="{ submit }"`): use esse `submit` em vez de montar o código no pai.
- Teste de regressão: clicar no botão sem tocar no campo que tem o padrão. Testar só com Enter, ou digitando no campo do padrão, esconde o defeito.
