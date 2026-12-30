# Merge sem conflito duplica código: o git não acusa o bloco que os dois lados moveram

- **Data:** 2026-12-30
- **Módulo:** _shared
- **Spec relacionada:** integração das Tech-spec 25 a 30 com as 31 a 38
- **Tipo:** armadilha

## Contexto
As duas branches corrigiram o mesmo defeito em `RecipeFormView.vue` movendo `const costing = useRecipeCosting(...)` para lugares diferentes. O merge ficou com **as duas declarações**, uma delas usando o `canEdit` que o outro lado tinha apagado. O arquivo tinha outros conflitos, mas nenhum ali.

## Aprendizado
Resolver só o que tem marca de conflito não basta. Código movido, prop removida ou função renomeada num lado e usada no outro passam sem aviso, inclusive nos testes (uma prop que não existe mais vira atributo e o teste monta igual).

## Como aplicar
Depois de um merge entre branches que mexeram na mesma feature:
- liste os arquivos que os dois lados mudaram (`comm -12` dos dois `git diff --name-only <base> <branch>`) e releia todos, não só os marcados;
- rode `npx vue-tsc --noEmit -p tsconfig.app.json` antes dos testes;
- procure nomes que um lado apagou (`readonly`, `canEdit`, rotas, chaves de cache) no código e nos testes do outro.
