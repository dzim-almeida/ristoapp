# Verificação com Playwright: o refresh gira a cada uso; faça login em cada contexto

- **Data:** 2026-11-26
- **Módulo:** _shared
- **Spec relacionada:** Stock-Count 13
- **Tipo:** ambiente

## Contexto
Na verificação do responsivo, o login foi feito uma vez e o `storageState` (com o cookie de refresh) foi reaproveitado em vários contextos do navegador, um por largura de tela.

## Aprendizado
O cookie de refresh é de uso único (rotação, Auth): o primeiro contexto que abre o app troca o token; os seguintes enviam o cookie velho e recebem `409` no `POST /auth/refresh`, caindo no login com a tela vazia. O sintoma parece erro da tela (nenhuma tabela, nenhum cartão).

## Como aplicar
Não reutilize `storageState` entre contextos. Em cada contexto, antes do `goto`, faça o login pela API do próprio contexto (`context.request.post('<api>/auth/login', { data, headers: { Origin: '<frontend>' } })`): o cookie fica no contexto e o app restaura a sessão com ele. Para ler dados da API no mesmo contexto, chame `POST /auth/refresh` pelo `context.request` e use o `access_token` devolvido.
