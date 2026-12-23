# transactions — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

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
**Módulos afetados:** transactions (feature `movements`). Relatório: [`VERIFICACAO-CONTAGEM-E-ETIQUETA.md`](../../stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md)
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
- Ver [Transactions 17](../../../specs/transactions/completed/SPEC-17-FRONT-SALE-MOVEMENTS-TRANSACTIONS.md) D1 a D5 e a revisão 1.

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
- Ver [Transactions 16](../../../specs/transactions/completed/SPEC-16-SALE-TYPE-ORIGIN-TRANSACTIONS.md) D1 a D7.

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

## 2026-10-14 — Verificação no navegador do fardo e da remodelação (Transactions 08 a 10, UI-07)
**Módulos afetados:** movements, inventory (backend), components
### Verificado
- Ambiente: opção B da skill `verify` (stack no compose; frontend recriado com o código atual), commit `b95d9b4`. Conta de admin da empresa A da verificação anterior; senha não registrada; fardo "Caixa 12 kg" (12 kg) criada pela API no Filé mignon; dados mantidos no banco local.

| # | Fluxo | Resultado |
|---|-------|-----------|
| 1 | Página `/movimentacoes` a 1.280 px | ✅ quatro cards numa linha (x = 288, 532, 776, 1.020; 228 px), sem título do histórico e sem card de ajuda; cartão com `aria-label` |
| 2 | Abrir "Nova Movimentação" | ✅ painel de 500 px, foco no painel, nenhuma dica aberta |
| 3 | Entrada no Filé (50 kg) por "Caixa 12 kg", "+1" duas vezes, R$ 1.080,00 a caixa | ✅ seletor com "Caixa 12 kg (12 kg)"; equivalência; "Unidade selecionada: Caixa 12 kg"; prévia "+2 Caixa 12 kg (24 kg) · Novo saldo: 74 kg"; "Equivale a R$ 90,00 / kg"; total R$ 2.160,00; `201`; aviso "Entrada de 2 Caixa 12 kg de Filé mignon registrada."; linha "+2 Caixa 12 kg · R$ 1.080,00 / Caixa 12 kg"; card de entradas R$ 2.160,00 |
| 4 | Estorno dessa Entrada | ✅ diálogo "passa de 74 kg para 50 kg" (pelo `stock_quantity`); estorno registrado; linha "-2 Caixa 12 kg"; original "Estornado"; cards líquidos (entradas R$ 0,00, 1 estorno) |
| 5 | Saída de 1 kg pelo atalho "-1" | ✅ só unidades no seletor; atalhos "-1 -5 -10 Tudo Zerar"; prévia vermelha "Saída calculada: -1 kg · Novo saldo: 49 kg"; "Baixa pelo custo médio"; aviso "Saída de 1 kg de Filé mignon registrada." |

- Estado final do Filé pela API: 49 kg, custo médio R$ 92,4042, última compra R$ 100,00 (a da caixa saiu com o estorno), fardo com `in_use`.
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

## 2026-10-14 — Transactions 09: fardo na Entrada do modal
**Módulos afetados:** movements, components (`BaseDrawer`)
### Adicionado
- Seletor "Fardo / unidade" na Entrada: unidades da grandeza (a do estoque marcada "• Padrão do estoque") e fardos ativas ("Caixa 12 kg (12 kg)"); dica "Sem fardos ativos. Cadastre no detalhe do insumo.".
- Quadro "Equivalência: 1 Caixa 12 kg = 12 kg no estoque"; "Quantidade de fardos" (só inteira, quantidade exata no estoque).
- Preço por fardo ou "Valor total dos fardos", com "Equivale a R$ 90,00 / kg", última compra e aviso de preço por fardo.
- Erros `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE` e `PACKAGE_QUANTITY_NOT_EXACT` no lugar certo do painel.
### Alterado
- O seletor de unidade saiu da grade com a quantidade (linha própria, como o Figma); quadro do total da Entrada em duas linhas (`317:1142`); modal com 500 px.
- Diálogo de estorno: efeito no saldo pelo `stock_quantity` da API.
### Corrigido
- Mensagem de fardo inativa que sumia ao desmarcar o fardo (achado da revisão).
### Verificado
- Suíte do frontend (1.013), `vue-tsc` e lint verdes. Modal conferido no Storybook contra o frame `Entrada de Estoque` pelo Figma MCP (equivalência, total e largura do alternador). Fluxo com a API no navegador: na verificação final da etapa.

