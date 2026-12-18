# Compras / Compras avulsas

_RistoApp • Documentação funcional revisada • Etapa 03 de 04 • 30/11/2026_

<!-- Página 1 · cabeçalho: Compras / Compras avulsas / RistoApp • Documentação funcional revisada • Etapa 03 de 04 • 30/11/2026 · rodapé: RistoApp | Compras | Compras avulsas | Especificação funcional 1 -->

Objetivo: montar uma compra pontual a partir de recomendações por estoque baixo ou da busca direta, configurar os insumos selecionados na mesma tela, abaixo das sugestões, salvar a lista e confirmar o recebimento. Somente o recebimento aceito altera o Estoque.

## 1. Escopo e princípios do módulo

| Aspecto | Regra |
| --- | --- |
| Etapas de Compras | Fornecedores e Compras recorrentes já documentados; Compras avulsas nesta etapa; Visão Geral em etapa própria. |
| Natureza | Lista pontual, criada sob demanda, sem configuração de recorrência. |
| Insumos | Reutilizar cadastro, categoria, unidade, saldo, estoque ideal, estoque mínimo, preços e fornecedores vinculados. |
| Interface | Padrão visual do RistoApp, ações ordenadas e blocos de cima para baixo. Informações extensas em tabelas. |
| Ações de linha | Quando houver várias opções, concentrar em menu de três pontos, sem espalhar botões pela tabela. |
| Estoque | Pesquisar, adicionar, salvar ou abrir WhatsApp não registra entrada nem altera custo ou saldo. |

## 2. Tela 01 — Nova lista e recomendações

Acesso: Compras › Compras avulsas › Nova lista. Ordem vertical: Voltar e título, busca direta, filtros, tabela de recomendações e, logo abaixo, seção Insumos selecionados (N). Não existe tela nem painel separado de carrinho.

| Controle | Comportamento |
| --- | --- |
| Busca direta | Pesquisa por nome ou código em todo o cadastro de insumos. Selecionar um resultado adiciona o item diretamente à seção inferior, sem alterar a tabela de sugestões. |
| Tabela recomendada | Mostrar somente insumos com saldo abaixo do ideal ou mínimo, independentemente da busca, com ação individual Adicionar. |
| Filtros da tabela | Categoria, fornecedor e situação do estoque (abaixo ideal / abaixo mínimo). Os filtros afetam apenas a tabela recomendada. |
| Colunas | Insumo, categoria, fornecedores, último preço, ideal, mínimo, saldo atual, situação e ação Adicionar. |
| Seleção | Nenhum campo de quantidade ou unidade na tabela ou na busca; não existe “Adicionar todos”. Mostrar o estado “Adicionado” sem duplicar o insumo na seção inferior. |

<!-- Página 2 · rodapé: RistoApp | Compras | Compras avulsas | Especificação funcional 2 -->

## 3. Critérios das recomendações

| Elemento | Regra funcional |
| --- | --- |
| Estoque ideal | Quantidade desejada para operação regular. Saldo < ideal classifica o insumo como abaixo do ideal. |
| Estoque mínimo | Limite inferior de segurança, distinto do ideal. Saldo < mínimo classifica o insumo como abaixo do mínimo. |
| Prioridade | Abaixo dos dois parâmetros: uma linha, com prioridade visual para “Abaixo do mínimo”. |
| Limite ausente | Com um limite cadastrado, avaliar esse limite; sem ambos, o item fica fora da recomendação, mas continua acessível pela busca. |
| Preço e unidade | Comparar na unidade-base e mostrar último preço cadastrado e custo médio. Os insumos usados nesta compra têm preço disponível. |
| Filtro vazio | Exibir estado vazio e permitir limpar filtros sem afetar os insumos selecionados abaixo; a busca direta permanece independente. |

## 4. Seção inferior da Tela 01 — Insumos selecionados

