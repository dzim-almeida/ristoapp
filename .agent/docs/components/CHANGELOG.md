# Componentes — Histórico de alterações

> Entradas anteriores a 2026-11-06: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-30 — Barra de ações, aviso flutuante e cartão no celular
**Módulos afetados:** components (`shared/components`); valem para toda tela que usa `BaseActionBar` ou `BaseAlert floating`. Achados 6, 11 e 12 da [verificação da importação](../tech-spec/VERIFICACAO-IMPORTACAO.md).
### Alterado
- `BaseActionBar`: abaixo de 640 px, o texto fica em cima e os dois botões ficam lado a lado quando cabem. Barras com três botões não mudam (UI 18, Revisão 1).
- `BaseAlert floating`: fica acima da barra de ações quando ela chega ao lugar dele (UI 20, Revisão 1).
### Adicionado
- `BaseStatCard` com `compact`: para cartões 2 por linha no celular, sem ícone e com os textos quebrando a linha.
### Verificado
- Em 390 e 1280 px, antes e depois: Novo insumo, Detalhe do insumo, Trocar unidade, Nova produção, Nova contagem, Nova compra, Nova lista e Ficha técnica. No computador nada mudou.

## 2026-12-19 — Barra de ações, rolagem do erro e aviso flutuante (UI 18 a 20)
**Módulos afetados:** components (`shared/components`), consumidores: `purchasing`, `inventory`, `recipes`, `production`, `stock-count`, `team`, `movements`, `operational`, `sales`
### Adicionado
- `BaseActionBar`: o rodapé flutuante do módulo de compras como componente (`sticky bottom-4`), com os espaços `start`, `status` e `end`; `sticky=false` o deixa no fluxo; `label` o torna um grupo nomeado (UI 18).
- `BaseAlert`: o aviso `danger` + `live` rola a página até ele quando aparece fora da vista ou muda o texto (`scroll`, UI 19).
- `BaseAlert floating`: cartão de conclusão no rodapé, centralizado, que some sozinho (`duration`, 6 s) (UI 20).
### Alterado
- As cinco barras de Compras e as telas de Novo insumo, Detalhe do insumo, ficha técnica, Nova produção, Detalhe da ordem e Contagem usam a barra.
- Os avisos de sucesso de página (e as oito cópias do cartão fixo à mão) usam `floating`.
### Decisões
- Verificação no navegador (375 e 1280 px) **não feita**: fica para a skill `verify`.

## 2026-12-07 — Câmera indisponível por papel (ADR-003)
**Módulos afetados:** components (`shared/components/BaseQrScanner`), consumidores: `inventory` (app) e `stock-count` (contagem)
### Alterado
- `BaseQrScanner`: texto de câmera indisponível e de fora de HTTPS depende da prop `canTypeCode` (padrão `true`). Com `true` (admin): "Use Digitar código."; com `false` (cozinheiro e estoquista): "Chame o administrador para ler a etiqueta.". Os demais textos não mudaram. Revisão 12 da SPEC-32.
### Decisões
- O diálogo do aparelho não passa a prop: a aba "Digitar código" não existe nele. Ele segue com o texto do admin até decisão própria.

## 2026-12-04 — Perguntas do `shared` da série da contagem e da etiqueta
**Módulos afetados:** components (`shared/components`, `shared/layout`), consumidores: `inventory`, `stock-count`, `movements`
### Adicionado
- `BaseSegmentedControl`: ícone opcional em cada opção (`icon`), antes do rótulo; o rótulo longo continua terminando em reticências.
- `BaseAlert`: tom `info` (azul dos tokens `info`, ícone `Info` por padrão), para aviso informativo.
- `BaseStatCard`: espaço `caption`, no lugar da legenda em texto, para uma legenda com cor e ícone próprios.
- `meta.nav.label`: rótulo mais curto na barra lateral quando o título não cabe; o título segue na trilha.

## 2026-11-26 — Ponte do painel de ajuste de estoque (Stock-Count 14)
**Módulos afetados:** components (`shared/composables`), consumidores: `stock-count` (pede) e `movements` (host)
### Adicionado
- `shared/composables/useStockAdjustment.ts`: `useStockAdjustment` (`available`, `request`), `requestStockAdjustment` e `registerStockAdjustmentHost`. Só o contrato, sem regra de negócio, como a ponte de sessão; nenhum import de `features/`.

