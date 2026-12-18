# Compras / Visão Geral

_RistoApp • Documentação funcional final • Etapa 04 de 04 • 01/12/2026_

<!-- Página 1 · cabeçalho: Compras / Visão Geral / RistoApp • Documentação funcional final • Etapa 04 de 04 • 01/12/2026 · rodapé: RistoApp | Compras | Visão Geral | Especificação funcional final 1 -->

Objetivo: reunir os pedidos efetivamente realizados de compras avulsas e recorrentes, os cadastros de listas, indicadores, recomendações de reposição e histórico. Todos os pedidos mostra operações; Compras recorrentes e Compras avulsas mostram listas cadastradas.

## 1. Escopo, princípios e navegação

| Área | Regra funcional |
| --- | --- |
| Natureza da tela | Painel de consulta e acompanhamento. Reutiliza dados de compras, recebimentos, fornecedores e Estoque, sem criar registros paralelos. |
| Acesso | Menu lateral Compras › Visão Geral. Manter topbar, breadcrumbs, título e componentes próprios do RistoApp. |
| Ações superiores | Botão Fornecedores e botão + Nova Compra, com opções Avulsa e Recorrente. A opção Recorrente abre o cadastro de nova lista recorrente. |
| Navegação principal | Três abas: Todos os pedidos (operações), Compras recorrentes e Compras avulsas (listas cadastradas). Cada aba possui filtros próprios. |
| Regra de estoque | Consultar, pesquisar ou abrir uma compra não altera saldo. A entrada ocorre exclusivamente após recebimento físico aceito. |

## 2. Indicadores superiores

| Card | Conteúdo, cálculo e interação |
| --- | --- |
| Compras no mês | Quantidade de compras/pedidos registrados no mês selecionado, incluindo origens avulsa e recorrente, uma vez por código. O clique aplica filtro correspondente. |
| Pedidos pendentes | Quantidade de compras que ainda exigem preparação ou registro. O clique abre Todos os pedidos com o filtro de situação Pendentes. |
| Aguardando recebimento | Quantidade de compras com recebimento pendente, inclusive parcial. O clique abre Todos os pedidos com esse filtro de situação. |
| Valor comprado no mês | Soma dos valores efetivamente registrados no período, sem duplicar o valor de pedido e recebimento. Exibir em R$ e permitir consulta à composição. |

Valores ilustrativos utilizados nos protótipos não constituem metas, limites ou números fixos da operação.

<!-- Página 2 · rodapé: RistoApp | Compras | Visão Geral | Especificação funcional final 2 -->

## 3. Abas principais — pedidos e listas cadastradas

As abas separam pedidos efetivamente realizados dos cadastros de compra. Somente Todos os pedidos reúne operações de ambas as origens, em diferentes situações.

| Aba | Registros exibidos e ação principal |
| --- | --- |
| Todos os pedidos | Reúne pedidos avulsos e recorrentes confirmados, em qualquer etapa, inclusive cancelados. Cada operação tem código, datas, valores e ações próprias. |
| Compras recorrentes | Exibe listas recorrentes cadastradas, com frequência, insumos, lembretes e estado Ativa/Pausada. Não exibe os pedidos gerados por essas listas. |
| Compras avulsas | Exibe listas avulsas cadastradas, com insumos, datas de cadastro/edição e ações da lista; não exibe pedidos já feitos ou recebidos. |
| Situação operacional | Apenas Todos os pedidos usa estados como Aguardando registro, Aguardando recebimento, Recebida e Cancelada. Listas têm regras de cadastro próprias. |

## 4. Comportamentos específicos das abas

