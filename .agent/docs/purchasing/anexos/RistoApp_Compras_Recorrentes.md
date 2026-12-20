# Compras / Compras recorrentes

_RistoApp • Documentação funcional final • Etapa 02 de 04 • 01/12/2026_

<!-- Página 1 · cabeçalho: Compras / Compras recorrentes / RistoApp • Documentação funcional final • Etapa 02 de 04 • 01/12/2026 · rodapé: RistoApp | Compras | Compras recorrentes | Especificação funcional 1 -->

Objetivo: O módulo permite cadastrar listas de insumos reutilizáveis, configurar lembretes, preparar pedidos de compra conforme a situação de estoque, registrar o que foi efetivamente comprado e conferir o recebimento físico. A lista é um modelo persistente; cada pedido é uma operação independente, com autoria, quantidades, preços e histórico próprios. Lembretes nunca criam pedidos automaticamente.

## 1. Entidades e estados

| Entidade | Estado | Significado |
| --- | --- | --- |
| Lista recorrente | Ativa | Programação de lembretes habilitada e lista disponível para utilização. |
| Lista recorrente | Pausada | Programação de lembretes suspensa, mantendo cadastro e histórico. |
| Pedido | Aguardando registro | Pedido confirmado, aguardando apuração das quantidades efetivamente compradas e dos preços pagos. |
| Pedido | Aguardando recebimento | Compra registrada; conferência física dos insumos em andamento ou pendente. |
| Pedido | Recebida | Todos os itens adquiridos tiveram suas quantidades recebidas ou diferenças resolvidas e documentadas. |
| Pedido | Cancelada | Pedido cancelado, com justificativa, responsável, data e hora registrados. |

O estado da lista não altera retroativamente o estado de nenhum pedido. Situações como Pendente, Comprado integralmente, Comprado parcialmente e Não comprado descrevem resultados de itens dentro do registro da compra, sem constituir estados do pedido.

## 2. Visão geral de Compras Recorrentes

Navegação: botão Voltar para Compras, título da página e ação principal Nova Lista de Compra.

Pesquisa e filtros: busca textual pelo nome da lista; frequência; situação Ativa/Pausada; responsável de referência; ordenação por nome e demais critérios habilitados, incluindo quantidade de insumos e data mais próxima de compra/recebimento quando disponíveis. Combinações de filtros devem permanecer ativas durante navegação e paginação.

| Coluna | Conteúdo e interação |
| --- | --- |
| Nome da lista | Nome cadastrado; abre os detalhes. |
| Insumos | Quantidade total de insumos vinculados ao modelo. |
| Frequência | Descrição legível da programação. |
| Última compra | Data da última ocorrência confirmada; traço quando inexistente. |
| Próxima data sugerida | Próxima data prevista pelos lembretes; não representa pedido gerado. |
| Responsável | Pessoa vinculada à programação como referência. |

<!-- Página 2 · rodapé: RistoApp | Compras | Compras recorrentes | Especificação funcional 2 -->

| Coluna | Conteúdo e interação |
| --- | --- |
| Situação | Identificação textual Ativa/Pausada acompanhada de sinal visual. |
| Ações | Consultar, editar, pausar/reativar e demais opções conforme permissão, com confirmação de operações críticas. |

Listas ativas e pausadas permanecem consultáveis. O total exibido no rodapé corresponde aos registros filtrados; estados vazios indicam como limpar filtros ou cadastrar uma lista.

## 3. Cadastro de nova lista recorrente

### 3.1 Dados da lista

- Nome da lista\*: campo textual obrigatório para identificação.
- Descrição: texto opcional que esclarece a finalidade operacional.

### 3.2 Programação de lembretes

- Frequência\*: diária, semanal, mensal ou personalizada. Semanal permite selecionar dias da semana; mensal define dia(s) do mês; personalizada contempla intervalos como “a cada X dias” ou seleção de datas, segundo a configuração adotada.
- Horário do lembrete\*: horário local do restaurante.
- Destinatário\*: usuário ativo que receberá os avisos e figurará como responsável de referência da rotina.
- Dias/período\*: controles condicionais à frequência escolhida. Na seleção semanal, admitir os dias necessários da semana, inclusive sábado e domingo.
- Notificações: avisos internos do RistoApp e WhatsApp para destinatários habilitados, respeitando permissões e preferências aplicáveis.

