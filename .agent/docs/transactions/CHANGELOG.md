# Transactions — Histórico de alterações

> Entradas anteriores a 2026-11-19: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-22 — Transactions 24: ajuste de custo no histórico (frontend)
**Módulos afetados:** transactions (frontend). Usa a Inventory 60. Sem frame no Figma.
### Adicionado
- Tipo `cost_adjustment` no histórico de movimentações: selo "Ajuste de custo" (âmbar) e filtro "Ajuste de custo" (`?tipo=ajuste-custo` → `movement_type=cost_adjustment`), depois de "Estorno".
- Na tabela, a linha do ajuste mostra "—" na quantidade, a diferença do valor com sinal (`-R$ 100,00`, `+R$ 55,00`) e "Novo custo R$ 40,00 / kg". Na gaveta, "Custo médio novo" e "Diferença no estoque", sem "Estornar".
### Verificado
- Vitest do `movements` (27 arquivos), `vue-tsc -p tsconfig.app.json` e lint.

## 2026-12-20 — Nomenclatura: "embalagem" passa a se chamar "fardo"
Troca de terminologia nos textos, nas mensagens da API, nos testes, nas specs e nos docs deste módulo, sem mudança de comportamento. Detalhes no [Inventory](../inventory/CHANGELOG.md).

## 2026-12-19 — Transactions 23: fornecedor opcional na Entrada (frontend)

**Módulos afetados:** transactions (frontend). Sem backend novo (usa a Inventory 53 e 54).
### Adicionado
- Campo "Fornecedor (opcional)" na Entrada da "Nova movimentação", entre a Quantidade e o Custo de aquisição: "Sem fornecedor" e os fornecedores **ativos e vinculados** ao insumo, com o preço por unidade de exibição. Não aparece nas outras três movimentações nem para insumo produzido.
- Aviso discreto sob o custo quando o custo (convertido para a unidade de exibição, por unidade, fardo ou valor total) muda o preço do fornecedor ("O preço de X passa de … para …") ou o define ("Esta entrada define o preço de X: …").
- Estados: carregando, sem fornecedor ativo vinculado (com o link "Vincular no detalhe do insumo") e erro de carga com "Tentar novamente" (não bloqueia a Entrada).
- `supplier_id` no corpo da Entrada só quando há fornecedor; erros `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` e `SUPPLIER_NOT_FOUND` sob o campo, com a escolha limpa e a lista relida.
- Leitura própria da feature `movements` (`entrySupplierSchema` com 3 campos, `movementsService.listItemSuppliers`, `useItemSuppliers`); a cópia da `purchasing` e a da `inventory` não são importadas.
### Verificado
- Vitest inteiro, `vue-tsc -p tsconfig.app.json` e lint (ver o resumo). No navegador e contra a pilha real: não verificado.

## 2026-12-19 — Transactions 22: origem "Compras" em Movimentações (frontend)

**Módulos afetados:** transactions (frontend); purchasing

### Adicionado
- `movementOriginSchema` aceita `purchasing` (antes, a primeira Entrada de compra derrubava a lista por "resposta fora do contrato").
- Filtro "Compras" (`?origem=compras` ↔ `origin=purchasing`); `CP-NNNN` como link para a compra (`compras-compra`, protegido por `router.hasRoute`); no detalhe, o rótulo "Compra" e o texto de não estornável.
- Não verificado: navegador e pilha real.

## 2026-12-18 — Inventory 54: fornecedor na Entrada e estorno de compras

**Módulos afetados:** transactions (backend); inventory; purchasing

### Adicionado
- A Entrada (`POST /movements`) aceita `supplier_id` (fornecedor ativo e vinculado ao insumo) e atualiza o preço dele; `MovementOut.supplier`.
- Origem `purchasing` no livro: o estorno pela rota recusa a linha (`409 PURCHASE_MOVEMENT_NOT_REVERSIBLE`); o estorno de Entrada manual que definiu o preço do fornecedor devolve o preço anterior.
- `stage_reversal`, extraída de `reverse_movement`, e o card "Estornos" contando as de compras por linha.

## 2026-12-07 — Card de perda vira "Perdas/Desperdício" (Nova movimentação)

**Módulos afetados:** transactions (frontend)

### Alterado
- O título do card de Perda da gaveta é "Perdas/Desperdício" (decisão do usuário), com o subtítulo "Validade / Descarte" mantido. As descartadas da contagem entram no livro como perdas (linhas WASTE), e o CMV as soma como perdas.
- A lista, o selo "Perda" e o botão "Registrar perda" não mudaram.

### Divergência em aberto
- O frame "Nova Movimentação (Slide Lateral Light)" (`317:585`) ainda diz "Perda". Atualizar o Figma ou confirmar a decisão.

