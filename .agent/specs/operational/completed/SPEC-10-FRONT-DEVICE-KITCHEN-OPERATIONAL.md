# Operational 10 — Ler etiqueta, Declarar perda e Movimentações no aparelho

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-04) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 09 (backend: `POST /operational/labels/batch`, perdas com PIN e `kitchen-movements`), Operational 11 (sobra pelo `use_index`), Inventory 32 (diálogo e painéis da leitura no app, ponte `useLabelReading`), Inventory 34 (`MyMovementsTable`, `MyMovementBadge`, `toKitchenLossDraft`), Transactions 20 (`DeclaredLossDialog`, ponte `useDeclaredLoss`), Production 21 (detalhe da OP e conclusão com "Etiquetas lidas") |
| Bloqueia     | — |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) revisão 6 (1), decisões 94 a 100, 105, 120, 123 a 125 e 127; [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 12, 43, 44, 47 e 50; [Operational 09](./SPEC-09-DEVICE-LABELS-LOSSES-OPERATIONAL.md) §4 a §6; Figma A01 a A14 e B01 a B10 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md) |

> **Revisão 1 (2026-12-03) — escrita em conjunto:** o usuário pediu para escrever todas as specs pendentes de uma vez. As perguntas abertas ficaram com a recomendação, a confirmar na revisão do conjunto: (1) o código fica nas features donas das telas do app (`inventory`, `movements`, `production`), com serviços do aparelho, como a Production 19 (D1); (2) `OperatorStep`, `usePinErrors` e a lista de cozinheiros vão para `shared/`, porque três features passam a usá-los (D2); (3) a sobra de uma leitura da mesma lista vai numa segunda chamada logo depois do lote, com o mesmo PIN, porque o lote não referencia uma leitura que ainda não existe (D3); (4) "Ler etiqueta" do menu é uma rota que abre o diálogo e volta para Produções ao fechar (D4); (5) "Lotes e Validade" vira item próprio do menu do aparelho (D5); (6) a etiqueta da sobra é impressa no próprio diálogo (A12), com a montagem da etiqueta movida para `shared/utils` (D6); (7) os sons são gerados pelo Web Audio, sem arquivo (D7).


> **Revisão 2 (2026-12-03) — respostas da revisão do conjunto:** o usuário escolheu manter o tudo ou nada também na sobra: a D3 passa a usar a Operational 11 (`use_index`), e a segunda chamada sai. As outras decisões da Revisão 1 continuam a confirmar na revisão do conjunto.


> **Revisão 3 (2026-12-04) — implementação:** o usuário confirmou as decisões D1 a D9 na revisão do conjunto. Diferenças da spec, todas registradas aqui: (1) o pedido da ponte `useLabelReading` com `order` ganhou `responsibleName` opcional, para marcar primeiro quem abriu a OP (decisão 47 do `operational`); (2) o backend recusa a perda já contada com `DECLARED_LOSS_CLOSED`, não `DECLARED_LOSS_COUNTED`: o diálogo mapeia esse código para o texto do §9; (3) "Ver lote" da Movimentações leva à lista de lotes do aparelho com `?busca=` e o código, porque a linha só traz o código do lote; (4) o teste do menu (caso 29) ficou em `router.test.ts`, não em `DeviceLayout.test.ts`; (5) o `OperatorStep` ganhou as props `closeLabel` e `blockedNote`, para cada diálogo dizer o que continua disponível no bloqueio; (6) o `useLossItemSearch` ganhou um parâmetro `source` (`search`, `device`), para o aparelho buscar pelas rotas dele; (7) "Lotes e Validade" é uma rota pai com nome próprio (`dispositivo-lotes-e-validade`) que redireciona para a lista, mantendo os nomes das filhas; (8) a sobra de uma leitura antiga (devolução de uma porção usada) é oferecida no painel de devolução, com "Etiquetar sobra"; (9) uma recusa que não é do PIN remonta o passo do PIN (`stepKey`), limpando os dígitos e mantendo o cozinheiro escolhido; (10) na verificação no navegador, a tabela das movimentações estourava a página em 390 px (o "Ações" só para leitor de tela escapava do contêiner rolável): o contêiner do `MyMovementsTable` ganhou `relative`, e a barra de etapas da leitura mostra só a etapa atual no celular.
---

> **Revisão 4 (2026-12-04) — verificação ponta a ponta, F6 e F7:** na conclusão da OP no aparelho, a conferência das etiquetas explica como devolver uma ("leia a etiqueta dela de novo em "Ler etiqueta"") e oferece "Ler etiqueta para devolver". "Ler etiqueta" abre no último modo usado (QR ou código) enquanto o app está aberto; com o código, a grade marca "lida agora" nas porções já na lista, a escolha se limpa depois de incluir, e a lista vazia diz "Digite o código da primeira etiqueta.".

> **Revisão 5 (2026-12-07) — Inventory 42:** "Digitar código" só para o admin no app e na contagem (decisão 165; a guarda no servidor para o estoquista é a 168, opção A). Este texto mostra a aba para todos até a Inventory 42, que aplica a regra no app e na contagem. A aba do aparelho sai só na Operational 13, que tem o `device/`.

