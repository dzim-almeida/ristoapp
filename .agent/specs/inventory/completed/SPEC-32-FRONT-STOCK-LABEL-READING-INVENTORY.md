# Inventory 32 — Estoque sem reserva e leitura da etiqueta no app

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 28, 29 e 30 (backend), Stock-Count 18 (`last_complete_count_at`), Transactions 20 (ponte `useDeclaredLoss`) |
| Bloqueia     | Production 21 e Inventory 34 (abrem a leitura pela ponte desta spec), Stock-Count 22 (sai do frontend o que lia reserva e separação) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 88, 94 a 101, 105, 114 (55 do [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md)), 120 a 125 e 141; [ADR-002](../../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md); Figma I01 (`1557:6098`), I02 (`1557:6527`), D08 (`1513:4004`), D09 (`1513:4084`), A04 a A09, A13, A14 (`1506:1489` a `1506:2109`), B01 (`1508:1563`), B02 (`1508:1709`) e D10 (`1513:4168`), em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) |


> **Revisão 1 (2026-12-03) — perguntas da entrega:** o usuário pediu para escrever todas as specs pendentes de uma vez. As seis perguntas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) sem botão de leitura no Estoque, os botões entram nas Production 21 e Inventory 34 (D1); (2) "Digitar código" segue o A04 (D4); (3) faixa só acima de 7 dias e "Nenhuma contagem completa ainda" (D3); (4) do I02, só legendas e aviso (D8); (5) sobra sem impressão no diálogo (D5); (6) textos sem frame: "ainda não contado", "Perda de {nome} declarada.", o cabeçalho de Lotes (D9) e os botões "Tirar {q}", "Devolver {q}" e "Etiquetar sobra de {q}".

> **Revisão 2 (2026-12-03):** a Production 21 (D1) acrescenta à ponte o pedido `{ order: { id, code } }`: com ele, o diálogo abre no scan com a descrição "As leituras entram na {código}." e cada leitura vai para `POST /production/orders/{id}/label-uses` (mesmo corpo e resposta); desfazer e sobra seguem pelas rotas do `inventory`. O tipo da §12.1 passa a ter a terceira forma.

> **Revisão 3 (2026-12-03):** a Operational 10 acrescenta aos painéis (`LabelCodeLookup`, `LabelWholeLotPanel`, `LabelReturnPanel`, `LabelLeftoverPanel`, `LabelDiscardPanel`) a prop `device`: com ela, o painel emite a intenção em vez de gravar e o botão vira "Incluir". Os painéis devem nascer emitindo eventos, com a gravação no composable.

> **Revisão 4 (2026-12-03) — implementação:** (1) a ponte já nasce com o pedido `{ order }` da Revisão 2 (`useLabelInOrder` no serviço); (2) os painéis só emitem a escolha e as gravações ficam no composable, como pede a Revisão 3; (3) `BaseSegmentedControl` não tem ícones: "Ler QR Code"/"Digitar código" e "Tirar"/"Devolver" saem sem eles (no lote inteiro, o ícone da aba fica ao lado do controle); (4) o `BaseDialog` não tem tela cheia: no celular o diálogo ocupa a largura menos 32 px, e mudar o `BaseDialog` é do `shared` (fora desta spec); (5) o rodapé do bloco Lotes perde "Vencido não conta no saldo livre", que falava do livre que saiu (88); (6) QR de lote sem o número da porção vira "QR Code desconhecido": a etiqueta do sistema sempre traz `p` e a rota pede lote e porção; (7) arquivo de apoio novo: `components/LabelLotCard.vue` (cartão do lote dos painéis A04 e A07) e `label-reading.fixtures.ts` (testes e stories); (8) `useItemStatusActions.request` ignora `declare-loss`, que a view trata pela ponte; (9) o descarte recusado no diálogo não marca `changed`.

> **Revisão 5 (2026-12-04) — Production 21:** a Production 21 usa a ponte com `{ order: { id, code } }` na OP, `{ lotId, portionNumber }` no detalhe do lote e no modo QR, e sem pedido na Visão Geral e nos Lotes. Nenhuma mudança na ponte.

> **Revisão 6 (2026-12-04) — verificação no navegador e no Figma:** (1) **os diálogos das pontes não abriam no app:** os hosts do `App.vue` ficam fora do `TooltipProvider` do `MainLayout`, e o botão de fechar do `BaseDialog` tem dica; o setup quebrava e só o fundo escuro aparecia. Os hosts (`StockAdjustmentHost`, `DeclaredLossHost`, `LabelReadingHost`) passam a ficar dentro de um `BaseTooltipProvider` no próprio `App.vue`, o que também conserta "Declarar perda" (Transactions 20) e o painel de movimentação (Stock-Count 14). (2) "contado há…" e "ainda não contado" podem quebrar linha (no máximo duas, `min-w-14` na tabela): sem quebra, a tabela do I01 passava 48 px de 960 e o ⋮ ficava fora da vista. (3) A faixa da última contagem usa o ícone `Clock` com a data, como no I01 ("Nenhuma contagem completa ainda" segue com o ícone do tom). (4) "Ler QR Code" / "Digitar código" usam `tone="brand"`, como no D09. (5) Depois de cada gravação, o lote digitado é buscado de novo (só o porcionado: o lote inteiro lê a própria etiqueta quando chega), e a grade mostra a porção como "usada" e limpa a escolha. (6) No I02, "contado há…" segue abaixo do cartão, como diz o §11.4; dentro do cartão, como no Figma, pediria um slot no `BaseStatCard` (`shared`).

> **Revisão 7 (2026-12-04) — Operational 10:** os painéis `LabelCodeLookup`, `LabelWholeLotPanel`, `LabelReturnPanel`, `LabelLeftoverPanel` e `LabelDiscardPanel` ganharam a prop `device` (textos "Incluir" do aparelho; o painel de devolução oferece "Etiquetar sobra"); `label-reading.ts` ganhou `RefusalContext.device` com os textos do aparelho. O diálogo do aparelho fica em `features/inventory/device/`.

> **Revisão 8 (2026-12-04) — Stock-Count 22:** a D10 se cumpre: os campos de reserva e de separação saíram do backend, e o `portionStatusSchema` não aceita mais `separated`.

> **Revisão 9 (2026-12-04) — perguntas do `shared` fechadas pelo usuário:** (1) o `BaseSegmentedControl` ganhou ícone opcional por opção: "Ler QR Code"/"Digitar código" (`ScanLine`, `Keyboard`) e "Tirar"/"Devolver" (`PackageOpen`, `Undo2`) ficam dentro do controle, como no A04, e sai o ícone ao lado do controle do lote inteiro (Revisão 4, item 3). Os diálogos de leitura do aparelho e da contagem usam os mesmos ícones. (2) "contado há…" entra no cartão "Saldo atual" pelo espaço `caption` do `BaseStatCard`, como no I02 (Revisão 6, item 6; substitui o §11.4 nesse ponto).

---

> **Revisão 10 (2026-12-07):** leitura sem quantidade, devolução e sobra, e sem "Declarar perda" no Estoque (Inventory 41; decisões 151 e 159). Na tela do app, "Digitar código" segue para todos até a Inventory 42. O aparelho mantém devolução e sobra até a Operational 13, por decisão do usuário.

