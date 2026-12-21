# Compras / Fornecedores

_RistoApp • Documentação funcional final • Etapa 01 de 04 • 25/11/2026_

<!-- Página 1 · cabeçalho: Compras / Fornecedores / RistoApp • Documentação funcional final • Etapa 01 de 04 • 25/11/2026 · rodapé: RistoApp | Compras | Fornecedores | Especificação final 1 -->

Objetivo: manter fornecedores, vendedores e insumos vinculados em um único cadastro, de modo que compras recorrentes e avulsas encontrem contatos corretos e produtos aptos para pedido. O cadastro por si só não altera estoque nem custos.

## 1. Organização do módulo e escopo

| Etapa | Finalidade |
| --- | --- |
| 01 Fornecedores | Cadastro de fornecedores, vendedores, WhatsApp e produtos fornecidos. Escopo deste documento. |
| 02 Compras recorrentes | Definir rotinas, periodicidade, listas e responsáveis. |
| 03 Compras avulsas | Criar pedidos fora das rotinas. |
| 04 Visão Geral | Acompanhar pedidos, recebimentos, histórico e sugestões de estoque baixo. |

O relacionamento é fornecedor → vendedores → insumos vinculados. Todo fornecedor salvo deve possuir ao menos um insumo. Um fornecedor pode oferecer muitos insumos; o mesmo insumo pode ser oferecido por vários fornecedores. Um fornecedor pode ter mais de um vendedor.

## 2. Tela 01 — Listagem de fornecedores

Acesso: Compras › Fornecedores. A página segue o RistoApp: botão Voltar acima do título, ação + Cadastrar fornecedor no bloco de ações superior, busca e filtros agrupados e, logo abaixo, uma tabela com um fornecedor por linha. Os controles e a tabela seguem uma sequência vertical, sem blocos funcionais lado a lado.

| Elemento | Comportamento e informação |
| --- | --- |
| Busca e filtros | Buscar nome do fornecedor ou vendedor; filtrar Ativos/Inativos. Todos os fornecedores cadastrados possuem insumos vinculados. |
| Colunas da tabela | Nome, situação, vendedor principal, WhatsApp, insumos vinculados, insumos abaixo dos limites e ação + Criar compra avulsa. |
| Ações | Cadastrar fornecedor, abrir detalhes/edição, WhatsApp e + Criar compra avulsa na linha do fornecedor, com contato válido. |
| Ordenação | Nome A-Z por padrão; oferecer ordenação por atualização e quantidade de insumos. |
| Estados | Sem cadastros: convite para cadastrar. Busca sem resultado: limpar filtros. Falha: aviso e tentar novamente. |

A listagem apresenta o vendedor principal; os demais contatos ficam acessíveis na página de detalhes. Não mostrar dados fiscais ou telefone inventado quando um campo estiver vazio.

## 3. Tela 02 — Cadastrar fornecedor

Acesso pelo botão + Cadastrar fornecedor. Formulário em blocos claros, organizados de cima para baixo: Dados do fornecedor, Vendedores e Insumos fornecidos. Botões Salvar e Cancelar ficam nas posições usuais do RistoApp; Salvar deve informar falhas antes de gravar. O novo fornecedor é criado como Ativo, sem exibir o campo Situação no cadastro.

| Campo | Regra funcional |
| --- | --- |
| Nome do fornecedor \* | Obrigatório; 2–120 caracteres; eliminar espaços nas pontas; avisar sobre possíveis nomes duplicados. |

<!-- Página 2 · rodapé: RistoApp | Compras | Fornecedores | Especificação final 2 -->

| Campo | Regra funcional |
| --- | --- |
| Descrição / observações | Opcional; texto de contexto operacional para a equipe, sem obrigação de preenchimento. |
| Identificação fiscal | CNPJ/razão social podem integrar cadastro ampliado; não são necessários para vincular insumos nesta primeira proposta. |
| Vendedores | Na própria página, exibir dois campos, um abaixo do outro: Nome do vendedor e Telefone. Ao clicar em + Adicionar vendedor, inserir o contato na lista logo abaixo, com botão Excluir em cada registro. |
| Insumos fornecidos \* | Pesquisar insumos existentes e clicar em Adicionar em cada resultado desejado. Exigir ao menos um vínculo antes de salvar. |

## 4. Contatos e WhatsApp

| Regra | Descrição |
| --- | --- |
| Contato principal | Ao cadastrar múltiplos vendedores, selecionar um como principal; o primeiro contato pode vir marcado inicialmente. |
| Cadastro de vendedor | Preencher Nome do vendedor e Telefone diretamente na tela; clicar em + Adicionar vendedor para exibi-lo abaixo dos campos. Cada vendedor listado possui Excluir; a edição pode preencher novamente os campos do contato selecionado. |
| Telefone | Campo único para digitar o telefone completo, com +55 preenchido por padrão e máscara que se adapta ao país e ao DDD informado. Não há seletor ou campo separado para país ou DDD. Remover a máscara para gravação e validar o formato. |
| Envio do pedido | Nas futuras telas, Fazer Pedido abre diretamente a conversa do WhatsApp com o vendedor escolhido, sem mensagem preenchida. |
| Contato inválido | Não abrir pedido sem destino válido; indicar qual contato precisa ser corrigido. |
| Mudança de contato | Atualiza futuras compras. Pedidos já criados mantêm referência ao contato usado à época. |