## 1. Objetivo

Levar ao aparelho compartilhado da cozinha o que o app ganhou na série: ler etiquetas (tirar, devolver, etiquetar sobra, descartar o lote vencido) com o **PIN no fim** e a lista gravada de uma vez, **tudo ou nada** (revisão 6 do acordo); ler etiquetas dentro da OP; declarar, corrigir e cancelar a perda com PIN; e ver as movimentações da cozinha das últimas 12 horas. O menu do aparelho fica com Ler etiqueta, Produções, Lotes e Validade, Movimentações e Fichas Técnicas (127).

## 2. Escopo

**Dentro do escopo**

- Menu do aparelho (A01): "Ler etiqueta" (primeiro), Produções, Lotes e Validade, Movimentações, Fichas Técnicas. Cabeçalho da Visão Geral de Produção no aparelho com "Declarar perda", "Nova Produção" e "Ler etiqueta" (primário).
- Diálogo **Ler etiqueta** do aparelho (A02 a A14, B01, B02): etapa 1 monta a lista sem gravar; etapa 2 pede o responsável e o PIN e grava pelo lote; recusa aponta a linha; fecha sozinho depois de 60 s sem uso; um som para leitura e outro para recusa.
- Leitura dentro da OP no aparelho (C03 pela Production 21): o mesmo diálogo, com `order_id` no lote; "Ler etiqueta" na etapa "Etiquetas lidas" da conclusão no aparelho.
- **Declarar perda** no aparelho (B03 a B06, B08): dados, insumo, responsável e PIN; corrigir e cancelar a própria perda com PIN.
- **Movimentações** do aparelho (B09, B10): últimas 12 h de todos os cozinheiros, filtro por nome, menu da linha (Devolver, Ver lote, Corrigir perda, Cancelar a declaração).
- Mover para `shared/` o passo do responsável e PIN, o mapa de erros do PIN, a lista de cozinheiros e a montagem da etiqueta impressa (D2, D6).

**Fora do escopo**

- Leitura no app, Minhas movimentações do cozinheiro e a perda no app: Inventory 32, Inventory 34 e Transactions 20 (já escritas).
- Devolução pelo admin com senha (D06): só no app (Production 21); no aparelho a recusa `LABEL_RETURN_EXPIRED` explica.
- Qualquer mudança de backend. A sobra pelo índice é da Operational 11.
- B07 (Declarar perda no app, qualquer papel) e B11 (Minhas movimentações): Transactions 20 e Inventory 34.

## 3. Inventário do Figma

### 3.1. O que entra

| Frame | O que mostra | Onde entra |
|-------|--------------|------------|
| A01 | Menu do aparelho com "Ler etiqueta" (`ScanLine`), "Produções", "Lotes e Validade" (`Tag`), "Movimentações" (`ArrowLeftRight`), "Fichas Técnicas"; cabeçalho "Visão Geral de Produção" / "Consulte as ordens da cozinha. Ações com cadeado pedem o PIN de quem executa." com "Declarar perda" (`TriangleAlert`), "Nova Produção" (`Plus`) e "Ler etiqueta" (primário, `ScanLine`) | Rotas (§5), `ProductionView` |
| A02 | Etapa 1 aguardando: câmera, lista vazia | `DeviceLabelReadingDialog` |
| A03 | "Ler etiqueta" / "Leia tudo o que vai usar ou devolver. O nome e o PIN vêm no fim."; selo "Fecha sozinho em {s} s"; etapas "Leitura" / "Responsável e PIN" / "Etapa 1 de 2"; "Ler QR Code" / "Digitar código"; retorno "Lida: Porção 3 de 10" / "{item} · {q} · lote {código}"; "Lidas agora · {n}" / "Nada sai do estoque até o PIN."; linhas com selo "Tirar" (danger), "Devolver" (info) ou "Recusada" (linha vermelha), "{item} · Porção 3 de 10" ou "· Lote inteiro", "{q} · vence {DD/MM} às {HH:MM}" (+ " · sobra de {q}"), devolução "{q} · lida por {nome} às {HH:MM}", recusa com o texto; botões "Sobra" e remover (`Trash2`), recusada com `X`; rodapé "Cancelar", "Um som para leitura e outro para recusa." e "Continuar · {n} etiquetas" | `DeviceLabelReadingDialog`, `DeviceReadList` |
| A04 a A09, A14 | Os painéis do app (digitar código, já lida agora, já usada → devolver, lote inteiro tirar/devolver, sobra, descartar), com "Incluir" no lugar de gravar | Painéis da Inventory 32 com a prop `device` (§11.4) |
| A10, A11 | "Quem está confirmando?" / "{n} etiquetas saem do estoque e {m} volta(m). Sobra de {q} para etiquetar."; etapa 2 de 2; `OperatorStrip`, PIN; "Ao completar o PIN, as leituras são gravadas."; "Voltar" / "As leituras da etapa 1 são preservadas."; PIN incorreto | `OperatorStep` (shared, D2) |
| A12 | "Etiqueta da sobra" / "{item} · {lote}"; "Gravado no nome de {nome}" / "{n} etiquetas saíram do estoque e {m} voltou. A sobra de {q} voltou ao lote."; prévia da etiqueta; aviso "A sobra fica com "Etiqueta pendente" e não pode ser lida até a impressão ser confirmada."; "Imprimir depois" e "Imprimir etiqueta" | `DeviceLabelResult` |
| A13 | Devolvida de OP concluída, depois do PIN: "Ler a etiqueta certa" | `DeviceLabelResult` |
| B01, B02 | Recusas da leitura (tabela da Inventory 32 §9) e estados do leitor e da identificação (PIN, cozinheiro bloqueado, aparelho bloqueado) | `label-reading.ts`, `usePinErrors` |
| B03, B04 | "Declarar perda" / "A perda só explica a diferença. Ela não tira nada do estoque: quem baixa é a contagem."; etapa 1 de 2 "Dados"; Insumo com "Trocar", Quantidade perdida, Quando com "Mudar", Causa (cinco); escolher o insumo; "Cancelar" e "Continuar" | `DeviceDeclaredLossDialog` |
| B05 | "Quem está declarando?" / "{q} de {insumo} · {causa} · {quando}"; "Ao completar o PIN, a perda é declarada."; "Os dados da etapa 1 são preservados." | `OperatorStep` |
| B06 | "Corrigir perda declarada" / "Declarada por {nome} {quando}. Pode ser corrigida até a próxima contagem ser validada."; "Cancelar a declaração" (danger, `Trash2`) e "Continuar" | `DeviceDeclaredLossDialog` modo `edit` |
| B08 | Estados da perda (erro de PIN, perda de outro cozinheiro, já coberta pela contagem) | §9 |
| B09 | "Movimentações" / "O que a cozinha fez nas últimas 12 horas."; "Declarar perda" e "Ler etiqueta"; chips "Todos" e um por cozinheiro; colunas Hora, O que foi feito, Item, Quantidade, Quem, menu; rodapé ""Devolver" abre a leitura da etiqueta. Consultar não pede PIN." | `DeviceMovementsView` |
| B10 | Estados: carregando, vazio, erro | `DeviceMovementsView` |

