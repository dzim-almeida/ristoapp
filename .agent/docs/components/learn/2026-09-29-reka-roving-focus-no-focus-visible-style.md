# Itens da Reka: não estilizar `:focus-visible` à parte do destaque

- **Data:** 2026-09-29
- **Módulo:** components
- **Spec relacionada:** UI-02 revisão 5; vale para a navegação da UI-03
- **Tipo:** armadilha

## Contexto
O item do menu tinha um contorno de foco só para teclado (`focus-visible:`) sobre o destaque (`data-highlighted:`). O usuário viu a borda inconsistente, e a tentativa de uma borda só de teclado também apareceu no hover do mouse.

## Aprendizado
- A Reka chama `item.focus()` no `pointermove`: o item com mouse também fica focado.
- Depois de qualquer tecla, o Chrome mantém a heurística de teclado: o foco programático do hover passa a casar com `:focus-visible`.
- No Tailwind 4, `data-*:` é gerado depois de `focus-visible:`; para um vencer o outro, é preciso empilhar (`focus-visible:data-highlighted:`).

## Como aplicar
Em itens com foco móvel da Reka (menu, e o que vier depois), use um só estilo em `data-highlighted:`, igual para teclado e mouse, e garanta que ele seja visível sozinho (cor do texto, fundo e borda).
