# Frame mostra dados que a API não devolve, e enum fechado de outra feature quebra com origem nova

- **Data:** 2026-12-18
- **Módulo:** purchasing
- **Spec relacionada:** [Purchasing 06](../../../specs/purchasing/completed/SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md), [Transactions 22](../../../specs/transactions/completed/SPEC-22-FRONT-PURCHASING-ORIGIN-TRANSACTIONS.md)
- **Tipo:** armadilha

## Contexto
Ao escrever as specs de frontend da Onda 2, o frame "Novo pedido" (aprovado) mostrava na linha do rascunho estoque, uso por dia, previsão de acabar, última compra, categoria e embalagens. As specs de backend já revisadas pelo design não traziam nenhum desses campos no `PurchaseItemOut`. Na mesma leitura, `movementOriginSchema` de Movimentações só aceitava três origens, e o backend já devolvia `purchasing`.

## Aprendizado
- A revisão das specs de backend depois do design (skill `series` §6) olha o que o frame **muda**; ela deixa passar o que o frame **mostra** em telas que reabrem dados gravados (rascunho reaberto, linha que não veio da busca).
- Um `z.enum` fechado numa feature que lê uma API compartilhada quebra a tela inteira quando outro módulo acrescenta um valor (aqui, a origem `purchasing` do livro-razão). Não é "mostrar a origem": é aceitar.

## Como aplicar
Antes de escrever a spec de frontend, monte a tabela "campo do frame → campo da resposta" de cada tela, inclusive no estado reaberto; o que faltar vira revisão da spec de backend, com o usuário, antes da spec de frontend. Ao criar origem, tipo ou status novo no backend, procure `z.enum` com os valores antigos em `frontend/src/features/*/schemas/` e inclua a mudança no plano da série.
