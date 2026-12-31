# components — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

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


## 2026-10-26 — UI-07 Revisão 3 (teste manual das fichas técnicas)
**Módulos afetados:** components
### Adicionado
- `BaseSegmentedControl`: prop `tone` (`neutral` | `brand`).
- `BaseOptionCard`: prop `emphasis` (`soft` | `strong`), a escolha com a borda sólida do tom.

## 2026-10-14 — UI-07 Revisão 2 (Transactions 10)
**Módulos afetados:** components
### Corrigido
- `BaseStatCard`: espaço de 8 px entre o texto e o ícone; "ESTORNOS REALIZADOS" não sai mais cortado num card de 228 px.

## 2026-10-14 — UI-07: componentes no padrão do Figma de Movimentações
**Módulos afetados:** components; telas que usam `BaseStatCard` (Visão Geral, detalhe do insumo, Movimentações, Equipe)
### Adicionado
- `BaseIconTile`: tom `success` e prop `look` (`outline`, `soft`, `solid`).
- `BaseOptionCardGroup` `size="compact"`: cartões curtos em duas colunas, sem marca redonda, escolha por borda de 2 px e ícone cheio; tom `success`.
### Alterado
- `BaseStatCard`: tipografia e medidas do Figma (rótulo de 11 px em caixa alta, valor de 20 px, ícone suave de 32 px no topo, padding de 20 px, sem sombra).
- `BaseSegmentedControl`: nunca passa da largura; texto longo termina em reticências, completo no `title`.
- `BaseDrawer` `panel`: abre com o foco no painel; a dica "Fechar" só aparece ao passar o mouse ou no foco pelo Tab.
### Verificado
- Suíte do frontend (1.022), `vue-tsc` e lint verdes; Storybook conferido contra o Figma pelo Figma MCP; axe sem violações em 7 stories.

## 2026-10-14 — UI-06 Revisão 4 (Transactions 09)
**Módulos afetados:** components, movements
### Adicionado
- `BaseDrawer` `width="xl"` (500 px a partir de `sm`), usado pelo modal "Nova Movimentação". Teste novo.

## 2026-10-13 — UI-06 Revisão 3 (verificação final da série `transactions`)
**Módulos afetados:** components
### Corrigido
- `BaseDateRangePicker`: `calendar-label="Calendário do período"`; o leitor de tela ouvia "Event Date, outubro de 2026".
### Verificado
- Axe sem violações nas stories de `BaseCombobox`, `BaseDateRangePicker` e `BaseDrawer` (Panel). Teclado nas stories: não conferido (painel do navegador oculto).

## 2026-10-13 — UI-06 Período com calendário, busca com sugestões e painel lateral de formulário
**Módulos afetados:** components, série `transactions`
### Adicionado
- `BaseDateRangePicker` (`DateRangePicker` da Reka, pt-BR, semana no domingo, um mês por vez, `max`): entrada e saída em `YYYY-MM-DD`; emite e fecha ao escolher o segundo dia; gatilho "01/10/2026 – 13/10/2026" ou "Selecione o período".
- `BaseCombobox` (`Combobox` da Reka com `ignore-filter`): a tela entrega as opções (`label` e `description`) e o estado de carregamento; "Buscando...", texto vazio, dica antes da busca e X "Limpar seleção" que devolve o foco ao campo.
- `BaseDrawer` `variant="panel"`: cabeçalho fixo com título, descrição e X, corpo rolável, slot `footer` fixo; largura `lg` (460 px a partir de `sm`, tela inteira abaixo). A variante `nav` não mudou.
- Barril com `BaseCombobox`, `BaseDateRangePicker`, `ComboboxOption`, `DateRange` e `DrawerVariant`; stories dos três.
- `@internationalized/date` (^3.12.4, a versão que o `reka-ui` instalado usa) declarado no `package.json`: o valor do calendário é `CalendarDate`.
### Teste descartável (§6.1)
- Calendário: cabeçalho "outubro de 2026", semana no domingo, valor em `CalendarDate`; os dias da semana precisam de `weekday-format="short"`; o segundo clique só fecha o período com um dia em destaque (hover ou foco).
- Combobox com `ignore-filter` e opções trocadas por fora: `aria-activedescendant` no item ativo e seleção por Enter; o jsdom precisa de `scrollIntoView`. Aprendizado em `learn/`.
### Testes
- Casos 01 a 16; `vue-tsc` e `eslint` sem erros; 245 testes de `shared/components` verdes.
### Não verificado
- Teclado e axe nas stories: ficam para a verificação final da série.

