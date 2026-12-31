# A posição de passos e linhas vem da API a partir de 0

- **Data:** 2026-12-30
- **Módulo:** tech-spec
- **Spec relacionada:** Tech-spec 38
- **Tipo:** armadilha

## Contexto
O detalhe da ficha mostrava `step.position` como número do passo. Os testes passavam, porque o dado de teste foi escrito com `position: 1` no primeiro passo. No navegador, com a API real, o primeiro passo aparecia como "0".

## Aprendizado
`recipe_steps`, `recipe_items` e `recipe_shelf_lives` contam a partir de 0 (`enumerate` no repositório). Um dado de teste inventado na contagem errada esconde o defeito que o teste devia pegar.

## Como aplicar
Na tela, o número é `position + 1`. Ao montar um dado de teste de resposta da API, copie a forma do schema do backend ou de uma resposta real, inclusive o primeiro valor de contagens e índices.
