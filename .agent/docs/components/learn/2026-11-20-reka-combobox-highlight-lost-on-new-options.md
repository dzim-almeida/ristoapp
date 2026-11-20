# Combobox da Reka: o Enter não faz nada quando o termo troca as opções

- **Data:** 2026-11-20
- **Módulo:** components
- **Spec relacionada:** Sales 13 (busca do registro manual), UI-06 revisão 7
- **Tipo:** armadilha

## Contexto
Na verificação ponta a ponta, a busca do registro manual abria com as primeiras opções e, depois de digitar "chopp", o Enter não adicionava nada. Os testes de componente passavam: neles a lista do termo era igual à lista inicial.

## Aprendizado
A Reka destaca a primeira opção sozinha só quando a lista estava vazia antes (`filterState` com `count === 0`). Com `ignore-filter` e as opções trocadas pela tela, o destaque fica numa opção que já não existe e o Enter não escolhe nada.

## Como aplicar
- O `BaseCombobox` observa as opções e, com a lista aberta, chama `highlightFirstItem` do `ComboboxRoot` depois do `nextTick`.
- Teste de regressão: abra com uma lista, troque as opções por outras e aperte Enter. Testar com a mesma lista antes e depois esconde o defeito.