Na mesma tela de Nova lista, abaixo da tabela de recomendações, exibir os insumos adicionados pela busca ou pela tabela. Cada seleção insere um item nessa seção, sem abrir modal, lateral ou outra página. Quantidade, unidade, fornecedor e vendedor são definidos aqui.

| Elemento | Comportamento esperado |
| --- | --- |
| Informações por item | Nome e categoria; saldo atual, mínimo, ideal, custo médio e último preço/compra; situação no estoque e observação. |
| Comprar | Campo de quantidade positiva e unidade/embalagem válida, como nos controles do RistoApp. Nenhum responsável pelo recebimento neste momento. |
| Fornecedor — pesquisa | Em cada insumo, campo de pesquisa por nome para encontrar fornecedores cadastrados e vinculados ao item. A digitação mostra resultados; clicar em um resultado define o fornecedor. |
| Vendedor — seleção | Campo de seleção com vendedores cadastrados do fornecedor escolhido. Ao trocar o fornecedor, limpar o vendedor anterior e atualizar as opções. |
| Resumo | Ao final da seção, total de insumos e valor estimado completo, atualizado com quantidade, unidade e preço histórico. |
| Ações | Remover insumo individualmente; Confirmar lista abre o pop-up de revisão. Novos itens continuam sendo incluídos pela busca ou sugestões acima. |

As escolhas e alterações permanecem na mesma tela durante a montagem da lista. Nenhuma dessas ações altera a quantidade física, o custo médio nem o último preço.

<!-- Página 3 · rodapé: RistoApp | Compras | Compras avulsas | Especificação funcional 3 -->

## 5. Valores e validação dos selecionados

| Regra | Aplicação |
| --- | --- |
| Origem: recomendação | Ao adicionar pela tabela, sugerir automaticamente a quantidade necessária para recompor o ideal (ou o mínimo, se apenas ele estiver definido). O valor continua editável. |
| Origem: busca | Ao escolher insumo pela busca direta, não preencher a quantidade automaticamente; o usuário informa quantidade e unidade na seção inferior. |
| Preço e total | Todos os itens possuem preço cadastrado. Calcular quantidade planejada × preço de referência convertido à unidade escolhida e somar o valor estimado integral. |
| Validação | Exigir quantidade positiva, unidade compatível e fornecedor escolhido entre os resultados da pesquisa; não aceitar apenas texto digitado. Vendedor selecionado deve pertencer ao fornecedor; contato exige WhatsApp válido. |
| Natureza do valor | Preço cadastrado é referência, não substitui o preço real conferido no recebimento. Nenhuma seleção ou edição da lista modifica o estoque. |

## 6. Pop-up — Confirmar lista de compra

Ao clicar em Confirmar lista, na seção Insumos selecionados, abrir um pop-up central para revisar os itens antes de salvar. A seleção original permanece na mesma página.

| Campo / ação | Comportamento |
| --- | --- |
| Insumos no pop-up | Exibir nome, quantidade e unidade de cada insumo e seu subtotal estimado; somente os itens selecionados. |
| Excluir por item | O ícone de exclusão remove o insumo da lista e atualiza imediatamente linhas, total e contador. |
| Paginação | Mostrar a faixa de itens e navegar entre páginas, sem ocultar os insumos das demais páginas. |
| Resumo | Exibir número de insumos e valor total estimado, recalculados após exclusões. Bloquear confirmação sem itens. |
| Voltar / Fechar | Retornar à seleção, mantendo os demais dados e as remoções feitas; não salvar a compra. |
| Confirmar lista | Validar quantidades, unidades, fornecedores e vendedores. Avançar ao salvamento sem alterar o Estoque. |

### 6.1. Modal — Salvar lista de compras

Após confirmar a revisão, solicitar Nome da lista \* (obrigatório; alertar nome semelhante) e Observação geral (opcional, diferente das observações por insumo). Não solicitar previsão nem responsável de recebimento. Cancelar retorna à edição sem perder dados; Salvar valida os itens, evita duplicidade e registra autor, data e composição.

