# Coluna nova numa tabela de larguras fixas passa do cartão e esconde as ações à direita

- **Data:** 2026-11-21
- **Módulo:** sales
- **Spec relacionada:** Sales 17
- **Tipo:** armadilha

## Contexto
O pareamento já usava quase toda a largura do cartão (seletor `w-68`, sugestão `w-80`). A Sales 17 acrescentou a caixa de seleção e a coluna de ações: os testes passaram, mas no Storybook a tabela media 1091 px num cartão de 958 px e o botão "Ignorar", a ação principal pedida, ficava fora da tela, só visível rolando a tabela.

## Aprendizado
O `BaseTable` rola na horizontal em vez de quebrar, então coluna que não cabe some sem erro nem aviso. Testes de componente (jsdom) não medem largura. Encolher as colunas fixas até caber deixou o texto da sugestão espremido; o que resolveu foi tirar uma coluna (a sugestão foi para baixo do campo "Ligar a").

## Como aplicar
Ao acrescentar coluna a uma tabela do `sales`, abra a story a 1400 px e compare `table.scrollWidth` com a largura do cartão (Playwright `page.evaluate`). Passou: junte informação numa célula antes de encolher larguras.
