# Figma: o usuário edita os frames durante a sessão; releia a estrutura antes de cada script

- **Data:** 2026-12-18
- **Módulo:** _shared
- **Spec relacionada:** —
- **Tipo:** armadilha

## Contexto
Sessão de design de Pedidos e Recebimento. Entre um pedido e outro, o usuário apagou um frame, um botão, um filtro e colunas inteiras direto no Figma.

## Aprendizado
Scripts que dependem de `node-id`, nomes ou da ordem dos filhos (ex.: `r.children[2]`) falham com `null` ou mexem no nó errado quando o arquivo mudou desde a leitura anterior. Uma "correção" pedida pelo usuário pode já ter sido feita por ele.

## Como aplicar
Antes de editar, faça uma leitura curta do trecho (nomes e textos dos filhos) e confira a contagem esperada; se o nó sumiu ou mudou, informe o usuário em vez de recriar. Prefira localizar por nome ou texto a localizar por índice.