## 2026-10-14 — Transactions 08: Entrada por fardo
**Módulos afetados:** inventory (backend)
### Adicionado
- `POST /movements`: a Entrada aceita `package_id` (fardo ativa do insumo) no lugar de `unit`; quantidade de fardos só inteira; preço por fardo (decisão 41).
- Erros `409 PACKAGE_INACTIVE` (campo `package_id`) e `422 PACKAGE_QUANTITY_NOT_EXACT` (campo `quantity`, fator que daria fração de grama); `404 PACKAGE_NOT_FOUND` também para fardo de outro insumo ou empresa.
- `MovementOut.stock_quantity`: quantidade com sinal na unidade de exibição do insumo (nula nas linhas da troca de unidade base), para o diálogo de estorno calcular o efeito de uma linha por fardo.
- `units.is_exact_in_base`.
### Alterado
- `unit` saiu da base comum dos pedidos: Saída, Perda e Ajuste seguem só por unidade e recusam `package_id`.
### Verificado
- 19 testes novos; suíte do backend com `TEST_DB=local`: 876 passaram. Sem migração (as colunas já existiam).

## 2026-10-13 — Verificação final da série (roteiro §4)
**Módulos afetados:** movements, components (`BaseDateRangePicker`)
### Verificado
- Ambiente: opção B da skill `verify` (stack inteira no compose, frontend com `--build`), migrações no head `04a352bde6ae`. Contas fictícias criadas pela API (admin, estoquista e cozinheiro da empresa A, admin da empresa B); senhas não registradas; contas e dados mantidos no banco local.

| # | Fluxo | Resultado |
|---|-------|-----------|
| V1 | Entrada de 15 kg a R$ 100,00/kg no Filé (45,5 kg a R$ 89,90) | ✅ 60,5 kg; custo médio R$ 92,4041/kg; card de Entradas R$ 1.500,00 |
| V2 | Saída de 10 kg | ✅ 50,5 kg; custo médio inalterado; card de Saídas R$ 924,04 |
| V3 | Saída de 60 kg no Arroz (50 kg); depois "Tudo" | ✅ "Saldo insuficiente: disponível 50 kg" e botão desabilitado; "Tudo" preencheu 50 kg e o saldo ficou 0,000 |
| V4 | Ajuste para acrescentar e para retirar | ✅ preço pré-preenchido com R$ 92,4041; última compra mantida; retirada pelo custo médio; cards sem ajustes |
| V5 | Picanha: Entrada a R$ 899,00/kg, Saída de 10 kg, estorno da Entrada | ✅ aviso "Preço 900% acima…"; depois do estorno 35,5 kg a R$ 89,90/kg, valor R$ 3.191,45, soma do livro R$ 1.185,42; card de Entradas líquido |
| V6 | Estorno com senha errada | ✅ `422`, "Senha incorreta." no campo, senha limpa com foco, justificativa mantida, nada gravado, sessão mantida |
| V7 | Segundo estorno do mesmo lançamento | ✅ original com "Estornado", estorno com "Estorno de MV-33842C3F"; sem "Estornar" nos dois; pela API `409 MOVEMENT_ALREADY_REVERSED` |
| V8 | Estoquista e cozinheiro | ✅ estoquista lança (Perda de 1,5 kg) e não vê "Estornar" (API `403`); cozinheiro sem o menu, "Acesso negado" pela URL e `403` em `GET /movements`, `/summary` e `POST /movements` |
| V9 | Busca "mv-0631"; período personalizado | ✅ só o lançamento `MV-06311650`; 01–12/10 zera lista e cards, 01–13/10 traz as 11 linhas |
| V10 | Admin da empresa B | ✅ 0 movimentações e cards zerados; insumo da A pela URL: "Insumo não encontrado"; API `404` no insumo e no estorno |
| V11 | Visão Geral, detalhe e cadastro | ✅ legenda "Custo médio", "Última compra" no detalhe, seção "Limites de estoque", cadastro sem método de valoração; cozinheiro só com o saldo |

