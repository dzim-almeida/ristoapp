# Acordo — purchasing (Compras)

_Última atualização: 2026-12-18 (decisão 2 corrigida e decisão 22 nova: Compra e Pedido, depois do design da Onda 2) · Status: **fechado** (críticas respondidas; decisões leves confirmadas em bloco pelo usuário)_

## 1. Contexto

### 1.1. Material lido

Os cinco documentos funcionais em [`anexos/`](./anexos/), o [Escopo Final](./anexos/ESCOPO_FINAL_DE_COMPRAS.txt), a [V2](./VISAO-FUNCIONALIDADES-V2.md) (lista de funcionalidades, aprovada inteira como MVP pelo usuário) e as telas de Compras do Figma (arquivo RistoApp, página "RistoApp - Board").

### 1.2. Fatos do sistema que moldaram as decisões

- Compras é só um placeholder no frontend; não há backend (`frontend/src/features/purchasing/README.md`).
- O bruto só é baixado pela validação da contagem; não há Saída, Perda nem Ajuste manual de bruto (ADR-002 da contagem, itens 1 e 7). Entre contagens o saldo só recebe compras.
- A contagem grava uma linha por insumo contado, mesmo com diferença zero (docstring de `inventory/services/count_ledger.py`).
- O livro-razão é só de inserção e guarda referência opaca de origem: `origin`, `reference_id`, `reference_code` (`inventory/database/model.py`).
- Estorno de entrada: só admin, com a própria senha e justificativa (Transactions 04).
- Semi-preparado não recebe entrada por compra (`SEMI_PREPARED_PURCHASE_NOT_ALLOWED`).
- O `inventory` nunca importa outro módulo de negócio, e há precedente de gancho registrado por outro módulo: `register_usage_check` (`inventory/public.py`).
- O `public.py` do `stock_count` está vazio; ninguém o consome.
- O `public.py` do `inventory` não expõe a gravação de Entrada por outro módulo (`stage_movement`) nem o estorno de linha com origem; hoje `reverse_movement` recusa qualquer linha com origem (`inventory/services/movements.py`).
- FK para tabela de outro módulo vai como string, sem importar o model (`rules/backend-architecture.md` §4.4).
- Limites do insumo: só mínimo e máximo (`inventory_items`). Valores em R$ só escondidos do cozinheiro (`can_view_costs`).
- Backend sem agendador; telefone só brasileiro (`shared/utils/phone.ts`).
- Frontend: uma feature não importa outra; precedente de schema próprio para ler API alheia (`useSalesStatus`).

## 2. Decisões

### Escopo e termos
1. O MVP é a V2 inteira, todos os IDs.
2. **(corrigido em 2026-12-18, usuário, depois do design da Onda 2)** Toda requisição de compra é **compra** (código `CP-NNNN`; antes "pedido", `PD-NNNN`). **Pedido** é o grupo de um fornecedor dentro da compra (decisão 22). Módulo `purchasing`; menu "Compras". ~~Toda requisição de compra é pedido.~~ Motivo: com itens de fornecedores diferentes numa mesma compra, "pedido" passa a ser o que se envia a cada fornecedor.
3. Papéis: admin e estoquista pedem e recebem; só o admin estorna (com senha); o estoquista vê valores; o cozinheiro não acessa.

### Arquitetura
4. **(corrigido)** `purchasing` depende de `auth`, `inventory` e `stock_count`, só por `public.py`. Nenhum deles depende do `purchasing`. O `stock_count` ganha uma leitura pública de consumo por ciclo validado. Fornecedor, vendedor e preço moram no `inventory` (decisão 7).
5. Receber grava a Entrada pelo `public.py` do `inventory`, com origem `purchasing` e o código do pedido como referência. O `purchasing` nunca escreve no livro-razão direto. O `inventory` expõe duas funções públicas novas: gravar Entrada e estornar linha de origem `purchasing`. O estorno direto em Movimentações dessa origem continua recusado, para não deixar o recebimento "Ativo" sem Entrada.
6. Entrega em ondas (§5). O design vem depois das specs de backend (skill `series`).
7. **(decidido pelo usuário)** Fornecedor, vendedores, vínculo insumo × fornecedor e preço ficam no módulo `inventory` (opção C). A Entrada valida o vínculo e atualiza o preço na mesma transação, sem gancho. A P-1 deixa de existir. Para uma extração futura em módulo próprio ser barata: tabelas `suppliers`, `supplier_vendors`, `supplier_items` e `supplier_price_history` (sem prefixo `inventory_`); arquivos próprios em `routers/`, `schemas/`, `services/` e `database/`; as tabelas de fornecedor só ligam ao insumo por `item_id`; e o resto do `inventory` usa fornecedor só por funções de um bloco dedicado do `public.py`.