### 3.2. Sobra de design (não entra)

- B10, os estados de Minhas movimentações (são da Inventory 34) e "Permissão negada".
- A01, o terceiro cartão "Ordens canceladas" com ícone de calendário: os cartões do aparelho continuam os de hoje (`OrdersSummaryCards`, "Canceladas hoje").

## 4. Estrutura de arquivos

```
frontend/src/
  App.vue                                         monta os hosts do aparelho
  shared/
    components/OperatorStep/OperatorStep.vue      movido da production (D2)
    composables/usePinErrors.ts (+ test)          movido da production (D2)
    composables/useDeviceSound.ts (+ test)        sons da leitura (D7)
    composables/useIdleCountdown.ts (+ test)      60 s sem uso
    api/operators.ts (+ test)                     operatorSchema, listOperators() (D2)
    utils/lot-label.ts (+ test)                   movido de production/labels.ts (D6)
  features/inventory/
    route.ts                                      inventoryDeviceRoutes (D4)
    device/service.ts (+ test)                    getLabel, getLotByCode, labelBatch, discardLot, recordLabelPrint, lotLabels
    device/label-batch.ts (+ test)                lista → operações, resumo, recusa (funções puras)
    device/useDeviceLabelReading.ts (+ test)      estado do diálogo
    device/DeviceLabelReadingHost.vue (+ test)
    device/DeviceLabelReadingDialog.vue (+ test, stories)
    device/DeviceReadList.vue
    device/DeviceLabelResult.vue
    device/DeviceLabelReadingView.vue             rota "Ler etiqueta" (D4)
  features/movements/
    route.ts                                      movementsDeviceRoutes
    device/service.ts (+ test)                    perdas com PIN, kitchen-movements, itens
    device/DeviceDeclaredLossHost.vue (+ test)
    device/DeviceDeclaredLossDialog.vue (+ test)
    device/DeviceMovementsView.vue (+ test)
    components/DeclaredLossFields.vue             extraído do DeclaredLossDialog (§11.6)
  features/production/
    route.ts                                      lotes como item próprio (D5)
    views/ProductionView.vue, OrderDetailView.vue, components/CompleteOrderDialog.vue
```

## 5. Rota e navegação

| Rota | Nome | Feature | `nav` |
|------|------|---------|-------|
| `/dispositivo/ler-etiqueta` | `dispositivo-ler-etiqueta` | `inventory` | `ScanLine`, ordem 5, "Ler etiqueta" |
| `/dispositivo/producao` | `dispositivo-producao` (já existe) | `production` | ordem 10 |
| `/dispositivo/lotes` e `/dispositivo/lotes/:lotId` | `dispositivo-producao-lotes`, `dispositivo-producao-lote` (nomes mantidos) | `production` | `Tag`, ordem 15, "Lotes e Validade" (D5) |
| `/dispositivo/movimentacoes` | `dispositivo-movimentacoes` | `movements` | `ArrowLeftRight`, ordem 20 |
| `/dispositivo/fichas` | já existe | `recipes` | ordem 30 |