- Console e rede: `422` esperado (V6) e um `POST /auth/refresh → 401` na tela de login sem sessão (restauração da sessão, Spec 12). Nenhum `5xx` no backend.
- Axe nas 17 stories novas (UI-06 e Transactions 05 a 07): uma violação de contraste, corrigida (abaixo); depois, nenhuma.
- Painel do navegador oculto durante a verificação: tamanho emulado de 1280×800 e animações desligadas na aba (aprendizado em `_shared/learn`).
### Corrigido
- `BaseDateRangePicker`: rótulo do calendário para leitor de tela em pt-BR ("Calendário do período, outubro de 2026"); a Reka dizia "Event Date". Teste novo.
- Contraste: `text-muted` sobre `bg-surface-subtle` (4,34:1) passou a `text-body` na legenda "Baixa pelo custo médio", no quadro do insumo e no resumo do diálogo de estorno.
### Não verificado
- Navegação só pelo teclado nas stories da UI-06 (painel do navegador oculto); os testes de componente cobrem setas e Enter no combobox e Esc no painel.
### Observação
- O custo unitário exibido sai do valor total arredondado (Transactions 02 §6.3): uma Perda de 1,5 kg a R$ 92,4042/kg aparece como "R$ 92,4067 / kg". Comportamento da spec; anotado para a revisão do time.

## 2026-10-13 — Transactions 07 Diálogo "Estornar lançamento"
**Módulos afetados:** movements (frontend)
### Adicionado
- `ReversalDialog` (`BaseDialog` `md`): resumo do original, efeito no saldo atual ("O saldo de Filé mignon passa de 35,5 kg para 45,5 kg." ou o aviso de saldo insuficiente, que bloqueia o confirmar), justificativa com contador (10 a 500), "Sua senha", aviso de que o original fica no histórico e "Confirmar estorno".
- "Estornar" no menu da linha e no rodapé do painel de detalhes, só para admin e em lançamento estornável; abrir pelo painel fecha o painel antes.
- `useReverseMovement` (sem a senha no cache da mutação) e `toReversalFeedback`: "Senha incorreta." no campo (senha limpa e com foco, justificativa mantida), saldo insuficiente com "Corrija com um ajuste.", insumo inativo, rede; "já estornado" ou "não existe mais" fecham o diálogo e recarregam a lista; avisos na página ("Estorno de MV-… registrado.").
- `schemas/reversal-form.schema.ts`, `service.reverseMovement`, story do diálogo.
### Testes
- Casos 01 a 13 (e o caso 10 também no diálogo). `vue-tsc` e `eslint` sem erros; Vitest com 994 testes verdes.

## 2026-10-13 — Transactions 06 Modal "Nova Movimentação"
**Módulos afetados:** movements (frontend), components (`addDecimal` em `shared/utils/decimal.ts`)
### Adicionado
- Botão "Nova Movimentação" (admin e estoquista) e o painel `MovementDrawer` (`BaseDrawer` `panel`): tipo em quatro cartões, insumo por `BaseCombobox` (só ativos, "Nome · SKU", a partir de 2 letras), quadro com saldo, custo médio e última compra, direção do Ajuste, unidade da grandeza do insumo, quantidade com prévia do novo saldo e "Tudo" nas baixas, custo conforme o tipo (preço ou valor total na Entrada; preço pré-preenchido com o custo médio no Ajuste para acrescentar; valor da baixa só de leitura), aviso de preço acima de 50% da última compra, motivo, observações, responsável e o aviso de imutabilidade.
- Erros da API no lugar certo (quantidade, unidade, custo, motivo; alerta para insumo inativo ou excluído, acesso mudado e rede) e aviso de sucesso na página ("Entrada de 15 kg de Filé mignon registrada."); depois de lançar, invalida `['inventory']`.
- `schemas/movement-form.schema.ts`, composables `useMovementForm`, `useCreateMovement`, `useItemSearch`, `useMovementItem`; service com `searchItems`, `getItem`, `createMovement`; `utils` com `toUnit`, `unitRatio`, `priceDeviation`, `createdNotice`; `shared/utils/decimal.ts` com `addDecimal`.
- Story do painel (Entrada, Saída com saldo insuficiente, Ajuste).
### Testes
- Casos 01 a 20 e dois testes do painel com o fluxo inteiro (envio da Entrada; erro do motivo na Perda). `vue-tsc` e `eslint` sem erros; Vitest com 979 testes verdes.
### Não verificado
- Navegador (os quatro tipos), teclado do painel e axe da story: na verificação final da série.

