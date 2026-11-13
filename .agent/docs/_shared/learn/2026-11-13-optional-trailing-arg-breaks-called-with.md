# Argumento opcional repassado como `undefined` quebra o `toHaveBeenCalledWith` dos testes atuais

- **Data:** 2026-11-13
- **Módulo:** _shared
- **Spec relacionada:** Production 19
- **Tipo:** testes · frontend

## Contexto
Na Production 19, as gravações do serviço da produção ganharam um último parâmetro opcional (`operator`, só do aparelho). Os composables passavam a chamar `api.completeOrder(id, payload, operator)`, com `operator` `undefined` no app. O teste do app `expect(completeOrder).toHaveBeenCalledWith(id, payload)` falhou.

## Aprendizado
O Vitest compara a lista de argumentos com o tamanho: `[id, payload, undefined]` não é igual a `[id, payload]`. Um parâmetro novo repassado como `undefined` quebra todo teste que confere a chamada.

## Como aplicar
- Ao acrescentar um parâmetro opcional a uma função que os testes conferem com `toHaveBeenCalledWith`, repasse-o só quando existir: `operator ? api.x(a, operator) : api.x(a)`.
- Ou ajuste os testes para `expect.anything()` no novo argumento, quando o teste for da própria spec.