## 2026-12-07 — Tipo da movimentação em cartões com ícone (Nova Movimentação)

**Módulos afetados:** transactions (frontend)

### Alterado
- O seletor "Tipo de movimentação" da gaveta Nova Movimentação deixou de ser abas de texto e virou quatro cartões em grade 2×2 (`BaseOptionCardGroup`), como no frame "Nova Movimentação (Slide Lateral Light)" do Figma (`317:585`): Entrada (seta para baixo, verde, "Recebimento / Compra"), Saída (seta para cima, "Consumo / Requisição"), Perda (lixeira, "Validade / Descarte") e Ajuste (balança, "Balanço de Auditoria").
- Cada cartão é um rádio com o título e o subtítulo; o selecionado tem a borda na cor do tom. Só aparência: a escolha do tipo, os campos e as regras não mudaram.

### Divergência em aberto
- O card de perda ainda se chama "Perda" no código e no frame. O pedido de "Perdas/Desperdício" não foi aplicado, a aguardar decisão.

## 2026-12-07 — Operational 13: sem Movimentações no aparelho

**Módulos afetados:** transactions (frontend), inventory (frontend)

### Alterado
- O aparelho não tem mais a rota nem a tela "Movimentações" (decisão 159). A perda do cozinheiro sai pela tela Insumos (`features/inventory/device`), com confirmação e PIN no fim (decisão 160).
- `features/movements` perde o que só o aparelho usava: `device/`, `MyMovementsTable`, `MyMovementBadge`, `MyMovementActionsMenu`, `DeclaredLossFields`, `useLossItemSearch`, `useDeclaredLosses` e os helpers de Minhas movimentações em `utils.ts`.
- Ficaram por causa de testes ou sem consumidor, e não foram removidos (fora da spec): `MyMovement` e o fixture `myMovement`, `loss-form.schema.ts`, `my-movement.schema.ts`.

## 2026-12-07 — Transactions 21: Saída, Perda e Ajuste no "Nova movimentação"; sem a aba de perdas
**Módulos afetados:** transactions (feature `movements`), composição (`App.vue`), `shared/composables` (só o host da web saiu); consome Inventory 40 e 39, Stock-Count 30, Inventory 41 e Production 23
### Adicionado
- Gaveta "Nova movimentação" (admin e estoquista) com os quatro tipos: Entrada (com recebimento), Saída e Perda (pela unidade, com motivo) e Ajuste (com sentido "Aumentar" ou "Diminuir"; o preço só no aumento). Corpo por tipo em `toCreateMovementPayload`.
- Recusa `SEMI_LOT_MANUAL_NOT_ALLOWED` com o link "Ver lotes" (`producao-lotes`) (`semiLots` no feedback).
### Removido
- A aba "Perdas declaradas" e o "Minhas movimentações" da web: `DeclaredLoss*` da tela (tabela, cartões, filtros, gaveta, menu, diálogo, cancelamento e host), `MyMovementsView` (com stories e teste), `useMyMovements`, `useDeclaredLossesFilters`, `losses-filters.schema.ts` (e teste), e a rota `/minhas-movimentacoes`. O menu do cozinheiro não tem mais Movimentações.
- Ficou para o aparelho compartilhado (Operational 10): `DeclaredLossFields`, `useLossItemSearch`, `MyMovement*`, `DeviceDeclaredLossHost` e `DeviceDeclaredLossDialog`, e a ponte `useDeclaredLoss`.
### Testes
- `movements`: 28 arquivos e 181 testes verdes. Suíte completa do frontend sem `LabelReadingHost.test.ts`: 335 arquivos e 2502 testes verdes. Lint e `vue-tsc` sem erro.
- Figma conferido em 2026-12-07 (divergências na spec, §17); navegador não verificado. Ajustes desta conferência: a mensagem dos atalhos antigos e o `KIND_CARDS` sem uso (saiu).

## 2026-12-04 — Correções da verificação ponta a ponta
**Módulos afetados:** transactions (feature `movements`). Relatório: [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](../stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md)
### Alterado
- As abas "Movimentações | Perdas declaradas" viram o `BaseSegmentedControl` do Figma; a aba Perdas tem subtítulo próprio (Transactions 20, Revisão 5).
- **F13:** a linha de leitura de etiqueta mostra "Lote {código}" na coluna Motivo, e a lista (`GET /inventory/movements`) segue a data mostrada, desempatada pela ordem do livro. Saldo e custo médio não mudam (Inventory 29, Revisão 4).
- **F18:** o card "Estornos" conta estornos, não linhas: o estorno de uma contagem ou de um lançamento conta uma vez (Transactions 03, Revisão 4).
### Corrigido
- `DeviceDeclaredLossHost` trata o `cancelled` do diálogo (o `vue-tsc` acusava TS2322) e atualiza a lista também ao cancelar uma perda.

