# Breadcrumb com nível intermediário exige rota-pai com filhos

- **Data:** 2026-12-12
- **Módulo:** _shared
- **Spec relacionada:** Inventory 48 (rotas de grupos)
- **Tipo:** padrão validado

## Contexto
A spec pedia "Início › Estoque › Grupos › Grupo" com duas rotas irmãs (`/estoque/grupos` e `/estoque/grupos/:groupId`). O breadcrumb sairia sem o nível "Grupos" no detalhe.

## Aprendizado
O breadcrumb (`useNavigation`) é montado com o `meta.title` de cada registro de `route.matched`. Rotas irmãs só casam um registro cada; para o detalhe mostrar o nível da lista, ele precisa ser filho de um pai com `meta.title`.

## Como aplicar
Declare um pai **sem nome** (`path: 'grupos'`, `meta.title`) com os filhos `''` (a lista) e `:id` (o detalhe, `props: true`), cada filho com o seu nome de rota. Mesmo padrão dos `lotes` da produção.
