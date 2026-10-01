# FastAPI aceita um só *query model* por rota: filtros e paginação num modelo

- **Data:** 2026-10-01
- **Módulo:** _shared
- **Spec relacionada:** Team 01 (Revisão 1); CORE-01 §5.1
- **Tipo:** armadilha

## Contexto
A Team 01 pedia `query: Annotated[ListMembersQuery, Query()]` e `params: Annotated[PaginationParams, Query()]` na mesma rota.

## Aprendizado
No FastAPI 0.141, dois modelos `Annotated[Model, Query()]` na mesma rota deixam de ser lidos da query string: os dois viram campos obrigatórios e qualquer chamada responde `422 missing`. Um modelo só funciona, inclusive com `extra="forbid"` recusando parâmetros desconhecidos.

## Como aplicar
Listagem com filtros: um modelo que herda do `PaginationParams` (`class ListXQuery(PaginationParams)`), com `extra="forbid"`, passado como `params` ao `PaginatedResponse.build`. Só paginação: `Annotated[PaginationParams, Query()]` sozinho continua valendo.