> **Revisão 11 (2026-12-07) — Inventory 42:** "Digitar código" só para o admin no app e na contagem (decisão 165; a guarda no servidor para o estoquista é a 168, opção A). Este texto mostra a aba para todos até a Inventory 42, que aplica a regra no app e na contagem.

> **Revisão 12 (2026-12-07) — câmera indisponível por papel (ADR-003):** por decisão do usuário, aprovada em 2026-12-07, a mensagem de câmera indisponível e de página fora de HTTPS do `BaseQrScanner` muda por papel. Admin: "Este aparelho não tem câmera disponível. Use Digitar código." (sem mudança). Cozinheiro e estoquista: "Este aparelho não tem câmera disponível. Chame o administrador para ler a etiqueta.". A prop `canTypeCode` (padrão `true`) escolhe o texto; o app (`LabelReadingDialog`) e a contagem (`CountLabelReadingDialog`) passam o `canType` do admin. O diálogo do aparelho (`DeviceLabelReadingDialog`) não passa a prop nesta entrega, porque a aba "Digitar código" não existe nele. Os demais textos do componente seguem como estão.

## 1. Objetivo

Deixar o Estoque do jeito da série: sem reservado, livre e separado (88, 101); com "contado há X dias" em cada insumo e o aviso da última contagem completa no lugar do aviso de vendas (55, 114); com "Declarar perda" no bruto (105). E entregar o diálogo **Ler etiqueta** do app (D08, D09): ler pelo QR ou pelo código, tirar do lote inteiro por quantidade, devolver, etiquetar a sobra e oferecer o descarte do lote vencido (94 a 100, 120, 123 a 125). O diálogo fica atrás de uma ponte em `shared/composables`, para Produção e Minhas movimentações o abrirem sem importar esta feature.

## 2. Escopo

**Dentro do escopo**

- Visão Geral (I01): faixa "Última contagem completa há X dias" com "Ver contagens"; "contado há X dias" abaixo do saldo de cada linha; "Declarar perda" no menu da linha do bruto. Sai o aviso de saldo desatualizado das vendas (UI-14) do Estoque.
- Detalhe do insumo (I02): legendas dos cartões ("contado há X dias", "média das entradas", "saldo × custo médio"); aviso informativo no bruto; "Declarar perda" no menu "Ações" do bruto. Saem as reservas (`ItemReservations`) e a coluna "Separado" do bloco Lotes.
- Diálogo **Ler etiqueta** (`LabelReadingDialog`) com os painéis de lote inteiro, devolução, sobra, código digitado, OP concluída e lote vencido; a ponte `useLabelReading` e o `LabelReadingHost` no `App.vue`.
- Schemas do insumo e do lote sem os campos de reserva e separação, e com `last_counted_at`.

**Fora do escopo**

- Botões que abrem a leitura: "Ler etiqueta" em Lotes e Validade (D02), no detalhe do lote (D03 a D05) e na página do QR (D07); devolução pelo admin com senha (D06, 139); leitura dentro da OP (C03): **Production 21**. "Devolver" em Minhas movimentações: **Inventory 34**.
- Cozinheiro sem Estoque no menu e pela URL: **Inventory 34**.
- Aparelho (PIN no fim, lista gravada de uma vez, sons, 60 s): **Operational 10**.
- Remover do backend os campos de reserva e separação: **Stock-Count 22**. O frontend deixa de lê-los aqui; o zod descarta o que sobra.
- O aviso de saldo das vendas nas telas de Vendas e da Contagem: **Sales 21** e **Stock-Count 19/20**. Os componentes `StaleBalance*` de `shared/` ficam.
- Do I02, o que é sobra de design (§3.2).

## 3. Inventário do Figma

### 3.1. O que entra

| Frame | O que mostra | Onde entra |
|-------|--------------|------------|
| I01 | Faixa âmbar "Última contagem completa há 8 dias" / "O bruto só baixa na contagem: até a próxima, o saldo dele é o da última contagem mais as compras." com "Ver contagens"; quatro cartões (o quarto, "Categorias ativas", já existe); "contado há 2 dias" em cinza, "contado há 9 dias" em âmbar com relógio, "contado há 21 dias" em vermelho com alerta, abaixo do saldo | `LastCountBanner`, `CountedAgo`, `InventoryItemsTable` |
| I02 | Cartões com legenda: Saldo atual "contado há 2 dias", Custo médio "média das entradas", Valor em estoque "saldo × custo médio"; aviso cinza com ícone de informação: "O saldo do bruto é o da última contagem mais as entradas depois dela. O consumo do dia a dia só aparece na próxima contagem."; rodapé "Saem 'Reservado', 'Livre' e 'Separado'" | `ItemSummaryCards`, `ItemDetailView` |
| D09 (computador) e D08 (celular) | Diálogo "Ler etiqueta" / "As leituras ficam no seu nome."; abas "Ler QR Code" e "Digitar código"; câmera com "Aponte a câmera para o QR Code da etiqueta. A leitura é contínua."; retorno verde "Saiu do estoque: Porção 4 de 10" / "Molho de Tomate Rústico · 0,5 kg · lote OP-2026-084"; lista "Lidas agora · 2" / "Cada leitura já sai do estoque.", cada linha com nome, porção, código, "0,5 kg · vence 06/12", "Sobra" e "Desfazer"; rodapé "Fechar" e "Concluir · 2 etiquetas lidas" (no celular, só o "Concluir", largura toda) | `LabelReadingDialog`, `LabelReadList` |
| A04 | "Digitar código": campo do código do lote com o prefixo do ano e "Buscar"; cartão do lote (nome, código, selo, "Vence 06/12 às 08:32 · Refrigerado (0 a 5 °C)", "7 de 10 porções de 0,5 kg"); "Qual porção está na mão?" com a grade (usadas em cinza, "usada"); "O número da porção está impresso na etiqueta, acima do QR. Tocar numa porção usada oferece devolver." | `LabelCodeLookup` |
| A05 | Aviso âmbar "Já lida agora" / "Porção 3 de 10 de Molho de Tomate Rústico. Nada mudou." | `LabelReadingDialog` (no app, o botão é "Desfazer", §6.5) |
| A06 | Ícone de devolver; "Porção 3 de 10 de Molho de Tomate Rústico. Lida por Ana às 14:10. Devolver ao estoque?"; "Lote OP-2026-084 · 0,5 kg · vence 06/12 às 08:32. Ficam registrados os dois nomes: quem leu e quem devolve."; "Não devolver" e "Devolver ao estoque" | `LabelReturnPanel` |
| A07, A08 | Lote inteiro: cartão do lote, abas "Tirar" e "Devolver"; "Quanto você está tirando?" e "A etiqueta continua guardada até o pote acabar. Não existe etiqueta de sobra no lote inteiro."; "De qual leitura?" com "Ana Souza tirou 2 kg hoje às 14:10" / "Ainda pode devolver até 2 kg" e "Quanto volta para o pote?"; "Voltar à leitura" | `LabelWholeLotPanel` |
| A09 | "Etiquetar sobra" / "Molho de Tomate Rústico · Porção 3 de 10 · 0,5 kg"; "Quanto sobrou?" / "Menor que a etiqueta (0,5 kg)"; aviso "A etiqueta nova sai no mesmo lote e com a mesma validade (06/12 às 08:32), uma vez por leitura." | `LabelLeftoverPanel` |
| A13 | "Porção 3 devolvida ao estoque"; "Ela estava na OP-2026-091 (Lasanha Bolonhesa), já concluída. O custo e a validade impressa do lote novo não mudam; a produção fica marcada como "origem corrigida"."; aviso "Leia agora a etiqueta que foi usada de verdade, para ligar à correção."; "Agora não" e "Ler a etiqueta certa" | `LabelReturnPanel` (estado concluído) |
| A14 | "Descartar lote" / "O lote venceu e não pode ser usado."; Lote, Insumo, Venceu em; "Esta ação não pode ser desfeita. Quem confirmar fica registrado como autor do descarte."; "Voltar à leitura" | `LabelDiscardPanel` |
| B01 | Recusas, uma por código (§9) | `label-reading.ts` |
| B02 | Câmera: carregando, bloqueada, sem câmera (textos do `BaseQrScanner`, que já existem); "Lote não encontrado." | `BaseQrScanner` (sem mudança), `label-reading.ts` |
| D10 | "Ver detalhes", "Ler etiqueta", "Devolver" com o padrão de três pontos | Só a ordem do menu da linha (§12.3) |

