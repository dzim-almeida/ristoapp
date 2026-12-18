# Compras — lista de funcionalidades propostas

_2026-12-17 · Status: **superada pela [V2](./VISAO-FUNCIONALIDADES-V2.md)** (Escopo Final); guardada para a paridade_

Lista objetiva do que os cinco documentos de [`anexos/`](./anexos/) propõem, mais o que o Figma acrescenta. Cada item tem um ID para você marcar (MVP, depois, fora). Siglas de origem: **F** Fornecedores, **A** Compras avulsas, **R** Compras recorrentes, **V** Visão Geral, **P** Análise de Preços; o número é a seção do documento.

Papéis: Gerente = `admin`, Estoquista = `stockist`; cozinheiro sem acesso.

---

## 1. Fornecedores

- **F-01** Listagem com busca (fornecedor ou vendedor), filtro Ativo/Inativo, ordenação (nome, atualização, nº de insumos) e colunas: vendedor principal, WhatsApp, insumos vinculados, insumos abaixo dos limites. (F §2)
- **F-02** Cadastrar fornecedor: nome (2–120, aviso de nome duplicado) e descrição; nasce Ativo. (F §3)
- **F-03** Vários vendedores por fornecedor (nome + telefone), um principal, excluir. (F §3, §4)
- **F-04** Telefone único com +55 padrão e máscara que se adapta a país e DDD. (F §4)
- **F-05** Vincular insumos: busca, adicionar um a um, mínimo de um vínculo; o mesmo insumo em vários fornecedores. (F §5)
- **F-06** Detalhe e edição (dados, vendedores, vínculos), com aviso ao sair sem salvar. (F §6)
- **F-07** Inativar e reativar fornecedor (só gerente), sem exclusão física. (F §6, §8)
- **F-08** Abrir a conversa do WhatsApp do vendedor, sem mensagem pronta. (F §4)
- **F-09** Auditoria de criação, edição, vendedor principal, vínculos e inativação, com antes/depois. (F §7, §8)
- **F-10** Tela "Insumos abaixo do estoque" do fornecedor: cards (abaixo do ideal, crítico, reposição estimada), busca e tabela. (F §2, §11; Figma)
- **F-11** "+ Criar compra avulsa" pelo fornecedor: lista "Compra do [fornecedor]", fornecedor fixo, vendedor principal já escolhido, só insumos desse fornecedor. (F §11, A §13)
- **F-12** Pesquisa de fornecedor no cadastro de insumo. Só existe como frame no Figma, sem texto nos documentos.

## 2. Compras avulsas

- **A-01** Nova lista: busca direta no catálogo (nome ou código) que adiciona o insumo na seção "Insumos selecionados". (A §2)
- **A-02** Tabela de recomendações (saldo abaixo do ideal ou do mínimo) com filtros de categoria, fornecedor e situação, e "Adicionar" individual. Os documentos proíbem "Adicionar todos"; o Figma mostra o botão. (A §2, §3)
- **A-03** Insumos selecionados na mesma tela: quantidade, unidade ou embalagem, fornecedor (por pesquisa), vendedor (do fornecedor), observação, remover. (A §4)
- **A-04** Quantidade sugerida ao adicionar pela recomendação; manual ao adicionar pela busca. (A §5)
- **A-05** Resumo com total de insumos e valor estimado (quantidade × preço de referência). (A §4, §5)
- **A-06** Pop-up "Confirmar lista": revisão, exclusão por linha, paginação, total. (A §6)
- **A-07** Modal "Salvar lista": nome (alerta de nome parecido) e observação geral. (A §6.1)
- **A-08** Tabela de listas salvas (nome, data, autor, nº de insumos, valor, situação) com busca, filtros e menu de ações. (A §8)
- **A-09** Detalhes da lista, só leitura, com "Entrar em contato" (WhatsApp) por insumo. (A §9)
- **A-10** Editar lista (itens, quantidades, unidades, fornecedor, vendedor) com justificativa e log. (A §8, §9)
- **A-11** Recebimento: responsável geral ou por produto; quantidade, unidade e preço reais por insumo; "Confirmar registro" por insumo; aceite parcial ou recusa com justificativa; "Salvar progresso". (A §10, §14)
- **A-12** "Confirmar recebimento" com itens vazios abre modal com a relação e justificativa obrigatória; item não registrado nunca vira entrada. (A §10, §14)
- **A-13** Entrada no estoque e custo médio só no aceite, item a item, em dias diferentes, sem duplo lançamento. (A §11, §14)
- **A-14** Editar recebimento concluído: só gerente, com justificativa e antes/depois. (A §11)

