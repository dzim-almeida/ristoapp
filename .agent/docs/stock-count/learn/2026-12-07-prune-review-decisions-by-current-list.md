# Decisões da conferência: podar pela lista atual da API

- **Data:** 2026-12-07
- **Módulo:** stock-count
- **Spec relacionada:** pendências de tela da Contagem (CHANGELOG de 2026-12-07)
- **Tipo:** armadilha

## Contexto

Na conferência, o estado local (`useReviewState`) guarda as decisões do admin (etiqueta descartada, saída sem leitura). A poda só removia as decisões de pendências que saíram da lista e mantinha as de etiqueta para sempre.

## Aprendizado

- Depois de excluir ou recontar o insumo, a etiqueta deixa a contagem, mas a decisão seguia no corpo da validação. A API respondia `PENDING_ITEM_INVALID` ("item ou etiqueta que não faz parte desta contagem").
- Toda decisão guardada no cliente deve ser podada contra a lista que a API devolve agora. Teste em `useReviewState.test.ts`.
- Em scripts Playwright, `locator.filter({ has: dlg.locator(...) })` resolve a partir do filtro e não do pai: use `page.locator(...)` dentro do `has`.

## Como aplicar

Ao guardar uma decisão do usuário no cliente que depois vai no corpo de uma requisição, poda-a a cada nova lista da API (`prune(required, listed)`) e testa o caso "o item saiu da lista".
