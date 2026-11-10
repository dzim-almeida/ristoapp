# Fixture de lista copiada do detalhe: o teste passa e a tela quebra no navegador

- **Data:** 2026-11-06
- **Módulo:** _shared
- **Spec relacionada:** Production 09 (revisão 2)
- **Tipo:** armadilha

## Contexto
A aba "Sem lote" da separação lia `unlotted_quantity` de `GET /inventory/items?kind=semi_prepared`. Os testes passavam, porque a fixture do insumo trazia o campo. No navegador a aba ficava sempre vazia: o `ItemListOut` do backend não tem o campo (só o `ItemOut` do detalhe tem), o parse do zod falhava e o erro aparecia só no console ("API response outside the contract").

## Aprendizado
Lista e detalhe do mesmo recurso têm schemas diferentes no backend (`*ListOut` × `*Out`). Uma fixture montada a partir do detalhe esconde a falta de um campo na lista. O schema zod com `.nullable()` (sem `.optional()`) transforma o campo ausente em erro de contrato, e o composable mostra o estado vazio.

## Como aplicar
- Antes de ler um campo de uma rota de lista, abra o schema de resposta dela no backend (`backend/src/modules/*/schemas/`, a classe `*ListOut`).
- Fixture de lista no frontend: só com os campos do `*ListOut`. Se a tela precisa de um campo do detalhe, leia o detalhe (ou peça o campo na lista, o que é mudança de contrato).
- Na skill `verify`, um "API response outside the contract" no console é bug, mesmo com a tela "funcionando".