## 7. Lista salva e continuidade

Após salvar, exibir confirmação de sucesso e incluir a lista na tabela de Compras Avulsas, com autoria e data. O usuário poderá abrir seus detalhes, contatar os vendedores de cada insumo e avançar ao recebimento. Salvar não envia pedido nem realiza entrada de estoque.

<!-- Página 4 · rodapé: RistoApp | Compras | Compras avulsas | Especificação funcional 4 -->

## 8. Tela 02 — Gestão das listas salvas

Cada compra avulsa salva aparece em uma linha da tabela, no padrão RistoApp. A busca e os filtros da gestão localizam listas já criadas; selecionar uma linha abre a página de detalhes, sem modificar seus itens.

| Elemento | Comportamento |
| --- | --- |
| Colunas da tabela | Nome da lista, data de criação, autor, número de insumos, valor estimado, situação e menu de ações. |
| Busca e filtros | Localizar pelo nome e filtrar por situação/período, mantendo a distribuição padrão da interface. |
| Abrir lista | Clique na linha ou ação Ver detalhes no menu de três pontos; abrir a página de consulta. |
| Outras ações | Editar lista para alterar itens, quantidades, unidades ou fornecedor/vendedor, com registro de alterações exigido pelas permissões. |
| Histórico | Preservar autoria, datas e situação do recebimento; entrada de estoque não ocorre ao consultar ou editar a lista. |

## 9. Tela 03 — Detalhes e contato por insumo

Página em tela inteira com identificação da lista, resumo e tabela dos insumos. O fornecedor foi encontrado pela pesquisa e o vendedor escolhido em seleção, ambos na seção Insumos selecionados; aqui são exibidos para consulta.

| Elemento | Regra |
| --- | --- |
| Cada insumo | Mostrar nome, quantidade e unidade salvas, fornecedor, vendedor, preço de referência, observações e situação. |
| Valores protegidos | Quantidade e unidade são somente leitura; alterações apenas pelo fluxo explícito Editar lista, com justificativa e log quando aplicável. |
| Contato individual | Ao lado de cada item, botão Entrar em contato abre diretamente a conversa WhatsApp do vendedor escolhido para aquele insumo. |
| WhatsApp | Abrir contato sem mensagem, pedido ou arquivo pré-preenchido. Abertura do aplicativo não equivale a envio confirmado. |
| Múltiplos fornecedores | Uma mesma lista pode conter itens de fornecedores diferentes; cada botão respeita o destino específico do item. |

Separação operacional: lista salva é planejamento; contato individual é comunicação; somente a conferência final aceita registra entrada no Estoque.

<!-- Página 5 · rodapé: RistoApp | Compras | Compras avulsas | Especificação funcional 5 -->

## 10. Tela 04 — Confirmação do recebimento

A atribuição de responsáveis acontece somente nesta tela final, junto à conferência da entrega. Ordem vertical: identificação da compra, responsáveis, observações, busca, produtos e ações Salvar progresso / Confirmar recebimento.

| Campo / opção | Regra de operação |
| --- | --- |
| Responsável por tudo | Selecionar um usuário ativo para todos os insumos recebidos; aplicar a designação a cada linha da compra. |
| Responsável por produto | Alternar para a atribuição individual, com seletor em cada insumo. As escolhas distintas devem ficar visíveis antes de confirmar. |
| Quantidades e preços | Por insumo, informar quantidade recebida, unidade e preço real; Confirmar registro aceita somente a linha preenchida e atualiza o estoque correspondente. |
| Entrega parcial/recusa | Permitir aceitar parcialmente ou recusar item/pedido, com justificativa para o que não foi aceito. Não registrar faltas como entrada. |
| Salvar progresso | Guardar conferência incompleta, sem atualizar Estoque e sem dar o pedido como recebido. |
| Confirmar recebimento | Validar os itens; se houver pendências, abrir modal com sua relação e justificativa obrigatória antes de encerrar. Não lançar itens não registrados. |

