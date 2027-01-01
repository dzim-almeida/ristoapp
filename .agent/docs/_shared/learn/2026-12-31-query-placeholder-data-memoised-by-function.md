# `placeholderData` do TanStack Query só é refeito quando a função muda

- **Data:** 2026-12-31
- **Módulo:** _shared
- **Spec relacionada:** Dashboard 15
- **Tipo:** armadilha

## Contexto
A lista mantém as linhas ao trocar de página ou filtro, mas não ao trocar de período. A função recebia a consulta anterior e devolvia `undefined` para outro período.

## Aprendizado
Enquanto a tela mostra um dado provisório, a biblioteca reaproveita o resultado guardado se a função for a mesma, sem chamá-la de novo. Trocar de página e logo depois de período deixava as linhas do período antigo com o título do novo.

## Como aplicar
Quando a decisão depende de um valor reativo, passe `placeholderData: computed(() => nova função)`, criada de novo a cada valor (`useListPage` do `dashboard`). `keepPreviousData` puro não tem o problema. Teste as duas trocas seguidas.
