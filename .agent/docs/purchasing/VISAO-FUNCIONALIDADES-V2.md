# Compras — escopo final: lista de funcionalidades (V2)

_2026-12-18 · Status: todo o documento é o MVP (decisão do usuário); acordo em discussão_

Remodela a [V1](./VISAO-FUNCIONALIDADES.md) pelo [Escopo Final](./anexos/ESCOPO_FINAL_DE_COMPRAS.txt). Tudo que o escopo não cita saiu do MVP. IDs para você marcar. Toda requisição de compra se chama **pedido**.

Já decidido com o usuário: recorrência gera rascunho ao acessar Compras, sem agendador (1A); preço do fornecedor na unidade-base e atualizado por toda entrada com fornecedor (2A); só o admin estorna, com senha (3A); Visão Geral permanece; "Insumos importantes" é estratégico, pela saída do estoque; recorrência nova expira o rascunho antigo não enviado (Q-01); as recomendações das Q-02 a Q-07 valem (§14).

---

## 1. Fornecedores

- **F-01** Cadastro de fornecedor: nome, descrição, Ativo/Inativo (inativar em vez de excluir).
- **F-02** Vendedores do fornecedor (nome e telefone brasileiro), com um vendedor principal.
- **F-03** Insumos do fornecedor, cada um com **preço** (R$ por unidade-base do insumo, mostrado na unidade de exibição).
- **F-04** Registrar ou corrigir o preço de um insumo direto na tela do fornecedor.
- **F-05** Listagem com busca (fornecedor ou vendedor), filtro Ativo/Inativo, vendedor principal e nº de insumos.

## 2. Insumos

- **I-01** Um insumo com vários fornecedores, cada um com preço próprio.
- **I-02** No detalhe do insumo: vincular fornecedor e informar o preço manualmente.
- **I-03** Nova movimentação do tipo Entrada: campo **fornecedor** opcional, listando só os vinculados ao insumo.
- **I-04** Entrada com valor diferente do preço do fornecedor atualiza esse preço (vale para o recebimento de pedido e para a Entrada manual).
- **I-05** Guardar data e origem de cada mudança de preço (proposta minha; base da análise de preços).

## 3. Novo pedido

- **P-01** Pedido com nome, descrição (opcional), "Insumos importantes" e "Insumos do pedido".
- **P-02** **Insumos importantes**: recomendações pela saída do estoque (§8), com inclusão fácil no pedido.
- **P-03** **Insumos do pedido**: busca, adicionar, quantidade, unidade ou embalagem, fornecedor (com o preço dele como referência), subtotal, remover. Uso fácil em celular e computador.
- **P-04** _(Revisto em 2026-12-18: rascunho sem prazo, descartado em vez de cancelado; ver o [acordo](./ACORDO.md), decisão 13.)_ Todo pedido nasce **rascunho**. Expira em 3 dias; cada edição soma mais 3. Expirado não edita nem cancela. Rascunho de recorrência expira também pela próxima ocorrência (R-04), o que vier primeiro.
- **P-05** Confirmar rascunho vira pedido feito, com total estimado.
- **P-06** Cancelar pedido, com motivo. Com item já recebido, só depois de estornar todas as entradas.

## 4. Pedidos recorrentes

- **R-01** Cadastrar recorrência: nome, período e itens, no mesmo padrão do novo pedido.
- **R-02** Ao acessar Compras, o sistema cria o rascunho dos períodos vencidos. Sem tarefa em segundo plano e sem notificação.
- **R-03** O rascunho gerado aceita itens a mais.
- **R-04** Rascunho de recorrência não enviado **expira** quando chega a próxima ocorrência da mesma recorrência; o novo rascunho entra no lugar. "Enviado" = pedido confirmado (P-05).
- **R-05** Se vários períodos venceram sem acesso, só o mais recente gera rascunho; os anteriores não viram rascunho nenhum.
- **R-06** _(Revisto em 2026-12-18: rascunho se descarta; ver a decisão 13 do acordo.)_ Cancelar um rascunho gerado continua possível enquanto ele não expirou. Reabrir não existe: expirado é terminal (Q-06); a ocorrência seguinte ou um novo rascunho cobre o caso.