| Controle | Comportamento |
| --- | --- |
| Contadores nas abas | Todos os pedidos conta operações únicas. Recorrentes e Avulsas contam listas cadastradas; um cadastro pode originar vários pedidos. |
| Todos os pedidos | Histórico unificado dos pedidos; mostrar origem, situação, valores, datas e ações de registro ou recebimento de acordo com a etapa. |
| Compras recorrentes | Uma linha por lista recorrente, mesmo com vários pedidos históricos. Permitir ver detalhes, editar, pausar/reativar e fazer pedido. |
| Compras avulsas | Uma linha por lista avulsa cadastrada, com informações dos insumos e ações de consulta/edição. Pedidos feitos ficam em Todos os pedidos. |
| Navegação entre abas | Preservar os filtros próprios de cada aba; trocar de aba muda a tabela e os campos de filtro conforme o tipo de registro. |

## 5. Pesquisa, filtros e ordenação

| Elemento | Comportamento |
| --- | --- |
| Busca textual | Em Todos: código, nome da compra e fornecedor. Nas outras abas: nome/código da lista e, quando aplicável, insumos vinculados. |
| Filtros por aba | Todos: situação, período e responsável. Recorrentes: frequência, Ativa/Pausada e responsável. Avulsas: cadastro e data. |
| Filtros contextuais | Estados de pedido e atrasos só em Todos os pedidos; não aplicar filtros de recebimento aos cadastros de listas. |
| Ordenação | Pedidos: datas, valores e prazos. Recorrentes: nome, próxima data e quantidade de insumos. Avulsas: nome e atualização. |
| Sem resultados | Informar ausência de registros para os filtros aplicados e oferecer Limpar filtros, preservando as demais abas. |

<!-- Página 3 · rodapé: RistoApp | Compras | Visão Geral | Especificação funcional final 3 -->

## 6. Tabelas das abas e ações contextuais

Cada aba exibe sua própria tabela: Todos os pedidos reúne operações; Recorrentes e Avulsas exibem listas cadastradas. Colunas e ações variam conforme o tipo de registro.

| Coluna | Informação / interação |
| --- | --- |
| Identificação | Pedido: código. Cadastros: ID/nome da lista; o clique abre os detalhes. |
| Nome / insumos | Pedidos: nome e origem. Listas cadastradas: nome e total de insumos vinculados. |
| Origem e datas | Pedidos: origem e data. Recorrentes: última/próxima compra. Avulsas: criação e atualização. |
| Valores | Pedidos: valor estimado e registrado. Listas: estimativa, quando disponível. |
| Dados de cadastro | Recorrentes: frequência, lembretes e responsável de referência. Avulsas: insumos e data de atualização. |
| Situação | Pedidos: status operacional. Recorrentes: Ativa/Pausada. Não aplicar status de pedido a cadastros avulsos. |
| Ações | Todos: Detalhes, Registrar e Receber. Recorrentes: Ver, Editar, Fazer pedido e Pausar. Avulsas: Ver e Editar. |

A tabela pode adaptar a visibilidade de colunas em telas menores, preservando as informações essenciais nos detalhes. Oferecer paginação, total de resultados e estado de carregamento.

## 7. Recomendações de reposição na Visão Geral

A Visão Geral apresenta uma seção compacta de insumos que precisam de reposição, alimentada pelos limites do Estoque. Essa consulta é independente da aba ativa.

| Regra | Comportamento |
| --- | --- |
| Elegibilidade | Mostrar insumos com saldo inferior ao estoque mínimo ou inferior ao ideal. Não exibir insumos com níveis normais como recomendações. |
| Prioridade | Abaixo do mínimo e sem estoque em primeiro lugar; depois os insumos abaixo do ideal. Cada insumo aparece uma única vez. |
| Informações | Insumo, unidade, saldo atual, mínimo, ideal e situação (Crítico/Abaixo do ideal), com indicação textual e visual. |
| Ação | Botão Criar compra avulsa abre a Nova Lista de Compras Avulsas, onde o usuário seleciona os insumos para a compra. |
| Atualização | Reavaliar após movimentações aceitas no Estoque. Abrir a criação da compra avulsa não altera saldos nem gera pedido. |
| Vazio | Quando nenhum insumo estiver abaixo dos limites, mostrar mensagem neutra, sem inventar recomendações. |