## 2026-12-04 — O atalho "Ajustar estoque" sai do resultado da contagem (Stock-Count 20)
**Módulos afetados:** transactions (feature `movements`), `shared/composables`
### Removido
- `StockAdjustmentHost` (e o teste) e a ponte `shared/composables/useStockAdjustment.ts` (e o teste): o resultado da contagem não abre mais a "Nova Movimentação"; o `App.vue` deixa de montar o host. O atalho por URL `?novo=ajuste` segue como a Transactions 20 deixou.

## 2026-12-03 — Limpeza do que a Transactions 20 deixou sem uso
**Módulos afetados:** transactions (feature `movements`)
### Removido
- `MovementTypeCards` (e o teste), `MovementLotField`, `QrScanDialog`, `composables/useItemLots.ts` e `earlierExpiring` (com os casos dele em `utils.test.ts`): eram da Saída manual, que saiu do app.
- O que só eles usavam: `listItemLots`, `getLotByCode` e `getLot` do `movementsService`, `movementLotSchema` e o tipo `MovementLot`.

## 2026-12-03 — Transactions 20 Só Entrada, tipos novos e aba "Perdas declaradas"
**Módulos afetados:** transactions (feature `movements`), composição (`App.vue`), `shared/composables`; consome Inventory 29, 35 e 36 e Stock-Count 27
### Adicionado
- Abas "Movimentações | Perdas declaradas" na mesma página (`?aba=perdas`), cada uma com os filtros dela na URL.
- Aba "Perdas declaradas": faixa explicativa e cartões. O admin vê o valor; o estoquista vê "Insumos com perda". A aba tem filtros por busca, pessoa, causa e período, e a tabela mostra a situação de cada perda na contagem ("Em aberto", "Na contagem · CT-NNNN validada", "Maior que a saída", "Cancelada"). Inclui gaveta de detalhe, menu por papel e `can_edit`, e os estados vazio, sem resultado e erro.
- `DeclaredLossDialog`, que declara e corrige no mesmo diálogo, com o aviso da contagem já validada, e `CancelLossDialog`. Os avisos dizem "Perda declarada: X de Y.", "Perda corrigida: …" e "Perda cancelada.".
- Ponte `shared/composables/useDeclaredLoss.ts` e `DeclaredLossHost`, montado no `App.vue`, para Estoque e Minhas movimentações abrirem o mesmo diálogo.
- Selos e filtros dos tipos da contagem e da etiqueta: "Consumo da contagem", "Saída sem leitura" (`item_kind=semi_prepared`), "Sobra da contagem", "Leitura de etiqueta", "Devolução de etiqueta", "Consumo em produção" e "Descarte". Origem "Contagem", com link para o resultado.
### Alterado
- O painel virou "Nova Entrada", só para compra, com "Recebida em" e "Hora" (padrão agora; no futuro, erro no campo). O aviso cita o corte quando a compra foi recebida antes da última contagem validada do insumo.
- Saída, Perda, Ajuste, Consumo de vendas e Saldo inicial ficam só no histórico, com selo neutro (o Saldo inicial em brand). Os `tipo` antigos da URL caem em "Todos os tipos".
- O período padrão passou a "Este mês". Os cartões seguem o J01, e a data da linha é o `effective_at`.
- `?novo=saida`, `?novo=ajuste` e a ponte de ajuste não abrem o painel: mostram que Saída, Perda e Ajuste saíram.
- O schema do formulário e o corpo do `POST` passaram a ser só da Entrada.
### Corrigido
- As linhas com origem `stock_count` quebravam a lista ("resposta fora do contrato").
### Pendente
- Apagar `MovementTypeCards`, `MovementLotField`, `QrScanDialog` e `useItemLots`, que ficaram sem uso; a remoção foi barrada pela permissão e aguarda o usuário.
- Verificação no navegador (skill `verify`).

## 2026-11-26 — `StockAdjustmentHost` (Stock-Count 14)
**Módulos afetados:** transactions (feature `movements`), stock-count (consumidor), composição (`App.vue`)
### Adicionado
- `components/StockAdjustmentHost.vue`: monta o `MovementDrawer` de sempre com o preset de Ajuste que outra tela pede pela ponte `shared/composables/useStockAdjustment.ts` e responde `created` ou `cancelled` ao fechar; o cozinheiro não abre. O `App.vue` monta o host uma vez. O atalho `?novo=ajuste` continua. Revisão 2 da Transactions 19.