## 2026-11-26 — `BaseTable` em cartões (Stock-Count 13)
**Módulos afetados:** components (consumidor: `stock-count`)
### Adicionado
- `BaseTable` com `stacked` e o slot `card`: as linhas viram cartões, com os mesmos estados de carregando e vazio; opt-in, nenhuma tela que não passe a prop muda. Story `Cartoes`. Revisão 7 da UI-04.

## 2026-11-25 — UI 17 Componentes base das telas de contagem
**Módulos afetados:** components (consumidores na série `stock-count`: Stock-Count 09 e 10)
### Adicionado
- `BaseProgress`: barra de progresso com `role="progressbar"`, rótulo obrigatório, tons `brand`, `success`, `amber` e `danger` e tamanhos `md` (8 px) e `sm` (4 px); preenchimento e `aria-valuenow` limitados a 0–`max`, barra vazia com `max <= 0`.
- `BaseChipGroup`: chips de seleção múltipla sobre o `ToggleGroup` da Reka (setas, Espaço e Enter), valor na ordem das opções, zero marcados aceito, `invalid` com contorno vermelho e `aria-invalid`, quebra em duas linhas no celular.
- `BaseButton` `variant="dashed"`: contorno tracejado neutro, a cor da marca só no hover; story `Tracejado`.
### Decisões
- Na aparência, a spec foi seguida onde o frame diverge (chips, trilho da barra, raio do tracejado): lista na Revisão 1 da UI 17, para rever na verificação das telas.

## 2026-11-22 — UI 16 Linha expansível no `BaseTable`
**Módulos afetados:** components, sales
### Adicionado
- `BaseTable` com `rowExpanded` e o espaço `expanded`: uma faixa na largura toda logo abaixo da linha (a busca do "Escolher" no pareamento). Story `ComLinhaExpandida`.

## 2026-11-20 — UI 15 Barra de filtros e rodapé da tabela
**Módulos afetados:** components, inventory, transactions (movimentações), production, tech-spec, sales, team
### Adicionado
- `BaseFilterBar`: busca, filtros e uma ação numa linha quando cabem; senão a busca na largura total e todos os filtros embaixo (a ação ao lado deles, ou na linha da busca se não couber). Mede a largura real, então acompanha a barra lateral recolhida e os filtros que aparecem ou somem.
- `BaseTableFooter`: "Exibindo 1 a 10 de 124 insumos", uma nota opcional e a paginação.
### Alterado
- As 13 barras de busca usam o `BaseFilterBar`; o contador "Exibindo N ..." saiu delas e fica só no rodapé da tabela.

## 2026-11-20 — Barra lateral: só o menu rola
**Módulos afetados:** components (`shared/layout`)
### Alterado
- A logo e o cartão do usuário ficam fixos; só as opções do menu rolam, com barra fina que aparece no hover e no foco e esmaecimento na borda onde há itens escondidos. Na barra fixa e na gaveta. Revisão na UI-03.

## 2026-11-20 — `BaseCheckbox` com ajuda ligada à caixa
**Módulos afetados:** components, inventory (consumidor)
### Adicionado
- `BaseCheckbox` `hint`: texto de ajuda sob o rótulo, lido com a caixa (`aria-describedby`). Revisão na UI-01.

## 2026-11-20 — Verificação da série `sales`: destaque do `BaseCombobox`
**Módulos afetados:** components, sales e quem usa o combobox
### Corrigido
- Com a lista aberta, opções novas recebem o destaque na primeira: o Enter volta a escolher depois de um termo que troca a lista. Revisão 7 na UI-06.

## 2026-11-20 — UI 14: aviso de saldo desatualizado
**Módulos afetados:** components, inventory (consumidor na Inventory 26)
### Adicionado
- Pasta `StaleBalance/`: `StaleBalanceMarker` (relógio com tooltip ao lado de "SALDO"), `StaleBalanceCaption` (legenda do cartão de saldo), `StaleBalanceReminder` (lembrete âmbar, só quando atrasado ou sem lançamento) e `describeStaleBalance`; stories `Base/StaleBalance`.
- `BaseAlert`: espaço `actions` à direita do texto. `BaseTable`: espaço `header-{key}` no cabeçalho.
### Decisões
- Componentes de apresentação: o estado vem por props e quem usa decide quem vê (decisão 31 do acordo de vendas). Revisões na UI-10 (2) e na UI-04 (9).