### 3.2. Sobra de design (não entra)

- I02: o quarto cartão "Mínimo e ideal", o botão "Editar" ao lado de "⋮", o "Histórico" do livro-razão ("Entradas e o que a contagem baixou", "Ver em Movimentações") e o código da contagem na legenda do saldo ("· CT-0041"). A tela mantém o nível ao lado do nome (Inventory 08, revisão 3), a edição na própria página, o histórico de auditoria (Inventory 08) e "contado há X dias" sem o código: o `ItemOut` não traz o código da contagem (D8).
- Tudo que é do aparelho: "Fecha sozinho em 55 s", etapas "Leitura" e "Responsável e PIN", "Incluir", "Remover", "Continuar · 3 etiquetas", "Nada sai do estoque até o PIN", sons e as recusas de PIN e de aparelho bloqueado (B02). Ficam na Operational 10.
- B01, `LABEL_QUANTITY_EXCEEDS_LOT` para admin e estoquista ("…que o saldo do lote (1,8 kg)"): a API nunca envia o saldo do lote na leitura (Inventory 30 §4.2). Todo papel vê o texto do cozinheiro (D6).

## 4. Estrutura de arquivos

```
frontend/src/
  App.vue                                   monta o LabelReadingHost
  shared/composables/
    useLabelReading.ts (+ test)             ponte: requestLabelReading, registerLabelReadingHost
  features/inventory/
    label-reading.ts (+ test)               textos de recusa, montagem das linhas (funções puras)
    schemas/label.schema.ts (+ test)        LabelInfo, LabelUse, LabelReturnResult, LabelLeftoverResult, LotByCode
    schemas/count-overview.schema.ts        só last_complete_count_at
    composables/useLabelReading.ts (+ test) estado do diálogo e as escritas
    composables/useCountOverview.ts
    components/LabelReadingHost.vue (+ test)
    components/LabelReadingDialog.vue (+ test)
    components/LabelReadList.vue
    components/LabelCodeLookup.vue
    components/LabelWholeLotPanel.vue
    components/LabelReturnPanel.vue
    components/LabelLeftoverPanel.vue
    components/LabelDiscardPanel.vue
    components/LastCountBanner.vue
    components/CountedAgo.vue
```

## 5. Rota e navegação

Nenhuma rota nova. "Ver contagens" leva a `contagem-visao-geral` (constante nova em `inventory/constants.ts`, como `LOTS_ROUTE_NAME`, para não importar a feature `stock-count`). "Ver lote" (§12.6) leva a `producao-lote` (`LOT_ROUTE_NAME`, que já existe).

## 6. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/composables/useLabelReading.ts` | criar | Ponte (§12.1) |
| `frontend/src/shared/composables/useLabelReading.test.ts` | criar | Casos 1 a 5 |
| `frontend/src/shared/composables/README.md` | alterar | Linha da ponte |
| `frontend/src/App.vue` | alterar | `<LabelReadingHost v-if="!deviceArea && auth.isAuthenticated" />` depois do `DeclaredLossHost` |
| `features/inventory/schemas/item.schema.ts` | alterar | Saem `reserved_quantity`, `free_quantity`, `reservations` (e `itemReservationSchema`), `unlotted_stored_quantity`, `expired_quantity` e `separated_quantity`; entra `last_counted_at` no insumo e na linha da lista |
| `features/inventory/schemas/lot.schema.ts` | alterar | Sai `separated_quantity` |
| `features/inventory/schemas/label.schema.ts` | criar | §8.1 |
| `features/inventory/schemas/count-overview.schema.ts` | criar | §8.2 |
| `features/inventory/schemas/sales-status.schema.ts` e `.test.ts` | remover | O Estoque não lê mais as vendas |
| `features/inventory/service.ts` | alterar | Sai `getSalesStatus`; entram `getCountOverview`, `getLabel`, `getLotByCode`, `useLabel`, `returnLabel`, `labelLeftover` (§10.1); `discardLot` já existe pelo `useDiscardItemLot` |
| `features/inventory/types.ts` | alterar | Tipos novos; sai `SalesStatus` e `ItemReservation` |
| `features/inventory/constants.ts` | alterar | Saem `SALES_STATUS_KEY`, `SALES_STATUS_STALE_MS` e o que só o aviso de vendas usava; entram `COUNT_OVERVIEW_ROUTE_NAME`, `inventoryKeys.countOverview()`, `inventoryKeys.label(...)`, `inventoryKeys.lotByCode(code)`, `COUNTED_AGO_WARNING_DAYS = 7`, `COUNTED_AGO_DANGER_DAYS = 14` |
| `features/inventory/utils.ts` | alterar | `countedAgo(iso, now)` (§12.8) |
| `features/inventory/label-reading.ts` | criar | §12.7 |
| `features/inventory/composables/useSalesStatus.ts` e `.test.ts` | remover | — |
| `features/inventory/composables/useCountOverview.ts` | criar | §10.2 |
| `features/inventory/composables/useLabelReading.ts` | criar | §10.3 |
| `features/inventory/composables/useItemLots.ts` | alterar | `useDiscardItemLot` passa a ser usado também pelo diálogo (sem mudar a assinatura) |
| `features/inventory/components/CountedAgo.vue` | criar | §11.1 |
| `features/inventory/components/LastCountBanner.vue` | criar | §11.2 |
| `features/inventory/components/InventoryItemsTable.vue` | alterar | `CountedAgo` abaixo do saldo; sai a prop `staleBalance` e o marcador do cabeçalho |
| `features/inventory/components/ItemActionsMenu.vue` | alterar | "Declarar perda" no bruto (§11.3) |
| `features/inventory/components/ItemActionsButton.vue` | alterar | "Declarar perda" no bruto (§11.3) |
| `features/inventory/components/ItemSummaryCards.vue` | alterar | Legendas (§11.4); sai a prop `staleBalance` |
| `features/inventory/components/ItemReservations.vue` e `.test.ts` | remover | 88 |
| `features/inventory/components/ItemLotsSection.vue` e `.test.ts` | alterar | Sai a coluna "Separado"; "Guardado" vira "Saldo"; texto do cabeçalho (§11.5) |
| `features/inventory/components/LabelReadingHost.vue`, `LabelReadingDialog.vue`, `LabelReadList.vue`, `LabelCodeLookup.vue`, `LabelWholeLotPanel.vue`, `LabelReturnPanel.vue`, `LabelLeftoverPanel.vue`, `LabelDiscardPanel.vue` | criar | §11.6 a §11.12 |
| `features/inventory/views/InventoryView.vue` | alterar | `LastCountBanner` no lugar do `StaleBalanceReminder`; aviso da perda declarada |
| `features/inventory/views/ItemDetailView.vue` | alterar | Sai `ItemReservations` e o aviso de vendas; entra o aviso do bruto; "Declarar perda" |
| `features/inventory/views/InventoryView.stories.ts`, `ItemDetailView.stories.ts`, `BaseUnitChangeView.stories.ts` | alterar | Sem `SalesStatus` nem reservas; com `last_counted_at`; story nova do diálogo (`LabelReadingDialog.stories.ts`, criar) |
| `features/inventory/README.md` | alterar | Diálogo, ponte e arquivos removidos |

