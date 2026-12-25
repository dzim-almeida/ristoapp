# Campo da API que passa a aceitar nulo quebra as cópias do schema nas outras features

- **Data:** 2026-12-25
- **Módulo:** _shared
- **Spec relacionada:** Inventory 47
- **Tipo:** armadilha

## Contexto
A Inventory 47 tornou a categoria do insumo opcional e ajustou só o frontend do `inventory`. As buscas de insumo da contagem, das movimentações e das fichas têm schema zod próprio do mesmo `GET /inventory/items` e continuaram exigindo a categoria.

## Aprendizado
Um único insumo sem categoria no resultado reprova a resposta inteira. A tela não mostra erro: a lista fica vazia ("Nenhum insumo encontrado."), e só o console diz "API response outside the contract". Os testes não pegam, porque todas as fixtures tinham categoria.

## Como aplicar
Ao tornar um campo de resposta opcional, procure todas as cópias do schema (`grep -rn "'/inventory/items'" frontend/src/features`) e, em cada uma, teste o service com o campo nulo.
