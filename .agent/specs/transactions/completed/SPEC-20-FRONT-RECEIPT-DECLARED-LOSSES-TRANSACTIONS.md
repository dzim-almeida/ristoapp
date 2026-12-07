# Transactions 20 — Movimentações: só Entrada, tipos novos e aba "Perdas declaradas"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Frontend (Vue) |
| Dependências | Inventory 29, Inventory 35, Inventory 36, Stock-Count 27 (backend); UI 15, UI 16 |
| Bloqueia     | Inventory 32 e Inventory 34 (abrem o diálogo de perda pela ponte desta spec) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 83, 102 a 107, 130 e 138; Figma J01, J02, J03, H01 a H06 e B07 ([links](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md), §3 rodadas 3 e 4) |

> **Revisão 2 (2026-12-03) — limpeza aprovada pelo usuário:** os arquivos que a D5 deixou sem uso foram apagados (`MovementTypeCards` e o teste, `MovementLotField`, `QrScanDialog`, `useItemLots` da feature e `earlierExpiring`), com os métodos de lote do `movementsService`, o `movementLotSchema` e o tipo `MovementLot`, que só eles usavam.


> **Revisão 3 (2026-12-03):** a ponte `useDeclaredLoss` passa a ser usada também pelo Estoque: "Declarar perda" no menu da linha e no menu "Ações" do insumo bruto (Inventory 32 §11.3).

> **Revisão 4 (2026-12-04) — Operational 10:** os campos do `DeclaredLossDialog` foram para `DeclaredLossFields.vue`, que o diálogo do aparelho reaproveita; o componente emite mudanças parciais (`patch`) que o pai junta, e o `useLossItemSearch` ganhou o parâmetro `source` para o aparelho buscar pelas rotas dele.

---

> **Revisão 1 (2026-12-03) — implementação:** (1) **Aviso em vez de toast:** o app não tem toast; os avisos de sucesso e de recusa usam o `BaseAlert` da página, como as outras telas de Movimentações. (2) **Datas com máscara:** o `BaseInput` não tem `type="date"` nem `"time"`; "Recebida em" e "Hora" usam máscara `DD/MM/AAAA` e `HH:MM`, e "Quando" da perda, `DD/MM/AAAA HH:MM`. Datas inexistentes (31/02) são recusadas no campo. (3) **Ponte (§6.1):** o contrato ficou `requestDeclaredLoss({ mode: 'declare', item? } | { mode: 'edit', loss })`, que devolve `saved`, `cancelled` ou `unavailable`, no padrão do `useStockAdjustment`. O pedido leva o insumo e a perda inteiros, e não só os ids, porque o cozinheiro recebe o insumo sem saldo e cada tela tem a linha da perda num formato diferente. (4) **Busca própria de insumo no diálogo:** `GET /inventory/items?kind=raw` com o schema que todo papel recebe; a unidade vem do insumo. (5) **Filtro de categoria mantido** na aba Movimentações (o §5.1 não o lista; ele já existia e o J01 tem espaço). (6) **Origem `stock_count`** acrescentada ao schema da lista, que recusava as linhas da contagem, e ao filtro de origem ("Contagem", `origem=contagem`). O detalhe e a tabela linkam o resultado da contagem. (7) `PRODUCTION_NOT_REVERSIBLE` perdeu o "Corrija o saldo com um Ajuste". (8) **Arquivos sem uso:** apagar `MovementTypeCards.vue` (e o teste), `MovementLotField.vue`, `QrScanDialog.vue` e `useItemLots.ts`, pedidos no §3 e na D5, foi barrado pela permissão do ambiente. Os quatro ficaram no lugar, sem import, à espera da confirmação do usuário. O schema do formulário e o corpo do `POST` passaram a ser só da Entrada; `MovementQuantityField` e `MovementCostSection` continuam aceitando os outros tipos (só a Entrada os usa). (9) **Testes antigos** de Saída, Perda, Ajuste, lote e atalho foram reescritos para o comportamento novo, e não apagados. (10) **Verificação no navegador (skill `verify`) não feita nesta sessão:** fica para a validação do usuário no fim da série.