Todas com `meta: { device: true, public: true }`. O `router.ts` junta `inventoryDeviceRoutes` e `movementsDeviceRoutes` aos filhos de `/dispositivo`. Os links do aparelho usam os nomes; só a URL de Lotes muda.

## 6. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/App.vue` | alterar | `<DeviceLabelReadingHost v-if="deviceArea" />` e `<DeviceDeclaredLossHost v-if="deviceArea" />` |
| `frontend/src/router.ts` | alterar | Rotas novas do aparelho (§5) |
| `shared/components/OperatorStep/*`, `shared/components/index.ts`, `README.md` | criar / alterar | Movido de `features/production/components/OperatorStep.vue` sem mudar a API; `Operator` e `OperatorIdentity` vêm de `shared/api/operators.ts` |
| `shared/composables/usePinErrors.ts` (+ test), `README.md` | criar | Movido de `features/production/composables/usePinErrors.ts` |
| `shared/api/operators.ts` (+ test), `shared/api/README.md` | criar | `operatorSchema`, `Operator`, `OperatorIdentity`, `listOperators()` por `deviceHttp` |
| `shared/composables/useDeviceSound.ts`, `useIdleCountdown.ts` (+ tests) | criar | §12.5, §12.6 |
| `shared/utils/lot-label.ts` (+ test), `shared/utils/README.md` | criar | `shortDateTime`, `labelQrValue`, `lotLabels` com um tipo estrutural mínimo do lote (D6) |
| `features/production/labels.ts`, `components/OperatorStep.vue`, `composables/usePinErrors.ts`, `composables/useOperators.ts`, `schemas/operator.schema.ts`, `device/service.ts`, `types.ts` | alterar / remover | Passam a importar de `shared/`; os movidos saem da feature |
| `features/production/route.ts` | alterar | Lotes do aparelho viram irmãos de `producao` com `nav` (D5) |
| `features/production/views/ProductionView.vue` | alterar | No aparelho: "Declarar perda" e "Ler etiqueta" no cabeçalho (A01) |
| `features/production/views/OrderDetailView.vue`, `components/CompleteOrderDialog.vue` | alterar | No aparelho, "Ler etiquetas" e o "Ler etiqueta" da etapa "Etiquetas lidas" passam a aparecer (revê a D2 da Production 21) |
| `features/inventory/route.ts`, `device/*` | criar | §4 |
| `features/inventory/components/LabelCodeLookup.vue`, `LabelWholeLotPanel.vue`, `LabelReturnPanel.vue`, `LabelLeftoverPanel.vue`, `LabelDiscardPanel.vue` | alterar | Prop `device` (§11.4) |
| `features/movements/route.ts`, `device/*`, `components/DeclaredLossFields.vue` | criar | §4 |
| `features/movements/components/DeclaredLossDialog.vue` | alterar | Usa `DeclaredLossFields` (sem mudar o comportamento) |
| `features/movements/components/MyMovementsTable.vue` (Inventory 34) | alterar | Prop `showActor` (coluna "Quem") e `dayGroups: false` (§11.8) |
| READMEs das pastas tocadas | alterar | Tabelas (§5 do AGENT.md) |

### 6.1. Testes existentes que quebram

| Teste | O que muda |
|-------|------------|
| `features/production/components/production-device.test.ts` | Imports de `OperatorStep` e `usePinErrors` passam a `shared/` |
| Testes da Production 21 (caso 29) | O aparelho passa a ter "Ler etiquetas" na OP e "Ler etiqueta" na Visão Geral |
| `features/production/labels.test.ts` (se existir) | Move para `shared/utils/lot-label.test.ts` |
| `shared/layout/DeviceLayout/DeviceLayout.test.ts` | Menu com os cinco itens na ordem do A01 |

## 7. Contrato consumido

Todas em `/api/v1/operational`, pelo `deviceHttp`, com o cookie do aparelho.

| Rota | Uso |
|------|-----|
| `GET /operators` | Cozinheiros do passo do PIN (LIFO) e chips da Movimentações |
| `GET /inventory/labels?lot_id=&portion_number=` ou `?code=` | Conferir cada leitura antes de pôr na lista (`LabelInfoOut`) |
| `GET /inventory/lots/by-code?code=` | "Digitar código" (A04) |
| `POST /labels/batch` | `{ operator_id, pin, order_id?, operations[1..50] }` → `LabelBatchOut` |
| `POST /inventory/lots/{id}/discard` | Descartar o lote vencido, com `operator_id` e `pin` (Operational 05) |
| `GET /inventory/lots/{id}/labels` e `POST /inventory/lots/{id}/label-prints` | Imprimir a etiqueta da sobra (A12), com o cozinheiro declarado |
| `GET /inventory/items?search=` | Escolher o insumo da perda (B04) |
| `POST /inventory/declared-losses`, `PATCH .../{id}`, `POST .../{id}/cancellation` | Perda com `operator_id` e `pin` |
| `GET /inventory/kitchen-movements?actor_name=&page=&page_size=` | Movimentações das últimas 12 h |

