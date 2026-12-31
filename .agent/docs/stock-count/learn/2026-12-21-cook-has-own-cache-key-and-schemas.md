# O cozinheiro lê outro formato e outra chave de cache: invalidar só a chave do admin deixa a tela dele velha

- **Data:** 2026-12-21
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 57
- **Tipo:** armadilha

## Contexto

As rotas da contagem são as mesmas para todos os papéis, mas o servidor responde o cozinheiro com outro formato (`CookExecutionOut`, `CookItemOut`: só os cartões dele, sem saldo, sem outras contagens). A Stock-Count 57 deu a ele schemas, serviço e chave de cache próprios (`stockCountKeys.cookExecution`). Os pontos que depois de salvar uma medição ou de ler uma etiqueta invalidavam só `stockCountKeys.execution(id)` deixariam o contador do cartão do cozinheiro parado.

## Aprendizado

- Um componente ou composable compartilhado que invalida o detalhe da contagem precisa invalidar também o do cozinheiro (`useExecutionItems.replaceItem`, `CountLabelReadingDialog`). As ações (`useExecutionAction`) já invalidam `['stock-count']` inteiro e não têm o problema.
- Os schemas dos itens são uma união (`aberto`, `ItemOut`, `CookItemOut`): o mais largo vem primeiro, porque o zod descarta o campo que o schema não conhece.
- O `vue-tsc` não acusa a chave esquecida; só o teste que muda a medição e olha o contador do cartão.

## Como aplicar

Ao criar outro ponto que invalide o detalhe da contagem, procure `stockCountKeys.execution(` e inclua `stockCountKeys.cookExecution(` ao lado. Teste de tela do cozinheiro usa as fixtures `cookCard`, `cookExecution` e `cookItem`, que não têm `responsible` nem `other_executions`.
