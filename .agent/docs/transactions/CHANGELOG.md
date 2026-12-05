# Transactions — Histórico de alterações

> Entradas anteriores a 2026-10-14: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-04 — Correções da verificação ponta a ponta
**Módulos afetados:** transactions (feature `movements`). Relatório: [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](../stock-count/VERIFICACAO-CONTAGEM-E-ETIQUETA.md)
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

## 2026-11-19 — Transactions 16 tipo `sale_consumption` e origem `sales` no livro-razão
**Módulos afetados:** transactions (código no `inventory`), sales (consumidor futuro)
### Adicionado
- `MovementType.SALE_CONSUMPTION` ("Consumo por venda") e `StockOrigin.SALES`; migração `3c7a91d4e5b2` com os dois `CHECK` novos (`sale_consumption_has_sales_origin`, `sales_origin_types`).
- `SALE_MOVEMENT_NOT_REVERSIBLE` (`409`) no estorno de linha solta de venda.
- `tests/modules/inventory/test_sale_origin_api.py` e `test_sale_origin_checks.py`.
### Alterado
- Reservas e lotes seguem só com `production` (lista própria `_RESERVATION_ORIGINS`); `reserve_stock` recusa referência que não seja de produção.
- O card "Saídas" soma a venda, líquida de estorno; `reversals_count` não conta estorno com origem.
### Decisões
- Ver [Transactions 16](../../specs/transactions/completed/SPEC-16-SALE-TYPE-ORIGIN-TRANSACTIONS.md) D1 a D7.

## 2026-11-13 — Transactions 15 `device_id` no livro-razão e na auditoria
**Módulos afetados:** transactions (código no `inventory`), operational (consumidor)
### Adicionado
- `ledger.append(..., *, device_id=None)` e `audit.record(..., device_id=None)` gravam o id do dispositivo como texto; sem ele, a coluna fica vazia como antes.
- `tests/modules/inventory/test_ledger_device.py`.
### Alterado
- Comentário das colunas `device_id` de `stock_movements` e `inventory_audit_logs` (decisão 30 do `operational`).
### Decisões
- Decisão 15 deste acordo revogada pela decisão 30 do `operational`. O estorno não herda o `device_id` do lançamento original.

## 2026-11-11 — Auditoria de responsividade: forma do custo sem corte
**Módulos afetados:** transactions (frontend, feature `movements`)
### Alterado
- Forma do custo do lançamento usa `wrap` (`BaseSegmentedControl`), então as duas opções aparecem inteiras no celular.

## 2026-11-06 — Transactions 14 Revisão 2 (mensagem da Separação no modal)
**Módulos afetados:** movements (frontend)
### Corrigido
- Saída, Perda e Ajuste "Retirar" acima do guardado de um semi-preparado mostram a mensagem da API ("0,5 kg separados. Devolva ou registre a perda na tela de Separação.") em vez da mensagem da reserva; a Saída sem reserva acima do válido mostra "Só X válido. Y vencido: descarte antes de usar.". Achado na verificação final da parte 3 (V7).

## 2026-11-06 — Transactions 14 Lote nas movimentações (telas)
**Módulos afetados:** movements (frontend), série da produção parte 3
### Adicionado
- Nova Movimentação: campo "Lote" na Saída e no Ajuste "Acrescentar" de insumo semi-preparado, pelo número (`BaseLotCodeInput`) ou pelo QR (`QrScanDialog`); o lote escolhido vira um cartão com situação, validade, modo e guardado. Lote vencido ou esgotado bloqueia a Saída; um lote que vence antes mostra o aviso, sem bloquear.
- "Livre para saída" do semi-preparado (guardado válido sem o separado e o vencido) e a nota de que separado e vencido não saem por aqui.
- `?novo=saida&insumo=…&lote=…` abre a Nova Movimentação preenchida (botão "Registrar Saída" da página do lote); a query sai da URL ao fechar.
- Histórico: "Consumo em OP" para a Saída de ordem e a seção "Lotes" no painel de detalhes, com link para cada lote.
- Erros novos ligados aos campos: `SEPARATED_STOCK_LOCKED`, `EXPIRED_STOCK_ONLY`, `INSUFFICIENT_STORED_STOCK` na quantidade; `LOT_*` no lote.