Erros: os do PIN (Operational 02: `INVALID_PIN`, `OPERATOR_BLOCKED`, `DEVICE_BLOCKED`...), os da leitura (Inventory 32 §9), `DECLARED_LOSS_NOT_YOURS`, `DECLARED_LOSS_COUNTED` e, no lote, `details[0].field = "operations.<i>"`.

## 8. Schemas

- `shared/api/operators.ts`: o `operatorSchema` de hoje (movido).
- `features/inventory/device`: reaproveita `labelInfoSchema`, `labelUseSchema` e `lotByCodeSchema` da Inventory 32; novo `labelBatchSchema`:

```ts
export const labelBatchResultSchema = z.object({
  kind: z.enum(['use', 'return', 'leftover']),
  use: labelUseSchema,
  corrected_lot: lotRefSchema.nullable(),
  portion: lotPortionSchema.nullable(),
})
export const labelBatchSchema = z.object({ results: z.array(labelBatchResultSchema) })
```

- `features/movements/device`: reaproveita `myMovementSchema` (Inventory 34) e `declaredLossSchema` (Transactions 20).

## 9. Ações e erros

| Situação | Texto | Onde |
|----------|-------|------|
| Recusa do `GET` da etiqueta | Tabela da Inventory 32 §9 | Linha "Recusada" na lista e retorno; som de recusa |
| Mesma etiqueta já na lista | "Já lida agora" / "{porção} de {item}. Nada mudou." com "Remover" | Retorno âmbar (A05); sem som de leitura |
| Lista com 50 itens | "Grave estas leituras antes de ler mais. Cabem 50 por vez." | Retorno âmbar; leitor pausado |
| Recusa do lote (`operations.<i>`) | A mensagem da API na linha `i`, que vira "Recusada"; retorno "Nada foi gravado. Remova a etiqueta recusada e continue." | Volta à etapa 1; o PIN é apagado |
| Erros do PIN | `usePinErrors` (como na produção do aparelho) | Etapa 2 (A11) |
| `LABEL_RETURN_EXPIRED` | "Passaram 12 horas da leitura." / "Só o administrador pode devolver, com senha, no app." | Linha recusada |
| 60 s sem uso | O diálogo fecha e a lista é descartada (nada foi gravado) | — |
| `DECLARED_LOSS_NOT_YOURS` | "Só quem declarou pode corrigir ou cancelar esta perda." | Etapa 2 da perda (B08) |
| `DECLARED_LOSS_COUNTED` | "Esta perda já entrou numa contagem validada e não pode mais mudar." | B08 |
| Erro ao carregar Movimentações | "Não foi possível carregar as movimentações." com "Tentar de novo" | B10 |
| Sem conexão | "Sem conexão." / "Nada foi gravado. Tente de novo." | Retorno ou etapa 2 |

## 10. Dados

- `deviceInventoryService` (`features/inventory/device/service.ts`): `getLabel`, `getLotByCode`, `labelBatch(payload)`, `discardLot(lotId, identity)`, `lotLabels(lotId)`, `recordLabelPrint(lotId, { portion_ids, operator_id })`.
- `deviceMovementsService` (`features/movements/device/service.ts`): `listKitchenMovements({ actorName, page })`, `searchItems(search)`, `declareLoss(payload & identity)`, `updateLoss(id, payload & identity)`, `cancelLoss(id, identity)`.
- `useQuery` da Movimentações com `['device', 'kitchen-movements', actorName, page]`, `refetchInterval` de 60 s com a aba visível. Depois de gravar a leitura ou a perda: `invalidateQueries({ queryKey: ['device'] })` e as chaves de produção do aparelho.

## 11. Componentes

### 11.1. `DeviceLabelReadingHost.vue`

Registra a ponte `useLabelReading` (Inventory 32 §12.1, com a forma `{ order }` da revisão 2) só na área do aparelho: o host do app não está montado ali. Abre o `DeviceLabelReadingDialog` com o pedido; ao fechar, `settle({ status: 'closed', changed })`.

### 11.2. `DeviceLabelReadingDialog.vue`

- `BaseDialog` com ícone `ScanLine`, título "Ler etiqueta" e a descrição do A03 (com OP: "As leituras entram na {código}."). Selo "Fecha sozinho em {s} s" (`useIdleCountdown`, §12.6). Barra de etapas "Leitura" / "Responsável e PIN" e "Etapa {n} de 2". No celular, tela cheia.
- Etapa 1: `BaseSegmentedControl` "Ler QR Code" / "Digitar código" (`BaseQrScanner` ou `LabelCodeLookup` com `device`); retorno da última leitura (`BaseAlert` `live`); `DeviceReadList`. Os painéis do §11.4 trocam o corpo. Rodapé: "Cancelar", o texto dos sons e "Continuar · {n} etiquetas" (só com itens válidos; `n` conta leituras e devoluções, não sobras nem recusadas).
- Etapa 2: `OperatorStep` modo `protected`, `preferred` = quem abriu a OP (pedido com `order`), dica "Ao completar o PIN, as leituras são gravadas."; título e descrição do A10 (`batchSummary`, §12.2). "Voltar" preserva a lista.
- Resultado: `DeviceLabelResult`.

### 11.3. `DeviceReadList.vue`