### 6.1. Testes existentes que quebram

| Arquivo | O que fazer |
|---------|-------------|
| `features/inventory/components/ItemReservations.test.ts` | Remover com o componente |
| `features/inventory/composables/useSalesStatus.test.ts`, `schemas/sales-status.schema.test.ts` | Remover com os arquivos |
| `features/inventory/service.test.ts` | Tirar o caso de `getSalesStatus`; casos novos do §14 |
| `features/inventory/views/InventoryView.test.ts` | Trocar os casos do lembrete de vendas pelos da faixa (casos 30 a 34) |
| `features/inventory/views/ItemDetailView.test.ts` | Tirar os casos de reservas e da legenda de vendas; casos 35 a 39 |
| `features/inventory/components/ItemLotsSection.test.ts` | Tirar "Separado" e a conta guardado − separado |
| `features/inventory/schemas/item.schema.test.ts`, `item-edit.schema.test.ts`, `schemas.test.ts`, `views/BaseUnitChangeView.test.ts` | Fixtures sem os campos de reserva e separação e com `last_counted_at` |

`grep` feito em `src/` por `reserved_quantity`, `free_quantity`, `reservations`, `separated_quantity`, `expired_quantity`, `unlotted_stored`, `StaleBalance`, `useSalesStatus` e `SALES_STATUS`: fora do `inventory`, os usos são de `sales`, `stock-count` e `production`, com schemas próprios, e não mudam.

## 7. Contrato consumido

| Rota | Uso | Erros tratados |
|------|-----|----------------|
| `GET /inventory/items`, `GET /inventory/items/{id}` | `last_counted_at` (Inventory 28) | Os de hoje |
| `GET /stock-count/overview` (admin e estoquista) | `last_complete_count_at` (Stock-Count 18, R19) | Qualquer erro: a faixa não aparece (D3) |
| `GET /inventory/labels/by-code?lot_id=&portion_number=` | O que a etiqueta é agora; nunca baixa (141) | `404 LOT_NOT_FOUND`, `404 PORTION_NOT_FOUND` |
| `GET /inventory/lots/by-code?code=` | Lote e porções, para "Digitar código" | `404 LOT_NOT_FOUND` |
| `POST /inventory/label-uses` `{ lot_id, portion_number, quantity?, corrects_use_id? }` | Ler (94, 120, 125) | Todos os da Inventory 30 §4.1 |
| `POST /inventory/label-uses/{id}/return` `{ quantity? }` | Devolver e "Desfazer" (123, 124) | `LABEL_RETURN_*`, `LABEL_LOT_EXPIRED`, `LABEL_QUANTITY_*`, `LABEL_USE_NOT_FOUND` |
| `POST /inventory/label-uses/{id}/leftover` `{ quantity }` | Sobra (99) | `LABEL_LEFTOVER_INVALID`, `LABEL_LOT_EXPIRED` |
| `POST /inventory/lots/{id}/discard` | Descarte do lote vencido (todos os papéis, Inventory 17) | Os de hoje (`useDiscardItemLot`) |

O diálogo nunca manda `password` nem `justification`: a devolução pelo admin depois de 12 h é da Production 21 (D06).

## 8. Schemas

### 8.1. `schemas/label.schema.ts`

```ts
// What the label reading reads and writes (Inventory 30 §5). No balance and no R$ (count decision 122).
export const portionStatusSchema = z.enum(['label_pending', 'stored', 'separated', 'used', 'replaced'])

export const lotRefSchema = z.object({ id: z.uuid(), code: z.string().min(1), item_name: z.string().min(1), expires_at: z.string().min(1) })

export const labelReturnEntrySchema = z.object({
  kind: z.enum(['return', 'leftover']),
  quantity: decimalTextSchema,
  actor_name: z.string().min(1),
  justification: z.string().nullable(),
  created_at: z.string().min(1),
})

export const labelUseSchema = z.object({
  id: z.uuid(),
  lot: lotRefSchema,
  portion_number: z.number().int().positive(),
  portion_label: z.string().min(1),
  unit: unitSchema,
  quantity: decimalTextSchema,
  returned_quantity: decimalTextSchema,
  remaining_quantity: decimalTextSchema,
  actor_name: z.string().min(1),
  used_at: z.string().min(1),
  reference: z.object({ id: z.uuid(), code: z.string() }).nullable(), // the order it was read in
  returns: z.array(labelReturnEntrySchema),
  can_return: z.boolean(),
  needs_password: z.boolean(),
  return_refusal: z.string().nullable(),
  can_label_leftover: z.boolean(),
})

export const labelInfoSchema = z.object({
  lot: lotRefSchema,
  lot_status: lotSituationSchema,
  item: z.object({ id: z.uuid(), name: z.string().min(1), category_name: z.string(), unit: unitSchema }),
  portioning: z.enum(['portions', 'whole']),
  portion_number: z.number().int().positive(),
  portion_label: z.string().min(1),
  label_code: z.string().min(1),
  status: portionStatusSchema,
  quantity: decimalTextSchema.nullable(), // null on a whole lot
  needs_quantity: z.boolean(),
  can_use: z.boolean(),
  use_refusal: z.string().nullable(),
  uses: z.array(labelUseSchema), // with something left to return, newest first
})

export const labelReturnResultSchema = z.object({ use: labelUseSchema, corrected_lot: lotRefSchema.nullable() })
export const labelLeftoverResultSchema = z.object({ use: labelUseSchema, portion: z.object({ id: z.uuid(), number: z.number().int(), label: z.string() }).loose() })

// GET /lots/by-code: the admin and the cook get different bodies; the dialog reads only what both have
export const lotByCodeSchema = z.object({
  id: z.uuid(),
  code: z.string().min(1),
  item: z.object({ id: z.uuid(), name: z.string().min(1), unit: unitSchema }).loose(),
  expires_at: z.string().min(1),
  status: lotSituationSchema,
  conservation_mode: z.object({ name: z.string().min(1), temperature_range: z.string() }),
  portioning: z.enum(['portions', 'whole']),
  portions: z.array(
    z.object({ number: z.number().int().positive(), label: z.string(), quantity: decimalTextSchema.nullable(), status: portionStatusSchema }),
  ),
})
```