### Dados e regras
8. Fornecedor (no `inventory`): nome, descrição, Ativo/Inativo (nunca excluído); vários vendedores, um principal; telefone brasileiro. Pode existir sem insumo.
9. Preço do insumo por fornecedor, na unidade-base do insumo, exibido na unidade de exibição. Todo preço novo vira histórico (valor, data, origem). Atualiza com o preço unitário de toda entrada com fornecedor e pode ser corrigido à mão no fornecedor e no detalhe do insumo. O último valor vence.
10. Compra (antes "pedido"): código `CP-NNNN` por empresa (decisão 2 corrigida); nome, descrição opcional. **Fornecedor por item.** O item guarda quantidade, unidade, preço de referência e fornecedor como estavam no pedido, e não muda depois.
11. Fornecedor sugerido do item: o da última compra do insumo; sem histórico, o vinculado de menor preço. Preço de referência: o do fornecedor; sem fornecedor, a última compra do insumo.
12. Status do pedido: Rascunho, Expirado (só pela recorrência, decisão 13), Feito, Concluído, Cancelado. Do item: Pendente, Recebido, Cancelado. "Recebendo" é só exibição de um Feito com itens recebidos.
13. **(corrigido em 2026-12-18, Q3′ A das specs da Onda 2)** Rascunho **não tem prazo**: fica salvo até virar pedido ("Feito") ou ser **descartado** (apagado, sem rastro; não se cancela). "Expirado" só existe pela recorrência (decisão 14, R-04): o rascunho não enviado substituído pela ocorrência seguinte; é terminal, não edita nem cancela. ~~Rascunho expira em 3 dias; cada edição soma 3; expiração por prazo calculada na leitura.~~ Motivo: o usuário achou ruim o rascunho com prazo (perde trabalho sem ganho).
14. Recorrência gera o rascunho ao acessar Compras, sem agendador nem notificação. Só o período mais recente gera. O rascunho não enviado da mesma recorrência expira quando o novo entra, na mesma transação. Chave única por recorrência e período evita rascunho duplo.
15. Recebimento por item: quantidade, unidade ou embalagem e preço pago; cada aceite grava uma Entrada. Quantidade menor que a pedida conta como Recebido, com a diferença visível. O pedido conclui quando nenhum item está Pendente.
16. Cancelar o recebimento de um item exige motivo; o item sai do valor comprado e da análise de preços.
17. Corrigir valor de item recebido: estorno da entrada, mais entrada nova, com motivo; só admin. O vínculo estorno ↔ entrada nova fica na tabela de recebimento do `purchasing`, sem alterar o livro-razão.
18. Cancelar pedido exige motivo; com entrada ativa, só depois de estornar todas.
19. **Insumos importantes:** pelo consumo do ciclo validado da contagem, com saldo projetado, cobertura em dias, janela de pelo menos 14 dias e dias-alvo 7, fixos. Fora: sem consumo, nunca contado, semi-preparado, inativo. Detalhe em [V2 §8](./VISAO-FUNCIONALIDADES-V2.md).
20. Visão Geral: lista paginada dos pedidos feitos, com filtros, e cards (pedidos do mês, valor comprado, aguardando recebimento, rascunhos). Rascunhos só pelo filtro "Rascunhos".
22. **(nova, 2026-12-18, usuário)** **Compra e Pedido.** A **Compra** reúne os itens, com fornecedor por item (decisão 10). Dentro dela, cada fornecedor (e "Sem fornecedor") forma um **Pedido**: **derivado** das linhas, sem tabela, sem código e sem status gravado (status calculado: aguardando, parcial, entregue). O recebimento é por **entrega** de um Pedido (tabela própria `purchase_deliveries`: quem, quando, quais itens); o que "não veio" fica pendente para outra entrega; **Concluir compra** (motivo) cancela os pendentes e fecha a compra; **Concluir e Cancelar valem para a compra inteira**. Supera, para a tela, o recebimento item a item da decisão 15 (cada aceite continua gravando uma Entrada por item). Detalhe em [`figma/REVISOES-ONDA-2.md`](./figma/REVISOES-ONDA-2.md).
21. Análise de preços só em compra Concluída: preço de referência × pago por insumo, diferença por unidade e impacto em R$.