Cabeçalho "Lidas agora · {n}" e "Nada sai do estoque até o PIN.". Linha por item da lista (§12.1), com o selo, o texto do A03 e as ações: "Sobra" (`Tag`, só em "Tirar" porcionado e sem sobra), remover (`Trash2`, "Remover {item}") e, na recusada, `X`.

### 11.4. Painéis da Inventory 32 com `device`

Com `device`, cada painel emite a intenção em vez de gravar, e o botão principal vira "Incluir" (lote inteiro: "Incluir {q}"; devolução: "Incluir a devolução"; sobra: "Incluir a sobra de {q}"). O descarte (A14) é a exceção: grava na hora, com o próprio `OperatorStep` (título "Quem está descartando?", dica "Ao completar o PIN, o lote é descartado."), porque não entra no lote.

### 11.5. `DeviceLabelResult.vue` (A12, A13)

- Sucesso: `BaseAlert` success "Gravado no nome de {nome}" / o resumo (`batchSummary` no passado).
- Com sobra (`portion` nos resultados): título "Etiqueta da sobra", prévia com `BaseLabel` (`lotLabels` de `shared/utils/lot-label.ts`), aviso âmbar do A12, "Imprimir depois" e "Imprimir etiqueta" (grava a impressão com o cozinheiro do PIN e chama `useLabelPrint`). Várias sobras: uma prévia por etiqueta e "Imprimir {n} etiquetas".
- Com `corrected_lot` (A13): o texto da Inventory 32 §11.11 e "Ler a etiqueta certa", que volta à etapa 1 com a lista vazia e a próxima leitura com `corrects_use_id`.
- Sem nada disso: fecha sozinho em 3 s, com "Fechar".

### 11.6. `DeclaredLossFields.vue` e `DeviceDeclaredLossDialog.vue`

- `DeclaredLossFields`: os campos do `DeclaredLossDialog` (insumo com "Trocar", quantidade, quando com "Mudar", cinco causas), extraídos sem mudar nada no app.
- `DeviceDeclaredLossDialog`: etapa 1 "Dados" com os campos (B03; insumo pelo `searchItems`, B04); etapa 2 `OperatorStep` com o título "Quem está declarando?", a descrição "{q} de {insumo} · {causa} · {quando}" e a dica "Ao completar o PIN, a perda é declarada." (B05). Modo `edit` (B06): título "Corrigir perda declarada", descrição do B06, "Cancelar a declaração" no rodapé, que vai direto à etapa 2 com o título "Quem está cancelando?" e a dica "Ao completar o PIN, a declaração é cancelada.".
- `DeviceDeclaredLossHost` registra a ponte `useDeclaredLoss` no aparelho, como o §11.1.

### 11.7. `DeviceLabelReadingView.vue`

Página vazia com o cabeçalho "Ler etiqueta"; ao montar, `requestLabelReading()`; ao fechar, `router.replace` para `DEVICE_PRODUCTION_HOME_ROUTE_NAME` (D4).

### 11.8. `DeviceMovementsView.vue`

- Cabeçalho do B09 com "Declarar perda" (`requestDeclaredLoss({ mode: 'declare' })`) e "Ler etiqueta" (primário).
- `BaseChipGroup` "Todos" + um chip por cozinheiro de `listOperators()`; o escolhido vai em `actor_name` e na URL (`?quem=`).
- `MyMovementsTable` com `showActor` (coluna "Quem" com `BaseAvatar` e nome) e sem agrupar por dia (12 h); `MyMovementBadge` e o menu da Inventory 34 §11.4, com "Ver lote" para `dispositivo-producao-lote` e "Corrigir perda" / "Cancelar a declaração" pelo diálogo do aparelho (o PIN confere o autor).
- Rodapé: ""Devolver" abre a leitura da etiqueta. Consultar não pede PIN.". Estados do B10. `BasePagination` com mais de uma página.

## 12. Especificação técnica

### 12.1. A lista (`useDeviceLabelReading`)

```ts
type DraftEntry =
  | { key: string; kind: 'use'; info: LabelInfo; quantity: string | null; leftover: string | null; correctsUseId: string | null }
  | { key: string; kind: 'return'; info: LabelInfo; use: LabelUse; quantity: string | null }
  | { key: string; kind: 'leftover'; info: LabelInfo; use: LabelUse; quantity: string } // sobra de leitura antiga
  | { key: string; kind: 'refused'; title: string | null; text: string; label: string }
```

- Cada leitura faz o `GET` da etiqueta e aplica as regras da Inventory 32 §12.2, mas **sem gravar**: porcionado livre vira `use`; lote inteiro abre o painel e "Incluir" vira `use` com `quantity`; usada com leitura que volta abre a devolução e vira `return`; recusa vira `refused`. Som de leitura (`ok`) ou de recusa (`refused`).
- Mesmo lote e porção já na lista → "Já lida agora" (A05), sem nova linha.
- "Sobra" na linha `use` guarda `leftover` (validada `0 < q < quantidade da etiqueta`); na leitura antiga (`return` possível e `can_label_leftover`), a sobra vira linha `leftover`.
- Remover tira a linha; nada foi gravado.

### 12.2. `label-batch.ts` (funções puras)