## 2026-11-05 — Transactions 13 Lote nas movimentações
**Módulos afetados:** inventory (backend), série da produção parte 3
### Adicionado
- `lot_id` opcional na Saída (tira só daquele lote, do guardado válido) e no Ajuste positivo (entra no lote, mesmo vencido ou esgotado) de insumo semi-preparado. Recusas: `404 LOT_NOT_FOUND`, `422 LOT_ITEM_MISMATCH` (outro insumo ou insumo bruto), `409 LOT_EXPIRED`, `409 LOT_DEPLETED`, `409 INSUFFICIENT_STORED_STOCK`; as regras do total (físico, separado, vencido, livre) continuam.
- `MovementOut.lots`: os lotes tocados por linha ("Sem lote" com `lot: null`), com sinal, na lista, no detalhe, na criação e no estorno; duas consultas por página.

## 2026-10-29 — Transactions 12 Movimentações com a produção (telas)
**Módulos afetados:** movements (frontend)
### Adicionado
- Histórico: tipo "Entrada de produção" (selo violeta, filtro `tipo=entrada-producao`), filtro "Origem: Produção" (`origem=producao`), código da OP com link para a ordem acima do motivo, e "Ordem de produção" no painel de detalhes, com o aviso de que linhas de OP não são estornadas.
- Nova Movimentação: "Reservado para produção · Livre" no resumo do insumo; Saída limitada ao livre ("Saldo livre insuficiente: livre 5 kg (45 kg reservados para produção)"); "Tudo" na Saída usa o livre; aviso amarelo quando uma Perda ou um Ajuste deixam o saldo abaixo do reservado.
### Alterado
- `INSUFFICIENT_FREE_STOCK` vai para o campo quantidade e recarrega o insumo; `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` aparece no diálogo de estorno, que desabilita a confirmação e recarrega a lista.

## 2026-10-29 — Transactions 11 Lançamentos de produção no livro-razão
**Módulos afetados:** inventory (backend)
### Adicionado
- Tipo `production_output` (Entrada de produção) e as colunas `origin`, `reference_id` e `reference_code` no `stock_movements` (migração `b5841d7828da`), com os `CHECK` `origin_valid`, `origin_with_reference` e `output_has_origin` e o índice parcial por referência; o `downgrade` recusa apagar histórico de produção.
- Contrato público `post_production_completion` (uma Saída por reserva pelo custo médio do momento e a Entrada de produção do semi-preparado pelo custo real, com a média móvel) e `post_production_loss` (uma Perda por reserva), ambos consumindo as reservas do documento; `PostedLine`, `ProductionPosting` e `InsufficientStockError` (falta física, com todas as faltas).
- `MovementOut` com `origin` e `reference`; filtro `origin=production` e busca pelo código da OP em `GET /movements`.
### Alterado
- Estorno de lançamento de OP → `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` (depois da senha); `is_reversible = false` nessas linhas.
- Entrada de produção fora dos cards e fora da "última compra".

## 2026-10-14 — Verificação no navegador da embalagem e da remodelação (Transactions 08 a 10, UI-07)
**Módulos afetados:** movements, inventory (backend), components
### Verificado
- Ambiente: opção B da skill `verify` (stack no compose; frontend recriado com o código atual), commit `b95d9b4`. Conta de admin da empresa A da verificação anterior; senha não registrada; embalagem "Caixa 12 kg" (12 kg) criada pela API no Filé mignon; dados mantidos no banco local.