A programação serve para lembrar a equipe de fazer uma compra. Envio de mensagem, geração do pedido, fechamento e recebimento são eventos distintos. O sistema deve calcular e apresentar a próxima data sugerida a partir da configuração válida.

### 3.3 Insumos vinculados

Busca: campo por nome ou SKU; selecionar um resultado adiciona o insumo individualmente. A lista mostra contador total de itens, linhas expansíveis e ação Remover por insumo. Não admitir duplicação do mesmo insumo na rotina.

| Informação ou campo | Regra |
| --- | --- |
| Nome, SKU, categoria | Identificação do item do catálogo. |
| Unidade de compra\* | Unidade compatível com a unidade-base do estoque, com conversão quando necessária. |
| Fornecedor homologado\* | Fornecedor cadastrado e vinculado ao insumo. |
| Vendedor vinculado\* | Contato pertencente ao fornecedor selecionado. |
| Observação padrão | Preferências de qualidade, acondicionamento ou entrega; editável. |
| Remover | Desvincula o item da lista em edição, sem excluir o cadastro do catálogo. |

O cadastro da lista não fixa quantidades de compra. As quantidades são decididas em cada ocorrência, a partir da necessidade operacional e do estoque naquele momento. Ao trocar de fornecedor, o vendedor deve ser revalidado. Salvar Lista valida os campos obrigatórios e a existência de insumos válidos; Cancelar retorna sem gravar.

<!-- Página 3 · rodapé: RistoApp | Compras | Compras recorrentes | Especificação funcional 3 -->

## 4. Edição de lista recorrente

A edição reutiliza os grupos Dados da Lista, Programação de Lembretes e Insumos da Lista, preenchidos com os valores atuais. Permite alterar identificação, frequência, destinatário, horário, insumos, unidades, fornecedores, vendedores e observações. Descartar alterações preserva a versão salva; Salvar alterações valida e registra a nova configuração. Mudanças afetam a utilização futura da lista. Pedidos confirmados mantêm a cópia dos dados aplicáveis à sua criação, incluindo seus contatos, itens e quantidades. Pausar ou reativar altera a execução dos lembretes e preserva o histórico de todas as ocorrências.

## 5. Detalhes da lista e histórico

Cabeçalho: ação Voltar para Compras Recorrentes, nome da lista, menu de ações, Editar Lista e Fazer Pedido.

Informações da Lista: nome, descrição, quantidade de insumos, frequência, dias ou período, horário, responsável de referência, usuário da última atualização e data correspondente.

Insumos Vinculados: tabela de consulta com busca por nome/SKU, categoria, unidade, fornecedor preferencial, vendedor e telefone, observação padrão, contador de itens e ação para exibir o conjunto completo. A informação representa o cadastro atual da lista.

Histórico de Pedidos: tabela por ocorrência com código identificador, data, quantidade de insumos, valor estimado, valor efetivamente comprado, situação e ações contextuais. Permitir filtro por situação, ordenação temporal, acesso ao detalhe e rastreabilidade da autoria. Histórico é imutável quanto aos dados originais da ocorrência, mesmo que a lista-modelo seja editada posteriormente.

## 6. Fazer pedido a partir de uma lista

### 6.1 Identificação da ocorrência

- Lista utilizada: referência à lista-modelo de origem.
- Data do pedido\*: data da ocorrência, selecionada no calendário.
- Responsável\*: funcionário escolhido explicitamente para aquele pedido, independentemente do destinatário dos lembretes.
- Estratégia de compra\*: seleção no modal de filtros da tabela: Abastecer, Esvaziar, Ideal ou Personalizado; a escolha é manual e fica no histórico.

**6.2 Estratégias de compra**

Abastecer apresenta sugestões de reposição preenchidas e inteiramente editáveis. Esvaziar prioriza os insumos com menor saldo, como Abastecer, mas sugere apenas a diferença até o estoque mínimo: acima desse limite, sugere zero. Ideal usa o estoque ideal como referência de cálculo; Personalizado deixa as quantidades sob escolha do operador. A seleção é manual e não altera o saldo nem cria pedidos automaticamente. O calendário não troca a estratégia por conta própria.