Antes de implementar, confira os campos com `backend/src/modules/inventory/schemas/label_uses.py`, `lots.py` e `movements.py` (`MovementReferenceOut`); a spec registra a diferença como revisão.

### 8.2. `schemas/count-overview.schema.ts`

```ts
// Only what the stock reads of the count overview (Stock-Count 18, R19): features declare their own schemas
export const countOverviewSchema = z.object({ last_complete_count_at: z.string().nullable() })
```

### 8.3. Insumo e lista

`last_counted_at: z.iso.datetime({ offset: true }).nullable()` em `itemSchema` e `itemListEntrySchema`.

## 9. Ações e erros

Os textos vêm do B01 e do B02. "Título" vai em negrito; "texto", abaixo. Sem título, só o texto.

| Código ou situação | Título | Texto | Onde |
|--------------------|--------|-------|------|
| QR que não é de lote do RistoApp (`parseLotQr` nulo) | QR Code desconhecido | Este QR Code não é de uma etiqueta do RistoApp. | Retorno da leitura |
| `LOT_NOT_FOUND`, `PORTION_NOT_FOUND` | — | Lote não encontrado. | Retorno da leitura e "Digitar código" |
| `LABEL_LOT_EXPIRED` | Lote vencido. Não pode ser usado. | Só o descarte é permitido. | Retorno, com "Descartar lote" (A14) |
| `PORTION_REPLACED` | Etiqueta trocada. | Leia a etiqueta nova, colada por cima desta. | Retorno |
| `PORTION_LABEL_PENDING` | Etiqueta sem impressão confirmada. | Imprima e confirme a etiqueta para poder usar. | Retorno |
| `LABEL_ALREADY_USED` com leitura que ainda pode voltar | — | — | Abre o painel de devolução (A06) |
| `LABEL_ALREADY_USED` sem leitura (descarte ou contagem) | — | Esta etiqueta já saiu do estoque. | Retorno |
| `LABEL_QUANTITY_REQUIRED` | — | Informe uma quantidade maior que zero. | Campo da quantidade |
| `LABEL_QUANTITY_INVALID` | — | Mensagem da API ("Use uma quantidade inteira em g ou ml.") | Campo da quantidade |
| `LABEL_QUANTITY_EXCEEDS_LOT` | — | A quantidade é maior do que há no lote. Confira e digite de novo. | Campo (todos os papéis, D6) |
| `LABEL_RETURN_EXPIRED` | Passaram 12 horas da leitura. | Só o administrador pode devolver, com senha, no detalhe do lote. | Painel de devolução |
| `LABEL_RETURN_COUNTED` | Esta leitura é anterior a uma contagem validada. | Vale a contagem. Se a etiqueta apareceu, a próxima contagem corrige. | Painel de devolução |
| `LABEL_RETURN_NOT_ALLOWED` com sobra etiquetada (`returns` tem `leftover`) | A sobra desta porção já foi etiquetada. | Leia a etiqueta da sobra. | Painel de devolução |
| `LABEL_RETURN_NOT_ALLOWED` com lote vencido | Lote vencido não volta ao estoque. | Só o descarte é permitido. | Painel de devolução |
| `LABEL_RETURN_NOT_ALLOWED` nos outros casos | — | Esta leitura não pode ser devolvida. | Painel de devolução |
| `LABEL_RETURN_EXCEEDS_USE` | — | Desta leitura você pode devolver até {remaining_quantity}. | Campo |
| `LABEL_LEFTOVER_INVALID` | — | A sobra tem que ser menor que a etiqueta ({quantidade}). | Campo |
| Sem resposta (`ApiError` de rede) | Sem conexão. | A leitura não foi gravada. Tente de novo. | Retorno |
| Outro código | — | Mensagem da API | Retorno |

`return_refusal` e `use_refusal` do `GET` usam a mesma tabela: o diálogo mostra a recusa **antes** de tentar gravar.

## 10. Dados

### 10.1. `service.ts`

```ts
async getCountOverview(): Promise<CountOverview> // GET /stock-count/overview
async getLabel(lotId: string, portionNumber: number): Promise<LabelInfo> // GET /inventory/labels/by-code
async getLotByCode(code: string): Promise<LotByCode> // GET /inventory/lots/by-code
async useLabel(payload: { lot_id: string; portion_number: number; quantity?: string; corrects_use_id?: string }): Promise<LabelUse>
async returnLabel(useId: string, payload: { quantity?: string }): Promise<LabelReturnResult>
async labelLeftover(useId: string, payload: { quantity: string }): Promise<LabelLeftoverResult>
```

Quantidades como string em ponto fixo, como hoje (`toFixedText` do `decimal.ts`).

### 10.2. `useCountOverview`

`useQuery` com `inventoryKeys.countOverview()`, `enabled` só para admin e estoquista, `staleTime` de 60 s, `retry: false`. Devolve `lastCompleteCountAt: ComputedRef<string | null | undefined>` (`undefined` enquanto carrega ou com erro).

### 10.3. `useLabelReading` (composable do diálogo)

Estado:

```ts
type Panel =
  | { kind: 'scan' } // QR or typed code
  | { kind: 'whole'; info: LabelInfo; tab: 'take' | 'return' }
  | { kind: 'return'; info: LabelInfo; use: LabelUse }
  | { kind: 'returned'; use: LabelUse; correctedLot: LotRef } // A13
  | { kind: 'leftover'; read: ReadEntry }
  | { kind: 'discard'; info: LabelInfo }

interface ReadEntry { use: LabelUse; itemName: string; leftover: string | null } // "Lidas agora"
interface Feedback { tone: 'success' | 'warning' | 'danger'; title: string; text: string | null; action?: 'discard' | 'undo' | 'lot' }
```

Funções: `read(lotId, portionNumber)`, `take(quantity?)`, `giveBack(use, quantity?)`, `undo(entry)`, `leftover(entry, quantity)`, `discard()`, `startCorrection(useId)`, `back()`. `pending` trava novas leituras e pausa o `BaseQrScanner` (`paused`). Depois de cada escrita, `invalidateQueries({ queryKey: inventoryKeys.all })` e `changed = true`.

## 11. Componentes

### 11.1. `CountedAgo.vue`

Props `at: string | null`, `now?: Date`. Usa `countedAgo` (§12.8). Texto pequeno (`text-xs`), à direita na célula; ícone só nos tons âmbar (`Clock`) e vermelho (`TriangleAlert`), como o I01. `data-part="counted-ago"` e `data-tone`.

### 11.2. `LastCountBanner.vue`

Lê `useCountOverview`. Regras (D3):

| `last_complete_count_at` | Faixa |
|--------------------------|-------|
| Carregando, erro ou papel cozinheiro | Nenhuma |
| Até 7 dias | Nenhuma |
| 8 a 14 dias | `BaseAlert` tom `warning`, título "Última contagem completa há {n} dias" |
| Mais de 14 dias | Tom `danger`, mesmo título |
| `null` | Tom `warning`, título "Nenhuma contagem completa ainda" |

Texto, nos três casos: "O bruto só baixa na contagem: até a próxima, o saldo dele é o da última contagem mais as compras." Ação "Ver contagens" (`BaseButton` secondary, `sm`) para `COUNT_OVERVIEW_ROUTE_NAME`. `data-part="last-count-banner"`.

### 11.3. "Declarar perda" (`ItemActionsMenu`, `ItemActionsButton`)