## 2026-11-20 — Sales 13: grupos e busca sem seleção no `BaseCombobox`
**Módulos afetados:** components, sales (consumidor)
### Adicionado
- `BaseCombobox`: `group` e `disabled` na opção, espaços `option` e `status` e a prop `searchOnly` (busca e ação: lista ao abrir, o X limpa o termo); story `SearchOnlyGrouped`.
### Decisões
- Mudança em `shared` aprovada pelo usuário em 2026-11-20. Revisão 6 na UI-06.

## 2026-11-20 — Sales 12: linhas de grupo no `BaseTable`
**Módulos afetados:** components, sales (consumidor)
### Adicionado
- `BaseTable` `groupOf` e espaço `group`: linha de grupo na largura toda antes da linha que abre o grupo; story `Grouped`.
### Decisões
- Mudança em `shared` aprovada pelo usuário em 2026-11-20. Revisão na UI-04.

## 2026-11-19 — Sales 10: legenda no `BaseStatCard` e selo no `BaseOptionCard`
**Módulos afetados:** components, sales (consumidor)
### Adicionado
- `BaseStatCard` `caption`: linha de 12 px sob o valor ("Último: 03/11 a 09/11"); story `WithCaption`.
- `BaseOptionCard` espaço `badge`: selo ao lado da marca do rádio ("Avisa depois de 9 dias"); story `WithBadge`.
### Decisões
- Mudanças em `shared` aprovadas pelo usuário em 2026-11-19 (a tela de Vendas pedia o que os componentes não tinham). Revisões na UI-07 e na UI-04.

## 2026-11-17 — Aviso de bloqueio inteiro na seleção de cozinheiro
**Módulos afetados:** components (`OperatorStrip`, `OperatorGrid`)
### Corrigido
- O texto "bloqueado, m:ss" do cozinheiro bloqueado quebra linha em vez de ser cortado.

## 2026-11-13 — UI 13 Layout do dispositivo
**Módulos afetados:** components (`shared/layout`), nav (escopo de navegação)
### Adicionado
- `DeviceLayout`: o `MainLayout` no escopo do aparelho (menu só com rotas `meta.device`, cartão do aparelho, sem notificações nem menu de conta).
- `DeviceSidebarCard`, `shared/api/device.ts` (`deviceState`), `RouteMeta.device` e `DEVICE_HOME_ROUTE_NAME`.
### Alterado
- `useNavigation` aceita um `NavigationScope` (injetado); o menu do app passa a excluir as rotas do aparelho.

## 2026-11-13 — UI 12 Seleção de pessoa: faixa de recentes e grade
**Módulos afetados:** components (production consome)
### Adicionado
- `OperatorStrip` (até três nomes, rótulo do escolhido, opção desativada com motivo, "Outros") e `OperatorGrid` (lista completa, busca local que mantém a ordem, "Mostrando N de M", `listbox` com teclado, "Voltar").
- Tipo `OperatorOption`; slot `empty` nos dois; stories e testes.

## 2026-11-13 — UI 11 Entrada de PIN: campo e teclado na tela
**Módulos afetados:** components (operational e production consomem)
### Adicionado
- `PinInput` (quatro casas mascaradas, só dígitos, `complete` no quarto dígito, estados de erro e desativado, anúncio "Dígito N de 4").
- `PinPad` (0–9, "Limpar" e "Apagar", alvos de 64 px ou mais).
- `useTouchInput` em `shared/composables` (`(pointer: coarse)`, reativo).
- Stories e testes dos três.

## 2026-11-11 — `BaseSegmentedControl` com `wrap`: rótulos quebram em linhas no celular
**Módulos afetados:** components
### Adicionado
- Prop `wrap` (padrão `false`): o rótulo de cada opção quebra em linhas em vez de terminar em reticências. Sem a prop, o componente é igual ao anterior.
### Decisões
- Opt-in, para não mudar telas que já funcionam. Usado em: tipo de insumo, separação, devolução, forma do custo do insumo e da movimentação.