## 2026-10-08 — UI-01 Revisão 8, UI-04 Revisão 6 e UI-05 Revisão 8 (filtros e cards)
**Módulos afetados:** components, inventory, team
### Adicionado
- `BaseInput`: `clearable`, `clearLabel` e evento `clear` (X do design; o X nativo do `type="search"` some).
- `BaseSelect`: prop `highlighted` (filtro em uso: borda e texto vermelhos).
### Removido
- `BaseStatCard`: modo botão (`interactive`, `pressed`, `click`) e suas stories.

## 2026-10-08 — UI-04 Revisões 3 a 5 (`BaseSelect`, `BaseOptionCard` e `BaseBadge`)
**Módulos afetados:** components (`BaseSelect`), inventory (categoria do cadastro)
### Adicionado
- `BaseSelect`: prop `action` e evento `action` (comando no fim da lista, que não vira valor); tipo `SelectAction` exportado no `index.ts`.
- `BaseBadge`: tom `danger-solid` (vermelho sólido, texto branco), Revisão 5.
- `BaseStatCard`: `h-full` (cards de uma linha com a mesma altura) e prop `suffix`, UI-05 Revisão 6.
- `BaseDecimalInput`: abria vazio quando o formulário se preenchia durante a montagem (mínimo, máximo e fator do fardo no detalhe do insumo), UI-05 Revisão 7.
### Corrigido
- `BaseOptionCard` sem ícone: o título sobe para a linha da marca do rádio, sem o espaço vazio acima dele (Revisão 4).
### Alterado
- `BaseSegmentedControl`: opções com 20 px de cada lado (`px-5`), UI-05 Revisão 4; prop `disabled`, UI-05 Revisão 5.

## 2026-10-08 — UI-05 Campos numéricos, área de texto e indicador clicável
**Módulos afetados:** components (base da série do `inventory`)
### Adicionado
- `BaseTextarea`, `BaseDecimalInput`, `BaseSegmentedControl`, com stories e testes; `shared/utils/decimal.ts` (`formatDecimal`, `formatMoney`, `multiplyDecimal`, `compareDecimal`). `index.ts`: 39 exportações.
- `BaseStatCard`: `interactive` e `pressed` (botão de alternar com `aria-pressed`).
- `BaseInput`: prop `align` (Revisão 3).
### Verificado
- 33 casos da spec (+ revisões 1 e 2); frontend com 688 testes, `vue-tsc` e `lint` verdes.
- No navegador (Storybook): digitação real "1234,5678" → campo "1.234,567" e `v-model` `"1234.567"`; seta para a direita no segmentado move foco e seleção; card pressionado.
- Axe sem violações nas 16 stories novas (depois do ajuste de contraste da Revisão 3).

## 2026-10-02 — UI-01 Revisão 7 (`BaseInput`)
**Módulos afetados:** components (`BaseInput`), team (busca da lista)
### Adicionado
- Prop `trailingSpace` (`icon` 48 px, `wide` 112 px): o texto digitado não passa por baixo de um selo no slot `trailing`.

## 2026-10-01 — UI-04 Revisão 2 (densidade do `BaseTable`)
**Módulos afetados:** components (`BaseTable`), team (tabela da equipe)
### Alterado
- `BaseTable` com `@container` e células `px-4 @5xl:px-6`: 16 px enquanto a tabela tem menos de 1024 px, 24 px (Figma) a partir daí.

