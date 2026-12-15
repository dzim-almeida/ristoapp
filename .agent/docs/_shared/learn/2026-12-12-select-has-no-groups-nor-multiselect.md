# Sem grupos de opções nem múltipla escolha no `BaseSelect`: o que usar no lugar

- **Data:** 2026-12-12
- **Módulo:** _shared
- **Spec relacionada:** Inventory 49 (filtro de grupos e categoria dependente)
- **Tipo:** padrão validado

## Contexto
A Visão Geral precisa de um filtro de múltipla escolha (grupos) e de um select com opções sob títulos (categorias por grupo). `shared/` não se altera numa spec de feature, e o `BaseSelect` só tem escolha única, sem títulos de grupo.

## Aprendizado
- **Múltipla escolha:** `BaseDropdownMenu` + `BaseDropdownMenuItem` com `role="menuitemcheckbox"` e `aria-checked`; o `@select` com `preventDefault` mantém o menu aberto, e o gatilho é um `button` estilizado como o `BaseSelect`. O repetido na URL volta como array mesmo com um valor só (`?grupo=a` vira `['a']` na rota).
- **Títulos de grupo no select:** opções `disabled` com o nome em maiúsculas; o valor das categorias carrega o grupo (`groupId|categoryId`) para a mesma categoria em dois grupos não colidir, e o handler devolve só o id.
- **Parâmetro repetido na API:** `paramsSerializer: { indexes: null }` no axios gera `group_id=a&group_id=b` (sem `[]`).

## Como aplicar
Se a necessidade virar comum, promova um `BaseMultiSelect` e um `BaseSelect` com grupos em `shared/` numa spec de UI, e troque estes dois usos.