## 2026-11-25 — Transactions 19 Atalho "Ajustar estoque"
**Módulos afetados:** transactions (feature `movements`), stock-count (consumidor na Stock-Count 12)
### Adicionado
- `?novo=ajuste&insumo&sentido=aumento|reducao&quantidade&motivo` abre "Nova Movimentação" em Ajuste, com o insumo, o sentido, a quantidade (na unidade de exibição do insumo) e o motivo preenchidos; nada vai à API sem confirmar. Story `AjustePreenchido`.
- `useMovementPreset` e a função pura `parseMovementPreset`: leem os dois atalhos (`?novo=saida` da Transactions 14 e o novo), recusam em silêncio parâmetro ausente, inválido ou de cozinheiro e limpam a URL, mantendo busca e página.
### Alterado
- O `watch` do atalho de saída saiu da `MovementsView` para o composable; o `preset` do `MovementDrawer` virou a união `MovementPreset`. `novo=saida` passa a exigir `insumo` em UUID.

## 2026-12-15 — Importação de movimentações

- A tela de Movimentações aceita Entrada, Saída e Perda em CSV e Excel, com associação de colunas, prévia e confirmação de linhas selecionadas.
- Relatórios de compras do CMV aceitam títulos de semana e cabeçalhos de compra. Linhas zeradas são ignoradas e, sem unidade informada, a prévia mostra a unidade cadastrada.
- As linhas seguem a ordem do arquivo e as regras de estoque do lançamento manual. A confirmação grava o lote em uma transação e bloqueia o reenvio da mesma linha do mesmo arquivo.
- O aviso "N movimentações importadas." é lido uma vez e sai do histórico da navegação, então não volta ao recarregar a tela.
- O envio de planilha vira o componente compartilhado `ImportFileUpload`, usado pela importação de insumos e de movimentações.

## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** transactions (frontend), components
### Alterado
- Movimentações: a barra usa o `BaseFilterBar` e o contador saiu dela; o rodapé mostra "Exibindo 1 a 10 de 124 movimentações".

## 2026-11-19 — Transactions 17 Movimentações com "Consumo por venda"
**Módulos afetados:** transactions (frontend, feature `movements`), série do `sales`
### Adicionado
- Tipo `sale_consumption` ("Consumo por venda", selo neutro) e origem `sales` no schema, nos tipos e nos rótulos; a lista não cai mais em "resposta fora do contrato" com uma linha de venda.
- Filtros "Vendas" (origem) e "Consumo por venda" (tipo), guardados na URL como `origem=vendas` e `tipo=consumo-venda`.
- `components/MovementReference.vue`: o código da OP (link) ou do lançamento de vendas (link só para o admin com a rota `vendas-lancamento` registrada; texto nos outros casos).
- Painel de detalhes: "Lançamento de vendas" e a nota "Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas." (só admin).
- Fixture `SALE_CONSUMPTION` e story `ComVenda` (axe sem violações).
### Alterado
- Tabela e painel usam `MovementReference` no lugar do link da OP duplicado; o comportamento da OP não muda.
### Decisões
- Ver [Transactions 17](../../specs/transactions/completed/SPEC-17-FRONT-SALE-MOVEMENTS-TRANSACTIONS.md) D1 a D5 e a revisão 1.

## 2026-11-19 — Transactions 18 Estorno do lançamento de vendas inteiro
**Módulos afetados:** transactions (código no `inventory`), série do `sales`
### Adicionado
- `reverse_sale_posting` em `services/sales_ledger.py`: uma linha `reversal` por linha de consumo do lançamento (confirmação e resoluções de divergência), com a mesma origem e referência, nos mesmos lotes (inclusive vencido ou esgotado), insumos travados um por vez em ordem de id, insumo inativo aceito, sem `commit`. Já estornado (ou estornado em parte) → `SaleReversalConflictError`, sem gravar; a corrida perdida no índice único dá o mesmo erro.
- `repository.sale_lines_of`; `public.py` e `test_architecture`: `ReversedSaleLine`, `SaleReversal`, `SaleReversalConflictError`, `reverse_sale_posting`.
- Testes: `test_sale_reversal_public.py` (casos 01 a 12), `test_sale_reversal_concurrency.py` (casos 13 a 15, provados falhando sem a trava e sem a defesa do índice) e casos 16 e 17 em `test_valuation.py`.
### Alterado
- `valuation.replay_average(lines, skip=)` aceita um id ou um conjunto: o conjunto sai do replay junto, e a média de todas as linhas de estorno de um insumo é a do replay sem ele (D3).
### Decisões
- D2 (estorno com insumo inativo) aprovado pelo usuário no acordo do `sales` (2026-11-19).