## 3. Consequências

- O `inventory` cresce: fornecedores, vendedores, vínculo e preço, fornecedor opcional na Entrada (migração), origem `purchasing` e as duas funções públicas da decisão 5. O `stock_count` ganha uma leitura pública.
- As telas de Fornecedores ficam na feature `purchasing` e leem a API `/inventory/suppliers` com schema próprio. **(corrigido 2026-12-18, usuário)** Até a Onda 3 elas são abertas pelo menu **Estoque** (botão "Fornecedores" na Visão Geral, rotas `/estoque/fornecedores`); `/compras` segue em desenvolvimento e, na Onda 3, o botão e as rotas passam para o módulo Compras (decisão 2 vale para o pedido, não para estas telas na Onda 1).
- Telas de Estoque e Movimentações mudam (fornecedor e preço no detalhe do insumo; fornecedor na Nova movimentação).
- O saldo do bruto é velho entre contagens; por isso "Insumos importantes" usa saldo projetado, não o saldo cru.
- Sem agendador: a recorrência depende de alguém abrir Compras. Rascunho sem prazo (decisão 13, corrigida).

## 4. Endpoints e erros (esboço; as specs fecham)

- `/api/v1/inventory/suppliers` (lista, cadastro, detalhe, status, vendedores) e `/suppliers/{id}/items` (vínculo e preço); fornecedor no corpo da Entrada de `/inventory/movements`.
- `/purchasing/purchases` (lista, criar rascunho, editar, confirmar, descartar, cancelar, **concluir**), `/purchases/recommendations`, `/purchases/{id}/deliveries` (**entrega por Pedido**, com "Não veio"), e `/purchases/{id}/items/{item}/cancel-receipt` e `/correct` (**decisão 22**; antes `/orders`, recebimento item a item).
- `/purchasing/recurrences` (CRUD) e a geração ao acessar.
- `/purchasing/overview/summary` e `/orders/{id}/price-analysis`.
- Erros previstos: `PURCHASE_EXPIRED` (só na Onda 3, recorrência), `PURCHASE_NOT_DRAFT`, `PURCHASE_HAS_RECEIPTS`, `DELIVERY_ITEMS_MISMATCH`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE`, `NO_CONSUMPTION_BASE` (os de pedido viraram `PURCHASE_*` pela decisão 22).
  > **Nota (Purchasing 03 D7, 2026-12-18):** `NO_CONSUMPTION_BASE` não é erro HTTP: vira o estado `consumption_base = "none"` da resposta de `GET /purchases/recommendations`.

## 5. Mapeamento das specs (em ondas, cada uma usável sozinha)

- **Onda 1 — base, quase toda no `inventory`:** fornecedores, vendedores, vínculo e preço; fornecedor na Entrada; origem `purchasing` e as duas funções públicas; telas de Fornecedores, detalhe do insumo e Nova movimentação. O backend do `purchasing` só começa na onda 2.
- **Onda 2 — pedido:** `stock_count` (leitura de consumo); `purchasing` backend de pedido, rascunho, insumos importantes, recebimento e estorno; telas do pedido e do recebimento.
- **Onda 3 — gestão:** recorrência, Visão Geral e Análise de preços, backend e telas.
- Design: uma sessão depois das specs de backend, reaproveitando os frames existentes de Fornecedores, Visão Geral, Fazer Pedido e Análise de Preços.

## 6. Pontos pendentes

- ~~Ok em bloco das decisões leves: 8, 10, 11, 12, 13, 15, 16, 18, 20 e 21.~~ Confirmado pelo usuário em 2026-12-18.
- Conferir na spec do `stock_count` como obter o consumo por ciclo validado de cada insumo, incluindo contagem parcial e ciclo estornado.
- Nomes finais de menu e termos na tela.

## 7. Fora do escopo (registrado)

Lembretes e notificações por WhatsApp; etapa "Registrar compra"; contato WhatsApp por insumo; estratégias Abastecer, Esvaziar, Ideal e Personalizado; recebimento com responsável por insumo e "Salvar progresso"; telefone internacional; reabrir pedido expirado; tela de configuração dos parâmetros de "Insumos importantes".