- `toOperations(entries)`: `use` → `{ kind: 'use', lot_id, portion_number, quantity?, corrects_use_id? }`, seguido, quando a linha tem `leftover`, de `{ kind: 'leftover', use_index: <índice do use>, quantity }` (D3); `return` → `{ kind: 'return', use_id, quantity? }`; `leftover` (leitura antiga) → `{ kind: 'leftover', use_id, quantity }`; `refused` fica de fora. Devolve também o mapa índice → `key` (a sobra aponta para a mesma linha da leitura).
- `batchSummary(entries, tense)`: "{n} etiqueta(s) sai(em) do estoque e {m} volta(m). Sobra de {q} para etiquetar." (presente) ou "saíram / voltou / voltou ao lote" (passado); partes vazias saem.
- `refusalIndex(error)`: lê `details[0].field` (`operations.<i>`) e devolve `i` ou `null`.

### 12.3. Gravar

1. `labelBatch({ operator_id, pin, order_id, operations })`.
2. Recusa com índice: a linha vira `refused` com a mensagem; volta à etapa 1; som de recusa. Erro do PIN: fica na etapa 2 (`usePinErrors`).
3. A sobra vai no mesmo lote, logo depois da leitura dela (`use_index`, D3): uma recusa dela desfaz tudo e marca a linha da leitura, como qualquer recusa.
4. O PIN fica só numa variável local da função de gravar e é apagado ao fim, com sucesso ou erro. Nunca vai para estado reativo, log ou armazenamento.
5. `invalidateQueries` (§10); `changed = true`; mostra `DeviceLabelResult`.

### 12.4. Dentro da OP

Pedido `{ order: { id, code } }` → `order_id` no lote. A etapa "Etiquetas lidas" da conclusão no aparelho (Production 21) chama a ponte com a OP e, com `changed`, relê a OP. "Ler etiquetas" do detalhe da OP aparece no aparelho com a OP pendente.

### 12.5. `useDeviceSound()`

`play('ok' | 'refused')` com Web Audio (`OscillatorNode`): leitura, um bipe curto agudo (880 Hz, 120 ms); recusa, dois bipes graves (220 Hz, 2 × 150 ms). O `AudioContext` nasce no primeiro gesto do usuário (política de autoplay). Sem Web Audio, não toca e não falha.

### 12.6. `useIdleCountdown(seconds, onExpire)`

Conta de 60 em 60 s a partir da abertura; qualquer `pointerdown`, `keydown` ou leitura do QR dentro do diálogo reinicia. Pausa durante a gravação. Expirou: fecha o diálogo e descarta a lista (o pedido termina com `changed` do que já foi gravado, normalmente `false`).

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O código do aparelho fica nas features donas (`inventory`, `movements`, `production`), com `device/service.ts` | É o padrão da Production 19; uma feature não importa outra e os painéis e diálogos já vivem nelas |
| D2 | `OperatorStep`, `usePinErrors` e a lista de cozinheiros vão para `shared/` | Três features passam a pedir o PIN; duplicar o passo e o mapa de erros espalharia regras de segurança |
| D3 | A sobra de uma leitura da mesma lista vai no mesmo lote, logo depois da leitura, com `use_index` (Operational 11) | Mantém o tudo ou nada da revisão 6 do acordo; escolha do usuário na revisão do conjunto |
| D4 | "Ler etiqueta" do menu é uma rota que abre o diálogo e volta para Produções ao fechar | O menu só lista rotas (`meta.nav`); o diálogo continua um só |
| D5 | "Lotes e Validade" vira item próprio do menu do aparelho, em `/dispositivo/lotes`, com os mesmos nomes de rota | É o A01; os links usam os nomes, só a URL muda |
| D6 | A etiqueta da sobra é impressa no próprio diálogo, e a montagem da etiqueta (`lotLabels`, `labelQrValue`, `shortDateTime`) vai para `shared/utils/lot-label.ts` | O A12 imprime ali; a feature `inventory` não pode importar `production/labels.ts` |
| D7 | Sons gerados pelo Web Audio, sem arquivo de áudio | Sem asset novo nem dependência; dois sons distintos bastam (127) |
| D8 | O descarte do lote vencido grava na hora, com o próprio PIN, fora da lista | Não é uma operação do lote (`/labels/batch`); a rota de descarte com PIN já existe |
| D9 | A Movimentações do aparelho não agrupa por dia | São só 12 h; a hora basta |

## 14. Ajustes em outras specs

- Production 21: nota de revisão; a D2 deixa de valer quando esta spec for implementada (o aparelho ganha "Ler etiquetas" e "Ler etiqueta").
- Inventory 32: nota; os painéis ganham a prop `device` (§11.4).
- Inventory 34: nota; `MyMovementsTable` ganha `showActor` e `dayGroups`.
- Transactions 20 (concluída): nota; os campos do `DeclaredLossDialog` vão para `DeclaredLossFields`.
- Production 19 (concluída): nota; `OperatorStep` e `usePinErrors` saem para `shared/`, e Lotes vira item do menu do aparelho.

## 15. Critérios de aceite