## 2026-10-01 — UI-04 Diálogo, seleção e dados
**Módulos afetados:** components (base da série do `team`)
### Adicionado
- `BaseDialog`, `BaseConfirmDialog`, `BaseSelect`, `BaseTable` (+ `types.ts`), `BasePagination`, `BaseOptionCardGroup` + `BaseOptionCard`, `BaseStatCard`, `BaseCopyButton`, `BaseSkeleton`, com stories e testes (casos 01–38).
- Tokens `violet`, `amber`, `info`, `secret`, `secret-text` e animações `dialog-in`/`dialog-out`.
### Alterado
- `BaseBadge`: tons `violet`, `amber`, `info` e prop `dot`. `BaseIconTile`: tons `violet` e `amber`. `index.ts`: 36 exportações.
### Decisões
- Medidas e cores pelo Figma MCP; divergências por acessibilidade e por spec registradas na Revisão 1 da UI-04 (selo `brand` mantido).
### Verificado
- Axe sem violações nas 37 stories novas (lote em iframes); setas do grupo de cartões e medidas do diálogo conferidas no navegador.

## 2026-09-29 — UI-03 Layout principal
**Módulos afetados:** components, auth (rota de logout e guarda)
### Adicionado
- `BaseAvatar` (+ `initials.ts`), `BaseIconButton`, `BaseBreadcrumb`, `BaseTooltip` + `BaseTooltipProvider`, `BaseDrawer`, com stories e testes.
- `shared/layout/MainLayout/`: `MainLayout`, `AppSidebar`, `AppSidebarDrawer`, `AppSidebarContent`, `AppSidebarNav`, `AppSidebarUserCard`, `AppHeader`, `AppUserMenu`, `AppFooter`, `navigation.ts`, `useNavigation.ts`, `useSidebar.ts`, `useCurrentUser.ts`, stories e testes (casos 01–34).
- Tokens da área interna, animações da gaveta e tokens de destaque.
- Rota `/sair` (`LOGOUT_ROUTE_NAME`) em `features/auth/route.ts`.
### Alterado
- `BaseLink`: variante `subtle` e tamanho `xs`.
- `main.ts` fornece `CURRENT_USER`.
- Guarda de autenticação: o `watch` da sessão não interfere numa navegação pendente para rota pública (evita `/login?redirect=` depois de sair).
### Decisões
- Composables em `useXxx.ts` (regra do projeto) e usuário atual por `provide`/`inject` (usuário, Etapa 0).
- Medidas do Figma pelo MCP no lugar das estimadas (texto 14 px, sem o token `text-nav`).
- Hover e foco dos itens de navegação e do menu na cor da marca; X da gaveta com hover em `brand` (usuário).
- Avatar do header com `-mr-1.5`, para bater com a margem do Figma.

## 2026-09-29 — UI-02 Revisão 5 (destaque único para teclado e mouse)
**Módulos afetados:** components
### Alterado
- Sai o contorno cinza de foco por teclado dos itens do menu: teclado e mouse usam o mesmo destaque (fundo, borda e texto na cor da marca).
- `BaseDrawer`: título e botão de fechar na mesma faixa de 44 px no topo; X com hover em `brand` (`BaseIconButton` com `hoverTone`) (UI-03 revisão 5).
### Decisões
- Pedido do usuário: a borda do destaque pelo teclado estava inconsistente com a do mouse.

## 2026-09-29 — UI-02 Revisão 4 (destaque na cor da marca e cursor)
**Módulos afetados:** components
### Alterado
- Destaque dos itens do menu: fundo `highlight` (`primary` a 8%), borda `highlight-border` (`primary` a 20%), texto e ícone em `brand` (4,86:1).
- `style.css`: tokens `highlight` e `highlight-border`; regra de base que devolve `cursor: pointer` aos botões habilitados (o Tailwind 4 usa a seta).
- Itens do menu com `cursor-pointer`.
### Decisões
- Validação do design V1 feita pelo usuário; `brand` fora do logotipo como exceção à D10 da UI-01, por pedido e por contraste.