## 3. Compras recorrentes

- **R-01** Listagem de listas-modelo: busca, filtros (frequência, Ativa/Pausada, responsável), ordenação, colunas (insumos, frequência, última compra, próxima data, responsável, situação). (R §2)
- **R-02** Cadastro da lista: nome, descrição e situação inicial (esta só no Figma). (R §3.1)
- **R-03** Programação de lembretes: frequência diária, semanal, mensal ou personalizada, horário, destinatário, dias; próxima data sugerida. (R §3.2)
- **R-04** Notificação dos lembretes no RistoApp e por WhatsApp, com nova tentativa em caso de falha. (R §3.2, §9)
- **R-05** Insumos da lista: busca, unidade de compra, fornecedor, vendedor, observação padrão; sem quantidade fixa e sem duplicar. (R §3.3)
- **R-06** Editar lista, pausar e reativar; histórico preservado. (R §4)
- **R-07** Detalhes da lista: informações, insumos vinculados e histórico de pedidos (código, data, valores, situação). (R §5)
- **R-08** Fazer pedido: data, responsável, estratégia (Abastecer, Esvaziar, Ideal, Personalizado), tabela paginada de 5, filtros de estoque e preenchimento, insumo extra só no pedido, resumo com total. (R §6, §11)
- **R-09** Confirmar pedido: gera código e entra como "Aguardando registro". (R §6.4)
- **R-10** Registrar compra: quantidade comprada, preço unitário pago, resultado por item (pendente, integral, parcial, não comprado); passa a "Aguardando recebimento" sem mexer no estoque. (R §7)
- **R-11** Recebimento e conferência por insumo, igual ao da avulsa (A-11 a A-13). (R §8)
- **R-12** Cancelar pedido com justificativa e trilha. (R §9)
- **R-13** Corrigir pedido confirmado com autorização, justificativa e antes/depois. (R §6.4, §9)

## 4. Visão Geral

- **V-01** Quatro indicadores clicáveis: compras no mês, pedidos pendentes, aguardando recebimento, valor comprado no mês. (V §2)
- **V-02** Aba "Todos os pedidos": avulsos e recorrentes, estados Aguardando registro, Aguardando recebimento, Recebida e Cancelada; ações Detalhes, Registrar, Receber. (V §3, §6)
- **V-03** Aba "Compras recorrentes": só as listas, com Ver, Editar, Fazer pedido e Pausar. (V §3, §6)
- **V-04** Aba "Compras avulsas": só as listas, com Ver e Editar. (V §3, §6)
- **V-05** Busca, filtros, ordenação, contadores e paginação próprios de cada aba. (V §4, §5)
- **V-06** Seção de recomendações de reposição com "Criar compra avulsa". (V §7)
- **V-07** Botões "Fornecedores" e "+ Nova Compra" (Avulsa ou Recorrente). (V §1)
- **V-08** Previsão de recebimento ("Não informada" quando ausente; atraso só com prazo válido). (V §12)
- **V-09** Recebimento parcial visível com progresso; a compra continua "Aguardando recebimento". (V §12, §15)

## 5. Análise de preços da compra

- **P-01** Página da compra: identificação, responsáveis e resumo financeiro (estimado, pago, recebido, diferença) com barra comparativa. (P §3)
- **P-02** Um card expansível por insumo: recolhido (nome, SKU, categoria, quantidades, subtotal) e expandido (estoque, preços, quantidades, rastreabilidade). (P §5)
- **P-03** Cálculos: diferença por unidade, percentual informativo, impacto do preço em R$ e efeito de quantidade separado. (P §4)
- **P-04** Busca por nome ou SKU e ordenação (nome, maior aumento, maior redução, impacto). (P §6)
- **P-05** Acesso pelo histórico da lista ou por "Ver detalhes" em Todos os pedidos. (P §2)
- **P-06** Tratamentos: preço ausente ("Não informado", nunca R$ 0,00), unidades diferentes, compra cancelada, histórico vazio. (P §10)

## 6. Transversais

- **T-01** Permissões: gerente e estoquista compram e recebem; edição de recebimento concluído só do gerente. (A §11, V §11)
- **T-02** Histórico imutável do pedido e vínculos preservados quando fornecedor, vendedor ou lista mudam depois. (V §11, R §4)
- **T-03** Nota fiscal só conferida e guardada fisicamente, sem cadastro no sistema. (A §11, V §11)
- **T-04** Falha de carga ou gravação: mostrar o estado real, "Tentar novamente", sem sucesso falso. (V §12, P §10)
- **T-05** Design System do RistoApp, estado nunca só por cor, alvos de toque de 44 px. (R §10)