- Só no insumo bruto (`kind === 'raw'`), ativo ou inativo, e só com `isDeclaredLossAvailable()`.
- Menu da linha: depois de "Ver detalhes", com o ícone `TriangleAlert`. No menu "Ações" do detalhe: primeiro item, com separador abaixo.
- Emite `request` com `{ kind: 'declare-loss' }`; a view chama `requestDeclaredLoss({ mode: 'declare', item: { id, name, unit } })`. Com `saved`, aviso de sucesso "Perda de {nome} declarada." e nada mais: a perda não muda o saldo (105).
- O menu "Ações" do detalhe continua só com `canEdit` (admin e estoquista). O cozinheiro sai do Estoque na Inventory 34.

### 11.4. `ItemSummaryCards.vue`

- Saldo atual: o `BaseStatCard` só aceita `caption` em texto cinza. O saldo usa `CountedAgo` logo abaixo do cartão, na mesma célula, no lugar onde hoje fica a `StaleBalanceCaption` (Inventory 26 §9.3), e passa a cor e o ícone do tom. Os outros dois cartões usam a prop `caption`.
- Custo médio: `caption` "média das entradas". Valor em estoque: `caption` "saldo × custo médio".
- Sai a `StaleBalanceCaption`. "Última compra" e "Custo teórico da ficha" continuam.

### 11.5. `ItemLotsSection.vue`

- Colunas: Lote / Fabricação, Validade / Conservação, **Saldo**, Situação, ações. Sai "Separado" e a conta `balance − separated_quantity`; o saldo é `lot.balance`.
- Descrição do cabeçalho: "Saldo de cada produção. A leitura da etiqueta tira do lote a porção lida." (D9).

### 11.6. `LabelReadingHost.vue`

Como o `DeclaredLossHost`: `registerLabelReadingHost()`, `onUnmounted(unregister)`, observa `pending` e abre o `LabelReadingDialog` com o pedido. Ao fechar, `settle({ status: 'closed', changed })`.

### 11.7. `LabelReadingDialog.vue`

- `BaseDialog` com ícone `ScanLine`, título "Ler etiqueta", descrição "As leituras ficam no seu nome." No celular (`< sm`), tela cheia, como o D08.
- Painel `scan`: `BaseSegmentedControl` "Ler QR Code" / "Digitar código" (ícones `ScanLine` e `Keyboard`); "Ler QR Code" mostra o `BaseQrScanner` (`active` com o diálogo aberto e o painel `scan`; `paused` com `pending`); "Digitar código" mostra o `LabelCodeLookup`.
- Retorno abaixo da leitura (`BaseAlert`, `live`): o último `Feedback`.
- `LabelReadList` abaixo, com as leituras da sessão.
- Rodapé: "Fechar" (secondary) sempre; "Concluir · {n} etiqueta(s) lida(s)" (primary, ícone `Check`) só com leituras. Os dois fecham: tudo já foi gravado (D2). No celular, só o "Concluir" quando houver leituras.
- Pedido com `lotId` e `portionNumber` (D07): ao abrir, chama `read` direto, sem câmera. Pedido com `lotCode` e `portionLabel` (Inventory 34): `getLotByCode`, acha a porção pelo `label` em `lot.portions` e chama `read(lot.id, number)`; sem porção com esse rótulo, "Lote não encontrado."
- Os outros painéis trocam o conteúdo do corpo; "Voltar à leitura" volta ao `scan`.

### 11.8. `LabelReadList.vue`

Cabeçalho "Lidas agora · {n}" e "Cada leitura já sai do estoque.". Cada linha: ícone de sucesso; "{item} · {portion_label}" (lote inteiro: "{item} · Lote inteiro"); código do lote em `font-mono text-primary`; "{quantidade} · vence {DD/MM}", e " · sobra de {q}" quando houver. Botões "Sobra" (só com `can_label_leftover` e sem sobra) e "Desfazer" (só com `can_return`). A linha desfeita sai da lista.

### 11.9. `LabelCodeLookup.vue` (A04 no app, D4)

- `BaseLotCodeInput` com "Buscar" → `getLotByCode`.
- Cartão do lote: nome, código, `LotSituationBadge`, "Vence {DD/MM} às {HH:MM} · {modo} ({faixa})" e, no porcionado, "{guardadas} de {total} porções de {q}".
- Lote inteiro: lê direto a etiqueta dele, com `read(lot.id, n)`, em que `n` é o número da última porção que não está `replaced` em `lot.portions`. É a mesma regra do `GET labels/by-code` com o código do lote (Inventory 30 §6.6).
- Porcionado: "Qual porção está na mão?" com a grade (`role="radiogroup"`). Guardada: número e quantidade. Usada: cinza, "usada", e escolher oferece devolver. Trocada ou sem impressão: desabilitada, com o motivo na dica. Texto: "O número da porção está impresso na etiqueta, acima do QR. Tocar numa porção usada oferece devolver."
- Botão "Usar a porção {n} · {q}" (guardada) ou "Ver a porção {n}" (usada) → `read(lot.id, n)`.

### 11.10. `LabelWholeLotPanel.vue` (A07, A08)

- Cartão do lote (como o §11.9, sem a contagem de porções).
- `BaseSegmentedControl` "Tirar" (`PackageOpen`) / "Devolver" (`Undo2`); "Devolver" desabilitado sem `uses` com `can_return`.
- Tirar: "Quanto você está tirando?" (`BaseDecimalInput` na unidade do insumo); "A etiqueta continua guardada até o pote acabar. Não existe etiqueta de sobra no lote inteiro."; botão "Tirar {q}".
- Devolver: "De qual leitura?" (radio por leitura: "{nome} tirou {q} {hoje às HH:MM | em DD/MM às HH:MM}" / "Ainda pode devolver até {remaining}"); "Quanto volta para o pote?"; botão "Devolver {q}". Leitura com `can_return` falso fica desabilitada, com o texto da recusa.
- "Voltar à leitura".

### 11.11. `LabelReturnPanel.vue` (A06, A13)

- Pergunta: ícone `Undo2` em fundo âmbar; "{portion_label} de {item}. Lida por {actor_name} {hoje às HH:MM | em DD/MM às HH:MM}. Devolver ao estoque?"; "Lote {código} · {q} · vence {DD/MM} às {HH:MM}. Ficam registrados os dois nomes: quem leu e quem devolve."; "Não devolver" e "Devolver ao estoque".
- Com `can_return` falso: a recusa (§9) no lugar da pergunta, e só "Voltar à leitura".
- Leitura feita nesta sessão (está na lista): o painel não abre; vale "Já lida agora" (§12.5).
- Depois de devolver com `corrected_lot`: estado A13 — ícone de sucesso, "{portion_label curto} devolvida ao estoque" ("Porção 3"), o texto da OP com `use.reference.code` e `corrected_lot.item_name`, o aviso e "Agora não" / "Ler a etiqueta certa". "Ler a etiqueta certa" volta ao `scan` com a descrição "Leia a etiqueta usada de verdade na {código da OP}." e a próxima leitura vai com `corrects_use_id`.
- Sem `corrected_lot`: volta ao `scan` com o retorno "Voltou ao estoque: {portion_label}".

### 11.12. `LabelLeftoverPanel.vue` (A09) e `LabelDiscardPanel.vue` (A14)