## 5. Recebimento

- **E-01** Receber itens separadamente: quantidade, unidade ou embalagem e preço pago por insumo; cada aceite gera uma Entrada no estoque.
- **E-02** O pedido só conclui quando todos os insumos foram recebidos (ou tiveram o recebimento cancelado, ver E-04).
- **E-03** Corrigir valor de insumo já recebido: estorno da entrada anterior mais entrada nova, com motivo, e a nova entrada fica referenciada no estorno. Só o admin.
- **E-04** Cancelar o recebimento de um insumo, com motivo.

## 6. Visão Geral

- **V-01** Lista de **todos os pedidos feitos** no sistema, com filtros (status, período, fornecedor), busca e paginação.
- **V-02** Cards de dados de compras. Proposta: pedidos do mês, valor comprado no mês, aguardando recebimento e rascunhos abertos.
- **V-03** Atalhos para Novo pedido, Pedidos recorrentes e Fornecedores.

## 7. Análise de preços

- **A-01** Só aparece com o pedido concluído.
- **A-02** Por insumo: preço de referência no pedido × preço pago, diferença por unidade e impacto em R$ (percentual só informativo).
- **A-03** Resumo do pedido: estimado × pago e diferença.

## 8. Insumos importantes (corrigido em 2026-12-18)

Regra do usuário: **não recomendar insumo só por estar baixo**. Tem que haver saída.

**Por que depende da contagem.** O bruto só é baixado pela validação da contagem (ADR-002 da contagem, itens 1 e 7). Entre duas contagens a saída não aparece no estoque: o saldo só recebe compras. A saída de um insumo é, portanto, o que a contagem baixou. Na primeira versão eu li o consumo direto do livro-razão e dispensei o `stock_count`; isso estava errado.

- **Consumo do ciclo:** quantidade que a contagem validada baixou do insumo (líquida de sobras), dividida pelos dias do ciclo. Contagem estornada não vale. Janela: os últimos ciclos validados do insumo que somem pelo menos 14 dias.
- **Saldo projetado hoje** = saldo atual − consumo diário × dias desde o último corte, nunca abaixo de zero. Sem isso o saldo parado engana.
- **Cobertura** = saldo projetado ÷ consumo diário.
- **Entra** quando há consumo **e** a cobertura é menor que os dias-alvo (7), ou o saldo projetado está abaixo do mínimo.
- **Fica de fora:** insumo baixo sem consumo; insumo nunca contado (sem base); semi-preparado (não recebe compra); inativo.
- **Quantidade sugerida** = consumo diário × dias-alvo − saldo projetado, limitada ao máximo e arredondada para a embalagem.
- **Fornecedor sugerido:** o da última compra do insumo; sem histórico, o vinculado de menor preço.
- **Ordem:** menor cobertura primeiro.
- **Mostra por insumo:** saldo, saldo projetado, consumo diário, cobertura em dias, quantidade sugerida e fornecedor sugerido.
- Janela e dias-alvo fixos no MVP, sem tela de configuração.

## 9. Transversais

- **T-01** Papéis: admin e estoquista pedem e recebem; só o admin estorna; cozinheiro sem acesso.
- **T-02** Histórico do pedido imutável: fornecedor, preço e quantidade ficam como na data.
- **T-03** Erro de carga ou gravação: estado real e "Tentar novamente".

---

## 10. Status de pedido (proposta para debate)

- **Do pedido:** Rascunho, Expirado, Feito, Concluído, Cancelado.
- **"Recebendo"** não é status gravado: é a exibição de um pedido Feito com itens já recebidos. Evita inconsistência.
- **Do item:** Pendente, Recebido, Cancelado.
- **Regras:** Feito vira Concluído quando nenhum item está Pendente. Cancelar o pedido exige nenhuma entrada ativa. Expirado é terminal e tem dois motivos: prazo vencido (`expires_at`, calculado na leitura) ou substituído pela ocorrência seguinte da recorrência (gravado ao gerar o novo rascunho, na mesma transação).

## 11. Paridade com o plano anterior