---

## 7. O que já existe hoje

- Placeholder `/compras` ("em desenvolvimento"). Sem backend de compras, sem fornecedor.
- Entrada de estoque (`purchase`) em Movimentações: por unidade ou embalagem, custo médio móvel, `last_purchase_cost` e data do fato. Não guarda fornecedor.
- Limites do insumo: só **mínimo e máximo**. Níveis: Sem estoque, Crítico, Baixo, Ideal, Excesso, Limites pendentes.
- Semi-preparado não recebe entrada por compra.
- Máscara e validação de telefone, só brasileiro.
- Sem agendador, sem provedor de WhatsApp. Abrir link `wa.me` não precisa de nada novo.
- Fonte: `docs/inventory/SUMMARY.md`, `docs/transactions/SUMMARY.md`, `valuation.py`, `shared/utils/phone.ts`.

## 8. Questões em aberto

Cada uma com a minha recomendação; nada é resolvido aqui.

- **Q-01 "Estoque ideal".** O sistema só tem mínimo e máximo; os documentos e o Figma usam mínimo, **ideal** e máximo. Recomendo não criar o campo no MVP: recomendar até o máximo quando o saldo estiver abaixo do mínimo.
- **Q-02 Nomes das situações.** Documentos: Crítico, Abaixo do ideal, Ideal, Excesso. Sistema: Sem estoque, Crítico, Baixo, Ideal, Excesso. Recomendo os do sistema.
- **Q-03 Origem da entrada.** `StockOrigin` não tem "compras"; criar é alterar o `inventory` (spec própria, decisão sua). Recomendo criar.
- **Q-04 Lembretes e WhatsApp automático (R-03, R-04).** Exigem agendador e provedor novos. Recomendo deixar fora do MVP e manter só o link `wa.me` (F-08, A-09).
- **Q-05 Telefone internacional (F-04).** Recomendo só telefone brasileiro, como no resto do sistema.
- **Q-06 Onde nasce o preço pago na avulsa.** A avulsa não tem a etapa "Registrar compra" da recorrente, mas a análise de preços pressupõe o preço pago nas duas. Recomendo decidir junto com o corte da análise (P).
- **Q-07 Lista avulsa vira pedido como?** A aba Avulsas só tem Ver e Editar, mas "Todos os pedidos" inclui pedidos avulsos. Recomendo uma ação "Fazer pedido" na lista avulsa, igual à recorrente.
- **Q-08 Preço de referência.** Há trechos com "último preço" e outros com "último preço e custo médio". Recomendo `last_purchase_cost`, guardado no pedido.
- **Q-09 Estratégia "Esvaziar".** Sugere só até o mínimo, o que contradiz o nome. Recomendo renomear ou cortar.
- **Q-10 "Adicionar todos" (A-02).** Proibido nos documentos, presente no Figma. Recomendo seguir os documentos.

## 9. Telas já desenhadas no Figma

Arquivo RistoApp, página "RistoApp - Board". Conferi visualmente as marcadas com ✔; as demais só pelo nome do frame.

- Nova Lista de Compras Avulsas `1544:1190`; Confirmar Lista de Compra (pop-up) `1572:2390` ✔
- Pedido de Compras do Fornecedor `1748:5504` ✔
- Insumos Abaixo do Estoque do fornecedor `1743:4369` ✔
- Fornecedores `1544:6887`; Cadastrar `1544:6611`; Editar `1544:6335`
- Criar Novo Insumo (Barra de Pesquisa de Fornecedores) `1674:1191`
- Visão Geral: Todos os pedidos `1544:2021` e `1811:3513`; Avulsas `1544:2548`; Recorrentes `1544:2832`
- Nova Compra Recorrente `1580:1190` ✔; Detalhes da Rotina `1544:4566` e `1806:1919`
- Fazer Pedido: Abastecer `1722:2185` ✔, Esvaziar `1726:2680` ✔, Ideal `1726:3165` ✔
- Registro de Compra `1752:1190` e `1808:3292`; pop-ups `1808:3719` e `1962:1642`
- Análise de Preços da Compra `1808:2104` ✔
- Não achei, pelo nome, frame de Recebimento/Conferência por insumo nem de Detalhes da lista avulsa.