<!-- Página 4 · rodapé: RistoApp | Compras | Visão Geral | Especificação funcional final 4 -->

## 8. Fluxos de acesso a Compras Avulsas

| Origem / ação | Destino e efeito |
| --- | --- |
| + Nova Compra › Avulsa | Abrir criação de lista avulsa: busca do catálogo, recomendações e seção de insumos selecionados na mesma página. |
| Lista avulsa cadastrada | Abrir detalhes ou edição do cadastro salvo. Os pedidos efetivos originados nele ficam somente em Todos os pedidos. |
| Contato com fornecedor | Nas páginas próprias da compra, abrir WhatsApp do vendedor vinculado ao insumo, sem mensagem ou arquivo pré-preenchido. |
| Recebimento | Abrir etapa final para quantidade recebida, preço real, aceite parcial/recusa e responsável por insumo ou ação Aplicar responsável a todos. |

## 9. Fluxos de acesso a Compras Recorrentes

| Origem / ação | Destino e efeito |
| --- | --- |
| Compras Recorrentes | A aba gerencia listas recorrentes cadastradas, Ativas ou Pausadas, com insumos, frequência e histórico. Os pedidos vão para Todos os pedidos. |
| + Nova Compra › Recorrente | No botão + Nova Compra > Recorrente, abrir o cadastro de lista reutilizável e programação de lembretes, que não criam pedidos automaticamente. |
| Pedido pendente | Acessar por Todos os pedidos para registrar quantidades efetivamente compradas e preços unitários pagos. |
| Recebimento pendente | Acessar por Todos os pedidos; conferência por insumo com executor próprio. Aceites atualizam o saldo correspondente. |
| Estratégia | Estratégia manual em seleção no modal da tabela: Abastecer, Esvaziar, Ideal ou Personalizado. A Visão Geral apenas consulta a escolha registrada. |

## 10. Integração financeira e temporal

| Referência | Regra |
| --- | --- |
| Valor estimado | Montante planejado na compra, calculado a partir de quantidades previstas e preço de referência. Não é custo de estoque. |
| Valor registrado | Quantidade efetivamente comprada × preço pago, conforme a etapa disponível em cada origem. Não duplicar esse montante quando o mesmo pedido é recebido. |
| Valor recebido | Montante das mercadorias fisicamente aceitas. Pode diferir do registrado e deve ser consultável nos detalhes e divergências. |
| Recebimento e custo médio | Somente a mercadoria aceita atualiza saldo e custo médio ponderado do Estoque; recusa não gera entrada. |
| Datas e períodos | Identificar separadamente data do pedido, data do registro de compra, previsão de recebimento (quando existente) e recebimento real. |

<!-- Página 5 · rodapé: RistoApp | Compras | Visão Geral | Especificação funcional final 5 -->

## 11. Permissões, rastreabilidade e consistência

| Regra | Tratamento esperado |
| --- | --- |
| Perfis | Gerente e Estoquista autorizados podem realizar compras e recebimentos. Editar recebimento já concluído é exclusivo do Gerente, com justificativa. |
| Histórico imutável | Manter código, origem, fornecedor/vendedor, quantidades, preços, responsáveis e datas. Edições registram autoria e diferenças antes/depois. |
| Fornecedores | Dados são consultados do cadastro válido; fornecedores inativos não ficam disponíveis em novos pedidos, sem apagar vínculos históricos. |
| Comunicação | Abertura do WhatsApp é somente acesso ao contato, não comprovação de mensagem enviada. Notificações de rotinas usam RistoApp e WhatsApp. |
| Nota fiscal | Conferência e guarda física, sem obrigatoriedade de cadastrar nota fiscal na Visão Geral. |

## 12. Exceções e respostas da interface

