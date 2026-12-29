# Índice — aprendizados do módulo `sales`

Leia este índice no início de toda tarefa do módulo (skill `doc` §2) e abra só os aprendizados cuja área bate com a tarefa. Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [As listagens públicas de fichas e insumos têm limites que o `sales` precisa cobrir](./2026-11-19-other-modules-list-search-limits.md) | backend · contratos | Ao buscar fichas ou insumos pelo `public.py` de `recipes` ou `inventory` (busca por código, item específico numa lista paginada) |
| [Os frames de Vendas pedem mais do que os componentes `Base*` oferecem: confira antes de codar](./2026-11-19-figma-frames-ask-more-than-base-components.md) | frontend · Figma · componentes | Antes de implementar cada tela do `sales` a partir do frame |
| [Coluna nova numa tabela de larguras fixas passa do cartão e esconde as ações à direita](./2026-11-21-wide-table-hides-actions-column.md) | frontend · tabelas | Ao acrescentar uma coluna a uma tabela do `sales` (seleção, ações), antes de dar a tela por pronta |
| [O `openpyxl` grava float com 16 dígitos: para um `.xlsx` igual ao do caixa, grave o texto com tipo numérico](./2026-12-21-openpyxl-float-loses-digits.md) | testes · planilhas | Ao montar `.xlsx` de teste com o `openpyxl` que precisa ter os mesmos valores de um arquivo real |