> **Revisão 5 (2026-12-04) — verificação ponta a ponta:** as abas "Movimentações | Perdas declaradas" passam a ser o `BaseSegmentedControl` do Figma (tom da marca), no lugar do `tablist`, e o subtítulo da aba Perdas é "Acompanhe as entradas do estoque e as perdas declaradas.". A linha sem ordem nem lançamento que tocou lotes (leitura de etiqueta) mostra "Lote {código}" na coluna Motivo (F13). A lista passa a seguir a data mostrada (Inventory 29, Revisão 4), e o card "Estornos" conta o estorno de uma contagem uma vez (Transactions 03, Revisão 4). No aparelho, cancelar uma perda também atualiza a lista (`DeviceDeclaredLossHost`).

> **Revisão 6 (2026-12-05) — Stock-Count 32:** a legenda do card "Maiores que a saída" da aba de perdas vira "na última contagem completa": a semana em aberto começa na última contagem completa (acordo do dashboard, decisão 72). Ver [Stock-Count 32](../../stock-count/completed/SPEC-32-FRONT-CLOSING-DAY-STOCK-COUNT.md).

## 1. Objetivo

Levar a tela de Movimentações ao contrato novo: à mão só entra compra, com a data do recebimento; o livro ganha os tipos da contagem e da etiqueta; e uma segunda aba mostra as perdas declaradas com a situação de cada uma na contagem, para declarar, corrigir e cancelar.

## 2. Escopo

**Dentro do escopo**
- Abas "Movimentações | Perdas declaradas" na mesma página, com a aba na URL (`?aba=perdas`).
- **Aba Movimentações (J01, J03):** botões "Declarar perda" e "Nova Entrada"; subtítulo novo; os quatro cartões; selos e filtro de tipos novos, com o chip "Saída sem leitura"; os rótulos só de histórico.
- **Nova Entrada (J02):** gaveta só de Entrada, com "Recebida em" (data e hora), sem o seletor de tipo e sem lote; o aviso de que Saída, Perda e Ajuste saíram.
- **Atalhos antigos:** `?novo=saida` e `?novo=ajuste`, e o pedido de ajuste pela ponte `useStockAdjustment`, não abrem mais o painel. Mostram "Saída, Perda e Ajuste não existem mais. O bruto só baixa na contagem."
- **Aba Perdas declaradas (H01, H02, H05, H06):** cartões, filtros, tabela com a situação, gaveta de detalhe, menu por papel, estados vazio, sem resultado e erro.
- **Diálogos (B07, H03, H04):** declarar e corrigir no mesmo diálogo; cancelar com confirmação.
- **Ponte `useDeclaredLoss`** em `shared/composables` e o `DeclaredLossHost` no `App.vue`, para Estoque e Minhas movimentações (Inventory 32 e 34) abrirem o diálogo sem importar esta feature.

