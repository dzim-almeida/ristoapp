# Erro do `axios-mock-adapter` não é `instanceof AxiosError`: `toApiError` devolve status 0

- **Data:** 2026-10-23
- **Módulo:** _shared
- **Spec relacionada:** Inventory 13
- **Tipo:** armadilha

## Contexto
O `useRecipeByItem` lê um `404` como "sem ficha" (`toApiError(error).status === 404`). O teste com `mock.onGet(url).reply(404, corpo)` falhava: a consulta terminava em erro.

## Aprendizado
O erro que o `axios-mock-adapter` rejeita tem `isAxiosError: true`, mas não é instância da classe `AxiosError` do pacote `axios` do app. O `toApiError` (`shared/api/errors.ts`) testa `instanceof AxiosError` e cai em `UNKNOWN`, com `status` 0 e sem `code`. No navegador o erro é um `AxiosError` de verdade e o código funciona.

## Como aplicar
Para testar o tratamento de um código ou status de erro, espione o `service` e rejeite com `new ApiError(status, code, message)`, ou com `new AxiosError(...)` montado à mão (como o `apiError()` do `ItemDetailView.test.ts`). Use o `axios-mock-adapter` só para respostas de sucesso e para conferir URL e parâmetros.
