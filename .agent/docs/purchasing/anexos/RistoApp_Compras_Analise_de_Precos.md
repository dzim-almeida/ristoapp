# Compras / Análise de Preços da Compra

_RistoApp • Especificação funcional complementar • Compras avulsas e recorrentes • 05/12/2026_

<!-- Página 1 · cabeçalho: Compras / Análise de Preços da Compra / RistoApp • Especificação funcional complementar • Compras avulsas e recorrentes • 05/12/2026 · rodapé: RistoApp | Compras | Análise de Preços | Especificação funcional 1 -->

**Objetivo:** permitir a consulta dos valores previstos e pagos em cada compra, com destaque para a diferença entre o último preço do insumo (referência estimada) e o preço efetivamente pago. Cada insumo apresenta valores, quantidades, estoque e histórico em um card expansível, sem alterar os registros.

## 1. Escopo e princípios

| Aspecto | Regra funcional |
| --- | --- |
| Natureza da tela | Consulta de uma compra específica, avulsa ou originada de lista recorrente. Não cria etapa adicional de compra, registro ou recebimento. |
| Origem dos dados | Utilizar dados já existentes em Compras, Fornecedores, Estoque e Movimentações, mantendo as referências históricas. |
| Comparação principal | Último preço anterior, utilizado na estimativa, versus preço efetivamente pago. Apurar o impacto em reais sem confundir preço unitário e quantidade. |
| Interface | Breadcrumbs, Voltar, resumo financeiro e insumos em linhas expansíveis, usando exclusivamente os componentes do RistoApp. |

## 2. Caminho de navegação

| Etapa | Ação e destino |
| --- | --- |
| 1. Visão Geral | Compras › Visão Geral; escolher a aba Compras avulsas ou Compras recorrentes. |
| 2. Lista cadastrada | Abrir os detalhes da lista correspondente. A recorrente reúne diferentes ocorrências; a avulsa mantém o histórico da compra vinculada. |
| 3. Histórico da lista | Selecionar a compra de uma data específica, identificada por código e data. |
| 4. Análise da compra | Abrir página exclusiva com resumo financeiro e cards de cada insumo da compra selecionada. |
| Acesso alternativo | Na aba Todos os pedidos, Ver detalhes abre a mesma análise da ocorrência. |

Voltar retorna ao histórico da lista ou à Visão Geral, conforme a origem da navegação.

<!-- Página 2 · rodapé: RistoApp | Compras | Análise de Preços | Especificação funcional 2 -->

## 3. Tela exclusiva — cabeçalho e resumo da compra

O cabeçalho identifica a compra consultada. O resumo financeiro apresenta valores totais e sua diferença, com a mesma hierarquia visual utilizada nas informações financeiras do RistoApp.

| Campo / componente | Conteúdo e comportamento |
| --- | --- |
| Identificação | Nome da lista, código da compra, origem (Avulsa/Recorrente), data, fornecedores e situação. |
| Responsáveis | Responsável pela compra e responsáveis pelos insumos recebidos, quando houver. |
| Valor estimado | Soma das quantidades previstas multiplicadas pelo último preço anterior de cada insumo. Preservar a estimativa da data da compra. |
| Valor efetivamente pago | Total das quantidades compradas pelos preços efetivamente pagos e registrados. Exibir “Não registrado” se não houver compra registrada. |
| Valor recebido | Total das quantidades fisicamente aceitas por insumo. Exibir o total já aceito quando o recebimento não tiver sido concluído. |
| Diferença financeira | Mostrar a diferença em R$ entre a estimativa e o pagamento. Na análise de preço, comparar as mesmas quantidades para isolar o impacto do preço unitário. |
| Indicador visual | Barra ou resumo comparativo simples entre estimado e pago; identificar aumento ou redução por texto, valor e sinal. Sem régua de criticidade de preços. |

## 4. Cálculos e bases de comparação

| Métrica | Definição |
| --- | --- |
| Último preço / estimativa | Preço unitário da compra imediatamente anterior, usado como referência para calcular o valor estimado da compra atual; guardar a unidade e a data. |
| Preço efetivamente pago | Valor unitário efetivamente pago, registrado na compra e utilizado como preço real na comparação. |
| Diferença por unidade | Preço pago − último preço anterior, na mesma unidade. Resultado positivo significa aumento; negativo, redução. |
| Variação percentual informativa | Se apresentada, calcular (preço pago ÷ último preço − 1) × 100. Não transformar percentuais em níveis Crítico, Ideal ou Atenção. |
| Impacto financeiro do preço | Diferença de preço por unidade × quantidade efetivamente comprada comparável. Exibir separadamente o efeito de quantidades compradas ou recebidas diferentes. |
| Consolidado da compra | Somar impactos de preço dos insumos com referência válida; nunca apresentar comparação unitária como se representasse o total pago. |

**Exemplo ilustrativo:** tomate 16,5 kg; último preço de R$ 5,20/kg e preço pago de R$ 5,40/kg. Diferença de **+R$ 0,20/kg**, com impacto de **+R$ 3,30** na quantidade comprada.

<!-- Página 3 · rodapé: RistoApp | Compras | Análise de Preços | Especificação funcional 3 -->

## 5. Cards expansíveis — análise por insumo

A lista apresenta um card por insumo. O cabeçalho recolhido concentra as informações de compra; ao expandir, aparecem somente os detalhes necessários de estoque, preço, quantidade e rastreabilidade.