- [x] Menu do aparelho com os cinco itens na ordem do A01; "Declarar perda" e "Ler etiqueta" no cabeçalho da Visão Geral de Produção e da Movimentações.
- [x] Ler etiqueta no aparelho: a lista não grava nada até o PIN; o lote grava tudo ou nada; a recusa marca a linha certa e volta à etapa 1.
- [x] Lote inteiro, devolução, sobra e descarte funcionam no aparelho; a sobra imprime a etiqueta nova (A12).
- [x] 60 s sem uso fecham o diálogo e descartam a lista; um som para leitura e outro para recusa.
- [x] Leitura dentro da OP no aparelho grava como `production_use` da OP.
- [x] Declarar, corrigir e cancelar perda com PIN; perda de outro cozinheiro recusada com o texto do §9.
- [x] Movimentações do aparelho: 12 h, filtro por cozinheiro, menu da linha.
- [x] O PIN nunca fica em estado reativo nem em armazenamento.
- [x] Verificação no navegador (skill `verify`) em 390 × 844, 768 × 1024, 1280 × 800 e 1440 × 900, sem rolagem horizontal.
- [x] Suíte do frontend, `vue-tsc`, lint e `check_harness.py` verdes.

## 16. Casos de teste

**`features/inventory/device/label-batch.test.ts`**

1. `toOperations` converte `use` (porção e lote inteiro), `return` e `leftover`, sem as recusadas, e devolve o mapa de índices.
2. Linha `use` com sobra gera `use` seguido de `leftover` com o `use_index` certo, mesmo com recusadas antes dela.
3. `batchSummary` no presente e no passado, com e sem devolução e sobra.
4. `refusalIndex` com `operations.2`, sem `details` e com outro campo.

**`features/inventory/device/useDeviceLabelReading.test.ts`**

5. Porção livre entra como "Tirar" sem chamar o lote; som `ok`.
6. Recusa do `GET` entra como "Recusada"; som `refused`; não conta no "Continuar".
7. Mesma porção de novo → "Já lida agora", sem linha nova.
8. Usada com leitura que volta → painel de devolução → "Incluir a devolução" vira `return`.
9. Lote inteiro → "Incluir {q}" vira `use` com `quantity`.
10. Gravar com sucesso chama o lote com `operator_id`, `pin`, `order_id` e as operações; invalida as consultas; `changed`.
11. Recusa em `operations.1` marca a segunda linha e volta à etapa 1; o PIN não fica guardado.
12. Sobra numa leitura da lista vai no mesmo lote com `use_index`; recusa dela (`operations.<i>` da sobra) marca a linha da leitura e nada fica gravado.
13. 50 itens: novo QR recusado com o texto do §9.

**`features/inventory/device/DeviceLabelReadingDialog.test.ts`**

14. Etapas, selo dos 60 s, "Continuar · {n} etiquetas" e "Voltar" preservando a lista.
15. 60 s sem uso fecham e descartam; um toque reinicia a contagem.
16. Resultado com sobra mostra a prévia e "Imprimir etiqueta" grava a impressão com o cozinheiro do PIN.
17. Resultado com `corrected_lot` → "Ler a etiqueta certa" leva `corrects_use_id` na próxima leitura.
18. Lote vencido → "Descartar lote" com o próprio PIN, fora da lista.

**`features/inventory/device/DeviceLabelReadingHost.test.ts`**

19. Registra a ponte só no aparelho; pedido com `order` abre com a descrição da OP.

**`features/movements/device/DeviceDeclaredLossDialog.test.ts`**

20. Declarar: dados, PIN, `POST` com `operator_id` e `pin`; aviso de sucesso.
21. Corrigir a própria perda; `DECLARED_LOSS_NOT_YOURS` com o texto do §9.
22. Cancelar a declaração pede o PIN e chama `POST .../cancellation`.

**`features/movements/device/DeviceMovementsView.test.ts`**

23. Linhas das 12 h com a coluna "Quem"; chip do cozinheiro filtra por `actor_name` e vai para a URL.
24. "Devolver" chama `requestLabelReading({ lotCode, portionLabel })`; "Ver lote" leva ao lote do aparelho.
25. Estados do B10 (carregando, vazio, erro com "Tentar de novo").

**`shared/composables/useDeviceSound.test.ts`, `useIdleCountdown.test.ts`, `shared/api/operators.test.ts`, `shared/utils/lot-label.test.ts`**

26. Sem `AudioContext`, `play` não lança.
27. A contagem expira em 60 s, reinicia com atividade e pausa durante a gravação.
28. `listOperators` lê o envelope; `lotLabels` monta as etiquetas como hoje (casos movidos de `production`).

**`shared/layout/DeviceLayout/DeviceLayout.test.ts` e `features/production/views/ProductionView.test.ts`**

29. Menu com Ler etiqueta, Produções, Lotes e Validade, Movimentações e Fichas Técnicas, nessa ordem.
30. Visão Geral no aparelho com "Declarar perda", "Nova Produção" e "Ler etiqueta"; o detalhe da OP pendente com "Ler etiquetas".

> **Revisão (2026-12-07):** menu sem Movimentações, perda pela tela Insumos e leitura só de baixa (Operational 13; decisões 151 e 159 a 161).