## 2026-09-29 — UI-02 Menu suspenso
**Módulos afetados:** components
### Adicionado
- `BaseDropdownMenu`, `BaseDropdownMenuItem`, `BaseDropdownMenuLabel`, `BaseDropdownMenuSeparator`, `BaseDropdownMenuRadioGroup` e `BaseDropdownMenuRadioItem`, com `menu-styles.ts` e `menu-context.ts`.
- Tokens `shadow-popover`, `animate-popover-in` e `animate-popover-out`.
- `eslint.config.js` mínimo e script `lint`, com a regra que restringe `reka-ui` a `shared/components/`.
- Nove stories (com "Menu do usuário") e 23 testes.
### Alterado
- `index.ts` exporta as seis peças; `index.test.ts` conta 19 exportações e lista as exceções de elemento raiz.
- Dependência `reka-ui@^2.10.5`.
### Decisões
- ESLint mínimo, sem regras de estilo (usuário, Etapa 0).
- Complementos do jsdom da §11 não foram necessários e não entraram (revisão 3).
- Item desabilitado sem `data-disabled`, com `aria-disabled` pelo `as-child` (revisão 3, conferido no navegador).

## 2026-09-29 — UI-01 Revisão 6 (símbolo do logotipo) + favicon da UI-03
**Módulos afetados:** components
### Adicionado
- `BrandLogo` com `variant="mark"` (quadrado; 24, 32 e 40 px), stories `Mark` e `MarkSizes`, caso de teste 28.
- `shared/assets/brand/logo-mark.svg`.
- `index.html`: `favicon.ico`, `favicon.svg` e `apple-touch-icon.png` (UI-03 §10.14) e o caso de teste 34 em `shared/layout/MainLayout/MainLayout.test.ts`.
### Alterado
- `logo-mark.svg` e `favicon.svg`: removido o bloco `<metadata>` C2PA (10 KB → 2,5 KB); o desenho não muda.
- A UI-01 com a revisão 6 substituiu a versão anterior em `specs/components/completed/`.
### Decisões
- Remoção dos metadados C2PA (usuário, Etapa 0 do plano do layout).
- O caso 28 compara o `src` com a URL importada, porque o Vite embute o SVG de 2,5 KB como `data:`.

## 2026-09-24 — UI-01 Revisão 5 (fidelidade do login)
**Módulos afetados:** components, auth
### Alterado
- `BaseCard` `md`: padding 28/24 px; divisórias com o token `divider`.
- `BaseBadge`: prop `size` (`sm`/`md`); tom `neutral` sem borda.
- `style.css`: tokens `divider` e `text-2xs` (11 px); `strength-weak`, `strength-fair` e `glow` (Spec 11).
- `BaseCard` `lg`: padding 32 px. `BaseSectionHeader`: texto no topo do ícone, divisória `divider` com 10 px (Spec 11).
### Decisões
- Ajustes aprovados pelo usuário para reproduzir o Figma da tela de login (Spec 10).

## 2026-09-24 — UI-01 Componentes primitivos
**Módulos afetados:** components, auth (logotipo em `shared/assets/brand/`)
### Adicionado
- 13 componentes `Base*` com teste e história; `index.ts`; composições de login e cadastro.
- Tokens de design em `style.css`; fontes auto-hospedadas importadas no `main.ts` e no Storybook.
- `.storybook/main.ts`, `.storybook/preview.ts`, script `storybook`.
- Dependências: `@lucide/vue`, `@fontsource-variable/{inter,plus-jakarta-sans,playfair-display}`, `@storybook/addon-a11y`.
### Alterado
- Logotipo: `RistoApp-Logo-Light.svg` → `logo.svg` e `RistoApp-Logo-Dark.svg` → `logo-on-dark.svg` (usuário).
### Decisões
- Hex exato do Figma nos tokens, porque a paleta do Tailwind 4 difere da do Tailwind 3 (usuário).
- Configuração do Storybook incluída na spec (usuário).
- Tokens a mais (foco, controle, tons de sucesso e perigo, inverso, `text-caption`) e selo `brand` com texto mais escuro por contraste (Revisão 4).
