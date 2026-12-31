# A janela de 1024 px deixa só 704 px ao conteúdo: o story passa e o app corta

- **Data:** 2026-12-31
- **Módulo:** _shared
- **Spec relacionada:** Dashboard 15
- **Tipo:** armadilha

## Contexto
Os blocos do Painel usavam `lg:` e `md:` e tinham sido conferidos no Storybook, que não tem o menu lateral.

## Aprendizado
O menu ocupa 256 px a partir de 1024 px. Entre 1024 e uns 1200 px o conteúdo tem a largura do tablet, mas `lg:` já aplica o desenho do computador: rótulos cortados, nomes sem espaço, colunas fora da tela. Nada disso aparece no story nem em 1280, 768 e 390 px.

## Como aplicar
Em bloco cujo desenho depende da largura, use `@container` no elemento de fora e `@4xl:` (896 px) dentro dele; `BaseTable` já é um container. Confira também no app, com o menu, em 1024 px.
