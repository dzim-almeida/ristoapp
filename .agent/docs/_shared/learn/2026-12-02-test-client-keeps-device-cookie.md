# O cliente de teste guarda o cookie do aparelho: limpe antes de testar "sem aparelho"

- **Data:** 2026-12-02
- **Módulo:** _shared
- **Spec relacionada:** Operational 09
- **Tipo:** armadilha

## Contexto
Os testes do aparelho mandam o cookie `ristoapp_device` num cabeçalho (`device_cookie(token)`) e conferem que outra identidade (um bearer da empresa B, ou nenhum cabeçalho) é recusada.

## Aprendizado
As rotas do aparelho regravam o cookie (`Set-Cookie`), e o `AsyncClient` do httpx o guarda no próprio pote de cookies. As requisições seguintes do mesmo teste levam o cookie do aparelho mesmo sem o cabeçalho: "sem aparelho" responde `200` e um bearer de outra empresa lê os dados da empresa A.

## Como aplicar
Antes de testar a recusa sem aparelho, chame `client.cookies.clear()`. Para "outra empresa", não troque o cabeçalho: leia pelo aparelho da empresa A um recurso criado na empresa B e espere `404`.