### 6.3 Listagem e edição de insumos do pedido

Cada linha compacta informa nome, SKU, categoria, classificação de estoque, saldo atual, quantidade escolhida, fornecedor e subtotal estimado. A expansão apresenta saldo atual, estoque mínimo, estoque ideal, custo médio, último preço, quantidade a comprar\*, unidade de compra\*, fornecedor homologado\*, vendedor vinculado\* e observação opcional. Os campos de estoque e preço de referência são consultivos; quantidade, unidade e contatos são específicos da ocorrência.

As classificações abrangem Sem estoque, Crítico, Abaixo do ideal, Ideal e Excesso. Filtros: estado do estoque e preenchimento (Todos, Preenchidos, Pendentes). Abastecer e Esvaziar priorizam saldo baixo e diferem na quantidade sugerida; os demais insumos seguem consultáveis.

<!-- Página 4 · rodapé: RistoApp | Compras | Compras recorrentes | Especificação funcional 4 -->

Busca por insumo extra: permite incluir um produto do catálogo somente no pedido atual. Remover exclui o item da ocorrência sem modificar a lista-modelo. Para listas extensas, exibir cinco insumos por página com navegação; preservar valores editados e filtros ao alternar páginas.

### 6.4 Resumo, estimativas e confirmação

Os indicadores consolidam itens na lista, itens com compra (quantidade positiva), itens sem compra (quantidade zero) e valor estimado total. O subtotal do item equivale à quantidade convertida multiplicada pelo último preço compatível; o total é a soma de todos os subtotais, inclusive em páginas não visíveis. O custo médio aparece separadamente como indicador contábil. Valores são referências e poderão divergir dos preços efetivamente pagos.

Cancelar retorna sem confirmar. Confirmar Pedido exige responsável, dados válidos e pelo menos um item de quantidade positiva; cria código e histórico, salva os itens e atribui a situação Aguardando registro. Uma edição posterior de pedido confirmado exige autorização aplicável, justificativa e trilha de auditoria.

## 7. Registro da compra efetiva

A etapa Registrar Compra informa o que foi de fato adquirido, sem movimentar o estoque. O cabeçalho exibe Insumos solicitados, Itens registrados e Valor total da compra. Cada item apresenta nome/SKU, fornecedor, vendedor, quantidade solicitada, subtotal, situação de preenchimento e acesso ao contato do vendedor pelo WhatsApp, sem rascunho de mensagem interno.

Ao expandir, o operador preenche Quantidade comprada\*, Preço unitário pago\* e Observação opcional; o subtotal é calculado automaticamente. Para quantidade positiva, o preço é obrigatório e maior que zero. A quantidade adquirida pode ser menor, igual ou maior que a solicitada, mediante registro da divergência quando exigido pela regra de auditoria.

O resultado de cada item é Pendente, Comprado integralmente, Comprado parcialmente ou Não comprado. O resumo consolida os quantitativos, o valor originalmente estimado, o valor efetivamente comprado e a diferença financeira. Confirmar Registro da Compra valida os resultados dos itens e passa a ocorrência para Aguardando recebimento. Não efetua entrada física no estoque.

## 8. Recebimento e conferência por insumo

O recebimento compara o resultado registrado da compra com o material que chegou ao restaurante. Cada item deve registrar quantidade efetivamente recebida, unidade, quantidade ainda pendente, responsável pela conferência, data/hora, observação e, quando pertinente, diferença ou recusa com justificativa.

Permitir um responsável geral como preenchimento inicial e atribuição em lote; a autoria efetiva permanece individual por item e por operação de recebimento. Cada conferência conserva quem a realizou. Em cada insumo, Confirmar registro fica junto aos campos de quantidade recebida e preço. A entrada aceita altera só aquele item; pendências e recebimentos anteriores permanecem rastreáveis.

A ocorrência permanece Aguardando recebimento enquanto existir item comprado com recebimento ou resolução pendente. A situação passa a Recebida quando todos os itens estão integralmente conferidos ou suas diferenças foram formalmente resolvidas. Apenas Gerente pode editar conferência já concluída, com justificativa e histórico de antes/depois. A entrada no estoque ocorre nesta etapa, com atualização do custo de aquisição segundo a regra de média ponderada do RistoApp. A nota fiscal é conferida fisicamente, sem lançamento específico no módulo.