O módulo Fornecedores prepara os destinatários. O contato no WhatsApp abre sem rascunho automático; a comunicação é feita pela pessoa nas etapas Compras recorrentes e avulsas.

## 5. Seleção e vínculo dos insumos

A interface de cadastro organiza todos os elementos de cima para baixo: primeiro a barra de pesquisa de insumos, depois os resultados correspondentes e, abaixo deles, a lista de insumos vinculados. Cada insumo é adicionado individualmente. Não existem lista recomendada, filtros de seleção nem botão Adicionar todos. Manter identidade RistoApp, espaçamento consistente e botões discretos.

| Controle | Comportamento |
| --- | --- |
| Barra de pesquisa | Localizar insumos existentes por nome ou código. Sem texto pesquisado, não exibir uma lista sugerida. |
| Resultados da busca | Exibir apenas correspondências à pesquisa, identificando nome, unidade-base e categoria do Estoque. |
| Adicionar | Ao clicar no insumo encontrado, vinculá-lo individualmente ao fornecedor. Não há Adicionar todos. |
| Lista vinculada | Mostrar nome, código, categoria e unidade; permitir buscar e desvincular antes de salvar. |
| Resultado duplicado | Marcar “Adicionado” e impedir o mesmo vínculo duas vezes no mesmo fornecedor. |
| Vínculo obrigatório | Não permitir salvar fornecedor sem insumos; ao tentar retirar o último vínculo, sinalizar a exigência. |

Exemplo: “Arroz carbonizado (kg)” pode estar vinculado simultaneamente a “Queijo Todo Dia” e “Distribuidora de Carne”. O Estoque continua com um único cadastro do insumo; são dois vínculos de fornecimento, não dois estoques.

<!-- Página 3 · rodapé: RistoApp | Compras | Fornecedores | Especificação final 3 -->

## 6. Tela 03 — Detalhes e edição

Ao selecionar um fornecedor, abrir a página com nome como título, ação Voltar, Salvar alterações e controle Situação: Ativo/Inativo, disponível somente na edição. Exibir os mesmos três blocos do cadastro preenchidos com dados atuais, sempre em sequência vertical: Dados do fornecedor, campos de Nome e Telefone do vendedor, vendedores inseridos abaixo com Excluir, pesquisa e resultados de insumos, seguidos dos insumos vinculados. Alterações só são persistidas em Salvar.

| Ação | Regras |
| --- | --- |
| Editar dados e vendedores | Alterar nome, descrição, contatos e vendedor principal; manter ao menos um principal se existirem contatos. |
| Alterar situação | Na edição, permitir alternar entre Ativo e Inativo. Fornecedor inativo não fica disponível para novas seleções. |
| Incluir / retirar insumos | Atualizar vínculos individualmente, mantendo pelo menos um insumo vinculado; não editar item, estoque físico nem custos históricos. |
| Desativar fornecedor | Ocultar de novas escolhas, mas manter consultas e relacionamentos históricos. Preferível à exclusão física. |
| Reativar fornecedor | Permitir retorno ao catálogo sem recriar vínculos históricos, verificando validade dos contatos. |
| Sair sem salvar | Avisar sobre mudanças não gravadas e permitir continuar editando ou descartar o rascunho. |

## 7. Consistência e integração com os demais módulos

| Objeto / integração | Regra de referência |
| --- | --- |
| Fornecedor | Registro único com identificador estável, nome, descrição, situação e datas de criação/atualização. |
| Vendedor | Pertence a um fornecedor; guarda nome, WhatsApp, principal, situação e identificador. |
| Vínculo fornecedor × insumo | Associação muitos-para-muitos com unicidade por par; não duplica o registro de Estoque. |
| Lista de compra | Permite selecionar vendedor disponível do fornecedor; registra a versão do contato utilizada no envio. |
| Recebimento e financeiro | A entrada aceita por insumo atualiza saldo e custo médio. A nota fiscal é conferida e guardada fisicamente. |
| Auditoria | Registrar criação, edição, troca de vendedor principal, vínculos e inativação com autor, data e diferenças. |

## 8. Permissões e histórico

A operação já definiu que gerentes e estoquistas podem realizar compras. Como regra de interface proposta para esta etapa, ambos podem consultar fornecedores e iniciar cadastros/edições; desativação e reativação ficam reservadas ao gerente até validação final do controle de acesso.