| Estado do card | Campos apresentados |
| --- | --- |
| Recolhido | Nome, SKU, categoria, quantidade solicitada, quantidade recebida e subtotal do valor pago (referente à quantidade efetivamente comprada). |
| Expandido — estoque | Saldo atual, estoque mínimo, estoque ideal, unidade de medida e custo por unidade. O saldo atual deve indicar a data de consulta. |
| Expandido — preços | Último preço anterior (preço estimado) e preço pago na compra. Não duplicar a estimativa como outro campo independente. |
| Expandido — quantidades | Quantidade solicitada, recebida, pendente e recusada, sempre com a unidade correspondente; mostrar zero somente quando comprovado. |
| Expandido — análise | Diferença do último preço para o preço pago/recebido, sinal de aumento ou redução e impacto financeiro em R$. Percentual é informativo, sem classificação de gravidade. |
| Expandido — rastreabilidade | Fornecedor, vendedor, datas dos eventos, responsável pelo insumo, observações e justificativas já registradas sobre divergência ou correção. |

## 6. Comportamento da leitura por insumo

| Interação | Regra |
| --- | --- |
| Abrir / fechar | Expandir ou recolher o card sem sair da página; manter o cabeçalho e os números principais visíveis. |
| Busca e ordenação | Pesquisar por nome ou SKU; ordenar por nome, maior aumento em reais, maior redução ou impacto financeiro. |
| Comparativo principal | Sempre confrontar último preço anterior (estimativa) com preço pago da compra. Recebimentos aceitos atualizam quantidades e totais aceitos, mantendo o preço pago registrado. |
| Preço indisponível | Mostrar “Não informado” ou “Sem base de comparação”. Nunca substituir preço ausente por R$ 0,00. |

A situação do estoque (Crítico, Abaixo do ideal, Ideal ou Excesso) é informação do estoque e não uma classificação da diferença entre preços.

<!-- Página 4 · rodapé: RistoApp | Compras | Análise de Preços | Especificação funcional 4 -->

## 7. Recebimentos parciais e múltiplos responsáveis

| Cenário | Tratamento no painel |
| --- | --- |
| Fornecedor entrega antes | Cada insumo aceito atualiza o estoque no registro individual. A análise desse item é atualizada sem aguardar os demais fornecedores. |
| Item não recebido | Exibir quantidade pendente e recebida igual a zero quando confirmada essa situação; não incluir item não aceito no total recebido. |
| Entrega recusada | Exibir quantidade recusada e justificativa. A recusa não integra o valor recebido nem altera o custo médio do estoque. |
| Finalização com pendências | Exibir itens não preenchidos e a justificativa informada no modal de confirmação do encerramento, sem simular recebimento. |
| Responsáveis diferentes | Mostrar responsável por insumo. Aplicar um estoquista a todos não substitui o registro individual de quem já recebeu cada item. |

## 8. Regras financeiras e temporais

A tela apresenta preços e valores de compra; não representa lucro, margem ou CMV final. O saldo e o custo médio são atualizados exclusivamente por recebimentos aceitos. O último preço e a estimativa da ocorrência permanecem históricos; saldo e custo atuais devem ser identificados com sua data de referência.

## 9. Permissões, integridade e atualização

| Regra | Tratamento esperado |
| --- | --- |
| Consulta | Gerentes e estoquistas autorizados podem consultar compras permitidas por seu perfil. |
| Correção histórica | Editar recebimento concluído exige fluxo próprio de Gerente, justificativa e registro antes/depois; a análise não oferece edição direta. |
| Registro por insumo | Apenas o insumo efetivamente aceito atualiza estoque e custo; impedir confirmação duplicada. |
| Atualização da análise | Após eventos confirmados, atualizar valores, quantidades e responsáveis sem reescrever o preço histórico usado na estimativa. |
| Vínculos históricos | Mudanças posteriores nos cadastros não modificam automaticamente fornecedor, vendedor ou preços registrados na ocorrência. |

<!-- Página 5 · rodapé: RistoApp | Compras | Análise de Preços | Especificação funcional 5 -->

## 10. Exceções e respostas da interface

| Condição | Comportamento |
| --- | --- |
| Unidades diferentes | Converter preços e quantidades para uma unidade comparável válida. Sem conversão confiável, informar a impossibilidade de comparação. |
| Quantidade divergente | Mostrar quantidades solicitadas, recebidas, pendentes e recusadas; não atribuir diferenças de quantidade ao aumento de preço unitário. |
| Compra cancelada | Preservar consulta do histórico com situação Cancelada e não atribuir recebimento inexistente. |
| Histórico vazio | Informar que não há compras registradas para a lista, sem apresentar valores inventados. |
| Falha ou dado ausente | Conservar dados confirmados e permitir Tentar novamente; não apresentar ausência de preço como R$ 0,00. |
| Preço reduzido | Exibir diferença negativa e impacto financeiro como redução do preço; sem faixas percentuais de gravidade. |

## 11. Critérios de aceite da funcionalidade

- O histórico de cada lista permite abrir uma compra específica, identificada por código, data e origem.
- A análise apresenta resumo da compra e cards expansíveis por insumo, seguindo o Design System do RistoApp.
- A linha recolhida mostra nome, SKU, categoria, quantidade solicitada, recebida e subtotal pago.
- O detalhamento mostra saldo, mínimo, ideal, unidade, custo por unidade, preços, quantidades e rastreabilidade.
- Último preço anterior corresponde à referência estimada; compará-lo ao preço pago e mostrar diferença e impacto financeiro em R$.
- A diferença de preços é exibida em valores reais; eventuais percentuais são informativos e não determinam níveis de gravidade.
- Recebimentos parciais por insumo, recusas, responsáveis diferentes e pendências permanecem consultáveis.
- A tela é de consulta e não atualiza estoque; registros aceitos usam o fluxo operacional próprio.

Estado: especificação funcional complementar revisada, integrada a Compras Avulsas, Compras Recorrentes e Visão Geral.
