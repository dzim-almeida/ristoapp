# Links dos frames no Figma — `sales`

Arquivo: **RistoApp** (`fileKey` `uQ1EIUdvEy6pG1Uu570cXb`), página **"RistoApp - Board"**, à direita das telas de Produção: as telas numa fileira em `y=294` (a partir de `x=27000`) e os diálogos e a folha do componente numa segunda fileira abaixo. Desenhados pelo agente em 2026-11-18 a partir das telas existentes (Movimentações, Visão Geral de Estoque, Nova Produção) e dos tokens de `frontend/src/shared/assets/style.css`. Frames de 1280 px de largura, como os outros.

Situação: **rodadas 1, 2 e 3 aprovadas em 2026-11-18; frames movidos da página temporária "Vendas" para o board principal (a página foi apagada).** Enquanto um frame não for aprovado, as specs de frontend que dependem dele não começam (roteiro, §1.2).

| Frame | `node-id` | Link | Rodada | Situação | SVG versionado |
|-------|-----------|------|--------|----------|----------------|
| Histórico de Vendas (Light) | `640:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=640-2 | 1 | Aprovado em 2026-11-18 | não versionado |
| Novo Lançamento - Envio (Light) | `644:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=644-2 | 1 | Aprovado em 2026-11-18 | não versionado |
| Pareamento (Light) | `649:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=649-2 | 1 | Aprovado em 2026-11-18 (tabela no padrão final do estoque) | não versionado |
| Registro Manual (Light) | `653:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=653-2 | 2 | Aprovado em 2026-11-18 | não versionado |
| Conferência (Light) | `653:327` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=653-327 | 2 | Aprovado em 2026-11-18 | não versionado |
| Resultado do Lançamento (Light) | `654:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=654-2 | 2 | Aprovado em 2026-11-18 | não versionado |
| Estornar Lançamento - Diálogo (Light) | `654:419` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=654-419 | 2 | Aprovado em 2026-11-18 (diálogo no padrão do `BaseDialog` md: 512 px, com senha e justificativa) | não versionado |
| Divergências (Light) | `659:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=659-2 | 3 | Aprovado em 2026-11-18 (Pendências por insumo, "Resolver" por insumo e "Ver lote" quando só há lote vencido) | não versionado |
| Resolver Divergência - Diálogo (Light) | `659:296` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=659-296 | 3 | Aprovado em 2026-11-18 (Diálogo com o que será baixado, custo do dia e o aviso de que o estorno do lançamento desfaz a baixa) | não versionado |
| Estoque - Visão Geral com aviso (Light) | `663:2` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=663-2 | 3 | Aprovado em 2026-11-18 (Visão Geral do estoque (tela final) com o lembrete de atraso (só admin) e o marcador "Saldo" com tooltip) | não versionado |
| UI-14 - Aviso de saldo desatualizado (componente) | `663:417` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=663-417 | 3 | Aprovado em 2026-11-18 (Folha do componente: marcador, legenda no cartão de saldo, lembrete e quem vê o quê) | não versionado |
| Ritmo de Lançamento - Diálogo (Light) | `663:558` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=663-558 | 3 | Aprovado em 2026-11-18 (Três opções (diário, semanal, mensal) com o prazo do aviso) | não versionado |

## Padrão das tabelas

As tabelas seguem o código final do estoque (`frontend/src/shared/components/BaseTable/BaseTable.vue` e `features/inventory/components/InventoryItemsTable.vue`), não o desenho antigo de Movimentações: cartão `rounded-2xl` com borda e sombra leves; faixa de filtros dentro do cartão (padding 20, contador "Exibindo **N** ..." à direita); cabeçalho em `#F8FAFC` com 11 px, semibold, caixa alta e `tracking-wider`; linhas de 64 px com borda superior `#F1F5F9`; colunas numéricas alinhadas à direita; texto de célula em 14 px; selo em pílula com ponto, caixa alta e 11 px; paginação "Página N de M" com botões de 44 px. O Histórico de Vendas foi atualizado no próprio frame (a versão anterior dele não foi guardada).

## Notas de leitura

- O aviso de saldo no **detalhe do insumo** não tem frame próprio: a tela do detalhe não existe no Figma. A folha do componente (UI-14) mostra a legenda sob o cartão de saldo, que é como ele entra lá.

- Todos os textos de tela são exemplos fictícios, a aprovar. Nomes de produto vêm da amostra do caixa (Curva ABC de 17/11/2026, arquivo removido da pasta de docs); responsáveis e fichas (`REC-014`...) são inventados.
- O arquivo do Figma não tem variáveis nem componentes (o `get_variable_defs` devolve `{}`): as cores e medidas foram lidas dos frames existentes e conferidas contra os tokens do código.

- **SVGs versionados:** não foram gerados. Cada frame exportado em SVG (com os textos em curvas) tem de 0,9 a 1,7 MB, cerca de 15 MB no total, o que não cabe numa exportação pela sessão do agente. O Figma MCP está disponível, então o plano B da skill `design` (§1.4) só entra se ele ficar indisponível. Se o time quiser os arquivos no repositório, exporte pelo Figma (selecione os frames, Export, SVG) para esta pasta.