## 2026-10-13 — Transactions 05 Página de Movimentações (`/movimentacoes`)
**Módulos afetados:** movements (frontend), nav (rota), components (`BaseDateRangePicker` com `label`)
### Adicionado
- Feature `movements`: schemas próprios (`movement.schema.ts`, `filters.schema.ts`), tipos, constantes (`movementsKeys` começando com `'inventory'`), `utils.ts` (`periodRange` no fuso do navegador com fim exclusivo, cópia do `formatDateTime`, formatação de quantidade com sinal e de valores), `service.ts` (lista, cards e opções de categoria) e os composables `useMovementsFilters` (filtros na URL: `busca`, `tipo`, `categoria`, `periodo`, `de`, `ate`, `pagina`), `useMovements`, `useMovementsSummary`, `useCategoryOptions`.
- `MovementsView`: cabeçalho, quatro cards do período, barra de filtros com contagem, "Histórico de movimentações" (`BaseTable` com código/data, insumo/categoria, selo do tipo e "Estornado", quantidade com sinal e cor, valor e custo por unidade, usuário, motivo cortado com `title`, menu "Ver detalhes"), paginação, card "Como realizar um estorno?" e o painel "Detalhes do lançamento" (`BaseDrawer` `panel`).
- Story da view (admin e estoquista) com dados de exemplo.
### Alterado
- Rota `movimentacoes` com `meta.roles` admin e estoquista: o item some do menu do cozinheiro e a URL leva ao acesso negado.
- `router.test.ts`: o caso 17 do NAV-01 abre `/compras`.
### Testes
- Casos 01 a 18 e o painel aberto pelo menu da linha; `vue-tsc` e `eslint` sem erros; Vitest com 954 testes verdes.
### Não verificado
- Navegador (admin, estoquista e cozinheiro) e axe da story: na verificação final da série.

## 2026-10-13 — Transactions 04 Estorno de lançamento
**Módulos afetados:** inventory (backend), auth (consumo de `verify_user_password`)
### Adicionado
- `POST /api/v1/inventory/movements/{movement_id}/reversal` (só admin): senha do próprio admin (conferida antes da trava; errada → `422 INVALID_PASSWORD` no campo `password`, nada gravado, log `inventory_reversal_password_rejected` sem a senha) e justificativa de 10 a 500 caracteres. Grava a linha `reversal` com sinal contrário e o mesmo `unit_cost`, uma vez por lançamento (checagem com o insumo travado e índice único; corrida perdida → `409 MOVEMENT_ALREADY_REVERSED`).
- `valuation.replay_average` e `ReplayLine`: custo médio como se o lançamento estornado nunca tivesse existido, pulando estornos e pares já estornados.
- Erros `MOVEMENT_NOT_FOUND`, `MOVEMENT_NOT_REVERSIBLE` (saldo inicial e estorno), `MOVEMENT_ALREADY_REVERSED`, `INVALID_PASSWORD`; `insufficient_stock` com `field` opcional (sem campo no estorno).
- `repository.get_movement`, `is_reversed`, `ledger_for_replay`; `REVERSAL_REASON_MIN_LENGTH`; fixture `admin_password`.
### Testes
- `test_movements_reversal.py` (casos 01 a 20, inclusive o exemplo do erro de digitação: custo volta a R$ 89,90/kg, Σ do livro R$ 1.185,42 e valor do estoque R$ 3.191,45), `test_valuation.py` (casos 21 a 24) e `test_movements_reversal_concurrency.py` (caso 25). Suíte do backend (`TEST_DB=local`): 857 testes verdes.
### Verificado
- Teste descartável: sem a trava e sem a checagem "já estornado", o índice único parcial sozinho barra o segundo estorno simultâneo (`201` + `409`, uma linha).

## 2026-10-13 — Transactions 03 Histórico de movimentações e cards
**Módulos afetados:** inventory (backend: router, schemas, serviço, repositório)
### Adicionado
- `GET /api/v1/inventory/movements` (admin e estoquista): paginado, mais recente primeiro (`entry_number`), filtros `movement_type` (os seis tipos), `category_id`, `item_id`, `created_from` (inclusive) e `created_to` (exclusivo) com fuso, e `search` por `OR` no nome do insumo (sem acento), SKU, `actor_name` e prefixo do código (4 a 8 hexadecimais, com ou sem `MV-`).
- `GET /api/v1/inventory/movements/summary` (admin e estoquista): `purchases_value`, `production_use_value`, `waste_value` líquidos de estorno (o estorno conta na data dele, no tipo do original) e `reversals_count` sem os estornos da troca de unidade base; ajustes fora.
- `repository.list_ledger`, `repository.summary_totals`, `CODE_TERM`; schemas `MovementPeriod`, `ListMovementsQuery`, `MovementsSummaryQuery`, `MovementsSummaryOut`.
### Testes
- `test_movements_list.py` (casos 01 a 16 e o número fixo de consultas por página) e `test_movements_summary.py` (casos 17 a 23). Suíte do backend (`TEST_DB=local`): 828 testes verdes.
### Limitações registradas
- Busca no `actor_name` sem tirar acento (D6) e sem índice (D7; melhoria futura: `pg_trgm`).