**Fora do escopo**
- Histórico de correções e nome do aparelho na gaveta H05 (Inventory 35 §2).
- Remover o atalho "Ajustar estoque" do resultado da contagem: Stock-Count 20. Remover o `?novo=saida` do detalhe do lote: Production 21. Esta spec só desliga o painel.
- "Contado há X dias" e a perda no aparelho: Inventory 32 e Operational 10.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/movements/views/MovementsView.vue` | alterar | Abas, botões e textos novos |
| `frontend/src/features/movements/components/` | alterar e criar | Gaveta só de Entrada (`MovementDrawer`), selos e filtros; `DeclaredLossesTab`, `DeclaredLossesTable`, `DeclaredLossesSummaryCards`, `DeclaredLossesFilters`, `DeclaredLossDrawer` (H05), `DeclaredLossDialog` (B07 e H03), `CancelLossDialog` (H04), `DeclaredLossHost`. Saem `MovementTypeCards`, `MovementLotField`, `QrScanDialog` e o lote da gaveta, que só serviam a Saída, Perda e Ajuste |
| `frontend/src/features/movements/composables/` | alterar e criar | `useMovementPreset` (recusa), `useMovementForm` (Entrada e `received_at`); `useDeclaredLosses`, `useDeclaredLossesSummary`, `useDeclaredLossesFilters`, `useDeclareLoss`, `useUpdateLoss`, `useCancelLoss`. Sai `useItemLots` |
| `frontend/src/features/movements/service.ts`, `schemas/`, `types.ts`, `constants.ts`, `fixtures.ts`, `utils.ts` | alterar | Rotas de §4, schemas zod, rótulos e tons de §6.2 |
| `frontend/src/shared/composables/useDeclaredLoss.ts` | criar | Ponte: `open({ itemId? })`, `edit(lossId)` |
| `frontend/src/App.vue` | alterar | Montar o `DeclaredLossHost` |
| `frontend/src/features/movements/README.md`, `shared/composables/README.md` | alterar | Tabelas |

## 4. Contrato da API (consumido)

| Rota | Uso |
|------|-----|
| `GET /inventory/movements` | Lista; `item.kind` e `item_kind` da Inventory 36; `effective_at` |
| `GET /inventory/movements/summary` | `purchases_value`, `production_use_value`, `waste_value`, `reversals_count` |
| `POST /inventory/movements` | Só `purchase`, com `received_at` |
| `GET /inventory/items?kind=raw` e `GET /inventory/items/{id}` | Busca do insumo da Entrada e da perda; `last_counted_at` para o aviso do recebimento |
| `GET /stock-count/declared-losses` e `/summary` | Aba e cartões (Stock-Count 27) |
| `POST`, `PATCH` e `DELETE /inventory/declared-losses` | Declarar, corrigir e cancelar (Inventory 29) |

Erros com texto: `RECEIVED_AT_IN_FUTURE` "A data do recebimento não pode estar no futuro."; `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` "Semi-preparado entra pela produção. Escolha um insumo bruto ou de revenda."; `DECLARED_LOSS_IN_FUTURE` "A data da perda não pode estar no futuro."; `DECLARED_LOSS_NOT_YOURS` "Só quem declarou pode corrigir antes da contagem ser validada."; `DECLARED_LOSS_CLOSED` "A contagem já foi validada. Só o administrador pode corrigir."; `DECLARED_LOSS_RAW_ONLY`, `UNIT_NOT_ALLOWED` e `DECLARED_LOSS_NOT_FOUND` com o texto da API.

## 5. Telas

### 5.1. Aba Movimentações (J01)

- Subtítulo: "Acompanhe as entradas do estoque e o que a contagem, as etiquetas e a produção registraram."
- Cartões: "Entradas no mês · compras recebidas", "Saídas no mês · contagem, etiqueta e OP", "Descartes no mês · lotes descartados", "Estornos · no mês". Os valores seguem o período do filtro, como hoje.
- Filtros: "Buscar por insumo, código ou usuário…", tipo, origem e período ("Este mês" padrão). Colunas: Código/Data, Insumo/Categoria, Tipo, Quantidade, Valor, Usuário e ações. A data mostrada é `effective_at`.
- O estorno manual continua só na Entrada (`is_reversible`).

### 5.2. Nova Entrada (J02)

Título "Nova Entrada", subtítulo "Compra ou recebimento de insumo bruto.". Campos: Insumo (só bruto), Quantidade, Embalagem, Custo total (com "R$ X por kg"), "Recebida em" (data) e Hora (padrão: agora) e Motivo. Dica: "A data e a hora do recebimento decidem se a compra entra na contagem em andamento ou na semana seguinte. Não pode ser no futuro." Aviso: "Saída, Perda e Ajuste saíram: o bruto só baixa na contagem. Para corrigir um saldo, faça uma contagem avulsa do insumo." Botões "Cancelar" e "Registrar entrada".

Data no futuro: erro no campo antes de enviar. No sucesso, se `received_at` ≤ `last_counted_at` do insumo, o toast diz "Entrada registrada. Ela foi recebida antes do corte de DD/MM, que já foi validado: a diferença aparece na contagem seguinte."; senão, "Entrada registrada.".

### 5.3. Aba Perdas declaradas (H01, H02, H06)

- Faixa: "A perda declarada só explica a diferença da contagem. Ela não tira nada do estoque."
- Cartões do admin: "Na semana aberta · desde o corte de DD/MM" (`open_count`; sem contagem, "desde sempre"), "Valor na semana · pelo custo médio" (`open_value`), "Causa mais comum · em <mês>" (`top_cause`, "—" sem perdas), "Maiores que a saída · na última contagem" (`exceeding_count`). Estoquista: o segundo cartão vira "Insumos com perda · na semana aberta" (`open_items`).
- Filtros: "Buscar insumo...", "Todas as pessoas" (`actors`), "Todas as causas", período ("Este mês" padrão). Filtros na URL, com página.
- Colunas: Data da perda, Insumo/Categoria, Quantidade, Valor est. (só admin), Causa, Declarada por (nome e "Aparelho" ou "App"), Situação.
- Situação: `open` "Em aberto"; `counted` "Na contagem · CT-NNNN validada"; `exceeds` "Maior que a saída · CT-NNNN validada" (âmbar); `cancelled` "Cancelada" (riscada, sem ações além de ver).
- Rodapé: "Exibindo X a Y de N perdas".
- Menu de três pontos: "Ver detalhes" sempre; "Corrigir" e "Cancelar perda" quando `can_edit`; "Ver relatório" para o admin quando há `count`.
- Estados: vazio "Nenhuma perda declarada." / "As perdas declaradas no aparelho e no app aparecem aqui."; filtro sem resultado "Nenhuma perda com estes filtros." com "Limpar filtros"; erro "Não foi possível carregar as perdas declaradas." com "Tentar novamente".

### 5.4. Gaveta de detalhe (H05)

Título com o nome do insumo e "Perda declarada em DD/MM/AAAA às HH:MM"; selo da situação; linhas Quantidade, Valor estimado (só admin), Causa, Declarada por, Onde ("Aparelho" ou "App"), Registrada em e Observação. Botões "Fechar" e "Corrigir" (com `can_edit`).

### 5.5. Diálogos (B07, H03, H04)

- **Declarar (B07):** "Declarar perda", "A perda só explica a diferença. Quem baixa o estoque é a contagem."; Insumo (só bruto), Quantidade perdida com unidade, Quando (padrão agora), Causa em chips (Estragou, Queda ou quebra, Contaminação, Erro de preparo, Outro); nota "Fica no seu nome (<nome>). Você pode corrigir ou cancelar até a próxima contagem ser validada."; "Cancelar" e "Declarar perda". Sucesso: "Perda declarada: <quantidade> de <insumo>."
- **Corrigir (H03):** o mesmo diálogo preenchido, "Corrigir perda declarada", "Declarada por <nome> em DD/MM às HH:MM", insumo travado; com `situation` `counted` ou `exceeds`, o aviso âmbar "A contagem CT-NNNN já foi validada" / "Só o administrador corrige agora. O relatório dela muda; o estoque e o CMV, não."; "Voltar" e "Salvar correção". Sucesso: "Perda corrigida: <quantidade> de <insumo>."
- **Cancelar (H04):** "Cancelar esta perda?", "<insumo> · <quantidade> · DD/MM às HH:MM", nota "Ela deixa de explicar a diferença na próxima contagem e continua no histórico como \"Cancelada\"."; "Voltar" e "Cancelar perda". Sucesso: "Perda cancelada."

Declarar, corrigir ou cancelar invalida as consultas da aba e do resumo.

## 6. Especificação técnica

### 6.1. Ponte

`shared/composables/useDeclaredLoss.ts` segue o padrão de `useStockAdjustment`: estado reativo `{ mode: 'declare' | 'edit', itemId?, lossId? } | null`, `open()`, `edit()`, `close()`. O `DeclaredLossHost` (feature `movements`) observa a ponte e abre o diálogo. Nenhuma feature importa outra.

### 6.2. Rótulos e tons dos tipos (J03)

| Linha | Selo | Filtro (`tipo` da URL → API) |
|-------|------|------------------------------|
| `purchase` | Entrada | `entrada` → `purchase` |
| `count_consumption`, bruto | Consumo da contagem | `consumo-contagem` → `count_consumption` + `item_kind=raw` |
| `count_consumption`, semi | Saída sem leitura | `saida-sem-leitura` → `count_consumption` + `item_kind=semi_prepared` |
| `count_surplus` | Sobra da contagem | `sobra-contagem` |
| `label_use` | Leitura de etiqueta | `leitura-etiqueta` |
| `label_return` | Devolução de etiqueta | `devolucao-etiqueta` |
| `production_use` com origem produção | Consumo em produção | `consumo-producao` → `production_use` + `origin=production` |
| `production_output` | Entrada de produção | `entrada-producao` |
| `waste` com origem produção | Descarte | `descarte` → `waste` (traz a Perda antiga também) |
| `reversal` | Estorno | `estorno` |
| `production_use` manual, `waste` manual, `stock_adjustment`, `sale_consumption`, `initial_balance` | Saída, Perda, Ajuste, Consumo de vendas, Saldo inicial (só histórico) | Fora do filtro; a lista continua mostrando |

Tons e ícones: os do frame J03. Os `tipo` antigos da URL (`saida`, `perda`, `ajuste`, `consumo-venda`, `saldo-inicial`) caem em "Todos os tipos".

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A aba de perdas e os diálogos ficam na feature `movements`, com ponte em `shared/composables` | O padrão do `StockAdjustmentHost`; Estoque e Minhas movimentações abrem o mesmo diálogo |
| D2 | Declarar e corrigir são o mesmo diálogo | B07 e H03 têm os mesmos campos |
| D3 | O aviso do recebimento antes do corte usa o `last_counted_at` do insumo | A API não devolve aviso; o insumo já traz a data da última contagem validada |
| D4 | Os atalhos antigos e a ponte de ajuste mostram a recusa em vez de abrir o painel | As telas que os chamam saem nas Stock-Count 20 e Production 21; até lá, o clique explica o motivo |
| D5 | Sai da feature o que só servia a Saída, Perda e Ajuste (tipo, lote, leitor de QR na gaveta) | YAGNI; o backend recusa esses tipos (Inventory 29) |

## 8. Ajustes em outras specs

- Transactions 05, 06, 14 e 19 (concluídas): nota de revisão.

## 9. Critérios de aceite

- [x] Só a Entrada é lançada pela tela, com "Recebida em"; data futura recusada antes de enviar.
- [x] Selos e filtro conforme o §6.2.
- [x] A aba de perdas mostra a situação, os cartões e o menu por papel; o estoquista não vê valor em lugar nenhum.
- [x] Declarar, corrigir e cancelar funcionam pela aba e pela ponte.
- [ ] `npm run test`, `vue-tsc` e lint verdes ✅; verificação no navegador (skill `verify`) da Entrada, da aba e dos três diálogos, como admin e como estoquista: **não verificada** (Revisão 1, item 10).

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | Gaveta da Entrada | Sem seletor de tipo e sem lote; "Recebida em" padrão agora |
| 02 | Recebimento no futuro | Erro no campo, sem chamada |
| 03 | Recebimento antes do `last_counted_at` | Toast com o corte |
| 04 | `?novo=saida`, `?novo=ajuste`, ponte de ajuste | Toast da recusa, painel fechado |
| 05 | Selos de cada linha do §6.2 (bruto e semi) | Rótulo e tom certos |
| 06 | Filtro "Saída sem leitura" | Chama a API com `count_consumption` e `item_kind=semi_prepared` |
| 07 | Aba pela URL e troca de aba | `?aba=perdas` mantém os filtros de cada aba |
| 08 | Cartões admin e estoquista | Valor só para o admin; "Insumos com perda" para o estoquista |
| 09 | Situações | Rótulo, código e tom de cada uma; cancelada sem Corrigir |
| 10 | Menu por `can_edit` e papel | Como §5.3 |
| 11 | Estados vazio, sem resultado e erro | Textos do H06; "Limpar filtros" e "Tentar novamente" |
| 12 | Declarar: validação e envio | Corpo com `quantity` em texto, unidade, causa e `occurred_at`; toast |
| 13 | Corrigir perda contada (admin) | Aviso da contagem validada; `PATCH` |
| 14 | Recusas `NOT_YOURS`, `CLOSED`, `IN_FUTURE` | Textos do §4 |
| 15 | Cancelar | Confirmação; `DELETE`; toast; consultas invalidadas |
| 16 | Ponte `useDeclaredLoss` | O host abre declarar e corrigir |
| 17 | Gaveta H05 | Campos; sem valor para o estoquista |

> **Revisão 6 (2026-12-07) — Transactions 21 (decisões 159 e 164):** a gaveta de Entrada virou "Nova movimentação", com os quatro tipos (Transactions 21); a aba "Perdas declaradas" e o diálogo de perda da web saíram. O que sobrou para o aparelho segue nos arquivos do `DeviceDeclaredLossHost`.