- **Ficou:** fornecedores e vendedores; vendedor principal; recebimento por insumo; preço pago por insumo; estorno como correção; Visão Geral; análise de preços.
- **Mudou:** lista, compra avulsa e recorrente viram pedido e rascunho; recorrência cria rascunho (não só lembra); preço passa a viver no fornecedor; a análise só aparece com o pedido concluído; recomendação passa a usar saída, não só mínimo e máximo.
- **Saiu:** lembretes e notificações por WhatsApp; etapa "Registrar compra"; contato WhatsApp por insumo; estratégias Abastecer, Esvaziar, Ideal e Personalizado; recebimento com responsável por insumo e "Salvar progresso"; pop-up de confirmar lista e salvar lista; indicadores por aba; edição de lista com log; telefone internacional.
- **Entrou:** preço por fornecedor e fornecedor na Entrada de Movimentações; expiração de rascunho; cancelar recebimento por insumo; estorno com referência cruzada.

## 12. Desempenho e "requirements smells"

**Desempenho da implementação**
- Consumo por ciclo lido numa leitura agregada para todos os insumos candidatos, nunca insumo a insumo.
- Lista de pedidos e cards: paginação e contagem no servidor, em uma consulta agregada.
- Expiração na leitura, com índice em `status` e `expires_at`; sem tarefa agendada.
- Recorrência idempotente: chave única por recorrência e período, para dois acessos simultâneos não criarem dois rascunhos.
- Atualizar o preço do fornecedor na mesma transação da Entrada, com o insumo travado, como o resto do livro-razão.

**Frases do escopo a corrigir**
- "Rascunhos expirados não podem ser cancelados": resolvido, expirado é terminal (Q-06).
- "Caso outro pedido recorrente seja alocado...": resolvido pelo usuário (Q-01), virou R-04 e R-05. "Reabrir" ficou sem regra e fora do MVP.
- "Fácil navegação" e "de forma inteligente": não testáveis. Critério proposto: busca mais adicionar em até 2 toques; §8 define o "inteligente".
- "Preços relacionados por compras ou cadastro manual": três portas para o mesmo preço. Regra proposta: o último valor vence e toda mudança fica no histórico (I-05).
- "Fornecedor não é obrigatório" não diz o que fazer no pedido sem fornecedor. Proposta: preço de referência cai para a última compra do insumo.
- "Concluído só com todos recebidos" não dizia como fechar o item que nunca chega. Proposta: E-04 resolve.

## 13. Dependências em outros módulos

- `stock_count`: leitura pública nova do consumo por insumo e ciclo validado, com as datas de corte. Hoje o `public.py` dele está vazio (ninguém o consome). O `purchasing` passa a depender dele; o `stock_count` não depende do `purchasing`.
- `inventory`: passa a ser dono de fornecedores, vendedores, vínculo e preço; fornecedor opcional na Entrada (migração), origem `purchasing` e duas funções públicas (gravar Entrada e estornar linha de origem `purchasing`). Decidido: opção C do acordo, decisão 7.
- `inventory` (frontend): fornecedores e preço no detalhe do insumo; fornecedor na Nova movimentação.
- Cada uma é spec própria.

## 14. Questões decididas

- **Q-01** Recorrência não enviada, vencida, com nova ocorrência chegando: o antigo expira e o novo entra (R-04). Resposta do usuário.
- **Q-02** Janela do §8: desde a última contagem validada, piso de 14 dias; dias-alvo 7, fixos.
- **Q-03** Item recebido em quantidade menor que a pedida conta como Recebido, com a diferença visível.
- **Q-04** Rascunhos ficam fora da lista padrão da Visão Geral; há um filtro "Rascunhos".
- **Q-05** Fornecedor não precisa de insumo vinculado para ser salvo.
- **Q-06** Expirado é terminal; para continuar, cria-se outro rascunho.
- **Q-07** Item com recebimento cancelado não entra no valor comprado nem na análise de preços.

## 15. Pontos pendentes

- Filtro de MVP: marcar os IDs que entram, os que ficam para depois e os que saem.
- Decidir o nome do menu e dos termos na tela (Compras e Pedidos).
- Lote 2 respondido (2.1A a 2.4A) e fornecedor no `inventory` (C): ver o [acordo](./ACORDO.md).