O log deve armazenar o fornecedor afetado, ação, usuário, horário e campos antes/depois. Alterações em contatos ou vínculos não apagam pedidos antigos; a própria compra mantém seus dados de referência para auditoria.

<!-- Página 4 · rodapé: RistoApp | Compras | Fornecedores | Especificação final 4 -->

## 9. Exceções e comportamentos de segurança

| Situação | Tratamento esperado |
| --- | --- |
| Nome repetido | Avisar sobre fornecedor possivelmente duplicado; permitir inspeção do cadastro existente. |
| Telefone inválido ou ausente | Validar e sinalizar o contato; bloquear abertura do WhatsApp até existir destinatário válido. |
| Nenhum resultado na busca | Mostrar mensagem clara e opção de limpar a pesquisa, sem lista recomendada. |
| Fornecedor sem insumos | Bloquear salvamento ou retirada do último vínculo; destacar o campo obrigatório. |
| Insumo removido ou inativo | Não disponibilizar para novos vínculos; preservar a referência em pedidos históricos. |
| Fornecedor usado em pedidos | Não executar exclusão física que rompa histórico; oferecer inativação. |
| Erro de salvamento / concorrência | Manter alterações locais para nova tentativa; não sobrescrever edição concorrente silenciosamente. |
| Falha ao carregar insumos | Manter campos do fornecedor editáveis e sinalizar que vínculos estão indisponíveis. |

## 10. Critérios de aceite do protótipo funcional

- A listagem é uma tabela com um fornecedor por linha, busca acima e colunas de contato principal, situação, quantidade de insumos e acesso à edição.
- O cadastro não exibe Ativo/Inativo; esse controle aparece somente na edição do fornecedor.
- O vendedor é incluído por dois campos verticais, Nome e Telefone, e pelo botão Adicionar; aparece na lista abaixo com Excluir. O telefone é um campo único, com +55 por padrão e máscara adaptável a país, DDD e número.
- Um fornecedor pode conter vários vendedores; existe identificação inequívoca do contato principal e do WhatsApp.
- O mesmo insumo pode ser associado a vários fornecedores sem duplicação de estoque.
- A pesquisa exibe somente resultados correspondentes; cada insumo é adicionado separadamente e o fornecedor não pode ficar sem vínculos.
- O WhatsApp abre apenas o contato selecionado, sem mensagem ou pedido pré-preenchido.
- Edições, desativações e alterações de contato geram histórico sem apagar pedidos anteriores.
- Todas as funcionalidades seguem disposição vertical, inclusive busca de insumos acima dos resultados e lista de vinculados abaixo, com hierarquia, botões e cores RistoApp.

Estado: documentação funcional final da etapa Fornecedores, referência para o design de telas. As demais etapas de Compras serão documentadas separadamente.

<!-- Página 5 · cabeçalho: Compras / Fornecedores / RistoApp • Documentação funcional final • Etapa 01 de 04 • Revisão operacional · rodapé: RistoApp | Compras | Fornecedores | Especificação funcional 5 -->

## 11. Compra avulsa iniciada por fornecedor

Na tela principal de Fornecedores, manter a listagem em linhas e disponibilizar a ação + Criar compra avulsa em cada fornecedor ativo. O acesso abre o mesmo fluxo de compra avulsa, preservando o padrão RistoApp.

| Campo ou ação | Comportamento obrigatório |
| --- | --- |
| Tabela de fornecedores | Exibir nome, quantidade de insumos vinculados, quantidade abaixo do mínimo/ideal e botão + Criar compra avulsa; calcular os indicadores pelo saldo atual. |
| Nome da lista | Preencher inicialmente “Compra do [nome do fornecedor]”, permitindo editar livremente. |
| Fornecedor fixo | Preselecionar e bloquear o fornecedor em todos os insumos; pesquisar/adicionar apenas insumos vinculados a ele. |
| Vendedores | Disponibilizar a seleção dos vendedores ativos vinculados; o favorito/principal vem marcado, mas pode ser alterado. |
| Demais etapas | Conservar busca, recomendações, quantidades, pop-up de confirmação, salvamento e recebimento da compra avulsa comum. |

## 12. Registro unitário e fechamento protegido

| Evento | Regra de segurança e estoque |
| --- | --- |
| Confirmar registro por insumo | Ao lado dos campos de quantidade recebida e preço unitário, confirmar somente aquela entrega; registrar responsável, data/hora e valores. |
| Fornecedores em dias distintos | Dar entrada no saldo e atualizar o custo médio imediatamente ao aceitar cada insumo; manter os demais itens pendentes, sem esperar todas as entregas. |
| Encerrar com pendências | Abrir modal listando os insumos sem preenchimento/registro. Exigir confirmação expressa e campo de justificativa antes de encerrar. |
| Sem dupla entrada | Insumos não registrados ou recusados nunca geram entrada. Proteger operações já confirmadas contra duplicação e manter histórico auditável. |