- Sobra: título "Etiquetar sobra", descrição "{item} · {portion_label} · {q}"; "Quanto sobrou?" com a dica "Menor que a etiqueta ({q})"; aviso informativo "A etiqueta nova sai no mesmo lote e com a mesma validade ({DD/MM} às {HH:MM}), uma vez por leitura."; botão "Etiquetar sobra de {q}". Ao gravar: retorno "Sobra etiquetada: {q}" / "Imprima a etiqueta nova no lote {código}." com o link "Ver lote" (D5).
- Descarte: título "Descartar lote", descrição "O lote venceu e não pode ser usado."; Lote, Insumo, Venceu em ({DD/MM/AAAA HH:MM}); aviso âmbar "Esta ação não pode ser desfeita. Quem confirmar fica registrado como autor do descarte."; "Voltar à leitura" e "Descartar lote" (tom danger). Ao gravar: retorno "Lote {código} descartado. A perda foi lançada com o motivo "Validade vencida"." (texto do `ItemLotsSection`).

## 12. Especificação técnica

### 12.1. Ponte `shared/composables/useLabelReading.ts`

Mesmo desenho do `useDeclaredLoss` (Transactions 20 §6.1):

```ts
/**
 * A label to open the dialog on: by ids (the QR link, D07), or by the lot code and the portion label
 * ("Devolver" of Minhas movimentações, whose rows carry `lot_code` and `label`, Inventory 33 §5).
 */
export type LabelReadingRequest = { lotId: string; portionNumber: number } | { lotCode: string; portionLabel: string }

/** closed: the dialog closed; changed says whether anything was written. unavailable: no host. */
export type LabelReadingResult = { status: 'closed'; changed: boolean } | { status: 'unavailable' }

export function isLabelReadingAvailable(): boolean
export function requestLabelReading(request?: LabelReadingRequest): Promise<LabelReadingResult>
export function registerLabelReadingHost(): {
  pending: Readonly<Ref<{ request: LabelReadingRequest | null } | null>>
  settle: (result: { status: 'closed'; changed: boolean }) => void
  unregister: () => void
}
```

Um pedido aberto é fechado com `{ status: 'closed', changed: false }` quando chega outro. Nada é gravado pela chamada.

### 12.2. Fluxo de uma leitura (`read`)

1. Leitura igual a uma da lista desta sessão (mesmo lote e porção, porcionado) → retorno âmbar "Já lida agora" / "{portion_label} de {item}. Nada mudou." com a ação "Desfazer" (§12.5), sem chamar a API.
2. `GET labels/by-code`. Erro → §9.
3. `use_refusal`:
   - `LABEL_LOT_EXPIRED` → retorno da §9 com a ação "Descartar lote" (painel `discard`);
   - `LABEL_ALREADY_USED` com `uses[0]` → painel `return` com `uses[0]`; sem `uses` → §9;
   - outro → §9.
4. `can_use` e `needs_quantity` → painel `whole` (aba "Tirar").
5. `can_use` no porcionado → `POST label-uses` na hora (94); sucesso → retorno verde "Saiu do estoque: {portion_label}" / "{item} · {q} · lote {código}", e a leitura entra no topo da lista.
6. Em correção (`startCorrection`), o `POST` leva `corrects_use_id`; depois dele a correção acaba.

### 12.3. Escritas e erros

- Cada `POST` passa por `toLabelError(error, context)` (§12.7): erro de campo (`field === 'quantity'`) vai para o campo do painel; o resto vira `Feedback`.
- `LABEL_ALREADY_USED` no `POST` (corrida com outra pessoa) → repete o passo 3 com os `details` (`use_id`, `used_by`, `used_at`), lendo de novo a etiqueta.

### 12.4. Lote inteiro

`take(q)`: `POST` com `quantity`; sucesso → retorno "Saiu do estoque: {q}" / "{item} · lote {código}", e entra na lista como "Lote inteiro". `giveBack(use, q)`: `POST return` com `quantity`; sucesso → "Voltou ao estoque: {q}".

### 12.5. Desfazer

Na lista ou no "Já lida agora": `POST return` da leitura (porcionado sem `quantity`; lote inteiro com `remaining_quantity`). Sucesso: a linha sai e o retorno diz "Leitura desfeita: {portion_label} voltou ao estoque." Recusa → §9 (ex.: contagem validada no meio).

### 12.6. Sobra

`leftover(entry, q)`: valida no cliente `0 < q < quantity` ("A sobra tem que ser menor que a etiqueta ({q})."); `POST leftover`; sucesso → a linha ganha "sobra de {q}", perde "Sobra" e "Desfazer" (a leitura fica `replaced`, Inventory 30 D3), e o retorno traz "Ver lote" (`LOT_ROUTE_NAME`, `lotId`), que fecha o diálogo e navega.

### 12.7. `label-reading.ts` (funções puras)

- `refusalText(code, ctx): { title: string | null; text: string }` — a tabela da §9; `ctx` traz `returns`, `lotStatus`, `remaining`, `labelQuantity` e a unidade.
- `toLabelError(error: unknown, ctx)` — `ApiError` → `{ field: 'quantity' | null; title; text }`; erro sem resposta → "Sem conexão.".
- `useMoment(iso, now)` — "hoje às 14:10" ou "em 02/12 às 22:10".
- `portionShort(label)` — "Porção 3 de 10" → "Porção 3" (A13).

### 12.8. `countedAgo(iso, now = new Date())` em `utils.ts`

Dias de calendário no fuso do navegador, entre a data local de `iso` e a de `now`:

| Dias | Texto | Tom |
|------|-------|-----|
| `null` | "ainda não contado" | `muted` |
| 0 | "contado hoje" | `muted` |
| 1 | "contado ontem" | `muted` |
| 2 a 7 | "contado há {n} dias" | `muted` |
| 8 a 14 | "contado há {n} dias" | `warning` |
| Mais de 14 | "contado há {n} dias" | `danger` |

As faixas são as provisórias da decisão 55 (P23). A faixa da Visão Geral (§11.2) usa a mesma conta.

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O diálogo fica na feature `inventory`, atrás de uma ponte em `shared/composables` com um host no `App.vue` | As rotas são do `/inventory`; Produção e Minhas movimentações abrem sem importar a feature (regra de frontend §3), como a Transactions 20 fez com a perda |
| D2 | No app, cada leitura grava na hora; "Desfazer" é a devolução; "Fechar" e "Concluir" só fecham | D08 e D09 ("Cada leitura já sai do estoque"); o PIN no fim (R1 a R3) é só do aparelho |
| D3 | A faixa da última contagem completa aparece só acima de 7 dias ou sem nenhuma, e some em erro | O I01 mostra 8 dias em âmbar; com a contagem em dia a faixa seria ruído. Erro não vira aviso, como o lembrete de vendas (Inventory 26 D3) |
| D4 | "Digitar código" no app segue o A04: código do lote e a grade de porções | R7 (código = lote + porção); o app não tinha frame próprio dessa aba |
| D5 | A sobra no app não imprime dentro do diálogo: o retorno leva a "Ver lote", onde a etiqueta pendente é impressa | A impressão das etiquetas do lote está na feature `production` (`useLotLabels`); duplicá-la aqui criaria um segundo caminho de impressão |
| D6 | `LABEL_QUANTITY_EXCEEDS_LOT` com o texto do cozinheiro para todo papel | A leitura nunca recebe o saldo do lote (122, Inventory 30 §4.2) |
| D7 | A devolução depois de 12 h não é oferecida no diálogo, nem ao admin | É a D06 da Production 21, com senha e justificativa no detalhe do lote; o B01 já manda para lá |
| D8 | Do I02, só as legendas, o aviso do bruto e a saída das reservas | O resto do frame é sobra (§3.2): o histórico de auditoria e a edição na página são das Inventory 08 e 10, e o código da contagem não vem na API |
| D9 | Texto do cabeçalho de Lotes: "Saldo de cada produção. A leitura da etiqueta tira do lote a porção lida." | O texto atual fala de "Saídas" pelo PVPS, que saíram com a separação (101) |
| D10 | Os schemas do frontend deixam de declarar reserva e separação já nesta spec | O zod descarta campos não declarados; a Stock-Count 22 remove do backend sem quebrar o frontend |
| D11 | O aviso de vendas (UI-14) sai do Estoque aqui | O I01 o substitui pela faixa da contagem; os componentes `StaleBalance*` ficam em `shared/` para Vendas e Contagem |