## 9. Regras operacionais e exceções

- Pedido sem quantidade positiva: impedir confirmação; o cadastro recorrente permanece disponível para uso posterior.
- Fornecedor ou vendedor inválido: exigir vínculo válido no item comprado antes da confirmação.
- Insumo duplicado: não permitir repetição na mesma lista ou pedido; oferecer acesso à linha já selecionada.

<!-- Página 5 · rodapé: RistoApp | Compras | Compras recorrentes | Especificação funcional 5 -->

- Unidade incompatível: impedir total incorreto e solicitar unidade/conversão válida.
- Preço ausente na compra efetiva: impedir concluir o item comprado.
- Recebimento parcial: atualizar exclusivamente a quantidade física conferida e manter pendência rastreável.
- Recusa de item ou compra: registrar motivação obrigatória, responsável e data/hora; não movimentar quantidade recusada.
- Cancelamento de pedido: exige justificativa e trilha; preserva registro histórico e não produz entrada de estoque.
- Correção de pedido confirmado: salvar motivo, responsável e valores anteriores/posteriores; preservar rastreabilidade.
- Falha de notificação: conservar a lista e a programação, sinalizar erro de envio e permitir nova tentativa sem gerar pedido duplicado.
- Pedidos simultâneos: cada ocorrência conserva seus próprios itens, quantidades, responsável e histórico, sem alterações cruzadas.

## 10. Requisitos transversais e critérios de aceite

Permissões: Gerente e Estoquista podem executar compras conforme seus perfis; alterações em conferências concluídas são exclusivas do Gerente. O responsável pelo lembrete, o comprador da ocorrência e cada conferente são papéis distintos e devem ser registrados separadamente.

Auditoria: registrar ações críticas, justificativas, usuário, data/hora, valores anteriores/posteriores e origem da mudança. Não alterar históricos de pedidos ao editar uma lista recorrente.

Interface: utilizar sidebar, cabeçalho, breadcrumbs, cards, tabelas, formulários e modais do Design System RistoApp. Estados devem ter texto e indicador visual, nunca só cor; controles acessíveis, validação por campo e em submissão, toasts e aria-live para feedback, e alvos de toque de pelo menos 44 × 44 px. Não introduzir paleta azul.

Aceite funcional: criar lista com programação válida; visualizar e filtrar; pausar e reativar; editar sem afetar ocorrências; selecionar estratégia; preencher e paginar itens sem perdas; confirmar pedido com código; registrar compra real com preço obrigatório; conferir recebimentos parciais por insumo; resolver diferenças justificadas; atualizar estoque somente após conferência; manter trilha auditável de todo o ciclo.

## 11. Estratégias e fechamento por insumo

| Estratégia | Preenchimento e filtragem |
| --- | --- |
| Abastecer | Campos preenchidos com a recomendação de reposição dos insumos em falta; todas as quantidades permanecem editáveis, inclusive para compras maiores. |
| Esvaziar | Exibir insumos de saldo baixo, como em Abastecer; sugerir no máximo a diferença até o estoque mínimo. Se o saldo já atingiu o mínimo, sugerir zero. |
| Ideal | Sugerir a diferença necessária para alcançar o estoque ideal, sem alterar automaticamente o pedido. Quantidades continuam editáveis. |
| Personalizado | Não aplicar quantidade automática: o usuário define livremente o que e quanto pretende comprar. |

A estratégia é escolhida manualmente em um campo de seleção dentro do modal de filtros da tabela, junto aos demais controles. A tabela de Abastecer e Esvaziar prioriza os insumos de estoque mais baixo. Trocar a estratégia com valores já editados deve pedir confirmação antes de substituí-los.

No recebimento, Confirmar registro ao lado da quantidade recebida e do preço efetivo lança apenas o insumo aceito. Para encerrar com campos não preenchidos, abrir modal com a relação dos pendentes, pedido de confirmação e justificativa obrigatória. Não lançar nem duplicar itens pendentes.