## 11. Integração com Estoque e histórico

| Integração | Regra |
| --- | --- |
| Estoque | Pesquisar e selecionar usa ideal/mínimo/saldo existentes. Somente o aceite da entrega acrescenta quantidade ao saldo. |
| Preço médio | O preço real da quantidade aceita atualiza o custo médio ponderado junto ao estoque anterior. |
| Nota fiscal | Conferir e guardar o documento físico; sem cadastro da nota fiscal no RistoApp. |
| Permissões e log | Estoquistas e gerentes habilitados podem registrar recebimento; editar recebimento concluído é exclusivo do gerente, com justificativa e histórico. |

## 12. Exceções e critérios de aceite

- A tabela contém apenas itens abaixo do ideal/mínimo; a busca em todo o cadastro adiciona diretamente à seção inferior.
- Insumos selecionados fica abaixo das sugestões na mesma tela, com quantidade, unidade e dados de estoque por insumo.
- Para cada insumo, fornecedor por pesquisa com escolha de resultado; vendedor por seleção limitada ao fornecedor escolhido.
- A sugestão automática de quantidade vale somente para itens adicionados pela tabela; pela busca, preenchimento manual.
- A lista salva abre detalhes com quantidade/unidade bloqueadas e botão WhatsApp do vendedor por insumo.

<!-- Página 6 · cabeçalho: Compras / Compras avulsas / RistoApp • Documentação funcional revisada • Etapa 03 de 04 • Revisão operacional · rodapé: RistoApp | Compras | Compras avulsas | Especificação funcional 6 -->

## 13. Nova compra avulsa vinculada a um fornecedor

A partir de Compras › Fornecedores, a ação + Criar compra avulsa abre a criação já utilizada pela compra avulsa comum. A diferença está nos valores iniciais e na restrição do fornecedor escolhido.

| Campo ou controle | Regra da compra por fornecedor |
| --- | --- |
| Nome da lista | Gerar “Compra do [nome do fornecedor]” automaticamente; campo de nome permanece editável. |
| Fornecedor | Fixar o fornecedor de origem para todos os insumos da compra; não oferecer troca nesta modalidade. |
| Contato / vendedor | Oferecer lista de vendedores do fornecedor; selecionar inicialmente o vendedor favorito/principal, com troca permitida. |
| Catálogo e recomendações | Manter busca, tabela de estoque baixo e insumos selecionados na mesma tela; somente insumos vinculados ao fornecedor escolhido. |
| Confirmação de lista | Manter pop-up de revisão com exclusão por linha, paginação, subtotais, total e ação Confirmar lista antes do salvamento. |

## 14. Confirmar registro e encerrar recebimento

| Ação | Comportamento necessário |
| --- | --- |
| Confirmar registro por insumo | Posicionar botão ao lado da quantidade efetivamente recebida e preço por insumo. Aceitar só o item conferido e atualizar imediatamente seu saldo e custo médio. |
| Recebimento em dias distintos | Permitir confirmar insumos entregues hoje e conservar os demais pendentes; responsável e horário são individualizados por registro. |
| Modal de encerramento | Ao acionar Confirmar recebimento com itens não preenchidos, exibir esses insumos e perguntar se deseja encerrar. Campo Justificativa obrigatório. |
| Itens pendentes | Não presumir recebimento nem zerar silenciosamente. Registrar o motivo de encerramento sem entrada física dos itens não confirmados. |
| Consistência e permissões | Impedir duplo lançamento; preservar histórico e edição de recebimentos confirmados restrita ao gerente, sempre justificada. |

A ação de confirmação de cada linha é diferente do encerramento da compra: a primeira movimenta somente o insumo efetivamente aceito; a segunda verifica pendências e documenta eventuais encerramentos incompletos.