## 2026-10-13 — Transactions 02 Lançar movimentação (`POST /movements`)
**Módulos afetados:** inventory (backend: router, schemas, serviço, repositório, erros, unidades), `main.py`
### Adicionado
- `POST /api/v1/inventory/movements` (admin e estoquista): Entrada (`purchase`, custo por valor total ou preço), Saída (`production_use`), Perda (`waste`) e Ajuste (`stock_adjustment`, `increase` com preço ou `decrease`), com o insumo travado até o `commit`. Baixas gravam o custo médio do momento e não mudam a média; Entrada e Ajuste para acrescentar atualizam a média.
- `schemas/movements.py` (requests discriminados por `movement_type`, quantidade inteira em g e ml, `MovementOut`), `services/movements.py` (`create_movement`, `build_movement_outs` em lote, `get_movement_out`, `movement_code`), `routers/movements.py`.
- Erro `409 INSUFFICIENT_STOCK` com `field: "quantity"` e o saldo disponível na mensagem ("Saldo insuficiente. Disponível: 45,5 kg."); `units.format_quantity` e `units.unit_label`.
- Constantes `MOVEMENT_REASON_MIN_LENGTH`, `MOVEMENT_REASON_TYPED_MAX_LENGTH`, `MOVEMENT_CODE_LENGTH`, `REVERSIBLE_TYPES`.
### Decisões
- O corpo é validado numa dependência do router com `TypeAdapter`, que tira a tag do tipo do caminho do erro (`unit_price`, não `stock_adjustment.unit_price`), como pedem os casos e o mapa de campos da tela (revisão 2 da spec).
### Testes
- `test_movements_create.py` (casos 01 a 24) e `test_movements_concurrency.py` (caso 25, sessões reais e pausa de 0,2 s depois da leitura do saldo). Provado uma vez que o caso 25 falha sem a trava (`[201, 201]`). Suíte do backend (`TEST_DB=local`): 797 testes verdes.

## 2026-10-13 — Transactions 01 Livro-razão: colunas novas, saldo corrente e índices
**Módulos afetados:** inventory (backend: model, repositório, serviço de insumos)
### Adicionado
- Migração `04a352bde6ae`: `reason` (500), `notes` (1.000), `actor_name` (150) e `balance_after` em `stock_movements`; preenchimento das linhas existentes com só o gatilho `stock_movements_no_update` desligado na transação, conferência soma = último `balance_after` por insumo (aborta se divergir), `CHECK balance_after >= 0`, índice único parcial `uq_stock_movements_reversal_of_id` e índice `ix_stock_movements_company_created`.
- `services/ledger.py`: `append` é o único ponto de gravação no livro-razão (empresa, autor, nome da época e `balance_after`).
- `repository.latest_line` e `LedgerLine`; constantes `MOVEMENT_REASON_MAX_LENGTH`, `MOVEMENT_NOTES_MAX_LENGTH`, `ACTOR_NAME_MAX_LENGTH`.
### Alterado
- `get_stock_snapshots` e `list_items` leem saldo e custo médio da última linha por `LATERAL` sobre `(item_id, entry_number)`, sem somar o livro da empresa.
- Saldo inicial (cadastro e troca de unidade base) e o estorno da troca gravam por `ledger.append`; o custo médio do saldo inicial usa o saldo anterior real.
- Fixture `add_movement` calcula `balance_after` e preenche `actor_name`.
### Testes
- `test_ledger.py` (casos 01 a 08) e `test_ledger_guards.py` (caso 09: nenhum `DISABLE TRIGGER` em `backend/src/`). Suíte do backend (`TEST_DB=local`): 764 testes verdes, sem mudar resultados esperados do `inventory`.
### Verificado
- Teste descartável antes da spec (§6.1), no banco do compose, numa transação desfeita: com linhas de duas empresas, o `BACKFILL` passa com o gatilho de `UPDATE` desligado, a soma corrida fica certa por insumo e, depois do `ENABLE`, um `UPDATE` falha com "append-only table".
- Migração no banco do compose com três linhas em dois insumos: `upgrade` preencheu `balance_after` (45.500; 10.000 e 12.000) e `actor_name`; `UPDATE` recusado depois; `downgrade -1` e `upgrade` limpos; `alembic check` sem diferença.
