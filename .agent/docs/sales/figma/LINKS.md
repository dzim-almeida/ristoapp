# Links dos frames no Figma — `sales`

Arquivo: **RistoApp** (`fileKey` `uQ1EIUdvEy6pG1Uu570cXb`), página **Vendas** (as telas existentes ficam na página "RistoApp - Board"). Desenhados pelo agente em 2026-11-18 a partir das telas existentes (Movimentações, Visão Geral de Estoque, Nova Produção) e dos tokens de `frontend/src/shared/assets/style.css`. Frames de 1280 px de largura, como os outros.

Situação: **rodadas 1 e 2 aprovadas em 2026-11-18; rodada 3 desenhada, aguardando a aprovação.** Enquanto um frame não for aprovado, as specs de frontend que dependem dele não começam (roteiro, §1.2).

| Frame | `node-id` | Link | Rodada | Situação | SVG versionado |
|-------|-----------|------|--------|----------|----------------|
| Histórico de Vendas (Light) | `640:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=640-2 | 1 | Aprovado em 2026-11-18 | a exportar |
| Novo Lançamento - Envio (Light) | `644:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=644-2 | 1 | Aprovado em 2026-11-18 | a exportar |
| Pareamento (Light) | `649:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=649-2 | 1 | Aprovado em 2026-11-18 (tabela no padrão final do estoque) | a exportar |
| Registro Manual (Light) | `653:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=653-2 | 2 | Aprovado em 2026-11-18 | a exportar |
| Conferência (Light) | `653:327` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=653-327 | 2 | Aprovado em 2026-11-18 | a exportar |
| Resultado do Lançamento (Light) | `654:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=654-2 | 2 | Aprovado em 2026-11-18 | a exportar |
| Estornar Lançamento - Diálogo (Light) | `654:419` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=654-419 | 2 | Aprovado em 2026-11-18 (diálogo no padrão do `BaseDialog` md: 512 px, com senha e justificativa) | a exportar |
| Divergências (Light) | `659:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=659-2 | 3 | Para aprovar (Pendências por insumo, "Resolver" por insumo e "Ver lote" quando só há lote vencido) | a exportar |
| Resolver Divergência - Diálogo (Light) | `659:296` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=659-296 | 3 | Para aprovar (Diálogo com o que será baixado, custo do dia e o aviso de que o estorno do lançamento desfaz a baixa) | a exportar |
| Estoque - Visão Geral com aviso (Light) | `663:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=663-2 | 3 | Para aprovar (Visão Geral do estoque (tela final) com o lembrete de atraso (só admin) e o marcador "Saldo" com tooltip) | a exportar |
| UI-14 - Aviso de saldo desatualizado (componente) | `663:417` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=663-417 | 3 | Para aprovar (Folha do componente: marcador, legenda no cartão de saldo, lembrete e quem vê o quê) | a exportar |
| Ritmo de Lançamento - Diálogo (Light) | `663:558` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=663-558 | 3 | Para aprovar (Três opções (diário, semanal, mensal) com o prazo do aviso) | a exportar |

## Padrão das tabelas

As tabelas seguem o código final do estoque (`frontend/src/shared/components/BaseTable/BaseTable.vue` e `features/inventory/components/InventoryItemsTable.vue`), não o desenho antigo de Movimentações: cartão `rounded-2xl` com borda e sombra leves; faixa de filtros dentro do cartão (padding 20, contador "Exibindo **N** ..." à direita); cabeçalho em `#F8FAFC` com 11 px, semibold, caixa alta e `tracking-wider`; linhas de 64 px com borda superior `#F1F5F9`; colunas numéricas alinhadas à direita; texto de célula em 14 px; selo em pílula com ponto, caixa alta e 11 px; paginação "Página N de M" com botões de 44 px. O Histórico de Vendas foi atualizado no próprio frame (a versão anterior dele não foi guardada).

## Notas de leitura

- O aviso de saldo no **detalhe do insumo** não tem frame próprio: a tela do detalhe não existe no Figma. A folha do componente (UI-14) mostra a legenda sob o cartão de saldo, que é como ele entra lá.

- A página tem um frame `_Base` (sidebar, barra superior e rodapé clonados de "Movimentações (Light)", com o item "Vendas" ativo). Não é tela: é o molde dos outros frames e será removido quando a rodada 3 for aprovada.
- Todos os textos de tela são exemplos fictícios, a aprovar. Nomes de produto vêm da amostra do caixa em [`../anexos/`](../anexos/); responsáveis e fichas (`REC-014`...) são inventados.
- O arquivo do Figma não tem variáveis nem componentes (o `get_variable_defs` devolve `{}`): as cores e medidas foram lidas dos frames existentes e conferidas contra os tokens do código.
