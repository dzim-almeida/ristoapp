# Mutação com `gcTime: 0` só sai do cache no próximo ciclo

- **Data:** 2026-10-01
- **Módulo:** _shared
- **Spec relacionada:** Team 05 (caso 22); Specs 10 e 11 (mesma proteção da senha)
- **Tipo:** armadilha

## Contexto
O teste "nenhuma entrada com a senha no cache do vue-query" checava `queryClient.getMutationCache().getAll()` logo depois do `submit` e encontrava uma mutação.

## Aprendizado
`mutation.reset()` desliga o observador, mas a mutação continua no `MutationCache` até o coletor rodar. Com `gcTime: 0`, a remoção é agendada com `setTimeout(0)`: some no próximo ciclo do event loop, não na hora.

## Como aplicar
No teste, espere um ciclo antes de conferir o cache: `await new Promise((resolve) => setTimeout(resolve, 0))`. No código, para um segredo nem chegar ao estado da mutação, faça o trabalho gravar o resultado direto numa ref (`issued.value = await service.x()`) e devolver nada, como no `useMemberActions` da Team 05.
