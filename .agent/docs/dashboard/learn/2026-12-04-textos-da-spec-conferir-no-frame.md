# Texto de tela da spec se confere no frame, não na memória do preview

- **Data:** 2026-12-04
- **Módulo:** dashboard
- **Tipo:** armadilha

## Contexto
Ao reescrever a visão financeira, os textos dos nós do Figma foram listados pela primeira vez desde as specs.

## Aprendizado
Specs de tela escritas sem ler os textos dos frames divergiram deles (título, cards sem comparação, "Sem posição no corte", Teórico parcial, perdas por causa) e levaram o backend a não devolver um número que a tela aprovada mostra.

## Como aplicar
Antes de fechar uma spec de tela (e o contrato que a alimenta), liste os textos de cada frame pelo Figma (`findAll` de nós `TEXT`) e confira um a um. As diferenças encontradas foram resolvidas nas decisões 68 a 70 do acordo.