## 2026-11-11 — Auditoria de responsividade: colunas fixas e mensagens que não empurram o conteúdo
**Módulos afetados:** components (`BaseTable`, tipo `TableColumn`)
### Adicionado
- `TableColumn.sticky`: marca a coluna que fica visível ao rolar na horizontal. Sem marcação, vale a primeira coluna, como antes.
- `TableColumn.class`: classes extras do cabeçalho e das células da coluna (ex.: `hidden sm:table-cell`, para tirar a coluna do celular).

## 2026-11-11 — Auditoria de responsividade: `BaseTable` sem rolagem da página e estado vazio visível
**Módulos afetados:** components (`BaseTable`), telas de estoque, fichas, produção, movimentações e equipe (ver `inventory` e `tech-spec`)
### Alterado
- `BaseTable`: o wrapper é `relative`, então o título oculto e o rótulo "Ações" ficam dentro da área de rolagem. Antes, eles alargavam a página inteira no celular (664–825 px num viewport de 375 px).
- `BaseTable`: a mensagem de estado vazio ocupa a largura visível da tabela e fica fixa à esquerda ao rolar, sem sair da tela.
### Verificação
- Medido em 375, 768 e 1024 px nas telas de estoque, fichas, produção, movimentações, equipe e modos de conservação: sem rolagem horizontal da página. Testes do `BaseTable` e suíte completa passam.

## 2026-11-10 — UI 10 `BaseAlert`: uma linha alinhada ao ícone e tom de aviso
**Módulos afetados:** components (série da revisão de estoque, fichas e produções)
### Adicionado
- Tom `warning` (âmbar, ícone `TriangleAlert`, `status` quando `live`).
### Alterado
- No tom neutro com ícone, o texto de uma linha fica no meio do ladrilho; com mais linhas, cresce a partir do topo (só CSS). Vale para todos os avisos das telas, sem mudar as telas.
### Decisões
- Escopo reduzido na Revisão 1 da spec: sem `BaseTip`, `BaseCompositionBar` e `MarginScale`; a régua fica na feature `recipes` (Tech-spec 14).

## 2026-11-06 — UI-09 Etiqueta 60×40 e impressão pelo navegador
**Módulos afetados:** components (série da parte 3 do `production`)
### Adicionado
- `BaseQrCode`: QR em SVG desenhado a partir da matriz do `qrcode` (nível M, sem `v-html`), com texto alternativo; tamanho em px ou o da caixa.
- `BaseLabel`: etiqueta sanitária genérica de 60 × 40 mm (frame `537-2`), linhas como props, validade em caixa, título cortado com reticências, `scale` para a prévia ampliada, QR de cerca de 17 mm.
- `shared/composables/useLabelPrint`: imprime uma lista de etiquetas, uma por página, com `@page` de 60 × 40 mm só durante a impressão; `printing` até o `afterprint`.
- `shared/assets/print.css` e a pasta `shared/composables/` (regra `frontend-architecture` §1).
- Dependência `qrcode@1.5.4` (confirmada pelo usuário).
### Verificado
- 15 testes novos; `vue-tsc` e lint verdes; PDF do Chromium com 3 páginas de 60 × 40 mm; axe sem violações nas 7 stories. Impressora térmica: não verificado (teste do usuário, decisão 87).

## 2026-11-06 — UI-08 Leitor de QR Code e campo de código do lote
**Módulos afetados:** components (série da parte 3 do `production`)
### Adicionado
- `BaseQrScanner`: câmera traseira com leitura contínua, estados `requesting`, `scanning`, `denied`, `unavailable` e `insecure`, câmera desligada ao desativar ou desmontar; o mesmo QR só é emitido de novo depois de 2 s fora de vista.
- `qr-decoder.ts`: adaptador entre o detector nativo (`BarcodeDetector`) e o ponyfill `barcode-detector@3.2.3` (ZXing em WebAssembly, `.wasm` servido pelo app).
- `BaseLotCodeInput`: prefixo `OP-{ano}-` editável (selecionado ao focar), número só com dígitos (até 6), Enter emite o código, slot `append`.
- `shared/utils/lot-qr.ts`: `parseLotQr` lê o link `/l/{lot_id}?p=&q=` da etiqueta, de qualquer origem.
- Dependência `barcode-detector@3.2.3` (confirmada pelo usuário).
### Verificado
- 30 testes novos; `vue-tsc` e lint verdes; axe sem violações nas 8 stories. Câmera real: não verificado (teste no tablet, decisão 87).