## 14. Ajustes em outras specs (notas de revisão a aplicar na conclusão)

- Inventory 15 (concluída): as reservas saem do detalhe do insumo (88).
- Inventory 20 (concluída): a coluna "Separado" sai do bloco Lotes; o texto do cabeçalho muda (D9).
- Inventory 26 (concluída): o aviso de saldo desatualizado sai do Estoque (D11).
- Transactions 20: a ponte da perda passa a ser usada pelo Estoque.
- Production 21 e Inventory 34 (backlog): abrem a leitura por `requestLabelReading`.

## 15. Critérios de aceite

- [x] A Visão Geral mostra "contado há X dias" abaixo de cada saldo, com o tom da §12.8, e a faixa da §11.2 no lugar do lembrete de vendas.
- [x] O detalhe do insumo não mostra reservado, livre nem separado; mostra as legendas e o aviso do bruto.
- [x] "Declarar perda" abre o diálogo da Transactions 20 com o insumo, só no bruto.
- [x] O diálogo lê pelo QR e pelo código, tira do lote inteiro, devolve, desfaz, etiqueta a sobra, oferece o descarte do vencido e liga a leitura certa à OP concluída, com os textos das §9 e §11.
- [x] A ponte abre o diálogo de outra feature e devolve `changed`.
- [x] Os casos da §16 passam; `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` limpos.
- [ ] Fluxo no navegador (Visão Geral, detalhe e o diálogo pela story) fica para a skill `verify` no fim da série: o diálogo só ganha botão nas Production 21 e Inventory 34.

## 16. Casos de teste

**`shared/composables/useLabelReading.test.ts`**
1. Sem host, `requestLabelReading` resolve `unavailable`.
2. Com host, o pedido aparece em `pending` e resolve com o `settle`.
3. Um segundo pedido fecha o primeiro com `changed: false`.
4. `isLabelReadingAvailable` segue o registro e o `unregister`.
5. `unregister` duas vezes não desconta duas vezes.

**`features/inventory/utils.test.ts`** (`countedAgo`)
6. `null` → "ainda não contado".
7. Mesmo dia, véspera, 7, 8, 14 e 15 dias → textos e tons da tabela (datas locais, `new Date(y, m, d, h)`).
8. Virada do dia: 23:50 de ontem conta como "ontem".

**`features/inventory/label-reading.test.ts`**
9. Cada código da §9 → título e texto.
10. `LABEL_RETURN_NOT_ALLOWED` com sobra, com lote vencido e sem os dois.
11. `toLabelError` sem resposta → "Sem conexão."; com `field: quantity` → campo.
12. `useMoment` hoje e em outro dia; `portionShort`.

**`features/inventory/schemas/label.schema.test.ts`**
13. `labelInfoSchema` aceita porcionado e lote inteiro (`quantity: null`); recusa número de porção zero.
14. `lotByCodeSchema` aceita o corpo do admin e o do cozinheiro.
15. `itemSchema` e `itemListEntrySchema` aceitam `last_counted_at` nulo e com data, e descartam `reserved_quantity`.

**`features/inventory/composables/useLabelReading.test.ts`**
16. Porção guardada: um `GET` e um `POST`, entra na lista, retorno "Saiu do estoque".
17. A mesma porção de novo → "Já lida agora", sem chamada.
18. Lote inteiro → painel `whole`; `take('1.200')` manda `quantity`.
19. `LABEL_ALREADY_USED` no `GET` → painel `return`; `giveBack` manda o `POST return` sem `quantity`.
20. Devolução com `corrected_lot` → painel `returned`; `startCorrection` faz a próxima leitura levar `corrects_use_id`, e só a próxima.
21. `undo` no porcionado e no lote inteiro (com `remaining_quantity`); a linha sai.
22. `leftover` com quantidade igual à etiqueta → erro no campo, sem `POST`; válida → linha com a sobra, sem "Sobra" nem "Desfazer".
23. `LABEL_LOT_EXPIRED` → ação de descarte; `discard` chama `POST /lots/{id}/discard`.
24. `LABEL_QUANTITY_EXCEEDS_LOT` → erro no campo com o texto da D6.
25. Toda escrita invalida `inventoryKeys.all` e marca `changed`.

**`features/inventory/components/LabelReadingDialog.test.ts`**
26. Abre com título, descrição e as duas abas; "Concluir" só com leituras, com o plural certo.
27. Pedido com `lotId` e `portionNumber` lê ao abrir; pedido com `lotCode` e `portionLabel` busca o lote, acha a porção pelo rótulo e lê; rótulo que não existe → "Lote não encontrado."
28. "Digitar código": busca o lote, mostra a grade, porção usada oferece devolver.
29. Painéis: textos do A06, A07, A08, A09, A13 e A14.

**`features/inventory/views/InventoryView.test.ts`**
30. Linha com "contado há 9 dias" em âmbar e "contado há 21 dias" em vermelho.
31. Faixa com 8 dias (âmbar), 15 dias (vermelho) e sem contagem; sem faixa com 3 dias e com erro.
32. "Ver contagens" leva a `contagem-visao-geral`.
33. O lembrete de vendas não aparece mais, e `GET /sales/status` não é chamado.
34. "Declarar perda" no bruto chama a ponte com o insumo; não aparece no semi-preparado; com `saved`, o aviso.

**`features/inventory/views/ItemDetailView.test.ts`**
35. Sem bloco de reservas, mesmo com `reserved_quantity` na resposta.
36. Legendas dos três cartões; o cozinheiro vê só o saldo com a legenda.
37. Aviso do bruto no bruto e não no semi-preparado.
38. "Declarar perda" no menu "Ações" do bruto.
39. Lotes sem a coluna "Separado" e com o texto novo.

**`features/inventory/components/LabelReadingHost.test.ts`**
40. O host registra, abre com o pedido e devolve `changed` ao fechar.

Isolamento de tenant: o frontend não escolhe empresa; as rotas filtram pelo `SecurityContext` (Inventory 30 e Stock-Count 18 cobrem). Concorrência: o caso 19 cobre a leitura que outra pessoa fez entre o `GET` e o `POST` (§12.3).
