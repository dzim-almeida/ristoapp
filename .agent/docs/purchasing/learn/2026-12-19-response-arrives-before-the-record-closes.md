# A resposta da entrega chega antes de o registro fechar: monte o editor com as linhas do registro, não com a compra

- **Data:** 2026-12-19
- **Módulo:** purchasing
- **Spec relacionada:** Purchasing 08
- **Tipo:** armadilha

## Contexto
No recebimento, o cartão do Pedido em registro monta o editor de entrega com os pendentes da compra e as linhas digitadas (`draft.lines`). Ao confirmar, `useReceiveDelivery.submit` grava a resposta no cache da compra e só depois a tela fecha o registro. Nesse intervalo o Pedido ainda tinha pendentes (uma entrega parcial), mas a lista de pendentes da compra já era a nova, menor que as linhas do registro. O editor leu um item que não existia, o Vue lançou o erro no meio do patch e **o resto da tela ficou velho** (a faixa da entrega atualizou, o resumo com o progresso e o total recebido não). Os 3149 testes de componente passaram: o bug só apareceu na verificação com o backend real, na segunda entrega de uma compra.

## Aprendizado
Quando o dado de um formulário em andamento vem de duas fontes (a compra no cache e o registro local), e a resposta do envio troca a primeira antes de o registro fechar, as duas saem de sincronia por um instante. Um erro de render nesse instante não derruba a página: deixa partes da tela sem atualizar, sem aviso no console do usuário.

## Como aplicar
- Monte o editor com a **fotografia** que abriu o registro (`draft.items`), não com o que a compra diz agora; foi o que `SupplierOrderCard` passou a fazer (`recordItems`).
- Faça o editor tolerar linhas sem item (`items[index]`) em vez de supor tamanhos iguais.
- Teste a **entrega parcial** (o Pedido continua com pendentes depois da resposta), não só a que o conclui: no caso concluído o cartão vira compacto e o editor desmonta antes de quebrar. O teste de regressão está em `PurchaseView.test.ts`.
- Ao verificar no navegador, capture `pageerror` e os avisos `Unhandled error` do Vue, não só `console.error` e respostas 4xx/5xx.
