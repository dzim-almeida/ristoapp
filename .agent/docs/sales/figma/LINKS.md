# Links dos frames no Figma — `sales`

Arquivo: **RistoApp** (`fileKey` `uQ1EIUdvEy6pG1Uu570cXb`), página **Vendas** (as telas existentes ficam na página "RistoApp - Board"). Desenhados pelo agente em 2026-11-18 a partir das telas existentes (Movimentações, Visão Geral de Estoque, Nova Produção) e dos tokens de `frontend/src/shared/assets/style.css`. Frames de 1280 px de largura, como os outros.

Situação: **rodada 1 de 3, aguardando a aprovação do usuário.** Enquanto um frame não for aprovado, as specs de frontend que dependem dele não começam (roteiro, §1.2).

| Frame | `node-id` | Link | Rodada | Situação | SVG versionado |
|-------|-----------|------|--------|----------|----------------|
| Histórico de Vendas (Light) | `640:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=640-2 | 1 | Para aprovar (tabela no padrão final do estoque) | a exportar na aprovação |
| Novo Lançamento - Envio (Light) | `644:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=644-2 | 1 | Para aprovar | a exportar na aprovação |
| Pareamento (Light) - tabela atualizada | `649:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=649-2 | 1 | Para aprovar (tabela no padrão final do estoque) | a exportar na aprovação |
| Pareamento (Light) - versão anterior | `644:271` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=644-271 | 1 | Só para comparação; sai do arquivo quando a atualizada for aprovada | não exportar |

## Previstos

| Rodada | Frames |
|--------|--------|
| 2 | Registro manual · Conferência (resumo e "Ver tudo") · Resultado do lançamento e diálogo "Estornar lançamento" |
| 3 | Divergências · Aviso de saldo desatualizado no estoque (admin e estoquista) com o lembrete só do admin · Ritmo de lançamento |

## Padrão das tabelas

As tabelas seguem o código final do estoque (`frontend/src/shared/components/BaseTable/BaseTable.vue` e `features/inventory/components/InventoryItemsTable.vue`), não o desenho antigo de Movimentações: cartão `rounded-2xl` com borda e sombra leves; faixa de filtros dentro do cartão (padding 20, contador "Exibindo **N** ..." à direita); cabeçalho em `#F8FAFC` com 11 px, semibold, caixa alta e `tracking-wider`; linhas de 64 px com borda superior `#F1F5F9`; colunas numéricas alinhadas à direita; texto de célula em 14 px; selo em pílula com ponto, caixa alta e 11 px; paginação "Página N de M" com botões de 44 px. O Histórico de Vendas foi atualizado no próprio frame (a versão anterior dele não foi guardada).

## Notas de leitura

- A página tem um frame `_Base` (sidebar, barra superior e rodapé clonados de "Movimentações (Light)", com o item "Vendas" ativo). Não é tela: é o molde dos outros frames e será removido ao fim das três rodadas.
- Todos os textos de tela são exemplos fictícios, a aprovar. Nomes de produto vêm da amostra do caixa em [`../anexos/`](../anexos/); responsáveis e fichas (`REC-014`...) são inventados.
- O arquivo do Figma não tem variáveis nem componentes (o `get_variable_defs` devolve `{}`): as cores e medidas foram lidas dos frames existentes e conferidas contra os tokens do código.