| Situação | Comportamento |
| --- | --- |
| Recebimento parcial | A compra permanece Aguardando recebimento enquanto houver pendências de itens aceitos/comprados; exibir progresso sem contabilizar faltas como entrada. |
| Previsão ausente | Exibir “Não informada”; não marcar como atrasada sem prazo válido. |
| Cancelamento ou recusa | Exigir justificativa e preservar histórico do pedido em Todos os pedidos. Não alterar o cadastro da lista nem lançar itens recusados. |
| Preço/quantidade inválidos | Não concluir registro ou recebimento incompleto; indicar campo e unidade incompatível, sem zerar valores não informados. |
| Falha ao carregar/salvar | Mostrar estado real, opção Tentar novamente e preservar dados editados quando possível; não exibir sucesso sem confirmação. |
| Ações simultâneas | Impedir registro ou entrada duplicada; atualizar contadores e situação após resposta confirmada do sistema. |

## 13. Critérios de aceite do módulo

- Todos os pedidos reúne pedidos avulsos e recorrentes; Compras recorrentes e Compras avulsas mostram listas cadastradas.
- Cada aba tem busca, filtros, ordenação e contadores adequados ao seu tipo de registro, sem misturar operações e cadastros.
- Identificar cada cadastro independentemente dos pedidos que ele originar, preservando seus históricos.
- Exibir quatro indicadores com definições consistentes e sem dupla contabilização financeira.
- Mostrar recomendações de insumos abaixo dos limites, com botão Criar compra avulsa, sem gerar pedido automaticamente.
- Permitir ações de pedido em Todos os pedidos e ações de cadastro nas outras abas, conforme permissões.
- Atualizar estoque somente por recebimento aceito; exibir entregas parciais e seus responsáveis.
- Manter interface, acessibilidade e feedbacks no Design System do RistoApp, sem novos padrões de cor.

Estado: especificação funcional final da Etapa 04 — Visão Geral de Compras; integra Fornecedores, Compras Avulsas e Compras Recorrentes.

<!-- Página 6 · cabeçalho: Compras / Visão Geral / RistoApp • Documentação funcional final • Etapa 04 de 04 • Revisão operacional · rodapé: RistoApp | Compras | Visão Geral | Especificação funcional 6 -->

## 14. Compras por fornecedor e navegação

| Acesso | Regra funcional |
| --- | --- |
| Fornecedores | A tabela de fornecedores exibe número de insumos vinculados e quantidade abaixo do mínimo/ideal, com ação + Criar compra avulsa. |
| + Criar compra avulsa | Abrir o mesmo formulário avulso; nome “Compra do [fornecedor]” editável, fornecedor fixo e vendedor principal selecionado inicialmente. |
| Listas cadastradas | A compra criada por fornecedor é avulsa; fica em Compras avulsas (cadastros). Pedidos efetivos seguem consultáveis em Todos os pedidos. |

## 15. Recebimentos independentes por insumo

| Evento | Atualização da Visão Geral |
| --- | --- |
| Registro por item | Confirmar registro junto a quantidade recebida e preço altera apenas o saldo e custo médio do insumo efetivamente aceito. |
| Entregas em momentos diferentes | Manter compra em Aguardando recebimento enquanto houver itens por receber; exibir progresso e histórico de responsáveis/horários. |
| Encerramento com itens vazios | Modal de confirmação deve listar insumos não preenchidos, exigir justificativa e evitar que sejam marcados como recebidos. |
| Atualização da interface | Recalcular recomendações, total recebido, filtros e indicadores conforme eventos confirmados; impedir dupla contagem. |

## 16. Estratégias das compras recorrentes

Na etapa Fazer Pedido, a estratégia fica em campo de seleção do modal da tabela: Abastecer (sugestões editáveis de reposição), Esvaziar (sugerir até o estoque mínimo, priorizando os menores saldos), Ideal (referência no estoque ideal) ou Personalizado (preenchimento livre). A Visão Geral só consulta a escolha registrada, sem alterá-la.
