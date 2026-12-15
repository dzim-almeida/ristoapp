# `sr-only` dentro de uma tabela rolável sem `relative`: a página rola para o lado no celular

- **Data:** 2026-12-04
- **Módulo:** _shared
- **Spec relacionada:** Operational 10 (verificação no navegador)
- **Tipo:** armadilha

## Contexto
O `MyMovementsTable` monta a tabela à mão, num `div` com `overflow-x-auto`, e o cabeçalho da coluna do menu traz `<span class="sr-only">Ações</span>`. Com a coluna "Quem" do aparelho, a tabela ficou mais larga que a tela de 390 px.

## Aprendizado
O `sr-only` é `position: absolute`. Sem um ancestral posicionado, o bloco de contenção dele é a página, não o contêiner rolável: o `span` "escapa" do `overflow-x-auto` e alarga o documento. A tabela rolava dentro do cartão, como esperado, e a página inteira rolava 225 px para o lado. Os testes não pegam (jsdom não faz layout); só a medida no navegador (`scrollWidth - clientWidth` do `documentElement`) mostrou. O `BaseTable` não tem o problema porque o contêiner dele já é `relative`.

## Como aplicar
Todo contêiner com `overflow-x-auto` que tenha `sr-only` (ou qualquer filho absoluto) dentro leva `relative`. Prefira o `BaseTable`; numa tabela feita à mão, copie o `relative overflow-x-auto` dele. Na verificação responsiva, meça a rolagem do documento, não só a do cartão.