| # | Fluxo | Resultado |
|---|-------|-----------|
| 1 | Página `/movimentacoes` a 1.280 px | ✅ quatro cards numa linha (x = 288, 532, 776, 1.020; 228 px), sem título do histórico e sem card de ajuda; cartão com `aria-label` |
| 2 | Abrir "Nova Movimentação" | ✅ painel de 500 px, foco no painel, nenhuma dica aberta |
| 3 | Entrada no Filé (50 kg) por "Caixa 12 kg", "+1" duas vezes, R$ 1.080,00 a caixa | ✅ seletor com "Caixa 12 kg (12 kg)"; equivalência; "Unidade selecionada: Caixa 12 kg"; prévia "+2 Caixa 12 kg (24 kg) · Novo saldo: 74 kg"; "Equivale a R$ 90,00 / kg"; total R$ 2.160,00; `201`; aviso "Entrada de 2 Caixa 12 kg de Filé mignon registrada."; linha "+2 Caixa 12 kg · R$ 1.080,00 / Caixa 12 kg"; card de entradas R$ 2.160,00 |
| 4 | Estorno dessa Entrada | ✅ diálogo "passa de 74 kg para 50 kg" (pelo `stock_quantity`); estorno registrado; linha "-2 Caixa 12 kg"; original "Estornado"; cards líquidos (entradas R$ 0,00, 1 estorno) |
| 5 | Saída de 1 kg pelo atalho "-1" | ✅ só unidades no seletor; atalhos "-1 -5 -10 Tudo Zerar"; prévia vermelha "Saída calculada: -1 kg · Novo saldo: 49 kg"; "Baixa pelo custo médio"; aviso "Saída de 1 kg de Filé mignon registrada." |

- Estado final do Filé pela API: 49 kg, custo médio R$ 92,4042, última compra R$ 100,00 (a da caixa saiu com o estorno), embalagem com `in_use`.
- Console e rede: os 404 da primeira tentativa com o Vite no host (aprendizado em `_shared/learn`) e o 401 esperado do refresh na tela de login; backend sem 4xx ou 5xx inesperado.

## 2026-10-14 — Transactions 10: remodelação das telas no padrão do Figma
**Módulos afetados:** movements, components (`BaseStatCard`)
### Alterado
- Página: cards com os tons do Figma (Entrada verde) e quatro numa linha a 1.280 px; sem o título do histórico e sem o card "Como realizar um estorno?" (removido).
- Modal: cartões de tipo compactos; quadro do saldo com selo branco; prévia em quadro verde ou vermelho; "Unidade selecionada" ao lado da quantidade; quadro de valor com selo "R$" e legenda; "Responsável" antes de "Observações"; aviso amarelo; sem os títulos repetidos.
### Adicionado
- Atalhos que somam à quantidade ("+1 +5 +10 +25 Zerar"; nas baixas "-1 -5 -10 Tudo Zerar"), como etiquetas de 24 px.
### Verificado
- Suíte do frontend (1.032), `vue-tsc` e lint verdes; Storybook conferido contra o Figma pelo Figma MCP (posições e alturas na revisão 1 da spec); axe sem violações em 5 stories.
### Não verificado
- Fluxo com a API no navegador (skill `verify`): na verificação final da etapa.
### Achado
- `BaseCombobox` (UI-06): `aria-activedescendant` aponta para uma sugestão que saiu da tela depois de escolher o insumo (axe `aria-valid-attr-value`). Fora do escopo; anotado no `SUMMARY.md`.

## 2026-10-14 — Transactions 09: embalagem na Entrada do modal
**Módulos afetados:** movements, components (`BaseDrawer`)
### Adicionado
- Seletor "Tipo de embalagem / unidade" na Entrada: unidades da grandeza (a do estoque marcada "• Padrão do estoque") e embalagens ativas ("Caixa 12 kg (12 kg)"); dica "Sem embalagens ativas. Cadastre no detalhe do insumo.".
- Quadro "Equivalência: 1 Caixa 12 kg = 12 kg no estoque"; "Quantidade de embalagens" (só inteira, quantidade exata no estoque).
- Preço por embalagem ou "Valor total das embalagens", com "Equivale a R$ 90,00 / kg", última compra e aviso de preço por embalagem.
- Erros `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE` e `PACKAGE_QUANTITY_NOT_EXACT` no lugar certo do painel.
### Alterado
- O seletor de unidade saiu da grade com a quantidade (linha própria, como o Figma); quadro do total da Entrada em duas linhas (`317:1142`); modal com 500 px.
- Diálogo de estorno: efeito no saldo pelo `stock_quantity` da API.
### Corrigido
- Mensagem de embalagem inativa que sumia ao desmarcar a embalagem (achado da revisão).
### Verificado
- Suíte do frontend (1.013), `vue-tsc` e lint verdes. Modal conferido no Storybook contra o frame `Entrada de Estoque` pelo Figma MCP (equivalência, total e largura do alternador). Fluxo com a API no navegador: na verificação final da etapa.

